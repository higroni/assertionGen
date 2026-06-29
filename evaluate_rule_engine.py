#!/usr/bin/env python3
"""Evaluate the first-pass rule engine on synthetic assertion-pair cases."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from evaluate_sqlite_retrieval import connect, load_cases
from rule_engine import analyze_pair


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("rule_engine_eval.json")
DEFAULT_OUT_MD = Path("RULE_ENGINE_EVAL.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate rule engine on synthetic gold pairs.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--split", choices=["train", "dev", "test"], default="dev")
    parser.add_argument("--dataset", default="synthetic_assertion_pairs")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--as-of-date", default="2026-06-28")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def loads(value: Any, default: Any) -> Any:
    if isinstance(value, (dict, list)):
        return value
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def evaluate_case(row: Any, as_of_date: str) -> dict[str, Any]:
    case = loads(row["row_json"], {})
    proposal = case.get("proposal_assertion") or {}
    existing = case.get("existing_assertion") or {}
    result = analyze_pair(proposal, existing, as_of_date)
    expected_label = row["label"]
    expected_conflict = expected_label == "conflict"
    predicted_conflict = result.get("preliminary_verdict") == "possible_conflict"
    expected_type = row["expected_conflict_type"] or case.get("conflict_type") or ""
    predicted_type = result.get("conflict_type") or ""
    return {
        "case_id": row["case_id"],
        "mutation": row["mutation"],
        "expected_label": expected_label,
        "expected_conflict": expected_conflict,
        "expected_type": expected_type,
        "predicted_verdict": result.get("preliminary_verdict"),
        "predicted_conflict": predicted_conflict,
        "predicted_type": predicted_type,
        "rule_id": result.get("rule_id"),
        "confidence": result.get("confidence"),
        "type_correct": bool(expected_conflict and predicted_conflict and expected_type == predicted_type),
        "result": result,
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    c = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    by_rule = Counter()
    failures: list[dict[str, Any]] = []

    for item in results:
        expected = item["expected_conflict"]
        predicted = item["predicted_conflict"]
        c["total"] += 1
        c["expected_conflict"] += int(expected)
        c["expected_no_conflict"] += int(not expected)
        c["predicted_conflict"] += int(predicted)
        c["predicted_uncertain"] += int(item["predicted_verdict"] == "uncertain")
        c["predicted_no_conflict"] += int(item["predicted_verdict"] == "no_conflict")
        c["tp"] += int(expected and predicted)
        c["fp"] += int((not expected) and predicted)
        c["tn"] += int((not expected) and not predicted)
        c["fn"] += int(expected and not predicted)
        c["type_correct"] += int(item["type_correct"])
        by_rule[item["rule_id"]] += 1

        mut = item["mutation"]
        by_mutation[mut]["total"] += 1
        by_mutation[mut]["expected_conflict"] += int(expected)
        by_mutation[mut]["predicted_conflict"] += int(predicted)
        by_mutation[mut]["tp"] += int(expected and predicted)
        by_mutation[mut]["fp"] += int((not expected) and predicted)
        by_mutation[mut]["tn"] += int((not expected) and not predicted)
        by_mutation[mut]["fn"] += int(expected and not predicted)
        by_mutation[mut]["type_correct"] += int(item["type_correct"])

        if (expected and not predicted) or ((not expected) and predicted):
            if len(failures) < 50:
                failures.append(
                    {
                        "case_id": item["case_id"],
                        "mutation": item["mutation"],
                        "expected_label": item["expected_label"],
                        "predicted_verdict": item["predicted_verdict"],
                        "expected_type": item["expected_type"],
                        "predicted_type": item["predicted_type"],
                        "rule_id": item["rule_id"],
                        "reason": item["result"].get("reason"),
                        "slot_diffs": item["result"].get("slot_diffs", []),
                        "applicability": item["result"].get("applicability", {}),
                    }
                )

    metrics = {
        "precision": pct(c["tp"], c["tp"] + c["fp"]),
        "recall": pct(c["tp"], c["tp"] + c["fn"]),
        "specificity": pct(c["tn"], c["tn"] + c["fp"]),
        "accuracy": pct(c["tp"] + c["tn"], c["total"]),
        "false_positive_rate": pct(c["fp"], c["fp"] + c["tn"]),
        "uncertain_rate": pct(c["predicted_uncertain"], c["total"]),
        "type_accuracy_on_true_conflicts": pct(c["type_correct"], c["expected_conflict"]),
        "type_accuracy_on_predicted_conflicts": pct(c["type_correct"], c["predicted_conflict"]),
    }
    mutation_summary = {}
    for mutation, counter in sorted(by_mutation.items()):
        mutation_summary[mutation] = {
            "total": counter["total"],
            "expected_conflict": counter["expected_conflict"],
            "predicted_conflict": counter["predicted_conflict"],
            "precision": pct(counter["tp"], counter["tp"] + counter["fp"]),
            "recall": pct(counter["tp"], counter["tp"] + counter["fn"]),
            "specificity": pct(counter["tn"], counter["tn"] + counter["fp"]),
            "accuracy": pct(counter["tp"] + counter["tn"], counter["total"]),
            "type_accuracy": pct(counter["type_correct"], counter["expected_conflict"]),
        }
    return {
        "counts": dict(c),
        "metrics": metrics,
        "by_mutation": mutation_summary,
        "by_rule": by_rule.most_common(),
        "failures_sample": failures,
    }


def pct(part: int, total: int) -> float:
    return round(part / total * 100, 2) if total else 0.0


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any], args: argparse.Namespace) -> None:
    lines = [
        "# Rule Engine Evaluation",
        "",
        f"- db: `{args.db.resolve()}`",
        f"- dataset: `{args.dataset}`",
        f"- split: `{args.split}`",
        f"- as_of_date: `{args.as_of_date}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for name, value in summary["metrics"].items():
        lines.append(f"| {name} | {value} |")
    lines.extend(["", "## Counts", "", "| Counter | Count |", "| --- | ---: |"])
    for name, value in summary["counts"].items():
        lines.append(f"| {name} | {value} |")
    lines.extend(
        [
            "",
            "## By Mutation",
            "",
            "| Mutation | Total | Expected Conflict | Predicted Conflict | Precision | Recall | Specificity | Accuracy | Type Acc |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for mutation, stats in summary["by_mutation"].items():
        lines.append(
            f"| {mutation} | {stats['total']} | {stats['expected_conflict']} | {stats['predicted_conflict']} | "
            f"{stats['precision']} | {stats['recall']} | {stats['specificity']} | {stats['accuracy']} | {stats['type_accuracy']} |"
        )
    lines.extend(["", "## By Rule", ""])
    for rule_id, count in summary["by_rule"]:
        lines.append(f"- `{rule_id}`: {count}")
    if summary["failures_sample"]:
        lines.extend(["", "## Failure Sample", ""])
        for item in summary["failures_sample"][:15]:
            lines.append(
                f"- `{item['case_id']}` `{item['mutation']}` expected `{item['expected_label']}` "
                f"got `{item['predicted_verdict']}` rule `{item['rule_id']}` type `{item['predicted_type']}`"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    cases = load_cases(con, args.dataset, args.split, args.limit)
    results = []
    for idx, row in enumerate(cases, 1):
        results.append(evaluate_case(row, args.as_of_date))
        if idx % 100 == 0:
            print(f"Evaluated {idx}/{len(cases)}")
    summary = summarize(results)
    payload = {"summary": summary, "results": results}
    write_json(args.out_json, payload)
    write_report(args.out_md, summary, args)
    print(
        f"Done. cases={summary['counts']['total']}, "
        f"precision={summary['metrics']['precision']}%, recall={summary['metrics']['recall']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
