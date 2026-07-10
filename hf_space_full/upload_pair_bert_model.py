#!/usr/bin/env python3
"""Upload the private BERTic pair model used by the full Space."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_DIR = PROJECT_ROOT / "outputs" / "pair_bertic_evidence_v0_1" / "model"

MODEL_CARD = """---
language:
  - sr
  - sh
pipeline_tag: text-classification
library_name: transformers
tags:
  - legal-ai
  - serbian
  - conflict-detection
  - private
---

# AssertionGen Pair BERTic Evidence Model

Private model artifact for the AssertionGen MVP.

This model scores proposal/existing legal assertion pairs and is used only as
one component of the full conflict-detection pipeline. It is not a standalone
legal decision system and should remain private with the accompanying assertion
database and rule pipeline.
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload the private pair BERTic model.")
    parser.add_argument("--repo-id", default="higroni/assertiongen-pair-bertic-evidence-v0.1")
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    parser.add_argument("--public", action="store_true", help="Create/update as public. Default is private.")
    parser.add_argument("--commit-message", default="Upload private pair BERTic evidence model")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    model_dir = args.model_dir.resolve()
    required = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json"]
    missing = [name for name in required if not (model_dir / name).exists()]
    if missing:
        raise SystemExit(f"Model folder is incomplete: {model_dir}; missing {', '.join(missing)}")

    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise SystemExit("Install huggingface_hub first: python -m pip install huggingface_hub") from exc

    api = HfApi()
    api.create_repo(repo_id=args.repo_id, repo_type="model", private=not args.public, exist_ok=True)
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="model",
        folder_path=str(model_dir),
        commit_message=args.commit_message,
        ignore_patterns=["checkpoints/**", "__pycache__/**", "*.pyc"],
    )
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as handle:
        readme_path = Path(handle.name)
        handle.write(MODEL_CARD)
    try:
        api.upload_file(
            repo_id=args.repo_id,
            repo_type="model",
            path_or_fileobj=str(readme_path),
            path_in_repo="README.md",
            commit_message="Add private model card",
        )
    finally:
        readme_path.unlink(missing_ok=True)

    print(f"Uploaded pair BERTic model to https://huggingface.co/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
