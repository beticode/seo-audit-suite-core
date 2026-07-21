from __future__ import annotations

import csv
import io
import json
import re
import uuid
from collections import Counter, defaultdict
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def safe_slug(value: str, fallback: str = "report-pack") -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9\-_]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value[:90] or fallback


def to_dict(obj: Any) -> dict[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if is_dataclass(obj):
        return asdict(obj)
    out: dict[str, Any] = {}
    for key in dir(obj):
        if key.startswith("_"):
            continue
        try:
            value = getattr(obj, key)
        except Exception:
            continue
        if callable(value):
            continue
        out[key] = value
    return out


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


def first_non_empty(*values: Any) -> str:
    for value in values:
        if value not in (None, ""):
            return str(value)
    return ""


def domain_from_snapshot(snapshot: dict[str, Any]) -> str:
    domain = str(snapshot.get("domain") or "").strip()
    if domain:
        return domain
    general = snapshot.get("general") or {}
    url = general.get("final_url") or general.get("start_url") or ""
    try:
        return urlparse(url).netloc or url
    except Exception:
        return url


def snapshot_title(snapshot: dict[str, Any], meta: dict[str, Any] | None = None) -> str:
    meta = meta or {}
    return first_non_empty(meta.get("label"), meta.get("name"), domain_from_snapshot(snapshot), meta.get("job_id"), "Audit")


def normalize_snapshot(raw: Any, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    data = to_dict(raw)
    data.setdefault("general", {})
    data.setdefault("report", {})
    data.setdefault("pages", [])
    data.setdefault("issue_groups", [])
    data.setdefault("links", [])
    data.setdefault("images", [])
    data.setdefault("pagespeed_metrics", [])
    data.setdefault("pagespeed_opportunities", [])
    data.setdefault("log_rows", [])
    data.setdefault("analytics_rows", [])
    data.setdefault("backlink_rows", [])
    data.setdefault("serp_rows", [])
    data["_pack_meta"] = dict(meta or {})
    data["_pack_label"] = snapshot_title(data, meta)
    return data


def issue_weight(severity: str) -> int:
    return {"error": 100, "warning": 60, "notice": 25}.get((severity or "").lower(), 10)


def priority_bucket(score: float) -> str:
    if score >= 900:
        return "P0"
    if score >= 450:
        return "P1"
    if score >= 180:
        return "P2"
    return "P3"


def owner_for_issue(issue: dict[str, Any]) -> str:
    section = str(issue.get("section") or "").lower()
    category = str(issue.get("category") or "").lower()
    code = str(issue.get("code") or "").lower()
    if any(x in section + category + code for x in ["content", "source", "e-e-a-t", "trust", "semantic", "freshness", "image seo", "schema"]):
        return "Content / SEO"
    if any(x in section + category + code for x in ["security", "privacy", "consent", "server", "cache", "render", "dom", "accessibility", "pagespeed", "links", "canonical", "indexing", "status"]):
        return "Developer"
    return "SEO Lead"


def issue_samples(issue: dict[str, Any], limit: int = 4) -> list[str]:
    rows = issue.get("rows") or []
    out: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        url = first_non_empty(row.get("URL"), row.get("url"), row.get("Final URL"), row.get("final_url"), row.get("SOURCE"), row.get("source"))
        if url and url not in out:
            out.append(url)
        if len(out) >= limit:
            break
    return out


def summarize_snapshot(snapshot: dict[str, Any], pack_index: int = 0) -> dict[str, Any]:
    report = snapshot.get("report") or {}
    general = snapshot.get("general") or {}
    groups = snapshot.get("issue_groups") or []
    severity_counts = Counter(str(g.get("severity") or "notice") for g in groups if isinstance(g, dict))
    categories = Counter(str(g.get("category") or "Other") for g in groups if isinstance(g, dict))
    sections = Counter(str(g.get("section") or "Other") for g in groups if isinstance(g, dict))
    workflow = report.get("report_workflow") or {}
    return {
        "pack_index": pack_index,
        "job_id": (snapshot.get("_pack_meta") or {}).get("job_id", ""),
        "batch_id": (snapshot.get("_pack_meta") or {}).get("batch_id", ""),
        "label": snapshot.get("_pack_label") or domain_from_snapshot(snapshot),
        "domain": domain_from_snapshot(snapshot),
        "start_url": first_non_empty(general.get("start_url"), general.get("final_url")),
        "final_url": general.get("final_url") or "",
        "started_at": snapshot.get("started_at") or "",
        "finished_at": snapshot.get("finished_at") or "",
        "health_score": report.get("health_score"),
        "risk_level": report.get("risk_level") or "",
        "publish_status": report.get("publish_status") or "",
        "crawl_url_count": safe_int(general.get("crawl_url_count")),
        "html_page_count": safe_int(general.get("html_page_count")),
        "image_count": safe_int(general.get("image_count")),
        "errors": safe_int(report.get("errors"), severity_counts.get("error", 0)),
        "warnings": safe_int(report.get("warnings"), severity_counts.get("warning", 0)),
        "notices": safe_int(report.get("notices"), severity_counts.get("notice", 0)),
        "issue_group_count": len(groups),
        "top_category": categories.most_common(1)[0][0] if categories else "",
        "top_section": sections.most_common(1)[0][0] if sections else "",
        "developer_tasks": safe_int(workflow.get("developer_task_count")),
        "content_tasks": safe_int(workflow.get("content_task_count")),
        "quick_wins": safe_int(workflow.get("quick_win_count")),
    }


def task_rows_from_snapshot(snapshot: dict[str, Any], key: str) -> list[dict[str, Any]]:
    workflow = (snapshot.get("report") or {}).get("report_workflow") or {}
    rows = workflow.get(key) or []
    return [row for row in rows if isinstance(row, dict)]


def merged_issue_matrix(snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for snap in snapshots:
        label = snap.get("_pack_label") or domain_from_snapshot(snap)
        for group in snap.get("issue_groups") or []:
            if not isinstance(group, dict):
                continue
            code = str(group.get("code") or group.get("title") or "unknown")
            row = merged.setdefault(code, {
                "code": code,
                "severity": group.get("severity") or "notice",
                "category": group.get("category") or "-",
                "section": group.get("section") or "-",
                "title": group.get("title") or code,
                "sites": set(),
                "total_count": 0,
                "sample_urls": [],
                "why_it_matters": group.get("why_it_matters") or "",
                "how_to_fix": group.get("how_to_fix") or "",
            })
            row["sites"].add(label)
            row["total_count"] += safe_int(group.get("count"), 1)
            for url in issue_samples(group, 3):
                if url not in row["sample_urls"]:
                    row["sample_urls"].append(url)
    rows: list[dict[str, Any]] = []
    for row in merged.values():
        score = issue_weight(row["severity"]) * max(1, len(row["sites"])) * max(1, min(10, row["total_count"]))
        out = dict(row)
        out["site_count"] = len(row["sites"])
        out["sites"] = " | ".join(sorted(row["sites"]))
        out["sample_urls"] = " | ".join(row["sample_urls"][:8])
        out["priority_score"] = round(score, 2)
        out["priority_bucket"] = priority_bucket(score)
        rows.append(out)
    rows.sort(key=lambda r: (r.get("priority_score") or 0), reverse=True)
    return rows


def merge_task_rows(snapshots: list[dict[str, Any]], key: str, limit: int = 300) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for snap in snapshots:
        label = snap.get("_pack_label") or domain_from_snapshot(snap)
        for item in task_rows_from_snapshot(snap, key):
            code = str(item.get("code") or item.get("title") or "task")
            bucket = str(item.get("priority_bucket") or "P3")
            mkey = f"{bucket}|{code}|{item.get('owner') or owner_for_issue(item)}"
            row = merged.setdefault(mkey, {
                "priority_bucket": bucket,
                "priority_score": 0.0,
                "owner": item.get("owner") or owner_for_issue(item),
                "effort": item.get("effort") or "Medium",
                "impact": item.get("impact") or "Medium",
                "severity": item.get("severity") or "notice",
                "category": item.get("category") or "-",
                "section": item.get("section") or "-",
                "code": code,
                "title": item.get("title") or code,
                "count": 0,
                "site_count": 0,
                "sites": set(),
                "sample_urls": [],
                "first_action": item.get("first_action") or item.get("how_to_fix") or "Örnek URL'lerden başlayarak düzeltme planı oluştur.",
                "how_to_fix": item.get("how_to_fix") or "",
            })
            row["priority_score"] += safe_float(item.get("priority_score"), issue_weight(row["severity"]))
            row["count"] += safe_int(item.get("count"), 1)
            row["sites"].add(label)
            for url in item.get("sample_urls") or []:
                if url and url not in row["sample_urls"]:
                    row["sample_urls"].append(str(url))
    rows = []
    for i, row in enumerate(merged.values(), 1):
        score = safe_float(row.get("priority_score")) + len(row["sites"]) * 50 + min(10, safe_int(row.get("count"))) * 10
        out = dict(row)
        out["site_count"] = len(row["sites"])
        out["sites"] = " | ".join(sorted(row["sites"]))
        out["sample_urls"] = " | ".join(out["sample_urls"][:8])
        out["priority_score"] = round(score, 2)
        out["priority_bucket"] = priority_bucket(score)
        rows.append(out)
    rows.sort(key=lambda r: (r.get("priority_bucket", "P9"), -(r.get("priority_score") or 0)))
    for i, row in enumerate(rows, 1):
        row["rank"] = i
    return rows[:limit]


def weakest_pages(snapshots: list[dict[str, Any]], limit: int = 50) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for snap in snapshots:
        label = snap.get("_pack_label") or domain_from_snapshot(snap)
        issue_index: defaultdict[str, Counter] = defaultdict(Counter)
        for group in snap.get("issue_groups") or []:
            if not isinstance(group, dict):
                continue
            sev = str(group.get("severity") or "notice")
            for url in issue_samples(group, 250):
                issue_index[url][sev] += 1
        for page in snap.get("pages") or []:
            if not isinstance(page, dict):
                continue
            url = first_non_empty(page.get("final_url"), page.get("url"))
            counter = issue_index.get(url, Counter())
            score = counter.get("error", 0) * 100 + counter.get("warning", 0) * 50 + counter.get("notice", 0) * 15
            if score <= 0 and safe_int(page.get("status_code"), 200) >= 400:
                score = 100
            if score <= 0:
                continue
            rows.append({
                "site": label,
                "url": url,
                "status_code": page.get("status_code"),
                "title": page.get("title") or "",
                "indexable": page.get("indexable") or "",
                "depth": page.get("depth"),
                "risk_score": score,
                "errors": counter.get("error", 0),
                "warnings": counter.get("warning", 0),
                "notices": counter.get("notice", 0),
                "word_count_main": page.get("word_count_main"),
                "inbound_internal_links": page.get("inbound_internal_links"),
            })
    rows.sort(key=lambda r: safe_float(r.get("risk_score")), reverse=True)
    return rows[:limit]


def build_markdown(pack: dict[str, Any]) -> str:
    s = pack.get("summary") or {}
    lines: list[str] = []
    lines.append(f"# SEO Audit Report Pack — {pack.get('name') or pack.get('id')}")
    lines.append("")
    lines.append(f"- Oluşturma: {pack.get('created_at')}")
    lines.append(f"- Kaynak sayısı: {s.get('snapshot_count', 0)}")
    lines.append(f"- Ortalama health score: {s.get('avg_health_score', '-')}")
    lines.append(f"- Toplam URL: {s.get('total_crawl_urls', 0)}")
    lines.append(f"- Error / Warning / Notice: {s.get('total_errors', 0)} / {s.get('total_warnings', 0)} / {s.get('total_notices', 0)}")
    lines.append("")
    lines.append("## Yönetici Özeti")
    lines.append("")
    for bullet in pack.get("executive_summary") or []:
        lines.append(f"- {bullet}")
    lines.append("")
    lines.append("## Site Özeti")
    lines.append("")
    lines.append("| Site | Health | Risk | URL | HTML | Error | Warning | Notice |")
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|")
    for row in pack.get("site_summaries") or []:
        lines.append(f"| {row.get('label','')} | {row.get('health_score','-')} | {row.get('risk_level','-')} | {row.get('crawl_url_count',0)} | {row.get('html_page_count',0)} | {row.get('errors',0)} | {row.get('warnings',0)} | {row.get('notices',0)} |")
    lines.append("")
    lines.append("## Kritik Yol")
    lines.append("")
    for row in (pack.get("task_packs") or {}).get("critical_path", [])[:20]:
        lines.append(f"- **{row.get('priority_bucket')} / {row.get('owner')}** — {row.get('title')} ({row.get('sites')})")
    lines.append("")
    lines.append("## En Sık / En Etkili Issue'lar")
    lines.append("")
    for row in (pack.get("issue_matrix") or [])[:25]:
        lines.append(f"- **{row.get('priority_bucket')}** `{row.get('code')}` — {row.get('title')} · {row.get('site_count')} site · {row.get('total_count')} kayıt")
    return "\n".join(lines).strip() + "\n"


def build_report_pack(name: str, snapshots: list[Any], source: dict[str, Any] | None = None) -> dict[str, Any]:
    normalized = [normalize_snapshot(s, (source or {}).get("snapshot_meta", [{}] * len(snapshots))[i] if isinstance((source or {}).get("snapshot_meta"), list) and i < len((source or {}).get("snapshot_meta")) else {}) for i, s in enumerate(snapshots)]
    pack_id = f"pack-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    site_summaries = [summarize_snapshot(s, i + 1) for i, s in enumerate(normalized)]
    scores = [safe_float(row.get("health_score"), -1) for row in site_summaries if row.get("health_score") not in (None, "")]
    issue_matrix = merged_issue_matrix(normalized)
    prioritized = merge_task_rows(normalized, "prioritized_issues")
    developer = merge_task_rows(normalized, "developer_tasks")
    content = merge_task_rows(normalized, "content_tasks")
    quick_wins = merge_task_rows(normalized, "quick_wins")
    critical_path = [row for row in prioritized if row.get("priority_bucket") in {"P0", "P1"}][:30]
    if not critical_path:
        critical_path = prioritized[:15]
    owner_counts = Counter(row.get("owner") or "-" for row in prioritized)
    category_counts = Counter(row.get("category") or "-" for row in issue_matrix)
    weakest = weakest_pages(normalized)
    summary = {
        "snapshot_count": len(normalized),
        "domain_count": len({row.get("domain") for row in site_summaries if row.get("domain")}),
        "avg_health_score": round(sum(scores) / len(scores), 1) if scores else None,
        "min_health_score": min(scores) if scores else None,
        "max_health_score": max(scores) if scores else None,
        "total_crawl_urls": sum(safe_int(r.get("crawl_url_count")) for r in site_summaries),
        "total_html_pages": sum(safe_int(r.get("html_page_count")) for r in site_summaries),
        "total_errors": sum(safe_int(r.get("errors")) for r in site_summaries),
        "total_warnings": sum(safe_int(r.get("warnings")) for r in site_summaries),
        "total_notices": sum(safe_int(r.get("notices")) for r in site_summaries),
        "unique_issue_codes": len(issue_matrix),
        "developer_task_count": len(developer),
        "content_task_count": len(content),
        "quick_win_count": len(quick_wins),
        "weak_page_count": len(weakest),
        "top_owner": owner_counts.most_common(1)[0][0] if owner_counts else "",
        "top_category": category_counts.most_common(1)[0][0] if category_counts else "",
    }
    executive_summary = [
        f"{summary['snapshot_count']} audit sonucu tek pakette birleştirildi; toplam {summary['total_crawl_urls']} URL ve {summary['unique_issue_codes']} benzersiz issue kodu değerlendirildi.",
        f"Ortalama health score {summary.get('avg_health_score') if summary.get('avg_health_score') is not None else '-'}; toplam kritik hata/uyarı/bilgi dağılımı {summary['total_errors']}/{summary['total_warnings']}/{summary['total_notices']}.",
        f"İlk operasyonel odak: {summary.get('top_owner') or 'SEO Lead'} ekibine düşen P0/P1 görevleri ve {summary.get('top_category') or 'teknik SEO'} kategorisindeki tekrar eden sorunlar.",
        f"Hızlı kazanım listesinde {summary['quick_win_count']} madde; geliştirici görevlerinde {summary['developer_task_count']} ve içerik görevlerinde {summary['content_task_count']} birleştirilmiş iş kalemi var.",
    ]
    pack = {
        "id": pack_id,
        "name": (name or "Report Pack").strip()[:140] or "Report Pack",
        "created_at": now_iso(),
        "source": source or {},
        "summary": summary,
        "executive_summary": executive_summary,
        "site_summaries": site_summaries,
        "issue_matrix": issue_matrix,
        "weakest_pages": weakest,
        "task_packs": {
            "critical_path": critical_path,
            "prioritized_tasks": prioritized,
            "developer_tasks": developer,
            "content_tasks": content,
            "quick_wins": quick_wins,
        },
        "distribution": {
            "owner_counts": dict(owner_counts),
            "category_counts": dict(category_counts),
            "priority_counts": dict(Counter(row.get("priority_bucket") or "P3" for row in prioritized)),
        },
    }
    pack["markdown"] = build_markdown(pack)
    return pack


def rows_for_kind(pack: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    kind = (kind or "sites").lower()
    if kind == "sites":
        return pack.get("site_summaries") or []
    if kind == "issues":
        return pack.get("issue_matrix") or []
    if kind == "weakest_pages":
        return pack.get("weakest_pages") or []
    if kind in {"tasks", "prioritized_tasks"}:
        return (pack.get("task_packs") or {}).get("prioritized_tasks", [])
    if kind == "developer_tasks":
        return (pack.get("task_packs") or {}).get("developer_tasks", [])
    if kind == "content_tasks":
        return (pack.get("task_packs") or {}).get("content_tasks", [])
    if kind == "quick_wins":
        return (pack.get("task_packs") or {}).get("quick_wins", [])
    if kind == "critical_path":
        return (pack.get("task_packs") or {}).get("critical_path", [])
    return []


def csv_text(rows: list[dict[str, Any]]) -> str:
    buffer = io.StringIO()
    if not rows:
        buffer.write("message\nKayıt yok\n")
        return buffer.getvalue()
    fields: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fields and not key.startswith("_"):
                fields.append(key)
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list, set)) else value for key, value in row.items() if key in fields})
    return buffer.getvalue()


class ReportPackStore:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def path(self, pack_id: str) -> Path:
        return self.data_dir / f"{safe_slug(pack_id)}.json"

    def save(self, pack: dict[str, Any]) -> dict[str, Any]:
        pack_id = pack.get("id") or f"pack-{uuid.uuid4().hex[:8]}"
        pack["id"] = pack_id
        self.path(pack_id).write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
        return pack

    def get(self, pack_id: str) -> dict[str, Any] | None:
        path = self.path(pack_id)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def delete(self, pack_id: str) -> bool:
        path = self.path(pack_id)
        if not path.exists():
            return False
        path.unlink(missing_ok=True)
        return True

    def list(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for path in sorted(self.data_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:100]:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            rows.append({
                "id": data.get("id") or path.stem,
                "name": data.get("name") or path.stem,
                "created_at": data.get("created_at") or "",
                "summary": data.get("summary") or {},
            })
        return rows
