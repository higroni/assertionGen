#!/usr/bin/env python3
"""Build final conflict reports from retrieval, rules, policy, and verifier cache."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from conflict_decision_policy import final_accepts_verifier_conflict, route_rule_result
from evaluate_applicability import row_to_assertion
from evaluate_rule_pipeline import auto_accept_finding, get_assertion_row, loads
from evaluate_sqlite_retrieval import connect, load_cases, retrieve
from llm_verifier import assertion_view
from rule_engine import analyze_pair, compact


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("final_conflict_report.json")
DEFAULT_OUT_MD = Path("FINAL_CONFLICT_REPORT.md")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build final conflict report from local pipeline outputs.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--split", choices=["train", "dev", "test"], default="dev")
    parser.add_argument("--dataset", default="synthetic_assertion_pairs")
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--max-rule-rank", type=int, default=5)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--as-of-date", default="2026-06-28")
    parser.add_argument("--verifier-json", action="append", type=Path, default=[])
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    parser.add_argument("--max-report-cases", type=int, default=40)
    return parser.parse_args()


def verifier_key(case_id: str, assertion_uid: str, rank: int) -> str:
    return f"{case_id}\u241f{assertion_uid}\u241f{rank}"


def load_verifier_cache(paths: list[Path]) -> dict[str, dict[str, Any]]:
    cache: dict[str, dict[str, Any]] = {}
    for path in paths:
        if not path.exists():
            print(f"Verifier file not found, skipping: {path}", file=sys.stderr)
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("tasks", []):
            if isinstance(item, dict) and "task" in item:
                task = item["task"]
                result = item.get("verifier_result") or {}
                error = item.get("error") or ""
            else:
                task = item
                result = {}
                error = ""
            key = verifier_key(task["case_id"], task["assertion_uid"], int(task["rank"]))
            cache[key] = {"task": task, "verifier_result": result, "error": error, "source_file": str(path)}
    return cache


def source_ref(row: Any) -> dict[str, Any]:
    return {
        "assertion_uid": row["assertion_uid"],
        "assertion_id": row["assertion_id"],
        "doc_id": row["doc_id"],
        "phase6_file": row["phase6_file"],
        "source_path": row["source_path"],
        "article_num": row["article_num"],
        "paragraph_num": row["paragraph_num"],
        "item_num": row["item_num"],
        "source_span": {
            "char_start": row["source_span_start"],
            "char_end": row["source_span_end"],
            "page": row["source_span_page"],
        },
    }


def short_text(value: Any, limit: int = 600) -> str:
    text = compact(value)
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def route_name(route: Any) -> str:
    if isinstance(route, dict):
        return str(route.get("route") or "")
    return str(route or "")


def compact_list(values: Any, limit: int = 4) -> str:
    if not values:
        return "-"
    if not isinstance(values, list):
        return compact(values)
    shown = [compact(item) for item in values[:limit]]
    if len(values) > limit:
        shown.append(f"+{len(values) - limit} more")
    return ", ".join(shown)


def format_source_line(src: dict[str, Any]) -> str:
    parts = [f"doc `{src.get('doc_id')}`", f"assertion `{src.get('assertion_id')}`"]
    if src.get("article_num"):
        parts.append(f"article `{src.get('article_num')}`")
    if src.get("paragraph_num"):
        parts.append(f"paragraph `{src.get('paragraph_num')}`")
    if src.get("item_num"):
        parts.append(f"item `{src.get('item_num')}`")
    span = src.get("source_span") or {}
    if span.get("char_start") is not None and span.get("char_end") is not None:
        parts.append(f"span `{span.get('char_start')}-{span.get('char_end')}`")
    if src.get("source_path"):
        parts.append(f"path `{src.get('source_path')}`")
    return "; ".join(parts)


def format_slot_diffs(slot_diffs: Any, limit: int = 3) -> list[str]:
    if not isinstance(slot_diffs, list) or not slot_diffs:
        return ["-"]
    lines = []
    for diff in slot_diffs[:limit]:
        if not isinstance(diff, dict):
            lines.append(compact(diff))
            continue
        slot = diff.get("slot", "?")
        proposal = short_text(diff.get("proposal"), 160)
        existing = short_text(diff.get("existing"), 160)
        reason = short_text(diff.get("reason"), 180)
        lines.append(f"`{slot}` proposal `{proposal}` vs existing `{existing}`; {reason}")
    if len(slot_diffs) > limit:
        lines.append(f"+{len(slot_diffs) - limit} more")
    return lines


def finding_from_candidate(
    *,
    db_case: Any,
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    candidate_row: Any,
    existing: dict[str, Any],
    rule_result: dict[str, Any],
    rank: int,
    auto_accepted: bool,
    auto_reason: str,
    verifier_cache: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    route = route_rule_result(rule_result, auto_accepted)
    if route["route"] in {"ignore", "no_conflict"}:
        return None

    key = verifier_key(db_case["case_id"], candidate["assertion_uid"], rank)
    cached = verifier_cache.get(key)
    verifier_result = cached.get("verifier_result") if cached else None
    verifier_error = cached.get("error") if cached else ""

    final_status = "needs_verifier"
    final_reason = route["reason"]
    final_source = "policy"
    if route["route"] == "auto_final":
        final_status = "conflict"
        final_reason = route["reason"]
        final_source = "rule"
    elif route["route"] == "verify" and verifier_result:
        gate = final_accepts_verifier_conflict(rule_result, verifier_result)
        final_status = gate["final_status"]
        final_reason = gate["reason"]
        final_source = "verifier"
    elif route["route"] == "verify" and verifier_error:
        final_status = "verifier_error"
        final_reason = verifier_error
        final_source = "verifier"

    gold_id = db_case["gold_existing_assertion_id"]
    expected_case_conflict = db_case["label"] == "conflict"
    expected_candidate_conflict = bool(expected_case_conflict and candidate["assertion_id"] == gold_id)

    return {
        "case_id": db_case["case_id"],
        "mutation": db_case["mutation"],
        "expected_case_conflict": expected_case_conflict,
        "expected_candidate_conflict": expected_candidate_conflict,
        "rank": rank,
        "retrieval": {
            "score": candidate["score"],
            "text_score": candidate.get("text_score"),
            "metadata_score": candidate.get("metadata_score"),
        },
        "final_status": final_status,
        "final_source": final_source,
        "final_reason": final_reason,
        "route": route,
        "auto_accepted": auto_accepted,
        "auto_reason": auto_reason,
        "rule_result": {
            "rule_id": rule_result.get("rule_id"),
            "preliminary_verdict": rule_result.get("preliminary_verdict"),
            "confidence": rule_result.get("confidence"),
            "conflict_type": rule_result.get("conflict_type"),
            "slot_diffs": rule_result.get("slot_diffs", []),
            "applicability": rule_result.get("applicability", {}),
            "reason": rule_result.get("reason", ""),
        },
        "verifier_result": verifier_result or {},
        "verifier_cache_file": cached.get("source_file") if cached else "",
        "proposal": assertion_view(proposal),
        "existing": assertion_view(existing),
        "existing_source": source_ref(candidate_row),
        "evidence": {
            "proposal_quote": short_text(proposal.get("source_text")),
            "existing_quote": short_text(existing.get("source_text")),
        },
    }


def evaluate_case(con: Any, db_case: Any, args: argparse.Namespace, verifier_cache: dict[str, dict[str, Any]]) -> dict[str, Any]:
    case = loads(db_case["row_json"], {})
    proposal = case.get("proposal_assertion") or {}
    findings: list[dict[str, Any]] = []
    candidates = retrieve(con, proposal, args.top_k)

    for rank, candidate in enumerate(candidates, 1):
        if rank > args.max_rule_rank:
            break
        candidate_row = get_assertion_row(con, candidate["assertion_uid"])
        existing = row_to_assertion(candidate_row)
        rule_result = analyze_pair(proposal, existing, args.as_of_date)
        if rule_result.get("preliminary_verdict") != "possible_conflict":
            continue
        auto_accepted, auto_reason = auto_accept_finding(rule_result, rank)
        finding = finding_from_candidate(
            db_case=db_case,
            proposal=proposal,
            candidate=candidate,
            candidate_row=candidate_row,
            existing=existing,
            rule_result=rule_result,
            rank=rank,
            auto_accepted=auto_accepted,
            auto_reason=auto_reason,
            verifier_cache=verifier_cache,
        )
        if finding:
            findings.append(finding)

    final_conflicts = [item for item in findings if item["final_status"] == "conflict"]
    uncertain = [item for item in findings if item["final_status"] == "uncertain"]
    needs_verifier = [item for item in findings if item["final_status"] == "needs_verifier"]
    return {
        "case_id": db_case["case_id"],
        "mutation": db_case["mutation"],
        "expected_conflict": db_case["label"] == "conflict",
        "expected_type": db_case["expected_conflict_type"],
        "gold_existing_assertion_id": db_case["gold_existing_assertion_id"],
        "final_conflict": bool(final_conflicts),
        "final_status": "conflict" if final_conflicts else ("needs_verifier" if needs_verifier else ("uncertain" if uncertain else "no_conflict")),
        "findings": findings,
        "counts": {
            "findings": len(findings),
            "conflicts": len(final_conflicts),
            "uncertain": len(uncertain),
            "needs_verifier": len(needs_verifier),
        },
    }


def pct(part: int, total: int) -> float:
    return round(part / total * 100, 2) if total else 0.0


def summarize(cases: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    status_counts = Counter()
    finding_status_counts = Counter()
    route_counts = Counter()
    rule_counts = Counter()
    needs_verifier_by_rule = Counter()
    failure_sample = []
    conflict_findings = 0
    needs_verifier_findings = 0

    for item in cases:
        expected = item["expected_conflict"]
        predicted = item["final_conflict"]
        status = item["final_status"]
        status_counts[status] += 1
        conflict_findings += item["counts"]["conflicts"]
        needs_verifier_findings += item["counts"]["needs_verifier"]
        for finding in item["findings"]:
            finding_status = finding["final_status"]
            rule_id = finding["rule_result"]["rule_id"]
            finding_status_counts[finding_status] += 1
            route_counts[route_name(finding.get("route"))] += 1
            rule_counts[rule_id] += 1
            if finding_status == "needs_verifier":
                needs_verifier_by_rule[rule_id] += 1

        counts["total"] += 1
        counts["expected_conflict"] += int(expected)
        counts["expected_no_conflict"] += int(not expected)
        counts["predicted_conflict"] += int(predicted)
        counts["tp_case"] += int(expected and predicted)
        counts["fp_case"] += int((not expected) and predicted)
        counts["tn_case"] += int((not expected) and not predicted)
        counts["fn_case"] += int(expected and not predicted)
        counts["needs_verifier_cases"] += int(status == "needs_verifier")
        counts["uncertain_cases"] += int(status == "uncertain")

        mut = item["mutation"]
        by_mutation[mut]["total"] += 1
        by_mutation[mut]["tp_case"] += int(expected and predicted)
        by_mutation[mut]["fp_case"] += int((not expected) and predicted)
        by_mutation[mut]["tn_case"] += int((not expected) and not predicted)
        by_mutation[mut]["fn_case"] += int(expected and not predicted)
        by_mutation[mut]["needs_verifier_cases"] += int(status == "needs_verifier")

        if (expected and not predicted) or ((not expected) and predicted):
            if len(failure_sample) < 30:
                failure_sample.append(
                    {
                        "case_id": item["case_id"],
                        "mutation": item["mutation"],
                        "expected_conflict": expected,
                        "final_status": item["final_status"],
                        "findings": [
                            {
                                "rank": f["rank"],
                                "status": f["final_status"],
                                "rule_id": f["rule_result"]["rule_id"],
                                "assertion_id": f["existing_source"]["assertion_id"],
                            }
                            for f in item["findings"][:5]
                        ],
                    }
                )

    metrics = {
        "case_precision": pct(counts["tp_case"], counts["tp_case"] + counts["fp_case"]),
        "case_recall": pct(counts["tp_case"], counts["tp_case"] + counts["fn_case"]),
        "case_specificity": pct(counts["tn_case"], counts["tn_case"] + counts["fp_case"]),
        "case_accuracy": pct(counts["tp_case"] + counts["tn_case"], counts["total"]),
        "needs_verifier_rate": pct(counts["needs_verifier_cases"], counts["total"]),
        "uncertain_rate": pct(counts["uncertain_cases"], counts["total"]),
    }
    mutation_summary = {}
    for mutation, c in sorted(by_mutation.items()):
        mutation_summary[mutation] = {
            "total": c["total"],
            "precision": pct(c["tp_case"], c["tp_case"] + c["fp_case"]),
            "recall": pct(c["tp_case"], c["tp_case"] + c["fn_case"]),
            "specificity": pct(c["tn_case"], c["tn_case"] + c["fp_case"]),
            "needs_verifier_cases": c["needs_verifier_cases"],
        }

    return {
        "counts": dict(counts),
        "status_counts": dict(status_counts),
        "finding_counts": {
            "conflict_findings": conflict_findings,
            "needs_verifier_findings": needs_verifier_findings,
        },
        "finding_status_counts": dict(finding_status_counts),
        "route_counts": dict(route_counts),
        "rule_counts": dict(rule_counts),
        "needs_verifier_by_rule": dict(needs_verifier_by_rule),
        "metrics": metrics,
        "by_mutation": mutation_summary,
        "failure_sample": failure_sample,
    }


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_markdown(path: Path, summary: dict[str, Any], cases: list[dict[str, Any]], args: argparse.Namespace, verifier_cache: dict[str, Any]) -> None:
    lines = [
        "# Final Conflict Report",
        "",
        f"- db: `{args.db.resolve()}`",
        f"- split: `{args.split}`",
        f"- top_k: `{args.top_k}`",
        f"- max_rule_rank: `{args.max_rule_rank}`",
        f"- verifier_cache_entries: `{len(verifier_cache)}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in summary["metrics"].items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Counts", "", "| Counter | Count |", "| --- | ---: |"])
    for key, value in summary["counts"].items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Status Counts", "", "| Status | Count |", "| --- | ---: |"])
    for key, value in sorted(summary["status_counts"].items()):
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Finding Counts", "", "| Counter | Count |", "| --- | ---: |"])
    for key, value in sorted(summary.get("finding_status_counts", {}).items()):
        lines.append(f"| final_status:{key} | {value} |")
    for key, value in sorted(summary.get("route_counts", {}).items()):
        lines.append(f"| route:{key} | {value} |")
    if summary.get("needs_verifier_by_rule"):
        lines.extend(["", "## Needs Verifier By Rule", "", "| Rule | Count |", "| --- | ---: |"])
        for key, value in sorted(summary["needs_verifier_by_rule"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| {key} | {value} |")
    lines.extend(
        [
            "",
            "## By Mutation",
            "",
            "| Mutation | Total | Precision | Recall | Specificity | Needs Verifier Cases |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for mutation, stats in summary["by_mutation"].items():
        lines.append(
            f"| {mutation} | {stats['total']} | {stats['precision']} | {stats['recall']} | "
            f"{stats['specificity']} | {stats['needs_verifier_cases']} |"
        )

    report_cases = [case for case in cases if case["findings"]][: args.max_report_cases]
    if report_cases:
        lines.extend(["", "## Findings Sample", ""])
        for case in report_cases:
            lines.append(f"### {case['case_id']} `{case['mutation']}` final `{case['final_status']}`")
            for finding in case["findings"][:3]:
                rule = finding["rule_result"]
                src = finding["existing_source"]
                applicability = rule.get("applicability") or {}
                verifier = finding.get("verifier_result") or {}
                lines.append(
                    f"- `{finding['final_status']}` rank `{finding['rank']}` rule `{rule['rule_id']}` "
                    f"type `{rule.get('conflict_type')}` confidence `{rule.get('confidence')}` "
                    f"reason `{finding['final_reason']}`"
                )
                lines.append(f"  - source: {format_source_line(src)}")
                lines.append(
                    "  - applicability: "
                    f"same_case `{applicability.get('same_case')}` score `{applicability.get('score')}`; "
                    f"matched `{compact_list(applicability.get('matched_dimensions'))}`; "
                    f"blocking `{compact_list(applicability.get('blocking_differences'))}`; "
                    f"uncertain `{compact_list(applicability.get('uncertain_dimensions'))}`"
                )
                lines.append(f"  - rule_reason: {short_text(rule.get('reason'), 220)}")
                for diff_line in format_slot_diffs(rule.get("slot_diffs")):
                    lines.append(f"  - slot_diff: {diff_line}")
                if verifier:
                    lines.append(
                        "  - verifier: "
                        f"verdict `{verifier.get('verdict')}` confidence `{verifier.get('confidence')}` "
                        f"type `{verifier.get('conflict_type')}`"
                    )
                lines.append(f"  - proposal: {finding['evidence']['proposal_quote']}")
                lines.append(f"  - existing: {finding['evidence']['existing_quote']}")
            lines.append("")

    if summary["failure_sample"]:
        lines.extend(["", "## Failure Sample", ""])
        for item in summary["failure_sample"]:
            lines.append(
                f"- `{item['case_id']}` `{item['mutation']}` expected `{item['expected_conflict']}` "
                f"final `{item['final_status']}` findings `{item['findings']}`"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    verifier_cache = load_verifier_cache(args.verifier_json)
    rows = load_cases(con, args.dataset, args.split, args.limit)
    cases = []
    for idx, row in enumerate(rows, 1):
        cases.append(evaluate_case(con, row, args, verifier_cache))
        if idx % 50 == 0:
            print(f"Processed {idx}/{len(rows)}")
    summary = summarize(cases)
    write_json(args.out_json, {"summary": summary, "cases": cases})
    write_markdown(args.out_md, summary, cases, args, verifier_cache)
    print(
        f"Done. cases={summary['counts']['total']}, "
        f"precision={summary['metrics']['case_precision']}%, "
        f"recall={summary['metrics']['case_recall']}% -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
