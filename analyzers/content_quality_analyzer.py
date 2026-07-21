from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup, Tag

WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-žЀ-ӿÇĞİÖŞÜçğıöşü0-9]+", re.UNICODE)
GENERIC_ANCHOR_PATTERNS = [r"^click here$", r"^read more$", r"^learn more$", r"^more$", r"^devamını oku$", r"^devamı$", r"^buraya tıkla$", r"^incele$", r"^detay$", r"^detaylar$", r"^link$"]
OFFICIAL_SOURCE_DOMAINS = (
    "gov.tr", "gov", "europa.eu", "eur-lex.europa.eu", "ec.europa.eu",
    "tkdk.gov.tr", "tarimorman.gov.tr", "ab.gov.tr", "resmigazete.gov.tr",
    "mevzuat.gov.tr", "yok.gov.tr", "who.int", "fao.org", "woah.org", "oie.int"
)
ACADEMIC_SOURCE_DOMAINS = (
    "edu.tr", "edu", "dergipark.org.tr", "yok.gov.tr", "tez.yok.gov.tr",
    "scholar.google", "pubmed.ncbi.nlm.nih.gov", "ncbi.nlm.nih.gov", "doi.org",
    "researchgate.net", "springer.com", "cambridge.org", "sciencedirect.com",
    "tandfonline.com", "wiley.com", "mdpi.com"
)
WEAK_SOURCE_DOMAINS = (
    "wikipedia.org", "blogspot.", "wordpress.com", "medium.com", "facebook.com",
    "x.com", "twitter.com", "instagram.com", "youtube.com", "tiktok.com"
)
SOURCE_HEADING_RE = re.compile(r"\b(kaynak(?:ça|lar)?|referans(?:lar)?|bibliyografya|dipnot|atıf|references|bibliography|sources)\b", re.I)
QUESTION_RE = re.compile(r"\?\s*$")


def jaccard_similarity(a: str, b: str) -> float:
    wa = set(re.findall(r"\w+", (a or "").lower(), re.UNICODE))
    wb = set(re.findall(r"\w+", (b or "").lower(), re.UNICODE))
    if not wa or not wb:
        return 0.0
    return round(len(wa & wb) / len(wa | wb), 3)


def tokenize_words(text: str) -> list[str]:
    return WORD_RE.findall(text or "")


def count_sentences(text: str) -> int:
    parts = [p.strip() for p in re.split(r"[.!?…]+", text or "") if p.strip()]
    return len(parts)


def count_syllables_tr(word: str) -> int:
    vowels = set("aeıioöuüAEIİOÖUÜ")
    count = sum(1 for ch in word if ch in vowels)
    return max(count, 1)


def compute_readability_tr(text: str) -> tuple[Optional[float], str]:
    words = tokenize_words(text)
    if len(words) < 20:
        return None, "yetersiz_veri"
    sentences = count_sentences(text)
    if sentences <= 0:
        return None, "yetersiz_veri"
    syllables = sum(count_syllables_tr(word) for word in words)
    score = 198.825 - 40.175 * (syllables / max(len(words), 1)) - 2.610 * (len(words) / max(sentences, 1))
    if score >= 70:
        label = "kolay"
    elif score >= 50:
        label = "orta"
    elif score >= 30:
        label = "zor"
    else:
        label = "cok_zor"
    return round(score, 1), label


def cleaned_text_from_node(node: Any, strip_boilerplate: bool = False) -> str:
    if node is None:
        return ""
    html = str(node)
    soup = BeautifulSoup(html, "html.parser")
    remove_names = ["script", "style", "noscript", "template", "svg", "canvas", "iframe"]
    if strip_boilerplate:
        remove_names += ["nav", "aside", "footer", "header", "form", "button", "input", "textarea", "select", "option"]
    for tag in soup.find_all(remove_names):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def find_main_content_node(soup: BeautifulSoup) -> Any:
    selectors = [
        "main",
        "article",
        "[role='main']",
        "#content",
        "#main",
        ".content",
        ".post-content",
        ".entry-content",
        ".article-content",
        ".com-content-article__body",
    ]
    for selector in selectors:
        node = soup.select_one(selector)
        if node:
            return node
    return soup.body or soup


