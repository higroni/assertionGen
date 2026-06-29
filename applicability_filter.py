#!/usr/bin/env python3
"""Deterministic applicability filter for legal assertion pairs.

The filter answers the question that must come before contradiction analysis:
do two norms plausibly apply to the same legal case?
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import validate_assertions as validator


YEAR_SCOPE_RE = re.compile(r"\bza\s+((?:19|20)\d{2})\.?\s+godin[ue]\b", re.IGNORECASE)
BARE_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\.?\s+godin[aeu]\b", re.IGNORECASE)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score applicability between two assertions.")
    parser.add_argument("--left-file", type=Path, required=True)
    parser.add_argument("--left-id", required=True)
    parser.add_argument("--right-file", type=Path, required=True)
    parser.add_argument("--right-id", required=True)
    parser.add_argument("--as-of-date", default="")
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_token(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return validator.normalize_token(value).strip("_")


def list_values(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(x).strip() for x in value if isinstance(x, str) and x.strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def key_set(values: Any) -> set[str]:
    return {normalize_token(v) for v in list_values(values) if normalize_token(v)}


def id_set(values: Any) -> set[str]:
    return {v for v in list_values(values)}


def scalar_key(value: Any) -> str:
    return normalize_token(value) if isinstance(value, str) else ""


def temporal_scope_years(assertion: dict[str, Any]) -> set[str]:
    years: set[str] = set()
    scope = assertion.get("scope") if isinstance(assertion.get("scope"), dict) else {}
    temporal = assertion.get("temporal") if isinstance(assertion.get("temporal"), dict) else {}
    validity = assertion.get("validity") if isinstance(assertion.get("validity"), dict) else {}
    for value in (
        scope.get("time"),
        temporal.get("effective_date"),
        validity.get("temporal_scope_text"),
    ):
        text = str(value or "")
        if not text:
            continue
        if re.fullmatch(r"(?:19|20)\d{2}(?:-\d{2}-\d{2})?", text.strip()):
            years.add(text[:4])
        for match in BARE_YEAR_RE.finditer(text):
            years.add(match.group(1))

    for container_name in ("object",):
        container = assertion.get(container_name) if isinstance(assertion.get(container_name), dict) else {}
        for value in (container.get("text"), container.get("normalized")):
            for match in YEAR_SCOPE_RE.finditer(str(value or "")):
                years.add(match.group(1))
    for match in YEAR_SCOPE_RE.finditer(str(assertion.get("source_text") or "")):
        years.add(match.group(1))
    return years


def valid_on(assertion: dict[str, Any], as_of_date: str) -> bool:
    if not as_of_date:
        return True
    try:
        probe = date.fromisoformat(as_of_date)
    except ValueError:
        return True
    validity = assertion.get("validity") if isinstance(assertion.get("validity"), dict) else {}
    metadata = assertion.get("document_metadata") if isinstance(assertion.get("document_metadata"), dict) else {}
    valid_from = validity.get("valid_from") or metadata.get("valid_from") or ""
    valid_to = validity.get("valid_to") if validity.get("valid_to") is not None else metadata.get("valid_to")
    if isinstance(valid_from, str) and valid_from:
        try:
            if date.fromisoformat(valid_from) > probe:
                return False
        except ValueError:
            pass
    if isinstance(valid_to, str) and valid_to:
        try:
            if date.fromisoformat(valid_to) <= probe:
                return False
        except ValueError:
            pass
    return True


def compare_sets(
    left: set[str],
    right: set[str],
    dimension: str,
    matched: list[str],
    blocking: list[dict[str, Any]],
    uncertain: list[str],
    *,
    hard_block: bool = True,
) -> float:
    if not left or not right:
        uncertain.append(dimension)
        return 0.4
    if left & right:
        matched.append(dimension)
        return 1.0
    if hard_block:
        blocking.append({"dimension": dimension, "left": sorted(left), "right": sorted(right)})
        return 0.0
    uncertain.append(dimension)
    return 0.35


def has_specific_exception(assertion: dict[str, Any]) -> bool:
    exceptions = assertion.get("exceptions")
    return isinstance(exceptions, list) and any(isinstance(x, str) and x.strip() for x in exceptions)


def has_specific_condition(assertion: dict[str, Any]) -> bool:
    conditions = assertion.get("conditions")
    return isinstance(conditions, list) and any(isinstance(x, str) and x.strip() for x in conditions)


def is_competence_norm(assertion: dict[str, Any]) -> bool:
    action = assertion.get("action") if isinstance(assertion.get("action"), dict) else {}
    values = {
        str(assertion.get("norm_polarity") or "").strip().lower(),
        str(action.get("action_type") or "").strip().lower(),
    }
    return "competence" in values


def applicability_verdict(left: dict[str, Any], right: dict[str, Any], as_of_date: str = "") -> dict[str, Any]:
    matched: list[str] = []
    blocking: list[dict[str, Any]] = []
    uncertain: list[str] = []
    scores: list[float] = []

    if not valid_on(left, as_of_date):
        blocking.append({"dimension": "validity.left", "reason": "left_not_valid_on_as_of_date"})
    if not valid_on(right, as_of_date):
        blocking.append({"dimension": "validity.right", "reason": "right_not_valid_on_as_of_date"})
    if as_of_date and not any(item["dimension"].startswith("validity") for item in blocking):
        matched.append("validity")
        scores.append(1.0)

    left_scope = left.get("scope") if isinstance(left.get("scope"), dict) else {}
    right_scope = right.get("scope") if isinstance(right.get("scope"), dict) else {}
    competence_related = is_competence_norm(left) or is_competence_norm(right)

    scores.append(
        compare_sets(
            id_set(left_scope.get("institution_ids")) or key_set(left_scope.get("institutions")),
            id_set(right_scope.get("institution_ids")) or key_set(right_scope.get("institutions")),
            "institutions",
            matched,
            blocking,
            uncertain,
            hard_block=not competence_related,
        )
    )
    scores.append(
        compare_sets(
            {str(left_scope.get("procedure_id"))} if left_scope.get("procedure_id") else key_set(left_scope.get("procedure")),
            {str(right_scope.get("procedure_id"))} if right_scope.get("procedure_id") else key_set(right_scope.get("procedure")),
            "procedure",
            matched,
            blocking,
            uncertain,
            hard_block=True,
        )
    )
    left_territory = str(left_scope.get("territory_id") or scalar_key(left_scope.get("territory")) or "")
    right_territory = str(right_scope.get("territory_id") or scalar_key(right_scope.get("territory")) or "")
    scores.append(compare_sets({left_territory} if left_territory else set(), {right_territory} if right_territory else set(), "territory", matched, blocking, uncertain, hard_block=True))

    left_years = temporal_scope_years(left)
    right_years = temporal_scope_years(right)
    if left_years and right_years:
        if left_years & right_years:
            matched.append("time")
            scores.append(1.0)
        else:
            blocking.append({"dimension": "temporal_scope.year", "left": sorted(left_years), "right": sorted(right_years)})
            scores.append(0.0)
    elif left_years or right_years:
        uncertain.append("time")
        scores.append(0.45)

    scores.append(
        compare_sets(
            id_set(left.get("legal_area_ids")) or key_set(left.get("legal_areas")),
            id_set(right.get("legal_area_ids")) or key_set(right.get("legal_areas")),
            "legal_area",
            matched,
            blocking,
            uncertain,
            hard_block=False,
        )
    )

    left_subject = left.get("subject") if isinstance(left.get("subject"), dict) else {}
    right_subject = right.get("subject") if isinstance(right.get("subject"), dict) else {}
    left_roles = {str(left_subject.get("legal_role_id"))} if left_subject.get("legal_role_id") else key_set(left_subject.get("legal_role"))
    right_roles = {str(right_subject.get("legal_role_id"))} if right_subject.get("legal_role_id") else key_set(right_subject.get("legal_role"))
    scores.append(compare_sets(left_roles, right_roles, "legal_role", matched, blocking, uncertain, hard_block=False))

    if has_specific_exception(left) != has_specific_exception(right):
        uncertain.append("exceptions")
        scores.append(0.45)
    elif has_specific_exception(left) and has_specific_exception(right):
        matched.append("exceptions_present")
        scores.append(0.7)

    if has_specific_condition(left) != has_specific_condition(right):
        uncertain.append("conditions")
        scores.append(0.45)
    elif has_specific_condition(left) and has_specific_condition(right):
        matched.append("conditions_present")
        scores.append(0.7)

    if blocking:
        same_case = False
    else:
        same_case = bool(set(matched) - {"validity"}) and average(scores) >= 0.55
    return {
        "same_case": same_case,
        "score": round(average(scores), 4),
        "matched_dimensions": sorted(set(matched)),
        "blocking_differences": blocking,
        "uncertain_dimensions": sorted(set(uncertain)),
    }


def average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def find_assertion(path: Path, assertion_id: str) -> dict[str, Any]:
    data = read_json(path)
    if not isinstance(data, list):
        raise SystemExit(f"JSON root is not a list: {path}")
    for item in data:
        if isinstance(item, dict) and item.get("id") == assertion_id:
            return item
    raise SystemExit(f"Assertion id not found in {path}: {assertion_id}")


def main() -> None:
    args = parse_args()
    left = find_assertion(args.left_file, args.left_id)
    right = find_assertion(args.right_file, args.right_id)
    print(json.dumps(applicability_verdict(left, right, args.as_of_date), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
