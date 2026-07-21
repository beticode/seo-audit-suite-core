from __future__ import annotations

from typing import Any, Optional

from core.audit_models import IssueGroup
from core.control_policy import policy_for_control


def build_issue_group(
    code: str,
    severity: str,
    category: str,
    section: str,
    title: str,
    why: str,
    fix: str,
    columns: list[str],
    rows: list[dict[str, Any]],
    sample_value: str = "",
) -> Optional[IssueGroup]:
    """Create an IssueGroup only when there are affected rows.

    Keeping this in a small module makes issue generation reusable from tests,
    report builders, and future crawler/worker modules without importing Flask.
    """
    if not rows:
        return None
    policy = policy_for_control(
        code, category=category, section=section, title=title, legacy_severity=severity
    )
    if not policy.get("active", True):
        return None
    effective_title = str(policy.get("title") or title)
    effective_fix = str(policy.get("action") or fix)
    return IssueGroup(
        code=code,
        severity=str(policy.get("severity") or severity),
        category=category,
        section=section,
        title=effective_title,
        why_it_matters=why,
        how_to_fix=effective_fix,
        count=len(rows),
        columns=columns,
        rows=rows,
        sample_value=sample_value,
        result_type=str(policy.get("result_type") or "information"),
        revised_severity=str(policy.get("revised_severity") or "information"),
        score_family=str(policy.get("score_family") or "technical_seo"),
        score_weight=float(policy.get("score_weight") or 0.0),
        evidence_type=str(policy.get("evidence_type") or "deterministic"),
        policy_action=effective_fix,
    )
