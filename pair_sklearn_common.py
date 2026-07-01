#!/usr/bin/env python3
"""Shared helpers for scikit-learn pair-level conflict baselines."""

from __future__ import annotations

import collections
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


POSITIVE_LABEL = "conflict"
NEGATIVE_LABEL = "no_conflict"

NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")
MARKERS = {
    "prohibition": re.compile(r"\b(ne sme|nije dozvoljeno|zabranjeno|ne moze|ne može)\b", re.I),
    "permission": re.compile(r"\b(moze|može|ima pravo|dozvoljeno|ovlascen|ovlašćen)\b", re.I),
    "obligation": re.compile(r"\b(duzan|dužan|mora|obavezan|duzno|dužno)\b", re.I),
    "temporal": re.compile(r"\b(rok|dana|mesec|mjesec|godin|stupa na snagu|vazi|važi|prestaje)\b", re.I),
    "sanction": re.compile(r"\b(kazna|kaznice|kazniće|zatvor|dinara|prekrsaj|prekršaj)\b", re.I),
    "definition": re.compile(r"\b(znaci|znači|podrazumeva|jeste|smatra se|u smislu)\b", re.I),
}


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
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
    return rows


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def compact_ws(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def numbers(value: str) -> set[str]:
    return set(NUMBER_RE.findall((value or "").replace(",", ".")))


def marker_flags(value: str) -> set[str]:
    return {name for name, pattern in MARKERS.items() if pattern.search(value or "")}


def pair_feature_text(row: dict[str, Any], *, include_metadata: bool = False, include_slot_diffs: bool = False) -> str:
    """Create a leakage-conscious text representation for vectorization.

    By default this uses proposal/existing text plus generic pair markers only.
    It intentionally excludes source_dataset, label_strength and synthetic
    explanations, because those can leak generation provenance.
    """
    proposal = compact_ws(row.get("proposal_text"))
    existing = compact_ws(row.get("existing_text"))
    p_nums = numbers(proposal)
    e_nums = numbers(existing)
    p_markers = marker_flags(proposal)
    e_markers = marker_flags(existing)

    pair_features = []
    if p_nums or e_nums:
        pair_features.append("NUMBERS_PRESENT")
        if p_nums != e_nums:
            pair_features.append("NUMBERS_DIFFER")
        if p_nums and e_nums and not (p_nums & e_nums):
            pair_features.append("NUMBERS_NO_OVERLAP")
    for flag in sorted(p_markers):
        pair_features.append(f"P_HAS_{flag.upper()}")
    for flag in sorted(e_markers):
        pair_features.append(f"E_HAS_{flag.upper()}")
    for flag in sorted(p_markers ^ e_markers):
        pair_features.append(f"MARKER_DIFF_{flag.upper()}")

    parts = [
        "__PROPOSAL__",
        proposal,
        "__EXISTING__",
        existing,
        "__PAIR_FEATURES__",
        " ".join(pair_features),
    ]
    if include_metadata:
        anchor = row.get("anchor") if isinstance(row.get("anchor"), dict) else {}
        parts.extend(
            [
                "__METADATA__",
                f"CATEGORY_{compact_ws(row.get('expected_category'))}",
                f"HIERARCHY_{compact_ws(anchor.get('hierarchy_level'))}",
                f"LEGAL_AREA_{compact_ws(row.get('legal_area'))}",
            ]
        )
    if include_slot_diffs:
        diff_texts = []
        for diff in row.get("slot_diffs") or []:
            if isinstance(diff, dict):
                diff_texts.append(
                    " ".join(
                        compact_ws(diff.get(key))
                        for key in ("slot", "proposal", "existing", "reason")
                    )
                )
        parts.extend(["__SLOT_DIFFS__", " ".join(diff_texts)])
    return "\n".join(parts)


def labels(rows: list[dict[str, Any]]) -> list[int]:
    return [1 if row.get("label") == POSITIVE_LABEL else 0 for row in rows]


def label_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return dict(collections.Counter(str(row.get("label") or "") for row in rows))


def metrics_for_scores(rows: list[dict[str, Any]], scores: list[float], threshold: float) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    for row, score in zip(rows, scores):
        actual_positive = row.get("label") == POSITIVE_LABEL
        predicted_positive = score >= threshold
        if actual_positive and predicted_positive:
            tp += 1
        elif actual_positive:
            fn += 1
        elif predicted_positive:
            fp += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    accuracy = (tp + tn) / max(tp + tn + fp + fn, 1)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    f05 = (1.25 * precision * recall / ((0.25 * precision) + recall)) if precision + recall else 0.0
    return {
        "threshold": round(float(threshold), 10),
        "total": tp + tn + fp + fn,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": round(accuracy, 6),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "specificity": round(specificity, 6),
        "f1": round(f1, 6),
        "f0_5": round(f05, 6),
    }


def threshold_candidates(scores: list[float]) -> list[float]:
    if not scores:
        return [0.5]
    unique = sorted(set(float(score) for score in scores))
    candidates = [unique[0] - 1e-9, unique[-1] + 1e-9]
    candidates.extend(unique)
    for left, right in zip(unique, unique[1:]):
        candidates.append((left + right) / 2.0)
    return sorted(set(candidates))


def tune_thresholds(
    rows: list[dict[str, Any]],
    scores: list[float],
    *,
    target_precision: float,
    target_recall: float,
) -> dict[str, Any]:
    evaluations = [metrics_for_scores(rows, scores, threshold) for threshold in threshold_candidates(scores)]

    def best_by(values: list[dict[str, Any]], key: Callable[[dict[str, Any]], tuple[float, ...]]) -> dict[str, Any]:
        return max(values, key=key) if values else metrics_for_scores(rows, scores, 0.5)

    best_f1 = best_by(evaluations, lambda m: (m["f1"], m["precision"], m["recall"], -abs(m["threshold"] - 0.5)))

    precision_ok = [m for m in evaluations if m["precision"] >= target_precision and (m["tp"] + m["fp"]) > 0]
    if precision_ok:
        red = best_by(precision_ok, lambda m: (m["recall"], m["f1"], m["precision"]))
        red["mode"] = "target_precision_met"
    else:
        red = best_by(evaluations, lambda m: (m["precision"], m["recall"], m["f1"]))
        red["mode"] = "target_precision_not_met"

    recall_ok = [m for m in evaluations if m["recall"] >= target_recall]
    if recall_ok:
        candidate = best_by(recall_ok, lambda m: (m["precision"], m["f1"], m["recall"]))
        candidate["mode"] = "target_recall_met"
    else:
        candidate = best_by(evaluations, lambda m: (m["recall"], m["precision"], m["f1"]))
        candidate["mode"] = "target_recall_not_met"

    return {
        "target_precision": target_precision,
        "target_recall": target_recall,
        "f1": best_f1,
        "red": red,
        "candidate": candidate,
    }


def group_metrics(
    rows: list[dict[str, Any]],
    scores: list[float],
    threshold: float,
    key_fn: Callable[[dict[str, Any]], str],
) -> dict[str, Any]:
    grouped_rows: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    grouped_scores: dict[str, list[float]] = collections.defaultdict(list)
    for row, score in zip(rows, scores):
        key = key_fn(row) or "(empty)"
        grouped_rows[key].append(row)
        grouped_scores[key].append(score)
    return {
        key: metrics_for_scores(grouped_rows[key], grouped_scores[key], threshold)
        for key in sorted(grouped_rows)
    }


def prediction_rows(rows: list[dict[str, Any]], scores: list[float], threshold: float) -> list[dict[str, Any]]:
    out = []
    for row, score in zip(rows, scores):
        predicted = POSITIVE_LABEL if score >= threshold else NEGATIVE_LABEL
        out.append(
            {
                "case_id": row.get("case_id"),
                "label": row.get("label"),
                "predicted_label": predicted,
                "score": round(float(score), 8),
                "threshold": round(float(threshold), 8),
                "expected_category": row.get("expected_category"),
                "expected_conflict_type": row.get("expected_conflict_type"),
                "source_dataset": row.get("source_dataset"),
                "source_kind": row.get("source_kind"),
                "proposal_text": row.get("proposal_text"),
                "existing_text": row.get("existing_text"),
            }
        )
    return out


def error_samples(rows: list[dict[str, Any]], scores: list[float], threshold: float, *, limit: int) -> dict[str, Any]:
    predictions = prediction_rows(rows, scores, threshold)
    false_positives = [row for row in predictions if row["label"] == NEGATIVE_LABEL and row["predicted_label"] == POSITIVE_LABEL]
    false_negatives = [row for row in predictions if row["label"] == POSITIVE_LABEL and row["predicted_label"] == NEGATIVE_LABEL]
    false_positives.sort(key=lambda row: row["score"], reverse=True)
    false_negatives.sort(key=lambda row: row["score"])
    return {
        "false_positives": false_positives[:limit],
        "false_negatives": false_negatives[:limit],
    }


def markdown_metrics_table(title: str, metrics: dict[str, Any]) -> list[str]:
    return [
        f"## {title}",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| total | {metrics['total']} |",
        f"| TP | {metrics['tp']} |",
        f"| FP | {metrics['fp']} |",
        f"| TN | {metrics['tn']} |",
        f"| FN | {metrics['fn']} |",
        f"| precision | {metrics['precision']:.4f} |",
        f"| recall | {metrics['recall']:.4f} |",
        f"| specificity | {metrics['specificity']:.4f} |",
        f"| F1 | {metrics['f1']:.4f} |",
        f"| accuracy | {metrics['accuracy']:.4f} |",
        f"| threshold | {metrics['threshold']:.8f} |",
        "",
    ]


def truncate(value: Any, limit: int = 300) -> str:
    text = compact_ws(value)
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def score_vector(model: Any, texts: list[str]) -> list[float]:
    if hasattr(model, "predict_proba"):
        return [float(item[1]) for item in model.predict_proba(texts)]
    if hasattr(model, "decision_function"):
        raw_scores = model.decision_function(texts)
        return [1.0 / (1.0 + math.exp(-float(score))) for score in raw_scores]
    raise TypeError("Model must expose predict_proba or decision_function.")
