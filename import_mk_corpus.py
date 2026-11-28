#!/usr/bin/env python3
"""Import the Lexifina MK corpus into the local SQLite search index."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import subprocess
import tarfile
import tempfile
from collections import Counter
from urllib.parse import quote

from load_assertions_to_sqlite import create_schema


SOURCE = Path("corpus_sources/north-macedonia-law")
DATABASE = Path("legal_assertions_mk.db")
SOURCE_URL = "https://github.com/lexifina/north-macedonia-law"
ARTICLE_HEADING = re.compile(r"^#{1,6}\s+Член\s+([\d]+(?:[‐‑–-]?[^\W\d_]+)?)", re.IGNORECASE)

CORPUS_SCHEMA = """
CREATE TABLE corpus_acts (
    act_id TEXT PRIMARY KEY REFERENCES documents(doc_id),
    kind TEXT NOT NULL,
    source_dir TEXT NOT NULL,
    official_url TEXT,
    source_metadata_json TEXT NOT NULL,
    versions_json TEXT NOT NULL
);
CREATE TABLE corpus_units (
    id INTEGER PRIMARY KEY,
    act_id TEXT NOT NULL REFERENCES corpus_acts(act_id),
    source_file TEXT NOT NULL UNIQUE,
    source_url TEXT NOT NULL,
    act_title TEXT NOT NULL,
    article_num TEXT,
    heading TEXT NOT NULL,
    markdown TEXT NOT NULL
);
CREATE INDEX idx_corpus_units_act ON corpus_units(act_id);
CREATE INDEX idx_corpus_acts_kind ON corpus_acts(kind);
CREATE VIRTUAL TABLE corpus_units_fts USING fts5(
    act_title, heading, markdown,
    content='corpus_units',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);
"""


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def insert_act(con: sqlite3.Connection, commit: str, act: dict, versions: list) -> None:
    act_id = act["slug"]
    act_path = PurePosixPath(act["path"])
    if act_path.is_absolute() or ".." in act_path.parts:
        raise ValueError(f"Invalid source path for {act_id}: {act_path}")

    act_url = f"{SOURCE_URL}/tree/{commit}/{quote(act_path.as_posix())}"
    con.execute(
        """
        INSERT INTO documents (doc_id, title, source_path, status, valid_from, valid_to)
        VALUES (?, ?, ?, ?, ?, NULL)
        """,
        (act_id, act["title"], act_url, act["status"], act.get("from") or None),
    )
    con.execute(
        """
        INSERT INTO corpus_acts
            (act_id, kind, source_dir, official_url, source_metadata_json, versions_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            act_id, act["kind"], act_path.as_posix(), act.get("portal"),
            json.dumps(act, ensure_ascii=False), json.dumps(versions, ensure_ascii=False),
        ),
    )


def insert_units(con: sqlite3.Connection, root: Path, commit: str, acts: dict[str, dict]) -> int:
    directories = sorted({path.partition("/")[0] for path in acts})
    counts: Counter[str] = Counter()
    # A single Git stream avoids opening each of the source files separately on Windows.
    with subprocess.Popen(
        ["git", "-C", str(root), "archive", "--format=tar", commit, "--", *directories],
        stdout=subprocess.PIPE,
    ) as archive:
        assert archive.stdout is not None
        with tarfile.open(fileobj=archive.stdout, mode="r|") as files:
            for file in files:
                if not file.isfile() or not file.name.endswith(".md"):
                    continue
                path = PurePosixPath(file.name)
                if path.name == "README.md":
                    continue
                act = next((acts[parent.as_posix()] for parent in path.parents if parent.as_posix() in acts), None)
                if act is None:
                    continue
                with files.extractfile(file) as source:
                    markdown = source.read().decode("utf-8")
                first_line = markdown.partition("\n")[0]
                heading = first_line.lstrip("#").strip() if first_line.startswith("#") else ""
                match = ARTICLE_HEADING.match(first_line)
                con.execute(
                    """
                    INSERT INTO corpus_units
                        (act_id, source_file, source_url, act_title, article_num, heading, markdown)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        act["slug"], file.name, f"{SOURCE_URL}/blob/{commit}/{quote(file.name)}",
                        act["title"], match.group(1) if match else None, heading, markdown,
                    ),
                )
                counts[act["slug"]] += 1
        archive.stdout.close()
        if archive.wait():
            raise RuntimeError(f"git archive failed for source commit {commit}")

    missing = [act["slug"] for act in acts.values() if not counts[act["slug"]]]
    if missing:
        raise ValueError(f"No source text for {len(missing)} acts: {', '.join(missing[:10])}")
    return sum(counts.values())


def build_database(root: Path, database: Path) -> dict:
    if database.exists():
        raise FileExistsError(f"Database already exists: {database}")
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"], text=True
    ).strip():
        raise ValueError("Source checkout contains changes to tracked files.")
    data = root / "data"
    catalog = read_json(data / "acts.json")
    if catalog["country"] != "MK":
        raise ValueError("Expected the MK corpus.")
    versions = {entry["slug"]: entry["versions"] for entry in read_json(data / "versions.json")["acts"]}
    source_as_of = read_json(data / "status.json").get("as_of")

    imported: Counter[str] = Counter()
    skipped = 0
    included: dict[str, dict] = {}
    with tempfile.TemporaryDirectory(dir=database.parent, prefix=".mk-import-") as temp_dir:
        staged = Path(temp_dir) / database.name
        with sqlite3.connect(staged, autocommit=False) as con:
            # The published file is built as a single transaction in a temporary directory.
            create_schema(con)
            con.executescript(CORPUS_SCHEMA)
            for act in catalog["acts"]:
                if act["status"].startswith("repealed"):
                    skipped += 1
                    continue
                insert_act(con, commit, act, versions[act["slug"]])
                included[act["path"]] = act
                imported[act["kind"]] += 1
            units = insert_units(con, root, commit, included)
            con.execute("INSERT INTO corpus_units_fts(corpus_units_fts) VALUES ('rebuild')")
            summary = {
                "jurisdiction": "MK",
                "source_commit": commit,
                "source_as_of": source_as_of,
                "acts": sum(imported.values()),
                "text_units": units,
                "skipped_repealed": skipped,
                "by_kind": dict(sorted(imported.items())),
            }
            con.executemany(
                "INSERT INTO meta (key, value) VALUES (?, ?)",
                [(key, json.dumps(value, ensure_ascii=False)) for key, value in summary.items()],
            )
        con.close()
        # Publish without overwriting any database that appeared during the import.
        os.link(staged, database)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--db", type=Path, default=DATABASE)
    args = parser.parse_args()
    print(json.dumps(build_database(args.source.resolve(), args.db.resolve()), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
