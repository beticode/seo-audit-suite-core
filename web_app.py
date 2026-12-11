from __future__ import annotations

import os
import re
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import asdict
from pathlib import Path
from typing import Any, Optional

try:
    import defusedxml.ElementTree as ET
except Exception:
    import xml.etree.ElementTree as ET

try:
    import chardet
except Exception:
    chardet = None

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from ops.batch_manager import BatchManager
from reports.report_pack_builder import ReportPackStore
from ops.crash_diagnostics import record_crash
from ops.production_hardening import SimpleRateLimiter, apply_security_headers, client_key_from_request, endpoint_requires_admin, get_security_config, has_valid_admin_token, record_security_event, request_has_traversal

# .env desteği: python-dotenv kuruluysa onu kullanır; kurulu değilse basit KEY=VALUE satırlarını yükler.
def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except Exception:
        pass

try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    _load_env_file()

from services.llm_client import normalise_llm_options


from ops.project_profiles import effective_settings, get_project, record_project_run

from core.audit_config import AuditConfig
from core.edition_policy import EDITION, EDITION_NAME, SUPPORTS_ENTERPRISE_INTEGRATIONS, enforce_payload
from services.url_safety import normalize_url, validate_url

from routes.core_routes import create_core_routes
from routes.frontend_feature_routes import create_frontend_feature_routes
from routes.export_routes import create_export_routes
from routes.audit_job_routes import create_audit_job_routes
from routes.production_routes import create_production_routes
from routes.qa_routes import create_qa_routes
from routes.recovery_routes import create_recovery_routes
from routes.reportpack_routes import create_reportpack_routes
from routes.batch_routes import create_batch_routes
from routes.analysis_routes import create_analysis_routes
from routes.project_routes import create_project_routes
from routes.integration_routes import create_integration_routes
from routes.backup_routes import create_backup_routes
from routes.packaging_routes import create_packaging_routes
from routes.indexnow_routes import create_indexnow_routes

from services.analytics_log_service import ACCESS_LOG_DEFAULT_MAX_LINES
from core.app_settings import ACCESSIBILITY_DEFAULT_MODE, ANALYTICS_DEFAULT_MODE, APP_TITLE, APP_VERSION, AUTHORITY_SERP_DEFAULT_MODE, BASE_DIR, CRAWL_DELAY, DATA_DIR, GA4_DEFAULT_DAYS, GSC_DEFAULT_DAYS, GSC_INSPECTION_MAX_DEFAULT, HISTORY_DIR, JOB_STORE, LLM_CACHE_DIR, LOGGER, LOG_DIR, RENDER_DEFAULT_MODE, RENDER_DEFAULT_TIMEOUT_MS, RENDER_DEFAULT_WAIT_MS, RENDER_MAX_PAGES_DEFAULT, SECURITY_PRIVACY_DEFAULT_MODE, SERP_DEFAULT_COUNTRY, SERP_DEFAULT_DEVICE, SERP_DEFAULT_ENGINE, SERP_MAX_KEYWORDS_DEFAULT
from core.audit_helpers import domain_key, llm_model_default, safe_int
from core.audit_worker import (
    AuditWorker
)

