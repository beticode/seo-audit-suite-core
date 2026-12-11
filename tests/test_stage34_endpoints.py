from __future__ import annotations
import unittest
from unittest.mock import patch

class CoreEndpointTests(unittest.TestCase):
    def setUp(self):
        import web_app
        self.web_app=web_app
        web_app.app.config.update(TESTING=True)
        self.client=web_app.app.test_client()

    def test_health_endpoint_returns_core_version(self):
        resp=self.client.get('/api/health')
        self.assertEqual(resp.status_code,200)
        data=resp.get_json()
        self.assertRegex(data['version'],r'^1\.3\.4-core-')

    def test_help_controls_is_core_filtered(self):
        resp=self.client.get('/api/help/controls')
        self.assertEqual(resp.status_code,200)
        data=resp.get_json()
        self.assertGreaterEqual(data.get('group_count',0),8)
        self.assertGreaterEqual(data.get('example_count',0),30)

    def test_audit_invalid_private_url_returns_400(self):
        resp=self.client.post('/api/audit',json={'url':'http://127.0.0.1:1','max_pages':1})
        self.assertEqual(resp.status_code,400)

    def test_audit_valid_payload_starts_job_without_real_crawl(self):
        class DummyWorker: web_status='running'
        with patch.object(self.web_app,'_start_audit_job_from_payload',return_value=('job-test-123',DummyWorker())):
            resp=self.client.post('/api/audit',json={'url':'https://example.com','max_pages':1})
        self.assertEqual(resp.status_code,200)
        self.assertEqual(resp.get_json().get('job_id'),'job-test-123')

    def test_unknown_job_status_returns_404(self):
        resp=self.client.get('/api/status/not-a-real-job')
        self.assertEqual(resp.status_code,404)

if __name__=='__main__': unittest.main()
