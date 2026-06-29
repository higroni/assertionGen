#!/usr/bin/env python3
"""Evaluate SQLite retrieval recall on synthetic assertion-pair cases."""

from __future__ import annotations

import argparse
import difflib
import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import validate_assertions as validator


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("sqlite_retrieval_eval.json")
DEFAULT_OUT_MD = Path("SQLITE_RETRIEVAL_EVAL.md")

STOPWORDS = {
    "ako",
    "ali",
    "bez",
    "biti",
    "ce",
    "će",
    "da",
    "do",
    "i",
    "ili",
    "iz",
    "je",
    "kao",
    "koja",
    "koje",
    "koji",
    "na",
    "ne",
    "od",
    "po",
    "sa",
    "se",
    "su",
    "u",
    "za",
    "zakon",
    "predlog",
    "pravilo",
    "postojece",
    "postojeća",
    "norma",
}

SOURCE_TOKEN_LIMIT = 64
DEFAULT_INTERNAL_POOL = 500
CONTEXT_GENERIC_TOKENS = {
    "agencija",
    "clan",
    "odredbe",
    "opste",
    "pravila",
    "pravilnik",
    "republika",
    "srbija",
    "statut",
    "uredba",
    "zakona",
    "zakonom",
}
CONTEXT_GENERIC_PREFIXES = {
    "agenc",
    "clan",
    "odred",
    "opste",
    "pravi",
    "repub",
    "srbij",
    "statu",
    "uredb",
    "zakon",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate retrieval from local SQLite DB.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--split", default="dev", choices=["train", "dev", "test"])
    parser.add_argument("--dataset", default="synthetic_assertion_pairs")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--candidate-limit", type=int, default=500)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def loads(value: str, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def normalize_tokens(*parts: str, max_tokens: int = 24, keep_numbers: bool = False) -> list[str]:
    counts: Counter[str] = Counter()
    for part in parts:
        normalized = validator.normalize_token(part or "").replace("_", " ")
        for token in re.split(r"\s+", normalized):
            token = token.strip()
            if token in STOPWORDS:
                continue
            if token.isdigit():
                if keep_numbers and 1 <= len(token) <= 6:
                    counts[token] += 1
                continue
            if len(token) < 3:
                continue
            counts[token] += 1
    return [token for token, _ in counts.most_common(max_tokens)]


def fts_query(tokens: list[str]) -> str:
    escaped = []
    for token in tokens:
        token = re.sub(r"[^0-9A-Za-z_]+", "", token)
        if token:
            escaped.append(f'"{token}"')
    return " OR ".join(escaped)


def proposal_text_parts(proposal: dict[str, Any]) -> list[str]:
    subject = proposal.get("subject") if isinstance(proposal.get("subject"), dict) else {}
    obj = proposal.get("object") if isinstance(proposal.get("object"), dict) else {}
    action = proposal.get("action") if isinstance(proposal.get("action"), dict) else {}
    scope = proposal.get("scope") if isinstance(proposal.get("scope"), dict) else {}
    parts = [
        str(proposal.get("source_text") or ""),
        str(proposal.get("document_context_text") or ""),
        str(subject.get("text") or ""),
        str(subject.get("normalized") or ""),
        str(obj.get("text") or ""),
        str(obj.get("normalized") or ""),
        str(action.get("verb") or ""),
        " ".join(x for x in proposal.get("legal_areas", []) if isinstance(x, str)) if isinstance(proposal.get("legal_areas"), list) else "",
        " ".join(x for x in scope.get("institutions", []) if isinstance(x, str)) if isinstance(scope.get("institutions"), list) else "",
        str(scope.get("procedure") or ""),
    ]
    return parts


def explicit_target_location_value(proposal: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = str(proposal.get(key) or "").strip()
        if value:
            return value
    target = proposal.get("target_existing_location")
    if isinstance(target, dict):
        for key in keys:
            value = str(target.get(key) or "").strip()
            if value:
                return value
    return ""


def proposal_location(proposal: dict[str, Any]) -> dict[str, str]:
    """Return only explicit target-existing-law location hints.

    A new law's own article numbers are unrelated to existing-law article numbers,
    so we intentionally do not infer location from proposal id/source_text/article_num.
    """
    return {
        "article_num": explicit_target_location_value(
            proposal,
            "target_article_num",
            "existing_article_num",
            "amends_article_num",
        ),
        "paragraph_num": explicit_target_location_value(
            proposal,
            "target_paragraph_num",
            "existing_paragraph_num",
            "amends_paragraph_num",
        ),
        "item_num": explicit_target_location_value(
            proposal,
            "target_item_num",
            "existing_item_num",
            "amends_item_num",
        ),
    }


def proposal_filters(proposal: dict[str, Any]) -> dict[str, Any]:
    scope = proposal.get("scope") if isinstance(proposal.get("scope"), dict) else {}
    action = proposal.get("action") if isinstance(proposal.get("action"), dict) else {}
    return {
        "legal_area_ids": set(x for x in proposal.get("legal_area_ids", []) if isinstance(x, str)),
        "institution_ids": set(x for x in scope.get("institution_ids", []) if isinstance(x, str)),
        "procedure_id": str(scope.get("procedure_id") or ""),
        "territory_id": str(scope.get("territory_id") or ""),
        "norm_polarity": str(proposal.get("norm_polarity") or ""),
        "action_type": str(action.get("action_type") or ""),
        "hierarchy_level": str(proposal.get("hierarchy_level") or ""),
    }


def normalized_token_set(value: str, *, keep_numbers: bool = False, max_tokens: int = SOURCE_TOKEN_LIMIT) -> set[str]:
    return set(normalize_tokens(value, max_tokens=max_tokens, keep_numbers=keep_numbers))


def token_jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def source_similarity(proposal: dict[str, Any], row: sqlite3.Row, *, use_char_ratio: bool = True) -> float:
    proposal_text = str(proposal.get("source_text") or "")
    existing_text = str(row["source_text"] or "")
    lexical = token_jaccard(
        normalized_token_set(proposal_text, keep_numbers=True),
        normalized_token_set(existing_text, keep_numbers=True),
    )
    if not use_char_ratio or not proposal_text or not existing_text:
        return lexical
    char_ratio = difflib.SequenceMatcher(
        None,
        validator.normalize_token(proposal_text),
        validator.normalize_token(existing_text),
        autojunk=False,
    ).ratio()
    return max(lexical, char_ratio)


def numeric_tokens(value: str) -> set[str]:
    normalized = validator.normalize_token(value or "").replace("_", " ")
    return set(re.findall(r"\b\d{1,6}\b", normalized))


def numeric_overlap_score(proposal: dict[str, Any], row: sqlite3.Row) -> float:
    left = numeric_tokens(str(proposal.get("source_text") or ""))
    right = numeric_tokens(str(row["source_text"] or ""))
    if not left or not right:
        return 0.0
    return token_jaccard(left, right)


def context_prefixes(value: str) -> set[str]:
    prefixes = set()
    for token in normalize_tokens(value, max_tokens=80, keep_numbers=False):
        prefix = token[:5]
        if token in CONTEXT_GENERIC_TOKENS or prefix in CONTEXT_GENERIC_PREFIXES or len(token) < 5:
            continue
        prefixes.add(prefix)
    return prefixes


def document_context_score(proposal: dict[str, Any], row: sqlite3.Row) -> float:
    context = str(proposal.get("document_context_text") or "")
    if not context:
        return 0.0
    left = context_prefixes(context)
    row_context = " ".join(
        [
            str(row["source_path"] or ""),
            str(row["search_text"] or ""),
        ]
    )
    right = context_prefixes(row_context)
    overlap = left & right
    if not overlap:
        return 0.0
    return min(16.0, len(overlap) * 8.0)


def location_score(row: sqlite3.Row, location: dict[str, str]) -> float:
    score = 0.0
    if location["article_num"] and location["article_num"] == str(row["article_num"] or ""):
        score += 12.0
    if location["paragraph_num"] and location["paragraph_num"] == str(row["paragraph_num"] or ""):
        score += 3.0
    if location["item_num"] and location["item_num"] == str(row["item_num"] or ""):
        score += 2.0
    return score


def candidate_metadata_score(row: sqlite3.Row, filters: dict[str, Any]) -> float:
    score = 0.0
    legal_area_ids = set(loads(row["legal_area_ids_json"], []))
    institution_ids = set(loads(row["institution_ids_json"], []))
    if filters["legal_area_ids"] and legal_area_ids & filters["legal_area_ids"]:
        score += 5.0
    if filters["institution_ids"] and institution_ids & filters["institution_ids"]:
        score += 4.0
    if filters["procedure_id"] and filters["procedure_id"] == row["procedure_id"]:
        score += 3.0
    if filters["territory_id"] and filters["territory_id"] == row["territory_id"]:
        score += 2.0
    if filters["norm_polarity"] and filters["norm_polarity"] == row["norm_polarity"]:
        score += 0.75
    if filters["action_type"] and filters["action_type"] == row["action_type"]:
        score += 0.75
    if filters["hierarchy_level"] and filters["hierarchy_level"] == row["hierarchy_level"]:
        score += 0.25
    return score


def retrieve(
    con: sqlite3.Connection,
    proposal: dict[str, Any],
    candidate_limit: int,
    *,
    internal_pool: int | None = None,
    char_similarity_limit: int | None = None,
) -> list[dict[str, Any]]:
    pool_limit = DEFAULT_INTERNAL_POOL if internal_pool is None else max(candidate_limit, internal_pool)
    internal_limit = max(candidate_limit, min(pool_limit, candidate_limit * 20))
    tokens = normalize_tokens(*proposal_text_parts(proposal), keep_numbers=True)
    query = fts_query(tokens)
    filters = proposal_filters(proposal)
    location = proposal_location(proposal)
    rows: list[sqlite3.Row] = []
    if query:
        rows = list(
            con.execute(
                """
                SELECT a.*, bm25(assertions_fts) AS bm25_rank
                FROM assertions_fts f
                JOIN assertions a ON a.assertion_uid = f.assertion_uid
                WHERE assertions_fts MATCH ?
                ORDER BY bm25_rank
                LIMIT ?
                """,
                (query, internal_limit),
            )
        )
    if len(rows) < min(50, internal_limit):
        rows.extend(metadata_fallback(con, filters, internal_limit - len(rows)))

    seen: set[str] = set()
    scored: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows, 1):
        uid = row["assertion_uid"]
        if uid in seen:
            continue
        seen.add(uid)
        bm25_rank = row["bm25_rank"] if "bm25_rank" in row.keys() and row["bm25_rank"] is not None else 0.0
        text_score = -float(bm25_rank)
        meta_score = candidate_metadata_score(row, filters)
        use_char_ratio = char_similarity_limit is None or row_index <= char_similarity_limit
        src_score = source_similarity(proposal, row, use_char_ratio=use_char_ratio)
        num_score = numeric_overlap_score(proposal, row)
        ctx_score = document_context_score(proposal, row)
        loc_score = location_score(row, location)
        rerank_score = text_score + meta_score + loc_score + ctx_score + (src_score * 60.0) + (num_score * 2.0)
        scored.append(
            {
                "assertion_uid": uid,
                "assertion_id": row["assertion_id"],
                "doc_id": row["doc_id"],
                "score": round(rerank_score, 6),
                "text_score": round(text_score, 6),
                "metadata_score": round(meta_score, 3),
                "context_score": round(ctx_score, 3),
                "source_similarity_score": round(src_score, 4),
                "numeric_overlap_score": round(num_score, 4),
                "location_score": round(loc_score, 3),
                "norm_polarity": row["norm_polarity"],
                "action_type": row["action_type"],
                "hierarchy_level": row["hierarchy_level"],
                "article_num": row["article_num"],
                "paragraph_num": row["paragraph_num"],
                "item_num": row["item_num"],
            }
        )
    scored.sort(
        key=lambda item: (
            item["score"],
            item["location_score"],
            item["context_score"],
            item["source_similarity_score"],
            item["metadata_score"],
        ),
        reverse=True,
    )
    return scored[:candidate_limit]


def metadata_fallback(con: sqlite3.Connection, filters: dict[str, Any], limit: int) -> list[sqlite3.Row]:
    if limit <= 0:
        return []
    clauses = []
    params: list[Any] = []
    if filters["legal_area_ids"]:
        placeholders = ",".join("?" for _ in filters["legal_area_ids"])
        clauses.append(f"a.assertion_uid IN (SELECT assertion_uid FROM assertion_legal_areas WHERE legal_area_id IN ({placeholders}))")
        params.extend(sorted(filters["legal_area_ids"]))
    if filters["institution_ids"]:
        placeholders = ",".join("?" for _ in filters["institution_ids"])
        clauses.append(f"a.assertion_uid IN (SELECT assertion_uid FROM assertion_institutions WHERE institution_id IN ({placeholders}))")
        params.extend(sorted(filters["institution_ids"]))
    if filters["norm_polarity"]:
        clauses.append("a.norm_polarity = ?")
        params.append(filters["norm_polarity"])
    where = " OR ".join(clauses) if clauses else "1=1"
    params.append(limit)
    return list(
        con.execute(
            f"""
            SELECT a.*, 0.0 AS bm25_rank
            FROM assertions a
            WHERE {where}
            LIMIT ?
            """,
            params,
        )
    )


def load_cases(con: sqlite3.Connection, dataset: str, split: str, limit: int | None) -> list[sqlite3.Row]:
    sql = "SELECT * FROM evaluation_cases WHERE dataset=? AND split=? ORDER BY case_id"
    params: list[Any] = [dataset, split]
    if limit:
        sql += " LIMIT ?"
        params.append(limit)
    return list(con.execute(sql, params))


def evaluate(con: sqlite3.Connection, cases: list[sqlite3.Row], candidate_limit: int) -> dict[str, Any]:
    ks = [1, 5, 10, 25, 50]
    hits = Counter()
    mrr_total = 0.0
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    failures: list[dict[str, Any]] = []

    for idx, case in enumerate(cases, 1):
        row = loads(case["row_json"], {})
        proposal = row.get("proposal_assertion") or {}
        gold = case["gold_existing_assertion_id"]
        candidates = retrieve(con, proposal, candidate_limit)
        ids = [item["assertion_id"] for item in candidates]
        rank = next((pos + 1 for pos, assertion_id in enumerate(ids) if assertion_id == gold), None)
        for k in ks:
            if rank is not None and rank <= k:
                hits[f"recall@{k}"] += 1
                by_mutation[case["mutation"]][f"recall@{k}"] += 1
        if rank:
            mrr_total += 1.0 / rank
        else:
            failures.append(
                {
                    "case_id": case["case_id"],
                    "label": case["label"],
                    "mutation": case["mutation"],
                    "gold_existing_assertion_id": gold,
                    "top_candidates": candidates[:5],
                    "proposal_text": case["proposal_text"][:500],
                }
            )
        by_mutation[case["mutation"]]["total"] += 1
        if idx % 100 == 0:
            print(f"Evaluated {idx}/{len(cases)}")

    total = len(cases)
    metrics = {key: round(value / total * 100, 2) if total else 0 for key, value in hits.items()}
    metrics["mrr"] = round(mrr_total / total, 4) if total else 0
    mutation_metrics = {}
    for mutation, counter in sorted(by_mutation.items()):
        total_mut = counter["total"]
        mutation_metrics[mutation] = {
            "total": total_mut,
            **{f"recall@{k}": round(counter[f"recall@{k}"] / total_mut * 100, 2) if total_mut else 0 for k in ks},
        }
    return {
        "total": total,
        "metrics": metrics,
        "by_mutation": mutation_metrics,
        "failures_sample": failures[:30],
    }


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_report(path: Path, result: dict[str, Any], args: argparse.Namespace) -> None:
    lines = [
        "# SQLite Retrieval Evaluation",
        "",
        f"- db: `{args.db.resolve()}`",
        f"- dataset: `{args.dataset}`",
        f"- split: `{args.split}`",
        f"- cases: `{result['total']}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for name, value in result["metrics"].items():
        lines.append(f"| {name} | {value} |")
    lines.extend(["", "## By Mutation", "", "| Mutation | Total | R@1 | R@5 | R@10 | R@25 | R@50 |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for mutation, stats in result["by_mutation"].items():
        lines.append(
            f"| {mutation} | {stats['total']} | {stats['recall@1']} | {stats['recall@5']} | {stats['recall@10']} | {stats['recall@25']} | {stats['recall@50']} |"
        )
    if result["failures_sample"]:
        lines.extend(["", "## Failure Sample", ""])
        for item in result["failures_sample"][:10]:
            lines.append(f"- `{item['case_id']}` `{item['mutation']}` gold `{item['gold_existing_assertion_id']}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    cases = load_cases(con, args.dataset, args.split, args.limit)
    result = evaluate(con, cases, args.candidate_limit)
    write_json(args.out_json, result)
    write_report(args.out_md, result, args)
    print(
        f"Done. cases={result['total']}, "
        f"r@10={result['metrics'].get('recall@10', 0)}%, "
        f"r@50={result['metrics'].get('recall@50', 0)}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
