#!/usr/bin/env python3
"""Audit retrieval misses from mutated proposal evaluation.

The failure analyzer tells us that a gold assertion did not appear in the
pipeline candidate set. This script explains those misses by comparing:

- the original top-k cache used by the pipeline;
- a wider retrieval run;
- direct text/metadata similarity between proposal and expected assertion;
- the top wrong candidates that outranked the gold assertion.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from evaluate_sqlite_retrieval import (
    candidate_metadata_score,
    connect,
    document_context_score,
    fts_query,
    location_score,
    normalize_tokens,
    numeric_overlap_score,
    proposal_filters,
    proposal_location,
    proposal_text_parts,
    retrieve,
    source_similarity,
)
from evaluate_rule_pipeline import get_assertion_row


DEFAULT_FAILURE_JSON = Path("synthetic_proposals_v1/eval_results/mutated_failure_analysis.json")
DEFAULT_EVAL_JSON = Path("synthetic_proposals_v1/eval_results/mutated_proposal_eval.json")
DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("synthetic_proposals_v1/eval_results/retrieval_miss_audit.json")
DEFAULT_OUT_MD = Path("synthetic_proposals_v1/eval_results/RETRIEVAL_MISS_AUDIT.md")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit mutated proposal retrieval misses.")
    parser.add_argument("--failure-json", type=Path, default=DEFAULT_FAILURE_JSON)
    parser.add_argument("--eval-json", type=Path, default=DEFAULT_EVAL_JSON)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--wide-candidate-limit", type=int, default=300)
    parser.add_argument("--wide-internal-pool", type=int, default=5000)
    parser.add_argument("--wide-char-similarity-limit", type=int, default=5000)
    parser.add_argument("--fts-limit", type=int, default=5000)
    parser.add_argument("--top-wrong", type=int, default=8)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pct(num: int | float, den: int | float) -> float:
    return round((float(num) / float(den) * 100.0), 2) if den else 0.0


def compact(value: Any, limit: int = 240) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def eval_docs_by_filename(eval_payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(doc.get("filename") or ""): doc for doc in eval_payload.get("documents") or []}


def report_stem(report_path: Path) -> str:
    return report_path.name.removesuffix(".conflict_report.json")


def assertions_path(report_path: Path) -> Path:
    eval_dir = report_path.parent.parent
    return eval_dir / "assertions" / f"{report_stem(report_path)}.assertions.json"


def load_proposal_by_article(report_path: Path) -> dict[str, dict[str, Any]]:
    path = assertions_path(report_path)
    if not path.exists():
        return {}
    proposals = read_json(path)
    out = {}
    for item in proposals:
        article = str(item.get("article_num") or "")
        if article:
            out[article] = item
    return out


def candidate_ref(item: dict[str, Any]) -> str:
    return f"{item.get('assertion_uid') or ''}|{item.get('doc_id') or ''}|{item.get('article_num') or ''}"


def expected_matches_candidate(expected: dict[str, Any], candidate: dict[str, Any]) -> bool:
    if expected.get("existing_assertion_uid") and expected.get("existing_assertion_uid") == candidate.get("assertion_uid"):
        return True
    if expected.get("existing_assertion_id") and expected.get("existing_assertion_id") == candidate.get("assertion_id"):
        return True
    return (
        bool(expected.get("existing_doc_id") and expected.get("existing_article"))
        and str(expected.get("existing_doc_id")) == str(candidate.get("doc_id"))
        and str(expected.get("existing_article")) == str(candidate.get("article_num"))
    )


def rank_in_candidates(expected: dict[str, Any], candidates: list[dict[str, Any]]) -> int | None:
    for index, candidate in enumerate(candidates, 1):
        if expected_matches_candidate(expected, candidate):
            return index
    return None


def fts_rank(con: Any, proposal: dict[str, Any], expected_uid: str, limit: int) -> tuple[int | None, float | None, int]:
    tokens = normalize_tokens(*proposal_text_parts(proposal), keep_numbers=True)
    query = fts_query(tokens)
    if not query:
        return None, None, 0
    rows = list(
        con.execute(
            """
            SELECT a.assertion_uid, bm25(assertions_fts) AS bm25_rank
            FROM assertions_fts f
            JOIN assertions a ON a.assertion_uid = f.assertion_uid
            WHERE assertions_fts MATCH ?
            ORDER BY bm25_rank
            LIMIT ?
            """,
            (query, limit),
        )
    )
    for index, row in enumerate(rows, 1):
        if row["assertion_uid"] == expected_uid:
            bm25_rank = row["bm25_rank"] if row["bm25_rank"] is not None else 0.0
            return index, float(bm25_rank), len(rows)
    return None, None, len(rows)


def direct_expected_scores(con: Any, proposal: dict[str, Any], expected_uid: str) -> dict[str, Any]:
    row = get_assertion_row(con, expected_uid)
    filters = proposal_filters(proposal)
    location = proposal_location(proposal)
    src = source_similarity(proposal, row, use_char_ratio=True)
    numeric = numeric_overlap_score(proposal, row)
    context = document_context_score(proposal, row)
    metadata = candidate_metadata_score(row, filters)
    loc = location_score(row, location)
    approx_without_bm25 = metadata + loc + context + (src * 60.0) + (numeric * 2.0)
    return {
        "assertion_uid": row["assertion_uid"],
        "assertion_id": row["assertion_id"],
        "doc_id": row["doc_id"],
        "article_num": row["article_num"],
        "norm_polarity": row["norm_polarity"],
        "action_type": row["action_type"],
        "source_similarity_score": round(src, 4),
        "numeric_overlap_score": round(numeric, 4),
        "context_score": round(context, 3),
        "metadata_score": round(metadata, 3),
        "location_score": round(loc, 3),
        "approx_score_without_bm25": round(approx_without_bm25, 6),
        "source_text": row["source_text"] or "",
        "search_text": row["search_text"] or "",
        "source_path": row["source_path"] or "",
    }


def candidate_summary(con: Any, candidate: dict[str, Any]) -> dict[str, Any]:
    row = get_assertion_row(con, str(candidate.get("assertion_uid") or ""))
    return {
        "assertion_uid": candidate.get("assertion_uid"),
        "assertion_id": candidate.get("assertion_id"),
        "doc_id": candidate.get("doc_id"),
        "article_num": candidate.get("article_num"),
        "score": candidate.get("score"),
        "text_score": candidate.get("text_score"),
        "source_similarity_score": candidate.get("source_similarity_score"),
        "numeric_overlap_score": candidate.get("numeric_overlap_score"),
        "context_score": candidate.get("context_score"),
        "metadata_score": candidate.get("metadata_score"),
        "norm_polarity": candidate.get("norm_polarity"),
        "action_type": candidate.get("action_type"),
        "source_text": row["source_text"] or "",
        "source_path": row["source_path"] or "",
    }


def classify_miss(current_rank: int | None, wide_rank: int | None, fts_position: int | None) -> str:
    if current_rank:
        return "not_a_retrieval_miss"
    if wide_rank:
        if wide_rank <= 25:
            return "cache_or_pipeline_mismatch"
        return "rerank_below_top_k"
    if fts_position:
        return "fts_pool_or_rerank_miss"
    return "fts_query_miss"


def audit_one(con: Any, miss: dict[str, Any], eval_doc: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    report_path = Path(str(eval_doc.get("report_path") or ""))
    proposals = load_proposal_by_article(report_path)
    article = str(miss.get("proposal_article") or "")
    proposal = proposals.get(article) or {}
    if not proposal:
        return {**miss, "audit_category": "missing_proposal_assertion"}

    expected_uid = str(miss.get("existing_assertion_uid") or "")
    expected_scores = direct_expected_scores(con, proposal, expected_uid)
    wide_candidates = retrieve(
        con,
        proposal,
        args.wide_candidate_limit,
        internal_pool=args.wide_internal_pool,
        char_similarity_limit=args.wide_char_similarity_limit,
    )
    current_report = read_json(report_path) if report_path.exists() else {}
    current_candidates = []
    cache_path = report_path.parent.parent / "pipeline_output" / f"{report_stem(report_path)}.retrieval_cache.json"
    if cache_path.exists():
        cache = read_json(cache_path)
        proposal_id = str(proposal.get("id") or proposal.get("assertion_id") or "")
        current_candidates = list(((cache.get("items") or {}).get(proposal_id) or {}).get("candidates") or [])

    current_rank = rank_in_candidates(miss, current_candidates)
    wide_rank = rank_in_candidates(miss, wide_candidates)
    fts_position, expected_bm25, fts_rows = fts_rank(con, proposal, expected_uid, args.fts_limit)
    top_wrong = [candidate_summary(con, item) for item in wide_candidates[: args.top_wrong]]
    category = classify_miss(current_rank, wide_rank, fts_position)
    return {
        **miss,
        "audit_category": category,
        "current_rank": current_rank,
        "wide_rank": wide_rank,
        "fts_position": fts_position,
        "fts_rows_checked": fts_rows,
        "expected_bm25_rank": expected_bm25,
        "proposal_text": proposal.get("source_text") or "",
        "proposal_norm_polarity": proposal.get("norm_polarity") or "",
        "proposal_action_type": (proposal.get("action") or {}).get("action_type") if isinstance(proposal.get("action"), dict) else "",
        "expected": expected_scores,
        "top_wrong_candidates": top_wrong,
        "report_summary": (current_report.get("summary") or {}).get("counts") or {},
    }


def summarize(items: list[dict[str, Any]], args: argparse.Namespace) -> dict[str, Any]:
    by_category = Counter(str(item.get("audit_category") or "") for item in items)
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    for item in items:
        by_mutation[str(item.get("mutation_type") or "")][str(item.get("audit_category") or "")] += 1
    wide_found = sum(1 for item in items if item.get("wide_rank"))
    fts_found = sum(1 for item in items if item.get("fts_position"))
    return {
        "failure_json": str(args.failure_json),
        "eval_json": str(args.eval_json),
        "db": str(args.db),
        "parameters": {
            "wide_candidate_limit": args.wide_candidate_limit,
            "wide_internal_pool": args.wide_internal_pool,
            "wide_char_similarity_limit": args.wide_char_similarity_limit,
            "fts_limit": args.fts_limit,
        },
        "counts": {
            "retrieval_misses": len(items),
            "wide_found": wide_found,
            "fts_found": fts_found,
        },
        "metrics": {
            "wide_found_rate": pct(wide_found, len(items)),
            "fts_found_rate": pct(fts_found, len(items)),
        },
        "by_category": dict(by_category),
        "by_mutation": {key: dict(value) for key, value in sorted(by_mutation.items())},
    }


def write_markdown(path: Path, summary: dict[str, Any], items: list[dict[str, Any]]) -> None:
    lines = [
        "# Retrieval Miss Audit",
        "",
        f"- failure_json: `{summary['failure_json']}`",
        f"- db: `{summary['db']}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, value in summary["metrics"].items():
        lines.append(f"| {key} | {value}% |")
    lines.extend(["", "## Categories", "", "| Category | Count |", "| --- | ---: |"])
    for key, value in sorted(summary["by_category"].items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{key}` | {value} |")
    lines.extend(["", "## By Mutation", "", "| Mutation | Categories |", "| --- | --- |"])
    for mutation, stats in summary["by_mutation"].items():
        rendered = ", ".join(f"`{key}`={value}" for key, value in sorted(stats.items(), key=lambda item: (-item[1], item[0])))
        lines.append(f"| `{mutation}` | {rendered} |")

    lines.extend(["", "## Misses", ""])
    for item in items:
        expected = item.get("expected") or {}
        lines.append(
            f"### `{item.get('audit_category')}` `{item.get('filename')}` `{item.get('mutation_type')}`"
        )
        lines.append(
            f"- expected: `{expected.get('doc_id')}` article `{expected.get('article_num')}` "
            f"uid `{item.get('existing_assertion_uid')}`"
        )
        lines.append(
            f"- ranks: current `{item.get('current_rank')}` wide `{item.get('wide_rank')}` "
            f"fts `{item.get('fts_position')}`"
        )
        lines.append(
            "- expected scores: "
            f"source `{expected.get('source_similarity_score')}`; numeric `{expected.get('numeric_overlap_score')}`; "
            f"context `{expected.get('context_score')}`; metadata `{expected.get('metadata_score')}`; "
            f"approx_no_bm25 `{expected.get('approx_score_without_bm25')}`"
        )
        lines.append(f"- proposal: {compact(item.get('proposal_text'), 300)}")
        lines.append(f"- expected_text: {compact(expected.get('source_text'), 300)}")
        lines.append("- top wrong:")
        for cand in (item.get("top_wrong_candidates") or [])[:5]:
            lines.append(
                f"  - `{cand.get('doc_id')}` article `{cand.get('article_num')}` "
                f"score `{cand.get('score')}` source `{cand.get('source_similarity_score')}`: "
                f"{compact(cand.get('source_text'), 180)}"
            )
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    failure_payload = read_json(args.failure_json)
    eval_payload = read_json(args.eval_json)
    eval_docs = eval_docs_by_filename(eval_payload)
    misses = [item for item in failure_payload.get("items") or [] if item.get("category") == "retrieval_miss"]
    con = connect(args.db)
    audited = []
    for index, miss in enumerate(misses, 1):
        doc = eval_docs.get(str(miss.get("filename") or ""))
        if not doc:
            audited.append({**miss, "audit_category": "missing_eval_doc"})
            continue
        audited.append(audit_one(con, miss, doc, args))
        print(f"[{index}/{len(misses)}] {miss.get('filename')} -> {audited[-1].get('audit_category')}", flush=True)
    summary = summarize(audited, args)
    write_json(args.out_json, {"summary": summary, "items": audited})
    write_markdown(args.out_md, summary, audited)
    print(
        f"Done. misses={len(audited)} wide_found={summary['metrics']['wide_found_rate']}% "
        f"fts_found={summary['metrics']['fts_found_rate']}% -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
