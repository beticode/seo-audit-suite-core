from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup

from core.audit_models import PageResult
from analyzers.link_image_analyzer import same_scope

TRACKER_DOMAIN_PATTERNS = [
    "googletagmanager.com", "google-analytics.com", "analytics.google.com", "stats.g.doubleclick.net",
    "googleadservices.com", "doubleclick.net", "connect.facebook.net", "facebook.com/tr", "fbq(",
    "clarity.ms", "hotjar.com", "static.hotjar.com", "yandex.ru/metrika", "mc.yandex", "metrika.yandex",
    "tiktok.com/i18n/pixel", "snap.licdn.com", "linkedin.com/px", "matomo", "plausible.io",
    "cloudflareinsights.com", "newrelic", "fullstory", "mouseflow", "crazyegg", "segment.com",
]
CONSENT_MANAGER_PATTERNS = [
    "cookie consent", "cookiebanner", "cookie-banner", "cookiebot", "onetrust", "cookieyes", "iubenda",
    "consentmanager", "didomi", "quantcast", "klaro", "tarteaucitron", "n3tconsent", "n3tcookie",
    "gdpr", "kvkk", "çerez", "cerez", "cookie preferences", "cookie settings", "privacy settings",
    "data-cookiecategory", "data-consent", "data-vf-consent", "consent-mode",
]
CONSENT_MODE_V2_PATTERNS = ["gtag('consent'", 'gtag("consent"', "analytics_storage", "ad_storage", "ad_user_data", "ad_personalization"]
SENSITIVE_COOKIE_RE = re.compile(r"(session|sess|sid|token|auth|login|user|joomla|php|csrf|xsrf|jwt)", re.I)
WEAK_REFERRER_POLICIES = {"", "unsafe-url", "no-referrer-when-downgrade", "origin"}


def has_any_pattern(text: str, patterns: list[str]) -> bool:
    low = (text or "").lower()
    return any(p.lower() in low for p in patterns)


def classify_tracker_domain(src_or_text: str) -> bool:
    low = (src_or_text or "").lower()
    return any(pattern.lower() in low for pattern in TRACKER_DOMAIN_PATTERNS)


def get_all_header_values(response: Any, header_name: str) -> list[str]:
    values: list[str] = []
    try:
        raw_headers = getattr(getattr(response, "raw", None), "headers", None)
        if raw_headers is not None:
            if hasattr(raw_headers, "get_all"):
                values.extend([str(x) for x in raw_headers.get_all(header_name) or []])
            elif hasattr(raw_headers, "getlist"):
                values.extend([str(x) for x in raw_headers.getlist(header_name) or []])
    except Exception:
        pass
    direct = response.headers.get(header_name)
    if direct and direct not in values:
        values.append(str(direct))
    return [v for v in values if v]


def parse_hsts_header(value: str) -> tuple[int, bool, bool]:
    max_age = 0
    include_subdomains = False
    preload = False
    for part in [p.strip() for p in (value or "").split(";") if p.strip()]:
        lower = part.lower()
        if lower.startswith("max-age"):
            try:
                max_age = int(part.split("=", 1)[1].strip())
            except Exception:
                max_age = 0
        elif lower == "includesubdomains":
            include_subdomains = True
        elif lower == "preload":
            preload = True
    return max_age, include_subdomains, preload


def _split_set_cookie_chunks(raw: str) -> list[str]:
    """Split a single Set-Cookie header value into individual cookies.

    Stage 43: replaces the previous regex-only split which broke on values
    like ``expires=Wed, 01 Jan 2026 ...``. We walk the string and treat a
    comma as a separator only when the next non-space token looks like a
    new cookie name (``token=``) at the top level (not inside quotes and
    not preceded by an attribute name that legitimately contains commas).

    The safest call site is to pass ``response.raw.headers.get_all('Set-Cookie')``
    which already returns one cookie per element; in that case each element
    survives this function untouched.
    """
    if not raw:
        return []
    parts: list[str] = []
    buf: list[str] = []
    i = 0
    length = len(raw)
    while i < length:
        ch = raw[i]
        if ch == ",":
            # Look ahead: skip spaces, then check if we see "token=" with
            # an allowed cookie-name character set.
            j = i + 1
            while j < length and raw[j] == " ":
                j += 1
            k = j
            while k < length and (raw[k].isalnum() or raw[k] in "_-!#$%&'*+.^`|~"):
                k += 1
            if k > j and k < length and raw[k] == "=":
                # Boundary between two cookies.
                parts.append("".join(buf).strip())
                buf = []
                i = j
                continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return [p for p in parts if p]


