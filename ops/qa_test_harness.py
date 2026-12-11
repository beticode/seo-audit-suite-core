from __future__ import annotations

import ast
import csv
import importlib
import io
import json
import os
import re
import sys
import time
import traceback
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

APP_STAGE = "stage57-profile-readiness"
ROOT = Path(__file__).resolve().parents[1]
QA_DIR = ROOT / "data" / "qa_runs"

REQUIRED_FILES = [
    "web_app.py",
    "services/llm_client.py",
    "services/authority_providers.py",
    "services/integration_services.py",
    "ops/project_profiles.py",
    "services/segment_explorer.py",
    "ops/batch_manager.py",
    "reports/report_pack_builder.py",
    "reports/client_bundle_builder.py",
    "reports/white_label_report.py",
    "reports/server_pdf_exporter.py",
    "ops/desktop_packaging.py",
    "ops/pyinstaller_builder.py",
    "ops/desktop_shell_packaging.py",
    "desktop_shell_launcher.py",
    "ops/local_settings_backup.py",
    "ops/crash_diagnostics.py",
    "ops/production_hardening.py",
    "frontend/frontend_assets.py",
    "frontend/offline_assets.py",
    "frontend/ui_performance_budget.py",
    "frontend/frontend_lazy_modules.py",
    "frontend/frontend_state_virtualization.py",
    "frontend/frontend_table_views.py",
    "frontend/frontend_table_export.py",
    "frontend/frontend_table_presets.py",
    "static/assets/table-views-manifest.json",
    "static/assets/table-export-manifest.json",
    "static/assets/table-presets-manifest.json",
    "static/assets/team-preset-library-manifest.json",
    "run_desktop_app.py",
    "static/assets/app.bundle.css",
    "static/assets/app.bundle.js",
    "static/assets/modules/control-registry.js",
    "static/assets/modules/depth-and-readiness.js",
    "static/assets/modules/depth-and-readiness.css",
    "static/assets/modules/charts.js",
    "static/assets/modules/charts.css",
    "static/assets/modules/route-core.js",
    "static/assets/modules/route-workflow.js",
    "static/assets/modules/route-admin.js",
    "templates/index.html",
    "requirements.txt",
    ".env.example",
    "core/audit_models.py",
    "core/audit_config.py",
    "core/issue_builder.py",
    "reports/report_export_helpers.py",
    "core/crawler_engine.py",
    "analyzers/technical_seo_analyzer.py",
    "analyzers/content_quality_analyzer.py",
    "analyzers/accessibility_static_analyzer.py",
    "analyzers/link_image_analyzer.py",
    "analyzers/structured_data_analyzer.py",
    "analyzers/security_privacy_analyzer.py",
    "analyzers/onpage_head_analyzer.py",
    "analyzers/content_trust_analyzer.py",
    "services/render_compare_service.py",
    "services/pagespeed_crux_service.py",
    "services/analytics_log_service.py",
    "services/authority_serp_service.py",
    "core/control_status_model.py",
    "frontend/audit_control_registry.py",
    "core/job_store.py",
    "routes/__init__.py",
    "routes/core_routes.py",
    "routes/frontend_feature_routes.py",
    "routes/export_routes.py",
    "routes/audit_job_routes.py",
    "routes/production_routes.py",
    "routes/qa_routes.py",
    "routes/recovery_routes.py",
    "routes/packaging_routes.py",
    "routes/backup_routes.py",
    "routes/integration_routes.py",
    "routes/project_routes.py",
    "routes/analysis_routes.py",
    "routes/batch_routes.py",
    "routes/reportpack_routes.py",
    "pyproject.toml",
    "tests/test_stage43_quality_pass.py",
    "tests/test_stage44_ui_controls.py",
    "tests/test_stage45_menu_groups.py",
    "tests/test_stage46_control_status.py",
    "tests/test_stage47_backend_control_registry.py",
    "tests/test_stage48_route_blueprints.py",
    "tests/test_stage49_unified_llm_client.py",
    "tests/test_stage50_audit_config.py",
    "tests/test_stage57_profile_readiness.py",
]

CONSOLIDATED_DOC_FILES = ["README.md", "KURULUM.md", "UYGULAMA.md"]

