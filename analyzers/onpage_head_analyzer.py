from __future__ import annotations

import re
import unicodedata
from typing import Callable, Optional
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup, Tag

from core.audit_models import PageResult
from analyzers.technical_seo_analyzer import META_FONT_PX, TITLE_FONT_PX, approximate_pixel_width, is_title_too_short, is_valid_hreflang, trim_to_pixel
from services.url_safety import strip_fragment

LANG_PATH_RE = re.compile(r"/(tr|en|de|fr|es|ar|ru|it|pt|nl|pl|fa|uk|ja|zh|ko)(/|$)", re.I)
TURKISH_URL_RE = re.compile(r"[şŞğĞüÜçÇöÖıİ]", re.UNICODE)




def detect_url_encoding_issue(url: str) -> tuple[bool, str]:
    parsed = urlparse(url or "")
    raw = " ".join([parsed.path or "", parsed.query or ""])
    invalid_percent = re.search(r"%(?![0-9A-Fa-f]{2})", raw)
    if invalid_percent:
        return True, "Geçersiz veya yarım percent-encoding dizisi bulundu."
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return True, "URL kontrol karakteri içeriyor."
    decodedish = raw
    nfc = unicodedata.normalize("NFC", decodedish)
    if nfc != decodedish:
        return True, "Unicode normalizasyonu NFC biçiminde değil; duplicate URL riski oluşabilir."
    # Mixed escaped/unescaped representation of the same common separators often
    # creates duplicate variants. UTF-8 letters themselves are valid and pass.
    if re.search(r"%(?:2f|3f|23|26|3d)", raw, re.I):
        return True, "URL ayırıcı karakterleri percent-encoded; farklı varyant riski var."
    return False, ""


def canonical_value(link: Optional[Tag], base_url: str = "") -> str:
    raw = (link.get("href") or "").strip() if link else ""
    if not raw:
        return ""
    absolute = strip_fragment(urljoin(base_url, raw)) if base_url else strip_fragment(raw)
    parsed = urlparse(absolute)
    path = parsed.path or "/"
    return urlunparse((parsed.scheme, parsed.netloc, path, parsed.params, parsed.query, ""))


