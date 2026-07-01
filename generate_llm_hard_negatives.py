#!/usr/bin/env python3
"""Generate LLM-assisted hard negative legal pairs for human review.

Hard negatives are textually and legally related pairs that should *not* be
classified as conflicts. They are crucial for reducing false positives.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

from generate_assertions import DEFAULT_API_URL, DEFAULT_MODEL, load_env_file, parse_model_json
from generate_llm_positive_conflicts import call_openai, compact, write_json, write_jsonl


DEFAULT_ENV_FILE = Path(".env")
DEFAULT_OUT_DIR = Path("llm_hard_negatives_v1_batch25")
DEFAULT_SOURCE_JSONL = [
    Path("llm_positive_conflicts_v2_batch25") / "positive_conflict_pairs.jsonl",
    Path("llm_positive_conflicts_v3_batch25") / "positive_conflict_pairs.jsonl",
]

NEGATIVE_STRATEGIES = [
    "different_role_same_domain",
    "different_object_same_institution",
    "different_procedure_stage",
    "same_institution_different_power",
    "different_territory_no_overlap",
    "different_trigger_same_domain",
    "separate_reporting_obligation",
    "clarification_without_derogation",
    "additional_documentation_no_substantive_change",
    "exception_preserved_non_derogation",
    "different_legal_effect_same_subject",
]

RISKY_NEAR_MISS_TOKENS = {
    "deadline",
    "date",
    "effective",
    "expiration",
    "renewal",
    "grace",
    "notice_period",
    "transitional_period",
    "validity_period",
    "waiting_period",
    "suspension_period",
    "prescription_period",
    "statute_of_limitations",
    "temporal",
    "sanction",
    "penalty",
}

RISKY_TEXT_PATTERN = re.compile(
    r"\b(?:rok|roka|dana|mesec|meseca|meseci|godin|dinara|kazn|zatvor|stupa na snagu|prestaje da važi)\b",
    re.IGNORECASE,
)

SYSTEM_PROMPT = """Ti si ekspert za generisanje trening podataka za pravni AI sistem.

Zadatak: napravi HARD NEGATIVE parove. To su parovi koji su tekstualno slicni,
pravna oblast je slicna, institucije/role mogu biti slicne, ali NE SME postojati
stvaran pravni konflikt izmedju proposal_text i existing_text.

Dobijas planned_cases. Svaki planned_case ima stvarnu vazecu normu u
existing_anchor.source_text. Za svaki planned_case generisi samo proposal_text
koji je kompatibilan sa tom normom, ali je dovoljno slican da bi naivan sistem
mogao da ga pogresno flaguje kao konflikt.

Vrati iskljucivo validan JSON objekat oblika:
{
  "pairs": [
    {
      "case_id": "",
      "label": "no_conflict",
      "label_strength": "llm_silver",
      "needs_human_review": true,
      "near_miss_category": "",
      "near_miss_conflict_type": "",
      "negative_strategy": "",
      "legal_area": "",
      "proposal_text": "",
      "existing_text": "",
      "existing_anchor": {
        "assertion_uid": "",
        "assertion_id": "",
        "doc_id": "",
        "article_num": "",
        "hierarchy_level": ""
      },
      "negative_reason": "",
      "why_it_is_hard": "",
      "similar_slots": [
        {"slot": "", "proposal": "", "existing": "", "reason": ""}
      ],
      "institutions": [],
      "roles": [],
      "source_kind": "llm_generated_hard_negative"
    }
  ]
}

