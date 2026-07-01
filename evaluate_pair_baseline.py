#!/usr/bin/env python3
"""Evaluate a trained pair-level conflict baseline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib

import pair_sklearn_common as common


DEFAULT_MODEL = Path("outputs/pair_baseline_v1/tfidf_logreg.joblib")
DEFAULT_METADATA = Path("outputs/pair_baseline_v1/tfidf_logreg.metadata.json")
DEFAULT_DATASET = Path("datasets/legal_conflicts_v1/final/test.jsonl")
DEFAULT_OUT_DIR = Path("outputs/pair_baseline_v1")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--split-name", default="test")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--threshold-name", choices=["red", "candidate", "f1"], default="red")
    parser.add_argument("--threshold", type=float, default=None)
    parser.add_argument("--include-metadata", action="store_true")
    parser.add_argument("--include-slot-diffs", action="store_true")
    parser.add_argument("--include-structured-fields", action="store_true")
    return parser.parse_args()


def load_metadata(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def selected_threshold(metadata: dict[str, Any], threshold_name: str, custom_threshold: float | None) -> float:
    if custom_threshold is not None:
        return custom_threshold
    return float(metadata["thresholds"][threshold_name]["threshold"])


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Pair Baseline Evaluation Report",
        "",
        f"- evaluated_at: `{report['evaluated_at']}`",
        f"- split: `{report['split_name']}`",
        f"- dataset: `{report['dataset']}`",
        f"- model: `{report['model']}`",
        f"- threshold_name: `{report['threshold_name']}`",
        "",
    ]
    lines.extend(common.markdown_metrics_table("Overall Metrics", report["overall"]))

    lines.extend(["## Metrics By Category", "", "| category | total | precision | recall | F1 | FP | FN |", "|---|---:|---:|---:|---:|---:|---:|"])
    for key, item in report["by_category"].items():
        lines.append(f"| {key} | {item['total']} | {item['precision']:.4f} | {item['recall']:.4f} | {item['f1']:.4f} | {item['fp']} | {item['fn']} |")

    lines.extend(["", "## Metrics By Source", "", "| source | total | precision | recall | F1 | FP | FN |", "|---|---:|---:|---:|---:|---:|---:|"])
    for key, item in report["by_source_dataset"].items():
        lines.append(f"| {key} | {item['total']} | {item['precision']:.4f} | {item['recall']:.4f} | {item['f1']:.4f} | {item['fp']} | {item['fn']} |")

    lines.extend(["", "## False Positives", ""])
    for row in report["errors"]["false_positives"][:12]:
        lines.append(
            f"- `{row['case_id']}` score={row['score']:.4f} category={row.get('expected_category')} source={row.get('source_dataset')} "
            f"P: {common.truncate(row.get('proposal_text'), 180)} / E: {common.truncate(row.get('existing_text'), 180)}"
        )
    if not report["errors"]["false_positives"]:
        lines.append("- none")

    lines.extend(["", "## False Negatives", ""])
    for row in report["errors"]["false_negatives"][:12]:
        lines.append(
            f"- `{row['case_id']}` score={row['score']:.4f} category={row.get('expected_category')} type={row.get('expected_conflict_type')} "
            f"P: {common.truncate(row.get('proposal_text'), 180)} / E: {common.truncate(row.get('existing_text'), 180)}"
        )
    if not report["errors"]["false_negatives"]:
        lines.append("- none")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    metadata = load_metadata(args.metadata)
    feature_config = metadata.get("feature_config", {})
    include_metadata = args.include_metadata or bool(feature_config.get("include_metadata", False))
    include_slot_diffs = args.include_slot_diffs or bool(feature_config.get("include_slot_diffs", False))
    include_structured_fields = args.include_structured_fields or bool(feature_config.get("include_structured_fields", False))

    model = joblib.load(args.model)
    rows = common.read_jsonl(args.dataset)
    texts = [
        common.pair_feature_text(
            row,
            include_metadata=include_metadata,
            include_slot_diffs=include_slot_diffs,
            include_structured_fields=include_structured_fields,
        )
        for row in rows
    ]
    scores = common.score_vector(model, texts)
    threshold = selected_threshold(metadata, args.threshold_name, args.threshold)
    predictions = common.prediction_rows(rows, scores, threshold)

    report = {
        "evaluated_at": common.utc_now(),
        "split_name": args.split_name,
        "dataset": str(args.dataset),
        "model": str(args.model),
        "threshold_name": args.threshold_name,
        "threshold": threshold,
        "overall": common.metrics_for_scores(rows, scores, threshold),
        "by_category": common.group_metrics(rows, scores, threshold, lambda row: str(row.get("expected_category") or "")),
        "by_source_dataset": common.group_metrics(rows, scores, threshold, lambda row: str(row.get("source_dataset") or "")),
        "by_source_kind": common.group_metrics(rows, scores, threshold, lambda row: str(row.get("source_kind") or "")),
        "errors": common.error_samples(rows, scores, threshold, limit=80),
    }

    stem = f"{args.split_name}.{args.threshold_name}"
    common.write_json(args.out_dir / f"pair_baseline_eval.{stem}.json", report)
    common.write_jsonl(args.out_dir / f"pair_baseline_predictions.{stem}.jsonl", predictions)
    write_markdown_report(args.out_dir / f"PAIR_BASELINE_EVAL.{stem}.md", report)
    print(json.dumps({"overall": report["overall"], "report": str(args.out_dir / f'PAIR_BASELINE_EVAL.{stem}.md')}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
