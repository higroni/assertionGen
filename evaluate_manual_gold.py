#!/usr/bin/env python3
"""Evaluate real-proposal conflict reports against a manual gold file.

The gold file is intentionally small and human-editable. It can be bootstrapped
from current reports, then reviewed by a legal/domain reviewer.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


DEFAULT_REPORT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_newalgo")
DEFAULT_GOLD = Path("manual_gold_conflicts.json")
DEFAULT_OUT_JSON = Path("manual_gold_eval.json")
DEFAULT_OUT_MD = Path("MANUAL_GOLD_EVAL.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate manual real-proposal conflict reports.")
    parser.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    parser.add_argument("--report-root", type=Path, default=DEFAULT_REPORT_ROOT)
    parser.add_argument("--report", action="append", type=Path, default=[])
    parser.add_argument("--bootstrap", action="store_true", help="Create/update a gold candidate file from report final conflicts.")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def report_paths(args: argparse.Namespace) -> list[Path]:
    if args.report:
        return args.report
    return sorted(args.report_root.glob("*.conflict_report.json"))


def doc_id_from_report(path: Path, payload: dict[str, Any]) -> str:
    txt = str(payload.get("proposal_txt") or "")
    if txt:
        return Path(txt).stem
    return path.name.replace(".conflict_report.json", "")


def proposal_article(case: dict[str, Any], finding: dict[str, Any]) -> str:
    proposal = finding.get("proposal") or case.get("proposal") or {}
    article = str(proposal.get("article_num") or "").strip()
    if article:
        return article
    assertion_id = str(case.get("proposal_assertion_id") or "")
    if "_raw_article_" in assertion_id:
        return assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
    parts = assertion_id.split("_")
    return parts[-2] if len(parts) >= 2 else ""


def finding_key(item: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(item.get("proposal_article") or ""),
        str(item.get("existing_doc_id") or ""),
        str(item.get("existing_article") or ""),
        str(item.get("conflict_type") or item.get("rule_id") or ""),
    )


def relaxed_key(item: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(item.get("proposal_article") or ""),
        str(item.get("existing_doc_id") or ""),
        str(item.get("existing_article") or ""),
    )


MATERIAL_COMPATIBLE_TYPES = {
    "changed_norm_subject",
    "changed_competent_institution",
    "deadline_conflict",
}


def conflict_types_compatible(expected: dict[str, Any], predicted: dict[str, Any]) -> bool:
    expected_type = str(expected.get("conflict_type") or expected.get("rule_id") or "")
    predicted_type = str(predicted.get("conflict_type") or predicted.get("rule_id") or "")
    if expected_type == predicted_type:
        return True
    if "material_norm_text_changed" in {expected_type, predicted_type}:
        other = predicted_type if expected_type == "material_norm_text_changed" else expected_type
        return other in MATERIAL_COMPATIBLE_TYPES
    return False


def match_expected_predicted(
    expected: list[dict[str, Any]], predicted: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    unmatched_expected = set(range(len(expected)))
    unmatched_predicted = set(range(len(predicted)))
    tp: list[dict[str, Any]] = []

    for expected_index, expected_item in enumerate(expected):
        for predicted_index, predicted_item in enumerate(predicted):
            if predicted_index not in unmatched_predicted:
                continue
            if finding_key(expected_item) != finding_key(predicted_item):
                continue
            tp.append(predicted_item)
            unmatched_expected.discard(expected_index)
            unmatched_predicted.discard(predicted_index)
            break

    for expected_index in list(unmatched_expected):
        expected_item = expected[expected_index]
        for predicted_index in list(unmatched_predicted):
            predicted_item = predicted[predicted_index]
            if relaxed_key(expected_item) != relaxed_key(predicted_item):
                continue
            if not conflict_types_compatible(expected_item, predicted_item):
                continue
            matched_item = dict(predicted_item)
            matched_item["matched_expected_type"] = expected_item.get("conflict_type") or expected_item.get("rule_id") or ""
            tp.append(matched_item)
            unmatched_expected.discard(expected_index)
            unmatched_predicted.discard(predicted_index)
            break

    fp = [predicted[index] for index in sorted(unmatched_predicted)]
    fn = [expected[index] for index in sorted(unmatched_expected)]
    return tp, fp, fn


def report_conflicts(path: Path, expected_counts: Counter | None = None) -> tuple[str, list[dict[str, Any]]]:
    payload = read_json(path)
    doc_id = doc_id_from_report(path, payload)
    items = []
    for case in payload.get("cases") or []:
        for finding in case.get("findings") or []:
            if finding.get("final_status") != "conflict":
                continue
            src = finding.get("existing_source") or {}
            rule = finding.get("rule_result") or {}
            proposal_quote = ((finding.get("evidence") or {}).get("proposal_quote") or "").strip()
            existing_quote = ((finding.get("evidence") or {}).get("existing_quote") or "").strip()
            base_item = {
                "proposal_article": proposal_article(case, finding),
                "existing_doc_id": src.get("doc_id") or (finding.get("existing") or {}).get("doc_id") or "",
                "existing_article": src.get("article_num") or (finding.get("existing") or {}).get("article_num") or "",
                "conflict_type": rule.get("conflict_type") or "",
                "rule_id": rule.get("rule_id") or "",
            }
            sub_findings = finding.get("sub_findings") or []
            expected_for_key = (expected_counts or Counter()).get(finding_key(base_item), 1)
            atomic_count = 1
            if rule.get("rule_id") == "MATERIAL_TEXT_CHANGED_001" and len(sub_findings) > 1 and expected_for_key > 1:
                atomic_count = min(len(sub_findings), expected_for_key)
            for atomic_index in range(atomic_count):
                items.append(
                    {
                        **base_item,
                        "proposal_assertion_id": case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "",
                        "existing_assertion_id": src.get("assertion_id") or "",
                        "summary": "",
                        "proposal_quote": proposal_quote,
                        "existing_quote": existing_quote,
                        "dedup_status": finding.get("dedup_status") or "",
                        "duplicate_count": len(finding.get("duplicate_conflicts") or []),
                        "atomic_index": atomic_index + 1,
                        "atomic_count": atomic_count,
                    }
                )
    return doc_id, items


def bootstrap_gold(paths: list[Path], gold_path: Path) -> dict[str, Any]:
    documents = []
    for path in paths:
        doc_id, conflicts = report_conflicts(path)
        documents.append(
            {
                "doc_id": doc_id,
                "source_report": str(path),
                "review_status": "needs_human_review",
                "expected_conflicts": [
                    {
                        "proposal_article": item["proposal_article"],
                        "existing_doc_id": item["existing_doc_id"],
                        "existing_article": item["existing_article"],
                        "conflict_type": item["conflict_type"],
                        "rule_id": item["rule_id"],
                        "description": item["summary"] or item["proposal_quote"][:240],
                        "review_status": "candidate_from_current_report",
                    }
                    for item in conflicts
                ],
            }
        )
    data = {
        "schema_version": 1,
        "description": "Manual gold labels for real proposal conflict tests. Review candidate_from_current_report rows.",
        "match_policy": "proposal_article + existing_doc_id + existing_article; conflict_type is checked when present",
        "documents": documents,
    }
    write_json(gold_path, data)
    return data


def load_gold(path: Path) -> dict[str, list[dict[str, Any]]]:
    data = read_json(path)
    by_doc: dict[str, list[dict[str, Any]]] = {}
    for doc in data.get("documents") or []:
        by_doc[str(doc.get("doc_id") or "")] = list(doc.get("expected_conflicts") or [])
    return by_doc


def evaluate(paths: list[Path], gold_path: Path) -> dict[str, Any]:
    gold = load_gold(gold_path)
    docs = []
    totals = {"tp": 0, "fp": 0, "fn": 0}
    for path in paths:
        payload = read_json(path)
        doc_id = doc_id_from_report(path, payload)
        expected = gold.get(doc_id, [])
        expected_counts = Counter(finding_key(item) for item in expected)
        _, predicted = report_conflicts(path, expected_counts)
        tp, fp, fn = match_expected_predicted(expected, predicted)
        totals["tp"] += len(tp)
        totals["fp"] += len(fp)
        totals["fn"] += len(fn)
        precision = len(tp) / (len(tp) + len(fp)) if tp or fp else None
        recall = len(tp) / (len(tp) + len(fn)) if tp or fn else None
        docs.append(
            {
                "doc_id": doc_id,
                "report": str(path),
                "expected": len(expected),
                "predicted": len(predicted),
                "tp": len(tp),
                "fp": len(fp),
                "fn": len(fn),
                "precision": precision,
                "recall": recall,
                "false_positives": fp,
                "false_negatives": fn,
            }
        )
    totals["precision"] = totals["tp"] / (totals["tp"] + totals["fp"]) if totals["tp"] or totals["fp"] else None
    totals["recall"] = totals["tp"] / (totals["tp"] + totals["fn"]) if totals["tp"] or totals["fn"] else None
    return {"gold": str(gold_path), "summary": totals, "documents": docs}


def write_markdown(path: Path, result: dict[str, Any]) -> None:
    lines = [
        "# Manual Gold Evaluation",
        "",
        f"- gold: `{result['gold']}`",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in result["summary"].items():
        lines.append(f"| {key} | {'' if value is None else value} |")
    lines.extend(["", "## Documents", "", "| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for doc in result["documents"]:
        lines.append(
            f"| {doc['doc_id']} | {doc['expected']} | {doc['predicted']} | {doc['tp']} | {doc['fp']} | {doc['fn']} | "
            f"{'' if doc['precision'] is None else round(doc['precision'], 4)} | "
            f"{'' if doc['recall'] is None else round(doc['recall'], 4)} |"
        )

    lines.extend(["", "## Details"])
    has_details = False
    for doc in result["documents"]:
        if doc["false_positives"]:
            has_details = True
            lines.append("")
            lines.append(f"### False Positives `{doc['doc_id']}`")
            for item in doc["false_positives"]:
                lines.append(
                    f"- proposal article `{item.get('proposal_article')}` -> `{item.get('existing_doc_id')}` "
                    f"article `{item.get('existing_article')}` type `{item.get('conflict_type')}`"
                )
        if doc["false_negatives"]:
            has_details = True
            lines.append("")
            lines.append(f"### False Negatives `{doc['doc_id']}`")
            for item in doc["false_negatives"]:
                lines.append(
                    f"- proposal article `{item.get('proposal_article')}` -> `{item.get('existing_doc_id')}` "
                    f"article `{item.get('existing_article')}` type `{item.get('conflict_type')}`"
                )
    if not has_details:
        lines.append("")
        lines.append("No false positives or false negatives.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    paths = report_paths(args)
    if args.bootstrap:
        bootstrap_gold(paths, args.gold)
        print(f"Wrote bootstrap gold candidates: {args.gold}")
        return 0
    result = evaluate(paths, args.gold)
    write_json(args.out_json, result)
    write_markdown(args.out_md, result)
    print(
        f"Done. tp={result['summary']['tp']} fp={result['summary']['fp']} fn={result['summary']['fn']} -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
