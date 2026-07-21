from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "static" / "assets" / "app.bundle.js").read_text(encoding="utf-8")


def test_repetition_reasons_are_normalized_before_rendering():
    assert "function textList(value" in JS
    assert "textList(p.repetition_reasons)" in JS
    assert "(p.repetition_reasons||[]).join" not in JS


def test_live_logs_accept_array_or_multiline_string():
    assert "function logRows(value" in JS
    assert "logRows(d.logs).map" in JS
