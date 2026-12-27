from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urlparse


# Arial genişlikleri (1000 birim = 1 em). Google masaüstü sonuçlarında title 20px,
# açıklama 14px Arial ile çizilir; aksanlı harfler temel harfin genişliğini alır.
_ARIAL_WIDTHS: dict[str, int] = {}
for _chars, _width in (
    ("ijl'", 222), ("ıI İ.,/:;!|\\[]ft·", 278), ("r()-`", 333), ('"', 355), ("*", 389),
    ("cksvxyzJ", 500), ("abdeghnopqu0123456789?_$#L€–", 556), ("+=<>~", 584),
    ("FTZ", 611), ("ABEKPSVXY&", 667), ("CDHNRUw", 722), ("GOQ", 778),
    ("mM", 833), ("%", 889), ("W", 944), ("@", 1015), ("—…", 1000),
    ("‘’", 222), ("“”", 333), ("{}", 334),
):
    for _ch in _chars:
        _ARIAL_WIDTHS[_ch] = _width
_ARIAL_WIDTHS["'"] = 191
_ARIAL_WIDTHS["|"] = 260

TITLE_FONT_PX = 20
META_FONT_PX = 14


def _char_width(ch: str) -> int:
    width = _ARIAL_WIDTHS.get(ch)
    if width is None:
        base = unicodedata.normalize("NFD", ch)[0]
        width = _ARIAL_WIDTHS.get(base, 556)
    return width


def approximate_pixel_width(text: str, font_px: int = META_FONT_PX) -> int:
    return round(sum(_char_width(ch) for ch in text or "") * font_px / 1000)


def trim_to_pixel(text: str, max_px: int, font_px: int = META_FONT_PX) -> str:
    if approximate_pixel_width(text, font_px) <= max_px:
        return text
    result = ""
    for ch in text or "":
        if approximate_pixel_width(result + ch + "…", font_px) > max_px:
            break
        result += ch
    return result.rstrip() + "…"


_TITLE_STOPWORDS = {"ve", "ile", "için", "veya", "ya", "da", "de", "mi", "mı", "mu", "mü", "bir", "bu", "the", "and", "or", "of", "for", "to", "in", "a", "an"}


def turkish_lower(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def split_title_brand(title: str) -> tuple[str, str]:
    """'Konu | Site Adı' -> ('Konu', 'Site Adı'). Yalnız sondaki dikey çizgi ayracı."""
    head, sep, brand = (title or "").rpartition("|")
    if sep and head.strip() and brand.strip():
        return head.strip(), brand.strip()
    return (title or "").strip(), ""


def _content_tokens(text: str) -> set[str]:
    # ASCII'ye indirgeme, büyük I/İ kullanan yabancı kelimeleri de eşitler.
    tokens = set(re.findall(r"\w+", turkish_lower(text).replace("ı", "i"), re.UNICODE))
    stop = {word.replace("ı", "i") for word in _TITLE_STOPWORDS}
    return (tokens - stop) or tokens


def _token_matches(token: str, others: set[str]) -> bool:
    if token in others:
        return True
    # Türkçe ekler: "tablolarım" ~ "tablolar", "yazıları" ~ "yazı".
    if len(token) < 4:
        return False
    stem = token[:5]
    return any(len(other) >= 4 and (other.startswith(stem) or token.startswith(other[:5])) for other in others)


def title_h1_overlap(title: str, h1: str) -> float:
    """Site adı atıldıktan sonra kısa olan metnin kelimelerinin diğerinde bulunma oranı (0-1)."""
    topic, brand = split_title_brand(title)
    # "Ramazan Kaya'nın Özgeçmişi" -> kesme işaretinden sonraki ek ve site adı atılır.
    a, b = _content_tokens(topic), _content_tokens(re.sub(r"['’]\w+", "", h1 or ""))
    if brand:
        b = (b - _content_tokens(brand)) or b
    if not a or not b:
        return 0.0
    small, large = (a, b) if len(a) <= len(b) else (b, a)
    return round(sum(_token_matches(t, large) for t in small) / len(small), 3)


def title_content_coverage(title: str, content: str) -> float:
    """Site adı atıldıktan sonra title kelimelerinin içerikte geçme oranı (0-1)."""
    a, b = _content_tokens(split_title_brand(title)[0]), _content_tokens(content)
    if not a or not b:
        return 0.0
    return round(sum(_token_matches(t, b) for t in a) / len(a), 3)


_GENERIC_TITLES = {"ana sayfa", "anasayfa", "home", "home page", "index", "sayfa", "untitled", "başlıksız", "blog"}


def is_title_too_short(title: str, h1: str) -> bool:
    """30 karakter altı; 'Vernik | Site Adı' gibi H1 ile aynı kısa konu adları hariç."""
    text = (title or "").strip()
    if not text or len(text) >= 30:
        return False
    topic, brand = split_title_brand(text)
    normalized = turkish_lower(topic)
    if brand and normalized not in _GENERIC_TITLES and normalized == turkish_lower((h1 or "").strip()):
        return False
    return True


def jaccard_similarity(a: str, b: str) -> float:
    wa = set(re.findall(r"\w+", (a or "").lower(), re.UNICODE))
    wb = set(re.findall(r"\w+", (b or "").lower(), re.UNICODE))
    if not wa or not wb:
        return 0.0
    return round(len(wa & wb) / len(wa | wb), 3)


def flatten_schema_nodes(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        found.append(node)
        graph = node.get("@graph")
        if isinstance(graph, list):
            for item in graph:
                found.extend(flatten_schema_nodes(item))
        for key in ("mainEntity", "itemListElement", "author", "publisher", "review", "acceptedAnswer"):
            value = node.get(key)
            if isinstance(value, list):
                for item in value:
                    found.extend(flatten_schema_nodes(item))
            elif isinstance(value, dict):
                found.extend(flatten_schema_nodes(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(flatten_schema_nodes(item))
    return found


def parse_iso_age_days(value: str) -> Optional[int]:
    if not value:
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        cleaned = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return max(0, (datetime.now(timezone.utc).replace(tzinfo=None) - dt).days)
    except Exception:
        pass
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(raw[:10], fmt)
            return max(0, (datetime.now(timezone.utc).replace(tzinfo=None) - dt).days)
        except Exception:
            continue
    return None


def is_valid_hreflang(code: str) -> bool:
    code = (code or "").strip().lower()
    if code == "x-default":
        return True
    # BCP-47 (subset): primary language (2-3 letters), optional 4-letter
    # script, optional region as 2 letters OR 3 digits (UN M.49, e.g. es-419).
    return bool(re.fullmatch(r"[a-z]{2,3}(?:-[a-z]{4})?(?:-(?:[a-z]{2}|[0-9]{3}))?", code))


def path_depth_for_url(url: str) -> int:
    path = urlparse(url).path or "/"
    parts = [p for p in path.split("/") if p]
    return len(parts)
