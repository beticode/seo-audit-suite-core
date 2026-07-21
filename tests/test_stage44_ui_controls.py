from __future__ import annotations
from pathlib import Path
import re, unittest
from core.edition_policy import ALLOWED_CONTROL_CODES
ROOT=Path(__file__).resolve().parents[1]

class CoreFlatUiControlsTest(unittest.TestCase):
    def test_flat_ui_has_top_navigation_and_compact_audit_form(self):
        html=(ROOT/'templates/index.html').read_text(encoding='utf-8')
        for token in ('class="main-tabs core-topnav"','data-page="siteindex"','id="auditLaunch"','id="urlInput"','id="coreAuditProfile"','id="scopeMode"','id="maxPages"'):
            self.assertIn(token,html)
        self.assertNotIn('depth-and-readiness.js',html)
        self.assertNotIn('id="llmKey"',html)
        self.assertNotIn('id="gscToken"',html)
        self.assertNotIn('id="renderMode"',html)

    def test_start_payload_is_null_safe_and_core_policy_is_enforced(self):
        js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
        policy=(ROOT/'core/edition_policy.py').read_text(encoding='utf-8')
        for token in ('function uiValue','function uiInt','function uiChecked','function applyCoreAuditProfile','function syncScopeUi'):
            self.assertIn(token,js)
        self.assertIn("selectedScopeMode==='single' ? 1",js)
        for disabled in ('render_mode','psi_key','gsc_access_token','llm_mode','authority_serp_mode'):
            self.assertIn(disabled,policy)

    def test_offline_registry_matches_core_allowlist(self):
        registry=(ROOT/'static/assets/modules/control-registry.js').read_text(encoding='utf-8')
        js_codes=set(re.findall(r'"code"\s*:\s*"([^"]+)"',registry))
        self.assertEqual(js_codes,set(ALLOWED_CONTROL_CODES))
        self.assertEqual(len(js_codes),103)

if __name__=='__main__': unittest.main()