OPTIONAL_STAGE_FILES = [
    "CHANGELOG_STAGE_01.md",
    "CHANGELOG_STAGE_02.md",
    "CHANGELOG_STAGE_03.md",
    "CHANGELOG_STAGE_04.md",
    "CHANGELOG_STAGE_05.md",
    "CHANGELOG_STAGE_06.md",
    "CHANGELOG_STAGE_07.md",
    "CHANGELOG_STAGE_08.md",
    "CHANGELOG_STAGE_09.md",
    "CHANGELOG_STAGE_10.md",
    "CHANGELOG_STAGE_11.md",
    "CHANGELOG_STAGE_12.md",
    "CHANGELOG_STAGE_13.md",
    "CHANGELOG_STAGE_14.md",
    "CHANGELOG_STAGE_15.md",
    "CHANGELOG_STAGE_16.md",
    "CHANGELOG_STAGE_17.md",
    "CHANGELOG_STAGE_18.md",
    "CHANGELOG_STAGE_19.md",
    "CHANGELOG_STAGE_20.md",
    "CHANGELOG_STAGE_21.md",
    "CHANGELOG_STAGE_22.md",
    "CHANGELOG_STAGE_23.md",
    "CHANGELOG_STAGE_24.md",
    "CHANGELOG_STAGE_25.md",
    "CHANGELOG_STAGE_26.md",
    "CHANGELOG_STAGE_27.md",
    "CHANGELOG_STAGE_28.md",
    "CHANGELOG_STAGE_29.md",
    "CHANGELOG_STAGE_30.md",
    "CHANGELOG_STAGE_31.md",
    "CHANGELOG_STAGE_32.md",
    "CHANGELOG_STAGE_33.md",
    "CHANGELOG_STAGE_34.md",
]

REQUIRED_MODULES = [
    "frontend.help_controls",
    "services.url_safety",
    "core.audit_models",
    "core.issue_builder",
    "reports.report_export_helpers",
    "core.crawler_engine",
    "core.app_settings",
    "core.audit_helpers",
    "core.audit_worker",
    "analyzers.accessibility_static_analyzer",
    "analyzers.content_quality_analyzer",
    "analyzers.technical_seo_analyzer",
    "analyzers.link_image_analyzer",
    "analyzers.structured_data_analyzer",
    "analyzers.security_privacy_analyzer",
    "analyzers.onpage_head_analyzer",
    "analyzers.content_trust_analyzer",
    "services.render_compare_service",
    "services.pagespeed_crux_service",
    "services.analytics_log_service",
    "services.authority_serp_service",
    "core.control_status_model",
    "frontend.audit_control_registry",
    "routes.core_routes",
    "routes.frontend_feature_routes",
    "routes.export_routes",
    "routes.packaging_routes",
    "routes.backup_routes",
    "routes.integration_routes",
    "routes.project_routes",
    "routes.analysis_routes",
    "routes.batch_routes",
    "routes.reportpack_routes",
    "services.llm_client",
    "services.authority_providers",
    "services.integration_services",
    "ops.project_profiles",
    "services.segment_explorer",
    "ops.batch_manager",
    "reports.report_pack_builder",
    "reports.client_bundle_builder",
    "reports.white_label_report",
    "reports.server_pdf_exporter",
    "ops.desktop_packaging",
    "ops.pyinstaller_builder",
    "ops.desktop_shell_packaging",
    "desktop_shell_launcher",
    "ops.local_settings_backup",
    "ops.crash_diagnostics",
    "ops.production_hardening",
    "frontend.frontend_assets",
    "frontend.offline_assets",
    "frontend.ui_performance_budget",
    "frontend.frontend_lazy_modules",
    "frontend.frontend_state_virtualization",
    "frontend.frontend_table_views",
    "frontend.frontend_table_export",
    "frontend.frontend_table_presets",
    "frontend.frontend_team_preset_library",
]

