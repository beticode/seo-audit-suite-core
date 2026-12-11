from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

@dataclass
class GeneralSummary:
    site_access: str = "-"
    final_url: str = "-"
    robots_txt: str = "-"
    sitemap_status: str = "-"
    sitemap_url_count: int = 0
    crawl_url_count: int = 0
    image_count: int = 0
    html_page_count: int = 0
    https_ok: str = "-"
    start_protocol: str = "-"
    robots_url: str = ""
    sitemap_urls: list[str] = field(default_factory=list)
    sitemap_valid: bool = False
    sitemap_is_index: bool = False
    sitemap_lastmod_invalid: int = 0
    sitemap_namespace_ok: bool = True
    sitemap_warnings: list[str] = field(default_factory=list)
    www_redirect_ok: Optional[bool] = None
    trailing_slash_ok: Optional[bool] = None
    crawl_mode: str = "hybrid"
    crawl_queue_peak: int = 0
    crawl_discovered_count: int = 0
    crawl_processed_count: int = 0
    crawl_skipped_robots: int = 0
    crawl_skipped_unsafe: int = 0
    crawl_fetch_errors: int = 0
    crawl_timeouts: int = 0
    crawl_dns_errors: int = 0
    crawl_ssl_errors: int = 0
    crawl_connection_errors: int = 0
    crawl_too_many_redirects: int = 0
    crawl_max_pages_reached: bool = False
    crawl_stopped_by_user: bool = False
    render_mode: str = "off"
    render_enabled: bool = False
    render_available: bool = False
    render_engine: str = "playwright-chromium"
    render_error: str = ""
    render_pages_requested: int = 0
    render_pages_success: int = 0
    render_pages_failed: int = 0
    render_pages_skipped_limit: int = 0
    render_total_ms: int = 0
    render_changed_title_count: int = 0
    render_changed_meta_count: int = 0
    render_changed_h1_count: int = 0
    render_changed_canonical_count: int = 0
    render_changed_robots_count: int = 0
    render_changed_text_count: int = 0
    render_extra_links_total: int = 0
    render_extra_images_total: int = 0
    psi_enabled: bool = False
    psi_strategy: str = "mobile"
    psi_categories: str = "performance"
    psi_success: bool = False
    psi_error: str = ""
    psi_performance_score: Optional[int] = None
    psi_accessibility_score: Optional[int] = None
    psi_best_practices_score: Optional[int] = None
    psi_seo_score: Optional[int] = None
    # Stage 51: PSI largest-contentful-paint-element details. Lighthouse
    # reports which DOM node became the LCP for the audited URL. SEO/perf
    # teams need this to know whether to optimize a hero image, a heading,
    # a video poster, or some unexpected late-loading element.
    psi_lcp_element_selector: str = ""
    psi_lcp_element_node_label: str = ""
    psi_lcp_element_snippet: str = ""
    psi_lcp_element_type: str = ""
    crux_enabled: bool = False
    crux_status: str = "not_run"
    crux_scope: str = "url"
    crux_form_factor: str = "ALL"
    crux_origin: str = ""
    crux_error: str = ""
    gsc_enabled: bool = False
    gsc_site_url: str = ""
    gsc_search_analytics_status: str = "not_run"
    gsc_search_analytics_rows: int = 0
    gsc_search_analytics_error: str = ""
    gsc_total_clicks: float = 0.0
    gsc_total_impressions: float = 0.0
    gsc_avg_ctr: float = 0.0
    gsc_avg_position: float = 0.0
    gsc_url_inspection_enabled: bool = False
    gsc_url_inspection_status: str = "not_run"
    gsc_url_inspection_checked: int = 0
    gsc_url_inspection_errors: int = 0
    gsc_url_inspection_error: str = ""
    accessibility_mode: str = "static"
    accessibility_enabled: bool = True
    accessibility_pages_checked: int = 0
    accessibility_rendered_pages_checked: int = 0
    accessibility_avg_score: int = 0
    accessibility_pages_with_errors: int = 0
    accessibility_pages_with_warnings: int = 0
    accessibility_total_errors: int = 0
    accessibility_total_warnings: int = 0
    accessibility_total_notices: int = 0
    accessibility_low_contrast_total: int = 0
    accessibility_tap_target_total: int = 0
    analytics_mode: str = "off"
    ga4_enabled: bool = False
    ga4_property_id: str = ""
    ga4_days: int = 28
    ga4_status: str = "not_run"
    ga4_error: str = ""
    ga4_rows: int = 0
    ga4_total_views: float = 0.0
    ga4_total_users: float = 0.0
    ga4_total_sessions: float = 0.0
    access_log_enabled: bool = False
    access_log_status: str = "not_run"
    access_log_path: str = ""
    access_log_error: str = ""
    access_log_lines_parsed: int = 0
    access_log_rows: int = 0
    access_log_total_hits: int = 0
    access_log_googlebot_hits: int = 0
    access_log_searchbot_hits: int = 0
    access_log_human_hits: int = 0
    access_log_4xx_hits: int = 0
    access_log_5xx_hits: int = 0
    access_log_orphan_bot_paths: int = 0
    access_log_crawled_pages_not_seen_by_googlebot: int = 0
    access_log_top_bot: str = ""
    security_privacy_mode: str = "full"
    security_privacy_enabled: bool = True
    security_privacy_pages_checked: int = 0
    security_privacy_avg_score: int = 0
    security_privacy_pages_with_risk: int = 0
    security_missing_headers_total: int = 0
    security_weak_csp_pages: int = 0
    security_cookie_risk_pages: int = 0
    security_external_sri_missing_total: int = 0
    privacy_tracker_pages: int = 0
    privacy_tracker_total: int = 0
    privacy_analytics_without_consent_pages: int = 0
    privacy_consent_pages: int = 0
    privacy_policy_pages: int = 0
    privacy_cookie_policy_pages: int = 0
    # Stage 08 authority / SERP / rank fields
    authority_serp_mode: str = "off"
    authority_serp_enabled: bool = False
    backlink_provider: str = "off"
    serp_provider: str = "off"
    backlink_status: str = "not_run"
    backlink_error: str = ""
    backlink_rows: int = 0
    backlink_total_links: int = 0
    backlink_referring_domains: int = 0
    backlink_follow_links: int = 0
    backlink_nofollow_links: int = 0
    backlink_lost_links: int = 0
    backlink_avg_authority: float = 0.0
    backlink_pages_with_data: int = 0
    backlink_orphan_pages: int = 0
    serp_status: str = "not_run"
    serp_error: str = ""
    serp_rows: int = 0
    serp_keywords_checked: int = 0
    serp_top3_count: int = 0
    serp_top10_count: int = 0
    serp_top100_count: int = 0
    serp_avg_position: float = 0.0
    serp_no_rank_keywords: int = 0
    serp_cannibalized_keywords: int = 0


