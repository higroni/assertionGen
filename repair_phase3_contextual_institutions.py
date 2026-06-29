#!/usr/bin/env python3
"""Resolve file-local institution aliases in Phase 3 output.

Legal texts often introduce a long institution name and then define a short
alias, for example "Komisija za ... (u daljem tekstu: Komisija)". This repair
keeps the extraction local and deterministic: aliases are resolved only inside
the same JSON file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import validate_assertions as validator


DEFAULT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase3")
DEFAULT_REPORT_JSON = Path("phase3_contextual_institution_repair_report.json")
DEFAULT_REPORT_MD = Path("PHASE3_CONTEXTUAL_INSTITUTION_REPAIR_REPORT.md")

ALIAS_RE = re.compile(
    r"(?P<full>[\w\s,\-./\"'„”čćžšđČĆŽŠĐ]{3,220}?)\s*"
    r"\(\s*u\s+daljem\s+tekstu\s*:\s*(?P<alias>[^)]+?)\s*\)",
    re.IGNORECASE | re.UNICODE,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resolve contextual Phase 3 institution aliases.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip(" ,;.:-")


def key(value: str) -> str:
    return validator.normalize_token(value or "").strip("_")


def clean_full_name(value: str) -> str:
    value = compact(value)
    for delimiter in ("; ", ". ", ": "):
        if delimiter in value:
            value = value.rsplit(delimiter, 1)[-1]
    starters = (
        "kao i ",
        "odnosno ",
        "i ",
        "za ",
        "u radu ",
        "rad ",
    )
    lowered = value.lower()
    for starter in starters:
        if lowered.startswith(starter):
            value = value[len(starter) :]
            break
    return compact(value)


def contextual_id(path: Path, alias: str, full_name: str) -> str:
    digest = hashlib.sha1(f"{path}|{alias}|{full_name}".encode("utf-8")).hexdigest()[:10].upper()
    alias_key = re.sub(r"[^A-Z0-9]+", "_", key(alias).upper()).strip("_")[:30]
    return f"CTXINST_{alias_key}_{digest}"


def collect_aliases(assertions: list[dict[str, Any]], path: Path) -> dict[str, dict[str, str]]:
    aliases: dict[str, dict[str, str]] = {}
    for assertion in assertions:
        text = assertion.get("source_text")
        if not isinstance(text, str):
            continue
        for match in ALIAS_RE.finditer(text):
            alias = compact(match.group("alias"))
            full_name = clean_full_name(match.group("full"))
            alias_key = key(alias)
            if not alias_key or not full_name:
                continue
            if len(full_name) < 5 or key(full_name) == alias_key:
                continue
            aliases[alias_key] = {
                "alias": alias,
                "full_name": full_name,
                "id": contextual_id(path, alias, full_name),
            }
    return aliases


def repair_assertion(assertion: dict[str, Any], aliases: dict[str, dict[str, str]], stats: Counter[str]) -> bool:
    scope = assertion.get("scope") if isinstance(assertion.get("scope"), dict) else {}
    institutions = scope.get("institutions")
    if not isinstance(institutions, list):
        return False

    changed = False
    resolved_ids: list[str] = []
    new_institutions: list[str] = []
    for institution in institutions:
        if not isinstance(institution, str):
            new_institutions.append(institution)
            continue
        alias = aliases.get(key(institution))
        if alias and validator.is_generic_institution(institution):
            new_institutions.append(alias["full_name"])
            resolved_ids.append(alias["id"])
            stats["aliases_resolved"] += 1
            changed = True
        else:
            new_institutions.append(institution)

    if not changed:
        return False

    existing_ids = scope.get("institution_ids") if isinstance(scope.get("institution_ids"), list) else []
    scope["institution_ids"] = unique([str(x) for x in existing_ids if isinstance(x, str)] + resolved_ids)
    scope["institutions"] = unique([str(x) for x in new_institutions if isinstance(x, str)])
    assertion["scope"] = scope

    phase3 = assertion.get("phase3") if isinstance(assertion.get("phase3"), dict) else {}
    flags = set(phase3.get("quality_flags") or [])
    if any(validator.is_generic_institution(x) for x in scope["institutions"]):
        flags.add("generic_institution_unresolved")
    else:
        flags.discard("generic_institution_unresolved")
    flags.add("generic_institution_resolved_by_local_alias")
    phase3["quality_flags"] = sorted(flags)
    assertion["phase3"] = phase3

    normalized_slots = assertion.get("normalized_slots") if isinstance(assertion.get("normalized_slots"), dict) else {}
    normalized_slots["institution_ids"] = scope["institution_ids"]
    assertion["normalized_slots"] = normalized_slots
    stats["assertions_changed"] += 1
    return True


def unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        value = compact(value)
        marker = value.lower()
        if value and marker not in seen:
            seen.add(marker)
            out.append(value)
    return out


def process_file(path: Path, dry_run: bool, stats: Counter[str]) -> None:
    data = read_json(path)
    if not isinstance(data, list):
        stats["non_list_json"] += 1
        return
    assertions = [item for item in data if isinstance(item, dict)]
    aliases = collect_aliases(assertions, path)
    if not aliases:
        stats["files_without_aliases"] += 1
        return
    stats["files_with_aliases"] += 1
    stats["aliases_found"] += len(aliases)
    changed = False
    for assertion in assertions:
        changed = repair_assertion(assertion, aliases, stats) or changed
    if changed:
        stats["files_changed"] += 1
        if not dry_run:
            write_json(path, data)


def write_reports(stats: Counter[str], args: argparse.Namespace) -> None:
    payload = {
        "root": str(args.root),
        "dry_run": args.dry_run,
        "stats": dict(stats),
    }
    write_json(args.report_json, payload)
    lines = [
        "# Phase 3 Contextual Institution Repair Report",
        "",
        f"Root: `{args.root}`",
        f"Dry run: `{args.dry_run}`",
        "",
        "| Metric | Count |",
        "| --- | ---: |",
    ]
    for name, count in stats.most_common():
        lines.append(f"| {name} | {count} |")
    args.report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    stats: Counter[str] = Counter()
    files = sorted(args.root.rglob("*_phase3.json"))
    stats["files_seen"] = len(files)
    for idx, path in enumerate(files, 1):
        process_file(path, args.dry_run, stats)
        if idx % 500 == 0:
            print(f"Processed {idx}/{len(files)}")
    write_reports(stats, args)
    print(f"Done. files_seen={stats['files_seen']}, files_changed={stats['files_changed']}, aliases_resolved={stats['aliases_resolved']}")


if __name__ == "__main__":
    main()
