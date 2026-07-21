from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

def test_start_audit_uses_safe_field_helpers():
    js = (ROOT / "static/assets/app.bundle.js").read_text(encoding="utf-8")
    block = js[js.index("function startAudit(){"):js.index("function integrationPayload(provider){")]
    assert "uiValue('renderMode','off')" in block
    assert "document.getElementById('renderMode').value" not in block
    assert "if(!d.job_id)" in block

def test_core_does_not_request_google_status_without_controls():
    js = (ROOT / "static/assets/app.bundle.js").read_text(encoding="utf-8")
    assert "edition==='core'" in js or "if(!document.getElementById('gscToken'))" in js

def test_http_exception_passthrough_present():
    web = (ROOT / "web_app.py").read_text(encoding="utf-8")
    assert "isinstance(exc, HTTPException)" in web
