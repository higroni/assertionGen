#!/usr/bin/env python3
"""Analyze saved LLM verifier results with deterministic final gates."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from llm_verifier import final_accepts_conflict, pct


DEFAULT_IN_JSON = Path("llm_verifier_results.dev.strat75.json")
DEFAULT_OUT_MD = Path("LLM_VERIFIER_ANALYSIS.md")
DEFAULT_OUT_JSON = Path("llm_verifier_analysis.json")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze saved verifier results.")
    parser.add_argument("--in-json", type=Path, default=DEFAULT_IN_JSON)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    parser.add_argument("--min-final-applicability-score", type=float, default=0.7)
    return parser.parse_args()


def metrics_from_counts(counts: Counter[str]) -> dict[str, Any]:
    return {
        "precision": pct(counts["tp"], counts["tp"] + counts["fp"]),
        "recall": pct(counts["tp"], counts["tp"] + counts["fn"]),
        "specificity": pct(counts["tn"], counts["tn"] + counts["fp"]),
    }


def analyze(items: list[dict[str, Any]], min_score: float) -> dict[str, Any]:
    raw = Counter()
    final = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    failures = []

    for item in items:
        task = item["task"]
        result = item.get("verifier_result") or {}
        expected = bool(task["expected_candidate_conflict"])
        verdict = str(result.get("verdict") or "").lower()
        raw_predicted = verdict == "conflict"
        final_predicted = final_accepts_conflict(item, min_score)
        mutation = task["mutation"]

        raw["total"] += 1
        raw["tp"] += int(expected and raw_predicted)
        raw["fp"] += int((not expected) and raw_predicted)
        raw["tn"] += int((not expected) and not raw_predicted)
        raw["fn"] += int(expected and not raw_predicted)
        raw["uncertain"] += int(verdict == "uncertain" or not verdict)

        final["total"] += 1
        final["tp"] += int(expected and final_predicted)
        final["fp"] += int((not expected) and final_predicted)
        final["tn"] += int((not expected) and not final_predicted)
        final["fn"] += int(expected and not final_predicted)

        by_mutation[mutation]["total"] += 1
        by_mutation[mutation]["expected_conflict"] += int(expected)
        by_mutation[mutation]["raw_conflict"] += int(raw_predicted)
        by_mutation[mutation]["final_conflict"] += int(final_predicted)
        by_mutation[mutation]["raw_fp"] += int((not expected) and raw_predicted)
        by_mutation[mutation]["final_fp"] += int((not expected) and final_predicted)

        if ((not expected) and raw_predicted) or (expected and not raw_predicted) or ((not expected) and final_predicted):
            failures.append(
                {
                    "case_id": task["case_id"],
                    "mutation": mutation,
                    "rank": task["rank"],
                    "rule_id": task["rule_result"]["rule_id"],
                    "expected_candidate_conflict": expected,
                    "raw_verdict": verdict,
                    "final_conflict": final_predicted,
                    "applicability_score": (task.get("rule_result", {}).get("applicability") or {}).get("score"),
                    "explanation": result.get("explanation", ""),
                }
            )

    return {
        "raw_counts": dict(raw),
        "raw_metrics": {**metrics_from_counts(raw), "uncertain_rate": pct(raw["uncertain"], raw["total"])},
        "final_gate": {
            "min_applicability_score": min_score,
            "requires_verifier_conflict": True,
            "rejects_blocking_applicability_differences": True,
        },
        "final_counts": dict(final),
        "final_metrics": metrics_from_counts(final),
        "by_mutation": {key: dict(value) for key, value in sorted(by_mutation.items())},
        "failures_sample": failures[:50],
    }


def write_markdown(path: Path, report: dict[str, Any], args: argparse.Namespace) -> None:
    lines = [
        "# LLM Verifier Analysis",
        "",
        f"- input: `{args.in_json.resolve()}`",
        f"- min_final_applicability_score: `{args.min_final_applicability_score}`",
        "",
        "## Raw LLM Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in report["raw_metrics"].items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Final Gate Metrics", "", "| Metric | Value |", "| --- | ---: |"])
    for key, value in report["final_metrics"].items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Counts", "", "| Counter | Raw | Final |", "| --- | ---: | ---: |"])
    for key in ("total", "tp", "fp", "tn", "fn"):
        lines.append(f"| {key} | {report['raw_counts'].get(key, 0)} | {report['final_counts'].get(key, 0)} |")
    lines.extend(["", "## By Mutation", "", "| Mutation | Total | Expected Conflict | Raw Conflict | Final Conflict | Raw FP | Final FP |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for mutation, stats in report["by_mutation"].items():
        lines.append(
            f"| {mutation} | {stats.get('total', 0)} | {stats.get('expected_conflict', 0)} | "
            f"{stats.get('raw_conflict', 0)} | {stats.get('final_conflict', 0)} | "
            f"{stats.get('raw_fp', 0)} | {stats.get('final_fp', 0)} |"
        )
    if report["failures_sample"]:
        lines.extend(["", "## Failure Sample", ""])
        for item in report["failures_sample"][:20]:
            lines.append(
                f"- `{item['case_id']}` `{item['mutation']}` rank `{item['rank']}` rule `{item['rule_id']}` "
                f"expected `{item['expected_candidate_conflict']}` raw `{item['raw_verdict']}` "
                f"final `{item['final_conflict']}` app_score `{item['applicability_score']}`"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    data = json.loads(args.in_json.read_text(encoding="utf-8"))
    items = data.get("tasks") or []
    report = analyze(items, args.min_final_applicability_score)
    args.out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_markdown(args.out_md, report, args)
    print(
        f"Done. raw_precision={report['raw_metrics']['precision']}%, "
        f"final_precision={report['final_metrics']['precision']}% -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
