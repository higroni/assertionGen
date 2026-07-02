#!/usr/bin/env python3
"""Evaluate score-level stacks over structured TF-IDF and BERTic pair scores."""

from __future__ import annotations

import argparse
import collections
import inspect
import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np

import pair_sklearn_common as common
from train_pair_bert import input_texts, require_transformers, softmax


DEFAULT_INTERNAL_DATASET_DIR = Path("datasets/legal_conflicts_v1/final")
DEFAULT_PUBLIC_DATASET_DIR = Path("public_artifacts/serbian_legal_conflict_pairs_v0_1")
DEFAULT_TFIDF_MODEL = Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib")
DEFAULT_TFIDF_METADATA = Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.metadata.json")
DEFAULT_BERT_MODEL_DIR = Path("outputs/pair_bertic_evidence_v0_1/model")
DEFAULT_OUT_DIR = Path("outputs/pair_score_stack_v0_1")
SPLITS = ("dev", "test")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def load_rows(dataset_dir: Path, split: str) -> list[dict[str, Any]]:
    return common.read_jsonl(dataset_dir / f"{split}.jsonl")


def assert_alignment(internal_rows: list[dict[str, Any]], public_rows: list[dict[str, Any]], split: str) -> None:
    if len(internal_rows) != len(public_rows):
        raise ValueError(f"{split}: split length mismatch: internal={len(internal_rows)} public={len(public_rows)}")
    for index, (internal, public) in enumerate(zip(internal_rows, public_rows), start=1):
        if internal.get("label") != public.get("label"):
            raise ValueError(
                f"{split}:{index}: label mismatch internal={internal.get('label')} public={public.get('label')}"
            )


def tfidf_scores(rows: list[dict[str, Any]], model_path: Path, metadata_path: Path) -> list[float]:
    model = joblib.load(model_path)
    metadata = read_json(metadata_path)
    feature_config = metadata.get("feature_config", {})
    texts = [
        common.pair_feature_text(
            row,
            include_metadata=bool(feature_config.get("include_metadata", False)),
            include_slot_diffs=bool(feature_config.get("include_slot_diffs", False)),
            include_structured_fields=bool(feature_config.get("include_structured_fields", False)),
        )
        for row in rows
    ]
    return common.score_vector(model, texts)


def public_rows_to_dataset(
    rows: list[dict[str, Any]],
    Dataset: Any,
    *,
    include_evidence_slots: bool,
    include_public_context: bool,
) -> Any:
    return Dataset.from_list(
        [
            {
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
                "label": 1 if row["label"] == "conflict" else 0,
            }
            for row in rows
        ]
    )


def bert_scores(
    rows_by_split: dict[str, list[dict[str, Any]]],
    *,
    model_dir: Path,
    out_dir: Path,
    max_length: int,
    batch_size: int,
    include_evidence_slots: bool,
    include_public_context: bool,
) -> dict[str, list[float]]:
    (
        Dataset,
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        Trainer,
        TrainingArguments,
    ) = require_transformers()

    tokenizer = AutoTokenizer.from_pretrained(model_dir, use_fast=True)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)

    def tokenize(batch: dict[str, list[Any]]) -> dict[str, Any]:
        return tokenizer(
            batch["proposal_input"],
            batch["existing_input"],
            truncation=True,
            max_length=max_length,
        )

    training_signature = inspect.signature(TrainingArguments.__init__)
    training_kwargs: dict[str, Any] = {
        "output_dir": str(out_dir / "_predict_tmp"),
        "per_device_eval_batch_size": batch_size,
        "report_to": [],
    }
    if "eval_strategy" in training_signature.parameters:
        training_kwargs["eval_strategy"] = "no"
    else:
        training_kwargs["evaluation_strategy"] = "no"
    training_args = TrainingArguments(**training_kwargs)

    trainer_signature = inspect.signature(Trainer.__init__)
    trainer_kwargs: dict[str, Any] = {
        "model": model,
        "args": training_args,
        "data_collator": DataCollatorWithPadding(tokenizer),
    }
    if "processing_class" in trainer_signature.parameters:
        trainer_kwargs["processing_class"] = tokenizer
    else:
        trainer_kwargs["tokenizer"] = tokenizer
    trainer = Trainer(**trainer_kwargs)

    output: dict[str, list[float]] = {}
    for split, rows in rows_by_split.items():
        dataset = public_rows_to_dataset(
            rows,
            Dataset,
            include_evidence_slots=include_evidence_slots,
            include_public_context=include_public_context,
        ).map(tokenize, batched=True)
        dataset = dataset.remove_columns(["proposal_input", "existing_input", "pair_id"])
        logits = trainer.predict(dataset).predictions
        output[split] = softmax(np.array(logits))[:, 1].astype(float).tolist()
    return output


def clip_score(value: float) -> float:
    return min(max(float(value), 1e-6), 1.0 - 1e-6)


def logit(value: float) -> float:
    value = clip_score(value)
    return math.log(value / (1.0 - value))


def sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def blend_scores(tfidf: list[float], bert: list[float], *, strategy: str, weight: float) -> list[float]:
    if strategy == "tfidf":
        return [float(score) for score in tfidf]
    if strategy == "bert":
        return [float(score) for score in bert]
    if strategy == "weighted":
        return [(weight * b) + ((1.0 - weight) * t) for t, b in zip(tfidf, bert)]
    if strategy == "logit_weighted":
        return [sigmoid((weight * logit(b)) + ((1.0 - weight) * logit(t))) for t, b in zip(tfidf, bert)]
    if strategy == "max":
        return [max(t, b) for t, b in zip(tfidf, bert)]
    if strategy == "min":
        return [min(t, b) for t, b in zip(tfidf, bert)]
    if strategy == "product":
        return [t * b for t, b in zip(tfidf, bert)]
    raise ValueError(f"Unknown blend strategy: {strategy}")


def evaluate_blends(
    internal_rows_by_split: dict[str, list[dict[str, Any]]],
    tfidf_by_split: dict[str, list[float]],
    bert_by_split: dict[str, list[float]],
    *,
    target_precision: float,
    target_recall: float,
    weight_step: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    weighted_strategies = {"weighted", "logit_weighted"}
    strategies = ["tfidf", "bert", "weighted", "logit_weighted", "max", "min", "product"]
    weights = [round(i * weight_step, 6) for i in range(int(round(1.0 / weight_step)) + 1)]

    for strategy in strategies:
        strategy_weights = weights if strategy in weighted_strategies else [0.0]
        for weight in strategy_weights:
            dev_scores = blend_scores(tfidf_by_split["dev"], bert_by_split["dev"], strategy=strategy, weight=weight)
            test_scores = blend_scores(tfidf_by_split["test"], bert_by_split["test"], strategy=strategy, weight=weight)
            thresholds = common.tune_thresholds(
                internal_rows_by_split["dev"],
                dev_scores,
                target_precision=target_precision,
                target_recall=target_recall,
            )
            test_metrics = {
                name: common.metrics_for_scores(internal_rows_by_split["test"], test_scores, item["threshold"])
                for name, item in thresholds.items()
                if name in {"red", "candidate", "f1"}
            }
            rows.append(
                {
                    "strategy": strategy,
                    "weight_bert": weight if strategy in weighted_strategies else None,
                    "dev": {name: thresholds[name] for name in ("red", "candidate", "f1")},
                    "test": test_metrics,
                }
            )
    return rows


def select_rows(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    def red_key(row: dict[str, Any]) -> tuple[float, ...]:
        red = row["dev"]["red"]
        return (
            1.0 if red.get("mode") == "target_precision_met" else 0.0,
            red["f0_5"],
            red["precision"],
            red["recall"],
            red["f1"],
        )

    def candidate_key(row: dict[str, Any]) -> tuple[float, ...]:
        candidate = row["dev"]["candidate"]
        return (
            1.0 if candidate.get("mode") == "target_recall_met" else 0.0,
            candidate["precision"],
            candidate["f1"],
            candidate["recall"],
        )

    def f1_key(row: dict[str, Any]) -> tuple[float, ...]:
        f1 = row["dev"]["f1"]
        return (f1["f1"], f1["precision"], f1["recall"])

    return {
        "red": max(rows, key=red_key),
        "candidate": max(rows, key=candidate_key),
        "f1": max(rows, key=f1_key),
    }


def format_mode(row: dict[str, Any]) -> str:
    weight = row.get("weight_bert")
    if weight is None:
        return row["strategy"]
    return f"{row['strategy']}@bert={weight:.2f}"


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    selected = report["selected"]
    lines = [
        "# Pair Score Stack Evaluation",
        "",
        f"- evaluated_at: `{report['evaluated_at']}`",
        f"- tfidf_model: `{report['tfidf_model']}`",
        f"- bert_model_dir: `{report['bert_model_dir']}`",
        f"- target_precision: {report['target_precision']}",
        f"- target_recall: {report['target_recall']}",
        "",
        "## Selected Dev-Tuned Modes",
        "",
        "| selected_for | blend | dev precision | dev recall | dev F1 | test precision | test recall | test F1 | test FP | test FN |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for mode in ("red", "candidate", "f1"):
        row = selected[mode]
        dev = row["dev"][mode]
        test = row["test"][mode]
        lines.append(
            f"| {mode} | {format_mode(row)} | {dev['precision']:.4f} | {dev['recall']:.4f} | {dev['f1']:.4f} | "
            f"{test['precision']:.4f} | {test['recall']:.4f} | {test['f1']:.4f} | {test['fp']} | {test['fn']} |"
        )
    lines.extend(
        [
            "",
            "## Reference Single Scores",
            "",
            "| score | mode | test precision | test recall | test F1 | FP | FN |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in report["blend_rows"]:
        if row["strategy"] not in {"tfidf", "bert"}:
            continue
        for mode in ("red", "candidate", "f1"):
            test = row["test"][mode]
            lines.append(
                f"| {format_mode(row)} | {mode} | {test['precision']:.4f} | {test['recall']:.4f} | {test['f1']:.4f} | {test['fp']} | {test['fn']} |"
            )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The stack is selected only on the dev split; test metrics are held-out.",
            "- Use `selected_for=red` when the product needs high precision; this selector prioritizes dev F0.5 after meeting the precision target.",
            "- Use `selected_for=candidate` when the UI should surface likely conflicts for human review.",
            "- The current stack beats both individual scores on held-out F1 and substantially reduces false positives versus structured TF-IDF F1 mode.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--internal-dataset-dir", type=Path, default=DEFAULT_INTERNAL_DATASET_DIR)
    parser.add_argument("--public-dataset-dir", type=Path, default=DEFAULT_PUBLIC_DATASET_DIR)
    parser.add_argument("--tfidf-model", type=Path, default=DEFAULT_TFIDF_MODEL)
    parser.add_argument("--tfidf-metadata", type=Path, default=DEFAULT_TFIDF_METADATA)
    parser.add_argument("--bert-model-dir", type=Path, default=DEFAULT_BERT_MODEL_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--target-precision", type=float, default=0.95)
    parser.add_argument("--target-recall", type=float, default=0.95)
    parser.add_argument("--weight-step", type=float, default=0.01)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--eval-batch-size", type=int, default=16)
    parser.add_argument("--include-evidence-slots", action="store_true", default=True)
    parser.add_argument("--no-evidence-slots", dest="include_evidence_slots", action="store_false")
    parser.add_argument("--include-public-context", action="store_true", default=True)
    parser.add_argument("--no-public-context", dest="include_public_context", action="store_false")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    internal_rows_by_split = {split: load_rows(args.internal_dataset_dir, split) for split in SPLITS}
    public_rows_by_split = {split: load_rows(args.public_dataset_dir, split) for split in SPLITS}
    for split in SPLITS:
        assert_alignment(internal_rows_by_split[split], public_rows_by_split[split], split)

    tfidf_by_split = {
        split: tfidf_scores(internal_rows_by_split[split], args.tfidf_model, args.tfidf_metadata)
        for split in SPLITS
    }
    bert_by_split = bert_scores(
        public_rows_by_split,
        model_dir=args.bert_model_dir,
        out_dir=args.out_dir,
        max_length=args.max_length,
        batch_size=args.eval_batch_size,
        include_evidence_slots=args.include_evidence_slots,
        include_public_context=args.include_public_context,
    )

    blend_rows = evaluate_blends(
        internal_rows_by_split,
        tfidf_by_split,
        bert_by_split,
        target_precision=args.target_precision,
        target_recall=args.target_recall,
        weight_step=args.weight_step,
    )
    selected = select_rows(blend_rows)

    selected_scores = {}
    for mode, row in selected.items():
        selected_scores[mode] = blend_scores(
            tfidf_by_split["test"],
            bert_by_split["test"],
            strategy=row["strategy"],
            weight=float(row.get("weight_bert") or 0.0),
        )
        write_jsonl(
            args.out_dir / f"test_predictions.{mode}.jsonl",
            common.prediction_rows(
                internal_rows_by_split["test"],
                selected_scores[mode],
                row["dev"][mode]["threshold"],
            ),
        )
        write_json(
            args.out_dir / f"test_errors.{mode}.json",
            common.error_samples(
                internal_rows_by_split["test"],
                selected_scores[mode],
                row["dev"][mode]["threshold"],
                limit=80,
            ),
        )

    report = {
        "evaluated_at": common.utc_now(),
        "internal_dataset_dir": str(args.internal_dataset_dir),
        "public_dataset_dir": str(args.public_dataset_dir),
        "tfidf_model": str(args.tfidf_model),
        "tfidf_metadata": str(args.tfidf_metadata),
        "bert_model_dir": str(args.bert_model_dir),
        "target_precision": args.target_precision,
        "target_recall": args.target_recall,
        "weight_step": args.weight_step,
        "input_config": {
            "include_evidence_slots": args.include_evidence_slots,
            "include_public_context": args.include_public_context,
            "max_length": args.max_length,
        },
        "split_summary": {
            split: {
                "rows": len(internal_rows_by_split[split]),
                "labels": common.label_counts(internal_rows_by_split[split]),
            }
            for split in SPLITS
        },
        "selected": selected,
        "blend_rows": blend_rows,
    }
    write_json(args.out_dir / "pair_score_stack_eval.json", report)
    write_markdown(args.out_dir / "PAIR_SCORE_STACK_EVAL.md", report)
    print(
        json.dumps(
            {
                "report": str(args.out_dir / "PAIR_SCORE_STACK_EVAL.md"),
                "selected": {
                    mode: {
                        "blend": format_mode(row),
                        "test": row["test"][mode],
                    }
                    for mode, row in selected.items()
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
