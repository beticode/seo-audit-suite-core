from __future__ import annotations

import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag

from analyzers.accessibility_static_analyzer import apply_accessibility_signals_to_page, compute_accessibility_score
from core.audit_models import PageResult
from analyzers.content_quality_analyzer import tokenize_words
from analyzers.onpage_head_analyzer import canonical_value
from services.url_safety import strip_fragment


def same_scope(base_netloc: str, candidate_netloc: str, include_subdomains: bool) -> bool:
    base_netloc = (base_netloc or "").lower()
    candidate_netloc = (candidate_netloc or "").lower()
    if not candidate_netloc:
        return True
    if candidate_netloc == base_netloc:
        return True
    return bool(include_subdomains and base_netloc and candidate_netloc.endswith("." + base_netloc))


def walk_dom_metrics(root: Tag) -> tuple[int, int, int]:
    stack: list[tuple[Tag, int]] = [(root, 1)]
    total_count = 0
    max_depth = 0
    max_width = 0
    while stack:
        node, depth = stack.pop()
        children = [child for child in node.children if isinstance(child, Tag)]
        total_count += 1
        max_depth = max(max_depth, depth)
        max_width = max(max_width, len(children))
        for child in children:
            stack.append((child, depth + 1))
    return total_count, max_depth, max_width


def normalize_compare_value(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip().lower()


def render_count_delta_pct(raw_value: int, rendered_value: int) -> float:
    if raw_value <= 0:
        return 100.0 if rendered_value > 0 else 0.0
    return round(((rendered_value - raw_value) / max(raw_value, 1)) * 100, 1)


def collect_dom_links(soup: BeautifulSoup, base_url: str, base_netloc: str, include_subdomains: bool) -> tuple[set[str], set[str], set[str]]:
    all_links: set[str] = set()
    internal_links: set[str] = set()
    external_links: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
            continue
        abs_url = strip_fragment(urljoin(base_url, href))
        parsed = urlparse(abs_url)
        if parsed.scheme not in {"http", "https"}:
            continue
        all_links.add(abs_url)
        if same_scope(base_netloc, parsed.netloc.lower(), include_subdomains):
            internal_links.add(abs_url)
        else:
            external_links.add(abs_url)
    return all_links, internal_links, external_links


def extract_render_signals_from_html(html: str, base_url: str, base_netloc: str, include_subdomains: bool) -> dict[str, Any]:
    soup = BeautifulSoup(html or "", "html.parser")
    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""
    meta_desc = soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
    meta_description = (meta_desc.get("content") or "").strip() if meta_desc else ""
    h1_tags = soup.find_all("h1")
    first_h1 = h1_tags[0].get_text(" ", strip=True) if h1_tags else ""
    canonical_tags = soup.find_all("link", rel=lambda v: v and "canonical" in str(v).lower())
    canonical = canonical_value(canonical_tags[0], base_url) if canonical_tags else ""
    robots_meta = soup.find("meta", attrs={"name": re.compile(r"robots", re.I)})
    robots = (robots_meta.get("content") or "").strip() if robots_meta else ""
    schema_jsonld_count = len(soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}))
    schema_microdata_count = len(soup.find_all(attrs={"itemtype": True}))
    all_links, internal_links, external_links = collect_dom_links(soup, base_url, base_netloc, include_subdomains)
    images = set()
    for img in soup.find_all("img"):
        src = (img.get("src") or img.get("data-src") or "").strip()
        if src and not src.startswith("data:"):
            images.add(strip_fragment(urljoin(base_url, src)))
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    words = tokenize_words(text)
    body_or_html = soup.body or soup.html or soup
    dom_nodes = 0
    if isinstance(body_or_html, Tag):
        try:
            dom_nodes, _dom_depth, _dom_width = walk_dom_metrics(body_or_html)
        except Exception:
            dom_nodes = 0
    return {
        "title": title,
        "meta_description": meta_description,
        "first_h1": first_h1,
        "canonical": canonical,
        "robots": robots,
        "schema_total": schema_jsonld_count + schema_microdata_count,
        "links": all_links,
        "internal_links": internal_links,
        "external_links": external_links,
        "images": images,
        "word_count": len(words),
        "text_snippet": text[:300],
        "dom_nodes": dom_nodes,
    }


