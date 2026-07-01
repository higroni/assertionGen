#!/usr/bin/env python3
"""Validate the reviewed pair-level training corpus."""

from __future__ import annotations

import argparse
import collections
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = [
    "case_id",
    "dataset_id",
    "source_dataset",
    "label",
    "label_strength",
    "review_status",
    "expected_category",
    "expected_conflict_type",
    "proposal_text",
    "existing_text",
    "slot_diffs",
    "anchor",
    "split_group",
    "text_pair_hash",
    "split",
]

ALLOWED_LABELS = {"conflict", "no_conflict"}
ALLOWED_LABEL_STRENGTHS = {"manual_gold", "reviewed_silver", "llm_silver", "weak_negative"}
ALLOWED_REVIEW_STATUSES = {"confirmed", "false_positive"}
MOJIBAKE_MARKERS = ["�", "Ä", "Å", "Ð", "ðŸ", "Ã"]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            rows.append(row)
    return rows


def add_issue(
    issues: list[dict[str, Any]],
    severity: str,
    code: str,
    message: str,
    case_id: str = "",
    split: str = "",
) -> None:
    issues.append(
        {
            "severity": severity,
            "code": code,
            "message": message,
            "case_id": case_id,
            "split": split,
        }
    )


def has_mojibake(text: str) -> bool:
    return any(marker in text for marker in MOJIBAKE_MARKERS)


def nested_get(row: dict[str, Any], parent: str, child: str) -> str:
    value = row.get(parent)
    if not isinstance(value, dict):
        return ""
    child_value = value.get(child)
    return "" if child_value is None else str(child_value).strip()


