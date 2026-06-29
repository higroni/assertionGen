#!/usr/bin/env python3
"""Patch missing conditional and temporal fields in generated JSON files locally.

This script does not call any API. It uses a conservative text heuristic over each
assertion's source_text/object text and writes missing helper objects.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import generate_assertions as generator


CONDITION_PATTERNS = [
    r"\bosim\s+ako\b",
    r"\bpod\s+uslovom\s+da\b",
    r"\bu\s+slučaju\b",
    r"\bza\s+slučaj\b",
    r"\bukoliko\b",
    r"\bako\b",
    r"\bkada\b",
    r"\bkad\b",
    r"\bpod\s+uslovima\b",
    r"\bu\s+skladu\s+sa\s+uslovima\b",
    r"\bza\s+koje\s+se\b",
    r"\bkoji\s+se\b",
    r"\bkoja\s+se\b",
    r"\bkoje\s+se\b",
]

CONDITION_RE = re.compile("|".join(f"(?:{p})" for p in CONDITION_PATTERNS), re.IGNORECASE)
CLAUSE_END_RE = re.compile(r"([.;]\s+|$)")
DEADLINE_RE = re.compile(
    r"\b(?:u\s+roku\s+od|najkasnije\s+u\s+roku\s+od|najkasnije\s+do|do|u\s+roku)\s+"
    r"(?P<value>\d+|jednog|jedan|dva|tri|četiri|pet|šest|sedam|osam|devet|deset|petnaest|trideset|šezdeset|devedeset)"
    r"\s+(?P<unit>dana|dan|meseci|meseca|mesec|godina|godine|godinu)\b",
    re.IGNORECASE,
)
DATE_RE = re.compile(
    r"\b(?P<day>\d{1,2})\.\s*(?P<month>\d{1,2})\.\s*(?P<year>\d{4})\.?\b"
)
EFFECTIVE_RE = re.compile(
    r"\b(?:stupa\s+na\s+snagu|primenjuje\s+se|počinje\s+da\s+se\s+primenjuje)[^.]*",
    re.IGNORECASE,
)
NUMBER_WORDS = {
    "jednog": 1,
    "jedan": 1,
    "dva": 2,
    "tri": 3,
    "četiri": 4,
    "pet": 5,
    "šest": 6,
    "sedam": 7,
    "osam": 8,
    "devet": 9,
    "deset": 10,
    "petnaest": 15,
    "trideset": 30,
    "šezdeset": 60,
    "devedeset": 90,
}


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Locally add missing conditional fields to existing assertion JSON files."
    )
    parser.add_argument("--source-root", type=Path, default=generator.DEFAULT_SOURCE_ROOT)
    parser.add_argument("--target-root", type=Path, default=generator.DEFAULT_TARGET_ROOT)
    parser.add_argument("--top-prefix", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--update-empty",
        action="store_true",
        help="Also replace empty conditional/temporal objects when a value is detected.",
    )
    return parser.parse_args()


def compact_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def first_text(*values: Any) -> str:
    parts: list[str] = []
    for value in values:
        if isinstance(value, str) and value.strip():
            parts.append(value)
        elif isinstance(value, dict):
            text = value.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text)
    return compact_text(" ".join(parts))


def extract_condition_text(text: str) -> str:
    normalized = compact_text(text)
    match = CONDITION_RE.search(normalized)
    if not match:
        return ""

    start = match.start()
    end_match = CLAUSE_END_RE.search(normalized, match.end())
    end = end_match.start() if end_match else len(normalized)
    clause = normalized[start:end].strip(" ,;.")

    # Avoid writing very long whole-article chunks if punctuation is sparse.
    words = clause.split()
    if len(words) > 80:
        clause = " ".join(words[:80]).rstrip(" ,;.")
    return clause


def detected_conditional(assertion: dict[str, Any]) -> dict[str, Any]:
    text = first_text(
        assertion.get("source_text"),
        assertion.get("object"),
        assertion.get("subject"),
    )
    condition_text = extract_condition_text(text)
    return {
        "condition_text": condition_text,
        "is_conditional": bool(condition_text),
    }


def number_to_int(value: str) -> int | None:
    normalized = value.lower()
    if normalized.isdigit():
        return int(normalized)
    return NUMBER_WORDS.get(normalized)


def deadline_days(value: int | None, unit: str) -> int | None:
    if value is None:
        return None
    normalized = unit.lower()
    if normalized.startswith("dan"):
        return value
    if normalized.startswith("mesec"):
        return value * 30
    if normalized.startswith("godin"):
        return value * 365
    return None


def extract_deadline(text: str) -> tuple[str, int | None]:
    normalized = compact_text(text)
    match = DEADLINE_RE.search(normalized)
    if not match:
        return "", None

    end_match = CLAUSE_END_RE.search(normalized, match.end())
    end = end_match.start() if end_match else match.end()
    deadline_text = normalized[match.start() : end].strip(" ,;.")
    value = number_to_int(match.group("value"))
    return deadline_text, deadline_days(value, match.group("unit"))


def extract_effective_date(text: str) -> str:
    normalized = compact_text(text)
    effective_match = EFFECTIVE_RE.search(normalized)
    if effective_match:
        clause = effective_match.group(0).strip(" ,;.")
        date_match = DATE_RE.search(clause)
        if date_match:
            return date_match.group(0)
        return clause

    date_match = DATE_RE.search(normalized)
    if date_match:
        return date_match.group(0)
    return ""


def detected_temporal(assertion: dict[str, Any]) -> dict[str, Any]:
    text = first_text(
        assertion.get("source_text"),
        assertion.get("object"),
        assertion.get("subject"),
    )
    deadline_text, days = extract_deadline(text)
    return {
        "deadline_text": deadline_text,
        "deadline_days": days,
        "effective_date": extract_effective_date(text),
    }


def conditional_needs_patch(assertion: Any, update_empty: bool) -> bool:
    if not isinstance(assertion, dict):
        return False

    conditional = assertion.get("conditional")
    if not isinstance(conditional, dict):
        return True
    if "condition_text" not in conditional or "is_conditional" not in conditional:
        return True
    if update_empty and not conditional.get("is_conditional") and not conditional.get("condition_text"):
        return bool(detected_conditional(assertion)["condition_text"])
    return False


def temporal_needs_patch(assertion: Any, update_empty: bool) -> bool:
    if not isinstance(assertion, dict):
        return False

    temporal = assertion.get("temporal")
    if not isinstance(temporal, dict):
        return True
    required = {"deadline_text", "deadline_days", "effective_date"}
    if not required.issubset(temporal):
        return True
    if update_empty and not temporal.get("deadline_text") and temporal.get("deadline_days") is None and not temporal.get("effective_date"):
        detected = detected_temporal(assertion)
        return bool(detected["deadline_text"] or detected["deadline_days"] is not None or detected["effective_date"])
    return False


def patch_data(data: Any, update_empty: bool) -> tuple[Any, int, int, int, int]:
    if not isinstance(data, list):
        return data, 0, 0, 0, 0

    patched_conditionals = 0
    conditional_true = 0
    patched_temporals = 0
    temporal_nonempty = 0
    for assertion in data:
        if conditional_needs_patch(assertion, update_empty):
            conditional = detected_conditional(assertion)
            assertion["conditional"] = conditional
            patched_conditionals += 1
            if conditional["is_conditional"]:
                conditional_true += 1

        if temporal_needs_patch(assertion, update_empty):
            temporal = detected_temporal(assertion)
            assertion["temporal"] = temporal
            patched_temporals += 1
            if temporal["deadline_text"] or temporal["deadline_days"] is not None or temporal["effective_date"]:
                temporal_nonempty += 1

    return data, patched_conditionals, conditional_true, patched_temporals, temporal_nonempty


def matching_source_for(target_file: Path, source_root: Path, target_root: Path) -> Path:
    relative = target_file.relative_to(target_root)
    return source_root / relative.with_suffix(".txt")


def main() -> int:
    args = parse_args()
    source_root = args.source_root.resolve()
    target_root = args.target_root.resolve()

    scanned = 0
    changed_files = 0
    patched_conditionals = 0
    conditional_true = 0
    patched_temporals = 0
    temporal_nonempty = 0
    failed = 0

    for target_file in sorted(target_root.rglob("*.json")):
        if args.limit is not None and changed_files >= args.limit:
            break

        source_file = matching_source_for(target_file, source_root, target_root)
        if args.top_prefix and (
            not source_file.exists()
            or not generator.top_folder_matches(source_file, source_root, args.top_prefix)
        ):
            continue

        scanned += 1
        try:
            data = json.loads(target_file.read_text(encoding="utf-8"))
            data, patched_c, true_c, patched_t, nonempty_t = patch_data(data, args.update_empty)
            if not patched_c and not patched_t:
                continue

            print(
                f"PATCH {target_file} conditional={patched_c}/{true_c} temporal={patched_t}/{nonempty_t}",
                flush=True,
            )
            changed_files += 1
            patched_conditionals += patched_c
            conditional_true += true_c
            patched_temporals += patched_t
            temporal_nonempty += nonempty_t

            if not args.dry_run:
                target_file.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
        except Exception as exc:
            failed += 1
            print(f"FAILED {target_file}: {exc}", file=sys.stderr, flush=True)

    print(
        "Done. "
        f"scanned={scanned}, changed_files={changed_files}, "
        f"patched_conditionals={patched_conditionals}, conditional_true={conditional_true}, "
        f"patched_temporals={patched_temporals}, temporal_nonempty={temporal_nonempty}, "
        f"failed={failed}",
        flush=True,
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
