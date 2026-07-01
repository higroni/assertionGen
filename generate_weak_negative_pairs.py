#!/usr/bin/env python3
"""Generate weak/hard negative legal-text pairs for reranker training.

The goal is to collect textually similar but presumed non-conflicting pairs:

- active laws used as pseudo-proposals, excluding same-document candidates;
- real draft proposals from .txt/.docx/text-PDF files.

Labels are intentionally weak. These pairs are useful for training/ranking, but
not for final test metrics unless a human reviews them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from evaluate_sqlite_retrieval import connect, retrieve
from ui_app import extract_upload_text, iter_article_sections, preprocess_text, write_local_proposal_assertions


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_DIR = Path("hf_weak_negatives")
SUPPORTED_SUFFIXES = {".txt", ".docx", ".pdf"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate weak no-conflict/hard-negative candidate pairs.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--proposal-dir", action="append", type=Path, default=[])
    parser.add_argument("--existing-doc-limit", type=int, default=50)
    parser.add_argument("--assertions-per-doc", type=int, default=4)
    parser.add_argument("--pairs-per-assertion", type=int, default=15)
    parser.add_argument("--top-k", type=int, default=40)
    parser.add_argument("--retrieve-internal-pool", type=int, default=220)
    parser.add_argument("--char-similarity-limit", type=int, default=10)
    parser.add_argument("--max-proposal-files", type=int, default=0)
    parser.add_argument("--max-proposal-articles", type=int, default=0)
    parser.add_argument("--max-source-chars", type=int, default=2500)
    parser.add_argument("--min-source-similarity", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def stable_id(*parts: str) -> str:
    digest = hashlib.sha1("||".join(parts).encode("utf-8", errors="replace")).hexdigest()[:16]
    return f"weakneg_{digest}"


def compact(value: Any, limit: int = 2500) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def loads(value: Any, default: Any) -> Any:
    if not value:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def row_to_proposal(row: sqlite3.Row, max_chars: int) -> dict[str, Any]:
    filters = loads(row["filters_json"], {})
    slots = loads(row["conflict_slots_json"], {})
    legal_area_ids = loads(row["legal_area_ids_json"], [])
    institution_ids = loads(row["institution_ids_json"], [])
    conditions = loads(row["conditions_json"], [])
    exceptions = loads(row["exceptions_json"], [])
    return {
        "id": f"PSEUDO_{row['assertion_uid']}",
        "doc_id": f"PSEUDO_{row['doc_id']}",
        "source_path": row["source_path"] or "",
        "source_text": compact(row["source_text"], max_chars),
        "article_num": row["article_num"] or "",
        "legal_area_ids": legal_area_ids,
        "legal_areas": filters.get("legal_areas", []),
        "subject": {"text": slots.get("subject_text", ""), "normalized": slots.get("subject_text", "")},
        "action": {"action_type": row["action_type"] or "", "modality": row["modality"] or ""},
        "object": {"text": slots.get("object_text", ""), "normalized": slots.get("object_normalized", "")},
        "conditions": conditions,
        "exceptions": exceptions,
        "scope": {
            "institutions": filters.get("institutions", []),
            "institution_ids": institution_ids,
            "territory": filters.get("territory", ""),
            "territory_id": row["territory_id"] or filters.get("territory_id", ""),
            "procedure": filters.get("procedure", ""),
            "procedure_id": row["procedure_id"] or filters.get("procedure_id", ""),
        },
        "norm_polarity": row["norm_polarity"] or "",
        "hierarchy_level": row["hierarchy_level"] or "",
        "temporal": loads(row["temporal_json"], {}),
        "sanction": loads(row["sanction_json"], {}),
        "weak_negative_source_doc_id": row["doc_id"],
        "weak_negative_source_assertion_uid": row["assertion_uid"],
    }


def get_assertion_row(con: sqlite3.Connection, assertion_uid: str) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM assertions WHERE assertion_uid=?", (assertion_uid,)).fetchone()


def selected_existing_assertions(con: sqlite3.Connection, args: argparse.Namespace) -> list[sqlite3.Row]:
    doc_rows = list(
        con.execute(
            """
            SELECT doc_id, COUNT(*) AS count
            FROM assertions
            WHERE status='active'
              AND length(source_text) BETWEEN 80 AND 2500
            GROUP BY doc_id
            HAVING count >= 2
            ORDER BY doc_id
            LIMIT ?
            """,
            (args.existing_doc_limit,),
        )
    )
    rows: list[sqlite3.Row] = []
    for doc in doc_rows:
        doc_assertions = list(
            con.execute(
                """
                SELECT *
                FROM assertions
                WHERE doc_id=?
                  AND status='active'
                  AND length(source_text) BETWEEN 80 AND 2500
                ORDER BY article_num, assertion_uid
                LIMIT ?
                """,
                (doc["doc_id"], args.assertions_per_doc),
            )
        )
        rows.extend(doc_assertions)
    return rows


def collect_proposal_files(paths: list[Path], max_files: int) -> list[Path]:
    files: list[Path] = []
    for root in paths:
        if root.is_dir():
            files.extend(path for path in sorted(root.rglob("*")) if path.suffix.lower() in SUPPORTED_SUFFIXES)
        elif root.is_file() and root.suffix.lower() in SUPPORTED_SUFFIXES:
            files.append(root)
        elif root.exists():
            print(f"WARNING unsupported proposal input: {root}")
        else:
            print(f"WARNING missing proposal input: {root}")
    if max_files > 0:
        files = files[:max_files]
    return files


def proposal_assertions_from_file(path: Path, args: argparse.Namespace) -> list[dict[str, Any]]:
    raw, _warnings = extract_upload_text(path.name, path.read_bytes())
    cleaned, _prep = preprocess_text(raw)
    temp = args.out_dir / "_tmp" / f"{path.stem}.assertions.json"
    temp.parent.mkdir(parents=True, exist_ok=True)
    write_local_proposal_assertions(temp, cleaned, stable_id(str(path)), path)
    assertions = json.loads(temp.read_text(encoding="utf-8"))
    if args.max_proposal_articles > 0:
        assertions = assertions[: args.max_proposal_articles]
    for assertion in assertions:
        assertion["source_text"] = compact(assertion.get("source_text"), args.max_source_chars)
    return assertions


def candidate_pair(
    *,
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    candidate_row: sqlite3.Row,
    source_kind: str,
    max_chars: int,
) -> dict[str, Any]:
    proposal_doc_id = str(proposal.get("weak_negative_source_doc_id") or proposal.get("doc_id") or "")
    existing_doc_id = str(candidate.get("doc_id") or "")
    proposal_id = str(proposal.get("id") or proposal.get("assertion_id") or "")
    existing_uid = str(candidate.get("assertion_uid") or "")
    return {
        "id": stable_id(source_kind, proposal_id, existing_uid),
        "label": "weak_no_conflict",
        "label_strength": "weak",
        "source_kind": source_kind,
        "proposal_id": proposal_id,
        "proposal_doc_id": proposal_doc_id,
        "proposal_article": str(proposal.get("article_num") or ""),
        "proposal_text": compact(proposal.get("source_text"), max_chars),
        "existing_assertion_uid": existing_uid,
        "existing_assertion_id": str(candidate.get("assertion_id") or ""),
        "existing_doc_id": existing_doc_id,
        "existing_article": str(candidate.get("article_num") or ""),
        "existing_text": compact(candidate_row["source_text"], max_chars),
        "retrieval_rank": candidate.get("rank"),
        "retrieval_score": candidate.get("score"),
        "source_similarity": candidate.get("source_similarity_score"),
        "metadata_score": candidate.get("metadata_score"),
        "context_score": candidate.get("context_score"),
        "filter_reason": "same_document_excluded; similar_candidate_presumed_no_conflict",
        "human_reviewed": False,
    }


def generate_pairs_for_proposal(
    con: sqlite3.Connection,
    proposal: dict[str, Any],
    source_kind: str,
    args: argparse.Namespace,
) -> list[dict[str, Any]]:
    candidates = retrieve(
        con,
        proposal,
        args.top_k,
        internal_pool=args.retrieve_internal_pool,
        char_similarity_limit=args.char_similarity_limit,
    )
    out: list[dict[str, Any]] = []
    proposal_source_doc = str(proposal.get("weak_negative_source_doc_id") or proposal.get("doc_id") or "")
    seen_docs: set[tuple[str, str]] = set()
    for rank, candidate in enumerate(candidates, 1):
        candidate["rank"] = rank
        if float(candidate.get("source_similarity_score") or 0.0) < args.min_source_similarity:
            continue
        candidate_doc = str(candidate.get("doc_id") or "")
        if candidate_doc == proposal_source_doc or candidate_doc == proposal_source_doc.replace("PSEUDO_", ""):
            continue
        key = (candidate_doc, str(candidate.get("article_num") or ""))
        if key in seen_docs:
            continue
        seen_docs.add(key)
        row = get_assertion_row(con, str(candidate.get("assertion_uid") or ""))
        if row is None:
            continue
        out.append(
            candidate_pair(
                proposal=proposal,
                candidate=candidate,
                candidate_row=row,
                source_kind=source_kind,
                max_chars=args.max_source_chars,
            )
        )
        if len(out) >= args.pairs_per_assertion:
            break
    return out


def split_pairs(pairs: list[dict[str, Any]], seed: int) -> dict[str, list[dict[str, Any]]]:
    random.Random(seed).shuffle(pairs)
    n = len(pairs)
    train_end = int(n * 0.8)
    validation_end = int(n * 0.9)
    return {
        "train": pairs[:train_end],
        "validation": pairs[train_end:validation_end],
        "test": pairs[validation_end:],
    }


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any], args: argparse.Namespace) -> None:
    lines = [
        "# Weak Negative Pair Generation",
        "",
        f"- db: `{args.db}`",
        f"- out_dir: `{args.out_dir}`",
        f"- existing_doc_limit: `{args.existing_doc_limit}`",
        f"- assertions_per_doc: `{args.assertions_per_doc}`",
        f"- pairs_per_assertion: `{args.pairs_per_assertion}`",
        f"- proposal_dirs: `{[str(path) for path in args.proposal_dir]}`",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in summary.items():
        if isinstance(value, (str, int, float)):
            lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Counts", "", "```json", json.dumps(summary.get("counts", {}), ensure_ascii=False, indent=2), "```"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"Output folder exists and is not empty: {args.out_dir}. Use --overwrite.")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    con = connect(args.db)

    pairs: list[dict[str, Any]] = []
    counts = Counter()
    proposal_errors: list[dict[str, str]] = []

    existing_rows = selected_existing_assertions(con, args)
    counts["pseudo_proposal_assertions"] = len(existing_rows)
    for index, row in enumerate(existing_rows, 1):
        proposal = row_to_proposal(row, args.max_source_chars)
        generated = generate_pairs_for_proposal(con, proposal, "existing_law_as_pseudo_proposal", args)
        pairs.extend(generated)
        counts["pseudo_pairs"] += len(generated)
        if index % 25 == 0:
            print(f"pseudo {index}/{len(existing_rows)} pairs={counts['pseudo_pairs']}")

    proposal_files = collect_proposal_files(args.proposal_dir, args.max_proposal_files)
    counts["real_proposal_files"] = len(proposal_files)
    for file_index, path in enumerate(proposal_files, 1):
        try:
            assertions = proposal_assertions_from_file(path, args)
            counts["real_proposal_assertions"] += len(assertions)
            for assertion in assertions:
                generated = generate_pairs_for_proposal(con, assertion, "real_proposal_presumed_clean", args)
                pairs.extend(generated)
                counts["real_proposal_pairs"] += len(generated)
            print(f"proposal {file_index}/{len(proposal_files)} {path} assertions={len(assertions)}")
        except Exception as exc:
            print(f"ERROR proposal {path}: {exc}")
            counts["real_proposal_errors"] += 1
            proposal_errors.append({"path": str(path), "error": str(exc)})

    unique: dict[str, dict[str, Any]] = {}
    for pair in pairs:
        unique[pair["id"]] = pair
    pairs = list(unique.values())
    splits = split_pairs(pairs, args.seed)
    for split, rows in splits.items():
        write_jsonl(args.out_dir / f"{split}.jsonl", rows)

    summary = {
        "total_pairs": len(pairs),
        "train_pairs": len(splits["train"]),
        "validation_pairs": len(splits["validation"]),
        "test_pairs": len(splits["test"]),
        "counts": dict(counts),
        "proposal_errors": proposal_errors,
        "label": "weak_no_conflict",
        "label_strength": "weak",
        "review_warning": "Do not use these weak labels as final benchmark truth without human review.",
    }
    write_json(args.out_dir / "summary.json", summary)
    write_report(args.out_dir / "WEAK_NEGATIVE_REPORT.md", summary, args)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
