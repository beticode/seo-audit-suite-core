"""Stage 43 regression tests: each test pins one quality-pass fix.

If any of these tests later fails, the relevant fix has been regressed.
The tests run without network access and without real LLM calls.
"""
import unittest
from unittest.mock import MagicMock

from bs4 import BeautifulSoup


class Stage43ModelDefaultsTest(unittest.TestCase):
    """Fix 1: PROVIDER_DEFAULT_MODELS must list real, currently-valid model aliases."""

    def test_llm_client_defaults_are_real_model_names(self):
        from services.llm_client import PROVIDER_DEFAULT_MODELS

        # Bad names that previous default surfaced — never come back.
        forbidden = {"gpt-5.2", "gemini-3-flash-preview", "gemini-3.1-pro-preview"}
        for provider, depths in PROVIDER_DEFAULT_MODELS.items():
            for depth, model in depths.items():
                self.assertNotIn(model, forbidden, f"{provider}/{depth} regressed to {model!r}")
                self.assertTrue(model and isinstance(model, str), f"{provider}/{depth} default is empty")

    def test_web_app_and_llm_client_agree_on_claude_default(self):
        from services import llm_client
        import web_app

        web_default = web_app.llm_model_default("claude")
        client_default = llm_client.PROVIDER_DEFAULT_MODELS["claude"]["balanced"]
        # Both paths must point at the same model so the legacy
        # _run_llm_trust_audit and the new attach_ai_analysis_to_snapshot
        # produce comparable output.
        self.assertEqual(web_default, client_default)


class Stage43SchemaDateBugTest(unittest.TestCase):
    """Fix 2: datePublished from later graph nodes must not be lost when
    dateModified appears earlier."""

    def _make_page(self):
        from core.audit_models import PageResult
        return PageResult(url="https://example.com/a", final_url="https://example.com/a",
                          status_code=200, content_type="text/html", depth=0)

    def test_published_wins_over_modified_regardless_of_graph_order(self):
        from analyzers.structured_data_analyzer import apply_structured_data_signals

        html = """
        <html><head>
          <script type="application/ld+json">
          {"@context":"https://schema.org","@graph":[
            {"@type":"WebPage","dateModified":"2024-06-01"},
            {"@type":"Article","datePublished":"2023-01-15","headline":"x","author":"a"}
          ]}
          </script>
        </head><body></body></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        page = self._make_page()
        apply_structured_data_signals(page, soup)
        # publish_date must take the datePublished value, not the
        # dateModified found earlier in the graph.
        self.assertEqual(page.publish_date, "2023-01-15")

    def test_modified_used_when_no_published_present(self):
        from analyzers.structured_data_analyzer import apply_structured_data_signals

        html = """
        <html><head>
          <script type="application/ld+json">
          {"@type":"WebPage","dateModified":"2024-06-01"}
          </script>
        </head><body></body></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        page = self._make_page()
        apply_structured_data_signals(page, soup)
        self.assertEqual(page.publish_date, "2024-06-01")


