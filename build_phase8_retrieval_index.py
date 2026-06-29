#!/usr/bin/env python3
"""Build an offline retrieval snapshot from Phase 6 assertions.

The JSONL output is intentionally simple: it can feed BM25/OpenSearch,
pgvector metadata loading, synthetic dataset generation, and rule-engine tests.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import validate_assertions as validator


DEFAULT_INPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase6")
DEFAULT_OUTPUT_DIR = Path("phase8_retrieval_index")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Phase 8 retrieval JSONL snapshot.")
    parser.add_argument("--input-root", type=Path, default=DEFAULT_INPUT_ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compact(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def list_values(value: Any) -> list[str]:
    if isinstance(value, list):
        return [compact(x) for x in value if isinstance(x, str) and compact(x)]
    if isinstance(value, str) and compact(value):
        return [compact(value)]
    return []


def token_key(value: str) -> str:
    return validator.normalize_token(value).strip("_")


def tokens_from_text(*parts: str) -> list[str]:
    tokens: list[str] = []
    for part in parts:
        for token in re.split(r"\s+", token_key(part).replace("_", " ")):
            if len(token) >= 3:
                tokens.append(token)
    seen: set[str] = set()
    out: list[str] = []
    for token in tokens:
        if token not in seen:
            seen.add(token)
            out.append(token)
    return out


def first_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def index_record(assertion: dict[str, Any], path: Path, input_root: Path) -> dict[str, Any]:
    subject = first_dict(assertion.get("subject"))
    action = first_dict(assertion.get("action"))
    obj = first_dict(assertion.get("object"))
    scope = first_dict(assertion.get("scope"))
    sanction = first_dict(assertion.get("sanction"))
    metadata = first_dict(assertion.get("document_metadata"))
    validity = first_dict(assertion.get("validity"))
    source_span = first_dict(assertion.get("source_span"))
    phase6 = first_dict(assertion.get("phase6"))
    phase5 = first_dict(assertion.get("phase5"))

    source_text = compact(assertion.get("source_text"))
    search_text = compact(
        " ".join(
            [
                source_text,
                compact(subject.get("text")),
                compact(subject.get("normalized")),
                compact(action.get("verb")),
                compact(action.get("lemma")),
                compact(obj.get("text")),
                compact(obj.get("normalized")),
                " ".join(list_values(assertion.get("conditions"))),
                " ".join(list_values(assertion.get("exceptions"))),
                " ".join(list_values(scope.get("persons"))),
                " ".join(list_values(scope.get("institutions"))),
                compact(scope.get("procedure")),
                compact(scope.get("territory")),
                " ".join(list_values(assertion.get("legal_areas"))),
                compact(sanction.get("text")),
            ]
        )
    )

    return {
        "assertion_id": assertion.get("id", ""),
        "doc_id": assertion.get("doc_id", ""),
        "phase6_file": str(path),
        "relative_file": str(path.relative_to(input_root)),
        "source_path": assertion.get("source_path", ""),
        "article_num": assertion.get("article_num", ""),
        "paragraph_num": assertion.get("paragraph_num", ""),
        "item_num": assertion.get("item_num", ""),
        "search_text": search_text,
        "tokens": tokens_from_text(search_text),
        "filters": {
            "legal_area_ids": list_values(assertion.get("legal_area_ids")),
            "legal_areas": list_values(assertion.get("legal_areas")),
            "institution_ids": list_values(scope.get("institution_ids")),
            "institutions": list_values(scope.get("institutions")),
            "procedure_id": compact(scope.get("procedure_id")),
            "procedure": compact(scope.get("procedure")),
            "territory_id": compact(scope.get("territory_id")),
            "territory": compact(scope.get("territory")),
            "norm_polarity": compact(assertion.get("norm_polarity")),
            "action_type": compact(action.get("action_type")),
            "modality": compact(action.get("modality")),
            "hierarchy_level": compact(assertion.get("hierarchy_level") or metadata.get("hierarchy_level")),
            "sanction_type_id": compact(sanction.get("canonical_type_id")),
            "valid_from": compact(validity.get("valid_from") or metadata.get("valid_from")),
            "valid_to": validity.get("valid_to") if validity.get("valid_to") is not None else metadata.get("valid_to"),
            "status": compact(metadata.get("status")),
        },
        "conflict_slots": {
            "subject_text": compact(subject.get("text")),
            "subject_role_id": compact(subject.get("legal_role_id")),
            "object_text": compact(obj.get("text")),
            "object_normalized": compact(obj.get("normalized")),
            "conditions": list_values(assertion.get("conditions")),
            "exceptions": list_values(assertion.get("exceptions")),
        },
        "provenance": {
            "source_span": source_span,
            "source_text": source_text,
        },
        "quality_flags": sorted(set(list_values(phase5.get("quality_flags")) + list_values(phase6.get("quality_flags")))),
        "confidence": assertion.get("confidence"),
    }


def update_stats(record: dict[str, Any], stats: Counter[str], top_values: dict[str, Counter[str]]) -> None:
    stats["records"] += 1
    filters = record["filters"]
    for name in ("norm_polarity", "action_type", "hierarchy_level", "status"):
        value = filters.get(name)
        if value:
            top_values[name][value] += 1
    for name in ("legal_area_ids", "institution_ids"):
        values = filters.get(name) or []
        if values:
            stats[f"with_{name}"] += 1
            for value in values:
                top_values[name][value] += 1
    span = record["provenance"]["source_span"]
    if span.get("char_start") is not None and span.get("char_end") is not None:
        stats["with_source_span"] += 1
    for flag in record.get("quality_flags") or []:
        stats[f"flag:{flag}"] += 1


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = args.output_dir / "assertions.jsonl"
    manifest_path = args.output_dir / "manifest.json"
    report_path = args.output_dir / "PHASE8_RETRIEVAL_INDEX_REPORT.md"

    files = sorted(args.input_root.rglob("*_phase6.json"))
    if args.limit:
        files = files[: args.limit]
    stats: Counter[str] = Counter(files_seen=len(files))
    top_values: dict[str, Counter[str]] = defaultdict(Counter)

    with jsonl_path.open("w", encoding="utf-8") as out:
        for idx, path in enumerate(files, 1):
            data = read_json(path)
            if not isinstance(data, list):
                stats["files_non_list"] += 1
                continue
            for assertion in data:
                if not isinstance(assertion, dict):
                    stats["assertion_non_object"] += 1
                    continue
                record = index_record(assertion, path, args.input_root)
                out.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
                update_stats(record, stats, top_values)
            if idx % 500 == 0:
                print(f"Processed {idx}/{len(files)}")

    manifest = {
        "input_root": str(args.input_root),
        "output_jsonl": str(jsonl_path),
        "stats": dict(stats),
        "top_values": {name: counter.most_common(30) for name, counter in top_values.items()},
    }
    write_json(manifest_path, manifest)
    lines = [
        "# Phase 8 Retrieval Index Report",
        "",
        f"Input: `{args.input_root}`",
        f"Output JSONL: `{jsonl_path}`",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for name, count in stats.most_common():
        lines.append(f"| {name} | {count} |")
    lines.extend(["", "## Top Values", ""])
    for name, counter in top_values.items():
        lines.append(f"### {name}")
        for value, count in counter.most_common(15):
            lines.append(f"- `{value}`: {count}")
        lines.append("")
    report_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Done. records={stats['records']}, output={jsonl_path}")


if __name__ == "__main__":
    main()
