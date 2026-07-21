from __future__ import annotations

import unittest

from core.edition_policy import ALLOWED_CONTROL_CODES, EDITION, enforce_payload
from frontend.audit_control_registry import CONTROL_REGISTRY


class EditionPackageTests(unittest.TestCase):
    def test_edition_and_registry_count(self) -> None:
        self.assertEqual(EDITION, 'core')
        self.assertEqual(len(CONTROL_REGISTRY), 103)
        self.assertEqual({row["code"] for row in CONTROL_REGISTRY}, set(ALLOWED_CONTROL_CODES))

    def test_enterprise_features_are_forced_off(self) -> None:
        data = enforce_payload({
            "gsc_access_token": "secret",
            "analytics_mode": "both",
            "authority_serp_mode": "api",
            "llm_mode": "deep",
            "llm_provider": "openai",
            "llm_key": "secret",
        })
        self.assertEqual(data["gsc_access_token"], "")
        self.assertEqual(data["analytics_mode"], "off")
        self.assertEqual(data["authority_serp_mode"], "off")
        self.assertEqual(data["llm_mode"], "off")
        self.assertEqual(data["llm_provider"], "off")

    def test_render_policy(self) -> None:
        data = enforce_payload({"render_mode": "discover", "psi_api_key": "x", "crux_api_key": "x"})
        self.assertEqual(data['render_mode'], 'off')
        self.assertEqual(data['psi_api_key'], '')
        self.assertEqual(data['crux_api_key'], '')


if __name__ == "__main__":
    unittest.main()
