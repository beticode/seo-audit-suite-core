"""Stage 56: verified-egress HTTPAdapter for session-wide DNS rebinding
defense.

== Why this exists ==

Stage 51 added soft DNS rebinding protection inside
``crawler_engine.safe_request``: each HTTP hop re-resolves the host and
rejects requests whose new IP set is disjoint from what we cached at
URL validation time. That works, but it only protects requests that
flow through ``safe_request``. The same Session object is also used
for outbound calls to LLM APIs (OpenAI, Anthropic, Gemini), Google
PSI/CrUX/Search Console, backlink providers, and so on — those calls
go through the requests Session directly, not via safe_request.

This adapter mounts onto the Session itself and intercepts *every*
outbound request, re-verifying the host before the socket dials. The
AuditWorker mounts it on the crawl session; ``llm_client``,
``integration_services`` and ``analytics_log_service`` build their own
``verified_egress_session()`` for their direct API calls. The result:
a single defense-in-depth layer that protects audit traffic *and*
integration traffic.

== Why not "pinned-IP" override of _dns_host ==

The original Stage 56 plan was to pin the socket to a previously-vetted
IP by overriding ``urllib3.connection.HTTPConnection._dns_host``. In
urllib3 2.x, ``host`` and ``_dns_host`` are the same property (host
setter writes to _dns_host), so changing one changes the other. Pinning
the socket to an IP while keeping the Host header and TLS SNI on the
hostname requires fully overriding ``HTTPSConnection.connect()`` with a
manual socket + ssl.wrap_socket call, which is brittle across urllib3
versions (changes were already made in 2.x and 3.x is on the horizon).

Verified-egress gives most of the protection (rejecting flipped DNS
before the connection happens) without depending on urllib3 internals.
The remaining race — DNS flip between verify and socket dial — is
microseconds wide and requires the attacker to already control DNS for
a previously-validated host, at which point soft+verified-everywhere
catches the next request anyway.
"""
from __future__ import annotations

import logging
from typing import Optional
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter


LOGGER = logging.getLogger(__name__)


def _verify_or_raise(url: str) -> None:
    """Run url_safety.verify_no_rebinding and raise ConnectionError if
    the host's current DNS resolution looks rebinding-style. Imported
    lazily so tests can monkey-patch url_safety without forcing this
    module to reload."""
    try:
        from services.url_safety import verify_no_rebinding
    except Exception:  # pragma: no cover - url_safety should always import
        return
    try:
        ok, reason = verify_no_rebinding(url)
    except Exception as exc:
        LOGGER.debug("verify_no_rebinding(%s) raised: %s", url, exc)
        return
    if not ok:
        raise requests.exceptions.ConnectionError(
            f"Verified-egress reddetti: {reason}"
        )


class PinnedIPHTTPAdapter(HTTPAdapter):
    """requests adapter that verifies DNS state on every send().

    Drop-in replacement for the default HTTPAdapter. Behavior:

      * Before each request goes to the underlying PoolManager, we
        call url_safety.verify_no_rebinding on the request URL.
      * If that returns False (e.g. the host's IPs flipped to a
        disjoint set, or one of the fresh IPs is now in private
        space), we raise requests.exceptions.ConnectionError instead
        of dialing the socket.
      * If the host has no entry in the validation cache yet
        (e.g. first call to an LLM API endpoint), verify_no_rebinding
        falls through to validate_url, which caches the resolution
        and approves any public IP.
      * IP literals and proxied requests pass straight through.

    The class keeps the name ``PinnedIPHTTPAdapter`` for backwards
    compatibility with AuditWorker's mount call; the docstring above
    explains why pin-style overrides aren't safe in urllib3 2.x.
    """

    def send(self, request, **kwargs):
        url = request.url or ""
        scheme = ""
        try:
            scheme = urlparse(url).scheme.lower()
        except Exception:
            scheme = ""
        if scheme in {"http", "https"}:
            _verify_or_raise(url)
        return super().send(request, **kwargs)


def verified_egress_session() -> requests.Session:
    """Convenience builder for callers outside AuditWorker (LLM clients,
    integration tests, scripts) that want the same protection on
    arbitrary outbound traffic."""
    session = requests.Session()
    adapter = PinnedIPHTTPAdapter()
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session
