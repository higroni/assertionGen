#!/usr/bin/env python3
"""Locally migrate generated assertion JSON files to the conflict-detection schema."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import generate_assertions as generator
from fix_existing_conditionals import (
    compact_text,
    detected_conditional,
    detected_temporal,
    extract_condition_text,
)


DEFAULT_MINISTRIES_FILE = Path(__file__).with_name("ministries_dictionary.json")

EXCEPTION_RE = re.compile(
    r"\b(?:osim\s+ako|osim|izuzev|izuzetno|ne\s+primenjuje\s+se\s+na|ne\s+odnosi\s+se\s+na)\b[^.;]*",
    re.IGNORECASE,
)
INTERNAL_REF_RE = re.compile(
    r"\b(?:člana?|čl\.|stava?|tač\.?|tačke)\s+\d+[a-zA-Z]?(?:\.\s*)?(?:\s*(?:ovog|ove)\s+\w+)?",
    re.IGNORECASE,
)
EXTERNAL_REF_RE = re.compile(
    r"\b(?:zakon(?:a|om|u)?|uredb(?:a|e|om|u)?|pravilnik(?:a|om|u)?|odluk(?:a|e|om|u)?)\s+"
    r"(?:o|kojim|koja|koje|o\s+)?[^.;,]{3,120}",
    re.IGNORECASE,
)
MONEY_RE = re.compile(
    r"(?:od\s+)?\d[\d.\s]*(?:,\d+)?\s*(?:do\s+\d[\d.\s]*(?:,\d+)?\s*)?(?:dinara|RSD)",
    re.IGNORECASE,
)
SANCTION_RE = re.compile(
    r"\b(?:kazniće\s+se|kazna|novčana\s+kazna|prekršaj|zatvor|zaštitna\s+mera|sankcija)\b[^.;]*",
    re.IGNORECASE,
)
TERRITORY_RE = re.compile(
    r"\b(?:na\s+teritoriji|na\s+području|u\s+Republici\s+Srbiji|Autonomne\s+pokrajine|opštine|grada)\b[^.;,]*",
    re.IGNORECASE,
)
PROCEDURE_RE = re.compile(
    r"\b(?:postupak|postupku|procedura|proceduri|upravni\s+postupak|sudski\s+postupak|inspekcijski\s+nadzor|javna\s+nabavka)\b[^.;]*",
    re.IGNORECASE,
)
INSTITUTION_RE = re.compile(
    r"\b(?:ministarstvo|vlada|narodna\s+skupština|sud|tužilaštvo|organ|agencija|komisija|fond|zavod|narodna\s+banka|opština|grad)\b[^.;,]*",
    re.IGNORECASE,
)
MINISTRY_SPECIFIC_RE = re.compile(
    r"\bministarstvo\b(?:\s+(?:nadle\u017eno|nadle\u017eno\s+za|nadle\u017eno\s+za\s+poslove|"
    r"nadle\u017ean|nadle\u017ean\s+za|nadle\u017ean\s+za\s+poslove)\b)?\s+[^.;,\n]{3,140}",
    re.IGNORECASE,
)
GENERIC_INSTITUTIONS = {
    "ministarstvo",
    "organ",
    "agencija",
    "komisija",
    "fond",
    "zavod",
    "sud",
    "grad",
    "opstina",
    "op\u0161tina",
}
PERSON_RE = re.compile(
    r"\b(?:fizičko\s+lice|pravno\s+lice|preduzetnik|zaposleni|poslodavac|državljanin|stranac|lice|korisnik|vlasnik|investitor|obveznik)\b[^.;,]*",
    re.IGNORECASE,
)


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Migrate existing assertion JSON files locally.")
    parser.add_argument("--source-root", type=Path, default=generator.DEFAULT_SOURCE_ROOT)
    parser.add_argument("--target-root", type=Path, default=generator.DEFAULT_TARGET_ROOT)
    parser.add_argument("--top-prefix", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None, help="Limit number of changed files.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--ministries-file", type=Path, default=DEFAULT_MINISTRIES_FILE)
    parser.add_argument(
        "--update-existing",
        action="store_true",
        help="Also replace existing non-empty migrated fields with parser output.",
    )
    return parser.parse_args()


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def unique_strings(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        cleaned = compact_text(value).strip(" ,;.")
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


def assertion_text(assertion: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("source_text", "subject", "action", "object"):
        value = assertion.get(key)
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, dict):
            for child_key in ("text", "verb", "lemma", "normalized", "legal_role"):
                child = value.get(child_key)
                if isinstance(child, str):
                    parts.append(child)
    return compact_text(" ".join(parts))


def detect_conditions(assertion: dict[str, Any]) -> list[str]:
    existing = assertion.get("conditional")
    values: list[str] = []
    if isinstance(existing, dict):
        condition_text = existing.get("condition_text")
        if isinstance(condition_text, str):
            values.append(condition_text)
    detected = extract_condition_text(assertion_text(assertion))
    if detected:
        values.append(detected)
    return unique_strings(values)


def detect_exceptions(text: str) -> list[str]:
    return unique_strings([match.group(0) for match in EXCEPTION_RE.finditer(text)])


def normalize_institution_key(value: str) -> str:
    replacements = str.maketrans(
        {
            "\u010d": "c",
            "\u0107": "c",
            "\u0161": "s",
            "\u0111": "dj",
            "\u017e": "z",
            "\u010c": "c",
            "\u0106": "c",
            "\u0160": "s",
            "\u0110": "dj",
            "\u017d": "z",
        }
    )
    return re.sub(r"\s+", " ", value.translate(replacements).lower()).strip(" ,;.")


def normalize_search_text(value: str) -> str:
    return re.sub(r"[_\W]+", " ", normalize_institution_key(value), flags=re.UNICODE).strip()


def load_ministries(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries") if isinstance(data, dict) else []
    return [entry for entry in entries if isinstance(entry, dict) and isinstance(entry.get("name"), str)]


def ministry_from_context(assertion: dict[str, Any], ministries: list[dict[str, Any]]) -> str:
    if not ministries:
        return ""
    text_parts = [assertion_text(assertion)]
    legal_areas = assertion.get("legal_areas")
    if isinstance(legal_areas, list):
        text_parts.extend(value for value in legal_areas if isinstance(value, str))
    haystack = normalize_search_text(" ".join(text_parts))

    best_name = ""
    best_score = 0
    for entry in ministries:
        score = 0
        name = str(entry.get("name") or "")
        keywords = entry.get("keywords") if isinstance(entry.get("keywords"), list) else []
        for raw_keyword in [name, *[kw for kw in keywords if isinstance(kw, str)]]:
            keyword = normalize_search_text(raw_keyword)
            if keyword and keyword in haystack:
                score += max(1, len(keyword.split()))
        if score > best_score:
            best_name = name
            best_score = score
    return best_name if best_score else ""


def trim_institution(value: str) -> str:
    cleaned = compact_text(value).strip(" ,;.")
    stop_match = re.search(
        r"\s+\b(?:koje|koji|koja|je|su|mo\u017ee|mogu|vr\u0161i|donosi|vodi|utvr\u0111uje|"
        r"propisuje|obrazuje|odlu\u010duje|u\s+roku|najkasnije|u\s+skladu)\b",
        cleaned,
        flags=re.IGNORECASE,
    )
    if stop_match:
        cleaned = cleaned[: stop_match.start()].strip(" ,;.")
    return cleaned


def detect_institutions(text: str) -> list[str]:
    values: list[str] = []
    for match in MINISTRY_SPECIFIC_RE.finditer(text):
        candidate = trim_institution(match.group(0))
        if normalize_institution_key(candidate) not in GENERIC_INSTITUTIONS:
            values.append(candidate)
    for match in INSTITUTION_RE.finditer(text):
        candidate = trim_institution(match.group(0))
        if normalize_institution_key(candidate) in GENERIC_INSTITUTIONS:
            continue
        values.append(candidate)
    return unique_strings(values)


def is_generic_ministry(value: str) -> bool:
    return normalize_institution_key(value) == "ministarstvo"


def specific_ministries_from_values(values: list[str]) -> list[str]:
    ministries: list[str] = []
    for value in values:
        key = normalize_institution_key(value)
        if key.startswith("ministarstvo") and key != "ministarstvo":
            ministries.append(value)
    return unique_strings(ministries)


def specific_ministries_from_assertion(assertion: dict[str, Any]) -> list[str]:
    text_values = specific_ministries_from_values(detect_institutions(assertion_text(assertion)))
    scope = assertion.get("scope")
    existing: list[str] = []
    if isinstance(scope, dict) and isinstance(scope.get("institutions"), list):
        existing = [value for value in scope["institutions"] if isinstance(value, str)]
    return unique_strings(text_values + specific_ministries_from_values(existing))


def assertion_mentions_generic_ministry(assertion: dict[str, Any]) -> bool:
    text = assertion_text(assertion)
    if not re.search(r"\bministarstvo\b", text, flags=re.IGNORECASE):
        return False
    return not specific_ministries_from_values(detect_institutions(text))


def resolve_ministry_context(data: list[Any], ministries: list[dict[str, Any]] | None = None) -> int:
    changed = 0
    recent_ministry = ""
    ministries = ministries or []

    for assertion in data:
        if not isinstance(assertion, dict):
            continue

        specific = specific_ministries_from_assertion(assertion)
        fallback_ministry = recent_ministry or ministry_from_context(assertion, ministries)
        scope = assertion.get("scope")
        if isinstance(scope, dict):
            institutions = scope.get("institutions")
            if isinstance(institutions, list):
                resolved: list[str] = []
                replaced = False
                for institution in institutions:
                    if isinstance(institution, str) and is_generic_ministry(institution) and fallback_ministry:
                        resolved.append(fallback_ministry)
                        replaced = True
                    else:
                        resolved.append(institution)
                if replaced:
                    new_institutions = unique_strings([v for v in resolved if isinstance(v, str)])
                    if new_institutions != institutions:
                        scope["institutions"] = new_institutions
                        changed += 1
            elif assertion_mentions_generic_ministry(assertion) and fallback_ministry:
                scope["institutions"] = [fallback_ministry]
                changed += 1

        if specific:
            recent_ministry = specific[-1]

    return changed


def detect_scope(assertion: dict[str, Any]) -> dict[str, Any]:
    text = assertion_text(assertion)
    temporal = assertion.get("temporal") if isinstance(assertion.get("temporal"), dict) else {}
    time_parts = []
    if isinstance(temporal, dict):
        for key in ("deadline_text", "effective_date"):
            value = temporal.get(key)
            if isinstance(value, str) and value:
                time_parts.append(value)

    return {
        "persons": unique_strings([m.group(0) for m in PERSON_RE.finditer(text)]),
        "institutions": detect_institutions(text),
        "territory": unique_strings([m.group(0) for m in TERRITORY_RE.finditer(text)])[0]
        if TERRITORY_RE.search(text)
        else "",
        "time": "; ".join(unique_strings(time_parts)),
        "procedure": unique_strings([m.group(0) for m in PROCEDURE_RE.finditer(text)])[0]
        if PROCEDURE_RE.search(text)
        else "",
    }


def norm_polarity(assertion: dict[str, Any]) -> str:
    text = assertion_text(assertion).lower()
    action = assertion.get("action") if isinstance(assertion.get("action"), dict) else {}
    action_type = str(action.get("action_type", "")).lower() if isinstance(action, dict) else ""
    modality = str(action.get("modality", "")).lower() if isinstance(action, dict) else ""

    if SANCTION_RE.search(text):
        return "sanction"
    if "zabr" in action_type or "zabran" in modality or "nije dozvoljeno" in text or "ne sme" in text:
        return "prohibition"
    if "obaveza" in action_type or "dužan" in text or "mora" in text or "obavezan" in text:
        return "obligation"
    if "dovoljeno" in action_type or "dozvoljeno" in text or "ima pravo" in text or "može" in text:
        return "permission"
    if "definicija" in action_type or "smatra se" in text or "jeste" in text or "je" in text:
        return "definition"
    if "nadlež" in text or "ovlašć" in text or "vrši" in text:
        return "competence"
    return ""


def hierarchy_level(path: Path, assertion: dict[str, Any]) -> str:
    haystack = f"{path} {assertion_text(assertion)}".lower()
    if "ustav" in haystack:
        return "constitution"
    if "pravilnik" in haystack:
        return "rulebook"
    if "odluka" in haystack:
        return "decision"
    if "zakon" in haystack:
        return "law"
    if "uredba" in haystack or "naredba" in haystack:
        return "bylaw"
    return ""


def legal_effect(assertion: dict[str, Any]) -> dict[str, list[str]]:
    text = assertion_text(assertion)
    lower = text.lower()
    obj = assertion.get("object")
    object_text = obj.get("text") if isinstance(obj, dict) and isinstance(obj.get("text"), str) else ""
    action = assertion.get("action") if isinstance(assertion.get("action"), dict) else {}
    action_type = str(action.get("action_type", "")).lower() if isinstance(action, dict) else ""

    effect = {"creates": [], "modifies": [], "terminates": [], "defines": []}
    if "definicija" in action_type or "smatra se" in lower or "u smislu" in lower:
        effect["defines"].append(object_text or text)
    if any(token in lower for token in ("osniva", "ustanovljava", "uspostavlja", "stiče", "ima pravo", "dužan je")):
        effect["creates"].append(object_text or text)
    if any(token in lower for token in ("menja se", "dopunjuje se", "izmen", "dopun")):
        effect["modifies"].append(object_text or text)
    if any(token in lower for token in ("prestaje da važi", "ukida se", "briše se", "prestaje")):
        effect["terminates"].append(object_text or text)
    return {key: unique_strings(value) for key, value in effect.items()}


def references(text: str) -> dict[str, list[str]]:
    internal = [m.group(0) for m in INTERNAL_REF_RE.finditer(text)]
    external = [m.group(0) for m in EXTERNAL_REF_RE.finditer(text)]
    return {
        "internal": unique_strings(internal),
        "external": unique_strings(external),
    }


def sanction(text: str) -> dict[str, Any]:
    match = SANCTION_RE.search(text)
    amount = MONEY_RE.search(text)
    sanction_text = match.group(0).strip(" ,;.") if match else ""
    lower = sanction_text.lower()
    sanction_type = ""
    if "novčana" in lower or (amount and "kazn" in lower):
        sanction_type = "novčana kazna"
    elif "zatvor" in lower:
        sanction_type = "zatvor"
    elif "prekršaj" in lower:
        sanction_type = "prekršaj"
    elif "zaštitna" in lower:
        sanction_type = "zaštitna mera"
    elif match:
        sanction_type = "sankcija"
    return {
        "exists": bool(match),
        "text": sanction_text,
        "amount": amount.group(0).strip() if amount else "",
        "type": sanction_type,
    }


def fill_missing(assertion: dict[str, Any], path: Path, update_existing: bool) -> int:
    changed = 0
    text = assertion_text(assertion)

    def set_field(key: str, value: Any) -> None:
        nonlocal changed
        if update_existing or key not in assertion or assertion.get(key) in ("", [], {}, None):
            if assertion.get(key) != value:
                assertion[key] = value
                changed += 1

    if "conditional" not in assertion or not isinstance(assertion.get("conditional"), dict):
        set_field("conditional", detected_conditional(assertion))
    if "temporal" not in assertion or not isinstance(assertion.get("temporal"), dict):
        set_field("temporal", detected_temporal(assertion))

    set_field("conditions", detect_conditions(assertion))
    set_field("exceptions", detect_exceptions(text))
    set_field("scope", detect_scope(assertion))
    set_field("norm_polarity", norm_polarity(assertion))
    set_field("hierarchy_level", hierarchy_level(path, assertion))
    set_field("legal_effect", legal_effect(assertion))
    set_field("references", references(text))
    set_field("sanction", sanction(text))
    return changed


def source_matches(target_file: Path, source_root: Path, target_root: Path, prefixes: list[str]) -> bool:
    if not prefixes:
        return True
    source_file = source_root / target_file.relative_to(target_root).with_suffix(".txt")
    return source_file.exists() and generator.top_folder_matches(source_file, source_root, prefixes)


def main() -> int:
    args = parse_args()
    source_root = args.source_root.resolve()
    target_root = args.target_root.resolve()
    ministries = load_ministries(args.ministries_file)

    scanned = 0
    changed_files = 0
    changed_assertions = 0
    failed = 0

    for target_file in sorted(target_root.rglob("*.json")):
        if args.limit is not None and changed_files >= args.limit:
            break
        if not source_matches(target_file, source_root, target_root, args.top_prefix):
            continue

        scanned += 1
        try:
            data = json.loads(target_file.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue
            assertion_changes = 0
            for assertion in data:
                if isinstance(assertion, dict):
                    assertion_changes += fill_missing(assertion, target_file, args.update_existing)
            assertion_changes += resolve_ministry_context(data, ministries)
            if not assertion_changes:
                continue
            changed_files += 1
            changed_assertions += sum(1 for item in data if isinstance(item, dict))
            print(f"MIGRATE {target_file} field_changes={assertion_changes}", flush=True)
            if not args.dry_run:
                target_file.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
        except Exception as exc:
            failed += 1
            print(f"FAILED {target_file}: {exc}", file=sys.stderr, flush=True)

    print(
        f"Done. scanned={scanned}, changed_files={changed_files}, "
        f"changed_assertions={changed_assertions}, failed={failed}",
        flush=True,
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
