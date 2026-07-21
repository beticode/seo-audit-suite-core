"""Stage 56 regression tests: verified-egress HTTPAdapter.

Stage 51 added DNS rebinding protection inside crawler_engine.safe_request.
Stage 56 extends that protection to *every* outbound request the Session
makes — not just the audit crawl hops, but also LLM API calls, Google
PSI/CrUX/GSC, backlink provider calls, etc. The mechanism is a
requests.adapters.HTTPAdapter subclass that calls
url_safety.verify_no_rebinding before each send().

Why not a pinned-IP socket override (the original Stage 56 plan)?

In urllib3 2.x, ``HTTPConnection.host`` is a property whose setter
writes to ``_dns_host`` and whose getter reads from it — they're the
same value. Pinning the socket to an IP while keeping Host header and
TLS SNI on the hostname would require fully replacing
``HTTPSConnection.connect()`` with a manual socket + ssl_context.wrap
call, which is fragile across urllib3 minor versions. The
verified-egress approach gives almost the same protection (block before
the socket dials when DNS has flipped to a disjoint or private set)
without depending on urllib3 internals.

Tests below pin:
  1. The adapter subclasses requests.adapters.HTTPAdapter (drop-in).
  2. send() calls url_safety.verify_no_rebinding before super().send().
  3. A rejected verify result raises ConnectionError instead of dialing.
  4. Cold-cache hosts pass through (verify_no_rebinding falls through
     to validate_url and approves any public IP).
  5. url_safety.pinned_ip_for behaves correctly (kept for future use).
  6. AuditWorker mounts the adapter onto its session.
"""
from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch


class Stage56AdapterShapeTest(unittest.TestCase):
    def test_adapter_is_http_adapter_subclass(self):
        from requests.adapters import HTTPAdapter
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter
        self.assertTrue(issubclass(PinnedIPHTTPAdapter, HTTPAdapter))

    def test_verified_egress_session_factory(self):
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter, verified_egress_session
        session = verified_egress_session()
        # Both schemes mount the pinned adapter.
        self.assertIsInstance(session.get_adapter("https://example.com/"),
                              PinnedIPHTTPAdapter)
        self.assertIsInstance(session.get_adapter("http://example.com/"),
                              PinnedIPHTTPAdapter)


class Stage56SendVerifiesTest(unittest.TestCase):
    def setUp(self):
        from services import url_safety
        url_safety.clear_dns_cache()

    def test_send_calls_verify_no_rebinding_before_dialing(self):
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter
        adapter = PinnedIPHTTPAdapter()
        req = MagicMock(url="https://example.com/path")
        sentinel = MagicMock()
        with patch("services.url_safety.verify_no_rebinding", return_value=(True, "")) as ver, \
             patch.object(PinnedIPHTTPAdapter.__mro__[1], "send", return_value=sentinel) as sup:
            out = adapter.send(req)
        self.assertIs(out, sentinel)
        ver.assert_called_once_with("https://example.com/path")
        sup.assert_called_once()

    def test_send_raises_connection_error_when_verify_rejects(self):
        import requests
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter
        adapter = PinnedIPHTTPAdapter()
        req = MagicMock(url="https://attacker.example/path")
        with patch("services.url_safety.verify_no_rebinding",
                   return_value=(False, "DNS rebinding tespiti")) as ver, \
             patch.object(PinnedIPHTTPAdapter.__mro__[1], "send") as sup:
            with self.assertRaises(requests.exceptions.ConnectionError) as ctx:
                adapter.send(req)
        ver.assert_called_once()
        # super().send must NOT be called when verify rejects.
        sup.assert_not_called()
        self.assertIn("DNS rebinding", str(ctx.exception))

    def test_send_skips_non_http_schemes(self):
        # Adapter may be reached for ftp:// or data:// URLs in some
        # call paths; we don't want to crash there.
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter
        adapter = PinnedIPHTTPAdapter()
        req = MagicMock(url="data:text/plain;base64,SGVsbG8=")
        with patch("services.url_safety.verify_no_rebinding") as ver, \
             patch.object(PinnedIPHTTPAdapter.__mro__[1], "send", return_value="ok") as sup:
            out = adapter.send(req)
        self.assertEqual(out, "ok")
        ver.assert_not_called()
        sup.assert_called_once()

    def test_send_swallows_verify_exceptions_fail_open(self):
        # If verify_no_rebinding itself blows up (network glitch, etc.)
        # we should not block the request entirely. The previous layers
        # (safe_request etc.) still run their own checks.
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter
        adapter = PinnedIPHTTPAdapter()
        req = MagicMock(url="https://example.com/")
        with patch("services.url_safety.verify_no_rebinding", side_effect=RuntimeError("boom")), \
             patch.object(PinnedIPHTTPAdapter.__mro__[1], "send", return_value="ok") as sup:
            out = adapter.send(req)
        self.assertEqual(out, "ok")
        sup.assert_called_once()


class Stage56UrlSafetyApiTest(unittest.TestCase):
    """The pinned_ip_for helper isn't used by the adapter today, but
    Stage 51 callers and future iterations of the adapter (or a
    user-space SOCKS5 hook) read it. We still pin its contract."""

    def setUp(self):
        from services import url_safety
        url_safety.clear_dns_cache()

    def test_pinned_ip_for_returns_none_on_cold_cache(self):
        from services import url_safety
        self.assertIsNone(url_safety.pinned_ip_for("unknown.example"))

    def test_pinned_ip_for_returns_cached_ip(self):
        from services import url_safety
        # 8.8.8.8 / 8.8.4.4 are public. 203.0.113.x looks plausible but
        # is RFC5737 test-net, which validate_url correctly rejects.
        with patch.object(url_safety, "_resolve_hostname_ips",
                          return_value={"8.8.8.8", "8.8.4.4"}):
            url_safety.validate_url("https://example.com/")
        ip = url_safety.pinned_ip_for("example.com")
        self.assertIn(ip, {"8.8.8.8", "8.8.4.4"})

    def test_pinned_ip_for_prefers_ipv4(self):
        from services import url_safety
        with patch.object(url_safety, "_resolve_hostname_ips",
                          return_value={"2606:2800:220:1::1", "93.184.216.34"}):
            url_safety.validate_url("https://example.com/")
        self.assertEqual(url_safety.pinned_ip_for("example.com"), "93.184.216.34")

    def test_pinned_ip_for_ip_literal_returns_itself(self):
        from services import url_safety
        self.assertEqual(url_safety.pinned_ip_for("8.8.8.8"), "8.8.8.8")
        self.assertIsNone(url_safety.pinned_ip_for(""))


class Stage56AuditWorkerMountTest(unittest.TestCase):
    """AuditWorker must mount the adapter on its session so all audit
    outbound traffic (including LLM/PSI/GSC calls that happen during
    a crawl) goes through verify_no_rebinding."""

    def test_audit_worker_mounts_adapter(self):
        from pathlib import Path
        src = Path(__file__).resolve().parent.parent.joinpath("core/audit_worker.py").read_text(encoding="utf-8")
        self.assertIn("from services.pinned_ip_adapter import PinnedIPHTTPAdapter", src)
        self.assertIn('self.session.mount("https://"', src)
        self.assertIn('self.session.mount("http://"', src)


if __name__ == "__main__":
    unittest.main()
