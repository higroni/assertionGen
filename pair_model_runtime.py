#!/usr/bin/env python3
"""Runtime scorer for trained pair-level conflict baselines."""

from __future__ import annotations

import json
import http.client
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import joblib

import pair_sklearn_common as common


DEFAULT_PAIR_MODEL = Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib")
DEFAULT_PAIR_MODEL_METADATA = Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.metadata.json")
DEFAULT_PAIR_BERT_MODEL_DIR = Path("outputs/pair_bertic_evidence_v0_1/model")
DEFAULT_PAIR_STACK_EVAL = Path("outputs/pair_score_stack_v0_1/pair_score_stack_eval.json")
DEFAULT_PAIR_STACK_SERVICE_URL = "http://127.0.0.1:8798"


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


def _score_bucket(score: float, red_threshold: float, candidate_threshold: float) -> str:
    if score >= red_threshold:
        return "red_conflict"
    if score >= candidate_threshold:
        return "yellow_candidate"
    return "below_candidate"


def _rounded_score(value: float) -> float:
    return round(float(value), 6)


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

    def score_value(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> float:
        text = self.feature_text(proposal, existing, rule_result)
        return float(self.model.predict_proba([text])[0][1])

    def score(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        probability = self.score_value(proposal, existing, rule_result)
        red_threshold = float((self.thresholds.get("red") or {}).get("threshold", 1.0))
        candidate_threshold = float((self.thresholds.get("candidate") or {}).get("threshold", red_threshold))
        bucket = _score_bucket(probability, red_threshold, candidate_threshold)
        return {
            "enabled": True,
            "loaded": True,
            "model_name": self.model_name,
            "model_path": str(self.model_path),
            "metadata_path": str(self.metadata_path),
            "score": _rounded_score(probability),
            "score_kind": "tfidf_structured",
            "tfidf_score": _rounded_score(probability),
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


def _evidence_slots(rule_result: dict[str, Any] | None) -> list[dict[str, str]]:
    slots: list[dict[str, str]] = []
    for item in (rule_result or {}).get("slot_diffs") or []:
        if not isinstance(item, dict):
            continue
        slot = _compact(item.get("slot"))
        proposal = _compact(item.get("proposal"))
        existing = _compact(item.get("existing"))
        if slot and (proposal or existing):
            slots.append({"slot": slot, "proposal": proposal, "existing": existing})
    return slots


def _bert_pair_row(
    proposal: dict[str, Any],
    existing: dict[str, Any],
    rule_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "proposal_text": _compact(proposal.get("source_text")),
        "existing_text": _compact(existing.get("source_text")),
        "evidence_slots": _evidence_slots(rule_result),
        "legal_area_public": _legal_area(proposal) or _legal_area(existing),
        "existing_hierarchy_level": _compact(existing.get("hierarchy_level")),
    }


def _bert_input_texts(
    row: dict[str, Any],
    *,
    include_evidence_slots: bool = True,
    include_public_context: bool = True,
) -> tuple[str, str]:
    proposal_parts = [str(row.get("proposal_text") or "")]
    existing_parts = [str(row.get("existing_text") or "")]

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


def _blend_score(tfidf_score: float, bert_score: float, *, strategy: str, weight_bert: float | None) -> float:
    weight = float(weight_bert or 0.0)
    if strategy == "tfidf":
        return float(tfidf_score)
    if strategy == "bert":
        return float(bert_score)
    if strategy == "weighted":
        return (weight * float(bert_score)) + ((1.0 - weight) * float(tfidf_score))
    if strategy == "max":
        return max(float(tfidf_score), float(bert_score))
    if strategy == "min":
        return min(float(tfidf_score), float(bert_score))
    if strategy == "product":
        return float(tfidf_score) * float(bert_score)
    if strategy == "logit_weighted":
        import math

        def clip(value: float) -> float:
            return min(max(float(value), 1e-6), 1.0 - 1e-6)

        tfidf_logit = math.log(clip(tfidf_score) / (1.0 - clip(tfidf_score)))
        bert_logit = math.log(clip(bert_score) / (1.0 - clip(bert_score)))
        blended_logit = (weight * bert_logit) + ((1.0 - weight) * tfidf_logit)
        return 1.0 / (1.0 + math.exp(-blended_logit))
    raise ValueError(f"Unknown pair stack strategy: {strategy}")


class PairStackScorer:
    def __init__(
        self,
        *,
        tfidf_scorer: PairModelScorer,
        bert_model_dir: Path,
        stack_eval_path: Path,
        selected_mode: str,
        max_length: int = 384,
    ) -> None:
        self.tfidf_scorer = tfidf_scorer
        self.bert_model_dir = bert_model_dir
        self.stack_eval_path = stack_eval_path
        self.selected_mode = selected_mode
        self.max_length = max_length
        self.stack_report = json.loads(stack_eval_path.read_text(encoding="utf-8"))
        selected = (self.stack_report.get("selected") or {}).get(selected_mode)
        if not isinstance(selected, dict):
            raise ValueError(f"Pair stack mode not found in {stack_eval_path}: {selected_mode}")
        self.selected = selected
        self.strategy = str(selected.get("strategy") or "weighted")
        self.weight_bert = selected.get("weight_bert")
        dev = selected.get("dev") or {}
        self.thresholds = {
            "red": float((dev.get("red") or {}).get("threshold", 1.0)),
            "candidate": float((dev.get("candidate") or {}).get("threshold", (dev.get("red") or {}).get("threshold", 1.0))),
            "f1": float((dev.get("f1") or {}).get("threshold", (dev.get("red") or {}).get("threshold", 1.0))),
        }
        # Some tuned selectors can produce candidate > red. Keep bucket ordering stable at runtime.
        self.thresholds["candidate"] = min(self.thresholds["candidate"], self.thresholds["red"])
        self.model_name = f"pair_score_stack_{selected_mode}"

        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("missing_transformers_or_torch") from exc

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(bert_model_dir, use_fast=True)
        self.bert_model = AutoModelForSequenceClassification.from_pretrained(bert_model_dir)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.bert_model.to(self.device)
        self.bert_model.eval()

    @classmethod
    def load(
        cls,
        *,
        tfidf_model_path: Path,
        tfidf_metadata_path: Path,
        bert_model_dir: Path,
        stack_eval_path: Path,
        selected_mode: str = "f1",
        max_length: int = 384,
    ) -> "PairStackScorer":
        tfidf_scorer = PairModelScorer.load(tfidf_model_path, tfidf_metadata_path)
        return cls(
            tfidf_scorer=tfidf_scorer,
            bert_model_dir=bert_model_dir,
            stack_eval_path=stack_eval_path,
            selected_mode=selected_mode,
            max_length=max_length,
        )

    def bert_score_value(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> float:
        proposal_input, existing_input = _bert_input_texts(_bert_pair_row(proposal, existing, rule_result))
        encoded = self.tokenizer(
            proposal_input,
            existing_input,
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt",
        )
        encoded = {key: value.to(self.device) for key, value in encoded.items()}
        with self.torch.no_grad():
            logits = self.bert_model(**encoded).logits
            probabilities = self.torch.softmax(logits, dim=-1)
        return float(probabilities[0, 1].detach().cpu().item())

    def score(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        tfidf_score = self.tfidf_scorer.score_value(proposal, existing, rule_result)
        bert_score = self.bert_score_value(proposal, existing, rule_result)
        stack_score = _blend_score(
            tfidf_score,
            bert_score,
            strategy=self.strategy,
            weight_bert=self.weight_bert,
        )
        bucket = _score_bucket(stack_score, self.thresholds["red"], self.thresholds["candidate"])
        return {
            "enabled": True,
            "loaded": True,
            "model_name": self.model_name,
            "model_path": str(self.bert_model_dir),
            "metadata_path": str(self.stack_eval_path),
            "score": _rounded_score(stack_score),
            "score_kind": "stack",
            "bucket": bucket,
            "thresholds": self.thresholds,
            "tfidf_score": _rounded_score(tfidf_score),
            "bert_score": _rounded_score(bert_score),
            "stack_score": _rounded_score(stack_score),
            "stack_mode": self.selected_mode,
            "stack_strategy": self.strategy,
            "stack_weight_bert": self.weight_bert,
            "tfidf_model_name": self.tfidf_scorer.model_name,
            "tfidf_model_path": str(self.tfidf_scorer.model_path),
            "bert_model_dir": str(self.bert_model_dir),
            "device": str(self.device),
            "feature_config": self.tfidf_scorer.feature_config,
        }


class PairStackServiceClient:
    def __init__(self, service_url: str, health: dict[str, Any], *, timeout: float = 60.0) -> None:
        self.service_url = service_url.rstrip("/")
        self.health = health
        self.timeout = timeout
        self.model_name = str(health.get("model_name") or "pair_score_stack_service")
        self.model_path = str(health.get("model_path") or health.get("bert_model_dir") or self.service_url)
        self.metadata_path = str(health.get("metadata_path") or health.get("stack_eval_path") or "")
        self.thresholds = health.get("thresholds") or {}
        self.feature_config = health.get("feature_config") or {}
        self.selected_mode = str(health.get("stack_mode") or "")
        self.strategy = str(health.get("stack_strategy") or "")
        self.weight_bert = health.get("stack_weight_bert")
        self.device = str(health.get("device") or "")

    @classmethod
    def load(cls, service_url: str, *, timeout: float = 60.0) -> "PairStackServiceClient":
        payload = _http_json("GET", service_url.rstrip("/") + "/health", timeout=timeout)
        if not payload.get("loaded"):
            raise RuntimeError(str(payload.get("reason") or "pair_stack_service_not_loaded"))
        return cls(service_url, payload, timeout=timeout)

    def score(
        self,
        proposal: dict[str, Any],
        existing: dict[str, Any],
        rule_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        result = _http_json(
            "POST",
            self.service_url + "/score",
            payload={
                "proposal": proposal,
                "existing": existing,
                "rule_result": rule_result or {},
            },
            timeout=self.timeout,
        )
        result.setdefault("service_url", self.service_url)
        result.setdefault("loaded_via_service", True)
        return result


def _http_json(method: str, url: str, *, payload: dict[str, Any] | None = None, timeout: float = 60.0) -> dict[str, Any]:
    parsed = urlparse(url)
    if parsed.scheme != "http" or not parsed.hostname:
        raise RuntimeError(f"Unsupported pair stack service URL: {url}")
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
        headers["Content-Length"] = str(len(data))
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
    try:
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        body = response.read().decode("utf-8")
    except OSError as exc:
        raise RuntimeError(f"pair_stack_service_unavailable: {exc}") from exc
    finally:
        connection.close()
    if response.status >= 400:
        raise RuntimeError(f"pair_stack_service_http_{response.status}: {body}")
    try:
        result = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"pair_stack_service_invalid_json: {exc}") from exc
    if not isinstance(result, dict):
        raise RuntimeError("pair_stack_service_invalid_payload")
    if result.get("error"):
        raise RuntimeError(str(result.get("error")))
    return result


def unavailable_pair_model_payload(model_path: Path, metadata_path: Path, reason: str) -> dict[str, Any]:
    return {
        "enabled": False,
        "loaded": False,
        "model_path": str(model_path),
        "metadata_path": str(metadata_path),
        "reason": reason,
    }