Pravila:
- Generisi TACNO onoliko parova koliko ima planiranih stavki u korisnickom zahtevu.
- Za svaku planiranu stavku napravi tacno jedan par i koristi dati case_id.
- Ne menjaj existing_text. Prepisuj ga tacno iz existing_anchor.source_text.
- Ne menjaj existing_anchor identifikatore.
- Proposal_text mora biti na srpskom jeziku, latinica, bez mojibake znakova.
- Proposal_text mora biti pravno uverljiv, ali NE SME protivreciti existing_text-u.
- Ne pravi trivijalno nepovezane parove. To moraju biti teski negativni primeri.
- Ne dodaj novo ogranicenje na isto pravo, istu obavezu, isti rok ili istu nadleznost iz existing_text-a.
- Ne skracuj, ne produzavaj, ne poostravaj i ne ublazavaj rok/iznos/kaznu/uslov iz existing_text-a.
- Ne izostavljaj bitne elemente liste iz existing_text-a ako pises o istoj listi ili istoj definiciji.
- Ne menjaj istu instituciju, istu rolu, istu teritoriju ili isti postupak tako da proposal postane alternativno pravilo.
- Ako koristis reci "samo", "iskljucivo", "najvise", "najmanje", "ne moze", "mora", proveri da one ne suzavaju ili ne ukidaju existing_text.
- Obavezno popuni negative_reason: zasto nije konflikt.
- Obavezno popuni why_it_is_hard: zasto bi ga naivan sistem mogao pogresno flagovati.
- Ako je strategija different_role_same_domain, uloge moraju stvarno biti razlicite i proposal ne sme uredjivati rolu iz existing_text-a.
- Ako je strategija different_object_same_institution, predmet mora biti drugi; ista institucija nije dovoljna za konflikt.
- Ako je strategija different_procedure_stage, proposal mora uredjivati drugu fazu postupka, ne isti uslov u istoj fazi.
- Ako je strategija different_trigger_same_domain, proposal mora imati drugi pravni okidac, ne drugi rok za isti okidac.
- Ako je strategija different_territory_no_overlap, teritorije moraju biti jasno nepoklopljene ili proposal mora reci da ne dira opsti rezim.
- Ako je strategija separate_reporting_obligation, proposal mora uredjivati posebno izvestavanje koje ne menja postojece pravo/obavezu.
- Ako je strategija clarification_without_derogation, proposal mora eksplicitno reci "ne dovodeci u pitanje" ili "u skladu sa" postojece pravilo.
- Ako je strategija additional_documentation_no_substantive_change, proposal sme dodati dokaz/dokument samo bez promene materijalnog uslova.
- Ako je strategija exception_preserved_non_derogation, proposal mora zadrzati izuzetak ili jasno reci da se primenjuje "ne dovodeci u pitanje" existing pravilo.
- Ako je strategija different_legal_effect_same_subject, proposal mora uredjivati informativnu/evidencionu posledicu, ne pravo, obavezu, kaznu ili nadleznost iz existing_text-a.
- Ako nisi siguran da nema konflikta, napravi primer sa razlicitom rolom, razlicitim predmetom ili razlicitom fazom postupka.
- Ne izmisljaj nazive realnih zakona, brojeve sluzbenog glasnika ili sudske odluke.
- Tekst svake strane neka bude kratak: idealno 1 do 3 recenice.
- Return only JSON. Bez markdown fence-a i bez proze izvan JSON-a.
"""


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate batched LLM hard negative legal pairs.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--source-jsonl", action="append", type=Path, default=[])
    parser.add_argument("--target-total", type=int, default=500)
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--seed", type=int, default=20260704)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--api-url", default=os.getenv("OPENAI_API_URL", DEFAULT_API_URL))
    parser.add_argument("--api-key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--max-output-tokens", type=int, default=32000)
    parser.add_argument("--temperature", type=float, default=0.65)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--accept-short-batches", action="store_true")
    parser.add_argument("--drop-risky", action="store_true", help="Drop rows with risk_notes from final JSONL outputs.")
    parser.add_argument("--final-limit", type=int, default=0, help="Keep only the first N final rows after dedupe/filtering.")
    return parser.parse_args()


def stable_digest(*parts: str, length: int = 12) -> str:
    return hashlib.sha1("||".join(parts).encode("utf-8", errors="replace")).hexdigest()[:length]


def numeric_tokens(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:[.,]\d+)?\b", text or ""))


def risk_notes(row: dict[str, Any]) -> list[str]:
    proposal = str(row.get("proposal_text") or "")
    existing = str(row.get("existing_text") or "")
    notes: list[str] = []
    proposal_numbers = numeric_tokens(proposal)
    existing_numbers = numeric_tokens(existing)
    if proposal_numbers and existing_numbers and proposal_numbers != existing_numbers:
        notes.append("different_numeric_tokens")
    if RISKY_TEXT_PATTERN.search(proposal) or RISKY_TEXT_PATTERN.search(existing):
        notes.append("risky_temporal_or_sanction_terms")
    risky_modifiers = ("samo", "isključivo", "iskljucivo", "najviše", "najvise", "najmanje", "ne može", "ne moze")
    if any(token in proposal.lower() and token not in existing.lower() for token in risky_modifiers):
        notes.append("new_restrictive_modifier")
    return notes


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as src:
        for line in src:
            if line.strip():
                item = json.loads(line)
                if isinstance(item, dict):
                    rows.append(item)
    return rows


def nonempty_dict(value: dict[str, Any]) -> dict[str, Any]:
    return {key: val for key, val in value.items() if val not in ("", [], {}, None)}


def source_paths(args: argparse.Namespace) -> list[Path]:
    paths = args.source_jsonl or list(DEFAULT_SOURCE_JSONL)
    missing = [path for path in paths if not path.exists()]
    if missing:
        raise SystemExit("Missing source JSONL: " + ", ".join(str(path) for path in missing))
    return paths


def extract_anchor(row: dict[str, Any]) -> dict[str, Any]:
    anchor = row.get("existing_anchor") if isinstance(row.get("existing_anchor"), dict) else {}
    return {
        "assertion_uid": anchor.get("assertion_uid") or "",
        "assertion_id": anchor.get("assertion_id") or "",
        "doc_id": anchor.get("doc_id") or "",
        "article_num": anchor.get("article_num") or "",
        "hierarchy_level": anchor.get("hierarchy_level") or "",
        "source_text": row.get("existing_text") or anchor.get("source_text") or "",
        "source_path": anchor.get("source_path") or "",
    }


def load_source_rows(paths: list[Path], rng: random.Random) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen_text_pairs: set[tuple[str, str]] = set()
    for path in paths:
        for row in read_jsonl(path):
            anchor = extract_anchor(row)
            existing_text = compact(anchor.get("source_text"), 1200)
            proposal_text = compact(row.get("proposal_text"), 1200)
            if not existing_text or not proposal_text:
                continue
            category = str(row.get("expected_category") or "").lower()
            conflict_type = str(row.get("expected_conflict_type") or "").lower()
            if category == "temporal" or any(token in conflict_type for token in RISKY_NEAR_MISS_TOKENS):
                continue
            if RISKY_TEXT_PATTERN.search(existing_text):
                continue
            key = (existing_text, str(anchor.get("assertion_uid") or ""), str(row.get("expected_conflict_type") or ""))
            if key in seen_text_pairs:
                continue
            seen_text_pairs.add(key)
            row = dict(row)
            row["_source_jsonl"] = str(path)
            rows.append(row)
    rng.shuffle(rows)
    return rows


def strategy_sequence(count: int, rng: random.Random) -> list[str]:
    sequence: list[str] = []
    while len(sequence) < count:
        shuffled = list(NEGATIVE_STRATEGIES)
        rng.shuffle(shuffled)
        sequence.extend(shuffled)
    return sequence[:count]


def make_plan(source_rows: list[dict[str, Any]], target_total: int, rng: random.Random) -> list[dict[str, Any]]:
    if len(source_rows) < target_total:
        raise SystemExit(f"Only {len(source_rows)} usable source rows; need {target_total}.")
    strategies = strategy_sequence(target_total, rng)
    plan: list[dict[str, Any]] = []
    used_anchor_strategy: set[tuple[str, str]] = set()
    index = 1
    cursor = 0
    while len(plan) < target_total and cursor < len(source_rows) * 3:
        row = source_rows[cursor % len(source_rows)]
        strategy = strategies[len(plan)]
        anchor = extract_anchor(row)
        anchor_uid = str(anchor.get("assertion_uid") or stable_digest(anchor.get("source_text", "")))
        key = (anchor_uid, strategy)
        cursor += 1
        if key in used_anchor_strategy:
            continue
        used_anchor_strategy.add(key)
        category = str(row.get("expected_category") or "")
        conflict_type = str(row.get("expected_conflict_type") or "")
        plan.append(
            {
                "case_id": f"HNEG_{index:04d}_{strategy}",
                "near_miss_category": category,
                "near_miss_conflict_type": conflict_type,
                "negative_strategy": strategy,
                "legal_area": str(row.get("legal_area") or ""),
                "positive_example_text": compact(row.get("proposal_text"), 420),
                "positive_conflict_explanation": compact(row.get("conflict_explanation"), 240),
                "existing_anchor": anchor,
                "source_positive_case_id": str(row.get("case_id") or ""),
            }
        )
        index += 1
    if len(plan) < target_total:
        raise SystemExit(f"Could only plan {len(plan)}/{target_total} hard negatives.")
    rng.shuffle(plan)
    for sequence, item in enumerate(plan, 1):
        item["sequence"] = sequence
    return plan


def prompt_case_view(item: dict[str, Any]) -> dict[str, Any]:
    anchor = item.get("existing_anchor") if isinstance(item.get("existing_anchor"), dict) else {}
    return {
        "case_id": item["case_id"],
        "near_miss_category": item["near_miss_category"],
        "near_miss_conflict_type": item["near_miss_conflict_type"],
        "negative_strategy": item["negative_strategy"],
        "legal_area": item["legal_area"],
        "positive_example_text_to_avoid_conflicting_with": item["positive_example_text"],
        "positive_conflict_explanation_to_avoid": item["positive_conflict_explanation"],
        "existing_anchor": nonempty_dict(
            {
                "assertion_uid": anchor.get("assertion_uid") or "",
                "assertion_id": anchor.get("assertion_id") or "",
                "doc_id": anchor.get("doc_id") or "",
                "article_num": anchor.get("article_num") or "",
                "hierarchy_level": anchor.get("hierarchy_level") or "",
                "source_text": compact(anchor.get("source_text"), 700),
            }
        ),
    }


def build_user_message(batch: list[dict[str, Any]], batch_index: int, total_batches: int) -> str:
    payload = {
        "batch_index": batch_index,
        "total_batches": total_batches,
        "requested_count": len(batch),
        "planned_cases": [prompt_case_view(item) for item in batch],
        "requirements": [
            "Use every planned case exactly once.",
            "Keep case_id exactly as provided.",
            "Keep existing_text exactly equal to planned_cases[i].existing_anchor.source_text.",
            "Keep existing_anchor identifiers unchanged.",
            "Every row must have label='no_conflict', label_strength='llm_silver', needs_human_review=true.",
            "The pair must be a hard negative: related and confusable, but legally compatible.",
            "Do not narrow, expand, shorten, prolong, replace, remove, or contradict the same material slot from existing_text.",
            "Prefer different role/object/procedure/trigger examples when compatibility is uncertain.",
            "negative_reason must explain why there is no conflict.",
            "why_it_is_hard must explain why retrieval/rules/LLM could confuse it for a conflict.",
            "Return only JSON; no markdown fences, no prose outside JSON.",
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def extract_pairs(parsed: Any) -> list[dict[str, Any]]:
    if isinstance(parsed, list):
        pairs = parsed
    elif isinstance(parsed, dict) and isinstance(parsed.get("pairs"), list):
        pairs = parsed["pairs"]
    else:
        raise ValueError("Response JSON must be a list or an object with a 'pairs' list.")
    return [item for item in pairs if isinstance(item, dict)]


def normalize_pair(row: dict[str, Any], planned: dict[str, Any], batch_index: int) -> dict[str, Any]:
    row = dict(row)
    anchor = planned.get("existing_anchor") if isinstance(planned.get("existing_anchor"), dict) else {}
    row["case_id"] = str(row.get("case_id") or planned["case_id"])
    row["label"] = "no_conflict"
    row["label_strength"] = "llm_silver"
    row["needs_human_review"] = True
    row["review_status"] = "unreviewed"
    row["near_miss_category"] = str(row.get("near_miss_category") or planned["near_miss_category"])
    row["near_miss_conflict_type"] = str(row.get("near_miss_conflict_type") or planned["near_miss_conflict_type"])
    row["expected_category"] = row["near_miss_category"]
    row["expected_conflict_type"] = "no_conflict"
    row["negative_strategy"] = str(row.get("negative_strategy") or planned["negative_strategy"])
    row["legal_area"] = str(row.get("legal_area") or planned["legal_area"])
    row["proposal_text"] = compact(row.get("proposal_text"), 1200)
    row["existing_text"] = compact(anchor.get("source_text"), 1200)
    row["existing_anchor"] = {
        "assertion_uid": anchor.get("assertion_uid") or "",
        "assertion_id": anchor.get("assertion_id") or "",
        "doc_id": anchor.get("doc_id") or "",
        "article_num": anchor.get("article_num") or "",
        "hierarchy_level": anchor.get("hierarchy_level") or "",
        "source_path": anchor.get("source_path") or "",
    }
    row["negative_reason"] = compact(row.get("negative_reason"), 800)
    row["why_it_is_hard"] = compact(row.get("why_it_is_hard"), 800)
    row["conflict_explanation"] = row["negative_reason"]
    row["source_kind"] = "llm_generated_hard_negative"
    row["source_positive_case_id"] = planned.get("source_positive_case_id") or ""
    row["batch_index"] = batch_index
    row["generation_plan"] = planned
    row["human_review"] = {"verdict": "unreviewed", "note": ""}
    if not isinstance(row.get("similar_slots"), list):
        row["similar_slots"] = []
    row["slot_diffs"] = row["similar_slots"]
    if not isinstance(row.get("institutions"), list):
        value = str(row.get("institutions") or "").strip()
        row["institutions"] = [value] if value else []
    if not isinstance(row.get("roles"), list):
        value = str(row.get("roles") or "").strip()
        row["roles"] = [value] if value else []
    row["id"] = "hneg_" + stable_digest(row["case_id"], row["proposal_text"], row["existing_text"])
    return row


def validate_batch(
    pairs: list[dict[str, Any]],
    batch: list[dict[str, Any]],
    batch_index: int,
    *,
    accept_short: bool,
) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    by_case = {str(item.get("case_id") or ""): item for item in pairs}
    normalized: list[dict[str, Any]] = []
    used_case_ids: set[str] = set()
    for pos, planned in enumerate(batch):
        case_id = str(planned["case_id"])
        row = by_case.get(case_id)
        if row is None and pos < len(pairs):
            row = pairs[pos]
            warnings.append(f"batch {batch_index}: positional fallback for {case_id}")
        if row is None:
            warnings.append(f"batch {batch_index}: missing {case_id}")
            continue
        normalized_row = normalize_pair(row, planned, batch_index)
        normalized_row["case_id"] = case_id
        used_case_ids.add(case_id)
        if not normalized_row["proposal_text"] or not normalized_row["existing_text"]:
            warnings.append(f"batch {batch_index}: empty text for {case_id}")
        if not normalized_row.get("negative_reason"):
            warnings.append(f"batch {batch_index}: empty negative_reason for {case_id}")
        notes = risk_notes(normalized_row)
        if notes:
            normalized_row["risk_notes"] = notes
            warnings.append(f"batch {batch_index}: risk_notes for {case_id}: {','.join(notes)}")
        normalized.append(normalized_row)
    extra = [str(item.get("case_id") or "") for item in pairs if str(item.get("case_id") or "") not in used_case_ids]
    if extra:
        warnings.append(f"batch {batch_index}: ignored {len(extra)} extra rows")
    if len(normalized) != len(batch) and not accept_short:
        raise ValueError(f"Batch {batch_index} returned {len(normalized)}/{len(batch)} usable rows.")
    return normalized, warnings


def chunks(items: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    return [items[index : index + size] for index in range(0, len(items), size)]


def generate_batch(
    *,
    batch: list[dict[str, Any]],
    batch_index: int,
    total_batches: int,
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]], list[str]]:
    batch_dir = args.out_dir / "batches"
    user_message = build_user_message(batch, batch_index, total_batches)
    write_json(
        batch_dir / f"batch_{batch_index:03d}.request.json",
        {
            "system_prompt": SYSTEM_PROMPT,
            "user_message": json.loads(user_message),
        },
    )
    if args.dry_run:
        return [], []
    last_error: Exception | None = None
    for attempt in range(1, args.max_retries + 1):
        try:
            raw = call_openai(
                api_key=args.api_key,
                api_url=args.api_url,
                model=args.model,
                system_prompt=SYSTEM_PROMPT,
                user_message=user_message,
                timeout=args.timeout,
                max_output_tokens=args.max_output_tokens,
                temperature=args.temperature,
            )
            (batch_dir / f"batch_{batch_index:03d}.raw.txt").write_text(raw, encoding="utf-8")
            parsed = parse_model_json(raw)
            pairs = extract_pairs(parsed)
            normalized, warnings = validate_batch(
                pairs,
                batch,
                batch_index,
                accept_short=args.accept_short_batches,
            )
            write_json(batch_dir / f"batch_{batch_index:03d}.parsed.json", {"pairs": normalized})
            return normalized, warnings
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            (batch_dir / f"batch_{batch_index:03d}.attempt_{attempt}.error.txt").write_text(str(exc), encoding="utf-8")
            if attempt < args.max_retries:
                time.sleep(min(60, 2**attempt))
    raise RuntimeError(f"Batch {batch_index} failed after {args.max_retries} attempts: {last_error}")


def load_existing_generated_rows(out_dir: Path) -> tuple[list[dict[str, Any]], set[str], int]:
    rows: list[dict[str, Any]] = []
    seen_case_ids: set[str] = set()
    max_batch_index = 0
    for path in sorted((out_dir / "batches").glob("batch_*.parsed.json")):
        match = re.search(r"batch_(\d+)\.parsed\.json$", path.name)
        if match:
            max_batch_index = max(max_batch_index, int(match.group(1)))
        data = read_json(path)
        for row in data.get("pairs", []):
            if not isinstance(row, dict):
                continue
            case_id = str(row.get("case_id") or "")
            if case_id in seen_case_ids:
                continue
            rows.append(row)
            seen_case_ids.add(case_id)
    return rows, seen_case_ids, max_batch_index


def split_rows(rows: list[dict[str, Any]], rng: random.Random) -> dict[str, list[dict[str, Any]]]:
    shuffled = list(rows)
    rng.shuffle(shuffled)
    train_n = int(len(shuffled) * 0.72)
    validation_n = int(len(shuffled) * 0.08)
    return {
        "train": shuffled[:train_n],
        "validation": shuffled[train_n : train_n + validation_n],
        "test": shuffled[train_n + validation_n :],
    }


def write_report(out_dir: Path, plan: list[dict[str, Any]], rows: list[dict[str, Any]], warnings: list[str], dry_run: bool) -> None:
    strategy_counts = Counter(item.get("negative_strategy") for item in rows)
    category_counts = Counter(item.get("near_miss_category") for item in rows)
    type_counts = Counter(item.get("near_miss_conflict_type") for item in rows)
    summary = {
        "dry_run": dry_run,
        "planned_total": len(plan),
        "generated_total": len(rows),
        "label": "no_conflict",
        "label_strength": "llm_silver",
        "generated_by_strategy": dict(strategy_counts),
        "generated_by_near_miss_category": dict(category_counts),
        "generated_by_near_miss_type": dict(type_counts),
        "warnings": warnings,
    }
    write_json(out_dir / "summary.json", summary)
    lines = [
        "# LLM Hard Negative Generation Report",
        "",
        f"- dry_run: `{dry_run}`",
        f"- planned_total: `{len(plan)}`",
        f"- generated_total: `{len(rows)}`",
        "- label: `no_conflict`",
        "- label_strength: `llm_silver`",
        "- review: all rows require human review",
        "",
        "## Strategies",
        "",
        "| Strategy | Count |",
        "| --- | ---: |",
    ]
    for strategy, count in strategy_counts.most_common():
        lines.append(f"| {strategy} | {count} |")
    lines.extend(["", "## Near-Miss Categories", "", "| Category | Count |", "| --- | ---: |"])
    for category, count in category_counts.most_common():
        lines.append(f"| {category} | {count} |")
    lines.extend(["", "## Top Near-Miss Types", "", "| Type | Count |", "| --- | ---: |"])
    for type_id, count in type_counts.most_common(30):
        lines.append(f"| {type_id} | {count} |")
    if warnings:
        lines.extend(["", "## Warnings", ""])
        for warning in warnings[:200]:
            lines.append(f"- {warning}")
    (out_dir / "LLM_HARD_NEGATIVE_REPORT.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.batch_size <= 0:
        print("--batch-size must be positive.", file=sys.stderr)
        return 2
    if args.target_total <= 0:
        print("--target-total must be positive.", file=sys.stderr)
        return 2
    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite and not args.dry_run and not args.resume:
        print(f"Output directory is not empty. Use --overwrite: {args.out_dir}", file=sys.stderr)
        return 2

    env_values = load_env_file(args.env_file)
    args.api_key = args.api_key or env_values.get("OPENAI_API_KEY")
    args.model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
    args.api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url
    if not args.api_key and not args.dry_run:
        print("Set OPENAI_API_KEY in .env/env or pass --api-key.", file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.resume:
        plan_path = args.out_dir / "generation_plan.json"
        if not plan_path.exists():
            print(f"--resume requires existing plan: {plan_path}", file=sys.stderr)
            return 2
        plan_payload = read_json(plan_path)
        plan = list(plan_payload.get("cases") or [])
        if not plan:
            print(f"No cases found in existing plan: {plan_path}", file=sys.stderr)
            return 2
    else:
        rows = load_source_rows(source_paths(args), rng)
        plan = make_plan(rows, args.target_total, rng)
        write_json(
            args.out_dir / "generation_plan.json",
            {
                "source_jsonl": [str(path) for path in source_paths(args)],
                "target_total": args.target_total,
                "negative_strategies": NEGATIVE_STRATEGIES,
                "cases": plan,
            },
        )

    if args.dry_run:
        for batch_index, batch in enumerate(chunks(plan, args.batch_size), 1):
            build_user_message(batch, batch_index, len(chunks(plan, args.batch_size)))
            write_json(
                args.out_dir / "batches" / f"batch_{batch_index:03d}.request.json",
                {"system_prompt": SYSTEM_PROMPT, "user_message": json.loads(build_user_message(batch, batch_index, len(chunks(plan, args.batch_size))))},
            )
        write_jsonl(args.out_dir / "hard_negative_pairs.jsonl", [])
        write_report(args.out_dir, plan, [], ["dry run: no API calls executed"], True)
        print(f"Dry run complete. planned={len(plan)} out={args.out_dir}")
        return 0

    existing_rows, seen_case_ids, max_batch_index = load_existing_generated_rows(args.out_dir) if args.resume else ([], set(), 0)
    remaining_plan = [item for item in plan if str(item.get("case_id") or "") not in seen_case_ids]
    all_rows = list(existing_rows)
    warnings: list[str] = []
    if args.resume:
        warnings.append(f"resume: loaded {len(existing_rows)} existing rows; remaining {len(remaining_plan)}")
    batches = chunks(remaining_plan, args.batch_size)
    total_batch_count = max_batch_index + len(batches)
    for offset, batch in enumerate(batches, 1):
        batch_index = max_batch_index + offset
        print(f"Batch {batch_index}/{total_batch_count} requested={len(batch)}", flush=True)
        rows, batch_warnings = generate_batch(batch=batch, batch_index=batch_index, total_batches=total_batch_count, args=args)
        all_rows.extend(rows)
        warnings.extend(batch_warnings)
        print(f"  received={len(rows)} total={len(all_rows)}", flush=True)

    seen_fingerprints: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for row in all_rows:
        fingerprint = stable_digest(row.get("proposal_text", ""), row.get("existing_text", ""), length=20)
        if fingerprint in seen_fingerprints:
            warnings.append(f"deduplicated {row.get('case_id')}")
            continue
        if args.drop_risky and row.get("risk_notes"):
            warnings.append(f"dropped risky {row.get('case_id')}: {','.join(row.get('risk_notes') or [])}")
            continue
        seen_fingerprints.add(fingerprint)
        deduped.append(row)
    if args.final_limit > 0 and len(deduped) > args.final_limit:
        warnings.append(f"final_limit: kept {args.final_limit}/{len(deduped)} rows")
        deduped = deduped[: args.final_limit]

    write_jsonl(args.out_dir / "hard_negative_pairs.jsonl", deduped)
    write_json(args.out_dir / "hard_negative_pairs.review.json", {"pairs": deduped})
    for split_name, split in split_rows(deduped, rng).items():
        write_jsonl(args.out_dir / f"{split_name}.jsonl", split)
    write_report(args.out_dir, plan, deduped, warnings, False)
    print(f"Done. generated={len(deduped)} out={args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
