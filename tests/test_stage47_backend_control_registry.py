from __future__ import annotations
import unittest
from pathlib import Path
from core.edition_policy import ALLOWED_CONTROL_CODES
from frontend.audit_control_registry import CONTROL_AREAS, CONTROL_REGISTRY, build_control_registry_payload, summarize_registry
ROOT=Path(__file__).resolve().parents[1]

class CoreBackendControlRegistryTests(unittest.TestCase):
    def test_backend_registry_is_core_canonical_and_unique(self):
        payload=build_control_registry_payload('1.2.0-test')
        self.assertEqual(payload['source'],'backend')
        self.assertEqual(payload['registry_version'],'v3-core-policy-core')
        self.assertEqual(len(payload['registry']),103)
        codes={x['code'] for x in payload['registry']}
        self.assertEqual(codes,set(ALLOWED_CONTROL_CODES))
        self.assertEqual(len(codes),len(payload['registry']))
        for expected in ('missing_title','missing_schema','https_off','broken_internal_links'):
            self.assertIn(expected,codes)
        for excluded in ('llm_high_trust_risk','gsc_index_not_pass','render_title_changed'):
            self.assertNotIn(excluded,codes)

    def test_area_map_contains_only_core_workflows(self):
        self.assertIn('onpage',CONTROL_AREAS['seo'])
        self.assertIn('internal',CONTROL_AREAS['seo'])
        self.assertIn('indexability',CONTROL_AREAS['audit'])
        self.assertNotIn('sources',CONTROL_AREAS['seo'])
        self.assertNotIn('joomla',CONTROL_AREAS['audit'])

    def test_control_registry_route_and_frontend_backend_first(self):
        routes=(ROOT/'routes/core_routes.py').read_text(encoding='utf-8')
        js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
        self.assertIn('@bp.get("/api/control-registry")',routes)
        self.assertIn("fetch('/api/control-registry')",js)
        self.assertIn('static-fallback',js)

    def test_summary_matches_core_registry_counts(self):
        summary=summarize_registry()
        self.assertEqual(summary['total'],103)
        self.assertEqual(summary['total'],len(CONTROL_REGISTRY))
        self.assertGreater(summary['categories'].get('SEO',0),50)
        self.assertGreater(summary['severities'].get('warning',0),0)

if __name__=='__main__': unittest.main()
