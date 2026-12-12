from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Optional
import re
from urllib.parse import unquote, urljoin, urlparse

try:
    import defusedxml.ElementTree as ET
except Exception:  # pragma: no cover - fallback only when defusedxml is unavailable
    import xml.etree.ElementTree as ET

import requests

from services.url_safety import strip_fragment, validate_url, verify_no_rebinding


StopFn = Callable[[], bool]
SafeTargetFn = Callable[[str], tuple[bool, str]]
LogFn = Callable[[str], None]
SafeRequestFn = Callable[..., requests.Response]


@dataclass
class SitemapFetchResult:
    """Normalized sitemap discovery payload used by the crawler and tests."""

    status: str
    sitemap_urls: list[str] = field(default_factory=list)
    url_count: int = 0
    discovered_urls: set[str] = field(default_factory=set)
    meta: dict[str, Any] = field(default_factory=dict)


def default_log(_message: str) -> None:
    return None


def safe_request(
    session: requests.Session,
    method: str,
    url: str,
    *,
    stop_requested: StopFn | None = None,
    is_safe_target: SafeTargetFn | None = None,
    allow_redirects: bool = True,
    stream: bool = False,
    timeout: Any = None,
    max_redirects: int = 8,
    **kwargs: Any,
) -> requests.Response:
    """Request wrapper with explicit redirect validation.

    requests' built-in redirect handling follows Location headers before the
    caller can re-validate the target. For a crawler/audit tool this is an SSRF
    risk, so redirects are followed manually and every hop is passed through the
    URL safety validator.

    Stage 43: also follows HTTP redirect method semantics (RFC 7231 §6.4):
    303 and (historically) 301/302 demote POST/PUT/DELETE to GET; 307/308
    preserve method. Streamed intermediate responses are closed to avoid
    leaking sockets in the underlying connection pool.
    """

    current_url = strip_fragment(url)
    current_method = method.upper()
    history: list[requests.Response] = []
    stop_fn = stop_requested or (lambda: False)
    # Stage 51: when the caller doesn't override the safety validator, use
    # verify_no_rebinding instead of validate_url so each hop also rejects
    # hosts whose DNS resolution flipped to an internal/disjoint IP set
    # between the initial validation and the actual request.
    validate = is_safe_target or verify_no_rebinding

    for _ in range(max_redirects + 1):
        if stop_fn():
            raise RuntimeError("Tarama iptal edildi.")
        ok, reason = validate(current_url)
        if not ok:
            raise ValueError(f"Güvenli olmayan hedef engellendi: {reason}")
        response = session.request(current_method, current_url, timeout=timeout, allow_redirects=False, stream=stream, **kwargs)
        if allow_redirects and response.is_redirect:
            location = response.headers.get("Location")
            if not location:
                response.history = history
                return response
            # Consume/close intermediate streamed body so the connection
            # returns to the pool. Without this, stream=True + redirects
            # leaks sockets.
            if stream:
                try:
                    response.close()
                except Exception:
                    pass
            history.append(response)
            if len(history) > max_redirects:
                raise requests.TooManyRedirects(f"Çok fazla yönlendirme: {url}")
            # Apply RFC 7231 method semantics:
            # 301/302: historically demoted to GET (kept that way for
            # browser compatibility), unless original method was HEAD.
            # 303: always demote to GET (except HEAD).
            # 307/308: preserve method and body.
            if response.status_code in (301, 302, 303) and current_method not in ("HEAD", "GET"):
                current_method = "GET"
                # Strip body-related kwargs so the GET doesn't carry a payload.
                for body_key in ("data", "json", "files"):
                    kwargs.pop(body_key, None)
            current_url = strip_fragment(urljoin(current_url, location))
            continue
        response.history = history
        return response
    raise requests.TooManyRedirects(f"Çok fazla yönlendirme: {url}")


def site_access(start_url: str, *, safe_request_fn: SafeRequestFn, timeout: Any, log_fn: LogFn | None = None) -> tuple[str, str, Optional[int], str]:
    """Return site availability summary without coupling to AuditWorker."""

    log = log_fn or default_log
    try:
        response = safe_request_fn("GET", start_url, timeout=timeout, allow_redirects=True)
        final_url = response.url
        return (
            "Erişilebilir" if response.ok else f"HTTP {response.status_code}",
            final_url,
            response.status_code,
            urlparse(start_url).scheme or "https",
        )
    except Exception as exc:
        log(f"Site erişim hatası: {exc}")
        return ("Erişilemiyor", start_url, None, urlparse(start_url).scheme or "https")


