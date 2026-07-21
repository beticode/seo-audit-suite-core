from pathlib import Path

from core.audit_config import AuditConfig
from core.audit_models import IssueGroup
from core.audit_worker import AuditWorker


def _issue(code, severity, count=1):
    return IssueGroup(code=code, title=code, category="General", section="Indexing", severity=severity, count=count, columns=[], rows=[], why_it_matters="test", how_to_fix="test")


def test_family_score_does_not_zero_from_one_repeated_template_problem():
    worker = AuditWorker(AuditConfig(start_url="https://example.com/"))
    report = worker._score([
        _issue("broken_internal_links", "error", 120),
        _issue("canonical_target_noindex", "error", 20),
        _issue("redirect_chains", "warning", 30),
        _issue("client_error_pages", "warning", 15),
        _issue("sitemap_redirects", "warning", 10),
    ], [], 50)
    technical = report["scorecards"]["technical_seo"]
    assert 20 <= technical["score"] < 80
    assert technical["penalty_model"] == "capped_group_prevalence_v1"
    assert report["score_version"] == "v3.1-capped-four-score-policy"


def test_cli_registration_uses_same_module_starter():
    source = Path(__file__).resolve().parents[1].joinpath("web_app.py").read_text(encoding="utf-8")
    assert "start_audit_job_from_payload=lambda payload: _start_audit_job_from_payload(payload)" in source


def test_semantic_color_rules_are_not_forced_to_measurement():
    source = Path(__file__).resolve().parents[1].joinpath("static/assets/app.bundle.js").read_text(encoding="utf-8")
    assert "label:'Uygun'" in source
    assert "valueBadgeObj(p.title_length||0,t.status,t.label,t.tip)" in source
    assert "valueBadgeObj(p.meta_description_length||0,m.status,m.label,m.tip)" in source
