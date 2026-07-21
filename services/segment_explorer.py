from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parents[1]
HISTORY_DIR = BASE_DIR / "data" / "history"
HISTORY_DIR.mkdir(parents=True, exist_ok=True)

CHANGE_FIELDS = [
    "status_code", "title", "meta_description", "first_h1", "canonical", "robots_meta", "indexable",
    "word_count_main", "schema_jsonld_count", "schema_microdata_count", "inbound_internal_links",
    "load_time_ms", "render_status", "accessibility_score", "security_privacy_score",
]


def to_dict(obj: Any) -> dict[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if is_dataclass(obj):
        return asdict(obj)
    result: dict[str, Any] = {}
    for key in dir(obj):
        if key.startswith("_"):
            continue
        try:
            value = getattr(obj, key)
        except Exception:
            continue
        if callable(value):
            continue
        result[key] = value
    return result


def snapshot_dict(snapshot: Any) -> dict[str, Any]:
    data = to_dict(snapshot)
    data.setdefault("pages", [])
    data.setdefault("issue_groups", [])
    data.setdefault("report", {})
    data.setdefault("general", {})
    return data


def safe_int(value: Any, default: int = 0) -> int:
    try:
        if value in (None, ""):
            return default
        return int(float(value))
    except Exception:
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, ""):
            return default
        return float(value)
    except Exception:
        return default


def status_bucket(code: Any) -> str:
    value = safe_int(code, 0)
    if value <= 0:
        return "unknown"
    if 200 <= value < 300:
        return "2xx"
    if 300 <= value < 400:
        return "3xx"
    if 400 <= value < 500:
        return "4xx"
    if value >= 500:
        return "5xx"
    return "other"


