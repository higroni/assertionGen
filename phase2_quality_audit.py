#!/usr/bin/env python3
"""Phase 2 corpus quality audit.

This script turns the final validation report into actionable work queues:
schema/type defects, generic institutions, mojibake cases, conditional mismatches,
and normalization targets. It does not modify assertion JSON files.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import generate_assertions as generator
import validate_assertions as validator


DEFAULT_AUDIT_JSON = Path("phase2_quality_audit.json")
DEFAULT_AUDIT_MD = Path("PHASE2_QUALITY_AUDIT.md")
DEFAULT_GENERIC_INSTITUTIONS = Path("phase2_generic_institutions.json")
DEFAULT_SCHEMA_ISSUES = Path("phase2_schema_issues.json")
DEFAULT_MOJIBAKE = Path("phase2_mojibake.json")
DEFAULT_DISCRETE_VALUES = Path("phase2_discrete_values.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create actionable Phase 2 quality audit artifacts.")
    parser.add_argument("--target-root", type=Path, default=generator.DEFAULT_TARGET_ROOT)
    parser.add_argument("--audit-json", type=Path, default=DEFAULT_AUDIT_JSON)
    parser.add_argument("--audit-md", type=Path, default=DEFAULT_AUDIT_MD)
    parser.add_argument("--generic-institutions-json", type=Path, default=DEFAULT_GENERIC_INSTITUTIONS)
    parser.add_argument("--schema-issues-json", type=Path, default=DEFAULT_SCHEMA_ISSUES)
    parser.add_argument("--mojibake-json", type=Path, default=DEFAULT_MOJIBAKE)
    parser.add_argument("--discrete-values-json", type=Path, default=DEFAULT_DISCRETE_VALUES)
    parser.add_argument("--sample-limit", type=int, default=500)
    parser.add_argument("--top-values", type=int, default=100)
    return parser.parse_args()


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def top_folder(path: Path, root: Path) -> str:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return ""
    return rel.parts[0] if rel.parts else ""


def assertion_ref(path: Path, assertion: dict[str, Any], message: str = "") -> dict[str, Any]:
    return {
        "path": str(path),
        "assertion_id": assertion.get("id", ""),
        "doc_id": assertion.get("doc_id", ""),
        "article_num": assertion.get("article_num", ""),
        "message": message,
        "source_text": str(assertion.get("source_text", ""))[:600],
    }


def counter_items(counter: Counter[Any], limit: int | None = None) -> list[dict[str, Any]]:
    return [{"value": value, "count": count} for value, count in counter.most_common(limit)]


def append_sample(samples: list[dict[str, Any]], item: dict[str, Any], limit: int) -> None:
    if len(samples) < limit:
        samples.append(item)


def check_missing_and_types(path: Path, assertion: dict[str, Any], sample_limit: int) -> tuple[list[dict[str, Any]], Counter[str]]:
    issues: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    for field in validator.REQUIRED_TOP_LEVEL:
        if field not in assertion:
            counts[f"missing:{field}"] += 1
            append_sample(issues, assertion_ref(path, assertion, f"Missing top-level field: {field}"), sample_limit)

    for parent, children in validator.REQUIRED_NESTED.items():
        value = assertion.get(parent)
        if not isinstance(value, dict):
            counts[f"type:{parent}"] += 1
            append_sample(issues, assertion_ref(path, assertion, f"{parent} should be an object"), sample_limit)
            continue
        for child in children:
            if child not in value:
                dotted = f"{parent}.{child}"
                counts[f"missing:{dotted}"] += 1
                append_sample(issues, assertion_ref(path, assertion, f"Missing nested field: {dotted}"), sample_limit)

    for field in validator.LIST_FIELDS:
        value = validator.get_path(assertion, field)
        if value is not None and not isinstance(value, list):
            counts[f"type:{field}"] += 1
            append_sample(issues, assertion_ref(path, assertion, f"{field} should be a list"), sample_limit)

    for field in ("action.negation", "conditional.is_conditional", "sanction.exists"):
        value = validator.get_path(assertion, field)
        if value is not None and not isinstance(value, bool):
            counts[f"type:{field}"] += 1
            append_sample(issues, assertion_ref(path, assertion, f"{field} should be boolean"), sample_limit)

    return issues, counts


def audit(args: argparse.Namespace) -> dict[str, Any]:
    root = args.target_root.resolve()
    files = 0
    assertions = 0
    invalid_files: list[dict[str, str]] = []
    by_top: dict[str, Counter[str]] = defaultdict(Counter)
    empty_fields: Counter[str] = Counter()
    discrete_values: dict[str, Counter[Any]] = defaultdict(Counter)
    unknown_discrete: dict[str, Counter[Any]] = defaultdict(Counter)
    normalization_values: dict[str, Counter[str]] = defaultdict(Counter)
    generic_institutions: list[dict[str, Any]] = []
    generic_counts: Counter[str] = Counter()
    schema_issue_samples: list[dict[str, Any]] = []
    schema_issue_counts: Counter[str] = Counter()
    mojibake_samples: list[dict[str, Any]] = []
    conditional_samples: list[dict[str, Any]] = []
    sanction_samples: list[dict[str, Any]] = []

    for path in sorted(root.rglob("*.json")):
        files += 1
        folder = top_folder(path, root)
        by_top[folder]["files"] += 1
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            invalid_files.append({"path": str(path), "error": str(exc)})
            continue
        if not isinstance(data, list):
            invalid_files.append({"path": str(path), "error": "JSON root is not a list"})
            continue

        for assertion in data:
            if not isinstance(assertion, dict):
                schema_issue_counts["type:assertion"] += 1
                continue
            assertions += 1
            by_top[folder]["assertions"] += 1

            schema_samples, schema_counts = check_missing_and_types(path, assertion, args.sample_limit)
            schema_issue_counts.update(schema_counts)
            for sample in schema_samples:
                append_sample(schema_issue_samples, sample, args.sample_limit)

            for field in validator.REQUIRED_TOP_LEVEL:
                if field in assertion and validator.is_empty(assertion[field]):
                    empty_fields[field] += 1
            for parent, children in validator.REQUIRED_NESTED.items():
                value = assertion.get(parent)
                if isinstance(value, dict):
                    for child in children:
                        if child in value and validator.is_empty(value[child]):
                            empty_fields[f"{parent}.{child}"] += 1

            for field, allowed in validator.DISCRETE_FIELDS.items():
                value = validator.get_path(assertion, field)
                if isinstance(value, str) and field in {"norm_polarity", "sanction.type"}:
                    normalized_value: Any = validator.normalize_token(value)
                elif isinstance(value, str):
                    normalized_value = value.strip()
                else:
                    normalized_value = value
                discrete_values[field][normalized_value] += 1
                if normalized_value not in allowed:
                    unknown_discrete[field][normalized_value] += 1

            for field in validator.NORMALIZATION_FIELDS:
                for value in validator.iter_values(validator.get_path(assertion, field)):
                    normalization_values[field][value] += 1

            for institution in validator.iter_values(validator.get_path(assertion, "scope.institutions")):
                if validator.is_generic_institution(institution):
                    generic_counts[institution] += 1
                    append_sample(
                        generic_institutions,
                        assertion_ref(path, assertion, f"Generic institution: {institution}"),
                        args.sample_limit,
                    )

            conditional = assertion.get("conditional") if isinstance(assertion.get("conditional"), dict) else {}
            conditions = assertion.get("conditions")
            if conditional.get("is_conditional") and isinstance(conditions, list) and not conditions:
                append_sample(
                    conditional_samples,
                    assertion_ref(path, assertion, "conditional.is_conditional=true but conditions=[]"),
                    args.sample_limit,
                )

            sanction = assertion.get("sanction") if isinstance(assertion.get("sanction"), dict) else {}
            if sanction.get("exists") and not sanction.get("text"):
                append_sample(
                    sanction_samples,
                    assertion_ref(path, assertion, "sanction.exists=true but sanction.text is empty"),
                    args.sample_limit,
                )

            if validator.text_has_mojibake(assertion):
                append_sample(mojibake_samples, assertion_ref(path, assertion, "Possible mojibake"), args.sample_limit)

    audit_data = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "target_root": str(root),
        "summary": {
            "files": files,
            "assertions": assertions,
            "invalid_files": len(invalid_files),
            "schema_issue_count": sum(schema_issue_counts.values()),
            "generic_institution_count": sum(generic_counts.values()),
            "mojibake_sample_count": len(mojibake_samples),
            "conditional_without_conditions_sample_count": len(conditional_samples),
            "sanction_without_text_sample_count": len(sanction_samples),
        },
        "by_top_folder": {folder: dict(counts) for folder, counts in sorted(by_top.items())},
        "invalid_files": invalid_files,
        "empty_fields": counter_items(empty_fields, args.top_values),
        "schema_issue_counts": counter_items(schema_issue_counts, args.top_values),
        "generic_institution_counts": counter_items(generic_counts, args.top_values),
        "unknown_discrete_values": {
            field: counter_items(counter, args.top_values)
            for field, counter in sorted(unknown_discrete.items())
            if counter
        },
        "discrete_values": {
            field: counter_items(counter, args.top_values)
            for field, counter in sorted(discrete_values.items())
        },
        "normalization_top_values": {
            field: counter_items(counter, args.top_values)
            for field, counter in sorted(normalization_values.items())
        },
        "next_phase_priority": [
            "Normalize action.action_type, action.modality, norm_polarity, hierarchy_level, subject.entity_type, sanction.type.",
            "Resolve generic institutions using ministries_dictionary and later institutions_dictionary.",
            "Patch schema shape problems: object as string/missing object.normalized/type mismatches.",
            "Fix or regenerate possible mojibake cases.",
            "Patch conditional_without_conditions by copying conditional.condition_text into conditions when safe.",
        ],
    }

    write_json(args.audit_json, audit_data)
    write_json(args.generic_institutions_json, {"counts": counter_items(generic_counts), "samples": generic_institutions})
    write_json(args.schema_issues_json, {"counts": counter_items(schema_issue_counts), "samples": schema_issue_samples})
    write_json(args.mojibake_json, {"samples": mojibake_samples})
    write_json(
        args.discrete_values_json,
        {
            "unknown_discrete_values": audit_data["unknown_discrete_values"],
            "discrete_values": audit_data["discrete_values"],
            "normalization_top_values": audit_data["normalization_top_values"],
        },
    )
    write_markdown(args.audit_md, audit_data)
    return audit_data


def md_table(rows: list[list[Any]], headers: list[str]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(cell).replace("|", "\\|").replace("\n", " ") for cell in row) + " |")
    return "\n".join(out)


def write_markdown(path: Path, data: dict[str, Any]) -> None:
    summary = data["summary"]
    lines = [
        "# Phase 2 Quality Audit",
        "",
        f"Generated: `{data['generated_at']}`",
        f"Target root: `{data['target_root']}`",
        "",
        "## Summary",
        "",
        md_table(
            [
                ["Files", summary["files"]],
                ["Assertions", summary["assertions"]],
                ["Invalid files", summary["invalid_files"]],
                ["Schema issue count", summary["schema_issue_count"]],
                ["Generic institution count", summary["generic_institution_count"]],
                ["Mojibake samples", summary["mojibake_sample_count"]],
            ],
            ["Metric", "Value"],
        ),
        "",
        "## Top Schema Issues",
        "",
        md_table([[x["value"], x["count"]] for x in data["schema_issue_counts"][:30]] or [["none", 0]], ["Issue", "Count"]),
        "",
        "## Generic Institutions",
        "",
        md_table([[x["value"], x["count"]] for x in data["generic_institution_counts"][:30]] or [["none", 0]], ["Value", "Count"]),
        "",
        "## Unknown Discrete Values",
        "",
    ]

    for field, values in data["unknown_discrete_values"].items():
        lines.extend(
            [
                f"### {field}",
                "",
                md_table([[x["value"], x["count"]] for x in values[:25]], ["Value", "Count"]),
                "",
            ]
        )

    lines.extend(["## Next Phase Priority", ""])
    for item in data["next_phase_priority"]:
        lines.append(f"- {item}")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    data = audit(args)
    print(
        "Done. "
        f"files={data['summary']['files']}, assertions={data['summary']['assertions']}, "
        f"schema_issues={data['summary']['schema_issue_count']}, "
        f"generic_institutions={data['summary']['generic_institution_count']}",
        flush=True,
    )
    print(f"Audit MD: {args.audit_md}", flush=True)
    print(f"Audit JSON: {args.audit_json}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
