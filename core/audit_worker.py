from __future__ import annotations

"""Audit motoru: AuditWorker — crawl orkestrasyonu, analiz birleştirme, issue grupları, skorlama, LLM güven denetimi ve snapshot üretimi."""

from analyzers.accessibility_static_analyzer import analyze_accessibility_signals_from_soup
from analyzers.accessibility_static_analyzer import apply_accessibility_signals_to_page
from analyzers.accessibility_static_analyzer import form_control_has_label
from analyzers.content_quality_analyzer import cleaned_text_from_node
from analyzers.content_quality_analyzer import tokenize_words
from analyzers.content_trust_analyzer import apply_content_quality_and_trust_signals
from analyzers.link_image_analyzer import analyze_links_and_images
from analyzers.onpage_head_analyzer import apply_head_onpage_signals
from analyzers.security_privacy_analyzer import apply_consent_signals
from analyzers.security_privacy_analyzer import apply_initial_security_cache_headers
from analyzers.security_privacy_analyzer import apply_resource_signals
from analyzers.security_privacy_analyzer import apply_security_privacy_score
from analyzers.security_privacy_analyzer import find_mixed_content_resources
from analyzers.structured_data_analyzer import apply_structured_data_signals
from analyzers.technical_seo_analyzer import path_depth_for_url
from bs4 import BeautifulSoup
from bs4 import Tag
from collections import Counter
from collections import defaultdict
from collections import deque
from core.audit_config import AuditConfig
from core.audit_models import AnalyticsRow
from core.audit_models import AuditSnapshot
from core.audit_models import BacklinkRow
from core.audit_models import GeneralSummary
from core.audit_models import ImageRow
from core.audit_models import IssueGroup
from core.audit_models import LinkRow
from core.audit_models import LogAnalysisRow
from core.audit_models import PageResult
from core.audit_models import PagespeedMetric
from core.audit_models import PagespeedOpportunity
from core.audit_models import SerpRankRow
from core.control_status_model import build_control_run_state
from core.edition_policy import apply_worker_policy, filter_control_run_state, filter_issue_groups
from core.control_policy import apply_policy_to_issue_group
from core.crawler_engine import fetch_robots as crawler_fetch_robots
from core.crawler_engine import fetch_sitemaps as crawler_fetch_sitemaps
from core.crawler_engine import load_robot_parser as crawler_load_robot_parser
from core.crawler_engine import safe_request as crawler_safe_request
from core.crawler_engine import site_access as crawler_site_access
from core.issue_builder import build_issue_group
from dataclasses import asdict
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from ops.crash_diagnostics import record_crash
from ops.project_profiles import get_project
from pathlib import Path
from services.analytics_log_service import ACCESS_LOG_DEFAULT_MAX_LINES
from services.analytics_log_service import apply_access_log_analysis as analytics_service_apply_access_log
from services.analytics_log_service import apply_ga4_analytics as analytics_service_apply_ga4
from services.analytics_log_service import is_static_log_path
from services.analytics_log_service import normalize_log_path_no_query
from services.authority_serp_service import apply_authority_serp_analysis as authority_service_apply_analysis
from services.authority_serp_service import build_authority_serp_issue_groups as authority_service_build_issue_groups
from services.authority_serp_service import dict_to_backlink_row as authority_service_dict_to_backlink_row
from services.authority_serp_service import dict_to_serp_row as authority_service_dict_to_serp_row
from services.authority_serp_service import fetch_api_provider_data as authority_service_fetch_api_provider_data
from services.authority_serp_service import parse_backlink_csv as authority_service_parse_backlink_csv
from services.authority_serp_service import parse_serp_csv as authority_service_parse_serp_csv
from services.authority_serp_service import read_csv_file as authority_service_read_csv_file
from services.integration_services import get_google_access_token_from_store
from services.llm_client import LLMOptions
from services.llm_client import attach_ai_analysis_to_snapshot
from services.llm_client import call_llm
from services.llm_client import normalize_provider
from services.llm_client import parse_ai_json
from services.llm_client import resolve_llm_api_key
from services.pagespeed_crux_service import CRUX_ALLOWED_SCOPES
from services.pagespeed_crux_service import fetch_pagespeed_metrics as pagespeed_service_fetch_metrics
from services.pagespeed_crux_service import normalize_crux_form_factor
from services.pagespeed_crux_service import normalize_psi_categories
from services.render_compare_service import apply_render_result as render_service_apply_result
from services.render_compare_service import fetch_rendered_html as render_service_fetch_html
from services.render_compare_service import render_and_compare as render_service_compare
from services.segment_explorer import build_stage13_report
from services.url_safety import normalize_url
from services.url_safety import strip_fragment
from services.url_safety import validate_url
from typing import Any
from typing import Optional
from urllib.parse import quote
from urllib.parse import urljoin
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import json
import logging
import os
import re
import requests
import threading
import time
import traceback
from core.app_settings import ACCESSIBILITY_ALLOWED_MODES, ACCESSIBILITY_DEFAULT_MODE, ANALYTICS_ALLOWED_MODES, ANALYTICS_DEFAULT_MODE, AUTHORITY_SERP_ALLOWED_BACKLINK_PROVIDERS, AUTHORITY_SERP_ALLOWED_MODES, AUTHORITY_SERP_ALLOWED_SERP_PROVIDERS, AUTHORITY_SERP_DEFAULT_MODE, AUTHORITY_SERP_MAX_CSV_ROWS, BASE_DIR, CRAWL_DELAY, DEFAULT_TIMEOUT, DEFAULT_USER_AGENT, GA4_DEFAULT_DAYS, GSC_DEFAULT_DAYS, GSC_INSPECTION_MAX_DEFAULT, HISTORY_DIR, INDEX_ENGINES, JOB_STORE, LLM_ALLOWED_MODES, LLM_CACHE_DIR, LLM_SOURCE_FETCH_LIMIT, LLM_SOURCE_TEXT_LIMIT, LOGGER, MAX_CRAWL_DELAY, MAX_QUEUE_MULTIPLIER, MAX_REDIRECTS, MIN_CRAWL_DELAY, RENDER_ALLOWED_MODES, RENDER_DEFAULT_MODE, RENDER_DEFAULT_TIMEOUT_MS, RENDER_DEFAULT_WAIT_MS, RENDER_MAX_PAGES_DEFAULT, REPORT_CONTENT_SECTIONS, REPORT_CRITICAL_SECTIONS, REPORT_DEVELOPER_SECTIONS, REPORT_PRIORITY_CATEGORY_WEIGHT, REPORT_PRIORITY_SEVERITY_WEIGHT, REQUEST_TIMEOUT, SECURITY_PRIVACY_ALLOWED_MODES, SECURITY_PRIVACY_DEFAULT_MODE, SERP_DEFAULT_COUNTRY, SERP_DEFAULT_DEVICE, SERP_DEFAULT_ENGINE, SERP_MAX_KEYWORDS_DEFAULT, TRACKING_PARAM_KEYS
from core.audit_helpers import build_llm_prompt, classify_request_exception, clean_for_prompt, contrast_ratio, decode_response_content, domain_key, extract_inline_style_map, extract_parameter_keys, gsc_auth_headers, hex_to_rgb, llm_cache_key, llm_model_default, normalize_gsc_site_url, normalized_base_path_url, safe_counter_value, safe_float, safe_int, safe_local_path, walk_dom_metrics


def is_non_html_resource(page: PageResult) -> bool:
    """Başarılı (2xx/3xx) ama HTML olmayan yanıtları işaretler (ör. sitemap.xml).

    Bu kaynaklar sayfa listesine alınmaz; böylece title/H1/meta/viewport gibi
    HTML'e özgü kontroller yanlış pozitif üretmez. Hata yanıtları (4xx/5xx) ve
    istek hataları listede kalır ki kırık URL kontrolleri çalışmaya devam etsin.
    """
    status = page.status_code
    if status is None or status >= 400:
        return False
    content_type = (page.content_type or "").lower()
    if "html" in content_type:
        return False
    return True


def is_article_page(page: PageResult) -> bool:
    """Makale schema'sı olan ya da makale olarak sınıflanan sayfa; <article> kartlı liste ve ana sayfa değil."""
    types = {t.strip().lower() for t in re.split(r"[,|]", page.schema_types or "")}
    if types & {"article", "blogposting", "newsarticle", "techarticle", "scholarlyarticle"}:
        return True
    is_home = (urlparse(page.final_url or page.url or "").path or "/").strip("/") in {"", "index.php", "index.html"}
    return bool(page.article_found) and page.page_type == "article" and not is_home


