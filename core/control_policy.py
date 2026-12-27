from __future__ import annotations

"""Core 1.3 control policy.

This module separates three concepts that were previously conflated:
- the technical finding itself,
- how certain the evidence is,
- whether and how the finding should affect a score.

The policy is intentionally independent from Flask and the frontend so it can be
used by the crawler, report builder, exports and tests.
"""

from copy import deepcopy
from typing import Any

SCORE_FAMILY_LABELS = {
    "technical_seo": "SEO ve İndeksleme",
    "content_quality": "İçerik Kalitesi",
    "accessibility": "Erişilebilirlik",
    "security_privacy": "Güvenlik ve Gizlilik",
}

RESULT_TYPE_LABELS = {
    "critical": "Kritik",
    "warning": "Uyarı",
    "information": "Bilgi",
    "measurement": "Ölçüm",
    "manual_review": "Manuel İnceleme",
    "disabled": "Kapalı",
}

EVIDENCE_TYPE_LABELS = {
    "deterministic": "Kesin teknik kanıt",
    "heuristic": "Kural tabanlı tahmin",
    "derived_metric": "Hesaplanan ölçüm",
    "manual_review": "İnsan incelemesi gerekli",
    "external_data": "Harici veri kaynağı",
    "ai_assisted": "Yapay zekâ destekli",
}

# Result type -> legacy severity. The legacy field is kept for older reports and
# clients; result_type is the authoritative Core 1.3 classification.
LEGACY_SEVERITY = {
    "critical": "error",
    "warning": "warning",
    "information": "notice",
    "measurement": "measurement",
    "manual_review": "manual_review",
    "disabled": "disabled",
}

# No fixed inter-family weights are imposed. Each family is scored independently.
# score_weight only expresses importance *within* the selected family.
DEFAULT_RESULT_WEIGHTS = {
    "critical": 8.0,
    "warning": 3.0,
    "information": 0.35,
    "measurement": 0.0,
    "manual_review": 0.0,
    "disabled": 0.0,
}

DISABLED_CONTROLS = {
    # Native HTML can be fully accessible without ARIA; absence is not a defect.
    "low_aria",
    # General schema absence is not an error. Type-specific validation remains.
    "missing_schema",
    # Retained as deprecated registry entries for roadmap/history consistency.
    "placeholder_content",
    "image_only_pages",
    # Raw-HTML Core cannot reliably diagnose JS dependency without rendering.
    "js_heavy_empty_body",
}

MEASUREMENT_CONTROLS = {
    "title_too_short", "title_too_long", "meta_too_short", "meta_too_long",
    "long_urls", "deep_path_urls", "uppercase_urls", "freshness_last_modified",
    "stale_publish_age", "missing_theme_color", "missing_favicon", "missing_og",
    "missing_twitter", "duplicate_h1", "multiple_h1", "heading_hierarchy",
    "hard_readability", "image_filename_seo", "missing_image_srcset",
    "legacy_image_formats", "crawl_robots_skipped", "crawl_max_pages_reached",
    "hreflang_xdefault_missing", "nofollow_internal", "missing_breadcrumb",
    "missing_skip", "deep_pages", "anchor_distribution",
    "link_position_imbalance", "video_schema_missing", "breadcrumb_schema_missing",
}

MANUAL_REVIEW_CONTROLS = {
    "thin_content", "title_h1_mismatch", "title_content_mismatch",
    "keyword_stuffing_risk", "cross_canonical", "empty_alt_images",
    "low_semantic_html", "publish_date_missing", "howto_schema_invalid",
    "faq_schema_invalid", "cookie_consent", "privacy_policy_signals_missing",
    "security_external_sri_missing", "tracking_params", "low_inlink_equity",
}

SECURITY_CONTROLS = {
    "mixed_content", "missing_hsts", "missing_csp", "missing_x_frame_options",
    "missing_x_content_type_options", "missing_referrer_policy",
    "missing_permissions_policy", "insecure_form_actions",
    "security_headers_missing", "security_csp_weak",
    "security_external_sri_missing", "privacy_policy_signals_missing",
    "cookie_consent",
}

ACCESSIBILITY_CONTROLS = {
    "missing_alt", "empty_alt_images", "missing_skip", "form_label_issues",
    "table_header_missing", "missing_main_landmark", "heading_hierarchy",
    "missing_lang_attr", "low_aria",
}

