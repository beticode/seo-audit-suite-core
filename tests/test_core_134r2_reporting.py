"""Core 1.3.4 revizyon 2: CSP tek bulgu, piksel tabanlı uzunluk, kelime kapsama oranı, makale tarihi."""
from __future__ import annotations

import datetime
import unittest

import requests

from analyzers.technical_seo_analyzer import (
    approximate_pixel_width, is_title_too_short, title_content_coverage, title_h1_overlap,
)
from core.audit_config import AuditConfig
from core.audit_worker import AuditWorker

BASE = "https://example.com/"
SECURE = {
    "Strict-Transport-Security": "max-age=31536000", "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN", "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=()",
}
CSP_CODES = {"security_headers_missing", "security_csp_weak", "missing_csp"}


def _run(pages: dict[str, str], headers: dict[str, str]) -> dict:
    worker = AuditWorker(AuditConfig(start_url=BASE, max_pages=10, crawl_mode="links", crawl_delay=0, security_privacy_mode="full"))
    worker._site_access = lambda: ("Erişilebilir", BASE, 200, "https")
    worker._fetch_sitemaps = lambda final_url, robots_url: ("Yok", [], 0)
    worker._is_safe_target = lambda url: (True, "")

    def fake_request(method, url, **kwargs):
        key = url.replace(BASE, "/").rstrip("/") or "/"
        response = requests.Response()
        response.url = url
        response.status_code = 200 if key in pages else 404
        response._content = pages.get(key, "").encode("utf-8")
        response.headers.update({"Content-Type": "text/html; charset=utf-8", **headers})
        response.encoding = "utf-8"
        response.elapsed = datetime.timedelta(milliseconds=50)
        return response

    worker._safe_request = fake_request
    general, crawled, links, images = worker._crawl()
    worker._sitewide_checks(general, crawled, links, images)
    return {g.code: g for g in worker._build_issue_groups(general, crawled, links, images, [], []) if g.count}


HOME = "<html><head><title>Ana</title></head><body><main><article><h2>Kart</h2></article><a href='/yazi'>Yazı</a><a href='/tarihli'>T</a></main></body></html>"
ARTICLE = "<html><head><title>Yazı</title>{}</head><body><main><article><h1>Yazı</h1><p>Metin</p></article></main></body></html>"
LD = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting","headline":"Yazı"%s}</script>'


class CspSingleFindingTest(unittest.TestCase):
    def test_missing_csp_is_reported_once(self):
        groups = _run({"/": HOME}, SECURE)
        self.assertEqual(CSP_CODES & set(groups), {"missing_csp"})

    def test_weak_csp_only_when_csp_exists(self):
        groups = _run({"/": HOME}, {**SECURE, "Content-Security-Policy": "script-src 'self' 'unsafe-inline'; frame-ancestors 'self'"})
        self.assertEqual(CSP_CODES & set(groups), {"security_csp_weak"})

    def test_other_missing_header_still_reported(self):
        headers = {k: v for k, v in SECURE.items() if k != "Referrer-Policy"}
        groups = _run({"/": HOME}, headers)
        self.assertEqual(groups["security_headers_missing"].rows[0]["Missing"], "Referrer-Policy")


class ArticleDateTest(unittest.TestCase):
    def test_home_cards_ignored_real_article_flagged(self):
        dated = ARTICLE.format(LD % ',"datePublished":"2026-12-01"')
        groups = _run({"/": HOME, "/yazi": ARTICLE.format(LD % ""), "/tarihli": dated}, SECURE)
        self.assertEqual([r["URL"] for r in groups["publish_date_missing"].rows], [BASE + "yazi"])


class PixelWidthTest(unittest.TestCase):
    # Beklenen değerler tarayıcıda (Arial) canvas.measureText ile ölçüldü.
    TITLES = {
        "Ramazan Kaya - Kültür & Sanat, Ekonomi, Analiz ve İncelemeler": 574,
        "Ürün İncelemeleri: Kullanıcı Yorumları ve Deneyimler | Ramazan Kaya": 621,
        "Bosch Air 6000: Hava Temizleyici Almaya Değer mi? | Ramazan Kaya": 619,
        "İnceleme ve Yorum: Kitap, Mekân ve Ürün Yazıları | Ramazan Kaya": 599,
        "Dünya Ekonomisinin Dönüşümü (1975–2024) | Ramazan Kaya": 557,
        "Vernik | Ramazan Kaya": 209,
        "GSYİH | Ramazan Kaya": 215,
    }
    METAS = {
        "Okuduğum kitaplar, gittiğim mekânlar ve kullandığım ürünler üzerine kişisel incelemeler ve yorumlar: beğendiklerim, beğenmediklerim ve kime uygun oldukları.": 980,
        "Resim eğitimi almadan yaptığım on yağlı boya tablodaki hataları inceledim; gölge, derinlik, renk ve kompozisyonda neleri değiştirirdim, örneklerle anlattım.": 953,
        "1975–2024 döneminde 69 ülkenin nüfus, nominal GSYİH ve satın alma gücü verileri karşılaştırılıyor; enflasyon ve kur etkisi ayıklanınca tablo değişiyor.": 932,
    }

    def test_matches_browser_measurement(self):
        for size, samples in ((20, self.TITLES), (14, self.METAS)):
            for text, expected in samples.items():
                with self.subTest(text=text):
                    self.assertAlmostEqual(approximate_pixel_width(text, size), expected, delta=5)


class TitleSignalsTest(unittest.TestCase):
    def test_short_topic_with_brand_is_fine(self):
        self.assertFalse(is_title_too_short("Vernik | Ramazan Kaya", "Vernik"))
        self.assertFalse(is_title_too_short("IMF | Ramazan Kaya", "IMF"))
        self.assertTrue(is_title_too_short("Vernik", "Vernik"))
        self.assertTrue(is_title_too_short("Ana Sayfa | Site", "Ana Sayfa"))
        self.assertTrue(is_title_too_short("Hizmet | Site", "Tuval Çeşitleri"))

    def test_h1_overlap(self):
        self.assertEqual(title_h1_overlap("Ekonomi: Piyasa, Borsa ve Yatırım Yazıları | Ramazan Kaya", "Ekonomi"), 1.0)
        self.assertEqual(title_h1_overlap("Hakkımda: Özgeçmiş ve Yeteneklerim | Ramazan Kaya", "Ramazan Kaya'nın Özgeçmişi"), 1.0)
        self.assertLess(title_h1_overlap("Hava Temizleyici İncelemesi | Site", "Yağlı Boya Fırçaları"), 0.5)

    def test_brand_only_match_does_not_count(self):
        self.assertEqual(title_h1_overlap("Tuval | Ramazan Kaya", "Ramazan Kaya"), 0.0)

    def test_content_coverage_does_not_shrink_with_length(self):
        text = "Yağlı boya tablolarda sık görülen hatalar. " + " ".join(f"kelime{i}" for i in range(900))
        self.assertGreaterEqual(title_content_coverage("Yağlı Boya Tablolarımdaki Hata Örnekleri | Site", text), 0.5)
        self.assertLess(title_content_coverage("Enflasyon ve Faiz | Site", text), 0.5)


if __name__ == "__main__":
    unittest.main()
