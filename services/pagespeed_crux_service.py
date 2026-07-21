from __future__ import annotations

from typing import Any, Optional
from urllib.parse import urlparse

from core.audit_models import GeneralSummary, PageResult, PagespeedMetric, PagespeedOpportunity

PSI_DEFAULT_CATEGORIES = ["performance"]
PSI_ALLOWED_CATEGORIES = {"performance", "accessibility", "best-practices", "seo"}
CRUX_ALLOWED_SCOPES = {"url", "origin"}
CRUX_ALLOWED_FORM_FACTORS = {"ALL", "PHONE", "DESKTOP", "TABLET"}


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(str(value).replace("%", "").replace(",", "."))
    except Exception:
        return default


def status_from_threshold(value: float, good_max: float, warn_max: float) -> str:
    if value <= good_max:
        return "good"
    if value <= warn_max:
        return "warning"
    return "error"


def normalize_psi_categories(value: Any) -> list[str]:
    if value is None or value == "":
        return list(PSI_DEFAULT_CATEGORIES)
    if isinstance(value, str):
        raw_items = [item.strip() for item in value.split(",")]
    elif isinstance(value, (list, tuple, set)):
        raw_items = list(value)
    else:
        raw_items = [value]
    categories: list[str] = []
    for item in raw_items:
        cat = str(item or "").strip().lower()
        if cat in {"best_practices", "bestpractices"}:
            cat = "best-practices"
        if cat in PSI_ALLOWED_CATEGORIES and cat not in categories:
            categories.append(cat)
    return categories or list(PSI_DEFAULT_CATEGORIES)


def normalize_crux_form_factor(value: Any) -> str:
    ff = str(value or "ALL").strip().upper().replace("MOBILE", "PHONE")
    return ff if ff in CRUX_ALLOWED_FORM_FACTORS else "ALL"


def category_score_status(score: Optional[float]) -> str:
    if score is None:
        return "unknown"
    if score >= 0.9:
        return "good"
    if score >= 0.5:
        return "warning"
    return "error"


def crux_status_from_fraction(good_density: Optional[float]) -> str:
    if good_density is None:
        return "unknown"
    if good_density >= 0.75:
        return "good"
    if good_density >= 0.5:
        return "warning"
    return "error"


