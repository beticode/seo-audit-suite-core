from __future__ import annotations

from collections import Counter
from typing import Any

STATUS_ORDER = {"fail": 5, "not_available": 4, "skipped": 3, "disabled": 2, "pass": 1}
STATUS_LABELS = {
    "pass": "Çalıştı / temiz",
    "fail": "Çalıştı / bulgu var",
    "skipped": "Atlandı",
    "disabled": "Kapalı",
    "not_available": "Ulaşılamadı / eksik bağımlılık",
}


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _item(key: str, label: str, status: str, reason: str = "", *, checked: int = 0, total: int = 0, family: str = "") -> dict[str, Any]:
    if status not in STATUS_LABELS:
        status = "not_available"
    return {
        "key": key,
        "family": family or key,
        "label": label,
        "status": status,
        "status_label": STATUS_LABELS[status],
        "reason": reason,
        "checked": int(checked or 0),
        "total": int(total or 0),
    }


def _status_from_external(raw_status: str, enabled: bool, ok_values: set[str] | None = None) -> str:
    value = (raw_status or "").strip().lower()
    ok_values = ok_values or {"ok", "success", "pass", "partial"}
    if not enabled or value in {"disabled", "off"}:
        return "disabled"
    if value in ok_values:
        return "pass"
    if value in {"not_run", "not_configured", "missing", "no_data"}:
        return "skipped" if value == "no_data" else "not_available"
    if value in {"error", "failed", "exception", "timeout"}:
        return "not_available"
    return "skipped"


def summarize_control_statuses(items: list[dict[str, Any]]) -> dict[str, int]:
    counts = Counter(str(item.get("status") or "not_available") for item in items)
    return {
        "total": len(items),
        "pass": counts.get("pass", 0),
        "fail": counts.get("fail", 0),
        "skipped": counts.get("skipped", 0),
        "disabled": counts.get("disabled", 0),
        "not_available": counts.get("not_available", 0),
        "checked": counts.get("pass", 0) + counts.get("fail", 0),
    }


