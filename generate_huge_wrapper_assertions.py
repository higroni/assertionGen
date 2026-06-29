#!/usr/bin/env python3
"""Generate assertions for huge documents by extracting the normative wrapper.

Some files contain a short Serbian legal act followed by a multi-megabyte
technical standard or annex. The regular generator cannot send the whole file in
one API call. This script extracts the wrapper before the annex marker and uses
the normal prompt/API path to produce the matching target JSON.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import generate_assertions as generator


ANNEX_MARKERS = (
    "MEĐUNARODNI STANDARDI I SAOPŠTENjA",
    "MEĐUNARODNI STANDARDI I SAOPŠTENJA",
    "MEĐUNARODNI STANDARDI REVIZIJE",
)


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate assertions from a huge document wrapper.")
    parser.add_argument("source_file", type=Path)
    parser.add_argument("--source-root", type=Path, default=generator.DEFAULT_SOURCE_ROOT)
    parser.add_argument("--target-root", type=Path, default=generator.DEFAULT_TARGET_ROOT)
    parser.add_argument("--prompt-file", type=Path, default=generator.DEFAULT_PROMPT_FILE)
    parser.add_argument("--env-file", type=Path, default=generator.DEFAULT_ENV_FILE)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", generator.DEFAULT_MODEL))
    parser.add_argument("--api-url", default=os.getenv("OPENAI_API_URL", generator.DEFAULT_API_URL))
    parser.add_argument("--api-key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--max-output-tokens", type=int, default=12000)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def wrapper_text(text: str) -> str:
    cut = len(text)
    upper = text.upper()
    for marker in ANNEX_MARKERS:
        idx = upper.find(marker)
        if idx >= 0:
            cut = min(cut, idx)
    wrapper = text[:cut].strip()
    if not wrapper:
        return text[:50000].strip()
    return (
        wrapper
        + "\n\n[NAPOMENA ZA EKSTRAKCIJU: ostatak dokumenta je obiman prevod/prilog međunarodnih "
        "standarda revizije. Za ovaj JSON izdvoj normativne assertion-e iz rešenja/akta iznad: "
        "ko donosi akt, šta se utvrđuje, od kada se primenjuje, šta se stavlja van snage, "
        "autorska prava i stupanje na snagu. Ne pokušavaj da rekonstruišeš ceo prilog.]"
    )


def main() -> int:
    args = parse_args()
    env_values = generator.load_env_file(args.env_file)
    api_key = args.api_key or env_values.get("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
    api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url
    if not api_key:
        print("Set OPENAI_API_KEY or pass --api-key.", file=sys.stderr)
        return 2

    source_root = args.source_root.resolve()
    source_file = args.source_file.resolve()
    target_file = generator.target_path_for(source_file, source_root, args.target_root.resolve())
    if target_file.exists() and not args.overwrite:
        print(f"Target exists: {target_file}")
        return 0

    text = wrapper_text(generator.read_text(source_file))
    prompt = generator.read_text(args.prompt_file)
    user_message = generator.build_user_message(source_file, source_root, text)
    raw = generator.call_openai(
        api_key=api_key,
        api_url=api_url,
        model=model,
        prompt=prompt,
        user_message=user_message,
        timeout=args.timeout,
        max_output_tokens=args.max_output_tokens,
    )
    parsed = generator.parse_model_json(raw)
    if not isinstance(parsed, list):
        raise RuntimeError("Model did not return a JSON array.")
    generator.write_json(target_file, parsed)
    print(f"{source_file} -> {target_file} assertions={len(parsed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
