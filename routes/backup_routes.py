from __future__ import annotations

"""backup route'ları."""

from flask import Blueprint, jsonify, request, send_file
from core.app_settings import BASE_DIR
from core.app_settings import LOGGER
from pathlib import Path
from ops.local_settings_backup import backup_plan
from ops.local_settings_backup import create_backup
from ops.local_settings_backup import get_local_settings
from ops.local_settings_backup import inspect_backup
from ops.local_settings_backup import list_backups
from ops.local_settings_backup import reset_local_settings
from ops.local_settings_backup import restore_backup
from core.audit_helpers import safe_int
from ops.local_settings_backup import save_local_settings


def create_backup_routes(*, BACKUP_DIR, parse_bool) -> Blueprint:
    bp = Blueprint("backup_routes", __name__)

    @bp.route("/api/local-settings")
    def api_local_settings_get():
        return jsonify(get_local_settings(BASE_DIR))

    @bp.route("/api/local-settings", methods=["POST"])
    def api_local_settings_save():
        payload = request.get_json(silent=True) or {}
        try:
            return jsonify(save_local_settings(BASE_DIR, payload))
        except Exception as exc:
            return jsonify({"error": str(exc)}), 400

    @bp.route("/api/local-settings/reset", methods=["POST"])
    def api_local_settings_reset():
        try:
            return jsonify(reset_local_settings(BASE_DIR))
        except Exception as exc:
            return jsonify({"error": str(exc)}), 400

    @bp.route("/api/backups/plan")
    def api_backups_plan():
        options = {
            "include_projects": parse_bool(request.args.get("include_projects"), True),
            "include_batches": parse_bool(request.args.get("include_batches"), True),
            "include_report_packs": parse_bool(request.args.get("include_report_packs"), True),
            "include_local_settings": parse_bool(request.args.get("include_local_settings"), True),
            "include_exports": parse_bool(request.args.get("include_exports"), False),
            "include_secret_tokens": parse_bool(request.args.get("include_secret_tokens"), False),
        }
        return jsonify(backup_plan(BASE_DIR, options))

    @bp.route("/api/backups")
    def api_backups_list():
        return jsonify({"backups": list_backups(BASE_DIR, safe_int(request.args.get("limit"), 50))})

    @bp.route("/api/backups/create", methods=["POST"])
    def api_backups_create():
        payload = request.get_json(silent=True) or {}
        options = payload.get("options") if isinstance(payload.get("options"), dict) else payload
        label = str(payload.get("label") or "manual")
        try:
            return jsonify(create_backup(BASE_DIR, options, label=label))
        except Exception as exc:
            LOGGER.exception("Backup creation failed")
            return jsonify({"error": str(exc)}), 400

    @bp.route("/api/backups/<path:filename>")
    def api_backups_download(filename: str):
        safe_name = Path(filename).name
        path = BACKUP_DIR / safe_name
        if not path.exists() or path.suffix.lower() != ".zip":
            return jsonify({"error": "Yedek dosyası bulunamadı."}), 404
        return send_file(path, as_attachment=True, download_name=safe_name)

    @bp.route("/api/backups/<path:filename>/inspect")
    def api_backups_inspect(filename: str):
        safe_name = Path(filename).name
        path = BACKUP_DIR / safe_name
        try:
            return jsonify(inspect_backup(path))
        except Exception as exc:
            return jsonify({"error": str(exc)}), 404

    @bp.route("/api/backups/restore", methods=["POST"])
    def api_backups_restore():
        payload = request.get_json(silent=True) or {}
        filename = str(payload.get("filename") or "")
        options = payload.get("options") if isinstance(payload.get("options"), dict) else payload
        if not filename:
            return jsonify({"error": "Restore için filename gerekli."}), 400
        try:
            return jsonify(restore_backup(BASE_DIR, filename, options))
        except Exception as exc:
            LOGGER.exception("Backup restore failed")
            return jsonify({"error": str(exc)}), 400

    return bp