CONTENT_CONTROLS = {
    "missing_title", "duplicate_title", "missing_meta", "duplicate_meta",
    "missing_h1", "multiple_h1", "duplicate_h1", "title_too_short",
    "title_too_long", "meta_too_short", "meta_too_long", "thin_content",
    "hard_readability", "title_h1_mismatch", "title_content_mismatch",
    "keyword_stuffing_risk", "missing_schema", "schema_required_missing",
    "faq_schema_invalid", "howto_schema_invalid", "breadcrumb_schema_missing",
    "video_schema_missing", "image_filename_seo", "missing_image_srcset",
    "legacy_image_formats", "publish_date_missing", "stale_publish_age",
    "freshness_last_modified", "placeholder_content", "image_only_pages",
    "js_heavy_empty_body",
}

# High-confidence technical controls. These must remain strong and objective.
CRITICAL_CONTROLS = {
    "site_access", "https_off", "mixed_content", "broken_internal_links",
    "canonical_target_non_200", "canonical_cycle", "sitemap_broken_urls",
    "server_error_pages", "crawl_fetch_errors", "insecure_form_actions",
}

WARNING_CONTROLS = {
    "duplicate_title", "missing_meta", "missing_h1", "missing_viewport",
    "orphan_pages", "parameter_duplication", "redirect_chains",
    "invalid_hreflang", "hreflang_self_missing", "hreflang_reciprocal",
    "multiple_canonical", "canonical_target_noindex", "sitemap_noindex",
    "sitemap_redirects", "client_error_pages", "schema_required_missing",
    "missing_img_dimensions", "broken_images", "compression_off",
    "form_label_issues", "table_header_missing", "missing_main_landmark",
    "crawl_unsafe_skipped", "noindex_pages", "missing_hreflang",
    "cache_headers",
}