REQUIRED_ROUTES = [
    "/",
    "/api/audit",
    "/api/status/<job_id>",
    "/api/health",
    "/api/control-registry",
    "/api/help/controls",
    "/api/desktop/status",
    "/api/desktop/build-package",
    "/api/desktop/packages",
    "/api/exe/status",
    "/api/exe/build",
    "/api/exe/builds",
    "/api/shell/status",
    "/api/shell/build-package",
    "/api/shell/packages",
    "/api/local-settings",
    "/api/backups",
    "/api/backups/create",
    "/api/stop/<job_id>",
    "/api/integrations/status",
    "/api/integrations/test",
    "/api/projects",
    "/api/explorer/<job_id>",
    "/api/compare/<job_id>",
    "/api/batches",
    "/api/report-packs",
    "/api/report-packs/<pack_id>/export",
    "/api/report-packs/<pack_id>/white-label/export",
    "/api/export/<job_id>",
    "/api/qa/status",
    "/api/qa/run",
    "/api/qa/runs",
    "/api/qa/runs/<run_id>",
    "/api/qa/runs/<run_id>/export",
    "/api/recovery/status",
    "/api/recovery/diagnostics",
    "/api/recovery/support-bundle",
    "/api/recovery/crashes",
    "/api/recovery/crashes/<crash_id>",
    "/api/recovery/safe-mode",
    "/api/production/status",
    "/api/production/checklist",
    "/api/production/events",
    "/api/frontend-assets/status",
    "/api/frontend-assets/manifest",
    "/api/offline-assets/status",
    "/api/offline-assets/manifest",
    "/api/ui-performance/status",
    "/api/ui-performance/manifest",
    "/api/ui-performance/export",
    "/api/lazy-modules/status",
    "/api/lazy-modules/manifest",
    "/api/ui-state/status",
    "/api/ui-state/manifest",
    "/api/table-views/status",
    "/api/table-views/manifest",
    "/api/table-export/status",
    "/api/table-export/manifest",
    "/api/table-export/export",
    "/api/table-presets/status",
    "/api/table-presets/manifest",
    "/api/table-presets/export",
    "/api/team-preset-library/status",
    "/api/team-preset-library/manifest",
    "/api/team-preset-library/export",
]

REQUIRED_TEMPLATE_MARKERS = [
    "Batch Queue",
    "Report Packs",
    "White Label",
    "PDF Report",
    "Rendered HTML",
    "Accessibility / WCAG",
    "Analytics / Logs",
    "Authority / SERP",
    "Segment Explorer",
    "Crawl Compare",
    "Desktop Pack",
    "EXE Builder",
    "Desktop Shell",
    "Local Settings",
    "Recovery",
    "Safe Mode",
    "Production",
    "Security Lockdown",
    "Assets / CSP",
    "Offline Assets",
    "UI Budget",
    "JS Modules",
    "UI State",
    "Table Views",
    "Table Export",
    "Table Presets",
    "Preset Library",
    "Filtered Export",
    "Saved filter presets",
    "Kontrol Sözlüğü",
    "Yardım",
    "assets/app.bundle.css",
    "assets/app.bundle.js",
]

REQUIRED_RUNTIME_DIRS = [
    "data/projects",
    "data/batches",
    "data/report_packs",
    "data/report_bundles",
    "data/white_label_bundles",
    "data/pdf_exports",
    "data/qa_runs",
    "data/desktop_packages",
    "data/exe_builds",
    "data/shell_packages",
    "data/local_settings",
    "data/backups",
    "data/crash_reports",
    "data/support_bundles",
    "data/diagnostics",
    "data/safe_mode",
    "data/security_events",
]

SENSITIVE_KEYWORDS = ("api_key", "apikey", "secret", "password", "refresh_token", "access_token", "authorization")


@dataclass
class QACheck:
    code: str
    title: str
    status: str
    severity: str = "notice"
    detail: str = ""
    duration_ms: int = 0
    evidence: dict[str, Any] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.status == "pass"


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _duration_ms(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)


