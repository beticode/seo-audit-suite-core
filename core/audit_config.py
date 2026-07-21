from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional


@dataclass(slots=True)
class AuditConfig:
    """Typed configuration object for a single audit run.

    Stage 50 keeps the existing AuditWorker execution behavior, but moves the
    long constructor argument list into this dataclass so routes and batch flows
    can pass one stable object instead of dozens of loosely typed parameters.
    """

    start_url: str
    max_pages: int = 100
    respect_robots: bool = True
    include_subdomains: bool = False
    scope_mode: str = "all"
    scope_value: str = ""
    psi_strategy: str = "mobile"
    psi_api_key: str = ""
    psi_categories: Any = None
    crux_api_key: str = ""
    crux_scope: str = "url"
    crux_form_factor: str = "ALL"
    gsc_access_token: str = ""
    gsc_site_url: str = ""
    gsc_days: int = 28
    gsc_url_inspection_enabled: bool = False
    gsc_inspection_max_pages: int = 5
    target_keywords: str = ""
    crawl_mode: str = "hybrid"
    crawl_delay: float = 0.35
    render_mode: str = "off"
    render_max_pages: int = 10
    render_wait_ms: int = 800
    render_timeout_ms: int = 15000
    accessibility_mode: str = "static"
    analytics_mode: str = "off"
    security_privacy_mode: str = "off"
    access_log_path: str = ""
    access_log_max_lines: int = 200000
    ga4_access_token: str = ""
    ga4_property_id: str = ""
    ga4_days: int = 28
    authority_serp_mode: str = "off"
    backlink_provider: str = "off"
    backlink_csv_path: str = ""
    backlink_api_key: str = ""
    backlink_custom_endpoint: str = ""
    serp_provider: str = "off"
    serp_csv_path: str = ""
    serp_api_key: str = ""
    serp_custom_endpoint: str = ""
    serp_country: str = "tr"
    serp_device: str = "desktop"
    serp_engine: str = "google"
    serp_max_keywords: int = 25
    llm_mode: str = "off"
    llm_provider: str = "off"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_use_search: bool = False
    llm_max_pages: int = 3
    llm_use_cache: bool = True
    llm_max_output_tokens: Optional[int] = None
    project_id: str = ""
    profile_id: str = ""
    project_name: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dict for diagnostics, tests, and future persistence."""
        return asdict(self)
