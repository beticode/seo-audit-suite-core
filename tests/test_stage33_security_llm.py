from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from services.authority_providers import ProviderError, validate_custom_endpoint
from services.llm_client import LLMOptions, _provider_api_key, normalise_llm_options


class Stage33LLMKeyFlowTest(unittest.TestCase):
    def test_ui_llm_key_is_preserved_in_options(self):
        options = normalise_llm_options({
            "llm_provider": "claude",
            "llm_mode": "source_eeat",
            "llm_key": "ui-secret-key",
        })
        self.assertEqual(options.provider, "claude")
        self.assertEqual(options.mode, "source_eeat")
        self.assertEqual(options.api_key, "ui-secret-key")

    def test_ui_key_precedes_environment_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "env-key"}, clear=False):
            options = LLMOptions(provider="openai", api_key="ui-key")
            self.assertEqual(_provider_api_key(options, "OPENAI_API_KEY"), "ui-key")

    def test_environment_key_used_when_ui_key_missing(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "env-gemini"}, clear=False):
            options = LLMOptions(provider="gemini", api_key="")
            self.assertEqual(_provider_api_key(options, "GEMINI_API_KEY"), "env-gemini")


class Stage33CustomEndpointSafetyTest(unittest.TestCase):
    def test_localhost_endpoint_is_blocked(self):
        with self.assertRaises(ProviderError):
            validate_custom_endpoint("http://localhost:8080/backlinks")

    def test_private_ip_endpoint_is_blocked(self):
        with self.assertRaises(ProviderError):
            validate_custom_endpoint("http://127.0.0.1:8080/backlinks")

    def test_credentials_are_blocked(self):
        with self.assertRaises(ProviderError):
            validate_custom_endpoint("https://user:pass@example.com/api")

    def test_public_https_ip_literal_can_pass_without_network_call(self):
        self.assertEqual(validate_custom_endpoint("https://93.184.216.34/api"), "https://93.184.216.34/api")


if __name__ == "__main__":
    unittest.main()
