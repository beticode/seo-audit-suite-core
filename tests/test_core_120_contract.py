from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]

def test_flat_top_navigation_and_audit_ids_exist():
    html=(ROOT/'templates/index.html').read_text(encoding='utf-8')
    for marker in ['core-top-shell','core-topnav','audit-launch','urlInput','maxPages','scopeMode','crawlMode','startBtn','dashboardContent','siteIndexContent']:
        assert marker in html
    assert 'data-page="pagespeed"' not in html
    assert 'Render ve PSI' not in html
    assert 'AI ve LLM' not in html

def test_start_audit_uses_null_safe_input_helpers():
    js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
    assert 'function uiValue' in js
    block=js[js.index('function startAudit'):js.index('function integrationPayload')]
    assert "uiValue('urlInput')" in block
    assert "document.getElementById('llmKey').value" not in block

def test_inaccessible_target_short_circuits_extra_fetches():
    worker=(ROOT/'core/audit_worker.py').read_text(encoding='utf-8')
    assert 'Başlangıç URL erişilemedi; ek robots/sitemap istekleri atlandı.' in worker

def test_version_is_120():
    settings=(ROOT/'core/app_settings.py').read_text(encoding='utf-8')
    assert '1.3.2-core-policy-v3.1' in settings
