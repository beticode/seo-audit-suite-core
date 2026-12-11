from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NavigationTest(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "templates/index.html").read_text(encoding="utf-8")
        self.bundle = (ROOT / "static/assets/app.bundle.js").read_text(encoding="utf-8")
        self.js = (ROOT / "static/assets/modules/charts.js").read_text(encoding="utf-8")
        self.css = (ROOT / "static/assets/modules/charts.css").read_text(encoding="utf-8")
        self.nav = self.html.split('<nav class="main-tabs core-topnav"', 1)[1].split("</nav>", 1)[0]

    def test_task_first_order(self):
        pages = re.findall(r'data-page="([^"]+)"', self.nav)
        self.assertEqual(pages[:4], ["dashboard", "actions", "findings", "pages"])
        self.assertIn("report", pages)
        tools = self.nav.split('class="nav-tools"', 1)[1].split("</details>", 1)[0]
        for page in ("projects", "batch", "siteindex", "indexnow"):
            self.assertIn(f'data-page="{page}"', tools)
        self.assertIn('data-page="settings"', self.nav)
        self.assertIn('data-page="help"', self.nav)

    def test_sections_and_containers(self):
        for token in ('<section id="actions" class="page">', '<section id="findings" class="page">', '<section id="pages" class="page">',
                      'id="findingsSubtabs"', 'id="issueListContent"', 'id="auditContent"', 'id="seoContent"', 'id="pagesViews"',
                      'id="reportSubtabs"', 'id="trendContent"', 'id="recentContent"', 'id="actionsContent"'):
            self.assertIn(token, self.html)
        for gone in ('<section id="audit"', '<section id="seo"', '<section id="recent"', '<section id="charts"'):
            self.assertNotIn(gone, self.html)
        self.assertNotIn("charts.js", self.html)

    def test_bundle_wiring(self):
        for token in ("function renderFindings()", "function renderActions()", "function renderPagesPage()", "function renderReportPage()",
                      "function renderIssueList()", "function goTo(t)", "action==='findings-subtab'", "action==='report-subtab'",
                      "if(id==='audit'||id==='seo') id='findings';", "state.data = d.data;", "has-report", "function colLabel(c)"):
            self.assertIn(token, self.bundle)
        visible = [l for l in self.bundle.split("\n") if not l.lstrip().startswith("//")]
        self.assertFalse(any(re.search(r"Stage \d+", l) for l in visible))

    def test_views_module(self):
        self.assertNotRegex(self.js, r"style\s*=")
        self.assertIsNone(re.search(r"https?://", self.js))
        self.assertIsNone(re.search(r"https?://|@import", self.css))
        for view in ("overview", "findings", "pages:pagesView", "performance", "trend", "trust", "actions"):
            self.assertIn(view, self.js.split("const VIEWS = {", 1)[1].split("}", 1)[0])
        self.assertIn("export async function render", self.js)
        for prefix in ("cw", "ch", "cl"):
            self.assertIn(f".{prefix}-100{{", self.css)

    def test_lazy_manifest_definition(self):
        from frontend.frontend_lazy_modules import MODULE_DEFINITIONS
        ids = {m["id"]: m for m in MODULE_DEFINITIONS}
        self.assertIn("charts", ids)
        self.assertIn("charts-css", ids)


if __name__ == "__main__":
    unittest.main()