# Explicit policy overrides. Any omitted field is filled by policy_for_control.
CONTROL_POLICY_OVERRIDES: dict[str, dict[str, Any]] = {
    "missing_title": {
        "result_type": "critical", "score_weight": 5.0,
        "action": "Her indexlenebilir HTML sayfaya açıklayıcı ve benzersiz bir title ekleyin.",
    },
    "duplicate_title": {
        "result_type": "warning", "score_weight": 2.5,
        "action": "Farklı arama niyetli indexlenebilir sayfaların title değerlerini ayrıştırın.",
    },
    "missing_meta": {
        "result_type": "warning", "score_weight": 1.0,
        "action": "Önemli arama açılış sayfalarına özgün ve açıklayıcı description yazın.",
    },
    "multiple_h1": {
        "result_type": "measurement", "score_weight": 0.0,
        "action": "Sayfa yapısını inceleyin; birden fazla H1 tek başına SEO arızası değildir.",
    },
    "missing_canonical": {
        "result_type": "manual_review", "score_weight": 0.0,
        "action": "Yalnız duplicate, parametreli veya alternatif URL riski varsa canonical gereksinimini inceleyin.",
    },
    "noindex_pages": {
        "result_type": "manual_review", "score_weight": 0.0,
        "action": "Noindex kararını sitemap, iç linkler ve projenin beklenen indexleme niyetiyle karşılaştırın.",
    },
    "missing_hreflang": {
        "result_type": "manual_review", "score_weight": 0.0,
        "action": "Yalnız eşdeğer çok dilli veya çok bölgeli sayfa kümelerinde hreflang bekleyin.",
    },
    "missing_alt": {
        "result_type": "warning", "score_family": "accessibility", "score_weight": 2.0,
        "action": "Alt niteliği hiç bulunmayan bilgilendirici veya işlevsel görselleri düzeltin.",
    },
    "empty_alt_images": {
        "result_type": "manual_review", "score_family": "accessibility", "score_weight": 0.0,
        "action": "Boş alt dekoratif görselde doğrudur; yalnız işlevsel veya bilgi taşıyan görselleri düzeltin.",
    },
    "missing_img_dimensions": {
        "result_type": "warning", "score_family": "technical_seo", "score_weight": 1.0,
        "action": "HTML width/height veya CSS aspect-ratio ile görsel alanını önceden ayırın.",
    },
    "thin_content": {
        "result_type": "manual_review", "score_family": "content_quality", "score_weight": 0.0,
        "action": "Sayfa türü ve arama niyetine göre içerik kapsamını manuel olarak değerlendirin.",
    },
    "hard_readability": {
        "result_type": "measurement", "score_family": "content_quality", "score_weight": 0.0,
        "action": "Ateşman skorunu hedef kitle ve içerik türüyle birlikte yorumlayın.",
    },
    "title_h1_mismatch": {
        "result_type": "manual_review", "score_family": "content_quality", "score_weight": 0.0,
        "action": "Düşük sözcük örtüşmesini eş anlamlılar ve sayfa bağlamıyla manuel kontrol edin.",
    },
    "title_content_mismatch": {
        "result_type": "manual_review", "score_family": "content_quality", "score_weight": 0.0,
        "action": "Title kelimelerinin içerikte geçip geçmediğini manuel kontrol edin; eş anlamlılar tanınmaz.",
    },
    "keyword_stuffing_risk": {
        "result_type": "manual_review", "score_family": "content_quality", "score_weight": 0.0,
        "action": "Yoğunluk yüzdesi yerine art arda tekrar, n-gram ve alan bazlı birikimi inceleyin.",
    },
    "non_ascii_urls": {
        "result_type": "warning", "score_family": "technical_seo", "score_weight": 1.0,
        "action": "Türkçe karakteri değil, bozuk percent-encoding ve Unicode normalizasyon çakışmasını düzeltin.",
        "title": "URL encoding / normalizasyon sorunu",
    },
    "howto_schema_invalid": {
        "result_type": "manual_review", "score_family": "content_quality", "score_weight": 0.0,
        "action": "HowTo işaretlemesini yalnız gerçek adımlı içerikte doğrulayın; Google rich-result avantajı vaat etmeyin.",
    },
    "faq_schema_invalid": {
        "result_type": "manual_review", "score_family": "content_quality", "score_weight": 0.0,
        "action": "FAQ işaretlemesini görünür sorularla eşleştirin; rich-result görünürlüğünün sınırlı olabileceğini belirtin.",
    },
    "freshness_last_modified": {
        "result_type": "measurement", "score_weight": 0.0,
        "action": "Last-Modified bilgisini teknik ölçüm olarak gösterin; eksikliğini SEO hatası saymayın.",
    },
    "stale_publish_age": {
        "result_type": "measurement", "score_weight": 0.0,
        "action": "İçerik yaşını yalnız sorgunun tazelik ihtiyacı ve doğrulukla birlikte değerlendirin.",
    },
    "missing_schema": {
        "result_type": "disabled", "score_weight": 0.0,
        "action": "Genel schema zorunluluğu kaldırıldı; yalnız sayfa türüne uygun schema kuralları çalışır.",
    },
    "low_aria": {
        "result_type": "disabled", "score_weight": 0.0,
        "action": "ARIA yokluğu hata değildir; hatalı ARIA referansları ayrı erişilebilirlik kontrollerinde ölçülür.",
    },
    "placeholder_content": {
        "result_type": "disabled", "score_weight": 0.0,
        "action": "Aktif analyzer tamamlanana kadar kontrol çalıştırılmaz.",
    },
    "image_only_pages": {
        "result_type": "disabled", "score_weight": 0.0,
        "action": "Güvenilir sayfa amacı sınıflandırıcısı tamamlanana kadar kontrol çalıştırılmaz.",
    },
    "js_heavy_empty_body": {
        "result_type": "disabled", "score_weight": 0.0,
        "action": "Rendered DOM olmayan Core sürümünde kontrol çalıştırılmaz.",
    },
    "cookie_consent": {
        "result_type": "manual_review", "score_family": "security_privacy", "score_weight": 0.0,
        "action": "Yalnız non-essential cookie veya tracker tespit edildiğinde consent gereksinimini değerlendirin.",
    },
    "crawl_max_pages_reached": {
        "result_type": "measurement", "score_weight": 0.0,
        "action": "Bu bir kalite hatası değil, tarama kapsamı uyarısıdır; limiti gerekirse artırın.",
    },
    "security_headers_missing": {
        "result_type": "warning", "score_family": "security_privacy", "score_weight": 2.0,
        "action": "Eksik güvenlik başlıklarını güvenlik skoru kapsamında düzeltin; saf SEO skoru etkilenmez.",
    },
    "canonical_target_noindex": {
        "result_type": "critical", "score_weight": 6.0,
        "action": "Canonical hedefindeki noindex çelişkisini kaldırın veya canonical hedefini değiştirin.",
    },
    "sitemap_redirects": {
        "result_type": "warning", "score_weight": 1.5,
        "action": "Sitemap içinde yalnız nihai canonical 200 URL'leri bırakın.",
    },
    "client_error_pages": {
        "result_type": "warning", "score_weight": 2.0,
        "action": "İç link veya sitemap ile keşfedilen 4xx URL'leri düzeltin; bilinçli kaldırılmış bağlantısız URL'leri ayırın.",
    },
    "broken_images": {
        "result_type": "warning", "score_weight": 2.0,
        "action": "HTTP ile doğrulanan kırık görsel kaynaklarını düzeltin veya kaldırın.",
    },
}


