#!/usr/bin/env python3
"""Analyze why mutated proposal gold labels were missed or over-promoted.

This script sits one level above evaluate_mutated_proposals.py. It reads the
evaluation report, per-proposal conflict reports and retrieval caches, then
classifies each expected conflict as:

- strict_tp: found as a red conflict;
- policy_left_yellow: surfaced, but left for verifier/human review;
- retrieval_miss: expected existing assertion was not in top-k retrieval cache;
- outside_rule_window: retrieved, but after max_rule_rank;
- rule_not_triggered: retrieved/analyzed pair did not produce possible_conflict;
- policy_suppressed: rule fired but routing/auto policy kept it from surfacing;
- unknown_miss: enough data was not available to classify.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from conflict_decision_policy import route_rule_result
from evaluate_applicability import row_to_assertion
from evaluate_rule_pipeline import auto_accept_finding, get_assertion_row
from evaluate_sqlite_retrieval import connect
from rule_engine import analyze_pair
from run_single_proposal_test import adjust_auto_accept_with_retrieval, raw_article_sub_findings


DEFAULT_EVAL_JSON = Path("synthetic_proposals_v1/eval_results/mutated_proposal_eval.json")
DEFAULT_OUT_JSON = Path("synthetic_proposals_v1/eval_results/mutated_failure_analysis.json")
DEFAULT_OUT_MD = Path("synthetic_proposals_v1/eval_results/MUTATED_FAILURE_ANALYSIS.md")
DEFAULT_DB = Path("legal_assertions.db")

POSITIVE_STATUSES = {"conflict", "needs_verifier", "uncertain"}
RED_STATUSES = {"conflict"}


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze mutated proposal evaluation failures.")
    parser.add_argument("--eval-json", type=Path, default=DEFAULT_EVAL_JSON)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--max-rule-rank", type=int, default=8)
    parser.add_argument("--as-of-date", default="2026-06-28")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    parser.add_argument("--max-samples", type=int, default=40)
    parser.add_argument("--provenance-gate-auto-final", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--provenance-gate-min-best-prior", type=float, default=8.0)
    parser.add_argument("--provenance-gate-prior-margin", type=float, default=2.0)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pct(num: int | float, den: int | float) -> float:
    return round((float(num) / float(den) * 100.0), 2) if den else 0.0


def report_stem(report_path: Path) -> str:
    name = report_path.name
    return name.removesuffix(".conflict_report.json")


def retrieval_cache_path(report_path: Path) -> Path:
    eval_dir = report_path.parent.parent
    return eval_dir / "pipeline_output" / f"{report_stem(report_path)}.retrieval_cache.json"


def assertions_path(report_path: Path) -> Path:
    eval_dir = report_path.parent.parent
    return eval_dir / "assertions" / f"{report_stem(report_path)}.assertions.json"


def proposal_article_from_id(assertion_id: str) -> str:
    if "_raw_article_" in assertion_id:
        return assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
    if "_article_" in assertion_id:
        return assertion_id.rsplit("_article_", 1)[-1].split("_", 1)[0]
    parts = assertion_id.rsplit("_", 2)
    return parts[1] if len(parts) == 3 else ""


def proposal_article(case: dict[str, Any]) -> str:
    proposal = case.get("proposal") or {}
    article = str(proposal.get("article_num") or "").strip()
    if article:
        return article
    return proposal_article_from_id(str(case.get("proposal_assertion_id") or ""))


def finding_existing_key(finding: dict[str, Any]) -> tuple[str, str, str]:
    src = finding.get("existing_source") or {}
    existing = finding.get("existing") or {}
    return (
        str(src.get("assertion_uid") or existing.get("assertion_uid") or ""),
        str(src.get("assertion_id") or existing.get("assertion_id") or existing.get("id") or ""),
        f"{src.get('doc_id') or existing.get('doc_id') or ''}::{src.get('article_num') or existing.get('article_num') or ''}",
    )


def expected_matches_candidate(expected: dict[str, Any], candidate: dict[str, Any]) -> bool:
    if expected.get("existing_assertion_uid") and expected.get("existing_assertion_uid") == candidate.get("assertion_uid"):
        return True
    if expected.get("existing_assertion_id") and expected.get("existing_assertion_id") == candidate.get("assertion_id"):
        return True
    return (
        bool(expected.get("existing_doc_id") and expected.get("existing_article"))
        and str(expected.get("existing_doc_id")) == str(candidate.get("doc_id"))
        and str(expected.get("existing_article")) == str(candidate.get("article_num"))
    )


def expected_matches_finding(expected: dict[str, Any], finding: dict[str, Any]) -> bool:
    uid, assertion_id, doc_article = finding_existing_key(finding)
    if expected.get("existing_assertion_uid") and expected.get("existing_assertion_uid") == uid:
        return True
    if expected.get("existing_assertion_id") and expected.get("existing_assertion_id") == assertion_id:
        return True
    return doc_article == f"{expected.get('existing_doc_id')}::{expected.get('existing_article')}"


def load_cache_items(path: Path) -> dict[str, list[dict[str, Any]]]:
    if not path.exists():
        return {}
    payload = read_json(path)
    out = {}
    for key, item in (payload.get("items") or {}).items():
        out[str(key)] = list(item.get("candidates") or [])
    return out


def load_assertions(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    assertions = read_json(path)
    return {str(item.get("id") or item.get("assertion_id") or ""): item for item in assertions if isinstance(item, dict)}


def case_by_article(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out = {}
    for case in report.get("cases") or []:
        article = proposal_article(case)
        if article:
            out[article] = case
    return out


def mutation_id_set(matches: list[dict[str, Any]]) -> set[str]:
    return {str((item.get("expected") or {}).get("mutation_id") or "") for item in matches}


def prediction_for_mutation(matches: list[dict[str, Any]], mutation_id: str) -> dict[str, Any] | None:
    for item in matches:
        if str((item.get("expected") or {}).get("mutation_id") or "") == mutation_id:
            return item.get("predicted") or {}
    return None


def find_candidate(expected: dict[str, Any], candidates: list[dict[str, Any]]) -> tuple[int | None, dict[str, Any] | None]:
    for index, candidate in enumerate(candidates, 1):
        if expected_matches_candidate(expected, candidate):
            return index, candidate
    return None, None


def find_report_finding(expected: dict[str, Any], case: dict[str, Any] | None) -> dict[str, Any] | None:
    if not case:
        return None
    for finding in case.get("findings") or []:
        if expected_matches_finding(expected, finding):
            return finding
    return None


def compact(value: Any, limit: int = 220) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def classify_unmatched(
    *,
    con: Any,
    expected: dict[str, Any],
    case: dict[str, Any] | None,
    proposal_assertions: dict[str, dict[str, Any]],
    cached_candidates: list[dict[str, Any]],
    report: dict[str, Any],
    args: argparse.Namespace,
) -> dict[str, Any]:
    finding = find_report_finding(expected, case)
    if finding and finding.get("final_status") in POSITIVE_STATUSES:
        return {
            "category": "matching_bug_or_type_mismatch",
            "detail": f"finding_status={finding.get('final_status')}",
            "finding_status": finding.get("final_status"),
            "rule_id": (finding.get("rule_result") or {}).get("rule_id") or "",
            "route_reason": finding.get("final_reason") or "",
        }

    rank, candidate = find_candidate(expected, cached_candidates)
    if candidate is None:
        return {
            "category": "retrieval_miss",
            "detail": "expected assertion not in top-k retrieval cache",
            "retrieved_candidates": len(cached_candidates),
        }
    if rank and rank > args.max_rule_rank:
        return {
            "category": "outside_rule_window",
            "detail": f"retrieved_rank={rank} max_rule_rank={args.max_rule_rank}",
            "retrieved_rank": rank,
            "retrieval": candidate,
        }

    if not case:
        return {
            "category": "unknown_miss",
            "detail": "proposal case not present in report",
            "retrieved_rank": rank,
            "retrieval": candidate,
        }

    proposal_id = str(case.get("proposal_assertion_id") or "")
    proposal = proposal_assertions.get(proposal_id) or case.get("proposal") or {}
    if not proposal:
        return {
            "category": "unknown_miss",
            "detail": f"proposal assertion not found: {proposal_id}",
            "retrieved_rank": rank,
            "retrieval": candidate,
        }

    try:
        row = get_assertion_row(con, str(candidate.get("assertion_uid") or expected.get("existing_assertion_uid") or ""))
        existing = row_to_assertion(row)
        rule_result = analyze_pair(proposal, existing, args.as_of_date)
        sub_findings = raw_article_sub_findings(proposal, row, existing)
        accepted, auto_reason = auto_accept_finding(rule_result, int(rank or 9999))
        accepted, auto_reason = adjust_auto_accept_with_retrieval(
            proposal,
            candidate,
            existing,
            rule_result,
            int(rank or 9999),
            accepted,
            auto_reason,
            args,
            report.get("doc_context_priors") or {},
            sub_findings,
        )
        route = route_rule_result(rule_result, accepted)
    except Exception as exc:  # pragma: no cover - diagnostic path
        return {
            "category": "unknown_miss",
            "detail": f"diagnostic_error={type(exc).__name__}: {exc}",
            "retrieved_rank": rank,
            "retrieval": candidate,
        }

    if rule_result.get("preliminary_verdict") != "possible_conflict":
        category = "rule_not_triggered"
    elif route.get("route") in {"ignore", "no_conflict"}:
        category = "policy_suppressed"
    else:
        category = "finding_creation_gap"

    return {
        "category": category,
        "detail": rule_result.get("reason") or route.get("reason") or "",
        "retrieved_rank": rank,
        "retrieval": candidate,
        "rule_id": rule_result.get("rule_id") or "",
        "conflict_type": rule_result.get("conflict_type") or "",
        "preliminary_verdict": rule_result.get("preliminary_verdict") or "",
        "rule_confidence": rule_result.get("confidence"),
        "applicability_score": ((rule_result.get("applicability") or {}).get("score")),
        "blocking_differences": ((rule_result.get("applicability") or {}).get("blocking_differences") or []),
        "auto_accepted": accepted,
        "auto_reason": auto_reason,
        "route": route.get("route") or "",
        "route_reason": route.get("reason") or "",
        "sub_findings_count": len(sub_findings),
        "sub_finding_reasons": sorted(
            {
                str(reason)
                for sub in sub_findings
                for reason in (sub.get("reasons") or [])
            }
        ),
    }


def classify_doc(con: Any, doc: dict[str, Any], args: argparse.Namespace) -> list[dict[str, Any]]:
    report_path = Path(str(doc.get("report_path") or ""))
    report = read_json(report_path) if report_path.exists() else {}
    cache_items = load_cache_items(retrieval_cache_path(report_path))
    proposal_assertions = load_assertions(assertions_path(report_path))
    cases = case_by_article(report)
    strict_ids = mutation_id_set(doc.get("strict_matches") or [])
    surfaced_ids = mutation_id_set(doc.get("surfaced_matches") or [])
    rows: list[dict[str, Any]] = []

    expected_conflicts = []
    expected_conflicts.extend((match.get("expected") or {}) for match in doc.get("strict_matches") or [])
    expected_conflicts.extend((match.get("expected") or {}) for match in doc.get("surfaced_matches") or [])
    expected_conflicts.extend(doc.get("surfaced_unmatched") or [])
    seen = set()
    deduped = []
    for item in expected_conflicts:
        mutation_id = str(item.get("mutation_id") or "")
        if mutation_id and mutation_id not in seen:
            seen.add(mutation_id)
            deduped.append(item)

    for expected in deduped:
        mutation_id = str(expected.get("mutation_id") or "")
        article = str(expected.get("proposal_article") or "")
        case = cases.get(article)
        proposal_id = str((case or {}).get("proposal_assertion_id") or "")
        cached_candidates = cache_items.get(proposal_id) or []
        predicted = prediction_for_mutation(doc.get("strict_matches") or [], mutation_id)
        if mutation_id in strict_ids:
            category = "strict_tp"
            diagnostic = {
                "category": category,
                "detail": "found as red conflict",
                "finding_status": (predicted or {}).get("status") or "conflict",
                "rule_id": (predicted or {}).get("rule_id") or "",
                "route_reason": (predicted or {}).get("final_reason") or "",
            }
        elif mutation_id in surfaced_ids:
            predicted = prediction_for_mutation(doc.get("surfaced_matches") or [], mutation_id)
            diagnostic = {
                "category": "policy_left_yellow",
                "detail": "surfaced as candidate, not red conflict",
                "finding_status": (predicted or {}).get("status") or "",
                "rule_id": (predicted or {}).get("rule_id") or "",
                "route_reason": (predicted or {}).get("final_reason") or "",
                "retrieved_rank": (predicted or {}).get("rank"),
            }
        else:
            diagnostic = classify_unmatched(
                con=con,
                expected=expected,
                case=case,
                proposal_assertions=proposal_assertions,
                cached_candidates=cached_candidates,
                report=report,
                args=args,
            )
        rows.append(
            {
                "filename": doc.get("filename"),
                "case_id": doc.get("case_id"),
                "mutation_id": mutation_id,
                "mutation_type": expected.get("mutation_type") or expected.get("conflict_type") or "",
                "expected_rule_id": expected.get("rule_id") or "",
                "proposal_article": article,
                "existing_assertion_uid": expected.get("existing_assertion_uid") or "",
                "existing_assertion_id": expected.get("existing_assertion_id") or "",
                "existing_doc_id": expected.get("existing_doc_id") or "",
                "existing_article": expected.get("existing_article") or "",
                "proposal_span": expected.get("proposal_span") or "",
                "existing_span": expected.get("existing_span") or "",
                **diagnostic,
            }
        )

    for fp in doc.get("red_false_positives") or []:
        rows.append(
            {
                "filename": doc.get("filename"),
                "case_id": doc.get("case_id"),
                "mutation_id": "",
                "mutation_type": "red_false_positive",
                "category": "red_false_positive",
                "detail": fp.get("final_reason") or "",
                "proposal_article": fp.get("proposal_article") or "",
                "existing_assertion_uid": fp.get("existing_assertion_uid") or "",
                "existing_assertion_id": fp.get("existing_assertion_id") or "",
                "existing_doc_id": fp.get("existing_doc_id") or "",
                "existing_article": fp.get("existing_article") or "",
                "rule_id": fp.get("rule_id") or "",
                "conflict_type": fp.get("conflict_type") or "",
                "retrieved_rank": fp.get("rank"),
                "finding_status": fp.get("status") or "",
            }
        )
    return rows


def summarize(rows: list[dict[str, Any]], args: argparse.Namespace) -> dict[str, Any]:
    counts = Counter(row["category"] for row in rows)
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    by_rule: dict[str, Counter[str]] = defaultdict(Counter)
    by_detail: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        mutation = str(row.get("mutation_type") or "")
        category = str(row.get("category") or "")
        by_mutation[mutation][category] += 1
        rule = str(row.get("rule_id") or row.get("expected_rule_id") or "")
        if rule:
            by_rule[rule][category] += 1
        detail = compact(row.get("route_reason") or row.get("detail") or "", 120)
        if detail:
            by_detail[detail][category] += 1
    expected_total = sum(1 for row in rows if row.get("category") != "red_false_positive")
    strict_tp = counts.get("strict_tp", 0)
    surfaced = strict_tp + counts.get("policy_left_yellow", 0)
    return {
        "eval_json": str(args.eval_json),
        "db": str(args.db),
        "counts": dict(counts),
        "metrics": {
            "strict_recall_red": pct(strict_tp, expected_total),
            "surfaced_recall_red_or_yellow": pct(surfaced, expected_total),
            "expected_conflicts": expected_total,
            "red_false_positives": counts.get("red_false_positive", 0),
        },
        "by_mutation": {key: dict(value) for key, value in sorted(by_mutation.items())},
        "by_rule": {key: dict(value) for key, value in sorted(by_rule.items())},
        "by_detail": {key: dict(value) for key, value in sorted(by_detail.items(), key=lambda item: (-sum(item[1].values()), item[0]))[:80]},
        "samples": rows[: args.max_samples],
        "failure_samples": [row for row in rows if row.get("category") not in {"strict_tp", "policy_left_yellow"}][: args.max_samples],
    }


def write_markdown(path: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Mutated Failure Analysis",
        "",
        f"- eval_json: `{summary['eval_json']}`",
        f"- db: `{summary['db']}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in summary["metrics"].items():
        suffix = "%" if key.endswith("recall_red") or key.endswith("yellow") else ""
        lines.append(f"| {key} | {value}{suffix} |")

    lines.extend(["", "## Categories", "", "| Category | Count |", "| --- | ---: |"])
    for key, value in sorted(summary["counts"].items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{key}` | {value} |")

    lines.extend(["", "## By Mutation", "", "| Mutation | Categories |", "| --- | --- |"])
    for mutation, stats in summary["by_mutation"].items():
        rendered = ", ".join(f"`{key}`={value}" for key, value in sorted(stats.items(), key=lambda item: (-item[1], item[0])))
        lines.append(f"| `{mutation}` | {rendered} |")

    lines.extend(["", "## By Rule", "", "| Rule | Categories |", "| --- | --- |"])
    for rule, stats in summary["by_rule"].items():
        rendered = ", ".join(f"`{key}`={value}" for key, value in sorted(stats.items(), key=lambda item: (-item[1], item[0])))
        lines.append(f"| `{rule}` | {rendered} |")

    if summary.get("failure_samples"):
        lines.extend(["", "## Failure Samples", ""])
        for row in summary["failure_samples"]:
            lines.append(
                f"- `{row.get('category')}` `{row.get('filename')}` mutation `{row.get('mutation_type')}` "
                f"article `{row.get('proposal_article')}` existing `{row.get('existing_doc_id')}`/"
                f"`{row.get('existing_article')}` rank `{row.get('retrieved_rank', '')}` "
                f"rule `{row.get('rule_id') or row.get('expected_rule_id')}`: {compact(row.get('detail') or row.get('route_reason'), 180)}"
            )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    payload = read_json(args.eval_json)
    con = connect(args.db)
    rows: list[dict[str, Any]] = []
    for doc in payload.get("documents") or []:
        rows.extend(classify_doc(con, doc, args))
    summary = summarize(rows, args)
    write_json(args.out_json, {"summary": summary, "items": rows})
    write_markdown(args.out_md, summary)
    print(
        f"Done. expected={summary['metrics']['expected_conflicts']} "
        f"strict_recall={summary['metrics']['strict_recall_red']}% "
        f"surfaced_recall={summary['metrics']['surfaced_recall_red_or_yellow']}% -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
