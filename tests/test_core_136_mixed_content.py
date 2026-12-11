"""Core 1.3.6: mixed content yalnız HTTP üzerinden YÜKLENEN alt kaynakları sayar."""
from __future__ import annotations

import datetime
import unittest

import requests
from bs4 import BeautifulSoup

from analyzers.security_privacy_analyzer import find_mixed_content_resources
from core.audit_config import AuditConfig
from core.audit_worker import AuditWorker


def _find(html: str) -> list[str]:
    return find_mixed_content_resources(BeautifulSoup(html, "html.parser"))


class MixedContentDetectionTest(unittest.TestCase):
    def test_plain_links_and_namespaces_are_not_mixed_content(self):
        html = (
            "<html><head><link rel='canonical' href='http://example.com/a'>"
            "<link rel='alternate' hreflang='en' href='http://example.com/en'></head><body>"
            "<a href='http://www.tabloal.com/yagliboya'>Dış bağlantı</a>"
            "<svg xmlns='http://www.w3.org/2000/svg'><use xlink:href='#i'/></svg>"
            "<form action='http://example.com/send'></form>"
            "<img src='https://cdn.example.com/a.jpg'><img src='/local.png'><script src='//cdn.example.com/x.js'></script>"
            "</body></html>"
        )
        self.assertEqual(_find(html), [])

    def test_http_subresources_are_detected(self):
        html = (
            "<html><head><link rel='stylesheet' href='http://cdn.example.com/s.css'>"
            "<link rel='icon' href='http://example.com/favicon.ico'>"
            "<style>body{background:url('http://example.com/bg.png')}</style></head><body>"
            "<img src='http://example.com/a.jpg' srcset='https://example.com/b.jpg 1x, http://example.com/c.jpg 2x'>"
            "<script src='http://example.com/x.js'></script>"
            "<iframe src='http://example.com/embed'></iframe>"
            "<div style=\"background-image:url(http://example.com/d.png)\"></div>"
            "</body></html>"
        )
        found = _find(html)
        for url in [
            "http://cdn.example.com/s.css", "http://example.com/favicon.ico", "http://example.com/bg.png",
            "http://example.com/a.jpg", "http://example.com/c.jpg", "http://example.com/x.js",
            "http://example.com/embed", "http://example.com/d.png",
        ]:
            self.assertIn(url, found)
        self.assertNotIn("https://example.com/b.jpg", found)

    def test_parse_page_counts_only_resources(self):
        html = (
            "<!doctype html><html lang='tr'><head><title>T</title></head><body><main><h1>H</h1>"
            "<a href='http://www.tabloal.com/yagliboya'>x</a><a href='http://www.tabloal.com/yagliboya'>y</a>"
            "<img src='http://example.com/a.jpg' alt='a' width='1' height='1'></main></body></html>"
        )
        r = requests.Response()
        r.status_code = 200
        r.url = "https://example.com/"
        r.headers["Content-Type"] = "text/html; charset=utf-8"
        r._content = html.encode("utf-8")
        r.encoding = "utf-8"
        r.elapsed = datetime.timedelta(milliseconds=5)
        worker = AuditWorker(AuditConfig(start_url="https://example.com/", crawl_delay=0))
        page, _d, _l, _i = worker._parse_page("https://example.com/", "https://example.com/", r, 0, "example.com")
        self.assertEqual(page.mixed_content_count, 1)
        self.assertEqual(page.mixed_content_urls, "http://example.com/a.jpg")


if __name__ == "__main__":
    unittest.main()
