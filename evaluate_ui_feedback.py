#!/usr/bin/env python3
"""Evaluate UI feedback stored in the local SQLite database.

The UI database remains the source of truth. This script reads feedback rows,
joins them to the same normalized report items shown in the UI, and writes a
small metrics report that can be rerun after algorithm changes.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from ui_app import is_strong_display_candidate, normalize_report


DEFAULT_DB = Path("ui_analyses.db")
DEFAULT_OUT_JSON = Path("ui_feedback_eval.json")
DEFAULT_OUT_MD = Path("UI_FEEDBACK_EVAL.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate UI feedback from SQLite.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--analysis-id", action="append", default=[], help="Limit to one or more analysis IDs.")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def read_report(row: dict[str, Any]) -> dict[str, Any] | None:
    if row.get("report_json"):
        return json.loads(row["report_json"])
    run_dir = Path(row.get("run_dir") or "")
    report_path = run_dir / "conflict_report.json"
    if report_path.exists():
        return json.loads(report_path.read_text(encoding="utf-8"))
    return None


def pct(num: int, den: int) -> float | None:
    if not den:
        return None
    return round(num * 100.0 / den, 2)


def rate(counter: Counter[str], positive: str = "confirmed") -> dict[str, Any]:
    decided = counter.get("confirmed", 0) + counter.get("false_positive", 0)
    return {
        "confirmed": counter.get("confirmed", 0),
        "false_positive": counter.get("false_positive", 0),
        "uncertain": counter.get("uncertain", 0),
        "other": sum(v for k, v in counter.items() if k not in {"confirmed", "false_positive", "uncertain"}),
        "decided": decided,
        "positive_rate_percent": pct(counter.get(positive, 0), decided),
    }


def pair_model_score_range(score: Any) -> str:
    try:
        value = float(score)
    except (TypeError, ValueError):
        return "missing"
    if value < 0.4763613131:
        return "<0.476"
    if value < 0.5199362785:
        return "0.476-0.520"
    if value < 0.70:
        return "0.520-0.700"
    if value < 0.85:
        return "0.700-0.850"
    if value < 0.90:
        return "0.850-0.900"
    if value < 0.95:
        return "0.900-0.950"
    return ">=0.950"


def has_pair_model_data(pair_model: Any) -> bool:
    if not isinstance(pair_model, dict) or not pair_model:
        return False
    return any(
        pair_model.get(key) not in (None, "", {}, [])
        for key in ("score", "stack_score", "tfidf_score", "bert_score", "bucket", "model_name", "error")
    )


def pair_model_bucket(finding: dict[str, Any]) -> str:
    pair_model = finding.get("pair_model_assessment") if isinstance(finding, dict) else {}
    if not has_pair_model_data(pair_model):
        return "missing"
    if pair_model.get("error"):
        return "error"
    return str(pair_model.get("bucket") or "unknown")


def finding_index(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    normalized = normalize_report(report)
    index: dict[str, dict[str, Any]] = {}
    for bucket in ("conflicts", "candidates", "formal"):
        for item in normalized.get(bucket) or []:
            enriched = dict(item)
            enriched["ui_bucket"] = bucket
            enriched["match_scope"] = "visible"
            index[str(item.get("id") or "")] = enriched
    return index


def proposal_article(case: dict[str, Any], finding: dict[str, Any]) -> str:
    proposal = finding.get("proposal") or case.get("proposal") or {}
    article = str(proposal.get("article_num") or "").strip()
    if article:
        return article
    assertion_id = str(case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "")
    if "_raw_article_" in assertion_id:
        return assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
    article_match = re.search(r"_([0-9]+[A-Za-z]?)_\d+(?:_|$)", assertion_id)
    return article_match.group(1) if article_match else ""


def raw_finding_index(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Index every raw finding by the same generated ID scheme used by the UI.

    This preserves older feedback for findings that later became hidden behind
    duplicate grouping.
    """

    index: dict[str, dict[str, Any]] = {}
    raw_count = 0
    for case in report.get("cases") or []:
        for finding in case.get("findings") or []:
            raw_count += 1
            status = str(finding.get("final_status") or "")
            rule = finding.get("rule_result") or {}
            src = finding.get("existing_source") or {}
            evidence = finding.get("evidence") or {}
            retrieval = finding.get("retrieval") or {}
            pair_model = finding.get("pair_model_assessment") or {}
            item = {
                "id": f"{status.upper()}_{raw_count:04d}",
                "kind": "substantive",
                "status": status,
                "severity": "red" if status == "conflict" else "yellow",
                "proposal_article": proposal_article(case, finding),
                "existing_doc_id": src.get("doc_id") or "",
                "existing_article": src.get("article_num") or "",
                "type": rule.get("conflict_type") or rule.get("rule_id") or "",
                "rule_id": rule.get("rule_id") or "",
                "proposal_quote": evidence.get("proposal_quote") or "",
                "existing_quote": evidence.get("existing_quote") or "",
                "slot_diffs": rule.get("slot_diffs") or [],
                "rank": finding.get("rank"),
                "source_similarity": retrieval.get("source_similarity_score"),
                "score": retrieval.get("score"),
                "doc_prior_score": retrieval.get("doc_prior_score"),
                "pair_model_assessment": {
                    "score": pair_model.get("score") if isinstance(pair_model, dict) else None,
                    "score_kind": pair_model.get("score_kind") if isinstance(pair_model, dict) else "",
                    "tfidf_score": pair_model.get("tfidf_score") if isinstance(pair_model, dict) else None,
                    "bert_score": pair_model.get("bert_score") if isinstance(pair_model, dict) else None,
                    "stack_score": pair_model.get("stack_score") if isinstance(pair_model, dict) else None,
                    "stack_mode": pair_model.get("stack_mode") if isinstance(pair_model, dict) else "",
                    "stack_strategy": pair_model.get("stack_strategy") if isinstance(pair_model, dict) else "",
                    "stack_weight_bert": pair_model.get("stack_weight_bert") if isinstance(pair_model, dict) else None,
                    "bucket": pair_model.get("bucket") if isinstance(pair_model, dict) else "",
                    "model_name": pair_model.get("model_name") if isinstance(pair_model, dict) else "",
                    "thresholds": pair_model.get("thresholds") if isinstance(pair_model, dict) else {},
                    "tfidf_model_name": pair_model.get("tfidf_model_name") if isinstance(pair_model, dict) else "",
                    "bert_model_dir": pair_model.get("bert_model_dir") if isinstance(pair_model, dict) else "",
                    "device": pair_model.get("device") if isinstance(pair_model, dict) else "",
                    "error": pair_model.get("error") if isinstance(pair_model, dict) else "",
                },
            }
            if is_strong_display_candidate(item):
                item["status"] = "strong_candidate"
                item["severity"] = "red"
            item["ui_bucket"] = "conflicts" if item["severity"] == "red" else "candidates"
            item["match_scope"] = "raw_report"
            index[item["id"]] = item
    return index


