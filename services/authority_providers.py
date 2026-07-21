from __future__ import annotations

import csv
import io
import ipaddress
import os
import re
import socket
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import requests

try:  # Stage 56: integration egress shares the verified-egress (DNS-rebinding) session
    from services.pinned_ip_adapter import verified_egress_session

    _HTTP = verified_egress_session()
except Exception:  # pragma: no cover - adapter import should always succeed
    _HTTP = requests.Session()

REQUEST_TIMEOUT = (8, 25)
DEFAULT_USER_AGENT = "SEO Audit Suite AuthorityProvider/1.0"


class ProviderError(RuntimeError):
    """Harici SEO provider çağrısı başarısız olduğunda yükseltilir."""


@dataclass
class ProviderResult:
    rows: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)


def _hostname(value: str) -> str:
    if not value:
        return ""
    parsed = urlparse(value if re.match(r"^https?://", value, re.I) else "https://" + value)
    host = (parsed.hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _same_or_subdomain(url: str, target_host: str) -> bool:
    host = _hostname(url)
    if not host or not target_host:
        return False
    return host == target_host or host.endswith("." + target_host)


def _target_domain(target_url: str) -> str:
    return _hostname(target_url)


def _bool_from_any(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    s = str(value).strip().lower()
    if s in {"1", "true", "yes", "y", "follow", "dofollow"}:
        return True
    if s in {"0", "false", "no", "n", "nofollow"}:
        return False
    return default


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(str(value).replace(",", "."))
    except Exception:
        return default


def _int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(str(value).replace(",", ".")))
    except Exception:
        return default


def _headers_bearer(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": DEFAULT_USER_AGENT,
    }


def _raise_for_response(resp: requests.Response, provider: str) -> None:
    if resp.status_code >= 400:
        text = resp.text[:500].replace("\n", " ")
        raise ProviderError(f"{provider} HTTP {resp.status_code}: {text}")


def _blocked_ip(ip_value: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_value)
    except Exception:
        return False
    return any([
        ip.is_private,
        ip.is_loopback,
        ip.is_link_local,
        ip.is_multicast,
        ip.is_unspecified,
        ip.is_reserved,
    ])


def _allowed_custom_provider_host(host: str) -> bool:
    """Optional allowlist for production use: CUSTOM_PROVIDER_ALLOWED_HOSTS=a.com,api.b.com."""
    raw = os.getenv("CUSTOM_PROVIDER_ALLOWED_HOSTS", "").strip()
    if not raw:
        return True
    host = (host or "").lower().rstrip(".")
    allowed = [x.strip().lower().rstrip(".") for x in raw.split(",") if x.strip()]
    return any(host == item or host.endswith("." + item) for item in allowed)


def validate_custom_endpoint(endpoint: str) -> str:
    """Validate custom backlink/SERP endpoints before the server performs requests.

    This prevents SSRF-style calls to localhost, private networks, metadata hosts,
    and custom endpoints outside an optional allowlist. Returns the normalized URL.
    """
    endpoint = (endpoint or "").strip()
    if not endpoint:
        raise ProviderError("Custom endpoint yok.")
    parsed = urlparse(endpoint)
    if parsed.scheme not in {"http", "https"}:
        raise ProviderError("Custom endpoint yalnızca http:// veya https:// olabilir.")
    if parsed.username or parsed.password:
        raise ProviderError("Custom endpoint kullanıcı/parola içeremez.")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ProviderError("Custom endpoint host bilgisi geçersiz.")
    blocked_suffixes = (".localhost", ".local", ".internal", ".lan", ".home", ".arpa")
    if host in {"localhost", "metadata.google.internal"} or host.endswith(blocked_suffixes):
        raise ProviderError(f"Custom endpoint yerel/özel host kullanamaz: {host}")
    if not _allowed_custom_provider_host(host):
        raise ProviderError(f"Custom endpoint izinli host listesinde değil: {host}")

    try:
        ipaddress.ip_address(host)
        is_ip_literal = True
    except Exception:
        is_ip_literal = False
    if is_ip_literal:
        if _blocked_ip(host):
            raise ProviderError(f"Custom endpoint özel ağ IP adresine gidemez: {host}")
        return endpoint
    if "." not in host:
        raise ProviderError("Custom endpoint geçerli bir alan adı içermeli.")
    try:
        resolved = {info[4][0] for info in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP) if info and len(info) >= 5}
    except socket.gaierror:
        resolved = set()
    except Exception:
        resolved = set()
    for ip_value in resolved:
        if _blocked_ip(ip_value):
            raise ProviderError(f"Custom endpoint özel ağ IP adresine çözümleniyor: {host} -> {ip_value}")
    return endpoint


