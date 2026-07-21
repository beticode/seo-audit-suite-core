from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from flask import Blueprint, Response, jsonify, request, send_file

from ops.crash_diagnostics import build_support_bundle, crash_markdown, delete_crash, diagnostics_csv, diagnostics_markdown, get_safe_mode_status, list_crashes, load_crash, reset_safe_mode, run_diagnostics, set_safe_mode


def create_recovery_routes(
    *,
    app: Any,
    base_dir: Path,
    safe_int: Callable[[Any, int], int],
    parse_bool: Callable[[Any, bool], bool],
    jobs_diagnostics_snapshot: Callable[[], dict[str, Any]],
) -> Blueprint:
    """Recovery, diagnostics, crash report, and safe-mode routes."""
    bp = Blueprint("recovery_routes", __name__)

    @bp.get("/api/recovery/status")
    def api_recovery_status():
        return jsonify({
            "ok": True,
            "stage": "stage49-unified-llm-client",
            "safe_mode": get_safe_mode_status(base_dir),
            "crashes": list_crashes(base_dir, safe_int(request.args.get("limit"), 10)),
            "jobs": jobs_diagnostics_snapshot(),
        })

    @bp.route("/api/recovery/diagnostics", methods=["GET", "POST"])
    def api_recovery_diagnostics():
        payload = run_diagnostics(base_dir, app=app, jobs_snapshot=jobs_diagnostics_snapshot)
        fmt = (request.args.get("format") or "json").lower()
        if fmt == "md":
            return Response(diagnostics_markdown(payload), mimetype="text/markdown; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={payload.get('run_id','diagnostics')}.md"})
        if fmt == "csv":
            return Response(diagnostics_csv(payload), mimetype="text/csv; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={payload.get('run_id','diagnostics')}.csv"})
        return jsonify(payload)

    @bp.post("/api/recovery/support-bundle")
    def api_recovery_support_bundle():
        diagnostics = run_diagnostics(base_dir, app=app, jobs_snapshot=jobs_diagnostics_snapshot)
        path = build_support_bundle(base_dir, diagnostics)
        return send_file(path, as_attachment=True, download_name=path.name)

    @bp.get("/api/recovery/crashes")
    def api_recovery_crashes():
        return jsonify({"crashes": list_crashes(base_dir, safe_int(request.args.get("limit"), 50))})

    @bp.route("/api/recovery/crashes/<crash_id>", methods=["GET", "DELETE"])
    def api_recovery_crash_detail(crash_id: str):
        if request.method == "DELETE":
            result = delete_crash(base_dir, crash_id)
            return jsonify(result), (200 if result.get("ok") else 404)
        payload = load_crash(base_dir, crash_id)
        if not payload:
            return jsonify({"error": "Crash raporu bulunamadı."}), 404
        return jsonify(payload)

    @bp.get("/api/recovery/crashes/<crash_id>/export")
    def api_recovery_crash_export(crash_id: str):
        payload = load_crash(base_dir, crash_id)
        if not payload:
            return jsonify({"error": "Crash raporu bulunamadı."}), 404
        fmt = (request.args.get("format") or "json").lower()
        if fmt == "md":
            return Response(crash_markdown(payload), mimetype="text/markdown; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={crash_id}.md"})
        return Response(json.dumps(payload, ensure_ascii=False, indent=2), mimetype="application/json; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={crash_id}.json"})

    @bp.route("/api/recovery/safe-mode", methods=["GET", "POST", "DELETE"])
    def api_recovery_safe_mode():
        if request.method == "GET":
            return jsonify(get_safe_mode_status(base_dir))
        if request.method == "DELETE":
            return jsonify(reset_safe_mode(base_dir))
        payload = request.get_json(silent=True) or {}
        enabled = parse_bool(payload.get("enabled"), False)
        reason = payload.get("reason") or "Kullanıcı isteği"
        profile = payload.get("profile") if isinstance(payload.get("profile"), dict) else None
        return jsonify(set_safe_mode(base_dir, enabled, reason, profile))

    return bp
