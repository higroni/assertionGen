#!/usr/bin/env python3
"""Generate weak real/easy/medium no-conflict pairs for review.

The generator uses only local data:

- real draft proposals from text-readable .txt/.docx/.pdf files;
- active laws as pseudo-proposals;
- SQLite retrieval to find semantically related existing assertions.

Rows are intentionally emitted as `label=no_conflict` and
`label_strength=weak_negative`, with `review_status=unreviewed`. They become
training rows only after a human confirms them in `silver_review_app.py`.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evaluate_sqlite_retrieval import connect, retrieve
from generate_weak_negative_pairs import (
    collect_proposal_files,
    compact,
    get_assertion_row,
    loads,
    proposal_assertions_from_file,
    row_to_proposal,
)


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_DIR = Path("real_no_conflicts_v1")
DEFAULT_PROPOSAL_DIR = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri")

SUPPORTED_REVIEW_VERDICTS = {"confirmed", "false_positive", "uncertain", "skip"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--proposal-dir", action="append", type=Path, default=[])
    parser.add_argument("--target-total", type=int, default=500)
    parser.add_argument("--target-real", type=int, default=220)
    parser.add_argument("--existing-doc-limit", type=int, default=350)
    parser.add_argument("--assertions-per-doc", type=int, default=3)
    parser.add_argument("--pairs-per-assertion", type=int, default=2)
    parser.add_argument("--top-k", type=int, default=35)
    parser.add_argument("--retrieve-internal-pool", type=int, default=180)
    parser.add_argument("--char-similarity-limit", type=int, default=8)
    parser.add_argument("--max-proposal-files", type=int, default=16)
    parser.add_argument("--max-proposal-articles", type=int, default=28)
    parser.add_argument("--max-source-chars", type=int, default=2400)
    parser.add_argument("--min-source-similarity", type=float, default=0.16)
    parser.add_argument("--max-source-similarity", type=float, default=0.74)
    parser.add_argument("--seed", type=int, default=20260701)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--preconfirm",
        action="store_true",
        help="Write all generated rows as confirmed in the review DB. Use only after manual policy decision.",
    )
    return parser.parse_args()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stable_digest(*parts: str, length: int = 16) -> str:
    return hashlib.sha1("||".join(parts).encode("utf-8", errors="replace")).hexdigest()[:length]


def text_pair_hash(proposal_text: str, existing_text: str) -> str:
    left = re.sub(r"\s+", " ", proposal_text or "").strip().lower()
    right = re.sub(r"\s+", " ", existing_text or "").strip().lower()
    return hashlib.sha1(f"{left}\n---\n{right}".encode("utf-8")).hexdigest()


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ensure_review_db(path: Path, rows: list[dict[str, Any]], preconfirm: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
              case_id TEXT PRIMARY KEY,
              verdict TEXT NOT NULL,
              note TEXT NOT NULL DEFAULT '',
              updated_at TEXT NOT NULL
            )
            """
        )
        if preconfirm:
            now = utc_now()
            con.executemany(
                """
                INSERT INTO reviews(case_id, verdict, note, updated_at)
                VALUES (?, 'confirmed', 'auto-preconfirmed by generation flag', ?)
                ON CONFLICT(case_id) DO UPDATE SET
                  verdict=excluded.verdict,
                  note=excluded.note,
                  updated_at=excluded.updated_at
                """,
                [(row["case_id"], now) for row in rows],
            )


def selected_existing_assertions(con: sqlite3.Connection, args: argparse.Namespace) -> list[sqlite3.Row]:
    doc_rows = list(
        con.execute(
            """
            SELECT doc_id, COUNT(*) AS count
            FROM assertions
            WHERE status='active'
              AND length(source_text) BETWEEN 80 AND 1800
            GROUP BY doc_id
            HAVING count >= 2
            """
        )
    )
    rng = random.Random(args.seed)
    rng.shuffle(doc_rows)
    selected_docs = doc_rows[: args.existing_doc_limit]
    rows: list[sqlite3.Row] = []
    for doc in selected_docs:
        assertions = list(
            con.execute(
                """
                SELECT *
                FROM assertions
                WHERE doc_id=?
                  AND status='active'
                  AND length(source_text) BETWEEN 80 AND 1800
                ORDER BY article_num, assertion_uid
                LIMIT ?
                """,
                (doc["doc_id"], args.assertions_per_doc),
            )
        )
        rows.extend(assertions)
    rng.shuffle(rows)
    return rows


