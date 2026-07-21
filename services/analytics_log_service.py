from __future__ import annotations

import gzip
import logging
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import requests

try:  # Stage 56: integration egress shares the verified-egress (DNS-rebinding) session
    from services.pinned_ip_adapter import verified_egress_session

    _HTTP = verified_egress_session()
except Exception:  # pragma: no cover - adapter import should always succeed
    _HTTP = requests.Session()

from core.audit_models import AnalyticsRow, GeneralSummary, LogAnalysisRow, PageResult

ACCESS_LOG_DEFAULT_MAX_LINES = 200000
LOG_LINE_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<time>[^\]]+)\]\s+"(?P<request>[^"]*)"\s+(?P<status>\d{3}|-)\s+(?P<size>\S+)(?:\s+"(?P<referrer>[^"]*)"\s+"(?P<ua>[^"]*)")?'
)
STATIC_LOG_EXTENSIONS = {'.css', '.js', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.avif', '.ico', '.woff', '.woff2', '.ttf', '.otf', '.mp4', '.webm', '.pdf', '.zip'}


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(str(value).replace("%", "").replace(",", "."))
    except Exception:
        return default


def safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(str(value).strip()))
    except Exception:
        return default


def normalize_log_path(value: str) -> str:
    value = (value or '').strip()
    if not value:
        return '/'
    try:
        parsed = urlparse(value)
        if parsed.scheme and parsed.netloc:
            path = parsed.path or '/'
            query = parsed.query or ''
        else:
            path_query = value.split(' ', 1)[0]
            if not path_query.startswith('/'):
                path_query = '/' + path_query
            parsed = urlparse(path_query)
            path = parsed.path or '/'
            query = parsed.query or ''
        path = re.sub(r'/+', '/', path)
        return path + (('?' + query) if query else '')
    except Exception:
        return value if value.startswith('/') else '/' + value


def normalize_log_path_no_query(value: str) -> str:
    return urlparse(normalize_log_path(value)).path or '/'


def is_static_log_path(path: str) -> bool:
    suffix = Path(urlparse(path).path.lower()).suffix
    return suffix in STATIC_LOG_EXTENSIONS


def parse_apache_time(raw: str) -> str:
    raw = (raw or '').strip()
    if not raw:
        return ''
    for fmt in ('%d/%b/%Y:%H:%M:%S %z', '%d/%b/%Y:%H:%M:%S'):
        try:
            return datetime.strptime(raw, fmt).isoformat(timespec='seconds')
        except Exception:
            continue
    return raw


def classify_log_user_agent(user_agent: str) -> tuple[str, bool, bool, bool]:
    ua = (user_agent or '').lower()
    google_tokens = ['googlebot', 'google-inspectiontool', 'googleother', 'adsbot-google', 'mediapartners-google', 'apis-google']
    search_tokens = google_tokens + ['bingbot', 'msnbot', 'yandexbot', 'duckduckbot', 'baiduspider', 'slurp', 'applebot', 'semrushbot', 'ahrefsbot', 'mj12bot', 'screaming frog']
    bot_name = ''
    known = [
        ('Googlebot', google_tokens), ('Bingbot', ['bingbot', 'msnbot']), ('YandexBot', ['yandexbot']),
        ('DuckDuckBot', ['duckduckbot']), ('BaiduSpider', ['baiduspider']), ('Yahoo Slurp', ['slurp']),
        ('Applebot', ['applebot']), ('SemrushBot', ['semrushbot']), ('AhrefsBot', ['ahrefsbot']),
        ('MJ12Bot', ['mj12bot']), ('Screaming Frog', ['screaming frog'])
    ]
    for name, tokens in known:
        if any(token in ua for token in tokens):
            bot_name = name
            break
    is_google = any(token in ua for token in google_tokens)
    is_search = any(token in ua for token in search_tokens)
    is_bot = is_search or bool(re.search(r'bot|crawler|spider|crawl|slurp', ua))
    return bot_name or ('Bot' if is_bot else 'Human/Other'), is_google, is_search, is_bot


