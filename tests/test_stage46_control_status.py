"""Stage 46 control execution status model checks.

Issue-free must not be shown as clean when a module was disabled, skipped,
or unavailable. These tests avoid importing Flask so they run in minimal QA
sandboxes.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest

from core.control_status_model import build_control_run_state

ROOT = Path(__file__).resolve().parents[1]


class Stage46ControlStatusTest(unittest.TestCase):
    def test_disabled_and_unavailable_modules_are_not_counted_as_pass(self) -> None:
        worker = SimpleNamespace(
            respect_robots=True,
            llm_provider="off",
            llm_mode="off",
            llm_api_key="",
            llm_max_pages=3,
        )
        general = SimpleNamespace(
            crawl_fetch_errors=0,
            sitemap_status="Bulunamadı",
            sitemap_url_count=0,
            render_enabled=False,
            accessibility_enabled=True,
            accessibility_pages_checked=1,
            security_privacy_mode="full",
            security_privacy_pages_checked=1,
            psi_enabled=False,
            psi_success=False,
            psi_error="PSI API key yok",
            crux_enabled=False,
            crux_status="disabled",
            crux_error="CrUX API key yok",
            gsc_enabled=False,
            gsc_search_analytics_status="disabled",
            gsc_url_inspection_enabled=False,
            gsc_url_inspection_status="disabled",
            analytics_mode="off",
            access_log_status="disabled",
            ga4_status="disabled",
            authority_serp_enabled=False,
            backlink_provider="off",
            backlink_status="disabled",
            serp_provider="off",
            serp_status="disabled",
        )
        state = build_control_run_state(worker, general, pages=[object()], metrics=[], issue_groups=[], llm_summary={})
        families = state["families"]
        self.assertEqual(families["render"]["status"], "disabled")
        self.assertEqual(families["pagespeed_api"]["status"], "disabled")
        self.assertEqual(families["gsc"]["status"], "disabled")
        self.assertGreater(state["summary"]["disabled"], 0)
        self.assertLess(state["summary"]["pass"], state["summary"]["total"])

    def test_render_and_psi_success_are_counted_as_checked(self) -> None:
        worker = SimpleNamespace(
            respect_robots=True,
            llm_provider="claude",
            llm_mode="trust",
            llm_api_key="sk-test",
            llm_max_pages=3,
        )
        general = SimpleNamespace(
            crawl_fetch_errors=0,
            sitemap_status="Bulundu",
            sitemap_url_count=5,
            render_enabled=True,
            render_pages_requested=2,
            render_pages_success=2,
            render_pages_failed=0,
            render_error="",
            accessibility_enabled=True,
            accessibility_pages_checked=2,
            security_privacy_mode="full",
            security_privacy_pages_checked=2,
            psi_enabled=True,
            psi_success=True,
            psi_error="",
            crux_enabled=True,
            crux_status="ok",
            crux_error="",
            gsc_enabled=True,
            gsc_search_analytics_status="ok",
            gsc_search_analytics_rows=10,
            gsc_url_inspection_enabled=True,
            gsc_url_inspection_status="ok",
            gsc_url_inspection_checked=2,
            analytics_mode="both",
            access_log_status="ok",
            access_log_rows=50,
            ga4_status="ok",
            ga4_rows=20,
            authority_serp_enabled=True,
            backlink_provider="csv",
            backlink_status="ok",
            backlink_rows=7,
            serp_provider="csv",
            serp_status="ok",
            serp_rows=6,
            serp_keywords_checked=3,
        )
        state = build_control_run_state(worker, general, pages=[object(), object()], metrics=[], issue_groups=[], llm_summary={"pages_checked": 1})
        self.assertEqual(state["families"]["render"]["status"], "pass")
        self.assertEqual(state["families"]["pagespeed_api"]["status"], "pass")
        self.assertEqual(state["families"]["llm"]["status"], "pass")
        self.assertGreaterEqual(state["summary"]["checked"], 10)

    def test_frontend_distinguishes_pass_issue_skipped_disabled_na(self) -> None:
        js = (ROOT / "static" / "assets" / "app.bundle.js").read_text(encoding="utf-8")
        for token in (
            "function controlRunState",
            "function controlStatusForItem",
            "runStatusLabel(status)",
            "Backend registry + çalışma durumu",
            "['SECTION','TOTAL','CHECKED','PASS','ISSUE','SKIPPED','DISABLED','N/A','WORST','CONTROLS']",
        ):
            self.assertIn(token, js)

    def test_web_app_attaches_control_run_state_to_report(self) -> None:
        # AuditWorker (with its build_control_run_state import + run() usage)
        # moved to core/audit_worker.py during the web_app.py decomposition.
        web_app = (ROOT / "core" / "audit_worker.py").read_text(encoding="utf-8")
        self.assertIn("from core.control_status_model import build_control_run_state", web_app)
        self.assertIn('filter_control_run_state(build_control_run_state', web_app)
        # APP_VERSION definition moved to core/app_settings.py during the
        # web_app.py decomposition; web_app now imports it.
        app_settings = (ROOT / "core" / "app_settings.py").read_text(encoding="utf-8")
        self.assertIn('APP_VERSION = "1.3.4-core-policy-v3.1"', app_settings)


if __name__ == "__main__":
    unittest.main()
