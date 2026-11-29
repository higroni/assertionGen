#!/usr/bin/env python3
"""Generate legal assertion JSON files from a recursive tree of .txt laws."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_SOURCE_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt")
DEFAULT_TARGET_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen")
DEFAULT_PROMPT_FILE = Path(__file__).with_name("prompt_assertions.txt")
DEFAULT_ENV_FILE = Path(__file__).with_name(".env")
DEFAULT_MODEL = "gpt-4.1-mini"
DEFAULT_API_URL = "https://api.openai.com/v1/responses"


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Recursively reads .txt files from a source tree and writes matching "
            ".json files to a target tree by calling the OpenAI API."
        )
    )
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCE_ROOT)
    parser.add_argument("--target-root", type=Path, default=DEFAULT_TARGET_ROOT)
    parser.add_argument("--prompt-file", type=Path, default=DEFAULT_PROMPT_FILE)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--api-url", default=os.getenv("OPENAI_API_URL", DEFAULT_API_URL))
    parser.add_argument("--api-key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument(
        "--top-prefix",
        action="append",
        default=[],
        help=(
            "Process only top-level source folders whose name starts with this number/prefix. "
            "Can be passed multiple times, e.g. --top-prefix 2 --top-prefix 3."
        ),
    )
    parser.add_argument("--overwrite", action="store_true", help="Regenerate existing .json files.")
    parser.add_argument("--limit", type=int, default=None, help="Process at most N files.")
    parser.add_argument("--dry-run", action="store_true", help="Print planned files without API calls.")
    parser.add_argument("--timeout", type=int, default=300, help="HTTP timeout in seconds.")
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--max-output-tokens", type=int, default=32000)
    return parser.parse_args()


def read_text(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp1250", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def load_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}

    values: dict[str, str] = {}
    for line in read_text(path).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def top_folder_matches(source_file: Path, source_root: Path, prefixes: list[str]) -> bool:
    if not prefixes:
        return True

    relative = source_file.relative_to(source_root)
    if not relative.parts:
        return False

    top_folder = relative.parts[0]
    for prefix in prefixes:
        normalized = prefix.strip()
        if not normalized:
            continue
        if top_folder == normalized or top_folder.startswith(f"{normalized} "):
            return True
    return False


def iter_source_files(source_root: Path, top_prefixes: list[str]) -> list[Path]:
    return sorted(
        p
        for p in source_root.rglob("*.txt")
        if p.is_file() and top_folder_matches(p, source_root, top_prefixes)
    )


def target_path_for(source_file: Path, source_root: Path, target_root: Path) -> Path:
    relative = source_file.relative_to(source_root)
    return target_root / relative.with_suffix(".json")


def infer_doc_id(source_file: Path, source_root: Path) -> str:
    relative = source_file.relative_to(source_root)
    top_folder = relative.parts[0] if len(relative.parts) > 1 else ""
    match = re.match(r"^\s*(\d+)", top_folder)
    if match:
        return f"{match.group(1)}_{source_file.stem}"
    return source_file.stem


def build_user_message(source_file: Path, source_root: Path, text: str) -> str:
    doc_id = infer_doc_id(source_file, source_root)
    source_path = str(source_file.relative_to(source_root.parent))
    return (
        f"ULAZ (doc_id: {doc_id}):\n"
        f"source_path: {source_path}\n\n"
        f"{text}\n\n"
        "Vrati isključivo validan JSON niz assertion objekata za ovaj dokument. "
        f"Za svaki assertion koristi doc_id tačno \"{doc_id}\" i source_path tačno \"{source_path}\"."
    )


def call_openai(
    *,
    api_key: str,
    api_url: str,
    model: str,
    prompt: str,
    user_message: str,
    timeout: int,
    max_output_tokens: int,
    response_schema: dict[str, Any] | None = None,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "input": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_message},
        ],
        "max_output_tokens": max_output_tokens,
    }
    if response_schema is not None:
        payload["store"] = False
        payload["text"] = {"format": {
            "type": "json_schema", "name": "mk_candidate_review", "strict": True, "schema": response_schema,
        }}

    request = urllib.request.Request(
        api_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {error_body[:1000]}") from exc

    data = json.loads(body)
    if isinstance(data.get("output_text"), str):
        return data["output_text"]

    chunks: list[str] = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if isinstance(text, str):
                chunks.append(text)
    if chunks:
        return "\n".join(chunks)

    raise RuntimeError(f"Could not find response text in API response: {body[:1000]}")


def parse_model_json(raw: str) -> Any:
    cleaned = raw.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start_candidates = [i for i in (cleaned.find("["), cleaned.find("{")) if i >= 0]
        end_candidates = [cleaned.rfind("]"), cleaned.rfind("}")]
        if not start_candidates or max(end_candidates) < 0:
            raise
        start = min(start_candidates)
        end = max(end_candidates)
        return json.loads(cleaned[start : end + 1])


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def acquire_lock(path: Path) -> int | None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = lock_path_for(path)
    try:
        return os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return None


def lock_path_for(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".lock")


def release_lock(path: Path, lock_fd: int | None) -> None:
    if lock_fd is not None:
        os.close(lock_fd)
    try:
        lock_path_for(path).unlink()
    except FileNotFoundError:
        pass


def generate_one(
    *,
    source_file: Path,
    source_root: Path,
    target_file: Path,
    prompt: str,
    args: argparse.Namespace,
) -> None:
    text = read_text(source_file)
    user_message = build_user_message(source_file, source_root, text)

    last_error: BaseException | None = None
    for attempt in range(1, args.max_retries + 1):
        try:
            raw = call_openai(
                api_key=args.api_key,
                api_url=args.api_url,
                model=args.model,
                prompt=prompt,
                user_message=user_message,
                timeout=args.timeout,
                max_output_tokens=args.max_output_tokens,
            )
            parsed = parse_model_json(raw)
            write_json(target_file, parsed)
            return
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
            last_error = exc
            wait_seconds = min(60, 2**attempt)
            print(
                f"  Attempt {attempt}/{args.max_retries} failed: {exc}",
                file=sys.stderr,
            )
            if attempt < args.max_retries:
                time.sleep(wait_seconds)

    raise RuntimeError(f"Failed after {args.max_retries} attempts: {last_error}") from last_error


def main() -> int:
    args = parse_args()
    env_values = load_env_file(args.env_file)
    args.api_key = args.api_key or env_values.get("OPENAI_API_KEY")
    args.model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
    args.api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url

    source_root = args.source_root.resolve()
    target_root = args.target_root.resolve()

    if not source_root.exists():
        print(f"Source root does not exist: {source_root}", file=sys.stderr)
        return 2
    if not args.prompt_file.exists():
        print(f"Prompt file does not exist: {args.prompt_file}", file=sys.stderr)
        return 2
    if not args.api_key and not args.dry_run:
        print("Set OPENAI_API_KEY or pass --api-key.", file=sys.stderr)
        return 2

    prompt = read_text(args.prompt_file)
    source_files = iter_source_files(source_root, args.top_prefix)
    attempted = 0
    processed = 0
    skipped = 0
    failed = 0

    for source_file in source_files:
        if args.limit is not None and attempted >= args.limit:
            break

        target_file = target_path_for(source_file, source_root, target_root)
        if target_file.exists() and not args.overwrite:
            skipped += 1
            continue
        lock_fd = acquire_lock(target_file)
        if lock_fd is None:
            skipped += 1
            continue

        print(f"{source_file} -> {target_file}", flush=True)
        attempted += 1
        try:
            if args.dry_run:
                processed += 1
                continue
            generate_one(
                source_file=source_file,
                source_root=source_root,
                target_file=target_file,
                prompt=prompt,
                args=args,
            )
            processed += 1
        except Exception as exc:
            failed += 1
            print(f"FAILED {source_file}: {exc}", file=sys.stderr)
        finally:
            release_lock(target_file, lock_fd)

    print(f"Done. attempted={attempted}, processed={processed}, skipped={skipped}, failed={failed}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
