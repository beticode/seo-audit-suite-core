from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from core.audit_models import PageResult
from analyzers.content_quality_analyzer import classify_source_url, cleaned_text_from_node, compute_readability_tr, count_sentences, count_structured_citations, detect_manual_joomla_body_fields, detect_vf_component_signals, find_article_body_node, find_main_content_node, first_paragraph_quality, has_source_section, node_html_text, tokenize_words
from analyzers.technical_seo_analyzer import title_content_coverage, title_h1_overlap
from services.url_safety import strip_fragment

LLM_PAGE_TEXT_LIMIT = 12000
YMYL_RE = re.compile(
    r"\b(sağlık|hastalık|tedavi|ilaç|doz|aşı|zehir|toksik|hukuk|kanun|yönetmelik|mevzuat|destek|hibe|ipard|yatırım|finans|borsa|vergi|kredi|risk|veteriner|hayvan sağlığı|gıda güvenliği)\b",
    re.I,
)


@dataclass
class ContentTrustContext:
    full_text: str
    main_text: str
    article_text: str
    word_count_main: int


def same_scope(base_netloc: str, candidate_netloc: str, include_subdomains: bool) -> bool:
    base = (base_netloc or "").lower().split(":")[0]
    cand = (candidate_netloc or "").lower().split(":")[0]
    if not base or not cand:
        return False
    if cand == base:
        return True
    return include_subdomains and cand.endswith("." + base)


def clean_for_prompt(text: str, limit: int = LLM_PAGE_TEXT_LIMIT) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:limit]


def thin_content_label(main_word_count: int) -> str:
    if main_word_count <= 0:
        return "empty"
    if main_word_count < 150:
        return "critical"
    if main_word_count < 300:
        return "thin"
    if main_word_count < 600:
        return "light"
    return "ok"




PAGE_TYPE_WORD_FLOORS = {
    "contact": 80,
    "legal": 100,
    "glossary": 100,
    "utility": 80,
    "listing": 120,
    "homepage": 120,
    "product": 180,
    "article": 300,
    "generic": 180,
}

PAGE_TYPE_LABELS = {
    "contact": "İletişim",
    "legal": "Yasal / politika",
    "glossary": "Sözlük / kısa tanım",
    "utility": "Araç / form",
    "listing": "Liste / kategori",
    "homepage": "Ana sayfa",
    "product": "Ürün / hizmet",
    "article": "Makale / rehber",
    "generic": "Genel içerik",
}

REPETITION_STOPWORDS = {
    "ve", "ile", "bir", "bu", "şu", "için", "gibi", "daha", "çok", "olan", "olarak",
    "ama", "veya", "da", "de", "mi", "mı", "mu", "mü", "the", "and", "for", "that",
    "from", "this", "your", "our", "you", "are", "is", "of", "to", "in", "on", "at",
}


def classify_page_type(page: PageResult, soup: BeautifulSoup, final_url: str) -> tuple[str, float, int]:
    """Classify page intent using URL, DOM, schema and visible heading signals.

    URL is only one signal. This deliberately avoids the brittle /iletisim-only
    shortcut and returns a confidence value so the UI can expose uncertainty.
    """
    parsed = urlparse(final_url or "")
    path = (parsed.path or "/").lower().strip("/")
    signal = " ".join([path, page.title or "", page.first_h1 or ""]).lower()
    schema = (page.schema_types or "").lower()
    scores: Counter[str] = Counter()

    if path in {"", "index.html", "index.php"}:
        scores["homepage"] += 5
    if re.search(r"(?:^|/)(iletisim|iletişim|contact|bize-ulas|bize-ulaş)(?:/|$)", path):
        scores["contact"] += 6
    if re.search(r"(?:^|/)(gizlilik|privacy|kvkk|cerez|çerez|terms|kosullar|koşullar|yasal)(?:/|$)", path):
        scores["legal"] += 6
    if re.search(r"(?:^|/)(sozluk|sözlük|glossary|terim|nedir)(?:/|$)", path):
        scores["glossary"] += 5
    if re.search(r"(?:^|/)(kategori|category|etiket|tag|arsiv|arşiv|liste)(?:/|$)", path):
        scores["listing"] += 5
    if re.search(r"(?:^|/)(hesapla|calculator|tool|arac|araç|form|arama|search)(?:/|$)", path):
        scores["utility"] += 5
    if re.search(r"(?:^|/)(urun|ürün|product|hizmet|service)(?:/|$)", path):
        scores["product"] += 4

    if soup.find("article") or page.article_found or any(t in schema for t in ("article", "blogposting", "newsarticle")):
        scores["article"] += 5
    if soup.find("address") or re.search(r"\b(telefon|adres|e-posta|email|iletişim|contact)\b", signal):
        scores["contact"] += 2
    if soup.find("form") and page.word_count_main < 250:
        scores["utility"] += 3
    if soup.find("table") and page.word_count_main < 250:
        scores["listing"] += 2
    if any(t in schema for t in ("product", "service", "offer")):
        scores["product"] += 4
    if any(t in schema for t in ("contactpage",)):
        scores["contact"] += 5
    if any(t in schema for t in ("collectionpage", "itemlist")):
        scores["listing"] += 4
    if re.search(r"\b(gizlilik|kvkk|çerez|cerez|kullanım koşulları|privacy|terms)\b", signal):
        scores["legal"] += 3
    if re.search(r"\b(nedir|tanımı|tanimi|sözlük|sozluk|terim)\b", signal) and page.word_count_main < 350:
        scores["glossary"] += 2

    if not scores:
        page_type = "generic"
        confidence = 0.35
    else:
        page_type, best = scores.most_common(1)[0]
        total = sum(scores.values())
        confidence = min(0.98, max(0.45, best / max(total, 1)))
    return page_type, round(confidence, 2), PAGE_TYPE_WORD_FLOORS[page_type]


