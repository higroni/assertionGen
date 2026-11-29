"""Benchmark a local cross-encoder on the same article candidates as LLM review."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter

from evaluate_mk_edge_cases import ROOT, digest, load_references, report_predictions, write_json
from mk_conflict_analysis import analyze_conflicts, article_sections
from mk_openai_review import CANDIDATES_PER_ARTICLE, pair_key, shortlist_candidates
from mk_cross_encoder import MODEL, REVISION, CrossEncoder

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite-dir", type=Path, action="append", required=True)
    parser.add_argument("--db", type=Path, default=ROOT / "legal_assertions_mk.db")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    model = CrossEncoder()
    suites = []
    for suite_dir in args.suite_dir:
        suites.append(evaluate(model, args.db, suite_dir))
        write_json(args.out, {"model": MODEL, "revision": REVISION, "device": model.device, "suites": suites})


def evaluate(model, database, suite_dir):
    labels_path = suite_dir / "labels.json"
    suite = json.loads(labels_path.read_text(encoding="utf-8"))
    load_references(database, suite)
    results = []
    scored_candidates = 0
    model_seconds = 0.0
    for name in suite["documents"]:
        text = (suite_dir / name).read_text(encoding="utf-8")
        pool = defaultdict(dict)

        def observe(article, rows):
            for row in rows:
                pool[article].setdefault(pair_key(row), row)

        report = analyze_conflicts(database, text, candidate_observer=observe)
        rules = report_predictions(report)
        sections = list(article_sections(text))
        scope = text[:sections[0][1]] + " " + sections[0][3]
        bodies = {article: body for article, _, _, body in sections}
        ranks_by_article = {}
        for case in suite["cases"]:
            if case["document"] != name:
                continue
            article = case["proposal_article"]
            target = case["reference_act"], case["reference_article"]
            if article not in ranks_by_article:
                rows = [row for pair, row in pool[article].items() if (article, *pair) not in rules]
                start = perf_counter()
                ranked = model.rank(bodies[article], rows) if len(rows) > CANDIDATES_PER_ARTICLE else rows
                model_seconds += perf_counter() - start
                if len(rows) > CANDIDATES_PER_ARTICLE:
                    scored_candidates += len(rows)
                fixed = {pair_key(row) for row in rows[:2]}
                combined = rows[:2] + [row for row in ranked if pair_key(row) not in fixed]
                ranks_by_article[article] = {
                    "retrieval": [pair_key(row) for row in rows],
                    "lexical": [pair_key(row) for row in shortlist_candidates(bodies[article], scope, rows)],
                    "cross_encoder": [pair_key(row) for row in ranked],
                    "cross_encoder_with_lexical_slots": [pair_key(row) for row in combined],
                }
            ranks = {mode: pairs.index(target) + 1 if target in pairs else None
                     for mode, pairs in ranks_by_article[article].items()}
            results.append({"id": case["id"], "expected": case["expected"],
                            "reported_by_rules": (article, *target) in rules, "ranks": ranks})
        print(f"{suite['version']}: {name}", flush=True)
    positives = [row for row in results if row["expected"] != "none"]
    eligible = [row for row in positives if not row["reported_by_rules"]]
    totals = {
        mode: sum(0 < (row["ranks"][mode] or 0) <= CANDIDATES_PER_ARTICLE for row in eligible)
        for mode in results[0]["ranks"]
    }
    print(suite["version"], totals, flush=True)
    return {"suite": suite["version"], "source_commit": suite["source_commit"], "labels_sha256": digest(labels_path),
            "positives": len(positives), "reported_by_rules": len(positives) - len(eligible),
            "eligible_retrieved": sum(row["ranks"]["retrieval"] is not None for row in eligible),
            "shortlisted_positives": totals, "scored_candidates": scored_candidates,
            "model_seconds": round(model_seconds, 2), "cases": results}


if __name__ == "__main__":
    main()