def fetch_pagespeed_metrics(
    general: GeneralSummary,
    url: str,
    pages: list[PageResult],
    *,
    session: Any,
    psi_api_key: str,
    psi_strategy: str,
    psi_categories: list[str],
    crux_api_key: str,
    crux_scope: str,
    crux_form_factor: str,
    log_fn=None,
    default_timeout: int = 20,
) -> tuple[list[PagespeedMetric], list[PagespeedOpportunity]]:
    metrics: list[PagespeedMetric] = []
    opportunities: list[PagespeedOpportunity] = []
    general.psi_strategy = psi_strategy
    general.psi_categories = ",".join(psi_categories)
    general.psi_enabled = bool(psi_api_key)
    general.crux_enabled = bool(crux_api_key)
    general.crux_scope = crux_scope
    general.crux_form_factor = crux_form_factor

    if psi_api_key:
        try:
            endpoint = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
            params: list[tuple[str, str]] = [("url", url), ("key", psi_api_key), ("strategy", psi_strategy)]
            for category in psi_categories:
                params.append(("category", category))
            r = session.get(endpoint, params=params, timeout=max(default_timeout, 45))
            if not r.ok:
                general.psi_error = f"HTTP {r.status_code}: {r.text[:300]}"
                opportunities.append(PagespeedOpportunity("psi_api_error", "PageSpeed Insights API hatası", general.psi_error, "warning", "PSI API yanıtı başarısız oldu; yerel heuristikler kullanılmaya devam eder.", "Integrations"))
                if log_fn:
                    log_fn(f"PSI hatası: {general.psi_error}")
            else:
                general.psi_success = True
                data = r.json()
                result = data.get("lighthouseResult", {})
                audits = result.get("audits", {})
                categories = result.get("categories", {}) or {}
                score_map = {
                    "performance": "psi_performance_score",
                    "accessibility": "psi_accessibility_score",
                    "best-practices": "psi_best_practices_score",
                    "seo": "psi_seo_score",
                }
                for cat, attr in score_map.items():
                    score = ((categories.get(cat) or {}).get("score"))
                    if isinstance(score, (int, float)):
                        score_int = int(round(float(score) * 100))
                        setattr(general, attr, score_int)
                        metrics.append(PagespeedMetric(f"PSI {cat.title()} Score", f"{score_int}/100", category_score_status(float(score)), "PSI", (categories.get(cat) or {}).get("title", cat), "Scores"))

                def add_metric(name: str, key: str, unit: str, good: float, warn: float, group: str):
                    audit = audits.get(key) or {}
                    value = audit.get("numericValue")
                    display = audit.get("displayValue") or (f"{value:.0f} {unit}" if isinstance(value, (int, float)) else "-")
                    if value is None:
                        return
                    status = status_from_threshold(float(value), good, warn)
                    metrics.append(PagespeedMetric(name, display, status, "PSI", audit.get("description", ""), group))
                add_metric("LCP", "largest-contentful-paint", "ms", 2500, 4000, "CWV")
                add_metric("INP", "interaction-to-next-paint", "ms", 200, 500, "CWV")
                add_metric("CLS", "cumulative-layout-shift", "score", 0.1, 0.25, "CWV")
                add_metric("FCP", "first-contentful-paint", "ms", 1800, 3000, "Metrics")
                add_metric("TTFB", "server-response-time", "ms", 800, 1800, "Metrics")
                add_metric("Speed Index", "speed-index", "ms", 3400, 5800, "Metrics")
                add_metric("TBT", "total-blocking-time", "ms", 200, 600, "Metrics")
                add_metric("TTI", "interactive", "ms", 3800, 7300, "Metrics")
                # Stage 51: extract Lighthouse's LCP element diagnostic so the
                # report can name which DOM node was the LCP. PSI returns it
                # under audits["largest-contentful-paint-element"].details.items.
                lcp_audit = audits.get("largest-contentful-paint-element") or {}
                lcp_details = (lcp_audit.get("details") or {}).get("items") or []
                lcp_node = None
                for entry in lcp_details:
                    if isinstance(entry, dict):
                        items_inside = entry.get("items") or []
                        for sub in items_inside:
                            if isinstance(sub, dict) and isinstance(sub.get("node"), dict):
                                lcp_node = sub["node"]
                                break
                        if not lcp_node and isinstance(entry.get("node"), dict):
                            lcp_node = entry["node"]
                        if lcp_node:
                            break
                if isinstance(lcp_node, dict):
                    selector = str(lcp_node.get("selector") or "")[:300]
                    node_label = str(lcp_node.get("nodeLabel") or "")[:240]
                    snippet = str(lcp_node.get("snippet") or "")[:600]
                    general.psi_lcp_element_selector = selector
                    general.psi_lcp_element_node_label = node_label
                    general.psi_lcp_element_snippet = snippet
                    # Classify the LCP element so reports can group:
                    # is it a hero image, a heading, a video poster, or
                    # something unexpected (script, ad container, etc)?
                    snippet_lower = snippet.lower()
                    if snippet_lower.startswith("<img"):
                        general.psi_lcp_element_type = "image"
                    elif snippet_lower.startswith(("<h1", "<h2", "<h3")):
                        general.psi_lcp_element_type = "heading"
                    elif snippet_lower.startswith("<video"):
                        general.psi_lcp_element_type = "video"
                    elif snippet_lower.startswith("<p"):
                        general.psi_lcp_element_type = "paragraph"
                    elif snippet_lower.startswith("<picture"):
                        general.psi_lcp_element_type = "picture"
                    elif snippet_lower.startswith(("<div", "<section", "<article")):
                        general.psi_lcp_element_type = "container"
                    elif snippet:
                        general.psi_lcp_element_type = "other"
                    # Surface the finding as an opportunity row so it ends
                    # up in exports even when the LCP timing is fine.
                    opportunities.append(PagespeedOpportunity(
                        "lcp_element_identified",
                        "LCP elementi",
                        f"{general.psi_lcp_element_type or 'unknown'} · {node_label[:60]}",
                        "notice",
                        "Lighthouse'a göre bu sayfada LCP elementi yukarıdaki node. Hero görsel, üst başlık veya beklenmedik bir konteyner ise öncelik ve preload kararlarını ona göre ayarla.",
                        "CWV",
                    ))
                for key in [
                    "render-blocking-resources", "unused-css-rules", "unused-javascript",
                    "uses-optimized-images", "uses-webp-images", "offscreen-images",
                    "unminified-css", "unminified-javascript", "total-byte-weight",
                    "third-party-summary", "uses-long-cache-ttl", "uses-text-compression",
                    "modern-image-formats", "efficient-animated-content", "font-display",
                ]:
                    audit = audits.get(key)
                    if not audit:
                        continue
                    score = audit.get("score")
                    if audit.get("details") or audit.get("displayValue") or (isinstance(score, (int, float)) and score < 0.9):
                        opportunities.append(PagespeedOpportunity(
                            key,
                            audit.get("title", key),
                            audit.get("displayValue", "-"),
                            "warning" if isinstance(score, (int, float)) and score < 0.9 else "notice",
                            audit.get("description", ""),
                            "PSI",
                        ))
        except Exception as exc:
            general.psi_error = str(exc)[:500]
            opportunities.append(PagespeedOpportunity("psi_exception", "PageSpeed Insights API istisnası", general.psi_error, "warning", "PSI çağrısı tamamlanamadı; yerel kontroller rapora eklendi.", "Integrations"))
            if log_fn:
                log_fn(f"PSI hatası: {exc}")
    else:
        general.psi_error = "PSI API key yok; yalnız yerel Pagespeed heuristikleri çalıştı."

    if crux_api_key:
        try:
            endpoint = "https://chromeuxreport.googleapis.com/v1/records:queryRecord"
            body: dict[str, Any] = {}
            parsed = urlparse(url)
            origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else url
            general.crux_origin = origin
            if crux_scope == "origin":
                body["origin"] = origin
            else:
                body["url"] = url
            if crux_form_factor != "ALL":
                body["formFactor"] = crux_form_factor
            crux_resp = session.post(endpoint, params={"key": crux_api_key}, json=body, timeout=default_timeout)
            if crux_resp.ok:
                general.crux_status = "ok"
                cdata = crux_resp.json().get("record", {}).get("metrics", {})

                def add_crux(name: str, key: str, good: float, warn: float, unit: str = ""):
                    metric = cdata.get(key) or {}
                    p75 = ((metric.get("percentiles") or {}).get("p75"))
                    densities = metric.get("histogram") or []
                    good_density = None
                    if densities and isinstance(densities[0], dict):
                        good_density = safe_float(densities[0].get("density"), 0.0)
                    if p75 is not None:
                        suffix = f" {unit}" if unit else ""
                        group = "CWV" if name in {"LCP", "INP", "CLS"} else "Metrics"
                        detail = "CrUX gerçek kullanıcı verisi p75"
                        if good_density is not None:
                            detail += f" · iyi oran: {round(good_density * 100, 1)}%"
                        metrics.append(PagespeedMetric(name, f"{p75}{suffix}", status_from_threshold(float(p75), good, warn), "CrUX", detail, group))
                    elif good_density is not None:
                        metrics.append(PagespeedMetric(name, f"{round(good_density*100,1)}% good", crux_status_from_fraction(good_density), "CrUX", "CrUX histogram iyi oranı", "CWV"))

                add_crux("LCP", "largest_contentful_paint", 2500, 4000, "ms")
                add_crux("INP", "interaction_to_next_paint", 200, 500, "ms")
                add_crux("CLS", "cumulative_layout_shift", 0.1, 0.25, "")
                add_crux("FCP", "first_contentful_paint", 1800, 3000, "ms")
                add_crux("TTFB", "experimental_time_to_first_byte", 800, 1800, "ms")
                if not cdata:
                    general.crux_status = "no_data"
                    general.crux_error = "CrUX kaydı döndü ancak metrik bulunamadı."
            else:
                general.crux_status = "error"
                general.crux_error = f"HTTP {crux_resp.status_code}: {crux_resp.text[:300]}"
                opportunities.append(PagespeedOpportunity("crux_api_error", "CrUX API hatası", general.crux_error, "notice", "CrUX gerçek kullanıcı verisi alınamadı; PSI veya yerel metrikler kullanılabilir.", "Integrations"))
        except Exception as exc:
            general.crux_status = "error"
            general.crux_error = str(exc)[:500]
            opportunities.append(PagespeedOpportunity("crux_exception", "CrUX API istisnası", general.crux_error, "notice", "CrUX çağrısı tamamlanamadı.", "Integrations"))
    else:
        general.crux_status = "disabled"
        general.crux_error = "CrUX API key yok."

    home = pages[0] if pages else None
    if home:
        if home.load_time_ms is not None:
            if not any(m.name == "TTFB" for m in metrics):
                metrics.append(PagespeedMetric("TTFB", f"{home.load_time_ms} ms", status_from_threshold(home.load_time_ms, 800, 1800), "Local", "Sunucu ilk yanıt süresi", "Metrics"))
        metrics.extend([
            PagespeedMetric("HTML Size", f"{home.html_size_kb} KB", status_from_threshold(home.html_size_kb, 50, 100), "Local", "Ana sayfa HTML yaklaşık boyutu", "Budget"),
            PagespeedMetric("DOM Nodes", str(home.dom_nodes), status_from_threshold(home.dom_nodes, 1500, 3000), "Local", "Toplam DOM düğüm sayısı", "DOM"),
            PagespeedMetric("DOM Depth", str(home.dom_depth), status_from_threshold(home.dom_depth, 32, 60), "Local", "DOM derinliği", "DOM"),
            PagespeedMetric("Estimated Requests", str(home.estimated_request_count), status_from_threshold(home.estimated_request_count, 50, 100), "Local", "Tahmini istek sayısı", "Budget"),
            PagespeedMetric("Blocking JS", str(home.blocking_script_count), "good" if home.blocking_script_count == 0 else "warning", "Local", "defer/async olmayan script sayısı", "Render"),
            PagespeedMetric("Stylesheets", str(home.stylesheet_count), "good" if home.stylesheet_count <= 3 else "warning", "Local", "CSS dosya sayısı", "Resources"),
            PagespeedMetric("Scripts", str(home.script_file_count), "good" if home.script_file_count <= 5 else "warning", "Local", "JS dosya sayısı", "Resources"),
            PagespeedMetric("Third-party Domains", str(home.third_party_domains_count), "good" if home.third_party_domains_count <= 5 else "warning", "Local", "Dış kaynak domain sayısı", "ThirdParty"),
            PagespeedMetric("Compression", "On" if home.compression_enabled else "Off", "good" if home.compression_enabled else "warning", "Local", "Gzip/Brotli", "Server"),
            PagespeedMetric("HSTS", "Yes" if home.hsts_found else "No", "good" if home.hsts_found else "notice", "Local", "Strict-Transport-Security", "Security"),
            PagespeedMetric("Mixed Content", str(home.mixed_content_count), "good" if home.mixed_content_count == 0 else "error", "Local", "HTTPS sayfada HTTP kaynak sayısı", "Security"),
        ])
        if home.blocking_script_count > 0:
            opportunities.append(PagespeedOpportunity("blocking_js", "Defer/async olmayan scriptler var", str(home.blocking_script_count), "warning", "Bloklayıcı scriptler FCP/LCP'yi geciktirir.", "Render"))
        if home.images_missing_dimensions > 0:
            opportunities.append(PagespeedOpportunity("img_dimensions", "Görsellerde width/height eksik", str(home.images_missing_dimensions), "warning", "CLS riski oluşturur.", "Images"))
        if home.third_party_domains_count > 5:
            opportunities.append(PagespeedOpportunity("third_party", "Çok fazla üçüncü taraf domain", str(home.third_party_domains_count), "warning", "Üçüncü taraf yükleri TBT/INP üzerinde baskı kurar.", "ThirdParty"))
    return metrics, opportunities
