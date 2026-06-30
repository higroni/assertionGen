#!/usr/bin/env python3
"""Prepare short annotation snippets from long proposal documents.

This is a local helper for human tuning batches. It reads .txt/.docx/text-PDF
documents with the same extraction/cleanup functions used by the UI, then writes
short .txt snippets grouped by articles. It does not call APIs and does not run
conflict analysis.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any

from ui_app import extract_upload_text, iter_article_sections, preprocess_text


DEFAULT_OUT_DIR = Path("annotation_snippets")
SUPPORTED_SUFFIXES = {".txt", ".docx", ".pdf"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Split long proposal documents into shorter UI annotation snippets.")
    parser.add_argument("inputs", nargs="+", type=Path, help="Input .txt/.docx/.pdf files or directories.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--articles-per-snippet", type=int, default=6)
    parser.add_argument("--overlap", type=int, default=0, help="Optional article overlap between snippets.")
    parser.add_argument("--max-snippet-chars", type=int, default=30000)
    parser.add_argument("--max-preamble-chars", type=int, default=2200)
    parser.add_argument("--max-snippets-per-source", type=int, default=0)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def slug(value: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-zČĆŽŠĐčćžšđ_-]+", "_", value.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned[:80] or "document"


def collect_inputs(inputs: list[Path]) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        if item.is_dir():
            files.extend(path for path in sorted(item.rglob("*")) if path.suffix.lower() in SUPPORTED_SUFFIXES)
        elif item.is_file():
            files.append(item)
        else:
            print(f"WARNING missing input: {item}")
    return files


def source_preamble(cleaned: str, first_article_text: str, max_chars: int) -> str:
    if not first_article_text:
        return ""
    index = cleaned.find(first_article_text)
    if index <= 0:
        return ""
    preamble = cleaned[:index].strip()
    if len(preamble) <= max_chars:
        return preamble
    return preamble[:max_chars].rstrip()


def strip_article_heading(article_text: str) -> str:
    return re.sub(r"(?im)^\s*(?:Član|Clan)\s+[0-9]+[a-zA-Z]?\s*\.?", "", article_text or "", count=1).strip()


def split_long_article(article_num: str, article_text: str, max_chars: int) -> list[tuple[str, str]]:
    if max_chars <= 0 or len(article_text) <= max_chars:
        return [(article_num, article_text)]
    body = strip_article_heading(article_text)
    if not body:
        return [(article_num, article_text)]
    raw_parts = re.split(r"(?=\s*(?:\d+\)|\([0-9]+\)|[–-]\s+))", body)
    if len(raw_parts) < 3:
        raw_parts = re.split(r"(?<=[.;])\s+(?=[A-ZČĆŽŠĐ0-9])", body)
    chunks: list[str] = []
    current = ""
    heading = f"Član {article_num}."
    budget = max(1000, max_chars - len(heading) - 4)
    for part in (item.strip() for item in raw_parts if item.strip()):
        if current and len(current) + len(part) + 1 > budget:
            chunks.append(current.strip())
            current = part
        else:
            current = f"{current} {part}".strip()
    if current:
        chunks.append(current.strip())
    if len(chunks) <= 1:
        chunks = [body[index : index + budget].strip() for index in range(0, len(body), budget)]
    return [(f"{article_num}_p{index}", f"{heading} {chunk}") for index, chunk in enumerate(chunks, 1) if chunk]


def expand_long_articles(articles: list[tuple[str, str]], max_chars: int) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for article_num, article_text in articles:
        out.extend(split_long_article(article_num, article_text, max_chars))
    return out


def chunk_articles(articles: list[tuple[str, str]], size: int, overlap: int, max_chars: int) -> list[list[tuple[str, str]]]:
    if not articles:
        return []
    size = max(1, size)
    overlap = max(0, min(overlap, size - 1))
    chunks = []
    current: list[tuple[str, str]] = []
    current_chars = 0
    for item in articles:
        item_chars = len(item[1])
        would_exceed_count = len(current) >= size
        would_exceed_chars = bool(current and max_chars > 0 and current_chars + item_chars > max_chars)
        if would_exceed_count or would_exceed_chars:
            chunks.append(current)
            current = current[-overlap:] if overlap else []
            current_chars = sum(len(text) for _, text in current)
        current.append(item)
        current_chars += item_chars
    if current:
        chunks.append(current)
    return chunks


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def process_source(path: Path, args: argparse.Namespace) -> dict[str, Any]:
    raw_text, upload_warnings = extract_upload_text(path.name, path.read_bytes())
    cleaned, prep = preprocess_text(raw_text)
    articles = iter_article_sections(cleaned)
    source_slug = slug(path.stem)
    target_dir = args.out_dir / source_slug
    if target_dir.exists() and any(target_dir.iterdir()) and not args.overwrite:
        raise RuntimeError(f"Output folder exists and is not empty: {target_dir}. Use --overwrite.")
    if target_dir.exists() and args.overwrite:
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    snippets = []
    if articles:
        preamble = source_preamble(cleaned, articles[0][1], args.max_preamble_chars)
        article_units = expand_long_articles(articles, args.max_snippet_chars)
        article_chunks = chunk_articles(article_units, args.articles_per_snippet, args.overlap, args.max_snippet_chars)
        if args.max_snippets_per_source > 0:
            article_chunks = article_chunks[: args.max_snippets_per_source]
        for index, chunk in enumerate(article_chunks, 1):
            first_article = chunk[0][0]
            last_article = chunk[-1][0]
            filename = f"{source_slug}_snippet_{index:03d}_clan_{slug(first_article)}-{slug(last_article)}.txt"
            out_path = target_dir / filename
            body_parts = [preamble] if preamble else []
            body_parts.extend(article_text for _, article_text in chunk)
            text = "\n\n".join(part for part in body_parts if part.strip()).strip() + "\n"
            out_path.write_text(text, encoding="utf-8")
            snippets.append(
                {
                    "path": str(out_path),
                    "article_start": first_article,
                    "article_end": last_article,
                    "article_count": len(chunk),
                    "chars": len(text),
                }
            )
    else:
        out_path = target_dir / f"{source_slug}_snippet_001_full_text.txt"
        out_path.write_text(cleaned + "\n", encoding="utf-8")
        snippets.append(
            {
                "path": str(out_path),
                "article_start": "",
                "article_end": "",
                "article_count": 0,
                "chars": len(cleaned),
            }
        )

    return {
        "source_path": str(path),
        "source_chars": len(cleaned),
        "source_article_count": len(articles),
        "transliterated": bool(prep.get("transliterated")),
        "warnings": list(prep.get("warnings") or []) + upload_warnings,
        "snippets": snippets,
    }


def write_manifest_md(path: Path, manifest: dict[str, Any]) -> None:
    lines = [
        "# Annotation Snippet Manifest",
        "",
        f"- out_dir: `{manifest['out_dir']}`",
        f"- sources: {len(manifest['sources'])}",
        f"- snippets: {manifest['snippet_count']}",
        "",
        "## Snippets",
        "",
        "| Source | Articles | Chars | Path |",
        "| --- | --- | ---: | --- |",
    ]
    for source in manifest["sources"]:
        source_name = Path(source["source_path"]).name
        for snippet in source["snippets"]:
            article_range = (
                f"{snippet['article_start']}-{snippet['article_end']}"
                if snippet.get("article_start") or snippet.get("article_end")
                else "full"
            )
            lines.append(f"| {source_name} | {article_range} | {snippet['chars']} | `{snippet['path']}` |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.articles_per_snippet < 1:
        raise SystemExit("--articles-per-snippet must be >= 1")
    sources = []
    for path in collect_inputs(args.inputs):
        try:
            source = process_source(path, args)
            sources.append(source)
            print(f"OK {path} -> {len(source['snippets'])} snippets")
        except Exception as exc:
            print(f"ERROR {path}: {exc}")
            sources.append({"source_path": str(path), "error": str(exc), "snippets": []})
    manifest = {
        "out_dir": str(args.out_dir),
        "articles_per_snippet": args.articles_per_snippet,
        "overlap": args.overlap,
        "sources": sources,
        "snippet_count": sum(len(source.get("snippets") or []) for source in sources),
    }
    write_json(args.out_dir / "manifest.json", manifest)
    write_manifest_md(args.out_dir / "MANIFEST.md", manifest)
    print(f"Wrote {args.out_dir / 'manifest.json'}")
    print(f"Wrote {args.out_dir / 'MANIFEST.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
