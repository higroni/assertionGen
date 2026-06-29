#!/usr/bin/env python3
"""Enrich SQLite assertion rows with phase6 temporal and sanction slots."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Any


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_JSON = Path("sqlite_phase6_slot_enrichment_report.json")
DEFAULT_OUT_MD = Path("SQLITE_PHASE6_SLOT_ENRICHMENT_REPORT.md")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Populate sanction_json and temporal_json from phase6 files.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def ensure_columns(con: sqlite3.Connection) -> None:
    existing = {row["name"] for row in con.execute("PRAGMA table_info(assertions)")}
    for name in ("sanction_json", "temporal_json"):
        if name not in existing:
            con.execute(f"ALTER TABLE assertions ADD COLUMN {name} TEXT")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def compact(value: Any) -> str:
    return " ".join(str(value or "").split())


def assertion_key(assertion: dict[str, Any]) -> str:
    return compact(assertion.get("id") or assertion.get("assertion_id"))


def load_phase6_index(path: Path) -> dict[str, dict[str, Any]]:
    data = read_json(path)
    if not isinstance(data, list):
        return {}
    out: dict[str, dict[str, Any]] = {}
    for item in data:
        if isinstance(item, dict):
            key = assertion_key(item)
            if key:
                out[key] = item
    return out


def dumps(value: Any) -> str:
    return json.dumps(value if value is not None else {}, ensure_ascii=False, separators=(",", ":"))


def enrich(con: sqlite3.Connection, limit: int | None = None) -> dict[str, Any]:
    ensure_columns(con)
    stats: Counter[str] = Counter()
    file_cache: dict[str, dict[str, dict[str, Any]]] = {}
    sample_missing: list[dict[str, str]] = []
    sample_errors: list[dict[str, str]] = []

    query = "SELECT assertion_uid, assertion_id, phase6_file FROM assertions"
    if limit is not None:
        query += " LIMIT ?"
        rows = con.execute(query, (limit,))
    else:
        rows = con.execute(query)

    for idx, row in enumerate(rows, 1):
        stats["rows"] += 1
        phase6_file = compact(row["phase6_file"])
        assertion_id = compact(row["assertion_id"])
        if not phase6_file:
            stats["missing_phase6_file"] += 1
            continue
        try:
            if phase6_file not in file_cache:
                path = Path(phase6_file)
                if not path.exists():
                    stats["phase6_file_not_found"] += 1
                    if len(sample_missing) < 20:
                        sample_missing.append({"assertion_uid": row["assertion_uid"], "phase6_file": phase6_file})
                    file_cache[phase6_file] = {}
                else:
                    file_cache[phase6_file] = load_phase6_index(path)
            phase6_assertion = file_cache[phase6_file].get(assertion_id)
            if not phase6_assertion:
                stats["assertion_not_found"] += 1
                if len(sample_missing) < 20:
                    sample_missing.append({"assertion_uid": row["assertion_uid"], "assertion_id": assertion_id, "phase6_file": phase6_file})
                continue
            sanction = phase6_assertion.get("sanction") if isinstance(phase6_assertion.get("sanction"), dict) else {}
            temporal = phase6_assertion.get("temporal") if isinstance(phase6_assertion.get("temporal"), dict) else {}
            con.execute(
                "UPDATE assertions SET sanction_json=?, temporal_json=? WHERE assertion_uid=?",
                (dumps(sanction), dumps(temporal), row["assertion_uid"]),
            )
            stats["updated"] += 1
            if sanction:
                stats["sanction_present"] += 1
            if temporal:
                stats["temporal_present"] += 1
        except Exception as exc:
            stats["errors"] += 1
            if len(sample_errors) < 20:
                sample_errors.append({"assertion_uid": row["assertion_uid"], "error": str(exc), "phase6_file": phase6_file})
        if idx % 5000 == 0:
            con.commit()
            print(f"Processed {idx}")

    con.commit()
    return {
        "summary": dict(stats),
        "sample_missing": sample_missing,
        "sample_errors": sample_errors,
    }


def write_report(report: dict[str, Any], out_json: Path, out_md: Path, db: Path) -> None:
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SQLite Phase6 Slot Enrichment Report",
        "",
        f"- db: `{db.resolve()}`",
        "",
        "## Summary",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for key, value in report["summary"].items():
        lines.append(f"| {key} | {value} |")
    if report["sample_missing"]:
        lines.extend(["", "## Sample Missing", ""])
        for item in report["sample_missing"][:20]:
            lines.append(f"- `{item}`")
    if report["sample_errors"]:
        lines.extend(["", "## Sample Errors", ""])
        for item in report["sample_errors"][:20]:
            lines.append(f"- `{item}`")
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    report = enrich(con, args.limit)
    write_report(report, args.out_json, args.out_md, args.db)
    print(f"Done. updated={report['summary'].get('updated', 0)} -> {args.out_md}", flush=True)
    return 0 if not report["summary"].get("errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())
