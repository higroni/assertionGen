#!/usr/bin/env python3
"""Create a deployable private Hugging Face Space bundle.

The generated folder is intentionally separate from the GitHub repository so the
private Space can include large/private artifacts without adding them to the
public project history.
"""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


SPACE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SPACE_DIR.parent
DEFAULT_OUT = SPACE_DIR / "_bundle" / "assertiongen-private-space"

TEMPLATE_FILES = [
    "README.md",
    "Dockerfile",
    "requirements.txt",
    "start_hf_space.py",
    "upload_space_bundle.py",
    ".gitattributes",
    ".gitignore",
    "SPACE_DEPLOYMENT.md",
]

CODE_FILES = [
    "ui_app.py",
    "run_single_proposal_test.py",
    "final_conflict_report.py",
    "llm_verifier.py",
    "generate_assertions.py",
    "rule_engine.py",
    "evaluate_sqlite_retrieval.py",
    "evaluate_applicability.py",
    "evaluate_rule_pipeline.py",
    "applicability_filter.py",
    "validate_assertions.py",
    "conflict_decision_policy.py",
    "pair_model_runtime.py",
    "pair_stack_service.py",
    "pair_sklearn_common.py",
    "prompt_assertions.txt",
    "normalization_dictionary.json",
    "ministries_dictionary.json",
]

ARTIFACT_FILES = [
    "legal_assertions.db",
    "outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib",
    "outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.metadata.json",
    "outputs/pair_score_stack_v0_1/pair_score_stack_eval.json",
]

BERT_MODEL_FILES = [
    "outputs/pair_bertic_evidence_v0_1/model/config.json",
    "outputs/pair_bertic_evidence_v0_1/model/model.safetensors",
    "outputs/pair_bertic_evidence_v0_1/model/tokenizer.json",
    "outputs/pair_bertic_evidence_v0_1/model/tokenizer_config.json",
    "outputs/pair_bertic_evidence_v0_1/model/training_args.bin",
]

OPTIONAL_FILES = [
    "TEHNICKI_OPIS_SISTEMA_END_TO_END.md",
    "STATUS_I_PLAN_2026-06-30.md",
    "MVP_AND_HF_PUBLICATION_PLAN.md",
    "UI_FEEDBACK_EVAL.md",
    "PAIR_MODEL_DOCUMENT_EVAL.md",
]

DIRECTORIES = [
    "phase4_approved_dictionaries",
    "phase4_dictionaries",
    "conflict_type_suite",
    "demo_documents",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the private HF Space bundle.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--include-ui-db", action="store_true", help="Seed the Space with the current local UI history DB.")
    parser.add_argument("--include-bert-model", action="store_true", help="Embed the BERT model in the Space repo. This usually exceeds the private Space 1 GB limit.")
    return parser.parse_args()


def assert_safe_output(path: Path) -> None:
    bundle_root = (SPACE_DIR / "_bundle").resolve()
    resolved = path.resolve()
    if bundle_root != resolved and bundle_root not in resolved.parents:
        raise SystemExit(f"Refusing to write outside bundle root: {resolved}")


def copy_file(src: Path, dst: Path, copied: list[dict[str, object]]) -> None:
    if not src.exists():
        raise FileNotFoundError(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    copied.append({"path": str(dst), "bytes": dst.stat().st_size})


def copy_many(paths: Iterable[str], out_dir: Path, copied: list[dict[str, object]], *, optional: bool = False) -> None:
    for rel in paths:
        src = PROJECT_ROOT / rel
        if optional and not src.exists():
            continue
        copy_file(src, out_dir / rel, copied)


def copy_tree(rel: str, out_dir: Path, copied: list[dict[str, object]]) -> None:
    src = PROJECT_ROOT / rel
    if not src.exists():
        return
    dst = out_dir / rel
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.log"))
    for file_path in dst.rglob("*"):
        if file_path.is_file():
            copied.append({"path": str(file_path.relative_to(out_dir)), "bytes": file_path.stat().st_size})


def main() -> int:
    args = parse_args()
    out_dir = args.out.resolve()
    assert_safe_output(out_dir)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    copied: list[dict[str, object]] = []
    for name in TEMPLATE_FILES:
        copy_file(SPACE_DIR / name, out_dir / name, copied)
    copy_many(CODE_FILES, out_dir, copied)
    copy_many(ARTIFACT_FILES, out_dir, copied)
    if args.include_bert_model:
        copy_many(BERT_MODEL_FILES, out_dir, copied)
    copy_many(OPTIONAL_FILES, out_dir, copied, optional=True)

    for rel in DIRECTORIES:
        copy_tree(rel, out_dir, copied)

    if args.include_ui_db and (PROJECT_ROOT / "ui_analyses.db").exists():
        copy_file(PROJECT_ROOT / "ui_analyses.db", out_dir / "ui_analyses.db", copied)

    manifest = {
        "built_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "project_root": str(PROJECT_ROOT),
        "out_dir": str(out_dir),
        "include_ui_db": bool(args.include_ui_db),
        "include_bert_model": bool(args.include_bert_model),
        "file_count": len(copied),
        "total_bytes": sum(int(item["bytes"]) for item in copied),
        "required_runtime": {
            "space_sdk": "docker",
            "app_port": 7860,
            "private": True,
            "large_files": "Git LFS required for .db, .safetensors, .joblib, .bin",
        },
        "files": sorted(copied, key=lambda item: str(item["path"])),
    }
    (out_dir / "SPACE_BUNDLE_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Built private HF Space bundle: {out_dir}")
    print(f"Files: {manifest['file_count']}; size: {manifest['total_bytes'] / (1024 * 1024):.1f} MB")
    print("Next: create a private Docker Space and push this folder with Git LFS.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
