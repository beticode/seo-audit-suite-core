"""Stage 58 regression tests: pre-launch QA fixes.

Locks the fixes applied after the Stage 57 readiness review so they don't
regress:

  * L1  Claude "deep" default points at a current Opus ID (not 4.7).
  * L2  hreflang validator accepts UN M.49 regions (es-419) and
        script+region (zh-Hant-TW) while still rejecting garbage.
  * L3  no deprecated datetime.utcnow() left in runtime modules.
  * L5a default_model_for_provider unknown-mode fallback matches
        normalise_llm_options ("quick").
  * M1  llm_client / integration_services / analytics_log_service /
        authority_providers route outbound HTTP through the
        verified-egress (DNS-rebinding) session.
  * M2  llm_client._post_json retries transient failures with backoff
        but leaves non-retryable responses (e.g. 400) untouched.
"""
from __future__ import annotations

import time
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_MODULES_WITH_DATES = [
    "technical_seo_analyzer.py",
    "analytics_log_service.py",
    "crash_diagnostics.py",
    "local_settings_backup.py",
    "web_app.py",
]


class Stage58HreflangTest(unittest.TestCase):
    def test_accepts_un_region_and_script_region(self):
        from analyzers.technical_seo_analyzer import is_valid_hreflang
        for code in ["tr", "tr-TR", "en-us", "es-419", "zh-Hant-TW", "x-default"]:
            self.assertTrue(is_valid_hreflang(code), code)

    def test_still_rejects_garbage(self):
        from analyzers.technical_seo_analyzer import is_valid_hreflang
        for code in ["english", "e", "123", "tr-T", "zh-Hant-XYZ", ""]:
            self.assertFalse(is_valid_hreflang(code), code)


class Stage58ModelDefaultTest(unittest.TestCase):
    def test_claude_deep_default_is_current_opus(self):
        from services.llm_client import default_model_for_provider
        model = default_model_for_provider("claude", "deep_audit")
        self.assertTrue(model.startswith("claude-opus-4"))
        self.assertNotEqual(model, "claude-opus-4-7")

    def test_unknown_mode_fallback_matches_normalise(self):
        from services.llm_client import default_model_for_provider
        # Unknown alias -> "quick" tier -> fast model (haiku), same as normalise.
        self.assertEqual(
            default_model_for_provider("claude", "no-such-mode"),
            default_model_for_provider("claude", "quick"),
        )


class Stage58DeprecationTest(unittest.TestCase):
    def test_no_utcnow_in_runtime_modules(self):
        for name in RUNTIME_MODULES_WITH_DATES:
            matches = [p for p in ROOT.rglob(name) if "__pycache__" not in p.parts]
            self.assertTrue(matches, f"{name} not found anywhere")
            for p in matches:
                self.assertNotIn("utcnow()", p.read_text(encoding="utf-8"), f"{p} still uses datetime.utcnow()")


class Stage58VerifiedEgressWiringTest(unittest.TestCase):
    def test_service_modules_use_verified_egress_session(self):
        from services.pinned_ip_adapter import PinnedIPHTTPAdapter
        from services import analytics_log_service
        from services import authority_providers
        from services import integration_services
        from services import llm_client
        for module in (llm_client, integration_services, analytics_log_service, authority_providers):
            adapter = module._HTTP.get_adapter("https://api.example.com/")
            self.assertIsInstance(adapter, PinnedIPHTTPAdapter, module.__name__)


class Stage58RetryTest(unittest.TestCase):
    class _Resp:
        def __init__(self, code):
            self.status_code = code
            self.text = ""
            self.ok = code < 400

    class _Seq:
        def __init__(self, seq):
            self.seq = seq
            self.calls = 0

        def post(self, *a, **k):
            item = self.seq[min(self.calls, len(self.seq) - 1)]
            self.calls += 1
            if isinstance(item, Exception):
                raise item
            return Stage58RetryTest._Resp(item)

    def _run(self, seq):
        from services import llm_client
        fake = self._Seq(seq)
        with patch.object(llm_client, "_HTTP", fake), patch.object(time, "sleep", lambda *_: None):
            resp = llm_client._post_json("https://x/", headers={}, json_body={})
        return resp, fake.calls

    def test_retries_transient_status_then_succeeds(self):
        resp, calls = self._run([503, 200])
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(calls, 2)

    def test_retries_timeout_then_succeeds(self):
        resp, calls = self._run([requests.exceptions.Timeout("t"), 200])
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(calls, 2)

    def test_does_not_retry_non_retryable_400(self):
        resp, calls = self._run([400, 200])
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(calls, 1)


if __name__ == "__main__":
    unittest.main()
