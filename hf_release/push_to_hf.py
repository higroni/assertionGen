#!/usr/bin/env python3
"""Stage and optionally upload the public Hugging Face release package."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from huggingface_hub import HfApi


ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
STAGING = ROOT / "_staging"

PUBLIC_DATASET = REPO_ROOT / "public_artifacts" / "serbian_legal_conflict_pairs_v0_1"
BERT_MODEL = REPO_ROOT / "outputs" / "pair_bertic_evidence_v0_1" / "model"
BERT_REPORT = REPO_ROOT / "outputs" / "pair_bertic_evidence_v0_1" / "PAIR_BERT_REPORT.md"
BERT_EVAL_JSON = REPO_ROOT / "outputs" / "pair_bertic_evidence_v0_1" / "bert_eval_report.json"
STACK_REPORT = REPO_ROOT / "outputs" / "pair_score_stack_v0_1" / "PAIR_SCORE_STACK_EVAL.md"
STACK_EVAL_JSON = REPO_ROOT / "outputs" / "pair_score_stack_v0_1" / "pair_score_stack_eval.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-repo", default="", help="Full HF model repo id. Defaults to <whoami>/serbian-legal-conflict-reranker-bertic-v0.1.")
    parser.add_argument("--dataset-repo", default="", help="Full HF dataset repo id. Defaults to <whoami>/serbian-legal-conflict-pairs-v0.1.")
    parser.add_argument("--token-env", default="HF_TOKEN", help="Environment variable containing the Hugging Face token.")
    parser.add_argument("--private", action="store_true", help="Create/update private repositories.")
    parser.add_argument("--dry-run", action="store_true", help="Only stage files and print the upload plan.")
    parser.add_argument("--clean", action=argparse.BooleanOptionalAction, default=True, help="Clean staging directory before staging.")
    return parser.parse_args()


def require_path(path: Path, label: str) -> None:
    if not path.exists():
        raise SystemExit(f"Missing {label}: {path}")


def safe_rmtree(path: Path) -> None:
    resolved = path.resolve()
    root = STAGING.resolve()
    if resolved != root and root not in resolved.parents:
        raise RuntimeError(f"Refusing to remove path outside staging: {path}")
    if path.exists():
        shutil.rmtree(path)


def copytree(src: Path, dst: Path) -> None:
    if dst.exists():
        safe_rmtree(dst)
    shutil.copytree(src, dst)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def stage_dataset() -> Path:
    require_path(PUBLIC_DATASET, "public dataset")
    target = STAGING / "dataset"
    copytree(PUBLIC_DATASET, target)
    shutil.copy2(ROOT / "dataset" / "README.md", target / "README.md")
    return target


def stage_model() -> Path:
    require_path(BERT_MODEL, "BERT model")
    target = STAGING / "model"
    copytree(BERT_MODEL, target)
    shutil.copy2(ROOT / "model" / "README.md", target / "README.md")
    shutil.copy2(ROOT / "model" / "inference_example.py", target / "inference_example.py")
    eval_dir = target / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    for path in (BERT_REPORT, BERT_EVAL_JSON, STACK_REPORT, STACK_EVAL_JSON):
        require_path(path, path.name)
        shutil.copy2(path, eval_dir / path.name)
    return target


def stage_release_manifest(model_repo: str, dataset_repo: str, *, private: bool) -> None:
    manifest = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    manifest["huggingface"] = {
        "model_repo": model_repo,
        "dataset_repo": dataset_repo,
        "private": private,
    }
    write_json(STAGING / "release_manifest.json", manifest)


def default_repo_ids(token: str, args: argparse.Namespace) -> tuple[str, str]:
    api = HfApi(token=token)
    namespace = str(api.whoami(token=token).get("name") or "").strip()
    if not namespace:
        raise SystemExit("Could not determine Hugging Face username from token.")
    model_repo = args.model_repo or f"{namespace}/serbian-legal-conflict-reranker-bertic-v0.1"
    dataset_repo = args.dataset_repo or f"{namespace}/serbian-legal-conflict-pairs-v0.1"
    return model_repo, dataset_repo


def dry_run_repo_ids(args: argparse.Namespace) -> tuple[str, str]:
    model_repo = args.model_repo or "YOUR_NAMESPACE/serbian-legal-conflict-reranker-bertic-v0.1"
    dataset_repo = args.dataset_repo or "YOUR_NAMESPACE/serbian-legal-conflict-pairs-v0.1"
    return model_repo, dataset_repo


def upload_folder(api: HfApi, *, token: str, repo_id: str, repo_type: str, folder: Path, private: bool) -> None:
    api.create_repo(repo_id=repo_id, repo_type=repo_type, private=private, exist_ok=True, token=token)
    api.upload_folder(
        repo_id=repo_id,
        repo_type=repo_type,
        folder_path=str(folder),
        commit_message="Release Serbian legal conflict v0.1",
        token=token,
    )


def main() -> int:
    args = parse_args()
    token = os.environ.get(args.token_env, "").strip()
    if not token and not args.dry_run:
        raise SystemExit(f"Set {args.token_env} before uploading. Do not write tokens into files.")

    for path, label in (
        (PUBLIC_DATASET, "public dataset"),
        (BERT_MODEL, "BERT model"),
        (ROOT / "dataset" / "README.md", "dataset card"),
        (ROOT / "model" / "README.md", "model card"),
    ):
        require_path(path, label)

    if args.clean and STAGING.exists():
        safe_rmtree(STAGING)
    STAGING.mkdir(parents=True, exist_ok=True)

    model_repo, dataset_repo = default_repo_ids(token, args) if token else dry_run_repo_ids(args)
    dataset_dir = stage_dataset()
    model_dir = stage_model()
    stage_release_manifest(model_repo, dataset_repo, private=bool(args.private))

    plan = {
        "model_repo": model_repo,
        "dataset_repo": dataset_repo,
        "private": bool(args.private),
        "dataset_dir": str(dataset_dir),
        "model_dir": str(model_dir),
    }
    print(json.dumps(plan, ensure_ascii=False, indent=2))

    if args.dry_run:
        print("Dry run only. No upload performed.")
        return 0

    api = HfApi(token=token)
    upload_folder(api, token=token, repo_id=dataset_repo, repo_type="dataset", folder=dataset_dir, private=args.private)
    upload_folder(api, token=token, repo_id=model_repo, repo_type="model", folder=model_dir, private=args.private)
    print("Upload complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
