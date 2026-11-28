"""Score the Macedonian draft benchmark or replay reports from another engine."""

import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

import mk_conflict_analysis as engine


ROOT = Path(__file__).resolve().parent
SUITE = ROOT / "demo_documents" / "mk_edge_cases"
LABELS = SUITE / "labels.json"
STATUS = {"conflict": "conflict", "needs_verifier": "review", "none": "none"}
PRIORITY = {"none": 0, "review": 1, "conflict": 2}


def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_local(database, text):
    candidates = {}

    def record(article, rows):
        candidates.setdefault(article, set()).update((row["act_id"], row["article_num"]) for row in rows)

    report = engine.analyze_conflicts(database, text, candidate_observer=record)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "legal_assertions_mk.db")
    parser.add_argument("--out", type=Path, help="Write scored results as JSON.")
    parser.add_argument("--reports-dir", type=Path, help="Score external JSON reports with the MK report schema.")
    parser.add_argument("--write-reports", type=Path, help="Save generated reports for later comparison.")
    args = parser.parse_args()

    suite = json.loads(LABELS.read_text(encoding="utf-8"))
    references = load_references(args.db, suite)
    rows, unjudged, documents = [], [], []
    if args.write_reports:
        args.write_reports.mkdir(parents=True, exist_ok=True)
    for name in suite["documents"]:
        path = SUITE / name
        text = path.read_text(encoding="utf-8")
        report_name = f"{path.stem}.json"
        if args.reports_dir:
            report = json.loads((args.reports_dir / report_name).read_text(encoding="utf-8"))
            candidates = None
        else:
            report, candidates = run_local(args.db, text)
        if report["corpus"]["source_commit"] != suite["source_commit"]:
            raise ValueError(f"Wrong report corpus for {name}")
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
        "unjudged_findings": len(unjudged),
    }
    result = {
        "suite": suite["version"],
        "labels_sha256": digest(LABELS),
        "source_commit": suite["source_commit"],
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


if __name__ == "__main__":
    main()