def validate_rows(rows_by_split: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    all_rows: list[dict[str, Any]] = []
    for split, rows in rows_by_split.items():
        for row in rows:
            row["_loaded_split"] = split
            all_rows.append(row)

    seen_case_ids: dict[str, str] = {}
    seen_hashes: dict[str, str] = {}
    doc_splits: dict[str, set[str]] = collections.defaultdict(set)
    assertion_splits: dict[str, set[str]] = collections.defaultdict(set)

    for row in all_rows:
        case_id = str(row.get("case_id", ""))
        split = str(row.get("_loaded_split", ""))
        for field in REQUIRED_FIELDS:
            if field not in row:
                add_issue(issues, "critical", "missing_field", f"Missing field `{field}`.", case_id, split)

        if row.get("split") != split:
            add_issue(
                issues,
                "critical",
                "split_mismatch",
                f"Row says split `{row.get('split')}` but was loaded from `{split}`.",
                case_id,
                split,
            )

        if case_id in seen_case_ids:
            add_issue(
                issues,
                "critical",
                "duplicate_case_id",
                f"Duplicate case_id first seen in `{seen_case_ids[case_id]}`.",
                case_id,
                split,
            )
        else:
            seen_case_ids[case_id] = split

        text_hash = str(row.get("text_pair_hash", ""))
        if text_hash in seen_hashes:
            add_issue(
                issues,
                "critical",
                "duplicate_text_pair",
                f"Duplicate text_pair_hash first seen in `{seen_hashes[text_hash]}`.",
                case_id,
                split,
            )
        elif text_hash:
            seen_hashes[text_hash] = split

        label = row.get("label")
        if label not in ALLOWED_LABELS:
            add_issue(issues, "critical", "bad_label", f"Unexpected label `{label}`.", case_id, split)
        if row.get("label_strength") not in ALLOWED_LABEL_STRENGTHS:
            add_issue(
                issues,
                "critical",
                "bad_label_strength",
                f"Unexpected label_strength `{row.get('label_strength')}`.",
                case_id,
                split,
            )
        if row.get("review_status") not in ALLOWED_REVIEW_STATUSES:
            add_issue(
                issues,
                "critical",
                "bad_review_status",
                f"Unexpected review_status `{row.get('review_status')}`.",
                case_id,
                split,
            )

        proposal_text = str(row.get("proposal_text") or "")
        existing_text = str(row.get("existing_text") or "")
        if not proposal_text.strip() or not existing_text.strip():
            add_issue(issues, "critical", "empty_text", "Proposal or existing text is empty.", case_id, split)
        if has_mojibake(proposal_text) or has_mojibake(existing_text):
            add_issue(issues, "warning", "possible_mojibake", "Text contains suspicious mojibake marker.", case_id, split)

        category = str(row.get("expected_category") or "").strip()
        conflict_type = str(row.get("expected_conflict_type") or "").strip()
        if label == "conflict":
            if not category:
                add_issue(issues, "critical", "missing_conflict_category", "Conflict row has no category.", case_id, split)
            if not conflict_type or conflict_type == "no_conflict":
                add_issue(issues, "critical", "missing_conflict_type", "Conflict row has no conflict type.", case_id, split)
            if not row.get("slot_diffs"):
                add_issue(issues, "warning", "missing_slot_diffs", "Conflict row has no slot_diffs.", case_id, split)
            if not str(row.get("conflict_explanation") or "").strip():
                add_issue(issues, "warning", "missing_conflict_explanation", "Conflict row has no explanation.", case_id, split)
        if label == "no_conflict":
            if conflict_type != "no_conflict":
                add_issue(
                    issues,
                    "critical",
                    "negative_conflict_type",
                    f"No-conflict row has expected_conflict_type `{conflict_type}`.",
                    case_id,
                    split,
                )
            if not str(row.get("negative_reason") or "").strip():
                add_issue(issues, "warning", "missing_negative_reason", "No-conflict row has no negative_reason.", case_id, split)

        risk_notes = nested_get(row, "quality_flags", "risk_notes")
        if risk_notes and risk_notes != "[]":
            add_issue(issues, "warning", "risk_notes_present", "Row still contains risk_notes.", case_id, split)

        doc_id = nested_get(row, "split_group", "doc_id")
        assertion_uid = nested_get(row, "split_group", "anchor_assertion_uid")
        if doc_id:
            doc_splits[doc_id].add(split)
        if assertion_uid:
            assertion_splits[assertion_uid].add(split)

    for doc_id, splits in doc_splits.items():
        if len(splits) > 1:
            add_issue(
                issues,
                "critical",
                "doc_split_leakage",
                f"Document `{doc_id}` appears in splits {sorted(splits)}.",
            )
    for assertion_uid, splits in assertion_splits.items():
        if len(splits) > 1:
            add_issue(
                issues,
                "critical",
                "anchor_split_leakage",
                f"Anchor `{assertion_uid}` appears in splits {sorted(splits)}.",
            )

    stats = {
        "total_rows": len(all_rows),
        "by_split": {
            split: {
                "rows": len(rows),
                "labels": dict(collections.Counter(row.get("label") for row in rows)),
                "categories": dict(collections.Counter(row.get("expected_category") for row in rows)),
                "sources": dict(collections.Counter(row.get("source_dataset") for row in rows)),
            }
            for split, rows in rows_by_split.items()
        },
        "labels": dict(collections.Counter(row.get("label") for row in all_rows)),
        "categories": dict(collections.Counter(row.get("expected_category") for row in all_rows)),
        "sources": dict(collections.Counter(row.get("source_dataset") for row in all_rows)),
        "unique_docs": len(doc_splits),
        "unique_anchors": len(assertion_splits),
    }
    return {"validated_at": utc_now(), "stats": stats, "issues": issues}


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    issues = report["issues"]
    counts = collections.Counter(issue["severity"] for issue in issues)
    lines = [
        "# Training corpus validation report",
        "",
        f"Validated at: `{report['validated_at']}`",
        "",
        "## Summary",
        "",
        f"- rows: {report['stats']['total_rows']}",
        f"- labels: `{json.dumps(report['stats']['labels'], ensure_ascii=False, sort_keys=True)}`",
        f"- categories: `{json.dumps(report['stats']['categories'], ensure_ascii=False, sort_keys=True)}`",
        f"- sources: `{json.dumps(report['stats']['sources'], ensure_ascii=False, sort_keys=True)}`",
        f"- unique docs: {report['stats']['unique_docs']}",
        f"- unique anchors: {report['stats']['unique_anchors']}",
        f"- critical issues: {counts.get('critical', 0)}",
        f"- warnings: {counts.get('warning', 0)}",
        "",
        "## Splits",
        "",
        "| split | rows | labels | sources |",
        "|---|---:|---|---|",
    ]
    for split, info in report["stats"]["by_split"].items():
        lines.append(
            f"| {split} | {info['rows']} | `{json.dumps(info['labels'], ensure_ascii=False, sort_keys=True)}` | `{json.dumps(info['sources'], ensure_ascii=False, sort_keys=True)}` |"
        )
    if issues:
        lines.extend(["", "## Issues", ""])
        for issue in issues[:200]:
            case_part = f" `{issue['case_id']}`" if issue.get("case_id") else ""
            split_part = f" ({issue['split']})" if issue.get("split") else ""
            lines.append(f"- **{issue['severity']}** `{issue['code']}`{case_part}{split_part}: {issue['message']}")
        if len(issues) > 200:
            lines.append(f"- ... {len(issues) - 200} more issues omitted from markdown; see JSON report.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", default="datasets/legal_conflicts_v1")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dataset_dir = Path(args.dataset_dir)
    final_dir = dataset_dir / "final"
    rows_by_split = {
        "train": read_jsonl(final_dir / "train.jsonl"),
        "dev": read_jsonl(final_dir / "dev.jsonl"),
        "test": read_jsonl(final_dir / "test.jsonl"),
    }
    report = validate_rows(rows_by_split)
    report_path = dataset_dir / "validation_report.json"
    md_path = dataset_dir / "VALIDATION_REPORT.md"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_markdown(md_path, report)
    critical_count = sum(1 for issue in report["issues"] if issue["severity"] == "critical")
    print(json.dumps({"critical": critical_count, "issues": len(report["issues"]), "stats": report["stats"]}, ensure_ascii=False, indent=2))
    return 1 if critical_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
