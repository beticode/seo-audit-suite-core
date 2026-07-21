from __future__ import annotations

"""analysis route'ları."""

from flask import Blueprint, jsonify, request
from dataclasses import asdict
from services.segment_explorer import build_page_explorer
from services.segment_explorer import compare_snapshots
from ops.project_profiles import get_project
from services.segment_explorer import list_history_files


def create_analysis_routes(*, get_job) -> Blueprint:
    bp = Blueprint("analysis_routes", __name__)

    @bp.route("/api/explorer/<job_id>", methods=["GET", "POST"])
    def api_page_explorer(job_id: str):
        worker = get_job(job_id)
        if not worker or worker.web_status != "done" or not worker.web_result:
            return jsonify({"error": "Sonuç bulunamadı."}), 404
        payload = request.get_json(force=True, silent=True) if request.method == "POST" else None
        filters = (payload or {}).get("filters") if isinstance(payload, dict) else dict(request.args)
        project_data = get_project(getattr(worker, "project_id", "")) if getattr(worker, "project_id", "") else None
        result = build_page_explorer(asdict(worker.web_result), project_data, filters or {}, 1000)
        return jsonify(result)

    @bp.route("/api/compare/<job_id>")
    def api_crawl_compare(job_id: str):
        worker = get_job(job_id)
        if not worker or worker.web_status != "done" or not worker.web_result:
            return jsonify({"error": "Sonuç bulunamadı."}), 404
        previous_file = (request.args.get("previous_file") or "").strip() or None
        project_data = get_project(getattr(worker, "project_id", "")) if getattr(worker, "project_id", "") else None
        result = compare_snapshots(asdict(worker.web_result), None, previous_file, project_data)
        return jsonify(result)

    @bp.route("/api/history-files/<job_id>")
    def api_history_files(job_id: str):
        worker = get_job(job_id)
        if not worker or not worker.web_result:
            return jsonify({"error": "Sonuç bulunamadı."}), 404
        return jsonify({"history_files": list_history_files(worker.web_result.domain)})

    return bp