def cookie_security_counters(set_cookie_headers: list[str], is_https: bool) -> dict[str, int]:
    counters = {"total": 0, "secure_missing": 0, "httponly_missing": 0, "samesite_missing": 0}
    for raw in set_cookie_headers:
        # Each element of set_cookie_headers may itself contain one or
        # several cookies depending on which header API produced the list.
        for chunk in _split_set_cookie_chunks(raw or ""):
            head = chunk.split(";", 1)[0]
            if "=" not in head:
                continue
            counters["total"] += 1
            lower = chunk.lower()
            name = head.split("=", 1)[0].strip()
            if is_https and "secure" not in lower:
                counters["secure_missing"] += 1
            if SENSITIVE_COOKIE_RE.search(name) and "httponly" not in lower:
                counters["httponly_missing"] += 1
            if "samesite" not in lower:
                counters["samesite_missing"] += 1
    return counters


def csp_directives(csp_value: str) -> set[str]:
    dirs = set()
    for part in (csp_value or "").split(";"):
        token = part.strip().split(" ", 1)[0].lower()
        if token:
            dirs.add(token)
    return dirs


def csp_directive_map(csp_value: str) -> dict[str, list[str]]:
    """Parse a CSP header into {directive: [source tokens]} (first occurrence wins, per spec)."""
    result: dict[str, list[str]] = {}
    for part in (csp_value or "").split(";"):
        tokens = part.strip().split()
        if not tokens:
            continue
        name = tokens[0].lower()
        if name not in result:
            result[name] = [t.lower() for t in tokens[1:]]
    return result


def csp_script_weakness(csp_value: str) -> tuple[bool, bool]:
    """(unsafe_inline, unsafe_eval) for SCRIPT execution only.

    Only script-src / script-src-elem / script-src-attr (falling back to default-src)
    decide whether inline scripts run. 'unsafe-inline' in style-src is a low-risk,
    common setting and is not reported here. A nonce, hash or 'strict-dynamic' makes
    browsers ignore 'unsafe-inline' (CSP Level 2+), so it is not counted as weak then.
    """
    directives = csp_directive_map(csp_value)
    script_keys = [k for k in ("script-src", "script-src-elem", "script-src-attr") if k in directives]
    if not script_keys and "default-src" in directives:
        script_keys = ["default-src"]
    unsafe_inline = False
    unsafe_eval = False
    for key in script_keys:
        sources = directives[key]
        neutralised = any(t.startswith("'nonce-") or t.startswith("'sha256-") or t.startswith("'sha384-") or t.startswith("'sha512-") or t == "'strict-dynamic'" for t in sources)
        if "'unsafe-inline'" in sources and not neutralised:
            unsafe_inline = True
        if "'unsafe-eval'" in sources:
            unsafe_eval = True
    return unsafe_inline, unsafe_eval


def get_http_version(response: Any) -> str:
    version = getattr(getattr(response, "raw", None), "version", None)
    mapping = {10: "HTTP/1.0", 11: "HTTP/1.1", 20: "HTTP/2", 30: "HTTP/3"}
    return mapping.get(version, "")


