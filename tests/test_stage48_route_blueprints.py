from __future__ import annotations
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]

class CoreRouteBlueprintTests(unittest.TestCase):
    def read(self,p): return (ROOT/p).read_text(encoding='utf-8')
    def test_required_core_blueprints_keep_public_urls(self):
        expected={
          'routes/audit_job_routes.py':['@bp.post("/api/audit")','@bp.get("/api/status/<job_id>")','@bp.post("/api/stop/<job_id>")'],
          'routes/qa_routes.py':['@bp.get("/api/qa/status")','@bp.post("/api/qa/run")'],
          'routes/recovery_routes.py':['@bp.get("/api/recovery/status")','/api/recovery/support-bundle'],
          'routes/backup_routes.py':['Blueprint("backup_routes"'],
        }
        for path,tokens in expected.items():
            text=self.read(path)
            for token in tokens:self.assertIn(token,text)

    def test_web_app_registers_core_blueprints_and_version(self):
        text=self.read('web_app.py')
        for token in ('create_audit_job_routes','create_qa_routes','create_recovery_routes','create_backup_routes'):
            self.assertIn(token,text)
        self.assertIn('APP_VERSION = "1.3.4-core-policy-v3.1"',self.read('core/app_settings.py'))

    def test_audit_routes_are_not_inline(self):
        text=self.read('web_app.py')
        self.assertNotIn('@app.route("/api/audit"',text)
        self.assertNotIn('@app.route("/api/status/<job_id>"',text)

if __name__=='__main__': unittest.main()