def _raise_for_redirect(resp: requests.Response, provider: str) -> None:
    if 300 <= resp.status_code < 400:
        location = resp.headers.get("Location", "")
        raise ProviderError(f"{provider} yönlendirmesi güvenlik nedeniyle takip edilmedi: {location[:180]}")


def _parse_csv_text(text: str) -> list[dict[str, str]]:
    if not text.strip():
        return []
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t,")
    except Exception:
        dialect = csv.excel
        dialect.delimiter = ";" if ";" in sample and "," not in sample else ","
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    return [dict(row) for row in reader]


# ---------------------------------------------------------------------------
# Backlink provider adapters
# ---------------------------------------------------------------------------


def fetch_ahrefs_backlinks(api_key: str, target_url: str, limit: int = 1000) -> ProviderResult:
    """Ahrefs API v3 Site Explorer /all-backlinks adapter."""
    if not api_key:
        raise ProviderError("Ahrefs API key yok.")
    endpoint = "https://api.ahrefs.com/v3/site-explorer/all-backlinks"
    params = {
        "target": target_url,
        "mode": "subdomains",
        "limit": max(1, min(int(limit or 1000), 1000)),
        "history": "all_time",
        "aggregation": "all",
        "output": "json",
        "select": "url_from,url_to,anchor,is_dofollow,is_nofollow,is_lost,domain_rating_source,url_rating_source,first_seen,last_seen,name_source,root_name_source",
    }
    resp = _HTTP.get(endpoint, params=params, headers=_headers_bearer(api_key), timeout=REQUEST_TIMEOUT)
    _raise_for_response(resp, "Ahrefs")
    data = resp.json()
    raw_rows = data.get("backlinks") or data.get("rows") or []
    rows: list[dict[str, Any]] = []
    for r in raw_rows:
        source = r.get("url_from") or r.get("source_url") or ""
        target = r.get("url_to") or r.get("target_url") or target_url
        source_domain = r.get("root_name_source") or r.get("name_source") or _hostname(source)
        is_lost = _bool_from_any(r.get("is_lost"), False)
        is_nofollow = _bool_from_any(r.get("is_nofollow"), False)
        is_dofollow = _bool_from_any(r.get("is_dofollow"), not is_nofollow)
        rows.append({
            "source_url": source,
            "target_url": target,
            "source_domain": source_domain,
            "anchor": r.get("anchor") or "",
            "follow": bool(is_dofollow and not is_nofollow),
            "status": "lost" if is_lost else "active",
            "authority": _float(r.get("domain_rating_source") or r.get("url_rating_source"), 0.0),
            "first_seen": r.get("first_seen") or "",
            "last_seen": r.get("last_seen") or "",
            "provider": "ahrefs",
        })
    return ProviderResult(rows=rows, meta={"provider": "ahrefs", "endpoint": endpoint})


