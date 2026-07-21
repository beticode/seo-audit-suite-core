from __future__ import annotations

from pathlib import Path

from flask import Blueprint, Response, jsonify, request

from frontend.frontend_assets import build_frontend_asset_manifest, frontend_asset_status
from frontend.frontend_lazy_modules import build_lazy_module_manifest, lazy_module_status
from frontend.frontend_state_virtualization import build_ui_state_virtualization_manifest, ui_state_virtualization_csv, ui_state_virtualization_markdown, ui_state_virtualization_status
from frontend.frontend_table_export import build_table_export_manifest, table_export_csv, table_export_markdown, table_export_status
from frontend.frontend_table_presets import build_table_presets_manifest, table_presets_csv, table_presets_markdown, table_presets_status
from frontend.frontend_table_views import build_table_views_manifest, table_views_csv, table_views_markdown, table_views_status
from frontend.frontend_team_preset_library import build_team_preset_library_manifest, team_preset_library_csv, team_preset_library_markdown, team_preset_library_status
from frontend.offline_assets import build_offline_asset_manifest, offline_asset_status
from frontend.ui_performance_budget import analyze_ui_performance, build_ui_performance_manifest, ui_performance_csv, ui_performance_markdown


def _export_payload(payload: dict, fmt: str, *, md_text: str, csv_text: str, basename: str):
    if fmt == "md":
        return Response(md_text, mimetype="text/markdown", headers={"Content-Disposition": f"attachment; filename={basename}.md"})
    if fmt == "csv":
        return Response(csv_text, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={basename}.csv"})
    return jsonify(payload)


def create_frontend_feature_routes(*, base_dir: Path) -> Blueprint:
    """Frontend/admin feature status, manifest and export endpoints."""
    bp = Blueprint("frontend_feature_routes", __name__)

    @bp.get("/api/frontend-assets/status")
    def api_frontend_assets_status():
        return jsonify(frontend_asset_status(base_dir))

    @bp.get("/api/frontend-assets/manifest")
    def api_frontend_assets_manifest():
        return jsonify(build_frontend_asset_manifest(base_dir))

    @bp.get("/api/offline-assets/status")
    def api_offline_assets_status():
        return jsonify(offline_asset_status(base_dir))

    @bp.get("/api/offline-assets/manifest")
    def api_offline_assets_manifest():
        return jsonify(build_offline_asset_manifest(base_dir))

    @bp.get("/api/ui-performance/status")
    def api_ui_performance_status():
        return jsonify(analyze_ui_performance(base_dir))

    @bp.get("/api/ui-performance/manifest")
    def api_ui_performance_manifest():
        return jsonify(build_ui_performance_manifest(base_dir))

    @bp.get("/api/ui-performance/export")
    def api_ui_performance_export():
        payload = build_ui_performance_manifest(base_dir)
        fmt = (request.args.get("format") or "json").lower()
        return _export_payload(
            payload,
            fmt,
            md_text=ui_performance_markdown(payload),
            csv_text=ui_performance_csv(payload),
            basename="ui-performance-budget",
        )

    @bp.get("/api/ui-state/status")
    def api_ui_state_status():
        return jsonify(ui_state_virtualization_status(base_dir))

    @bp.get("/api/ui-state/manifest")
    def api_ui_state_manifest():
        return jsonify(build_ui_state_virtualization_manifest(base_dir))

    @bp.get("/api/ui-state/export")
    def api_ui_state_export():
        payload = ui_state_virtualization_status(base_dir)
        fmt = (request.args.get("format") or "json").lower()
        return _export_payload(
            payload,
            fmt,
            md_text=ui_state_virtualization_markdown(payload),
            csv_text=ui_state_virtualization_csv(payload),
            basename="ui-state-virtualization",
        )

    @bp.get("/api/table-views/status")
    def api_table_views_status():
        return jsonify(table_views_status(base_dir))

    @bp.get("/api/table-views/manifest")
    def api_table_views_manifest():
        return jsonify(build_table_views_manifest(base_dir))

    @bp.get("/api/table-views/export")
    def api_table_views_export():
        payload = table_views_status(base_dir)
        fmt = (request.args.get("format") or "json").lower()
        return _export_payload(
            payload,
            fmt,
            md_text=table_views_markdown(payload),
            csv_text=table_views_csv(payload),
            basename="table-views",
        )

    @bp.get("/api/table-export/status")
    def api_table_export_status():
        return jsonify(table_export_status(base_dir))

    @bp.get("/api/table-export/manifest")
    def api_table_export_manifest():
        return jsonify(build_table_export_manifest(base_dir))

    @bp.get("/api/table-export/export")
    def api_table_export_export():
        payload = table_export_status(base_dir)
        fmt = (request.args.get("format") or "json").lower()
        return _export_payload(
            payload,
            fmt,
            md_text=table_export_markdown(payload),
            csv_text=table_export_csv(payload),
            basename="table-export",
        )

    @bp.get("/api/table-presets/status")
    def api_table_presets_status():
        return jsonify(table_presets_status(base_dir))

    @bp.get("/api/table-presets/manifest")
    def api_table_presets_manifest():
        return jsonify(build_table_presets_manifest(base_dir))

    @bp.get("/api/table-presets/export")
    def api_table_presets_export():
        payload = table_presets_status(base_dir)
        fmt = (request.args.get("format") or "json").lower()
        return _export_payload(
            payload,
            fmt,
            md_text=table_presets_markdown(payload),
            csv_text=table_presets_csv(payload),
            basename="table-presets",
        )

    @bp.get("/api/team-preset-library/status")
    def api_team_preset_library_status():
        return jsonify(team_preset_library_status(base_dir))

    @bp.get("/api/team-preset-library/manifest")
    def api_team_preset_library_manifest():
        return jsonify(build_team_preset_library_manifest(base_dir))

    @bp.get("/api/team-preset-library/export")
    def api_team_preset_library_export():
        payload = team_preset_library_status(base_dir)
        fmt = (request.args.get("format") or "json").lower()
        return _export_payload(
            payload,
            fmt,
            md_text=team_preset_library_markdown(payload),
            csv_text=team_preset_library_csv(payload),
            basename="team-preset-library",
        )

    @bp.get("/api/lazy-modules/status")
    def api_lazy_modules_status():
        return jsonify(lazy_module_status(base_dir))

    @bp.get("/api/lazy-modules/manifest")
    def api_lazy_modules_manifest():
        return jsonify(build_lazy_module_manifest(base_dir))

    return bp
