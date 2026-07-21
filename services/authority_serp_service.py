from __future__ import annotations

import csv
import gzip
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse, urljoin, urlunparse

from core.audit_models import BacklinkRow, GeneralSummary, IssueGroup, PageResult, SerpRankRow
from services.analytics_log_service import normalize_log_path_no_query
from services.authority_providers import fetch_backlink_provider, fetch_serp_provider
from services.url_safety import _normalize_hostname

AUTHORITY_SERP_MAX_CSV_ROWS = 250000


def first_present(row: dict[str, Any], names: list[str], default: str = "") -> str:
    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    for name in names:
        if name.lower() in lowered and lowered[name.lower()] not in (None, ""):
            return str(lowered[name.lower()]).strip()
    return default


def parse_float_any(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(str(value).replace("%", "").replace(",", ".").strip())
    except Exception:
        return default


def parse_int_any(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(str(value).replace(",", ".").strip()))
    except Exception:
        return default


def normalize_import_url(value: str, base_url: str = "") -> str:
    raw = (value or "").strip()
    if not raw:
        return ""
    if base_url and raw.startswith("/"):
        raw = urljoin(base_url, raw)
    parsed = urlparse(raw)
    if not parsed.scheme and not parsed.netloc and base_url:
        raw = urljoin(base_url.rstrip("/") + "/", raw)
        parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "/", "", parsed.query, ""))


def same_domain_url(url: str, root_url: str) -> bool:
    u = urlparse(url)
    r = urlparse(root_url)
    return bool(u.netloc and r.netloc and _normalize_hostname(u.hostname or "") == _normalize_hostname(r.hostname or ""))


def normalized_base_path_url(url: str) -> str:
    parsed = urlparse(url or "")
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, "", parsed.query, ""))


def safe_local_path(value: str) -> str:
    raw = (value or "").strip().strip('"').strip("'")
    if not raw:
        return ""
    if ".." in Path(raw).parts:
        return ""
    return raw