def find_feedback_target(index: dict[str, dict[str, Any]], finding_id: str) -> dict[str, Any] | None:
    return index.get(finding_id)


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    analysis_filter = set(args.analysis_id or [])

    analyses: dict[str, dict[str, Any]] = {}
    for row in con.execute("SELECT * FROM analyses ORDER BY updated_at"):
        item = row_to_dict(row)
        if analysis_filter and item["id"] not in analysis_filter:
            continue
        analyses[item["id"]] = item

    analysis_versions = Counter(str(item.get("algorithm_version") or "unknown") for item in analyses.values())

    feedback_rows = []
    for row in con.execute("SELECT * FROM feedback ORDER BY updated_at"):
        item = row_to_dict(row)
        if analysis_filter and item["analysis_id"] not in analysis_filter:
            continue
        feedback_rows.append(item)

    report_indexes: dict[str, dict[str, dict[str, Any]]] = {}
    missing_reports = []
    for analysis_id, analysis in analyses.items():
        report = read_report(analysis)
        if not report:
            missing_reports.append(
                {
                    "analysis_id": analysis_id,
                    "title": analysis.get("title") or "",
                    "status": analysis.get("status") or "",
                    "run_dir": analysis.get("run_dir") or "",
                }
            )
            continue
        visible = finding_index(report)
        raw = raw_finding_index(report)
        merged = dict(raw)
        merged.update(visible)
        report_indexes[analysis_id] = merged

    verdicts = Counter()
    kind_counts = Counter()
    feedback_versions = Counter()
    feedback_llm_enabled = Counter()
    bucket_verdicts: dict[str, Counter[str]] = defaultdict(Counter)
    type_verdicts: dict[str, Counter[str]] = defaultdict(Counter)
    rule_verdicts: dict[str, Counter[str]] = defaultdict(Counter)
    pair_model_bucket_verdicts: dict[str, Counter[str]] = defaultdict(Counter)
    pair_model_score_verdicts: dict[str, Counter[str]] = defaultdict(Counter)
    match_scopes = Counter()
    llm_human_matrix: Counter[str] = Counter()
    unmatched_feedback = []
    reviewed_items = []

    for fb in feedback_rows:
        verdict = str(fb.get("verdict") or "")
        kind = str(fb.get("finding_kind") or "")
        verdicts[verdict] += 1
        kind_counts[kind] += 1

        analysis_id = str(fb.get("analysis_id") or "")
        finding_id = str(fb.get("finding_id") or "")
        analysis_row = analyses.get(analysis_id, {})
        algorithm_version = str(analysis_row.get("algorithm_version") or "unknown")
        llm_enabled = bool(analysis_row.get("llm_enabled") or False)
        feedback_versions[algorithm_version] += 1
        feedback_llm_enabled[str(llm_enabled).lower()] += 1
        snapshot_json = fb.get("finding_snapshot_json") or ""
        finding = None
        if snapshot_json:
            finding = json.loads(snapshot_json)
            finding["match_scope"] = "feedback_snapshot"
        if not finding:
            finding = find_feedback_target(report_indexes.get(analysis_id, {}), finding_id)
        if not finding:
            unmatched_feedback.append(fb)
            continue

        match_scopes[str(finding.get("match_scope") or "")] += 1
        bucket = str(finding.get("ui_bucket") or "")
        finding_type = str(finding.get("type") or finding.get("category") or "")
        rule_id = str(finding.get("rule_id") or "")
        bucket_verdicts[bucket][verdict] += 1
        type_verdicts[finding_type][verdict] += 1
        if rule_id:
            rule_verdicts[rule_id][verdict] += 1
        substantive = (finding.get("kind") == "substantive") or bool(finding.get("pair_model_assessment"))
        pair_model_assessment = finding.get("pair_model_assessment") if isinstance(finding.get("pair_model_assessment"), dict) else {}
        if substantive:
            pm_bucket = pair_model_bucket(finding)
            pm_range = pair_model_score_range(pair_model_assessment.get("score") if pair_model_assessment else None)
            pair_model_bucket_verdicts[pm_bucket][verdict] += 1
            pair_model_score_verdicts[pm_range][verdict] += 1
        algorithm_assessment = finding.get("algorithm_assessment") or {}
        llm_assessment = finding.get("llm_assessment") or {}
        llm_verdict = str(llm_assessment.get("verdict") or "not_run")
        llm_human_matrix[f"{verdict}|{llm_verdict}"] += 1
        reviewed_items.append(
            {
                "analysis_id": analysis_id,
                "analysis_title": analyses.get(analysis_id, {}).get("title") or "",
                "algorithm_version": algorithm_version,
                "prompt_version": analysis_row.get("prompt_version") or "",
                "llm_model": analysis_row.get("llm_model") or "",
                "llm_enabled": llm_enabled,
                "finding_id": finding_id,
                "finding_kind": kind,
                "ui_bucket": bucket,
                "verdict": verdict,
                "note": fb.get("note") or "",
                "type": finding_type,
                "rule_id": rule_id,
                "proposal_article": finding.get("proposal_article") or "",
                "existing_doc_id": finding.get("existing_doc_id") or "",
                "existing_article": finding.get("existing_article") or "",
                "status": finding.get("status") or "",
                "severity": finding.get("severity") or "",
                "match_scope": finding.get("match_scope") or "",
                "algorithm_assessment": algorithm_assessment,
                "llm_assessment": llm_assessment,
                "pair_model_assessment": pair_model_assessment or {},
            }
        )

    pair_model_feedback_total = sum(sum(counter.values()) for key, counter in pair_model_bucket_verdicts.items() if key != "missing")
    summary = {
        "db": str(args.db),
        "analyses_considered": len(analyses),
        "analyses_with_reports": len(report_indexes),
        "feedback_total": len(feedback_rows),
        "feedback_matched_to_report_findings": len(reviewed_items),
        "feedback_unmatched": len(unmatched_feedback),
        "feedback_with_pair_model": pair_model_feedback_total,
        "missing_report_count": len(missing_reports),
        "verdicts": dict(verdicts),
        "finding_kinds": dict(kind_counts),
        "analysis_versions": dict(analysis_versions),
        "feedback_by_algorithm_version": dict(feedback_versions),
        "feedback_by_llm_enabled": dict(feedback_llm_enabled),
        "red_precision_percent": rate(bucket_verdicts["conflicts"])["positive_rate_percent"],
        "yellow_confirmation_rate_percent": rate(bucket_verdicts["candidates"])["positive_rate_percent"],
        "formal_confirmation_rate_percent": rate(bucket_verdicts["formal"])["positive_rate_percent"],
        "match_scopes": dict(match_scopes),
        "llm_human_matrix": dict(llm_human_matrix),
    }

    llm_rejected_human_confirmed = [
        item
        for item in reviewed_items
        if item["verdict"] == "confirmed"
        and str((item.get("llm_assessment") or {}).get("verdict") or "") in {"no_conflict", "uncertain"}
    ]
    llm_confirmed_human_fp = [
        item
        for item in reviewed_items
        if item["verdict"] == "false_positive"
        and str((item.get("llm_assessment") or {}).get("verdict") or "") == "conflict"
    ]

    return {
        "summary": summary,
        "by_ui_bucket": {key: rate(counter) for key, counter in sorted(bucket_verdicts.items())},
        "by_type": {key or "(missing)": rate(counter) for key, counter in sorted(type_verdicts.items())},
        "by_rule_id": {key: rate(counter) for key, counter in sorted(rule_verdicts.items())},
        "by_pair_model_bucket": {key: rate(counter) for key, counter in sorted(pair_model_bucket_verdicts.items())},
        "by_pair_model_score_range": {key: rate(counter) for key, counter in sorted(pair_model_score_verdicts.items())},
        "reviewed_items": reviewed_items,
        "llm_rejected_human_confirmed": llm_rejected_human_confirmed,
        "llm_confirmed_human_false_positive": llm_confirmed_human_fp,
        "unmatched_feedback": unmatched_feedback,
        "missing_reports": missing_reports,
    }


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def article_suffix(item: dict[str, Any]) -> str:
    article = str(item.get("proposal_article") or "").strip()
    return f" čl. {article}" if article else ""


