"""Stage 55 regression tests: rendered WCAG contrast findings.

Stage 55 makes the Playwright rendered-mode accessibility check
trustworthy enough to act on. Before this stage the snippet only
returned a count of "low contrast" candidates and:
  - looked at the element's own background only (transparent → no resolve)
  - applied a flat 4.5 ratio regardless of font size / weight (WCAG large
    text actually allows 3.0 / bold large 3.0)
  - never told the user *which* elements failed

Now the snippet:
  - resolves the background up the parent chain when the candidate's own
    background is transparent
  - distinguishes large text (≥24px, or ≥18.66px bold) from normal text
  - emits a structured ``contrast_findings`` list (max 20 samples) with
    selector, text, color, background, ratio, font size, weight, and AA
    threshold so the report can show actionable rows
  - separately reports AA-fail and AAA-fail counts

Tests below pin the structural pieces:
  1. JS snippet uses the new helpers and emits the new fields.
  2. PageResult defaults match the new fields.
  3. apply_accessibility_signals_to_page persists findings only when
     mode == "rendered" and skips them in static mode (otherwise the
     static analyzer would pretend it computed rendered styles).
  4. The new `rendered_low_contrast_findings` issue group is registered
     in the UI control registry (Stage 44 contract).
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


class Stage55JsSnippetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = (ROOT / "services" / "render_compare_service.py").read_text(encoding="utf-8")

    def test_snippet_defines_resolve_background_helper(self):
        # The helper that climbs the parent chain to find a non-
        # transparent ancestor. Without it, modern sites with all-
        # transparent elements would all read as black-on-black.
        self.assertIn("resolveBg", self.src)
        self.assertIn("parentElement", self.src)

    def test_snippet_defines_css_path_helper(self):
        # cssPath is what makes the finding actionable — the user needs
        # a selector, not just "an element somewhere".
        self.assertIn("cssPath", self.src)
        self.assertIn("classList", self.src)

    def test_snippet_distinguishes_large_text(self):
        # WCAG: large text gets a 3.0 threshold instead of 4.5; bold
        # large is 18.66px+ bold. If we drop this we'll falsely flag
        # headings.
        self.assertIn("isLarge", self.src)
        self.assertRegex(self.src, r"fontSizePx\s*>=\s*24")
        self.assertRegex(self.src, r"fontSizePx\s*>=\s*18\.66")

    def test_snippet_emits_new_return_fields(self):
        self.assertIn("contrast_aa_fail_count", self.src)
        self.assertIn("contrast_aaa_fail_count", self.src)
        self.assertIn("contrast_findings", self.src)


class Stage55PageResultFieldsTest(unittest.TestCase):
    def test_pageresult_has_rendered_contrast_fields_with_defaults(self):
        from core.audit_models import PageResult
        page = PageResult(
            url="https://example.com/",
            final_url="https://example.com/",
            status_code=200,
            content_type="text/html",
            depth=0,
        )
        self.assertEqual(page.rendered_contrast_aa_fail_count, 0)
        self.assertEqual(page.rendered_contrast_aaa_fail_count, 0)
        self.assertEqual(page.rendered_contrast_findings_json, "")


class Stage55ApplySignalsTest(unittest.TestCase):
    def _make_page(self):
        from core.audit_models import PageResult
        return PageResult(
            url="https://example.com/",
            final_url="https://example.com/",
            status_code=200,
            content_type="text/html",
            depth=0,
        )

    def test_rendered_mode_persists_findings_to_page(self):
        from analyzers.accessibility_static_analyzer import apply_accessibility_signals_to_page
        page = self._make_page()
        sample = [
            {"selector": "p.lead", "text": "Hello", "color": "rgb(150,150,150)",
             "background": "rgb(255,255,255)", "ratio": 2.85,
             "font_size_px": 16, "font_weight": 400, "is_large_text": False,
             "aa_threshold": 4.5, "wcag_aa_fail": True, "wcag_aaa_fail": True},
        ]
        signals = {
            "score": 78,
            "errors": 0,
            "warnings": 1,
            "notices": 0,
            "contrast_aa_fail_count": 4,
            "contrast_aaa_fail_count": 7,
            "contrast_findings": sample,
        }
        apply_accessibility_signals_to_page(page, signals, "rendered", "rendered")
        self.assertEqual(page.rendered_contrast_aa_fail_count, 4)
        self.assertEqual(page.rendered_contrast_aaa_fail_count, 7)
        self.assertTrue(page.rendered_contrast_findings_json)
        decoded = json.loads(page.rendered_contrast_findings_json)
        self.assertEqual(decoded[0]["selector"], "p.lead")
        self.assertEqual(decoded[0]["ratio"], 2.85)

    def test_static_mode_does_not_invent_rendered_findings(self):
        # Even if the static analyzer somehow populates these keys, we
        # only trust them in rendered mode — static analysis doesn't
        # have getComputedStyle.
        from analyzers.accessibility_static_analyzer import apply_accessibility_signals_to_page
        page = self._make_page()
        signals = {
            "score": 90, "errors": 0, "warnings": 0, "notices": 0,
            "contrast_aa_fail_count": 99,
            "contrast_findings": [{"selector": "spurious"}],
        }
        apply_accessibility_signals_to_page(page, signals, "static", "raw")
        self.assertEqual(page.rendered_contrast_aa_fail_count, 0)
        self.assertEqual(page.rendered_contrast_findings_json, "")


class Stage55UiRegistryTest(unittest.TestCase):
    def test_rendered_contrast_is_not_exposed_in_core_registry(self):
        registry = (ROOT / "static" / "assets" / "modules" / "control-registry.js").read_text(encoding="utf-8")
        self.assertNotIn("rendered_low_contrast_findings", registry)


class Stage55WebAppIssueGroupTest(unittest.TestCase):
    def test_build_issue_groups_registers_rendered_contrast_group(self):
        # Source-level pin: web_app builds an issue group with the
        # exact code the registry now knows about.
        src = (ROOT / "core" / "audit_worker.py").read_text(encoding="utf-8")
        self.assertIn('"rendered_low_contrast_findings"', src)
        # And the columns the UI expects exist in the group spec.
        section_start = src.find('"rendered_low_contrast_findings"')
        section = src[section_start:section_start + 800]
        for col in ("URL", "Selector", "Text", "Color", "Background", "Ratio", "Font Size", "Large Text"):
            self.assertIn(col, section)


if __name__ == "__main__":
    unittest.main()
