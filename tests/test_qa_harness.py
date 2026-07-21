from __future__ import annotations

import unittest
from pathlib import Path

from ops import qa_test_harness as qa


class QAHarnessSmokeTest(unittest.TestCase):
    def test_suite_runs_without_flask_app(self):
        result = qa.run_qa_suite(app=None, root=Path(__file__).resolve().parents[1], include_imports=False)
        self.assertIn("summary", result)
        self.assertIn(result["summary"]["verdict"], {"pass", "warn", "fail"})
        self.assertGreaterEqual(len(result.get("checks", [])), 8)

    def test_markdown_and_csv_export(self):
        payload = {
            "run_id": "qa_test",
            "stage": "unit",
            "generated_at": "2026-01-01T00:00:00",
            "duration_ms": 1,
            "summary": {"score": 100, "verdict": "pass", "passed": 1, "warnings": 0, "failed": 0},
            "checks": [{"code": "x", "title": "X", "status": "pass", "severity": "notice", "duration_ms": 1, "detail": "ok", "evidence": {}}],
        }
        self.assertIn("QA Regression Report", qa.qa_markdown_report(payload))
        self.assertIn("run_id,code,title", qa.qa_csv_text(payload))


if __name__ == "__main__":
    unittest.main()
