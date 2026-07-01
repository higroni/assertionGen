#!/usr/bin/env python3
"""Runtime scorer for trained pair-level conflict baselines."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

import pair_sklearn_common as common


DEFAULT_PAIR_MODEL = Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib")
DEFAULT_PAIR_MODEL_METADATA = Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.metadata.json")


def _compact(value: Any) -> str:
    return common.compact_ws(value)


def _list_text(value: Any) -> list[str]:
    if isinstance(value, list):
        return [_compact(item) for item in value if _compact(item)]
    if _compact(value):
        return [_compact(value)]
    return []


def _scope_values(assertion: dict[str, Any], key: str) -> list[str]:
    scope = assertion.get("scope") if isinstance(assertion.get("scope"), dict) else {}
    return _list_text(scope.get(key))


def _subject_value(assertion: dict[str, Any]) -> str:
    subject = assertion.get("subject") if isinstance(assertion.get("subject"), dict) else {}
    return _compact(subject.get("normalized") or subject.get("text"))


def _legal_area(assertion: dict[str, Any]) -> str:
    metadata = assertion.get("document_metadata") if isinstance(assertion.get("document_metadata"), dict) else {}
    return _compact(assertion.get("legal_area") or metadata.get("legal_area"))


class PairModelScorer:
    def __init__(self, model: Any, metadata: dict[str, Any], *, model_path: Path, metadata_path: Path) -> None:
        self.model = model
        self.metadata = metadata
        self.model_path = model_path
        self.metadata_path = metadata_path
        self.feature_config = metadata.get("feature_config") or {}
        self.thresholds = metadata.get("thresholds") or {}
        self.model_name = str(metadata.get("model_name") or model_path.stem)

    @classmethod
    def load(cls, model_path: Path, metadata_path: Path) -> "PairModelScorer":
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        model = joblib.load(model_path)
        return cls(model, metadata, model_path=model_path, metadata_path=metadata_path)

    def row_from_assertions(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "proposal_text": _compact(proposal.get("source_text")),
            "existing_text": _compact(existing.get("source_text")),
            "slot_diffs": (rule_result or {}).get("slot_diffs") or [],
            "institutions": sorted(
                set(
                    _scope_values(proposal, "institutions")
                    + _scope_values(proposal, "institution_ids")
                    + _scope_values(existing, "institutions")
                    + _scope_values(existing, "institution_ids")
                )
            ),
            "roles": sorted(
                set(
                    [
                        item
                        for item in (
                            _subject_value(proposal),
                            _subject_value(existing),
                        )
                        if item
                    ]
                )
            ),
            "legal_area": _legal_area(proposal) or _legal_area(existing),
            "anchor": {"hierarchy_level": _compact(existing.get("hierarchy_level"))},
        }

    def feature_text(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> str:
        row = self.row_from_assertions(proposal, existing, rule_result)
        return common.pair_feature_text(
            row,
            include_metadata=bool(self.feature_config.get("include_metadata", False)),
            include_slot_diffs=bool(self.feature_config.get("include_slot_diffs", False)),
            include_structured_fields=bool(self.feature_config.get("include_structured_fields", False)),
        )

    def score(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        text = self.feature_text(proposal, existing, rule_result)
        probability = float(self.model.predict_proba([text])[0][1])
        red_threshold = float((self.thresholds.get("red") or {}).get("threshold", 1.0))
        candidate_threshold = float((self.thresholds.get("candidate") or {}).get("threshold", red_threshold))
        if probability >= red_threshold:
            bucket = "red_conflict"
        elif probability >= candidate_threshold:
            bucket = "yellow_candidate"
        else:
            bucket = "below_candidate"
        return {
            "enabled": True,
            "loaded": True,
            "model_name": self.model_name,
            "model_path": str(self.model_path),
            "metadata_path": str(self.metadata_path),
            "score": round(probability, 6),
            "bucket": bucket,
            "thresholds": {
                "red": red_threshold,
                "candidate": candidate_threshold,
                "f1": float((self.thresholds.get("f1") or {}).get("threshold", red_threshold)),
            },
            "feature_config": {
                "include_metadata": bool(self.feature_config.get("include_metadata", False)),
                "include_slot_diffs": bool(self.feature_config.get("include_slot_diffs", False)),
                "include_structured_fields": bool(self.feature_config.get("include_structured_fields", False)),
            },
        }


def unavailable_pair_model_payload(model_path: Path, metadata_path: Path, reason: str) -> dict[str, Any]:
    return {
        "enabled": False,
        "loaded": False,
        "model_path": str(model_path),
        "metadata_path": str(metadata_path),
        "reason": reason,
    }