def category_for_pair(proposal_text: str, row: sqlite3.Row) -> str:
    text = f"{proposal_text} {row['source_text'] or ''}".lower()
    norm_polarity = str(row["norm_polarity"] or "")
    action_type = str(row["action_type"] or "")
    hierarchy = str(row["hierarchy_level"] or "")
    if re.search(r"\b(rok|dana|danom|mesec|godin|stupa na snagu|važi|vazi|prestaje da važi)\b", text):
        return "temporal"
    if re.search(r"\b(kazna|kazniće|kaznice|prekršaj|prekrsaj|zatvor|dinara)\b", text):
        return "implementation"
    if norm_polarity == "definition" or action_type == "definition":
        return "definitional"
    if hierarchy in {"constitution", "bylaw"} or "ustav" in text:
        return "hierarchical"
    if re.search(r"\b(postupak|nadležn|nadlezn|žalb|zalb|rešenje|resenje|organ|sud|tužil)\b", text):
        return "procedural"
    if re.search(r"\b(lice|lica|teritorij|opštin|opstin|ministarstvo|agencija|privredno društvo|drustvo)\b", text):
        return "scope"
    return "normative"


def similarity_bucket(score: float) -> str:
    if score >= 0.45:
        return "medium_similarity"
    if score >= 0.25:
        return "low_medium_similarity"
    return "easy_cross_topic"


def source_kind_for(source_family: str, score: float) -> str:
    return f"{source_family}_{similarity_bucket(score)}"


def legal_area_from_row(row: sqlite3.Row) -> str:
    values = loads(row["legal_area_ids_json"], [])
    if isinstance(values, list) and values:
        return ", ".join(str(value) for value in values[:3])
    return ""


def proposal_doc_id(proposal: dict[str, Any]) -> str:
    return str(proposal.get("weak_negative_source_doc_id") or proposal.get("doc_id") or "")


def canonical_pair(
    *,
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    row: sqlite3.Row,
    source_family: str,
    source_file: str,
    max_chars: int,
) -> dict[str, Any]:
    proposal_text = compact(proposal.get("source_text"), max_chars)
    existing_text = compact(row["source_text"], max_chars)
    score = float(candidate.get("source_similarity_score") or 0.0)
    source_kind = source_kind_for(source_family, score)
    category = category_for_pair(proposal_text, row)
    digest = stable_digest(source_kind, str(proposal.get("id") or ""), str(row["assertion_uid"]), proposal_text, existing_text)
    case_id = f"REALNEG_{digest}"
    strategy = source_kind.replace(f"{source_family}_", "")
    proposal_source_doc = proposal_doc_id(proposal)
    existing_doc = str(row["doc_id"] or "")
    existing_article = str(row["article_num"] or "")
    why = (
        "Par je namerno slican po terminima ili oblasti, ali je oznacen kao slab negativan primer "
        "dok ga covek ne potvrdi."
    )
    if source_family == "real_proposal_presumed_clean":
        negative_reason = (
            "Tekst dolazi iz realnog predloga propisa koji se koristi kao pretezno cist no-conflict izvor; "
            "retrieval je nasao slicnu vazecu normu, ali bez automatske tvrdnje o pravnoj protivrecnosti."
        )
    else:
        negative_reason = (
            "Oba teksta su iz trenutno vazeceg korpusa, ali iz razlicitih dokumenata; par je slican za retrieval "
            "trening i pretpostavlja se da nije konflikt dok ga review ne obori."
        )

    slot_notes = [
        {
            "slot": "source_similarity",
            "proposal": f"{score:.4f}",
            "existing": f"rank={candidate.get('rank', '')}, metadata={candidate.get('metadata_score', '')}, context={candidate.get('context_score', '')}",
            "reason": "Retrieval slicnost; nije materijalna razlika koja sama dokazuje konflikt.",
        },
        {
            "slot": "document_scope",
            "proposal": proposal_source_doc,
            "existing": existing_doc,
            "reason": "Razliciti dokumenti/clanovi se koriste kao near-match negativan par.",
        },
    ]

    return {
        "id": case_id,
        "case_id": case_id,
        "label": "no_conflict",
        "label_strength": "weak_negative",
        "review_status": "unreviewed",
        "source_kind": source_kind,
        "source_file": source_file,
        "expected_category": category,
        "expected_conflict_type": "no_conflict",
        "near_miss_category": category,
        "near_miss_conflict_type": f"{category}_near_miss",
        "negative_strategy": strategy,
        "legal_area": legal_area_from_row(row),
        "proposal_id": str(proposal.get("id") or proposal.get("assertion_id") or ""),
        "proposal_doc_id": proposal_source_doc,
        "proposal_article": str(proposal.get("article_num") or ""),
        "proposal_text": proposal_text,
        "existing_text": existing_text,
        "existing_anchor": {
            "assertion_uid": str(row["assertion_uid"] or ""),
            "assertion_id": str(row["assertion_id"] or ""),
            "doc_id": existing_doc,
            "article_num": existing_article,
            "hierarchy_level": str(row["hierarchy_level"] or ""),
            "source_path": str(row["source_path"] or ""),
        },
        "slot_diffs": slot_notes,
        "similar_slots": slot_notes,
        "negative_reason": negative_reason,
        "conflict_explanation": "",
        "why_it_is_hard": why,
        "institutions": loads(row["institution_ids_json"], []),
        "roles": [],
        "retrieval": {
            "rank": candidate.get("rank"),
            "score": candidate.get("score"),
            "source_similarity": candidate.get("source_similarity_score"),
            "metadata_score": candidate.get("metadata_score"),
            "context_score": candidate.get("context_score"),
            "numeric_overlap_score": candidate.get("numeric_overlap_score"),
        },
        "quality_flags": {
            "needs_human_review": True,
            "risk_notes": [],
        },
        "text_pair_hash": text_pair_hash(proposal_text, existing_text),
    }