def analyze_repetition_patterns(
    main_text: str,
    soup: BeautifulSoup,
    target_keywords: Iterable[str] | None = None,
) -> tuple[int, list[str], str, float]:
    """Return a deterministic repetition-risk score without a fixed density cutoff.

    It combines consecutive repetitions, repeated 2-4 word phrases and unusual
    accumulation in titles/headings/anchors/alt text. It is intentionally a manual
    review signal and never directly reduces the Core score.
    """
    raw_tokens = [w.lower() for w in tokenize_words(main_text)]
    tokens = [w for w in raw_tokens if len(w) >= 3 and w not in REPETITION_STOPWORDS]
    if not tokens:
        return 0, [], "", 0.0

    score = 0
    reasons: list[str] = []
    repeated_phrase = ""

    consecutive = re.search(r"\b([\wçğıöşüÇĞİÖŞÜ]{3,})(?:\s+\1){2,}\b", main_text, re.I)
    if consecutive:
        score += 50
        repeated_phrase = consecutive.group(1)
        reasons.append(f"'{repeated_phrase}' art arda en az 3 kez tekrar ediyor")

    best_ngram = ("", 0, 0.0)
    for n in (2, 3, 4):
        if len(tokens) < n * 3:
            continue
        grams = Counter(" ".join(tokens[i:i+n]) for i in range(len(tokens)-n+1))
        phrase, freq = grams.most_common(1)[0]
        coverage = (freq * n) / max(len(tokens), 1)
        threshold = max(4, round(len(tokens) / 90))
        if freq >= threshold and coverage >= 0.10 and coverage > best_ngram[2]:
            best_ngram = (phrase, freq, coverage)
    if best_ngram[0]:
        score += min(35, 15 + int(best_ngram[2] * 100))
        repeated_phrase = repeated_phrase or best_ngram[0]
        reasons.append(f"'{best_ngram[0]}' ifadesi {best_ngram[1]} kez ve metnin %{best_ngram[2]*100:.1f}'inde yoğunlaşıyor")

    zone_texts = []
    for selector in ("title", "h1", "h2", "h3", "a", "img"):
        for node in soup.find_all(selector):
            if selector == "img":
                value = (node.get("alt") or "").strip()
            else:
                value = node.get_text(" ", strip=True)
            if value:
                zone_texts.append(value.lower())
    zone_blob = " ".join(zone_texts)

    density_pct = 0.0
    configured = [str(k or "").strip().lower() for k in (target_keywords or []) if str(k or "").strip()]
    if configured:
        total_occ = 0
        zone_hits = 0
        for keyword in configured:
            total_occ += main_text.lower().count(keyword)
            zone_hits += zone_blob.count(keyword)
        density_pct = round((total_occ / max(len(raw_tokens), 1)) * 100, 2)
        if total_occ >= 5 and zone_hits >= 4:
            score += min(30, 10 + zone_hits * 3)
            reasons.append(f"Hedef ifade başlık/anchor/alt bölgelerinde {zone_hits} kez birikiyor")

    return min(100, score), reasons, repeated_phrase, density_pct


