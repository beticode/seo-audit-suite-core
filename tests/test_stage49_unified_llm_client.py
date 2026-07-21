"""Stage 49 regression tests for the unified LLM client refactor.

These tests intentionally avoid importing web_app because the minimal CI/sandbox
used for static QA may not have Flask installed. They validate the source-level
contract that web_app delegates provider calls to llm_client.
"""
from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
WEB_APP = ROOT / "web_app.py"


class Stage49UnifiedLLMClientTest(unittest.TestCase):
    def test_legacy_provider_helpers_removed_from_web_app(self):
        source = WEB_APP.read_text(encoding="utf-8")
        forbidden_defs = [
            "def call_openai_json(",
            "def call_anthropic_json(",
            "def call_gemini_json(",
            "def call_llm_provider(",
        ]
        for needle in forbidden_defs:
            self.assertNotIn(needle, source, f"Legacy LLM helper returned: {needle}")

    def test_web_app_delegates_page_trust_calls_to_llm_client(self):
        # web_app no longer calls the LLM directly. Page-trust delegation moved
        # with AuditWorker to core/audit_worker.py; model-default resolution
        # lives in core/audit_helpers.py.
        source = WEB_APP.read_text(encoding="utf-8")
        self.assertNotIn("result = call_llm_provider(", source)
        worker_src = (ROOT / "core" / "audit_worker.py").read_text(encoding="utf-8")
        self.assertIn("call_llm", worker_src)
        self.assertIn("parse_ai_json", worker_src)
        self.assertIn("resolve_llm_api_key", worker_src)
        self.assertIn("raw = call_llm(", worker_src)
        self.assertIn("parsed = parse_ai_json(raw)", worker_src)
        helpers_src = (ROOT / "core" / "audit_helpers.py").read_text(encoding="utf-8")
        self.assertIn("default_model_for_provider", helpers_src)

    def test_llm_cache_key_accounts_for_search_and_token_settings(self):
        # llm_cache_key moved to core/audit_helpers.py during the web_app.py
        # decomposition; web_app imports it from there.
        source = (ROOT / "core" / "audit_helpers.py").read_text(encoding="utf-8")
        self.assertIn("use_search: bool = False", source)
        self.assertIn("max_output_tokens: Optional[int] = None", source)
        self.assertIn('"use_search": bool(use_search)', source)
        self.assertIn('"version": "v1.3-unified-llm-client"', source)

    def test_provider_normalization_and_default_model_are_single_source(self):
        from services.llm_client import default_model_for_provider, normalise_llm_options, normalize_provider

        self.assertEqual(normalize_provider("anthropic"), "claude")
        options = normalise_llm_options({"llm_provider": "anthropic", "llm_mode": "trust"})
        self.assertEqual(options.provider, "claude")
        self.assertEqual(options.mode, "source_eeat")
        self.assertEqual(options.model, default_model_for_provider("claude", "source_eeat"))

    def test_resolve_llm_api_key_uses_alias_env_names(self):
        from services.llm_client import resolve_llm_api_key

        with patch.dict(os.environ, {"CLAUDE_API_KEY": "claude-env"}, clear=True):
            self.assertEqual(resolve_llm_api_key("anthropic"), "claude-env")
        with patch.dict(os.environ, {"GEMINI_API_KEY": "gemini-env"}, clear=True):
            self.assertEqual(resolve_llm_api_key("gemini"), "gemini-env")
        with patch.dict(os.environ, {"OPENAI_API_KEY": "openai-env"}, clear=True):
            self.assertEqual(resolve_llm_api_key("openai"), "openai-env")


if __name__ == "__main__":
    unittest.main()
