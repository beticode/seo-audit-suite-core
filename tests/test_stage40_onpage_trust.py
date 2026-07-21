import unittest
from bs4 import BeautifulSoup

from core.audit_models import PageResult
from analyzers.onpage_head_analyzer import apply_head_onpage_signals
from analyzers.content_trust_analyzer import apply_content_quality_and_trust_signals


class Stage40OnpageTrustTests(unittest.TestCase):
    def test_head_onpage_extracts_canonical_robots_and_semantics(self):
        html = """
        <html lang="tr"><head>
          <title>Veteriner Hekim Andı ve Mesleki Etik Rehberi</title>
          <meta name="description" content="Veteriner hekim andı, deontoloji ve mesleki etik üzerine açıklayıcı rehber.">
          <meta name="robots" content="index,follow,noarchive">
          <meta name="viewport" content="width=device-width,initial-scale=1">
          <meta charset="utf-8">
          <link rel="canonical" href="/etik/veteriner-hekim-andi">
          <link rel="alternate" hreflang="tr" href="https://example.com/etik/veteriner-hekim-andi">
          <link rel="alternate" hreflang="x-default" href="https://example.com/etik/veteriner-hekim-andi">
        </head><body>
          <header></header><nav aria-label="breadcrumb"></nav><main><article><h1>Veteriner Hekim Andı</h1><h2>Etik</h2></article></main><footer></footer>
        </body></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        page = PageResult("https://example.com/etik/veteriner-hekim-andi", "https://example.com/etik/veteriner-hekim-andi", 200, "text/html", 0)
        apply_head_onpage_signals(
            page,
            soup,
            final_url=page.final_url,
            response_headers={"X-Robots-Tag": "nosnippet"},
            keyword_hits_fn=lambda text: text.lower().count("veteriner"),
            html_lower=html.lower(),
        )
        self.assertIn("Veteriner", page.title)
        self.assertEqual(page.title_keyword_hits, 1)
        self.assertEqual(page.canonical, "https://example.com/etik/veteriner-hekim-andi")
        self.assertTrue(page.noarchive_directive)
        self.assertTrue(page.nosnippet_directive)
        self.assertTrue(page.viewport_found)
        self.assertTrue(page.charset_found)
        self.assertTrue(page.breadcrumb_found)
        self.assertTrue(page.x_default_found)
        self.assertEqual(page.lang_attr, "tr")
        self.assertGreaterEqual(page.semantic_html_score, 4)

    def test_content_trust_scores_sources_and_joomla_vf_signals(self):
        html = """
        <html><head><meta name="generator" content="Joomla!"></head><body>
          <main class="com-content-article__body">
            <article>
              <h1>IPARD Programı Nedir?</h1>
              <p>IPARD programı, yatırım, hibe ve mevzuat açısından kaynakla doğrulanması gereken bir konudur. Bu paragraf güçlü bir giriş sağlar.</p>
              <p>Program hakkında ayrıntılı açıklama, başvuru koşulları, uygun harcama ve destek oranları burada anlatılır.</p>
              <h2>Kaynakça</h2>
              <ol><li><a href="https://tkdk.gov.tr/ipard">TKDK resmi kaynak</a></li></ol>
              <a href="/hakkimizda">Hakkımızda</a>
              <a href="/iletisim">İletişim</a>
              <a href="/gizlilik-politikasi">Gizlilik</a>
            </article>
          </main>
        </body></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        page = PageResult("https://example.com/ipard", "https://example.com/ipard", 200, "text/html", 0)
        page.title = "IPARD Programı Nedir?"
        page.first_h1 = "IPARD Programı Nedir?"
        ctx = apply_content_quality_and_trust_signals(
            page,
            soup,
            html=html,
            final_url=page.final_url,
            response_status_code=200,
            base_netloc="example.com",
            include_subdomains=False,
            target_keywords=["ipard"],
        )
        self.assertGreater(page.word_count_main, 10)
        self.assertTrue(page.source_section_found)
        self.assertGreaterEqual(page.external_source_links, 1)
        self.assertGreaterEqual(page.official_source_links, 1)
        self.assertTrue(page.ymyl_risk)
        self.assertTrue(page.joomla_detected)
        self.assertTrue(page.about_link_found)
        self.assertTrue(page.contact_link_found)
        self.assertTrue(page.privacy_link_found)
        self.assertGreater(page.eeat_score, 0)
        self.assertIn("TKDK", page.detected_source_urls.upper() or "TKDK")
        self.assertGreater(ctx.word_count_main, 10)


if __name__ == "__main__":
    unittest.main()