def read_csv_file(path: str, max_rows: int = AUTHORITY_SERP_MAX_CSV_ROWS) -> list[dict[str, Any]]:
    path = safe_local_path(path)
    if not path:
        return []
    p = Path(path)
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"CSV bulunamadı: {path}")
    open_func = gzip.open if p.suffix.lower() == ".gz" else open
    rows: list[dict[str, Any]] = []
    with open_func(p, "rt", encoding="utf-8-sig", errors="replace", newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t") if sample else csv.excel
        except Exception:
            dialect = csv.excel
        reader = csv.DictReader(fh, dialect=dialect)
        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            rows.append(dict(row))
    return rows


def parse_backlink_csv(general: GeneralSummary, pages: list[PageResult], *, backlink_csv_path: str, start_url: str) -> list[BacklinkRow]:
    if not backlink_csv_path:
        general.backlink_status = "disabled"
        general.backlink_error = "Backlink CSV yolu yok."
        return []
    raw_rows = read_csv_file(backlink_csv_path)
    parsed: list[BacklinkRow] = []
    root = general.final_url or start_url
    for row in raw_rows:
        source = first_present(row, ["source_url", "source", "referring_page", "referring_url", "from", "url_from", "kaynak_url"])
        target = first_present(row, ["target_url", "target", "destination", "linked_url", "url_to", "to", "landing_page", "sayfa_url"])
        if not target:
            target = first_present(row, ["url", "page", "path"])
        target = normalize_import_url(target, root)
        if not target or not same_domain_url(target, root):
            continue
        source_domain = _normalize_hostname(urlparse(source).hostname or first_present(row, ["source_domain", "domain", "referring_domain"]))
        follow_raw = first_present(row, ["follow", "dofollow", "nofollow", "rel", "link_type"], "follow").lower()
        follow = not ("nofollow" in follow_raw or follow_raw in {"0", "false", "no"})
        status = first_present(row, ["status", "link_status", "lost", "active"], "active").lower()
        if status in {"0", "false", "no"}:
            status = "active"
        if "lost" in status or "deleted" in status or "removed" in status:
            status = "lost"
        authority = parse_float_any(first_present(row, ["authority", "domain_authority", "domain_rating", "dr", "da", "as", "authority_score", "trust_flow"]), 0.0)
        parsed.append(BacklinkRow(
            source_url=source,
            target_url=target,
            source_domain=source_domain,
            target_path=normalize_log_path_no_query(urlparse(target).path or "/"),
            anchor=first_present(row, ["anchor", "anchor_text", "text", "link_text"], ""),
            follow=follow,
            status=status or "active",
            authority=authority,
            first_seen=first_present(row, ["first_seen", "firstseen", "first_found", "date_first_seen"], ""),
            last_seen=first_present(row, ["last_seen", "lastseen", "last_found", "date_last_seen"], ""),
            provider="csv",
        ))
    return parsed


def parse_serp_csv(general: GeneralSummary, pages: list[PageResult], *, serp_csv_path: str, start_url: str, serp_engine: str, serp_country: str, serp_device: str) -> list[SerpRankRow]:
    if not serp_csv_path:
        general.serp_status = "disabled"
        general.serp_error = "SERP/rank CSV yolu yok."
        return []
    raw_rows = read_csv_file(serp_csv_path)
    root = general.final_url or start_url
    parsed: list[SerpRankRow] = []
    for row in raw_rows:
        keyword = first_present(row, ["keyword", "query", "sorgu", "anahtar_kelime"])
        url = first_present(row, ["url", "landing_page", "page", "ranked_url", "target_url"])
        url = normalize_import_url(url, root)
        if not keyword or not url or not same_domain_url(url, root):
            continue
        pos = parse_int_any(first_present(row, ["position", "rank", "sıra", "sira"], "0"), 0)
        if pos <= 0:
            continue
        parsed.append(SerpRankRow(
            keyword=keyword,
            url=url,
            position=pos,
            search_volume=parse_int_any(first_present(row, ["search_volume", "volume", "monthly_searches", "aranma"], "0"), 0),
            engine=(first_present(row, ["engine", "search_engine"], serp_engine) or serp_engine).lower(),
            country=(first_present(row, ["country", "location", "locale"], serp_country) or serp_country).lower(),
            device=(first_present(row, ["device"], serp_device) or serp_device).lower(),
            date=first_present(row, ["date", "checked_at", "created_at"], ""),
            provider="csv",
        ))
    return parsed


def dict_to_backlink_row(row: dict[str, Any], general: GeneralSummary, *, start_url: str, backlink_provider: str) -> Optional[BacklinkRow]:
    root = general.final_url or start_url
    source = str(first_present(row, ["source_url", "source", "referring_page", "referring_url", "url_from", "from"], "") or "")
    target = str(first_present(row, ["target_url", "target", "destination", "linked_url", "url_to", "to", "landing_page", "url"], root) or root)
    target = normalize_import_url(target, root)
    if not target or not same_domain_url(target, root):
        return None
    follow_raw = first_present(row, ["follow", "dofollow", "nofollow", "rel", "link_type"], "follow")
    follow_text = str(follow_raw).strip().lower()
    follow = not ("nofollow" in follow_text or follow_text in {"0", "false", "no"})
    if isinstance(follow_raw, bool):
        follow = bool(follow_raw)
    status = str(first_present(row, ["status", "link_status", "lost", "active"], "active") or "active").strip().lower()
    if status in {"1", "true", "yes"} and str(first_present(row, ["lost"], "")).lower() in {"1", "true", "yes"}:
        status = "lost"
    if "lost" in status or "deleted" in status or "removed" in status:
        status = "lost"
    elif status in {"0", "false", "no", ""}:
        status = "active"
    authority = parse_float_any(first_present(row, ["authority", "domain_authority", "domain_rating", "dr", "da", "as", "authority_score", "trust_flow", "page_ascore"], 0), 0.0)
    provider = str(first_present(row, ["provider"], backlink_provider) or backlink_provider)
    return BacklinkRow(
        source_url=source,
        target_url=target,
        source_domain=_normalize_hostname(urlparse(source).hostname or str(first_present(row, ["source_domain", "domain", "referring_domain"], ""))),
        target_path=normalize_log_path_no_query(urlparse(target).path or "/"),
        anchor=str(first_present(row, ["anchor", "anchor_text", "text", "link_text"], "") or ""),
        follow=follow,
        status=status or "active",
        authority=authority,
        first_seen=str(first_present(row, ["first_seen", "firstseen", "first_found", "date_first_seen"], "") or ""),
        last_seen=str(first_present(row, ["last_seen", "lastseen", "last_found", "date_last_seen"], "") or ""),
        provider=provider,
    )


def dict_to_serp_row(row: dict[str, Any], general: GeneralSummary, *, start_url: str, serp_provider: str, serp_engine: str, serp_country: str, serp_device: str) -> Optional[SerpRankRow]:
    root = general.final_url or start_url
    keyword = str(first_present(row, ["keyword", "query", "sorgu", "anahtar_kelime"], "") or "").strip()
    url = str(first_present(row, ["url", "landing_page", "page", "ranked_url", "target_url", "link"], "") or "")
    url = normalize_import_url(url, root)
    if not keyword or not url or not same_domain_url(url, root):
        return None
    pos = parse_int_any(first_present(row, ["position", "rank", "rank_group", "sıra", "sira"], "0"), 0)
    if pos <= 0:
        return None
    provider = str(first_present(row, ["provider"], serp_provider) or serp_provider)
    return SerpRankRow(
        keyword=keyword,
        url=url,
        position=pos,
        search_volume=parse_int_any(first_present(row, ["search_volume", "volume", "monthly_searches", "aranma"], "0"), 0),
        engine=(str(first_present(row, ["engine", "search_engine"], serp_engine) or serp_engine)).lower(),
        country=(str(first_present(row, ["country", "location", "locale"], serp_country) or serp_country)).lower(),
        device=(str(first_present(row, ["device"], serp_device) or serp_device)).lower(),
        date=str(first_present(row, ["date", "checked_at", "created_at"], "") or ""),
        provider=provider,
    )


def fetch_api_provider_data(worker: Any, general: GeneralSummary) -> None:
    if worker.authority_serp_mode not in {"api", "both"}:
        return
    api_limit = min(max(worker.max_pages * 20, 100), 1000)
    target = general.final_url or worker.start_url
    if worker.backlink_provider not in {"off", "csv"}:
        if not worker.backlink_api_key and worker.backlink_provider != "custom":
            general.backlink_status = "disabled"
            worker.authority_errors.append(f"{worker.backlink_provider} backlink provider seçildi ama API key yok.")
        else:
            try:
                result = fetch_backlink_provider(
                    provider=worker.backlink_provider,
                    api_key=worker.backlink_api_key,
                    target_url=target,
                    limit=api_limit,
                    custom_endpoint=worker.backlink_custom_endpoint,
                )
                converted = []
                for raw in result.rows:
                    row = dict_to_backlink_row(raw, general, start_url=worker.start_url, backlink_provider=worker.backlink_provider)
                    if row:
                        converted.append(row)
                worker.backlink_rows.extend(converted)
                general.backlink_status = "ok" if converted or not result.warnings else "partial"
                general.backlink_rows = len(worker.backlink_rows)
                for warn in result.warnings[:20]:
                    worker.authority_errors.append(warn)
            except Exception as exc:
                general.backlink_status = "error"
                general.backlink_error = str(exc)[:500]
                worker.authority_errors.append(f"{worker.backlink_provider} backlink API: {general.backlink_error}")
    if worker.serp_provider not in {"off", "csv"}:
        if not worker.target_keywords:
            general.serp_status = "disabled"
            worker.authority_errors.append("SERP API için hedef anahtar kelime girilmedi. Rank kontrolü için üstteki Keywords alanını doldurun.")
        elif not worker.serp_api_key and worker.serp_provider != "custom":
            general.serp_status = "disabled"
            worker.authority_errors.append(f"{worker.serp_provider} SERP provider seçildi ama API key yok.")
        else:
            try:
                result = fetch_serp_provider(
                    provider=worker.serp_provider,
                    api_key=worker.serp_api_key,
                    keywords=worker.target_keywords,
                    target_url=target,
                    country=worker.serp_country,
                    device=worker.serp_device,
                    limit_keywords=worker.serp_max_keywords,
                    custom_endpoint=worker.serp_custom_endpoint,
                )
                converted = []
                for raw in result.rows:
                    row = dict_to_serp_row(raw, general, start_url=worker.start_url, serp_provider=worker.serp_provider, serp_engine=worker.serp_engine, serp_country=worker.serp_country, serp_device=worker.serp_device)
                    if row:
                        converted.append(row)
                worker.serp_rows.extend(converted)
                general.serp_status = "ok" if converted or not result.warnings else "partial"
                general.serp_rows = len(worker.serp_rows)
                for warn in result.warnings[:30]:
                    worker.authority_errors.append(warn)
            except Exception as exc:
                general.serp_status = "error"
                general.serp_error = str(exc)[:500]
                worker.authority_errors.append(f"{worker.serp_provider} SERP API: {general.serp_error}")


def apply_authority_serp_analysis(worker: Any, general: GeneralSummary, pages: list[PageResult]) -> None:
    general.authority_serp_mode = worker.authority_serp_mode
    general.authority_serp_enabled = worker.authority_serp_mode != "off"
    general.backlink_provider = worker.backlink_provider
    general.serp_provider = worker.serp_provider
    if worker.authority_serp_mode == "off":
        general.backlink_status = "disabled"
        general.serp_status = "disabled"
        return
    page_by_url: dict[str, PageResult] = {}
    page_by_path: dict[str, PageResult] = {}
    for p in pages:
        final = normalized_base_path_url(p.final_url or p.url)
        page_by_url[final] = p
        page_by_path[normalize_log_path_no_query(urlparse(final).path or "/")] = p
    if worker.authority_serp_mode in {"csv", "both"}:
        try:
            worker.backlink_rows = parse_backlink_csv(general, pages, backlink_csv_path=worker.backlink_csv_path, start_url=worker.start_url) if worker.backlink_csv_path else []
            if worker.backlink_csv_path:
                general.backlink_status = "ok"
                general.backlink_rows = len(worker.backlink_rows)
        except Exception as exc:
            general.backlink_status = "error"
            general.backlink_error = str(exc)[:500]
            worker.authority_errors.append(f"Backlink CSV: {general.backlink_error}")
        try:
            worker.serp_rows = parse_serp_csv(general, pages, serp_csv_path=worker.serp_csv_path, start_url=worker.start_url, serp_engine=worker.serp_engine, serp_country=worker.serp_country, serp_device=worker.serp_device) if worker.serp_csv_path else []
            if worker.serp_csv_path:
                general.serp_status = "ok"
                general.serp_rows = len(worker.serp_rows)
        except Exception as exc:
            general.serp_status = "error"
            general.serp_error = str(exc)[:500]
            worker.authority_errors.append(f"SERP CSV: {general.serp_error}")
    fetch_api_provider_data(worker, general)
    domains_all: set[str] = set()
    authority_values: list[float] = []
    backlinks_by_page: dict[str, list[BacklinkRow]] = defaultdict(list)
    for row in worker.backlink_rows:
        key = normalized_base_path_url(row.target_url)
        page = page_by_url.get(key) or page_by_path.get(row.target_path)
        if not page:
            continue
        backlinks_by_page[page.final_url or page.url].append(row)
        if row.source_domain:
            domains_all.add(row.source_domain)
        if row.authority > 0:
            authority_values.append(row.authority)
    for page in pages:
        rows = backlinks_by_page.get(page.final_url or page.url, [])
        if not rows:
            continue
        domains = {r.source_domain for r in rows if r.source_domain}
        page.backlink_count = len(rows)
        page.referring_domains = len(domains)
        page.backlink_follow_count = sum(1 for r in rows if r.follow)
        page.backlink_nofollow_count = sum(1 for r in rows if not r.follow)
        page.backlink_lost_count = sum(1 for r in rows if r.status == "lost")
        vals = [r.authority for r in rows if r.authority > 0]
        page.backlink_authority_avg = round(sum(vals) / len(vals), 2) if vals else 0.0
        anchors = []
        for r in rows:
            a = (r.anchor or "").strip()
            if a and a not in anchors:
                anchors.append(a)
            if len(anchors) >= 5:
                break
        page.backlink_anchor_sample = " | ".join(anchors)
    general.backlink_total_links = len(worker.backlink_rows)
    general.backlink_referring_domains = len(domains_all)
    general.backlink_follow_links = sum(1 for r in worker.backlink_rows if r.follow)
    general.backlink_nofollow_links = sum(1 for r in worker.backlink_rows if not r.follow)
    general.backlink_lost_links = sum(1 for r in worker.backlink_rows if r.status == "lost")
    general.backlink_avg_authority = round(sum(authority_values) / len(authority_values), 2) if authority_values else 0.0
    general.backlink_pages_with_data = sum(1 for p in pages if p.backlink_count > 0)
    general.backlink_orphan_pages = sum(1 for p in pages if p.status_code and p.status_code < 400 and p.indexable == "indexable" and p.depth <= 3 and p.backlink_count == 0)
    serp_by_page: dict[str, list[SerpRankRow]] = defaultdict(list)
    serp_by_keyword: dict[str, list[SerpRankRow]] = defaultdict(list)
    for row in worker.serp_rows:
        key = normalized_base_path_url(row.url)
        page = page_by_url.get(key) or page_by_path.get(normalize_log_path_no_query(urlparse(key).path or "/"))
        if not page:
            continue
        serp_by_page[page.final_url or page.url].append(row)
        serp_by_keyword[row.keyword.lower()].append(row)
    cannibal_keywords = {kw for kw, rows in serp_by_keyword.items() if len({normalized_base_path_url(r.url) for r in rows}) > 1}
    for page in pages:
        rows = serp_by_page.get(page.final_url or page.url, [])
        if not rows:
            continue
        positions = [r.position for r in rows if r.position > 0]
        rows_sorted = sorted(rows, key=lambda r: r.position)
        page.serp_keyword_count = len({r.keyword.lower() for r in rows})
        page.serp_best_position = min(positions) if positions else 0
        page.serp_avg_position = round(sum(positions) / len(positions), 2) if positions else 0.0
        page.serp_top_keyword = rows_sorted[0].keyword if rows_sorted else ""
        page.serp_search_volume_total = sum(r.search_volume for r in rows)
        page.serp_cannibalization_risk = any(r.keyword.lower() in cannibal_keywords for r in rows)
    serp_positions = [r.position for r in worker.serp_rows if r.position > 0]
    general.serp_keywords_checked = len({r.keyword.lower() for r in worker.serp_rows})
    general.serp_top3_count = sum(1 for r in worker.serp_rows if 1 <= r.position <= 3)
    general.serp_top10_count = sum(1 for r in worker.serp_rows if 1 <= r.position <= 10)
    general.serp_top100_count = sum(1 for r in worker.serp_rows if 1 <= r.position <= 100)
    general.serp_avg_position = round(sum(serp_positions) / len(serp_positions), 2) if serp_positions else 0.0
    if worker.target_keywords:
        ranked = {r.keyword.strip().lower() for r in worker.serp_rows}
        general.serp_no_rank_keywords = sum(1 for kw in worker.target_keywords if kw not in ranked)
    general.serp_cannibalized_keywords = len(cannibal_keywords)


def build_authority_serp_issue_groups(worker: Any, general: GeneralSummary, pages: list[PageResult]) -> list[IssueGroup]:
    groups: list[IssueGroup] = []
    if worker.authority_serp_mode == "off":
        return groups
    if worker.authority_errors:
        groups.append(IssueGroup(
            "authority_serp_integration_errors", "notice", "General", "Authority / SERP", "Backlink / SERP entegrasyon uyarıları",
            "Harici otorite ve sıralama verisi teknik SEO bulgularının önceliğini belirlemek için kullanılır; bağlantı olmazsa yorumlama eksik kalır.",
            "CSV dosya yollarını, provider seçimini ve API key alanlarını kontrol edin. Ücretli provider adaptörleri için sonraki alt aşamada JSON endpoint bağlayın.",
            len(worker.authority_errors), ["Kaynak", "Hata"], [{"Kaynak": "Authority/SERP", "Hata": e} for e in worker.authority_errors[:20]], worker.authority_errors[0]
        ))
    backlink_rows = [{"URL": p.final_url or p.url, "Depth": p.depth, "Backlinks": p.backlink_count, "Ref Domains": p.referring_domains, "Indexable": p.indexable, "Title": p.title or "-"} for p in pages if p.status_code and p.status_code < 400 and p.indexable == "indexable" and p.depth <= 3 and p.backlink_count == 0][:200]
    if backlink_rows and (worker.backlink_rows or worker.backlink_csv_path):
        groups.append(IssueGroup(
            "backlink_important_pages_without_links", "notice", "SEO", "Authority / Backlinks", "Önemli sayfalarda backlink verisi yok",
            "Derinliği düşük, indekslenebilir sayfalar dış otorite almıyorsa rekabetçi sorgularda güçsüz kalabilir.",
            "Bu sayfaları iç link, kaynakça, dijital PR, kurumsal referanslar ve doğal bağlantı kazanımı açısından önceliklendirin.",
            len(backlink_rows), ["URL", "Depth", "Backlinks", "Ref Domains", "Indexable", "Title"], backlink_rows, backlink_rows[0].get("URL", "")
        ))
    nofollow_rows = [{"URL": p.final_url or p.url, "Backlinks": p.backlink_count, "Nofollow": p.backlink_nofollow_count, "Follow": p.backlink_follow_count, "Anchors": p.backlink_anchor_sample or "-"} for p in pages if p.backlink_count > 0 and p.backlink_follow_count == 0][:100]
    if nofollow_rows:
        groups.append(IssueGroup(
            "backlink_nofollow_only_pages", "notice", "SEO", "Authority / Backlinks", "Sadece nofollow backlink alan sayfalar",
            "Nofollow bağlantılar görünürlük ve keşif sağlayabilir; ancak otorite sinyali açısından follow bağlantılara göre daha sınırlı yorumlanır.",
            "Kaynak/kurumsal sayfalarda doğal follow bağlantı kazanımı ve güçlü iç link desteği planlayın.",
            len(nofollow_rows), ["URL", "Backlinks", "Nofollow", "Follow", "Anchors"], nofollow_rows, nofollow_rows[0].get("URL", "")
        ))
    lost_rows = [{"URL": p.final_url or p.url, "Lost": p.backlink_lost_count, "Backlinks": p.backlink_count, "Ref Domains": p.referring_domains} for p in pages if p.backlink_lost_count > 0][:100]
    if lost_rows:
        groups.append(IssueGroup(
            "backlink_lost_links", "warning", "SEO", "Authority / Backlinks", "Kaybedilmiş backlink sinyali",
            "Kaybedilen bağlantılar özellikle yüksek otoriteli kaynaklardan geliyorsa sıralama ve keşif performansını etkileyebilir.",
            "Kaynak URL'leri kontrol edin; 404/redirect/canonical değişimi varsa düzeltin, mümkünse bağlantı veren kaynakla güncelleme sağlayın.",
            len(lost_rows), ["URL", "Lost", "Backlinks", "Ref Domains"], lost_rows, lost_rows[0].get("URL", "")
        ))
    traffic_problem_rows = [{"URL": p.final_url or p.url, "Keyword": p.serp_top_keyword, "Best Pos": p.serp_best_position, "Status": p.status_code, "Indexable": p.indexable, "Title": p.title or "-"} for p in pages if p.serp_best_position and p.serp_best_position <= 20 and ((p.status_code or 200) >= 400 or p.indexable != "indexable" or not p.title)][:100]
    if traffic_problem_rows:
        groups.append(IssueGroup(
            "serp_ranked_pages_with_technical_issues", "warning", "SEO", "Rank Tracking", "Sıralama alan ama teknik sorunu olan sayfalar",
            "SERP'te görünür olan sayfalardaki indexability, status veya title hataları doğrudan trafik kaybı yaratabilir.",
            "Önce ilk 20 içinde görünen sorunlu URL'lerin status, canonical, robots, title ve içerik problemlerini düzeltin.",
            len(traffic_problem_rows), ["URL", "Keyword", "Best Pos", "Status", "Indexable", "Title"], traffic_problem_rows, traffic_problem_rows[0].get("URL", "")
        ))
    cannibal_rows = [{"URL": p.final_url or p.url, "Top Keyword": p.serp_top_keyword, "Best Pos": p.serp_best_position, "Keyword Count": p.serp_keyword_count} for p in pages if p.serp_cannibalization_risk][:100]
    if cannibal_rows:
        groups.append(IssueGroup(
            "serp_keyword_cannibalization", "warning", "SEO", "Rank Tracking", "SERP keyword cannibalization riski",
            "Aynı sorguda birden fazla URL sıralanıyorsa Google hangi sayfayı öne çıkaracağını net anlayamayabilir.",
            "Hedef anahtar kelimeye göre tekil ana sayfayı belirleyin; title/H1/canonical/iç link anchorlarını bu niyete göre ayrıştırın.",
            len(cannibal_rows), ["URL", "Top Keyword", "Best Pos", "Keyword Count"], cannibal_rows, cannibal_rows[0].get("URL", "")
        ))
    if general.serp_no_rank_keywords > 0:
        wanted = set(worker.target_keywords)
        ranked = {r.keyword.strip().lower() for r in worker.serp_rows}
        missing = sorted(wanted - ranked)[:100]
        groups.append(IssueGroup(
            "serp_no_rank_for_target_keywords", "notice", "SEO", "Rank Tracking", "Hedef kelimelerde rank verisi yok",
            "Hedeflenen sorgularda ilk 100 rank verisi yoksa içerik niyeti, otorite veya teknik index sinyalleri zayıf olabilir.",
            "Bu kelimeler için hedef sayfa eşleştirmesi, içerik kapsamı, heading/title niyeti ve iç link anchorlarını yeniden değerlendirin.",
            len(missing), ["Keyword"], [{"Keyword": kw} for kw in missing], missing[0] if missing else ""
        ))
    return groups