def url_key(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    try:
        parsed = urlparse(url)
        scheme = parsed.scheme.lower() or "https"
        host = (parsed.netloc or parsed.hostname or "").lower()
        path = parsed.path or "/"
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{scheme}://{host}{path}{query}".rstrip("?")
    except Exception:
        return url


def page_url(page: dict[str, Any]) -> str:
    return str(page.get("final_url") or page.get("url") or "")


def first_directory(url: str) -> str:
    try:
        parts = [p for p in (urlparse(url).path or "/").split("/") if p]
        return "/" + parts[0] if parts else "/"
    except Exception:
        return "/"


def second_directory(url: str) -> str:
    try:
        parts = [p for p in (urlparse(url).path or "/").split("/") if p]
        if len(parts) >= 2:
            return "/" + "/".join(parts[:2])
        return "/" + parts[0] if parts else "/"
    except Exception:
        return "/"


def page_type(page: dict[str, Any]) -> str:
    url = page_url(page).lower()
    ctype = str(page.get("content_type") or "").lower()
    if "pdf" in ctype or url.endswith(".pdf"):
        return "pdf"
    if any(x in url for x in ["/tag/", "?tag=", "/etiket/"]):
        return "tag"
    if any(x in url for x in ["/category/", "/kategori/", "/blog/", "/haber/"]):
        return "listing/article"
    if page.get("article_found") or page.get("joomla_detected"):
        return "article"
    if page.get("form_inputs"):
        return "form"
    return "html"


def issue_url_index(issue_groups: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    idx: dict[str, dict[str, Any]] = defaultdict(lambda: {"count": 0, "severities": Counter(), "sections": Counter(), "codes": Counter()})
    for group in issue_groups or []:
        severity = str(group.get("severity") or "notice")
        section = str(group.get("section") or "-")
        code = str(group.get("code") or "-")
        rows = group.get("rows") or []
        for row in rows:
            if not isinstance(row, dict):
                continue
            raw_url = row.get("URL") or row.get("url") or row.get("Final URL") or row.get("final_url") or row.get("SOURCE") or row.get("source")
            if not raw_url:
                continue
            key = url_key(str(raw_url))
            idx[key]["count"] += 1
            idx[key]["severities"][severity] += 1
            idx[key]["sections"][section] += 1
            idx[key]["codes"][code] += 1
    return idx


def normalize_manual_segments(project: dict[str, Any] | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for i, item in enumerate((project or {}).get("segments") or []):
        if not isinstance(item, dict):
            continue
        value = str(item.get("value") or item.get("pattern") or item.get("name") or "").strip()
        if not value:
            continue
        sid = str(item.get("id") or item.get("name") or f"manual-{i+1}").strip().lower()
        sid = re.sub(r"[^a-z0-9_-]+", "-", sid).strip("-") or f"manual-{i+1}"
        rows.append({
            "id": f"manual:{sid}",
            "name": str(item.get("name") or value),
            "mode": str(item.get("mode") or "contains").lower(),
            "value": value,
            "source": "manual",
            "note": str(item.get("note") or ""),
        })
    return rows[:200]


def segment_matches(segment: dict[str, Any], page: dict[str, Any]) -> bool:
    url = page_url(page)
    path = urlparse(url).path if url else ""
    mode = str(segment.get("mode") or "contains").lower()
    value = str(segment.get("value") or "")
    target = url if mode not in {"path_contains", "path_prefix"} else path
    try:
        if mode in {"all", "*"}:
            return True
        if mode in {"contains", "path_contains"}:
            return value.lower() in target.lower()
        if mode in {"prefix", "path_prefix"}:
            return target.lower().startswith(value.lower())
        if mode == "regex":
            return re.search(value, target, flags=re.I) is not None
        if mode == "equals":
            return target.rstrip("/").lower() == value.rstrip("/").lower()
        if mode == "status_class":
            return status_bucket(page.get("status_code")) == value
        if mode == "indexable":
            want = value.lower() in {"1", "true", "yes", "indexable"}
            got = str(page.get("indexable") or "").lower() in {"yes", "true", "indexable", "index"}
            return got == want
        if mode == "depth_lte":
            return safe_int(page.get("depth"), 99) <= safe_int(value, 0)
        if mode == "depth_gte":
            return safe_int(page.get("depth"), 0) >= safe_int(value, 0)
    except Exception:
        return False
    return False


def auto_segments(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    segments: list[dict[str, Any]] = [
        {"id": "auto:all", "name": "Tüm sayfalar", "mode": "all", "value": "", "source": "auto", "note": "Tüm crawled URL seti"},
        {"id": "auto:indexable", "name": "Indexlenebilir", "mode": "indexable", "value": "true", "source": "auto", "note": "200 + noindex dışı sayfalar"},
        {"id": "auto:noindex", "name": "Noindex / index dışı", "mode": "indexable", "value": "false", "source": "auto", "note": "Indexlenebilir olmayan sayfalar"},
    ]
    for bucket in ["2xx", "3xx", "4xx", "5xx", "unknown"]:
        if any(status_bucket(p.get("status_code")) == bucket for p in pages):
            segments.append({"id": f"auto:status:{bucket}", "name": f"HTTP {bucket}", "mode": "status_class", "value": bucket, "source": "auto", "note": "HTTP durum sınıfı"})
    segments.extend([
        {"id": "auto:depth:0-1", "name": "Derinlik 0-1", "mode": "depth_lte", "value": "1", "source": "auto", "note": "Ana sayfaya yakın URL'ler"},
        {"id": "auto:depth:4plus", "name": "Derinlik 4+", "mode": "depth_gte", "value": "4", "source": "auto", "note": "Tıklama derinliği yüksek URL'ler"},
    ])
    dirs = Counter(first_directory(page_url(p)) for p in pages)
    for directory, count in dirs.most_common(30):
        if directory == "/" or count < 2:
            continue
        sid = re.sub(r"[^a-z0-9]+", "-", directory.strip("/").lower()).strip("-")
        segments.append({"id": f"auto:dir:{sid}", "name": f"Dizin: {directory}", "mode": "path_prefix", "value": directory, "source": "auto", "note": f"{count} URL"})
    types = Counter(page_type(p) for p in pages)
    for typ, count in types.most_common(12):
        if count < 2:
            continue
        segments.append({"id": f"auto:type:{typ}", "name": f"Tip: {typ}", "mode": "computed_type", "value": typ, "source": "auto", "note": f"{count} URL"})
    return segments[:80]


def page_matches_segment(segment: dict[str, Any], page: dict[str, Any]) -> bool:
    if segment.get("mode") == "computed_type":
        return page_type(page) == segment.get("value")
    return segment_matches(segment, page)


def summarize_segment(segment: dict[str, Any], pages: list[dict[str, Any]], url_issue_idx: dict[str, dict[str, Any]]) -> dict[str, Any]:
    matched = [p for p in pages if page_matches_segment(segment, p)]
    if not matched:
        return {**segment, "page_count": 0, "health_hint": 100, "errors": 0, "warnings": 0, "notices": 0, "avg_depth": 0, "avg_words": 0, "indexable": 0, "non_2xx": 0, "top_issue_code": ""}
    severity = Counter()
    code_counter = Counter()
    indexable = 0
    non_2xx = 0
    for p in matched:
        uidx = url_issue_idx.get(url_key(page_url(p)), {})
        severity.update(uidx.get("severities") or {})
        code_counter.update(uidx.get("codes") or {})
        if str(p.get("indexable") or "").lower() in {"yes", "true", "indexable", "index"}:
            indexable += 1
        if status_bucket(p.get("status_code")) != "2xx":
            non_2xx += 1
    errors = int(severity.get("error", 0))
    warnings = int(severity.get("warning", 0))
    notices = int(severity.get("notice", 0))
    health_hint = max(0, min(100, 100 - errors * 8 - warnings * 3 - notices - non_2xx * 2))
    avg_depth = sum(safe_int(p.get("depth"), 0) for p in matched) / max(1, len(matched))
    avg_words = sum(safe_int(p.get("word_count_main"), 0) for p in matched) / max(1, len(matched))
    return {
        **segment,
        "page_count": len(matched),
        "health_hint": round(health_hint, 1),
        "errors": errors,
        "warnings": warnings,
        "notices": notices,
        "avg_depth": round(avg_depth, 2),
        "avg_words": round(avg_words, 1),
        "indexable": indexable,
        "non_2xx": non_2xx,
        "top_issue_code": code_counter.most_common(1)[0][0] if code_counter else "",
    }


def build_segment_summary(snapshot: Any, project: dict[str, Any] | None = None) -> dict[str, Any]:
    data = snapshot_dict(snapshot)
    pages = [p for p in data.get("pages") or [] if isinstance(p, dict)]
    issue_groups = [g for g in data.get("issue_groups") or [] if isinstance(g, dict)]
    idx = issue_url_index(issue_groups)
    segments = normalize_manual_segments(project) + auto_segments(pages)
    summaries = [summarize_segment(s, pages, idx) for s in segments]
    summaries = [s for s in summaries if s.get("page_count", 0) > 0 or s.get("source") == "manual"]
    summaries.sort(key=lambda s: (s.get("source") != "manual", -safe_int(s.get("page_count")), str(s.get("name"))))
    facets = build_facets(pages, idx)
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "profile": "Stage 13 Segment Explorer: manuel segment + otomatik dizin/status/depth kırılımı.",
        "manual_segment_count": sum(1 for s in summaries if s.get("source") == "manual"),
        "auto_segment_count": sum(1 for s in summaries if s.get("source") == "auto"),
        "segment_count": len(summaries),
        "segments": summaries[:200],
        "facets": facets,
    }


def build_facets(pages: list[dict[str, Any]], idx: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    idx = idx or {}
    status = Counter(status_bucket(p.get("status_code")) for p in pages)
    depth = Counter("4+" if safe_int(p.get("depth"), 0) >= 4 else str(safe_int(p.get("depth"), 0)) for p in pages)
    indexable = Counter("indexable" if str(p.get("indexable") or "").lower() in {"yes", "true", "indexable", "index"} else "not_indexable" for p in pages)
    directories = Counter(first_directory(page_url(p)) for p in pages)
    types = Counter(page_type(p) for p in pages)
    issue_sev = Counter()
    for p in pages:
        issue_sev.update((idx.get(url_key(page_url(p))) or {}).get("severities") or {})
    return {
        "status": dict(status.most_common()),
        "depth": dict(depth.most_common()),
        "indexability": dict(indexable.most_common()),
        "directories": dict(directories.most_common(30)),
        "types": dict(types.most_common(20)),
        "issue_severity": dict(issue_sev.most_common()),
    }


def build_page_explorer(snapshot: Any, project: dict[str, Any] | None = None, filters: dict[str, Any] | None = None, limit: int = 500) -> dict[str, Any]:
    data = snapshot_dict(snapshot)
    pages = [p for p in data.get("pages") or [] if isinstance(p, dict)]
    groups = [g for g in data.get("issue_groups") or [] if isinstance(g, dict)]
    idx = issue_url_index(groups)
    filters = filters or {}
    segment_id = str(filters.get("segment_id") or "")
    all_segments = normalize_manual_segments(project) + auto_segments(pages)
    selected_segment = next((s for s in all_segments if s.get("id") == segment_id), None)
    rows: list[dict[str, Any]] = []
    q = str(filters.get("q") or "").lower().strip()
    status_filter = str(filters.get("status") or "").lower().strip()
    index_filter = str(filters.get("indexability") or "").lower().strip()
    issue_filter = str(filters.get("issue_severity") or "").lower().strip()
    min_words = safe_int(filters.get("min_words"), -1)
    max_depth = safe_int(filters.get("max_depth"), -1)
    for p in pages:
        url = page_url(p)
        if selected_segment and not page_matches_segment(selected_segment, p):
            continue
        if q and q not in url.lower() and q not in str(p.get("title") or "").lower() and q not in str(p.get("first_h1") or "").lower():
            continue
        if status_filter and status_filter != status_bucket(p.get("status_code")):
            continue
        is_indexable = str(p.get("indexable") or "").lower() in {"yes", "true", "indexable", "index"}
        if index_filter == "indexable" and not is_indexable:
            continue
        if index_filter == "not_indexable" and is_indexable:
            continue
        issue_meta = idx.get(url_key(url), {})
        severities = issue_meta.get("severities") or Counter()
        if issue_filter and not severities.get(issue_filter):
            continue
        if min_words >= 0 and safe_int(p.get("word_count_main"), 0) < min_words:
            continue
        if max_depth >= 0 and safe_int(p.get("depth"), 0) > max_depth:
            continue
        rows.append({
            "url": url,
            "status_code": p.get("status_code"),
            "status_class": status_bucket(p.get("status_code")),
            "depth": p.get("depth"),
            "indexable": "yes" if is_indexable else "no",
            "title": p.get("title") or "",
            "title_length": p.get("title_length") or 0,
            "meta_description_length": p.get("meta_description_length") or 0,
            "h1_count": p.get("h1_count") or 0,
            "word_count_main": p.get("word_count_main") or 0,
            "inbound_internal_links": p.get("inbound_internal_links") or 0,
            "schema_count": safe_int(p.get("schema_jsonld_count")) + safe_int(p.get("schema_microdata_count")),
            "render_status": p.get("render_status") or "not_run",
            "a11y_score": p.get("accessibility_score"),
            "security_score": p.get("security_privacy_score"),
            "issue_count": issue_meta.get("count", 0),
            "error_count": (issue_meta.get("severities") or {}).get("error", 0),
            "warning_count": (issue_meta.get("severities") or {}).get("warning", 0),
            "notice_count": (issue_meta.get("severities") or {}).get("notice", 0),
            "top_issue": (issue_meta.get("codes") or Counter()).most_common(1)[0][0] if (issue_meta.get("codes") or Counter()) else "",
            "directory": first_directory(url),
            "page_type": page_type(p),
        })
    sort_key = str(filters.get("sort") or "issue_count").lower()
    reverse = str(filters.get("order") or "desc").lower() != "asc"
    if rows:
        rows.sort(key=lambda r: (r.get(sort_key) is None, r.get(sort_key) if isinstance(r.get(sort_key), (int, float)) else str(r.get(sort_key) or "")), reverse=reverse)
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_rows": len(rows),
        "returned_rows": min(len(rows), limit),
        "filters": filters,
        "rows": rows[:limit],
        "facets": build_facets(pages, idx),
        "segments": build_segment_summary(data, project).get("segments", []),
    }


def domain_key(domain: str) -> str:
    raw = (domain or "site").strip().lower()
    raw = re.sub(r"^https?://", "", raw)
    raw = re.sub(r"[^a-z0-9._-]+", "-", raw).strip("-._")
    return raw[:90] or "site"


def list_history_files(domain: str, limit: int = 30) -> list[dict[str, Any]]:
    prefix = domain_key(domain)
    files = sorted(HISTORY_DIR.glob(f"{prefix}_*.json"))[-limit:]
    rows: list[dict[str, Any]] = []
    for path in reversed(files):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        report = data.get("report") or {}
        general = data.get("general") or {}
        rows.append({
            "file": path.name,
            "finished_at": data.get("finished_at", ""),
            "health_score": report.get("health_score"),
            "errors": report.get("errors"),
            "warnings": report.get("warnings"),
            "notices": report.get("notices"),
            "crawl_url_count": general.get("crawl_url_count", 0),
            "html_page_count": general.get("html_page_count", 0),
        })
    return rows


def load_history_snapshot(domain: str, previous_file: str | None = None, exclude_finished_at: str | None = None) -> dict[str, Any] | None:
    files = list_history_files(domain, limit=50)
    if previous_file:
        safe_name = Path(previous_file).name
        path = HISTORY_DIR / safe_name
        if path.exists() and path.name in {row["file"] for row in files}:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if exclude_finished_at and data.get("finished_at") == exclude_finished_at:
                    return None
                return data
            except Exception:
                return None
    for row in files:
        try:
            data = json.loads((HISTORY_DIR / row["file"]).read_text(encoding="utf-8"))
        except Exception:
            continue
        if exclude_finished_at and data.get("finished_at") == exclude_finished_at:
            continue
        return data
    return None


def changed_values(prev: dict[str, Any], cur: dict[str, Any]) -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []
    for field in CHANGE_FIELDS:
        before = prev.get(field)
        after = cur.get(field)
        if str(before) != str(after):
            changes.append({"field": field, "before": before, "after": after})
    return changes


def issue_code_counts(groups: list[dict[str, Any]]) -> dict[str, int]:
    return {str(g.get("code")): safe_int(g.get("count"), 0) for g in groups or [] if g.get("code")}


def compare_snapshots(current: Any, previous: Any | None = None, previous_file: str | None = None, project: dict[str, Any] | None = None) -> dict[str, Any]:
    cur = snapshot_dict(current)
    if previous is None:
        previous = load_history_snapshot(cur.get("domain") or cur.get("general", {}).get("final_url") or "", previous_file, cur.get("finished_at"))
    if not previous:
        return {"has_previous": False, "message": "Karşılaştırılacak geçmiş snapshot bulunamadı.", "page_added": 0, "page_removed": 0, "page_changed": 0, "issue_deltas": [], "page_changes": [], "segment_deltas": []}
    prev = snapshot_dict(previous)
    cur_pages = {url_key(page_url(p)): p for p in cur.get("pages") or [] if isinstance(p, dict) and page_url(p)}
    prev_pages = {url_key(page_url(p)): p for p in prev.get("pages") or [] if isinstance(p, dict) and page_url(p)}
    added = sorted(set(cur_pages) - set(prev_pages))
    removed = sorted(set(prev_pages) - set(cur_pages))
    common = sorted(set(cur_pages) & set(prev_pages))
    page_changes = []
    for key in common:
        changes = changed_values(prev_pages[key], cur_pages[key])
        if changes:
            page_changes.append({
                "url": page_url(cur_pages[key]),
                "change_count": len(changes),
                "changes": changes[:12],
                "status_before": prev_pages[key].get("status_code"),
                "status_after": cur_pages[key].get("status_code"),
                "title_before": prev_pages[key].get("title", ""),
                "title_after": cur_pages[key].get("title", ""),
            })
    cur_counts = issue_code_counts(cur.get("issue_groups") or [])
    prev_counts = issue_code_counts(prev.get("issue_groups") or [])
    issue_deltas = []
    for code in sorted(set(cur_counts) | set(prev_counts)):
        before = prev_counts.get(code, 0)
        after = cur_counts.get(code, 0)
        if before != after:
            issue_deltas.append({"code": code, "before": before, "after": after, "delta": after - before})
    issue_deltas.sort(key=lambda r: abs(r["delta"]), reverse=True)
    cur_segments = {s.get("id"): s for s in build_segment_summary(cur, project).get("segments", [])}
    prev_segments = {s.get("id"): s for s in build_segment_summary(prev, project).get("segments", [])}
    segment_deltas = []
    for sid in sorted(set(cur_segments) | set(prev_segments)):
        c = cur_segments.get(sid, {})
        p = prev_segments.get(sid, {})
        page_delta = safe_int(c.get("page_count"), 0) - safe_int(p.get("page_count"), 0)
        err_delta = safe_int(c.get("errors"), 0) - safe_int(p.get("errors"), 0)
        warn_delta = safe_int(c.get("warnings"), 0) - safe_int(p.get("warnings"), 0)
        if page_delta or err_delta or warn_delta:
            segment_deltas.append({
                "segment_id": sid,
                "name": c.get("name") or p.get("name") or sid,
                "pages_before": p.get("page_count", 0),
                "pages_after": c.get("page_count", 0),
                "page_delta": page_delta,
                "errors_before": p.get("errors", 0),
                "errors_after": c.get("errors", 0),
                "error_delta": err_delta,
                "warning_delta": warn_delta,
            })
    segment_deltas.sort(key=lambda r: (abs(r["error_delta"]), abs(r["warning_delta"]), abs(r["page_delta"])), reverse=True)
    return {
        "has_previous": True,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "previous_file": previous_file or "auto",
        "previous_finished_at": prev.get("finished_at", ""),
        "current_finished_at": cur.get("finished_at", ""),
        "health_score_before": (prev.get("report") or {}).get("health_score"),
        "health_score_after": (cur.get("report") or {}).get("health_score"),
        "page_added": len(added),
        "page_removed": len(removed),
        "page_changed": len(page_changes),
        "added_urls": added[:200],
        "removed_urls": removed[:200],
        "page_changes": page_changes[:500],
        "issue_deltas": issue_deltas[:200],
        "segment_deltas": segment_deltas[:200],
    }


def build_stage13_report(snapshot: Any, project: dict[str, Any] | None = None) -> dict[str, Any]:
    data = snapshot_dict(snapshot)
    return {
        "segment_explorer": build_segment_summary(data, project),
        "page_explorer": build_page_explorer(data, project, {}, 200),
        "crawl_comparison_v2": compare_snapshots(data, None, None, project),
        "history_files": list_history_files(data.get("domain") or data.get("general", {}).get("final_url") or "", 30),
    }