def normalized_base_path_url(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path or "/"
    return urlunparse((parsed.scheme, parsed.netloc, path, "", "", ""))


def extract_parameter_keys(url: str) -> list[str]:
    parsed = urlparse(url)
    if not parsed.query:
        return []
    keys: list[str] = []
    for part in parsed.query.split("&"):
        key = (part.split("=", 1)[0] or "").strip().lower()
        if key:
            keys.append(key)
    return keys


# Mixed content = an HTTPS page that LOADS a sub-resource over plain HTTP.
# Ordinary navigation links (<a href="http://...">), canonical/alternate links,
# XML namespaces (xmlns="http://www.w3.org/...") and form actions are NOT mixed
# content; form actions have their own "insecure_form_actions" check.
MIXED_CONTENT_SRC_TAGS = {
    "img": ("src", "srcset", "data-src"),
    "source": ("src", "srcset"),
    "script": ("src",),
    "iframe": ("src",),
    "frame": ("src",),
    "embed": ("src",),
    "audio": ("src",),
    "video": ("src", "poster"),
    "track": ("src",),
    "object": ("data",),
    "input": ("src",),  # <input type="image">
}
MIXED_CONTENT_LINK_RELS = {
    "stylesheet", "icon", "shortcut", "apple-touch-icon", "apple-touch-icon-precomposed",
    "mask-icon", "preload", "modulepreload", "prefetch", "manifest",
}
_CSS_HTTP_URL_RE = re.compile(r"url\(\s*['\"]?(http://[^'\")\s]+)", re.I)
_CSS_HTTP_IMPORT_RE = re.compile(r"@import\s+['\"](http://[^'\"]+)", re.I)


def _http_urls_in_attr(value: str, is_srcset: bool) -> list[str]:
    value = (value or "").strip()
    if not value:
        return []
    candidates = [part.strip().split()[0] for part in value.split(",") if part.strip()] if is_srcset else [value]
    return [c for c in candidates if c.lower().startswith("http://")]


def find_mixed_content_resources(soup: BeautifulSoup) -> list[str]:
    """Return HTTP sub-resource URLs that an HTTPS page would load (deduplicated, in order)."""
    found: list[str] = []
    for tag_name, attrs in MIXED_CONTENT_SRC_TAGS.items():
        for el in soup.find_all(tag_name):
            for attr in attrs:
                found.extend(_http_urls_in_attr(str(el.get(attr) or ""), attr.endswith("srcset")))
    for el in soup.find_all("link"):
        rels = el.get("rel") or []
        if isinstance(rels, str):
            rels = rels.split()
        if {str(r).lower() for r in rels} & MIXED_CONTENT_LINK_RELS:
            found.extend(_http_urls_in_attr(str(el.get("href") or ""), False))
    for el in soup.find_all(style=True):
        found.extend(_CSS_HTTP_URL_RE.findall(str(el.get("style") or "")))
    for el in soup.find_all("style"):
        css = el.get_text() or ""
        found.extend(_CSS_HTTP_URL_RE.findall(css))
        found.extend(_CSS_HTTP_IMPORT_RE.findall(css))
    return list(dict.fromkeys(found))


def apply_initial_security_cache_headers(page: PageResult, response: Any) -> None:
    page.cache_control = response.headers.get("Cache-Control", "")
    page.etag = response.headers.get("ETag", "")
    page.expires_header = response.headers.get("Expires", "")
    page.vary_header = response.headers.get("Vary", "")
    page.immutable_cache = "immutable" in page.cache_control.lower()
    page.content_encoding = response.headers.get("Content-Encoding", "")
    page.compression_enabled = bool(page.content_encoding)
    page.keep_alive = "keep-alive" in (response.headers.get("Connection", "") or "").lower()

    hsts_header = response.headers.get("Strict-Transport-Security", "")
    csp_header = response.headers.get("Content-Security-Policy", "")
    page.hsts_found = bool(hsts_header)
    page.csp_found = bool(csp_header)
    page.x_content_type_options_found = bool(response.headers.get("X-Content-Type-Options"))
    page.permissions_policy_found = bool(response.headers.get("Permissions-Policy"))
    page.x_frame_options_found = bool(response.headers.get("X-Frame-Options"))
    page.referrer_policy_found = bool(response.headers.get("Referrer-Policy"))
    page.server_header = response.headers.get("Server", "")
    page.powered_by_header = response.headers.get("X-Powered-By", "")
    page.server_exposed = bool(page.server_header)
    page.powered_by_exposed = bool(page.powered_by_header)
    page.hsts_max_age, page.hsts_include_subdomains, page.hsts_preload = parse_hsts_header(hsts_header)
    page.hsts_too_short = bool(page.is_https and (not page.hsts_found or page.hsts_max_age < 15552000))
    page.csp_header = csp_header
    csp_ro = response.headers.get("Content-Security-Policy-Report-Only", "")
    page.csp_report_only_found = bool(csp_ro)
    csp_text = " ".join([csp_header, csp_ro]).lower()
    csp_dirs = csp_directives(csp_header)
    page.csp_unsafe_inline, page.csp_unsafe_eval = csp_script_weakness(csp_header)
    page.csp_missing_default_src = bool(page.csp_found and "default-src" not in csp_dirs)
    page.csp_missing_frame_ancestors = bool(page.csp_found and "frame-ancestors" not in csp_dirs)
    page.csp_missing_object_src = bool(page.csp_found and "object-src" not in csp_dirs)
    page.cors_allow_origin = response.headers.get("Access-Control-Allow-Origin", "")
    page.cors_allow_credentials = response.headers.get("Access-Control-Allow-Credentials", "")
    page.cors_permissive = page.cors_allow_origin.strip() == "*" or (page.cors_allow_credentials.lower() == "true" and page.cors_allow_origin.strip() == "*")
    refp = (response.headers.get("Referrer-Policy", "") or "").strip().lower()
    page.referrer_policy_weak = refp in WEAK_REFERRER_POLICIES
    page.permissions_policy_weak = not bool(response.headers.get("Permissions-Policy"))
    cookie_counts = cookie_security_counters(get_all_header_values(response, "Set-Cookie"), page.is_https)
    page.set_cookie_count = cookie_counts["total"]
    page.cookies_secure_missing = cookie_counts["secure_missing"]
    page.cookies_httponly_missing = cookie_counts["httponly_missing"]
    page.cookies_samesite_missing = cookie_counts["samesite_missing"]
    page.last_modified = response.headers.get("Last-Modified", "")
    page.http_version = get_http_version(response)


def apply_consent_signals(page: PageResult, soup: BeautifulSoup, html_lower: str) -> None:
    page.csp_meta_found = bool(soup.find("meta", attrs={"http-equiv": re.compile(r"Content-Security-Policy", re.I)}))
    page.consent_manager_detected = has_any_pattern(html_lower, CONSENT_MANAGER_PATTERNS)
    page.consent_mode_v2_detected = has_any_pattern(html_lower, CONSENT_MODE_V2_PATTERNS)
    page.cookie_consent_found = page.consent_manager_detected or bool(soup.select('#vf-cookie-consent, .vf-cookie-consent, [data-vf-consent], [data-vf-consent-action], #vf-cookie-open, .cookie-consent, .cookie-banner, .cc-window, [data-cookiecategory], [data-consent]'))


def apply_resource_signals(
    page: PageResult,
    soup: BeautifulSoup,
    *,
    final_url: str,
    base_netloc: str,
    include_subdomains: bool,
    third_party_domains: set[str],
) -> None:
    page.picture_source_used = bool(soup.find("picture") and soup.find("source"))
    page.preload_found = bool(soup.find("link", rel=lambda v: v and "preload" in str(v).lower()))
    page.image_preload_count = len([x for x in soup.find_all("link", rel=lambda v: v and "preload" in str(v).lower()) if (x.get("as") or "").lower() == "image"])
    page.preconnect_count = len(soup.find_all("link", rel=lambda v: v and "preconnect" in str(v).lower()))
    page.dns_prefetch_count = len(soup.find_all("link", rel=lambda v: v and "dns-prefetch" in str(v).lower()))

    scripts = soup.find_all("script")
    page.script_file_count = len([s for s in scripts if s.get("src")])
    tracker_domains: set[str] = set()
    for script in scripts:
        src = (script.get("src") or "").strip()
        inline_text = script.get_text(" ", strip=True)[:4000]
        if src:
            abs_src = urljoin(final_url, src)
            sp = urlparse(abs_src)
            is_external_script = bool(sp.netloc and not same_scope(base_netloc, sp.netloc, include_subdomains))
            if is_external_script:
                page.external_script_count += 1
                third_party_domains.add(sp.netloc)
                if not script.get("integrity"):
                    page.external_scripts_without_sri += 1
                if classify_tracker_domain(abs_src):
                    page.tracker_script_count += 1
                    tracker_domains.add(sp.netloc)
        if classify_tracker_domain(src or inline_text):
            page.tracker_script_count += 1
    stylesheet_tags = soup.find_all("link", rel=lambda v: v and "stylesheet" in str(v).lower())
    for link_tag in stylesheet_tags:
        href = (link_tag.get("href") or "").strip()
        abs_href = urljoin(final_url, href)
        hp = urlparse(abs_href)
        if hp.netloc and not same_scope(base_netloc, hp.netloc, include_subdomains):
            page.external_stylesheet_count += 1
            third_party_domains.add(hp.netloc)
            if not link_tag.get("integrity"):
                page.external_stylesheets_without_sri += 1
    page.sri_script_count = len([x for x in scripts if x.get("src") and x.get("integrity")])
    page.sri_stylesheet_count = len([x for x in stylesheet_tags if x.get("href") and x.get("integrity")])
    page.tracker_domains = ", ".join(sorted(tracker_domains)[:20])

    page.blocking_script_count = len([s for s in scripts if s.get("src") and not s.has_attr("defer") and not s.has_attr("async") and (s.get("type") or "").lower() not in {"module", "application/json", "application/ld+json"}])
    page.defer_script_count = len([s for s in scripts if s.get("src") and s.has_attr("defer")])
    page.async_script_count = len([s for s in scripts if s.get("src") and s.has_attr("async")])
    page.stylesheet_count = len(stylesheet_tags)
    page.font_preload_count = len([x for x in soup.find_all("link", rel=lambda v: v and "preload" in str(v).lower()) if (x.get("as") or "").lower() == "font"])
    font_links = [x for x in soup.find_all(["link", "source"]) if any((x.get(attr) or "").lower().endswith(ext) for attr in ["href", "srcset", "src"] for ext in [".woff2", ".woff", ".ttf", ".otf"])]
    page.font_file_count = len(font_links)
    page.font_woff2_count = len([x for x in font_links if any((x.get(attr) or "").lower().endswith(".woff2") for attr in ["href", "srcset", "src"])])


def apply_security_privacy_score(page: PageResult, security_privacy_mode: str) -> None:
    page.privacy_contact_risk = bool(page.form_inputs > 0 and not (page.privacy_link_found or page.cookie_policy_link_found))
    page.analytics_without_consent_risk = bool(page.tracker_script_count > 0 and not page.cookie_consent_found and not page.consent_mode_v2_detected)
    missing_headers: list[str] = []
    if page.is_https and not page.hsts_found:
        missing_headers.append("HSTS")
    if not page.csp_found and not page.csp_meta_found:
        missing_headers.append("CSP")
    if not page.x_content_type_options_found:
        missing_headers.append("X-Content-Type-Options")
    if not page.x_frame_options_found and not (page.csp_found and not page.csp_missing_frame_ancestors):
        missing_headers.append("X-Frame-Options/frame-ancestors")
    if not page.referrer_policy_found:
        missing_headers.append("Referrer-Policy")
    if not page.permissions_policy_found:
        missing_headers.append("Permissions-Policy")
    page.security_missing_header_count = len(missing_headers)
    page.security_missing_headers = ", ".join(missing_headers)
    sec_penalty = (
        page.security_missing_header_count * 8
        + int(page.csp_unsafe_inline) * 6
        + int(page.csp_unsafe_eval) * 8
        + int(page.hsts_too_short) * 8
        + int(page.cors_permissive) * 12
        + min(page.cookies_secure_missing + page.cookies_httponly_missing + page.cookies_samesite_missing, 10) * 3
        + min(page.external_scripts_without_sri + page.external_stylesheets_without_sri, 10) * 2
        + int(page.analytics_without_consent_risk) * 10
        + int(page.privacy_contact_risk) * 8
    )
    page.security_header_score = max(0, min(100, 100 - sec_penalty))
    page.security_privacy_mode = security_privacy_mode
    page.security_privacy_summary = f"missing:{page.security_missing_headers or '-'}; cookies:{page.set_cookie_count}; trackers:{page.tracker_script_count}; consent:{'yes' if page.cookie_consent_found else 'no'}; csp:{'yes' if page.csp_found or page.csp_meta_found else 'no'}"
