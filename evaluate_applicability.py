#!/usr/bin/env python3
"""Evaluate applicability filtering on synthetic assertion-pair cases."""

from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from applicability_filter import applicability_verdict
from evaluate_sqlite_retrieval import connect, load_cases, retrieve


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("applicability_eval.json")
DEFAULT_OUT_MD = Path("APPLICABILITY_EVAL.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate applicability filter over synthetic cases and retrieved candidates.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--split", default="dev", choices=["train", "dev", "test"])
    parser.add_argument("--dataset", default="synthetic_assertion_pairs")
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--as-of-date", default="2026-06-28")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def loads(value: Any, default: Any) -> Any:
    if not value:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def row_to_assertion(row: sqlite3.Row) -> dict[str, Any]:
    filters = loads(row["filters_json"], {})
    slots = loads(row["conflict_slots_json"], {})
    legal_area_ids = loads(row["legal_area_ids_json"], [])
    institution_ids = loads(row["institution_ids_json"], [])
    conditions = loads(row["conditions_json"], [])
    exceptions = loads(row["exceptions_json"], [])
    sanction = loads(row["sanction_json"], {}) if "sanction_json" in row.keys() else {}
    temporal = loads(row["temporal_json"], {}) if "temporal_json" in row.keys() else {}
    return {
        "id": row["assertion_id"],
        "doc_id": row["doc_id"],
        "source_text": row["source_text"],
        "legal_area_ids": legal_area_ids,
        "legal_areas": filters.get("legal_areas", []),
        "norm_polarity": row["norm_polarity"],
        "hierarchy_level": row["hierarchy_level"],
        "document_metadata": {
            "hierarchy_level": row["hierarchy_level"],
            "status": row["status"],
            "valid_from": row["valid_from"] or "",
            "valid_to": row["valid_to"],
        },
        "validity": {
            "valid_from": row["valid_from"] or "",
            "valid_to": row["valid_to"],
        },
        "subject": {
            "text": slots.get("subject_text", ""),
            "normalized": slots.get("subject_text", ""),
            "legal_role": "",
            "legal_role_id": slots.get("subject_role_id", ""),
        },
        "action": {
            "action_type": row["action_type"],
            "modality": row["modality"],
        },
        "object": {
            "text": slots.get("object_text", ""),
            "normalized": slots.get("object_normalized", ""),
        },
        "conditions": conditions,
        "exceptions": exceptions,
        "scope": {
            "persons": [],
            "institutions": filters.get("institutions", []),
            "institution_ids": institution_ids,
            "territory": filters.get("territory", ""),
            "territory_id": row["territory_id"] or filters.get("territory_id", ""),
            "procedure": filters.get("procedure", ""),
            "procedure_id": row["procedure_id"] or filters.get("procedure_id", ""),
        },
        "temporal": temporal,
        "sanction": sanction,
    }


def get_assertion_row(con: sqlite3.Connection, assertion_uid: str) -> sqlite3.Row:
    row = con.execute("SELECT * FROM assertions WHERE assertion_uid=?", (assertion_uid,)).fetchone()
    if row is None:
        raise KeyError(assertion_uid)
    return row


def expected_same_case(case_row: dict[str, Any]) -> bool:
    app = case_row.get("applicability_gold") if isinstance(case_row.get("applicability_gold"), dict) else {}
    if "same_case" in app:
        return bool(app["same_case"])
    return case_row.get("label") == "conflict"


