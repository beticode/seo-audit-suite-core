from __future__ import annotations

import re
from collections import Counter
from typing import Any

from bs4 import BeautifulSoup, Tag

from core.audit_models import PageResult


def extract_inline_style_map(style_text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for part in (style_text or "").split(";"):
        if ":" not in part:
            continue
        key, value = part.split(":", 1)
        result[key.strip().lower()] = value.strip().lower()
    return result


def hex_to_rgb(value: str):
    value = (value or "").strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        return None
    try:
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return None


def _channel_luminance(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def contrast_ratio(rgb1, rgb2) -> float:
    if not rgb1 or not rgb2:
        return 21.0
    l1 = 0.2126 * _channel_luminance(rgb1[0]) + 0.7152 * _channel_luminance(rgb1[1]) + 0.0722 * _channel_luminance(rgb1[2])
    l2 = 0.2126 * _channel_luminance(rgb2[0]) + 0.7152 * _channel_luminance(rgb2[1]) + 0.0722 * _channel_luminance(rgb2[2])
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def _tag_text(tag: Any) -> str:
    try:
        return re.sub(r"\s+", " ", tag.get_text(" ", strip=True) or "").strip()
    except Exception:
        return ""


def form_control_has_label(control: Any, soup: BeautifulSoup) -> bool:
    """True if a form control has an accessible name from a label-like source.

    Accepted: non-empty aria-label, aria-labelledby pointing at text, <label for=id>
    with text, an enclosing <label> that carries text (implicit label), or title.
    """
    if not isinstance(control, Tag):
        return False
    if (control.get("aria-label") or "").strip() or (control.get("title") or "").strip():
        return True
    labelledby = (control.get("aria-labelledby") or "").strip()
    if labelledby:
        for ref_id in re.split(r"\s+", labelledby):
            ref = soup.find(id=ref_id)
            if ref is not None and _tag_text(ref):
                return True
    cid = control.get("id")
    if cid:
        for lab in soup.find_all("label", attrs={"for": cid}):
            if _tag_text(lab) or lab.find("img", alt=True):
                return True
    parent_label = control.find_parent("label")
    if parent_label is not None and (_tag_text(parent_label) or parent_label.find("img", alt=True)):
        return True
    return False


def accessible_name_for_tag(tag: Any, soup: BeautifulSoup) -> str:
    if not isinstance(tag, Tag):
        return ""
    parts: list[str] = []
    for attr in ("aria-label", "title", "alt", "value"):
        val = (tag.get(attr) or "").strip()
        if val:
            parts.append(val)
    labelledby = (tag.get("aria-labelledby") or "").strip()
    if labelledby:
        for ref_id in re.split(r"\s+", labelledby):
            ref = soup.find(id=ref_id)
            if ref:
                txt = _tag_text(ref)
                if txt:
                    parts.append(txt)
    txt = _tag_text(tag)
    if txt:
        parts.append(txt)
    for img in tag.find_all("img") if hasattr(tag, "find_all") else []:
        alt = (img.get("alt") or "").strip()
        if alt:
            parts.append(alt)
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def compute_accessibility_score(signals: dict[str, Any]) -> tuple[int, int, int, int, str]:
    error_weights = {
        "missing_lang": 6,
        "missing_main": 8,
        "multiple_main": 5,
        "empty_links": 6,
        "buttons_missing_name": 6,
        "inputs_missing_name": 6,
        "iframes_missing_title": 4,
        "aria_reference_issues": 5,
        "duplicate_ids": 4,
        "heading_skip_count": 4,
    }
    warning_weights = {
        "form_label_issues": 5,
        "low_contrast_flags": 5,
        "tap_target_issues": 3,
        "tables_missing_headers": 4,
        "tables_missing_caption": 2,
        "focusable_hidden": 3,
    }
    notice_weights = {
        "skip_link_missing": 2,
        "landmark_count_low": 2,
    }
    errors = 0
    warnings = 0
    notices = 0
    penalty = 0
    summary_parts: list[str] = []
    for key, weight in error_weights.items():
        val = signals.get(key)
        count = int(val) if isinstance(val, (int, float)) else (1 if val else 0)
        if count:
            errors += count
            penalty += min(count * weight, weight * 8)
            summary_parts.append(f"{key}:{count}")
    for key, weight in warning_weights.items():
        val = signals.get(key)
        count = int(val) if isinstance(val, (int, float)) else (1 if val else 0)
        if count:
            warnings += count
            penalty += min(count * weight, weight * 8)
            summary_parts.append(f"{key}:{count}")
    for key, weight in notice_weights.items():
        val = signals.get(key)
        count = int(val) if isinstance(val, (int, float)) else (1 if val else 0)
        if count:
            notices += count
            penalty += min(count * weight, weight * 4)
            summary_parts.append(f"{key}:{count}")
    score = max(0, 100 - min(100, penalty))
    return score, errors, warnings, notices, " | ".join(summary_parts[:12])


def analyze_accessibility_signals_from_soup(soup: BeautifulSoup) -> dict[str, Any]:
    signals: dict[str, Any] = {}
    html_tag = soup.find("html")
    lang_attr = (html_tag.get("lang") or "").strip() if isinstance(html_tag, Tag) else ""
    main_count = len(soup.find_all("main"))
    signals["missing_lang"] = not bool(lang_attr)
    signals["missing_main"] = main_count == 0
    signals["multiple_main"] = main_count > 1
    ids: list[str] = []
    for tag in soup.find_all(id=True):
        idv = (tag.get("id") or "").strip()
        if idv:
            ids.append(idv)
    id_counts = Counter(ids)
    signals["duplicate_ids"] = sum(c - 1 for c in id_counts.values() if c > 1)

    heading_levels: list[int] = []
    for h in soup.find_all(re.compile(r"^h[1-6]$", re.I)):
        try:
            heading_levels.append(int(h.name[1]))
        except Exception:
            pass
    skips = 0
    prev = 0
    for level in heading_levels:
        if prev and level > prev + 1:
            skips += 1
        prev = level
    signals["heading_skip_count"] = skips

    empty_links = 0
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip().lower()
        if href.startswith(("#", "javascript:")) and not accessible_name_for_tag(a, soup):
            empty_links += 1
        elif not accessible_name_for_tag(a, soup):
            empty_links += 1
    signals["empty_links"] = empty_links

    buttons_missing = 0
    for btn in soup.find_all(["button"]):
        if not accessible_name_for_tag(btn, soup):
            buttons_missing += 1
    for inp in soup.find_all("input"):
        if (inp.get("type") or "").lower() in {"button", "submit", "reset", "image"} and not accessible_name_for_tag(inp, soup):
            buttons_missing += 1
    signals["buttons_missing_name"] = buttons_missing

    inputs_missing = 0
    form_label_issues = 0
    for inp in soup.find_all(["input", "select", "textarea"]):
        typ = (inp.get("type") or "").lower()
        if typ in {"hidden", "submit", "button", "reset"}:
            continue
        labelled = form_control_has_label(inp, soup)
        if not labelled:
            form_label_issues += 1
            if not (inp.get("placeholder") or "").strip():
                inputs_missing += 1
    signals["form_label_issues"] = form_label_issues
    signals["inputs_missing_name"] = inputs_missing

    aria_ref_issues = 0
    id_set = set(ids)
    for tag in soup.find_all(attrs={"aria-labelledby": True}):
        for ref_id in re.split(r"\s+", (tag.get("aria-labelledby") or "").strip()):
            if ref_id and ref_id not in id_set:
                aria_ref_issues += 1
    for tag in soup.find_all(attrs={"aria-describedby": True}):
        for ref_id in re.split(r"\s+", (tag.get("aria-describedby") or "").strip()):
            if ref_id and ref_id not in id_set:
                aria_ref_issues += 1
    signals["aria_reference_issues"] = aria_ref_issues

    signals["iframes_missing_title"] = sum(1 for iframe in soup.find_all("iframe") if not (iframe.get("title") or "").strip())
    tables = soup.find_all("table")
    signals["tables_missing_headers"] = sum(1 for table in tables if not table.find("th"))
    signals["tables_missing_caption"] = sum(1 for table in tables if not table.find("caption"))
    signals["low_contrast_flags"] = 0
    for tag in soup.find_all(style=True)[:400]:
        styles = extract_inline_style_map(tag.get("style", ""))
        fg = hex_to_rgb(styles.get("color", "")) if styles.get("color", "").startswith("#") else None
        bg = hex_to_rgb(styles.get("background-color", "")) if styles.get("background-color", "").startswith("#") else None
        if fg and bg and contrast_ratio(fg, bg) < 4.5:
            signals["low_contrast_flags"] += 1
    signals["tap_target_issues"] = 0
    signals["focusable_hidden"] = len(soup.select('[aria-hidden="true"] a, [aria-hidden="true"] button, [aria-hidden="true"] input, [aria-hidden="true"] select, [aria-hidden="true"] textarea'))
    signals["skip_link_missing"] = not (bool(soup.find("a", href=re.compile(r"#main|#content|#center-side", re.I), class_=re.compile(r"skip", re.I))) or bool(soup.find("a", string=re.compile(r"içeriğe|içeriğe geç|skip", re.I))))
    landmark_count = len(soup.find_all(["header", "nav", "main", "footer", "aside"])) + len(soup.find_all(attrs={"role": re.compile(r"banner|navigation|main|contentinfo|complementary|search", re.I)}))
    signals["landmark_count_low"] = landmark_count < 3
    score, errors, warnings, notices, summary = compute_accessibility_score(signals)
    signals.update({"score": score, "errors": errors, "warnings": warnings, "notices": notices, "summary": summary})
    return signals


def apply_accessibility_signals_to_page(page: PageResult, signals: dict[str, Any], mode: str, source: str) -> None:
    page.accessibility_mode = mode
    page.accessibility_source = source
    page.accessibility_score = int(signals.get("score", page.accessibility_score) or 0)
    page.accessibility_error_count = int(signals.get("errors", 0) or 0)
    page.accessibility_warning_count = int(signals.get("warnings", 0) or 0)
    page.accessibility_notice_count = int(signals.get("notices", 0) or 0)
    page.a11y_duplicate_ids = int(signals.get("duplicate_ids", 0) or 0)
    page.a11y_missing_lang = bool(signals.get("missing_lang"))
    page.a11y_missing_main = bool(signals.get("missing_main"))
    page.a11y_multiple_main = bool(signals.get("multiple_main"))
    page.a11y_heading_skip_count = int(signals.get("heading_skip_count", 0) or 0)
    page.a11y_empty_links = int(signals.get("empty_links", 0) or 0)
    page.a11y_buttons_missing_name = int(signals.get("buttons_missing_name", 0) or 0)
    page.a11y_inputs_missing_name = int(signals.get("inputs_missing_name", 0) or 0)
    page.a11y_iframes_missing_title = int(signals.get("iframes_missing_title", 0) or 0)
    page.a11y_aria_reference_issues = int(signals.get("aria_reference_issues", 0) or 0)
    page.a11y_tables_missing_caption = int(signals.get("tables_missing_caption", 0) or 0)
    page.a11y_tap_target_issues = int(signals.get("tap_target_issues", 0) or 0)
    page.a11y_focusable_hidden = int(signals.get("focusable_hidden", 0) or 0)
    page.a11y_issue_summary = str(signals.get("summary", ""))[:500]
    if int(signals.get("low_contrast_flags", 0) or 0) > page.low_contrast_flags:
        page.low_contrast_flags = int(signals.get("low_contrast_flags", 0) or 0)
    # Stage 55: rendered contrast findings only come from the Playwright
    # snippet (mode == "rendered"); the static analyzer doesn't have the
    # computed-style data. We persist them regardless of the existing
    # low_contrast_flags so the issue group has selectors and text the
    # user can act on, not just a count.
    if mode == "rendered":
        aa_fail = int(signals.get("contrast_aa_fail_count", 0) or 0)
        aaa_fail = int(signals.get("contrast_aaa_fail_count", 0) or 0)
        page.rendered_contrast_aa_fail_count = aa_fail
        page.rendered_contrast_aaa_fail_count = aaa_fail
        findings = signals.get("contrast_findings")
        if isinstance(findings, list) and findings:
            try:
                import json as _json
                page.rendered_contrast_findings_json = _json.dumps(findings, ensure_ascii=False)[:8000]
            except Exception:
                page.rendered_contrast_findings_json = ""
    if int(signals.get("form_label_issues", 0) or 0) > page.form_label_issues:
        page.form_label_issues = int(signals.get("form_label_issues", 0) or 0)
    if int(signals.get("tables_missing_headers", 0) or 0) > page.tables_missing_headers:
        page.tables_missing_headers = int(signals.get("tables_missing_headers", 0) or 0)