@dataclass
class PageResult:
    url: str
    final_url: str
    status_code: Optional[int]
    content_type: str
    depth: int
    title: str = ""
    title_length: int = 0
    meta_description: str = ""
    meta_description_length: int = 0
    title_keyword_hits: int = 0
    meta_keyword_hits: int = 0
    h1_count: int = 0
    h2_count: int = 0
    h3_count: int = 0
    h4_count: int = 0
    h5_count: int = 0
    h6_count: int = 0
    first_h1: str = ""
    first_h2: str = ""
    heading_hierarchy_ok: bool = True
    canonical: str = ""
    canonical_count: int = 0
    multiple_canonical: bool = False
    robots_meta: str = ""
    x_robots_tag: str = ""
    noarchive_directive: bool = False
    nosnippet_directive: bool = False
    noimageindex_directive: bool = False
    unavailable_after_directive: bool = False
    indexable: str = "unknown"
    is_https: bool = False
    redirect_count: int = 0
    protocol: str = "-"
    internal_links: int = 0
    external_links: int = 0
    links_ratio: str = "-"
    image_count: int = 0
    breadcrumb_found: bool = False
    breadcrumb_schema_found: bool = False
    header_found: bool = False
    nav_found: bool = False
    main_found: bool = False
    article_found: bool = False
    section_found: bool = False
    footer_found: bool = False
    aside_found: bool = False
    semantic_html_score: int = 0
    viewport_found: bool = False
    charset_found: bool = False
    favicon_found: bool = False
    og_found: bool = False
    twitter_found: bool = False
    social_meta_count: int = 0
    theme_color_found: bool = False
    hreflang_count: int = 0
    content_language: str = ""
    lang_attr: str = ""
    invalid_hreflang_count: int = 0
    x_default_found: bool = False
    multilingual_url: bool = False
    images_missing_alt: int = 0
    empty_alt_images: int = 0
    images_without_srcset: int = 0
    images_missing_dimensions: int = 0
    lazy_images: int = 0
    eager_images: int = 0
    modern_images: int = 0
    responsive_images: int = 0
    picture_source_used: bool = False
    preload_found: bool = False
    image_preload_count: int = 0
    fetchpriority_high: bool = False
    preconnect_count: int = 0
    dns_prefetch_count: int = 0
    nofollow_links: int = 0
    rel_home_count: int = 0
    rel_alternate_count: int = 0
    rel_noopener_count: int = 0
    rel_noreferrer_count: int = 0
    schema_jsonld_count: int = 0
    schema_microdata_count: int = 0
    schema_types: str = ""
    aria_count: int = 0
    role_count: int = 0
    skip_link_found: bool = False
    cookie_consent_found: bool = False
    html_size_kb: float = 0.0
    load_time_ms: Optional[int] = None
    stylesheet_count: int = 0
    script_file_count: int = 0
    blocking_script_count: int = 0
    defer_script_count: int = 0
    async_script_count: int = 0
    font_file_count: int = 0
    font_preload_count: int = 0
    font_woff2_count: int = 0
    manifest_found: bool = False
    service_worker_found: bool = False
    maskable_icon_found: bool = False
    mixed_content_count: int = 0
    mixed_content_urls: str = ""
    third_party_domains_count: int = 0
    third_party_domains: str = ""
    cache_control: str = ""
    etag: str = ""
    expires_header: str = ""
    vary_header: str = ""
    immutable_cache: bool = False
    content_encoding: str = ""
    compression_enabled: bool = False
    keep_alive: bool = False
    hsts_found: bool = False
    csp_found: bool = False
    x_content_type_options_found: bool = False
    permissions_policy_found: bool = False
    x_frame_options_found: bool = False
    referrer_policy_found: bool = False
    dom_nodes: int = 0
    dom_depth: int = 0
    dom_width: int = 0
    estimated_request_count: int = 0
    http_version: str = ""
    redirect_chain: str = ""
    redirect_chain_hops: int = 0
    last_modified: str = ""
    last_modified_age_days: Optional[int] = None
    base_path_url: str = ""
    url_length: int = 0
    path_depth: int = 0
    query_param_count: int = 0
    has_tracking_params: bool = False
    parameter_keys: str = ""
    parameter_variant_count: int = 0
    word_count_total: int = 0
    word_count_main: int = 0
    unique_word_count: int = 0
    sentence_count: int = 0
    avg_words_per_sentence: float = 0.0
    avg_word_length: float = 0.0
    readability_score: Optional[float] = None
    readability_label: str = ""
    text_to_html_ratio: float = 0.0
    thin_content_level: str = ""
    page_type: str = "generic"
    page_type_confidence: float = 0.0
    content_word_floor: int = 0
    low_content_signal: bool = False
    repetition_risk_score: int = 0
    repetition_reasons: str = ""
    repeated_phrase: str = ""
    soft_404_likely: bool = False
    soft_404_reason: str = ""
    inbound_internal_links: int = 0
    unique_inbound_internal_links: int = 0
    unique_outbound_internal_links: int = 0
    content_internal_links: int = 0
    nav_internal_links: int = 0
    footer_internal_links: int = 0
    header_internal_links: int = 0
    aside_internal_links: int = 0
    other_internal_links: int = 0
    generic_image_filenames: int = 0
    video_embed_found: bool = False
    video_schema_found: bool = False
    text_snippet: str = ""
    notes: str = ""
    crawl_status: str = "fetched"
    crawl_error_type: str = ""
    crawl_error_detail: str = ""
    crawl_fetch_ms: Optional[int] = None
    crawl_source: str = "link"
    render_status: str = "not_run"
    render_error: str = ""
    render_ms: Optional[int] = None
    render_dom_nodes: int = 0
    raw_title: str = ""
    rendered_title: str = ""
    render_title_changed: bool = False
    render_meta_description_changed: bool = False
    render_h1_changed: bool = False
    render_canonical_changed: bool = False
    render_robots_changed: bool = False
    render_body_changed_likely: bool = False
    render_text_word_delta: int = 0
    render_text_word_delta_pct: float = 0.0
    render_links_delta: int = 0
    render_images_delta: int = 0
    render_schema_delta: int = 0
    render_extra_internal_links: int = 0
    render_extra_external_links: int = 0
    render_extra_image_count: int = 0
    render_extra_internal_link_sample: str = ""
    rendered_text_snippet: str = ""
    gsc_clicks: float = 0.0
    gsc_impressions: float = 0.0
    gsc_ctr: float = 0.0
    gsc_position: float = 0.0
    gsc_inspection_status: str = "not_run"
    gsc_verdict: str = ""
    gsc_coverage_state: str = ""
    gsc_indexing_state: str = ""
    gsc_page_fetch_state: str = ""
    gsc_robots_txt_state: str = ""
    gsc_last_crawl_time: str = ""
    gsc_user_canonical: str = ""
    gsc_google_canonical: str = ""
    gsc_mobile_usability_verdict: str = ""
    gsc_rich_results_verdict: str = ""
    gsc_referring_urls_count: int = 0
    gsc_inspection_error: str = ""
    title_pixel_width: int = 0
    meta_pixel_width: int = 0
    serp_title_preview: str = ""
    serp_meta_preview: str = ""
    title_too_short: bool = False
    title_too_long: bool = False
    meta_too_short: bool = False
    meta_too_long: bool = False
    h1_title_similarity: float = 0.0
    title_content_similarity: float = 0.0
    keyword_density_pct: float = 0.0
    keyword_stuffing_risk: bool = False
    uppercase_url: bool = False
    turkish_chars_in_url: bool = False
    url_encoding_issue: bool = False
    url_encoding_reason: str = ""
    pagination_next: str = ""
    pagination_prev: str = ""
    has_pagination: bool = False
    non_self_canonical: bool = False
    canonical_target_status: Optional[int] = None
    canonical_target_url: str = ""
    canonical_target_noindex: bool = False
    canonical_cycle: bool = False
    hreflang_urls: str = ""
    hreflang_self_missing: bool = False
    hreflang_reciprocal_issues: int = 0
    hreflang_uncovered_targets: int = 0  # Stage 51: targets outside crawl scope
    schema_required_missing_count: int = 0
    schema_required_missing_fields: str = ""
    faq_schema_invalid: bool = False
    howto_schema_invalid: bool = False
    publish_date: str = ""
    publish_age_days: Optional[int] = None
    author_meta: str = ""
    author_meta_found: bool = False
    publish_meta_found: bool = False
    low_contrast_flags: int = 0
    # Stage 55: rendered contrast findings (Playwright getComputedStyle).
    # Unlike low_contrast_flags which is a count, these come from the
    # rendered DOM with parent-background resolution and WCAG-aware
    # thresholds, so they're trustworthy enough to surface as an issue.
    rendered_contrast_aa_fail_count: int = 0
    rendered_contrast_aaa_fail_count: int = 0
    rendered_contrast_findings_json: str = ""
    form_inputs: int = 0
    form_label_issues: int = 0
    insecure_form_actions: int = 0
    table_count: int = 0
    tables_missing_headers: int = 0
    accessibility_mode: str = "static"
    accessibility_score: int = 100
    accessibility_error_count: int = 0
    accessibility_warning_count: int = 0
    accessibility_notice_count: int = 0
    accessibility_source: str = "raw"
    a11y_duplicate_ids: int = 0
    a11y_missing_lang: bool = False
    a11y_missing_main: bool = False
    a11y_multiple_main: bool = False
    a11y_heading_skip_count: int = 0
    a11y_empty_links: int = 0
    a11y_buttons_missing_name: int = 0
    a11y_inputs_missing_name: int = 0
    a11y_iframes_missing_title: int = 0
    a11y_aria_reference_issues: int = 0
    a11y_tables_missing_caption: int = 0
    a11y_tap_target_issues: int = 0
    a11y_focusable_hidden: int = 0
    a11y_issue_summary: str = ""
    lorem_ipsum_found: bool = False
    placeholder_content_found: bool = False
    image_only_page: bool = False
    js_heavy_empty_body: bool = False
    near_duplicate_urls: str = ""
    # Source / accuracy / E-E-A-T content trust fields
    source_section_found: bool = False
    citation_count: int = 0
    external_source_links: int = 0
    official_source_links: int = 0
    academic_source_links: int = 0
    weak_source_links: int = 0
    citation_without_sources: bool = False
    sources_without_citation: bool = False
    source_quality_score: int = 0
    first_paragraph_words: int = 0
    first_paragraph_weak: bool = False
    first_paragraph_preview: str = ""
    ymyl_risk: bool = False
    author_profile_link_found: bool = False
    about_link_found: bool = False
    contact_link_found: bool = False
    privacy_link_found: bool = False
    trust_signals_count: int = 0
    eeat_score: int = 0
    # Joomla / VF theme quality fields
    joomla_detected: bool = False
    article_body_h1_count: int = 0
    manual_toc_in_body: bool = False
    manual_source_heading_in_body: bool = False
    manual_schema_in_body: bool = False
    hero_image_in_body: bool = False
    inline_style_count: int = 0
    vf_component_count: int = 0
    vf_alert_count: int = 0
    vf_alert_accessibility_issues: int = 0
    vf_icon_manual_markup_count: int = 0
    faq_auto_count: int = 0
    faq_auto_question_count: int = 0
    faq_auto_malformed: bool = False
    source01_count: int = 0
    tables_missing_source01: int = 0
    tables_missing_data_label: int = 0
    joomla_vf_score: int = 0
    # Optional LLM trust audit context. Truncated text is stored for transparency/cache; API keys are never stored.
    llm_text_excerpt: str = ""
    detected_source_urls: str = ""
    # Stage 06 analytics / log fields
    ga4_views: float = 0.0
    ga4_users: float = 0.0
    ga4_sessions: float = 0.0
    ga4_engagement_rate: float = 0.0
    ga4_avg_session_duration: float = 0.0
    log_hits: int = 0
    log_googlebot_hits: int = 0
    log_searchbot_hits: int = 0
    log_human_hits: int = 0
    log_4xx_hits: int = 0
    log_5xx_hits: int = 0
    log_last_seen: str = ""
    log_last_googlebot_seen: str = ""
    log_top_user_agent: str = ""
    # Stage 07 Security / Privacy / Consent fields
    security_privacy_mode: str = "full"
    security_header_score: int = 100
    security_missing_header_count: int = 0
    security_missing_headers: str = ""
    server_header: str = ""
    powered_by_header: str = ""
    server_exposed: bool = False
    powered_by_exposed: bool = False
    hsts_max_age: int = 0
    hsts_include_subdomains: bool = False
    hsts_preload: bool = False
    hsts_too_short: bool = False
    csp_header: str = ""
    csp_meta_found: bool = False
    csp_report_only_found: bool = False
    csp_unsafe_inline: bool = False
    csp_unsafe_eval: bool = False
    csp_missing_default_src: bool = False
    csp_missing_frame_ancestors: bool = False
    csp_missing_object_src: bool = False
    referrer_policy_weak: bool = False
    permissions_policy_weak: bool = False
    cors_permissive: bool = False
    cors_allow_origin: str = ""
    cors_allow_credentials: str = ""
    set_cookie_count: int = 0
    cookies_secure_missing: int = 0
    cookies_httponly_missing: int = 0
    cookies_samesite_missing: int = 0
    external_script_count: int = 0
    external_scripts_without_sri: int = 0
    external_stylesheet_count: int = 0
    external_stylesheets_without_sri: int = 0
    sri_script_count: int = 0
    sri_stylesheet_count: int = 0
    tracker_script_count: int = 0
    tracker_domains: str = ""
    consent_manager_detected: bool = False
    consent_mode_v2_detected: bool = False
    analytics_without_consent_risk: bool = False
    cookie_policy_link_found: bool = False
    terms_link_found: bool = False
    privacy_contact_risk: bool = False
    security_privacy_summary: str = ""
    # Stage 08 authority / SERP / rank fields
    backlink_count: int = 0
    referring_domains: int = 0
    backlink_authority_avg: float = 0.0
    backlink_follow_count: int = 0
    backlink_nofollow_count: int = 0
    backlink_lost_count: int = 0
    backlink_anchor_sample: str = ""
    serp_keyword_count: int = 0
    serp_best_position: int = 0
    serp_avg_position: float = 0.0
    serp_top_keyword: str = ""
    serp_search_volume_total: int = 0
    serp_cannibalization_risk: bool = False


