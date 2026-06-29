#!/usr/bin/env python3
"""Baseline conflict-type classifier for imported 131-type suite.

This is not the final LLM verifier. It is a cheap benchmark harness with a
transparent keyword baseline, useful for tracking whether later RAG/LLM models
actually improve over something simple.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


DEFAULT_CASES = Path("conflict_type_suite/conflict_type_eval_cases.jsonl")
DEFAULT_OUT_JSON = Path("conflict_type_suite/baseline_eval_results.json")
DEFAULT_OUT_MD = Path("conflict_type_suite/BASELINE_EVAL_REPORT.md")

CATEGORY_KEYWORDS = {
    "temporal": ["rok", "dana", "datum", "stupa na snagu", "važi", "period", "retroaktiv", "istek"],
    "procedural": ["postupak", "zahtev", "žalba", "registr", "odobrenje", "prijava", "nadzor", "inspekc"],
    "hierarchical": ["ustav", "zakon", "uredba", "pravilnik", "odluka", "direktiva", "međunarodni"],
    "definitional": ["znači", "smatra se", "definiše", "pojam", "termin", "klasifik", "kategor"],
    "scope": ["primenjuje se", "teritor", "lica", "oblast", "izuzetak", "osim", "obuhvata"],
    "implementation": ["kazna", "sankcija", "nadzor", "izveštaj", "evidenc", "dokument", "kontrola", "reviz"],
    "interpretive": ["tumači", "značenje", "implicit", "eksplicit", "gramati", "logič", "opšti", "posebni"],
    "normative": ["mora", "dužan", "ne sme", "zabran", "dozvol", "ovlašćen", "pravo", "obaveza"],
}

TYPE_KEYWORDS = {
    "deadline_conflict": ["rok", "dana", "najkasnije"],
    "conflicting_effective_date": ["stupa na snagu", "primenjuje se od"],
    "retroactive_application_conflict": ["retroaktiv"],
    "penalty_conflict": ["kazna"],
    "sanction_conflict": ["sankcija"],
    "conflicting_definition": ["je lice", "znači", "defini"],
    "term_definition_conflict": ["termin", "pojam", "znači"],
    "territorial_scope_conflict": ["teritor"],
    "personal_scope_conflict": ["lica", "zaposleni", "građani"],
    "conflicting_jurisdiction": ["nadlež", "ministarstvo", "vlada"],
    "conflicting_authorization": ["ovlašćen"],
    "incompatible_procedure": ["postupak"],
    "application_procedure_conflict": ["zahtev", "podnosi"],
    "appeal_procedure_conflict": ["žalba"],
    "registration_procedure_conflict": ["registr"],
    "inspection_procedure_conflict": ["inspekc"],
    "reporting_requirement_conflict": ["izveštaj"],
    "documentation_conflict": ["dokument"],
    "contradictory_prohibition": ["zabran", "ne sme", "nije dozvoljeno"],
    "contradictory_permission": ["dozvol", "može"],
    "contradictory_obligation": ["mora", "dužan", "obavezan"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate keyword baseline on conflict type suite.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").lower()).strip()


def score_keywords(text: str, keywords: list[str]) -> int:
    return sum(1 for keyword in keywords if keyword in text)


def predict(case: dict[str, Any]) -> dict[str, str]:
    text = normalize(case.get("proposal_text", "") + " " + case.get("existing_text", ""))
    type_scores = {ctype: score_keywords(text, words) for ctype, words in TYPE_KEYWORDS.items()}
    best_type, best_type_score = max(type_scores.items(), key=lambda item: item[1])
    category_scores = {cat: score_keywords(text, words) for cat, words in CATEGORY_KEYWORDS.items()}
    best_category, best_category_score = max(category_scores.items(), key=lambda item: item[1])
    if best_type_score <= 0:
        return {"conflict_type": fallback_type(best_category), "category": best_category}
    return {"conflict_type": best_type, "category": best_category if best_category_score > 0 else infer_category(best_type)}


def fallback_type(category: str) -> str:
    return {
        "temporal": "deadline_conflict",
        "procedural": "incompatible_procedure",
        "hierarchical": "superior_regulation_conflict",
        "definitional": "conflicting_definition",
        "scope": "application_scope_conflict",
        "implementation": "compliance_requirement_conflict",
        "interpretive": "interpretation_conflict",
        "normative": "contradictory_obligation",
    }.get(category, "contradictory_obligation")


def infer_category(conflict_type: str) -> str:
    for category, fallback in {
        "temporal": "deadline",
        "procedural": "procedure",
        "hierarchical": "law",
        "definitional": "definition",
        "scope": "scope",
        "implementation": "sanction",
    }.items():
        if fallback in conflict_type:
            return category
    return "normative"


def evaluate(cases: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(cases)
    correct_type = 0
    correct_category = 0
    by_category: dict[str, Counter[str]] = defaultdict(Counter)
    confusion = Counter()
    predictions = []
    for case in cases:
        pred = predict(case)
        expected_type = case.get("expected_conflict_type", "")
        expected_category = case.get("expected_category", "")
        type_ok = pred["conflict_type"] == expected_type
        category_ok = pred["category"] == expected_category
        correct_type += int(type_ok)
        correct_category += int(category_ok)
        by_category[expected_category]["total"] += 1
        by_category[expected_category]["type_correct"] += int(type_ok)
        by_category[expected_category]["category_correct"] += int(category_ok)
        if not type_ok:
            confusion[(expected_type, pred["conflict_type"])] += 1
        predictions.append(
            {
                "case_id": case.get("case_id"),
                "expected_type": expected_type,
                "predicted_type": pred["conflict_type"],
                "expected_category": expected_category,
                "predicted_category": pred["category"],
                "type_ok": type_ok,
                "category_ok": category_ok,
            }
        )
    return {
        "total": total,
        "type_accuracy": round(correct_type / total * 100, 2) if total else 0,
        "category_accuracy": round(correct_category / total * 100, 2) if total else 0,
        "by_category": {
            category: {
                **dict(counter),
                "type_accuracy": round(counter["type_correct"] / counter["total"] * 100, 2) if counter["total"] else 0,
                "category_accuracy": round(counter["category_correct"] / counter["total"] * 100, 2) if counter["total"] else 0,
            }
            for category, counter in sorted(by_category.items())
        },
        "top_confusions": [
            {"expected": expected, "predicted": predicted, "count": count}
            for (expected, predicted), count in confusion.most_common(30)
        ],
        "predictions": predictions,
    }


def write_report(path: Path, result: dict[str, Any]) -> None:
    lines = [
        "# Conflict Type Baseline Evaluation",
        "",
        f"- total: `{result['total']}`",
        f"- type_accuracy: `{result['type_accuracy']}%`",
        f"- category_accuracy: `{result['category_accuracy']}%`",
        "",
        "## By Category",
        "",
        "| Category | Total | Type Acc | Category Acc |",
        "| --- | ---: | ---: | ---: |",
    ]
    for category, stats in result["by_category"].items():
        lines.append(f"| {category} | {stats['total']} | {stats['type_accuracy']} | {stats['category_accuracy']} |")
    lines.extend(["", "## Top Confusions", ""])
    for item in result["top_confusions"][:20]:
        lines.append(f"- `{item['expected']}` -> `{item['predicted']}`: {item['count']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    cases = read_jsonl(args.cases)
    result = evaluate(cases)
    write_json(args.out_json, result)
    write_report(args.out_md, result)
    print(f"Done. total={result['total']}, type_accuracy={result['type_accuracy']}%, category_accuracy={result['category_accuracy']}%")


if __name__ == "__main__":
    main()
