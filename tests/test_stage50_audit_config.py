"""Stage 50 regression tests for the AuditConfig refactor.

These tests intentionally avoid importing web_app because minimal CI/sandbox
runs may not have Flask installed. They validate the static contract that route
payload parsing now produces a typed AuditConfig object before creating the
AuditWorker.
"""
from __future__ import annotations

import inspect
import unittest
from pathlib import Path

from core.audit_config import AuditConfig

ROOT = Path(__file__).resolve().parents[1]
WEB_APP = ROOT / "web_app.py"
QA_HARNESS = ROOT / "ops" / "qa_test_harness.py"
README = ROOT / "README.md"


class Stage50AuditConfigTests(unittest.TestCase):
    def test_audit_config_is_typed_slots_dataclass(self) -> None:
        cfg = AuditConfig(start_url="https://example.com", max_pages=7, llm_provider="claude")
        self.assertEqual(cfg.start_url, "https://example.com")
        self.assertEqual(cfg.max_pages, 7)
        self.assertEqual(cfg.llm_provider, "claude")
        self.assertIn("start_url", cfg.to_dict())
        self.assertTrue(hasattr(AuditConfig, "__slots__"))
        signature = inspect.signature(AuditConfig)
        for field_name in ("start_url", "render_timeout_ms", "llm_max_output_tokens", "serp_engine"):
            self.assertIn(field_name, signature.parameters)

    def test_audit_worker_constructor_accepts_single_config_object(self) -> None:
        # AuditWorker moved to core/audit_worker.py during the web_app.py split.
        source = (ROOT / "core" / "audit_worker.py").read_text(encoding="utf-8")
        self.assertIn("from core.audit_config import AuditConfig", source)
        self.assertIn("def __init__(self, config: AuditConfig):", source)
        self.assertIn("self.config = config", source)
        self.assertNotIn("def __init__(\n        self,\n        start_url:", source)

    def test_payload_builder_creates_config_then_worker(self) -> None:
        source = WEB_APP.read_text(encoding="utf-8")
        self.assertIn("config = AuditConfig(\n        start_url=url,", source)
        self.assertIn("worker = AuditWorker(config)", source)
        self.assertNotIn("worker = AuditWorker(\n        start_url=url,", source)

    def test_stage_files_are_registered(self) -> None:
        qa_source = QA_HARNESS.read_text(encoding="utf-8")
        readme_source = README.read_text(encoding="utf-8")
        self.assertIn('APP_STAGE = "stage57-profile-readiness"', qa_source)
        self.assertIn('"core/audit_config.py"', qa_source)
        self.assertIn('"tests/test_stage50_audit_config.py"', qa_source)
        self.assertIn("Stage 50 — AuditConfig", readme_source)


if __name__ == "__main__":
    unittest.main()