MAX_CONCURRENT_JOBS = 5
MAX_JOBS_HISTORY = 30
JOB_TTL_SECONDS = 1800
EXPORT_DIR = DATA_DIR / "exports"
BATCH_DIR = DATA_DIR / "batches"
REPORT_PACK_DIR = DATA_DIR / "report_packs"
REPORT_BUNDLE_DIR = DATA_DIR / "report_bundles"
WHITE_LABEL_BUNDLE_DIR = DATA_DIR / "white_label_bundles"
PDF_EXPORT_DIR = DATA_DIR / "pdf_exports"
DESKTOP_PACKAGE_DIR = DATA_DIR / "desktop_packages"
EXE_BUILD_DIR = DATA_DIR / "exe_builds"
SHELL_PACKAGE_DIR = DATA_DIR / "shell_packages"
LOCAL_SETTINGS_DIR = DATA_DIR / "local_settings"
BACKUP_DIR = DATA_DIR / "backups"
CRASH_REPORT_DIR = DATA_DIR / "crash_reports"
SUPPORT_BUNDLE_DIR = DATA_DIR / "support_bundles"
DIAGNOSTICS_DIR = DATA_DIR / "diagnostics"
SAFE_MODE_DIR = DATA_DIR / "safe_mode"
SECURITY_EVENTS_DIR = DATA_DIR / "security_events"
for p in [DATA_DIR, HISTORY_DIR, EXPORT_DIR, LOG_DIR, LLM_CACHE_DIR, BATCH_DIR, REPORT_PACK_DIR, REPORT_BUNDLE_DIR, WHITE_LABEL_BUNDLE_DIR, PDF_EXPORT_DIR, DESKTOP_PACKAGE_DIR, EXE_BUILD_DIR, SHELL_PACKAGE_DIR, LOCAL_SETTINGS_DIR, BACKUP_DIR, CRASH_REPORT_DIR, SUPPORT_BUNDLE_DIR, DIAGNOSTICS_DIR, SAFE_MODE_DIR, SECURITY_EVENTS_DIR]:
    p.mkdir(parents=True, exist_ok=True)


LANG_PATH_RE = re.compile(r"/(tr|en|de|fr|es|ar|ru|it|pt|nl|pl|fa|uk|ja|zh|ko)(/|$)", re.I)


TURKISH_URL_RE = re.compile(r"[şŞğĞüÜçÇöÖıİ]", re.UNICODE)
SCHEMA_REQUIRED_FIELDS = {
    "article": ["headline", "author"],
    "newsarticle": ["headline", "author", "datePublished"],
    "blogposting": ["headline", "author"],
    "faqpage": ["mainEntity"],
    "howto": ["step"],
    "product": ["name"],
    "organization": ["name", "url"],
    "website": ["name", "url"],
    "webpage": ["name", "url"],
    "breadcrumblist": ["itemListElement"],
}

PLACEHOLDER_PATTERNS = [
    r"lorem ipsum",
    r"placeholder",
    r"coming soon",
    r"yakında",
    r"çok yakında",
    r"under construction",
    r"dummy text",
    r"örnek içerik",
    r"deneme içerik",
    r"tbd",
    r"todo",
    r"test page",
]

HREFLANG_CODE_RE = re.compile(
    r"^(x-default|[a-z]{2,3}(?:-[A-Za-z]{4})?(?:-(?:[A-Za-z]{2}|\d{3}))?)$",
    re.I,
)


TRACKER_DOMAIN_PATTERNS = [
    "googletagmanager.com", "google-analytics.com", "analytics.google.com", "stats.g.doubleclick.net",
    "googleadservices.com", "doubleclick.net", "connect.facebook.net", "facebook.com/tr", "fbq(",
    "clarity.ms", "hotjar.com", "static.hotjar.com", "yandex.ru/metrika", "mc.yandex", "metrika.yandex",
    "tiktok.com/i18n/pixel", "snap.licdn.com", "linkedin.com/px", "matomo", "plausible.io",
    "cloudflareinsights.com", "newrelic", "fullstory", "mouseflow", "crazyegg", "segment.com",
]
CONSENT_MANAGER_PATTERNS = [
    "cookie consent", "cookiebanner", "cookie-banner", "cookiebot", "onetrust", "cookieyes", "iubenda",
    "consentmanager", "didomi", "quantcast", "klaro", "tarteaucitron", "n3tconsent", "n3tcookie",
    "gdpr", "kvkk", "çerez", "cerez", "cookie preferences", "cookie settings", "privacy settings",
    "data-cookiecategory", "data-consent", "data-vf-consent", "consent-mode",
]
CONSENT_MODE_V2_PATTERNS = ["gtag('consent'", 'gtag("consent"', "analytics_storage", "ad_storage", "ad_user_data", "ad_personalization"]
SENSITIVE_COOKIE_RE = re.compile(r"(session|sess|sid|token|auth|login|user|joomla|php|csrf|xsrf|jwt)", re.I)
WEAK_REFERRER_POLICIES = {"", "unsafe-url", "no-referrer-when-downgrade", "origin"}


WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-žЀ-ӿÇĞİÖŞÜçğıöşü0-9]+", re.UNICODE)
GENERIC_ANCHOR_PATTERNS = [r"^click here$", r"^read more$", r"^learn more$", r"^more$", r"^devamını oku$", r"^devamı$", r"^buraya tıkla$", r"^incele$", r"^detay$", r"^detaylar$", r"^link$"]
GENERIC_IMAGE_PATTERNS = [r"^(img|image|dsc|pict|photo|screenshot|whatsapp-image|ekran-goruntusu|file)[-_ ]?\d*", r"^pxl_\d+", r"^wp-image-\d+", r"^untitled", r"^resim", r"^gorsel", r"^image\d*$"]


# Content Trust / E-E-A-T / Joomla-VF specific heuristics. These are deterministic
# signals, not a replacement for expert factual review.
OFFICIAL_SOURCE_DOMAINS = (
    "gov.tr", "gov", "europa.eu", "eur-lex.europa.eu", "ec.europa.eu",
    "tkdk.gov.tr", "tarimorman.gov.tr", "ab.gov.tr", "resmigazete.gov.tr",
    "mevzuat.gov.tr", "yok.gov.tr", "who.int", "fao.org", "woah.org", "oie.int"
)
ACADEMIC_SOURCE_DOMAINS = (
    "edu.tr", "edu", "dergipark.org.tr", "yok.gov.tr", "tez.yok.gov.tr",
    "scholar.google", "pubmed.ncbi.nlm.nih.gov", "ncbi.nlm.nih.gov", "doi.org",
    "researchgate.net", "springer.com", "cambridge.org", "sciencedirect.com",
    "tandfonline.com", "wiley.com", "mdpi.com"
)
WEAK_SOURCE_DOMAINS = (
    "wikipedia.org", "blogspot.", "wordpress.com", "medium.com", "facebook.com",
    "x.com", "twitter.com", "instagram.com", "youtube.com", "tiktok.com"
)
SOURCE_HEADING_RE = re.compile(r"\b(kaynak(?:ça|lar)?|referans(?:lar)?|bibliyografya|dipnot|atıf|references|bibliography|sources)\b", re.I)
YMYL_RE = re.compile(
    r"\b(sağlık|hastalık|tedavi|ilaç|doz|aşı|veteriner|klinik|mevzuat|kanun|yönetmelik|resm[iî]\s+gazete|"
    r"hibe|destek|başvuru|tkdk|ipard|ipa|ab\s+destek|kamu|finans|borsa|hisse|yatırım|hukuk|vergi)\b",
    re.I,
)
QUESTION_RE = re.compile(r"\?\s*$")


# ---------------------------------------------------------------------------
# Optional two-step LLM trust audit
# ---------------------------------------------------------------------------
LLM_ALLOWED_PROVIDERS = {"off", "openai", "anthropic", "claude", "gemini"}
LLM_PAGE_TEXT_LIMIT = 12000


def parse_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off", ""}:
            return False
        return default
    return bool(value)


