#!/usr/bin/env python3
"""Create Phase 6 corpus with source character spans.

The script copies Phase 5 JSON files to a Phase 6 tree and maps each
assertion's source_text back to the original .txt file. It keeps matching
deterministic: exact sequential matching first, whitespace-tolerant fallback
second, and explicit quality flags when no span can be found.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Any


DEFAULT_SOURCE_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt")
DEFAULT_INPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase5")
DEFAULT_OUTPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase6")
DEFAULT_REPORT_JSON = Path("phase6_source_span_report.json")
DEFAULT_REPORT_MD = Path("PHASE6_SOURCE_SPAN_REPORT.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Map Phase 5 source_text values to source .txt char spans.")
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCE_ROOT)
    parser.add_argument("--input-root", type=Path, default=DEFAULT_INPUT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def target_path(source_file: Path, input_root: Path, output_root: Path) -> Path:
    rel = source_file.relative_to(input_root)
    stem = rel.stem
    if stem.endswith("_phase5"):
        stem = stem[: -len("_phase5")]
    return output_root / rel.with_name(f"{stem}_phase6.json")


def source_path_for(assertion: dict[str, Any], phase_file: Path, input_root: Path, source_root: Path) -> Path:
    raw = assertion.get("source_path")
    if isinstance(raw, str) and raw.strip():
        candidate = Path(raw)
        parts = candidate.parts
        if parts and parts[0].lower() == source_root.name.lower():
            rooted = source_root.joinpath(*parts[1:])
            if rooted.exists():
                return rooted
        if candidate.is_absolute():
            if candidate.exists():
                return candidate
        direct = source_root / candidate
        if direct.exists():
            return direct
    rel = phase_file.relative_to(input_root)
    stem = rel.stem
    if stem.endswith("_phase5"):
        stem = stem[: -len("_phase5")]
    return source_root / rel.with_name(f"{stem}.txt")


def compact_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def build_ws_index(text: str) -> tuple[str, list[int]]:
    chars: list[str] = []
    positions: list[int] = []
    in_space = False
    for idx, ch in enumerate(text):
        if ch.isspace():
            if not in_space:
                chars.append(" ")
                positions.append(idx)
                in_space = True
            continue
        chars.append(ch)
        positions.append(idx)
        in_space = False
    return "".join(chars).strip(), positions


def whitespace_tolerant_find(source_text: str, needle: str, start_hint: int) -> tuple[int | None, int | None]:
    normalized_source, positions = build_ws_index(source_text)
    normalized_needle = compact_ws(needle)
    if not normalized_needle:
        return None, None
    normalized_start = 0
    if start_hint > 0 and positions:
        for idx, original_pos in enumerate(positions):
            if original_pos >= start_hint:
                normalized_start = idx
                break
    found = normalized_source.find(normalized_needle, normalized_start)
    if found < 0:
        found = normalized_source.find(normalized_needle)
    if found < 0 or found >= len(positions):
        return None, None
    end_norm = min(found + len(normalized_needle) - 1, len(positions) - 1)
    return positions[found], positions[end_norm] + 1


def find_span(source_text: str, needle: str, start_hint: int) -> tuple[int | None, int | None, str]:
    if not needle.strip():
        return None, None, "empty_source_text"
    found = source_text.find(needle, max(0, start_hint))
    if found < 0:
        found = source_text.find(needle)
    if found >= 0:
        return found, found + len(needle), "exact"
    start, end = whitespace_tolerant_find(source_text, needle, start_hint)
    if start is not None and end is not None:
        return start, end, "whitespace_tolerant"
    return None, None, "not_found"


def article_span(source_text: str, article_num: Any, start_hint: int) -> tuple[int | None, int | None]:
    if not isinstance(article_num, (str, int)):
        return None, None
    article = str(article_num).strip()
    if not article or not re.fullmatch(r"\d+[a-zA-Zа-яА-ЯčćžšđČĆŽŠĐ]*", article):
        return None, None
    marker = re.compile(rf"(?im)^\s*Član\s+{re.escape(article)}\s*\.?\s*$")
    matches = list(marker.finditer(source_text))
    if not matches:
        marker = re.compile(rf"(?im)^\s*Clan\s+{re.escape(article)}\s*\.?\s*$")
        matches = list(marker.finditer(source_text))
    if not matches:
        return None, None
    selected = matches[0]
    for match in matches:
        if match.start() >= start_hint:
            selected = match
            break
    next_marker = re.compile(r"(?im)^\s*(?:Član|Clan)\s+\d+[a-zA-Zа-яА-ЯčćžšđČĆŽŠĐ]*\s*\.?\s*$")
    end = len(source_text)
    for match in next_marker.finditer(source_text, selected.end()):
        end = match.start()
        break
    return selected.start(), end


def update_flags(assertion: dict[str, Any], add: str | None = None, remove: str | None = None) -> None:
    phase6 = assertion.get("phase6") if isinstance(assertion.get("phase6"), dict) else {}
    flags = set(phase6.get("quality_flags") or [])
    phase5 = assertion.get("phase5") if isinstance(assertion.get("phase5"), dict) else {}
    flags.update(phase5.get("quality_flags") or [])
    if remove:
        flags.discard(remove)
    if add:
        flags.add(add)
    phase6["quality_flags"] = sorted(flags)
    phase6["schema_version"] = "phase6_source_span_v1"
    assertion["phase6"] = phase6


def process_file(
    path: Path,
    args: argparse.Namespace,
    text_cache: dict[Path, str],
    cursors: dict[Path, int],
    stats: Counter[str],
    examples: dict[str, list[str]],
) -> None:
    out = target_path(path, args.input_root, args.output_root)
    if out.exists() and not args.overwrite:
        stats["files_skipped_existing"] += 1
        return
    data = read_json(path)
    if not isinstance(data, list):
        stats["files_non_list"] += 1
        return
    copied = deepcopy(data)
    for assertion in copied:
        if not isinstance(assertion, dict):
            stats["assertion_non_object"] += 1
            continue
        stats["assertions"] += 1
        src_path = source_path_for(assertion, path, args.input_root, args.source_root)
        if not src_path.exists():
            update_flags(assertion, "source_file_missing")
            stats["source_file_missing"] += 1
            add_example(examples, "source_file_missing", f"{path} -> {src_path}")
            continue
        source = text_cache.get(src_path)
        if source is None:
            source = read_text(src_path)
            text_cache[src_path] = source
        needle = assertion.get("source_text")
        if not isinstance(needle, str):
            update_flags(assertion, "source_text_missing")
            stats["source_text_missing"] += 1
            add_example(examples, "source_text_missing", str(path))
            continue
        start, end, method = find_span(source, needle, cursors[src_path])
        if start is None or end is None:
            start, end = article_span(source, assertion.get("article_num"), cursors[src_path])
            method = "article_fallback" if start is not None and end is not None else method
        if start is None or end is None:
            span = assertion.get("source_span") if isinstance(assertion.get("source_span"), dict) else {}
            span.update({"char_start": None, "char_end": None, "page": span.get("page")})
            assertion["source_span"] = span
            update_flags(assertion, "source_span_not_found")
            stats["source_span_not_found"] += 1
            add_example(examples, "source_span_not_found", f"{path} :: {needle[:160]}")
            continue
        span = assertion.get("source_span") if isinstance(assertion.get("source_span"), dict) else {}
        span.update({"char_start": start, "char_end": end, "page": span.get("page")})
        assertion["source_span"] = span
        cursors[src_path] = max(cursors[src_path], end)
        update_flags(assertion, "source_span_article_fallback" if method == "article_fallback" else None, "source_span_not_found")
        stats[f"matched:{method}"] += 1
        stats["source_span_found"] += 1
    write_json(out, copied)
    stats["files_written"] += 1


def add_example(examples: dict[str, list[str]], key: str, value: str, limit: int = 20) -> None:
    bucket = examples.setdefault(key, [])
    if len(bucket) < limit:
        bucket.append(value)


def pct(part: int, total: int) -> float:
    return round((part / total * 100.0), 4) if total else 0.0


def write_reports(stats: Counter[str], examples: dict[str, list[str]], args: argparse.Namespace) -> None:
    total = stats["assertions"]
    payload = {
        "source_root": str(args.source_root),
        "input_root": str(args.input_root),
        "output_root": str(args.output_root),
        "stats": dict(stats),
        "percentages": {
            "source_span_found": pct(stats["source_span_found"], total),
            "source_span_not_found": pct(stats["source_span_not_found"], total),
        },
        "examples": examples,
    }
    write_json(args.report_json, payload)
    lines = [
        "# Phase 6 Source Span Report",
        "",
        f"Input: `{args.input_root}`",
        f"Output: `{args.output_root}`",
        "",
        "## Percentages",
        "",
        "| Metric | Percent |",
        "| --- | ---: |",
        f"| source_span_found | {payload['percentages']['source_span_found']} |",
        f"| source_span_not_found | {payload['percentages']['source_span_not_found']} |",
        "",
        "## Counters",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for name, count in stats.most_common():
        lines.append(f"| {name} | {count} |")
    if examples:
        lines.extend(["", "## Examples", ""])
        for name, values in examples.items():
            lines.append(f"### {name}")
            for value in values[:10]:
                lines.append(f"- `{value}`")
            lines.append("")
    args.report_md.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    files = sorted(args.input_root.rglob("*_phase5.json"))
    if args.limit:
        files = files[: args.limit]
    stats: Counter[str] = Counter()
    stats["files_seen"] = len(files)
    examples: dict[str, list[str]] = {}
    text_cache: dict[Path, str] = {}
    cursors: dict[Path, int] = defaultdict(int)
    for idx, path in enumerate(files, 1):
        process_file(path, args, text_cache, cursors, stats, examples)
        if idx % 500 == 0:
            print(f"Processed {idx}/{len(files)}")
    write_reports(stats, examples, args)
    print(
        f"Done. files_seen={stats['files_seen']}, files_written={stats['files_written']}, "
        f"source_span_found={stats['source_span_found']}, source_span_not_found={stats['source_span_not_found']}"
    )


if __name__ == "__main__":
    main()
