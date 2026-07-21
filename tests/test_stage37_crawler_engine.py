from __future__ import annotations

import unittest
from dataclasses import dataclass
from typing import Any
from unittest.mock import Mock


@dataclass
class FakeResponse:
    url: str
    status_code: int = 200
    text: str = ""
    headers: dict[str, str] | None = None
    history: list[Any] | None = None

    @property
    def ok(self):
        return 200 <= self.status_code < 400

    @property
    def is_redirect(self):
        return self.status_code in {301, 302, 303, 307, 308}


class Stage37CrawlerEngineTests(unittest.TestCase):
    def test_safe_request_validates_redirect_target(self):
        from core.crawler_engine import safe_request

        session = Mock()
        session.request.side_effect = [
            FakeResponse("https://example.com/start", 302, headers={"Location": "http://127.0.0.1/admin"}),
        ]
        with self.assertRaises(ValueError):
            safe_request(session, "GET", "https://example.com/start", timeout=1)
        self.assertEqual(session.request.call_count, 1)

    def test_fetch_sitemaps_returns_discovered_urls_and_meta(self):
        from core.crawler_engine import fetch_sitemaps

        sitemap_xml = """<?xml version=\"1.0\" encoding=\"UTF-8\"?>
        <urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">
          <url><loc>https://example.com/a</loc><lastmod>2026-01-01</lastmod></url>
          <url><loc>https://example.com/b</loc><lastmod>bad-date</lastmod></url>
        </urlset>"""

        def fake_request(method, url, **kwargs):
            if url.endswith("robots.txt"):
                return FakeResponse(url, 200, "Sitemap: https://example.com/sitemap.xml")
            if url.endswith("sitemap_index.xml"):
                return FakeResponse(url, 404, "")
            return FakeResponse(url, 200, sitemap_xml)

        result = fetch_sitemaps(
            "https://example.com",
            "https://example.com/robots.txt",
            safe_request_fn=fake_request,
            timeout=1,
        )
        self.assertEqual(result.status, "Bulundu")
        self.assertIn("https://example.com/a", result.discovered_urls)
        self.assertEqual(result.url_count, 2)
        self.assertEqual(result.meta.get("invalid_lastmod"), 1)


if __name__ == "__main__":
    unittest.main()
