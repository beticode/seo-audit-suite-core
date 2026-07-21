from __future__ import annotations

import re
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from core.audit_models import ImageRow, LinkRow, PageResult
from analyzers.content_quality_analyzer import detect_link_position, is_generic_anchor_text, tokenize_words
from services.url_safety import strip_fragment

GENERIC_IMAGE_PATTERNS = [
    r"^(img|image|dsc|pict|photo|screenshot|whatsapp-image|ekran-goruntusu|file)[-_ ]?\d*",
    r"^pxl_\d+",
    r"^wp-image-\d+",
    r"^untitled",
    r"^resim",
    r"^gorsel",
    r"^image\d*$",
]


def same_scope(base_netloc: str, candidate_netloc: str, include_subdomains: bool) -> bool:
    base = (base_netloc or "").lower().split(":")[0]
    cand = (candidate_netloc or "").lower().split(":")[0]
    if not base or not cand:
        return False
    if cand == base:
        return True
    if include_subdomains and cand.endswith("." + base):
        return True
    return False


def image_filename_details(src: str) -> tuple[str, bool, str]:
    parsed = urlparse(src or "")
    filename = (parsed.path or "").rstrip("/").split("/")[-1]
    if not filename:
        return "", False, "Dosya adı yok."
    stem = filename.rsplit(".", 1)[0].lower()
    stem = re.sub(r"%[0-9a-f]{2}", "-", stem)
    cleaned = re.sub(r"[^a-z0-9çğıöşü-]+", "-", stem).strip("-")
    if len(cleaned) < 4:
        return filename, False, "Dosya adı çok kısa veya anlamsız."
    if any(re.match(pattern, cleaned) for pattern in GENERIC_IMAGE_PATTERNS):
        return filename, False, "Dosya adı jenerik/kamera çıktısı gibi görünüyor."
    if re.fullmatch(r"\d+", cleaned):
        return filename, False, "Dosya adı yalnız sayı içeriyor."
    return filename, True, ""




def classify_empty_alt(img: Any, src: str) -> tuple[str, bool, str]:
    """Classify an empty alt using conservative DOM context heuristics.

    Empty alt is correct for decorative images, but it needs review when the image
    is functional or appears to carry content. The classifier avoids treating every
    alt="" as a failure.
    """
    role = str(img.get("role") or "").strip().lower()
    aria_hidden = str(img.get("aria-hidden") or "").strip().lower() == "true"
    class_blob = " ".join(img.get("class") or []).lower()
    parent_link = img.find_parent(["a", "button"]) if hasattr(img, "find_parent") else None
    if parent_link is not None:
        parent_text = parent_link.get_text(" ", strip=True)
        accessible_name = str(parent_link.get("aria-label") or parent_link.get("title") or "").strip()
        if not parent_text and not accessible_name:
            return "functional", True, "Bağlantı/düğmenin tek içeriği görsel; erişilebilir adı yok."
        return "decorative", False, "Bağlantı/düğme erişilebilir adını metin veya aria-label sağlıyor."
    if role in {"presentation", "none"} or aria_hidden:
        return "decorative", False, "role/aria-hidden görseli dekoratif olarak işaretliyor."
    if re.search(r"(?:^|\s)(icon|ikon|decorative|dekoratif|spacer|separator|bullet|ornament)(?:\s|$)", class_blob):
        return "decorative", False, "CSS sınıfı dekoratif kullanım sinyali veriyor."
    src_path = urlparse(src or "").path.lower()
    if re.search(r"(?:^|[-_/])(spacer|separator|bullet|ornament)(?:[-_.]|$)", src_path):
        return "decorative", False, "Dosya adı dekoratif varlık sinyali veriyor."
    return "informative_unknown", True, "Boş alt dekoratif olduğuna dair güvenilir sinyal bulunamadı."


