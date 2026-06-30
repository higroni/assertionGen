#!/usr/bin/env python3
"""Decision policy for routing rule/verifier findings to final conflict status."""

from __future__ import annotations

from typing import Any


AUTO_FINAL_RULES = {
    "POLARITY_PERMISSION_PROHIBITION_001",
    "POLARITY_OBLIGATION_PROHIBITION_001",
    "COMPETENCE_TRANSFER_001",
    "EXCEPTION_REMOVED_001",
    "CONDITION_REMOVED_001",
    "DEFINITION_CHANGED_001",
    "DEADLINE_CONFLICT_001",
    "SANCTION_CHANGED_001",
    "NORM_SUBJECT_CHANGED_001",
    "MATERIAL_TEXT_CHANGED_001",
}

ALWAYS_VERIFY_RULES: set[str] = {
    "SANCTION_CHANGED_001",
}

VERIFY_BELOW_APPLICABILITY_SCORE = {
    "DEFINITION_CHANGED_001": 0.65,
    "DEADLINE_CONFLICT_001": 0.65,
}

MIN_VERIFIER_FINAL_APPLICABILITY_SCORE = 0.7


def applicability_score(rule_result: dict[str, Any]) -> float:
    applicability = rule_result.get("applicability") if isinstance(rule_result.get("applicability"), dict) else {}
    try:
        return float(applicability.get("score") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def has_blocking_applicability(rule_result: dict[str, Any]) -> bool:
    applicability = rule_result.get("applicability") if isinstance(rule_result.get("applicability"), dict) else {}
    return bool(applicability.get("blocking_differences"))


def route_rule_result(rule_result: dict[str, Any], auto_accepted: bool) -> dict[str, Any]:
    """Route a possible-conflict rule result before LLM verification."""
    if rule_result.get("preliminary_verdict") != "possible_conflict":
        return {"route": "ignore", "reason": "rule_not_possible_conflict"}
    if has_blocking_applicability(rule_result):
        return {"route": "no_conflict", "reason": "blocking_applicability_difference"}

    rule_id = str(rule_result.get("rule_id") or "")
    if rule_id in ALWAYS_VERIFY_RULES:
        return {"route": "verify", "reason": "rule_requires_verifier"}

    min_score = VERIFY_BELOW_APPLICABILITY_SCORE.get(rule_id)
    if min_score is not None and applicability_score(rule_result) < min_score:
        return {"route": "verify", "reason": f"applicability_score_below_{min_score}"}

    if auto_accepted and rule_id in AUTO_FINAL_RULES:
        return {"route": "auto_final", "reason": "high_precision_rule_auto_accepted"}

    if auto_accepted and rule_id not in AUTO_FINAL_RULES:
        return {"route": "verify", "reason": "auto_rule_not_in_auto_final_allowlist"}

    return {"route": "verify", "reason": "candidate_requires_verifier"}


def final_accepts_verifier_conflict(rule_result: dict[str, Any], verifier_result: dict[str, Any]) -> dict[str, Any]:
    """Apply deterministic post-verifier gate for final automatic conflict."""
    if str(verifier_result.get("verdict") or "").lower() != "conflict":
        return {"final_status": "no_final_conflict", "reason": "verifier_did_not_return_conflict"}
    if has_blocking_applicability(rule_result):
        return {"final_status": "no_final_conflict", "reason": "blocking_applicability_difference"}
    score = applicability_score(rule_result)
    if score < MIN_VERIFIER_FINAL_APPLICABILITY_SCORE:
        return {
            "final_status": "uncertain",
            "reason": f"applicability_score_below_{MIN_VERIFIER_FINAL_APPLICABILITY_SCORE}",
        }
    return {"final_status": "conflict", "reason": "verifier_conflict_passed_final_gate"}