@dataclass
class LinkRow:
    source_url: str
    target_url: str
    type: str
    text: str
    scope: str
    nofollow: bool
    broken: str = "Unknown"
    status_code: Optional[int] = None
    depth: int = 0
    position: str = "other"
    anchor_word_count: int = 0
    generic_anchor: bool = False
    redirected: bool = False
    final_target_url: str = ""
    redirect_hops: int = 0


@dataclass
class ImageRow:
    page_url: str
    src: str
    alt: str
    width: str
    height: str
    format: str
    loading: str
    fetchpriority: str
    has_srcset: bool
    missing_alt: bool
    missing_dimensions: bool
    empty_alt: bool = False
    alt_classification: str = "unknown"
    alt_review_needed: bool = False
    alt_reason: str = ""
    srcset_applicable: bool = True
    srcset_reason: str = ""
    size_kb: str = ""
    is_svg: bool = False
    filename: str = ""
    seo_friendly_filename: bool = True
    filename_reason: str = ""
    broken: str = "Unknown"
    status_code: Optional[int] = None


@dataclass
class LogAnalysisRow:
    path: str
    url: str
    hits: int = 0
    googlebot_hits: int = 0
    searchbot_hits: int = 0
    human_hits: int = 0
    status_2xx: int = 0
    status_3xx: int = 0
    status_4xx: int = 0
    status_5xx: int = 0
    last_seen: str = ""
    last_googlebot_seen: str = ""
    top_bot: str = ""
    top_user_agent: str = ""
    methods: str = ""


