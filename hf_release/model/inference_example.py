#!/usr/bin/env python3
"""Evidence-aware inference example for the Serbian legal conflict reranker."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


def input_texts(
    proposal_text: str,
    existing_text: str,
    *,
    evidence_slots: list[dict[str, Any]] | None = None,
    legal_area_public: str = "",
    existing_hierarchy_level: str = "",
) -> tuple[str, str]:
    proposal_parts = [proposal_text]
    existing_parts = [existing_text]

    proposal_slot_parts: list[str] = []
    existing_slot_parts: list[str] = []
    for item in evidence_slots or []:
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

    if legal_area_public:
        proposal_parts.append(f"Legal area: {legal_area_public}")
        existing_parts.append(f"Legal area: {legal_area_public}")
    if existing_hierarchy_level:
        existing_parts.append(f"Existing hierarchy: {existing_hierarchy_level}")

    return "\n".join(part for part in proposal_parts if part), "\n".join(part for part in existing_parts if part)


def score_pair(model_id_or_path: str, proposal_text: str, existing_text: str, *, max_length: int = 384) -> float:
    tokenizer = AutoTokenizer.from_pretrained(model_id_or_path, use_fast=True)
    model = AutoModelForSequenceClassification.from_pretrained(model_id_or_path)
    model.eval()

    proposal_input, existing_input = input_texts(
        proposal_text,
        existing_text,
        evidence_slots=[
            {
                "slot": "temporal.duration",
                "proposal": "šest godina",
                "existing": "četiri godine",
            }
        ],
        legal_area_public="criminal procedure",
        existing_hierarchy_level="law",
    )
    encoded = tokenizer(
        proposal_input,
        existing_input,
        truncation=True,
        max_length=max_length,
        return_tensors="pt",
    )
    with torch.no_grad():
        logits = model(**encoded).logits
        probabilities = torch.softmax(logits, dim=-1)
    return float(probabilities[0, 1].item())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score one legal conflict pair.")
    parser.add_argument(
        "--model",
        default=str(Path(__file__).resolve().parents[2] / "outputs" / "pair_bertic_evidence_v0_1" / "model"),
        help="HF model id or local model path.",
    )
    parser.add_argument(
        "--proposal",
        default="Rukovodilac Posebnog odeljenja postavlja se na šest godina.",
    )
    parser.add_argument(
        "--existing",
        default="Rukovodilac Posebnog odeljenja postavlja se na četiri godine.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    score = score_pair(args.model, args.proposal, args.existing)
    print(f"conflict_score={score:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
