#!/usr/bin/env python3
"""Upload the generated private Space bundle to Hugging Face.

Authentication is intentionally external: use `huggingface-cli login` or set
`HF_TOKEN` in the shell/Space environment. Never hard-code tokens in this file.
"""

from __future__ import annotations

import argparse
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
GENERATED_BUNDLE = SCRIPT_DIR / "_bundle" / "assertiongen-private-space"
DEFAULT_BUNDLE = GENERATED_BUNDLE if GENERATED_BUNDLE.exists() else SCRIPT_DIR


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload the private AssertionGen Space bundle.")
    parser.add_argument("--repo-id", required=True, help="Example: higroni/assertiongen-private-mvp")
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE)
    parser.add_argument("--public", action="store_true", help="Create/update as public. Default is private.")
    parser.add_argument("--commit-message", default="Deploy full private AssertionGen Space")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    bundle_dir = args.bundle_dir.resolve()
    if not bundle_dir.exists():
        raise SystemExit(f"Bundle folder does not exist: {bundle_dir}")
    if not (bundle_dir / "README.md").exists() or not (bundle_dir / "Dockerfile").exists():
        raise SystemExit(f"Folder does not look like a Space bundle: {bundle_dir}")

    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise SystemExit("Install huggingface_hub first: python -m pip install huggingface_hub") from exc

    api = HfApi()
    try:
        api.repo_info(repo_id=args.repo_id, repo_type="space")
    except Exception:
        api.create_repo(
            repo_id=args.repo_id,
            repo_type="space",
            space_sdk="docker",
            private=not args.public,
            exist_ok=True,
        )
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(bundle_dir),
        commit_message=args.commit_message,
        ignore_patterns=[
            "__pycache__/**",
            "*.pyc",
            "ui_runs/**",
            "ui_analyses.db-shm",
            "ui_analyses.db-wal",
            "*.log",
        ],
    )
    print(f"Uploaded {bundle_dir} to https://huggingface.co/spaces/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
