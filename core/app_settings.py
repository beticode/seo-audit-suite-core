from __future__ import annotations

"""Uygulama ayarları, sabitler, logging bootstrap ve paylaşılan singleton'lar (JOB_STORE, LOGGER)."""

from core.job_store import JobStore
from logging.handlers import RotatingFileHandler
from pathlib import Path
import logging
import os


APP_TITLE = "SEO Audit Core"

APP_VERSION = "1.3.2-core-policy-v3.1"

DEFAULT_TIMEOUT = 20

DEFAULT_CONNECT_TIMEOUT = 8

DEFAULT_READ_TIMEOUT = 20

REQUEST_TIMEOUT = (DEFAULT_CONNECT_TIMEOUT, DEFAULT_READ_TIMEOUT)

CRAWL_DELAY = 0.35

MIN_CRAWL_DELAY = 0.05

MAX_CRAWL_DELAY = 3.0

MAX_QUEUE_MULTIPLIER = 5

MAX_REDIRECTS = 8

DEFAULT_USER_AGENT = f"{APP_TITLE}/{APP_VERSION} (+manual web audit)"

RENDER_ALLOWED_MODES = {"off"}

RENDER_DEFAULT_MODE = "off"

RENDER_DEFAULT_WAIT_MS = 800

RENDER_DEFAULT_TIMEOUT_MS = 15000

RENDER_MAX_PAGES_DEFAULT = 0

GSC_DEFAULT_DAYS = 28

GSC_INSPECTION_MAX_DEFAULT = 5

ACCESSIBILITY_ALLOWED_MODES = {"off", "static", "rendered"}

ACCESSIBILITY_DEFAULT_MODE = "static"

ANALYTICS_ALLOWED_MODES = {"off", "ga4", "logs", "both"}

ANALYTICS_DEFAULT_MODE = "off"

SECURITY_PRIVACY_ALLOWED_MODES = {"off", "headers", "full"}

SECURITY_PRIVACY_DEFAULT_MODE = "full"

AUTHORITY_SERP_ALLOWED_MODES = {"off", "csv", "api", "both"}

AUTHORITY_SERP_DEFAULT_MODE = "off"

AUTHORITY_SERP_ALLOWED_BACKLINK_PROVIDERS = {"off", "csv", "custom", "ahrefs", "semrush", "majestic", "moz"}

AUTHORITY_SERP_ALLOWED_SERP_PROVIDERS = {"off", "csv", "custom", "serpapi", "dataforseo", "ahrefs"}

AUTHORITY_SERP_MAX_CSV_ROWS = 250000

SERP_DEFAULT_COUNTRY = "tr"

SERP_DEFAULT_DEVICE = "desktop"

SERP_DEFAULT_ENGINE = "google"

SERP_MAX_KEYWORDS_DEFAULT = 25

GA4_DEFAULT_DAYS = 28

REPORT_PRIORITY_SEVERITY_WEIGHT = {"error": 100, "warning": 60, "notice": 25}

REPORT_PRIORITY_CATEGORY_WEIGHT = {
    "General": 18,
    "Pagespeed": 14,
    "SEO": 12,
    "Site Audit": 10,
}

REPORT_CRITICAL_SECTIONS = {"Access", "Indexing", "Canonical", "Status Codes", "HTTPS", "Security", "AI Trust Audit"}

REPORT_CONTENT_SECTIONS = {"Content", "Source / Accuracy", "E-E-A-T", "Semantic", "Freshness", "Structured Data", "Image SEO", "International"}

REPORT_DEVELOPER_SECTIONS = {"Rendered HTML", "Accessibility", "Security", "DOM", "Server", "Caching", "Render-Blocking", "Fonts", "Images", "Links", "Architecture", "Head", "Joomla / VF", "Analytics", "Authority / SERP", "Rank Tracking"}

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"

HISTORY_DIR = DATA_DIR / "history"

LOG_DIR = DATA_DIR / "logs"

LLM_CACHE_DIR = DATA_DIR / "llm_cache"

LOG_FILE = LOG_DIR / "seo_audit.log"

# ZIP arşivleri boş klasörleri her zaman korumaz. Uygulama ilk kez
# çalıştırıldığında gerekli bütün yazılabilir çalışma klasörlerini oluştur.
RUNTIME_DIRS = (
    DATA_DIR,
    HISTORY_DIR,
    LOG_DIR,
    LLM_CACHE_DIR,
    DATA_DIR / "exports",
    DATA_DIR / "jobs",
    DATA_DIR / "projects",
)

def ensure_runtime_directories() -> None:
    for directory in RUNTIME_DIRS:
        directory.mkdir(parents=True, exist_ok=True)

ensure_runtime_directories()

def setup_logging() -> logging.Logger:
    logger = logging.getLogger("seo_audit")
    if logger.handlers:
        return logger
    level_name = os.getenv("SEO_AUDIT_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(threadName)s | %(name)s | %(message)s")

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(level)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    # Dosya logu kullanılamazsa uygulamayı durdurma; konsol loguyla devam et.
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            LOG_FILE,
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        logger.warning("Dosya logu açılamadı (%s); yalnızca konsol logu kullanılacak.", exc)

    logger.propagate = False
    return logger

LOGGER = setup_logging()

INDEX_ENGINES = [
    ("Google", "https://www.google.com/search?q=site:{domain}"),
    ("Bing", "https://www.bing.com/search?q=site:{domain}"),
    ("Yandex", "https://yandex.com/search/?text=site:{domain}"),
    ("Yahoo", "https://search.yahoo.com/search?p=site:{domain}"),
    ("DuckDuckGo", "https://duckduckgo.com/?q=site:{domain}"),
    ("Baidu", "https://www.baidu.com/s?wd=site:{domain}"),
    ("Ecosia", "https://www.ecosia.org/search?q=site:{domain}"),
    ("Brave", "https://search.brave.com/search?q=site:{domain}"),
    ("Sogou", "https://www.sogou.com/web?query=site:{domain}"),
    ("Ask", "https://www.ask.com/web?q=site:{domain}"),
]

TRACKING_PARAM_KEYS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "utm_id", "utm_source_platform", "utm_creative_format", "utm_marketing_tactic", "gclid", "dclid", "gbraid", "wbraid", "fbclid", "yclid", "msclkid", "mc_cid", "mc_eid", "ttclid", "twclid", "li_fat_id"}

LLM_ALLOWED_MODES = {"off", "trust", "deep", "quick", "source_eeat", "claim_source", "deep_audit"}

LLM_SOURCE_FETCH_LIMIT = 4

LLM_SOURCE_TEXT_LIMIT = 3500

JOB_STORE = JobStore(DATA_DIR / "jobs.db")