def fetch_semrush_backlinks(api_key: str, target_url: str, limit: int = 1000) -> ProviderResult:
    """Semrush Backlinks report adapter. Semrush returns CSV/semicolon text."""
    if not api_key:
        raise ProviderError("Semrush API key yok.")
    endpoint = "https://api.semrush.com/analytics/v1/"
    params = {
        "key": api_key,
        "type": "backlinks",
        "target": _target_domain(target_url) or target_url,
        "target_type": "root_domain",
        "export_columns": "page_ascore,source_url,target_url,anchor,first_seen,last_seen,nofollow,lostlink",
        "display_limit": max(1, min(int(limit or 1000), 10000)),
        "display_sort": "page_ascore_desc",
    }
    resp = _HTTP.get(endpoint, params=params, headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=REQUEST_TIMEOUT)
    _raise_for_response(resp, "Semrush")
    csv_rows = _parse_csv_text(resp.text)
    rows: list[dict[str, Any]] = []
    for r in csv_rows:
        source = r.get("source_url") or r.get("Source URL") or ""
        target = r.get("target_url") or r.get("Target URL") or target_url
        nofollow = _bool_from_any(r.get("nofollow"), False)
        lost = _bool_from_any(r.get("lostlink"), False)
        rows.append({
            "source_url": source,
            "target_url": target,
            "source_domain": _hostname(source),
            "anchor": r.get("anchor") or r.get("Anchor") or "",
            "follow": not nofollow,
            "status": "lost" if lost else "active",
            "authority": _float(r.get("page_ascore") or r.get("page_score"), 0.0),
            "first_seen": r.get("first_seen") or "",
            "last_seen": r.get("last_seen") or "",
            "provider": "semrush",
        })
    return ProviderResult(rows=rows, meta={"provider": "semrush", "endpoint": endpoint})


def fetch_majestic_backlinks(api_key: str, target_url: str, limit: int = 1000) -> ProviderResult:
    """Majestic GetBackLinkData adapter."""
    if not api_key:
        raise ProviderError("Majestic API key yok.")
    endpoint = os.getenv("MAJESTIC_API_ENDPOINT", "https://api.majestic.com/api/json")
    params = {
        "app_api_key": api_key,
        "cmd": "GetBackLinkData",
        "item": _target_domain(target_url) or target_url,
        "Count": max(1, min(int(limit or 1000), 50000)),
        "datasource": os.getenv("MAJESTIC_DATASOURCE", "fresh"),
    }
    resp = _HTTP.get(endpoint, params=params, headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=REQUEST_TIMEOUT)
    _raise_for_response(resp, "Majestic")
    data = resp.json()
    if data.get("Code") and str(data.get("Code")).lower() != "ok":
        raise ProviderError(f"Majestic: {data.get('ErrorMessage') or data.get('FullError') or data.get('Code')}")
    raw_rows = (((data.get("DataTables") or {}).get("BackLinks") or {}).get("Data") or [])
    rows: list[dict[str, Any]] = []
    for r in raw_rows:
        source = r.get("SourceURL") or r.get("SourceUrl") or r.get("source_url") or ""
        target = r.get("TargetURL") or r.get("TargetUrl") or r.get("target_url") or target_url
        flags = str(r.get("FlagNoFollow") or r.get("Flags") or "").lower()
        follow = not ("nofollow" in flags or flags in {"1", "true"})
        lost = _bool_from_any(r.get("Deleted") or r.get("FlagDeleted"), False)
        rows.append({
            "source_url": source,
            "target_url": target,
            "source_domain": _hostname(source),
            "anchor": r.get("AnchorText") or r.get("LinkText") or "",
            "follow": follow,
            "status": "lost" if lost else "active",
            "authority": _float(r.get("TrustFlow") or r.get("CitationFlow"), 0.0),
            "first_seen": r.get("FirstIndexedDate") or "",
            "last_seen": r.get("LastSeenDate") or "",
            "provider": "majestic",
        })
    return ProviderResult(rows=rows, meta={"provider": "majestic", "endpoint": endpoint})


