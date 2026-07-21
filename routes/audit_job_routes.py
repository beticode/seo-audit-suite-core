from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from flask import Blueprint, jsonify, request

from ops.crash_diagnostics import apply_safe_mode_to_payload


def create_audit_job_routes(
    *,
    base_dir: Path,
    cleanup_jobs: Callable[[], None],
    start_audit_job_from_payload: Callable[[dict[str, Any]], tuple[str, Any]] | None = None,
    job_status_payload: Callable[[str, bool], dict[str, Any]],
    get_job: Callable[[str], Any],
) -> Blueprint:
    """Audit job lifecycle routes.

    Stage 48 keeps the public URL contract unchanged while moving the job
    endpoints out of web_app.py. This is deliberately dependency-injected so
    the heavy AuditWorker state can stay in web_app.py until a later refactor.

    Stage 50.1: ``start_audit_job_from_payload`` is now late-bound through a
    fresh ``web_app`` module lookup inside each request. This keeps the
    dependency-injection seam intact (callers can still pass an override) but
    also lets unit tests patch ``web_app._start_audit_job_from_payload``
    after blueprint registration without juggling Blueprint internals.
    """
    bp = Blueprint("audit_job_routes", __name__)

    @bp.post("/api/audit")
    def api_audit():
        data = request.get_json(force=True) or {}
        try:
            data, safe_meta = apply_safe_mode_to_payload(base_dir, data)
            if start_audit_job_from_payload is not None:
                starter = start_audit_job_from_payload
            else:
                # Late import keeps the unit-test patch surface predictable.
                import web_app as _web_app
                starter = _web_app._start_audit_job_from_payload
            job_id, _worker = starter(data)
            return jsonify({"job_id": job_id, "safe_mode": safe_meta})
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 429

    @bp.get("/api/status/<job_id>")
    def api_status(job_id: str):
        cleanup_jobs()
        try:
            return jsonify(job_status_payload(job_id, True))
        except KeyError:
            return jsonify({"error": "Job bulunamadı."}), 404

    @bp.post("/api/stop/<job_id>")
    def api_stop(job_id: str):
        worker = get_job(job_id)
        if not worker:
            return jsonify({"error": "Job bulunamadı."}), 404
        worker.stop()
        if getattr(worker, "web_status", "") == "running":
            worker._log("İptal isteği alındı; güvenli noktada durdurulacak.")
        return jsonify({"ok": True, "status": worker.web_status})

    @bp.get("/api/jobs")
    def api_jobs_list():
        """Stage 52: list persisted jobs from JobStore.

        Useful after a server restart when the in-memory JOBS dict is
        empty but the SQLite store still has the last N completed runs.
        Query params:
          ?limit=20            (default 20, max 500)
          ?status=done         (filter by status; optional)
        """
        from flask import request as _request
        import web_app as _web_app
        try:
            limit = int(_request.args.get("limit", 20))
        except ValueError:
            limit = 20
        status = (_request.args.get("status") or "").strip() or None
        try:
            rows = _web_app.JOB_STORE.list(limit=limit, status=status)
            return jsonify({"jobs": rows, "count": len(rows)})
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500

    return bp
