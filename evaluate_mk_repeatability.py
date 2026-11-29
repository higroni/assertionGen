"""Repeat the v10 and v11 Macedonian hybrid review benchmark on fixed input."""
import argparse
from pathlib import Path
from unittest.mock import patch

import evaluate_mk_edge_cases as evaluator
import mk_conflict_analysis as engine
import mk_legal_context as legal_context

V11_RULES = {"retail_tobacco_age", "fire_unit_staffing"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=("v10", "v11"))
    parser.add_argument("--suite-dir", type=Path, required=True)
    parser.add_argument("--semantic-index", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--run", type=int, choices=(1, 2, 3), required=True)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    output = args.out_dir / f"{args.version}_{args.run}.json"
    flags = [
        "--openai", "--cross-encoder", "--scoped-retrieval",
        "--suite-dir", str(args.suite_dir), "--semantic-index", str(args.semantic_index),
        "--out", str(output),
    ]
    if args.run == 3:
        flags.append("--include-shortlists")
    else:
        snapshot = args.out_dir / f"{args.version}_3.json"
        if not snapshot.is_file():
            parser.error(f"Run 3 must freeze the ordered candidates first: {snapshot}")
        flags.extend(["--replay-shortlists", str(snapshot)])
    if args.version == "v11":
        return evaluator.main([*flags, "--contextual-retrieval"])
    rules = tuple(rule for rule in legal_context.CONTRASTS if rule.concept not in V11_RULES)
    with patch.object(legal_context, "CONTRASTS", rules), patch.object(engine, "ALGORITHM_VERSION", "mk-local-conflicts-v10"):
        return evaluator.main(flags)


if __name__ == "__main__":
    raise SystemExit(main())
