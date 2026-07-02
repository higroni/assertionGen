#!/usr/bin/env python3
"""Train/evaluate a BERT-style cross-encoder for legal conflict pairs.

Default model is BERTic because it is small, open and strong on BalkanBench for
BCMS/Serbian. ModernBERTic presets are available for the second benchmark pass
when GPU/Hugging Face access is ready. The script expects the public-safe dataset
created by export_public_dataset.py.
"""

from __future__ import annotations

import argparse
import collections
import inspect
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support, roc_auc_score


DEFAULT_DATASET_DIR = Path("public_artifacts/serbian_legal_conflict_pairs_v0_1")
DEFAULT_OUT_DIR = Path("outputs/pair_bertic_v0_1")
MODEL_PRESETS = {
    "bertic": "classla/bcms-bertic",
    "modernbertic_large": "permitt/galton-modernbertic-large",
    "modernbertic_base": "permitt/galton-modernbertic-base",
    "xlm_r_bertic": "classla/xlm-r-bertic",
    "xlm_roberta_base": "xlm-roberta-base",
}
LABEL_TO_ID = {"no_conflict": 0, "conflict": 1}
ID_TO_LABEL = {value: key for key, value in LABEL_TO_ID.items()}


def require_transformers() -> tuple[Any, Any, Any, Any, Any]:
    try:
        from datasets import Dataset
        from transformers import (
            AutoModelForSequenceClassification,
            AutoTokenizer,
            DataCollatorWithPadding,
            Trainer,
            TrainingArguments,
        )
    except ImportError as exc:
        raise SystemExit(
            "Missing BERT training dependencies. Install them with:\n"
            "  python -m pip install -r requirements-bert.txt"
        ) from exc
    return Dataset, AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding, Trainer, TrainingArguments


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            if row.get("label") not in LABEL_TO_ID:
                raise ValueError(f"{path}:{line_no}: unexpected label {row.get('label')!r}")
            rows.append(row)
    return rows


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def softmax(logits: np.ndarray) -> np.ndarray:
    logits = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(logits)
    return exp / np.sum(exp, axis=1, keepdims=True)