def detect_link_position(a_tag: Tag) -> str:
    for parent in [a_tag] + list(a_tag.parents):
        if not isinstance(parent, Tag):
            continue
        tag_name = (parent.name or "").lower()
        classes = " ".join(parent.get("class", [])) if isinstance(parent.get("class"), list) else str(parent.get("class") or "")
        ident = str(parent.get("id") or "")
        signature = f"{tag_name} {classes} {ident}".lower()
        if tag_name == "nav" or "menu" in signature or "breadcrumb" in signature:
            return "nav"
        if tag_name == "footer":
            return "footer"
        if tag_name == "header":
            return "header"
        if tag_name == "aside" or "sidebar" in signature:
            return "aside"
        if tag_name in {"main", "article"} or any(token in signature for token in ["content", "article", "entry", "post-body"]):
            return "content"
    return "other"


def is_generic_anchor_text(text: str) -> bool:
    normalized = re.sub(r"\s+", " ", (text or "").strip().lower())
    if not normalized:
        return True
    if len(normalized) <= 2:
        return True
    return any(re.fullmatch(pattern, normalized) for pattern in GENERIC_ANCHOR_PATTERNS)


def domain_matches(host: str, patterns: tuple[str, ...]) -> bool:
    host = (host or "").lower().strip()
    return any(pattern in host or host.endswith(pattern) for pattern in patterns)


