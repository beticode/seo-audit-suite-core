from __future__ import annotations

from typing import Any, Callable

from flask import Blueprint, Response, jsonify, request

from ops.qa_test_harness import list_qa_runs, load_qa_run, qa_csv_text, qa_markdown_report, run_qa_suite


def create_qa_routes(
    *,
    app: Any,
    app_stage: str,
    safe_int: Callable[[Any, int], int],
    parse_bool: Callable[[Any, bool], bool],
) -> Blueprint:
    """QA harness routes split from the Flask entrypoint."""
    bp = Blueprint("qa_routes", __name__)

    @bp.get("/api/qa/status")
    def api_qa_status():
        runs = list_qa_runs(10)
        return jsonify({
            "ok": True,
            "stage": app_stage,
            "latest": runs[0] if runs else None,
            "runs": runs,
        })

    @bp.post("/api/qa/run")
    def api_qa_run():
        payload = request.get_json(silent=True) or {}
        include_imports = parse_bool(payload.get("include_imports"), True)
        result = run_qa_suite(app=app, include_imports=include_imports)
        return jsonify(result)

    @bp.get("/api/qa/runs")
    def api_qa_runs():
        return jsonify({"runs": list_qa_runs(safe_int(request.args.get("limit"), 20))})

    @bp.get("/api/qa/runs/<run_id>")
    def api_qa_run_detail(run_id: str):
        payload = load_qa_run(run_id)
        if not payload:
            return jsonify({"error": "QA run bulunamadı."}), 404
        return jsonify(payload)

    @bp.get("/api/qa/runs/<run_id>/export")
    def api_qa_run_export(run_id: str):
        payload = load_qa_run(run_id)
        if not payload:
            return jsonify({"error": "QA run bulunamadı."}), 404
        fmt = (request.args.get("format") or "json").lower()
        if fmt == "md":
            return Response(qa_markdown_report(payload), mimetype="text/markdown; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={run_id}.md"})
        if fmt == "csv":
            return Response(qa_csv_text(payload), mimetype="text/csv; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={run_id}.csv"})
        return jsonify(payload)

    return bp
