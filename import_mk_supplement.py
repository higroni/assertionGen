"""Add verified supplemental MK statute texts to an existing SQLite corpus."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
SUPPORTED_STATUS = {"in force", "amended, not consolidated"}
ARTICLE = re.compile(r"[0-9]+[а-яѓќѕјљњџ]?")


def apply_supplement(database, bundle, backup):
    raw = bundle.read_bytes()
    fingerprint = hashlib.sha256(raw).hexdigest()
    acts = json.loads(raw)
    uri = database.resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True, timeout=30)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        meta = dict(connection.execute("SELECT key, value FROM meta"))
        if json.loads(meta.get("jurisdiction", "null")) != "MK":
            raise ValueError("Expected an existing Macedonian corpus")
        previous = json.loads(meta.get("source_supplement", "null"))
        if previous == fingerprint:
            return fingerprint
        if previous is not None:
            raise ValueError("A different supplement is already present")
        if backup:
            with backup.open("xb"):
                pass
            with closing(sqlite3.connect(backup)) as destination:
                connection.backup(destination)

        with connection:
            connection.execute("BEGIN IMMEDIATE")
            for act in acts:
                insert_act(connection, act)
            connection.execute(
                """INSERT INTO corpus_units_fts(rowid, act_title, heading, markdown)
                SELECT id, act_title, heading, markdown FROM corpus_units
                WHERE source_file LIKE 'supplement/%'"""
            )
            connection.execute("INSERT INTO corpus_units_fts(corpus_units_fts, rank) VALUES ('integrity-check', 1)")
            count = sum(len(act["articles"]) for act in acts)
            metadata = {
                "source_supplement": fingerprint,
                "acts": json.loads(meta["acts"]) + len(acts),
                "text_units": json.loads(meta["text_units"]) + count,
                "by_kind": dict(json.loads(meta["by_kind"]),
                                zakon=json.loads(meta["by_kind"]).get("zakon", 0) + len(acts)),
            }
            connection.executemany(
                "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
                ((key, json.dumps(value, ensure_ascii=False)) for key, value in metadata.items()),
            )
    return fingerprint


def insert_act(connection, act):
    act_id, title = act["act_id"], act["title"]
    source = act["source_url"]
    if act["status"] not in SUPPORTED_STATUS or not act["articles"]:
        raise ValueError(f"Unsupported status or empty act: {act_id}")
    connection.execute(
        "INSERT INTO documents(doc_id, title, source_path, status, valid_from) VALUES (?, ?, ?, ?, ?)",
        (act_id, title, source, act["status"], act["valid_from"]),
    )
    metadata = {key: value for key, value in act.items() if key != "articles"}
    connection.execute(
        """INSERT INTO corpus_acts(act_id, kind, source_dir, official_url, source_metadata_json, versions_json)
        VALUES (?, 'zakon', ?, ?, ?, ?)""",
        (act_id, f"supplement/{act_id}", act["official_url"], json.dumps(metadata, ensure_ascii=False),
         json.dumps([{"version": act["version"], "source_url": source}], ensure_ascii=False)),
    )
    seen = set()
    for article in act["articles"]:
        number, page, body = article["article"], article["page"], article["text"]
        if not ARTICLE.fullmatch(number) or number in seen or page < 1 or not body.strip():
            raise ValueError(f"Invalid or duplicate article: {act_id} / {number}")
        seen.add(number)
        heading = f"Член {number}"
        connection.execute(
            """INSERT INTO corpus_units(act_id, source_file, source_url, act_title, article_num, heading, markdown)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (act_id, f"supplement/{act_id}/art-{number}", f"{source}#page={page}", title, number,
             heading, f"# {heading}\n\n{body}"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "legal_assertions_mk.db")
    parser.add_argument("--bundle", type=Path, default=ROOT / "data/mk_supplement/acts.json")
    parser.add_argument("--backup", type=Path)
    args = parser.parse_args()
    print(apply_supplement(args.db, args.bundle, args.backup))
