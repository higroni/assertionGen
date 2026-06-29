#!/usr/bin/env python3
"""Small regression checks for the legal conflict pipeline."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from evaluate_applicability import row_to_assertion
from evaluate_sqlite_retrieval import connect
from rule_engine import duration_days_from_text


DEFAULT_DB = Path("legal_assertions.db")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run lightweight regression tests.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    return parser.parse_args()


def check(name: str, condition: bool) -> None:
    if not condition:
        raise AssertionError(name)
    print(f"PASS {name}")


def test_temporal_parser() -> None:
    cases = [
        ("u roku od osam dana", 8),
        ("u roku od tri meseca", 90),
        ("period od četiri godine", 1460),
        ("20. dana od dana objavljivanja", 20),
        ("18 meseci od stupanja na snagu", 540),
        ("jednom godišnje za celu godinu", 365),
        ("u roku od šest meseci", 180),
        ("budžet Republike Srbije za 2017 godinu", None),
        ("za 2026. godinu", None),
    ]
    for text, expected in cases:
        check(f"duration_days_from_text({text!r}) == {expected!r}", duration_days_from_text(text) == expected)


def test_sqlite_phase6_slots(db: Path) -> None:
    con = connect(db)
    columns = {row["name"] for row in con.execute("PRAGMA table_info(assertions)")}
    check("assertions has sanction_json", "sanction_json" in columns)
    check("assertions has temporal_json", "temporal_json" in columns)
    row = con.execute("SELECT * FROM assertions WHERE assertion_id=? LIMIT 1", ("2_000366_3_003",)).fetchone()
    check("sample enriched assertion exists", row is not None)
    assertion = row_to_assertion(row)
    sanction = assertion.get("sanction") or {}
    check("sample sanction exists", sanction.get("exists") is True)
    check("sample sanction has amount", bool(sanction.get("amount")))


def main() -> int:
    args = parse_args()
    try:
        test_temporal_parser()
        test_sqlite_phase6_slots(args.db)
    except (AssertionError, sqlite3.Error) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    print("All regression checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
