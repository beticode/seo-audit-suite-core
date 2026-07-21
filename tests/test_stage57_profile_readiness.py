from __future__ import annotations
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class CoreProfileReadinessTest(unittest.TestCase):
    def setUp(self):
        self.html=(ROOT/'templates/index.html').read_text(encoding='utf-8')
        self.js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
    def test_local_profile_selector_is_inline_and_external_profile_module_removed(self):
        self.assertIn('id="coreAuditProfile"',self.html)
        for label in ('Hızlı Ön Kontrol','Standart SEO','Derin Yerel Tarama','Özel Ayarlar'):
            self.assertIn(label,self.html)
        self.assertNotIn('depth-and-readiness.js',self.html)
        self.assertNotIn('depth-and-readiness.css',self.html)
    def test_profiles_only_change_core_fields(self):
        self.assertIn('function applyCoreAuditProfile',self.js)
        self.assertIn("quick:{maxPages:'5'",self.js)
        self.assertIn("seo:{maxPages:'100'",self.js)
        self.assertIn("deep:{maxPages:'500'",self.js)
        self.assertNotIn("setField('llmMode'",self.js)
    def test_single_page_ui_forces_one_url(self):
        self.assertIn('function syncScopeUi',self.js)
        self.assertIn("mode==='single'",self.js)
        self.assertIn("selectedScopeMode==='single' ? 1",self.js)
if __name__=='__main__':unittest.main()