class Stage43PictureElementTest(unittest.TestCase):
    """Fix 3: <picture> with modern <source srcset> must not flag
    legacy_image_formats or missing_image_srcset on the fallback <img>."""

    def test_picture_with_avif_source_counts_as_modern(self):
        from analyzers.link_image_analyzer import analyze_links_and_images
        from core.audit_models import PageResult

        html = """
        <html><body>
          <picture>
            <source type="image/avif" srcset="hero.avif">
            <source type="image/webp" srcset="hero.webp">
            <img src="hero.jpg" alt="hero" width="800" height="600">
          </picture>
          <picture>
            <source type="image/avif" srcset="banner.avif">
            <img src="banner.jpg" alt="banner" width="800" height="600">
          </picture>
          <picture>
            <source type="image/avif" srcset="thumb.avif">
            <img src="thumb.jpg" alt="thumb" width="400" height="300">
          </picture>
        </body></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        from core.audit_models import PageResult
        page = PageResult(url="https://example.com/", final_url="https://example.com/",
                          status_code=200, content_type="text/html", depth=0)
        _, _, images, _ = analyze_links_and_images(
            page, soup,
            final_url="https://example.com/",
            base_netloc="example.com",
            include_subdomains=False,
            in_segment_fn=lambda u: True,
            depth=0,
        )
        # All three images are inside <picture> with modern sources;
        # modern_images counter must reflect that, not zero.
        self.assertEqual(page.image_count, 3)
        self.assertGreaterEqual(page.modern_images, 3, f"modern_images={page.modern_images}, expected>=3")
        # srcset present at <source> level must propagate.
        self.assertGreaterEqual(page.responsive_images, 3)
        for image in images:
            self.assertTrue(image.has_srcset, f"{image.src} expected has_srcset=True")


class Stage43CookieParserTest(unittest.TestCase):
    """Fix 7: Set-Cookie containing "expires=Wed, 01 Jan ..." must not be
    split incorrectly by the security counter."""

    def test_expires_comma_is_not_a_cookie_boundary(self):
        from analyzers.security_privacy_analyzer import cookie_security_counters

        # Two cookies, both with expires headers containing commas.
        header = (
            "sessionid=abc123; expires=Wed, 01 Jan 2026 12:00:00 GMT; Path=/; Secure; HttpOnly; SameSite=Lax, "
            "trackingid=xyz789; expires=Thu, 02 Feb 2026 13:00:00 GMT; Path=/"
        )
        counters = cookie_security_counters([header], is_https=True)
        # Exactly 2 cookies, not 4 (which is what the old regex produced).
        self.assertEqual(counters["total"], 2)
        # First cookie has all flags; second is missing Secure / HttpOnly / SameSite.
        self.assertEqual(counters["secure_missing"], 1)
        self.assertEqual(counters["samesite_missing"], 1)


class Stage43CrawlerRedirectMethodTest(unittest.TestCase):
    """Fix 4+5: 302/303 must demote POST to GET; intermediate streamed
    responses must be closed."""

    def test_post_demoted_to_get_on_302(self):
        from core.crawler_engine import safe_request

        recorded_methods: list[str] = []

        def fake_request(method, url, timeout=None, allow_redirects=False, stream=False, **kwargs):
            recorded_methods.append(method)
            response = MagicMock()
            response.headers = {"Location": "https://example.com/final"} if method == "POST" else {}
            response.status_code = 302 if method == "POST" else 200
            # MagicMock.is_redirect must be a real bool, not a MagicMock.
            response.is_redirect = method == "POST"
            response.close = MagicMock()
            return response

        session = MagicMock()
        session.request = fake_request

        safe_request(
            session, "POST", "https://example.com/submit",
            is_safe_target=lambda u: (True, ""),
            allow_redirects=True,
            stream=True,
            timeout=5,
            data={"x": "y"},
        )
        self.assertEqual(recorded_methods, ["POST", "GET"], f"got {recorded_methods}")


class Stage43ProductionStageDynamicTest(unittest.TestCase):
    """Fix 6: production_security_status.stage must reflect the running
    app version instead of a stale hardcoded literal."""

    def test_stage_label_comes_from_app_version(self):
        from pathlib import Path
        from ops.production_hardening import production_security_status

        result = production_security_status(Path("."), app=None, app_version="5.43.0-stage-43-quality-pass")
        self.assertEqual(result["stage"], "5.43.0-stage-43-quality-pass")
        # Old hardcoded value must not come back.
        self.assertNotEqual(result["stage"], "stage27-local-fonts-offline-assets")


class Stage43ScoreFormulaTest(unittest.TestCase):
    """Fix 9: score must keep moving when issues are added past the old
    cap, and score_version must be exposed."""

    def _score(self, errors, warnings=0, notices=0):
        from web_app import AuditWorker
        from core.audit_models import IssueGroup
        worker = AuditWorker.__new__(AuditWorker)
        groups = (
            [IssueGroup("e", "error", "SEO", "On-Page", "t", "w", "f", 1, [], [{}]) for _ in range(errors)]
            + [IssueGroup("w", "warning", "SEO", "On-Page", "t", "w", "f", 1, [], [{}]) for _ in range(warnings)]
            + [IssueGroup("n", "notice", "SEO", "On-Page", "t", "w", "f", 1, [], [{}]) for _ in range(notices)]
        )
        return worker._score(groups, [], total_pages=10)

    def test_score_keeps_moving_past_old_cap(self):
        s7 = self._score(errors=7)["health_score"]
        s50 = self._score(errors=50)["health_score"]
        # The previous formula returned identical scores here. The new
        # log1p curve must produce a lower score for 50 errors.
        self.assertLess(s50, s7, f"score did not decrease: 7 errors={s7}, 50 errors={s50}")

    def test_score_version_is_exposed(self):
        report = self._score(errors=1)
        self.assertIn("score_version", report)
        self.assertTrue(report["score_version"].startswith("v"))


class Stage43PyprojectTest(unittest.TestCase):
    """Stage 43 also ships pyproject.toml with python_requires>=3.10."""

    def test_pyproject_declares_python_requirement(self):
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / "pyproject.toml"
        self.assertTrue(path.exists(), "pyproject.toml missing")
        text = path.read_text(encoding="utf-8")
        self.assertIn('requires-python = ">=3.10"', text)


if __name__ == "__main__":
    unittest.main()
