from __future__ import annotations
from pathlib import Path
import re, unittest
ROOT=Path(__file__).resolve().parents[1]
class CoreRecentReportsUITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html=(ROOT/'templates/index.html').read_text(encoding='utf-8')
        cls.js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
    def test_recent_page_is_visible_in_top_navigation(self):
        nav=self.html.split('<nav class="main-tabs core-topnav"',1)[1].split('</nav>',1)[0]
        self.assertIn('data-page="recent"',nav); self.assertIn('Geçmiş',nav)
    def test_recent_content_and_api_wiring(self):
        self.assertIn('id="recentContent"',self.html)
        self.assertIn('function renderRecentReports',self.js)
        self.assertIn('/api/jobs?limit=20',self.js)
        self.assertIn('data-action="recent-open"',self.js)
        self.assertIn('function openPersistedReport',self.js)
        self.assertRegex(self.js,r"/api/status/'\s*\+\s*encodeURIComponent\(jobId\)")
if __name__=='__main__':unittest.main()