def candidate_pairs_for_proposal(
    con: sqlite3.Connection,
    proposal: dict[str, Any],
    source_family: str,
    source_file: str,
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
    source_doc = proposal_doc_id(proposal)
    seen_doc_articles: set[tuple[str, str]] = set()
    for rank, candidate in enumerate(candidates, 1):
        candidate["rank"] = rank
        score = float(candidate.get("source_similarity_score") or 0.0)
        if score < args.min_source_similarity or score > args.max_source_similarity:
            continue
        candidate_doc = str(candidate.get("doc_id") or "")
        if candidate_doc == source_doc or candidate_doc == source_doc.replace("PSEUDO_", ""):
            continue
        key = (candidate_doc, str(candidate.get("article_num") or ""))
        if key in seen_doc_articles:
            continue
        row = get_assertion_row(con, str(candidate.get("assertion_uid") or ""))
        if row is None:
            continue
        seen_doc_articles.add(key)
        out.append(
            canonical_pair(
                proposal=proposal,
                candidate=candidate,
                row=row,
                source_family=source_family,
                source_file=source_file,
                max_chars=args.max_source_chars,
            )
        )
        if len(out) >= args.pairs_per_assertion:
            break
    return out


def dedupe_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    seen_hash: dict[str, str] = {}
    seen_id: set[str] = set()
    out: list[dict[str, Any]] = []
    duplicates: list[dict[str, str]] = []
    for row in rows:
        row_hash = row["text_pair_hash"]
        if row["case_id"] in seen_id or row_hash in seen_hash:
            duplicates.append(
                {
                    "case_id": row["case_id"],
                    "duplicate_of": seen_hash.get(row_hash, row["case_id"]),
                    "hash": row_hash,
                }
            )
            continue
        seen_id.add(row["case_id"])
        seen_hash[row_hash] = row["case_id"]
        out.append(row)
    return out, duplicates


def write_report(path: Path, summary: dict[str, Any], args: argparse.Namespace) -> None:
    lines = [
        "# Real No-Conflict Pair Generation",
        "",
        f"- db: `{args.db}`",
        f"- out_dir: `{args.out_dir}`",
        f"- target_total: {args.target_total}",
        f"- target_real: {args.target_real}",
        f"- proposal_dirs: `{[str(path) for path in (args.proposal_dir or [DEFAULT_PROPOSAL_DIR])]}`",
        "",
        "## Summary",
        "",
        f"- generated rows: {summary['total_rows']}",
        f"- duplicates dropped: {summary['duplicates_dropped']}",
        f"- review DB: `{summary['review_db']}`",
        f"- review status: `{summary['review_status']}`",
        "",
        "## Counts",
        "",
        "```json",
        json.dumps(summary["counts"], ensure_ascii=False, indent=2),
        "```",
    ]
    if summary["proposal_errors"]:
        lines.extend(["", "## Proposal extraction errors", ""])
        for item in summary["proposal_errors"][:30]:
            lines.append(f"- `{item['path']}`: {item['error']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if not args.proposal_dir:
        args.proposal_dir = [DEFAULT_PROPOSAL_DIR]
    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"Output folder exists and is not empty: {args.out_dir}. Use --overwrite.")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    con = connect(args.db)
    counts: collections.Counter[str] = collections.Counter()
    rows: list[dict[str, Any]] = []
    proposal_errors: list[dict[str, str]] = []
    collect_target = args.target_total + max(50, int(args.target_total * 0.10))

    proposal_files = collect_proposal_files(args.proposal_dir, args.max_proposal_files)
    counts["real_proposal_files"] = len(proposal_files)
    for file_index, path in enumerate(proposal_files, 1):
        if len(rows) >= args.target_real:
            break
        try:
            assertions = proposal_assertions_from_file(path, args)
        except Exception as exc:
            counts["real_proposal_errors"] += 1
            proposal_errors.append({"path": str(path), "error": str(exc)})
            print(f"ERROR proposal {path}: {exc}")
            continue
        counts["real_proposal_assertions"] += len(assertions)
        before = len(rows)
        for assertion in assertions:
            rows.extend(
                candidate_pairs_for_proposal(
                    con,
                    assertion,
                    "real_proposal_presumed_clean",
                    str(path),
                    args,
                )
            )
            if len(rows) >= args.target_real:
                break
        print(f"proposal {file_index}/{len(proposal_files)} {path.name}: assertions={len(assertions)} pairs+={len(rows)-before}")

    existing_rows = selected_existing_assertions(con, args)
    counts["pseudo_proposal_assertions"] = len(existing_rows)
    for index, row in enumerate(existing_rows, 1):
        if len(rows) >= collect_target:
            break
        proposal = row_to_proposal(row, args.max_source_chars)
        generated = candidate_pairs_for_proposal(
            con,
            proposal,
            "active_law_cross_document",
            str(row["source_path"] or ""),
            args,
        )
        rows.extend(generated)
        counts["pseudo_pairs"] += len(generated)
        if index % 50 == 0:
            print(f"pseudo {index}/{len(existing_rows)} rows={len(rows)}")

    deduped, duplicates = dedupe_rows(rows)
    if len(deduped) > args.target_total:
        random.Random(args.seed).shuffle(deduped)
        deduped = deduped[: args.target_total]
        deduped.sort(key=lambda item: item["case_id"])
    else:
        deduped.sort(key=lambda item: item["case_id"])

    counts["final_real_rows"] = sum(1 for row in deduped if row["source_kind"].startswith("real_proposal"))
    counts["final_pseudo_rows"] = sum(1 for row in deduped if row["source_kind"].startswith("active_law"))
    counts["by_category"] = dict(collections.Counter(row["expected_category"] for row in deduped))
    counts["by_strategy"] = dict(collections.Counter(row["negative_strategy"] for row in deduped))

    dataset_path = args.out_dir / "real_no_conflict_pairs.jsonl"
    review_db = args.out_dir / "real_no_conflict_review.db"
    write_jsonl(dataset_path, deduped)
    ensure_review_db(review_db, deduped, args.preconfirm)
    summary = {
        "generated_at": utc_now(),
        "dataset": str(dataset_path),
        "review_db": str(review_db),
        "total_rows": len(deduped),
        "duplicates_dropped": len(duplicates),
        "review_status": "confirmed" if args.preconfirm else "unreviewed",
        "label": "no_conflict",
        "label_strength": "weak_negative",
        "counts": dict(counts),
        "proposal_errors": proposal_errors,
        "duplicates_sample": duplicates[:20],
    }
    write_json(args.out_dir / "summary.json", summary)
    write_report(args.out_dir / "REAL_NO_CONFLICT_REPORT.md", summary, args)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if len(deduped) >= args.target_total else 2


if __name__ == "__main__":
    raise SystemExit(main())
