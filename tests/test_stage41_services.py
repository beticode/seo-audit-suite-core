from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from core.audit_models import GeneralSummary, PageResult
from services.analytics_log_service import apply_access_log_analysis, normalize_log_path, parse_access_log_file
from services.authority_serp_service import apply_authority_serp_analysis, build_authority_serp_issue_groups, parse_backlink_csv, parse_serp_csv
from services.pagespeed_crux_service import fetch_pagespeed_metrics, normalize_crux_form_factor, normalize_psi_categories
from services.render_compare_service import extract_render_signals_from_html, render_count_delta_pct


class Stage41ServiceModuleTests(unittest.TestCase):
    def test_render_service_extracts_dom_signals_without_playwright(self):
        html = """
        <html><head><title>Raw</title><meta name="description" content="Desc">
        <link rel="canonical" href="/canonical"><script type="application/ld+json">{}</script></head>
        <body><main><h1>Başlık</h1><p>Bu sayfa render sinyal testi için yeterli kelime içerir.</p>
        <a href="/ic">İç</a><a href="https://external.example/x">Dış</a><img src="/gorsel.webp"></main></body></html>
        """
        result = extract_render_signals_from_html(html, "https://example.com/page", "example.com", False)
        self.assertEqual(result["title"], "Raw")
        self.assertEqual(result["first_h1"], "Başlık")
        self.assertEqual(len(result["internal_links"]), 1)
        self.assertEqual(len(result["external_links"]), 1)
        self.assertEqual(result["schema_total"], 1)
        self.assertEqual(render_count_delta_pct(100, 150), 50.0)

    def test_pagespeed_service_uses_local_metrics_without_api(self):
        general = GeneralSummary(final_url="https://example.com/")
        page = PageResult(url="https://example.com/", final_url="https://example.com/", status_code=200, content_type="text/html", depth=0)
        page.load_time_ms = 500
        page.html_size_kb = 42
        page.dom_nodes = 120
        page.dom_depth = 12
        page.estimated_request_count = 20
        page.blocking_script_count = 0
        page.stylesheet_count = 2
        page.script_file_count = 3
        page.third_party_domains_count = 1
        page.compression_enabled = True
        page.hsts_found = True
        page.mixed_content_count = 0
        metrics, opportunities = fetch_pagespeed_metrics(
            general,
            "https://example.com/",
            [page],
            session=SimpleNamespace(),
            psi_api_key="",
            psi_strategy="mobile",
            psi_categories=normalize_psi_categories("performance,seo"),
            crux_api_key="",
            crux_scope="url",
            crux_form_factor=normalize_crux_form_factor("mobile"),
        )
        self.assertTrue(any(m.name == "TTFB" for m in metrics))
        self.assertEqual(general.crux_status, "disabled")
        self.assertEqual(opportunities, [])

    def test_analytics_log_service_maps_googlebot_hits_to_pages(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "access.log"
            log.write_text(
                '66.249.66.1 - - [20/May/2026:12:00:00 +0300] "GET /test?q=1 HTTP/1.1" 200 123 "-" "Googlebot/2.1"\n',
                encoding="utf-8",
            )
            rows, summary = parse_access_log_file(str(log), "https://example.com")
            self.assertEqual(summary["status"], "ok")
            self.assertEqual(rows[0].googlebot_hits, 1)
            general = GeneralSummary(final_url="https://example.com/")
            page = PageResult(url="https://example.com/test?q=1", final_url="https://example.com/test?q=1", status_code=200, content_type="text/html", depth=0)
            errors: list[str] = []
            mapped = apply_access_log_analysis(
                general,
                [page],
                analytics_mode="logs",
                access_log_path=str(log),
                access_log_max_lines=1000,
                base_url="https://example.com/",
                analytics_errors=errors,
            )
            self.assertEqual(len(mapped), 1)
            self.assertEqual(page.log_googlebot_hits, 1)
            self.assertEqual(normalize_log_path("test?q=1"), "/test?q=1")

    def test_authority_serp_service_parses_csv_and_builds_issue(self):
        with tempfile.TemporaryDirectory() as td:
            backlink_csv = Path(td) / "backlinks.csv"
            serp_csv = Path(td) / "serp.csv"
            backlink_csv.write_text("source_url,target_url,anchor,follow,authority\nhttps://ref.example/a,https://example.com/page,Kaynak,nofollow,45\n", encoding="utf-8")
            serp_csv.write_text("keyword,url,position\nanahtar kelime,https://example.com/page,5\nanahtar kelime,https://example.com/other,8\n", encoding="utf-8")
            general = GeneralSummary(final_url="https://example.com/")
            page = PageResult(url="https://example.com/page", final_url="https://example.com/page", status_code=200, content_type="text/html", depth=1)
            page.status_code = 200
            page.indexable = "indexable"
            page.depth = 1
            other = PageResult(url="https://example.com/other", final_url="https://example.com/other", status_code=200, content_type="text/html", depth=1)
            other.status_code = 200
            other.indexable = "indexable"
            other.depth = 1
            backlinks = parse_backlink_csv(general, [page], backlink_csv_path=str(backlink_csv), start_url="https://example.com/")
            serps = parse_serp_csv(general, [page, other], serp_csv_path=str(serp_csv), start_url="https://example.com/", serp_engine="google", serp_country="tr", serp_device="desktop")
            self.assertEqual(len(backlinks), 1)
            self.assertEqual(len(serps), 2)
            worker = SimpleNamespace(
                authority_serp_mode="csv",
                backlink_provider="csv",
                serp_provider="csv",
                backlink_csv_path=str(backlink_csv),
                serp_csv_path=str(serp_csv),
                start_url="https://example.com/",
                serp_engine="google",
                serp_country="tr",
                serp_device="desktop",
                target_keywords=["anahtar kelime", "olmayan kelime"],
                backlink_rows=[],
                serp_rows=[],
                authority_errors=[],
                backlink_api_key="",
                serp_api_key="",
                backlink_custom_endpoint="",
                serp_custom_endpoint="",
                serp_max_keywords=25,
                max_pages=10,
            )
            apply_authority_serp_analysis(worker, general, [page, other])
            self.assertEqual(page.backlink_count, 1)
            self.assertTrue(page.serp_cannibalization_risk)
            groups = build_authority_serp_issue_groups(worker, general, [page, other])
            self.assertTrue(any(g.code == "serp_keyword_cannibalization" for g in groups))


if __name__ == "__main__":
    unittest.main()