def write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    lines = [
        "# UI Feedback Evaluation",
        "",
        "## Summary",
        "",
        f"- DB: `{summary['db']}`",
        f"- Analyses considered: {summary['analyses_considered']}",
        f"- Analyses with reports: {summary['analyses_with_reports']}",
        f"- Feedback total: {summary['feedback_total']}",
        f"- Matched to report findings: {summary['feedback_matched_to_report_findings']}",
        f"- Unmatched feedback: {summary['feedback_unmatched']}",
        f"- Feedback with pair model: {summary['feedback_with_pair_model']}",
        f"- Missing reports: {summary['missing_report_count']}",
        f"- Analysis versions: {summary['analysis_versions']}",
        f"- Feedback by algorithm version: {summary['feedback_by_algorithm_version']}",
        f"- Feedback by LLM enabled: {summary['feedback_by_llm_enabled']}",
        f"- Red precision: {summary['red_precision_percent'] if summary['red_precision_percent'] is not None else 'n/a'}%",
        f"- Yellow confirmation rate: {summary['yellow_confirmation_rate_percent'] if summary['yellow_confirmation_rate_percent'] is not None else 'n/a'}%",
        f"- Formal confirmation rate: {summary['formal_confirmation_rate_percent'] if summary['formal_confirmation_rate_percent'] is not None else 'n/a'}%",
        f"- Match scopes: {summary['match_scopes']}",
        f"- Human/LLM matrix: {summary['llm_human_matrix']}",
        "",
        "## By UI Bucket",
        "",
        "| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for bucket, data in payload["by_ui_bucket"].items():
        rate_value = data["positive_rate_percent"]
        lines.append(
            f"| {bucket} | {data['confirmed']} | {data['false_positive']} | {data['uncertain']} | {data['decided']} | {rate_value if rate_value is not None else 'n/a'}% |"
        )

    lines.extend(
        [
            "",
            "## By Pair Model Bucket",
            "",
            "| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for bucket, data in payload["by_pair_model_bucket"].items():
        rate_value = data["positive_rate_percent"]
        lines.append(
            f"| {bucket} | {data['confirmed']} | {data['false_positive']} | {data['uncertain']} | {data['decided']} | {rate_value if rate_value is not None else 'n/a'}% |"
        )

    lines.extend(
        [
            "",
            "## By Pair Model Score Range",
            "",
            "| Score range | Confirmed | False positive | Uncertain | Decided | Positive rate |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for score_range, data in payload["by_pair_model_score_range"].items():
        rate_value = data["positive_rate_percent"]
        lines.append(
            f"| {score_range} | {data['confirmed']} | {data['false_positive']} | {data['uncertain']} | {data['decided']} | {rate_value if rate_value is not None else 'n/a'}% |"
        )

    lines.extend(
        [
            "",
            "## By Type",
            "",
            "| Type | Confirmed | False positive | Uncertain | Decided | Positive rate |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for finding_type, data in payload["by_type"].items():
        rate_value = data["positive_rate_percent"]
        lines.append(
            f"| {finding_type} | {data['confirmed']} | {data['false_positive']} | {data['uncertain']} | {data['decided']} | {rate_value if rate_value is not None else 'n/a'}% |"
        )

    false_positives = [item for item in payload["reviewed_items"] if item["verdict"] == "false_positive"]
    if false_positives:
        lines.extend(["", "## False Positives", ""])
        for item in false_positives[:30]:
            note = f" - {item['note']}" if item.get("note") else ""
            lines.append(
                f"- `{item['analysis_id']}` `{item['finding_id']}` {item['ui_bucket']} {item['type']}{article_suffix(item)}{note}"
            )

    llm_rejected = payload.get("llm_rejected_human_confirmed") or []
    if llm_rejected:
        lines.extend(["", "## LLM Rejected Human-Confirmed", ""])
        for item in llm_rejected[:30]:
            llm = item.get("llm_assessment") or {}
            lines.append(
                f"- `{item['analysis_id']}` `{item['finding_id']}` {item['ui_bucket']} {item['type']}{article_suffix(item)} LLM `{llm.get('verdict')}`"
            )

    llm_fp = payload.get("llm_confirmed_human_false_positive") or []
    if llm_fp:
        lines.extend(["", "## LLM Confirmed Human-FP", ""])
        for item in llm_fp[:30]:
            lines.append(
                f"- `{item['analysis_id']}` `{item['finding_id']}` {item['ui_bucket']} {item['type']}{article_suffix(item)}"
            )

    unmatched = payload.get("unmatched_feedback") or []
    if unmatched:
        lines.extend(["", "## Unmatched Feedback", ""])
        for item in unmatched[:30]:
            lines.append(f"- `{item['analysis_id']}` `{item['finding_id']}` {item['verdict']}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    payload = evaluate(args)
    write_json(args.out_json, payload)
    write_markdown(args.out_md, payload)
    print(f"Wrote {args.out_json}")
    print(f"Wrote {args.out_md}")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
