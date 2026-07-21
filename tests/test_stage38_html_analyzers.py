from __future__ import annotations

import unittest
from bs4 import BeautifulSoup


class Stage38AnalyzerModuleTests(unittest.TestCase):
    def test_technical_helpers_are_importable_and_stable(self):
        from analyzers.technical_seo_analyzer import approximate_pixel_width, trim_to_pixel, is_valid_hreflang, path_depth_for_url

        self.assertGreater(approximate_pixel_width("Veteriner Fakülte"), 0)
        self.assertTrue(trim_to_pixel("a" * 200, 120).endswith("…"))
        self.assertTrue(is_valid_hreflang("tr-TR"))
        self.assertEqual(path_depth_for_url("https://example.com/a/b/c"), 3)

    def test_content_quality_helpers_detect_sources_and_generic_anchor(self):
        from analyzers.content_quality_analyzer import classify_source_url, cleaned_text_from_node, find_main_content_node, has_source_section, is_generic_anchor_text, tokenize_words

        soup = BeautifulSoup("""
        <html><body><main><article><h2>Kaynakça</h2><p>Metin içeriği</p><script>bad()</script></article></main></body></html>
        """, "html.parser")
        main = find_main_content_node(soup)
        self.assertIn("Metin", cleaned_text_from_node(main, strip_boilerplate=True))
        self.assertTrue(has_source_section(main))
        self.assertTrue(is_generic_anchor_text("Devamını oku"))
        self.assertEqual(classify_source_url("https://www.tkdk.gov.tr/foo"), "official")
        self.assertGreaterEqual(len(tokenize_words("Veteriner hekimliği tarihi")), 3)

    def test_accessibility_module_scores_missing_signals(self):
        from analyzers.accessibility_static_analyzer import analyze_accessibility_signals_from_soup

        soup = BeautifulSoup('<html><body><a href="#"></a><button></button><table><tr><td>x</td></tr></table></body></html>', "html.parser")
        signals = analyze_accessibility_signals_from_soup(soup)
        self.assertTrue(signals["missing_lang"])
        self.assertTrue(signals["missing_main"])
        self.assertGreater(signals["empty_links"], 0)
        self.assertGreater(signals["buttons_missing_name"], 0)
        self.assertLess(signals["score"], 100)


if __name__ == "__main__":
    unittest.main()
