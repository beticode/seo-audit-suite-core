from __future__ import annotations

import unittest


class Stage35ModularizationTests(unittest.TestCase):
    def test_url_safety_rejects_private_targets(self):
        from services.url_safety import normalize_url, validate_url

        self.assertEqual(normalize_url("example.com"), "https://example.com")
        ok, message = validate_url("http://127.0.0.1:5000")
        self.assertFalse(ok)
        self.assertIn("Yerel/özel", message)

    def test_help_payload_is_versioned(self):
        from frontend.help_controls import build_help_payload

        payload = build_help_payload("test-version")
        self.assertEqual(payload["version"], "test-version")
        self.assertGreaterEqual(payload.get("group_count", 0), 10)
        self.assertGreaterEqual(payload.get("example_count", 0), 40)

    def test_audit_models_are_importable(self):
        from core.audit_models import GeneralSummary, PageResult, AuditSnapshot

        general = GeneralSummary()
        page = PageResult(url="https://example.com", final_url="https://example.com", status_code=200, content_type="text/html", depth=0)
        snapshot = AuditSnapshot(domain="example.com", started_at="2026-01-01T00:00:00", finished_at="2026-01-01T00:00:01", settings={}, general={}, pages=[])
        self.assertEqual(general.crawl_url_count, 0)
        self.assertEqual(page.depth, 0)
        self.assertEqual(snapshot.pages, [])


if __name__ == "__main__":
    unittest.main()