def fetch_moz_backlinks(api_key: str, target_url: str, limit: int = 1000) -> ProviderResult:
    """Moz Links API v2 adapter. Uses MOZ_API_ENDPOINT if your account endpoint differs."""
    if not api_key:
        raise ProviderError("Moz API token yok.")
    endpoint = os.getenv("MOZ_API_ENDPOINT", "https://lsapi.seomoz.com/v2/links")
    body = {
        "target": target_url,
        "target_scope": "root_domain",
        "source_scope": "page",
        "limit": max(1, min(int(limit or 1000), 1000)),
    }
    resp = _HTTP.post(endpoint, json=body, headers=_headers_bearer(api_key), timeout=REQUEST_TIMEOUT)
    _raise_for_response(resp, "Moz")
    data = resp.json()
    raw_rows = data.get("results") or data.get("links") or data.get("rows") or []
    rows: list[dict[str, Any]] = []
    for r in raw_rows:
        source = r.get("source_url") or r.get("source") or r.get("url_from") or ""
        target = r.get("target_url") or r.get("target") or r.get("url_to") or target_url
        rows.append({
            "source_url": source,
            "target_url": target,
            "source_domain": r.get("source_domain") or _hostname(source),
            "anchor": r.get("anchor_text") or r.get("anchor") or "",
            "follow": not _bool_from_any(r.get("nofollow"), False),
            "status": "lost" if _bool_from_any(r.get("lost") or r.get("is_lost"), False) else "active",
            "authority": _float(r.get("source_domain_authority") or r.get("domain_authority") or r.get("page_authority"), 0.0),
            "first_seen": r.get("first_seen") or "",
            "last_seen": r.get("last_seen") or "",
            "provider": "moz",
        })
    return ProviderResult(rows=rows, meta={"provider": "moz", "endpoint": endpoint})


def fetch_custom_backlinks(api_key: str, endpoint: str, target_url: str, limit: int = 1000) -> ProviderResult:
    endpoint = validate_custom_endpoint(endpoint)
    headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    resp = _HTTP.get(endpoint, params={"target": target_url, "limit": limit}, headers=headers, timeout=REQUEST_TIMEOUT, allow_redirects=False)
    _raise_for_redirect(resp, "Custom backlink")
    _raise_for_response(resp, "Custom backlink")
    data = resp.json()
    rows = data.get("rows") or data.get("backlinks") or data if isinstance(data, list) else []
    return ProviderResult(rows=list(rows), meta={"provider": "custom", "endpoint": endpoint})


def fetch_backlink_provider(provider: str, api_key: str, target_url: str, limit: int = 1000, custom_endpoint: str = "") -> ProviderResult:
    provider = (provider or "").strip().lower()
    if provider == "ahrefs":
        return fetch_ahrefs_backlinks(api_key, target_url, limit)
    if provider == "semrush":
        return fetch_semrush_backlinks(api_key, target_url, limit)
    if provider == "majestic":
        return fetch_majestic_backlinks(api_key, target_url, limit)
    if provider == "moz":
        return fetch_moz_backlinks(api_key, target_url, limit)
    if provider == "custom":
        return fetch_custom_backlinks(api_key, custom_endpoint, target_url, limit)
    raise ProviderError(f"Desteklenmeyen backlink provider: {provider}")


# ---------------------------------------------------------------------------
# SERP / rank provider adapters
# ---------------------------------------------------------------------------