def detect_soft_404(status_code: int | None, title: str, main_text: str, url: str) -> tuple[bool, str]:
    if status_code not in (200, 203):
        return False, ""
    haystack = " ".join([title or "", main_text[:1500] or "", url or ""]).lower()
    patterns = [
        (r"404|not found|page not found|sayfa bulunamadı|bulunamadi", "404 benzeri ifade"),
        (r"aradığınız sayfa|aradiginiz sayfa|mevcut değil|mevcut degil", "bulunamayan sayfa metni"),
        (r"hata oluştu|error occurred", "hata metni"),
    ]
    for pattern, reason in patterns:
        if re.search(pattern, haystack, re.I):
            return True, reason
    return False, ""


def apply_content_quality_and_trust_signals(
    page: PageResult,
    soup: BeautifulSoup,
    *,
    html: str,
    final_url: str,
    response_status_code: int | None,
    base_netloc: str,
    include_subdomains: bool,
    target_keywords: Iterable[str] | None = None,
) -> ContentTrustContext:
    """Populate content quality, source accuracy, E-E-A-T and Joomla/VF quality fields."""
    html_lower = (html or "").lower()
    target_keywords = list(target_keywords or [])

    full_text = cleaned_text_from_node(soup)
    main_node = find_main_content_node(soup)
    main_text = cleaned_text_from_node(main_node, strip_boilerplate=True)
    full_words = tokenize_words(full_text)
    main_words = tokenize_words(main_text)

    page.word_count_total = len(full_words)
    page.word_count_main = len(main_words)
    page.unique_word_count = len(set(word.lower() for word in main_words))
    page.sentence_count = count_sentences(main_text)
    page.avg_words_per_sentence = round(page.word_count_main / max(page.sentence_count, 1), 1) if page.word_count_main else 0.0
    page.avg_word_length = round(sum(len(word) for word in main_words) / max(len(main_words), 1), 1) if main_words else 0.0
    page.readability_score, page.readability_label = compute_readability_tr(main_text)
    page.text_to_html_ratio = round((len(main_text) / max(len(html), 1)) * 100, 2) if html else 0.0
    page.page_type, page.page_type_confidence, page.content_word_floor = classify_page_type(page, soup, final_url)
    page.thin_content_level = thin_content_label(page.word_count_main)
    page.low_content_signal = 0 < page.word_count_main < page.content_word_floor
    page.h1_title_similarity = title_h1_overlap(page.title, page.first_h1)
    page.title_content_similarity = title_content_coverage(page.title, main_text[:4000])

    repetition_score, repetition_reasons, repeated_phrase, density_pct = analyze_repetition_patterns(
        main_text, soup, target_keywords
    )
    page.repetition_risk_score = repetition_score
    page.repetition_reasons = " | ".join(repetition_reasons)
    page.repeated_phrase = repeated_phrase
    page.keyword_density_pct = density_pct
    page.keyword_stuffing_risk = repetition_score >= 60

    page.soft_404_likely, page.soft_404_reason = detect_soft_404(response_status_code, page.title, main_text, final_url)
    page.text_snippet = (main_text or full_text)[:250]
    page.llm_text_excerpt = clean_for_prompt(main_text or full_text, LLM_PAGE_TEXT_LIMIT)

    article_body_node = find_article_body_node(soup, main_node)
    _article_html, article_text = node_html_text(article_body_node)
    page.source_section_found = has_source_section(article_body_node)
    page.citation_count = count_structured_citations(article_body_node)
    first_words, first_weak, first_preview = first_paragraph_quality(main_node, page.title, page.first_h1)
    page.first_paragraph_words = first_words
    page.first_paragraph_weak = first_weak
    page.first_paragraph_preview = first_preview
    page.ymyl_risk = bool(YMYL_RE.search(" ".join([page.title, page.first_h1, main_text[:5000]])))

    detected_source_urls: list[str] = []
    if hasattr(article_body_node, "find_all"):
        for anchor in article_body_node.find_all("a", href=True):
            href = (anchor.get("href") or "").strip()
            if href.startswith(("mailto:", "tel:", "javascript:", "#")):
                continue
            abs_url = strip_fragment(urljoin(final_url, href))
            parsed = urlparse(abs_url)
            if parsed.scheme not in ("http", "https"):
                continue
            is_internal = same_scope(base_netloc, parsed.netloc, include_subdomains)
            link_text = anchor.get_text(" ", strip=True).lower()
            path_l = (parsed.path or "").lower()
            signal_text = link_text + " " + path_l
            if is_internal:
                if re.search(r"\b(yazar|author|profile|profil)\b", signal_text):
                    page.author_profile_link_found = True
                if re.search(r"hakkimizda|hakkımızda|about", signal_text, re.I):
                    page.about_link_found = True
                if re.search(r"iletisim|iletişim|contact", signal_text, re.I):
                    page.contact_link_found = True
                if re.search(r"gizlilik|privacy|kvkk|çerez|cerez", signal_text, re.I):
                    page.privacy_link_found = True
                continue
            page.external_source_links += 1
            if abs_url not in detected_source_urls:
                detected_source_urls.append(abs_url)
            source_class = classify_source_url(abs_url)
            if source_class == "official":
                page.official_source_links += 1
            elif source_class == "academic":
                page.academic_source_links += 1
            elif source_class == "weak":
                page.weak_source_links += 1

    page.detected_source_urls = "\n".join(detected_source_urls[:30])
    page.citation_without_sources = page.citation_count > 0 and not page.source_section_found and page.external_source_links == 0
    page.sources_without_citation = (page.source_section_found or page.external_source_links > 0) and page.citation_count == 0
    page.source_quality_score = max(
        0,
        min(
            100,
            page.official_source_links * 25
            + page.academic_source_links * 20
            + page.external_source_links * 5
            + page.citation_count * 4
            - page.weak_source_links * 20,
        ),
    )

    generator = soup.find("meta", attrs={"name": re.compile(r"generator", re.I)})
    gen_text = (generator.get("content") or "") if generator else ""
    page.joomla_detected = bool(
        re.search(r"joomla", gen_text, re.I)
        or soup.select_one(".com-content-article, .com-content-article__body, body.site, .item-page")
        or "/media/system/" in html_lower
    )

    for key, value in detect_manual_joomla_body_fields(article_body_node).items():
        setattr(page, key, value)
    for key, value in detect_vf_component_signals(article_body_node).items():
        setattr(page, key, value)

    # Global trust links are often in header/footer, not only inside the article body.
    for anchor in soup.find_all("a", href=True):
        href = (anchor.get("href") or "").strip()
        abs_url = strip_fragment(urljoin(final_url, href))
        parsed = urlparse(abs_url)
        if parsed.scheme not in ("http", "https") or not same_scope(base_netloc, parsed.netloc, include_subdomains):
            continue
        sig = (anchor.get_text(" ", strip=True) + " " + (parsed.path or "")).lower()
        if re.search(r"hakkimizda|hakkımızda|about", sig, re.I):
            page.about_link_found = True
        if re.search(r"iletisim|iletişim|contact", sig, re.I):
            page.contact_link_found = True
        if re.search(r"gizlilik|privacy|kvkk|çerez|cerez", sig, re.I):
            page.privacy_link_found = True
        if re.search(r"çerez|cerez|cookie|cookies", sig, re.I):
            page.cookie_policy_link_found = True
        if re.search(r"kullanim|kullanım|terms|kosullar|koşullar", sig, re.I):
            page.terms_link_found = True

    page.trust_signals_count = sum(
        1
        for flag in [
            page.author_meta_found,
            page.publish_meta_found,
            page.author_profile_link_found,
            page.about_link_found,
            page.contact_link_found,
            page.privacy_link_found,
            page.source_quality_score >= 40,
        ]
        if flag
    )
    page.eeat_score = max(
        0,
        min(
            100,
            page.trust_signals_count * 12
            + (20 if page.official_source_links else 0)
            + (15 if page.academic_source_links else 0)
            - (20 if page.ymyl_risk and page.source_quality_score < 30 else 0)
            - (10 if page.ymyl_risk and not page.author_meta_found else 0),
        ),
    )
    vf_penalty = (
        page.article_body_h1_count * 10
        + int(page.manual_toc_in_body) * 8
        + int(page.manual_schema_in_body) * 8
        + page.vf_alert_accessibility_issues * 8
        + page.vf_icon_manual_markup_count * 4
        + int(page.faq_auto_malformed) * 8
        + page.tables_missing_source01 * 4
        + min(page.tables_missing_data_label, 20)
    )
    page.joomla_vf_score = max(0, min(100, 100 - vf_penalty))

    return ContentTrustContext(
        full_text=full_text,
        main_text=main_text,
        article_text=article_text,
        word_count_main=page.word_count_main,
    )
