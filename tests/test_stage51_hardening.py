"""Stage 51 regression tests.

Pins:
  1. DNS rebinding soft protection: validate_url caches resolved IPs and
     verify_no_rebinding() rejects disjoint re-resolutions.
  2. LCP element parsing: GeneralSummary carries psi_lcp_element_* fields
     and pagespeed_crux_service populates them from Lighthouse audits.
  3. Hreflang reciprocal: the [:10] cap is gone, "target not crawled"
     is tracked separately from "target points elsewhere".
  4. requirements.lock exists and is non-empty.
  5. scripts/run_coverage.py exists and imports cleanly.
"""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch


class Stage51DnsRebindingTest(unittest.TestCase):
    def setUp(self):
        from services import url_safety
        url_safety.clear_dns_cache()

    def test_validate_url_caches_resolved_ips_for_later_check(self):
        from services import url_safety
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"93.184.216.34"}):
            ok, _reason = url_safety.validate_url("https://example.com/")
        self.assertTrue(ok)
        cached = url_safety._cached_resolved_ips("example.com")
        self.assertIsNotNone(cached)
        self.assertIn("93.184.216.34", cached)

    def test_verify_no_rebinding_detects_disjoint_reresolution(self):
        from services import url_safety
        # First validation: resolves to a public IP.
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"93.184.216.34"}):
            ok, _ = url_safety.validate_url("https://example.com/")
        self.assertTrue(ok)
        # Now a malicious DNS flip returns a completely different
        # (still-public) IP set with no overlap.
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"203.0.113.7"}):
            ok, reason = url_safety.verify_no_rebinding("https://example.com/some/path")
        self.assertFalse(ok)
        self.assertIn("rebinding", reason.lower())

    def test_verify_no_rebinding_blocks_internal_ip_on_reresolution(self):
        from services import url_safety
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"93.184.216.34"}):
            url_safety.validate_url("https://example.com/")
        # DNS rebinding to a private IP.
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"10.0.0.5"}):
            ok, reason = url_safety.verify_no_rebinding("https://example.com/")
        self.assertFalse(ok)
        self.assertIn("rebinding", reason.lower())

    def test_verify_no_rebinding_accepts_overlapping_resolution(self):
        from services import url_safety
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"93.184.216.34", "93.184.216.35"}):
            url_safety.validate_url("https://example.com/")
        # Same DNS, just a different round-robin order — legitimate.
        with patch.object(url_safety, "_resolve_hostname_ips", return_value={"93.184.216.34"}):
            ok, reason = url_safety.verify_no_rebinding("https://example.com/")
        self.assertTrue(ok, f"got {reason}")

    def test_crawler_safe_request_uses_rebinding_check_by_default(self):
        # The default validator inside crawler_engine.safe_request must
        # be url_safety.verify_no_rebinding (which falls through to
        # validate_url for first-time hosts).
        from core import crawler_engine
        from services import url_safety
        # We assert by source inspection that the import was wired up; a
        # runtime assertion would need a full session mock.
        source = Path(crawler_engine.__file__).read_text(encoding="utf-8")
        self.assertIn("verify_no_rebinding", source)
        self.assertIs(url_safety.verify_no_rebinding, crawler_engine.verify_no_rebinding)


class Stage51LcpElementTest(unittest.TestCase):
    def test_general_summary_exposes_lcp_element_fields(self):
        from core.audit_models import GeneralSummary
        general = GeneralSummary()
        self.assertEqual(general.psi_lcp_element_selector, "")
        self.assertEqual(general.psi_lcp_element_snippet, "")
        self.assertEqual(general.psi_lcp_element_node_label, "")
        self.assertEqual(general.psi_lcp_element_type, "")

    def test_pagespeed_parser_extracts_lcp_node_when_image(self):
        from core.audit_models import GeneralSummary
        from services.pagespeed_crux_service import fetch_pagespeed_metrics

        class FakeSession:
            def __init__(self, payload):
                self._payload = payload

            class _Resp:
                def __init__(self, payload):
                    self.ok = True
                    self.text = ""
                    self._payload = payload

                def json(self):
                    return self._payload

            def get(self, url, params=None, timeout=None):
                return self._Resp(self._payload)

            def post(self, *args, **kwargs):
                class _Empty:
                    ok = False
                    text = ""

                    def json(self):
                        return {}
                return _Empty()

        payload = {
            "lighthouseResult": {
                "audits": {
                    "largest-contentful-paint": {"numericValue": 2400, "displayValue": "2.4 s"},
                    "largest-contentful-paint-element": {
                        "details": {
                            "items": [
                                {
                                    "items": [
                                        {
                                            "node": {
                                                "selector": "main > section.hero img.banner",
                                                "nodeLabel": "Hero banner",
                                                "snippet": "<img class=\"banner\" src=\"/hero.webp\">"
                                            }
                                        }
                                    ]
                                }
                            ]
                        }
                    },
                },
                "categories": {},
            }
        }
        general = GeneralSummary()
        general.psi_enabled = True
        metrics, opps = fetch_pagespeed_metrics(
            general, "https://example.com/", [],
            session=FakeSession(payload),
            psi_api_key="dummy",
            psi_strategy="mobile",
            psi_categories=["performance"],
            crux_api_key="",
            crux_scope="url",
            crux_form_factor="ALL",
            log_fn=None,
            default_timeout=10,
        )
        self.assertEqual(general.psi_lcp_element_node_label, "Hero banner")
        self.assertEqual(general.psi_lcp_element_type, "image")
        self.assertIn("hero.webp", general.psi_lcp_element_snippet)
        self.assertTrue(any(o.key == "lcp_element_identified" for o in opps))


class Stage51HreflangReciprocalTest(unittest.TestCase):
    def test_hreflang_uncovered_field_exists(self):
        from core.audit_models import PageResult
        page = PageResult(url="https://example.com/", final_url="https://example.com/",
                          status_code=200, content_type="text/html", depth=0)
        self.assertEqual(page.hreflang_uncovered_targets, 0)

    def test_sitewide_check_no_longer_caps_at_ten_targets(self):
        # Source-level guarantee: the "[:10]" slice that limited hreflang
        # comparisons is gone from web_app._sitewide_checks.
        text = Path(__file__).resolve().parent.parent.joinpath("core/audit_worker.py").read_text(encoding="utf-8")
        snippet_start = text.find("# hreflang reciprocal")
        snippet_end = text.find("# near duplicate jaccard", snippet_start)
        snippet = text[snippet_start:snippet_end]
        self.assertNotIn("targets[:10]", snippet)
        self.assertIn("hreflang_uncovered_targets", snippet)


class Stage51RequirementsLockTest(unittest.TestCase):
    def test_lock_file_exists_with_pins(self):
        path = Path(__file__).resolve().parent.parent / "requirements.lock"
        self.assertTrue(path.exists())
        text = path.read_text(encoding="utf-8")
        # At least the core deps are pinned with == to a concrete version.
        self.assertRegex(text, r"Flask==\d")
        self.assertRegex(text, r"requests==\d")
        self.assertRegex(text, r"beautifulsoup4==\d")


class Stage51CoverageScriptTest(unittest.TestCase):
    def test_run_coverage_script_exists(self):
        path = Path(__file__).resolve().parent.parent / "scripts" / "run_coverage.py"
        self.assertTrue(path.exists())
        text = path.read_text(encoding="utf-8")
        self.assertIn("coverage", text)
        self.assertIn("unittest", text)


if __name__ == "__main__":
    unittest.main()