def fetch_serpapi_ranks(api_key: str, keywords: list[str], target_url: str, country: str = "tr", device: str = "desktop", limit_keywords: int = 25) -> ProviderResult:
    if not api_key:
        raise ProviderError("SerpApi API key yok.")
    target_host = _target_domain(target_url)
    rows: list[dict[str, Any]] = []
    warnings: list[str] = []
    for keyword in keywords[:max(1, int(limit_keywords or 25))]:
        params = {
            "engine": "google",
            "q": keyword,
            "api_key": api_key,
            "gl": (country or "tr").lower(),
            "hl": "tr" if (country or "tr").lower() == "tr" else "en",
            "num": 100,
            "device": device or "desktop",
        }
        resp = _HTTP.get("https://serpapi.com/search.json", params=params, headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=REQUEST_TIMEOUT)
        _raise_for_response(resp, "SerpApi")
        data = resp.json()
        if data.get("error"):
            warnings.append(f"SerpApi {keyword}: {data.get('error')}")
            continue
        found = False
        for item in data.get("organic_results") or []:
            link = item.get("link") or ""
            pos = _int(item.get("position"), 0)
            if link and _same_or_subdomain(link, target_host):
                found = True
                rows.append({
                    "keyword": keyword,
                    "url": link,
                    "position": pos,
                    "search_volume": 0,
                    "engine": "google",
                    "country": country,
                    "device": device,
                    "date": "",
                    "provider": "serpapi",
                })
        if not found:
            warnings.append(f"SerpApi: '{keyword}' için ilk 100 sonuçta hedef domain bulunamadı.")
    return ProviderResult(rows=rows, warnings=warnings, meta={"provider": "serpapi"})


def _dataforseo_auth(api_key: str) -> tuple[str, str]:
    login = os.getenv("DATAFORSEO_LOGIN", "").strip()
    password = os.getenv("DATAFORSEO_PASSWORD", "").strip()
    if login and password:
        return login, password
    if ":" in (api_key or ""):
        left, right = api_key.split(":", 1)
        return left.strip(), right.strip()
    raise ProviderError("DataForSEO için SERP API key alanına login:password yazın veya DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD kullanın.")


def _location_code(country: str) -> int:
    mapping = {"tr": 2792, "us": 2840, "gb": 2826, "de": 2276, "fr": 2250, "nl": 2528, "es": 2724, "it": 2380}
    return mapping.get((country or "tr").lower(), 2792)


def fetch_dataforseo_ranks(api_key: str, keywords: list[str], target_url: str, country: str = "tr", device: str = "desktop", limit_keywords: int = 25) -> ProviderResult:
    login, password = _dataforseo_auth(api_key)
    target_host = _target_domain(target_url)
    rows: list[dict[str, Any]] = []
    warnings: list[str] = []
    endpoint = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"
    for keyword in keywords[:max(1, int(limit_keywords or 25))]:
        payload = [{
            "keyword": keyword,
            "location_code": _location_code(country),
            "language_code": "tr" if (country or "tr").lower() == "tr" else "en",
            "device": "mobile" if str(device).lower() == "mobile" else "desktop",
            "depth": 100,
        }]
        resp = _HTTP.post(endpoint, json=payload, auth=(login, password), headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=REQUEST_TIMEOUT)
        _raise_for_response(resp, "DataForSEO")
        data = resp.json()
        tasks = data.get("tasks") or []
        found = False
        for task in tasks:
            if _int(task.get("status_code"), 0) not in {20000, 20100} and task.get("status_message"):
                warnings.append(f"DataForSEO {keyword}: {task.get('status_message')}")
            for result in task.get("result") or []:
                for item in result.get("items") or []:
                    if item.get("type") not in {"organic", "featured_snippet", "ai_overview"}:
                        continue
                    link = item.get("url") or ""
                    pos = _int(item.get("rank_group") or item.get("rank_absolute"), 0)
                    if link and _same_or_subdomain(link, target_host):
                        found = True
                        rows.append({
                            "keyword": keyword,
                            "url": link,
                            "position": pos,
                            "search_volume": _int(item.get("keyword_info", {}).get("search_volume") if isinstance(item.get("keyword_info"), dict) else 0, 0),
                            "engine": "google",
                            "country": country,
                            "device": device,
                            "date": "",
                            "provider": "dataforseo",
                        })
        if not found:
            warnings.append(f"DataForSEO: '{keyword}' için ilk 100 sonuçta hedef domain bulunamadı.")
    return ProviderResult(rows=rows, warnings=warnings, meta={"provider": "dataforseo", "endpoint": endpoint})