def parse_access_log_file(log_path: str, base_url: str, max_lines: int = ACCESS_LOG_DEFAULT_MAX_LINES) -> tuple[list[LogAnalysisRow], dict[str, Any]]:
    path_obj = Path(log_path).expanduser()
    summary: dict[str, Any] = {
        'status': 'not_run', 'error': '', 'lines_parsed': 0, 'rows': 0, 'total_hits': 0,
        'googlebot_hits': 0, 'searchbot_hits': 0, 'human_hits': 0, '4xx_hits': 0, '5xx_hits': 0,
        'top_bot': '', 'bot_counter': Counter(),
    }
    if not log_path:
        summary['status'] = 'not_configured'
        return [], summary
    if not path_obj.exists() or not path_obj.is_file():
        summary['status'] = 'error'
        summary['error'] = f'Log dosyası bulunamadı: {log_path}'
        return [], summary
    opener = gzip.open if path_obj.suffix.lower() == '.gz' else open
    grouped: dict[str, dict[str, Any]] = {}
    try:
        with opener(path_obj, 'rt', encoding='utf-8', errors='replace') as fh:
            for idx, raw_line in enumerate(fh):
                if idx >= max_lines:
                    break
                m = LOG_LINE_RE.search(raw_line.strip())
                if not m:
                    continue
                request_line = m.group('request') or ''
                parts = request_line.split()
                if len(parts) < 2:
                    continue
                method, target = parts[0], parts[1]
                if method.upper() not in {'GET', 'HEAD'}:
                    continue
                path_key = normalize_log_path(target)
                status = safe_int(m.group('status'), 0)
                ua = m.group('ua') or ''
                bot_name, is_google, is_search, is_bot = classify_log_user_agent(ua)
                seen = parse_apache_time(m.group('time') or '')
                row = grouped.setdefault(path_key, {
                    'path': path_key, 'hits': 0, 'googlebot_hits': 0, 'searchbot_hits': 0, 'human_hits': 0,
                    'status_2xx': 0, 'status_3xx': 0, 'status_4xx': 0, 'status_5xx': 0,
                    'last_seen': '', 'last_googlebot_seen': '', 'bots': Counter(), 'uas': Counter(), 'methods': Counter(),
                })
                row['hits'] += 1
                row['methods'][method.upper()] += 1
                row['uas'][ua[:180] or '-'] += 1
                if is_google:
                    row['googlebot_hits'] += 1
                    row['last_googlebot_seen'] = max(row.get('last_googlebot_seen') or '', seen or '')
                if is_search:
                    row['searchbot_hits'] += 1
                    row['bots'][bot_name] += 1
                    summary['bot_counter'][bot_name] += 1
                if not is_bot:
                    row['human_hits'] += 1
                if 200 <= status < 300:
                    row['status_2xx'] += 1
                elif 300 <= status < 400:
                    row['status_3xx'] += 1
                elif 400 <= status < 500:
                    row['status_4xx'] += 1
                elif status >= 500:
                    row['status_5xx'] += 1
                row['last_seen'] = max(row.get('last_seen') or '', seen or '')
                summary['lines_parsed'] += 1
                summary['total_hits'] += 1
                summary['googlebot_hits'] += 1 if is_google else 0
                summary['searchbot_hits'] += 1 if is_search else 0
                summary['human_hits'] += 0 if is_bot else 1
                summary['4xx_hits'] += 1 if 400 <= status < 500 else 0
                summary['5xx_hits'] += 1 if status >= 500 else 0
        rows: list[LogAnalysisRow] = []
        base = base_url.rstrip('/')
        for path_key, row in grouped.items():
            top_bot = row['bots'].most_common(1)[0][0] if row['bots'] else ''
            top_ua = row['uas'].most_common(1)[0][0] if row['uas'] else ''
            methods = ', '.join(k for k, _ in row['methods'].most_common())
            rows.append(LogAnalysisRow(
                path=path_key,
                url=urljoin(base + '/', path_key.lstrip('/')),
                hits=int(row['hits']),
                googlebot_hits=int(row['googlebot_hits']),
                searchbot_hits=int(row['searchbot_hits']),
                human_hits=int(row['human_hits']),
                status_2xx=int(row['status_2xx']),
                status_3xx=int(row['status_3xx']),
                status_4xx=int(row['status_4xx']),
                status_5xx=int(row['status_5xx']),
                last_seen=row.get('last_seen') or '',
                last_googlebot_seen=row.get('last_googlebot_seen') or '',
                top_bot=top_bot,
                top_user_agent=top_ua,
                methods=methods,
            ))
        rows.sort(key=lambda r: (r.googlebot_hits + r.searchbot_hits, r.hits), reverse=True)
        summary['status'] = 'ok'
        summary['rows'] = len(rows)
        summary['top_bot'] = summary['bot_counter'].most_common(1)[0][0] if summary['bot_counter'] else ''
        return rows, summary
    except Exception as exc:
        summary['status'] = 'error'
        summary['error'] = str(exc)[:500]
        return [], summary