@dataclass
class AnalyticsRow:
    path: str
    url: str
    views: float = 0.0
    users: float = 0.0
    sessions: float = 0.0
    engagement_rate: float = 0.0
    avg_session_duration: float = 0.0


@dataclass
class BacklinkRow:
    source_url: str
    target_url: str
    source_domain: str = ""
    target_path: str = ""
    anchor: str = ""
    follow: bool = True
    status: str = "active"
    authority: float = 0.0
    first_seen: str = ""
    last_seen: str = ""
    provider: str = "csv"


@dataclass
class SerpRankRow:
    keyword: str
    url: str
    position: int = 0
    search_volume: int = 0
    engine: str = "google"
    country: str = "tr"
    device: str = "desktop"
    date: str = ""
    provider: str = "csv"


@dataclass
class PagespeedMetric:
    name: str
    value: str
    status: str
    source: str
    detail: str = ""
    group: str = "General"


@dataclass
class PagespeedOpportunity:
    key: str
    title: str
    savings: str
    status: str
    description: str
    group: str = "General"


@dataclass
class IssueGroup:
    code: str
    severity: str
    category: str
    section: str
    title: str
    why_it_matters: str
    how_to_fix: str
    count: int
    columns: list[str]
    rows: list[dict[str, Any]]
    sample_value: str = ""
    # Core 1.3 policy metadata. severity is kept for backward compatibility;
    # result_type is the authoritative user-facing classification.
    result_type: str = "information"
    revised_severity: str = "information"
    score_family: str = "technical_seo"
    score_weight: float = 0.0
    evidence_type: str = "deterministic"
    policy_action: str = ""


@dataclass
class AuditSnapshot:
    domain: str
    started_at: str
    finished_at: str
    settings: dict[str, Any]
    general: dict[str, Any]
    pages: list[dict[str, Any]]
    links: list[dict[str, Any]] = field(default_factory=list)
    images: list[dict[str, Any]] = field(default_factory=list)
    pagespeed_metrics: list[dict[str, Any]] = field(default_factory=list)
    pagespeed_opportunities: list[dict[str, Any]] = field(default_factory=list)
    issue_groups: list[dict[str, Any]] = field(default_factory=list)
    report: dict[str, Any] = field(default_factory=dict)
    index_checks: list[dict[str, Any]] = field(default_factory=list)
    log_rows: list[dict[str, Any]] = field(default_factory=list)
    analytics_rows: list[dict[str, Any]] = field(default_factory=list)
    backlink_rows: list[dict[str, Any]] = field(default_factory=list)
    serp_rows: list[dict[str, Any]] = field(default_factory=list)
