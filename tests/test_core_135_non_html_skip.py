"""Core 1.3.5: HTML olmayan başarılı yanıtlar (ör. sitemap.xml) sayfa analizine girmez."""
from __future__ import annotations

import datetime
import unittest

import requests

from core.audit_config import AuditConfig
from core.audit_models import PageResult
from core.audit_worker import AuditWorker, is_non_html_resource

BASE = "https://example.com/"
HOME_HTML = (
    "<!doctype html><html lang='tr'><head><meta charset='utf-8'>"
    "<meta name='viewport' content='width=device-width'><title>Ana sayfa</title>"
    "<meta name='description' content='Açıklama'></head><body><main><h1>Merhaba</h1>"
    "<a href='/sitemap.xml'>Site haritası</a><a href='/yok'>Kırık</a></main></body></html>"
)
SITEMAP_XML = (
    "<?xml version='1.0' encoding='UTF-8'?>"
    "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'><url><loc>https://example.com/</loc></url></urlset>"
)


def _response(url: str, status: int, content_type: str, body: str) -> requests.Response:
    r = requests.Response()
    r.status_code = status
    r.url = url
    r.headers["Content-Type"] = content_type
    r._content = body.encode("utf-8")
    r.encoding = "utf-8"
    r.elapsed = datetime.timedelta(milliseconds=5)
    return r


class NonHtmlHelperTest(unittest.TestCase):
    def test_xml_200_is_skipped(self):
        self.assertTrue(is_non_html_resource(PageResult(url=BASE, final_url=BASE, status_code=200, content_type="application/xml", depth=1)))
        self.assertTrue(is_non_html_resource(PageResult(url=BASE, final_url=BASE, status_code=200, content_type="text/xml", depth=1)))

    def test_html_and_errors_are_kept(self):
        self.assertFalse(is_non_html_resource(PageResult(url=BASE, final_url=BASE, status_code=200, content_type="text/html", depth=0)))
        self.assertFalse(is_non_html_resource(PageResult(url=BASE, final_url=BASE, status_code=200, content_type="application/xhtml+xml", depth=0)))
        self.assertFalse(is_non_html_resource(PageResult(url=BASE, final_url=BASE, status_code=404, content_type="application/xml", depth=1)))
        self.assertFalse(is_non_html_resource(PageResult(url=BASE, final_url=BASE, status_code=None, content_type="error", depth=1)))


class CrawlSkipsSitemapTest(unittest.TestCase):
    def test_sitemap_xml_linked_from_page_is_not_a_page(self):
        worker = AuditWorker(AuditConfig(start_url=BASE, max_pages=10, crawl_mode="links", crawl_delay=0))
        worker._site_access = lambda: ("Erişilebilir", BASE, 200, "https")
        worker._fetch_robots = lambda final_url: ("Yok", BASE + "robots.txt")
        worker._load_robot_parser = lambda url: None
        worker._fetch_sitemaps = lambda final_url, robots_url: ("Bulundu", [BASE + "sitemap.xml"], 1)
        worker._is_safe_target = lambda url: (True, "")

        def fake_request(method, url, **kwargs):
            if url.rstrip("/") == BASE.rstrip("/"):
                return _response(BASE, 200, "text/html; charset=utf-8", HOME_HTML)
            if url.endswith("/sitemap.xml"):
                return _response(url, 200, "application/xml", SITEMAP_XML)
            return _response(url, 404, "text/html", "<html><head><title>404</title></head><body>yok</body></html>")

        worker._safe_request = fake_request
        general, pages, _links, _images = worker._crawl()
        urls = [p.final_url for p in pages]
        self.assertNotIn(BASE + "sitemap.xml", urls)
        self.assertIn(BASE + "yok", urls)  # 4xx hâlâ raporlanır
        self.assertEqual(worker._stats_payload()["skipped_non_html"], 1)

        groups = worker._build_issue_groups(general, pages, [], [], [], [])
        missing_title = [g for g in groups if g.code == "missing_title"]
        for g in missing_title:
            self.assertNotIn(BASE + "sitemap.xml", [row.get("URL") for row in g.rows])


if __name__ == "__main__":
    unittest.main()
