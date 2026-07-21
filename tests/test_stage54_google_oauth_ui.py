from __future__ import annotations
from pathlib import Path
import unittest
from core.edition_policy import enforce_payload
ROOT=Path(__file__).resolve().parents[1]
class CoreNoGoogleIntegrationTest(unittest.TestCase):
    def test_google_ui_and_routes_are_not_exposed(self):
        html=(ROOT/'templates/index.html').read_text(encoding='utf-8')
        self.assertNotIn('id="gscToken"',html)
        import web_app
        rules={str(r.rule) for r in web_app.app.url_map.iter_rules()}
        self.assertNotIn('/api/google/oauth/token-status',rules)
        self.assertNotIn('/api/google/oauth/start',rules)
    def test_core_policy_discards_google_credentials(self):
        data=enforce_payload({'gsc_access_token':'secret','gsc_site_url':'sc-domain:test','ga4_access_token':'secret','analytics_mode':'ga4'})
        self.assertEqual(data.get('gsc_access_token'),'')
        self.assertEqual(data.get('ga4_access_token'),'')
        self.assertEqual(data.get('analytics_mode'),'off')
    def test_integration_helpers_can_remain_internal_without_route(self):
        from services import integration_services
        self.assertTrue(callable(getattr(integration_services,'refresh_google_token',None)))
if __name__=='__main__':unittest.main()
