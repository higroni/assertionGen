#!/usr/bin/env python3
"""Evaluate retrieval + applicability + rule-engine pipeline on synthetic cases."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from evaluate_applicability import row_to_assertion
from evaluate_sqlite_retrieval import connect, load_cases, retrieve
from rule_engine import analyze_pair


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("rule_pipeline_eval.json")
DEFAULT_OUT_MD = Path("RULE_PIPELINE_EVAL.md")

AUTO_ACCEPT_RULE_RANKS = {
    "POLARITY_PERMISSION_PROHIBITION_001": 1,
    "POLARITY_OBLIGATION_PROHIBITION_001": 1,
    "DEADLINE_CONFLICT_001": 1,
    "COMPETENCE_TRANSFER_001": 1,
    "EXCEPTION_REMOVED_001": 1,
    "CONDITION_REMOVED_001": 1,
    "DEFINITION_CHANGED_001": 1,
    "SANCTION_CHANGED_001": 1,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate retrieval + rule-engine pipeline.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--split", choices=["train", "dev", "test"], default="dev")
    parser.add_argument("--dataset", default="synthetic_assertion_pairs")
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--max-rule-rank", type=int, default=5)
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


def get_assertion_row(con: Any, assertion_uid: str) -> Any:
    row = con.execute("SELECT * FROM assertions WHERE assertion_uid=?", (assertion_uid,)).fetchone()
    if row is None:
        raise KeyError(assertion_uid)
    return row


def auto_accept_finding(result: dict[str, Any], rank: int) -> tuple[bool, str]:
    if result.get("preliminary_verdict") != "possible_conflict":
        return False, "not_possible_conflict"
    rule_id = result.get("rule_id") or ""
    max_rank = AUTO_ACCEPT_RULE_RANKS.get(rule_id)
    if max_rank is None:
        return False, "rule_not_auto_accepted"
    if rank <= max_rank:
        return True, f"rank_lte_{max_rank}"
    return False, f"rank_gt_{max_rank}"


def finding_payload(
    candidate: dict[str, Any],
    result: dict[str, Any],
    rank: int,
    gold_id: str,
    accepted: bool,
    reason: str,
) -> dict[str, Any]:
    return {
        "rank": rank,
        "assertion_uid": candidate["assertion_uid"],
        "assertion_id": candidate["assertion_id"],
        "doc_id": candidate["doc_id"],
        "retrieval_score": candidate["score"],
        "text_score": candidate.get("text_score"),
        "metadata_score": candidate.get("metadata_score"),
        "rule_id": result.get("rule_id"),
        "conflict_type": result.get("conflict_type"),
        "confidence": result.get("confidence"),
        "is_gold": candidate["assertion_id"] == gold_id,
        "auto_accepted": accepted,
        "decision_reason": reason,
        "slot_diffs": result.get("slot_diffs", []),
    }


def evaluate_case(con: Any, db_case: Any, args: argparse.Namespace) -> dict[str, Any]:
    case = loads(db_case["row_json"], {})
    proposal = case.get("proposal_assertion") or {}
    expected_conflict = db_case["label"] == "conflict"
    gold_id = db_case["gold_existing_assertion_id"]
    candidates = retrieve(con, proposal, args.top_k)
    findings = []
    verifier_candidates = []
    gold_retrieved_rank = None
    gold_rule_match = False
    gold_auto_match = False

    for rank, candidate in enumerate(candidates, 1):
        candidate_assertion = row_to_assertion(get_assertion_row(con, candidate["assertion_uid"]))
        result = analyze_pair(proposal, candidate_assertion, args.as_of_date)
        if candidate["assertion_id"] == gold_id:
            gold_retrieved_rank = rank
            gold_rule_match = result.get("preliminary_verdict") == "possible_conflict"
        if rank <= args.max_rule_rank and result.get("preliminary_verdict") == "possible_conflict":
            accepted, reason = auto_accept_finding(result, rank)
            payload = finding_payload(candidate, result, rank, gold_id, accepted, reason)
            if accepted:
                findings.append(payload)
                if candidate["assertion_id"] == gold_id:
                    gold_auto_match = True
            else:
                verifier_candidates.append(payload)

    predicted_conflict = bool(findings)
    return {
        "case_id": db_case["case_id"],
        "mutation": db_case["mutation"],
        "expected_conflict": expected_conflict,
        "expected_type": db_case["expected_conflict_type"],
        "predicted_conflict": predicted_conflict,
        "gold_existing_assertion_id": gold_id,
        "gold_retrieved_rank": gold_retrieved_rank,
        "gold_rule_match": gold_rule_match,
        "gold_auto_match": gold_auto_match,
        "findings_count": len(findings),
        "verifier_candidates_count": len(verifier_candidates),
        "top_findings": findings[:10],
        "top_verifier_candidates": verifier_candidates[:10],
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    c = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    failures = []

    for item in results:
        expected = item["expected_conflict"]
        predicted = item["predicted_conflict"]
        c["total"] += 1
        c["expected_conflict"] += int(expected)
        c["expected_no_conflict"] += int(not expected)
        c["predicted_conflict"] += int(predicted)
        c["tp_case"] += int(expected and predicted)
        c["fp_case"] += int((not expected) and predicted)
        c["tn_case"] += int((not expected) and not predicted)
        c["fn_case"] += int(expected and not predicted)
        c["gold_retrieved"] += int(item["gold_retrieved_rank"] is not None)
        c["gold_rule_match"] += int(item["gold_rule_match"])
        c["gold_auto_match"] += int(item["gold_auto_match"])
        c["findings"] += int(item["findings_count"])
        c["verifier_candidates"] += int(item["verifier_candidates_count"])

        mut = item["mutation"]
        by_mutation[mut]["total"] += 1
        by_mutation[mut]["expected_conflict"] += int(expected)
        by_mutation[mut]["predicted_conflict"] += int(predicted)
        by_mutation[mut]["tp_case"] += int(expected and predicted)
        by_mutation[mut]["fp_case"] += int((not expected) and predicted)
        by_mutation[mut]["tn_case"] += int((not expected) and not predicted)
        by_mutation[mut]["fn_case"] += int(expected and not predicted)
        by_mutation[mut]["gold_retrieved"] += int(item["gold_retrieved_rank"] is not None)
        by_mutation[mut]["gold_rule_match"] += int(item["gold_rule_match"])
        by_mutation[mut]["gold_auto_match"] += int(item["gold_auto_match"])
        by_mutation[mut]["findings"] += int(item["findings_count"])
        by_mutation[mut]["verifier_candidates"] += int(item["verifier_candidates_count"])

        if (expected and not predicted) or ((not expected) and predicted) or (expected and not item["gold_rule_match"]):
            if len(failures) < 50:
                failures.append(item)

    metrics = {
        "case_precision": pct(c["tp_case"], c["tp_case"] + c["fp_case"]),
        "case_recall_any_finding": pct(c["tp_case"], c["tp_case"] + c["fn_case"]),
        "case_specificity": pct(c["tn_case"], c["tn_case"] + c["fp_case"]),
        "case_accuracy": pct(c["tp_case"] + c["tn_case"], c["total"]),
        "gold_retrieval_rate": pct(c["gold_retrieved"], c["total"]),
        "gold_rule_recall": pct(c["gold_rule_match"], c["expected_conflict"]),
        "gold_auto_recall": pct(c["gold_auto_match"], c["expected_conflict"]),
        "avg_findings_per_case": round(c["findings"] / c["total"], 3) if c["total"] else 0.0,
        "avg_verifier_candidates_per_case": round(c["verifier_candidates"] / c["total"], 3) if c["total"] else 0.0,
    }
    mutation_summary = {}
    for mutation, counter in sorted(by_mutation.items()):
        n = counter["total"]
        mutation_summary[mutation] = {
            "total": n,
            "case_precision": pct(counter["tp_case"], counter["tp_case"] + counter["fp_case"]),
            "case_recall": pct(counter["tp_case"], counter["tp_case"] + counter["fn_case"]),
            "case_specificity": pct(counter["tn_case"], counter["tn_case"] + counter["fp_case"]),
            "gold_retrieval_rate": pct(counter["gold_retrieved"], n),
            "gold_rule_recall": pct(counter["gold_rule_match"], counter["expected_conflict"]),
            "gold_auto_recall": pct(counter["gold_auto_match"], counter["expected_conflict"]),
            "avg_findings": round(counter["findings"] / n, 3) if n else 0.0,
            "avg_verifier_candidates": round(counter["verifier_candidates"] / n, 3) if n else 0.0,
        }
    return {
        "counts": dict(c),
        "metrics": metrics,
        "by_mutation": mutation_summary,
        "failures_sample": failures,
    }


def pct(part: int, total: int) -> float:
    return round(part / total * 100, 2) if total else 0.0


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any], args: argparse.Namespace) -> None:
    policy = ", ".join(f"{rule}:{rank}" for rule, rank in sorted(AUTO_ACCEPT_RULE_RANKS.items()))
    lines = [
        "# Rule Pipeline Evaluation",
        "",
        f"- db: `{args.db.resolve()}`",
        f"- split: `{args.split}`",
        f"- top_k: `{args.top_k}`",
        f"- max_rule_rank: `{args.max_rule_rank}`",
        f"- auto_accept_rule_ranks: `{policy}`",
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
            "| Mutation | Total | Precision | Recall | Specificity | Gold Retrieved | Gold Rule Recall | Gold Auto Recall | Avg Findings | Avg Verifier Candidates |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for mutation, stats in summary["by_mutation"].items():
        lines.append(
            f"| {mutation} | {stats['total']} | {stats['case_precision']} | {stats['case_recall']} | "
            f"{stats['case_specificity']} | {stats['gold_retrieval_rate']} | {stats['gold_rule_recall']} | "
            f"{stats['gold_auto_recall']} | {stats['avg_findings']} | {stats['avg_verifier_candidates']} |"
        )
    if summary["failures_sample"]:
        lines.extend(["", "## Failure Sample", ""])
        for item in summary["failures_sample"][:15]:
            lines.append(
                f"- `{item['case_id']}` `{item['mutation']}` expected `{item['expected_conflict']}` "
                f"predicted `{item['predicted_conflict']}` gold_rule `{item['gold_rule_match']}` findings `{item['findings_count']}`"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    cases = load_cases(con, args.dataset, args.split, args.limit)
    results = []
    for idx, row in enumerate(cases, 1):
        results.append(evaluate_case(con, row, args))
        if idx % 50 == 0:
            print(f"Evaluated {idx}/{len(cases)}")
    summary = summarize(results)
    write_json(args.out_json, {"summary": summary, "results": results})
    write_report(args.out_md, summary, args)
    print(
        f"Done. cases={summary['counts']['total']}, "
        f"precision={summary['metrics']['case_precision']}%, "
        f"gold_rule_recall={summary['metrics']['gold_rule_recall']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