def apply_access_log_analysis(
    general: GeneralSummary,
    pages: list[PageResult],
    *,
    analytics_mode: str,
    access_log_path: str,
    access_log_max_lines: int,
    base_url: str,
    analytics_errors: list[str],
    log_fn=None,
) -> list[LogAnalysisRow]:
    general.analytics_mode = analytics_mode
    if analytics_mode not in {"logs", "both"}:
        general.access_log_status = "disabled"
        return []
    general.access_log_enabled = True
    general.access_log_path = access_log_path
    if not access_log_path:
        general.access_log_status = "not_configured"
        return []
    if log_fn:
        log_fn("Access log analizi yapılıyor.")
    rows, summary = parse_access_log_file(access_log_path, general.final_url or base_url, access_log_max_lines)
    general.access_log_status = str(summary.get("status") or "unknown")
    general.access_log_error = str(summary.get("error") or "")
    general.access_log_lines_parsed = int(summary.get("lines_parsed") or 0)
    general.access_log_rows = int(summary.get("rows") or len(rows))
    general.access_log_total_hits = int(summary.get("total_hits") or 0)
    general.access_log_googlebot_hits = int(summary.get("googlebot_hits") or 0)
    general.access_log_searchbot_hits = int(summary.get("searchbot_hits") or 0)
    general.access_log_human_hits = int(summary.get("human_hits") or 0)
    general.access_log_4xx_hits = int(summary.get("4xx_hits") or 0)
    general.access_log_5xx_hits = int(summary.get("5xx_hits") or 0)
    general.access_log_top_bot = str(summary.get("top_bot") or "")
    if general.access_log_status != "ok":
        if general.access_log_error:
            analytics_errors.append(general.access_log_error)
        return rows
    exact: dict[str, LogAnalysisRow] = {normalize_log_path(r.path): r for r in rows}
    noquery: dict[str, LogAnalysisRow] = {}
    for row in rows:
        key = normalize_log_path_no_query(row.path)
        existing = noquery.get(key)
        if not existing or row.hits > existing.hits:
            noquery[key] = row
    for page in pages:
        parsed = urlparse(page.final_url or page.url)
        pkey = normalize_log_path(parsed.path + (("?" + parsed.query) if parsed.query else ""))
        pnq = normalize_log_path_no_query(pkey)
        row = exact.get(pkey) or noquery.get(pnq)
        if not row:
            continue
        page.log_hits = row.hits
        page.log_googlebot_hits = row.googlebot_hits
        page.log_searchbot_hits = row.searchbot_hits
        page.log_human_hits = row.human_hits
        page.log_status_4xx_hits = row.status_4xx
        page.log_status_5xx_hits = row.status_5xx
        page.log_last_googlebot_seen = row.last_googlebot_seen
        page.log_top_bot = row.top_bot
    if general.access_log_googlebot_hits > 0:
        crawled_paths = {normalize_log_path_no_query(urlparse(p.final_url or p.url).path) for p in pages}
        general.access_log_orphan_bot_paths = sum(1 for r in rows if r.googlebot_hits > 0 and normalize_log_path_no_query(r.path) not in crawled_paths and not is_static_log_path(r.path))
    return rows


