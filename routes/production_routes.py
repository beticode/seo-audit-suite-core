from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from flask import Blueprint, jsonify, request

from ops.production_hardening import list_security_events, production_checklist, production_security_status


def create_production_routes(
    *,
    app: Any,
    base_dir: Path,
    app_version: str,
    safe_int: Callable[[Any, int], int],
) -> Blueprint:
    """Production hardening and security event routes."""
    bp = Blueprint("production_routes", __name__)

    @bp.get("/api/production/status")
    def api_production_status():
        return jsonify(production_security_status(base_dir, app=app, app_version=app_version))

    @bp.get("/api/production/checklist")
    def api_production_checklist():
        return jsonify({
            "checks": production_checklist(base_dir, app=app),
            "status": production_security_status(base_dir, app=app, app_version=app_version),
        })

    @bp.get("/api/production/events")
    def api_production_events():
        return jsonify({"events": list_security_events(base_dir, safe_int(request.args.get("limit"), 100))})

    return bp
