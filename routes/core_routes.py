from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

from flask import Blueprint, jsonify

from frontend.audit_control_registry import build_control_registry_payload
from ops.crash_diagnostics import get_safe_mode_status, list_crashes
from frontend.frontend_assets import frontend_asset_status
from frontend.frontend_state_virtualization import ui_state_virtualization_status
from frontend.frontend_table_export import table_export_status
from frontend.frontend_table_presets import table_presets_status
from frontend.frontend_table_views import table_views_status
from frontend.help_controls import build_help_payload
from services.integration_services import get_google_access_token_from_store
from frontend.offline_assets import offline_asset_status
from ops.production_hardening import production_security_status
from ops.project_profiles import list_projects
from frontend.ui_performance_budget import analyze_ui_performance


def create_core_routes(
    *,
    app_title: str,
    app_version: str,
    base_dir: Path,
    max_concurrent_jobs: int,
    active_job_count: Callable[[], int],
    cleanup_jobs: Callable[[], None],
    report_pack_store: Any,
) -> Blueprint:
    """Core health/help API routes.

    Keeping these outside web_app.py makes the Flask entrypoint smaller while
    preserving the exact public URL contract used by the frontend and tests.
    """
    bp = Blueprint("core_routes", __name__)

    @bp.get("/api/health")
    def api_health():
        cleanup_jobs()
        return jsonify({
            "app": app_title,
            "version": app_version,
            "active_jobs": active_job_count(),
            "max_concurrent_jobs": max_concurrent_jobs,
            "projects": len(list_projects()),
            "report_packs": len(report_pack_store.list()),
            "safe_mode": get_safe_mode_status(base_dir),
            "crash_reports": len(list_crashes(base_dir, 500)),
            "production_security": production_security_status(base_dir, app=None, app_version=app_version),
            "frontend_assets": frontend_asset_status(base_dir),
            "offline_assets": offline_asset_status(base_dir),
            "ui_performance": analyze_ui_performance(base_dir),
            "ui_state_virtualization": ui_state_virtualization_status(base_dir),
            "table_views": table_views_status(base_dir),
            "table_export": table_export_status(base_dir),
            "table_presets": table_presets_status(base_dir),
            "env": {
                "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
                "openai": bool(os.getenv("OPENAI_API_KEY")),
                "gemini": bool(os.getenv("GEMINI_API_KEY")),
                "google_psi": bool(os.getenv("GOOGLE_PSI_API_KEY")),
                "google_crux": bool(os.getenv("GOOGLE_CRUX_API_KEY")),
                "gsc_access_token": bool(os.getenv("GSC_ACCESS_TOKEN") or os.getenv("GOOGLE_SEARCH_CONSOLE_ACCESS_TOKEN") or get_google_access_token_from_store(False)),
                "gsc_site_url": bool(os.getenv("GSC_SITE_URL")),
                "ga4_access_token": bool(os.getenv("GA4_ACCESS_TOKEN") or os.getenv("GOOGLE_ANALYTICS_ACCESS_TOKEN") or get_google_access_token_from_store(False)),
                "backlink_api_key": bool(os.getenv("BACKLINK_API_KEY") or os.getenv("AHREFS_API_KEY") or os.getenv("SEMRUSH_API_KEY") or os.getenv("MAJESTIC_API_KEY") or os.getenv("MOZ_API_KEY")),
                "serp_api_key": bool(os.getenv("SERP_API_KEY") or os.getenv("SERPAPI_API_KEY") or os.getenv("DATAFORSEO_API_KEY") or os.getenv("DATAFORSEO_LOGIN") or os.getenv("AHREFS_API_KEY")),
                "ga4_property_id": bool(os.getenv("GA4_PROPERTY_ID")),
                "access_log_path": bool(os.getenv("ACCESS_LOG_PATH")),
            },
        })

    @bp.get("/api/control-registry")
    def api_control_registry():
        return jsonify(build_control_registry_payload(app_version))

    @bp.get("/api/help/controls")
    def api_help_controls():
        return jsonify(build_help_payload(app_version))

    return bp
