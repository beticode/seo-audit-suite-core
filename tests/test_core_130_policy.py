from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bs4 import BeautifulSoup
from flask import Flask

from analyzers.content_trust_analyzer import analyze_repetition_patterns, classify_page_type
from analyzers.link_image_analyzer import classify_empty_alt
from analyzers.onpage_head_analyzer import detect_url_encoding_issue
from core.audit_config import AuditConfig
from core.audit_models import IssueGroup, PageResult
from core.audit_worker import AuditWorker
from core.control_policy import policy_for_control
from frontend.audit_control_registry import get_control_registry, summarize_registry
from services.indexnow_service import generate_key, get_status, submit_urls, validate_submission
from routes.indexnow_routes import create_indexnow_routes


class _FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, _limit=-1):
        return b""


class Core130PolicyTests(unittest.TestCase):
    def page(self, url: str = "https://example.com/") -> PageResult:
        return PageResult(url=url, final_url=url, status_code=200, content_type="text/html", depth=0)

    def issue(self, code: str, severity: str = "warning", count: int = 1) -> IssueGroup:
        return IssueGroup(
            code=code,
            severity=severity,
            category="General",
            section="Test",
            title=code,
            why_it_matters="test",
            how_to_fix="test",
            count=count,
            columns=["URL"],
            rows=[{"URL": "https://example.com/"}],
        )

    def test_registry_has_103_defined_98_active_5_disabled(self):
        registry = get_control_registry()
        summary = summarize_registry(registry)
        self.assertEqual(len(registry), 103)
        self.assertEqual(summary["active"], 98)
        self.assertEqual(summary["disabled"], 5)
        disabled = {row["code"] for row in registry if not row["active"]}
        self.assertEqual(disabled, {"low_aria", "missing_schema", "placeholder_content", "image_only_pages", "js_heavy_empty_body"})

    def test_thin_and_jaccard_are_manual_review_zero_weight(self):
        for code in ("thin_content", "title_h1_mismatch", "title_content_mismatch", "keyword_stuffing_risk"):
            policy = policy_for_control(code)
            self.assertEqual(policy["result_type"], "manual_review")
            self.assertEqual(policy["score_weight"], 0.0)

    def test_page_type_classifier_uses_multiple_signals(self):
        page = self.page("https://example.com/iletisim")
        page.title = "Bize Ulaşın"
        page.first_h1 = "İletişim"
        page.word_count_main = 45
        soup = BeautifulSoup('<main><address>Ankara</address><form><input name="email"></form></main>', "html.parser")
        page_type, confidence, floor = classify_page_type(page, soup, page.final_url)
        self.assertEqual(page_type, "contact")
        self.assertGreaterEqual(confidence, 0.5)
        self.assertEqual(floor, 80)

        article = self.page("https://example.com/rehber/veteriner-hekimlik")
        article.title = "Veteriner Hekimlik Rehberi"
        article.first_h1 = "Veteriner Hekimlik"
        article.word_count_main = 250
        article.article_found = True
        soup2 = BeautifulSoup("<article><h1>Veteriner Hekimlik</h1></article>", "html.parser")
        page_type2, _confidence2, floor2 = classify_page_type(article, soup2, article.final_url)
        self.assertEqual(page_type2, "article")
        self.assertEqual(floor2, 300)

    def test_repetition_analysis_has_no_fixed_four_percent_rule(self):
        normal = " ".join("veteriner" if i % 20 == 0 else f"benzersizkelime{i}" for i in range(160))
        score, reasons, _phrase, density = analyze_repetition_patterns(normal, BeautifulSoup("<main></main>", "html.parser"), ["veteriner"])
        self.assertGreater(density, 0)
        self.assertLess(score, 60)
        self.assertEqual(reasons, [])

        spam = "veteriner veteriner veteriner " + ("en iyi veteriner kliniği " * 20)
        score2, reasons2, phrase2, _density2 = analyze_repetition_patterns(
            spam,
            BeautifulSoup('<title>Veteriner Veteriner</title><h1>Veteriner Kliniği</h1><a>Veteriner Kliniği</a>', "html.parser"),
            ["veteriner kliniği"],
        )
        self.assertGreaterEqual(score2, 60)
        self.assertTrue(reasons2)
        self.assertTrue(phrase2)

    def test_turkish_url_is_valid_but_malformed_encoding_is_not(self):
        self.assertEqual(detect_url_encoding_issue("https://example.com/veteriner-fakültesi/çalışma"), (False, ""))
        bad, reason = detect_url_encoding_issue("https://example.com/bozuk%2-url")
        self.assertTrue(bad)
        self.assertIn("percent", reason.lower())

    def test_empty_alt_context(self):
        decorative = BeautifulSoup('<img alt="" role="presentation" src="/ornament.svg">', "html.parser").img
        cls, review, _reason = classify_empty_alt(decorative, "/ornament.svg")
        self.assertEqual(cls, "decorative")
        self.assertFalse(review)

        functional = BeautifulSoup('<a href="/arama"><img alt="" src="/search.svg"></a>', "html.parser").img
        cls2, review2, _reason2 = classify_empty_alt(functional, "/search.svg")
        self.assertEqual(cls2, "functional")
        self.assertTrue(review2)

    def test_four_scores_are_independent(self):
        worker = AuditWorker(AuditConfig(start_url="https://example.com/"))
        report = worker._score(
            [
                self.issue("canonical_cycle", "error", 2),
                self.issue("missing_csp", "notice", 8),
                self.issue("thin_content", "error", 20),
            ],
            [],
            10,
        )
        self.assertEqual(report["score_version"], "v3.1-capped-four-score-policy")
        self.assertEqual(set(report["scorecards"]), {"technical_seo", "content_quality", "accessibility", "security_privacy"})
        self.assertLess(report["scorecards"]["technical_seo"]["score"], 100)
        self.assertLess(report["scorecards"]["security_privacy"]["score"], 100)
        self.assertEqual(report["scorecards"]["content_quality"]["score"], 100)  # thin is manual review / zero weight
        self.assertEqual(report["manual_reviews"], 1)
        self.assertIn("canonical_cycle", report["blocking_issues"])

    def test_indexnow_is_opt_in_and_says_submitted_not_indexed(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            key_data = generate_key(base)
            key = key_data["key"]
            status = get_status(base)
            self.assertTrue(status["configured"])
            checked = validate_submission({
                "host": "www.example.com",
                "key": key,
                "keyLocation": f"https://www.example.com/{key}.txt",
                "urls": ["https://www.example.com/a", "https://www.example.com/b"],
            })
            self.assertTrue(checked["valid"])
            with patch("services.indexnow_service.urlopen", return_value=_FakeResponse()):
                result = submit_urls(base, checked)
            self.assertEqual(result["status"], "submitted")
            self.assertIn("garantisi değildir", result["message"])
            self.assertNotIn("indekslendi", result["message"].lower())

    def test_indexnow_routes_are_opt_in_and_local_key_generation_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Flask(__name__)
            app.register_blueprint(create_indexnow_routes(base_dir=Path(tmp)))
            client = app.test_client()
            status = client.get("/api/indexnow/status")
            self.assertEqual(status.status_code, 200)
            self.assertFalse(status.get_json()["configured"])
            created = client.post("/api/indexnow/key", json={})
            self.assertEqual(created.status_code, 200)
            self.assertTrue(created.get_json()["key"])
            status2 = client.get("/api/indexnow/status")
            self.assertTrue(status2.get_json()["configured"])



if __name__ == "__main__":
    unittest.main()
