from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from typing import Any

from flask import Response

from core.audit_models import AuditSnapshot


def row_to_dict(row: Any) -> dict[str, Any]:
    """Normalise export rows from dicts, dataclasses, or simple objects.

    The API export route passes dataclass rows such as PageResult, LinkRow and
    ImageRow. The older inline CSV helper expected only dictionaries, which
    made CSV exports fail for those kinds. This helper keeps exports tolerant
    without changing the public API.
    """
    if row is None:
        return {}
    if isinstance(row, dict):
        return dict(row)
    if is_dataclass(row):
        return asdict(row)
    if hasattr(row, "to_dict") and callable(row.to_dict):
        value = row.to_dict()
        return dict(value) if isinstance(value, dict) else {"value": value}
    if hasattr(row, "__dict__"):
        return {k: v for k, v in vars(row).items() if not k.startswith("_")}
    return {"value": row}


def serialise_cell(value: Any) -> Any:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False)
    return value


def csv_response(rows: list[Any], filename: str) -> Response:
    normalised_rows = [row_to_dict(row) for row in (rows or [])]
    buffer = io.StringIO()
    if normalised_rows:
        fieldnames: list[str] = []
        for row in normalised_rows:
            for key in row.keys():
                if key not in fieldnames:
                    fieldnames.append(key)
        writer = csv.DictWriter(buffer, fieldnames=fieldnames)
        writer.writeheader()
        for row in normalised_rows:
            writer.writerow({k: serialise_cell(v) for k, v in row.items()})
    else:
        buffer.write("message\nKayıt yok\n")
    return Response(
        buffer.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def build_export_payload(job_id: str, snapshot: AuditSnapshot, app_title: str = "SEO Audit Suite", app_version: str = "") -> dict[str, Any]:
    report = snapshot.report or {}
    general = snapshot.general or {}
    return {
        "meta": {
            "job_id": job_id,
            "app_title": app_title,
            "app_version": app_version,
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "available_csv": ["pages", "issues", "priorities", "tasks", "developer_tasks", "content_tasks", "quick_wins", "links", "images", "metrics", "opportunities", "history", "logs", "analytics", "backlinks", "serp", "segments", "explorer_pages", "comparison_pages", "comparison_issues", "comparison_segments"],
            "report_pack_exports": ["sites", "issues", "tasks", "developer_tasks", "content_tasks", "quick_wins", "critical_path", "weakest_pages"],
        },
        "summary": {
            "domain": snapshot.domain,
            "health_score": report.get("health_score"),
            "errors": report.get("errors"),
            "warnings": report.get("warnings"),
            "notices": report.get("notices"),
            "crawl_url_count": general.get("crawl_url_count", 0),
            "html_page_count": general.get("html_page_count", 0),
            "image_count": general.get("image_count", 0),
            "history_compare": report.get("history_compare", {}),
        },
        "snapshot": asdict(snapshot),
    }


def flatten_report_tasks(snapshot: AuditSnapshot, key: str = "prioritized_issues") -> list[dict[str, Any]]:
    workflow = (snapshot.report or {}).get("report_workflow", {}) or {}
    rows = workflow.get(key, [])
    return rows if isinstance(rows, list) else []


def task_rows_for_export(snapshot: AuditSnapshot, key: str) -> list[dict[str, Any]]:
    rows = []
    for item in flatten_report_tasks(snapshot, key):
        rows.append({
            "rank": item.get("rank"),
            "priority_bucket": item.get("priority_bucket"),
            "priority_score": item.get("priority_score"),
            "severity": item.get("severity"),
            "owner": item.get("owner"),
            "effort": item.get("effort"),
            "impact": item.get("impact"),
            "category": item.get("category"),
            "section": item.get("section"),
            "code": item.get("code"),
            "title": item.get("title"),
            "count": item.get("count"),
            "first_action": item.get("first_action"),
            "sample_urls": " | ".join(item.get("sample_urls") or []),
            "how_to_fix": item.get("how_to_fix"),
        })
    return rows


def build_markdown_report(snapshot: AuditSnapshot, app_title: str = "SEO Audit Suite", app_version: str = "") -> str:
    report = snapshot.report or {}
    general = snapshot.general or {}
    workflow = report.get("report_workflow", {}) or {}
    lines: list[str] = []
    lines.append(f"# SEO Audit Raporu — {snapshot.domain}")
    lines.append("")
    lines.append(f"- Oluşturma: {datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"- Uygulama: {app_title} {app_version}".rstrip())
    lines.append(f"- Health score: {report.get('health_score', '-')}")
    lines.append(f"- Yayın kararı: {report.get('publish_status', '-')}")
    lines.append(f"- Risk seviyesi: {report.get('risk_level', '-')}")
    lines.append(f"- Taranan URL: {general.get('crawl_url_count', 0)}")
    lines.append(f"- HTML sayfa: {general.get('html_page_count', 0)}")
    lines.append("")
    lines.append("## Öncelik Özeti")
    lines.append("")
    for label, counts in (("Öncelik", workflow.get("priority_counts", {})), ("Sahip", workflow.get("owner_counts", {})), ("Efor", workflow.get("effort_counts", {}))):
        lines.append(f"### {label}")
        if isinstance(counts, dict) and counts:
            for k, v in counts.items():
                lines.append(f"- {k}: {v}")
        else:
            lines.append("- Kayıt yok")
        lines.append("")

    def add_task_section(title: str, key: str, limit: int = 25):
        rows = flatten_report_tasks(snapshot, key)[:limit]
        lines.append(f"## {title}")
        lines.append("")
        if not rows:
            lines.append("Kayıt yok.")
            lines.append("")
            return
        for item in rows:
            lines.append(f"### {item.get('rank', '-')}. {item.get('title', '-')}")
            lines.append(f"- Öncelik: {item.get('priority_bucket', '-')} / {item.get('priority_score', '-')}")
            lines.append(f"- Sahip: {item.get('owner', '-')}")
            lines.append(f"- Efor: {item.get('effort', '-')}")
            lines.append(f"- Kod: `{item.get('code', '-')}`")
            lines.append(f"- Kayıt: {item.get('count', '-')}")
            lines.append(f"- İlk aksiyon: {item.get('first_action', '-')}")
            sample_urls = item.get('sample_urls') or []
            if sample_urls:
                lines.append("- Örnek URL: " + " | ".join(str(u) for u in sample_urls[:3]))
            lines.append("")

    add_task_section("Kritik Yol", "critical_path", 20)
    add_task_section("Sonraki Sprint", "next_sprint", 30)
    add_task_section("Hızlı Kazanımlar", "quick_wins", 20)
    add_task_section("Geliştirici Görevleri", "developer_tasks", 50)
    add_task_section("İçerik Görevleri", "content_tasks", 50)
    return "\n".join(lines)
