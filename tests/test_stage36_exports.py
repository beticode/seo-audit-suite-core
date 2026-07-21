from __future__ import annotations

import unittest
from dataclasses import dataclass


class Stage36ExportHelperTests(unittest.TestCase):
    def test_csv_helper_accepts_dataclass_rows(self):
        from reports.report_export_helpers import row_to_dict, csv_response

        @dataclass
        class SampleRow:
            url: str
            depth: int

        row = SampleRow("https://example.com", 0)
        self.assertEqual(row_to_dict(row)["url"], "https://example.com")
        response = csv_response([row], "sample.csv")
        body = response.get_data(as_text=True)
        self.assertIn("url", body)
        self.assertIn("https://example.com", body)

    def test_issue_builder_skips_empty_rows(self):
        from core.issue_builder import build_issue_group

        self.assertIsNone(build_issue_group("x", "notice", "SEO", "Test", "Title", "Why", "Fix", ["url"], []))
        issue = build_issue_group("x", "notice", "SEO", "Test", "Title", "Why", "Fix", ["url"], [{"url": "https://example.com"}])
        self.assertIsNotNone(issue)
        self.assertEqual(issue.count, 1)

    def test_api_csv_export_pages_accepts_page_dataclasses(self):
        import web_app
        from core.audit_models import AuditSnapshot, PageResult

        class DummyWorker:
            web_status = "done"
            web_result = AuditSnapshot(
                domain="example.com",
                started_at="2026-01-01T00:00:00",
                finished_at="2026-01-01T00:00:01",
                settings={},
                general={"crawl_url_count": 1, "html_page_count": 1},
                pages=[PageResult(url="https://example.com", final_url="https://example.com", status_code=200, content_type="text/html", depth=0)],
            )

        web_app.app.config.update(TESTING=True)
        job_id = "stage36-export-test"
        web_app.register_job(job_id, DummyWorker())
        try:
            resp = web_app.app.test_client().get(f"/api/export/{job_id}?format=csv&kind=pages")
            self.assertEqual(resp.status_code, 200)
            body = resp.get_data(as_text=True)
            self.assertIn("url", body)
            self.assertIn("https://example.com", body)
        finally:
            with web_app.JOBS_LOCK:
                web_app.JOBS.pop(job_id, None)


if __name__ == "__main__":
    unittest.main()
