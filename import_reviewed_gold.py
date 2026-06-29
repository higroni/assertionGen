#!/usr/bin/env python3
"""Import the downloaded gold review JSON into evaluator gold files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


DEFAULT_REVIEW = Path(r"C:\Users\brank\Downloads\manual_gold_reviewed.json")
DEFAULT_CONFLICT_GOLD = Path("manual_gold_conflicts.json")
DEFAULT_FORMAL_GOLD = Path("manual_formal_gold.json")
DEFAULT_AUDIT = Path("manual_gold_review_import_audit.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import reviewed gold labels exported from gold_review.html.")
    parser.add_argument("--review", type=Path, default=DEFAULT_REVIEW)
    parser.add_argument("--conflict-gold", type=Path, default=DEFAULT_CONFLICT_GOLD)
    parser.add_argument("--formal-gold", type=Path, default=DEFAULT_FORMAL_GOLD)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_text(value: Any) -> str:
    return str(value or "").strip()


def conflict_row(row: dict[str, Any]) -> dict[str, Any]:
    out = {
        "proposal_article": clean_text(row.get("proposal_article")),
        "existing_doc_id": clean_text(row.get("existing_doc_id")),
        "existing_article": clean_text(row.get("existing_article")),
        "conflict_type": clean_text(row.get("conflict_type")),
        "rule_id": clean_text(row.get("rule_id")),
        "review_status": "confirmed",
    }
    if clean_text(row.get("reviewer_note")):
        out["reviewer_note"] = clean_text(row.get("reviewer_note"))
    return out


def formal_row(row: dict[str, Any]) -> dict[str, Any]:
    out = {
        "proposal_article": clean_text(row.get("proposal_article")),
        "existing_doc_id": clean_text(row.get("existing_doc_id")),
        "existing_article": clean_text(row.get("existing_article")),
        "type": clean_text(row.get("type")),
        "category": clean_text(row.get("category")),
        "severity": clean_text(row.get("severity")),
        "methodology_article": clean_text(row.get("methodology_article")),
        "date_iso": clean_text(row.get("date_iso")),
        "review_status": "confirmed",
    }
    if clean_text(row.get("reviewer_note")):
        out["reviewer_note"] = clean_text(row.get("reviewer_note"))
    return out


def source_report(doc_id: str) -> str:
    return str(
        Path(r"D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_p0fix")
        / f"{doc_id}.conflict_report.json"
    )


def build_conflict_gold(review: dict[str, Any], review_path: Path) -> dict[str, Any]:
    documents = []
    for doc in review.get("documents") or []:
        doc_id = clean_text(doc.get("doc_id"))
        documents.append(
            {
                "doc_id": doc_id,
                "source_report": source_report(doc_id),
                "review_status": "reviewed",
                "expected_conflicts": [conflict_row(row) for row in doc.get("expected_conflicts") or []],
            }
        )
    return {
        "schema_version": 2,
        "description": "Manual reviewed gold labels for real proposal conflict tests.",
        "match_policy": "proposal_article + existing_doc_id + existing_article; conflict_type is checked when present",
        "source_review_export": str(review_path),
        "documents": documents,
    }


def build_formal_gold(review: dict[str, Any], review_path: Path) -> dict[str, Any]:
    documents = []
    for doc in review.get("documents") or []:
        doc_id = clean_text(doc.get("doc_id"))
        documents.append(
            {
                "doc_id": doc_id,
                "source_report": source_report(doc_id),
                "review_status": "reviewed",
                "expected_formal_findings": [formal_row(row) for row in doc.get("expected_formal_findings") or []],
            }
        )
    return {
        "schema_version": 2,
        "description": "Manual reviewed gold labels for formal review findings.",
        "match_policy": "proposal_article + existing_doc_id + existing_article + type + date_iso",
        "source_review_export": str(review_path),
        "documents": documents,
    }


def build_audit(review: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    documents = []
    totals = {
        "expected_conflicts": 0,
        "rejected_conflicts": 0,
        "uncertain_conflicts": 0,
        "expected_formal_findings": 0,
        "rejected_formal_findings": 0,
        "uncertain_formal_findings": 0,
    }
    for doc in review.get("documents") or []:
        row = {"doc_id": clean_text(doc.get("doc_id"))}
        for key in totals:
            values = list(doc.get(key) or [])
            row[key] = values
            totals[key] += len(values)
        documents.append(row)
    return {
        "schema_version": 1,
        "review": str(args.review),
        "conflict_gold": str(args.conflict_gold),
        "formal_gold": str(args.formal_gold),
        "totals": totals,
        "documents": documents,
    }


def main() -> int:
    args = parse_args()
    review = read_json(args.review)
    conflict_gold = build_conflict_gold(review, args.review)
    formal_gold = build_formal_gold(review, args.review)
    audit = build_audit(review, args)
    write_json(args.conflict_gold, conflict_gold)
    write_json(args.formal_gold, formal_gold)
    write_json(args.audit, audit)
    print(
        "Imported reviewed gold: "
        f"conflicts={audit['totals']['expected_conflicts']} "
        f"formal={audit['totals']['expected_formal_findings']} "
        f"rejected_conflicts={audit['totals']['rejected_conflicts']} "
        f"rejected_formal={audit['totals']['rejected_formal_findings']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
