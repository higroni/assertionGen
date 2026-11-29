"""Compare rules and the existing LLM reviewer with retrieval held constant."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from evaluate_mk_edge_cases import ROOT, digest, load_references, report_predictions, score_cases, write_json
from mk_conflict_analysis import analyze_conflicts, article_sections
from mk_openai_review import COMPATIBILITY_PROMPT_VERSION, PROMPT_VERSION, VERDICT_PROMPT_VERSION, NUMBERED_EVIDENCE_VERSION, compact, credentials, review_article


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite-dir", type=Path, default=ROOT / "demo_documents/mk_wide_v1")
    parser.add_argument("--db", type=Path, default=ROOT / "legal_assertions_mk.db")
    parser.add_argument("--openai", action="store_true")
    prompts = parser.add_mutually_exclusive_group()
    prompts.add_argument("--numbered-evidence", action="store_true")
    prompts.add_argument("--explicit-verdict", action="store_true")
    prompts.add_argument("--compatibility-check", action="store_true", help="Use the experimental compatibility prompt.")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--full-text", action="store_true", help="Send the full articles for each known pair.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    labels = args.suite_dir / "labels.json"
    suite = json.loads(labels.read_text("utf8"))
    load_references(args.db, suite)
    model = None
    if args.openai:
        key, model = credentials()
        if not key:
            parser.error("OpenAI credentials unavailable")
    explicit_verdict = args.explicit_verdict or args.numbered_evidence
    results = []
    with ThreadPoolExecutor(max_workers=args.jobs) as executor, closing(sqlite3.connect(f"{args.db.resolve().as_uri()}?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        for name in suite["documents"]:
            text = (args.suite_dir / name).read_text("utf8")
            sections = list(article_sections(text))
            bodies = {article: body for article, _, _, body in sections}
            scope = compact(text[:sections[0][1]] + " " + " ".join(section[3] for section in sections[:2]))[:1600]
            cases = [case for case in suite["cases"] if case["document"] == name]
            pool = defaultdict(list)
            for case in cases:
                row = con.execute("""
                    SELECT u.*, a.official_url, d.status FROM corpus_units u
                    JOIN corpus_acts a USING (act_id) JOIN documents d ON d.doc_id=u.act_id
                    WHERE u.act_id=? AND u.article_num=?
                """, (case["reference_act"], case["reference_article"])).fetchone()
                pool[case["proposal_article"]].append(row)
            rules = report_predictions(analyze_conflicts(args.db, text, reference_pool=pool))
            def score_pair(case):
                article = case["proposal_article"]
                pair = article, case["reference_act"], case["reference_article"]
                result = {"id": case["id"], "expected": case["expected"],
                          "document": name, "proposal_article": article,
                          "rules": rules.get(pair, {}).get("decision", "none")}
                if args.openai:
                    reference = next(r for r in pool[article] if (r["act_id"], r["article_num"]) == pair[1:])
                    decisions = {}
                    findings, rejected, _ = review_article(key, model, "mk", scope, bodies[article], [reference],
                                                           compatibility_check=args.compatibility_check, full_text=args.full_text,
                                                           explicit_verdict=explicit_verdict, decision_log=decisions,
                                                           numbered_evidence=args.numbered_evidence)
                    result.update(llm="review" if findings else "none", rejected=rejected,
                                  decision=decisions.get(1) if explicit_verdict else None,
                                  source_status=reference["status"], source_url=reference["source_url"],
                                  reason=findings[0]["rule_result"]["reason"] if findings else None,
                                  evidence=[f["evidence"] for f in findings])
                return result

            results.extend(executor.map(score_pair, cases))
            print(f"Scored {name}: {len(cases)} pairs", flush=True)
    metrics = {field: score_cases([dict(row, actual=row[field]) for row in results], 1)
               for field in (("rules", "llm") if args.openai else ("rules",))}
    prompt_version = (NUMBERED_EVIDENCE_VERSION if args.numbered_evidence else
                      VERDICT_PROMPT_VERSION if args.explicit_verdict else
                      COMPATIBILITY_PROMPT_VERSION if args.compatibility_check else PROMPT_VERSION)
    write_json(args.out, {"suite": suite["version"], "source_commit": suite["source_commit"],
                          "source_supplement": suite.get("source_supplement"),
                          "labels_sha256": digest(labels), "model": model, "full_text": args.full_text,
                          "prompt": prompt_version if model else None, "metrics": metrics, "cases": results})
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
