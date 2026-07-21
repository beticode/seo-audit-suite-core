from __future__ import annotations

"""AuditWorker'ın kullandığı saf yardımcı fonksiyonlar (LLM prompt/cache, güvenli dönüşümler, DOM/kontrast metrikleri, GSC yardımcıları)."""

from bs4 import Tag
from services.llm_client import default_model_for_provider
from typing import Any
from typing import Optional
from urllib.parse import urlparse
from urllib.parse import urlunparse
import hashlib
import json
import re
import requests

try:
    import chardet
except Exception:  # pragma: no cover - chardet optional dependency
    chardet = None


def extract_inline_style_map(style_text: str) -> dict[str, str]:
    result = {}
    for part in (style_text or '').split(';'):
        if ':' not in part:
            continue
        k, v = part.split(':', 1)
        result[k.strip().lower()] = v.strip().lower()
    return result

def hex_to_rgb(value: str):
    value = (value or '').strip().lstrip('#')
    if len(value) == 3:
        value = ''.join(ch * 2 for ch in value)
    if len(value) != 6 or not re.fullmatch(r'[0-9a-fA-F]{6}', value):
        return None
    return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))

def _channel_luminance(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

def contrast_ratio(rgb1, rgb2) -> float:
    if not rgb1 or not rgb2:
        return 1.0
    l1 = 0.2126 * _channel_luminance(rgb1[0]) + 0.7152 * _channel_luminance(rgb1[1]) + 0.0722 * _channel_luminance(rgb1[2])
    l2 = 0.2126 * _channel_luminance(rgb2[0]) + 0.7152 * _channel_luminance(rgb2[1]) + 0.0722 * _channel_luminance(rgb2[2])
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)

def safe_local_path(raw: str) -> str:
    # Desktop/local kullanım için access log mantığıyla benzer: yol verilirse okunur, yoksa boş döner.
    # API anahtarları veya ağ çağrıları bu fonksiyonda işlenmez.
    raw = (raw or "").strip().strip('"').strip("'")
    return raw

def classify_request_exception(exc: Exception) -> tuple[str, str]:
    """Return a stable Turkish-friendly crawl error type and detail.

    The UI/report should not depend on raw exception class names.
    """
    if isinstance(exc, requests.Timeout):
        return "timeout", "İstek zaman aşımına uğradı."
    if isinstance(exc, requests.TooManyRedirects):
        return "too_many_redirects", "Yönlendirme sınırı aşıldı."
    if isinstance(exc, requests.exceptions.SSLError):
        return "ssl", "SSL/TLS doğrulama veya el sıkışma hatası."
    if isinstance(exc, requests.exceptions.ConnectionError):
        msg = str(exc).lower()
        if any(token in msg for token in ["name or service not known", "temporary failure in name resolution", "nodename nor servname", "getaddrinfo", "dns"]):
            return "dns", "Alan adı çözümlenemedi veya DNS hatası oluştu."
        return "connection", "Bağlantı kurulamadı."
    if isinstance(exc, ValueError) and "Güvenli olmayan hedef" in str(exc):
        return "unsafe_target", str(exc)
    if isinstance(exc, RuntimeError) and "iptal" in str(exc).lower():
        return "stopped", str(exc)
    return "unknown", str(exc)[:500]

def safe_counter_value(counter: dict[str, int], key: str) -> int:
    try:
        return int(counter.get(key, 0))
    except Exception:
        return 0

def decode_response_content(response: requests.Response) -> str:
    content = response.content or b""
    encoding = response.encoding
    if not encoding and chardet and content:
        try:
            detected = chardet.detect(content) or {}
            encoding = detected.get("encoding")
        except Exception:
            encoding = None
    if not encoding:
        encoding = getattr(response, "apparent_encoding", None) or "utf-8"
    try:
        return content.decode(encoding, errors="replace")
    except Exception:
        try:
            return content.decode("utf-8", errors="replace")
        except Exception:
            return response.text or ""

def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default

def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default

def domain_key(url: str) -> str:
    netloc = urlparse(url).netloc.lower()
    return re.sub(r"[^a-z0-9.-]+", "_", netloc)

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

def normalized_base_path_url(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path or "/"
    return urlunparse((parsed.scheme, parsed.netloc, path, "", "", ""))

def extract_parameter_keys(url: str) -> list[str]:
    parsed = urlparse(url)
    if not parsed.query:
        return []
    keys = []
    for part in parsed.query.split("&"):
        key = (part.split("=", 1)[0] or "").strip().lower()
        if key:
            keys.append(key)
    return keys

def clean_for_prompt(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:limit]

def llm_model_default(provider: str, mode: str = "source_eeat") -> str:
    """Compatibility wrapper around llm_client.default_model_for_provider."""
    return default_model_for_provider(provider, mode)

def build_llm_prompt(page_payload: dict[str, Any], mode: str) -> str:
    deep = mode == "deep"
    instruction = {
        "role": "SEO içerik doğruluğu, kaynak güvenilirliği ve E-E-A-T denetçisi gibi çalış.",
        "strict_rules": [
            "Metni yeniden yazma; sadece denetim sonucu üret.",
            "Kaynakta açıkça desteklenmeyen iddiaya supported deme.",
            "Kaynak metni verilmediyse veya yetersizse kontrol_edilemedi sonucunu kullan.",
            "Uydurma kaynak, URL veya kanıt üretme.",
            "Cevabı sadece geçerli JSON olarak ver. Markdown kullanma.",
        ],
        "output_schema": {
            "overall_status": "passed | partial | failed | limited",
            "risk_level": "low | medium | high | critical",
            "source_accuracy_score": "0-100 integer",
            "eeat_score": "0-100 integer",
            "summary": "Türkçe kısa denetim özeti",
            "claims": [
                {
                    "claim": "denetlenen kısa iddia",
                    "support": "supported | partially_supported | unsupported | not_checked",
                    "source_url": "varsa kaynak URL",
                    "evidence": "kısa kanıt özeti; uzun alıntı yapma",
                    "risk": "low | medium | high | critical",
                    "note": "Türkçe not"
                }
            ],
            "eeat_findings": ["Türkçe bulgu"],
            "recommended_actions": ["Türkçe uygulanabilir işlem"]
        },
        "mode": "deep claim-source verification" if deep else "source/E-E-A-T trust review",
        "max_claims": 12 if deep else 6,
        "page": page_payload,
    }
    return json.dumps(instruction, ensure_ascii=False)

def llm_cache_key(
    provider: str,
    model: str,
    mode: str,
    page_url: str,
    page_text: str,
    source_payload: list[dict[str, Any]],
    *,
    use_search: bool = False,
    max_output_tokens: Optional[int] = None,
) -> str:
    raw = json.dumps({
        "provider": provider,
        "model": model,
        "mode": mode,
        "url": page_url,
        "page_hash": hashlib.sha256((page_text or "").encode("utf-8", errors="ignore")).hexdigest(),
        "sources": [(x.get("url"), hashlib.sha256((x.get("text") or x.get("error") or "").encode("utf-8", errors="ignore")).hexdigest()) for x in source_payload],
        "use_search": bool(use_search),
        "max_output_tokens": max_output_tokens or 0,
        "version": "v1.3-unified-llm-client",
    }, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def normalize_gsc_site_url(value: str, fallback_url: str = "") -> str:
    raw = (value or "").strip()
    if raw:
        return raw
    if not fallback_url:
        return ""
    parsed = urlparse(fallback_url)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}/"
    return fallback_url

def gsc_auth_headers(access_token: str) -> dict[str, str]:
    token = (access_token or "").strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