def _check(code: str, title: str, status: str, severity: str = "notice", detail: str = "", start: float | None = None, **evidence: Any) -> QACheck:
    return QACheck(
        code=code,
        title=title,
        status=status,
        severity=severity,
        detail=detail,
        duration_ms=_duration_ms(start) if start else 0,
        evidence={k: v for k, v in evidence.items() if v not in (None, "", [], {})},
    )


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def check_required_files(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    missing = [p for p in REQUIRED_FILES if not (root / p).exists()]
    status = "pass" if not missing else "fail"
    return [_check("qa_required_files", "Zorunlu dosyalar mevcut", status, "error" if missing else "notice", f"Eksik dosya: {', '.join(missing)}" if missing else "Tüm zorunlu dosyalar mevcut.", started, missing=missing, required_count=len(REQUIRED_FILES))]


def check_python_syntax(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    py_files = [p for p in root.glob("*.py") if p.name != "__init__.py"]
    errors: list[dict[str, Any]] = []
    for path in py_files:
        try:
            ast.parse(_read_text(path), filename=str(path))
        except SyntaxError as exc:
            errors.append({"file": path.name, "line": exc.lineno, "message": exc.msg})
        except Exception as exc:
            errors.append({"file": path.name, "message": str(exc)})
    return [_check("qa_python_syntax", "Python syntax kontrolü", "pass" if not errors else "fail", "error" if errors else "notice", "Python dosyalarında syntax hatası yok." if not errors else "Python syntax hatası bulundu.", started, errors=errors, file_count=len(py_files))]


def check_module_imports(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    errors: list[dict[str, Any]] = []
    imported: list[str] = []
    for module_name in REQUIRED_MODULES:
        try:
            importlib.import_module(module_name)
            imported.append(module_name)
        except Exception as exc:
            errors.append({
                "module": module_name,
                "error": str(exc),
                "trace": "".join(traceback.format_exception_only(type(exc), exc)).strip(),
            })
    return [_check("qa_module_imports", "Bağımsız modül import testi", "pass" if not errors else "fail", "error" if errors else "notice", "Tüm destek modülleri import edilebildi." if not errors else "Bazı destek modülleri import edilemedi.", started, imported=imported, errors=errors)]


def check_flask_routes(app: Any | None) -> list[QACheck]:
    started = time.perf_counter()
    try:
        if app is None:
            try:
                from web_app import app as imported_app  # type: ignore
                app = imported_app
            except Exception as exc:
                return [_check("qa_flask_routes", "Flask route registry kontrolü", "fail", "error", f"Flask uygulaması import edilemedi; requirements kurulmalı ve route testleri zorunludur: {exc}", started)]
        routes = sorted(str(rule.rule) for rule in app.url_map.iter_rules())
        missing = [route for route in REQUIRED_ROUTES if route not in routes]
        return [_check("qa_flask_routes", "Flask route registry kontrolü", "pass" if not missing else "fail", "error" if missing else "notice", "Beklenen API route'ları kayıtlı." if not missing else "Beklenen bazı API route'ları eksik.", started, route_count=len(routes), missing=missing)]
    except Exception as exc:
        return [_check("qa_flask_routes", "Flask route registry kontrolü", "fail", "error", str(exc), started)]


def check_template_markers(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    template = root / "templates" / "index.html"
    if not template.exists():
        return [_check("qa_template_markers", "Frontend marker kontrolü", "fail", "error", "templates/index.html bulunamadı.", started)]
    text = _read_text(template)
    asset_js = root / "static" / "assets" / "app.bundle.js"
    if asset_js.exists():
        text += "\n" + _read_text(asset_js)
    missing = [marker for marker in REQUIRED_TEMPLATE_MARKERS if marker not in text]
    duplicate_const = re.findall(r"\bconst\s+([A-Za-z_$][\w$]*)\s*=", text)
    duplicate_names = sorted({name for name in duplicate_const if duplicate_const.count(name) > 1})
    status = "pass" if not missing else "fail"
    detail = "Frontend ana marker'ları mevcut."
    if missing:
        detail = "Frontend bazı beklenen bölüm/etiketleri içermiyor."
    if duplicate_names:
        detail += f" Tekrarlı const adayları: {', '.join(duplicate_names[:8])}."
    return [_check("qa_template_markers", "Frontend marker kontrolü", status, "error" if missing else "notice", detail, started, missing=missing, duplicate_const_candidates=duplicate_names[:20])]



def check_frontend_asset_split(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_assets import frontend_asset_status
        status = frontend_asset_status(root)
        ok = bool(status.get("csp_ready"))
        inline = status.get("inline_scan") or {}
        return [_check(
            "qa_frontend_asset_split",
            "Frontend asset split / CSP readiness",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            status.get("summary", ""),
            started,
            inline_scan=inline,
            assets=status.get("assets"),
        )]
    except Exception as exc:
        return [_check("qa_frontend_asset_split", "Frontend asset split / CSP readiness", "fail", "error", str(exc), started)]


def check_offline_assets(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.offline_assets import offline_asset_status
        status = offline_asset_status(root)
        ok = bool(status.get("offline_ready"))
        deps = status.get("dependencies") or {}
        return [_check(
            "qa_offline_assets",
            "Offline asset / local font kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            status.get("summary", ""),
            started,
            remote_dependency_count=deps.get("remote_dependency_count"),
            google_font_dependency_count=deps.get("google_font_dependency_count"),
            font_strategy=status.get("font_strategy"),
        )]
    except Exception as exc:
        return [_check("qa_offline_assets", "Offline asset / local font kontrolü", "fail", "error", str(exc), started)]


def check_ui_performance_budget(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.ui_performance_budget import analyze_ui_performance
        status = analyze_ui_performance(root)
        ok = bool(status.get("ok"))
        counts = status.get("check_counts") or {}
        return [_check(
            "qa_ui_performance_budget",
            "UI performance budget kontrolü",
            "pass" if ok else ("warn" if counts.get("fail", 0) == 0 else "fail"),
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · pass {counts.get('pass',0)} / warn {counts.get('warn',0)} / fail {counts.get('fail',0)}",
            started,
            totals=status.get("totals", {}),
            budgets=status.get("budgets", {}),
        )]
    except Exception as exc:
        return [_check("qa_ui_performance_budget", "UI performance budget kontrolü", "fail", "error", str(exc), started)]



def check_lazy_modules(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_lazy_modules import lazy_module_status
        status = lazy_module_status(root)
        ok = bool(status.get("ok"))
        totals = status.get("totals") or {}
        return [_check(
            "qa_lazy_modules",
            "Frontend lazy module / route split kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · modules {totals.get('existing_module_count',0)}/{totals.get('module_count',0)} · gzip {totals.get('total_gzip_bytes',0)} bytes",
            started,
            totals=totals,
            checks=status.get("checks", []),
        )]
    except Exception as exc:
        return [_check("qa_lazy_modules", "Frontend lazy module / route split kontrolü", "fail", "error", str(exc), started)]



def check_ui_state_virtualization(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_state_virtualization import ui_state_virtualization_status
        status = ui_state_virtualization_status(root)
        ok = bool(status.get("ok"))
        metrics = status.get("metrics") or {}
        thresholds = status.get("thresholds") or {}
        return [_check(
            "qa_ui_state_virtualization",
            "UI state store / virtual table kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · threshold {thresholds.get('virtual_threshold_rows','-')} · page {thresholds.get('virtual_page_size_rows','-')} · virtual {metrics.get('virtualized_render_table')}",
            started,
            metrics=metrics,
            thresholds=thresholds,
            checks=status.get("checks", []),
        )]
    except Exception as exc:
        return [_check("qa_ui_state_virtualization", "UI state store / virtual table kontrolü", "fail", "error", str(exc), started)]



def check_table_views(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_table_views import table_views_status
        status = table_views_status(root)
        ok = bool(status.get("ok"))
        counts = status.get("counts") or {}
        metrics = status.get("metrics") or {}
        return [_check(
            "qa_table_views",
            "Table filtering / column visibility / saved views kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · checks {counts.get('pass',0)}/{counts.get('total',0)} · renderTable {metrics.get('render_table_calls',0)}",
            started,
            metrics=metrics,
            counts=counts,
            checks=status.get("checks", []),
        )]
    except Exception as exc:
        return [_check("qa_table_views", "Table filtering / column visibility / saved views kontrolü", "fail", "error", str(exc), started)]

def check_table_export(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_table_export import table_export_status
        status = table_export_status(root)
        ok = bool(status.get("ok"))
        counts = status.get("counts") or {}
        metrics = status.get("metrics") or {}
        return [_check(
            "qa_table_export",
            "Advanced table export / filtered export kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · checks {counts.get('pass',0)}/{counts.get('total',0)} · actions {metrics.get('client_export_action_count',0)}",
            started,
            metrics=metrics,
            counts=counts,
            checks=status.get("checks", []),
        )]
    except Exception as exc:
        return [_check("qa_table_export", "Advanced table export / filtered export kontrolü", "fail", "error", str(exc), started)]


def check_table_presets(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_table_presets import table_presets_status
        status = table_presets_status(root)
        ok = bool(status.get("ok"))
        counts = status.get("counts") or {}
        metrics = status.get("metrics") or {}
        return [_check(
            "qa_table_presets",
            "Saved filter presets / team view templates kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · checks {counts.get('pass',0)}/{counts.get('total',0)} · actions {metrics.get('preset_action_count',0)}",
            started,
            metrics=metrics,
            counts=counts,
            checks=status.get("checks", []),
        )]
    except Exception as exc:
        return [_check("qa_table_presets", "Saved filter presets / team view templates kontrolü", "fail", "error", str(exc), started)]



def check_team_preset_library(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    try:
        from frontend.frontend_team_preset_library import team_preset_library_status
        status = team_preset_library_status(root)
        ok = bool(status.get("ok"))
        counts = status.get("counts") or {}
        metrics = status.get("metrics") or {}
        return [_check(
            "qa_team_preset_library",
            "Team preset library / project-level shared views kontrolü",
            "pass" if ok else "warn",
            "warning" if not ok else "notice",
            f"Skor {status.get('score')}/100 · checks {counts.get('pass',0)}/{counts.get('total',0)} · actions {metrics.get('library_action_count',0)}",
            started,
            metrics=metrics,
            counts=counts,
            checks=status.get("checks", []),
        )]
    except Exception as exc:
        return [_check("qa_team_preset_library", "Team preset library / project-level shared views kontrolü", "fail", "error", str(exc), started)]

def check_requirements(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    req_path = root / "requirements.txt"
    if not req_path.exists():
        return [_check("qa_requirements", "requirements.txt kontrolü", "fail", "error", "requirements.txt bulunamadı.", started)]
    text = _read_text(req_path).lower()
    expected = ["flask", "requests", "beautifulsoup4", "defusedxml", "chardet", "playwright"]
    missing = [item for item in expected if item not in text]
    return [_check("qa_requirements", "requirements.txt kontrolü", "pass" if not missing else "warn", "warning" if missing else "notice", "Temel bağımlılıklar listelenmiş." if not missing else "Bazı önerilen bağımlılıklar listelenmemiş.", started, missing=missing, expected=expected)]


def check_env_example(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    env_path = root / ".env.example"
    if not env_path.exists():
        return [_check("qa_env_example", ".env.example kontrolü", "warn", "warning", ".env.example bulunamadı.", started)]
    text = _read_text(env_path)
    expected = ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GOOGLE_PSI_API_KEY", "GOOGLE_CRUX_API_KEY", "GOOGLE_OAUTH_CLIENT_ID", "AHREFS_API_KEY", "SERPAPI_API_KEY"]
    missing = [item for item in expected if item not in text]
    leaked_values = []
    for line in text.splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#") or "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        if any(k in key.lower() for k in SENSITIVE_KEYWORDS) and value.strip() and "BURAYA" not in value.upper() and "..." not in value:
            leaked_values.append(key.strip())
    status = "pass"
    severity = "notice"
    detail = "Ortam değişkeni örneği uygun görünüyor."
    if missing:
        status = "warn"; severity = "warning"; detail = "Bazı önerilen ortam değişkenleri örnekte eksik."
    if leaked_values:
        status = "fail"; severity = "error"; detail = "Örnek env dosyasında gerçek secret benzeri değer olabilir."
    return [_check("qa_env_example", ".env.example kontrolü", status, severity, detail, started, missing=missing, possible_secret_keys=leaked_values)]


def check_runtime_dirs(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    errors = []
    created = []
    for rel in REQUIRED_RUNTIME_DIRS:
        path = root / rel
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            created.append(rel)
        except Exception as exc:
            errors.append({"dir": rel, "error": str(exc)})
    return [_check("qa_runtime_dirs", "Runtime klasör yazılabilirlik kontrolü", "pass" if not errors else "fail", "error" if errors else "notice", "Runtime klasörleri oluşturulabilir/yazılabilir." if not errors else "Bazı runtime klasörleri yazılamıyor.", started, checked=created, errors=errors)]


def check_changelog(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    missing = [p for p in OPTIONAL_STAGE_FILES if not (root / p).exists()]
    status = "pass" if not missing else "warn"
    return [_check("qa_changelog_chain", "Aşama changelog zinciri", status, "warning" if missing else "notice", "Stage changelog zinciri tamam." if not missing else "Bazı stage changelog dosyaları eksik.", started, missing=missing, present=len(OPTIONAL_STAGE_FILES)-len(missing), expected=len(OPTIONAL_STAGE_FILES))]


def check_security_hygiene(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    gitignore = root / ".gitignore"
    text = _read_text(gitignore) if gitignore.exists() else ""
    required_patterns = [".env", "data/google_oauth_token.json", "data/report_bundles/", "data/pdf_exports/", "data/qa_runs/", "data/desktop_packages/", "data/exe_builds/", "data/crash_reports/", "data/support_bundles/", "data/diagnostics/", "data/safe_mode/"]
    missing = [pat for pat in required_patterns if pat not in text]
    findings = []
    for candidate in [root / ".env", root / "data" / "google_oauth_token.json"]:
        if candidate.exists():
            findings.append(str(candidate.relative_to(root)))
    status = "pass"
    severity = "notice"
    detail = "Gizli dosya hijyeni uygun görünüyor."
    if missing:
        status = "warn"; severity = "warning"; detail = "Bazı runtime/secret pattern'ları .gitignore içinde eksik."
    if findings:
        status = "warn"; severity = "warning"; detail += " Çalışma klasöründe yerel secret dosyası mevcut; Git'e eklenmemeli."
    return [_check("qa_security_hygiene", "Secret ve runtime dosya hijyeni", status, severity, detail, started, missing_gitignore_patterns=missing, local_secret_files=findings)]


def _score(checks: list[QACheck]) -> dict[str, Any]:
    scored = [c for c in checks if c.status != "skip"]
    total = len(scored)
    pass_count = sum(1 for c in scored if c.status == "pass")
    warn_count = sum(1 for c in scored if c.status == "warn")
    fail_count = sum(1 for c in scored if c.status == "fail")
    error_count = sum(1 for c in scored if c.status == "fail" and c.severity == "error")
    score = 100
    score -= fail_count * 18
    score -= warn_count * 6
    score = max(0, min(100, score))
    verdict = "pass" if fail_count == 0 else "fail"
    if fail_count == 0 and warn_count:
        verdict = "warn"
    return {
        "score": score,
        "verdict": verdict,
        "total": total,
        "passed": pass_count,
        "warnings": warn_count,
        "failed": fail_count,
        "errors": error_count,
        "skipped": sum(1 for c in checks if c.status == "skip"),
    }


def _save_run(payload: dict[str, Any]) -> None:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    path = QA_DIR / f"{payload['run_id']}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")



def check_consolidated_docs(root: Path) -> list[QACheck]:
    started = time.perf_counter()
    md_files = sorted(p.name for p in root.glob("*.md"))
    missing = [p for p in CONSOLIDATED_DOC_FILES if not (root / p).exists()]
    extra = [p for p in md_files if p not in CONSOLIDATED_DOC_FILES]
    status = "pass" if not missing and not extra else "fail"
    detail = "Dokümantasyon tek README.md dosyasında konsolide edilmiş." if status == "pass" else "Kök klasörde README.md dışında dağınık markdown dosyası var veya README.md eksik."
    return [_check("qa_consolidated_docs", "Tek kullanım rehberi / doküman temizliği", status, "warning" if status != "pass" else "notice", detail, started, missing=missing, extra_markdown_files=extra, markdown_count=len(md_files))]

def run_qa_suite(app: Any | None = None, root: str | Path | None = None, include_imports: bool = True) -> dict[str, Any]:
    root_path = Path(root).resolve() if root else ROOT
    started_at = time.perf_counter()
    checks: list[QACheck] = []
    checks.extend(check_required_files(root_path))
    checks.extend(check_consolidated_docs(root_path))
    checks.extend(check_python_syntax(root_path))
    if include_imports:
        checks.extend(check_module_imports(root_path))
    checks.extend(check_flask_routes(app))
    checks.extend(check_template_markers(root_path))
    checks.extend(check_frontend_asset_split(root_path))
    checks.extend(check_offline_assets(root_path))
    checks.extend(check_ui_performance_budget(root_path))
    checks.extend(check_lazy_modules(root_path))
    checks.extend(check_ui_state_virtualization(root_path))
    checks.extend(check_table_views(root_path))
    checks.extend(check_table_export(root_path))
    checks.extend(check_table_presets(root_path))
    checks.extend(check_team_preset_library(root_path))
    checks.extend(check_requirements(root_path))
    checks.extend(check_env_example(root_path))
    checks.extend(check_runtime_dirs(root_path))
    checks.extend(check_security_hygiene(root_path))
    summary = _score(checks)
    payload = {
        "run_id": "qa_" + uuid.uuid4().hex[:12],
        "stage": APP_STAGE,
        "generated_at": _now_iso(),
        "duration_ms": _duration_ms(started_at),
        "root": str(root_path),
        "summary": summary,
        "checks": [asdict(c) for c in checks],
    }
    _save_run(payload)
    return payload


def list_qa_runs(limit: int = 20) -> list[dict[str, Any]]:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for path in sorted(QA_DIR.glob("qa_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            rows.append({
                "run_id": data.get("run_id"),
                "generated_at": data.get("generated_at"),
                "duration_ms": data.get("duration_ms"),
                "stage": data.get("stage"),
                **(data.get("summary") or {}),
            })
        except Exception:
            continue
    return rows


def load_qa_run(run_id: str) -> dict[str, Any] | None:
    if not run_id:
        return None
    safe = re.sub(r"[^a-zA-Z0-9_-]", "", run_id)
    path = QA_DIR / f"{safe}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def qa_markdown_report(payload: dict[str, Any]) -> str:
    summary = payload.get("summary") or {}
    lines = [
        f"# QA Regression Report — {payload.get('run_id', '-')}",
        "",
        f"- Stage: {payload.get('stage', '-')}",
        f"- Oluşturma: {payload.get('generated_at', '-')}",
        f"- Süre: {payload.get('duration_ms', 0)} ms",
        f"- Skor: {summary.get('score', '-')} / 100",
        f"- Karar: {summary.get('verdict', '-')}",
        f"- Pass/Warn/Fail: {summary.get('passed', 0)} / {summary.get('warnings', 0)} / {summary.get('failed', 0)}",
        "",
        "## Kontroller",
        "",
    ]
    for item in payload.get("checks", []) or []:
        status = item.get("status", "-").upper()
        lines.append(f"### {status} — {item.get('title', item.get('code', '-'))}")
        lines.append(f"- Kod: `{item.get('code', '-')}`")
        lines.append(f"- Severity: {item.get('severity', '-')}")
        lines.append(f"- Süre: {item.get('duration_ms', 0)} ms")
        if item.get("detail"):
            lines.append(f"- Detay: {item.get('detail')}")
        evidence = item.get("evidence") or {}
        if evidence:
            compact = json.dumps(evidence, ensure_ascii=False)
            lines.append(f"- Kanıt: `{compact[:900]}`")
        lines.append("")
    return "\n".join(lines)


def qa_csv_text(payload: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["run_id", "code", "title", "status", "severity", "duration_ms", "detail", "evidence"])
    writer.writeheader()
    for item in payload.get("checks", []) or []:
        writer.writerow({
            "run_id": payload.get("run_id"),
            "code": item.get("code"),
            "title": item.get("title"),
            "status": item.get("status"),
            "severity": item.get("severity"),
            "duration_ms": item.get("duration_ms"),
            "detail": item.get("detail"),
            "evidence": json.dumps(item.get("evidence") or {}, ensure_ascii=False),
        })
    return buf.getvalue()


if __name__ == "__main__":
    result = run_qa_suite(app=None)
    print(qa_markdown_report(result))
    raise SystemExit(0 if result.get("summary", {}).get("verdict") in {"pass", "warn"} else 1)