def analyze_links_and_images(
    page: PageResult,
    soup: BeautifulSoup,
    *,
    final_url: str,
    base_netloc: str,
    include_subdomains: bool,
    in_segment_fn: Callable[[str], bool],
    depth: int,
) -> tuple[list[str], list[LinkRow], list[ImageRow], set[str]]:
    """Populate link/image counters and return discovered crawl URLs plus row objects."""
    discovered: list[str] = []
    links: list[LinkRow] = []
    images: list[ImageRow] = []
    third_party_domains: set[str] = set()

    internal = 0
    external = 0
    nofollow_links = 0
    rel_home = rel_alt = rel_noopener = rel_noreferrer = 0

    for a in soup.find_all("a", href=True):
        href = a.get("href", "").strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        abs_url = strip_fragment(urljoin(final_url, href))
        parsed = urlparse(abs_url)
        if parsed.scheme not in ("http", "https"):
            continue
        rel_values = " ".join(a.get("rel", [])) if isinstance(a.get("rel"), list) else str(a.get("rel") or "")
        rel_lower = rel_values.lower()
        nofollow = "nofollow" in rel_lower
        if nofollow:
            nofollow_links += 1
        if "home" in rel_lower:
            rel_home += 1
        if "alternate" in rel_lower:
            rel_alt += 1
        if "noopener" in rel_lower:
            rel_noopener += 1
        if "noreferrer" in rel_lower:
            rel_noreferrer += 1
        is_internal = same_scope(base_netloc, parsed.netloc, include_subdomains)
        position = detect_link_position(a)
        if is_internal:
            internal += 1
            if position == "content":
                page.content_internal_links += 1
            elif position == "nav":
                page.nav_internal_links += 1
            elif position == "footer":
                page.footer_internal_links += 1
            elif position == "header":
                page.header_internal_links += 1
            elif position == "aside":
                page.aside_internal_links += 1
            else:
                page.other_internal_links += 1
            if in_segment_fn(abs_url):
                discovered.append(abs_url)
        else:
            external += 1
            if parsed.netloc:
                third_party_domains.add(parsed.netloc)
        text_value = a.get_text(" ", strip=True)
        links.append(LinkRow(
            source_url=final_url,
            target_url=abs_url,
            type="Image" if a.find("img") else "Text",
            text=text_value,
            scope="Internal" if is_internal else "External",
            nofollow=nofollow,
            depth=depth,
            position=position,
            anchor_word_count=len(tokenize_words(text_value)),
            generic_anchor=is_generic_anchor_text(text_value),
        ))

    page.internal_links = internal
    page.external_links = external
    page.nofollow_links = nofollow_links
    page.rel_home_count = rel_home
    page.rel_alternate_count = rel_alt
    page.rel_noopener_count = rel_noopener
    page.rel_noreferrer_count = rel_noreferrer
    page.links_ratio = f"{internal}:{external}" if external else (f"{internal}:0" if internal else "0:0")

    img_tags = soup.find_all("img")
    page.image_count = len(img_tags)
    for img in img_tags:
        alt_attr_exists = img.has_attr("alt")
        alt = (img.get("alt") or "").strip()
        width = (img.get("width") or "").strip()
        height = (img.get("height") or "").strip()
        inline_style = (img.get("style") or "").strip().lower()
        aspect_ratio_reserved = bool(width and height) or "aspect-ratio" in inline_style
        loading = (img.get("loading") or "").strip().lower()
        fetchp = (img.get("fetchpriority") or "").strip().lower()
        src = urljoin(final_url, img.get("src") or "")
        src_lower = src.lower()
        # Stage 43: if the <img> is wrapped in <picture>, inspect <source>
        # elements so a properly served AVIF/WebP via <source> does not
        # generate a false-positive "legacy format" or "missing srcset".
        picture_parent = img.find_parent("picture") if hasattr(img, "find_parent") else None
        picture_modern = False
        picture_has_srcset = False
        if picture_parent is not None:
            for source_tag in picture_parent.find_all("source"):
                source_type = (source_tag.get("type") or "").lower()
                source_srcset = (source_tag.get("srcset") or "").lower()
                if source_type in {"image/avif", "image/webp", "image/jxl"}:
                    picture_modern = True
                elif ".avif" in source_srcset or ".webp" in source_srcset or ".jxl" in source_srcset:
                    picture_modern = True
                if source_tag.get("srcset"):
                    picture_has_srcset = True
        missing_alt = not alt_attr_exists
        alt_classification = "descriptive"
        alt_review_needed = False
        alt_reason = "Açıklayıcı alt metin mevcut."
        if missing_alt:
            page.images_missing_alt += 1
            alt_classification = "missing"
            alt_review_needed = True
            alt_reason = "Alt niteliği HTML içinde hiç bulunmuyor."
        elif not alt:
            alt_classification, alt_review_needed, alt_reason = classify_empty_alt(img, src)
            if alt_review_needed:
                page.empty_alt_images += 1
        if not aspect_ratio_reserved:
            page.images_missing_dimensions += 1
        if loading == "lazy":
            page.lazy_images += 1
        if loading == "eager":
            page.eager_images += 1
        if src_lower.endswith((".webp", ".avif", ".jxl")) or picture_modern:
            page.modern_images += 1
        srcset_present = bool(img.get("srcset") or img.get("sizes") or picture_has_srcset)
        image_path = src_lower.split("?")[0]
        image_format = image_path.rsplit(".", 1)[-1].upper() if "." in image_path else "-"
        is_svg = image_format.lower() == "svg"
        is_logo_like = bool(re.search(r"logo|icon|sprite|favicon", image_path))
        srcset_applicable = not is_svg and not is_logo_like
        if srcset_present:
            page.responsive_images += 1
        elif srcset_applicable:
            page.images_without_srcset += 1
        if fetchp == "high":
            page.fetchpriority_high = True
        parsed_src = urlparse(src)
        if parsed_src.netloc and not same_scope(base_netloc, parsed_src.netloc, include_subdomains):
            third_party_domains.add(parsed_src.netloc)
        if not srcset_applicable:
            srcset_reason = "SVG veya logo benzeri varlıkta srcset çoğu durumda gerekli değildir."
        elif picture_has_srcset:
            srcset_reason = "Üst <picture> elementindeki <source> srcset karşılıyor."
        else:
            srcset_reason = ""
        filename, seo_friendly_filename, filename_reason = image_filename_details(src)
        if not seo_friendly_filename:
            page.generic_image_filenames += 1
        images.append(ImageRow(
            page_url=final_url,
            src=src,
            alt=alt,
            width=width,
            height=height,
            format=image_format,
            loading=loading or "-",
            fetchpriority=fetchp or "-",
            has_srcset=srcset_present,
            missing_alt=missing_alt,
            missing_dimensions=not aspect_ratio_reserved,
            empty_alt=bool(alt_attr_exists and not alt),
            alt_classification=alt_classification,
            alt_review_needed=alt_review_needed,
            alt_reason=alt_reason,
            srcset_applicable=srcset_applicable,
            srcset_reason=srcset_reason,
            filename=filename,
            seo_friendly_filename=seo_friendly_filename,
            filename_reason=filename_reason,
            is_svg=is_svg,
        ))

    return list(dict.fromkeys(discovered)), links, images, third_party_domains
