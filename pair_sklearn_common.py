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
DATE_RE = re.compile(r"\b\d{1,2}\.\s*\d{1,2}\.\s*\d{2,4}\.?\b")
DAY_RE = re.compile(r"\b(\d{1,4})\s*(?:dan|dana|danom)\b", re.I)
MONTH_RE = re.compile(r"\b(\d{1,3})\s*(?:mesec|meseca|mjesec|mjeseca)\b", re.I)
YEAR_RE = re.compile(r"\b(\d{1,3})\s*(?:godina|godine|godinu)\b", re.I)
MONEY_RE = re.compile(r"\b\d{1,3}(?:[.\s]\d{3})*(?:,\d+)?\s*(?:dinara|rsd)\b", re.I)
MARKERS = {
    "prohibition": re.compile(r"\b(ne sme|nije dozvoljeno|zabranjeno|ne moze|ne može)\b", re.I),
    "permission": re.compile(r"\b(moze|može|ima pravo|dozvoljeno|ovlascen|ovlašćen)\b", re.I),
    "obligation": re.compile(r"\b(duzan|dužan|mora|obavezan|duzno|dužno)\b", re.I),
    "temporal": re.compile(r"\b(rok|dana|mesec|mjesec|godin|stupa na snagu|vazi|važi|prestaje)\b", re.I),
    "sanction": re.compile(r"\b(kazna|kaznice|kazniće|zatvor|dinara|prekrsaj|prekršaj)\b", re.I),
    "definition": re.compile(r"\b(znaci|znači|podrazumeva|jeste|smatra se|u smislu)\b", re.I),
}
META_SLOT_NAMES = {"source_similarity", "document_scope", "retrieval_score", "metadata_score", "context_score"}
SCOPE_PATTERNS = {
    "ministry": re.compile(r"\b(ministarstvo|ministar|ministarka)\b", re.I),
    "court": re.compile(r"\b(sud|suda|sudu|apelacioni|osnovni|visi|viši)\b", re.I),
    "prosecutor": re.compile(r"\b(tuzilac|tužilac|tuzilastvo|tužilaštvo)\b", re.I),
    "agency": re.compile(r"\b(agencija|direktorat|uprava|fond)\b", re.I),
    "local": re.compile(r"\b(opstina|opština|grad|lokalna samouprava)\b", re.I),
    "republic": re.compile(r"\b(republika srbija|teritorija republike|republike srbije)\b", re.I),
    "ap": re.compile(r"\b(autonomna pokrajina|ap vojvodina|vojvodina)\b", re.I),
    "person": re.compile(r"\b(lice|lica|student|ucenik|učenik|zaposlen|penzioner|privredno drustvo|privredno društvo)\b", re.I),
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


def normalized_feature_token(value: Any) -> str:
    text = compact_ws(value).lower()
    text = (
        text.replace("č", "c")
        .replace("ć", "c")
        .replace("š", "s")
        .replace("ž", "z")
        .replace("đ", "dj")
    )
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")[:80]


def slot_category(slot_name: str) -> str:
    value = normalized_feature_token(slot_name)
    if value in META_SLOT_NAMES:
        return "meta"
    if "temporal" in value or "deadline" in value or "rok" in value or "date" in value:
        return "temporal"
    if "sanction" in value or "kazn" in value or "amount" in value:
        return "sanction"
    if any(part in value for part in ("scope", "territor", "institution", "instituc", "role", "person", "authority")):
        return "scope"
    if "procedure" in value or "postup" in value or "approval" in value or "registration" in value:
        return "procedure"
    if "condition" in value or "uslov" in value:
        return "condition"
    if "exception" in value or "izuzet" in value:
        return "exception"
    if "subject" in value:
        return "subject"
    if "object" in value:
        return "object"
    if "action" in value or "obligation" in value:
        return "action"
    return "other"


def bucket_number(value: str) -> str:
    try:
        number = float(value.replace(".", "").replace(",", "."))
    except ValueError:
        return "unknown"
    if number <= 3:
        return "1_3"
    if number <= 7:
        return "4_7"
    if number <= 15:
        return "8_15"
    if number <= 30:
        return "16_30"
    if number <= 90:
        return "31_90"
    if number <= 365:
        return "91_365"
    return "365_plus"


def temporal_tokens(prefix: str, value: str) -> list[str]:
    tokens: list[str] = []
    if DATE_RE.search(value or ""):
        tokens.append(f"{prefix}_DATE_PRESENT")
    for regex, unit in ((DAY_RE, "DAY"), (MONTH_RE, "MONTH"), (YEAR_RE, "YEAR")):
        matches = regex.findall(value or "")
        if matches:
            tokens.append(f"{prefix}_{unit}_PRESENT")
        for match in matches[:6]:
            tokens.append(f"{prefix}_{unit}_BUCKET_{bucket_number(str(match))}")
    if re.search(r"\b(stupa na snagu|prestaje da vazi|prestaje da važi|danom stupanja)\b", value or "", re.I):
        tokens.append(f"{prefix}_VALIDITY_TRIGGER")
    return tokens


def sanction_tokens(prefix: str, value: str) -> list[str]:
    tokens: list[str] = []
    text = value or ""
    if MONEY_RE.search(text):
        tokens.append(f"{prefix}_MONEY_PRESENT")
    if re.search(r"\b(zatvor|kazna zatvora|lišenje slobode|lisenje slobode)\b", text, re.I):
        tokens.append(f"{prefix}_PRISON_PRESENT")
    if re.search(r"\b(kazna|kaznice|kazniće|prekrsaj|prekršaj)\b", text, re.I):
        tokens.append(f"{prefix}_SANCTION_PRESENT")
    return tokens


def scope_tokens(prefix: str, value: str) -> list[str]:
    return [f"{prefix}_SCOPE_{name.upper()}" for name, pattern in SCOPE_PATTERNS.items() if pattern.search(value or "")]


def structured_feature_tokens(row: dict[str, Any]) -> list[str]:
    proposal = compact_ws(row.get("proposal_text"))
    existing = compact_ws(row.get("existing_text"))
    tokens: list[str] = []

    for prefix, text in (("P", proposal), ("E", existing)):
        flags = marker_flags(text)
        tokens.extend(f"{prefix}_POLARITY_{flag.upper()}" for flag in sorted(flags))
        tokens.extend(temporal_tokens(prefix, text))
        tokens.extend(sanction_tokens(prefix, text))
        tokens.extend(scope_tokens(prefix, text))

    p_flags = marker_flags(proposal)
    e_flags = marker_flags(existing)
    for flag in sorted(p_flags ^ e_flags):
        tokens.append(f"POLARITY_DIFF_{flag.upper()}")

    p_nums = numbers(proposal)
    e_nums = numbers(existing)
    if p_nums != e_nums:
        tokens.append("STRUCT_NUMBERS_DIFFER")
    if p_nums and e_nums and not (p_nums & e_nums):
        tokens.append("STRUCT_NUMBERS_NO_OVERLAP")

    for diff in row.get("slot_diffs") or []:
        if not isinstance(diff, dict):
            continue
        category = slot_category(str(diff.get("slot") or ""))
        if category == "meta":
            continue
        proposal_value = compact_ws(diff.get("proposal"))
        existing_value = compact_ws(diff.get("existing"))
        combined = f"{proposal_value} {existing_value}"
        tokens.append(f"SLOT_CATEGORY_{category.upper()}")
        slot_name = normalized_feature_token(diff.get("slot"))
        if slot_name:
            tokens.append(f"SLOT_NAME_{slot_name}")
        tokens.extend(temporal_tokens("SLOT", combined))
        tokens.extend(sanction_tokens("SLOT", combined))
        tokens.extend(scope_tokens("SLOT", combined))
        p_diff_nums = numbers(proposal_value)
        e_diff_nums = numbers(existing_value)
        if p_diff_nums != e_diff_nums:
            tokens.append(f"SLOT_{category.upper()}_NUMBERS_DIFFER")
        if proposal_value and existing_value and normalized_feature_token(proposal_value) != normalized_feature_token(existing_value):
            tokens.append(f"SLOT_{category.upper()}_VALUE_DIFF")

    for value in row.get("institutions") or []:
        token = normalized_feature_token(value)
        if token:
            tokens.append(f"PAIR_INSTITUTION_{token}")
    for value in row.get("roles") or []:
        token = normalized_feature_token(value)
        if token:
            tokens.append(f"PAIR_ROLE_{token}")
    return tokens


def pair_feature_text(
    row: dict[str, Any],
    *,
    include_metadata: bool = False,
    include_slot_diffs: bool = False,
    include_structured_fields: bool = False,
) -> str:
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
                if slot_category(str(diff.get("slot") or "")) == "meta":
                    continue
                diff_texts.append(
                    " ".join(
                        compact_ws(diff.get(key))
                        for key in ("slot", "proposal", "existing")
                    )
                )
        parts.extend(["__SLOT_DIFFS__", " ".join(diff_texts)])
    if include_structured_fields:
        parts.extend(["__STRUCTURED_FIELDS__", " ".join(structured_feature_tokens(row))])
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