def fetch_rendered_html(
    url: str,
    *,
    render_timeout_ms: int,
    render_wait_ms: int,
    user_agent: str,
    stop_requested: bool = False,
) -> dict[str, Any]:
    if stop_requested:
        raise RuntimeError("Tarama iptal edildi.")
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:
        raise RuntimeError("Playwright kurulu değil. requirements.txt sonrası: python -m playwright install chromium") from exc
    start = time.perf_counter()
    browser = None
    context = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=user_agent,
                viewport={"width": 1366, "height": 768},
                ignore_https_errors=True,
            )
            page = context.new_page()
            page.set_default_timeout(render_timeout_ms)
            page.goto(url, wait_until="domcontentloaded", timeout=render_timeout_ms)
            if render_wait_ms:
                page.wait_for_timeout(render_wait_ms)
            rendered_a11y: dict[str, Any] = {}
            try:
                rendered_a11y = page.evaluate(r'''() => {
                    const visible = (el) => {
                        const style = window.getComputedStyle(el);
                        const rect = el.getBoundingClientRect();
                        return style && style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 0 && rect.height > 0;
                    };
                    const text = (el) => (el.innerText || el.textContent || '').replace(/\s+/g,' ').trim();
                    const byId = (id) => id ? document.getElementById(id) : null;
                    const nameFor = (el) => {
                        const bits = [];
                        ['aria-label','title','alt','value'].forEach(a => { const v = el.getAttribute(a); if (v) bits.push(v); });
                        const labelled = (el.getAttribute('aria-labelledby') || '').trim().split(/\s+/).filter(Boolean);
                        labelled.forEach(id => { const ref = byId(id); if (ref) bits.push(text(ref)); });
                        bits.push(text(el));
                        el.querySelectorAll && el.querySelectorAll('img[alt]').forEach(img => bits.push(img.getAttribute('alt') || ''));
                        return bits.join(' ').replace(/\s+/g,' ').trim();
                    };
                    const parseRgb = (value) => {
                        const m = String(value || '').match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/i);
                        return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
                    };
                    const lum = (rgb) => {
                        const c = rgb.map(v => { v = v / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
                        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
                    };
                    const ratio = (a,b) => {
                        if (!a || !b) return 21;
                        const la = lum(a), lb = lum(b), hi = Math.max(la,lb), lo = Math.min(la,lb);
                        return (hi + 0.05) / (lo + 0.05);
                    };
                    const all = Array.from(document.querySelectorAll('*'));
                    const ids = all.map(el => el.id).filter(Boolean);
                    const idCounts = ids.reduce((acc,id) => (acc[id]=(acc[id]||0)+1, acc), {});
                    const duplicateIds = Object.values(idCounts).filter(c => c > 1).reduce((a,c) => a + c - 1, 0);
                    const mainCount = document.querySelectorAll('main').length;
                    let headingSkips = 0, prevHeading = 0;
                    Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).forEach(h => {
                        const level = Number(h.tagName.substring(1));
                        if (prevHeading && level > prevHeading + 1) headingSkips++;
                        prevHeading = level;
                    });
                    const emptyLinks = Array.from(document.querySelectorAll('a[href]')).filter(a => !nameFor(a)).length;
                    const buttonsMissing = Array.from(document.querySelectorAll('button,input[type="button"],input[type="submit"],input[type="reset"],input[type="image"]')).filter(b => !nameFor(b)).length;
                    const controls = Array.from(document.querySelectorAll('input,select,textarea')).filter(el => !['hidden','submit','button','reset'].includes((el.getAttribute('type')||'').toLowerCase()));
                    const formLabelIssues = controls.filter(el => {
                        const id = el.id;
                        return !(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || (id && document.querySelector(`label[for="${CSS.escape(id)}"]`)));
                    }).length;
                    const inputsMissingName = controls.filter(el => !nameFor(el) && !el.getAttribute('placeholder')).length;
                    const ariaRefs = ['aria-labelledby','aria-describedby'].reduce((count, attr) => {
                        document.querySelectorAll(`[${attr}]`).forEach(el => {
                            (el.getAttribute(attr)||'').trim().split(/\s+/).filter(Boolean).forEach(id => { if (!byId(id)) count++; });
                        });
                        return count;
                    }, 0);
                    const lowContrast = Array.from(document.querySelectorAll('body,main,article,section,p,li,a,button,label,h1,h2,h3,h4,h5,h6,td,th,span')).filter(visible).slice(0,300).filter(el => {
                        const cs = window.getComputedStyle(el);
                        return ratio(parseRgb(cs.color), parseRgb(cs.backgroundColor)) < 4.5;
                    }).length;
                    // Stage 55: contrast findings with sample list, parent
                    // background resolution and WCAG threshold awareness.
                    // The original lowContrast count above stays for
                    // backwards-compat with existing fields; this block
                    // builds the structured payload the new issue group
                    // and report panel use.
                    const resolveBg = (el) => {
                        let cur = el;
                        while (cur && cur !== document.documentElement) {
                            const cs = window.getComputedStyle(cur);
                            const rgb = parseRgb(cs.backgroundColor);
                            // rgba(0,0,0,0) — fully transparent → climb up
                            const alphaMatch = String(cs.backgroundColor || '').match(/rgba?\([^)]+,\s*([\d.]+)\)/);
                            const alpha = alphaMatch ? Number(alphaMatch[1]) : 1;
                            if (rgb && alpha > 0.05) return rgb;
                            cur = cur.parentElement;
                        }
                        return [255, 255, 255]; // assume white page background as fallback
                    };
                    const cssPath = (el) => {
                        if (!el || !el.tagName) return '';
                        if (el.id) return el.tagName.toLowerCase() + '#' + el.id;
                        const parts = [];
                        let node = el;
                        let depth = 0;
                        while (node && node.tagName && depth < 4) {
                            let piece = node.tagName.toLowerCase();
                            if (node.classList && node.classList.length) {
                                piece += '.' + Array.from(node.classList).slice(0,2).join('.');
                            }
                            parts.unshift(piece);
                            if (node.id) { parts[0] = node.tagName.toLowerCase() + '#' + node.id; break; }
                            node = node.parentElement;
                            depth++;
                        }
                        return parts.join(' > ');
                    };
                    const contrastCandidates = Array.from(document.querySelectorAll('p,li,a,button,label,h1,h2,h3,h4,h5,h6,td,th,span,strong,em'))
                        .filter(visible)
                        .filter(el => {
                            const t = text(el);
                            return t.length >= 3 && t.length <= 300;
                        })
                        .slice(0, 400);
                    const contrastFindings = [];
                    let aaFailCount = 0;
                    let aaaFailCount = 0;
                    for (const el of contrastCandidates) {
                        const cs = window.getComputedStyle(el);
                        const fg = parseRgb(cs.color);
                        if (!fg) continue;
                        const bg = resolveBg(el);
                        const r = ratio(fg, bg);
                        if (r >= 21) continue;
                        // WCAG large text: >=18pt (~24px) or >=14pt bold (~18.66px bold)
                        const fontSizePx = parseFloat(cs.fontSize) || 16;
                        const fontWeight = parseInt(cs.fontWeight, 10) || 400;
                        const isLarge = fontSizePx >= 24 || (fontSizePx >= 18.66 && fontWeight >= 700);
                        const aaThreshold = isLarge ? 3.0 : 4.5;
                        const aaaThreshold = isLarge ? 4.5 : 7.0;
                        const aaFail = r < aaThreshold;
                        const aaaFail = r < aaaThreshold;
                        if (aaFail) aaFailCount++;
                        if (aaaFail) aaaFailCount++;
                        if (aaFail && contrastFindings.length < 20) {
                            contrastFindings.push({
                                selector: cssPath(el),
                                tag: el.tagName.toLowerCase(),
                                text: text(el).slice(0, 80),
                                color: cs.color,
                                background: 'rgb(' + bg.join(',') + ')',
                                ratio: Math.round(r * 100) / 100,
                                font_size_px: Math.round(fontSizePx * 10) / 10,
                                font_weight: fontWeight,
                                is_large_text: isLarge,
                                aa_threshold: aaThreshold,
                                wcag_aa_fail: aaFail,
                                wcag_aaa_fail: aaaFail,
                            });
                        }
                    }
                    const tapTargets = Array.from(document.querySelectorAll('a,button,input,select,textarea,[role="button"],[tabindex]')).filter(visible).filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width < 24 || r.height < 24;
                    }).length;
                    const focusableHidden = Array.from(document.querySelectorAll('[aria-hidden="true"] a,[aria-hidden="true"] button,[aria-hidden="true"] input,[aria-hidden="true"] select,[aria-hidden="true"] textarea,[aria-hidden="true"] [tabindex]')).length;
                    const tables = Array.from(document.querySelectorAll('table'));
                    return {
                        missing_lang: !document.documentElement.getAttribute('lang'),
                        missing_main: mainCount === 0,
                        multiple_main: mainCount > 1,
                        duplicate_ids: duplicateIds,
                        heading_skip_count: headingSkips,
                        empty_links: emptyLinks,
                        buttons_missing_name: buttonsMissing,
                        form_label_issues: formLabelIssues,
                        inputs_missing_name: inputsMissingName,
                        iframes_missing_title: Array.from(document.querySelectorAll('iframe')).filter(f => !f.getAttribute('title')).length,
                        aria_reference_issues: ariaRefs,
                        tables_missing_headers: tables.filter(t => !t.querySelector('th')).length,
                        tables_missing_caption: tables.filter(t => !t.querySelector('caption')).length,
                        low_contrast_flags: lowContrast,
                        contrast_aa_fail_count: aaFailCount,
                        contrast_aaa_fail_count: aaaFailCount,
                        contrast_findings: contrastFindings,
                        tap_target_issues: tapTargets,
                        focusable_hidden: focusableHidden,
                        skip_link_missing: !document.querySelector('a[href^="#main"],a[href^="#content"],a.skip-link,.skip-link'),
                        landmark_count_low: (document.querySelectorAll('header,nav,main,footer,aside,[role="banner"],[role="navigation"],[role="main"],[role="contentinfo"],[role="complementary"],[role="search"]').length < 3)
                    };
                }''') or {}
                score, errors, warnings, notices, summary = compute_accessibility_score(rendered_a11y)
                rendered_a11y.update({"score": score, "errors": errors, "warnings": warnings, "notices": notices, "summary": summary})
            except Exception as a11y_exc:
                rendered_a11y = {"error": str(a11y_exc)[:240]}
            rendered_html = page.content()
            rendered_url = strip_fragment(page.url or url)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {"html": rendered_html, "url": rendered_url, "ms": elapsed_ms, "a11y": rendered_a11y}
    except Exception as exc:
        msg = str(exc)
        if "Executable doesn't exist" in msg or "playwright install" in msg or "BrowserType.launch" in msg:
            raise RuntimeError("Playwright Chromium eksik. Komut: python -m playwright install chromium") from exc
        if exc.__class__.__name__ == "TimeoutError" or "Timeout" in msg:
            raise RuntimeError(f"Render timeout: {render_timeout_ms} ms") from exc
        raise RuntimeError(msg[:500]) from exc
    finally:
        try:
            if context:
                context.close()
        except Exception:
            pass
        try:
            if browser:
                browser.close()
        except Exception:
            pass