def apply_head_onpage_signals(
    page: PageResult,
    soup: BeautifulSoup,
    *,
    final_url: str,
    response_headers: dict[str, str] | object,
    keyword_hits_fn: Callable[[str], int] | None = None,
    html_lower: str = "",
) -> None:
    """Populate head, robots, canonical, heading, hreflang and semantic on-page fields.

    This module is deliberately deterministic and network-free; it only reads the
    parsed HTML and response headers. Keeping it separate makes _parse_page()
    smaller and makes title/meta/canonical regressions easier to test.
    """
    keyword_hits_fn = keyword_hits_fn or (lambda _text: 0)

    title_tag = soup.find("title")
    page.title = title_tag.get_text(strip=True) if title_tag else ""
    page.title_length = len(page.title)
    page.title_keyword_hits = keyword_hits_fn(page.title)

    meta_desc = soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
    page.meta_description = (meta_desc.get("content") or "").strip() if meta_desc else ""
    page.meta_description_length = len(page.meta_description)
    page.meta_keyword_hits = keyword_hits_fn(page.meta_description)

    page.title_pixel_width = approximate_pixel_width(page.title, TITLE_FONT_PX)
    page.meta_pixel_width = approximate_pixel_width(page.meta_description, META_FONT_PX)
    page.serp_title_preview = trim_to_pixel(page.title, 600, TITLE_FONT_PX)
    page.serp_meta_preview = trim_to_pixel(page.meta_description, 960, META_FONT_PX)
    page.title_too_long = page.title_pixel_width > 600
    page.meta_too_short = bool(page.meta_description) and page.meta_description_length < 70
    page.meta_too_long = page.meta_pixel_width > 960

    path = urlparse(final_url).path or ""
    page.uppercase_url = path != path.lower()
    page.turkish_chars_in_url = bool(TURKISH_URL_RE.search(path))
    page.url_encoding_issue, page.url_encoding_reason = detect_url_encoding_issue(final_url)

    h1_tags = soup.find_all("h1")
    h2_tags = soup.find_all("h2")
    page.first_h1 = h1_tags[0].get_text(" ", strip=True) if h1_tags else ""
    page.title_too_short = is_title_too_short(page.title, page.first_h1)
    page.first_h2 = h2_tags[0].get_text(" ", strip=True) if h2_tags else ""
    for level in range(1, 7):
        setattr(page, f"h{level}_count", len(soup.find_all(f"h{level}")))

    heading_levels = [int(tag.name[1]) for tag in soup.find_all(re.compile(r"^h[1-6]$"))]
    prev = 0
    page.heading_hierarchy_ok = True
    for level in heading_levels:
        if prev and level > prev + 1:
            page.heading_hierarchy_ok = False
            break
        prev = level

    canonical_tags = soup.find_all("link", rel=lambda value: value and "canonical" in str(value).lower())
    canonical = canonical_tags[0] if canonical_tags else None
    page.canonical_count = len(canonical_tags)
    page.multiple_canonical = page.canonical_count > 1
    page.canonical = canonical_value(canonical, final_url)
    page.canonical_target_url = page.canonical
    page.non_self_canonical = bool(page.canonical and strip_fragment(page.canonical) != strip_fragment(final_url))

    robots_meta = soup.find("meta", attrs={"name": re.compile(r"robots", re.I)})
    page.robots_meta = (robots_meta.get("content") or "").strip() if robots_meta else ""
    get_header = getattr(response_headers, "get", None)
    x_robots_tag = (get_header("X-Robots-Tag") if callable(get_header) else "") or ""
    x_robots_tag = str(x_robots_tag).strip()
    page.x_robots_tag = x_robots_tag
    if x_robots_tag:
        page.robots_meta = ", ".join([part for part in [page.robots_meta, f"X-Robots-Tag: {x_robots_tag}"] if part])
    robots_signal = " ".join([page.robots_meta, x_robots_tag]).lower()
    page.noarchive_directive = "noarchive" in robots_signal
    page.nosnippet_directive = "nosnippet" in robots_signal
    page.noimageindex_directive = "noimageindex" in robots_signal
    page.unavailable_after_directive = "unavailable_after" in robots_signal
    page.indexable = "noindex" if "noindex" in robots_signal else "indexable"

    page.viewport_found = bool(soup.find("meta", attrs={"name": re.compile(r"viewport", re.I)}))
    page.charset_found = bool(soup.find("meta", attrs={"charset": True}))
    page.favicon_found = bool(soup.find("link", rel=lambda value: value and "icon" in str(value).lower()))
    page.og_found = bool(soup.find("meta", attrs={"property": re.compile(r"^og:", re.I)}))
    page.twitter_found = bool(soup.find("meta", attrs={"name": re.compile(r"^twitter:", re.I)}))
    page.social_meta_count = len(soup.find_all("meta", attrs={"property": re.compile(r"^og:", re.I)})) + len(soup.find_all("meta", attrs={"name": re.compile(r"^twitter:", re.I)}))
    page.theme_color_found = bool(soup.find("meta", attrs={"name": re.compile(r"theme-color", re.I)}))

    hreflang_links = [tag for tag in soup.find_all("link", rel=lambda value: value and "alternate" in str(value).lower()) if tag.get("hreflang")]
    page.hreflang_count = len(hreflang_links)
    page.invalid_hreflang_count = sum(1 for tag in hreflang_links if not is_valid_hreflang(tag.get("hreflang") or ""))
    page.x_default_found = any((tag.get("hreflang") or "").strip().lower() == "x-default" for tag in hreflang_links)
    page.hreflang_urls = " | ".join(sorted({urljoin(final_url, tag.get("href")) for tag in hreflang_links if tag.get("href")})[:10])

    cl = soup.find("meta", attrs={"http-equiv": re.compile(r"content-language", re.I)}) or soup.find("meta", attrs={"name": re.compile(r"content-language", re.I)})
    page.content_language = (cl.get("content") or "").strip() if cl else ""
    page.lang_attr = (soup.html.get("lang") or "").strip() if soup.html else ""
    path_lower = path.lower()
    page.multilingual_url = bool(LANG_PATH_RE.search(path_lower)) or len(hreflang_links) > 0

    rel_next = soup.find("link", rel=lambda value: value and "next" in str(value).lower())
    rel_prev = soup.find("link", rel=lambda value: value and "prev" in str(value).lower())
    page.pagination_next = urljoin(final_url, rel_next.get("href")) if rel_next and rel_next.get("href") else ""
    page.pagination_prev = urljoin(final_url, rel_prev.get("href")) if rel_prev and rel_prev.get("href") else ""
    page.has_pagination = bool(page.pagination_next or page.pagination_prev)

    breadcrumb_nav = bool(soup.find("nav", attrs={"aria-label": re.compile(r"breadcrumb", re.I)}))
    breadcrumb_class = bool(soup.select('.breadcrumb, .breadcrumbs, .mod-breadcrumbs, nav[class*="breadcrumb"], ol[class*="breadcrumb"], ul[class*="breadcrumb"]'))
    breadcrumb_text = bool(soup.find(string=re.compile(r"buradasınız|breadcrumb", re.I)))
    page.breadcrumb_schema_found = bool(soup.select('[itemtype*="BreadcrumbList"]')) or ('"@type":"breadcrumblist"' in html_lower or '"@type": "breadcrumblist"' in html_lower)
    page.breadcrumb_found = page.breadcrumb_schema_found or breadcrumb_nav or breadcrumb_class or breadcrumb_text

    page.header_found = bool(soup.find("header"))
    page.nav_found = bool(soup.find("nav"))
    page.main_found = bool(soup.find("main"))
    page.article_found = bool(soup.find("article"))
    page.section_found = bool(soup.find("section"))
    page.footer_found = bool(soup.find("footer"))
    page.aside_found = bool(soup.find("aside"))
    page.semantic_html_score = sum(
        1
        for flag in [
            page.header_found,
            page.nav_found,
            page.main_found,
            page.article_found,
            page.section_found,
            page.footer_found,
            page.aside_found,
        ]
        if flag
    )