def fetch_ahrefs_serp(api_key: str, keywords: list[str], target_url: str, country: str = "tr", device: str = "desktop", limit_keywords: int = 25) -> ProviderResult:
    if not api_key:
        raise ProviderError("Ahrefs API key yok.")
    endpoint = "https://api.ahrefs.com/v3/serp-overview/serp-overview"
    target_host = _target_domain(target_url)
    rows: list[dict[str, Any]] = []
    warnings: list[str] = []
    for keyword in keywords[:max(1, int(limit_keywords or 25))]:
        params = {
            "keyword": keyword,
            "country": (country or "tr").lower(),
            "top_positions": 100,
            "output": "json",
            "select": "position,url,top_keyword_volume,type,update_date",
        }
        resp = _HTTP.get(endpoint, params=params, headers=_headers_bearer(api_key), timeout=REQUEST_TIMEOUT)
        _raise_for_response(resp, "Ahrefs SERP")
        data = resp.json()
        found = False
        for item in data.get("positions") or []:
            link = item.get("url") or ""
            types = item.get("type") or []
            is_organic = "organic" in types or not types
            if link and is_organic and _same_or_subdomain(link, target_host):
                found = True
                rows.append({
                    "keyword": keyword,
                    "url": link,
                    "position": _int(item.get("position"), 0),
                    "search_volume": _int(item.get("top_keyword_volume"), 0),
                    "engine": "google",
                    "country": country,
                    "device": device,
                    "date": item.get("update_date") or "",
                    "provider": "ahrefs",
                })
        if not found:
            warnings.append(f"Ahrefs SERP: '{keyword}' için hedef domain bulunamadı.")
    return ProviderResult(rows=rows, warnings=warnings, meta={"provider": "ahrefs", "endpoint": endpoint})


def fetch_custom_serp(api_key: str, endpoint: str, keywords: list[str], target_url: str, country: str = "tr", device: str = "desktop", limit_keywords: int = 25) -> ProviderResult:
    endpoint = validate_custom_endpoint(endpoint)
    headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    rows: list[dict[str, Any]] = []
    for keyword in keywords[:max(1, int(limit_keywords or 25))]:
        resp = _HTTP.get(endpoint, params={"keyword": keyword, "target": target_url, "country": country, "device": device}, headers=headers, timeout=REQUEST_TIMEOUT, allow_redirects=False)
        _raise_for_redirect(resp, "Custom SERP")
        _raise_for_response(resp, "Custom SERP")
        data = resp.json()
        raw_rows = data.get("rows") or data.get("results") or data if isinstance(data, list) else []
        for r in raw_rows:
            r = dict(r)
            r.setdefault("keyword", keyword)
            r.setdefault("country", country)
            r.setdefault("device", device)
            r.setdefault("provider", "custom")
            rows.append(r)
    return ProviderResult(rows=rows, meta={"provider": "custom", "endpoint": endpoint})


def fetch_serp_provider(provider: str, api_key: str, keywords: list[str], target_url: str, country: str = "tr", device: str = "desktop", limit_keywords: int = 25, custom_endpoint: str = "") -> ProviderResult:
    provider = (provider or "").strip().lower()
    if provider == "serpapi":
        return fetch_serpapi_ranks(api_key, keywords, target_url, country, device, limit_keywords)
    if provider == "dataforseo":
        return fetch_dataforseo_ranks(api_key, keywords, target_url, country, device, limit_keywords)
    if provider == "ahrefs":
        return fetch_ahrefs_serp(api_key, keywords, target_url, country, device, limit_keywords)
    if provider == "custom":
        return fetch_custom_serp(api_key, custom_endpoint, keywords, target_url, country, device, limit_keywords)
    raise ProviderError(f"Desteklenmeyen SERP provider: {provider}")