def render_and_compare(
    url: str,
    raw_html: str,
    base_netloc: str,
    *,
    include_subdomains: bool,
    render_timeout_ms: int,
    render_wait_ms: int,
    user_agent: str,
    stop_requested: bool = False,
) -> dict[str, Any]:
    rendered_payload = fetch_rendered_html(
        url,
        render_timeout_ms=render_timeout_ms,
        render_wait_ms=render_wait_ms,
        user_agent=user_agent,
        stop_requested=stop_requested,
    )
    rendered_html = rendered_payload.get("html") or ""
    raw = extract_render_signals_from_html(raw_html, url, base_netloc, include_subdomains)
    rendered = extract_render_signals_from_html(rendered_html, rendered_payload.get("url") or url, base_netloc, include_subdomains)
    raw_links = raw.get("links") or set()
    rendered_links = rendered.get("links") or set()
    raw_internal = raw.get("internal_links") or set()
    rendered_internal = rendered.get("internal_links") or set()
    raw_external = raw.get("external_links") or set()
    rendered_external = rendered.get("external_links") or set()
    raw_images = raw.get("images") or set()
    rendered_images = rendered.get("images") or set()
    extra_internal = sorted(rendered_internal - raw_internal)
    extra_external = sorted(rendered_external - raw_external)
    extra_images = sorted(rendered_images - raw_images)
    raw_words = int(raw.get("word_count") or 0)
    rendered_words = int(rendered.get("word_count") or 0)
    text_delta = rendered_words - raw_words
    text_delta_pct = render_count_delta_pct(raw_words, rendered_words)
    title_changed = normalize_compare_value(raw.get("title")) != normalize_compare_value(rendered.get("title"))
    meta_changed = normalize_compare_value(raw.get("meta_description")) != normalize_compare_value(rendered.get("meta_description"))
    h1_changed = normalize_compare_value(raw.get("first_h1")) != normalize_compare_value(rendered.get("first_h1"))
    canonical_changed = normalize_compare_value(raw.get("canonical")) != normalize_compare_value(rendered.get("canonical"))
    robots_changed = normalize_compare_value(raw.get("robots")) != normalize_compare_value(rendered.get("robots"))
    schema_delta = int(rendered.get("schema_total") or 0) - int(raw.get("schema_total") or 0)
    body_changed = bool(
        abs(text_delta) >= 80
        or abs(text_delta_pct) >= 40
        or len(extra_internal) >= 5
        or title_changed
        or meta_changed
        or h1_changed
        or canonical_changed
        or robots_changed
    )
    return {
        "status": "ok",
        "render_ms": int(rendered_payload.get("ms") or 0),
        "rendered_url": rendered_payload.get("url") or url,
        "raw_title": raw.get("title") or "",
        "rendered_title": rendered.get("title") or "",
        "title_changed": title_changed,
        "meta_changed": meta_changed,
        "h1_changed": h1_changed,
        "canonical_changed": canonical_changed,
        "robots_changed": robots_changed,
        "body_changed": body_changed,
        "word_delta": text_delta,
        "word_delta_pct": text_delta_pct,
        "links_delta": len(rendered_links) - len(raw_links),
        "images_delta": len(rendered_images) - len(raw_images),
        "schema_delta": schema_delta,
        "extra_internal_links": extra_internal,
        "extra_external_links": extra_external,
        "extra_images": extra_images,
        "rendered_text_snippet": rendered.get("text_snippet") or "",
        "render_dom_nodes": int(rendered.get("dom_nodes") or 0),
        "accessibility": rendered_payload.get("a11y") or {},
    }


