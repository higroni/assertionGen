#!/usr/bin/env python3
"""Train a local LSA embedding baseline for pair-level conflict detection."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
from typing import Any

import joblib
import sklearn
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import Normalizer

import pair_sklearn_common as common


DEFAULT_TRAIN = Path("datasets/legal_conflicts_v1/final/train.jsonl")
DEFAULT_DEV = Path("datasets/legal_conflicts_v1/final/dev.jsonl")
DEFAULT_OUT_DIR = Path("outputs/pair_lsa_baseline_v1")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--dev", type=Path, default=DEFAULT_DEV)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--model-name", default="lsa_logreg")
    parser.add_argument("--word-max-features", type=int, default=90000)
    parser.add_argument("--char-max-features", type=int, default=90000)
    parser.add_argument("--word-components", type=int, default=192)
    parser.add_argument("--char-components", type=int, default=192)
    parser.add_argument("--min-df", type=int, default=2)
    parser.add_argument("--c", type=float, default=2.0)
    parser.add_argument("--target-precision", type=float, default=0.95)
    parser.add_argument("--target-recall", type=float, default=0.95)
    parser.add_argument("--include-metadata", action="store_true")
    parser.add_argument("--include-slot-diffs", action="store_true")
    return parser.parse_args()


def lsa_branch(vectorizer: TfidfVectorizer, components: int) -> Pipeline:
    return Pipeline(
        [
            ("tfidf", vectorizer),
            (
                "svd",
                TruncatedSVD(
                    n_components=components,
                    n_iter=10,
                    random_state=20260701,
                ),
            ),
            ("normalizer", Normalizer(copy=False)),
        ]
    )


def make_pipeline(args: argparse.Namespace) -> Pipeline:
    features = FeatureUnion(
        [
            (
                "word_lsa",
                lsa_branch(
                    TfidfVectorizer(
                        lowercase=True,
                        strip_accents="unicode",
                        analyzer="word",
                        ngram_range=(1, 2),
                        min_df=args.min_df,
                        max_features=args.word_max_features,
                        sublinear_tf=True,
                        token_pattern=r"(?u)\b\w\w+\b",
                    ),
                    args.word_components,
                ),
            ),
            (
                "char_lsa",
                lsa_branch(
                    TfidfVectorizer(
                        lowercase=True,
                        strip_accents="unicode",
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                        min_df=args.min_df,
                        max_features=args.char_max_features,
                        sublinear_tf=True,
                    ),
                    args.char_components,
                ),
            ),
        ]
    )
    classifier = LogisticRegression(
        C=args.c,
        class_weight="balanced",
        max_iter=3000,
        solver="liblinear",
        random_state=20260701,
    )
    return Pipeline([("features", features), ("classifier", classifier)])


def dataset_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "rows": len(rows),
        "labels": common.label_counts(rows),
        "categories": dict(sorted(collections.Counter(row.get("expected_category") for row in rows).items())),
        "sources": dict(sorted(collections.Counter(row.get("source_dataset") for row in rows).items())),
    }


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Pair LSA Baseline Train Report",
        "",
        f"- trained_at: `{report['trained_at']}`",
        f"- model: `{report['model_name']}`",
        f"- sklearn: `{report['sklearn_version']}`",
        f"- train rows: {report['train_summary']['rows']}",
        f"- dev rows: {report['dev_summary']['rows']}",
        "",
        "## Model",
        "",
        f"- word components: {report['feature_config']['word_components']}",
        f"- char components: {report['feature_config']['char_components']}",
        f"- word max features: {report['feature_config']['word_max_features']}",
        f"- char max features: {report['feature_config']['char_max_features']}",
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
    lines.extend([""])
    lines.extend(common.markdown_metrics_table("Dev Metrics At Red Threshold", report["dev_metrics_red"]))
    lines.extend(common.markdown_metrics_table("Dev Metrics At Candidate Threshold", report["dev_metrics_candidate"]))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    train_rows = common.read_jsonl(args.train)
    dev_rows = common.read_jsonl(args.dev)
    train_texts = [
        common.pair_feature_text(row, include_metadata=args.include_metadata, include_slot_diffs=args.include_slot_diffs)
        for row in train_rows
    ]
    dev_texts = [
        common.pair_feature_text(row, include_metadata=args.include_metadata, include_slot_diffs=args.include_slot_diffs)
        for row in dev_rows
    ]

    model = make_pipeline(args)
    model.fit(train_texts, common.labels(train_rows))
    dev_scores = common.score_vector(model, dev_texts)
    thresholds = common.tune_thresholds(
        dev_rows,
        dev_scores,
        target_precision=args.target_precision,
        target_recall=args.target_recall,
    )

    model_path = args.out_dir / f"{args.model_name}.joblib"
    metadata_path = args.out_dir / f"{args.model_name}.metadata.json"
    joblib.dump(model, model_path)

    metadata = {
        "model_name": args.model_name,
        "model_family": "tfidf_lsa_logreg",
        "model_path": str(model_path),
        "trained_at": common.utc_now(),
        "sklearn_version": sklearn.__version__,
        "train_path": str(args.train),
        "dev_path": str(args.dev),
        "feature_config": {
            "word_max_features": args.word_max_features,
            "char_max_features": args.char_max_features,
            "word_components": args.word_components,
            "char_components": args.char_components,
            "min_df": args.min_df,
            "c": args.c,
            "include_metadata": args.include_metadata,
            "include_slot_diffs": args.include_slot_diffs,
        },
        "train_summary": dataset_summary(train_rows),
        "dev_summary": dataset_summary(dev_rows),
        "thresholds": thresholds,
        "dev_metrics_red": common.metrics_for_scores(dev_rows, dev_scores, thresholds["red"]["threshold"]),
        "dev_metrics_candidate": common.metrics_for_scores(dev_rows, dev_scores, thresholds["candidate"]["threshold"]),
        "dev_metrics_f1": common.metrics_for_scores(dev_rows, dev_scores, thresholds["f1"]["threshold"]),
        "notes": [
            "This is a local latent semantic analysis embedding baseline, not a transformer model.",
            "It is useful as a reproducible semantic bridge before adding sentence-transformer/ModernBERT reranking.",
        ],
    }
    common.write_json(metadata_path, metadata)
    common.write_jsonl(args.out_dir / "dev_predictions.red.jsonl", common.prediction_rows(dev_rows, dev_scores, thresholds["red"]["threshold"]))
    common.write_json(args.out_dir / "dev_errors.red.json", common.error_samples(dev_rows, dev_scores, thresholds["red"]["threshold"], limit=50))
    write_markdown_report(args.out_dir / "PAIR_LSA_BASELINE_TRAIN_REPORT.md", metadata)

    print(json.dumps({"model": str(model_path), "metadata": str(metadata_path), "thresholds": thresholds}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
