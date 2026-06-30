#!/usr/bin/env python3
"""Create a policy-calibration report from UI feedback snapshots.

The UI database is the source of truth. This script does not change the
decision policy; it highlights which yellow candidate groups have enough human
feedback to justify future rule/policy review.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any

from ui_app import APP_DB, db_connect, feedback_dashboard_payload


DEFAULT_OUT_JSON = Path("policy_feedback_calibration.json")
DEFAULT_OUT_MD = Path("POLICY_FEEDBACK_CALIBRATION.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize UI feedback for decision-policy calibration.")
    parser.add_argument("--db", type=Path, default=APP_DB)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pct(value: Any) -> str:
    return "n/a" if value is None else f"{value}%"


def write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    overall = summary.get("overall") or {}
    by_bucket = summary.get("by_bucket") or {}
    lines = [
        "# Policy Feedback Calibration",
        "",
        "## Summary",
        "",
        f"- Analyses total: {summary.get('analyses_total', 0)}",
        f"- Feedback total: {summary.get('feedback_total', 0)}",
        f"- Feedback with snapshot: {summary.get('feedback_with_snapshot', 0)}",
        f"- Overall positive rate: {pct(overall.get('positive_rate_percent'))}",
        f"- Verdicts: `{summary.get('verdicts', {})}`",
        "",
        "## By Bucket",
        "",
        "| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for bucket, stats in sorted(by_bucket.items()):
        lines.append(
            f"| {bucket} | {stats['confirmed']} | {stats['false_positive']} | {stats['uncertain']} | {stats['decided']} | {pct(stats['positive_rate_percent'])} |"
        )

    lines.extend(
        [
            "",
            "## Yellow Candidate Policy Groups",
            "",
            "| Rule/type | Confirmed | False positive | Decided | Positive rate | Recommendation |",
            "| --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for item in payload.get("candidate_policy") or []:
        lines.append(
            f"| `{item['rule_or_type']}` | {item['confirmed']} | {item['false_positive']} | {item['decided']} | {pct(item['positive_rate_percent'])} | `{item['recommendation']}` |"
        )

    red_fp = payload.get("red_false_positive_groups") or {}
    if red_fp:
        lines.extend(
            [
                "",
                "## Red False-Positive Groups",
                "",
                "| Rule/type | False positives |",
                "| --- | ---: |",
            ]
        )
        for key, stats in sorted(red_fp.items(), key=lambda item: (-item[1].get("false_positive", 0), item[0])):
            lines.append(f"| `{key}` | {stats.get('false_positive', 0)} |")

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- `candidate_for_auto_red_review`: enough confirmed feedback to inspect the rule for possible promotion to red.",
            "- `candidate_for_stronger_rule`: promising, but still needs cautious review before changing final policy.",
            "- `needs_more_feedback`: not enough decided human labels yet.",
            "- `keep_yellow_or_tighten`: false positives exist; keep as candidate or tighten applicability.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.db == APP_DB:
        con = db_connect()
    else:
        con = sqlite3.connect(args.db)
        con.row_factory = sqlite3.Row
    with con:
        payload = feedback_dashboard_payload(con)
    write_json(args.out_json, payload)
    write_markdown(args.out_md, payload)
    print(f"Wrote {args.out_json}")
    print(f"Wrote {args.out_md}")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