def apply_render_result(page: PageResult, result: dict[str, Any], accessibility_mode: str) -> None:
    page.render_status = result.get("status") or "unknown"
    page.render_error = result.get("error") or ""
    page.render_ms = result.get("render_ms")
    page.render_dom_nodes = int(result.get("render_dom_nodes") or 0)
    page.raw_title = result.get("raw_title") or page.title or ""
    page.rendered_title = result.get("rendered_title") or ""
    page.render_title_changed = bool(result.get("title_changed"))
    page.render_meta_description_changed = bool(result.get("meta_changed"))
    page.render_h1_changed = bool(result.get("h1_changed"))
    page.render_canonical_changed = bool(result.get("canonical_changed"))
    page.render_robots_changed = bool(result.get("robots_changed"))
    page.render_body_changed_likely = bool(result.get("body_changed"))
    page.render_text_word_delta = int(result.get("word_delta") or 0)
    page.render_text_word_delta_pct = float(result.get("word_delta_pct") or 0.0)
    page.render_links_delta = int(result.get("links_delta") or 0)
    page.render_images_delta = int(result.get("images_delta") or 0)
    page.render_schema_delta = int(result.get("schema_delta") or 0)
    page.render_extra_internal_links = len(result.get("extra_internal_links") or [])
    page.render_extra_external_links = len(result.get("extra_external_links") or [])
    page.render_extra_image_count = len(result.get("extra_images") or [])
    page.render_extra_internal_link_sample = " | ".join((result.get("extra_internal_links") or [])[:10])
    page.rendered_text_snippet = result.get("rendered_text_snippet") or ""
    if accessibility_mode == "rendered" and isinstance(result.get("accessibility"), dict):
        apply_accessibility_signals_to_page(page, result.get("accessibility") or {}, accessibility_mode, "rendered")