class AuditWorker:
    def __init__(self, config: AuditConfig):
        self.config = config
        start_url = config.start_url
        max_pages = config.max_pages
        respect_robots = config.respect_robots
        include_subdomains = config.include_subdomains
        scope_mode = config.scope_mode
        scope_value = config.scope_value
        psi_strategy = config.psi_strategy
        psi_api_key = config.psi_api_key
        psi_categories = config.psi_categories
        crux_api_key = config.crux_api_key
        crux_scope = config.crux_scope
        crux_form_factor = config.crux_form_factor
        gsc_access_token = config.gsc_access_token
        gsc_site_url = config.gsc_site_url
        gsc_days = config.gsc_days
        gsc_url_inspection_enabled = config.gsc_url_inspection_enabled
        gsc_inspection_max_pages = config.gsc_inspection_max_pages
        target_keywords = config.target_keywords
        crawl_mode = config.crawl_mode
        crawl_delay = config.crawl_delay
        render_mode = config.render_mode
        render_max_pages = config.render_max_pages
        render_wait_ms = config.render_wait_ms
        render_timeout_ms = config.render_timeout_ms
        accessibility_mode = config.accessibility_mode
        analytics_mode = config.analytics_mode
        security_privacy_mode = config.security_privacy_mode
        access_log_path = config.access_log_path
        access_log_max_lines = config.access_log_max_lines
        ga4_access_token = config.ga4_access_token
        ga4_property_id = config.ga4_property_id
        ga4_days = config.ga4_days
        authority_serp_mode = config.authority_serp_mode
        backlink_provider = config.backlink_provider
        backlink_csv_path = config.backlink_csv_path
        backlink_api_key = config.backlink_api_key
        backlink_custom_endpoint = config.backlink_custom_endpoint
        serp_provider = config.serp_provider
        serp_csv_path = config.serp_csv_path
        serp_api_key = config.serp_api_key
        serp_custom_endpoint = config.serp_custom_endpoint
        serp_country = config.serp_country
        serp_device = config.serp_device
        serp_engine = config.serp_engine
        serp_max_keywords = config.serp_max_keywords
        llm_mode = config.llm_mode
        llm_provider = config.llm_provider
        llm_api_key = config.llm_api_key
        llm_model = config.llm_model
        llm_use_search = config.llm_use_search
        llm_max_pages = config.llm_max_pages
        llm_use_cache = config.llm_use_cache
        llm_max_output_tokens = config.llm_max_output_tokens
        project_id = config.project_id
        profile_id = config.profile_id
        project_name = config.project_name
        self.project_id = (project_id or "").strip()
        self.profile_id = (profile_id or "").strip()
        self.project_name = (project_name or "").strip()
        self._project_run_recorded = False
        self.start_url = normalize_url(start_url)
        self.max_pages = max(1, min(max_pages, 5000))
        self.respect_robots = respect_robots
        self.include_subdomains = include_subdomains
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
        raw_scope_mode = (scope_mode or "all").strip().lower()
        self.scope_mode = scope_aliases.get(raw_scope_mode, raw_scope_mode)
        self.scope_value = (scope_value or "").strip()
        if self.scope_mode == "single":
            self.max_pages = 1
        self.psi_strategy = (psi_strategy or "mobile").strip().lower()
        if self.psi_strategy not in {"mobile", "desktop"}:
            self.psi_strategy = "mobile"
        self.psi_api_key = (psi_api_key or os.getenv("GOOGLE_PSI_API_KEY") or "").strip()
        self.psi_categories = normalize_psi_categories(psi_categories)
        self.crux_api_key = (crux_api_key or os.getenv("GOOGLE_CRUX_API_KEY") or "").strip()
        self.crux_scope = (crux_scope or "url").strip().lower()
        if self.crux_scope not in CRUX_ALLOWED_SCOPES:
            self.crux_scope = "url"
        self.crux_form_factor = normalize_crux_form_factor(crux_form_factor)
        self.gsc_access_token = (gsc_access_token or os.getenv("GSC_ACCESS_TOKEN") or os.getenv("GOOGLE_SEARCH_CONSOLE_ACCESS_TOKEN") or get_google_access_token_from_store() or "").strip()
        self.gsc_site_url = normalize_gsc_site_url(gsc_site_url or os.getenv("GSC_SITE_URL") or "", self.start_url)
        self.gsc_days = max(1, min(safe_int(gsc_days, GSC_DEFAULT_DAYS), 90))
        self.gsc_url_inspection_enabled = bool(gsc_url_inspection_enabled)
        self.gsc_inspection_max_pages = max(0, min(safe_int(gsc_inspection_max_pages, GSC_INSPECTION_MAX_DEFAULT), 50))
        self.crawl_mode = (crawl_mode or "hybrid").strip().lower()
        if self.crawl_mode not in {"hybrid", "links", "sitemap"}:
            self.crawl_mode = "hybrid"
        try:
            self.crawl_delay = max(MIN_CRAWL_DELAY, min(float(crawl_delay), MAX_CRAWL_DELAY))
        except Exception:
            self.crawl_delay = CRAWL_DELAY
        self.render_mode = (render_mode or RENDER_DEFAULT_MODE).strip().lower()
        if self.render_mode not in RENDER_ALLOWED_MODES:
            self.render_mode = RENDER_DEFAULT_MODE
        self.render_max_pages = max(0, min(safe_int(render_max_pages, RENDER_MAX_PAGES_DEFAULT), 250))
        self.render_wait_ms = max(0, min(safe_int(render_wait_ms, RENDER_DEFAULT_WAIT_MS), 10000))
        self.render_timeout_ms = max(3000, min(safe_int(render_timeout_ms, RENDER_DEFAULT_TIMEOUT_MS), 60000))
        self.accessibility_mode = (accessibility_mode or ACCESSIBILITY_DEFAULT_MODE).strip().lower()
        if self.accessibility_mode not in ACCESSIBILITY_ALLOWED_MODES:
            self.accessibility_mode = ACCESSIBILITY_DEFAULT_MODE
        if self.accessibility_mode == "rendered" and self.render_max_pages <= 0:
            self.render_max_pages = RENDER_MAX_PAGES_DEFAULT
        self.analytics_mode = (analytics_mode or ANALYTICS_DEFAULT_MODE).strip().lower()
        if self.analytics_mode not in ANALYTICS_ALLOWED_MODES:
            self.analytics_mode = ANALYTICS_DEFAULT_MODE
        self.security_privacy_mode = (security_privacy_mode or SECURITY_PRIVACY_DEFAULT_MODE).strip().lower()
        if self.security_privacy_mode not in SECURITY_PRIVACY_ALLOWED_MODES:
            self.security_privacy_mode = SECURITY_PRIVACY_DEFAULT_MODE
        self.access_log_path = (access_log_path or os.getenv("ACCESS_LOG_PATH") or "").strip()
        self.access_log_max_lines = max(1000, min(safe_int(access_log_max_lines, ACCESS_LOG_DEFAULT_MAX_LINES), 2_000_000))
        self.ga4_access_token = (ga4_access_token or os.getenv("GA4_ACCESS_TOKEN") or os.getenv("GOOGLE_ANALYTICS_ACCESS_TOKEN") or get_google_access_token_from_store() or "").strip()
        self.ga4_property_id = (ga4_property_id or os.getenv("GA4_PROPERTY_ID") or "").strip().replace("properties/", "")
        self.ga4_days = max(1, min(safe_int(ga4_days, GA4_DEFAULT_DAYS), 365))
        self.log_rows: list[LogAnalysisRow] = []
        self.analytics_rows: list[AnalyticsRow] = []
        self.analytics_errors: list[str] = []
        self.authority_serp_mode = (authority_serp_mode or AUTHORITY_SERP_DEFAULT_MODE).strip().lower()
        if self.authority_serp_mode not in AUTHORITY_SERP_ALLOWED_MODES:
            self.authority_serp_mode = AUTHORITY_SERP_DEFAULT_MODE
        self.backlink_provider = (backlink_provider or os.getenv("BACKLINK_PROVIDER") or "off").strip().lower()
        if self.backlink_provider not in AUTHORITY_SERP_ALLOWED_BACKLINK_PROVIDERS:
            self.backlink_provider = "off"
        self.serp_provider = (serp_provider or os.getenv("SERP_PROVIDER") or "off").strip().lower()
        if self.serp_provider not in AUTHORITY_SERP_ALLOWED_SERP_PROVIDERS:
            self.serp_provider = "off"
        self.backlink_csv_path = safe_local_path(backlink_csv_path or os.getenv("BACKLINK_CSV_PATH") or "")
        self.serp_csv_path = safe_local_path(serp_csv_path or os.getenv("SERP_CSV_PATH") or "")
        self.backlink_api_key = (backlink_api_key or os.getenv("BACKLINK_API_KEY") or os.getenv("AHREFS_API_KEY") or os.getenv("SEMRUSH_API_KEY") or os.getenv("MAJESTIC_API_KEY") or os.getenv("MOZ_API_KEY") or "").strip()
        self.serp_api_key = (serp_api_key or os.getenv("SERP_API_KEY") or os.getenv("SERPAPI_API_KEY") or os.getenv("DATAFORSEO_API_KEY") or os.getenv("AHREFS_API_KEY") or "").strip()
        self.backlink_custom_endpoint = (backlink_custom_endpoint or os.getenv("BACKLINK_CUSTOM_ENDPOINT") or "").strip()
        self.serp_custom_endpoint = (serp_custom_endpoint or os.getenv("SERP_CUSTOM_ENDPOINT") or "").strip()
        self.serp_country = (serp_country or SERP_DEFAULT_COUNTRY).strip().lower()
        self.serp_device = (serp_device or SERP_DEFAULT_DEVICE).strip().lower()
        self.serp_engine = (serp_engine or SERP_DEFAULT_ENGINE).strip().lower()
        self.serp_max_keywords = max(1, min(safe_int(serp_max_keywords, SERP_MAX_KEYWORDS_DEFAULT), 250))
        self.backlink_rows: list[BacklinkRow] = []
        self.serp_rows: list[SerpRankRow] = []
        self.authority_errors: list[str] = []
        self.render_unavailable_reason = ""
        self.target_keywords = [x.strip().lower() for x in re.split(r"[,;\n]", target_keywords or "") if x.strip()]
        self.llm_mode = (llm_mode or "off").lower()
        if self.llm_mode not in LLM_ALLOWED_MODES:
            self.llm_mode = "off"

        provider = normalize_provider(llm_provider or "off")
        self.llm_provider = provider

        self.llm_api_key = resolve_llm_api_key(self.llm_provider, llm_api_key or "")
        self.llm_model = (llm_model or "").strip() or (llm_model_default(self.llm_provider, self.llm_mode) if self.llm_provider != "off" else "")
        self.llm_use_search = bool(llm_use_search)
        self.llm_max_pages = max(1, min(safe_int(llm_max_pages, 3), 20))
        self.llm_use_cache = bool(llm_use_cache)
        self.llm_max_output_tokens = safe_int(llm_max_output_tokens, 0) or None
        apply_worker_policy(self)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": DEFAULT_USER_AGENT})
        # Stage 56: close the DNS-rebinding race by routing all
        # outbound requests through a pinned-IP HTTPAdapter. After
        # url_safety.validate_url caches a host's IPs, subsequent
        # connections from this session use one of those IPs at the
        # socket layer (Host header + TLS SNI stay on the hostname).
        try:
            from services.pinned_ip_adapter import PinnedIPHTTPAdapter
            _pinned_adapter = PinnedIPHTTPAdapter()
            self.session.mount("http://", _pinned_adapter)
            self.session.mount("https://", _pinned_adapter)
        except Exception as _pinned_exc:
            LOGGER.warning("Pinned-IP adapter mount failed; falling back to default: %s", _pinned_exc)
        self.web_logs: list[str] = []
        self.web_progress: int = 0
        self.web_status: str = "idle"
        self.web_result: Optional[AuditSnapshot] = None
        self.web_error: Optional[str] = None
        self._stop_requested = False
        self.finished_at_ts: Optional[float] = None
        self.robot_parser: Optional[RobotFileParser] = None
        self._robots_skipped_urls: set[str] = set()
        self.sitemap_page_urls: set[str] = set()
        self.sitemap_meta: dict[str, Any] = {}
        self.www_check: dict[str, Any] = {}
        self.trailing_slash_check: dict[str, Any] = {}
        self.crawl_stats: dict[str, int] = defaultdict(int)
        self.recent_crawled_urls: deque[str] = deque(maxlen=5)
        self._status_lock = threading.Lock()

    def _log(self, msg: str, level: int = logging.INFO):
        with self._status_lock:
            self.web_logs.append(msg)
            if len(self.web_logs) > 300:
                self.web_logs = self.web_logs[-200:]
        try:
            LOGGER.log(level, "%s | %s", self.start_url, msg)
        except Exception:
            pass

    def _progress(self, value: int):
        with self._status_lock:
            self.web_progress = max(0, min(100, int(value)))

    def stop(self):
        self._stop_requested = True
        try:
            self.session.close()
        except Exception:
            pass

    def _stat(self, key: str, amount: int = 1):
        self.crawl_stats[key] += amount

    def _stats_payload(self) -> dict[str, Any]:
        return {
            "mode": self.crawl_mode,
            "processed": safe_counter_value(self.crawl_stats, "processed"),
            "discovered": safe_counter_value(self.crawl_stats, "discovered"),
            "queue_peak": safe_counter_value(self.crawl_stats, "queue_peak"),
            "skipped_robots": safe_counter_value(self.crawl_stats, "skipped_robots"),
            "skipped_non_html": safe_counter_value(self.crawl_stats, "skipped_non_html"),
            "skipped_unsafe": safe_counter_value(self.crawl_stats, "skipped_unsafe"),
            "fetch_errors": safe_counter_value(self.crawl_stats, "fetch_errors"),
            "timeouts": safe_counter_value(self.crawl_stats, "timeouts"),
            "dns_errors": safe_counter_value(self.crawl_stats, "dns_errors"),
            "ssl_errors": safe_counter_value(self.crawl_stats, "ssl_errors"),
            "connection_errors": safe_counter_value(self.crawl_stats, "connection_errors"),
            "too_many_redirects": safe_counter_value(self.crawl_stats, "too_many_redirects"),
            "render_mode": self.render_mode,
            "render_pages_requested": safe_counter_value(self.crawl_stats, "render_pages_requested"),
            "render_pages_success": safe_counter_value(self.crawl_stats, "render_pages_success"),
            "render_pages_failed": safe_counter_value(self.crawl_stats, "render_pages_failed"),
            "render_error": self.render_unavailable_reason,
            "psi_enabled": bool(self.psi_api_key),
            "crux_enabled": bool(self.crux_api_key),
            "gsc_enabled": bool(self.gsc_access_token),
            "analytics_mode": self.analytics_mode,
            "access_log_enabled": bool(self.access_log_path and self.analytics_mode in {"logs", "both"}),
            "ga4_enabled": bool(self.ga4_access_token and self.ga4_property_id and self.analytics_mode in {"ga4", "both"}),
            "recent_urls": list(self.recent_crawled_urls),
            "stop_requested": bool(self._stop_requested),
        }

    def _fetch_rendered_html(self, url: str) -> dict[str, Any]:
        return render_service_fetch_html(
            url,
            render_timeout_ms=self.render_timeout_ms,
            render_wait_ms=self.render_wait_ms,
            user_agent=DEFAULT_USER_AGENT,
            stop_requested=self._stop_requested,
        )

    def _render_and_compare(self, url: str, raw_html: str, base_netloc: str) -> dict[str, Any]:
        return render_service_compare(
            url,
            raw_html,
            base_netloc,
            include_subdomains=self.include_subdomains,
            render_timeout_ms=self.render_timeout_ms,
            render_wait_ms=self.render_wait_ms,
            user_agent=DEFAULT_USER_AGENT,
            stop_requested=self._stop_requested,
        )

    def _apply_render_result(self, page: PageResult, result: dict[str, Any]) -> None:
        render_service_apply_result(page, result, self.accessibility_mode)

    def _keyword_hits(self, text: str) -> int:
        if not text or not self.target_keywords:
            return 0
        text_lower = text.lower()
        return sum(1 for kw in self.target_keywords if kw in text_lower)

    def _single_target_url(self) -> str:
        value = (self.scope_value or "").strip()
        if not value:
            return strip_fragment(self.start_url)
        if value.lower().startswith(("http://", "https://")):
            return strip_fragment(normalize_url(value))
        return strip_fragment(urljoin(self.start_url, value))

    def _in_segment(self, url: str) -> bool:
        if self.scope_mode == "all":
            return True
        if self.scope_mode == "single":
            return strip_fragment(url) == self._single_target_url()
        parsed = urlparse(url)
        if self.scope_mode == "subfolder":
            return parsed.path.startswith(self.scope_value or "/")
        if self.scope_mode == "contains":
            return (self.scope_value or "").lower() in url.lower()
        if self.scope_mode == "regex":
            try:
                return bool(re.search(self.scope_value, url, re.I))
            except re.error:
                return True
        return True

    def _site_access(self) -> tuple[str, str, Optional[int], str]:
        return crawler_site_access(
            self.start_url,
            safe_request_fn=self._safe_request,
            timeout=DEFAULT_TIMEOUT,
            log_fn=self._log,
        )

    def _fetch_robots(self, final_url: str) -> tuple[str, str]:
        return crawler_fetch_robots(final_url, safe_request_fn=self._safe_request, timeout=DEFAULT_TIMEOUT)

    def _load_robot_parser(self, robots_url: str) -> Optional[RobotFileParser]:
        return crawler_load_robot_parser(robots_url, safe_request_fn=self._safe_request, timeout=DEFAULT_TIMEOUT)

    def _allowed_by_robots(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        if self.robot_parser is None:
            return True
        try:
            return self.robot_parser.can_fetch(DEFAULT_USER_AGENT, url)
        except Exception:
            return True

    def _note_robots_skip(self, url: str, action: str) -> None:
        """Robots ile engellenen URL'yi bir kez say ve bir kez günlüğe yaz.

        Aynı engelli adrese (ör. her sayfanın menüsündeki /arama) birçok
        sayfadan bağlantı verilir; sayaç bağlantı sayısını değil benzersiz URL
        sayısını göstermelidir.
        """
        url = strip_fragment(url)
        if url in self._robots_skipped_urls:
            return
        self._robots_skipped_urls.add(url)
        self._stat("skipped_robots")
        self._log(f"Robots engeli nedeniyle {action}: {url}")

    def _is_safe_target(self, url: str) -> tuple[bool, str]:
        return validate_url(url)

    def _safe_request(
        self,
        method: str,
        url: str,
        *,
        allow_redirects: bool = True,
        stream: bool = False,
        timeout: Any = REQUEST_TIMEOUT,
        max_redirects: int = MAX_REDIRECTS,
        **kwargs,
    ) -> requests.Response:
        return crawler_safe_request(
            self.session,
            method,
            url,
            stop_requested=lambda: self._stop_requested,
            is_safe_target=self._is_safe_target,
            allow_redirects=allow_redirects,
            stream=stream,
            timeout=timeout,
            max_redirects=max_redirects,
            **kwargs,
        )

    def _fetch_sitemaps(self, final_url: str, robots_url: str) -> tuple[str, list[str], int]:
        result = crawler_fetch_sitemaps(
            final_url,
            robots_url,
            safe_request_fn=self._safe_request,
            is_safe_target=self._is_safe_target,
            stop_requested=lambda: self._stop_requested,
            timeout=DEFAULT_TIMEOUT,
            log_fn=self._log,
        )
        self.sitemap_page_urls = set(result.discovered_urls)
        self.sitemap_meta = dict(result.meta or {})
        return result.status, result.sitemap_urls, result.url_count

    def _parse_page(self, url: str, final_url: str, response: requests.Response, depth: int, base_netloc: str) -> tuple[PageResult, list[str], list[LinkRow], list[ImageRow]]:
        content_type = (response.headers.get("Content-Type") or "").split(";")[0].lower()
        page = PageResult(url=url, final_url=final_url, status_code=response.status_code, content_type=content_type, depth=depth)
        page.is_https = final_url.startswith("https://")
        page.protocol = urlparse(final_url).scheme
        page.redirect_count = len(response.history)
        page.redirect_chain_hops = len(response.history)
        chain_urls = [strip_fragment(r.url) for r in response.history] + [strip_fragment(final_url)]
        page.redirect_chain = " -> ".join([u for u in chain_urls if u])
        page.load_time_ms = int(response.elapsed.total_seconds() * 1000)
        page.html_size_kb = round(len(response.content) / 1024, 2)
        apply_initial_security_cache_headers(page, response)
        page.base_path_url = normalized_base_path_url(final_url)
        page.url_length = len(final_url)
        page.path_depth = path_depth_for_url(final_url)
        parameter_keys = extract_parameter_keys(final_url)
        page.query_param_count = len(parameter_keys)
        page.parameter_keys = ", ".join(parameter_keys)
        page.has_tracking_params = any(key in TRACKING_PARAM_KEYS for key in parameter_keys)

        if "html" not in content_type:
            return page, [], [], []

        html = decode_response_content(response)
        html_lower = html.lower()
        soup = BeautifulSoup(html, "html.parser")
        apply_consent_signals(page, soup, html_lower)

        apply_head_onpage_signals(
            page,
            soup,
            final_url=final_url,
            response_headers=response.headers,
            keyword_hits_fn=self._keyword_hits,
            html_lower=html_lower,
        )
        apply_content_quality_and_trust_signals(
            page,
            soup,
            html=html,
            final_url=final_url,
            response_status_code=response.status_code,
            base_netloc=base_netloc,
            include_subdomains=self.include_subdomains,
            target_keywords=self.target_keywords,
        )

        discovered, links, images, third_party_domains = analyze_links_and_images(
            page,
            soup,
            final_url=final_url,
            base_netloc=base_netloc,
            include_subdomains=self.include_subdomains,
            in_segment_fn=self._in_segment,
            depth=depth,
        )
        apply_resource_signals(
            page,
            soup,
            final_url=final_url,
            base_netloc=base_netloc,
            include_subdomains=self.include_subdomains,
            third_party_domains=third_party_domains,
        )

        unique_schema_types = apply_structured_data_signals(page, soup)

        aria_attrs = ["aria-label", "aria-current", "aria-controls", "aria-expanded", "aria-haspopup"]
        page.aria_count = sum(len(soup.find_all(attrs={attr: True})) for attr in aria_attrs)
        page.role_count = len(soup.find_all(attrs={"role": True}))
        page.skip_link_found = bool(soup.find("a", href=re.compile(r"#main|#content|#center-side", re.I), class_=re.compile(r"skip", re.I))) or bool(soup.find("a", string=re.compile(r"içeriğe|içeriğe geç|skip", re.I)))
        page.cookie_consent_found = page.consent_manager_detected or bool(soup.select('#vf-cookie-consent, .vf-cookie-consent, [data-vf-consent], [data-vf-consent-action], #vf-cookie-open, .cookie-consent, .cookie-banner, .cc-window, [data-cookiecategory], [data-consent]'))
        inputs = soup.find_all(['input','select','textarea'])
        page.form_inputs = len(inputs)
        for inp in inputs:
            if inp.get('type') in {'hidden','submit','button','reset'}:
                continue
            if not form_control_has_label(inp, soup):
                page.form_label_issues += 1
        for form in soup.find_all('form'):
            action = (form.get('action') or '').strip()
            if page.is_https and action.lower().startswith('http://'):
                page.insecure_form_actions += 1
        page.table_count = len(soup.find_all('table'))
        for table in soup.find_all('table'):
            if not table.find('th'):
                page.tables_missing_headers += 1
        for tag in soup.find_all(style=True)[:300]:
            styles = extract_inline_style_map(tag.get('style',''))
            fg = hex_to_rgb(styles.get('color','')) if styles.get('color','').startswith('#') else None
            bg = hex_to_rgb(styles.get('background-color','')) if styles.get('background-color','').startswith('#') else None
            if fg and bg and contrast_ratio(fg,bg) < 4.5:
                page.low_contrast_flags += 1
        if self.accessibility_mode != "off":
            try:
                static_a11y = analyze_accessibility_signals_from_soup(soup)
                apply_accessibility_signals_to_page(page, static_a11y, self.accessibility_mode, "raw")
            except Exception as a11y_exc:
                page.a11y_issue_summary = f"accessibility_static_error:{str(a11y_exc)[:180]}"
        apply_security_privacy_score(page, self.security_privacy_mode)
        page.manifest_found = bool(soup.find("link", rel=lambda v: v and "manifest" in str(v).lower()))
        page.service_worker_found = "serviceworker" in html_lower or "navigator.serviceworker.register" in html_lower
        page.maskable_icon_found = "maskable" in html_lower

        mixed_urls = find_mixed_content_resources(soup) if page.is_https else []
        page.mixed_content_count = len(mixed_urls)
        page.mixed_content_urls = " | ".join(mixed_urls[:10])
        page.third_party_domains_count = len(third_party_domains)
        page.third_party_domains = ", ".join(sorted(third_party_domains)[:20])

        body_or_html = soup.body or soup.html or soup
        if isinstance(body_or_html, Tag):
            nodes, dom_depth, dom_width = walk_dom_metrics(body_or_html)
            page.dom_nodes = nodes
            page.dom_depth = dom_depth
            page.dom_width = dom_width
        page.estimated_request_count = 1 + page.stylesheet_count + page.script_file_count + page.image_count + page.font_file_count
        return page, list(dict.fromkeys(discovered)), links, images

    def _apply_scope_to_results(
        self,
        general: GeneralSummary,
        pages: list[PageResult],
        links: list[LinkRow],
        images: list[ImageRow],
    ) -> tuple[GeneralSummary, list[PageResult], list[LinkRow], list[ImageRow]]:
        if self.scope_mode in ("all", "all_site", "domain"):
            general.crawl_url_count = len(pages)
            general.html_page_count = sum(1 for p in pages if "html" in p.content_type)
            general.image_count = sum(p.image_count for p in pages)
            return general, pages, links, images

        filtered_pages = [p for p in pages if self._in_segment(p.final_url or p.url)]
        allowed_page_urls = {strip_fragment(p.final_url or p.url) for p in filtered_pages}
        filtered_links = [
            l for l in links
            if strip_fragment(l.source_url) in allowed_page_urls
        ]
        filtered_images = [
            i for i in images
            if strip_fragment(i.page_url) in allowed_page_urls
        ]

        general.crawl_url_count = len(filtered_pages)
        general.html_page_count = sum(1 for p in filtered_pages if "html" in p.content_type)
        general.image_count = len(filtered_images)
        return general, filtered_pages, filtered_links, filtered_images

    def _crawl(self) -> tuple[GeneralSummary, list[PageResult], list[LinkRow], list[ImageRow]]:
        general = GeneralSummary()
        pages: list[PageResult] = []
        all_links: list[LinkRow] = []
        all_images: list[ImageRow] = []

        access, final_url, _code, start_protocol = self._site_access()
        general.site_access = access
        general.final_url = final_url
        general.https_ok = "Evet" if final_url.startswith("https://") else "Hayır"
        general.start_protocol = start_protocol
        general.crawl_mode = self.crawl_mode
        general.render_mode = self.render_mode
        general.render_enabled = (self.render_mode != "off" or self.accessibility_mode == "rendered") and self.render_max_pages > 0
        general.accessibility_mode = self.accessibility_mode
        general.accessibility_enabled = self.accessibility_mode != "off"
        if access != "Erişilebilir":
            general.robots_txt = "Kontrol edilmedi"
            general.robots_url = urljoin(final_url, "/robots.txt")
            general.sitemap_status = "Kontrol edilmedi"
            general.sitemap_urls = []
            general.sitemap_url_count = 0
            self._log("Başlangıç URL erişilemedi; ek robots/sitemap istekleri atlandı.", logging.WARNING)
            self._progress(60)
            return general, pages, all_links, all_images

        general.robots_txt, general.robots_url = self._fetch_robots(final_url)
        self.robot_parser = self._load_robot_parser(general.robots_url) if self.respect_robots else None
        if self.respect_robots:
            if self.robot_parser is None:
                self._log("robots.txt okunamadı; robots kuralı uygulanmadan taranacak.", logging.WARNING)
            else:
                self._log(f"robots.txt kuralları yüklendi: {getattr(self.robot_parser, 'rule_count', '?')} kural.")
        if self.scope_mode == "single":
            general.sitemap_status = "Tek sayfa modunda atlandı"
            general.sitemap_urls = []
            general.sitemap_url_count = 0
            self.sitemap_page_urls = set()
        else:
            general.sitemap_status, general.sitemap_urls, general.sitemap_url_count = self._fetch_sitemaps(final_url, general.robots_url)

        if self.scope_mode == "single":
            single_target = self._single_target_url()
            seed_urls: list[tuple[str, int, str]] = [(single_target, 0, "single")]
        else:
            seed_urls = [(final_url, 0, "start")]
        if self.scope_mode != "single" and self.crawl_mode in {"sitemap", "hybrid"} and self.sitemap_page_urls:
            sitemap_seeds = [u for u in sorted(self.sitemap_page_urls) if self._in_segment(u)]
            if self.crawl_mode == "sitemap":
                seed_urls = [(u, 0, "sitemap") for u in sitemap_seeds[: self.max_pages]] or seed_urls
            else:
                for u in sitemap_seeds[: max(self.max_pages * 2, self.max_pages)]:
                    if u != final_url:
                        seed_urls.append((u, path_depth_for_url(u), "sitemap"))
        queue: deque[tuple[str, int, str]] = deque(seed_urls)
        queued: set[str] = {strip_fragment(u) for u, _depth, _source in seed_urls}
        seen: set[str] = set()
        base_netloc = urlparse(final_url).netloc.lower()
        processed_count = 0
        max_queue_size = max(self.max_pages * MAX_QUEUE_MULTIPLIER, self.max_pages + 10)
        self._stat("discovered", len(queued))
        self.crawl_stats["queue_peak"] = max(self.crawl_stats.get("queue_peak", 0), len(queue))
        self._log(f"Crawler modu: {self.crawl_mode} · başlangıç kuyruğu: {len(queue)} URL")

        while queue and processed_count < self.max_pages and not self._stop_requested:
            self.crawl_stats["queue_peak"] = max(self.crawl_stats.get("queue_peak", 0), len(queue))
            current, depth, source = queue.popleft()
            current = strip_fragment(current)
            if current in seen:
                continue
            safe_current, safe_reason = self._is_safe_target(current)
            if not safe_current:
                self._stat("skipped_unsafe")
                self._log(f"Güvensiz hedef atlandı: {current} ({safe_reason})", logging.WARNING)
                seen.add(current)
                continue
            if not self._allowed_by_robots(current):
                self._note_robots_skip(current, "atlandı")
                seen.add(current)
                continue
            seen.add(current)
            processed_count += 1
            self._stat("processed")
            try:
                if self.crawl_delay > 0:
                    time.sleep(self.crawl_delay)
                fetch_start = time.perf_counter()
                r = self._safe_request("GET", current, timeout=REQUEST_TIMEOUT, allow_redirects=True)
                fetch_ms = int((time.perf_counter() - fetch_start) * 1000)
                final = strip_fragment(r.url)
                self.recent_crawled_urls.append(final)
                self._log(f"Taranıyor: {final} · HTTP {r.status_code} · {fetch_ms} ms")
                raw_html_for_render = ""
                try:
                    if "html" in ((r.headers.get("Content-Type") or "").lower()):
                        raw_html_for_render = decode_response_content(r)
                except Exception:
                    raw_html_for_render = ""
                page, discovered, links, images = self._parse_page(current, final, r, depth, base_netloc)
                render_needed = (self.render_mode != "off" or self.accessibility_mode == "rendered")
                if render_needed and raw_html_for_render and page.status_code and page.status_code < 400:
                    if self.render_unavailable_reason:
                        page.render_status = "skipped_unavailable"
                        page.render_error = self.render_unavailable_reason
                    elif safe_counter_value(self.crawl_stats, "render_pages_requested") >= self.render_max_pages:
                        page.render_status = "skipped_limit"
                        self._stat("render_pages_skipped_limit")
                    else:
                        self._stat("render_pages_requested")
                        try:
                            self._log(f"Rendered HTML alınıyor: {final}")
                            render_result = self._render_and_compare(final, raw_html_for_render, base_netloc)
                            self._apply_render_result(page, render_result)
                            self._stat("render_pages_success")
                            self._stat("render_total_ms", int(render_result.get("render_ms") or 0))
                            if page.render_title_changed:
                                self._stat("render_changed_title_count")
                            if page.render_meta_description_changed:
                                self._stat("render_changed_meta_count")
                            if page.render_h1_changed:
                                self._stat("render_changed_h1_count")
                            if page.render_canonical_changed:
                                self._stat("render_changed_canonical_count")
                            if page.render_robots_changed:
                                self._stat("render_changed_robots_count")
                            if page.render_body_changed_likely:
                                self._stat("render_changed_text_count")
                            self._stat("render_extra_links_total", page.render_extra_internal_links + page.render_extra_external_links)
                            self._stat("render_extra_images_total", page.render_extra_image_count)
                            if self.render_mode == "discover" and render_result.get("extra_internal_links"):
                                for extra_url in render_result.get("extra_internal_links") or []:
                                    if extra_url not in discovered:
                                        discovered.append(extra_url)
                        except Exception as render_exc:
                            err_msg = str(render_exc)[:500]
                            page.render_status = "error"
                            page.render_error = err_msg
                            self._stat("render_pages_failed")
                            self._log(f"Render hatası: {final} -> {err_msg}", logging.WARNING)
                            if "Playwright" in err_msg or "playwright" in err_msg or "Chromium" in err_msg:
                                self.render_unavailable_reason = err_msg
                page.crawl_status = "fetched"
                page.crawl_fetch_ms = fetch_ms
                page.crawl_source = source
                if page.load_time_ms is None:
                    page.load_time_ms = fetch_ms
                if is_non_html_resource(page):
                    # sitemap.xml, RSS/Atom, PDF vb. HTML belge değildir; title/H1/meta/head
                    # kontrollerine sokulmaz. 4xx/5xx yanıtlar hata kontrolleri için listede kalır.
                    self._stat("skipped_non_html")
                    self._log(f"HTML olmayan kaynak sayfa analizinden çıkarıldı: {final} ({page.content_type or 'içerik türü yok'})")
                else:
                    pages.append(page)
                all_links.extend(links)
                all_images.extend(images)

                if self.scope_mode != "single" and self.crawl_mode != "sitemap":
                    for nxt in discovered:
                        nxt = strip_fragment(nxt)
                        if nxt in seen or nxt in queued:
                            continue
                        safe_target, safe_reason = self._is_safe_target(nxt)
                        if not safe_target:
                            self._stat("skipped_unsafe")
                            self._log(f"Güvensiz hedef atlandı: {nxt} ({safe_reason})", logging.WARNING)
                            continue
                        if not self._allowed_by_robots(nxt):
                            self._note_robots_skip(nxt, "kuyruğa alınmadı")
                            continue
                        if len(queued) < max_queue_size:
                            queue.append((nxt, depth + 1, "link"))
                            queued.add(nxt)
                            self._stat("discovered")
                        else:
                            self._log(f"Kuyruk güvenlik sınırı nedeniyle URL alınmadı: {nxt}", logging.WARNING)
            except Exception as exc:
                err_type, err_detail = classify_request_exception(exc)
                self._stat("fetch_errors")
                if err_type == "timeout":
                    self._stat("timeouts")
                elif err_type == "dns":
                    self._stat("dns_errors")
                elif err_type == "ssl":
                    self._stat("ssl_errors")
                elif err_type == "connection":
                    self._stat("connection_errors")
                elif err_type == "too_many_redirects":
                    self._stat("too_many_redirects")
                level = logging.INFO if err_type == "stopped" else logging.WARNING
                self._log(f"Crawl hatası [{err_type}]: {current} -> {err_detail}", level)
                pages.append(PageResult(
                    url=current,
                    final_url=current,
                    status_code=None,
                    content_type="error",
                    depth=depth,
                    notes=err_detail,
                    crawl_status="error" if err_type != "stopped" else "stopped",
                    crawl_error_type=err_type,
                    crawl_error_detail=err_detail,
                    crawl_source=source,
                ))
            self._progress(min(65, int((processed_count / max(self.max_pages, 1)) * 65)))

        if queue and processed_count >= self.max_pages:
            general.crawl_max_pages_reached = True
            self._log(f"Max URL sınırına ulaşıldı: {self.max_pages}. Kuyrukta kalan URL: {len(queue)}", logging.WARNING)
        if self._stop_requested:
            general.crawl_stopped_by_user = True

        general.crawl_queue_peak = safe_counter_value(self.crawl_stats, "queue_peak")
        general.crawl_discovered_count = safe_counter_value(self.crawl_stats, "discovered")
        general.crawl_processed_count = safe_counter_value(self.crawl_stats, "processed")
        general.crawl_skipped_robots = safe_counter_value(self.crawl_stats, "skipped_robots")
        general.crawl_skipped_unsafe = safe_counter_value(self.crawl_stats, "skipped_unsafe")
        general.crawl_fetch_errors = safe_counter_value(self.crawl_stats, "fetch_errors")
        general.crawl_timeouts = safe_counter_value(self.crawl_stats, "timeouts")
        general.crawl_dns_errors = safe_counter_value(self.crawl_stats, "dns_errors")
        general.crawl_ssl_errors = safe_counter_value(self.crawl_stats, "ssl_errors")
        general.crawl_connection_errors = safe_counter_value(self.crawl_stats, "connection_errors")
        general.crawl_too_many_redirects = safe_counter_value(self.crawl_stats, "too_many_redirects")
        general.render_mode = self.render_mode
        general.render_enabled = (self.render_mode != "off" or self.accessibility_mode == "rendered") and self.render_max_pages > 0
        general.accessibility_mode = self.accessibility_mode
        general.accessibility_enabled = self.accessibility_mode != "off"
        general.render_error = self.render_unavailable_reason
        general.render_pages_requested = safe_counter_value(self.crawl_stats, "render_pages_requested")
        general.render_pages_success = safe_counter_value(self.crawl_stats, "render_pages_success")
        general.render_pages_failed = safe_counter_value(self.crawl_stats, "render_pages_failed")
        general.render_pages_skipped_limit = safe_counter_value(self.crawl_stats, "render_pages_skipped_limit")
        general.render_total_ms = safe_counter_value(self.crawl_stats, "render_total_ms")
        general.render_changed_title_count = safe_counter_value(self.crawl_stats, "render_changed_title_count")
        general.render_changed_meta_count = safe_counter_value(self.crawl_stats, "render_changed_meta_count")
        general.render_changed_h1_count = safe_counter_value(self.crawl_stats, "render_changed_h1_count")
        general.render_changed_canonical_count = safe_counter_value(self.crawl_stats, "render_changed_canonical_count")
        general.render_changed_robots_count = safe_counter_value(self.crawl_stats, "render_changed_robots_count")
        general.render_changed_text_count = safe_counter_value(self.crawl_stats, "render_changed_text_count")
        general.render_extra_links_total = safe_counter_value(self.crawl_stats, "render_extra_links_total")
        general.render_extra_images_total = safe_counter_value(self.crawl_stats, "render_extra_images_total")
        general.accessibility_pages_checked = sum(1 for p in pages if getattr(p, "accessibility_mode", "off") != "off")
        general.accessibility_rendered_pages_checked = sum(1 for p in pages if getattr(p, "accessibility_source", "") == "rendered")
        if general.accessibility_pages_checked:
            general.accessibility_avg_score = int(round(sum(int(getattr(p, "accessibility_score", 0) or 0) for p in pages if getattr(p, "accessibility_mode", "off") != "off") / max(general.accessibility_pages_checked, 1)))
        general.accessibility_pages_with_errors = sum(1 for p in pages if int(getattr(p, "accessibility_error_count", 0) or 0) > 0)
        general.accessibility_pages_with_warnings = sum(1 for p in pages if int(getattr(p, "accessibility_warning_count", 0) or 0) > 0)
        general.accessibility_total_errors = sum(int(getattr(p, "accessibility_error_count", 0) or 0) for p in pages)
        general.accessibility_total_warnings = sum(int(getattr(p, "accessibility_warning_count", 0) or 0) for p in pages)
        general.accessibility_total_notices = sum(int(getattr(p, "accessibility_notice_count", 0) or 0) for p in pages)
        general.accessibility_low_contrast_total = sum(int(getattr(p, "low_contrast_flags", 0) or 0) for p in pages)
        general.accessibility_tap_target_total = sum(int(getattr(p, "a11y_tap_target_issues", 0) or 0) for p in pages)
        general.render_available = bool(general.render_pages_success > 0 or (general.render_enabled and not general.render_error and general.render_pages_requested == 0))

        general, pages, all_links, all_images = self._apply_scope_to_results(general, pages, all_links, all_images)
        return general, pages, all_links, all_images

    def _postprocess_links(self, pages: list[PageResult], links: list[LinkRow]):
        status_map: dict[str, int] = {}
        for p in pages:
            for key in {strip_fragment(p.final_url), strip_fragment(p.url)}:
                if p.status_code is not None:
                    status_map[key] = p.status_code

        unresolved_internal: dict[str, list[LinkRow]] = defaultdict(list)
        for row in links:
            if row.scope == "Internal":
                code = status_map.get(strip_fragment(row.target_url))
                row.status_code = code
                if code is None:
                    row.broken = "Unknown"
                    unresolved_internal[strip_fragment(row.target_url)].append(row)
                elif code >= 400:
                    row.broken = "Yes"
                else:
                    row.broken = "No"
            else:
                row.broken = "Unknown"

        for target_url, rows in list(unresolved_internal.items())[:150]:
            safe_target, safe_reason = self._is_safe_target(target_url)
            if not safe_target:
                self._log(f"Link doğrulaması atlandı: {target_url} ({safe_reason})")
                continue
            try:
                time.sleep(CRAWL_DELAY)
                resp = self._safe_request("HEAD", target_url, timeout=DEFAULT_TIMEOUT, allow_redirects=True)
                if resp.status_code in {405, 501} or resp.status_code < 100:
                    time.sleep(CRAWL_DELAY)
                    resp = self._safe_request("GET", target_url, timeout=DEFAULT_TIMEOUT, allow_redirects=True, stream=True)
                code = resp.status_code
                status_map[target_url] = code
                final_target = strip_fragment(resp.url)
                hops = len(resp.history)
                for row in rows:
                    row.status_code = code
                    row.broken = "Yes" if code >= 400 else "No"
                    row.redirected = hops > 0
                    row.final_target_url = final_target
                    row.redirect_hops = hops
            except Exception:
                continue

    def _enrich_link_graph(self, pages: list[PageResult], links: list[LinkRow]):
        page_map = {strip_fragment(p.final_url or p.url): p for p in pages}
        inbound_sources: dict[str, set[str]] = defaultdict(set)
        inbound_edges: Counter[str] = Counter()
        outbound_targets: dict[str, set[str]] = defaultdict(set)
        path_variants: defaultdict[str, set[str]] = defaultdict(set)
        for p in pages:
            path_variants[p.base_path_url].add(strip_fragment(p.final_url or p.url))
        for row in links:
            source_key = strip_fragment(row.source_url)
            target_key = strip_fragment(row.target_url)
            if row.scope == "Internal":
                outbound_targets[source_key].add(target_key)
                inbound_sources[target_key].add(source_key)
                inbound_edges[target_key] += 1
                target_page = page_map.get(target_key)
                if target_page:
                    row.status_code = row.status_code or target_page.status_code
                    row.redirect_hops = max(row.redirect_hops, target_page.redirect_chain_hops or 0)
                    row.final_target_url = row.final_target_url or (target_page.final_url or target_page.url)
                    row.redirected = row.redirect_hops > 0
        for page in pages:
            page_key = strip_fragment(page.final_url or page.url)
            page.inbound_internal_links = inbound_edges.get(page_key, 0)
            page.unique_inbound_internal_links = len(inbound_sources.get(page_key, set()))
            page.unique_outbound_internal_links = len(outbound_targets.get(page_key, set()))
            page.parameter_variant_count = len(path_variants.get(page.base_path_url, {page_key}))


    def _enrich_images(self, images: list[ImageRow]):
        seen = set()
        for img in images[:250]:
            if not img.src or img.src in seen:
                continue
            seen.add(img.src)
            ok, _ = self._is_safe_target(img.src if img.src.startswith('http') else urljoin(self.start_url, img.src))
            if not ok:
                continue
            try:
                time.sleep(CRAWL_DELAY)
                resp = self._safe_request('HEAD', img.src, timeout=DEFAULT_TIMEOUT, allow_redirects=True)
                if resp.status_code in {405, 501} or resp.status_code < 100:
                    time.sleep(CRAWL_DELAY)
                    resp = self._safe_request('GET', img.src, timeout=DEFAULT_TIMEOUT, allow_redirects=True, stream=True)
                img.status_code = resp.status_code
                img.broken = 'Yes' if resp.status_code >= 400 else 'No'
                cl = resp.headers.get('Content-Length')
                if cl and cl.isdigit():
                    img.size_kb = str(round(int(cl)/1024,1))
            except Exception:
                continue

    def _sitewide_checks(self, general: GeneralSummary, pages: list[PageResult], links: list[LinkRow], images: list[ImageRow]):
        page_map = {strip_fragment(p.final_url or p.url): p for p in pages}
        # canonical target status + cycle
        for p in pages:
            if p.canonical_target_url:
                target = page_map.get(strip_fragment(p.canonical_target_url))
                if target:
                    p.canonical_target_status = target.status_code
                    # Kendine canonical veren noindex sayfa çelişki değildir (ör. /arama);
                    # yalnız başka bir URL'ye canonical verilip o hedef noindex ise raporlanır.
                    is_self = strip_fragment(p.canonical_target_url) == strip_fragment(p.final_url or p.url)
                    p.canonical_target_noindex = (not is_self) and target.indexable == 'noindex'
        for p in pages:
            if not p.canonical_target_url:
                continue
            seen = set()
            cur = p
            for _ in range(5):
                c = strip_fragment(cur.canonical_target_url or '')
                if not c or c in seen:
                    break
                seen.add(c)
                nxt = page_map.get(c)
                if not nxt:
                    break
                if strip_fragment(nxt.canonical_target_url or '') == strip_fragment(p.final_url or p.url) and strip_fragment(nxt.final_url or nxt.url) != strip_fragment(p.final_url or p.url):
                    p.canonical_cycle = True
                    nxt.canonical_cycle = True
                    break
                cur = nxt
        # hreflang reciprocal
        # Stage 51: the previous implementation only looked at the first 10
        # targets and counted "target not in our crawl" as a reciprocal
        # miss, which produced false positives whenever the partner-language
        # set lived outside the crawl scope. Now we walk every target and
        # separately track:
        #   * hreflang_reciprocal_issues: real miss (target was crawled but
        #     does not point back)
        #   * hreflang_uncovered_targets: target wasn't crawled, so we
        #     cannot judge reciprocity — surfaced as a notice, not a warning.
        href_map = {}
        for p in pages:
            if p.hreflang_urls:
                href_map[strip_fragment(p.final_url or p.url)] = [strip_fragment(u.strip()) for u in p.hreflang_urls.split('|') if u.strip()]
        for url, targets in href_map.items():
            page_map[url].hreflang_self_missing = url not in targets
            for t in targets:
                if t == url:
                    continue
                target_page = page_map.get(t)
                if target_page is None:
                    if hasattr(page_map[url], "hreflang_uncovered_targets"):
                        page_map[url].hreflang_uncovered_targets += 1
                    continue
                if not target_page.hreflang_urls:
                    page_map[url].hreflang_reciprocal_issues += 1
                    continue
                back = [strip_fragment(u.strip()) for u in target_page.hreflang_urls.split('|') if u.strip()]
                if url not in back:
                    page_map[url].hreflang_reciprocal_issues += 1
        # near duplicate jaccard
        wordsets = [(p, {w.lower() for w in tokenize_words(p.text_snippet + ' ' + (p.first_h1 or '') + ' ' + (p.title or ''))}) for p in pages if p.word_count_main >= 50]
        for i in range(min(len(wordsets),80)):
            p1, s1 = wordsets[i]
            if not s1:
                continue
            dupes = []
            for j in range(i+1, min(len(wordsets),80)):
                p2, s2 = wordsets[j]
                if not s2:
                    continue
                sim = len(s1 & s2) / max(len(s1 | s2),1)
                if sim >= 0.8:
                    dupes.append(p2.final_url or p2.url)
                    p2.near_duplicate_urls = ' | '.join(filter(None, [p2.near_duplicate_urls, p1.final_url or p1.url]))[:800]
            if dupes:
                p1.near_duplicate_urls = ' | '.join(dupes)[:800]
        # www consistency and trailing slash checks
        try:
            pu = urlparse(general.final_url)
            host = pu.netloc
            scheme = pu.scheme or 'https'
            bare = host[4:] if host.startswith('www.') else host
            www = host if host.startswith('www.') else 'www.' + host
            for test_host, key in [(bare,'bare'),(www,'www')]:
                test_url = f'{scheme}://{test_host}/'
                resp = self._safe_request('GET', test_url, timeout=DEFAULT_TIMEOUT, allow_redirects=True)
                self.www_check[key] = {'status': resp.status_code, 'final': strip_fragment(resp.url)}
            general.www_redirect_ok = strip_fragment(self.www_check.get('bare',{}).get('final','')) == strip_fragment(self.www_check.get('www',{}).get('final',''))
        except Exception:
            general.www_redirect_ok = None
        try:
            test = general.final_url.rstrip('/')
            if not test:
                test = general.final_url
            alt = test + '/' if not test.endswith('/') else test[:-1]
            r1 = self._safe_request('HEAD', test, timeout=DEFAULT_TIMEOUT, allow_redirects=True)
            r2 = self._safe_request('HEAD', alt, timeout=DEFAULT_TIMEOUT, allow_redirects=True)
            general.trailing_slash_ok = strip_fragment(r1.url) == strip_fragment(r2.url)
            self.trailing_slash_check = {'a': strip_fragment(r1.url), 'b': strip_fragment(r2.url), 'a_status': r1.status_code, 'b_status': r2.status_code}
        except Exception:
            general.trailing_slash_ok = None
        # link redirects
        redirect_targets = defaultdict(list)
        for l in links:
            if l.scope == 'Internal' and l.redirect_hops > 0:
                redirect_targets[l.source_url].append(l.target_url)
        for p in pages:
            if redirect_targets.get(p.final_url or p.url):
                p.notes = (p.notes + ' Internal links to redirects: ' + ' | '.join(redirect_targets[p.final_url or p.url][:3])).strip()

    def _fetch_pagespeed(self, general: GeneralSummary, url: str, pages: list[PageResult]) -> tuple[list[PagespeedMetric], list[PagespeedOpportunity]]:
        return pagespeed_service_fetch_metrics(
            general,
            url,
            pages,
            session=self.session,
            psi_api_key=self.psi_api_key,
            psi_strategy=self.psi_strategy,
            psi_categories=self.psi_categories,
            crux_api_key=self.crux_api_key,
            crux_scope=self.crux_scope,
            crux_form_factor=self.crux_form_factor,
            log_fn=self._log,
            default_timeout=DEFAULT_TIMEOUT,
        )

    def _apply_gsc_search_analytics(self, general: GeneralSummary, pages: list[PageResult]) -> None:
        general.gsc_enabled = bool(self.gsc_access_token)
        general.gsc_site_url = self.gsc_site_url
        if not self.gsc_access_token:
            general.gsc_search_analytics_status = "disabled"
            general.gsc_search_analytics_error = "GSC access token yok."
            return
        try:
            end_date = (datetime.now(timezone.utc).replace(tzinfo=None).date() - timedelta(days=1))
            start_date = end_date - timedelta(days=max(self.gsc_days - 1, 0))
            site_url = normalize_gsc_site_url(self.gsc_site_url, general.final_url)
            endpoint = f"https://www.googleapis.com/webmasters/v3/sites/{quote(site_url, safe='')}/searchAnalytics/query"
            body = {
                "startDate": start_date.isoformat(),
                "endDate": end_date.isoformat(),
                "dimensions": ["page"],
                "rowLimit": 1000,
                "dataState": "final",
            }
            resp = self.session.post(endpoint, headers=gsc_auth_headers(self.gsc_access_token), json=body, timeout=max(DEFAULT_TIMEOUT, 45))
            if not resp.ok:
                general.gsc_search_analytics_status = "error"
                general.gsc_search_analytics_error = f"HTTP {resp.status_code}: {resp.text[:400]}"
                self._log(f"GSC Search Analytics hatası: {general.gsc_search_analytics_error}")
                return
            rows = resp.json().get("rows", []) or []
            general.gsc_search_analytics_status = "ok"
            general.gsc_search_analytics_rows = len(rows)
            by_url: dict[str, dict[str, Any]] = {}
            total_clicks = 0.0
            total_impressions = 0.0
            weighted_position = 0.0
            for row in rows:
                keys = row.get("keys") or []
                if not keys:
                    continue
                page_url = strip_fragment(keys[0])
                clicks = safe_float(row.get("clicks"), 0.0)
                impressions = safe_float(row.get("impressions"), 0.0)
                ctr = safe_float(row.get("ctr"), 0.0)
                position = safe_float(row.get("position"), 0.0)
                by_url[page_url] = {"clicks": clicks, "impressions": impressions, "ctr": ctr, "position": position}
                total_clicks += clicks
                total_impressions += impressions
                weighted_position += position * impressions
            for page in pages:
                candidates = [strip_fragment(page.final_url or page.url), strip_fragment(page.url or "")]
                match = None
                for candidate in candidates:
                    match = by_url.get(candidate)
                    if match:
                        break
                if match:
                    page.gsc_clicks = match["clicks"]
                    page.gsc_impressions = match["impressions"]
                    page.gsc_ctr = match["ctr"]
                    page.gsc_position = match["position"]
            general.gsc_total_clicks = round(total_clicks, 2)
            general.gsc_total_impressions = round(total_impressions, 2)
            general.gsc_avg_ctr = round(total_clicks / total_impressions, 4) if total_impressions else 0.0
            general.gsc_avg_position = round(weighted_position / total_impressions, 2) if total_impressions else 0.0
        except Exception as exc:
            general.gsc_search_analytics_status = "error"
            general.gsc_search_analytics_error = str(exc)[:500]
            self._log(f"GSC Search Analytics istisnası: {exc}")

    def _apply_gsc_url_inspection(self, general: GeneralSummary, pages: list[PageResult]) -> None:
        general.gsc_enabled = bool(self.gsc_access_token)
        general.gsc_site_url = self.gsc_site_url
        general.gsc_url_inspection_enabled = bool(self.gsc_access_token and self.gsc_url_inspection_enabled and self.gsc_inspection_max_pages > 0)
        if not self.gsc_access_token:
            general.gsc_url_inspection_status = "disabled"
            general.gsc_url_inspection_error = "GSC access token yok."
            return
        if not self.gsc_url_inspection_enabled or self.gsc_inspection_max_pages <= 0:
            general.gsc_url_inspection_status = "disabled"
            general.gsc_url_inspection_error = "URL Inspection kapalı."
            return
        site_url = normalize_gsc_site_url(self.gsc_site_url, general.final_url)
        endpoint = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
        headers = gsc_auth_headers(self.gsc_access_token)
        checked = 0
        errors = 0
        for page in pages:
            if checked >= self.gsc_inspection_max_pages or self._stop_requested:
                break
            if page.status_code and page.status_code >= 400:
                continue
            inspection_url = page.final_url or page.url
            try:
                body = {"inspectionUrl": inspection_url, "siteUrl": site_url}
                resp = self.session.post(endpoint, headers=headers, json=body, timeout=max(DEFAULT_TIMEOUT, 45))
                checked += 1
                if not resp.ok:
                    errors += 1
                    page.gsc_inspection_status = "error"
                    page.gsc_inspection_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
                    continue
                payload = resp.json().get("inspectionResult", {}) or {}
                index_status = payload.get("indexStatusResult", {}) or {}
                mobile = payload.get("mobileUsabilityResult", {}) or {}
                rich = payload.get("richResultsResult", {}) or {}
                page.gsc_inspection_status = "ok"
                page.gsc_verdict = index_status.get("verdict", "") or ""
                page.gsc_coverage_state = index_status.get("coverageState", "") or ""
                page.gsc_indexing_state = index_status.get("indexingState", "") or ""
                page.gsc_page_fetch_state = index_status.get("pageFetchState", "") or ""
                page.gsc_robots_txt_state = index_status.get("robotsTxtState", "") or ""
                page.gsc_last_crawl_time = index_status.get("lastCrawlTime", "") or ""
                page.gsc_user_canonical = index_status.get("userCanonical", "") or ""
                page.gsc_google_canonical = index_status.get("googleCanonical", "") or ""
                page.gsc_mobile_usability_verdict = mobile.get("verdict", "") or ""
                page.gsc_rich_results_verdict = rich.get("verdict", "") or ""
                page.gsc_referring_urls_count = len(index_status.get("referringUrls") or [])
            except Exception as exc:
                checked += 1
                errors += 1
                page.gsc_inspection_status = "error"
                page.gsc_inspection_error = str(exc)[:300]
        general.gsc_url_inspection_checked = checked
        general.gsc_url_inspection_errors = errors
        general.gsc_url_inspection_status = "ok" if checked and errors == 0 else ("partial" if checked else "no_urls")
        if errors:
            general.gsc_url_inspection_error = f"{errors} URL Inspection çağrısı başarısız oldu."


    def _apply_security_privacy_summary(self, general: GeneralSummary, pages: list[PageResult]) -> None:
        general.security_privacy_mode = self.security_privacy_mode
        general.security_privacy_enabled = self.security_privacy_mode != "off"
        if self.security_privacy_mode == "off":
            return
        html_pages = [p for p in pages if "html" in (p.content_type or "")]
        general.security_privacy_pages_checked = len(html_pages)
        if not html_pages:
            return
        general.security_privacy_avg_score = int(round(sum(int(getattr(p, "security_header_score", 100) or 0) for p in html_pages) / max(len(html_pages), 1)))
        general.security_privacy_pages_with_risk = sum(1 for p in html_pages if int(getattr(p, "security_header_score", 100) or 0) < 80)
        general.security_missing_headers_total = sum(int(getattr(p, "security_missing_header_count", 0) or 0) for p in html_pages)
        general.security_weak_csp_pages = sum(1 for p in html_pages if not (getattr(p, "csp_found", False) or getattr(p, "csp_meta_found", False)) or getattr(p, "csp_unsafe_inline", False) or getattr(p, "csp_unsafe_eval", False))
        general.security_cookie_risk_pages = sum(1 for p in html_pages if (int(getattr(p, "cookies_secure_missing", 0) or 0) + int(getattr(p, "cookies_httponly_missing", 0) or 0) + int(getattr(p, "cookies_samesite_missing", 0) or 0)) > 0)
        general.security_external_sri_missing_total = sum(int(getattr(p, "external_scripts_without_sri", 0) or 0) + int(getattr(p, "external_stylesheets_without_sri", 0) or 0) for p in html_pages)
        general.privacy_tracker_pages = sum(1 for p in html_pages if int(getattr(p, "tracker_script_count", 0) or 0) > 0)
        general.privacy_tracker_total = sum(int(getattr(p, "tracker_script_count", 0) or 0) for p in html_pages)
        general.privacy_analytics_without_consent_pages = sum(1 for p in html_pages if getattr(p, "analytics_without_consent_risk", False))
        general.privacy_consent_pages = sum(1 for p in html_pages if getattr(p, "cookie_consent_found", False) or getattr(p, "consent_manager_detected", False))
        general.privacy_policy_pages = sum(1 for p in html_pages if getattr(p, "privacy_link_found", False))
        general.privacy_cookie_policy_pages = sum(1 for p in html_pages if getattr(p, "cookie_policy_link_found", False))

    def _build_issue_groups(self, general: GeneralSummary, pages: list[PageResult], links: list[LinkRow], images: list[ImageRow], metrics: list[PagespeedMetric], opps: list[PagespeedOpportunity]) -> list[IssueGroup]:
        groups: list[IssueGroup] = []
        title_counter = Counter([p.title for p in pages if p.title])
        meta_counter = Counter([p.meta_description for p in pages if p.meta_description])

        def add(group: Optional[IssueGroup]):
            if group:
                groups.append(group)

        add(build_issue_group(
            "missing_title", "error", "SEO", "On-Page", "Title eksik", "Title etiketi yoksa konu sinyali zayıflar.", "Her sayfa için benzersiz ve niyet uyumlu bir title yaz.", ["URL", "Title", "H1"],
            [{"URL": p.final_url, "Title": p.title or "-", "H1": p.first_h1 or "-"} for p in pages if not p.title],
        ))
        dup_title_rows = [{"URL": p.final_url, "Title": p.title, "Uzunluk": p.title_length, "Grup Boyutu": title_counter[p.title]} for p in pages if p.title and title_counter[p.title] > 1]
        add(build_issue_group(
            "duplicate_title", "warning", "SEO", "On-Page", "Tekrarlanan başlık (title)", "Aynı title birden fazla sayfada kullanıldığında konu ayrımı zayıflar.", "Her sayfa için benzersiz title yaz ve sayfa niyetini ayır.", ["URL", "Title", "Uzunluk", "Grup Boyutu"], dup_title_rows, dup_title_rows[0]["Title"] if dup_title_rows else ""
        ))
        add(build_issue_group(
            "missing_meta", "warning", "SEO", "On-Page", "Meta description eksik", "Meta description CTR üzerinde dolaylı etkiye sahiptir.", "Her önemli sayfa için açıklayıcı meta description ekle.", ["URL", "Title", "Meta Len"],
            [{"URL": p.final_url, "Title": p.title or "-", "Meta Len": p.meta_description_length} for p in pages if not p.meta_description],
        ))
        dup_meta_rows = [{"URL": p.final_url, "Meta Description": p.meta_description, "Uzunluk": p.meta_description_length, "Grup Boyutu": meta_counter[p.meta_description]} for p in pages if p.meta_description and meta_counter[p.meta_description] > 1]
        add(build_issue_group(
            "duplicate_meta", "notice", "SEO", "On-Page", "Tekrarlanan meta açıklama", "Aynı açıklama farklı niyetleri ayrıştıramaz.", "Sayfa amacına göre özgün description kullan.", ["URL", "Meta Description", "Uzunluk", "Grup Boyutu"], dup_meta_rows, dup_meta_rows[0]["Meta Description"] if dup_meta_rows else ""
        ))
        add(build_issue_group(
            "missing_h1", "warning", "SEO", "On-Page", "H1 eksik", "H1 içeriğin ana konusunu netleştirir.", "Sayfa ana konusu için tek bir H1 ekle.", ["URL", "Title", "H1 Sayısı", "İlk H2"],
            [{"URL": p.final_url, "Title": p.title or "-", "H1 Sayısı": p.h1_count, "İlk H2": p.first_h2 or "-"} for p in pages if p.h1_count == 0],
        ))
        add(build_issue_group(
            "multiple_h1", "notice", "SEO", "On-Page", "Birden fazla H1", "Fazla H1, ana konu sinyalini dağıtabilir.", "Tek ana H1 bırak ve diğerlerini H2/H3 olarak düzenle.", ["URL", "Title", "H1 Sayısı", "İlk H1"],
            [{"URL": p.final_url, "Title": p.title or "-", "H1 Sayısı": p.h1_count, "İlk H1": p.first_h1 or "-"} for p in pages if p.h1_count > 1],
        ))
        add(build_issue_group(
            "heading_hierarchy", "notice", "SEO", "On-Page", "Başlık hiyerarşisi bozuk", "H1→H2→H3 akışı bozulduğunda içerik yapısı zayıflar.", "Başlık seviyelerini sırayla kullan.", ["URL", "Title", "H1", "H2", "H3"],
            [{"URL": p.final_url, "Title": p.title or "-", "H1": p.h1_count, "H2": p.h2_count, "H3": p.h3_count} for p in pages if not p.heading_hierarchy_ok],
        ))
        add(build_issue_group(
            "missing_viewport", "warning", "SEO", "Head", "Viewport etiketi eksik", "Mobil uyumluluk için viewport etiketi kritik.", "Head bölümüne viewport meta etiketi ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.viewport_found],
        ))
        add(build_issue_group(
            "missing_charset", "notice", "SEO", "Head", "Charset etiketi eksik", "Karakter kodlaması yanlışsa içerik bozulabilir.", "UTF-8 charset meta etiketi ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.charset_found],
        ))
        add(build_issue_group(
            "missing_favicon", "notice", "SEO", "Head", "Favicon eksik", "Marka görünürlüğü ve SERP ikon görünümü için favicon yararlıdır.", "Geçerli bir favicon tanımla.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.favicon_found],
        ))
        add(build_issue_group(
            "missing_og", "notice", "SEO", "Head", "Open Graph eksik", "Sosyal paylaşım görünümü zayıflar.", "og:title, og:description ve og:image ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.og_found],
        ))
        add(build_issue_group(
            "missing_twitter", "notice", "SEO", "Head", "Twitter Card eksik", "Sosyal paylaşım önizlemesi eksik kalır.", "Twitter meta etiketlerini ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.twitter_found],
        ))
        add(build_issue_group(
            "missing_canonical", "warning", "General", "Canonical", "Canonical eksik", "Canonical yoksa duplicate URL yönetimi zorlaşır.", "Self canonical veya doğru kanonik URL tanımla.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.canonical],
        ))
        add(build_issue_group(
            "noindex_pages", "warning", "General", "Indexing", "Noindex sayfalar", "Noindex önemli sayfalarda görünürlüğü kesebilir.", "Noindex kullanılan sayfaları niyetine göre gözden geçir.", ["URL", "Title", "Robots"],
            [{"URL": p.final_url, "Title": p.title or "-", "Robots": p.robots_meta or "-"} for p in pages if p.indexable == "noindex"],
        ))
        add(build_issue_group(
            "https_off", "error", "General", "HTTPS", "HTTPS kullanılmıyor", "HTTPS hem güvenlik hem sayfa deneyimi için temel sinyaldir.", "Siteyi HTTPS'e yönlendir ve mixed content sorunlarını gider.", ["URL", "Protocol"],
            [{"URL": p.final_url, "Protocol": p.protocol} for p in pages if not p.is_https],
        ))
        add(build_issue_group(
            "missing_hreflang", "notice", "SEO", "International", "Hreflang eksik", "Çok dilli yapılarda dil eşleştirmesi zayıflar.", "Dil sürümleri için hreflang tanımla.", ["URL", "Lang", "Content-Language"],
            [{"URL": p.final_url, "Lang": p.lang_attr or "-", "Content-Language": p.content_language or "-"} for p in pages if p.multilingual_url and p.hreflang_count == 0],
        ))
        add(build_issue_group(
            "missing_schema", "warning", "SEO", "Structured Data", "Schema eksik", "Yapısal veri yoksa rich result fırsatları azalır.", "JSON-LD veya uygun microdata schema ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if p.schema_jsonld_count == 0 and p.schema_microdata_count == 0],
        ))
        add(build_issue_group(
            "missing_alt", "warning", "SEO", "Image SEO", "Alt text eksik görseller", "Alt text eksikliği görsel SEO ve erişilebilirliği zayıflatır.", "Bilgi taşıyan görsellere açıklayıcı alt metin ekle.", ["Sayfa", "Görsel", "Alt", "Format", "Width", "Height"],
            [{"Sayfa": i.page_url, "Görsel": i.src, "Alt": i.alt or "-", "Format": i.format, "Width": i.width or "-", "Height": i.height or "-"} for i in images if i.missing_alt],
            next((i.src for i in images if i.missing_alt), "")
        ))
        add(build_issue_group(
            "missing_img_dimensions", "warning", "SEO", "Image SEO", "Boyut eksik görseller", "Width/height eksikliği CLS riski oluşturur.", "Görsellere width ve height tanımla.", ["Sayfa", "Görsel", "Alt", "Width", "Height"],
            [{"Sayfa": i.page_url, "Görsel": i.src, "Alt": i.alt or "-", "Width": i.width or "-", "Height": i.height or "-"} for i in images if i.missing_dimensions],
        ))
        add(build_issue_group(
            "deep_pages", "notice", "SEO", "Architecture", "Derin sayfalar", "Çok derin sayfalar keşif ve otorite akışını zayıflatabilir.", "Önemli sayfaları üst mimariye yaklaştır ve iç linkleri güçlendir.", ["URL", "Depth", "Title"],
            [{"URL": p.final_url, "Depth": p.depth, "Title": p.title or "-"} for p in pages if p.depth >= 4],
        ))
        add(build_issue_group(
            "broken_internal_links", "error", "SEO", "Links", "Kırık iç linkler", "Kırık iç linkler tarama ve kullanıcı deneyimini bozar.", "Hedef URL'leri düzelt veya kaldır.", ["Kaynak", "Hedef", "Text", "Kod"],
            [{"Kaynak": l.source_url, "Hedef": l.target_url, "Text": l.text or "-", "Kod": l.status_code or "-"} for l in links if l.scope == "Internal" and l.broken == "Yes"],
        ))
        add(build_issue_group(
            "nofollow_internal", "notice", "SEO", "Links", "İç linklerde nofollow var", "İç nofollow kullanımı otorite akışını zayıflatabilir.", "Gerekli olmayan iç nofollow kullanımını kaldır.", ["Kaynak", "Hedef", "Text"],
            [{"Kaynak": l.source_url, "Hedef": l.target_url, "Text": l.text or "-"} for l in links if l.scope == "Internal" and l.nofollow],
        ))
        add(build_issue_group(
            "missing_breadcrumb", "notice", "SEO", "Architecture", "Breadcrumb eksik", "Breadcrumb hem iç linkleme hem SERP anlaşılabilirliğine katkı sağlar.", "Breadcrumb yapısı ve mümkünse BreadcrumbList schema ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.breadcrumb_found],
        ))
        add(build_issue_group(
            "missing_skip", "notice", "SEO", "Accessibility", "Skip link eksik", "Skip link erişilebilirlik ve klavye kullanımı için faydalıdır.", "İçeriğe atla bağlantısı ekle.", ["URL", "Title"],
            [{"URL": p.final_url, "Title": p.title or "-"} for p in pages if not p.skip_link_found],
        ))
        add(build_issue_group(
            "low_aria", "notice", "SEO", "Accessibility", "ARIA sinyalleri zayıf", "ARIA ve role nitelikleri erişilebilirlik puanına katkı sağlar.", "Etkileşimli bileşenlerde aria-label, aria-expanded vb. kullan.", ["URL", "ARIA", "Role"],
            [{"URL": p.final_url, "ARIA": p.aria_count, "Role": p.role_count} for p in pages if p.aria_count == 0 and p.role_count == 0],
        ))
        add(build_issue_group(
            "cookie_consent", "notice", "General", "Privacy / Trust", "Tracker var ancak consent sinyali yok", "Non-essential tracker veya analytics kodu consent akışı olmadan yükleniyor olabilir.", "Tracker kullanımını hukuk/proje bağlamında incele; gerekiyorsa izin öncesi engelle.", ["URL", "Title", "Tracker", "Domains"],
            [{"URL": p.final_url, "Title": p.title or "-", "Tracker": p.tracker_script_count, "Domains": p.tracker_domains or "-"} for p in pages if p.tracker_script_count > 0 and not p.cookie_consent_found],
        ))
        add(build_issue_group(
            "mixed_content", "error", "Pagespeed", "Security", "Mixed content", "HTTPS sayfada HTTP kaynaklar güvenlik ve render sorunları yaratır.", "Tüm kaynakları HTTPS üzerinden servis et.", ["URL", "Mixed Count", "HTTP Kaynaklar"],
            [{"URL": p.final_url, "Mixed Count": p.mixed_content_count, "HTTP Kaynaklar": p.mixed_content_urls or "-"} for p in pages if p.mixed_content_count > 0],
        ))
        if self.security_privacy_mode != "off":
            security_low_rows = [{"URL": p.final_url, "Score": p.security_header_score, "Missing": p.security_missing_headers or "-", "Summary": p.security_privacy_summary or "-"} for p in pages if "html" in (p.content_type or "") and p.security_header_score < 80]
            add(build_issue_group(
                "security_privacy_low_score", "warning", "General", "Security / Privacy", "Security/privacy skoru düşük sayfalar",
                "Güvenlik header eksikleri, zayıf CSP, çerez bayrakları veya consent/tracker riskleri kullanıcı güveni ve tarayıcı güvenlik modelini etkiler.",
                "Önce HSTS, CSP, X-Content-Type-Options, frame-ancestors/X-Frame-Options, Referrer-Policy ve çerez bayraklarını düzelt; tracker/consent akışını KVKK/GDPR uyumlu hale getir.",
                ["URL", "Score", "Missing", "Summary"], security_low_rows,
            ))
            # CSP'nin kendi kontrolü var (missing_csp); burada tekrar sayılmaz.
            missing_header_rows = []
            for p in pages:
                missing = [h for h in (p.security_missing_headers or "").split(", ") if h and h != "CSP"]
                if missing and "html" in (p.content_type or ""):
                    missing_header_rows.append({"URL": p.final_url, "Missing": ", ".join(missing), "Server": p.server_header or "-", "X-Powered-By": p.powered_by_header or "-"})
            add(build_issue_group(
                "security_headers_missing", "warning", "Pagespeed", "Security", "Güvenlik header eksikleri",
                "HSTS, X-Content-Type-Options, Referrer-Policy, Permissions-Policy ve frame korumaları modern tarayıcı güvenlik sınırlarını güçlendirir.",
                "Sunucu veya CDN seviyesinde eksik header'ları ekle; Joomla/PHP tarafında çakışan header üretimini sadeleştir.",
                ["URL", "Missing", "Server", "X-Powered-By"], missing_header_rows,
            ))
            weak_csp_rows = [{"URL": p.final_url, "CSP": "var", "unsafe-inline": p.csp_unsafe_inline, "unsafe-eval": p.csp_unsafe_eval, "frame-ancestors": not p.csp_missing_frame_ancestors} for p in pages if "html" in (p.content_type or "") and (p.csp_found or p.csp_meta_found) and (p.csp_unsafe_inline or p.csp_unsafe_eval or p.csp_missing_frame_ancestors)]
            add(build_issue_group(
                "security_csp_weak", "warning", "Pagespeed", "Security", "CSP zayıf",
                "Content-Security-Policy XSS, clickjacking ve veri sızıntısı risklerini azaltır; unsafe-inline/eval politikayı zayıflatır.",
                "Report-Only ile başlayıp script-src/style-src/img-src/connect-src/default-src ve frame-ancestors kurallarını kademeli sıkılaştır.",
                ["URL", "CSP", "unsafe-inline", "unsafe-eval", "frame-ancestors"], weak_csp_rows,
            ))
            cookie_rows = [{"URL": p.final_url, "Set-Cookie": p.set_cookie_count, "Secure eksik": p.cookies_secure_missing, "HttpOnly eksik": p.cookies_httponly_missing, "SameSite eksik": p.cookies_samesite_missing} for p in pages if (p.cookies_secure_missing + p.cookies_httponly_missing + p.cookies_samesite_missing) > 0]
            add(build_issue_group(
                "security_cookie_flags", "warning", "General", "Privacy / Cookies", "Çerez güvenlik bayrakları eksik",
                "Secure, HttpOnly ve SameSite bayrakları oturum hırsızlığı, cross-site request ve üçüncü taraf bağlam risklerini azaltır.",
                "HTTPS çerezlerinde Secure; oturum/auth çerezlerinde HttpOnly; tüm uygun çerezlerde SameSite=Lax/Strict/None+Secure kullan.",
                ["URL", "Set-Cookie", "Secure eksik", "HttpOnly eksik", "SameSite eksik"], cookie_rows,
            ))
            if self.security_privacy_mode == "full":
                consent_rows = [{"URL": p.final_url, "Trackers": p.tracker_script_count, "Tracker Domains": p.tracker_domains or "-", "Consent": p.cookie_consent_found, "Consent Mode v2": p.consent_mode_v2_detected} for p in pages if p.analytics_without_consent_risk]
                add(build_issue_group(
                    "privacy_analytics_without_consent", "warning", "General", "Privacy / Consent", "Analytics/tracker var ama consent sinyali zayıf",
                    "Analytics, reklam pikseli veya davranış izleme scriptleri consent akışı olmadan yüklenirse KVKK/GDPR ve kullanıcı güveni açısından risk oluşur.",
                    "Analytics/GTM/Clarity vb. scriptleri izin verilmeden yükleme; Google Consent Mode v2 için ad_storage, analytics_storage, ad_user_data ve ad_personalization varsayılanlarını tanımla.",
                    ["URL", "Trackers", "Tracker Domains", "Consent", "Consent Mode v2"], consent_rows,
                ))
            sri_rows = [{"URL": p.final_url, "External JS": p.external_script_count, "JS SRI eksik": p.external_scripts_without_sri, "External CSS": p.external_stylesheet_count, "CSS SRI eksik": p.external_stylesheets_without_sri} for p in pages if (p.external_scripts_without_sri + p.external_stylesheets_without_sri) > 0]
            add(build_issue_group(
                "security_external_sri_missing", "notice", "Pagespeed", "Security", "Harici kaynaklarda SRI eksik",
                "CDN veya üçüncü taraf script/style dosyaları integrity olmadan yüklenirse tedarik zinciri riski artar.",
                "Sabit sürümlü harici JS/CSS dosyalarında integrity ve crossorigin kullan; sık değişen kaynaklar için self-host veya kontrollü proxy değerlendir.",
                ["URL", "External JS", "JS SRI eksik", "External CSS", "CSS SRI eksik"], sri_rows,
            ))
            if self.security_privacy_mode == "full":
                policy_rows = [{"URL": p.final_url, "Privacy": p.privacy_link_found, "Cookie Policy": p.cookie_policy_link_found, "Contact/Form Risk": p.privacy_contact_risk} for p in pages if "html" in (p.content_type or "") and (not p.privacy_link_found or p.privacy_contact_risk)]
                add(build_issue_group(
                    "privacy_policy_signals_missing", "notice", "General", "Privacy / Trust", "Gizlilik/çerez politikası sinyalleri zayıf",
                    "Gizlilik, KVKK ve çerez politikası bağlantıları güven sinyali ve kullanıcı bilgilendirmesi açısından önemlidir.",
                    "Footer/header içinde Gizlilik Politikası, KVKK Aydınlatma Metni ve Çerez Politikası bağlantılarını görünür hale getir; formlu sayfalarda bilgilendirme bağlantısı sun.",
                    ["URL", "Privacy", "Cookie Policy", "Contact/Form Risk"], policy_rows,
                ))

        add(build_issue_group(
            "blocking_js", "warning", "Pagespeed", "Render-Blocking", "Bloklayıcı scriptler", "Defer/async olmayan scriptler ilk boyamayı geciktirebilir.", "Kritik olmayan scriptleri defer/async ile yükle.", ["URL", "Blocking JS", "Scripts"],
            [{"URL": p.final_url, "Blocking JS": p.blocking_script_count, "Scripts": p.script_file_count} for p in pages if p.blocking_script_count > 0],
        ))
        add(build_issue_group(
            "large_dom", "warning", "Pagespeed", "DOM", "Büyük DOM", "Büyük DOM ağaçları INP/TBT üzerinde baskı kurabilir.", "DOM düğüm sayısını ve derinliğini azalt.", ["URL", "DOM Nodes", "Depth", "Width"],
            [{"URL": p.final_url, "DOM Nodes": p.dom_nodes, "Depth": p.dom_depth, "Width": p.dom_width} for p in pages if p.dom_nodes > 1500],
        ))
        add(build_issue_group(
            "third_party", "warning", "Pagespeed", "Third-Party", "Üçüncü taraf kaynak yoğunluğu", "Fazla dış kaynak TBT ve INP'yi kötüleştirebilir.", "Analytics, chat, pixel ve embed yüklerini azalt.", ["URL", "Third Party Domains", "Domains"],
            [{"URL": p.final_url, "Third Party Domains": p.third_party_domains_count, "Domains": p.third_party_domains or "-"} for p in pages if p.third_party_domains_count > 5],
        ))
        add(build_issue_group(
            "cache_headers", "notice", "Pagespeed", "Caching", "Önbellek header'ları zayıf", "Cache-Control ve ilgili header'lar performans için önemlidir.", "Statik dosyalarda uzun cache, HTML'de uygun no-cache stratejisi uygula.", ["URL", "Cache-Control", "ETag", "Expires"],
            [{"URL": p.final_url, "Cache-Control": p.cache_control or "-", "ETag": p.etag or "-", "Expires": p.expires_header or "-"} for p in pages if not p.cache_control],
        ))
        add(build_issue_group(
            "compression_off", "warning", "Pagespeed", "Server", "Sıkıştırma kapalı", "Brotli/Gzip kapalıysa transfer boyutu artar.", "Metin tabanlı yanıtlar için Brotli veya Gzip aç.", ["URL", "Encoding"],
            [{"URL": p.final_url, "Encoding": p.content_encoding or "-"} for p in pages if "html" in p.content_type and not p.compression_enabled],
        ))
        # Metric-based global groups
        bad_metrics = [m for m in metrics if m.status in ("warning", "error")]
        add(build_issue_group(
            "bad_metrics", "warning", "Pagespeed", "Metrics", "Pagespeed metriklerinde risk var", "CWV ve ek metriklerde kötü değerler kullanıcı deneyimini etkiler.", "Metrik detaylarına göre kaynak, render ve server optimizasyonu yap.", ["Metrik", "Değer", "Durum", "Kaynak", "Detay"],
            [{"Metrik": m.name, "Değer": m.value, "Durum": m.status, "Kaynak": m.source, "Detay": m.detail or "-"} for m in bad_metrics],
        ))
        integration_rows = []
        if general.psi_enabled and not general.psi_success:
            integration_rows.append({"Entegrasyon": "PageSpeed Insights", "Durum": "error", "Detay": general.psi_error or "PSI sonucu alınamadı."})
        if general.crux_enabled and general.crux_status in {"error", "no_data"}:
            integration_rows.append({"Entegrasyon": "CrUX", "Durum": general.crux_status, "Detay": general.crux_error or "CrUX alan verisi bulunamadı."})
        if general.gsc_enabled and general.gsc_search_analytics_status == "error":
            integration_rows.append({"Entegrasyon": "GSC Search Analytics", "Durum": "error", "Detay": general.gsc_search_analytics_error or "Search Analytics alınamadı."})
        if general.gsc_enabled and general.gsc_url_inspection_status in {"error", "partial"}:
            integration_rows.append({"Entegrasyon": "GSC URL Inspection", "Durum": general.gsc_url_inspection_status, "Detay": general.gsc_url_inspection_error or "Bazı URL inspection çağrıları tamamlanamadı."})
        add(build_issue_group(
            "google_integration_errors", "warning", "General", "Integrations", "Google entegrasyon uyarıları", "Harici API yanıtları eksikse gerçek saha verisi ve Google index bilgisi tamamlanamaz.", "API key/token, Search Console mülk adresi, kota ve yetki kapsamını kontrol et.", ["Entegrasyon", "Durum", "Detay"], integration_rows
        ))
        gsc_index_rows = [{
            "URL": p.final_url or p.url,
            "Verdict": p.gsc_verdict or "-",
            "Coverage": p.gsc_coverage_state or "-",
            "Indexing": p.gsc_indexing_state or "-",
            "Fetch": p.gsc_page_fetch_state or "-",
            "Google Canonical": p.gsc_google_canonical or "-",
        } for p in pages if p.gsc_inspection_status == "ok" and (p.gsc_verdict and p.gsc_verdict not in {"PASS", "VERDICT_UNSPECIFIED"})]
        add(build_issue_group(
            "gsc_index_not_pass", "warning", "General", "Indexing", "GSC index verdict PASS değil", "Search Console URL Inspection sonucu Google'ın seçtiği indeks durumunu ve kapsam problemlerini gösterir.", "URL Inspection detayına göre robots, canonical, crawl/fetch, duplicate veya discovered/crawled currently not indexed nedenini düzelt.", ["URL", "Verdict", "Coverage", "Indexing", "Fetch", "Google Canonical"], gsc_index_rows
        ))
        gsc_zero_rows = [{
            "URL": p.final_url or p.url,
            "Title": p.title or "-",
            "Clicks": p.gsc_clicks,
            "Impressions": p.gsc_impressions,
            "Depth": p.depth,
        } for p in pages if general.gsc_search_analytics_status == "ok" and p.status_code and p.status_code < 400 and p.indexable != "noindex" and p.gsc_impressions == 0 and p.depth <= 3][:200]
        add(build_issue_group(
            "gsc_zero_impression_pages", "notice", "SEO", "Performance", "GSC gösterimi olmayan önemli sayfalar", "İndekslenebilir görünen sayfaların gösterim almaması niyet, içerik, iç link veya index sorunu olabileceğini gösterir.", "Sayfa niyetini, title/H1 uyumunu, iç linkleri ve GSC index durumunu birlikte kontrol et.", ["URL", "Title", "Clicks", "Impressions", "Depth"], gsc_zero_rows
        ))

        thin_rows = [{"URL": p.final_url, "Title": p.title or "-", "Sayfa Türü": p.page_type, "Güven": p.page_type_confidence, "Ana Kelime": p.word_count_main, "Tür Eşiği": p.content_word_floor, "Okunabilirlik": p.readability_score if p.readability_score is not None else "-"} for p in pages if p.low_content_signal]
        add(build_issue_group(
            "thin_content", "notice", "SEO", "Content", "Düşük içerik kapsamı sinyali", "Kelime sayısı sıralama kuralı değildir; yalnız sayfa türüne göre içerik kapsamının yetersiz olabileceğini gösteren tanı sinyalidir.", "Arama niyeti ve sayfa türüne göre içeriğin kullanıcı ihtiyacını tamamlayıp tamamlamadığını incele.", ["URL", "Title", "Sayfa Türü", "Güven", "Ana Kelime", "Tür Eşiği", "Okunabilirlik"], thin_rows,
            str(thin_rows[0].get("Ana Kelime")) if thin_rows else ""
        ))
        hard_readability_rows = [{"URL": p.final_url, "Title": p.title or "-", "Skor": p.readability_score, "Seviye": p.readability_label, "Kelime": p.word_count_main, "Cümle": p.sentence_count} for p in pages if p.readability_score is not None and p.readability_score < 50 and p.word_count_main >= 250]
        add(build_issue_group(
            "hard_readability", "notice", "SEO", "Content", "Okunabilirlik zor", "Uzun ve ağır cümleler kullanıcı deneyimini zayıflatabilir.", "Cümleleri kısalt, ara başlık ve madde kullan, aynı paragraftaki fikir sayısını azalt.", ["URL", "Title", "Skor", "Seviye", "Kelime", "Cümle"], hard_readability_rows
        ))
        soft404_rows = [{"URL": p.final_url, "Title": p.title or "-", "HTTP": p.status_code or "-", "Kelime": p.word_count_main, "Sebep": p.soft_404_reason or "-"} for p in pages if p.soft_404_likely]
        add(build_issue_group(
            "soft_404", "error", "SEO", "Indexing", "Soft 404 şüphesi", "200 dönen ama bulunamadı benzeri içerik taşıyan sayfalar indeks kalitesini düşürür.", "Gerçekten yoksa 404/410 döndür; sayfa yaşayacaksa içerik ve dahili linkleri güçlendir.", ["URL", "Title", "HTTP", "Kelime", "Sebep"], soft404_rows
        ))
        sitemap_urls = set(strip_fragment(u) for u in getattr(self, "sitemap_page_urls", set()) if u)
        crawled_pages = {strip_fragment(p.final_url or p.url): p for p in pages}
        orphan_rows = []
        for sitemap_url in sorted(sitemap_urls):
            page_obj = crawled_pages.get(sitemap_url)
            if page_obj and strip_fragment(page_obj.final_url) == strip_fragment(general.final_url):
                continue
            inbound = page_obj.inbound_internal_links if page_obj else 0
            if inbound == 0:
                orphan_rows.append({
                    "URL": sitemap_url,
                    "Crawled": "Evet" if page_obj else "Hayır",
                    "Title": page_obj.title if page_obj else "-",
                    "HTTP": page_obj.status_code if page_obj else "-",
                    "Sitemap": "Bulundu",
                })
        add(build_issue_group(
            "orphan_pages", "warning", "SEO", "Discovery", "Orphan / sitemap-only sayfalar", "Sitemap'te olan ama iç link almayan sayfalar keşif ve otorite akışında zayıf kalır.", "Bu URL'lere menü, kategori, breadcrumbs veya içerik içi linklerle yol aç.", ["URL", "Crawled", "Title", "HTTP", "Sitemap"], orphan_rows
        ))
        low_inlink_rows = [{"URL": p.final_url, "Title": p.title or "-", "Inlink": p.inbound_internal_links, "Unique Inlink": p.unique_inbound_internal_links, "Depth": p.depth, "Content Link": p.content_internal_links} for p in pages if strip_fragment(p.final_url) != strip_fragment(general.final_url) and p.inbound_internal_links <= 1 and p.depth >= 2]
        add(build_issue_group(
            "low_inlink_equity", "warning", "SEO", "Links", "İç link equity zayıf", "Az iç link alan sayfalar otorite akışında geri kalır.", "Önemli sayfalara kategori, ilgili içerik ve breadcrumb seviyesinde daha fazla iç link ver.", ["URL", "Title", "Inlink", "Unique Inlink", "Depth", "Content Link"], low_inlink_rows
        ))
        parameter_rows = []
        page_groups = defaultdict(list)
        for p in pages:
            page_groups[p.base_path_url].append(p)
        for base_url, group_pages in page_groups.items():
            variants = {strip_fragment(p.final_url or p.url) for p in group_pages}
            if len(variants) > 1 and any(urlparse(v).query for v in variants):
                parameter_rows.append({"Base URL": base_url, "Varyant Sayısı": len(variants), "URL'ler": " | ".join(sorted(variants)[:6]), "Canonical Örnek": group_pages[0].canonical or "-"})
        add(build_issue_group(
            "parameter_duplication", "warning", "SEO", "Canonical", "URL parametre duplikasyonu", "Parametreli URL varyantları aynı içeriği çoğaltabilir.", "Canonical, noindex, filtre yönetimi ve temiz URL stratejisi ile varyantları kontrol et.", ["Base URL", "Varyant Sayısı", "URL'ler", "Canonical Örnek"], parameter_rows
        ))
        redirect_rows = [{"URL": p.url, "Final": p.final_url, "Hop": p.redirect_chain_hops, "Chain": p.redirect_chain or "-"} for p in pages if p.redirect_chain_hops > 1]
        add(build_issue_group(
            "redirect_chains", "warning", "General", "Redirects", "Yönlendirme zinciri", "Birden fazla yönlendirme adımı crawl bütçesi ve hız üzerinde maliyet yaratır.", "Yönlendirmeleri tek adımda final hedefe indir.", ["URL", "Final", "Hop", "Chain"], redirect_rows
        ))
        generic_anchor_rows = []
        anchor_counter = Counter((l.text or "").strip().lower() for l in links if l.scope == "Internal" and l.text)
        for row in links:
            anchor = (row.text or "").strip().lower()
            if row.scope == "Internal" and (row.generic_anchor or (anchor and anchor_counter[anchor] >= 10 and len(anchor) <= 20)):
                generic_anchor_rows.append({"Kaynak": row.source_url, "Hedef": row.target_url, "Anchor": row.text or "-", "Pozisyon": row.position, "Tekrar": anchor_counter.get(anchor, 0)})
        add(build_issue_group(
            "anchor_distribution", "notice", "SEO", "Links", "Anchor text dağılımı zayıf", "Aşırı tekrar eden veya çok genel anchor'lar konu sinyalini zayıflatır.", "İçerik içi linklerde hedefi açıklayan daha özgün anchor metinleri kullan.", ["Kaynak", "Hedef", "Anchor", "Pozisyon", "Tekrar"], generic_anchor_rows[:250]
        ))
        link_position_rows = [{"URL": p.final_url, "Title": p.title or "-", "Content Link": p.content_internal_links, "Nav Link": p.nav_internal_links, "Footer Link": p.footer_internal_links, "Header Link": p.header_internal_links} for p in pages if p.content_internal_links == 0 and (p.nav_internal_links + p.footer_internal_links + p.header_internal_links) > 0]
        add(build_issue_group(
            "link_position_imbalance", "notice", "SEO", "Links", "İçerik içi link zayıf", "Yalnız menü/footer linklerine yaslanan sayfalar bağlamsal otorite akışını kaçırır.", "İlgili makaleler, gövde içi bağlantılar ve bloklar ile context linkleri artır.", ["URL", "Title", "Content Link", "Nav Link", "Footer Link", "Header Link"], link_position_rows
        ))
        stale_rows = [{"URL": p.final_url, "Title": p.title or "-", "Last-Modified": p.last_modified or "-", "Age Days": p.last_modified_age_days if p.last_modified_age_days is not None else "-", "Kelime": p.word_count_main} for p in pages if (not p.last_modified) or (p.last_modified_age_days is not None and p.last_modified_age_days > 180)]
        add(build_issue_group(
            "freshness_last_modified", "notice", "SEO", "Freshness", "İçerik güncelliği / Last-Modified", "Güncellik sinyalleri özellikle haber ve blog benzeri yapılarda önemlidir.", "Last-Modified header üret ve güncel içerikleri yeniden yayın akışına sok.", ["URL", "Title", "Last-Modified", "Age Days", "Kelime"], stale_rows
        ))
        filename_rows = [{"Sayfa": i.page_url, "Görsel": i.src, "Filename": i.filename or "-", "Sebep": i.filename_reason or "-"} for i in images if not i.seo_friendly_filename]
        add(build_issue_group(
            "image_filename_seo", "notice", "SEO", "Image SEO", "Görsel dosya adı SEO zayıf", "Üretici varsayılan veya anlamsız dosya adları görsel konu sinyalini zayıflatır.", "Açıklayıcı, kısa ve tireli dosya adları kullan.", ["Sayfa", "Görsel", "Filename", "Sebep"], filename_rows
        ))
        video_schema_rows = [{"URL": p.final_url, "Title": p.title or "-", "Video Embed": "Evet" if p.video_embed_found else "Hayır", "Schema Types": p.schema_types or "-"} for p in pages if p.video_embed_found and not p.video_schema_found]
        add(build_issue_group(
            "video_schema_missing", "notice", "SEO", "Structured Data", "Video embed var ama VideoObject yok", "Video içeren sayfalarda VideoObject schema zengin sonuç fırsatı yaratabilir.", "Video bulunan sayfalara uygun VideoObject JSON-LD ekle.", ["URL", "Title", "Video Embed", "Schema Types"], video_schema_rows
        ))

        title_short_rows = [{"URL": p.final_url, "Title": p.title or "-", "Karakter": p.title_length, "Piksel": p.title_pixel_width} for p in pages if p.title_too_short]
        add(build_issue_group(
            "title_too_short", "notice", "SEO", "On-Page", "Title çok kısa", "Aşırı kısa title sayfanın konusunu yeterince ayıramaz.", "Niyet ve ana konuya uygun, benzersiz bir title ile bağlamı güçlendir.", ["URL", "Title", "Karakter", "Piksel"], title_short_rows
        ))
        title_long_rows = [{"URL": p.final_url, "Title": p.title or "-", "Karakter": p.title_length, "Piksel": p.title_pixel_width, "SERP Önizleme": p.serp_title_preview or "-"} for p in pages if p.title_too_long]
        add(build_issue_group(
            "title_too_long", "notice", "SEO", "On-Page", "Title çok uzun", "Çok uzun title'lar SERP'te kesilebilir ve sinyali dağıtabilir.", "Ana terimi başa taşıyıp gereksiz tekrarları temizle.", ["URL", "Title", "Karakter", "Piksel", "SERP Önizleme"], title_long_rows
        ))
        meta_short_rows = [{"URL": p.final_url, "Meta": p.meta_description or "-", "Karakter": p.meta_description_length, "Piksel": p.meta_pixel_width} for p in pages if p.meta_too_short]
        add(build_issue_group(
            "meta_too_short", "notice", "SEO", "On-Page", "Meta description çok kısa", "Kısa açıklamalar tıklama niyetini yeterince taşıyamayabilir.", "Fayda, konu ve çağrı içeren daha açıklayıcı bir meta description yaz.", ["URL", "Meta", "Karakter", "Piksel"], meta_short_rows
        ))
        meta_long_rows = [{"URL": p.final_url, "Meta": p.meta_description or "-", "Karakter": p.meta_description_length, "Piksel": p.meta_pixel_width, "SERP Önizleme": p.serp_meta_preview or "-"} for p in pages if p.meta_too_long]
        add(build_issue_group(
            "meta_too_long", "notice", "SEO", "On-Page", "Meta description çok uzun", "Aşırı uzun meta description SERP'te kesilebilir.", "Ana mesajı başa al; açıklama 960 pikseli (yaklaşık 150-160 karakter) geçmesin.", ["URL", "Meta", "Karakter", "Piksel", "SERP Önizleme"], meta_long_rows
        ))
        h1_counter = Counter([p.first_h1 for p in pages if p.first_h1])
        dup_h1_rows = [{"URL": p.final_url, "H1": p.first_h1, "Grup Boyutu": h1_counter[p.first_h1], "Title": p.title or "-"} for p in pages if p.first_h1 and h1_counter[p.first_h1] > 1]
        add(build_issue_group(
            "duplicate_h1", "notice", "SEO", "On-Page", "Tekrarlanan H1", "Aynı H1 birden fazla sayfada kullanıldığında konu ayrımı zayıflar.", "Her sayfanın H1'ını o URL'nin niyetine göre özgünleştir.", ["URL", "H1", "Grup Boyutu", "Title"], dup_h1_rows
        ))
        title_h1_rows = [{"URL": p.final_url, "Title": p.title or "-", "H1": p.first_h1 or "-", "Benzerlik": round(p.h1_title_similarity, 2)} for p in pages if p.title and p.first_h1 and p.h1_title_similarity < 0.5]
        add(build_issue_group(
            "title_h1_mismatch", "notice", "SEO", "On-Page", "Title ve H1 sözcük örtüşmesi düşük", "Site adı çıkarıldıktan sonra title ile H1 kelimelerinin yarıdan azı ortak. Eş anlamlılar tanınmaz.", "Title ve H1'in aynı kullanıcı niyetini karşılayıp karşılamadığını manuel olarak incele.", ["URL", "Title", "H1", "Benzerlik"], title_h1_rows
        ))
        title_content_rows = [{"URL": p.final_url, "Title": p.title or "-", "Ana Kelime": p.word_count_main, "Benzerlik": round(p.title_content_similarity, 2)} for p in pages if p.title and p.word_count_main >= 100 and p.title_content_similarity < 0.5]
        add(build_issue_group(
            "title_content_mismatch", "notice", "SEO", "Content", "Title ve içerik sözcük örtüşmesi düşük", "Title kelimelerinin yarıdan azı ana içerikte geçiyor. Eş anlamlılar tanınmaz; yalnız editöryal inceleme sinyalidir.", "Title ve ana içeriğin aynı niyeti karşılayıp karşılamadığını manuel olarak incele.", ["URL", "Title", "Ana Kelime", "Benzerlik"], title_content_rows
        ))
        stuffing_rows = [{"URL": p.final_url, "Title": p.title or "-", "Tekrar Skoru": p.repetition_risk_score, "Tekrarlanan İfade": p.repeated_phrase or "-", "Neden": p.repetition_reasons or "-", "Yoğunluk Ölçümü %": p.keyword_density_pct, "Ana Kelime": p.word_count_main} for p in pages if p.keyword_stuffing_risk]
        add(build_issue_group(
            "keyword_stuffing_risk", "notice", "SEO", "Semantic", "Doğal olmayan tekrar riski", "Sabit bir keyword-density sınırı kullanılmaz; art arda tekrar, n-gram yoğunlaşması ve başlık/anchor/alt birikimi manuel inceleme sinyali üretir.", "Tekrar örüntülerini bağlam içinde incele; doğal olmayan birikim varsa metni sadeleştir.", ["URL", "Title", "Tekrar Skoru", "Tekrarlanan İfade", "Neden", "Yoğunluk Ölçümü %", "Ana Kelime"], stuffing_rows
        ))
        missing_lang_rows = [{"URL": p.final_url, "Title": p.title or "-", "Lang": p.lang_attr or "-", "Content-Language": p.content_language or "-"} for p in pages if not p.lang_attr]
        add(build_issue_group(
            "missing_lang_attr", "warning", "SEO", "International", "HTML lang eksik", "Dil sinyali eksik olduğunda tarayıcılar ve arama motorları içeriğin dilini daha zor yorumlayabilir.", "HTML etiketine doğru dil kodunu ekle.", ["URL", "Title", "Lang", "Content-Language"], missing_lang_rows
        ))
        invalid_hreflang_rows = [{"URL": p.final_url, "Title": p.title or "-", "Invalid Count": p.invalid_hreflang_count, "Hreflang URL'ler": p.hreflang_urls or "-"} for p in pages if p.invalid_hreflang_count > 0]
        add(build_issue_group(
            "invalid_hreflang", "warning", "SEO", "International", "Geçersiz hreflang kodu", "Geçersiz hreflang değerleri dil hedeflemeyi bozabilir.", "ISO uyumlu hreflang kodları kullan ve x-default'u gerekirse ayrı tanımla.", ["URL", "Title", "Invalid Count", "Hreflang URL'ler"], invalid_hreflang_rows
        ))
        hreflang_self_rows = [{"URL": p.final_url, "Title": p.title or "-", "Hreflang URL'ler": p.hreflang_urls or "-"} for p in pages if p.hreflang_count > 0 and p.hreflang_self_missing]
        add(build_issue_group(
            "hreflang_self_missing", "warning", "SEO", "International", "Hreflang self-reference eksik", "Kendi dil varyantını işaret etmeyen setler hreflang doğruluğunu zayıflatabilir.", "Her dil sayfasında kendi kendine referans veren hreflang ekle.", ["URL", "Title", "Hreflang URL'ler"], hreflang_self_rows
        ))
        hreflang_recip_rows = [{"URL": p.final_url, "Title": p.title or "-", "Reciprocal Issue": p.hreflang_reciprocal_issues, "Hreflang URL'ler": p.hreflang_urls or "-"} for p in pages if p.hreflang_reciprocal_issues > 0]
        add(build_issue_group(
            "hreflang_reciprocal", "warning", "SEO", "International", "Hreflang return tag sorunu", "Karşılıklı işaretlenmeyen hreflang ilişkileri Google tarafından yok sayılabilir.", "Dil varyantlarının birbirini karşılıklı işaretlediğini doğrula.", ["URL", "Title", "Reciprocal Issue", "Hreflang URL'ler"], hreflang_recip_rows
        ))
        xdefault_rows = [{"URL": p.final_url, "Title": p.title or "-", "Hreflang Count": p.hreflang_count} for p in pages if p.hreflang_count >= 2 and not p.x_default_found]
        add(build_issue_group(
            "hreflang_xdefault_missing", "notice", "SEO", "International", "x-default eksik", "Çoklu dil setlerinde x-default eklemek varsayılan hedefi netleştirebilir.", "Varsayılan/otomatik yönlenmeyen sürüm için x-default tanımla.", ["URL", "Title", "Hreflang Count"], xdefault_rows
        ))
        multi_canonical_rows = [{"URL": p.final_url, "Title": p.title or "-", "Canonical Count": p.canonical_count} for p in pages if p.multiple_canonical]
        add(build_issue_group(
            "multiple_canonical", "warning", "General", "Canonical", "Birden fazla canonical", "Birden fazla canonical etiketi tarayıcı yorumunu belirsizleştirebilir.", "Tek ve net canonical bırak.", ["URL", "Title", "Canonical Count"], multi_canonical_rows
        ))
        cross_canonical_rows = [{"URL": p.final_url, "Title": p.title or "-", "Canonical": p.canonical_target_url or "-"} for p in pages if p.non_self_canonical]
        add(build_issue_group(
            "cross_canonical", "notice", "General", "Canonical", "Cross-canonical sayfalar", "Farklı URL'ye kanonikleşen sayfalar kasıtlı değilse indeks sinyalini dağıtabilir.", "Bu canonical hedeflerinin bilinçli olduğundan emin ol.", ["URL", "Title", "Canonical"], cross_canonical_rows
        ))
        canonical_bad_rows = [{"URL": p.final_url, "Title": p.title or "-", "Canonical": p.canonical_target_url or "-", "HTTP": p.canonical_target_status if p.canonical_target_status is not None else "-"} for p in pages if p.canonical_target_url and p.canonical_target_status is not None and p.canonical_target_status >= 400]
        add(build_issue_group(
            "canonical_target_non_200", "error", "General", "Canonical", "Canonical hedefi 4xx/5xx", "Kırık canonical hedefi indeksleme ve duplicate yönetimini bozar.", "Canonical hedefini 200 dönen, indexlenebilir bir URL'ye yönelt.", ["URL", "Title", "Canonical", "HTTP"], canonical_bad_rows
        ))
        canonical_noindex_rows = [{"URL": p.final_url, "Title": p.title or "-", "Canonical": p.canonical_target_url or "-"} for p in pages if p.canonical_target_noindex]
        add(build_issue_group(
            "canonical_target_noindex", "warning", "General", "Canonical", "Canonical hedefi noindex", "Noindex hedefe canonical vermek sinyallerin boşa gitmesine yol açabilir.", "Canonical hedefini indexlenebilir bir URL yap veya noindex kararını yeniden değerlendir.", ["URL", "Title", "Canonical"], canonical_noindex_rows
        ))
        canonical_cycle_rows = [{"URL": p.final_url, "Title": p.title or "-", "Canonical": p.canonical_target_url or "-"} for p in pages if p.canonical_cycle]
        add(build_issue_group(
            "canonical_cycle", "error", "General", "Canonical", "Canonical döngüsü", "Birbirine dönen canonical ilişkileri arama motoru yorumunu bozar.", "Canonical zincirini tek bir nihai URL'de sonlandır.", ["URL", "Title", "Canonical"], canonical_cycle_rows
        ))
        sitemap_noindex_rows = [{"URL": p.final_url, "Title": p.title or "-", "Robots": p.robots_meta or "-"} for p in pages if strip_fragment(p.final_url) in sitemap_urls and p.indexable == 'noindex']
        add(build_issue_group(
            "sitemap_noindex", "warning", "General", "Sitemap", "Sitemap'te noindex URL", "Sitemap içinde noindex URL bulundurmak sitemap kalitesini zayıflatır.", "İndekslenmeyecek URL'leri sitemap'ten çıkar.", ["URL", "Title", "Robots"], sitemap_noindex_rows
        ))
        sitemap_redirect_rows = [{"URL": p.url, "Final": p.final_url, "Hop": p.redirect_chain_hops} for p in pages if strip_fragment(p.url) in sitemap_urls and p.redirect_chain_hops > 0]
        add(build_issue_group(
            "sitemap_redirects", "notice", "General", "Sitemap", "Sitemap'te yönlenen URL", "Sitemap doğrudan nihai URL'leri içermelidir.", "Sitemap'i final 200 URL'lerle güncelle.", ["URL", "Final", "Hop"], sitemap_redirect_rows
        ))
        sitemap_broken_rows = [{"URL": p.final_url, "Title": p.title or "-", "HTTP": p.status_code if p.status_code is not None else '-'} for p in pages if strip_fragment(p.final_url) in sitemap_urls and (p.status_code or 0) >= 400]
        add(build_issue_group(
            "sitemap_broken_urls", "error", "General", "Sitemap", "Sitemap'te kırık URL", "Kırık sitemap girdileri crawl bütçesini ve kaliteyi bozar.", "Sitemap'teki 4xx/5xx URL'leri kaldır veya düzelt.", ["URL", "Title", "HTTP"], sitemap_broken_rows
        ))
        client_error_rows = [{"URL": p.final_url or p.url, "Title": p.title or '-', "HTTP": p.status_code if p.status_code is not None else '-', "Notes": p.notes or '-'} for p in pages if p.status_code is not None and 400 <= p.status_code < 500]
        add(build_issue_group(
            "client_error_pages", "error", "General", "Status Codes", "4xx sayfalar", "4xx sayfalar kullanıcı deneyimi ve crawl kalitesi için doğrudan sorundur.", "Kırık URL'leri düzelt, yönlendir veya doğru durum kodunu planla.", ["URL", "Title", "HTTP", "Notes"], client_error_rows
        ))
        server_error_rows = [{"URL": p.final_url or p.url, "Title": p.title or '-', "HTTP": p.status_code if p.status_code is not None else '-', "Notes": p.notes or '-'} for p in pages if p.status_code is not None and p.status_code >= 500]
        add(build_issue_group(
            "server_error_pages", "error", "General", "Status Codes", "5xx sayfalar", "5xx hataları tarama ve kullanıcı erişimini doğrudan bozar.", "Sunucu, uygulama ve reverse proxy loglarını kontrol edip kararlı 200 yanıtı geri getir.", ["URL", "Title", "HTTP", "Notes"], server_error_rows
        ))
        long_url_rows = [{"URL": p.final_url, "Uzunluk": p.url_length, "Path Depth": p.path_depth, "Title": p.title or '-'} for p in pages if p.url_length > 115]
        add(build_issue_group(
            "long_urls", "notice", "SEO", "URL", "Çok uzun URL", "Aşırı uzun URL'ler paylaşım, okunabilirlik ve bazı tarama senaryolarında zorluk yaratabilir.", "URL yapısını kısalt, gereksiz klasör ve parametreleri temizle.", ["URL", "Uzunluk", "Path Depth", "Title"], long_url_rows
        ))
        deep_path_rows = [{"URL": p.final_url, "Path Depth": p.path_depth, "Title": p.title or '-'} for p in pages if p.path_depth >= 4]
        add(build_issue_group(
            "deep_path_urls", "notice", "SEO", "URL", "Path derinliği yüksek URL", "Aşırı derin klasör yapıları bilgi mimarisini karmaşıklaştırabilir.", "URL klasör ağacını sadeleştir ve önemli içerikleri üst seviyelere yaklaştır.", ["URL", "Path Depth", "Title"], deep_path_rows
        ))
        uppercase_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if p.uppercase_url]
        add(build_issue_group(
            "uppercase_urls", "notice", "SEO", "URL", "Büyük harf içeren URL", "Büyük/küçük harf varyasyonları duplicate riskini artırabilir.", "URL'leri küçük harfe standardize et ve gerekirse yönlendirme ekle.", ["URL", "Title"], uppercase_rows
        ))
        url_encoding_rows = [{"URL": p.final_url, "Title": p.title or '-', "Sebep": p.url_encoding_reason or '-'} for p in pages if p.url_encoding_issue]
        add(build_issue_group(
            "non_ascii_urls", "warning", "SEO", "URL", "URL encoding / normalizasyon sorunu", "Türkçe UTF-8 karakterler geçerlidir; sorun bozuk percent-encoding, kontrol karakteri veya normalizasyon çakışmasıdır.", "Bozuk encoding'i düzelt ve aynı URL'nin farklı Unicode/percent biçimlerinde çoğalmasını engelle.", ["URL", "Title", "Sebep"], url_encoding_rows
        ))
        tracking_rows = [{"URL": p.final_url, "Parametreler": p.parameter_keys or '-', "Title": p.title or '-'} for p in pages if p.has_tracking_params]
        add(build_issue_group(
            "tracking_params", "notice", "SEO", "URL", "Tracking parametreli URL", "UTM ve benzeri parametreler duplicate varyasyonlarını artırabilir.", "Canonical ve temiz URL politikasıyla parametre varyasyonlarını kontrol et.", ["URL", "Parametreler", "Title"], tracking_rows
        ))
        schema_required_rows = [{"URL": p.final_url, "Title": p.title or '-', "Eksik Alanlar": p.schema_required_missing_fields or '-', "Eksik Sayı": p.schema_required_missing_count} for p in pages if p.schema_required_missing_count > 0]
        add(build_issue_group(
            "schema_required_missing", "warning", "SEO", "Structured Data", "Schema required field eksik", "Zorunlu alanları eksik schema'lar rich result uygunluğunu kaybedebilir.", "Schema tipine göre eksik zorunlu alanları tamamla.", ["URL", "Title", "Eksik Alanlar", "Eksik Sayı"], schema_required_rows
        ))
        faq_invalid_rows = [{"URL": p.final_url, "Title": p.title or '-', "Schema Types": p.schema_types or '-'} for p in pages if p.faq_schema_invalid]
        add(build_issue_group(
            "faq_schema_invalid", "warning", "SEO", "Structured Data", "FAQ schema geçersiz", "Eksik acceptedAnswer veya mainEntity yapısı FAQ rich result fırsatını bozar.", "FAQPage yapısını soru-cevap çiftleriyle tamamla.", ["URL", "Title", "Schema Types"], faq_invalid_rows
        ))
        howto_invalid_rows = [{"URL": p.final_url, "Title": p.title or '-', "Schema Types": p.schema_types or '-'} for p in pages if p.howto_schema_invalid]
        add(build_issue_group(
            "howto_schema_invalid", "notice", "SEO", "Structured Data", "HowTo schema yapısı inceleme gerektiriyor", "HowTo yalnız gerçek adımlı içerikte anlamlıdır; bu kontrol Google rich-result görünürlüğü vaat etmez.", "İşaretlemeyi görünür adımlarla eşleştir veya gereksizse kaldır.", ["URL", "Title", "Schema Types"], howto_invalid_rows
        ))
        breadcrumb_schema_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if p.breadcrumb_found and not p.breadcrumb_schema_found]
        add(build_issue_group(
            "breadcrumb_schema_missing", "notice", "SEO", "Structured Data", "Breadcrumb var ama schema yok", "Görsel breadcrumb olsa bile schema eklemek rich result fırsatını destekler.", "BreadcrumbList JSON-LD veya microdata ekle.", ["URL", "Title"], breadcrumb_schema_rows
        ))
        theme_color_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not p.theme_color_found]
        add(build_issue_group(
            "missing_theme_color", "notice", "SEO", "Head", "Theme-color etiketi eksik", "Mobil tarayıcı arayüz uyumu ve PWA bütünlüğü için yardımcı bir sinyaldir.", "Uygun bir theme-color meta etiketi ekle.", ["URL", "Title"], theme_color_rows
        ))
        header_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if p.is_https and not p.hsts_found]
        add(build_issue_group(
            "missing_hsts", "warning", "Pagespeed", "Security", "HSTS eksik", "HTTPS kullanımında HSTS ek güvenlik ve yönlendirme kararlılığı sağlar.", "Strict-Transport-Security header'ını dikkatli max-age ile etkinleştir.", ["URL", "Title"], header_rows
        ))
        csp_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not (p.csp_found or p.csp_meta_found)]
        add(build_issue_group(
            "missing_csp", "notice", "Pagespeed", "Security", "CSP eksik", "Content-Security-Policy XSS yüzeyini azaltmada önemli bir katmandır.", "Kaynak politikanıza uygun bir CSP tanımlayın.", ["URL", "Title"], csp_rows
        ))
        xfo_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not p.x_frame_options_found]
        add(build_issue_group(
            "missing_x_frame_options", "notice", "Pagespeed", "Security", "X-Frame-Options eksik", "Clickjacking riskini azaltmak için framing politikasını belirtmek yararlıdır.", "X-Frame-Options veya CSP frame-ancestors kullan.", ["URL", "Title"], xfo_rows
        ))
        xcto_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not p.x_content_type_options_found]
        add(build_issue_group(
            "missing_x_content_type_options", "notice", "Pagespeed", "Security", "X-Content-Type-Options eksik", "MIME sniffing davranışını sınırlandırmak için yararlıdır.", "nosniff değeriyle X-Content-Type-Options header'ı ekle.", ["URL", "Title"], xcto_rows
        ))
        refpol_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not p.referrer_policy_found]
        add(build_issue_group(
            "missing_referrer_policy", "notice", "Pagespeed", "Security", "Referrer-Policy eksik", "Referrer verisinin paylaşım biçimini kontrol etmek gizlilik ve güvenlik için yararlıdır.", "Uygun bir Referrer-Policy header'ı tanımla.", ["URL", "Title"], refpol_rows
        ))
        perm_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not p.permissions_policy_found]
        add(build_issue_group(
            "missing_permissions_policy", "notice", "Pagespeed", "Security", "Permissions-Policy eksik", "Tarayıcı API izinlerini kısıtlamak saldırı yüzeyini azaltabilir.", "Kullanılmayan izinleri kapatan bir Permissions-Policy header'ı ekle.", ["URL", "Title"], perm_rows
        ))
        insecure_form_rows = [{"URL": p.final_url, "Title": p.title or '-', "Insecure Forms": p.insecure_form_actions} for p in pages if p.insecure_form_actions > 0]
        add(build_issue_group(
            "insecure_form_actions", "error", "Pagespeed", "Security", "Güvensiz form action", "HTTPS sayfadan HTTP hedefe form göndermek veri güvenliğini bozar.", "Form action URL'lerini HTTPS'e taşı.", ["URL", "Title", "Insecure Forms"], insecure_form_rows
        ))
        contrast_rows = [{"URL": p.final_url, "Title": p.title or '-', "Low Contrast Flag": p.low_contrast_flags} for p in pages if p.low_contrast_flags > 0]
        add(build_issue_group(
            "low_contrast", "warning", "SEO", "Accessibility", "Düşük renk kontrastı şüphesi", "Düşük kontrast erişilebilirlik ve okunabilirliği zayıflatır.", "Metin ve arka plan kontrastını WCAG seviyelerine göre artır.", ["URL", "Title", "Low Contrast Flag"], contrast_rows
        ))
        # Stage 55: rendered contrast findings — actionable rows with
        # selector, color pair, ratio and font-size so the user can fix
        # specific elements. Static low_contrast_flags above only counts;
        # this group has the sample list from the Playwright snippet.
        rendered_contrast_rows = []
        for p in pages:
            if not p.rendered_contrast_findings_json:
                continue
            try:
                import json as _json
                findings = _json.loads(p.rendered_contrast_findings_json)
            except Exception:
                continue
            if not isinstance(findings, list):
                continue
            for f in findings:
                if not isinstance(f, dict):
                    continue
                rendered_contrast_rows.append({
                    "URL": p.final_url,
                    "Selector": (f.get("selector") or "-")[:120],
                    "Text": (f.get("text") or "-")[:80],
                    "Color": f.get("color") or "-",
                    "Background": f.get("background") or "-",
                    "Ratio": f.get("ratio") or 0,
                    "Font Size": f.get("font_size_px") or 0,
                    "Large Text": "yes" if f.get("is_large_text") else "no",
                })
        add(build_issue_group(
            "rendered_low_contrast_findings", "warning", "SEO", "Accessibility",
            "Rendered WCAG AA kontrast hataları (örnekler)",
            "Playwright getComputedStyle ile her sayfada metin/arka plan kontrast oranı hesaplandı; WCAG AA eşiğinin (büyük metin 3.0, normal 4.5) altında kalan ilk örnekler.",
            "Listelenen selector + renk kombinasyonlarını design system'da düzelt; özellikle açık gri (#999, #aaa) üzerine beyaz veya pastel renk kombinasyonları sık görülür.",
            ["URL", "Selector", "Text", "Color", "Background", "Ratio", "Font Size", "Large Text"],
            rendered_contrast_rows,
        ))
        form_label_rows = [{"URL": p.final_url, "Title": p.title or '-', "Input": p.form_inputs, "Label Issue": p.form_label_issues} for p in pages if p.form_label_issues > 0]
        add(build_issue_group(
            "form_label_issues", "warning", "SEO", "Accessibility", "Form label eksikleri", "Etiketlenmemiş alanlar ekran okuyucu ve form kullanılabilirliğini bozar.", "Her input/select/textarea için görünür label veya uygun aria-label ekle.", ["URL", "Title", "Input", "Label Issue"], form_label_rows
        ))
        table_rows = [{"URL": p.final_url, "Title": p.title or '-', "Table": p.table_count, "Missing Header": p.tables_missing_headers} for p in pages if p.tables_missing_headers > 0]
        add(build_issue_group(
            "table_header_missing", "notice", "SEO", "Accessibility", "Table header semantics eksik", "Başlıksız tablolar veri yapısını ekran okuyucular için belirsizleştirir.", "Tablolarda th ve uygun scope kullan.", ["URL", "Title", "Table", "Missing Header"], table_rows
        ))
        a11y_low_score_rows = [{"URL": p.final_url, "Title": p.title or '-', "Score": p.accessibility_score, "Errors": p.accessibility_error_count, "Warnings": p.accessibility_warning_count, "Source": p.accessibility_source, "Summary": p.a11y_issue_summary or '-'} for p in pages if p.accessibility_mode != "off" and p.accessibility_score < 80]
        add(build_issue_group(
            "a11y_low_score", "warning", "SEO", "Accessibility", "Erişilebilirlik skoru düşük",
            "Sayfa düzeyinde erişilebilirlik sorunları hem kullanıcı deneyimini hem de içerik anlaşılabilirliğini zayıflatır.",
            "Önce error seviyesindeki isim/landmark/lang/aria hatalarını, sonra kontrast ve dokunma hedeflerini düzelt.",
            ["URL", "Title", "Score", "Errors", "Warnings", "Source", "Summary"], a11y_low_score_rows
        ))
        a11y_name_rows = [{"URL": p.final_url, "Title": p.title or '-', "Empty Links": p.a11y_empty_links, "Buttons": p.a11y_buttons_missing_name, "Inputs": p.a11y_inputs_missing_name, "Source": p.accessibility_source} for p in pages if p.a11y_empty_links > 0 or p.a11y_buttons_missing_name > 0 or p.a11y_inputs_missing_name > 0]
        add(build_issue_group(
            "a11y_accessible_name_missing", "error", "SEO", "Accessibility", "Erişilebilir ad eksikleri",
            "Boş link, isimsiz buton veya adı olmayan form alanları ekran okuyucuda işlevi belirsiz hale getirir.",
            "Link/buton metni ekle; ikon-only butonlarda aria-label kullan; form alanlarını label/aria-labelledby ile ilişkilendir.",
            ["URL", "Title", "Empty Links", "Buttons", "Inputs", "Source"], a11y_name_rows
        ))
        a11y_lang_rows = [{"URL": p.final_url, "Title": p.title or '-', "Missing Lang": p.a11y_missing_lang, "Duplicate IDs": p.a11y_duplicate_ids, "ARIA Ref Issues": p.a11y_aria_reference_issues} for p in pages if p.a11y_missing_lang or p.a11y_duplicate_ids > 0 or p.a11y_aria_reference_issues > 0]
        add(build_issue_group(
            "a11y_document_semantics", "warning", "SEO", "Accessibility", "Belge dili / ID / ARIA referans sorunları",
            "Dil eksikliği, tekrarlı id ve kırık ARIA referansları yardımcı teknolojilerin sayfayı doğru yorumlamasını zorlaştırır.",
            "html lang değerini tanımla; id değerlerini benzersiz yap; aria-labelledby/describedby referanslarının gerçekten var olduğundan emin ol.",
            ["URL", "Title", "Missing Lang", "Duplicate IDs", "ARIA Ref Issues"], a11y_lang_rows
        ))
        a11y_landmark_rows = [{"URL": p.final_url, "Title": p.title or '-', "Missing Main": p.a11y_missing_main, "Multiple Main": p.a11y_multiple_main, "Heading Skips": p.a11y_heading_skip_count, "Skip Link": p.skip_link_found} for p in pages if p.a11y_missing_main or p.a11y_multiple_main or p.a11y_heading_skip_count > 0 or not p.skip_link_found]
        add(build_issue_group(
            "a11y_landmark_heading", "notice", "SEO", "Accessibility", "Landmark / başlık akışı iyileştirilmeli",
            "Main landmark, skip link ve düzgün başlık sırası klavye kullanıcıları ile ekran okuyucu gezinmesini kolaylaştırır.",
            "Sayfada tek main kullan; H seviyelerini atlamadan ilerlet; ana içeriğe geçiş bağlantısı ekle.",
            ["URL", "Title", "Missing Main", "Multiple Main", "Heading Skips", "Skip Link"], a11y_landmark_rows
        ))
        a11y_frame_table_rows = [{"URL": p.final_url, "Title": p.title or '-', "Iframes w/o title": p.a11y_iframes_missing_title, "Tables w/o header": p.tables_missing_headers, "Tables w/o caption": p.a11y_tables_missing_caption} for p in pages if p.a11y_iframes_missing_title > 0 or p.tables_missing_headers > 0 or p.a11y_tables_missing_caption > 0]
        add(build_issue_group(
            "a11y_frame_table_semantics", "notice", "SEO", "Accessibility", "Iframe / tablo semantik eksikleri",
            "Iframe title ve tablo header/caption bilgileri yardımcı teknolojilere bağlam sağlar.",
            "Iframe title ekle; veri tablolarında th/scope ve gerektiğinde caption kullan.",
            ["URL", "Title", "Iframes w/o title", "Tables w/o header", "Tables w/o caption"], a11y_frame_table_rows
        ))
        a11y_render_rows = [{"URL": p.final_url, "Title": p.title or '-', "Tap Target": p.a11y_tap_target_issues, "Low Contrast": p.low_contrast_flags, "Focusable Hidden": p.a11y_focusable_hidden, "Source": p.accessibility_source} for p in pages if p.a11y_tap_target_issues > 0 or p.low_contrast_flags > 0 or p.a11y_focusable_hidden > 0]
        add(build_issue_group(
            "a11y_rendered_ui_issues", "warning", "SEO", "Accessibility", "Render sonrası UI erişilebilirlik sorunları",
            "Gerçek tarayıcıda küçük dokunma hedefi, düşük kontrast veya gizli focusable öğeler erişilebilirliği zayıflatır.",
            "Rendered a11y modunda işaretlenen öğeleri CSS/HTML tarafında düzelt; kontrastı artır, dokunma hedeflerini büyüt, aria-hidden içindeki focusable öğeleri kaldır.",
            ["URL", "Title", "Tap Target", "Low Contrast", "Focusable Hidden", "Source"], a11y_render_rows
        ))
        main_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if not p.main_found]
        add(build_issue_group(
            "missing_main_landmark", "notice", "SEO", "Accessibility", "Main landmark eksik", "Ana içerik landmark'ı erişilebilirlik ve DOM semantiği için yararlıdır.", "Sayfada tek bir main etiketi kullan.", ["URL", "Title"], main_rows
        ))
        semantic_rows = [{"URL": p.final_url, "Title": p.title or '-', "Semantic Score": p.semantic_html_score} for p in pages if p.semantic_html_score <= 2]
        add(build_issue_group(
            "low_semantic_html", "notice", "SEO", "Architecture", "Semantik HTML sinyali zayıf", "Header/nav/main/article/footer gibi landmark'ların azlığı yapısal sinyalleri azaltabilir.", "Temel semantic landmark'ları şablona ekle.", ["URL", "Title", "Semantic Score"], semantic_rows
        ))
        placeholder_rows = [{"URL": p.final_url, "Title": p.title or '-', "Snippet": p.text_snippet or '-'} for p in pages if p.placeholder_content_found or p.lorem_ipsum_found]
        add(build_issue_group(
            "placeholder_content", "warning", "SEO", "Content", "Placeholder / lorem ipsum içerik", "Tamamlanmamış içerikler kalite algısını ve indeks kalitesini düşürür.", "Taslak metinleri gerçek içerikle değiştir veya sayfayı noindex tut.", ["URL", "Title", "Snippet"], placeholder_rows
        ))
        image_only_rows = [{"URL": p.final_url, "Title": p.title or '-', "Kelime": p.word_count_main, "Görsel": p.image_count} for p in pages if p.image_only_page]
        add(build_issue_group(
            "image_only_pages", "warning", "SEO", "Content", "Metinsiz / görsel ağırlıklı sayfa", "Neredeyse yalnız görselle oluşan sayfalar sorgu kapsamını ve erişilebilirliği zayıflatabilir.", "Ana görsellere eşlik eden açıklayıcı metin ve başlıklar ekle.", ["URL", "Title", "Kelime", "Görsel"], image_only_rows
        ))
        js_empty_rows = [{"URL": p.final_url, "Title": p.title or '-', "Kelime": p.word_count_main, "Script": p.script_file_count} for p in pages if p.js_heavy_empty_body]
        add(build_issue_group(
            "js_heavy_empty_body", "warning", "SEO", "Content", "JS ağır / boş gövde riski", "Çok düşük metin ve yoğun script kombinasyonu render bağımlılığına işaret edebilir.", "Kritik içeriği sunucu tarafında veya ilk HTML içinde görünür hale getir.", ["URL", "Title", "Kelime", "Script"], js_empty_rows
        ))
        empty_alt_rows = [{"Sayfa": i.page_url, "Görsel": i.src, "Filename": i.filename or '-', "Sınıf": i.alt_classification, "Sebep": i.alt_reason or '-'} for i in images if i.empty_alt and i.alt_review_needed]
        add(build_issue_group(
            "empty_alt_images", "notice", "SEO", "Accessibility", "Boş alt için manuel inceleme", "Dekoratif görsellerde alt="" doğrudur; işlevsel veya bilgi taşıyan görsellerde erişilebilir ad gerekebilir.", "Görselin işlevini incele; dekoratifse boş alt bırak, diğer durumlarda açıklayıcı metin ekle.", ["Sayfa", "Görsel", "Filename", "Sınıf", "Sebep"], empty_alt_rows
        ))
        srcset_rows = [{"Sayfa": i.page_url, "Görsel": i.src, "Format": i.format, "Sebep": i.srcset_reason or '-'} for i in images if not i.has_srcset and i.srcset_applicable]
        add(build_issue_group(
            "missing_image_srcset", "notice", "SEO", "Image SEO", "Responsive image srcset eksik", "Srcset/sizes eksikliği mobilde gereğinden büyük görsel yüküne neden olabilir.", "Uygun görsellerde srcset ve sizes kullan.", ["Sayfa", "Görsel", "Format", "Sebep"], srcset_rows[:250]
        ))
        legacy_format_rows = [{"URL": p.final_url, "Title": p.title or '-', "Image": p.image_count, "Modern": p.modern_images} for p in pages if p.image_count >= 3 and p.modern_images == 0]
        add(build_issue_group(
            "legacy_image_formats", "notice", "SEO", "Image SEO", "Modern görsel formatı kullanılmıyor", "WebP/AVIF eksikliği özellikle görsel ağırlıklı sayfalarda performans kaybı yaratabilir.", "Uygun görselleri WebP veya AVIF formatlarına dönüştür.", ["URL", "Title", "Image", "Modern"], legacy_format_rows
        ))
        broken_image_rows = [{"Sayfa": i.page_url, "Görsel": i.src, "HTTP": i.status_code if i.status_code is not None else '-', "Filename": i.filename or '-'} for i in images if i.broken == 'Yes']
        add(build_issue_group(
            "broken_images", "warning", "SEO", "Image SEO", "Broken images", "Kırık görseller kullanıcı deneyimi ve medya indeksleme kalitesini bozar.", "Kırık kaynakları düzelt veya kaldır.", ["Sayfa", "Görsel", "HTTP", "Filename"], broken_image_rows
        ))
        eager_rows = [{"URL": p.final_url, "Title": p.title or '-', "Eager": p.eager_images, "Total Images": p.image_count} for p in pages if p.eager_images >= 4 and p.image_count >= 5]
        add(build_issue_group(
            "excessive_eager_images", "notice", "Pagespeed", "Images", "Çok fazla eager görsel", "Fazla eager yüklenen görseller ağ ve render baskısını artırabilir.", "Above-the-fold dışındaki görselleri lazy yüklemeyi değerlendir.", ["URL", "Title", "Eager", "Total Images"], eager_rows
        ))
        fonts_rows = [{"URL": p.final_url, "Title": p.title or '-', "Font Files": p.font_file_count, "WOFF2": p.font_woff2_count} for p in pages if p.font_file_count >= 5]
        add(build_issue_group(
            "too_many_font_files", "notice", "Pagespeed", "Fonts", "Font dosyası yükü yüksek", "Çok sayıda font varyantı render ve transfer maliyetini artırabilir.", "Varyant sayısını azalt ve mümkünse WOFF2 kullan.", ["URL", "Title", "Font Files", "WOFF2"], fonts_rows
        ))
        no_woff2_rows = [{"URL": p.final_url, "Title": p.title or '-', "Font Files": p.font_file_count, "WOFF2": p.font_woff2_count} for p in pages if p.font_file_count > 0 and p.font_woff2_count == 0]
        add(build_issue_group(
            "font_woff2_missing", "notice", "Pagespeed", "Fonts", "WOFF2 font bulunmuyor", "Daha modern font formatı eksikliği gereksiz byte maliyetine yol açabilir.", "Uygun fontları WOFF2 formatında servis etmeyi değerlendir.", ["URL", "Title", "Font Files", "WOFF2"], no_woff2_rows
        ))
        publish_missing_rows = [{"URL": p.final_url, "Title": p.title or '-', "Schema Types": p.schema_types or '-', "Article": 'Evet' if p.article_found else 'Hayır'} for p in pages if is_article_page(p) and not p.publish_meta_found]
        add(build_issue_group(
            "publish_date_missing", "notice", "SEO", "Freshness", "Yayın / güncelleme tarihi sinyali eksik", "Makale türü sayfalarda tarih sinyalleri güncellik ve şeffaflık için önemlidir.", "datePublished/dateModified veya görünür time etiketi ekle.", ["URL", "Title", "Schema Types", "Article"], publish_missing_rows
        ))
        stale_publish_rows = [{"URL": p.final_url, "Title": p.title or '-', "Publish Date": p.publish_date or '-', "Age Days": p.publish_age_days if p.publish_age_days is not None else '-'} for p in pages if p.publish_age_days is not None and p.publish_age_days > 365]
        add(build_issue_group(
            "stale_publish_age", "notice", "SEO", "Freshness", "Eski tarihli içerik", "Uzun süredir güncellenmeyen içeriklerde bilgi tazeliği gözden geçirilmelidir.", "Özellikle trafik alan içerikleri güncel veri ve yeni örneklerle tazele.", ["URL", "Title", "Publish Date", "Age Days"], stale_publish_rows
        ))
        # Content Trust / source accuracy / E-E-A-T issue groups
        source_missing_rows = [{"URL": p.final_url, "Title": p.title or '-', "YMYL": 'Evet' if p.ymyl_risk else 'Hayır', "External Sources": p.external_source_links, "Citations": p.citation_count} for p in pages if p.ymyl_risk and p.word_count_main >= 250 and not p.source_section_found and p.external_source_links == 0]
        add(build_issue_group(
            "source_section_missing", "warning", "SEO", "Source / Accuracy", "Kaynakça / referans sinyali eksik", "Mevzuat, sağlık, destek, finans veya akademik doğruluk gerektiren içeriklerde kaynak sinyali güven için kritiktir.", "Sayfanın ilgili iddialarını resmi/akademik kaynaklarla destekle ve kaynakça alanının görünür/otomatik üretildiğini doğrula.", ["URL", "Title", "YMYL", "External Sources", "Citations"], source_missing_rows
        ))
        citation_no_source_rows = [{"URL": p.final_url, "Title": p.title or '-', "Citations": p.citation_count, "Source Section": p.source_section_found} for p in pages if p.citation_without_sources]
        add(build_issue_group(
            "citation_without_sources", "warning", "SEO", "Source / Accuracy", "Atıf var ancak kaynak listesi tespit edilemedi", "Metin içi atıf numarası kaynak listesiyle eşleşmezse doğrulanabilirlik zayıflar.", "Atıf numaralarının Joomla kaynakça/custom field alanıyla eşleştiğini kontrol et veya kaynak bölümünü görünür hale getir.", ["URL", "Title", "Citations", "Source Section"], citation_no_source_rows
        ))
        sources_no_citation_rows = [{"URL": p.final_url, "Title": p.title or '-', "External Sources": p.external_source_links, "Official": p.official_source_links, "Academic": p.academic_source_links} for p in pages if p.sources_without_citation and p.word_count_main >= 250]
        add(build_issue_group(
            "sources_without_citation", "notice", "SEO", "Source / Accuracy", "Kaynak var ama metin içi atıf sinyali yok", "Kaynak listesi ile hangi iddianın hangi kaynağa dayandığı belirsiz kalabilir.", "Özellikle resmi/tarihsel/akademik iddialarda metin içi atıf veya açık kaynak eşleştirmesi kullan.", ["URL", "Title", "External Sources", "Official", "Academic"], sources_no_citation_rows
        ))
        official_missing_rows = [{"URL": p.final_url, "Title": p.title or '-', "Official": p.official_source_links, "Academic": p.academic_source_links, "Source Score": p.source_quality_score} for p in pages if p.ymyl_risk and p.word_count_main >= 250 and (p.official_source_links + p.academic_source_links) == 0]
        add(build_issue_group(
            "official_sources_missing", "warning", "SEO", "Source / Accuracy", "Resmi/akademik kaynak sinyali eksik", "YMYL ve kamu destekleri gibi içeriklerde blog/haber yerine resmi veya akademik kaynaklar önceliklidir.", "İlgili kurum, mevzuat, akademik makale veya resmi program dokümanlarını kaynak olarak ekle.", ["URL", "Title", "Official", "Academic", "Source Score"], official_missing_rows
        ))
        weak_source_rows = [{"URL": p.final_url, "Title": p.title or '-', "Weak Sources": p.weak_source_links, "Official": p.official_source_links, "Academic": p.academic_source_links} for p in pages if p.weak_source_links > 0 and (p.official_source_links + p.academic_source_links) == 0]
        add(build_issue_group(
            "weak_source_dependency", "notice", "SEO", "Source / Accuracy", "Zayıf kaynaklara bağımlılık riski", "Wikipedia/sosyal/blog kaynakları ana iddialar için yeterli otorite sağlamaz.", "Zayıf kaynakları yardımcı bağlamla sınırla; ana iddialar için resmi/akademik kaynak ekle.", ["URL", "Title", "Weak Sources", "Official", "Academic"], weak_source_rows
        ))
        stale_source_rows = [{"URL": p.final_url, "Title": p.title or '-', "Publish Date": p.publish_date or p.last_modified or '-', "Age Days": p.publish_age_days if p.publish_age_days is not None else p.last_modified_age_days, "YMYL": 'Evet'} for p in pages if p.ymyl_risk and ((p.publish_age_days is not None and p.publish_age_days > 365) or (p.publish_age_days is None and p.last_modified_age_days is not None and p.last_modified_age_days > 730))]
        add(build_issue_group(
            "stale_source_risk", "notice", "SEO", "Source / Accuracy", "Güncellik riski olan YMYL içerik", "Mevzuat, destek ve sağlık içeriklerinde eski tarihli bilgi kullanıcıyı yanlış yönlendirebilir.", "Yayın/güncelleme tarihini ve kaynakların yürürlük/geçerlilik durumunu kontrol et.", ["URL", "Title", "Publish Date", "Age Days", "YMYL"], stale_source_rows
        ))
        first_para_rows = [{"URL": p.final_url, "Title": p.title or '-', "Words": p.first_paragraph_words, "Preview": p.first_paragraph_preview or '-'} for p in pages if p.word_count_main >= 250 and p.first_paragraph_weak]
        add(build_issue_group(
            "first_paragraph_weak", "notice", "SEO", "Content", "İlk paragraf ana cevabı zayıf veriyor", "İlk 60-90 kelime kullanıcının ana sorusuna hızlı cevap vermelidir.", "Giriş paragrafını doğrudan tanım/ana cevapla başlat; uzun vaat veya 'bu yazıda' kalıplarını azalt.", ["URL", "Title", "Words", "Preview"], first_para_rows
        ))
        author_rows = [{"URL": p.final_url, "Title": p.title or '-', "Author": p.author_meta or '-', "YMYL": 'Evet' if p.ymyl_risk else 'Hayır'} for p in pages if (p.article_found or 'article' in (p.schema_types or '').lower() or p.ymyl_risk) and not p.author_meta_found]
        add(build_issue_group(
            "author_missing", "notice", "SEO", "E-E-A-T", "Yazar bilgisi eksik", "Makale ve YMYL içeriklerde yazar bilgisi uzmanlık ve güven sinyali sağlar.", "Yazar adı, yazar profili ve uzmanlık bilgisi görünür hale getirilmeli.", ["URL", "Title", "Author", "YMYL"], author_rows
        ))
        author_profile_rows = [{"URL": p.final_url, "Title": p.title or '-', "Author": p.author_meta or '-'} for p in pages if p.author_meta_found and not p.author_profile_link_found and (p.article_found or p.ymyl_risk)]
        add(build_issue_group(
            "author_profile_missing", "notice", "SEO", "E-E-A-T", "Yazar profili / uzmanlık bağlantısı eksik", "Yazar adı tek başına uzmanlık sinyali için yeterli olmayabilir.", "Yazar sayfası, biyografi veya uzmanlık/profil bağlantısı ekle.", ["URL", "Title", "Author"], author_profile_rows
        ))
        about_contact_rows = [{"URL": p.final_url, "Title": p.title or '-', "About": 'Var' if p.about_link_found else 'Yok', "Contact": 'Var' if p.contact_link_found else 'Yok', "Privacy": 'Var' if p.privacy_link_found else 'Yok'} for p in pages if p.ymyl_risk and (not p.about_link_found or not p.contact_link_found)]
        add(build_issue_group(
            "about_contact_missing", "notice", "SEO", "E-E-A-T", "Kurumsal güven bağlantıları eksik", "Hakkımızda/iletişim/gizlilik sinyalleri kullanıcı güveni ve şeffaflık için önemlidir.", "Site şablonunda Hakkımızda, İletişim ve Gizlilik/KVKK bağlantılarını görünür hale getir.", ["URL", "Title", "About", "Contact", "Privacy"], about_contact_rows
        ))
        ymyl_rows = [{"URL": p.final_url, "Title": p.title or '-', "E-E-A-T Score": p.eeat_score, "Source Score": p.source_quality_score, "Trust Signals": p.trust_signals_count} for p in pages if p.ymyl_risk and (p.eeat_score < 45 or p.source_quality_score < 30)]
        add(build_issue_group(
            "ymyl_trust_risk", "warning", "SEO", "E-E-A-T", "YMYL içerikte güven sinyali zayıf", "Sağlık, mevzuat, finans ve kamu desteği içeriklerinde güven sinyali eksikliği kalite riskidir.", "Yazar, tarih, resmi/akademik kaynak, kurum kimliği ve belirsizlik notlarını güçlendir.", ["URL", "Title", "E-E-A-T Score", "Source Score", "Trust Signals"], ymyl_rows
        ))

        # Joomla / VF specific issue groups
        body_h1_rows = [{"URL": p.final_url, "Title": p.title or '-', "Body H1": p.article_body_h1_count} for p in pages if p.joomla_detected and p.article_body_h1_count > 0]
        add(build_issue_group(
            "article_body_h1_duplicate", "warning", "Site Audit", "Joomla / VF", "Article body içinde H1 var", "Joomla makale başlığı H1'i otomatik ürettiğinde body içindeki H1 başlık hiyerarşisini bozabilir.", "Article body içindeki H1'i H2/H3'e çevir; H1'i Joomla başlık alanına bırak.", ["URL", "Title", "Body H1"], body_h1_rows
        ))
        manual_toc_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if p.joomla_detected and p.manual_toc_in_body]
        add(build_issue_group(
            "manual_toc_in_body", "notice", "Site Audit", "Joomla / VF", "Article body içinde manuel TOC", "TOC otomatik üretiliyorsa body içindeki manuel TOC tekrar ve bakım yükü oluşturur.", "Manuel TOC'yi kaldır; otomatik TOC bileşeni/JS çıktısını kullan.", ["URL", "Title"], manual_toc_rows
        ))
        manual_schema_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if p.joomla_detected and p.manual_schema_in_body]
        add(build_issue_group(
            "manual_schema_in_body", "warning", "Site Audit", "Joomla / VF", "Article body içinde meta/schema/link etiketi", "Schema/meta/canonical gibi head düzeyi öğeler article body içinde hatalı konumlanabilir.", "Bu alanları Joomla template/plugin/head yönetimine taşı; article body sadece içerik gövdesi kalsın.", ["URL", "Title"], manual_schema_rows
        ))
        manual_source_rows = [{"URL": p.final_url, "Title": p.title or '-'} for p in pages if p.joomla_detected and p.manual_source_heading_in_body]
        add(build_issue_group(
            "manual_source_heading_in_body", "notice", "Site Audit", "Joomla / VF", "Article body içinde manuel kaynakça başlığı", "Kaynakça Joomla custom field ile otomatik geliyorsa body'deki manuel başlık tekrar oluşturabilir.", "Kaynakça başlığını otomatik alana bırak; body içinde sadece metin içi atıf kullan.", ["URL", "Title"], manual_source_rows
        ))
        alert_rows = [{"URL": p.final_url, "Title": p.title or '-', "Alerts": p.vf_alert_count, "Issues": p.vf_alert_accessibility_issues} for p in pages if p.vf_alert_accessibility_issues > 0]
        add(build_issue_group(
            "vf_alert_accessibility", "warning", "Site Audit", "Joomla / VF", "VF alert erişilebilirlik eksiği", "Uyarı/bilgi kutularında role ve aria-label ekran okuyucu anlamını güçlendirir.", "Her .vf-alert için role=\"note\" ve uygun aria-label ekle.", ["URL", "Title", "Alerts", "Issues"], alert_rows
        ))
        icon_rows = [{"URL": p.final_url, "Title": p.title or '-', "Manual Icons": p.vf_icon_manual_markup_count} for p in pages if p.vf_icon_manual_markup_count > 0]
        add(build_issue_group(
            "vf_icon_manual_markup", "notice", "Site Audit", "Joomla / VF", "VF ikon markup'ı manuel yazılmış", "İkon CSS pseudo-element ile geliyorsa HTML'deki ekstra ikonlar DOM şişkinliği ve tekrar yaratır.", "vf-alert__icon/svg gibi manuel ikonları kaldır; ikonları SCSS ::before ile üret.", ["URL", "Title", "Manual Icons"], icon_rows
        ))
        faq_missing_rows = [{"URL": p.final_url, "Title": p.title or '-', "FAQ Auto": p.faq_auto_count, "Questions": p.faq_auto_question_count} for p in pages if re.search(r"sık sorulan sorular|sss|faq", " ".join([p.title, p.first_h1, p.first_h2, p.text_snippet]), re.I) and p.faq_auto_count == 0]
        add(build_issue_group(
            "faq_auto_missing", "notice", "Site Audit", "Joomla / VF", "SSS var ama faq-auto yapısı yok", "VF otomasyonu için SSS alanının faq-auto yapısı ile gelmesi gerekir.", "SSS bölümünde <div class=\"faq-auto\"> ve soru-cevap paragrafları kullanılmalı.", ["URL", "Title", "FAQ Auto", "Questions"], faq_missing_rows
        ))
        faq_bad_rows = [{"URL": p.final_url, "Title": p.title or '-', "FAQ Auto": p.faq_auto_count, "Questions": p.faq_auto_question_count} for p in pages if p.faq_auto_malformed]
        add(build_issue_group(
            "faq_auto_malformed", "warning", "Site Audit", "Joomla / VF", "faq-auto yapısı hatalı/eksik", "Eksik soru sayısı veya schema/itemprop gibi manuel markup otomatik FAQ işleyişini bozabilir.", "faq-auto içine yalnız düz p etiketleri koy; en az 5 soru kullan ve soru paragraflarını ? ile bitir.", ["URL", "Title", "FAQ Auto", "Questions"], faq_bad_rows
        ))
        source01_rows = [{"URL": p.final_url, "Title": p.title or '-', "Tables Missing Source01": p.tables_missing_source01, "Source01 Count": p.source01_count} for p in pages if p.vf_component_count > 0 and p.tables_missing_source01 > 0]
        add(build_issue_group(
            "source01_missing_after_table", "notice", "Site Audit", "Joomla / VF", "Tablo altında source01 eksik", "VF tablo standardında kaynak notu tablo altında source01 bloğuyla verilmelidir.", "Her kaynaklı tablo altına dl.source01 ekle veya kaynak bilgisini otomatik alanla eşleştir.", ["URL", "Title", "Tables Missing Source01", "Source01 Count"], source01_rows
        ))
        data_label_rows = [{"URL": p.final_url, "Title": p.title or '-', "Missing data-label": p.tables_missing_data_label, "Tables": p.table_count} for p in pages if p.tables_missing_data_label > 0]
        add(build_issue_group(
            "table_data_label_missing", "notice", "Site Audit", "Joomla / VF", "Mobil tablo data-label eksikleri", "data-label eksikliği mobilde satır bazlı tablo okunabilirliğini zayıflatabilir.", "Tablodaki td hücrelerine sütun başlığıyla aynı data-label değerini ekle.", ["URL", "Title", "Missing data-label", "Tables"], data_label_rows
        ))
        vf_overuse_rows = [{"URL": p.final_url, "Title": p.title or '-', "VF Components": p.vf_component_count, "Joomla/VF Score": p.joomla_vf_score} for p in pages if p.vf_component_count > 30]
        add(build_issue_group(
            "vf_component_overuse", "notice", "Site Audit", "Joomla / VF", "VF bileşen yoğunluğu yüksek", "Aşırı kart/grid/alert kullanımı akademik içeriği broşür gibi gösterebilir ve DOM'u büyütebilir.", "Uzun açıklamaları düz paragraf bırak; her H2 altında ağır bileşen sayısını sınırlı tut.", ["URL", "Title", "VF Components", "Joomla/VF Score"], vf_overuse_rows
        ))

        crawl_error_rows = [
            {"URL": p.final_url or p.url, "Source": p.crawl_source, "Error Type": p.crawl_error_type or "unknown", "Detail": p.crawl_error_detail or p.notes or "-"}
            for p in pages if p.crawl_status in {"error", "stopped"}
        ]
        add(build_issue_group(
            "crawl_fetch_errors", "error", "General", "Crawler", "Crawler erişim/fetch hataları",
            "Tarayıcı sayfaya erişemezse teknik SEO, içerik ve link kontrolleri eksik veya yanıltıcı kalır.",
            "DNS/SSL/timeout/sunucu erişim hatasını hata türüne göre gider; robots ve güvenlik engellerini ayrıca değerlendir.",
            ["URL", "Source", "Error Type", "Detail"], crawl_error_rows
        ))
        if general.crawl_skipped_robots:
            add(build_issue_group(
                "crawl_robots_skipped", "notice", "General", "Crawler", "Robots nedeniyle atlanan URL'ler",
                "robots.txt uyumluluğu açıkken bazı URL'ler bilinçli olarak taranmadı; rapor kapsamı buna göre sınırlanır.",
                "Bu beklenen bir durumsa işlem yapma; değilse robots.txt Allow/Disallow kurallarını kontrol et.",
                ["Skipped", "Robots URL"], [{"Skipped": general.crawl_skipped_robots, "Robots URL": general.robots_url}]
            ))
        if general.crawl_skipped_unsafe:
            add(build_issue_group(
                "crawl_unsafe_skipped", "warning", "General", "Crawler", "Güvenli olmayan hedefler atlandı",
                "Yerel ağ, özel IP, kimlik bilgili URL veya güvenli görülmeyen hedefler SSRF ve güvenlik riski doğurabilir.",
                "Linkleri ve sitemap URL'lerini kontrol et; gerekiyorsa güvenli, public http/https URL kullan.",
                ["Skipped"], [{"Skipped": general.crawl_skipped_unsafe}]
            ))
        if general.crawl_max_pages_reached:
            add(build_issue_group(
                "crawl_max_pages_reached", "notice", "General", "Crawler", "Max URL sınırına ulaşıldı",
                "Tarama limiti dolduğunda site kapsamının tamamı analiz edilmemiş olabilir.",
                "Max pages değerini artır veya subfolder/contains/regex segmentiyle daha hedefli tarama yap.",
                ["Max Pages", "Processed", "Discovered", "Queue Peak"], [{"Max Pages": self.max_pages, "Processed": general.crawl_processed_count, "Discovered": general.crawl_discovered_count, "Queue Peak": general.crawl_queue_peak}]
            ))

        if general.render_enabled and general.render_pages_failed and general.render_pages_success == 0:
            add(build_issue_group(
                "render_unavailable", "warning", "General", "Rendered HTML", "Rendered crawl çalışmadı",
                "JavaScript ile gelen içerik, link ve meta farkları ölçülemediği için analiz ham HTML ile sınırlı kaldı.",
                "Playwright paketini ve Chromium tarayıcısını kur: pip install -r requirements.txt ardından python -m playwright install chromium.",
                ["Mode", "Requested", "Failed", "Error"], [{"Mode": general.render_mode, "Requested": general.render_pages_requested, "Failed": general.render_pages_failed, "Error": general.render_error or "-"}]
            ))
        title_changed_rows = [{"URL": p.final_url, "Raw Title": p.raw_title or p.title or "-", "Rendered Title": p.rendered_title or "-", "Render ms": p.render_ms or "-"} for p in pages if p.render_title_changed]
        add(build_issue_group(
            "render_title_changed", "warning", "SEO", "Rendered HTML", "Title JS/render sonrası değişiyor",
            "Title etiketi ham HTML ile render sonrası farklıysa crawler, sosyal paylaşım ve Google render katmanı farklı sinyal görebilir.",
            "Title değerini sunucu tarafında kararlı üret; JS ile title değiştirmeyi yalnız zorunlu durumlarda kullan.",
            ["URL", "Raw Title", "Rendered Title", "Render ms"], title_changed_rows
        ))
        meta_changed_rows = [{"URL": p.final_url, "Raw Meta": p.meta_description or "-", "Delta Words": p.render_text_word_delta, "Render ms": p.render_ms or "-"} for p in pages if p.render_meta_description_changed]
        add(build_issue_group(
            "render_meta_changed", "notice", "SEO", "Rendered HTML", "Meta description render sonrası değişiyor",
            "Meta description JS ile değişiyorsa ham crawler ve render edilmiş DOM arasında SERP açıklaması sinyali ayrışabilir.",
            "Meta description değerini ilk HTML/head çıktısında üret; JS ile sonradan değiştirme ihtiyacını azalt.",
            ["URL", "Raw Meta", "Delta Words", "Render ms"], meta_changed_rows
        ))
        h1_changed_rows = [{"URL": p.final_url, "Raw H1": p.first_h1 or "-", "Rendered Snippet": p.rendered_text_snippet or "-", "Delta Words": p.render_text_word_delta} for p in pages if p.render_h1_changed]
        add(build_issue_group(
            "render_h1_changed", "warning", "SEO", "Rendered HTML", "H1 render sonrası değişiyor",
            "H1 ana konu sinyali olduğu için ham HTML ve render edilmiş DOM arasında değişmesi kalite/indeksleme riskidir.",
            "Ana H1'i sunucu tarafında veya ilk HTML içinde kararlı ver; JS ile ana başlık üretmekten kaçın.",
            ["URL", "Raw H1", "Rendered Snippet", "Delta Words"], h1_changed_rows
        ))
        canonical_rows = [{"URL": p.final_url, "Canonical": p.canonical or "-", "Render Status": p.render_status, "Error": p.render_error or "-"} for p in pages if p.render_canonical_changed]
        add(build_issue_group(
            "render_canonical_changed", "error", "General", "Rendered HTML", "Canonical render sonrası değişiyor",
            "Canonical sinyalinin JS ile değişmesi ham crawler, sosyal botlar ve Google render aşaması arasında çelişki oluşturabilir.",
            "Canonical linkini server-side head çıktısında tek ve sabit üret; JS ile canonical değiştirmeyi kaldır.",
            ["URL", "Canonical", "Render Status", "Error"], canonical_rows
        ))
        robots_rows = [{"URL": p.final_url, "Robots": p.robots_meta or "-", "Render Status": p.render_status, "Error": p.render_error or "-"} for p in pages if p.render_robots_changed]
        add(build_issue_group(
            "render_robots_changed", "error", "General", "Rendered HTML", "Robots meta render sonrası değişiyor",
            "Noindex/index sinyalinin JS ile değişmesi indeksleme açısından yüksek risklidir.",
            "Robots meta ve X-Robots kararlarını sunucu tarafında net üret; JS ile sonradan değiştirme.",
            ["URL", "Robots", "Render Status", "Error"], robots_rows
        ))
        body_delta_rows = [{"URL": p.final_url, "Delta Words": p.render_text_word_delta, "Delta %": p.render_text_word_delta_pct, "Extra Links": p.render_extra_internal_links, "Render ms": p.render_ms or "-"} for p in pages if p.render_body_changed_likely]
        add(build_issue_group(
            "render_body_delta", "warning", "SEO", "Rendered HTML", "Ham HTML ile rendered DOM arasında büyük içerik farkı",
            "Ana içerik, link veya görsel sayısı render sonrası belirgin değişiyorsa Googlebot'un gördüğü DOM ile basit crawler çıktısı farklılaşır.",
            "Kritik içeriği ilk HTML'de sun; JS ile gelen içerik için SSR/pre-render/hydration stratejisini gözden geçir.",
            ["URL", "Delta Words", "Delta %", "Extra Links", "Render ms"], body_delta_rows
        ))
        extra_link_rows = [{"URL": p.final_url, "Extra Internal": p.render_extra_internal_links, "Extra External": p.render_extra_external_links, "Sample": p.render_extra_internal_link_sample or "-"} for p in pages if p.render_extra_internal_links > 0 or p.render_extra_external_links > 0]
        add(build_issue_group(
            "render_extra_links", "notice", "SEO", "Rendered HTML", "Render sonrası yeni linkler oluşuyor",
            "JS ile oluşan linkler ham HTML crawler tarafından görülemeyebilir; crawl kapsamı ve iç link equity yorumu değişebilir.",
            "Önemli navigasyon ve içerik linklerini ilk HTML içinde üret veya render-discover moduyla doğrula.",
            ["URL", "Extra Internal", "Extra External", "Sample"], extra_link_rows
        ))

        if general.site_access != "Erişilebilir":
            add(build_issue_group(
                "site_access", "error", "General", "Access", "Site erişim sorunu", "Ana giriş URL'i erişilebilir değilse crawl ve indeksleme zarar görür.", "Sunucu, yönlendirme ve SSL yapılandırmasını kontrol et.", ["Site Access", "Final URL"],
                [{"Site Access": general.site_access, "Final URL": general.final_url}],
            ))
        return [g for g in groups if g]


    def _fetch_source_excerpt(self, url: str) -> dict[str, Any]:
        valid, err = validate_url(url)
        if not valid:
            return {"url": url, "status": "blocked", "error": err, "text": ""}
        try:
            r = self._safe_request("GET", url, timeout=12, allow_redirects=True)
            ctype = (r.headers.get("Content-Type") or "").lower()
            if not r.ok:
                return {"url": url, "status": f"HTTP {r.status_code}", "error": "Kaynak erişilemedi", "text": ""}
            if "html" not in ctype and "text" not in ctype and "json" not in ctype and "xml" not in ctype:
                return {"url": r.url, "status": "unsupported_content", "error": ctype or "binary", "text": ""}
            text = decode_response_content(r)
            if "html" in ctype:
                text = cleaned_text_from_node(BeautifulSoup(text, "html.parser"), strip_boilerplate=True)
            else:
                text = re.sub(r"\s+", " ", text).strip()
            return {"url": r.url, "status": "ok", "error": "", "text": clean_for_prompt(text, LLM_SOURCE_TEXT_LIMIT)}
        except Exception as exc:
            return {"url": url, "status": "error", "error": str(exc)[:240], "text": ""}

    def _run_llm_trust_audit(self, pages: list[PageResult]) -> tuple[list[IssueGroup], dict[str, Any]]:
        summary = {
            "enabled": self.llm_mode != "off",
            "mode": self.llm_mode,
            "provider": self.llm_provider,
            "model": self.llm_model,
            "has_api_key": bool(self.llm_api_key),
            "pages_checked": 0,
            "cache_hits": 0,
            "errors": [],
            "results": [],
        }
        groups: list[IssueGroup] = []
        if self.llm_mode == "off":
            return groups, summary
        if not self.llm_api_key:
            rows = [{"Provider": self.llm_provider, "Mode": self.llm_mode, "Model": self.llm_model or "-", "Env": f"{self.llm_provider.upper()}_API_KEY"}]
            groups.append(build_issue_group(
                "llm_api_key_missing", "warning", "SEO", "AI Trust Audit",
                "LLM doğruluk analizi seçildi ama API anahtarı yok",
                "İkinci aşama iddia-kaynak denetimi çalışmadığı için semantik doğruluk kontrolü sınırlı kalır.",
                "UI'da API anahtarı gir veya ilgili ortam değişkenini tanımla. Anahtar rapora kaydedilmez.",
                ["Provider", "Mode", "Model", "Env"], rows,
            ))
            summary["errors"].append("API anahtarı yok")
            return groups, summary

        candidates = [p for p in pages if (p.content_type or "").find("html") >= 0 and p.word_count_main >= 120]
        candidates.sort(key=lambda p: (not p.ymyl_risk, -(p.source_quality_score or 0), p.depth, -p.word_count_main))
        candidates = candidates[: self.llm_max_pages]
        unsupported_rows = []
        partial_rows = []
        limited_rows = []
        high_risk_rows = []
        for page in candidates:
            source_urls = [u.strip() for u in (page.detected_source_urls or "").splitlines() if u.strip()]
            source_payload = []
            if self.llm_mode == "deep":
                for src_url in source_urls[:LLM_SOURCE_FETCH_LIMIT]:
                    source_payload.append(self._fetch_source_excerpt(src_url))
            else:
                source_payload = [{"url": u, "status": "listed_only", "error": "", "text": ""} for u in source_urls[:LLM_SOURCE_FETCH_LIMIT]]
            page_payload = {
                "url": page.final_url,
                "title": page.title,
                "h1": page.first_h1,
                "publish_date": page.publish_date or page.last_modified,
                "author": page.author_meta,
                "word_count_main": page.word_count_main,
                "deterministic_source_score": page.source_quality_score,
                "deterministic_eeat_score": page.eeat_score,
                "ymyl_risk": page.ymyl_risk,
                "citations_detected": page.citation_count,
                "source_section_found": page.source_section_found,
                "page_text_excerpt": page.llm_text_excerpt,
                "source_excerpts": source_payload,
            }
            key = llm_cache_key(
                self.llm_provider,
                self.llm_model,
                self.llm_mode,
                page.final_url,
                page.llm_text_excerpt,
                source_payload,
                use_search=self.llm_use_search,
                max_output_tokens=self.llm_max_output_tokens,
            )
            cache_path = LLM_CACHE_DIR / f"{key}.json"
            result = None
            if self.llm_use_cache and cache_path.exists():
                try:
                    result = json.loads(cache_path.read_text(encoding="utf-8"))
                    summary["cache_hits"] += 1
                except Exception:
                    result = None
            if result is None:
                prompt = build_llm_prompt(page_payload, self.llm_mode)
                try:
                    options = LLMOptions(
                        provider=self.llm_provider,
                        model=self.llm_model,
                        mode="claim_source" if self.llm_mode == "deep" else "source_eeat",
                        use_web_search=self.llm_use_search,
                        max_output_tokens=self.llm_max_output_tokens or (5000 if self.llm_mode == "deep" else 3500),
                        temperature=0,
                        api_key=self.llm_api_key,
                    )
                    raw = call_llm(
                        prompt,
                        options,
                        system_prompt="Sadece geçerli JSON döndür. Markdown, açıklama veya kod bloğu kullanma.",
                    )
                    parsed = parse_ai_json(raw)
                    result = parsed if isinstance(parsed, dict) else {"overall_status": "limited", "claims": [], "summary": "LLM JSON nesnesi döndürmedi."}
                    if self.llm_use_cache:
                        cache_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                except Exception as exc:
                    err = f"{page.final_url}: {exc}"
                    summary["errors"].append(err[:500])
                    limited_rows.append({"URL": page.final_url, "Provider": self.llm_provider, "Mode": self.llm_mode, "Error": str(exc)[:240]})
                    continue
            claims = result.get("claims") if isinstance(result, dict) else []
            if not isinstance(claims, list):
                claims = []
            status = str(result.get("overall_status", "limited") if isinstance(result, dict) else "limited").lower()
            risk = str(result.get("risk_level", "medium") if isinstance(result, dict) else "medium").lower()
            src_score = safe_int(result.get("source_accuracy_score", 0) if isinstance(result, dict) else 0)
            eeat_score = safe_int(result.get("eeat_score", 0) if isinstance(result, dict) else 0)
            row_base = {"URL": page.final_url, "Title": page.title or "-", "Provider": self.llm_provider, "Mode": self.llm_mode, "Source Score": src_score, "E-E-A-T": eeat_score}
            if status in {"failed"} or risk in {"high", "critical"}:
                high_risk_rows.append({**row_base, "Risk": risk, "Summary": str(result.get("summary", ""))[:260]})
            if not claims:
                limited_rows.append({**row_base, "Error": "LLM claim listesi üretmedi veya kontrol sınırlı"})
            for c in claims[:20]:
                if not isinstance(c, dict):
                    continue
                support = str(c.get("support", "not_checked")).lower()
                row = {**row_base, "Claim": str(c.get("claim", ""))[:320], "Support": support, "Source": c.get("source_url", "-"), "Evidence": str(c.get("evidence", ""))[:260], "Note": str(c.get("note", ""))[:260]}
                if support == "unsupported":
                    unsupported_rows.append(row)
                elif support == "partially_supported":
                    partial_rows.append(row)
                elif support == "not_checked":
                    limited_rows.append(row)
            summary["pages_checked"] += 1
            summary["results"].append({
                "url": page.final_url,
                "title": page.title,
                "overall_status": status,
                "risk_level": risk,
                "source_accuracy_score": src_score,
                "eeat_score": eeat_score,
                "summary": result.get("summary", "") if isinstance(result, dict) else "",
                "claims": claims[:20],
                "recommended_actions": result.get("recommended_actions", []) if isinstance(result, dict) else [],
            })
        if unsupported_rows:
            groups.append(build_issue_group(
                "llm_unsupported_claims", "error", "SEO", "AI Trust Audit",
                "LLM iddia-kaynak kontrolünde desteklenmeyen iddialar",
                "Kaynakta açıkça desteklenmeyen olgusal iddialar yanlış bilgi ve E-E-A-T riski oluşturur.",
                "İlgili iddiaya güvenilir kaynak ekle, ifadeyi yumuşat veya metinden çıkar. Otomatik sonucu editör manuel doğrulamalıdır.",
                ["URL", "Title", "Claim", "Support", "Source", "Evidence", "Note", "Provider"], unsupported_rows,
            ))
        if partial_rows:
            groups.append(build_issue_group(
                "llm_partial_claims", "warning", "SEO", "AI Trust Audit",
                "LLM iddia-kaynak kontrolünde kısmen desteklenen iddialar",
                "Kaynak ile metin arasında kapsam, dönem, tanım veya bağlam eksikliği olabilir.",
                "İddianın kaynakla tam eşleşip eşleşmediğini kontrol et; gerekirse atıf/kapsam/dönem bilgisini netleştir.",
                ["URL", "Title", "Claim", "Support", "Source", "Evidence", "Note", "Provider"], partial_rows,
            ))
        if limited_rows:
            groups.append(build_issue_group(
                "llm_truth_control_limited", "notice", "SEO", "AI Trust Audit",
                "LLM doğruluk kontrolü sınırlı kaldı",
                "Kaynak erişimi, API yanıtı veya iddia çıkarımı sınırlıysa semantik doğruluk kararı kesin değildir.",
                "Kaynak linklerini erişilebilir yap, deep modu kullan veya ilgili sayfayı manuel kontrol et.",
                ["URL", "Title", "Provider", "Mode", "Error", "Claim", "Support", "Source", "Note"], limited_rows,
            ))
        if high_risk_rows:
            groups.append(build_issue_group(
                "llm_high_trust_risk", "warning", "SEO", "AI Trust Audit",
                "LLM içerik güven riski yüksek sayfa tespit etti",
                "Semantik denetimde kaynak doğruluğu veya E-E-A-T açısından yüksek risk görüldü.",
                "Önce kaynak doğruluğu, yazar/kurum güven sinyali ve güncellik notlarını düzelt.",
                ["URL", "Title", "Risk", "Summary", "Source Score", "E-E-A-T", "Provider"], high_risk_rows,
            ))
        return groups, summary

    def _score(self, issue_groups: list[IssueGroup], metrics: list[PagespeedMetric], total_pages: int) -> dict[str, Any]:
        """Build four independent scorecards plus a compatibility summary score.

        Core 1.3 does not assign fixed cross-family weights. Each family is scored
        independently from policy metadata. ``health_score`` remains as an equal
        average only for old exports/clients; the four scorecards are authoritative.
        """
        import math

        issue_groups = [apply_policy_to_issue_group(group) for group in issue_groups]
        errors = sum(1 for g in issue_groups if g.result_type == "critical" or g.severity == "error")
        warnings = sum(1 for g in issue_groups if g.result_type == "warning" or g.severity == "warning")
        notices = sum(1 for g in issue_groups if g.result_type == "information")
        measurements = sum(1 for g in issue_groups if g.result_type == "measurement")
        manual_reviews = sum(1 for g in issue_groups if g.result_type == "manual_review")

        family_keys = ("technical_seo", "content_quality", "accessibility", "security_privacy")
        family_labels = {
            "technical_seo": "SEO ve İndeksleme",
            "content_quality": "İçerik Kalitesi",
            "accessibility": "Erişilebilirlik",
            "security_privacy": "Güvenlik ve Gizlilik",
        }
        family_scores: dict[str, dict[str, Any]] = {}
        for family in family_keys:
            related = [g for g in issue_groups if (g.score_family or "technical_seo") == family]
            penalty = 0.0
            weighted_findings = 0
            penalty_breakdown: list[dict[str, Any]] = []
            severity_base = {"critical": 10.0, "warning": 4.0, "information": 0.5}
            severity_default_weight = {"critical": 8.0, "warning": 3.0, "information": 0.35}
            for group in related:
                weight = max(0.0, float(group.score_weight or 0.0))
                result_type = str(group.result_type or "information")
                if weight <= 0 or result_type not in severity_base:
                    continue
                weighted_findings += 1
                # A finding group should not zero a family merely because the same
                # template problem appears on many URLs. Severity drives the base
                # penalty; prevalence adds a capped bonus. This keeps the score
                # responsive while preventing e.g. 40 broken links from consuming
                # the full 100 points by itself.
                default_weight = severity_default_weight[result_type]
                weight_factor = max(0.25, min(1.5, weight / default_weight))
                base_penalty = severity_base[result_type] * weight_factor
                prevalence_bonus = min(base_penalty * 0.5, math.log1p(max(1, int(group.count or 1))) * 0.9 * weight_factor)
                group_penalty = base_penalty + prevalence_bonus
                penalty += group_penalty
                penalty_breakdown.append({
                    "code": group.code,
                    "result_type": result_type,
                    "count": int(group.count or 0),
                    "penalty": round(group_penalty, 2),
                })
            # Local performance metrics belong to technical operation, not security.
            # Metric contribution is capped so API/metric noise cannot dominate the
            # objective crawl/indexing findings.
            metric_penalty = 0.0
            if family == "technical_seo":
                metric_penalty = min(6.0, sum(1.5 if m.status == "error" else 0.5 if m.status == "warning" else 0.0 for m in metrics))
                penalty += metric_penalty
            score = max(0, min(100, int(round(100.0 - penalty))))
            family_scores[family] = {
                "key": family,
                "label": family_labels[family],
                "score": score,
                "issue_groups": len(related),
                "weighted_findings": weighted_findings,
                "critical": sum(1 for g in related if g.result_type == "critical"),
                "warning": sum(1 for g in related if g.result_type == "warning"),
                "information": sum(1 for g in related if g.result_type == "information"),
                "measurement": sum(1 for g in related if g.result_type == "measurement"),
                "manual_review": sum(1 for g in related if g.result_type == "manual_review"),
                "penalty": round(penalty, 2),
                "metric_penalty": round(metric_penalty, 2),
                "penalty_model": "capped_group_prevalence_v1",
                "penalty_breakdown": sorted(penalty_breakdown, key=lambda item: item["penalty"], reverse=True),
            }

        # Equal average is retained only as a compatibility summary; no family is
        # declared more important than another in Core defaults.
        score = int(round(sum(item["score"] for item in family_scores.values()) / len(family_scores)))
        codes = {g.code for g in issue_groups}
        blocking_codes = {
            "site_access", "crawl_fetch_errors", "https_off", "missing_title", "soft_404",
            "canonical_target_non_200", "canonical_target_noindex", "canonical_cycle",
            "sitemap_broken_urls", "server_error_pages", "broken_internal_links",
            "insecure_form_actions", "llm_unsupported_claims",
        }
        trust_warning_codes = {"ymyl_trust_risk", "official_sources_missing", "source_section_missing", "manual_schema_in_body", "llm_high_trust_risk", "llm_partial_claims"}
        blocking_issues = sorted(codes & blocking_codes)
        trust_risks = sorted(codes & trust_warning_codes)
        technical_score = family_scores["technical_seo"]["score"]
        if total_pages <= 0:
            publish_status = "Kontrol Sınırlı"
            risk_level = "Kritik"
        elif blocking_issues:
            publish_status = "Yayına Hazır Değil"
            risk_level = "Kritik" if len(blocking_issues) >= 2 else "Yüksek"
        elif technical_score < 60 or errors >= 2:
            publish_status = "Düzeltme Sonrası Yayına Hazır"
            risk_level = "Yüksek"
        elif technical_score < 80 or warnings >= 6 or len(trust_risks) >= 2:
            publish_status = "Düzeltme Sonrası Yayına Hazır"
            risk_level = "Orta"
        else:
            publish_status = "Yayına Hazır"
            risk_level = "Düşük"
        seo_image_ready = publish_status in {"Yayına Hazır", "Düzeltme Sonrası Yayına Hazır"} and not blocking_issues and "ymyl_trust_risk" not in codes

        active_scored = sum(1 for g in issue_groups if float(g.score_weight or 0.0) > 0)
        confidence = "yüksek" if total_pages >= 10 else "orta" if total_pages >= 3 else "düşük"
        return {
            "score_version": "v3.1-capped-four-score-policy",
            "health_score": score,
            "overall_score_method": "equal_family_average_compatibility",
            "scorecards": family_scores,
            "score_confidence": confidence,
            "scored_issue_groups": active_scored,
            "total_pages": total_pages,
            "errors": errors,
            "warnings": warnings,
            "notices": notices,
            "measurements": measurements,
            "manual_reviews": manual_reviews,
            "publish_status": publish_status,
            "risk_level": risk_level,
            "seo_image_ready": seo_image_ready,
            "blocking_issues": blocking_issues,
            "trust_risks": trust_risks,
            "category_scores": {
                "technical_seo": family_scores["technical_seo"]["score"],
                "on_page_seo": family_scores["content_quality"]["score"],
                "content_quality": family_scores["content_quality"]["score"],
                "accessibility": family_scores["accessibility"]["score"],
                "security_privacy": family_scores["security_privacy"]["score"],
            },
        }



    def _report_owner_for_issue(self, group: IssueGroup) -> str:
        section = group.section or ""
        code = group.code or ""
        category = group.category or ""
        if section in {"Source / Accuracy", "E-E-A-T", "Semantic", "Content", "Freshness", "International"}:
            return "İçerik / Editör"
        if section in {"Image SEO", "Structured Data"}:
            return "SEO + İçerik"
        if section in {"Security", "HTTPS"} or "security" in code or "privacy" in code or "consent" in code:
            return "Geliştirici / Sistem"
        if section in {"Accessibility", "Joomla / VF", "Rendered HTML", "DOM", "Render-Blocking", "Fonts", "Images", "Head"}:
            return "Frontend / Template"
        if section in {"Analytics", "Authority / SERP", "Rank Tracking"}:
            return "SEO / Analitik"
        if category == "Pagespeed":
            return "Frontend / Performans"
        if category == "General":
            return "Teknik SEO / Geliştirici"
        return "SEO Uzmanı"

    def _report_effort_for_issue(self, group: IssueGroup) -> str:
        count = int(group.count or 0)
        code = group.code or ""
        section = group.section or ""
        if code in {"site_access", "https_off", "server_error_pages", "canonical_cycle", "gsc_index_not_pass", "llm_unsupported_claims"}:
            return "Yüksek"
        if count >= 50 or section in {"Rendered HTML", "Security", "Accessibility", "DOM", "Caching"}:
            return "Orta"
        if count <= 5 and group.severity in {"notice", "warning"}:
            return "Düşük"
        return "Orta"

    def _report_priority_for_issue(self, group: IssueGroup) -> tuple[int, str]:
        if group.result_type == "measurement":
            return 0, "Ölçüm"
        if group.result_type == "manual_review":
            return 0, "Manuel İnceleme"
        if group.result_type == "disabled":
            return 0, "Kapalı"
        score = REPORT_PRIORITY_SEVERITY_WEIGHT.get(group.severity or "notice", 20)
        score += REPORT_PRIORITY_CATEGORY_WEIGHT.get(group.category or "", 6)
        if group.section in REPORT_CRITICAL_SECTIONS:
            score += 18
        if group.code in {
            "site_access", "crawl_fetch_errors", "https_off", "missing_title", "canonical_target_non_200",
            "canonical_cycle", "client_error_pages", "server_error_pages", "broken_internal_links",
            "render_canonical_changed", "render_robots_changed", "security_headers_missing",
            "privacy_analytics_without_consent", "llm_unsupported_claims", "log_googlebot_errors",
        }:
            score += 25
        if group.count >= 20:
            score += 10
        elif group.count >= 5:
            score += 5
        if group.section in REPORT_CONTENT_SECTIONS:
            score += 4
        score = max(0, min(200, int(score)))
        if score >= 135:
            bucket = "P0 - Kritik"
        elif score >= 100:
            bucket = "P1 - Yüksek"
        elif score >= 70:
            bucket = "P2 - Orta"
        else:
            bucket = "P3 - Düşük"
        return score, bucket

    def _report_sample_urls(self, group: IssueGroup, limit: int = 5) -> list[str]:
        urls: list[str] = []
        for row in group.rows or []:
            for key in ("URL", "Url", "url", "SOURCE", "TARGET", "Path", "PATH"):
                value = row.get(key) if isinstance(row, dict) else None
                if value and str(value) not in urls:
                    urls.append(str(value))
                    break
            if len(urls) >= limit:
                break
        return urls

    def _first_action_for_issue(self, group: IssueGroup) -> str:
        fix = (group.how_to_fix or "").strip()
        if not fix:
            return "İlgili issue satırlarını incele ve sorunu kök nedene göre düzelt."
        # İlk cümleyi kısa görev aksiyonuna çevir.
        parts = re.split(r"(?<=[.!?])\s+", fix)
        return parts[0][:260]

    def _build_report_workflow(self, general: GeneralSummary, pages: list[PageResult], groups: list[IssueGroup], metrics: list[PagespeedMetric], opps: list[PagespeedOpportunity]) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        manual_review_items: list[dict[str, Any]] = []
        measurement_items: list[dict[str, Any]] = []
        for group in groups:
            priority_score, priority_bucket = self._report_priority_for_issue(group)
            owner = self._report_owner_for_issue(group)
            effort = self._report_effort_for_issue(group)
            sample_urls = self._report_sample_urls(group, 5)
            task = {
                "rank": 0,
                "priority_score": priority_score,
                "priority_bucket": priority_bucket,
                "severity": group.severity,
                "code": group.code,
                "category": group.category,
                "section": group.section,
                "title": group.title,
                "count": group.count,
                "owner": owner,
                "effort": effort,
                "impact": "Yüksek" if priority_score >= 100 else "Orta" if priority_score >= 70 else "Düşük",
                "first_action": self._first_action_for_issue(group),
                "why_it_matters": group.why_it_matters,
                "how_to_fix": group.how_to_fix,
                "sample_value": group.sample_value,
                "sample_urls": sample_urls,
                "export_hint": f"/api/export/{{job_id}}?format=csv&kind=issues · code={group.code}",
            }
            task["result_type"] = group.result_type
            task["score_family"] = group.score_family
            task["score_weight"] = group.score_weight
            task["evidence_type"] = group.evidence_type
            if group.result_type == "manual_review":
                manual_review_items.append(task)
            elif group.result_type == "measurement":
                measurement_items.append(task)
            elif group.result_type != "disabled":
                items.append(task)
        items.sort(key=lambda x: (-int(x["priority_score"]), {"error": 0, "warning": 1, "notice": 2}.get(str(x["severity"]), 9), -int(x.get("count") or 0), str(x.get("code") or "")))
        for idx, item in enumerate(items, 1):
            item["rank"] = idx

        developer_tasks = [i for i in items if "Geliştirici" in i["owner"] or "Frontend" in i["owner"] or "Performans" in i["owner"] or "Template" in i["owner"] or i["section"] in REPORT_DEVELOPER_SECTIONS]
        content_tasks = [i for i in items if "İçerik" in i["owner"] or i["section"] in REPORT_CONTENT_SECTIONS]
        seo_tasks = [i for i in items if i not in developer_tasks and i not in content_tasks]
        quick_wins = [i for i in items if i["effort"] == "Düşük" and i["priority_bucket"] in {"P1 - Yüksek", "P2 - Orta", "P3 - Düşük"}][:15]
        critical_path = [i for i in items if i["priority_bucket"] == "P0 - Kritik"][:15]
        next_sprint = [i for i in items if i["priority_bucket"] in {"P0 - Kritik", "P1 - Yüksek"}][:25]
        validation_tasks = []
        if any(i["section"] in {"Rendered HTML", "Accessibility"} for i in items):
            validation_tasks.append({"title": "Rendered crawl + accessibility tekrar testi", "owner": "QA / Frontend", "check": "Düzeltmeden sonra aynı URL setini Render compare ve A11y rendered modunda yeniden tara."})
        if any(i["section"] in {"Indexing", "Canonical", "Status Codes"} for i in items):
            validation_tasks.append({"title": "Indexability tekrar kontrolü", "owner": "Teknik SEO", "check": "Canonical, robots, status code ve sitemap çıktısını tekrar kontrol et."})
        if any("GSC" in i["title"] or i["section"] == "Analytics" for i in items):
            validation_tasks.append({"title": "GSC / log doğrulama", "owner": "SEO / Analitik", "check": "Search Console ve access log verisini yeni crawl ile karşılaştır."})

        def count_by(key: str) -> dict[str, int]:
            c = Counter(str(i.get(key) or "-") for i in items)
            return dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))

        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "profile": "Stage 09 Report Engine: issue önceliklendirme, görev sahipliği, hızlı kazanım ve export odaklı rapor.",
            "total_tasks": len(items),
            "manual_review_count": len(manual_review_items),
            "measurement_count": len(measurement_items),
            "manual_review_items": manual_review_items[:100],
            "measurement_items": measurement_items[:100],
            "priority_counts": count_by("priority_bucket"),
            "owner_counts": count_by("owner"),
            "effort_counts": count_by("effort"),
            "section_counts": count_by("section"),
            "prioritized_issues": items,
            "critical_path": critical_path,
            "next_sprint": next_sprint,
            "quick_wins": quick_wins,
            "developer_tasks": developer_tasks[:100],
            "content_tasks": content_tasks[:100],
            "seo_tasks": seo_tasks[:100],
            "validation_tasks": validation_tasks,
            "developer_task_count": len(developer_tasks),
            "content_task_count": len(content_tasks),
            "seo_task_count": len(seo_tasks),
            "quick_win_count": len(quick_wins),
        }

    def _compare_with_previous(self, domain: str, current_groups: list[IssueGroup], current_general: GeneralSummary) -> dict[str, Any]:
        prefix = domain_key(domain)
        history_files = sorted(HISTORY_DIR.glob(f"{prefix}_*.json"))
        if not history_files:
            return {
                "has_previous": False,
                "new_issues": 0,
                "resolved_issues": 0,
                "previous_file": "",
                "previous_finished_at": "",
                "previous_health_score": None,
                "new_issue_codes": [],
                "resolved_issue_codes": [],
                "changed_issue_counts": [],
                "severity_delta": {"error": 0, "warning": 0, "notice": 0},
                "crawl_delta": 0,
                "html_page_delta": 0,
                "image_delta": 0,
            }
        previous_file = history_files[-1]
        try:
            previous = json.loads(previous_file.read_text(encoding="utf-8"))
            prev_groups = previous.get("issue_groups", [])
            prev_general = previous.get("general", {})
            prev_report = previous.get("report", {})
        except Exception:
            return {"has_previous": False, "new_issues": 0, "resolved_issues": 0, "previous_file": ""}

        prev_codes = {g.get("code") for g in prev_groups if g.get("code")}
        current_codes = {g.code for g in current_groups}
        prev_count_map = {g.get("code"): safe_int(g.get("count"), 0) for g in prev_groups if g.get("code")}
        current_count_map = {g.code: g.count for g in current_groups}
        changed_issue_counts = []
        for code in sorted(set(prev_count_map) | set(current_count_map)):
            delta = current_count_map.get(code, 0) - prev_count_map.get(code, 0)
            if delta:
                changed_issue_counts.append({
                    "code": code,
                    "previous": prev_count_map.get(code, 0),
                    "current": current_count_map.get(code, 0),
                    "delta": delta,
                })
        changed_issue_counts.sort(key=lambda row: abs(row["delta"]), reverse=True)
        prev_severity = Counter(g.get("severity") or "unknown" for g in prev_groups)
        current_severity = Counter(g.severity for g in current_groups)
        severity_delta = {
            "error": current_severity.get("error", 0) - prev_severity.get("error", 0),
            "warning": current_severity.get("warning", 0) - prev_severity.get("warning", 0),
            "notice": current_severity.get("notice", 0) - prev_severity.get("notice", 0),
        }
        return {
            "has_previous": True,
            "new_issues": len(current_codes - prev_codes),
            "resolved_issues": len(prev_codes - current_codes),
            "previous_file": previous_file.name,
            "previous_finished_at": previous.get("finished_at", ""),
            "previous_health_score": prev_report.get("health_score"),
            "new_issue_codes": sorted(current_codes - prev_codes),
            "resolved_issue_codes": sorted(prev_codes - current_codes),
            "changed_issue_counts": changed_issue_counts[:20],
            "severity_delta": severity_delta,
            "crawl_delta": current_general.crawl_url_count - safe_int(prev_general.get("crawl_url_count"), 0),
            "html_page_delta": current_general.html_page_count - safe_int(prev_general.get("html_page_count"), 0),
            "image_delta": current_general.image_count - safe_int(prev_general.get("image_count"), 0),
        }

    def _save_snapshot(self, snapshot: AuditSnapshot) -> Path:
        filename = f"{domain_key(snapshot.domain)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        path = HISTORY_DIR / filename
        path.write_text(json.dumps(asdict(snapshot), ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def _load_recent_history(self, domain: str, limit: int = 8) -> list[dict[str, Any]]:
        prefix = domain_key(domain)
        files = sorted(HISTORY_DIR.glob(f"{prefix}_*.json"))[-limit:]
        rows: list[dict[str, Any]] = []
        for file_path in reversed(files):
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            general = data.get("general", {})
            report = data.get("report", {})
            rows.append({
                "finished_at": data.get("finished_at", ""),
                "health_score": report.get("health_score"),
                "errors": report.get("errors"),
                "warnings": report.get("warnings"),
                "notices": report.get("notices"),
                "crawl_url_count": general.get("crawl_url_count", 0),
                "html_page_count": general.get("html_page_count", 0),
                "image_count": general.get("image_count", 0),
                "source_file": file_path.name,
            })
        return rows

    def _build_index_checks(self, final_url: str) -> list[dict[str, str]]:
        domain = urlparse(final_url).netloc or final_url
        return [{"engine": name, "url": pattern.format(domain=domain)} for name, pattern in INDEX_ENGINES]


    def _apply_access_log_analysis(self, general: GeneralSummary, pages: list[PageResult]) -> None:
        self.log_rows = analytics_service_apply_access_log(
            general,
            pages,
            analytics_mode=self.analytics_mode,
            access_log_path=self.access_log_path,
            access_log_max_lines=self.access_log_max_lines,
            base_url=self.start_url,
            analytics_errors=self.analytics_errors,
            log_fn=self._log,
        )

    def _apply_ga4_analytics(self, general: GeneralSummary, pages: list[PageResult]) -> None:
        self.analytics_rows = analytics_service_apply_ga4(
            general,
            pages,
            analytics_mode=self.analytics_mode,
            ga4_access_token=self.ga4_access_token,
            ga4_property_id=self.ga4_property_id,
            ga4_days=self.ga4_days,
            base_url=self.start_url,
            analytics_errors=self.analytics_errors,
            log_fn=self._log,
        )


    def _read_csv_file(self, path: str, max_rows: int = AUTHORITY_SERP_MAX_CSV_ROWS) -> list[dict[str, Any]]:
        return authority_service_read_csv_file(path, max_rows=max_rows)

    def _parse_backlink_csv(self, general: GeneralSummary, pages: list[PageResult]) -> list[BacklinkRow]:
        return authority_service_parse_backlink_csv(general, pages, backlink_csv_path=self.backlink_csv_path, start_url=self.start_url)

    def _parse_serp_csv(self, general: GeneralSummary, pages: list[PageResult]) -> list[SerpRankRow]:
        return authority_service_parse_serp_csv(
            general,
            pages,
            serp_csv_path=self.serp_csv_path,
            start_url=self.start_url,
            serp_engine=self.serp_engine,
            serp_country=self.serp_country,
            serp_device=self.serp_device,
        )

    def _dict_to_backlink_row(self, row: dict[str, Any], general: GeneralSummary) -> Optional[BacklinkRow]:
        return authority_service_dict_to_backlink_row(row, general, start_url=self.start_url, backlink_provider=self.backlink_provider)

    def _dict_to_serp_row(self, row: dict[str, Any], general: GeneralSummary) -> Optional[SerpRankRow]:
        return authority_service_dict_to_serp_row(
            row,
            general,
            start_url=self.start_url,
            serp_provider=self.serp_provider,
            serp_engine=self.serp_engine,
            serp_country=self.serp_country,
            serp_device=self.serp_device,
        )

    def _fetch_api_provider_data(self, general: GeneralSummary) -> None:
        authority_service_fetch_api_provider_data(self, general)

    def _apply_authority_serp_analysis(self, general: GeneralSummary, pages: list[PageResult]) -> None:
        authority_service_apply_analysis(self, general, pages)

    def _build_authority_serp_issue_groups(self, general: GeneralSummary, pages: list[PageResult]) -> list[IssueGroup]:
        return authority_service_build_issue_groups(self, general, pages)

    def _build_analytics_issue_groups(self, general: GeneralSummary, pages: list[PageResult]) -> list[IssueGroup]:
        groups: list[IssueGroup] = []
        if self.analytics_errors:
            groups.append(IssueGroup(
                "analytics_integration_errors", "warning", "General", "Analytics", "Analytics / log entegrasyon uyarıları",
                "GA4 veya access log bağlantısı kurulamadığında trafik ve bot davranışı katmanı eksik kalır.",
                "Access log dosya yolunu, GA4 property ID ve OAuth token değerlerini kontrol edin. Log dosyası .gz ise desteklenir.",
                len(self.analytics_errors), ["Kaynak", "Hata"], [{"Kaynak": "Analytics/Logs", "Hata": e} for e in self.analytics_errors[:20]],
                self.analytics_errors[0] if self.analytics_errors else ""
            ))
        if general.access_log_status == "ok":
            bot_error_rows = [{"Path": r.path, "Googlebot": r.googlebot_hits, "4xx": r.status_4xx, "5xx": r.status_5xx, "Son": r.last_googlebot_seen or r.last_seen} for r in self.log_rows if r.googlebot_hits > 0 and (r.status_4xx > 0 or r.status_5xx > 0)]
            if bot_error_rows:
                groups.append(IssueGroup(
                    "log_googlebot_errors", "error", "General", "Analytics", "Googlebot loglarında 4xx/5xx var",
                    "Googlebot'un hata alan URL'leri crawl budget, indexleme ve kalite sinyallerini olumsuz etkileyebilir.",
                    "Logdaki URL'leri canlı kontrol edin; 404 ise doğru 301/canonical, 5xx ise sunucu/uygulama hatası düzeltmesi yapın.",
                    len(bot_error_rows), ["Path", "Googlebot", "4xx", "5xx", "Son"], bot_error_rows[:200], bot_error_rows[0].get("Path", "")
                ))
            unseen_rows = [{"URL": p.final_url or p.url, "Title": p.title or '-', "Inlinks": p.inbound_internal_links, "Depth": p.depth} for p in pages if general.access_log_googlebot_hits > 0 and p.status_code and p.status_code < 400 and int(getattr(p, "log_googlebot_hits", 0) or 0) == 0][:200]
            if unseen_rows:
                groups.append(IssueGroup(
                    "log_crawled_not_seen_by_googlebot", "notice", "SEO", "Discovery", "Crawl edilen ama logda Googlebot görünmeyen sayfalar",
                    "Site crawler'ın bulduğu sayfalar Googlebot loglarında hiç görünmüyorsa iç link, sitemap, crawl budget veya robots/keşif sorunu olabilir.",
                    "Önemli sayfaları sitemap ve iç link yapısında güçlendirin; GSC URL Inspection ile kritik örnekleri doğrulayın.",
                    len(unseen_rows), ["URL", "Title", "Inlinks", "Depth"], unseen_rows, unseen_rows[0].get("URL", "")
                ))
            crawled_paths = {normalize_log_path_no_query(urlparse(p.final_url or p.url).path) for p in pages}
            orphan_bot_rows = [{"Path": r.path, "Googlebot": r.googlebot_hits, "Hits": r.hits, "Son": r.last_googlebot_seen or r.last_seen} for r in self.log_rows if r.googlebot_hits > 0 and normalize_log_path_no_query(r.path) not in crawled_paths and not is_static_log_path(r.path)][:200]
            if orphan_bot_rows:
                groups.append(IssueGroup(
                    "log_orphan_bot_hits", "warning", "SEO", "Discovery", "Googlebot loglarında crawler'ın bulamadığı URL'ler",
                    "Googlebot'un gördüğü fakat mevcut crawl'da keşfedilmeyen URL'ler eski URL, parametre, orphan sayfa veya yönlendirme kalıntısı olabilir.",
                    "Bu yolları sitemap, yönlendirme, canonical ve iç link yapısı açısından inceleyin; gereksiz parametreleri azaltın.",
                    len(orphan_bot_rows), ["Path", "Googlebot", "Hits", "Son"], orphan_bot_rows, orphan_bot_rows[0].get("Path", "")
                ))
        if general.ga4_status == "ok":
            zero_rows = [{"URL": p.final_url or p.url, "Title": p.title or '-', "Inlinks": p.inbound_internal_links, "Depth": p.depth} for p in pages if p.status_code and p.status_code < 400 and float(getattr(p, "ga4_views", 0.0) or 0.0) == 0.0][:200]
            if zero_rows and general.ga4_total_views > 0:
                groups.append(IssueGroup(
                    "ga4_zero_traffic_pages", "notice", "SEO", "Performance", "GA4'te trafik almayan crawl sayfaları",
                    "Crawl edilen sayfaların hiç görüntülenmemesi içerik değerinin, internal linking'in veya index görünürlüğünün zayıf olduğuna işaret edebilir.",
                    "Önemli sayfaları intent, title/meta, iç link ve GSC query eşleşmesi açısından yeniden değerlendirin.",
                    len(zero_rows), ["URL", "Title", "Inlinks", "Depth"], zero_rows, zero_rows[0].get("URL", "")
                ))
            high_problem = [{"URL": p.final_url or p.url, "Views": p.ga4_views, "Status": p.status_code, "Indexable": p.indexable, "Title": p.title or '-'} for p in pages if float(getattr(p, "ga4_views", 0.0) or 0.0) >= 50 and ((p.status_code or 200) >= 400 or p.indexable != "indexable" or not p.title)][:100]
            if high_problem:
                groups.append(IssueGroup(
                    "ga4_high_traffic_problem_pages", "warning", "SEO", "Performance", "Trafik alan ama teknik sorunu olan sayfalar",
                    "Trafik alan sorunlu sayfalar kullanıcı kaybı ve SEO performans kaybı açısından önceliklidir.",
                    "Önce en çok görüntüleme alan sorunlu URL'lerin status/indexability/title/canonical problemlerini düzeltin.",
                    len(high_problem), ["URL", "Views", "Status", "Indexable", "Title"], high_problem, high_problem[0].get("URL", "")
                ))
        return groups

    def run(self):
        self.web_status = "running"
        started_at = datetime.now().isoformat(timespec="seconds")
        try:
            self._log("Tarama başlatıldı.")
            general, pages, links, images = self._crawl()
            if self._stop_requested:
                self.web_status = "stopped"
                self._log("Tarama kullanıcı tarafından iptal edildi.")
                return
            self._progress(70)
            self._postprocess_links(pages, links)
            self._enrich_link_graph(pages, links)
            self._enrich_images(images)
            self._sitewide_checks(general, pages, links, images)
            general.sitemap_valid = bool(self.sitemap_meta.get('valid'))
            general.sitemap_is_index = bool(self.sitemap_meta.get('is_index'))
            general.sitemap_lastmod_invalid = int(self.sitemap_meta.get('invalid_lastmod',0))
            general.sitemap_namespace_ok = bool(self.sitemap_meta.get('namespace_ok', True))
            general.sitemap_warnings = list(self.sitemap_meta.get('warnings', []))
            if self._stop_requested:
                self.web_status = "stopped"
                self._log("Tarama kullanıcı tarafından iptal edildi.")
                return
            if self.psi_api_key or self.crux_api_key:
                self._log("PageSpeed / CrUX analizi yapılıyor.")
            metrics, opportunities = self._fetch_pagespeed(general, general.final_url, pages)
            self._progress(80)
            if self.gsc_access_token:
                self._log("Search Console entegrasyonları kontrol ediliyor.")
            self._apply_gsc_search_analytics(general, pages)
            self._apply_gsc_url_inspection(general, pages)
            self._progress(84)
            self._apply_access_log_analysis(general, pages)
            self._apply_ga4_analytics(general, pages)
            self._apply_security_privacy_summary(general, pages)
            self._apply_authority_serp_analysis(general, pages)
            self._progress(86)
            groups = self._build_issue_groups(general, pages, links, images, metrics, opportunities)
            groups.extend(self._build_analytics_issue_groups(general, pages))
            groups.extend(self._build_authority_serp_issue_groups(general, pages))
            if self._stop_requested:
                self.web_status = "stopped"
                self._log("Tarama kullanıcı tarafından iptal edildi.")
                return
            if self.llm_provider != "off" and self.llm_mode != "off":
                self._log("LLM / AI analizi kontrol ediliyor.")
            # Eski sayfa bazlı güven denetimi yalnızca legacy modlarda çalışır.
            # Yeni provider/model seçimi için genel AI çıktısı snapshot oluşturulduktan sonra
            # llm_client.attach_ai_analysis_to_snapshot() ile report["ai_analysis"] alanına eklenir.
            if self.llm_provider != "off" and self.llm_mode in {"trust", "deep"}:
                llm_groups, llm_summary = self._run_llm_trust_audit(pages)
                groups.extend([g for g in llm_groups if g])
            else:
                llm_summary = {
                    "enabled": self.llm_provider != "off" and self.llm_mode != "off",
                    "mode": self.llm_mode,
                    "provider": self.llm_provider,
                    "model": self.llm_model,
                    "pages_checked": 0,
                    "cache_hits": 0,
                    "errors": [],
                    "note": "Yeni AI çıktısı report.ai_analysis alanında üretilir.",
                }
            groups = [apply_policy_to_issue_group(group) for group in filter_issue_groups(groups)]
            self._progress(90)
            report = self._score(groups, metrics, len(pages))
            report["llm_trust_analysis"] = llm_summary
            report["control_run_state"] = filter_control_run_state(build_control_run_state(self, general, pages, metrics, groups, llm_summary))
            report["report_workflow"] = self._build_report_workflow(general, pages, groups, metrics, opportunities)
            report["history_compare"] = self._compare_with_previous(general.final_url, groups, general)
            snapshot = AuditSnapshot(
                domain=general.final_url,
                started_at=started_at,
                finished_at=datetime.now().isoformat(timespec="seconds"),
                settings={
                    "project_id": self.project_id,
                    "profile_id": self.profile_id,
                    "project_name": self.project_name,
                    "start_url": self.start_url,
                    "max_pages": self.max_pages,
                    "respect_robots": self.respect_robots,
                    "include_subdomains": self.include_subdomains,
                    "scope_mode": self.scope_mode,
                    "scope_value": self.scope_value,
                    "crawl_mode": self.crawl_mode,
                    "crawl_delay_ms": int(self.crawl_delay * 1000),
                    "render_mode": self.render_mode,
                    "render_max_pages": self.render_max_pages,
                    "render_wait_ms": self.render_wait_ms,
                    "render_timeout_ms": self.render_timeout_ms,
                    "accessibility_mode": self.accessibility_mode,
                    "analytics_mode": self.analytics_mode,
                    "security_privacy_mode": self.security_privacy_mode,
                    "access_log_path": self.access_log_path,
                    "access_log_max_lines": self.access_log_max_lines,
                    "ga4_property_id": self.ga4_property_id,
                    "ga4_days": self.ga4_days,
                    "ga4_access_token": "Bağlı" if self.ga4_access_token else "Yok",
                    "authority_serp_mode": self.authority_serp_mode,
                    "backlink_provider": self.backlink_provider,
                    "backlink_csv_path": self.backlink_csv_path,
                    "backlink_api_key": "Bağlı" if self.backlink_api_key else "Yok",
                    "serp_provider": self.serp_provider,
                    "serp_csv_path": self.serp_csv_path,
                    "serp_api_key": "Bağlı" if self.serp_api_key else "Yok",
                    "serp_country": self.serp_country,
                    "serp_device": self.serp_device,
                    "serp_engine": self.serp_engine,
                    "serp_max_keywords": self.serp_max_keywords,
                    "psi_strategy": self.psi_strategy,
                    "psi_categories": ",".join(self.psi_categories),
                    "psi_api_key": "Bağlı" if self.psi_api_key else "Yok",
                    "crux_scope": self.crux_scope,
                    "crux_form_factor": self.crux_form_factor,
                    "crux_api_key": "Bağlı" if self.crux_api_key else "Yok",
                    "gsc_site_url": self.gsc_site_url,
                    "gsc_days": self.gsc_days,
                    "gsc_access_token": "Bağlı" if self.gsc_access_token else "Yok",
                    "gsc_url_inspection_enabled": self.gsc_url_inspection_enabled,
                    "gsc_inspection_max_pages": self.gsc_inspection_max_pages,
                    "target_keywords": ", ".join(self.target_keywords),
                    "llm_provider": self.llm_provider,
                    "llm_model": self.llm_model,
                    "llm_mode": self.llm_mode,
                    "llm_use_search": self.llm_use_search,
                    "llm_max_pages": self.llm_max_pages,
                    "llm_use_cache": self.llm_use_cache,
                    "llm_max_output_tokens": self.llm_max_output_tokens,
                    "llm_api_key": "Bağlı" if self.llm_api_key else "Yok",
                },
                general=asdict(general),
                pages=[asdict(p) for p in pages],
                links=[asdict(l) for l in links],
                images=[asdict(i) for i in images],
                pagespeed_metrics=[asdict(m) for m in metrics],
                pagespeed_opportunities=[asdict(o) for o in opportunities],
                issue_groups=[asdict(g) for g in groups],
                report=report,
                index_checks=self._build_index_checks(general.final_url),
                log_rows=[asdict(r) for r in self.log_rows],
                analytics_rows=[asdict(r) for r in self.analytics_rows],
                backlink_rows=[asdict(r) for r in self.backlink_rows],
                serp_rows=[asdict(r) for r in self.serp_rows],
            )
            attach_ai_analysis_to_snapshot(self, snapshot)
            try:
                project_data = get_project(self.project_id) if self.project_id else None
                stage13 = build_stage13_report(snapshot, project_data)
                snapshot.report["segment_explorer"] = stage13.get("segment_explorer", {})
                snapshot.report["page_explorer"] = stage13.get("page_explorer", {})
                snapshot.report["crawl_comparison_v2"] = stage13.get("crawl_comparison_v2", {})
                snapshot.report["history_files"] = stage13.get("history_files", [])
            except Exception as exc:
                snapshot.report["segment_explorer_error"] = str(exc)
            snapshot.report["history_recent_runs"] = self._load_recent_history(general.final_url)
            self._save_snapshot(snapshot)
            self._progress(100)
            self.web_result = snapshot
            self.web_status = "done"
            self._log("Tarama tamamlandı.")

        except Exception as exc:
            self.web_status = "error"
            self.web_error = str(exc) + "\n\n" + traceback.format_exc()
            try:
                crash = record_crash(BASE_DIR, exc, {
                    "scope": "audit_worker",
                    "start_url": getattr(self, "start_url", ""),
                    "domain": getattr(self, "domain", ""),
                    "project_id": getattr(self, "project_id", ""),
                    "crawl_stats": self._stats_payload() if hasattr(self, "_stats_payload") else {},
                    "logs": getattr(self, "web_logs", [])[-80:],
                }, tb=traceback.format_exc())
                self._log(f"Crash raporu oluşturuldu: {crash.get('crash_id')}")
            except Exception as crash_exc:
                self._log(f"Crash raporu oluşturulamadı: {crash_exc}")
            self._log(f"Hata: {exc}")

        finally:
            self.finished_at_ts = time.time()
            # Stage 52: persist the terminal state directly from the
            # worker. Without this, a run that nobody polls for status
            # would never be mirrored to SQLite and would be lost on
            # restart. We do it best-effort — the persistence layer must
            # not affect crawl correctness.
            try:
                snapshot_to_save = asdict(self.web_result) if self.web_result else None
                JOB_STORE.upsert(
                    job_id=getattr(self, "_job_id", "") or "",
                    status=self.web_status or "unknown",
                    progress=self.web_progress or 0,
                    finished_at=self.finished_at_ts,
                    error=(self.web_error or "")[:2000] if self.web_error else None,
                    domain=self.start_url or "",
                    project_id=getattr(self, "project_id", "") or "",
                    snapshot=snapshot_to_save,
                    logs_tail=self.web_logs[-40:] if self.web_logs else None,
                )
            except Exception as _persist_exc:
                try:
                    LOGGER.warning("JobStore terminal persist failed: %s", _persist_exc)
                except Exception:
                    pass
