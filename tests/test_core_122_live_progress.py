from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def test_live_progress_ui_and_recent_urls_contract():
    js=(ROOT/'static/assets/app.bundle.js').read_text(encoding='utf-8')
    worker=(ROOT/'core/audit_worker.py').read_text(encoding='utf-8')
    css=(ROOT/'static/assets/app.bundle.css').read_text(encoding='utf-8')
    for token in ('crawlLiveTitle','crawlPercent','crawlProcessed','crawlDiscovered','crawlRecentUrls'):
        assert token in js
    assert 'recent_crawled_urls' in worker
    assert '"recent_urls": list(self.recent_crawled_urls)' in worker
    assert '.crawl-live-panel' in css

def test_compact_metric_and_full_width_contract():
    css=(ROOT/'static/assets/app.bundle.css').read_text(encoding='utf-8')
    assert 'max-width:none!important' in css
    assert 'font-size:1.875rem!important' in css
    assert 'overflow:visible!important' in css
    assert '.legend-card li::marker' in css
