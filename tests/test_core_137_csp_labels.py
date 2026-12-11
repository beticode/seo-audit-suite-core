"""Core 1.3.7: CSP zayıflığı yalnız script kurallarından; form label kontrolü örtük <label>'ı tanır."""
from __future__ import annotations

import unittest

from bs4 import BeautifulSoup

from analyzers.accessibility_static_analyzer import analyze_accessibility_signals_from_soup, form_control_has_label
from analyzers.security_privacy_analyzer import csp_script_weakness


class CspScriptWeaknessTest(unittest.TestCase):
    def test_style_unsafe_inline_is_not_weak(self):
        csp = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
        self.assertEqual(csp_script_weakness(csp), (False, False))

    def test_script_unsafe_inline_is_weak(self):
        csp = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
        self.assertEqual(csp_script_weakness(csp), (True, False))

    def test_default_src_fallback_and_eval(self):
        self.assertEqual(csp_script_weakness("default-src 'self' 'unsafe-inline' 'unsafe-eval'"), (True, True))

    def test_nonce_neutralises_unsafe_inline(self):
        self.assertEqual(csp_script_weakness("script-src 'self' 'unsafe-inline' 'nonce-abc123'"), (False, False))

    def test_empty_csp(self):
        self.assertEqual(csp_script_weakness(""), (False, False))


class FormLabelTest(unittest.TestCase):
    HTML = (
        "<form>"
        "<label class='opt'><input type='checkbox' checked disabled><span>Zorunlu Çerezler</span></label>"
        "<label for='q'>Arama</label><input id='q' name='q'>"
        "<input aria-label='E-posta' type='email'>"
        "<span id='lbl'>Telefon</span><input aria-labelledby='lbl'>"
        "<input title='Ad'>"
        "<label><input type='checkbox'></label>"
        "<input name='bare'>"
        "<label for='empty'></label><input id='empty'>"
        "</form>"
    )

    def test_label_sources(self):
        soup = BeautifulSoup(self.HTML, "html.parser")
        results = [form_control_has_label(i, soup) for i in soup.find_all("input")]
        self.assertEqual(results, [True, True, True, True, True, False, False, False])

    def test_static_analyzer_counts_only_unlabelled(self):
        soup = BeautifulSoup(self.HTML, "html.parser")
        self.assertEqual(analyze_accessibility_signals_from_soup(soup)["form_label_issues"], 3)


if __name__ == "__main__":
    unittest.main()
