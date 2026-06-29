#!/usr/bin/env python3
"""Build canonical dictionary seeds from the Phase 3 normalized corpus."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import validate_assertions as validator


DEFAULT_PHASE3_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase3")
DEFAULT_OUT_DIR = Path("phase4_dictionaries")
DEFAULT_MINISTRIES_FILE = Path("ministries_dictionary.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Phase 4 dictionary seeds from Phase 3 corpus.")
    parser.add_argument("--phase3-root", type=Path, default=DEFAULT_PHASE3_ROOT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--ministries-file", type=Path, default=DEFAULT_MINISTRIES_FILE)
    parser.add_argument("--min-count", type=int, default=2)
    parser.add_argument("--top-samples", type=int, default=20)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def canonical_key(value: str) -> str:
    key = validator.normalize_token(value)
    key = re.sub(r"_+", "_", key).strip("_")
    return key or "unknown"


def canonical_id(prefix: str, value: str) -> str:
    key = canonical_key(value).upper()
    key = re.sub(r"[^A-Z0-9]+", "_", key).strip("_")
    return f"{prefix}_{key[:80]}" if key else f"{prefix}_UNKNOWN"


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip(" ,;.")


def add(counter: Counter[str], value: Any) -> None:
    if isinstance(value, str):
        cleaned = compact(value)
        if cleaned:
            counter[cleaned] += 1


def add_many(counter: Counter[str], values: Any) -> None:
    if isinstance(values, list):
        for value in values:
            add(counter, value)
    else:
        add(counter, values)


def top_examples(samples: dict[str, list[dict[str, str]]], key: str, limit: int) -> list[dict[str, str]]:
    return samples.get(key, [])[:limit]


def entry_list(
    counter: Counter[str],
    prefix: str,
    min_count: int,
    samples: dict[str, list[dict[str, str]]],
    top_samples: int,
) -> list[dict[str, Any]]:
    grouped: dict[str, Counter[str]] = defaultdict(Counter)
    for value, count in counter.items():
        grouped[canonical_key(value)][value] += count

    entries: list[dict[str, Any]] = []
    for key, variants in grouped.items():
        total = sum(variants.values())
        if total < min_count:
            continue
        preferred = variants.most_common(1)[0][0]
        entries.append(
            {
                "canonical_id": canonical_id(prefix, preferred),
                "canonical_label": preferred,
                "canonical_key": key,
                "count": total,
                "aliases": [v for v, _ in variants.most_common()],
                "samples": top_examples(samples, key, top_samples),
                "review_status": "candidate",
            }
        )
    return sorted(entries, key=lambda item: (-item["count"], item["canonical_label"]))


def load_ministries(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = read_json(path)
    entries = data.get("entries", []) if isinstance(data, dict) else []
    out = []
    for idx, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            continue
        item = dict(entry)
        item["canonical_id"] = item.get("canonical_id") or f"RS_MIN_{idx:02d}"
        item["canonical_label"] = item["name"]
        item["type"] = "ministry"
        item["review_status"] = "seeded"
        out.append(item)
    return out


def build(args: argparse.Namespace) -> dict[str, Any]:
    root = args.phase3_root.resolve()
    role_counter: Counter[str] = Counter()
    procedure_counter: Counter[str] = Counter()
    legal_area_counter: Counter[str] = Counter()
    institution_counter: Counter[str] = Counter()
    person_counter: Counter[str] = Counter()
    territory_counter: Counter[str] = Counter()
    sanction_counter: Counter[str] = Counter()
    samples: dict[str, dict[str, list[dict[str, str]]]] = defaultdict(lambda: defaultdict(list))
    files = assertions = 0

    def sample(kind: str, raw: str, path: Path, assertion: dict[str, Any]) -> None:
        key = canonical_key(raw)
        bucket = samples[kind][key]
        if len(bucket) < args.top_samples:
            bucket.append(
                {
                    "path": str(path),
                    "assertion_id": str(assertion.get("id", "")),
                    "article_num": str(assertion.get("article_num", "")),
                    "source_text": str(assertion.get("source_text", ""))[:500],
                }
            )

    for path in sorted(root.rglob("*_phase3.json")):
        files += 1
        data = read_json(path)
        if not isinstance(data, list):
            continue
        for assertion in data:
            if not isinstance(assertion, dict):
                continue
            assertions += 1
            subject = assertion.get("subject") if isinstance(assertion.get("subject"), dict) else {}
            scope = assertion.get("scope") if isinstance(assertion.get("scope"), dict) else {}
            sanction = assertion.get("sanction") if isinstance(assertion.get("sanction"), dict) else {}

            role = subject.get("legal_role") if isinstance(subject, dict) else ""
            if isinstance(role, str) and role.strip():
                add(role_counter, role)
                sample("roles", role, path, assertion)

            for procedure in [scope.get("procedure") if isinstance(scope, dict) else ""]:
                if isinstance(procedure, str) and procedure.strip():
                    add(procedure_counter, procedure)
                    sample("procedures", procedure, path, assertion)

            for area in assertion.get("legal_areas") or []:
                if isinstance(area, str) and area.strip():
                    add(legal_area_counter, area)
                    sample("legal_areas", area, path, assertion)

            for institution in scope.get("institutions", []) if isinstance(scope, dict) else []:
                if isinstance(institution, str) and institution.strip():
                    add(institution_counter, institution)
                    sample("institutions", institution, path, assertion)

            for person in scope.get("persons", []) if isinstance(scope, dict) else []:
                if isinstance(person, str) and person.strip():
                    add(person_counter, person)
                    sample("persons", person, path, assertion)

            territory = scope.get("territory") if isinstance(scope, dict) else ""
            if isinstance(territory, str) and territory.strip():
                add(territory_counter, territory)
                sample("territories", territory, path, assertion)

            sanction_type = sanction.get("canonical_type") or sanction.get("type") if isinstance(sanction, dict) else ""
            if isinstance(sanction_type, str) and sanction_type.strip():
                add(sanction_counter, sanction_type)
                sample("sanctions", sanction_type, path, assertion)

    out_dir = args.out_dir
    dictionaries = {
        "roles_dictionary.json": {
            "kind": "roles",
            "entries": entry_list(role_counter, "ROLE", args.min_count, samples["roles"], args.top_samples),
        },
        "procedures_dictionary.json": {
            "kind": "procedures",
            "entries": entry_list(procedure_counter, "PROC", args.min_count, samples["procedures"], args.top_samples),
        },
        "legal_areas_dictionary.json": {
            "kind": "legal_areas",
            "entries": entry_list(legal_area_counter, "AREA", args.min_count, samples["legal_areas"], args.top_samples),
        },
        "institutions_dictionary.json": {
            "kind": "institutions",
            "seeded_ministries": load_ministries(args.ministries_file),
            "entries": entry_list(institution_counter, "INST", args.min_count, samples["institutions"], args.top_samples),
        },
        "persons_dictionary.json": {
            "kind": "persons",
            "entries": entry_list(person_counter, "PERSON", args.min_count, samples["persons"], args.top_samples),
        },
        "territories_dictionary.json": {
            "kind": "territories",
            "entries": entry_list(territory_counter, "TERR", args.min_count, samples["territories"], args.top_samples),
        },
        "sanctions_dictionary.json": {
            "kind": "sanctions",
            "entries": entry_list(sanction_counter, "SANC", 1, samples["sanctions"], args.top_samples),
        },
    }

    generated_at = datetime.now().isoformat(timespec="seconds")
    for filename, data in dictionaries.items():
        data.update(
            {
                "generated_at": generated_at,
                "source_root": str(root),
                "review_note": "Candidate dictionary generated from Phase 3 corpus; review aliases and canonical IDs before production use.",
            }
        )
        write_json(out_dir / filename, data)

    summary = {
        "generated_at": generated_at,
        "source_root": str(root),
        "files": files,
        "assertions": assertions,
        "dictionaries": {
            filename: len(data.get("entries", [])) + len(data.get("seeded_ministries", []))
            for filename, data in dictionaries.items()
        },
        "top_counts": {
            "roles": role_counter.most_common(20),
            "procedures": procedure_counter.most_common(20),
            "legal_areas": legal_area_counter.most_common(20),
            "institutions": institution_counter.most_common(20),
            "persons": person_counter.most_common(20),
            "territories": territory_counter.most_common(20),
            "sanctions": sanction_counter.most_common(20),
        },
    }
    write_json(out_dir / "phase4_dictionary_build_report.json", summary)
    write_markdown(out_dir / "PHASE4_DICTIONARY_BUILD_REPORT.md", summary)
    return summary


def md_table(rows: list[list[Any]], headers: list[str]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in row) + " |")
    return "\n".join(out)


def write_markdown(path: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Phase 4 Dictionary Build Report",
        "",
        f"Generated: `{summary['generated_at']}`",
        f"Source root: `{summary['source_root']}`",
        "",
        "## Summary",
        "",
        md_table(
            [["Files", summary["files"]], ["Assertions", summary["assertions"]]],
            ["Metric", "Value"],
        ),
        "",
        "## Dictionary Sizes",
        "",
        md_table([[k, v] for k, v in summary["dictionaries"].items()], ["Dictionary", "Entries"]),
        "",
    ]
    for kind, values in summary["top_counts"].items():
        lines.extend([f"## Top {kind}", "", md_table([[v, c] for v, c in values], ["Value", "Count"]), ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    summary = build(args)
    print(f"Done. files={summary['files']}, assertions={summary['assertions']}")
    for name, count in summary["dictionaries"].items():
        print(f"{name}: {count}")
    print(f"Output dir: {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