LOG_LINE_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<time>[^\]]+)\]\s+"(?P<request>[^"]*)"\s+(?P<status>\d{3}|-)\s+(?P<size>\S+)(?:\s+"(?P<referrer>[^"]*)"\s+"(?P<ua>[^"]*)")?'
)
STATIC_LOG_EXTENSIONS = {'.css', '.js', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.avif', '.ico', '.woff', '.woff2', '.ttf', '.otf', '.mp4', '.webm', '.pdf', '.zip'}


app = Flask(__name__)
_SECURITY_CONFIG = get_security_config()
app.config["MAX_CONTENT_LENGTH"] = _SECURITY_CONFIG.max_content_length_mb * 1024 * 1024
_RATE_LIMITER = SimpleRateLimiter(_SECURITY_CONFIG.rate_limit_per_minute)
app.logger.handlers = []
for _handler in LOGGER.handlers:
    app.logger.addHandler(_handler)
app.logger.setLevel(LOGGER.level)
app.logger.propagate = False


@app.before_request
def production_hardening_before_request():
    if request_has_traversal(request):
        record_security_event(BASE_DIR, "path_traversal_blocked", {"path": request.path, "method": request.method}, "warning")
        return jsonify({"error": "Güvenli olmayan path ifadesi engellendi."}), 400
    cfg = get_security_config()
    if cfg.rate_limit_enabled and request.path.startswith("/api/"):
        allowed, meta = _RATE_LIMITER.allow(client_key_from_request(request), cfg.rate_limit_per_minute)
        if not allowed:
            record_security_event(BASE_DIR, "rate_limit_blocked", {"path": request.path, "method": request.method, "meta": meta}, "warning")
            return jsonify({"error": "Rate limit aşıldı.", "rate_limit": meta}), 429
    if endpoint_requires_admin(request) and not has_valid_admin_token(request):
        record_security_event(BASE_DIR, "admin_token_required", {"path": request.path, "method": request.method}, "warning")
        return jsonify({"error": "Admin token gerekli.", "hint": "X-Admin-Token veya Authorization: Bearer header kullanın."}), 401


@app.after_request
def production_hardening_after_request(response):
    return apply_security_headers(response)


@app.errorhandler(413)
def handle_request_entity_too_large(exc):
    record_security_event(BASE_DIR, "request_too_large", {"path": request.path, "method": request.method}, "warning")
    return jsonify({"error": "İstek gövdesi çok büyük.", "max_mb": get_security_config().max_content_length_mb}), 413


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return exc
    app.logger.exception("Beklenmeyen Flask hatası")
    try:
        crash = record_crash(BASE_DIR, exc, {
            "scope": "flask_error_handler",
            "path": getattr(request, "path", ""),
            "method": getattr(request, "method", ""),
            "endpoint": getattr(request, "endpoint", ""),
        })
        crash_id = crash.get("crash_id")
    except Exception:
        crash_id = ""
    return jsonify({
        "error": str(exc),
        "type": exc.__class__.__name__,
        "crash_id": crash_id,
    }), 500


JOBS: OrderedDict[str, AuditWorker] = OrderedDict()
JOBS_LOCK = threading.Lock()

# Stage 52: SQLite-backed persistence layer. The in-memory JOBS dict is
# still the runtime registry (we can't resurrect AuditWorker threads
# across a Python restart), but completed/error/stopped jobs are also
# mirrored to data/jobs.db so a server restart doesn't lose a finished
# audit report. On import we flip any leftover 'running'/'pending' rows
# to 'interrupted' so the UI doesn't show stale jobs.
try:
    _interrupted_count = JOB_STORE.mark_interrupted_jobs()
    if _interrupted_count:
        LOGGER.info("JobStore: %s yarıda kalmış iş 'interrupted' olarak işaretlendi.", _interrupted_count)
except Exception as _exc:
    LOGGER.warning("JobStore başlatılamadı: %s", _exc)


def cleanup_jobs():
    now = time.time()
    with JOBS_LOCK:
        stale_ids = []
        for job_id, worker in list(JOBS.items()):
            if worker.web_status in {"done", "error", "stopped"} and worker.finished_at_ts and now - worker.finished_at_ts > JOB_TTL_SECONDS:
                stale_ids.append(job_id)
        for job_id in stale_ids:
            JOBS.pop(job_id, None)
        while len(JOBS) > MAX_JOBS_HISTORY:
            oldest_id, oldest_worker = next(iter(JOBS.items()))
            if oldest_worker.web_status in {"done", "error", "stopped"}:
                JOBS.pop(oldest_id, None)
            else:
                break


def register_job(job_id: str, worker: AuditWorker):
    cleanup_jobs()
    with JOBS_LOCK:
        JOBS[job_id] = worker
    # Stage 52: persist an initial 'running' row so a status query right
    # after register_job sees the job even if the worker thread hasn't
    # produced any state yet, and so a restart at this point flips it to
    # 'interrupted' instead of losing the record entirely.
    try:
        JOB_STORE.upsert(
            job_id=job_id,
            status=worker.web_status or "running",
            progress=worker.web_progress or 0,
            started_at=time.time(),
            domain=worker.start_url,
            project_id=getattr(worker, "project_id", "") or "",
        )
    except Exception as exc:
        LOGGER.warning("JobStore.upsert failed for %s: %s", job_id, exc)


def get_job(job_id: str) -> Optional[AuditWorker]:
    with JOBS_LOCK:
        return JOBS.get(job_id)


def load_persisted_job(job_id: str) -> Optional[dict[str, Any]]:
    """Stage 52: return the SQLite-stored snapshot for a job that is no
    longer in memory (e.g. completed before a server restart). Returns
    None if the job doesn't exist in the store at all."""
    try:
        return JOB_STORE.load(job_id)
    except Exception as exc:
        LOGGER.warning("JobStore.load failed for %s: %s", job_id, exc)
        return None


def active_job_count() -> int:
    with JOBS_LOCK:
        return sum(1 for worker in JOBS.values() if worker.web_status == "running")


@app.route("/favicon.ico")
def favicon():
    return ("", 204)


@app.route("/")
def home():
    return render_template("index.html", app_title=APP_TITLE, app_version=APP_VERSION)


def _build_audit_worker_from_payload(raw_data: dict[str, Any]) -> tuple[AuditWorker, str, str]:
    """AuditWorker üretimini tek URL ve batch akışı için ortaklaştırır."""
    data = dict(raw_data or {})
    project_id = (data.get("project_id") or "").strip()
    profile_id = (data.get("profile_id") or "").strip()
    project_name = ""
    if project_id:
        project = get_project(project_id)
        if project:
            project_name = project.get("name") or ""
            profile_defaults = effective_settings(project_id, profile_id, {})
            if not data.get("url") and project.get("root_url"):
                data["url"] = project.get("root_url")
            for key, value in profile_defaults.items():
                if key not in data or data.get(key) in (None, ""):
                    data[key] = value
            if not data.get("keywords") and project.get("keywords"):
                data["keywords"] = ", ".join(row.get("keyword", "") for row in project.get("keywords", []) if row.get("keyword"))
    data = enforce_payload(data)
    llm_options = normalise_llm_options(data)
    url = normalize_url((data.get("url") or "").strip())
    if not url:
        raise ValueError("URL gerekli.")
    valid, err_msg = validate_url(url)
    if not valid:
        raise ValueError(err_msg)
    scope_aliases = {
        "all_site": "all",
        "domain": "all",
        "path": "subfolder",
        "folder": "subfolder",
        "url_prefix": "subfolder",
        "single_page": "single",
        "page": "single",
        "tek_sayfa": "single",
        "tek-sayfa": "single",
    }
    scope_mode = scope_aliases.get(str(data.get("scope_mode") or "all").strip().lower(), str(data.get("scope_mode") or "all").strip().lower())
    requested_max_pages = safe_int(data.get("max_pages"), 100)
    if scope_mode == "single":
        requested_max_pages = 1
    config = AuditConfig(
        start_url=url,
        max_pages=requested_max_pages,
        respect_robots=parse_bool(data.get("respect_robots"), True),
        include_subdomains=parse_bool(data.get("include_subdomains"), False),
        scope_mode=scope_mode,
        scope_value=(data.get("scope_value") or ""),
        psi_strategy=(data.get("psi_strategy") or "mobile"),
        psi_api_key=(data.get("psi_key") or data.get("psi_api_key") or ""),
        psi_categories=(data.get("psi_categories") or "performance"),
        crux_api_key=(data.get("crux_key") or data.get("crux_api_key") or ""),
        crux_scope=(data.get("crux_scope") or "url"),
        crux_form_factor=(data.get("crux_form_factor") or "ALL"),
        gsc_access_token=(data.get("gsc_access_token") or data.get("gsc_token") or ""),
        gsc_site_url=(data.get("gsc_site_url") or ""),
        gsc_days=safe_int(data.get("gsc_days"), GSC_DEFAULT_DAYS),
        gsc_url_inspection_enabled=parse_bool(data.get("gsc_url_inspection_enabled"), False),
        gsc_inspection_max_pages=safe_int(data.get("gsc_inspection_max_pages"), GSC_INSPECTION_MAX_DEFAULT),
        target_keywords=(data.get("keywords") or ""),
        crawl_mode=(data.get("crawl_mode") or "hybrid"),
        crawl_delay=safe_int(data.get("crawl_delay_ms"), int(CRAWL_DELAY * 1000)) / 1000,
        render_mode=(data.get("render_mode") or RENDER_DEFAULT_MODE),
        render_max_pages=safe_int(data.get("render_max_pages"), RENDER_MAX_PAGES_DEFAULT),
        render_wait_ms=safe_int(data.get("render_wait_ms"), RENDER_DEFAULT_WAIT_MS),
        render_timeout_ms=safe_int(data.get("render_timeout_ms"), RENDER_DEFAULT_TIMEOUT_MS),
        accessibility_mode=(data.get("accessibility_mode") or data.get("a11y_mode") or ACCESSIBILITY_DEFAULT_MODE),
        analytics_mode=(data.get("analytics_mode") or ANALYTICS_DEFAULT_MODE),
        security_privacy_mode=(data.get("security_privacy_mode") or data.get("security_mode") or SECURITY_PRIVACY_DEFAULT_MODE),
        access_log_path=(data.get("access_log_path") or ""),
        access_log_max_lines=safe_int(data.get("access_log_max_lines"), ACCESS_LOG_DEFAULT_MAX_LINES),
        ga4_access_token=(data.get("ga4_access_token") or data.get("ga4_token") or ""),
        ga4_property_id=(data.get("ga4_property_id") or ""),
        ga4_days=safe_int(data.get("ga4_days"), GA4_DEFAULT_DAYS),
        authority_serp_mode=(data.get("authority_serp_mode") or AUTHORITY_SERP_DEFAULT_MODE),
        backlink_provider=(data.get("backlink_provider") or "off"),
        backlink_csv_path=(data.get("backlink_csv_path") or ""),
        backlink_api_key=(data.get("backlink_api_key") or data.get("backlink_key") or ""),
        backlink_custom_endpoint=(data.get("backlink_custom_endpoint") or ""),
        serp_provider=(data.get("serp_provider") or "off"),
        serp_csv_path=(data.get("serp_csv_path") or ""),
        serp_api_key=(data.get("serp_api_key") or data.get("serp_key") or ""),
        serp_custom_endpoint=(data.get("serp_custom_endpoint") or ""),
        serp_country=(data.get("serp_country") or SERP_DEFAULT_COUNTRY),
        serp_device=(data.get("serp_device") or SERP_DEFAULT_DEVICE),
        serp_engine=(data.get("serp_engine") or SERP_DEFAULT_ENGINE),
        serp_max_keywords=safe_int(data.get("serp_max_keywords"), SERP_MAX_KEYWORDS_DEFAULT),
        llm_provider=llm_options.provider,
        llm_api_key=(data.get("llm_key") or data.get("llm_api_key") or data.get("ai_key") or ""),
        llm_model=llm_options.model,
        llm_mode=llm_options.mode,
        llm_use_search=llm_options.use_web_search,
        llm_max_pages=safe_int(data.get("llm_max_pages"), 3),
        llm_use_cache=parse_bool(data.get("llm_use_cache"), True),
        llm_max_output_tokens=llm_options.max_output_tokens,
        project_id=project_id,
        profile_id=profile_id,
        project_name=project_name,
    )
    worker = AuditWorker(config)
    return worker, url, project_name


def _start_audit_job_from_payload(data: dict[str, Any]) -> tuple[str, AuditWorker]:
    cleanup_jobs()
    if active_job_count() >= MAX_CONCURRENT_JOBS:
        raise RuntimeError(f"Şu anda {MAX_CONCURRENT_JOBS} aktif tarama var. Lütfen bekleyin.")
    worker, _url, _project_name = _build_audit_worker_from_payload(data)
    job_id = uuid.uuid4().hex
    # Stage 52: tag the worker with its job_id so the worker's own
    # finally-block persistence has something to write under. This is
    # set before register_job so a race in registration doesn't lose
    # the id either.
    worker._job_id = job_id
    register_job(job_id, worker)
    threading.Thread(target=worker.run, daemon=True).start()
    return job_id, worker


def _job_status_payload(job_id: str, include_data: bool = True) -> dict[str, Any]:
    worker = get_job(job_id)
    if not worker:
        # Stage 52: in-memory miss — fall through to the SQLite store so
        # restarted-and-then-reattached frontends can still recover their
        # job report by id.
        persisted = load_persisted_job(job_id)
        if persisted is None:
            raise KeyError("Job bulunamadı.")
        payload = {
            "status": persisted.get("status") or "unknown",
            "progress": int(persisted.get("progress") or 0),
            "logs": list(persisted.get("logs_tail") or []),
            "error": persisted.get("error") or None,
            "crawl_stats": {"mode": "persisted", "stop_requested": False},
            "persisted": True,
        }
        if include_data and persisted.get("status") == "done" and persisted.get("snapshot"):
            payload["data"] = persisted["snapshot"]
        return payload

    payload = {"status": worker.web_status, "progress": worker.web_progress, "logs": worker.web_logs[-40:], "error": worker.web_error, "crawl_stats": worker._stats_payload()}
    if include_data and worker.web_status == "done" and worker.web_result:
        if getattr(worker, "project_id", "") and not getattr(worker, "_project_run_recorded", False):
            record_project_run(worker.project_id, job_id, worker.web_result)
            worker._project_run_recorded = True
        payload["data"] = asdict(worker.web_result)

    # Stage 52: mirror the latest state to SQLite. We persist every
    # status check so progress is roughly up-to-date even mid-crawl, and
    # we persist the full snapshot only on terminal states to keep the
    # write volume reasonable.
    try:
        terminal = worker.web_status in {"done", "error", "stopped"}
        snapshot_to_save = asdict(worker.web_result) if terminal and worker.web_result else None
        JOB_STORE.upsert(
            job_id=job_id,
            status=worker.web_status,
            progress=worker.web_progress or 0,
            finished_at=worker.finished_at_ts if terminal else None,
            error=(worker.web_error or "")[:2000] if worker.web_error else None,
            snapshot=snapshot_to_save,
            logs_tail=worker.web_logs[-40:] if worker.web_logs else None,
        )
    except Exception as exc:
        LOGGER.warning("JobStore mirror failed for %s: %s", job_id, exc)
    return payload


def _jobs_diagnostics_snapshot() -> dict[str, Any]:
    with JOBS_LOCK:
        return {
            "active_jobs": sum(1 for w in JOBS.values() if w.web_status in {"pending", "running"}),
            "total_jobs_in_memory": len(JOBS),
            "jobs": [
                {
                    "job_id": jid,
                    "status": w.web_status,
                    "progress": w.web_progress,
                    "started_at_ts": getattr(w, "started_at_ts", None),
                    "finished_at_ts": getattr(w, "finished_at_ts", None),
                    "error": bool(w.web_error),
                }
                for jid, w in list(JOBS.items())[-30:]
            ],
        }

BATCH_MANAGER = BatchManager(BATCH_DIR)
REPORT_PACK_STORE = ReportPackStore(REPORT_PACK_DIR)


def register_blueprints() -> None:
    app.register_blueprint(create_core_routes(
        app_title=APP_TITLE,
        app_version=APP_VERSION,
        base_dir=BASE_DIR,
        max_concurrent_jobs=MAX_CONCURRENT_JOBS,
        active_job_count=active_job_count,
        cleanup_jobs=cleanup_jobs,
        report_pack_store=REPORT_PACK_STORE,
    ))
    app.register_blueprint(create_frontend_feature_routes(base_dir=BASE_DIR))
    app.register_blueprint(create_indexnow_routes(base_dir=BASE_DIR))
    app.register_blueprint(create_export_routes(
        get_job=get_job,
        domain_key=domain_key,
        app_title=APP_TITLE,
        app_version=APP_VERSION,
    ))
    app.register_blueprint(create_audit_job_routes(
        base_dir=BASE_DIR,
        cleanup_jobs=cleanup_jobs,
        # Core 1.3.2: use a same-module late-bound lambda. Running
        # ``python web_app.py`` loads this file as ``__main__``; importing
        # ``web_app`` again inside the blueprint created a second JOBS
        # registry, so the crawler ran while the UI only saw the stale
        # persisted row. The lambda keeps start/status/stop on one registry
        # and still allows tests to monkeypatch the module global.
        start_audit_job_from_payload=lambda payload: _start_audit_job_from_payload(payload),
        job_status_payload=_job_status_payload,
        get_job=get_job,
    ))
    app.register_blueprint(create_production_routes(
        app=app,
        base_dir=BASE_DIR,
        app_version=APP_VERSION,
        safe_int=safe_int,
    ))
    app.register_blueprint(create_qa_routes(
        app=app,
        app_stage="stage50-audit-config",
        safe_int=safe_int,
        parse_bool=parse_bool,
    ))
    app.register_blueprint(create_recovery_routes(
        app=app,
        base_dir=BASE_DIR,
        safe_int=safe_int,
        parse_bool=parse_bool,
        jobs_diagnostics_snapshot=_jobs_diagnostics_snapshot,
    ))
    app.register_blueprint(create_reportpack_routes(
        PDF_EXPORT_DIR=PDF_EXPORT_DIR,
        REPORT_BUNDLE_DIR=REPORT_BUNDLE_DIR,
        REPORT_PACK_STORE=REPORT_PACK_STORE,
        WHITE_LABEL_BUNDLE_DIR=WHITE_LABEL_BUNDLE_DIR,
        _snapshots_for_report_pack=_snapshots_for_report_pack,
    ))
    app.register_blueprint(create_batch_routes(
        BATCH_MANAGER=BATCH_MANAGER,
        _job_status_payload=_job_status_payload,
        _start_audit_job_from_payload=_start_audit_job_from_payload,
        get_job=get_job,
    ))
    app.register_blueprint(create_analysis_routes(
        get_job=get_job,
    ))
    app.register_blueprint(create_project_routes())
    if SUPPORTS_ENTERPRISE_INTEGRATIONS:
        app.register_blueprint(create_integration_routes())
    app.register_blueprint(create_backup_routes(
        BACKUP_DIR=BACKUP_DIR,
        parse_bool=parse_bool,
    ))
    app.register_blueprint(create_packaging_routes(
        DESKTOP_PACKAGE_DIR=DESKTOP_PACKAGE_DIR,
        EXE_BUILD_DIR=EXE_BUILD_DIR,
        SHELL_PACKAGE_DIR=SHELL_PACKAGE_DIR,
        parse_bool=parse_bool,
    ))


def _snapshot_dict_from_job(job_id: str) -> dict[str, Any] | None:
    worker = get_job(job_id)
    if not worker or not worker.web_result:
        return None
    data = asdict(worker.web_result)
    data.setdefault("_pack_meta", {})
    data["_pack_meta"].update({"job_id": job_id})
    return data


def _snapshots_for_report_pack(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    snapshots: list[dict[str, Any]] = []
    metas: list[dict[str, Any]] = []
    missing: list[str] = []
    job_ids = []
    for value in payload.get("job_ids") or []:
        value = str(value or "").strip()
        if value and value not in job_ids:
            job_ids.append(value)
    batch_id = str(payload.get("batch_id") or "").strip()
    if batch_id:
        run = BATCH_MANAGER.get(batch_id)
        if run:
            for item in run.items:
                if item.job_id and item.job_id not in job_ids:
                    job_ids.append(item.job_id)
        else:
            missing.append(f"batch:{batch_id}")
    for job_id in job_ids:
        snap = _snapshot_dict_from_job(job_id)
        if not snap:
            missing.append(job_id)
            continue
        meta = {"job_id": job_id}
        if batch_id:
            meta["batch_id"] = batch_id
            run = BATCH_MANAGER.get(batch_id)
            if run:
                for item in run.items:
                    if item.job_id == job_id:
                        meta["label"] = item.label or item.url or job_id
                        meta["item_id"] = item.id
                        break
        snap["_pack_meta"] = meta
        snapshots.append(snap)
        metas.append(meta)
    return snapshots, metas, missing


register_blueprints()


if __name__ == "__main__":
    app.run(debug=False, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")))
