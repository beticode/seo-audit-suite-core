from __future__ import annotations

"""Hard edition policy for the separately distributed Core package.

The policy is enforced in three places:
1. Incoming audit payloads are normalised and disallowed integrations are erased.
2. AuditWorker attributes are cleared again after environment fallbacks are read.
3. Issue groups and control-run-state output are filtered to this edition.
"""

from typing import Any, Iterable

EDITION = 'core'
EDITION_NAME = 'SEO Audit Core'
ALLOWED_CONTROL_CODES = frozenset(['missing_title', 'duplicate_title', 'missing_meta', 'duplicate_meta', 'missing_h1', 'multiple_h1', 'heading_hierarchy', 'missing_viewport', 'missing_charset', 'missing_favicon', 'missing_og', 'missing_twitter', 'missing_canonical', 'noindex_pages', 'https_off', 'missing_hreflang', 'missing_schema', 'missing_alt', 'missing_img_dimensions', 'deep_pages', 'broken_internal_links', 'nofollow_internal', 'missing_breadcrumb', 'missing_skip', 'low_aria', 'cookie_consent', 'mixed_content', 'cache_headers', 'compression_off', 'thin_content', 'hard_readability', 'soft_404', 'orphan_pages', 'low_inlink_equity', 'parameter_duplication', 'redirect_chains', 'anchor_distribution', 'link_position_imbalance', 'freshness_last_modified', 'image_filename_seo', 'video_schema_missing', 'title_too_short', 'title_too_long', 'meta_too_short', 'meta_too_long', 'duplicate_h1', 'title_h1_mismatch', 'title_content_mismatch', 'keyword_stuffing_risk', 'missing_lang_attr', 'invalid_hreflang', 'hreflang_self_missing', 'hreflang_reciprocal', 'hreflang_xdefault_missing', 'multiple_canonical', 'cross_canonical', 'canonical_target_non_200', 'canonical_target_noindex', 'canonical_cycle', 'sitemap_noindex', 'sitemap_redirects', 'sitemap_broken_urls', 'client_error_pages', 'server_error_pages', 'long_urls', 'deep_path_urls', 'uppercase_urls', 'non_ascii_urls', 'tracking_params', 'schema_required_missing', 'faq_schema_invalid', 'howto_schema_invalid', 'breadcrumb_schema_missing', 'missing_theme_color', 'missing_hsts', 'missing_csp', 'missing_x_frame_options', 'missing_x_content_type_options', 'missing_referrer_policy', 'missing_permissions_policy', 'insecure_form_actions', 'form_label_issues', 'table_header_missing', 'missing_main_landmark', 'low_semantic_html', 'placeholder_content', 'image_only_pages', 'js_heavy_empty_body', 'empty_alt_images', 'missing_image_srcset', 'legacy_image_formats', 'broken_images', 'publish_date_missing', 'stale_publish_age', 'site_access', 'security_headers_missing', 'security_csp_weak', 'security_external_sri_missing', 'privacy_policy_signals_missing', 'crawl_fetch_errors', 'crawl_robots_skipped', 'crawl_unsafe_skipped', 'crawl_max_pages_reached'])
ALLOWED_CONTROL_FAMILIES = frozenset(['crawl', 'sitemap', 'accessibility', 'security', 'static'])
SUPPORTS_RENDER = False
SUPPORTS_PAGESPEED_CRUX = False
SUPPORTS_ENTERPRISE_INTEGRATIONS = False


def enforce_payload(raw: dict[str, Any] | None) -> dict[str, Any]:
    data = dict(raw or {})
    if not SUPPORTS_RENDER:
        data.update({
            "render_mode": "off",
            "render_max_pages": 0,
            "accessibility_mode": "static",
        })
    if not SUPPORTS_PAGESPEED_CRUX:
        data.update({
            "psi_key": "", "psi_api_key": "",
            "crux_key": "", "crux_api_key": "",
        })
    if not SUPPORTS_ENTERPRISE_INTEGRATIONS:
        data.update({
            "gsc_access_token": "", "gsc_token": "", "gsc_site_url": "",
            "gsc_url_inspection_enabled": False, "gsc_inspection_max_pages": 0,
            "analytics_mode": "off", "access_log_path": "",
            "ga4_access_token": "", "ga4_token": "", "ga4_property_id": "",
            "authority_serp_mode": "off", "backlink_provider": "off",
            "backlink_csv_path": "", "backlink_api_key": "", "backlink_key": "",
            "backlink_custom_endpoint": "", "serp_provider": "off",
            "serp_csv_path": "", "serp_api_key": "", "serp_key": "",
            "serp_custom_endpoint": "",
            "llm_mode": "off", "llm_provider": "off", "llm_key": "",
            "llm_api_key": "", "ai_key": "", "llm_use_search": False,
        })
    return data


def apply_worker_policy(worker: Any) -> None:
    if not SUPPORTS_RENDER:
        worker.render_mode = "off"
        worker.render_max_pages = 0
        worker.accessibility_mode = "static"
    if not SUPPORTS_PAGESPEED_CRUX:
        worker.psi_api_key = ""
        worker.crux_api_key = ""
    if not SUPPORTS_ENTERPRISE_INTEGRATIONS:
        worker.gsc_access_token = ""
        worker.gsc_site_url = ""
        worker.gsc_url_inspection_enabled = False
        worker.gsc_inspection_max_pages = 0
        worker.analytics_mode = "off"
        worker.access_log_path = ""
        worker.ga4_access_token = ""
        worker.ga4_property_id = ""
        worker.authority_serp_mode = "off"
        worker.backlink_provider = "off"
        worker.backlink_csv_path = ""
        worker.backlink_api_key = ""
        worker.backlink_custom_endpoint = ""
        worker.serp_provider = "off"
        worker.serp_csv_path = ""
        worker.serp_api_key = ""
        worker.serp_custom_endpoint = ""
        worker.llm_mode = "off"
        worker.llm_provider = "off"
        worker.llm_api_key = ""
        worker.llm_model = ""
        worker.llm_use_search = False


def filter_issue_groups(groups: Iterable[Any]) -> list[Any]:
    return [group for group in groups if getattr(group, "code", None) in ALLOWED_CONTROL_CODES]


def filter_control_run_state(state: dict[str, Any]) -> dict[str, Any]:
    result = dict(state or {})
    items = [
        dict(item) for item in (result.get("items") or [])
        if str(item.get("family") or item.get("key") or "") in ALLOWED_CONTROL_FAMILIES
    ]
    result["items"] = items
    families: dict[str, dict[str, Any]] = {}
    for item in items:
        family = str(item.get("family") or item.get("key") or "")
        families[family] = dict(item)
    result["families"] = families
    summary = {"pass": 0, "fail": 0, "skipped": 0, "disabled": 0, "not_available": 0, "total": len(items)}
    for item in items:
        status = str(item.get("status") or "skipped")
        summary[status] = summary.get(status, 0) + 1
    result["summary"] = summary
    result["edition"] = EDITION
    return result
