from __future__ import annotations

from pathlib import Path
from flask import Blueprint, jsonify, request

from services.indexnow_service import generate_key, get_status, submit_urls


def create_indexnow_routes(*, base_dir: Path) -> Blueprint:
    bp = Blueprint("indexnow_routes", __name__)

    @bp.get("/api/indexnow/status")
    def api_indexnow_status():
        return jsonify(get_status(base_dir))

    @bp.post("/api/indexnow/key")
    def api_indexnow_key():
        payload = request.get_json(silent=True) or {}
        return jsonify(generate_key(base_dir, replace=bool(payload.get("replace"))))

    @bp.post("/api/indexnow/submit")
    def api_indexnow_submit():
        payload = request.get_json(silent=True) or {}
        try:
            return jsonify(submit_urls(base_dir, payload))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 502
        except Exception as exc:
            return jsonify({"error": f"IndexNow bildirimi başarısız: {exc}"}), 500

    return bp