def build_control_run_state(worker: Any, general: Any, pages: list[Any], metrics: list[Any], issue_groups: list[Any], llm_summary: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build a UI-facing audit execution model.

    Stage 46 goal: issue-free must not mean "clean" when a module was disabled,
    skipped, or unavailable. The model intentionally summarizes execution families;
    the frontend still overlays concrete issue groups per control code.
    """
    total_pages = len(pages or [])
    issue_count = len(issue_groups or [])
    items: list[dict[str, Any]] = []

    crawl_errors = int(_get(general, "crawl_fetch_errors", 0) or 0)
    items.append(_item(
        "crawl_core", "Crawl / temel HTML kontrolleri",
        "fail" if crawl_errors and not total_pages else ("pass" if total_pages else "not_available"),
        f"Taranan sayfa: {total_pages}; fetch hatası: {crawl_errors}", checked=total_pages, total=total_pages, family="crawl",
    ))

    items.append(_item(
        "robots", "Robots.txt uyumluluğu",
        "pass" if bool(_get(worker, "respect_robots", True)) else "disabled",
        "Robots kuralları uygulanıyor." if bool(_get(worker, "respect_robots", True)) else "respect_robots kapalı.",
        checked=int(_get(general, "crawl_skipped_robots", 0) or 0), total=total_pages, family="crawl",
    ))

    sitemap_status = str(_get(general, "sitemap_status", "") or "").lower()
    sitemap_total = int(_get(general, "sitemap_url_count", 0) or 0)
    sitemap_run_status = "pass" if sitemap_total > 0 or "bul" in sitemap_status or "found" in sitemap_status else "skipped"
    items.append(_item(
        "sitemap", "Sitemap kontrolü", sitemap_run_status,
        _get(general, "sitemap_status", "Sitemap bulunamadı veya okunamadı."), checked=sitemap_total, total=sitemap_total, family="sitemap",
    ))

    render_enabled = bool(_get(general, "render_enabled", False))
    render_requested = int(_get(general, "render_pages_requested", 0) or 0)
    render_success = int(_get(general, "render_pages_success", 0) or 0)
    render_failed = int(_get(general, "render_pages_failed", 0) or 0)
    render_error = str(_get(general, "render_error", "") or "")
    if not render_enabled:
        render_status = "disabled"
        render_reason = "Rendered crawl modu kapalı."
    elif render_success > 0:
        render_status = "fail" if render_failed else "pass"
        render_reason = f"Rendered OK: {render_success}; başarısız: {render_failed}."
    elif render_error:
        render_status = "not_available"
        render_reason = render_error
    else:
        render_status = "skipped"
        render_reason = "Render etkin görünüyor fakat sayfa işlenmedi; limit veya kapsam nedeniyle atlanmış olabilir."
    items.append(_item("rendered_html", "Rendered HTML / JS karşılaştırması", render_status, render_reason, checked=render_success, total=render_requested, family="render"))

    accessibility_enabled = bool(_get(general, "accessibility_enabled", True))
    a11y_checked = int(_get(general, "accessibility_pages_checked", 0) or 0)
    if not accessibility_enabled:
        a11y_status = "disabled"
        a11y_reason = "Accessibility modu kapalı."
    elif a11y_checked > 0:
        a11y_status = "pass"
        a11y_reason = f"Kontrol edilen sayfa: {a11y_checked}."
    else:
        a11y_status = "skipped"
        a11y_reason = "Accessibility modülü çalışmadı veya kapsamda HTML sayfa yok."
    items.append(_item("accessibility", "Accessibility / WCAG statik kontrolleri", a11y_status, a11y_reason, checked=a11y_checked, total=total_pages, family="accessibility"))

    security_enabled = str(_get(general, "security_privacy_mode", "full") or "full").lower() != "off"
    security_checked = int(_get(general, "security_privacy_pages_checked", 0) or 0)
    items.append(_item(
        "security_privacy", "Security / Privacy kontrolleri",
        "disabled" if not security_enabled else ("pass" if security_checked or total_pages else "skipped"),
        "Security/privacy modu kapalı." if not security_enabled else f"Kontrol edilen sayfa: {security_checked or total_pages}.",
        checked=security_checked or total_pages, total=total_pages, family="security",
    ))

    psi_enabled = bool(_get(general, "psi_enabled", False))
    psi_success = bool(_get(general, "psi_success", False))
    psi_error = str(_get(general, "psi_error", "") or "")
    items.append(_item(
        "psi", "PageSpeed Insights API",
        "disabled" if not psi_enabled else ("pass" if psi_success else "not_available"),
        "PSI API key yok; yerel heuristikler çalıştı." if not psi_enabled else ("PSI sonucu alındı." if psi_success else psi_error or "PSI sonucu alınamadı."),
        checked=1 if psi_success else 0, total=1, family="pagespeed_api",
    ))

    crux_enabled = bool(_get(general, "crux_enabled", False))
    crux_status = _status_from_external(str(_get(general, "crux_status", "not_run") or ""), crux_enabled, {"ok"})
    items.append(_item(
        "crux", "CrUX gerçek kullanıcı verisi", crux_status,
        _get(general, "crux_error", "") or str(_get(general, "crux_status", "") or "CrUX durumu"),
        checked=1 if crux_status == "pass" else 0, total=1, family="pagespeed_api",
    ))

    gsc_enabled = bool(_get(general, "gsc_enabled", False))
    gsc_search_status = _status_from_external(str(_get(general, "gsc_search_analytics_status", "not_run") or ""), gsc_enabled, {"ok", "partial"})
    items.append(_item(
        "gsc_search", "GSC Search Analytics", gsc_search_status,
        _get(general, "gsc_search_analytics_error", "") or str(_get(general, "gsc_search_analytics_status", "") or "GSC Search Analytics durumu"),
        checked=int(_get(general, "gsc_search_analytics_rows", 0) or 0), total=1, family="gsc",
    ))
    gsc_inspection_enabled = bool(_get(general, "gsc_url_inspection_enabled", False))
    gsc_inspection_status = _status_from_external(str(_get(general, "gsc_url_inspection_status", "not_run") or ""), gsc_enabled and gsc_inspection_enabled, {"ok", "partial"})
    items.append(_item(
        "gsc_url_inspection", "GSC URL Inspection", gsc_inspection_status,
        _get(general, "gsc_url_inspection_error", "") or str(_get(general, "gsc_url_inspection_status", "") or "GSC URL Inspection durumu"),
        checked=int(_get(general, "gsc_url_inspection_checked", 0) or 0), total=total_pages, family="gsc",
    ))

    access_enabled = str(_get(general, "analytics_mode", "off") or "off").lower() in {"logs", "both"}
    access_status = _status_from_external(str(_get(general, "access_log_status", "not_run") or ""), access_enabled, {"ok", "partial"})
    items.append(_item(
        "access_logs", "Access log analizi", access_status,
        _get(general, "access_log_error", "") or str(_get(general, "access_log_status", "") or "Access log durumu"),
        checked=int(_get(general, "access_log_rows", 0) or 0), total=1, family="analytics",
    ))

    ga4_enabled = str(_get(general, "analytics_mode", "off") or "off").lower() in {"ga4", "both"}
    ga4_status = _status_from_external(str(_get(general, "ga4_status", "not_run") or ""), ga4_enabled, {"ok", "partial"})
    items.append(_item(
        "ga4", "GA4 analizi", ga4_status,
        _get(general, "ga4_error", "") or str(_get(general, "ga4_status", "") or "GA4 durumu"),
        checked=int(_get(general, "ga4_rows", 0) or 0), total=1, family="analytics",
    ))

    authority_enabled = bool(_get(general, "authority_serp_enabled", False))
    backlink_status = _status_from_external(str(_get(general, "backlink_status", "not_run") or ""), authority_enabled and str(_get(general, "backlink_provider", "off") or "off") != "off", {"ok", "partial"})
    items.append(_item(
        "backlinks", "Backlink / authority verisi", backlink_status,
        _get(general, "backlink_error", "") or str(_get(general, "backlink_status", "") or "Backlink durumu"),
        checked=int(_get(general, "backlink_rows", 0) or 0), total=1, family="authority",
    ))
    serp_status = _status_from_external(str(_get(general, "serp_status", "not_run") or ""), authority_enabled and str(_get(general, "serp_provider", "off") or "off") != "off", {"ok", "partial"})
    items.append(_item(
        "serp", "SERP / rank tracking", serp_status,
        _get(general, "serp_error", "") or str(_get(general, "serp_status", "") or "SERP durumu"),
        checked=int(_get(general, "serp_rows", 0) or 0), total=int(_get(general, "serp_keywords_checked", 0) or 0), family="authority",
    ))

    llm_summary = llm_summary or {}
    llm_provider = str(_get(worker, "llm_provider", "off") or "off")
    llm_mode = str(_get(worker, "llm_mode", "off") or "off")
    llm_key = bool(_get(worker, "llm_api_key", ""))
    llm_enabled = llm_provider != "off" and llm_mode != "off"
    if not llm_enabled:
        llm_status = "disabled"
        llm_reason = "LLM güven denetimi kapalı."
    elif not llm_key:
        llm_status = "not_available"
        llm_reason = "LLM provider seçildi ancak API anahtarı yok."
    elif int(llm_summary.get("pages_checked") or 0) > 0:
        llm_status = "pass"
        llm_reason = f"LLM denetlenen sayfa: {int(llm_summary.get('pages_checked') or 0)}."
    else:
        llm_status = "skipped"
        llm_reason = str(llm_summary.get("note") or "LLM seçili fakat legacy trust denetimi bu modda çalışmadı.")
    items.append(_item(
        "llm_trust", "LLM Trust / claim-source denetimi", llm_status, llm_reason,
        checked=int(llm_summary.get("pages_checked") or 0), total=int(_get(worker, "llm_max_pages", 0) or 0), family="llm",
    ))

    # Static HTML/content analyzers are part of the normal crawl path. Issue-free means pass here.
    items.append(_item("static_onpage", "Statik on-page / içerik / schema / görsel kontroller", "pass" if total_pages else "not_available", f"HTML sayfa sayısı: {total_pages}; aktif issue: {issue_count}.", checked=total_pages, total=total_pages, family="static"))

    summary = summarize_control_statuses(items)
    family_summary: dict[str, dict[str, Any]] = {}
    for item in items:
        fam = item.get("family") or item.get("key")
        current = family_summary.get(fam)
        if current is None or STATUS_ORDER.get(item["status"], 0) > STATUS_ORDER.get(current["status"], 0):
            family_summary[fam] = dict(item)
    return {
        "version": "v1-stage46-control-status",
        "items": items,
        "families": family_summary,
        "summary": summary,
        "legend": STATUS_LABELS,
    }
