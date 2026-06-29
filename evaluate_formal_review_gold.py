#!/usr/bin/env python3
"""Evaluate formal-review findings against a small manual gold file.

The first run can bootstrap a candidate gold file from current reports. That
file is deliberately human-editable: reviewed rows should stay in the same
shape, while noisy candidates can be removed or marked outside this evaluator.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


DEFAULT_REPORT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_p0fix")
DEFAULT_GOLD = Path("manual_formal_gold.json")
DEFAULT_OUT_JSON = Path("manual_formal_gold_eval.json")
DEFAULT_OUT_MD = Path("MANUAL_FORMAL_GOLD_EVAL.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate formal-review reports against manual gold labels.")
    parser.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    parser.add_argument("--report-root", type=Path, default=DEFAULT_REPORT_ROOT)
    parser.add_argument("--report", action="append", type=Path, default=[])
    parser.add_argument("--bootstrap", action="store_true", help="Create a gold candidate file from current reports.")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def report_paths(args: argparse.Namespace) -> list[Path]:
    if args.report:
        return sorted(args.report)
    return sorted(args.report_root.glob("*.conflict_report.json"))


def doc_id_from_report(path: Path, payload: dict[str, Any]) -> str:
    txt = str(payload.get("proposal_txt") or "")
    if txt:
        return Path(txt).stem
    return path.name.replace(".conflict_report.json", "")


def normalize_scalar(value: Any) -> str:
    return str(value or "").strip()


def finding_key(item: dict[str, Any]) -> tuple[str, str, str, str, str]:
    """Stable identity for one formal finding.

    Existing-law fields are empty for purely formal proposal issues. They are
    included because some formal checks are grounded in methodology/rule
    assertions from the corpus.
    """

    return (
        normalize_scalar(item.get("proposal_article")),
        normalize_scalar(item.get("existing_doc_id")),
        normalize_scalar(item.get("existing_article")),
        normalize_scalar(item.get("type")),
        normalize_scalar(item.get("date_iso")),
    )


def report_formal_findings(path: Path) -> tuple[str, list[dict[str, Any]]]:
    payload = read_json(path)
    doc_id = doc_id_from_report(path, payload)
    findings = []
    for finding in (payload.get("formal_review") or {}).get("findings") or []:
        findings.append(
            {
                "id": normalize_scalar(finding.get("id")),
                "type": normalize_scalar(finding.get("type")),
                "category": normalize_scalar(finding.get("category")),
                "severity": normalize_scalar(finding.get("severity")),
                "status": normalize_scalar(finding.get("status")),
                "proposal_article": normalize_scalar(finding.get("proposal_article")),
                "existing_doc_id": normalize_scalar(finding.get("existing_doc_id")),
                "existing_article": normalize_scalar(finding.get("existing_article")),
                "methodology_article": normalize_scalar(finding.get("methodology_article")),
                "proposal_assertion_id": normalize_scalar(finding.get("proposal_assertion_id")),
                "existing_assertion_id": normalize_scalar(finding.get("existing_assertion_id")),
                "date_text": normalize_scalar(finding.get("date_text")),
                "date_iso": normalize_scalar(finding.get("date_iso")),
                "reason": normalize_scalar(finding.get("reason")),
                "proposal_quote": normalize_scalar(finding.get("proposal_quote")),
                "existing_quote": normalize_scalar(finding.get("existing_quote")),
            }
        )
    return doc_id, findings


def bootstrap_gold(paths: list[Path], gold_path: Path) -> dict[str, Any]:
    documents = []
    for path in paths:
        doc_id, findings = report_formal_findings(path)
        documents.append(
            {
                "doc_id": doc_id,
                "source_report": str(path),
                "review_status": "needs_human_review",
                "expected_formal_findings": [
                    {
                        "proposal_article": item["proposal_article"],
                        "existing_doc_id": item["existing_doc_id"],
                        "existing_article": item["existing_article"],
                        "type": item["type"],
                        "category": item["category"],
                        "severity": item["severity"],
                        "methodology_article": item["methodology_article"],
                        "date_iso": item["date_iso"],
                        "description": item["reason"] or item["proposal_quote"][:240],
                        "review_status": "candidate_from_current_report",
                    }
                    for item in findings
                ],
            }
        )
    data = {
        "schema_version": 1,
        "description": "Manual gold labels for formal review findings. Review candidate_from_current_report rows.",
        "match_policy": "proposal_article + existing_doc_id + existing_article + type + date_iso/proposal_quote",
        "documents": documents,
    }
    write_json(gold_path, data)
    return data


def load_gold(path: Path) -> dict[str, list[dict[str, Any]]]:
    data = read_json(path)
    by_doc: dict[str, list[dict[str, Any]]] = {}
    for doc in data.get("documents") or []:
        doc_id = normalize_scalar(doc.get("doc_id"))
        by_doc[doc_id] = list(doc.get("expected_formal_findings") or [])
    return by_doc


def match_expected_predicted(
    expected: list[dict[str, Any]], predicted: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    unmatched_expected = set(range(len(expected)))
    unmatched_predicted = set(range(len(predicted)))
    true_positives: list[dict[str, Any]] = []

    for expected_index, expected_item in enumerate(expected):
        expected_key = finding_key(expected_item)
        for predicted_index in list(unmatched_predicted):
            predicted_item = predicted[predicted_index]
            if finding_key(predicted_item) != expected_key:
                continue
            true_positives.append(predicted_item)
            unmatched_expected.discard(expected_index)
            unmatched_predicted.discard(predicted_index)
            break

    false_positives = [predicted[index] for index in sorted(unmatched_predicted)]
    false_negatives = [expected[index] for index in sorted(unmatched_expected)]
    return true_positives, false_positives, false_negatives


def evaluate(paths: list[Path], gold_path: Path) -> dict[str, Any]:
    gold = load_gold(gold_path)
    documents = []
    totals = {"tp": 0, "fp": 0, "fn": 0}
    by_type: dict[str, Counter[str]] = {}

    for path in paths:
        payload = read_json(path)
        doc_id = doc_id_from_report(path, payload)
        expected = gold.get(doc_id, [])
        _, predicted = report_formal_findings(path)
        tp, fp, fn = match_expected_predicted(expected, predicted)
        totals["tp"] += len(tp)
        totals["fp"] += len(fp)
        totals["fn"] += len(fn)

        for bucket, rows in (("tp", tp), ("fp", fp), ("fn", fn)):
            for row in rows:
                kind = normalize_scalar(row.get("type")) or "(missing_type)"
                by_type.setdefault(kind, Counter())[bucket] += 1

        precision = len(tp) / (len(tp) + len(fp)) if tp or fp else None
        recall = len(tp) / (len(tp) + len(fn)) if tp or fn else None
        documents.append(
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
    type_rows = []
    for kind, counts in sorted(by_type.items()):
        tp_count = counts["tp"]
        fp_count = counts["fp"]
        fn_count = counts["fn"]
        type_rows.append(
            {
                "type": kind,
                "tp": tp_count,
                "fp": fp_count,
                "fn": fn_count,
                "precision": tp_count / (tp_count + fp_count) if tp_count or fp_count else None,
                "recall": tp_count / (tp_count + fn_count) if tp_count or fn_count else None,
            }
        )
    return {"gold": str(gold_path), "summary": totals, "by_type": type_rows, "documents": documents}


def format_metric(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return str(round(value, 4))
    return str(value)


def detail_line(item: dict[str, Any]) -> str:
    article = normalize_scalar(item.get("proposal_article")) or "-"
    kind = normalize_scalar(item.get("type")) or "-"
    date_iso = normalize_scalar(item.get("date_iso"))
    methodology = normalize_scalar(item.get("methodology_article"))
    reason = normalize_scalar(item.get("reason") or item.get("description"))
    suffix = f", date `{date_iso}`" if date_iso else ""
    method_suffix = f", methodology `{methodology}`" if methodology else ""
    reason_suffix = f" - {reason[:220]}" if reason else ""
    return f"- article `{article}`, type `{kind}`{suffix}{method_suffix}{reason_suffix}"


def write_markdown(path: Path, result: dict[str, Any]) -> None:
    lines = [
        "# Manual Formal Review Gold Evaluation",
        "",
        f"- gold: `{result['gold']}`",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in result["summary"].items():
        lines.append(f"| {key} | {format_metric(value)} |")

    lines.extend(
        [
            "",
            "## By Type",
            "",
            "| Type | TP | FP | FN | Precision | Recall |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in result["by_type"]:
        lines.append(
            f"| `{row['type']}` | {row['tp']} | {row['fp']} | {row['fn']} | "
            f"{format_metric(row['precision'])} | {format_metric(row['recall'])} |"
        )

    lines.extend(
        [
            "",
            "## Documents",
            "",
            "| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for doc in result["documents"]:
        lines.append(
            f"| {doc['doc_id']} | {doc['expected']} | {doc['predicted']} | {doc['tp']} | {doc['fp']} | {doc['fn']} | "
            f"{format_metric(doc['precision'])} | {format_metric(doc['recall'])} |"
        )

    lines.extend(["", "## Details"])
    has_details = False
    for doc in result["documents"]:
        if doc["false_positives"]:
            has_details = True
            lines.append("")
            lines.append(f"### False Positives `{doc['doc_id']}`")
            lines.extend(detail_line(item) for item in doc["false_positives"])
        if doc["false_negatives"]:
            has_details = True
            lines.append("")
            lines.append(f"### False Negatives `{doc['doc_id']}`")
            lines.extend(detail_line(item) for item in doc["false_negatives"])
    if not has_details:
        lines.append("")
        lines.append("No false positives or false negatives against the current formal gold file.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    paths = report_paths(args)
    if args.bootstrap:
        bootstrap_gold(paths, args.gold)
        print(f"Wrote bootstrap formal gold candidates: {args.gold}")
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
