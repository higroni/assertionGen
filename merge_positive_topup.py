#!/usr/bin/env python3
"""Merge a top-up LLM positive set into a base generated set."""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import random
import shutil
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge unique top-up positive conflict pairs.")
    parser.add_argument("--base-dir", type=Path, required=True)
    parser.add_argument("--topup-jsonl", type=Path, required=True)
    parser.add_argument("--target-total", type=int, default=500)
    parser.add_argument("--seed", type=int, default=20260702)
    return parser.parse_args()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as src:
        for line in src:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def stable_digest(*parts: str, length: int = 12) -> str:
    return hashlib.sha1("||".join(parts).encode("utf-8", errors="replace")).hexdigest()[:length]


def unique_case_id(raw_case_id: str, seen_case_ids: dict[str, int], *, source_name: str) -> str:
    case_id = raw_case_id or "CASE"
    if source_name == "topup":
        case_id = f"{case_id}_V3TOPUP"
    if case_id in seen_case_ids:
        seen_case_ids[case_id] += 1
        return f"{case_id}_DUP{seen_case_ids[case_id]:02d}"
    seen_case_ids[case_id] = 0
    return case_id


def split_rows(rows: list[dict[str, Any]], seed: int) -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(seed)
    shuffled = list(rows)
    rng.shuffle(shuffled)
    train_n = int(len(shuffled) * 0.72)
    validation_n = int(len(shuffled) * 0.08)
    return {
        "train": shuffled[:train_n],
        "validation": shuffled[train_n : train_n + validation_n],
        "test": shuffled[train_n + validation_n :],
    }


def main() -> int:
    args = parse_args()
    base_file = args.base_dir / "positive_conflict_pairs.jsonl"
    backup_file = args.base_dir / "positive_conflict_pairs.pre_topup.jsonl"
    if not base_file.exists():
        raise SystemExit(f"Missing base JSONL: {base_file}")
    if not args.topup_jsonl.exists():
        raise SystemExit(f"Missing top-up JSONL: {args.topup_jsonl}")
    if not backup_file.exists():
        shutil.copyfile(base_file, backup_file)

    merged: list[dict[str, Any]] = []
    seen_text_pairs: set[tuple[str, str]] = set()
    seen_case_ids: dict[str, int] = {}

    for source_name, source_rows in (
        ("base", read_jsonl(backup_file)),
        ("topup", read_jsonl(args.topup_jsonl)),
    ):
        for row in source_rows:
            proposal_text = str(row.get("proposal_text") or "").strip()
            existing_text = str(row.get("existing_text") or "").strip()
            if not proposal_text or not existing_text:
                continue
            text_pair = (proposal_text, existing_text)
            if text_pair in seen_text_pairs:
                continue
            seen_text_pairs.add(text_pair)
            row = dict(row)
            row["case_id"] = unique_case_id(str(row.get("case_id") or ""), seen_case_ids, source_name=source_name)
            row["id"] = "llmpos_" + stable_digest(row["case_id"], proposal_text, existing_text)
            row["merge_source"] = source_name
            merged.append(row)
            if len(merged) >= args.target_total:
                break
        if len(merged) >= args.target_total:
            break

    if len(merged) < args.target_total:
        raise SystemExit(f"Only {len(merged)} unique rows after top-up; target is {args.target_total}.")

    write_jsonl(base_file, merged)
    (args.base_dir / "positive_conflict_pairs.review.json").write_text(
        json.dumps({"pairs": merged}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    splits = split_rows(merged, args.seed)
    for name, split in splits.items():
        write_jsonl(args.base_dir / f"{name}.jsonl", split)

    category_counts = collections.Counter(row.get("expected_category") for row in merged)
    type_counts = collections.Counter(row.get("expected_conflict_type") for row in merged)
    source_counts = collections.Counter(row.get("merge_source") for row in merged)
    now = dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    report = {
        "merged_at": now,
        "final_total": len(merged),
        "from_sources": dict(source_counts),
        "unique_case_ids": len({row.get("case_id") for row in merged}),
        "unique_text_pairs": len({(row.get("proposal_text"), row.get("existing_text")) for row in merged}),
        "empty_text_rows": sum(not row.get("proposal_text") or not row.get("existing_text") for row in merged),
        "by_category": dict(category_counts),
        "top_types": dict(type_counts.most_common(30)),
        "splits": {name: len(split) for name, split in splits.items()},
    }
    (args.base_dir / "topup_merge_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# V3 Top-up Merge Report",
        "",
        f"Merged at: `{now}`",
        "",
        f"Final total: **{report['final_total']}**",
        f"Unique case IDs: **{report['unique_case_ids']}**",
        f"Unique text pairs: **{report['unique_text_pairs']}**",
        f"Empty text rows: **{report['empty_text_rows']}**",
        "",
        "## Sources",
    ]
    for name, count in source_counts.items():
        lines.append(f"- `{name}`: {count}")
    lines.extend(["", "## Splits"])
    for name, count in report["splits"].items():
        lines.append(f"- `{name}`: {count}")
    lines.extend(["", "## Categories"])
    for name, count in category_counts.most_common():
        lines.append(f"- `{name}`: {count}")
    (args.base_dir / "V3_TOPUP_MERGE_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