def fetch_robots(final_url: str, *, safe_request_fn: SafeRequestFn, timeout: Any) -> tuple[str, str]:
    robots_url = urljoin(final_url, "/robots.txt")
    try:
        response = safe_request_fn("GET", robots_url, timeout=timeout)
        if response.ok and response.text.strip():
            return "Var", robots_url
        return f"HTTP {response.status_code}", robots_url
    except Exception:
        return "Yok", robots_url


class RobotsRules:
    """robots.txt matcher following RFC 9309 (Google's behaviour).

    Python's ``urllib.robotparser`` applies the *first* matching line, does not
    understand ``*`` / ``$`` wildcards and depends on interpreter-version
    details. Joomla's default robots.txt starts with ``Allow: /*.css$`` style
    lines, so results could differ between machines (e.g. ``Disallow: /arama``
    was ignored on the hosted instance). This matcher instead:

    * picks the group(s) whose user-agent token appears in our product token,
      otherwise the ``*`` group(s) (several groups for the same agent merge);
    * applies the *longest* matching rule; on a tie ``Allow`` wins;
    * supports ``*`` (any sequence) and ``$`` (end of URL) in paths;
    * ignores empty ``Disallow:`` lines and never blocks ``/robots.txt``.
    """

    def __init__(self, text: str = "") -> None:
        self.groups: list[tuple[list[str], list[tuple[bool, str]]]] = []
        self.sitemaps: list[str] = []
        self.parse(text)

    def parse(self, text: str) -> None:
        self.groups = []
        self.sitemaps = []
        agents: list[str] = []
        rules: list[tuple[bool, str]] = []
        last_was_agent = False
        for raw in (text or "").lstrip("﻿").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip().lower()
            value = value.strip()
            if key in {"user-agent", "useragent"}:
                if not last_was_agent and agents:
                    self.groups.append((agents, rules))
                    agents, rules = [], []
                agents.append(value.lower())
                last_was_agent = True
                continue
            last_was_agent = False
            if key == "sitemap":
                if value:
                    self.sitemaps.append(value)
                continue
            if key in {"allow", "disallow"} and agents:
                if key == "disallow" and not value:
                    continue  # "Disallow:" boş = her şeye izin
                rules.append((key == "allow", value))
        if agents:
            self.groups.append((agents, rules))

    @property
    def rule_count(self) -> int:
        return sum(len(rules) for _agents, rules in self.groups)

    def _rules_for(self, user_agent: str) -> list[tuple[bool, str]]:
        product = (user_agent or "").lower()
        specific: list[tuple[bool, str]] = []
        wildcard: list[tuple[bool, str]] = []
        for agents, rules in self.groups:
            if any(a != "*" and a and a in product for a in agents):
                specific.extend(rules)
            elif "*" in agents:
                wildcard.extend(rules)
        return specific or wildcard

    @staticmethod
    def _normalize(value: str) -> str:
        return unquote(value or "")

    @classmethod
    def _matches(cls, pattern: str, target: str) -> bool:
        pattern = cls._normalize(pattern)
        anchored = pattern.endswith("$")
        if anchored:
            pattern = pattern[:-1]
        regex = "".join(".*" if ch == "*" else re.escape(ch) for ch in pattern)
        return re.match(regex + ("$" if anchored else ""), target) is not None

    def can_fetch(self, user_agent: str, url: str) -> bool:
        parsed = urlparse(url)
        target = self._normalize(parsed.path or "/")
        if parsed.query:
            target += "?" + self._normalize(parsed.query)
        if target == "/robots.txt":
            return True
        best_len = -1
        best_allow = True
        for allow, pattern in self._rules_for(user_agent):
            if not self._matches(pattern, target):
                continue
            length = len(pattern)
            if length > best_len or (length == best_len and allow and not best_allow):
                best_len = length
                best_allow = allow
        return best_allow


def load_robot_parser(robots_url: str, *, safe_request_fn: SafeRequestFn, timeout: Any) -> Optional[RobotsRules]:
    try:
        response = safe_request_fn("GET", robots_url, timeout=timeout)
        if not response.ok:
            return None
        return RobotsRules(response.text)
    except Exception:
        return None


