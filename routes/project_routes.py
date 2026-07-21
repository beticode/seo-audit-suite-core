from __future__ import annotations

"""project route'ları."""

from flask import Blueprint, Response, jsonify, request
from ops.project_profiles import DEFAULT_PROJECT_SETTINGS
from ops.project_profiles import add_or_update_profile
from ops.project_profiles import delete_profile
from ops.project_profiles import delete_project
from ops.project_profiles import effective_settings
from ops.project_profiles import get_project
from ops.project_profiles import import_project
import json
from ops.project_profiles import list_projects
from ops.project_profiles import save_project


def create_project_routes() -> Blueprint:
    bp = Blueprint("project_routes", __name__)

    @bp.route("/api/projects", methods=["GET", "POST"])
    def api_projects():
        if request.method == "GET":
            return jsonify({"projects": list_projects(), "default_settings": DEFAULT_PROJECT_SETTINGS})
        data = request.get_json(force=True, silent=True) or {}
        project = save_project(data)
        return jsonify({"ok": True, "project": project})

    @bp.route("/api/projects/import", methods=["POST"])
    def api_projects_import():
        data = request.get_json(force=True, silent=True) or {}
        project = import_project(data)
        return jsonify({"ok": True, "project": project})

    @bp.route("/api/projects/<project_id>", methods=["GET", "PUT", "DELETE"])
    def api_project_detail(project_id: str):
        if request.method == "GET":
            project = get_project(project_id)
            if not project:
                return jsonify({"error": "Project bulunamadı."}), 404
            return jsonify({"project": project})
        if request.method == "DELETE":
            ok = delete_project(project_id)
            return jsonify({"ok": ok}) if ok else (jsonify({"error": "Project bulunamadı."}), 404)
        data = request.get_json(force=True, silent=True) or {}
        data["id"] = project_id
        project = save_project(data)
        return jsonify({"ok": True, "project": project})

    @bp.route("/api/projects/<project_id>/profiles", methods=["POST"])
    def api_project_profile_save(project_id: str):
        data = request.get_json(force=True, silent=True) or {}
        try:
            project = add_or_update_profile(project_id, data)
        except KeyError:
            return jsonify({"error": "Project bulunamadı."}), 404
        return jsonify({"ok": True, "project": project})

    @bp.route("/api/projects/<project_id>/profiles/<profile_id>", methods=["DELETE"])
    def api_project_profile_delete(project_id: str, profile_id: str):
        try:
            project = delete_profile(project_id, profile_id)
        except KeyError:
            return jsonify({"error": "Project bulunamadı."}), 404
        return jsonify({"ok": True, "project": project})

    @bp.route("/api/projects/<project_id>/effective-settings")
    def api_project_effective_settings(project_id: str):
        profile_id = (request.args.get("profile_id") or "").strip()
        project = get_project(project_id)
        if not project:
            return jsonify({"error": "Project bulunamadı."}), 404
        settings = effective_settings(project_id, profile_id, {})
        if project.get("root_url") and not settings.get("url"):
            settings["url"] = project.get("root_url")
        if project.get("keywords") and not settings.get("keywords"):
            settings["keywords"] = ", ".join(row.get("keyword", "") for row in project.get("keywords", []) if row.get("keyword"))
        return jsonify({"project": project, "settings": settings})

    @bp.route("/api/projects/<project_id>/export")
    def api_project_export(project_id: str):
        project = get_project(project_id)
        if not project:
            return jsonify({"error": "Project bulunamadı."}), 404
        filename = f"seo-audit-project-{project.get('id','project')}.json"
        return Response(json.dumps(project, ensure_ascii=False, indent=2), mimetype="application/json", headers={"Content-Disposition": f"attachment; filename={filename}"})

    return bp