def metrics_for_scores(rows: list[dict[str, Any]], scores: list[float], threshold: float) -> dict[str, Any]:
    y_true = np.array([LABEL_TO_ID[row["label"]] for row in rows])
    y_pred = np.array([1 if score >= threshold else 0 for score in scores])
    precision, recall, f1, _ = precision_recall_fscore_support(y_true, y_pred, average="binary", zero_division=0)
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    try:
        auc = float(roc_auc_score(y_true, np.array(scores)))
    except ValueError:
        auc = float("nan")
    return {
        "threshold": threshold,
        "total": len(rows),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "roc_auc": auc,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def tune_threshold(
    rows: list[dict[str, Any]],
    scores: list[float],
    *,
    target_precision: float,
    target_recall: float,
) -> dict[str, Any]:
    candidates = sorted(set(float(score) for score in scores), reverse=True)
    if not candidates:
        return {"red": {"threshold": 1.0}, "candidate": {"threshold": 0.5}, "f1": {"threshold": 0.5}}
    candidates = [min(1.0, candidates[0] + 1e-9), *candidates, max(0.0, candidates[-1] - 1e-9)]

    evaluated = [(threshold, metrics_for_scores(rows, scores, threshold)) for threshold in candidates]
    red_pool = [item for item in evaluated if item[1]["precision"] >= target_precision]
    if red_pool:
        red_threshold, red_metrics = max(red_pool, key=lambda item: (item[1]["recall"], item[1]["precision"]))
        red_mode = "target_precision"
    else:
        red_threshold, red_metrics = max(evaluated, key=lambda item: (item[1]["precision"], item[1]["recall"]))
        red_mode = "best_precision_fallback"

    candidate_pool = [item for item in evaluated if item[1]["recall"] >= target_recall]
    if candidate_pool:
        candidate_threshold, candidate_metrics = max(candidate_pool, key=lambda item: (item[1]["precision"], item[1]["recall"]))
        candidate_mode = "target_recall"
    else:
        candidate_threshold, candidate_metrics = max(evaluated, key=lambda item: (item[1]["recall"], item[1]["precision"]))
        candidate_mode = "best_recall_fallback"

    f1_threshold, f1_metrics = max(evaluated, key=lambda item: item[1]["f1"])
    return {
        "red": {"mode": red_mode, **red_metrics, "threshold": red_threshold},
        "candidate": {"mode": candidate_mode, **candidate_metrics, "threshold": candidate_threshold},
        "f1": {"mode": "max_f1", **f1_metrics, "threshold": f1_threshold},
    }


def by_group_metrics(rows: list[dict[str, Any]], scores: list[float], threshold: float, field: str) -> dict[str, Any]:
    groups: dict[str, list[tuple[dict[str, Any], float]]] = collections.defaultdict(list)
    for row, score in zip(rows, scores):
        groups[str(row.get(field) or "unknown")].append((row, score))
    output = {}
    for key, pairs in sorted(groups.items()):
        group_rows = [row for row, _ in pairs]
        group_scores = [score for _, score in pairs]
        output[key] = metrics_for_scores(group_rows, group_scores, threshold)
    return output


def prediction_rows(rows: list[dict[str, Any]], scores: list[float], threshold: float) -> list[dict[str, Any]]:
    predictions = []
    for row, score in zip(rows, scores):
        predictions.append(
            {
                "pair_id": row.get("pair_id"),
                "label": row.get("label"),
                "score": score,
                "prediction": "conflict" if score >= threshold else "no_conflict",
                "threshold": threshold,
                "conflict_family": row.get("conflict_family"),
                "conflict_type_public": row.get("conflict_type_public"),
                "label_source": row.get("label_source"),
            }
        )
    return predictions


def error_samples(rows: list[dict[str, Any]], scores: list[float], threshold: float, limit: int = 50) -> dict[str, Any]:
    false_positives = []
    false_negatives = []
    for row, score in sorted(zip(rows, scores), key=lambda item: item[1], reverse=True):
        pred = "conflict" if score >= threshold else "no_conflict"
        if pred == "conflict" and row["label"] == "no_conflict":
            false_positives.append({**row, "score": score})
        elif pred == "no_conflict" and row["label"] == "conflict":
            false_negatives.append({**row, "score": score})
    return {
        "false_positives": false_positives[:limit],
        "false_negatives": sorted(false_negatives, key=lambda item: item["score"])[:limit],
    }


def input_texts(row: dict[str, Any], *, include_evidence_slots: bool, include_public_context: bool) -> tuple[str, str]:
    proposal = str(row.get("proposal_text") or "")
    existing = str(row.get("existing_text") or "")
    proposal_parts = [proposal]
    existing_parts = [existing]

    if include_evidence_slots:
        proposal_slot_parts = []
        existing_slot_parts = []
        for item in row.get("evidence_slots") or []:
            if not isinstance(item, dict):
                continue
            slot = str(item.get("slot") or "").strip()
            proposal_value = str(item.get("proposal") or "").strip()
            existing_value = str(item.get("existing") or "").strip()
            if slot and (proposal_value or existing_value):
                proposal_slot_parts.append(f"{slot}: {proposal_value}")
                existing_slot_parts.append(f"{slot}: {existing_value}")
        if proposal_slot_parts:
            proposal_parts.append("Evidence slots: " + " | ".join(proposal_slot_parts))
        if existing_slot_parts:
            existing_parts.append("Evidence slots: " + " | ".join(existing_slot_parts))

    if include_public_context:
        legal_area = str(row.get("legal_area_public") or "").strip()
        hierarchy = str(row.get("existing_hierarchy_level") or "").strip()
        if legal_area:
            proposal_parts.append(f"Legal area: {legal_area}")
            existing_parts.append(f"Legal area: {legal_area}")
        if hierarchy:
            existing_parts.append(f"Existing hierarchy: {hierarchy}")

    return "\n".join(part for part in proposal_parts if part), "\n".join(part for part in existing_parts if part)


def rows_to_dataset(
    rows: list[dict[str, Any]],
    Dataset: Any,
    *,
    include_evidence_slots: bool,
    include_public_context: bool,
) -> Any:
    return Dataset.from_list(
        [{
            "pair_id": row["pair_id"],
            "proposal_input": input_texts(
                row,
                include_evidence_slots=include_evidence_slots,
                include_public_context=include_public_context,
            )[0],
            "existing_input": input_texts(
                row,
                include_evidence_slots=include_evidence_slots,
                include_public_context=include_public_context,
            )[1],
            "label": LABEL_TO_ID[row["label"]],
        } for row in rows]
    )


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Pair BERT Cross-Encoder Report",
        "",
        f"- trained_at: `{report['trained_at']}`",
        f"- base_model: `{report['base_model']}`",
        f"- output_dir: `{report['output_dir']}`",
        f"- dataset_dir: `{report['dataset_dir']}`",
        "",
        "## Dataset",
        "",
        f"- train rows: {report['dataset_summary']['train']['rows']}",
        f"- dev rows: {report['dataset_summary']['dev']['rows']}",
        f"- test rows: {report['dataset_summary']['test']['rows']}",
        "",
        "## Thresholds Tuned On Dev",
        "",
        "| threshold | mode | precision | recall | F1 | FP | FN | value |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("red", "candidate", "f1"):
        item = report["thresholds"][name]
        lines.append(
            f"| {name} | {item.get('mode', '')} | {item['precision']:.4f} | {item['recall']:.4f} | {item['f1']:.4f} | {item['fp']} | {item['fn']} | {item['threshold']:.8f} |"
        )
    lines.extend(["", "## Test Metrics", ""])
    for name in ("red", "candidate", "f1"):
        item = report["test_metrics"][name]
        lines.append(
            f"- `{name}`: precision={item['precision']:.4f}, recall={item['recall']:.4f}, f1={item['f1']:.4f}, fp={item['fp']}, fn={item['fn']}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--model-preset", choices=sorted(MODEL_PRESETS), default="bertic")
    parser.add_argument("--base-model", default="", help="Override --model-preset with any Hugging Face model id.")
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--train-batch-size", type=int, default=8)
    parser.add_argument("--eval-batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--warmup-ratio", type=float, default=0.06)
    parser.add_argument("--seed", type=int, default=20260702)
    parser.add_argument("--target-precision", type=float, default=0.95)
    parser.add_argument("--target-recall", type=float, default=0.95)
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument("--bf16", action="store_true")
    parser.add_argument("--include-evidence-slots", action="store_true")
    parser.add_argument("--include-public-context", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Load data/tokenizer and write a plan without training.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.base_model = args.base_model or MODEL_PRESETS[args.model_preset]
    random.seed(args.seed)
    np.random.seed(args.seed)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    train_rows = read_jsonl(args.dataset_dir / "train.jsonl")
    dev_rows = read_jsonl(args.dataset_dir / "dev.jsonl")
    test_rows = read_jsonl(args.dataset_dir / "test.jsonl")
    dataset_summary = {
        name: {"rows": len(rows), "labels": dict(collections.Counter(row["label"] for row in rows))}
        for name, rows in (("train", train_rows), ("dev", dev_rows), ("test", test_rows))
    }

    (
        Dataset,
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        Trainer,
        TrainingArguments,
    ) = require_transformers()

    tokenizer = AutoTokenizer.from_pretrained(args.base_model, use_fast=True)

    def tokenize(batch: dict[str, list[Any]]) -> dict[str, Any]:
        return tokenizer(
            batch["proposal_input"],
            batch["existing_input"],
            truncation=True,
            max_length=args.max_length,
        )

    dataset_kwargs = {
        "include_evidence_slots": args.include_evidence_slots,
        "include_public_context": args.include_public_context,
    }
    train_ds = rows_to_dataset(train_rows, Dataset, **dataset_kwargs).map(tokenize, batched=True)
    dev_ds = rows_to_dataset(dev_rows, Dataset, **dataset_kwargs).map(tokenize, batched=True)
    test_ds = rows_to_dataset(test_rows, Dataset, **dataset_kwargs).map(tokenize, batched=True)
    train_ds = train_ds.remove_columns(["proposal_input", "existing_input", "pair_id"])
    dev_ds = dev_ds.remove_columns(["proposal_input", "existing_input", "pair_id"])
    test_ds = test_ds.remove_columns(["proposal_input", "existing_input", "pair_id"])

    if args.dry_run:
        report = {
            "trained_at": utc_now(),
            "dry_run": True,
            "base_model": args.base_model,
            "model_preset": args.model_preset,
            "dataset_dir": str(args.dataset_dir),
            "output_dir": str(args.out_dir),
            "dataset_summary": dataset_summary,
            "max_length": args.max_length,
            "include_evidence_slots": args.include_evidence_slots,
            "include_public_context": args.include_public_context,
            "message": "Dry run loaded dataset and tokenizer; no model was trained.",
        }
        write_json(args.out_dir / "bert_training_dry_run.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model,
        num_labels=2,
        id2label=ID_TO_LABEL,
        label2id=LABEL_TO_ID,
    )

    def compute_metrics(eval_pred: Any) -> dict[str, float]:
        logits, labels = eval_pred
        preds = np.argmax(logits, axis=1)
        precision, recall, f1, _ = precision_recall_fscore_support(labels, preds, average="binary", zero_division=0)
        return {
            "accuracy": float(accuracy_score(labels, preds)),
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
        }

    training_kwargs = {
        "output_dir": str(args.out_dir / "checkpoints"),
        "learning_rate": args.learning_rate,
        "per_device_train_batch_size": args.train_batch_size,
        "per_device_eval_batch_size": args.eval_batch_size,
        "num_train_epochs": args.epochs,
        "weight_decay": args.weight_decay,
        "warmup_ratio": args.warmup_ratio,
        "save_strategy": "epoch",
        "load_best_model_at_end": True,
        "metric_for_best_model": "f1",
        "greater_is_better": True,
        "seed": args.seed,
        "report_to": [],
        "fp16": args.fp16,
        "bf16": args.bf16,
    }
    training_signature = inspect.signature(TrainingArguments.__init__)
    if "eval_strategy" in training_signature.parameters:
        training_kwargs["eval_strategy"] = "epoch"
    else:
        training_kwargs["evaluation_strategy"] = "epoch"
    training_args = TrainingArguments(**training_kwargs)

    trainer_kwargs = {
        "model": model,
        "args": training_args,
        "train_dataset": train_ds,
        "eval_dataset": dev_ds,
        "data_collator": DataCollatorWithPadding(tokenizer),
        "compute_metrics": compute_metrics,
    }
    trainer_signature = inspect.signature(Trainer.__init__)
    if "processing_class" in trainer_signature.parameters:
        trainer_kwargs["processing_class"] = tokenizer
    else:
        trainer_kwargs["tokenizer"] = tokenizer
    trainer = Trainer(**trainer_kwargs)
    trainer.train()
    trainer.save_model(str(args.out_dir / "model"))
    tokenizer.save_pretrained(str(args.out_dir / "model"))

    dev_logits = trainer.predict(dev_ds).predictions
    test_logits = trainer.predict(test_ds).predictions
    dev_scores = softmax(np.array(dev_logits))[:, 1].astype(float).tolist()
    test_scores = softmax(np.array(test_logits))[:, 1].astype(float).tolist()
    thresholds = tune_threshold(
        dev_rows,
        dev_scores,
        target_precision=args.target_precision,
        target_recall=args.target_recall,
    )
    test_metrics = {
        name: metrics_for_scores(test_rows, test_scores, item["threshold"])
        for name, item in thresholds.items()
    }
    report = {
        "trained_at": utc_now(),
        "base_model": args.base_model,
        "model_preset": args.model_preset,
        "dataset_dir": str(args.dataset_dir),
        "output_dir": str(args.out_dir),
        "dataset_summary": dataset_summary,
        "training_args": {
            "max_length": args.max_length,
            "epochs": args.epochs,
            "train_batch_size": args.train_batch_size,
            "eval_batch_size": args.eval_batch_size,
            "learning_rate": args.learning_rate,
            "weight_decay": args.weight_decay,
            "warmup_ratio": args.warmup_ratio,
            "seed": args.seed,
            "fp16": args.fp16,
            "bf16": args.bf16,
            "include_evidence_slots": args.include_evidence_slots,
            "include_public_context": args.include_public_context,
        },
        "thresholds": thresholds,
        "test_metrics": test_metrics,
        "test_by_family_red": by_group_metrics(test_rows, test_scores, thresholds["red"]["threshold"], "conflict_family"),
        "test_by_label_source_red": by_group_metrics(test_rows, test_scores, thresholds["red"]["threshold"], "label_source"),
    }
    write_json(args.out_dir / "bert_eval_report.json", report)
    write_jsonl(args.out_dir / "test_predictions.red.jsonl", prediction_rows(test_rows, test_scores, thresholds["red"]["threshold"]))
    write_json(args.out_dir / "test_errors.red.json", error_samples(test_rows, test_scores, thresholds["red"]["threshold"]))
    write_markdown(args.out_dir / "PAIR_BERT_REPORT.md", report)
    print(json.dumps({"report": str(args.out_dir / "PAIR_BERT_REPORT.md"), "test_metrics": test_metrics}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
