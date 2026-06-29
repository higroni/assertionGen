#!/usr/bin/env python3
"""Audit false positives/false negatives in final conflict reports."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze final conflict report errors.")
    parser.add_argument("--report-json", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    parser.add_argument("--max-samples", type=int, default=30)
    return parser.parse_args()


def expected(case: dict[str, Any]) -> bool:
    return bool(case.get("expected_conflict"))


def predicted(case: dict[str, Any]) -> bool:
    return bool(case.get("final_conflict"))


def rule_id(finding: dict[str, Any]) -> str:
    return str((finding.get("rule_result") or {}).get("rule_id") or "")


def conflict_type(finding: dict[str, Any]) -> str:
    return str((finding.get("rule_result") or {}).get("conflict_type") or "")


def classify_fn(case: dict[str, Any]) -> str:
    findings = case.get("findings") or []
    if not findings:
        return "no_rule_findings_in_top_rank_window"
    gold_findings = [f for f in findings if f.get("expected_candidate_conflict")]
    if not gold_findings:
        return "gold_candidate_not_in_final_findings"
    if any(f.get("final_status") == "needs_verifier" for f in gold_findings):
        return "gold_candidate_needs_verifier"
    if any(f.get("final_status") == "uncertain" for f in gold_findings):
        return "gold_candidate_uncertain"
    reasons = {str(f.get("final_reason") or "") for f in gold_findings}
    if any("verifier" in reason for reason in reasons):
        return "gold_candidate_rejected_by_verifier_or_gate"
    return "gold_candidate_not_final_conflict"


def classify_fp(case: dict[str, Any]) -> str:
    conflict_findings = [f for f in case.get("findings", []) if f.get("final_status") == "conflict"]
    if not conflict_findings:
        return "inconsistent_fp_no_conflict_finding"
    if any(f.get("final_source") == "verifier" for f in conflict_findings):
        return "verifier_accepted_false_positive"
    if any(f.get("final_source") == "rule" for f in conflict_findings):
        return "auto_rule_false_positive"
    return "policy_false_positive"


def finding_summary(finding: dict[str, Any]) -> dict[str, Any]:
    source = finding.get("existing_source") or {}
    applicability = (finding.get("rule_result") or {}).get("applicability") or {}
    return {
        "rank": finding.get("rank"),
        "final_status": finding.get("final_status"),
        "final_source": finding.get("final_source"),
        "final_reason": finding.get("final_reason"),
        "rule_id": rule_id(finding),
        "conflict_type": conflict_type(finding),
        "assertion_id": source.get("assertion_id"),
        "doc_id": source.get("doc_id"),
        "expected_candidate_conflict": bool(finding.get("expected_candidate_conflict")),
        "applicability_score": applicability.get("score"),
        "blocking_differences": applicability.get("blocking_differences") or [],
        "uncertain_dimensions": applicability.get("uncertain_dimensions") or [],
    }


def analyze(report: dict[str, Any], max_samples: int) -> dict[str, Any]:
    counts = Counter()
    fn_reasons = Counter()
    fp_reasons = Counter()
    fn_by_mutation = Counter()
    fp_by_mutation = Counter()
    fn_by_rule = Counter()
    fp_by_rule = Counter()
    samples: dict[str, list[dict[str, Any]]] = {"false_negatives": [], "false_positives": []}

    for case in report.get("cases", []):
        exp = expected(case)
        pred = predicted(case)
        counts["total"] += 1
        counts["expected_conflict"] += int(exp)
        counts["predicted_conflict"] += int(pred)
        if exp and pred:
            counts["tp"] += 1
        elif (not exp) and (not pred):
            counts["tn"] += 1
        elif exp and not pred:
            counts["fn"] += 1
            reason = classify_fn(case)
            fn_reasons[reason] += 1
            fn_by_mutation[case.get("mutation") or ""] += 1
            for finding in case.get("findings", []):
                if finding.get("expected_candidate_conflict") or not any(f.get("expected_candidate_conflict") for f in case.get("findings", [])):
                    fn_by_rule[rule_id(finding)] += 1
            if len(samples["false_negatives"]) < max_samples:
                samples["false_negatives"].append(
                    {
                        "case_id": case.get("case_id"),
                        "mutation": case.get("mutation"),
                        "reason": reason,
                        "final_status": case.get("final_status"),
                        "gold_existing_assertion_id": case.get("gold_existing_assertion_id"),
                        "findings": [finding_summary(f) for f in case.get("findings", [])[:5]],
                    }
                )
        elif (not exp) and pred:
            counts["fp"] += 1
            reason = classify_fp(case)
            fp_reasons[reason] += 1
            fp_by_mutation[case.get("mutation") or ""] += 1
            for finding in case.get("findings", []):
                if finding.get("final_status") == "conflict":
                    fp_by_rule[rule_id(finding)] += 1
            if len(samples["false_positives"]) < max_samples:
                samples["false_positives"].append(
                    {
                        "case_id": case.get("case_id"),
                        "mutation": case.get("mutation"),
                        "reason": reason,
                        "final_status": case.get("final_status"),
                        "findings": [finding_summary(f) for f in case.get("findings", []) if f.get("final_status") == "conflict"],
                    }
                )

    return {
        "counts": dict(counts),
        "fn_reasons": dict(fn_reasons),
        "fp_reasons": dict(fp_reasons),
        "fn_by_mutation": dict(fn_by_mutation),
        "fp_by_mutation": dict(fp_by_mutation),
        "fn_by_rule": dict(fn_by_rule),
        "fp_by_rule": dict(fp_by_rule),
        "samples": samples,
    }


def write_markdown(path: Path, analysis: dict[str, Any], report_path: Path) -> None:
    lines = [
        "# Final Report Failure Audit",
        "",
        f"- report: `{report_path}`",
        "",
        "## Counts",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for key, value in analysis["counts"].items():
        lines.append(f"| {key} | {value} |")

    for title, key in [
        ("False Negative Reasons", "fn_reasons"),
        ("False Positive Reasons", "fp_reasons"),
        ("False Negatives By Mutation", "fn_by_mutation"),
        ("False Positives By Mutation", "fp_by_mutation"),
        ("False Negatives By Rule", "fn_by_rule"),
        ("False Positives By Rule", "fp_by_rule"),
    ]:
        values = analysis.get(key) or {}
        if not values:
            continue
        lines.extend(["", f"## {title}", "", "| Item | Count |", "| --- | ---: |"])
        for item, count in sorted(values.items(), key=lambda pair: (-pair[1], pair[0])):
            lines.append(f"| {item or '-'} | {count} |")

    for title, key in [("False Negative Samples", "false_negatives"), ("False Positive Samples", "false_positives")]:
        values = analysis["samples"].get(key) or []
        if not values:
            continue
        lines.extend(["", f"## {title}", ""])
        for sample in values:
            lines.append(
                f"- `{sample['case_id']}` `{sample.get('mutation')}` reason `{sample.get('reason')}` "
                f"status `{sample.get('final_status')}`"
            )
            for finding in sample.get("findings", [])[:3]:
                lines.append(
                    f"  - rank `{finding.get('rank')}` status `{finding.get('final_status')}` "
                    f"rule `{finding.get('rule_id')}` type `{finding.get('conflict_type')}` "
                    f"assertion `{finding.get('assertion_id')}` reason `{finding.get('final_reason')}` "
                    f"app `{finding.get('applicability_score')}`"
                )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    report = json.loads(args.report_json.read_text(encoding="utf-8"))
    analysis = analyze(report, args.max_samples)
    args.out_json.write_text(json.dumps(analysis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_markdown(args.out_md, analysis, args.report_json)
    print(
        f"Done. fn={analysis['counts'].get('fn', 0)} fp={analysis['counts'].get('fp', 0)} -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
