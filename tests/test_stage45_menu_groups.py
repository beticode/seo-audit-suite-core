from __future__ import annotations
from pathlib import Path
import re, unittest
ROOT=Path(__file__).resolve().parents[1]

class CoreTopNavigationTest(unittest.TestCase):
    def setUp(self):
        self.html=(ROOT/'templates/index.html').read_text(encoding='utf-8')
        self.js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
        self.css=(ROOT/'static/assets/app.bundle.css').read_text(encoding='utf-8')

    def test_top_navigation_primary_pages(self):
        nav=self.html.split('<nav class="main-tabs core-topnav"',1)[1].split('</nav>',1)[0]
        pages=re.findall(r'data-page="([^"]+)"',nav)
        self.assertEqual(pages,['dashboard','actions','findings','pages','report','projects','batch','siteindex','indexnow','settings','help'])

    def test_enterprise_pages_are_not_visible_navigation(self):
        nav=self.html.split('<nav class="main-tabs core-topnav"',1)[1].split('</nav>',1)[0]
        for page in ('pagespeed','desktop','exe','shell','production','assets','offline','uibudget','lazy','uistate','tableviews','tableexport','tablepresets','presetlibrary'):
            self.assertNotIn(f'data-page="{page}"',nav)

    def test_dynamic_titles_and_topnav_are_wired(self):
        self.assertIn('workspaceTitle',self.js)
        self.assertIn('data-page="siteindex"',self.html)
        self.assertIn('.core-topnav .tab.active',self.css)
        self.assertNotIn('class="core-sidebar"',self.html)

if __name__=='__main__': unittest.main()
