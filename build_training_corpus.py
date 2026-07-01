#!/usr/bin/env python3
"""Build a reviewed pair-level training corpus for legal conflict detection."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_SOURCES = [
    {
        "alias": "pos_v2",
        "jsonl": "llm_positive_conflicts_v2_batch25/positive_conflict_pairs.jsonl",
        "review_db": "llm_positive_conflicts_v2_batch25/silver_review.db",
        "source_kind": "reviewed_silver_positive_v2",
        "default_label": "conflict",
    },
    {
        "alias": "pos_v3",
        "jsonl": "llm_positive_conflicts_v3_batch25/positive_conflict_pairs.jsonl",
        "review_db": "llm_positive_conflicts_v3_batch25/silver_review.db",
        "source_kind": "reviewed_silver_positive_v3",
        "default_label": "conflict",
    },
    {
        "alias": "hneg_v1",
        "jsonl": "llm_hard_negatives_v1_batch25/hard_negative_pairs.jsonl",
        "review_db": "llm_hard_negatives_v1_batch25/hard_negative_review.db",
        "source_kind": "reviewed_silver_hard_negative_v1",
        "default_label": "no_conflict",
    },
    {
        "alias": "realneg_v1",
        "jsonl": "real_no_conflicts_v1/real_no_conflict_pairs.jsonl",
        "review_db": "real_no_conflicts_v1/real_no_conflict_review.db",
        "source_kind": "reviewed_real_no_conflict_v1",
        "default_label": "no_conflict",
        "optional": True,
    },
]

ALLOWED_REVIEW_VERDICTS = {"confirmed", "false_positive", "uncertain", "skip"}
SPLIT_RATIOS = {"train": 0.72, "dev": 0.08, "test": 0.20}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            rows.append(row)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def load_reviews(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(path)
    con = sqlite3.connect(path)
    try:
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT case_id, verdict, note, updated_at FROM reviews").fetchall()
        return {row["case_id"]: dict(row) for row in rows}
    finally:
        con.close()


def embedded_reviews(rows: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    reviews: dict[str, dict[str, str]] = {}
    for row in rows:
        case_id = clean_str(row.get("case_id") or row.get("id"))
        verdict = clean_str(row.get("review_status"))
        if case_id and verdict in ALLOWED_REVIEW_VERDICTS:
            reviews[case_id] = {
                "case_id": case_id,
                "verdict": verdict,
                "note": clean_str(row.get("review_note")),
                "updated_at": clean_str(row.get("review_updated_at")),
            }
    return reviews


def normalize_text_for_hash(text: str) -> str:
    return " ".join((text or "").split()).strip().lower()


def sha1_text(*parts: str) -> str:
    payload = "\n---\n".join(normalize_text_for_hash(part) for part in parts)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def clean_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def corrected_label(original_label: str, verdict: str) -> str | None:
    if verdict == "confirmed":
        return original_label
    if verdict == "false_positive":
        if original_label == "conflict":
            return "no_conflict"
        if original_label == "no_conflict":
            return "conflict"
    return None


def normalize_pair(
    row: dict[str, Any],
    spec: dict[str, str],
    review: dict[str, str],
    dataset_id: str,
    source_file: Path,
) -> dict[str, Any] | None:
    original_label = clean_str(row.get("label") or spec["default_label"])
    verdict = clean_str(review.get("verdict", ""))
    if verdict not in {"confirmed", "false_positive"}:
        return None
    label = corrected_label(original_label, verdict)
    if label not in {"conflict", "no_conflict"}:
        return None

    proposal_text = clean_str(row.get("proposal_text"))
    existing_text = clean_str(row.get("existing_text"))
    original_case_id = clean_str(row.get("case_id") or row.get("id"))
    if not original_case_id:
        original_case_id = sha1_text(proposal_text, existing_text)[:12]

    anchor = row.get("existing_anchor") if isinstance(row.get("existing_anchor"), dict) else {}
    slot_diffs = as_list(row.get("slot_diffs") or row.get("similar_slots"))
    expected_category = clean_str(row.get("expected_category") or row.get("near_miss_category"))
    if label == "conflict":
        expected_conflict_type = clean_str(row.get("expected_conflict_type"))
    else:
        expected_conflict_type = "no_conflict"

    text_pair_hash = sha1_text(proposal_text, existing_text)
    case_id = f"{spec['alias']}__{original_case_id}"
    source_dataset = spec["alias"]
    source_kind = spec["source_kind"]
    if verdict == "false_positive":
        source_kind = f"{source_kind}_corrected_by_review"

    return {
        "case_id": case_id,
        "original_case_id": original_case_id,
        "dataset_id": dataset_id,
        "source_dataset": source_dataset,
        "source_kind": source_kind,
        "source_file": str(source_file),
        "label": label,
        "original_label": original_label,
        "label_strength": "reviewed_silver",
        "review_status": verdict,
        "expected_category": expected_category,
        "expected_conflict_type": expected_conflict_type,
        "near_miss_category": clean_str(row.get("near_miss_category")),
        "near_miss_conflict_type": clean_str(row.get("near_miss_conflict_type")),
        "negative_strategy": clean_str(row.get("negative_strategy")),
        "legal_area": clean_str(row.get("legal_area")),
        "proposal_text": proposal_text,
        "existing_text": existing_text,
        "proposal_context": clean_str(row.get("proposal_context")),
        "existing_context": clean_str(row.get("existing_context")),
        "slot_diffs": slot_diffs,
        "similar_slots": as_list(row.get("similar_slots")),
        "anchor": {
            "assertion_uid": clean_str(anchor.get("assertion_uid")),
            "assertion_id": clean_str(anchor.get("assertion_id")),
            "doc_id": clean_str(anchor.get("doc_id")),
            "article_num": clean_str(anchor.get("article_num")),
            "hierarchy_level": clean_str(anchor.get("hierarchy_level")),
            "source_path": clean_str(anchor.get("source_path")),
        },
        "negative_reason": clean_str(row.get("negative_reason")),
        "conflict_explanation": clean_str(row.get("conflict_explanation")),
        "why_it_is_hard": clean_str(row.get("why_it_is_hard")),
        "institutions": as_list(row.get("institutions")),
        "roles": as_list(row.get("roles")),
        "source_positive_case_id": clean_str(row.get("source_positive_case_id")),
        "quality_flags": {
            "needs_human_review": bool(row.get("needs_human_review", False)),
            "risk_notes": as_list(row.get("risk_notes")),
        },
        "review": {
            "reviewer": "human",
            "verdict": verdict,
            "note": clean_str(review.get("note")),
            "updated_at": clean_str(review.get("updated_at")),
        },
        "split_group": {
            "doc_id": clean_str(anchor.get("doc_id")),
            "anchor_assertion_uid": clean_str(anchor.get("assertion_uid")),
            "source_path": clean_str(anchor.get("source_path")),
            "source_dataset": source_dataset,
        },
        "text_pair_hash": text_pair_hash,
    }


def group_key(row: dict[str, Any]) -> str:
    split_group = row.get("split_group") or {}
    return (
        clean_str(split_group.get("doc_id"))
        or clean_str(split_group.get("anchor_assertion_uid"))
        or clean_str(row.get("case_id"))
    )


def split_rows(rows: list[dict[str, Any]], seed: int) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for row in rows:
        groups[group_key(row)].append(row)

    rng = random.Random(seed)
    group_items = list(groups.items())
    rng.shuffle(group_items)
    group_items.sort(key=lambda item: len(item[1]), reverse=True)

    total_by_label = collections.Counter(row["label"] for row in rows)
    targets = {
        split: {
            label: total_by_label[label] * ratio for label in total_by_label
        }
        for split, ratio in SPLIT_RATIOS.items()
    }
    assigned: dict[str, list[dict[str, Any]]] = {split: [] for split in SPLIT_RATIOS}
    assigned_counts = {split: collections.Counter() for split in SPLIT_RATIOS}

    def total_score(
        candidate_split: str | None = None,
        candidate_rows: list[dict[str, Any]] | None = None,
    ) -> float:
        candidate_counts = collections.Counter(row["label"] for row in candidate_rows or [])
        candidate_size = len(candidate_rows or [])
        value = 0.0
        for split in SPLIT_RATIOS:
            for label in total_by_label:
                target = max(targets[split][label], 1.0)
                projected = assigned_counts[split][label]
                if split == candidate_split:
                    projected += candidate_counts[label]
                value += ((projected - targets[split][label]) / target) ** 2
            total_target = max(len(rows) * SPLIT_RATIOS[split], 1.0)
            projected_total = len(assigned[split])
            if split == candidate_split:
                projected_total += candidate_size
            value += ((projected_total - total_target) / total_target) ** 2
        return value

    for _, group_rows in group_items:
        chosen = min(SPLIT_RATIOS, key=lambda split: total_score(split, group_rows))
        for row in group_rows:
            row["split"] = chosen
        assigned[chosen].extend(group_rows)
        assigned_counts[chosen].update(row["label"] for row in group_rows)

    for split_rows_value in assigned.values():
        split_rows_value.sort(key=lambda row: row["case_id"])
    return assigned


def copy_manual_gold(manual_gold: Path, final_dir: Path) -> dict[str, Any] | None:
    if not manual_gold.exists():
        return None
    data = json.loads(manual_gold.read_text(encoding="utf-8"))
    locked_path = final_dir / "locked_gold_test.json"
    doc_eval_path = final_dir / "document_eval.json"
    locked_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    doc_eval_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    docs = data.get("documents", []) if isinstance(data, dict) else []
    expected = sum(len(doc.get("expected_conflicts", [])) for doc in docs)
    return {
        "path": str(manual_gold),
        "locked_gold_test": str(locked_path),
        "document_eval": str(doc_eval_path),
        "documents": len(docs),
        "expected_conflicts": expected,
    }


def make_report(
    dataset_id: str,
    out_dir: Path,
    source_reports: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    duplicates: list[dict[str, Any]],
    splits: dict[str, list[dict[str, Any]]],
    manual_gold_report: dict[str, Any] | None,
) -> dict[str, Any]:
    split_counts = {
        split: {
            "rows": len(split_rows_value),
            "labels": dict(collections.Counter(row["label"] for row in split_rows_value)),
            "categories": dict(collections.Counter(row["expected_category"] for row in split_rows_value)),
        }
        for split, split_rows_value in splits.items()
    }
    return {
        "dataset_id": dataset_id,
        "built_at": utc_now(),
        "out_dir": str(out_dir),
        "total_rows": len(rows),
        "label_counts": dict(collections.Counter(row["label"] for row in rows)),
        "category_counts": dict(collections.Counter(row["expected_category"] for row in rows)),
        "source_counts": dict(collections.Counter(row["source_dataset"] for row in rows)),
        "source_reports": source_reports,
        "duplicates_dropped": len(duplicates),
        "duplicates_sample": duplicates[:20],
        "split_counts": split_counts,
        "manual_gold": manual_gold_report,
    }


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    lines = [
        f"# Dataset build report: {report['dataset_id']}",
        "",
        f"Built at: `{report['built_at']}`",
        f"Output directory: `{report['out_dir']}`",
        "",
        "## Summary",
        "",
        f"- total rows: {report['total_rows']}",
        f"- label counts: `{json.dumps(report['label_counts'], ensure_ascii=False, sort_keys=True)}`",
        f"- source counts: `{json.dumps(report['source_counts'], ensure_ascii=False, sort_keys=True)}`",
        f"- duplicates dropped: {report['duplicates_dropped']}",
        "",
        "## Splits",
        "",
        "| split | rows | labels |",
        "|---|---:|---|",
    ]
    for split, info in report["split_counts"].items():
        lines.append(
            f"| {split} | {info['rows']} | `{json.dumps(info['labels'], ensure_ascii=False, sort_keys=True)}` |"
        )
    lines.extend(["", "## Sources", ""])
    lines.extend(["| source | input | reviewed kept | skipped | missing reviews |", "|---|---:|---:|---:|---:|"])
    for src in report["source_reports"]:
        lines.append(
            f"| {src['alias']} | {src['input_rows']} | {src['kept_rows']} | {src['skipped_rows']} | {src['missing_reviews']} |"
        )
    if report.get("manual_gold"):
        mg = report["manual_gold"]
        lines.extend(
            [
                "",
                "## Locked gold",
                "",
                f"- documents: {mg['documents']}",
                f"- expected conflicts: {mg['expected_conflicts']}",
                f"- copied to: `{mg['locked_gold_test']}`",
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-id", default="legal_conflicts_v1")
    parser.add_argument("--out-dir", default="datasets/legal_conflicts_v1")
    parser.add_argument("--manual-gold", default="manual_gold_conflicts.json")
    parser.add_argument("--seed", type=int, default=20260701)
    parser.add_argument("--allow-unreviewed", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    raw_dir = out_dir / "raw"
    interim_dir = out_dir / "interim"
    final_dir = out_dir / "final"
    raw_dir.mkdir(parents=True, exist_ok=True)
    interim_dir.mkdir(parents=True, exist_ok=True)
    final_dir.mkdir(parents=True, exist_ok=True)

    normalized_rows: list[dict[str, Any]] = []
    source_reports: list[dict[str, Any]] = []

    for spec in DEFAULT_SOURCES:
        source_file = Path(spec["jsonl"])
        review_db = Path(spec["review_db"])
        if spec.get("optional") and not source_file.exists():
            source_reports.append(
                {
                    "alias": spec["alias"],
                    "jsonl": spec["jsonl"],
                    "review_db": spec["review_db"],
                    "input_rows": 0,
                    "review_rows": 0,
                    "kept_rows": 0,
                    "skipped_rows": 0,
                    "missing_reviews": 0,
                    "review_verdict_counts": {},
                    "optional_missing": True,
                }
            )
            continue
        rows = read_jsonl(source_file)
        reviews = load_reviews(review_db) if review_db.exists() else embedded_reviews(rows)
        kept = 0
        skipped = 0
        missing_reviews = 0
        verdict_counts: collections.Counter[str] = collections.Counter()
        for row in rows:
            case_id = clean_str(row.get("case_id") or row.get("id"))
            review = reviews.get(case_id)
            if review is None:
                missing_reviews += 1
                if not args.allow_unreviewed:
                    skipped += 1
                    continue
                review = {"verdict": "unreviewed", "note": "", "updated_at": ""}
            verdict_counts[clean_str(review.get("verdict"))] += 1
            normalized = normalize_pair(row, spec, review, args.dataset_id, source_file)
            if normalized is None:
                skipped += 1
                continue
            kept += 1
            normalized_rows.append(normalized)
        source_reports.append(
            {
                "alias": spec["alias"],
                "jsonl": spec["jsonl"],
                "review_db": spec["review_db"],
                "input_rows": len(rows),
                "review_rows": len(reviews),
                "kept_rows": kept,
                "skipped_rows": skipped,
                "missing_reviews": missing_reviews,
                "review_verdict_counts": dict(verdict_counts),
            }
        )

    deduped: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    seen_hashes: dict[str, dict[str, Any]] = {}
    for row in normalized_rows:
        existing = seen_hashes.get(row["text_pair_hash"])
        if existing:
            duplicates.append(
                {
                    "dropped_case_id": row["case_id"],
                    "kept_case_id": existing["case_id"],
                    "hash": row["text_pair_hash"],
                    "dropped_label": row["label"],
                    "kept_label": existing["label"],
                }
            )
            continue
        seen_hashes[row["text_pair_hash"]] = row
        deduped.append(row)

    deduped.sort(key=lambda row: row["case_id"])
    write_jsonl(interim_dir / "normalized_pairs.jsonl", deduped)

    splits = split_rows(deduped, args.seed)
    for split, split_rows_value in splits.items():
        write_jsonl(final_dir / f"{split}.jsonl", split_rows_value)
    write_jsonl(final_dir / "validation.jsonl", splits["dev"])

    manual_gold_report = copy_manual_gold(Path(args.manual_gold), final_dir)
    manifest = {
        "dataset_id": args.dataset_id,
        "built_at": utc_now(),
        "seed": args.seed,
        "split_ratios": SPLIT_RATIOS,
        "sources": DEFAULT_SOURCES,
        "files": {
            "normalized_pairs": str(interim_dir / "normalized_pairs.jsonl"),
            "train": str(final_dir / "train.jsonl"),
            "dev": str(final_dir / "dev.jsonl"),
            "validation": str(final_dir / "validation.jsonl"),
            "test": str(final_dir / "test.jsonl"),
            "locked_gold_test": str(final_dir / "locked_gold_test.json"),
            "document_eval": str(final_dir / "document_eval.json"),
        },
    }
    (raw_dir / "source_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (final_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    report = make_report(
        args.dataset_id,
        out_dir,
        source_reports,
        deduped,
        duplicates,
        splits,
        manual_gold_report,
    )
    (out_dir / "dataset_build_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_markdown_report(out_dir / "DATASET_BUILD_REPORT.md", report)

    print(json.dumps({"dataset_id": args.dataset_id, "rows": len(deduped), "splits": report["split_counts"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
