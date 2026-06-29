#!/usr/bin/env python3
"""Import GROOVE.AI conflict-type suite into the assertionGen pipeline."""

from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


DEFAULT_GROOVE_ROOT = Path(r"D:\POSAO\OllamaProjects\GROOVE.AI")
DEFAULT_OUTPUT_DIR = Path("conflict_type_suite")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import conflict type taxonomy and examples.")
    parser.add_argument("--groove-root", type=Path, default=DEFAULT_GROOVE_ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--prefer-improved", action="store_true", default=True)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def parse_conflict_types(py_path: Path) -> dict[str, dict[str, Any]]:
    text = py_path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    categories: dict[str, str] = {}
    conflict_types: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        if node.name == "ConflictCategory":
            for item in node.body:
                if isinstance(item, ast.Assign) and isinstance(item.value, ast.Constant):
                    for target in item.targets:
                        if isinstance(target, ast.Name):
                            categories[target.id] = str(item.value.value)
        if node.name == "ConflictType":
            for item in node.body:
                if isinstance(item, ast.Assign) and isinstance(item.value, ast.Constant):
                    for target in item.targets:
                        if isinstance(target, ast.Name):
                            conflict_types[target.id] = str(item.value.value)

    mapping: dict[str, str] = {}
    current_category = ""
    for line in text.splitlines():
        category_match = re.search(r"ConflictType\.([A-Z0-9_]+)\s*:\s*ConflictCategory\.([A-Z0-9_]+)", line)
        if category_match:
            type_name = conflict_types.get(category_match.group(1), category_match.group(1).lower())
            mapping[type_name] = categories.get(category_match.group(2), category_match.group(2).lower())
            continue
        comment_match = re.search(r"CATEGORY\s+\d+:\s+([A-Z]+)", line)
        if comment_match:
            current_category = comment_match.group(1).lower()
    registry: dict[str, dict[str, Any]] = {}
    for enum_name, type_id in conflict_types.items():
        registry[type_id] = {
            "type_id": type_id,
            "enum_name": enum_name,
            "category": mapping.get(type_id, infer_category(type_id)),
            "is_legacy": enum_name in {
                "DIRECT_CONTRADICTION",
                "NORMATIVE_CONFLICT",
                "HIERARCHICAL_CONFLICT",
                "TEMPORAL_CONFLICT",
                "SEMANTIC_SIMILARITY",
                "DEFINITION_CONFLICT",
            },
            "supported_by_suite": False,
            "examples_count": 0,
        }
    return registry


def infer_category(type_id: str) -> str:
    if "temporal" in type_id or "deadline" in type_id or "period" in type_id or "validity" in type_id:
        return "temporal"
    if "procedure" in type_id or "appeal" in type_id or "registration" in type_id:
        return "procedural"
    if "definition" in type_id or "meaning" in type_id or "terminology" in type_id:
        return "definitional"
    if "scope" in type_id or "territorial" in type_id or "personal" in type_id:
        return "scope"
    if "law" in type_id or "regulation" in type_id or "constitutional" in type_id:
        return "hierarchical"
    if "interpret" in type_id or "meaning" in type_id:
        return "interpretive"
    if "sanction" in type_id or "penalty" in type_id or "compliance" in type_id:
        return "implementation"
    return "normative"


def load_suite(groove_root: Path, prefer_improved: bool) -> list[dict[str, Any]]:
    improved = groove_root / "complete_conflict_test_suite_improved.json"
    base = groove_root / "complete_conflict_test_suite.json"
    if prefer_improved and improved.exists():
        rows = read_json(improved)
        out = []
        for row in rows:
            out.append(
                {
                    "conflict_type": row.get("expected_conflict_type", ""),
                    "category": row.get("category", ""),
                    "draft": row.get("draft_content", ""),
                    "existing": row.get("existing_content", ""),
                    "explanation": row.get("explanation", ""),
                    "source_suite": str(improved),
                }
            )
        return out
    data = read_json(base)
    out = []
    for conflict_type, row in data.get("test_cases", {}).items():
        out.append(
            {
                "conflict_type": conflict_type,
                "category": row.get("category", ""),
                "draft": row.get("draft", ""),
                "existing": row.get("existing", ""),
                "explanation": f"Konflikt tipa {conflict_type}",
                "source_suite": str(base),
            }
        )
    return out


def make_eval_case(row: dict[str, Any], idx: int) -> dict[str, Any]:
    return {
        "case_id": f"CTYPE_{idx:04d}_{row['conflict_type']}",
        "proposal_text": row["draft"],
        "existing_text": row["existing"],
        "label": "conflict",
        "expected_conflict_type": row["conflict_type"],
        "expected_category": row["category"],
        "gold_reason": row.get("explanation", ""),
        "source_suite": row.get("source_suite", ""),
    }


def make_openai_training_row(row: dict[str, Any]) -> dict[str, Any]:
    answer = {
        "verdict": "conflict",
        "conflict_type": row["conflict_type"],
        "category": row["category"],
    }
    return {
        "messages": [
            {
                "role": "system",
                "content": "Ti si pravni ekspert. Analiziraj konflikt između predloga propisa i postojećeg propisa i vrati strogi JSON sa verdict, conflict_type i category.",
            },
            {
                "role": "user",
                "content": f"PREDLOG:\n{row['draft']}\n\nPOSTOJEĆI PROPIS:\n{row['existing']}",
            },
            {
                "role": "assistant",
                "content": json.dumps(answer, ensure_ascii=False, separators=(",", ":")),
            },
        ]
    }


def write_markdown_report(path: Path, registry: dict[str, dict[str, Any]], suite_rows: list[dict[str, Any]]) -> None:
    categories = Counter(item["category"] for item in registry.values())
    supported = Counter(row["category"] for row in suite_rows)
    unsupported = [item for item in registry.values() if not item["supported_by_suite"]]
    lines = [
        "# Conflict Type Suite Import Report",
        "",
        f"- registry types: `{len(registry)}`",
        f"- suite examples: `{len(suite_rows)}`",
        f"- supported registry types: `{sum(1 for item in registry.values() if item['supported_by_suite'])}`",
        f"- unsupported registry types: `{len(unsupported)}`",
        "",
        "## Registry Categories",
        "",
        "| Category | Types | Suite Examples |",
        "| --- | ---: | ---: |",
    ]
    for category, count in sorted(categories.items()):
        lines.append(f"| {category} | {count} | {supported.get(category, 0)} |")
    if unsupported:
        lines.extend(["", "## Unsupported Types", ""])
        for item in unsupported:
            lines.append(f"- `{item['type_id']}` ({item['category']})")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    registry = parse_conflict_types(args.groove_root / "modules" / "conflict_detector" / "conflict_types.py")
    suite_rows = load_suite(args.groove_root, args.prefer_improved)
    suite_by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in suite_rows:
        suite_by_type[row["conflict_type"]].append(row)
    for type_id, examples in suite_by_type.items():
        if type_id not in registry:
            registry[type_id] = {
                "type_id": type_id,
                "enum_name": "",
                "category": examples[0].get("category") or infer_category(type_id),
                "is_legacy": False,
                "supported_by_suite": True,
                "examples_count": len(examples),
            }
        else:
            registry[type_id]["supported_by_suite"] = True
            registry[type_id]["examples_count"] = len(examples)
            if examples[0].get("category"):
                registry[type_id]["category"] = examples[0]["category"]

    eval_cases = [make_eval_case(row, idx) for idx, row in enumerate(suite_rows, 1)]
    train_rows = [make_openai_training_row(row) for row in suite_rows]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "conflict_type_registry.json", registry)
    write_jsonl(args.output_dir / "conflict_type_eval_cases.jsonl", eval_cases)
    write_jsonl(args.output_dir / "conflict_type_openai_training.jsonl", train_rows)
    write_markdown_report(args.output_dir / "CONFLICT_TYPE_SUITE_IMPORT_REPORT.md", registry, suite_rows)
    print(f"Done. registry_types={len(registry)}, suite_examples={len(suite_rows)}, output={args.output_dir}")


if __name__ == "__main__":
    main()
