from __future__ import annotations

"""batch route'ları."""

from flask import Blueprint, Response, jsonify, request
from typing import Any
import json


def create_batch_routes(*, BATCH_MANAGER, _job_status_payload, _start_audit_job_from_payload, get_job) -> Blueprint:
    bp = Blueprint("batch_routes", __name__)

    @bp.route("/api/batches", methods=["GET", "POST"])
    def api_batches():
        if request.method == "GET":
            return jsonify({"batches": BATCH_MANAGER.list()})
        data = request.get_json(force=True, silent=True) or {}
        try:
            run = BATCH_MANAGER.create(
                name=data.get("name") or "Manual Batch",
                items=data.get("items") or [],
                base_settings=data.get("base_settings") or {},
                run_mode=data.get("run_mode") or "sequential",
            )
            return jsonify({"ok": True, "batch": run.to_dict()})
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @bp.route("/api/batches/<batch_id>", methods=["GET", "DELETE"])
    def api_batch_detail(batch_id: str):
        if request.method == "DELETE":
            ok = BATCH_MANAGER.delete(batch_id)
            return jsonify({"ok": ok}) if ok else (jsonify({"error": "Batch bulunamadı."}), 404)
        run = BATCH_MANAGER.get(batch_id)
        if not run:
            return jsonify({"error": "Batch bulunamadı."}), 404
        return jsonify({"batch": run.to_dict()})

    @bp.route("/api/batches/<batch_id>/start", methods=["POST"])
    def api_batch_start(batch_id: str):
        def runner(payload: dict[str, Any]):
            return _start_audit_job_from_payload(payload)
        def poller(job_id: str):
            return _job_status_payload(job_id, include_data=True)
        def stopper(job_id: str):
            worker = get_job(job_id)
            if worker:
                worker.stop()
        try:
            run = BATCH_MANAGER.start(batch_id, runner=runner, poller=poller, stopper=stopper)
            return jsonify({"ok": True, "batch": run.to_dict()})
        except KeyError:
            return jsonify({"error": "Batch bulunamadı."}), 404
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500

    @bp.route("/api/batches/<batch_id>/stop", methods=["POST"])
    def api_batch_stop(batch_id: str):
        ok = BATCH_MANAGER.stop(batch_id)
        return jsonify({"ok": ok}) if ok else (jsonify({"error": "Batch bulunamadı."}), 404)

    @bp.route("/api/batches/<batch_id>/export")
    def api_batch_export(batch_id: str):
        run = BATCH_MANAGER.get(batch_id)
        if not run:
            return jsonify({"error": "Batch bulunamadı."}), 404
        export_format = (request.args.get("format") or "json").lower()
        if export_format == "csv":
            return Response(
                BATCH_MANAGER.export_items_csv(batch_id),
                mimetype="text/csv; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename=seo-audit-{batch_id}-items.csv"},
            )
        return Response(
            json.dumps(run.to_dict(), ensure_ascii=False, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename=seo-audit-{batch_id}.json"},
        )

    return bp