def apply_ga4_analytics(
    general: GeneralSummary,
    pages: list[PageResult],
    *,
    analytics_mode: str,
    ga4_access_token: str,
    ga4_property_id: str,
    ga4_days: int,
    base_url: str,
    analytics_errors: list[str],
    log_fn=None,
) -> list[AnalyticsRow]:
    general.analytics_mode = analytics_mode
    if analytics_mode not in {"ga4", "both"}:
        general.ga4_status = "disabled"
        return []
    general.ga4_enabled = True
    general.ga4_property_id = ga4_property_id
    general.ga4_days = ga4_days
    if not ga4_access_token or not ga4_property_id:
        general.ga4_status = "not_configured"
        if not ga4_property_id:
            general.ga4_error = "GA4 property id girilmedi."
        return []
    if log_fn:
        log_fn("GA4 Data API analizi yapılıyor.")
    end_date = datetime.now(timezone.utc).replace(tzinfo=None).date()
    start_date = end_date - timedelta(days=ga4_days)
    endpoint = f"https://analyticsdata.googleapis.com/v1beta/properties/{quote(ga4_property_id)}:runReport"
    payload = {
        "dateRanges": [{"startDate": start_date.isoformat(), "endDate": end_date.isoformat()}],
        "dimensions": [{"name": "pagePathPlusQuery"}],
        "metrics": [
            {"name": "screenPageViews"}, {"name": "activeUsers"}, {"name": "sessions"},
            {"name": "engagementRate"}, {"name": "averageSessionDuration"}
        ],
        "limit": 10000,
    }
    headers = {"Authorization": f"Bearer {ga4_access_token}", "Content-Type": "application/json"}
    metric_names = ["views", "users", "sessions", "engagement_rate", "avg_session_duration"]
    try:
        resp = _HTTP.post(endpoint, headers=headers, json=payload, timeout=30)
        if resp.status_code >= 400:
            payload["metrics"] = [{"name": "screenPageViews"}, {"name": "activeUsers"}, {"name": "sessions"}]
            metric_names = ["views", "users", "sessions"]
            resp = _HTTP.post(endpoint, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json() or {}
        rows: list[AnalyticsRow] = []
        for item in data.get("rows", []) or []:
            dims = item.get("dimensionValues") or []
            mets = item.get("metricValues") or []
            path = normalize_log_path((dims[0].get("value") if dims else "/") or "/")
            vals = {metric_names[i]: safe_float((mets[i] or {}).get("value"), 0.0) for i in range(min(len(metric_names), len(mets)))}
            rows.append(AnalyticsRow(
                path=path,
                url=urljoin((general.final_url or base_url).rstrip('/') + '/', path.lstrip('/')),
                views=float(vals.get("views", 0.0)),
                users=float(vals.get("users", 0.0)),
                sessions=float(vals.get("sessions", 0.0)),
                engagement_rate=float(vals.get("engagement_rate", 0.0)),
                avg_session_duration=float(vals.get("avg_session_duration", 0.0)),
            ))
        rows = sorted(rows, key=lambda r: r.views, reverse=True)
        exact = {normalize_log_path(r.path): r for r in rows}
        noquery: dict[str, AnalyticsRow] = {}
        for row in rows:
            key = normalize_log_path_no_query(row.path)
            existing = noquery.get(key)
            if not existing or row.views > existing.views:
                noquery[key] = row
        for page in pages:
            parsed = urlparse(page.final_url or page.url)
            pkey = normalize_log_path(parsed.path + (("?" + parsed.query) if parsed.query else ""))
            row = exact.get(pkey) or noquery.get(normalize_log_path_no_query(pkey))
            if not row:
                continue
            page.ga4_views = row.views
            page.ga4_users = row.users
            page.ga4_sessions = row.sessions
            page.ga4_engagement_rate = row.engagement_rate
            page.ga4_avg_session_duration = row.avg_session_duration
        general.ga4_status = "ok"
        general.ga4_rows = len(rows)
        general.ga4_total_views = sum(r.views for r in rows)
        general.ga4_total_users = sum(r.users for r in rows)
        general.ga4_total_sessions = sum(r.sessions for r in rows)
        return rows
    except Exception as exc:
        general.ga4_status = "error"
        general.ga4_error = str(exc)[:500]
        analytics_errors.append(general.ga4_error)
        if log_fn:
            log_fn(f"GA4 analizi yapılamadı: {general.ga4_error}", logging.WARNING)
        return []
