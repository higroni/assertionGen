#!/usr/bin/env python3
"""Create Phase 5 corpus enriched with approved canonical IDs and validity metadata."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from copy import deepcopy
from pathlib import Path
from typing import Any

import validate_assertions as validator


DEFAULT_INPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase3")
DEFAULT_OUTPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase5")
DEFAULT_DICT_DIR = Path("phase4_approved_dictionaries")
DEFAULT_REPORT_JSON = Path("phase5_enrichment_report.json")
DEFAULT_REPORT_MD = Path("PHASE5_ENRICHMENT_REPORT.md")
CANONICAL_HIERARCHY_LEVELS = {"constitution", "law", "bylaw", "decision", "rulebook"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create Phase 5 enriched JSON tree.")
    parser.add_argument("--input-root", type=Path, default=DEFAULT_INPUT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--dict-dir", type=Path, default=DEFAULT_DICT_DIR)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def key(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return validator.normalize_token(value).strip("_")


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def target_path(source_file: Path, input_root: Path, output_root: Path) -> Path:
    rel = source_file.relative_to(input_root)
    stem = rel.stem
    if stem.endswith("_phase3"):
        stem = stem[: -len("_phase3")]
    return output_root / rel.with_name(f"{stem}_phase5.json")


def load_approved(path: Path) -> dict[str, str]:
    data = read_json(path)
    mapping: dict[str, str] = {}
    for entry in data.get("approved", []):
        if not isinstance(entry, dict):
            continue
        cid = entry.get("canonical_id")
        if not isinstance(cid, str) or not cid:
            continue
        labels = [entry.get("canonical_label")]
        labels.extend(entry.get("aliases") or [])
        for label in labels:
            if isinstance(label, str) and label.strip():
                mapping[key(label)] = cid
    return mapping


def load_label_map(path: Path) -> dict[str, str]:
    data = read_json(path)
    mapping: dict[str, str] = {}
    for entry in data.get("approved", []):
        if not isinstance(entry, dict):
            continue
        cid = entry.get("canonical_id")
        label = entry.get("canonical_label")
        if isinstance(cid, str) and isinstance(label, str):
            mapping[cid] = label
    return mapping


def load_ministry_hints(path: Path) -> list[tuple[str, str]]:
    data = read_json(path)
    hints: list[tuple[str, str]] = []
    for entry in data.get("approved", []):
        if not isinstance(entry, dict):
            continue
        cid = entry.get("canonical_id")
        if not isinstance(cid, str) or not cid.startswith("RS_MIN_"):
            continue
        labels = [entry.get("canonical_label")]
        labels.extend(entry.get("aliases") or [])
        labels.extend(entry.get("keywords") or [])
        for label in labels:
            k = key(label)
            if k:
                hints.append((k, cid))
    hints.sort(key=lambda item: len(item[0]), reverse=True)
    return hints


def load_dictionaries(dict_dir: Path) -> dict[str, dict[str, str]]:
    institutions_path = dict_dir / "institutions_approved_dictionary.json"
    return {
        "roles": load_approved(dict_dir / "roles_approved_dictionary.json"),
        "procedures": load_approved(dict_dir / "procedures_approved_dictionary.json"),
        "legal_areas": load_approved(dict_dir / "legal_areas_approved_dictionary.json"),
        "institutions": load_approved(institutions_path),
        "persons": load_approved(dict_dir / "persons_approved_dictionary.json"),
        "territories": load_approved(dict_dir / "territories_approved_dictionary.json"),
        "sanctions": load_approved(dict_dir / "sanctions_approved_dictionary.json"),
        "institution_labels": load_label_map(institutions_path),
        "ministry_hints": load_ministry_hints(institutions_path),
    }


def lookup_many(values: Any, mapping: dict[str, str], stats: Counter[str], miss_key: str) -> list[str]:
    out: list[str] = []
    if not isinstance(values, list):
        return out
    for value in values:
        cid = mapping.get(key(value))
        if cid:
            out.append(cid)
        elif isinstance(value, str) and value.strip():
            stats[miss_key] += 1
    return unique(out)


def hint_matches(value_key: str, hint_key: str) -> bool:
    if hint_key in value_key:
        return True
    tokens = [token for token in hint_key.split("_") if len(token) >= 5]
    if not tokens:
        return False
    roots = [token[:5] for token in tokens]
    return all(root in value_key for root in roots)


def lookup_institutions(values: Any, dicts: dict[str, Any], stats: Counter[str]) -> list[str]:
    out: list[str] = []
    if not isinstance(values, list):
        return out
    mapping = dicts["institutions"]
    ministry_hints = dicts.get("ministry_hints", [])
    for value in values:
        value_key = key(value)
        cid = mapping.get(value_key)
        if not cid and isinstance(value, str) and value_key.startswith(("ministar", "ministarstvo")):
            for hint_key, hint_cid in ministry_hints:
                if hint_matches(value_key, hint_key):
                    cid = hint_cid
                    break
        if cid:
            out.append(cid)
        elif isinstance(value, str) and value.strip():
            stats["unmapped_institution"] += 1
    return unique(out)


def lookup_one(value: Any, mapping: dict[str, str], stats: Counter[str], miss_key: str) -> str:
    cid = mapping.get(key(value))
    if cid:
        return cid
    if isinstance(value, str) and value.strip():
        stats[miss_key] += 1
    return ""


def unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            out.append(value)
    return out


def infer_title(path: Path) -> str:
    return path.stem.removesuffix("_phase3")


def infer_hierarchy_from_path(path: Path, assertion: dict[str, Any]) -> str:
    existing = assertion.get("hierarchy_level")
    if isinstance(existing, str) and existing in CANONICAL_HIERARCHY_LEVELS:
        return existing
    text = f"{path} {assertion.get('source_text', '')}".lower()
    if "ustav" in text:
        return "constitution"
    if "pravilnik" in text:
        return "rulebook"
    if "odluka" in text:
        return "decision"
    if "zakon" in text:
        return "law"
    if "uredba" in text or "rešenje" in text or "resenje" in text:
        return "bylaw"
    return ""


def enrich_assertion(
    assertion: dict[str, Any],
    path: Path,
    dicts: dict[str, dict[str, str]],
    stats: Counter[str],
) -> dict[str, Any]:
    item = deepcopy(assertion)
    flags = set((item.get("phase3") or {}).get("quality_flags") or [])
    subject = item.get("subject") if isinstance(item.get("subject"), dict) else {}
    scope = item.get("scope") if isinstance(item.get("scope"), dict) else {}
    sanction = item.get("sanction") if isinstance(item.get("sanction"), dict) else {}

    role_id = lookup_one(subject.get("legal_role"), dicts["roles"], stats, "unmapped_role")
    if role_id:
        subject["legal_role_id"] = role_id
    elif subject.get("legal_role"):
        flags.add("unmapped_role")

    procedure_id = lookup_one(scope.get("procedure"), dicts["procedures"], stats, "unmapped_procedure")
    if procedure_id:
        scope["procedure_id"] = procedure_id
    elif scope.get("procedure"):
        flags.add("unmapped_procedure")

    legal_area_ids = lookup_many(item.get("legal_areas"), dicts["legal_areas"], stats, "unmapped_legal_area")
    if legal_area_ids:
        item["legal_area_ids"] = legal_area_ids
    elif item.get("legal_areas"):
        flags.add("unmapped_legal_area")

    approved_institution_ids = lookup_institutions(scope.get("institutions"), dicts, stats)
    existing_institution_ids = [x for x in scope.get("institution_ids", []) if isinstance(x, str)] if isinstance(scope.get("institution_ids"), list) else []
    scope["institution_ids"] = unique(existing_institution_ids + approved_institution_ids)
    if scope.get("institutions") and not approved_institution_ids and not existing_institution_ids:
        flags.add("unmapped_institution")

    person_ids = lookup_many(scope.get("persons"), dicts["persons"], stats, "unmapped_person")
    if person_ids:
        scope["person_ids"] = person_ids
    elif scope.get("persons"):
        flags.add("unmapped_person")

    territory_id = lookup_one(scope.get("territory"), dicts["territories"], stats, "unmapped_territory")
    if territory_id:
        scope["territory_id"] = territory_id
    elif scope.get("territory"):
        flags.add("unmapped_territory")

    sanction_id = lookup_one(sanction.get("canonical_type") or sanction.get("type"), dicts["sanctions"], stats, "unmapped_sanction")
    if sanction_id:
        sanction["canonical_type_id"] = sanction_id

    hierarchy = infer_hierarchy_from_path(path, item)
    if hierarchy not in CANONICAL_HIERARCHY_LEVELS:
        hierarchy = "bylaw"
    item["hierarchy_level"] = hierarchy

    item["document_metadata"] = {
        "title": infer_title(path),
        "act_type": "",
        "hierarchy_level": hierarchy,
        "gazette": "",
        "gazette_date": "",
        "consolidated_as_of": "",
        "valid_from": "",
        "valid_to": None,
        "status": "active",
    }
    item["validity"] = {
        "valid_from": "",
        "valid_to": None,
        "inherits_from_document": True,
        "temporal_scope_text": (item.get("temporal") or {}).get("effective_date", "") if isinstance(item.get("temporal"), dict) else "",
    }
    item["source_span"] = {
        "char_start": None,
        "char_end": None,
        "page": None,
    }

    normalized_slots = item.get("normalized_slots") if isinstance(item.get("normalized_slots"), dict) else {}
    normalized_slots.update(
        {
            "actor_role_id": role_id,
            "procedure_id": procedure_id,
            "institution_ids": scope.get("institution_ids", []),
            "person_ids": scope.get("person_ids", []),
            "territory_id": scope.get("territory_id", ""),
            "legal_area_ids": item.get("legal_area_ids", []),
            "sanction_type_id": sanction.get("canonical_type_id", ""),
            "valid_from": "",
            "valid_to": None,
        }
    )
    item["normalized_slots"] = normalized_slots

    phase3 = item.get("phase3") if isinstance(item.get("phase3"), dict) else {}
    item["phase5"] = {
        "schema_version": "phase5_enriched_v1",
        "quality_flags": sorted(flags),
    }
    item["phase3"] = phase3
    item["subject"] = subject
    item["scope"] = scope
    item["sanction"] = sanction

    for flag in flags:
        stats[f"flag:{flag}"] += 1
    stats["assertions_enriched"] += 1
    return item


def process_file(path: Path, input_root: Path, output_root: Path, dicts: dict[str, dict[str, str]], stats: Counter[str], overwrite: bool) -> None:
    out = target_path(path, input_root, output_root)
    if out.exists() and not overwrite:
        stats["files_skipped_existing"] += 1
        return
    data = read_json(path)
    if not isinstance(data, list):
        raise RuntimeError(f"JSON root is not a list: {path}")
    enriched = [enrich_assertion(a, path, dicts, stats) if isinstance(a, dict) else a for a in data]
    write_json(out, enriched)
    stats["files_written"] += 1


def write_report(path: Path, md_path: Path, stats: Counter[str], input_root: Path, output_root: Path) -> None:
    report = {"input_root": str(input_root), "output_root": str(output_root), "stats": dict(stats)}
    write_json(path, report)
    rows = "\n".join(f"| {k} | {v} |" for k, v in stats.most_common())
    md_path.write_text(
        "# Phase 5 Enrichment Report\n\n"
        f"Input root: `{input_root}`\n\n"
        f"Output root: `{output_root}`\n\n"
        "| Metric | Count |\n| --- | --- |\n"
        f"{rows}\n",
        encoding="utf-8",
    )


def main() -> int:
    args = parse_args()
    input_root = args.input_root.resolve()
    output_root = args.output_root.resolve()
    dicts = load_dictionaries(args.dict_dir)
    stats: Counter[str] = Counter()
    files = sorted(input_root.rglob("*_phase3.json"))
    if args.limit is not None:
        files = files[: args.limit]
    stats["files_seen"] = len(files)

    for idx, path in enumerate(files, start=1):
        process_file(path, input_root, output_root, dicts, stats, args.overwrite)
        if idx % 500 == 0:
            print(f"Processed {idx}/{len(files)}", flush=True)

    write_report(args.report_json, args.report_md, stats, input_root, output_root)
    print(
        f"Done. files_seen={stats['files_seen']}, files_written={stats['files_written']}, "
        f"assertions_enriched={stats['assertions_enriched']}",
        flush=True,
    )
    print(f"Output root: {output_root}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
