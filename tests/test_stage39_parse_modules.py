from __future__ import annotations

import unittest
from bs4 import BeautifulSoup


class Stage39ParseModuleTests(unittest.TestCase):
    def test_link_image_analyzer_populates_rows_and_counters(self):
        from core.audit_models import PageResult
        from analyzers.link_image_analyzer import analyze_links_and_images

        soup = BeautifulSoup('''
        <html><body><main>
          <a href="/internal">Devamını oku</a>
          <a href="https://external.example/a" rel="nofollow noopener">Kaynak</a>
          <img src="/images/img123.jpg" width="600">
        </main></body></html>
        ''', "html.parser")
        page = PageResult(url="https://example.com", final_url="https://example.com", status_code=200, content_type="text/html", depth=0)
        discovered, links, images, third_party = analyze_links_and_images(
            page,
            soup,
            final_url="https://example.com",
            base_netloc="example.com",
            include_subdomains=False,
            in_segment_fn=lambda value: True,
            depth=0,
        )
        self.assertIn("https://example.com/internal", discovered)
        self.assertEqual(len(links), 2)
        self.assertEqual(len(images), 1)
        self.assertEqual(page.internal_links, 1)
        self.assertEqual(page.external_links, 1)
        self.assertEqual(page.images_missing_alt, 1)
        self.assertIn("external.example", third_party)

    def test_structured_data_analyzer_detects_invalid_faq(self):
        from core.audit_models import PageResult
        from analyzers.structured_data_analyzer import apply_structured_data_signals

        soup = BeautifulSoup('''
        <html><head><script type="application/ld+json">
        {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":"Soru"}]}
        </script></head><body></body></html>
        ''', "html.parser")
        page = PageResult(url="https://example.com", final_url="https://example.com", status_code=200, content_type="text/html", depth=0)
        types = apply_structured_data_signals(page, soup)
        self.assertIn("FAQPage", types)
        self.assertTrue(page.faq_schema_invalid)
        self.assertEqual(page.schema_jsonld_count, 1)

    def test_security_privacy_score_recomputes_form_privacy_risk(self):
        from core.audit_models import PageResult
        from analyzers.security_privacy_analyzer import apply_resource_signals, apply_security_privacy_score

        soup = BeautifulSoup('''
        <html><body>
          <form><input name="email"></form>
          <script src="https://www.googletagmanager.com/gtm.js"></script>
        </body></html>
        ''', "html.parser")
        page = PageResult(url="https://example.com", final_url="https://example.com", status_code=200, content_type="text/html", depth=0)
        page.is_https = True
        page.form_inputs = 1
        third_party: set[str] = set()
        apply_resource_signals(page, soup, final_url="https://example.com", base_netloc="example.com", include_subdomains=False, third_party_domains=third_party)
        apply_security_privacy_score(page, "full")
        self.assertGreaterEqual(page.tracker_script_count, 1)
        self.assertTrue(page.analytics_without_consent_risk)
        self.assertTrue(page.privacy_contact_risk)
        self.assertLess(page.security_header_score, 100)
        self.assertIn("googletagmanager.com", " ".join(third_party))


if __name__ == "__main__":
    unittest.main()
