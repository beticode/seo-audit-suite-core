from __future__ import annotations

import json
from typing import Callable, Optional

from flask import Blueprint, Response, jsonify, request

from reports.report_export_helpers import build_export_payload, build_markdown_report, csv_response, task_rows_for_export


def create_export_routes(
    *,
    get_job: Callable[[str], Optional[object]],
    domain_key: Callable[[str], str],
    app_title: str,
    app_version: str,
) -> Blueprint:
    """Single-audit export endpoints."""
    bp = Blueprint("export_routes", __name__)

    @bp.get("/api/export/<job_id>")
    def api_export(job_id: str):
        worker = get_job(job_id)
        if not worker or worker.web_status != "done" or not worker.web_result:
            return jsonify({"error": "Sonuç bulunamadı."}), 404
        snapshot = worker.web_result
        export_format = (request.args.get("format") or "json").strip().lower()
        export_kind = (request.args.get("kind") or "full").strip().lower()
        safe_domain = domain_key(snapshot.domain)

        if export_format == "csv":
            if export_kind == "pages":
                return csv_response(snapshot.pages, f"seo-audit-{safe_domain}-pages.csv")
            if export_kind == "issues":
                rows = [{
                    "code": group.get("code"),
                    "severity": group.get("severity"),
                    "category": group.get("category"),
                    "section": group.get("section"),
                    "title": group.get("title"),
                    "count": group.get("count"),
                    "sample_value": group.get("sample_value"),
                    "why_it_matters": group.get("why_it_matters"),
                    "how_to_fix": group.get("how_to_fix"),
                } for group in snapshot.issue_groups]
                return csv_response(rows, f"seo-audit-{safe_domain}-issues.csv")
            if export_kind in {"priorities", "tasks"}:
                return csv_response(task_rows_for_export(snapshot, "prioritized_issues"), f"seo-audit-{safe_domain}-prioritized-tasks.csv")
            if export_kind == "developer_tasks":
                return csv_response(task_rows_for_export(snapshot, "developer_tasks"), f"seo-audit-{safe_domain}-developer-tasks.csv")
            if export_kind == "content_tasks":
                return csv_response(task_rows_for_export(snapshot, "content_tasks"), f"seo-audit-{safe_domain}-content-tasks.csv")
            if export_kind == "quick_wins":
                return csv_response(task_rows_for_export(snapshot, "quick_wins"), f"seo-audit-{safe_domain}-quick-wins.csv")
            if export_kind == "links":
                return csv_response(snapshot.links, f"seo-audit-{safe_domain}-links.csv")
            if export_kind == "images":
                return csv_response(snapshot.images, f"seo-audit-{safe_domain}-images.csv")
            if export_kind == "metrics":
                return csv_response(snapshot.pagespeed_metrics, f"seo-audit-{safe_domain}-metrics.csv")
            if export_kind == "opportunities":
                return csv_response(snapshot.pagespeed_opportunities, f"seo-audit-{safe_domain}-opportunities.csv")
            if export_kind == "history":
                return csv_response((snapshot.report or {}).get("history_recent_runs", []), f"seo-audit-{safe_domain}-history.csv")
            if export_kind == "logs":
                return csv_response(snapshot.log_rows, f"seo-audit-{safe_domain}-logs.csv")
            if export_kind == "analytics":
                return csv_response(snapshot.analytics_rows, f"seo-audit-{safe_domain}-analytics.csv")
            if export_kind == "backlinks":
                return csv_response(snapshot.backlink_rows, f"seo-audit-{safe_domain}-backlinks.csv")
            if export_kind == "serp":
                return csv_response(snapshot.serp_rows, f"seo-audit-{safe_domain}-serp.csv")
            if export_kind == "segments":
                return csv_response(((snapshot.report or {}).get("segment_explorer") or {}).get("segments", []), f"seo-audit-{safe_domain}-segments.csv")
            if export_kind == "explorer_pages":
                return csv_response(((snapshot.report or {}).get("page_explorer") or {}).get("rows", []), f"seo-audit-{safe_domain}-page-explorer.csv")
            if export_kind == "comparison_pages":
                return csv_response(((snapshot.report or {}).get("crawl_comparison_v2") or {}).get("page_changes", []), f"seo-audit-{safe_domain}-comparison-pages.csv")
            if export_kind == "comparison_issues":
                return csv_response(((snapshot.report or {}).get("crawl_comparison_v2") or {}).get("issue_deltas", []), f"seo-audit-{safe_domain}-comparison-issues.csv")
            if export_kind == "comparison_segments":
                return csv_response(((snapshot.report or {}).get("crawl_comparison_v2") or {}).get("segment_deltas", []), f"seo-audit-{safe_domain}-comparison-segments.csv")
            return jsonify({"error": "Geçersiz CSV kind değeri."}), 400

        if export_format in {"md", "markdown"}:
            filename = f"seo-audit-{safe_domain}-report.md"
            return Response(
                build_markdown_report(snapshot, app_title, app_version),
                mimetype="text/markdown; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename={filename}"},
            )
        filename = f"seo-audit-{safe_domain}.json"
        return Response(
            json.dumps(build_export_payload(job_id, snapshot, app_title, app_version), ensure_ascii=False, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    return bp
