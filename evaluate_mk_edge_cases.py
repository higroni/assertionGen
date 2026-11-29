"""Score the Macedonian draft benchmark or replay reports from another engine."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

import mk_conflict_analysis as engine


ROOT = Path(__file__).resolve().parent
SUITE = ROOT / "demo_documents" / "mk_edge_cases"
STATUS = {"conflict": "conflict", "needs_verifier": "review", "none": "none"}
PRIORITY = {"none": 0, "review": 1, "conflict": 2}


def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_local(database, text, *, openai=False, extract_norms=False, rerank=True,
              compatibility_check=False, candidate_selector=None, top_candidate_only=False,
              scoped_retrieval=False, semantic_search=None, contextual_retrieval=False, frozen_shortlists=None, explicit_verdict=False):
    candidates = {}

    def record(article, rows):
        candidates.setdefault(article, {}).update({(row["act_id"], row["article_num"]): None for row in rows})

    if openai:
        from mk_openai_review import analyze_with_openai

        report = analyze_with_openai(database, text, candidate_observer=record, extract_norms=extract_norms,
                                     rerank=rerank, compatibility_check=compatibility_check,
                                     candidate_selector=candidate_selector, top_candidate_only=top_candidate_only,
                                     scoped_retrieval=scoped_retrieval, semantic_search=semantic_search,
                                     contextual_retrieval=contextual_retrieval, frozen_shortlists=frozen_shortlists, explicit_verdict=explicit_verdict)
    else:
        report = engine.analyze_conflicts(database, text, candidate_observer=record,
                                          scoped_retrieval=scoped_retrieval, semantic_search=semantic_search,
                                     contextual_retrieval=contextual_retrieval)
    return report, candidates


def report_predictions(report):
    predictions = {}
    for case in report["cases"]:
        article = case["proposal"]["article_num"]
        for finding in case["findings"]:
            source = finding["existing_source"]
            key = (str(article), source["doc_id"], str(source["article_num"]))
            decision = STATUS[finding["final_status"]]
            if decision == "none":
                continue
            if key not in predictions or PRIORITY[decision] > PRIORITY[predictions[key]["decision"]]:
                predictions[key] = {
                    "decision": decision,
                    "type": finding["rule_result"]["conflict_type"],
                    "source_url": source.get("source_path"),
                }
    return predictions


def score_cases(rows, threshold):
    tp = fp = fn = tn = 0
    for row in rows:
        expected = PRIORITY[row["expected"]] >= threshold
        actual = PRIORITY[row["actual"]] >= threshold
        tp += expected and actual
        fp += not expected and actual
        fn += expected and not actual
        tn += not expected and not actual
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
    }


def load_references(database, suite):
    with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as connection:
        commit = json.loads(connection.execute("SELECT value FROM meta WHERE key='source_commit'").fetchone()[0])
        if commit != suite["source_commit"]:
            raise ValueError(f"Expected corpus {suite['source_commit']}, got {commit}")
        if "source_supplement" in suite:
            row = connection.execute("SELECT value FROM meta WHERE key='source_supplement'").fetchone()
            supplement = json.loads(row[0]) if row else None
            if suite["source_supplement"] != supplement:
                raise ValueError(f"Expected corpus supplement {suite['source_supplement']}, got {supplement}")
        references = {}
        for label in suite["cases"]:
            key = label["reference_act"], label["reference_article"]
            row = connection.execute(
                "SELECT source_url, act_title FROM corpus_units WHERE act_id=? AND article_num=?",
                key,
            ).fetchone()
            if row is None:
                raise ValueError(f"Missing reference for {label['id']}: {key}")
            references[key] = row
    return references


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "legal_assertions_mk.db")
    parser.add_argument("--out", type=Path, help="Write scored results as JSON.")
    parser.add_argument("--suite-dir", type=Path, default=SUITE, help="Directory containing labels.json and draft files.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--reports-dir", type=Path, help="Score external JSON reports with the MK report schema.")
    source.add_argument("--openai", action="store_true", help="Submit the synthetic benchmark to OpenAI.")
    source.add_argument("--openai-extraction", action="store_true",
                        help="Run evidence-backed norm extraction before OpenAI review.")
    prompts = parser.add_mutually_exclusive_group()
    prompts.add_argument("--explicit-verdict", action="store_true")
    prompts.add_argument("--compatibility-check", action="store_true", help="Use the experimental compatibility prompt.")
    parser.add_argument("--legacy-ranking", action="store_true")
    parser.add_argument("--cross-encoder", action="store_true", help="Use a locally cached cross-encoder with --openai.")
    parser.add_argument("--top-candidate-only", action="store_true", help="Review only the first ranked candidate.")
    parser.add_argument("--scoped-retrieval", action="store_true")
    parser.add_argument("--semantic-index", type=Path)
    parser.add_argument("--contextual-retrieval", action="store_true")
    parser.add_argument("--replay-shortlists", type=Path, help="Reuse ordered pairs from a scored run.")
    parser.add_argument("--include-shortlists", action="store_true", help="Record ordered LLM candidate pairs.")
    parser.add_argument("--write-reports", type=Path, help="Save generated reports for later comparison.")
    args = parser.parse_args(argv)

    if args.explicit_verdict and not args.openai:
        parser.error("--explicit-verdict requires --openai")
    if args.contextual_retrieval and not args.semantic_index:
        parser.error("--contextual-retrieval requires --semantic-index")
    semantic_search = None
    if args.semantic_index:
        from mk_semantic_index import SemanticIndex

        semantic_search = SemanticIndex(args.db, args.semantic_index).search

    if args.top_candidate_only and not args.openai:
        parser.error("--top-candidate-only requires --openai")
    frozen = {}
    if args.replay_shortlists:
        if not args.openai:
            parser.error("--replay-shortlists requires --openai")
        replay = json.loads(args.replay_shortlists.read_text(encoding="utf-8"))
        frozen = {doc["name"]: doc for doc in replay["documents"]}
    candidate_selector = None
    if args.cross_encoder and not frozen:
        if not args.openai or args.legacy_ranking:
            parser.error("--cross-encoder requires --openai and its own candidate ranking")
        from mk_cross_encoder import MODEL, REVISION, CrossEncoder

        candidate_selector = CrossEncoder().rank

    labels = args.suite_dir / "labels.json"
    if not labels.is_file():
        parser.error(f"Annotated labels are required at {labels}")
    suite = json.loads(labels.read_text(encoding="utf-8"))
    if not suite["cases"]:
        parser.error("At least one annotated pair is required")
    manifest_path = args.suite_dir / "manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if set(manifest["documents"]) != set(suite["documents"]):
            parser.error("Annotated documents differ from the frozen manifest")
        for name, expected_digest in manifest["documents"].items():
            if digest(args.suite_dir / name) != expected_digest:
                parser.error(f"Draft has changed since the holdout was frozen: {name}")
    references = load_references(args.db, suite)
    use_openai = args.openai or args.openai_extraction
    extraction_runs = {}
    if args.openai_extraction and (args.semantic_index or args.scoped_retrieval):
        parser.error("Retrieval experiments require direct review or local rules")
    if args.openai_extraction:
        def evaluate_document(name):
            print(f"OpenAI extraction: {name}", flush=True)
            text = (args.suite_dir / name).read_text(encoding="utf-8")
            result = run_local(args.db, text, openai=True, extract_norms=True,
                               rerank=not args.legacy_ranking, compatibility_check=args.compatibility_check)
            print(f"Finished: {name}", flush=True)
            return result

        with ThreadPoolExecutor(max_workers=3) as executor:
            extraction_runs = dict(zip(suite["documents"], executor.map(evaluate_document, suite["documents"])))
    rows, unjudged, documents = [], [], []
    if args.write_reports:
        args.write_reports.mkdir(parents=True, exist_ok=True)
    for name in suite["documents"]:
        path = args.suite_dir / name
        text = path.read_text(encoding="utf-8")
        report_name = f"{path.stem}.json"
        frozen_document = frozen[name] if frozen else None
        if frozen_document and frozen_document["sha256"] != digest(path):
            parser.error(f"Draft differs from the frozen shortlist input: {name}")
        if args.reports_dir:
            report = json.loads((args.reports_dir / report_name).read_text(encoding="utf-8"))
            candidates = None
        elif args.openai_extraction:
            report, candidates = extraction_runs[name]
        else:
            if args.openai:
                print(f"OpenAI review: {name}", flush=True)
            report, candidates = run_local(args.db, text, openai=args.openai, rerank=not args.legacy_ranking,
                                           compatibility_check=args.compatibility_check,
                                           candidate_selector=candidate_selector,
                                           top_candidate_only=args.top_candidate_only,
                                           scoped_retrieval=args.scoped_retrieval, semantic_search=semantic_search,
                                           contextual_retrieval=args.contextual_retrieval,
                                           frozen_shortlists=frozen_document["llm_review"]["shortlists"] if frozen_document else None,
                                           explicit_verdict=args.explicit_verdict)
        if frozen_document:
            report["llm_review"]["candidate_ranking"] = frozen_document["llm_review"]["candidate_ranking"]
        elif args.cross_encoder:
            report["llm_review"]["candidate_ranking"] = f"{MODEL}@{REVISION}"
        if report["corpus"]["source_commit"] != suite["source_commit"]:
            raise ValueError(f"Wrong report corpus for {name}")
        if "source_supplement" in suite and report["corpus"].get("source_supplement") != suite["source_supplement"]:
            raise ValueError(f"Wrong report corpus supplement for {name}")
        if args.write_reports:
            write_json(args.write_reports / report_name, report)
        predictions = report_predictions(report)
        documents.append({
            "name": name,
            "sha256": digest(path),
            "algorithm": report["algorithm"],
            "article_count": report["summary"]["articles"],
            "formal_findings": len(report["formal_review"]["findings"]),
        })
        llm = report.get("llm_review")
        if llm:
            documents[-1]["llm_review"] = {
                field: value for field, value in llm.items() if field != "shortlists"
            }
            shortlists = json.dumps(llm["shortlists"], sort_keys=True, separators=(",", ":"))
            documents[-1]["llm_review"]["shortlists_sha256"] = hashlib.sha256(shortlists.encode()).hexdigest()
            if args.include_shortlists:
                documents[-1]["llm_review"]["shortlists"] = llm["shortlists"]
        article_ids = {article for article, *_ in engine.article_sections(text)}
        for label in suite["cases"]:
            if label["document"] != name:
                continue
            article = label["proposal_article"]
            if article not in article_ids:
                raise ValueError(f"Missing draft article for {label['id']}: {article}")
            target = label["reference_act"], label["reference_article"]
            prediction = predictions.pop((article, *target), None)
            reference_url, reference_title = references[target]
            rows.append({
                **label,
                "reference_title": reference_title,
                "reference_url": reference_url,
                "query_formed": article in candidates if candidates is not None else None,
                "candidate_count": len(candidates.get(article, ())) if candidates is not None else None,
                "retrieved": target in candidates.get(article, set()) if candidates is not None else None,
                "llm_shortlisted": list(target) in llm["shortlists"].get(article, []) if llm else None,
                "llm_first": llm["shortlists"].get(article, [])[:1] == [list(target)] if llm else None,
                "candidate_law_rank": next((rank for rank, (act, _) in
                                            enumerate(candidates.get(article, {}), 1) if act == target[0]), None)
                                      if candidates is not None else None,
                "candidate_rank": (list(candidates[article]).index(target) + 1
                                   if candidates is not None and target in candidates.get(article, {}) else None),
                "actual": prediction["decision"] if prediction else "none",
                "actual_type": prediction["type"] if prediction else None,
            })
        for (article, act, number), prediction in predictions.items():
            unjudged.append({
                "document": name,
                "proposal_article": article,
                "reference_act": act,
                "reference_article": number,
                **prediction,
            })

    positives = [row for row in rows if row["expected"] != "none"]
    metrics = {
        "labels": dict(Counter(row["expected"] for row in rows)),
        "exact_decisions": sum(row["expected"] == row["actual"] for row in rows),
        "screening": score_cases(rows, threshold=1),
        "likely_conflicts": score_cases(rows, threshold=2),
        "positive_queries_formed": sum(row["query_formed"] is True for row in positives) if not args.reports_dir else None,
        "positive_references_retrieved": sum(row["retrieved"] is True for row in positives) if not args.reports_dir else None,
        "positive_laws_retrieved_by_rank": {
            str(k): sum(0 < (row["candidate_law_rank"] or 0) <= k for row in positives) for k in (4, 10, 20, 30)
        } if not args.reports_dir else None,
        "positive_retrieved_by_rank": {
            str(k): sum(0 < (row["candidate_rank"] or 0) <= k for row in positives) for k in (4, 10, 20, 30)
        } if not args.reports_dir else None,
        "positive_llm_shortlisted": sum(row["llm_shortlisted"] is True for row in positives) if use_openai else None,
        "unjudged_findings": len(unjudged),
    }
    result = {
        "suite": suite["version"],
        "labels_sha256": digest(labels),
        "source_commit": suite["source_commit"],
        "source_supplement": suite.get("source_supplement"),
        "documents": documents,
        "metrics": metrics,
        "cases": rows,
        "unjudged_findings": unjudged,
    }
    if args.out:
        write_json(args.out, result)
    for row in rows:
        print(f"{row['id']}  {row['expected']:8} -> {row['actual']:8}  "
              f"query={row['query_formed']}  reference={row['retrieved']}  {row['scenario']}")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return int(use_openai and any(doc["llm_review"]["status"] != "complete" for doc in documents))


if __name__ == "__main__":
    raise SystemExit(main())