def _valid_lastmod(value: str) -> bool:
    text = (value or "").strip()
    if not text:
        return False
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            datetime.strptime(text.replace("Z", "+0000") if fmt.endswith("%z") else text, fmt)
            return True
        except Exception:
            pass
    return False


def fetch_sitemaps(
    final_url: str,
    robots_url: str,
    *,
    safe_request_fn: SafeRequestFn,
    is_safe_target: SafeTargetFn | None = None,
    stop_requested: StopFn | None = None,
    timeout: Any,
    log_fn: LogFn | None = None,
    max_validation_files: int = 10,
) -> SitemapFetchResult:
    """Discover sitemap files and URLs.

    The function is intentionally side-effect free: it returns the discovered
    sitemap URLs, page URLs and validation metadata, while AuditWorker remains
    responsible for storing them on the job instance.
    """

    validate = is_safe_target or validate_url
    stop_fn = stop_requested or (lambda: False)
    log = log_fn or default_log
    candidates: list[str] = []
    try:
        robots_response = safe_request_fn("GET", robots_url, timeout=timeout)
        if robots_response.ok:
            for line in robots_response.text.splitlines():
                if line.lower().startswith("sitemap:"):
                    candidates.append(line.split(":", 1)[1].strip())
    except Exception:
        pass

    for path in ["/sitemap.xml", "/sitemap_index.xml"]:
        candidates.append(urljoin(final_url, path))

    unique: list[str] = []
    for candidate in candidates:
        if candidate and candidate not in unique:
            unique.append(candidate)

    visited_sitemaps: set[str] = set()
    discovered_urls: set[str] = set()
    found_urls: list[str] = []

    def walk_sitemap(candidate: str) -> None:
        if stop_fn():
            return
        candidate = strip_fragment(candidate)
        if not candidate or candidate in visited_sitemaps:
            return
        visited_sitemaps.add(candidate)
        ok, reason = validate(candidate)
        if not ok:
            log(f"Sitemap atlandı: {reason}")
            return
        try:
            response = safe_request_fn("GET", candidate, timeout=timeout)
            if not response.ok or not response.text.strip():
                return
            root = ET.fromstring(response.text)
        except Exception:
            return

        root_tag = root.tag.lower()
        locs = [el.text.strip() for el in root.iter() if el.tag.lower().endswith("loc") and el.text and el.text.strip()]
        if not locs:
            return
        found_urls.append(candidate)
        if root_tag.endswith("sitemapindex"):
            for loc in locs:
                walk_sitemap(urljoin(candidate, loc))
            return
        if root_tag.endswith("urlset"):
            for loc in locs:
                discovered_urls.add(strip_fragment(urljoin(candidate, loc)))
            return
        for loc in locs:
            lowered = loc.lower()
            if lowered.endswith(".xml") or "sitemap" in lowered:
                walk_sitemap(urljoin(candidate, loc))
            else:
                discovered_urls.add(strip_fragment(urljoin(candidate, loc)))

    invalid_lastmod = 0
    namespace_ok = True
    is_index = False
    warnings: list[str] = []

    for candidate in unique:
        walk_sitemap(candidate)

    for candidate in found_urls[:max_validation_files]:
        try:
            response = safe_request_fn("GET", candidate, timeout=timeout)
            root = ET.fromstring(response.text)
            root_tag = root.tag.lower()
            if root_tag.endswith("sitemapindex"):
                is_index = True
            if not (
                "http://www.sitemaps.org/schemas/sitemap/0.9" in root.tag
                or root.tag.endswith("urlset")
                or root.tag.endswith("sitemapindex")
            ):
                namespace_ok = False
            for element in root.iter():
                if element.tag.lower().endswith("lastmod") and element.text and not _valid_lastmod(element.text):
                    invalid_lastmod += 1
        except Exception as exc:
            warnings.append(f"Sitemap parse: {exc}")

    if found_urls:
        meta = {
            "valid": True,
            "is_index": is_index,
            "invalid_lastmod": invalid_lastmod,
            "namespace_ok": namespace_ok,
            "warnings": warnings[:5],
        }
        if len(discovered_urls) > 50000:
            meta["warnings"].append("50.000 URL üstü sitemap yapısı tespit edildi.")
        return SitemapFetchResult("Bulundu", found_urls, len(discovered_urls), discovered_urls, meta)

    return SitemapFetchResult(
        "Bulunamadı",
        [],
        0,
        discovered_urls,
        {"valid": False, "is_index": False, "invalid_lastmod": 0, "namespace_ok": True, "warnings": []},
    )
