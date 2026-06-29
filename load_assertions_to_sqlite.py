#!/usr/bin/env python3
"""Load Phase8 assertions and evaluation assets into a local SQLite database."""

from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_ASSERTIONS_JSONL = Path("phase8_retrieval_index/assertions.jsonl")
DEFAULT_CONFLICT_REGISTRY = Path("conflict_type_suite/conflict_type_registry.json")
DEFAULT_CONFLICT_CASES = Path("conflict_type_suite/conflict_type_eval_cases.jsonl")
DEFAULT_SYNTHETIC_DIR = Path("synthetic_dataset_v1")
DEFAULT_REPORT = Path("SQLITE_LOAD_REPORT.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load assertions into local SQLite .db file.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--assertions-jsonl", type=Path, default=DEFAULT_ASSERTIONS_JSONL)
    parser.add_argument("--conflict-registry", type=Path, default=DEFAULT_CONFLICT_REGISTRY)
    parser.add_argument("--conflict-cases", type=Path, default=DEFAULT_CONFLICT_CASES)
    parser.add_argument("--synthetic-dir", type=Path, default=DEFAULT_SYNTHETIC_DIR)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--recreate", action="store_true")
    return parser.parse_args()


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def compact(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def list_values(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(x).strip() for x in value if isinstance(x, str) and x.strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("PRAGMA synchronous = NORMAL")
    con.execute("PRAGMA temp_store = MEMORY")
    return con


def recreate_schema(con: sqlite3.Connection) -> None:
    con.executescript(
        """
        DROP TABLE IF EXISTS assertion_legal_areas;
        DROP TABLE IF EXISTS assertion_institutions;
        DROP TABLE IF EXISTS assertion_quality_flags;
        DROP TABLE IF EXISTS evaluation_cases;
        DROP TABLE IF EXISTS conflict_type_registry;
        DROP TABLE IF EXISTS assertions;
        DROP TABLE IF EXISTS documents;
        DROP TABLE IF EXISTS meta;
        DROP TABLE IF EXISTS assertions_fts;
        """
    )
    create_schema(con)


def create_schema(con: sqlite3.Connection) -> None:
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS documents (
          doc_id TEXT PRIMARY KEY,
          title TEXT,
          source_path TEXT,
          phase6_file TEXT,
          hierarchy_level TEXT,
          status TEXT,
          valid_from TEXT,
          valid_to TEXT,
          legal_area_ids_json TEXT NOT NULL DEFAULT '[]',
          assertion_count INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS assertions (
          assertion_uid TEXT PRIMARY KEY,
          assertion_id TEXT NOT NULL,
          doc_id TEXT NOT NULL,
          phase6_file TEXT,
          relative_file TEXT,
          source_path TEXT,
          article_num TEXT,
          paragraph_num TEXT,
          item_num TEXT,
          search_text TEXT,
          source_text TEXT,
          subject_text TEXT,
          subject_role_id TEXT,
          object_text TEXT,
          object_normalized TEXT,
          norm_polarity TEXT,
          action_type TEXT,
          modality TEXT,
          hierarchy_level TEXT,
          status TEXT,
          valid_from TEXT,
          valid_to TEXT,
          procedure_id TEXT,
          territory_id TEXT,
          confidence REAL,
          source_span_start INTEGER,
          source_span_end INTEGER,
          source_span_page TEXT,
          legal_area_ids_json TEXT NOT NULL DEFAULT '[]',
          institution_ids_json TEXT NOT NULL DEFAULT '[]',
          quality_flags_json TEXT NOT NULL DEFAULT '[]',
          conditions_json TEXT NOT NULL DEFAULT '[]',
          exceptions_json TEXT NOT NULL DEFAULT '[]',
          filters_json TEXT NOT NULL DEFAULT '{}',
          conflict_slots_json TEXT NOT NULL DEFAULT '{}',
          assertion_json TEXT NOT NULL,
          FOREIGN KEY(doc_id) REFERENCES documents(doc_id)
        );

        CREATE TABLE IF NOT EXISTS assertion_legal_areas (
          assertion_uid TEXT NOT NULL,
          legal_area_id TEXT NOT NULL,
          PRIMARY KEY(assertion_uid, legal_area_id),
          FOREIGN KEY(assertion_uid) REFERENCES assertions(assertion_uid)
        );

        CREATE TABLE IF NOT EXISTS assertion_institutions (
          assertion_uid TEXT NOT NULL,
          institution_id TEXT NOT NULL,
          PRIMARY KEY(assertion_uid, institution_id),
          FOREIGN KEY(assertion_uid) REFERENCES assertions(assertion_uid)
        );

        CREATE TABLE IF NOT EXISTS assertion_quality_flags (
          assertion_uid TEXT NOT NULL,
          flag TEXT NOT NULL,
          PRIMARY KEY(assertion_uid, flag),
          FOREIGN KEY(assertion_uid) REFERENCES assertions(assertion_uid)
        );

        CREATE TABLE IF NOT EXISTS conflict_type_registry (
          type_id TEXT PRIMARY KEY,
          enum_name TEXT,
          category TEXT,
          is_legacy INTEGER NOT NULL DEFAULT 0,
          supported_by_suite INTEGER NOT NULL DEFAULT 0,
          examples_count INTEGER NOT NULL DEFAULT 0,
          row_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS evaluation_cases (
          case_id TEXT PRIMARY KEY,
          dataset TEXT NOT NULL,
          split TEXT NOT NULL,
          label TEXT,
          expected_conflict_type TEXT,
          expected_category TEXT,
          mutation TEXT,
          proposal_text TEXT,
          existing_text TEXT,
          gold_existing_assertion_id TEXT,
          row_json TEXT NOT NULL
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS assertions_fts USING fts5(
          assertion_uid UNINDEXED,
          assertion_id UNINDEXED,
          search_text,
          source_text,
          subject_text,
          object_text,
          tokenize = 'unicode61 remove_diacritics 2'
        );

        CREATE INDEX IF NOT EXISTS idx_assertions_doc_id ON assertions(doc_id);
        CREATE INDEX IF NOT EXISTS idx_assertions_assertion_id ON assertions(assertion_id);
        CREATE INDEX IF NOT EXISTS idx_assertions_norm_polarity ON assertions(norm_polarity);
        CREATE INDEX IF NOT EXISTS idx_assertions_action_type ON assertions(action_type);
        CREATE INDEX IF NOT EXISTS idx_assertions_hierarchy ON assertions(hierarchy_level);
        CREATE INDEX IF NOT EXISTS idx_assertions_status ON assertions(status);
        CREATE INDEX IF NOT EXISTS idx_assertions_valid_to ON assertions(valid_to);
        CREATE INDEX IF NOT EXISTS idx_assertions_procedure ON assertions(procedure_id);
        CREATE INDEX IF NOT EXISTS idx_assertions_territory ON assertions(territory_id);
        CREATE INDEX IF NOT EXISTS idx_assertion_legal_areas_area ON assertion_legal_areas(legal_area_id);
        CREATE INDEX IF NOT EXISTS idx_assertion_institutions_inst ON assertion_institutions(institution_id);
        CREATE INDEX IF NOT EXISTS idx_eval_dataset_split ON evaluation_cases(dataset, split);
        CREATE INDEX IF NOT EXISTS idx_eval_label ON evaluation_cases(label);
        CREATE INDEX IF NOT EXISTS idx_eval_expected_type ON evaluation_cases(expected_conflict_type);
        """
    )


def ensure_document(con: sqlite3.Connection, record: dict[str, Any]) -> None:
    filters = record.get("filters") or {}
    doc_id = compact(record.get("doc_id"))
    if not doc_id:
        return
    con.execute(
        """
        INSERT INTO documents (
          doc_id, title, source_path, phase6_file, hierarchy_level, status,
          valid_from, valid_to, legal_area_ids_json, assertion_count
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        ON CONFLICT(doc_id) DO UPDATE SET
          source_path = COALESCE(excluded.source_path, documents.source_path),
          phase6_file = COALESCE(excluded.phase6_file, documents.phase6_file),
          hierarchy_level = COALESCE(excluded.hierarchy_level, documents.hierarchy_level),
          status = COALESCE(excluded.status, documents.status),
          legal_area_ids_json = excluded.legal_area_ids_json
        """,
        (
            doc_id,
            doc_id,
            compact(record.get("source_path")),
            compact(record.get("phase6_file")),
            compact(filters.get("hierarchy_level")),
            compact(filters.get("status")),
            compact(filters.get("valid_from")),
            filters.get("valid_to"),
            dumps(list_values(filters.get("legal_area_ids"))),
        ),
    )


def assertion_uid(record: dict[str, Any], ordinal: int) -> str:
    return f"phase8:{ordinal:08d}:{compact(record.get('assertion_id'))}"


def insert_assertion(con: sqlite3.Connection, record: dict[str, Any], ordinal: int) -> None:
    filters = record.get("filters") or {}
    slots = record.get("conflict_slots") or {}
    provenance = record.get("provenance") or {}
    span = provenance.get("source_span") or {}
    legal_area_ids = list_values(filters.get("legal_area_ids"))
    institution_ids = list_values(filters.get("institution_ids"))
    flags = list_values(record.get("quality_flags"))
    assertion_id = compact(record.get("assertion_id"))
    uid = assertion_uid(record, ordinal)

    con.execute(
        """
        INSERT OR REPLACE INTO assertions (
          assertion_uid, assertion_id, doc_id, phase6_file, relative_file, source_path, article_num,
          paragraph_num, item_num, search_text, source_text, subject_text,
          subject_role_id, object_text, object_normalized, norm_polarity,
          action_type, modality, hierarchy_level, status, valid_from, valid_to,
          procedure_id, territory_id, confidence, source_span_start, source_span_end,
          source_span_page, legal_area_ids_json, institution_ids_json,
          quality_flags_json, conditions_json, exceptions_json, filters_json,
          conflict_slots_json, assertion_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid,
            assertion_id,
            compact(record.get("doc_id")),
            compact(record.get("phase6_file")),
            compact(record.get("relative_file")),
            compact(record.get("source_path")),
            compact(record.get("article_num")),
            compact(record.get("paragraph_num")),
            compact(record.get("item_num")),
            compact(record.get("search_text")),
            compact(provenance.get("source_text")),
            compact(slots.get("subject_text")),
            compact(slots.get("subject_role_id")),
            compact(slots.get("object_text")),
            compact(slots.get("object_normalized")),
            compact(filters.get("norm_polarity")),
            compact(filters.get("action_type")),
            compact(filters.get("modality")),
            compact(filters.get("hierarchy_level")),
            compact(filters.get("status")),
            compact(filters.get("valid_from")),
            filters.get("valid_to"),
            compact(filters.get("procedure_id")),
            compact(filters.get("territory_id")),
            record.get("confidence") if isinstance(record.get("confidence"), (int, float)) else None,
            span.get("char_start"),
            span.get("char_end"),
            None if span.get("page") is None else str(span.get("page")),
            dumps(legal_area_ids),
            dumps(institution_ids),
            dumps(flags),
            dumps(list_values(slots.get("conditions"))),
            dumps(list_values(slots.get("exceptions"))),
            dumps(filters),
            dumps(slots),
            dumps(record),
        ),
    )
    con.execute(
        "INSERT INTO assertions_fts(assertion_uid, assertion_id, search_text, source_text, subject_text, object_text) VALUES (?, ?, ?, ?, ?, ?)",
        (
            uid,
            assertion_id,
            compact(record.get("search_text")),
            compact(provenance.get("source_text")),
            compact(slots.get("subject_text")),
            compact(slots.get("object_text")),
        ),
    )
    con.executemany(
        "INSERT OR IGNORE INTO assertion_legal_areas(assertion_uid, legal_area_id) VALUES (?, ?)",
        [(uid, value) for value in legal_area_ids],
    )
    con.executemany(
        "INSERT OR IGNORE INTO assertion_institutions(assertion_uid, institution_id) VALUES (?, ?)",
        [(uid, value) for value in institution_ids],
    )
    con.executemany(
        "INSERT OR IGNORE INTO assertion_quality_flags(assertion_uid, flag) VALUES (?, ?)",
        [(uid, value) for value in flags],
    )


def load_assertions(con: sqlite3.Connection, path: Path) -> Counter[str]:
    stats: Counter[str] = Counter()
    for idx, record in enumerate(read_jsonl(path), 1):
        ensure_document(con, record)
        insert_assertion(con, record, idx)
        stats["assertions"] += 1
        if idx % 5000 == 0:
            con.commit()
            print(f"Loaded assertions {idx}")
    con.execute(
        """
        UPDATE documents
        SET assertion_count = (
          SELECT COUNT(*) FROM assertions WHERE assertions.doc_id = documents.doc_id
        )
        """
    )
    stats["documents"] = con.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    return stats


def load_conflict_registry(con: sqlite3.Connection, path: Path) -> Counter[str]:
    stats: Counter[str] = Counter()
    if not path.exists():
        return stats
    registry = read_json(path)
    for row in registry.values():
        con.execute(
            """
            INSERT OR REPLACE INTO conflict_type_registry (
              type_id, enum_name, category, is_legacy, supported_by_suite,
              examples_count, row_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                compact(row.get("type_id")),
                compact(row.get("enum_name")),
                compact(row.get("category")),
                1 if row.get("is_legacy") else 0,
                1 if row.get("supported_by_suite") else 0,
                int(row.get("examples_count") or 0),
                dumps(row),
            ),
        )
        stats["conflict_types"] += 1
    return stats


def load_conflict_type_cases(con: sqlite3.Connection, path: Path) -> Counter[str]:
    stats: Counter[str] = Counter()
    if not path.exists():
        return stats
    for row in read_jsonl(path):
        con.execute(
            """
            INSERT OR REPLACE INTO evaluation_cases (
              case_id, dataset, split, label, expected_conflict_type,
              expected_category, mutation, proposal_text, existing_text,
              gold_existing_assertion_id, row_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                compact(row.get("case_id")),
                "conflict_type_suite",
                "eval",
                compact(row.get("label")),
                compact(row.get("expected_conflict_type")),
                compact(row.get("expected_category")),
                "",
                compact(row.get("proposal_text")),
                compact(row.get("existing_text")),
                "",
                dumps(row),
            ),
        )
        stats["conflict_type_cases"] += 1
    return stats


def load_synthetic_cases(con: sqlite3.Connection, directory: Path) -> Counter[str]:
    stats: Counter[str] = Counter()
    for split in ("train", "dev", "test"):
        path = directory / f"{split}.jsonl"
        if not path.exists():
            continue
        for row in read_jsonl(path):
            proposal = row.get("proposal_assertion") or {}
            existing = row.get("existing_assertion") or {}
            retrieval_gold = row.get("retrieval_gold") or {}
            con.execute(
                """
                INSERT OR REPLACE INTO evaluation_cases (
                  case_id, dataset, split, label, expected_conflict_type,
                  expected_category, mutation, proposal_text, existing_text,
                  gold_existing_assertion_id, row_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    compact(row.get("case_id")),
                    "synthetic_assertion_pairs",
                    split,
                    compact(row.get("label")),
                    compact(row.get("conflict_type")),
                    "",
                    compact(row.get("mutation")),
                    compact(proposal.get("source_text")),
                    compact(existing.get("source_text")),
                    compact(retrieval_gold.get("must_retrieve_existing_assertion_id")),
                    dumps(row),
                ),
            )
            stats[f"synthetic_{split}"] += 1
            stats["synthetic_cases"] += 1
    return stats


def vacuum_analyze(con: sqlite3.Connection) -> None:
    con.execute("ANALYZE")
    con.commit()
    con.execute("PRAGMA optimize")


def write_report(path: Path, db_path: Path, stats: Counter[str], con: sqlite3.Connection) -> None:
    db_size = db_path.stat().st_size if db_path.exists() else 0
    counts = {
        "documents": con.execute("SELECT COUNT(*) FROM documents").fetchone()[0],
        "assertions": con.execute("SELECT COUNT(*) FROM assertions").fetchone()[0],
        "fts_rows": con.execute("SELECT COUNT(*) FROM assertions_fts").fetchone()[0],
        "legal_area_links": con.execute("SELECT COUNT(*) FROM assertion_legal_areas").fetchone()[0],
        "institution_links": con.execute("SELECT COUNT(*) FROM assertion_institutions").fetchone()[0],
        "conflict_types": con.execute("SELECT COUNT(*) FROM conflict_type_registry").fetchone()[0],
        "evaluation_cases": con.execute("SELECT COUNT(*) FROM evaluation_cases").fetchone()[0],
    }
    lines = [
        "# SQLite Load Report",
        "",
        f"- database: `{db_path.resolve()}`",
        f"- size_bytes: `{db_size}`",
        "",
        "## Counts",
        "",
        "| Table/Metric | Count |",
        "| --- | ---: |",
    ]
    for name, count in counts.items():
        lines.append(f"| {name} | {count} |")
    lines.extend(["", "## Load Stats", "", "| Metric | Count |", "| --- | ---: |"])
    for name, count in stats.most_common():
        lines.append(f"| {name} | {count} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    con = connect(args.db)
    if args.recreate:
        recreate_schema(con)
    else:
        create_schema(con)
    stats: Counter[str] = Counter()
    con.execute("DELETE FROM assertions_fts")
    if args.recreate:
        print(f"Recreated schema in {args.db}")
    stats.update(load_assertions(con, args.assertions_jsonl))
    con.commit()
    stats.update(load_conflict_registry(con, args.conflict_registry))
    stats.update(load_conflict_type_cases(con, args.conflict_cases))
    stats.update(load_synthetic_cases(con, args.synthetic_dir))
    con.commit()
    vacuum_analyze(con)
    con.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", ("sqlite_loader_version", "1"))
    con.commit()
    write_report(args.report, args.db, stats, con)
    print(f"Done. db={args.db}, assertions={stats['assertions']}, documents={stats['documents']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