def classify_source_url(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if domain_matches(host, OFFICIAL_SOURCE_DOMAINS):
        return "official"
    if domain_matches(host, ACADEMIC_SOURCE_DOMAINS):
        return "academic"
    if domain_matches(host, WEAK_SOURCE_DOMAINS):
        return "weak"
    return "other"


def node_html_text(node: Any) -> tuple[str, str]:
    if node is None:
        return "", ""
    html = str(node)
    try:
        text = node.get_text(" ", strip=True) if hasattr(node, "get_text") else BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    except Exception:
        text = ""
    return html, re.sub(r"\s+", " ", text or "").strip()


def count_structured_citations(node: Any) -> int:
    html, text = node_html_text(node)
    count = 0
    try:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.find_all(["sub", "sup"]):
            if re.search(r"\(\s*\d+\s*(?:,\s*naklen)?\)|^\s*\d+\s*$|\[\s*\d+\s*\]", tag.get_text(" ", strip=True), re.I):
                count += 1
    except Exception:
        pass
    if count == 0:
        count = len(re.findall(r"\[\s*\d{1,3}\s*\]|\(\s*\d{1,3}\s*(?:,\s*naklen)?\s*\)", text, re.I))
    return count


def find_article_body_node(soup: BeautifulSoup, main_node: Any) -> Any:
    selectors = [
        ".com-content-article__body",
        ".com-content-article.item-page .com-content-article__body",
        "article .com-content-article__body",
        ".item-page .com-content-article__body",
        ".entry-content",
        ".post-content",
    ]
    for selector in selectors:
        node = soup.select_one(selector)
        if node:
            return node
    return main_node


def has_source_section(node: Any) -> bool:
    if node is None:
        return False
    html, text = node_html_text(node)
    try:
        soup = BeautifulSoup(html, "html.parser")
        if soup.select_one(".source01, .references, .kaynakca, .kaynakça, [id*='source'], [id*='kaynak'], [class*='source'], [class*='kaynak']"):
            return True
        for heading in soup.find_all(re.compile(r"^h[1-6]$")):
            if SOURCE_HEADING_RE.search(heading.get_text(" ", strip=True)):
                return True
    except Exception:
        pass
    return bool(SOURCE_HEADING_RE.search(text))


def first_paragraph_quality(main_node: Any, title: str, h1: str) -> tuple[int, bool, str]:
    if main_node is None:
        return 0, True, ""
    try:
        paragraphs = [p.get_text(" ", strip=True) for p in main_node.find_all("p") if p.get_text(" ", strip=True)]
    except Exception:
        paragraphs = []
    first = re.sub(r"\s+", " ", paragraphs[0]).strip() if paragraphs else ""
    words = tokenize_words(first)
    if not words:
        return 0, True, ""
    overlap = jaccard_similarity(first, " ".join([title or "", h1 or ""]))
    weak = len(words) < 35 or len(words) > 120 or overlap < 0.04 or re.search(r"bu yazıda|bu makalede|ele alınacaktır|anlatılacaktır", first, re.I) is not None
    return len(words), bool(weak), first[:220]


def count_missing_table_data_labels(node: Any) -> int:
    if node is None:
        return 0
    missing = 0
    try:
        for table in node.find_all("table"):
            for td in table.find_all("td"):
                if not td.has_attr("data-label"):
                    missing += 1
    except Exception:
        pass
    return missing


def count_tables_missing_source01(node: Any) -> int:
    if node is None:
        return 0
    missing = 0
    try:
        for table in node.find_all("table"):
            has_source = False
            sib = table.find_next_sibling()
            checked = 0
            while sib is not None and checked < 4:
                if isinstance(sib, Tag) and ("source01" in (sib.get("class") or []) or sib.select_one(".source01")):
                    has_source = True
                    break
                sib = sib.find_next_sibling()
                checked += 1
            parent = table.parent if isinstance(table.parent, Tag) else None
            if parent and parent.select_one("dl.source01, .source01"):
                has_source = True
            if not has_source:
                missing += 1
    except Exception:
        pass
    return missing


def detect_manual_joomla_body_fields(article_body: Any) -> dict[str, Any]:
    result = {
        "article_body_h1_count": 0,
        "manual_toc_in_body": False,
        "manual_source_heading_in_body": False,
        "manual_schema_in_body": False,
        "hero_image_in_body": False,
        "inline_style_count": 0,
    }
    if article_body is None:
        return result
    try:
        result["article_body_h1_count"] = len(article_body.find_all("h1"))
        result["manual_toc_in_body"] = bool(article_body.select_one(".vf-toc, .toc, #toc, [class*='table-of-contents']"))
        for heading in article_body.find_all(re.compile(r"^h[1-6]$")):
            txt = heading.get_text(" ", strip=True)
            if re.search(r"içindekiler|contents", txt, re.I):
                result["manual_toc_in_body"] = True
            if SOURCE_HEADING_RE.search(txt):
                result["manual_source_heading_in_body"] = True
        result["manual_schema_in_body"] = bool(article_body.find("script", attrs={"type": re.compile(r"application/ld\+json", re.I)})) or bool(article_body.find("meta")) or bool(article_body.find("link", rel=True))
        result["inline_style_count"] = len(article_body.find_all(style=True))
        first_h2 = article_body.find("h2")
        first_img = article_body.find(["img", "figure"])
        if first_img and (not first_h2 or (hasattr(first_img, "sourceline") and hasattr(first_h2, "sourceline") and first_img.sourceline and first_h2.sourceline and first_img.sourceline < first_h2.sourceline)):
            sig = " ".join([str(first_img.get("class") or ""), str(first_img.get("id") or ""), str(first_img.get("src") or "")]).lower() if isinstance(first_img, Tag) else ""
            result["hero_image_in_body"] = bool(re.search(r"hero|main|manset|manşet|featured", sig))
    except Exception:
        pass
    return result


def detect_vf_component_signals(article_body: Any) -> dict[str, Any]:
    result = {
        "vf_component_count": 0,
        "vf_alert_count": 0,
        "vf_alert_accessibility_issues": 0,
        "vf_icon_manual_markup_count": 0,
        "faq_auto_count": 0,
        "faq_auto_question_count": 0,
        "faq_auto_malformed": False,
        "source01_count": 0,
        "tables_missing_source01": 0,
        "tables_missing_data_label": 0,
    }
    if article_body is None:
        return result
    try:
        vf_nodes = []
        for tag in article_body.find_all(True):
            classes = tag.get("class") or []
            if isinstance(classes, str):
                classes = classes.split()
            if any(str(cls).startswith("vf-") for cls in classes):
                vf_nodes.append(tag)
        result["vf_component_count"] = len(vf_nodes)
        alerts = article_body.select(".vf-alert")
        result["vf_alert_count"] = len(alerts)
        for alert in alerts:
            if (alert.get("role") or "").lower() != "note" or not alert.get("aria-label"):
                result["vf_alert_accessibility_issues"] += 1
        result["vf_icon_manual_markup_count"] = len(article_body.select(".vf-alert__icon, .vf-alert svg, .vf-alert [class*='icon']"))
        faqs = article_body.select(".faq-auto")
        result["faq_auto_count"] = len(faqs)
        question_count = 0
        malformed = False
        for faq in faqs:
            ps = [p.get_text(" ", strip=True) for p in faq.find_all("p", recursive=False)] or [p.get_text(" ", strip=True) for p in faq.find_all("p")]
            q = sum(1 for txt in ps if QUESTION_RE.search(txt))
            question_count += q
            if q < 5:
                malformed = True
            if faq.select_one("[itemprop], [itemscope], .vf-faq-wrap, .vf-faq-item, .vf-faq-q, .vf-faq-a"):
                malformed = True
        result["faq_auto_question_count"] = question_count
        result["faq_auto_malformed"] = malformed
        result["source01_count"] = len(article_body.select("dl.source01, .source01"))
        result["tables_missing_source01"] = count_tables_missing_source01(article_body)
        result["tables_missing_data_label"] = count_missing_table_data_labels(article_body)
    except Exception:
        pass
    return result
