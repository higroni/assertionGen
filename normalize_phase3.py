#!/usr/bin/env python3
"""Create Phase 3 normalized assertion corpus in a parallel output tree."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from typing import Any

import generate_assertions as generator
import validate_assertions as validator


DEFAULT_INPUT_ROOT = generator.DEFAULT_TARGET_ROOT
DEFAULT_OUTPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase3")
DEFAULT_REPORT = Path("phase3_normalization_report.json")
DEFAULT_REPORT_MD = Path("PHASE3_NORMALIZATION_REPORT.md")
DEFAULT_MINISTRIES_FILE = Path("ministries_dictionary.json")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


ACTION_TYPE_MAP = {
    "definicija": "definition",
    "definition": "definition",
    "definisano": "definition",
    "obaveza": "obligation",
    "obligation": "obligation",
    "obligacija": "obligation",
    "obligatorno": "obligation",
    "duty": "obligation",
    "zabrana": "prohibition",
    "zabranjeno": "prohibition",
    "prohibition": "prohibition",
    "dovoljeno": "permission",
    "dozvoljeno": "permission",
    "dopušteno": "permission",
    "dopusteno": "permission",
    "permission": "permission",
    "dozvola": "permission",
    "dovoljenje": "permission",
    "nadležnost": "competence",
    "nadleznost": "competence",
    "kompetencija": "competence",
    "kompetenca": "competence",
    "competence": "competence",
    "compentence": "competence",
    "ovlašćenje": "competence",
    "ovlascenje": "competence",
    "sankcija": "sanction",
    "sanction": "sanction",
    "kazna": "sanction",
    "terminacija": "termination",
    "termination": "termination",
    "terminates": "termination",
    "terminating": "termination",
    "terminated": "termination",
    "ukidanje": "termination",
    "prestanak": "termination",
    "prestanak važenja": "termination",
    "prestanak_vazenja": "termination",
    "modifikacija": "modification",
    "modification": "modification",
    "modifies": "modification",
    "legal_effect": "legal_effect",
    "temporal": "temporal",
    "procedure": "procedure",
    "izuzetak": "exception",
    "exemption": "exception",
}

MODALITY_MAP = {
    "nije_definisano": "unspecified",
    "nije definisano": "unspecified",
    "nie_definisano": "unspecified",
    "definisano": "specified",
    "obavezno": "mandatory",
    "obaveza": "mandatory",
    "obligation": "mandatory",
    "obligacija": "mandatory",
    "obligatorno": "mandatory",
    "zabranjeno": "prohibited",
    "zabrana": "prohibited",
    "prohibition": "prohibited",
    "dovoljeno": "permitted",
    "dozvoljeno": "permitted",
    "dopušteno": "permitted",
    "dopusteno": "permitted",
    "permission": "permitted",
    "permitovano": "permitted",
    "pravo": "permitted",
    "competence": "competence",
    "kompetencija": "competence",
    "definition": "definition",
    "definicija": "definition",
    "sanction": "sanction",
    "sankcija": "sanction",
}

NORM_POLARITY_MAP = {
    **ACTION_TYPE_MAP,
    "right": "permission",
    "događaj": "temporal",
    "dogadjaj": "temporal",
    "entry_into_force": "temporal",
    "terminus": "termination",
    "terminatio": "termination",
    "terminacja": "termination",
    "terminate": "termination",
}

HIERARCHY_MAP = {
    "constitution": "constitution",
    "ustav": "constitution",
    "law": "law",
    "zakon": "law",
    "code": "law",
    "bylaw": "bylaw",
    "uredba": "bylaw",
    "naredba": "bylaw",
    "agreement": "bylaw",
    "decision": "decision",
    "odluka": "decision",
    "rulebook": "rulebook",
    "pravilnik": "rulebook",
    "other": "other",
}

ENTITY_TYPE_MAP = {
    "PER": "PERSON",
    "PERSON": "PERSON",
    "ORG": "ORGANIZATION",
    "ORGANIZATION": "ORGANIZATION",
    "LOC": "LOCATION",
    "LOCATION": "LOCATION",
    "OTHER": "OTHER",
    "DOC": "DOCUMENT",
    "LAW": "LEGAL_ACT",
    "ACT": "LEGAL_ACT",
    "TIME": "TIME",
    "EVENT": "EVENT",
    "ACTION": "ACTION",
    "PROCEDURE": "PROCEDURE",
    "MONEY": "MONEY",
    "ORG_PER": "MIXED",
}

SANCTION_TYPE_MAP = {
    "": "",
    "sanction": "sanction",
    "sankcija": "sanction",
    "kazna": "sanction",
    "novčana kazna": "fine",
    "novcana kazna": "fine",
    "novcana_kazna": "fine",
    "zatvor": "imprisonment",
    "prekršaj": "misdemeanor",
    "prekrsaj": "misdemeanor",
    "privredni_prestup": "commercial_offense",
    "krivično_delo": "criminal_offense",
    "krivicno_delo": "criminal_offense",
    "zaštitna mera": "protective_measure",
    "zastitna mera": "protective_measure",
    "zastitna_mera": "protective_measure",
    "disciplinska_mera": "disciplinary_measure",
    "disciplinska_sankcija": "disciplinary_measure",
    "disciplinska_odgovornost": "disciplinary_liability",
    "ništavost": "nullity",
    "nistavost": "nullity",
    "pravna_posledica": "legal_consequence",
    "odgovornost_za_stetu": "liability_for_damage",
    "administrativna_mera": "administrative_measure",
    "prohibition": "prohibition",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create normalized Phase 3 JSON tree.")
    parser.add_argument("--input-root", type=Path, default=DEFAULT_INPUT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--ministries-file", type=Path, default=DEFAULT_MINISTRIES_FILE)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def phase3_target_path(source_file: Path, input_root: Path, output_root: Path) -> Path:
    relative = source_file.relative_to(input_root)
    return output_root / relative.with_name(f"{relative.stem}_phase3.json")


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def ascii_key(value: Any) -> str:
    if value is None:
        return ""
    return validator.normalize_token(str(value)).strip("_")


def map_value(value: Any, mapping: dict[str, str], default: str = "") -> str:
    key = ascii_key(value)
    if key in mapping:
        return mapping[key]
    raw = compact(str(value)) if value is not None else ""
    if raw in mapping:
        return mapping[raw]
    if raw.upper() in mapping:
        return mapping[raw.upper()]
    if raw.lower() in mapping:
        return mapping[raw.lower()]
    return raw if raw else default


def canonical_action_type(value: Any) -> str:
    mapped = map_value(value, ACTION_TYPE_MAP)
    key = ascii_key(value).replace("_", " ")
    if mapped in {
        "definition",
        "obligation",
        "prohibition",
        "permission",
        "competence",
        "sanction",
        "termination",
        "modification",
        "temporal",
        "procedure",
        "exception",
        "legal_effect",
    }:
        return mapped
    if any(t in key for t in ("obavez", "oblig", "duty", "zahtev")):
        return "obligation"
    if any(t in key for t in ("zabran", "prohib", "ogranic")):
        return "prohibition"
    if any(t in key for t in ("dozvol", "dovolj", "dopust", "permit", "permis", "pravo", "right")):
        return "permission"
    if any(t in key for t in ("defin", "znacenje", "smatra")):
        return "definition"
    if any(t in key for t in ("kompet", "nadlez", "ovlasc", "ovlas")):
        return "competence"
    if any(t in key for t in ("sank", "kazn", "prekrs", "zatvor")):
        return "sanction"
    if any(t in key for t in ("termin", "prestan", "ukid", "van snage", "bris")):
        return "termination"
    if any(t in key for t in ("modif", "menja", "izmen", "dopun")):
        return "modification"
    if any(t in key for t in ("temporal", "stupanje", "rok", "doga", "entry")):
        return "temporal"
    if any(t in key for t in ("proced", "postup", "izvrs")):
        return "procedure"
    if any(t in key for t in ("izuz", "exempt", "exception")):
        return "exception"
    if any(t in key for t in ("efekat", "effect", "posled")):
        return "legal_effect"
    return "other" if key else ""


def canonical_modality(value: Any) -> str:
    mapped = map_value(value, MODALITY_MAP)
    key = ascii_key(value).replace("_", " ")
    if mapped in {
        "unspecified",
        "specified",
        "mandatory",
        "prohibited",
        "permitted",
        "competence",
        "definition",
        "sanction",
        "conditional",
        "termination",
    }:
        return mapped
    if not key:
        return "unspecified"
    if any(t in key for t in ("nije defin", "nedef", "nijedno", "nije")):
        return "unspecified"
    if any(t in key for t in ("obavez", "oblig", "zahtev", "neophodno", "potrebno")):
        return "mandatory"
    if any(t in key for t in ("zabran", "prohib", "restrik", "ogranic", "ne sme")):
        return "prohibited"
    if any(t in key for t in ("dozvol", "dovolj", "dopust", "permit", "permis", "pravo", "moguc")):
        return "permitted"
    if any(t in key for t in ("defin", "znacenje")):
        return "definition"
    if any(t in key for t in ("kompet", "nadlez", "ovlasc", "ovlas")):
        return "competence"
    if any(t in key for t in ("sank", "kazn")):
        return "sanction"
    if any(t in key for t in ("uslov", "osim")):
        return "conditional"
    if any(t in key for t in ("termin", "ukid", "prestan")):
        return "termination"
    return "specified"


def canonical_norm_polarity(value: Any, action_type: str) -> str:
    mapped = canonical_action_type(value)
    if mapped and mapped != "other":
        return mapped
    return action_type or ""


def canonical_entity_type(value: Any) -> str:
    key = ascii_key(value)
    if not key:
        return "OTHER"
    if key in {"per", "person"} or "per" in key and "org" not in key:
        return "PERSON"
    if key in {"org", "organization"}:
        return "ORGANIZATION"
    if "org" in key and "per" in key:
        return "MIXED"
    if key in {"loc", "location", "territory"}:
        return "LOCATION"
    if any(t in key for t in ("doc", "document")):
        return "DOCUMENT"
    if any(t in key for t in ("law", "act", "decision", "legal_act")):
        return "LEGAL_ACT"
    if any(t in key for t in ("date", "time", "event")):
        return "TIME"
    if any(t in key for t in ("money", "finance")):
        return "MONEY"
    if any(t in key for t in ("proc", "procedure")):
        return "PROCEDURE"
    if "action" in key:
        return "ACTION"
    if "contract" in key:
        return "CONTRACT"
    if "legal" in key:
        return "LEGAL_CONCEPT"
    return ENTITY_TYPE_MAP.get(str(value).strip(), "OTHER")


def canonical_sanction_type(value: Any) -> str:
    mapped = map_value(value, SANCTION_TYPE_MAP)
    key = ascii_key(value).replace("_", " ")
    if mapped in {
        "sanction",
        "fine",
        "imprisonment",
        "misdemeanor",
        "commercial_offense",
        "criminal_offense",
        "protective_measure",
        "disciplinary_measure",
        "disciplinary_liability",
        "nullity",
        "legal_consequence",
        "liability_for_damage",
        "administrative_measure",
        "prohibition",
    }:
        return mapped
    if not key:
        return ""
    if "novc" in key or "dinara" in key:
        return "fine"
    if "zatvor" in key:
        return "imprisonment"
    if "prekrs" in key:
        return "misdemeanor"
    if "privredni prestup" in key:
        return "commercial_offense"
    if "krivic" in key:
        return "criminal_offense"
    if "zastit" in key:
        return "protective_measure"
    if "disciplin" in key:
        return "disciplinary_measure"
    if "nistav" in key:
        return "nullity"
    if "stet" in key or "odgovornost" in key:
        return "liability"
    if "administr" in key:
        return "administrative_measure"
    return "sanction"


def normalize_text(value: str) -> str:
    text = compact(value).lower()
    text = re.sub(r"[“”„”\"'`]+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ,;.")


def ensure_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def ensure_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def load_ministries(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = read_json(path)
    entries = data.get("entries") if isinstance(data, dict) else []
    out: list[dict[str, Any]] = []
    for idx, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            continue
        item = dict(entry)
        item["canonical_id"] = item.get("canonical_id") or f"RS_MIN_{idx:02d}"
        out.append(item)
    return out


def ministry_index(ministries: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for entry in ministries:
        names = [entry.get("name", "")]
        names.extend(entry.get("aliases") or [])
        for name in names:
            if isinstance(name, str) and name:
                index[ascii_key(name)] = entry
    return index


def ministry_from_context(assertion: dict[str, Any], ministries: list[dict[str, Any]]) -> dict[str, Any] | None:
    parts = [str(assertion.get("source_text", ""))]
    areas = assertion.get("legal_areas")
    if isinstance(areas, list):
        parts.extend(str(x) for x in areas if isinstance(x, str))
    haystack = ascii_key(" ".join(parts)).replace("_", " ")
    best: tuple[int, dict[str, Any] | None] = (0, None)
    for entry in ministries:
        score = 0
        keys = [entry.get("name", "")]
        keys.extend(entry.get("keywords") or [])
        for raw in keys:
            if not isinstance(raw, str) or not raw:
                continue
            needle = ascii_key(raw).replace("_", " ")
            if needle and needle in haystack:
                score += max(1, len(needle.split()))
        if score > best[0]:
            best = (score, entry)
    return best[1]


def normalize_institutions(
    assertion: dict[str, Any],
    ministries: list[dict[str, Any]],
    ministry_by_key: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str], list[str]]:
    scope = ensure_dict(assertion.get("scope"))
    institutions = [str(x).strip(" ,;.()\"'") for x in ensure_list(scope.get("institutions")) if isinstance(x, str)]
    normalized: list[str] = []
    ids: list[str] = []
    flags: list[str] = []
    fallback = ministry_from_context(assertion, ministries)

    for inst in institutions:
        if not inst:
            continue
        key = ascii_key(inst)
        entry = ministry_by_key.get(key)
        if not entry and key == "ministarstvo" and fallback:
            entry = fallback
            flags.append("generic_ministry_resolved_by_context")
        if entry:
            normalized.append(entry["name"])
            ids.append(entry["canonical_id"])
        else:
            normalized.append(inst)
            if validator.is_generic_institution(inst):
                flags.append("generic_institution_unresolved")

    return unique_strings(normalized), unique_strings(ids), unique_strings(flags)


def unique_strings(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        cleaned = compact(value)
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


def normalize_legal_areas(values: Any) -> list[str]:
    return unique_strings([normalize_text(str(v)) for v in ensure_list(values) if isinstance(v, str) and v.strip()])


def make_default_nested(assertion: dict[str, Any]) -> None:
    if not isinstance(assertion.get("subject"), dict):
        assertion["subject"] = {"text": str(assertion.get("subject", "")), "normalized": "", "entity_type": "", "legal_role": ""}
    if not isinstance(assertion.get("action"), dict):
        assertion["action"] = {"verb": str(assertion.get("action", "")), "lemma": "", "modality": "", "negation": False, "action_type": ""}
    if not isinstance(assertion.get("object"), dict):
        text = "" if assertion.get("object") is None else str(assertion.get("object"))
        assertion["object"] = {"text": text, "normalized": normalize_text(text)}
    if not isinstance(assertion.get("temporal"), dict):
        assertion["temporal"] = {"deadline_text": "", "deadline_days": None, "effective_date": ""}
    if not isinstance(assertion.get("conditional"), dict):
        assertion["conditional"] = {"condition_text": "", "is_conditional": False}
    if not isinstance(assertion.get("scope"), dict):
        assertion["scope"] = {"persons": [], "institutions": [], "territory": "", "time": "", "procedure": ""}
    if not isinstance(assertion.get("legal_effect"), dict):
        assertion["legal_effect"] = {"creates": [], "modifies": [], "terminates": [], "defines": []}
    if not isinstance(assertion.get("references"), dict):
        assertion["references"] = {"internal": [], "external": []}
    if not isinstance(assertion.get("sanction"), dict):
        assertion["sanction"] = {"exists": False, "text": "", "amount": "", "type": ""}


def normalize_assertion(
    assertion: dict[str, Any],
    ministries: list[dict[str, Any]],
    ministry_by_key: dict[str, dict[str, Any]],
    stats: Counter[str],
) -> dict[str, Any]:
    item = deepcopy(assertion)
    make_default_nested(item)
    original_values: dict[str, Any] = {}
    quality_flags: list[str] = []

    subject = ensure_dict(item["subject"])
    action = ensure_dict(item["action"])
    obj = ensure_dict(item["object"])
    conditional = ensure_dict(item["conditional"])
    scope = ensure_dict(item["scope"])
    effect = ensure_dict(item["legal_effect"])
    refs = ensure_dict(item["references"])
    sanction = ensure_dict(item["sanction"])

    for field in ("entity_type",):
        original_values[f"subject.{field}"] = subject.get(field)
    original_values["action.action_type"] = action.get("action_type")
    original_values["action.modality"] = action.get("modality")
    original_values["norm_polarity"] = item.get("norm_polarity")
    original_values["hierarchy_level"] = item.get("hierarchy_level")
    original_values["sanction.type"] = sanction.get("type")

    subject["normalized"] = subject.get("normalized") or normalize_text(str(subject.get("text", "")))
    subject["entity_type"] = canonical_entity_type(subject.get("entity_type"))

    obj["text"] = str(obj.get("text", ""))
    obj["normalized"] = obj.get("normalized") or normalize_text(obj["text"])

    action["action_type"] = canonical_action_type(action.get("action_type"))
    action["modality"] = canonical_modality(action.get("modality"))
    if not isinstance(action.get("negation"), bool):
        action["negation"] = bool(action.get("negation"))
        quality_flags.append("patched_action_negation_type")

    polarity = canonical_norm_polarity(item.get("norm_polarity"), action.get("action_type") or "")
    item["norm_polarity"] = polarity
    item["hierarchy_level"] = map_value(item.get("hierarchy_level"), HIERARCHY_MAP)

    item["conditions"] = ensure_list(item.get("conditions"))
    if conditional.get("is_conditional") and not item["conditions"] and conditional.get("condition_text"):
        item["conditions"] = [conditional["condition_text"]]
        quality_flags.append("conditions_filled_from_conditional")
    item["exceptions"] = ensure_list(item.get("exceptions"))

    scope["persons"] = ensure_list(scope.get("persons"))
    scope["institutions"], institution_ids, inst_flags = normalize_institutions(item, ministries, ministry_by_key)
    scope["institution_ids"] = institution_ids
    scope["territory"] = compact(str(scope.get("territory", "")))
    scope["time"] = compact(str(scope.get("time", "")))
    scope["procedure"] = compact(str(scope.get("procedure", "")))
    quality_flags.extend(inst_flags)

    for key in ("creates", "modifies", "terminates", "defines"):
        effect[key] = ensure_list(effect.get(key))
    refs["internal"] = ensure_list(refs.get("internal"))
    refs["external"] = ensure_list(refs.get("external"))

    sanction["exists"] = bool(sanction.get("exists"))
    sanction["type"] = canonical_sanction_type(sanction.get("type"))
    sanction["canonical_type"] = sanction["type"]

    item["legal_areas"] = normalize_legal_areas(item.get("legal_areas"))
    item["source_text"] = str(item.get("source_text", ""))
    item["source_path"] = str(item.get("source_path", ""))
    if not isinstance(item.get("confidence"), (int, float)):
        item["confidence"] = None
        quality_flags.append("confidence_non_numeric")

    item["phase3"] = {
        "schema_version": "phase3_normalized_v1",
        "original_values": original_values,
        "quality_flags": unique_strings(quality_flags),
    }
    item["normalized_slots"] = {
        "subject_entity_type": subject["entity_type"],
        "action_type": action["action_type"],
        "modality": action["modality"],
        "norm_polarity": item["norm_polarity"],
        "hierarchy_level": item["hierarchy_level"],
        "institution_ids": institution_ids,
        "legal_area_ids": [validator.normalize_token(v) for v in item["legal_areas"]],
        "deadline_days": ensure_dict(item.get("temporal")).get("deadline_days"),
        "condition_logic": "present" if item["conditions"] else "none",
        "exception_logic": "present" if item["exceptions"] else "none",
    }

    for flag in quality_flags:
        stats[f"flag:{flag}"] += 1
    return item


def process_file(
    source_file: Path,
    input_root: Path,
    output_root: Path,
    ministries: list[dict[str, Any]],
    ministry_by_key: dict[str, dict[str, Any]],
    stats: Counter[str],
    overwrite: bool,
) -> None:
    target_file = phase3_target_path(source_file, input_root, output_root)
    if target_file.exists() and not overwrite:
        stats["files_skipped_existing"] += 1
        return
    data = read_json(source_file)
    if not isinstance(data, list):
        raise RuntimeError(f"JSON root is not a list: {source_file}")
    normalized = [
        normalize_assertion(item, ministries, ministry_by_key, stats) if isinstance(item, dict) else item
        for item in data
    ]
    write_json(target_file, normalized)
    stats["files_written"] += 1
    stats["assertions_written"] += sum(1 for item in normalized if isinstance(item, dict))


def write_report(path: Path, md_path: Path, stats: Counter[str], input_root: Path, output_root: Path) -> None:
    report = {
        "input_root": str(input_root),
        "output_root": str(output_root),
        "stats": dict(stats),
    }
    write_json(path, report)
    rows = "\n".join(f"| {k} | {v} |" for k, v in stats.most_common())
    md = (
        "# Phase 3 Normalization Report\n\n"
        f"Input root: `{input_root}`\n\n"
        f"Output root: `{output_root}`\n\n"
        "| Metric | Count |\n| --- | --- |\n"
        f"{rows}\n"
    )
    md_path.write_text(md, encoding="utf-8")


def main() -> int:
    args = parse_args()
    input_root = args.input_root.resolve()
    output_root = args.output_root.resolve()
    ministries = load_ministries(args.ministries_file)
    ministry_by_key = ministry_index(ministries)
    stats: Counter[str] = Counter()

    files = sorted(input_root.rglob("*.json"))
    if args.limit is not None:
        files = files[: args.limit]
    stats["files_seen"] = len(files)

    for idx, source_file in enumerate(files, start=1):
        process_file(
            source_file,
            input_root,
            output_root,
            ministries,
            ministry_by_key,
            stats,
            args.overwrite,
        )
        if idx % 500 == 0:
            print(f"Processed {idx}/{len(files)}", flush=True)

    write_report(args.report_json, args.report_md, stats, input_root, output_root)
    print(
        f"Done. files_seen={stats['files_seen']}, files_written={stats['files_written']}, "
        f"assertions_written={stats['assertions_written']}",
        flush=True,
    )
    print(f"Output root: {output_root}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
