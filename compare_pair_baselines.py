#!/usr/bin/env python3
"""Compare pair-level baseline evaluation reports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pair_sklearn_common as common


DEFAULT_REPORTS = [
    "tfidf_red=outputs/pair_baseline_v1/pair_baseline_eval.test.red.json",
    "tfidf_candidate=outputs/pair_baseline_v1/pair_baseline_eval.test.candidate.json",
    "tfidf_f1=outputs/pair_baseline_v1/pair_baseline_eval.test.f1.json",
    "lsa_red=outputs/pair_lsa_baseline_v1/pair_baseline_eval.test.red.json",
    "lsa_candidate=outputs/pair_lsa_baseline_v1/pair_baseline_eval.test.candidate.json",
    "lsa_f1=outputs/pair_lsa_baseline_v1/pair_baseline_eval.test.f1.json",
    "tfidf_slots_red=outputs/pair_structured_baseline_v1/pair_baseline_eval.test.red.json",
    "tfidf_slots_candidate=outputs/pair_structured_baseline_v1/pair_baseline_eval.test.candidate.json",
    "tfidf_slots_f1=outputs/pair_structured_baseline_v1/pair_baseline_eval.test.f1.json",
    "tfidf_structured_fields_red=outputs/pair_structured_fields_baseline_v1/pair_baseline_eval.test.red.json",
    "tfidf_structured_fields_candidate=outputs/pair_structured_fields_baseline_v1/pair_baseline_eval.test.candidate.json",
    "tfidf_structured_fields_f1=outputs/pair_structured_fields_baseline_v1/pair_baseline_eval.test.f1.json",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="append", default=[], help="name=path to pair_baseline_eval JSON")
    parser.add_argument("--out-json", type=Path, default=Path("outputs/pair_baseline_comparison.json"))
    parser.add_argument("--out-md", type=Path, default=Path("outputs/PAIR_BASELINE_COMPARISON.md"))
    return parser.parse_args()


def load_named_report(spec: str) -> tuple[str, dict[str, Any]]:
    if "=" not in spec:
        raise ValueError(f"Report spec must be name=path: {spec}")
    name, path_text = spec.split("=", 1)
    path = Path(path_text)
    data = json.loads(path.read_text(encoding="utf-8"))
    return name, data


def write_markdown(path: Path, comparison: dict[str, Any]) -> None:
    lines = [
        "# Pair Baseline Comparison",
        "",
        f"- compared_at: `{comparison['compared_at']}`",
        "",
        "| baseline | threshold | precision | recall | F1 | accuracy | FP | FN |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in comparison["rows"]:
        m = row["overall"]
        lines.append(
            f"| {row['name']} | {m['threshold']:.8f} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | {m['accuracy']:.4f} | {m['fp']} | {m['fn']} |"
        )
    lines.extend(
        [
            "",
            "## Takeaways",
            "",
            "- `tfidf_structured_fields_red` is the best high-precision red-flag mode so far.",
            "- Structured legal-field tokens materially improve recall while keeping red precision near the target band.",
            "- `tfidf_candidate` keeps much better precision than `lsa_candidate` at similar recall, but structured variants improve it further.",
            "- LSA compression loses useful lexical/legal distinctions on this dataset; keep it as a documented negative result, not the default.",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    specs = args.report or DEFAULT_REPORTS
    rows = []
    for spec in specs:
        name, report = load_named_report(spec)
        rows.append(
            {
                "name": name,
                "report_path": spec.split("=", 1)[1],
                "overall": report["overall"],
            }
        )
    comparison = {"compared_at": common.utc_now(), "rows": rows}
    common.write_json(args.out_json, comparison)
    write_markdown(args.out_md, comparison)
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