def infer_score_family(code: str, category: str = "", section: str = "") -> str:
    if code in SECURITY_CONTROLS or "security" in section.lower() or "privacy" in section.lower():
        return "security_privacy"
    if code in ACCESSIBILITY_CONTROLS or "accessibility" in section.lower():
        return "accessibility"
    if code in CONTENT_CONTROLS or section in {"Content", "Semantic", "Freshness", "Structured Data", "On-Page", "Image SEO"}:
        return "content_quality"
    return "technical_seo"


def infer_evidence_type(code: str, result_type: str) -> str:
    if result_type == "disabled":
        return "manual_review"
    if result_type == "measurement":
        return "derived_metric"
    if result_type == "manual_review":
        return "heuristic"
    if code in {
        "thin_content", "hard_readability", "title_h1_mismatch", "title_content_mismatch",
        "keyword_stuffing_risk", "soft_404", "low_inlink_equity", "anchor_distribution",
        "link_position_imbalance", "low_semantic_html", "stale_publish_age",
    }:
        return "heuristic"
    return "deterministic"


def infer_result_type(code: str, legacy_severity: str = "notice") -> str:
    if code in DISABLED_CONTROLS:
        return "disabled"
    if code in MEASUREMENT_CONTROLS:
        return "measurement"
    if code in MANUAL_REVIEW_CONTROLS:
        return "manual_review"
    if code in CRITICAL_CONTROLS or legacy_severity == "error":
        return "critical"
    if code in WARNING_CONTROLS or legacy_severity == "warning":
        return "warning"
    return "information"


def policy_for_control(
    code: str,
    *,
    category: str = "",
    section: str = "",
    title: str = "",
    legacy_severity: str = "notice",
) -> dict[str, Any]:
    result_type = infer_result_type(code, legacy_severity)
    policy: dict[str, Any] = {
        "code": code,
        "title": title,
        "score_family": infer_score_family(code, category, section),
        "result_type": result_type,
        "revised_severity": result_type,
        "severity": LEGACY_SEVERITY[result_type],
        "evidence_type": infer_evidence_type(code, result_type),
        "score_weight": DEFAULT_RESULT_WEIGHTS[result_type],
        "action": "Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin.",
        "active": result_type != "disabled",
    }
    override = deepcopy(CONTROL_POLICY_OVERRIDES.get(code, {}))
    policy.update(override)
    policy["result_type"] = str(policy.get("result_type") or result_type)
    policy["revised_severity"] = policy["result_type"]
    policy["severity"] = LEGACY_SEVERITY[policy["result_type"]]
    policy["score_family"] = str(policy.get("score_family") or infer_score_family(code, category, section))
    policy["evidence_type"] = str(policy.get("evidence_type") or infer_evidence_type(code, policy["result_type"]))
    policy["score_weight"] = float(policy.get("score_weight") or 0.0)
    policy["active"] = policy["result_type"] != "disabled"
    return policy


def enrich_control(control: dict[str, Any]) -> dict[str, Any]:
    item = dict(control)
    policy = policy_for_control(
        str(item.get("code") or ""),
        category=str(item.get("category") or ""),
        section=str(item.get("section") or ""),
        title=str(item.get("title") or ""),
        legacy_severity=str(item.get("severity") or "notice"),
    )
    item.update(policy)
    if policy.get("title"):
        item["title"] = policy["title"]
    item["score_family_label"] = SCORE_FAMILY_LABELS.get(item["score_family"], item["score_family"])
    item["result_type_label"] = RESULT_TYPE_LABELS.get(item["result_type"], item["result_type"])
    item["evidence_type_label"] = EVIDENCE_TYPE_LABELS.get(item["evidence_type"], item["evidence_type"])
    return item


def apply_policy_to_issue_group(group: Any) -> Any:
    """Mutate an IssueGroup-like object with authoritative Core 1.3 policy."""
    policy = policy_for_control(
        str(getattr(group, "code", "") or ""),
        category=str(getattr(group, "category", "") or ""),
        section=str(getattr(group, "section", "") or ""),
        title=str(getattr(group, "title", "") or ""),
        legacy_severity=str(getattr(group, "severity", "notice") or "notice"),
    )
    setattr(group, "severity", str(policy.get("severity") or getattr(group, "severity", "notice")))
    setattr(group, "result_type", str(policy.get("result_type") or "information"))
    setattr(group, "revised_severity", str(policy.get("revised_severity") or "information"))
    setattr(group, "score_family", str(policy.get("score_family") or "technical_seo"))
    setattr(group, "score_weight", float(policy.get("score_weight") or 0.0))
    setattr(group, "evidence_type", str(policy.get("evidence_type") or "deterministic"))
    setattr(group, "policy_action", str(policy.get("action") or getattr(group, "how_to_fix", "")))
    if policy.get("title"):
        setattr(group, "title", str(policy["title"]))
    return group