def evaluate_case(con: sqlite3.Connection, db_case: sqlite3.Row, args: argparse.Namespace) -> dict[str, Any]:
    case = loads(db_case["row_json"], {})
    proposal = case.get("proposal_assertion") or {}
    existing = case.get("existing_assertion") or {}
    expected = expected_same_case(case)
    gold_verdict = applicability_verdict(proposal, existing, args.as_of_date)

    candidates = retrieve(con, proposal, args.top_k)
    applicable = []
    gold_candidate_verdict = None
    gold_candidate_rank = None
    gold_id = db_case["gold_existing_assertion_id"]
    for rank, candidate in enumerate(candidates, 1):
        candidate_assertion = row_to_assertion(get_assertion_row(con, candidate["assertion_uid"]))
        verdict = applicability_verdict(proposal, candidate_assertion, args.as_of_date)
        if verdict.get("same_case"):
            applicable.append({"rank": rank, **candidate, "applicability": verdict})
        if candidate["assertion_id"] == gold_id and gold_candidate_verdict is None:
            gold_candidate_rank = rank
            gold_candidate_verdict = verdict

    return {
        "case_id": db_case["case_id"],
        "label": db_case["label"],
        "mutation": db_case["mutation"],
        "expected_same_case": expected,
        "gold_pair_same_case": bool(gold_verdict.get("same_case")),
        "gold_pair_score": gold_verdict.get("score"),
        "gold_pair_blocking": gold_verdict.get("blocking_differences", []),
        "gold_pair_uncertain": gold_verdict.get("uncertain_dimensions", []),
        "retrieved_count": len(candidates),
        "applicable_count": len(applicable),
        "candidate_reduction_percent": round((1 - len(applicable) / len(candidates)) * 100, 2) if candidates else 0.0,
        "gold_candidate_rank": gold_candidate_rank,
        "gold_candidate_same_case": None if gold_candidate_verdict is None else bool(gold_candidate_verdict.get("same_case")),
        "gold_candidate_blocking": None if gold_candidate_verdict is None else gold_candidate_verdict.get("blocking_differences", []),
        "top_applicable": applicable[:5],
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(results)
    counters = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    reductions: list[float] = []
    applicable_counts: list[int] = []
    failures: list[dict[str, Any]] = []

    for item in results:
        expected = item["expected_same_case"]
        same = item["gold_pair_same_case"]
        counters["gold_pair_correct"] += int(expected == same)
        counters["expected_same_case"] += int(expected)
        counters["gold_pair_same_case"] += int(same)
        counters["gold_candidate_found"] += int(item["gold_candidate_rank"] is not None)
        counters["gold_candidate_same_case"] += int(item["gold_candidate_same_case"] is True)
        reductions.append(float(item["candidate_reduction_percent"]))
        applicable_counts.append(int(item["applicable_count"]))

        mut = item["mutation"]
        by_mutation[mut]["total"] += 1
        by_mutation[mut]["gold_pair_correct"] += int(expected == same)
        by_mutation[mut]["expected_same_case"] += int(expected)
        by_mutation[mut]["gold_pair_same_case"] += int(same)
        by_mutation[mut]["gold_candidate_found"] += int(item["gold_candidate_rank"] is not None)
        by_mutation[mut]["gold_candidate_same_case"] += int(item["gold_candidate_same_case"] is True)
        by_mutation[mut]["applicable_count_sum"] += int(item["applicable_count"])

        if expected != same and len(failures) < 30:
            failures.append(item)

    mutation_summary = {}
    for mutation, counter in sorted(by_mutation.items()):
        n = counter["total"]
        mutation_summary[mutation] = {
            "total": n,
            "gold_pair_accuracy": pct(counter["gold_pair_correct"], n),
            "expected_same_case_rate": pct(counter["expected_same_case"], n),
            "gold_pair_same_case_rate": pct(counter["gold_pair_same_case"], n),
            "gold_candidate_found_rate": pct(counter["gold_candidate_found"], n),
            "gold_candidate_same_case_rate": pct(counter["gold_candidate_same_case"], n),
            "avg_applicable_candidates": round(counter["applicable_count_sum"] / n, 2) if n else 0.0,
        }
    return {
        "total": total,
        "metrics": {
            "gold_pair_accuracy": pct(counters["gold_pair_correct"], total),
            "expected_same_case_rate": pct(counters["expected_same_case"], total),
            "gold_pair_same_case_rate": pct(counters["gold_pair_same_case"], total),
            "gold_candidate_found_rate": pct(counters["gold_candidate_found"], total),
            "gold_candidate_same_case_rate": pct(counters["gold_candidate_same_case"], total),
            "avg_candidate_reduction_percent": round(sum(reductions) / len(reductions), 2) if reductions else 0.0,
            "avg_applicable_candidates": round(sum(applicable_counts) / len(applicable_counts), 2) if applicable_counts else 0.0,
        },
        "by_mutation": mutation_summary,
        "failures_sample": failures,
    }


def pct(part: int, total: int) -> float:
    return round(part / total * 100, 2) if total else 0.0


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any], args: argparse.Namespace) -> None:
    lines = [
        "# Applicability Evaluation",
        "",
        f"- db: `{args.db.resolve()}`",
        f"- dataset: `{args.dataset}`",
        f"- split: `{args.split}`",
        f"- top_k: `{args.top_k}`",
        f"- as_of_date: `{args.as_of_date}`",
        f"- cases: `{summary['total']}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for name, value in summary["metrics"].items():
        lines.append(f"| {name} | {value} |")
    lines.extend(
        [
            "",
            "## By Mutation",
            "",
            "| Mutation | Total | Gold Pair Acc | Expected Same | Filter Same | Gold Found | Gold Candidate Same | Avg Applicable |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for mutation, stats in summary["by_mutation"].items():
        lines.append(
            f"| {mutation} | {stats['total']} | {stats['gold_pair_accuracy']} | {stats['expected_same_case_rate']} | "
            f"{stats['gold_pair_same_case_rate']} | {stats['gold_candidate_found_rate']} | {stats['gold_candidate_same_case_rate']} | "
            f"{stats['avg_applicable_candidates']} |"
        )
    if summary["failures_sample"]:
        lines.extend(["", "## Gold Pair Failures", ""])
        for item in summary["failures_sample"][:12]:
            lines.append(
                f"- `{item['case_id']}` `{item['mutation']}` expected `{item['expected_same_case']}` got `{item['gold_pair_same_case']}` "
                f"blocking `{item['gold_pair_blocking']}`"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    cases = load_cases(con, args.dataset, args.split, args.limit)
    results = []
    for idx, case in enumerate(cases, 1):
        results.append(evaluate_case(con, case, args))
        if idx % 50 == 0:
            print(f"Evaluated {idx}/{len(cases)}")
    summary = summarize(results)
    payload = {"summary": summary, "results": results}
    write_json(args.out_json, payload)
    write_report(args.out_md, summary, args)
    print(
        f"Done. cases={summary['total']}, "
        f"gold_pair_accuracy={summary['metrics']['gold_pair_accuracy']}%, "
        f"avg_applicable={summary['metrics']['avg_applicable_candidates']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
