from __future__ import annotations

import ipaddress
import socket
import threading
import time
from urllib.parse import urlparse, urlunparse


# Stage 51: DNS rebinding soft protection.
#
# A "DNS rebinding" attack works like this: the attacker controls a domain
# whose DNS server returns a public IP for the first lookup (so validate_url
# accepts the URL), then a private/internal IP for the second lookup (so the
# actual HTTP request hits a server inside the user's network — like a
# router admin panel or cloud metadata endpoint).
#
# Full protection requires a custom requests HTTPAdapter that pins the
# socket connection to the IPs from the first resolution. That's a larger
# refactor. This module instead does a lighter, soft check:
#
#  - `validate_url` caches the set of IPs each host resolved to during the
#    first successful validation.
#  - `verify_no_rebinding(url)` re-resolves the host and returns False if
#    the new IP set has no overlap with the cached one, or if any of the
#    new IPs are private/loopback/etc. The crawler can call this just
#    before each request.
#
# The cache has a short TTL so legitimate DNS round-robin doesn't trigger
# false positives forever, but is long enough to cover a typical crawl
# session.

_DNS_CACHE_TTL_SECONDS = 600
_dns_cache_lock = threading.Lock()
_dns_cache: dict[str, tuple[float, frozenset[str]]] = {}


def _cache_resolved_ips(host: str, ips: set[str]) -> None:
    with _dns_cache_lock:
        _dns_cache[host] = (time.time(), frozenset(ips))


def _cached_resolved_ips(host: str) -> frozenset[str] | None:
    with _dns_cache_lock:
        entry = _dns_cache.get(host)
        if not entry:
            return None
        ts, ips = entry
        if time.time() - ts > _DNS_CACHE_TTL_SECONDS:
            _dns_cache.pop(host, None)
            return None
        return ips


def clear_dns_cache() -> None:
    """Reset the host-IP cache. Tests and long-running daemons may call this."""
    with _dns_cache_lock:
        _dns_cache.clear()


def pinned_ip_for(host: str) -> str | None:
    """Return one of the IPs the host resolved to during the last
    successful validate_url. Stage 56 uses this from a custom requests
    HTTPAdapter to bypass requests/urllib3's own DNS lookup, so the
    socket connects to an IP we previously vetted instead of whatever
    DNS returns at request time.

    Returns None when the cache is cold so the adapter can fall back to
    the library's default resolver (which is then validated again by
    crawler_engine.safe_request → verify_no_rebinding).

    Selection is deterministic (IPv4 first, lexicographic tiebreak) so
    parallel workers pinning the same host hit the same IP, sharing the
    underlying connection pool slot."""
    if not host:
        return None
    norm = _normalize_hostname(host)
    if not norm:
        return None
    # IP literals: nothing to resolve.
    try:
        ipaddress.ip_address(norm)
        return norm
    except Exception:
        pass
    cached = _cached_resolved_ips(norm)
    if not cached:
        return None
    # Prefer IPv4 (has a dot, no colons) — most production endpoints are
    # reachable over v4 even when v6 records exist, and v6 adds dial-up
    # latency in containerized environments.
    sorted_ips = sorted(cached, key=lambda ip: (0 if ":" not in ip else 1, ip))
    return sorted_ips[0] if sorted_ips else None


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url:
        return url
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def strip_fragment(url: str) -> str:
    parsed = urlparse(url)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path or "/", parsed.params, parsed.query, ""))


def _normalize_hostname(host: str) -> str:
    host = (host or "").strip().rstrip(".")
    if not host:
        return ""
    try:
        host = host.encode("idna").decode("ascii")
    except Exception:
        host = host.lower()
    return host.lower()


def _is_blocked_ip(ip_value: str) -> bool:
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


def _resolve_hostname_ips(host: str) -> set[str]:
    resolved: set[str] = set()
    try:
        for info in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP):
            if info and len(info) >= 5 and info[4]:
                resolved.add(info[4][0])
    except socket.gaierror:
        return set()
    except Exception:
        return set()
    return resolved


def validate_url(url: str) -> tuple[bool, str]:
    try:
        parsed = urlparse(url)
    except Exception:
        return False, "URL ayrıştırılamadı."
    if parsed.scheme not in ("http", "https"):
        return False, "Yalnızca http:// veya https:// destekleniyor."
    if parsed.username or parsed.password:
        return False, "Kullanıcı bilgisi içeren URL'lere izin verilmiyor."
    host = _normalize_hostname(parsed.hostname or "")
    if not host:
        return False, "Geçersiz alan adı."
    is_ip_literal = False
    try:
        ipaddress.ip_address(host)
        is_ip_literal = True
    except Exception:
        is_ip_literal = False
    if not is_ip_literal and "." not in host:
        return False, "Geçersiz alan adı."
    blocked_suffixes = (".localhost", ".local", ".internal", ".lan", ".home", ".arpa")
    if host in {"localhost", "metadata.google.internal"} or host.endswith(blocked_suffixes):
        return False, f"Yerel/özel host engellendi: {host}"
    if is_ip_literal:
        if _is_blocked_ip(host):
            return False, f"Yerel/özel ağ adresine istek yapılamaz: {host}"
        return True, ""
    resolved_ips = _resolve_hostname_ips(host)
    if not resolved_ips:
        return True, ""
    for ip_value in resolved_ips:
        if _is_blocked_ip(ip_value):
            return False, f"Yerel/özel IP'ye çözümlenen host engellendi: {host} -> {ip_value}"
    # Stage 51: remember which IPs this host pointed at when we accepted
    # it. verify_no_rebinding() compares fresh resolutions against this set.
    _cache_resolved_ips(host, resolved_ips)
    return True, ""


def verify_no_rebinding(url: str) -> tuple[bool, str]:
    """Re-resolve the URL's host and check the result against the cache.

    Returns ``(ok, reason)``. If the host wasn't previously validated
    (cache miss) we re-run a fresh validate_url so callers don't have to
    distinguish between "first call" and "later call". If the host *was*
    cached but the fresh resolution returns no overlap with the cached
    IPs — or any of the fresh IPs would be blocked — we reject with a
    DNS rebinding reason so the crawler can skip the request.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return False, "URL ayrıştırılamadı."
    host = _normalize_hostname(parsed.hostname or "")
    if not host:
        return False, "Geçersiz alan adı."
    # IP literals don't suffer from rebinding (no name lookup).
    try:
        ipaddress.ip_address(host)
        return validate_url(url)
    except Exception:
        pass
    cached = _cached_resolved_ips(host)
    if cached is None:
        return validate_url(url)
    fresh = _resolve_hostname_ips(host)
    if not fresh:
        # Network problem, not a rebinding signal. Don't block.
        return True, ""
    for ip_value in fresh:
        if _is_blocked_ip(ip_value):
            return False, f"DNS rebinding tespiti: {host} şimdi yerel IP'ye çözümlüyor ({ip_value})."
    if not (cached & fresh):
        return False, (
            f"DNS rebinding tespiti: {host} ilk doğrulamada "
            f"{sorted(cached)} IP'lerine, şimdi {sorted(fresh)} IP'lerine çözümlüyor."
        )
    # Refresh the cache so legitimate rotations are remembered too.
    _cache_resolved_ips(host, cached | fresh)
    return True, ""
