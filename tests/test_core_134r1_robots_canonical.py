"""Core 1.3.4 revizyon 1: robots.txt (RFC 9309) ve kendine canonical veren noindex sayfa."""
from __future__ import annotations

import datetime
import unittest

import requests

from core.audit_config import AuditConfig
from core.audit_worker import AuditWorker
from core.crawler_engine import RobotsRules

UA = "SEO Audit Core/1.3.4-core-policy-v3.1 (+manual web audit)"
BASE = "https://example.com/"

# kayaramazan.com'un (Joomla) robots.txt'sinin kısaltılmış hâli
JOOMLA_ROBOTS = """User-agent: *

Allow: /*.css$
Allow: /*.css?
Allow: /*.js$
Allow: /*.js?

Disallow: /administrator/
Disallow: /component/
Disallow: /*?format=feed
Disallow: /*.feed
Disallow: /arama
Disallow: /component

Sitemap: https://example.com/sitemap.xml
"""


def _response(url: str, status: int, content_type: str, body: str) -> requests.Response:
    r = requests.Response()
    r.status_code = status
    r.url = url
    r.headers["Content-Type"] = content_type
    r._content = body.encode("utf-8")
    r.encoding = "utf-8"
    r.elapsed = datetime.timedelta(milliseconds=5)
    return r


class RobotsRulesTest(unittest.TestCase):
    def setUp(self):
        self.rules = RobotsRules(JOOMLA_ROBOTS)

    def test_joomla_disallow_paths(self):
        for path in ["arama", "arama?q=boya", "component/tags/tag/yagli-boya", "administrator/", "ekonomi?format=feed", "x.feed"]:
            self.assertFalse(self.rules.can_fetch(UA, BASE + path), path)

    def test_normal_pages_allowed(self):
        for path in ["", "ekonomi", "anahtar-kelimeler/tuval", "media/site.css", "robots.txt"]:
            self.assertTrue(self.rules.can_fetch(UA, BASE + path), path)

    def test_wildcard_and_end_anchor(self):
        rules = RobotsRules("User-agent: *\nDisallow: /tmp/\nAllow: /tmp/*.css$\n")
        self.assertTrue(rules.can_fetch(UA, BASE + "tmp/a.css"))
        self.assertFalse(rules.can_fetch(UA, BASE + "tmp/a.css?v=1"))
        self.assertFalse(rules.can_fetch(UA, BASE + "tmp/a.js"))

    def test_longest_match_wins_and_allow_wins_tie(self):
        rules = RobotsRules("User-agent: *\nAllow: /\nDisallow: /gizli\nAllow: /gizli/acik\n")
        self.assertTrue(rules.can_fetch(UA, BASE + "sayfa"))
        self.assertFalse(rules.can_fetch(UA, BASE + "gizli/x"))
        self.assertTrue(rules.can_fetch(UA, BASE + "gizli/acik/y"))
        tie = RobotsRules("User-agent: *\nDisallow: /a\nAllow: /a\n")
        self.assertTrue(tie.can_fetch(UA, BASE + "a"))

    def test_specific_agent_group_overrides_wildcard(self):
        rules = RobotsRules("User-agent: *\nDisallow: /\n\nUser-agent: seo audit core\nDisallow: /ozel\n")
        self.assertTrue(rules.can_fetch(UA, BASE + "sayfa"))
        self.assertFalse(rules.can_fetch(UA, BASE + "ozel"))
        self.assertFalse(rules.can_fetch("Baska-Bot/1.0", BASE + "sayfa"))

    def test_empty_disallow_bom_and_comments(self):
        rules = RobotsRules("﻿User-agent: * # herkes\nDisallow:\n")
        self.assertTrue(rules.can_fetch(UA, BASE + "her-sey"))
        bom = RobotsRules("﻿User-agent: *\nDisallow: /arama\n")
        self.assertFalse(bom.can_fetch(UA, BASE + "arama"))

    def test_percent_encoding(self):
        rules = RobotsRules("User-agent: *\nDisallow: /%C3%B6zel\n")
        self.assertFalse(rules.can_fetch(UA, BASE + "özel/sayfa"))


class CrawlRespectsRobotsAndCanonicalTest(unittest.TestCase):
    def _worker(self, pages: dict[str, str]):
        worker = AuditWorker(AuditConfig(start_url=BASE, max_pages=10, crawl_mode="links", crawl_delay=0))
        worker._site_access = lambda: ("Erişilebilir", BASE, 200, "https")
        worker._fetch_sitemaps = lambda final_url, robots_url: ("Yok", [], 0)
        worker._is_safe_target = lambda url: (True, "")

        def fake_request(method, url, **kwargs):
            if url.endswith("/robots.txt"):
                return _response(url, 200, "text/plain", JOOMLA_ROBOTS)
            key = url.replace(BASE, "/").rstrip("/") or "/"
            if key in pages:
                return _response(url, 200, "text/html; charset=utf-8", pages[key])
            return _response(url, 404, "text/html", "<html><head><title>404</title></head><body>yok</body></html>")

        worker._safe_request = fake_request
        return worker

    def test_disallowed_search_page_is_not_crawled(self):
        home = "<html><head><title>Ana</title></head><body><a href='/arama'>Ara</a><a href='/ekonomi'>E</a></body></html>"
        # /arama her sayfanın menüsünde: sayaç bağlantı sayısını değil benzersiz URL'yi saymalı
        page = "<html><head><title>E</title></head><body><h1>E</h1><a href='/arama'>Ara</a><a href='/tuval'>T</a></body></html>"
        worker = self._worker({"/": home, "/ekonomi": page, "/tuval": page, "/arama": page})
        _general, pages, _links, _images = worker._crawl()
        urls = [p.final_url for p in pages]
        self.assertNotIn(BASE + "arama", urls)
        self.assertIn(BASE + "ekonomi", urls)
        self.assertIn(BASE + "tuval", urls)
        self.assertEqual(worker._stats_payload()["skipped_robots"], 1)
        self.assertEqual(sum("Robots engeli" in line for line in worker.web_logs), 1)

    def test_self_canonical_noindex_is_not_flagged(self):
        home = (
            "<html><head><title>Ana</title><link rel='canonical' href='https://example.com/'></head>"
            "<body><a href='/ara-sonuc'>Ara</a><a href='/eski'>Eski</a></body></html>"
        )
        noindex_self = (
            "<html><head><title>Sonuç</title><meta name='robots' content='noindex, follow'>"
            "<link rel='canonical' href='https://example.com/ara-sonuc'></head><body><h1>Sonuç</h1></body></html>"
        )
        to_noindex = (
            "<html><head><title>Eski</title><link rel='canonical' href='https://example.com/ara-sonuc'></head>"
            "<body><h1>Eski</h1></body></html>"
        )
        worker = self._worker({"/": home, "/ara-sonuc": noindex_self, "/eski": to_noindex})
        general, pages, links, images = worker._crawl()
        worker._sitewide_checks(general, pages, links, images)
        flagged = {p.final_url for p in pages if p.canonical_target_noindex}
        self.assertNotIn(BASE + "ara-sonuc", flagged)  # kendine canonical: çelişki yok
        self.assertIn(BASE + "eski", flagged)  # başka URL'nin noindex hedefine canonical: gerçek sorun


if __name__ == "__main__":
    unittest.main()
