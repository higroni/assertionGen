#!/usr/bin/env python3
"""Start the full private Hugging Face Space deployment."""

from __future__ import annotations

import os
import sys
from pathlib import Path


PAIR_BERT_MODEL_DIR = Path("outputs/pair_bertic_evidence_v0_1/model")
PAIR_BERT_MODEL_REPO = os.getenv("PAIR_BERT_MODEL_REPO", "higroni/assertiongen-pair-bertic-evidence-v0.1")

REQUIRED_PATHS = [
    Path("ui_app.py"),
    Path("run_single_proposal_test.py"),
    Path("legal_assertions.db"),
    Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib"),
    Path("outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.metadata.json"),
    Path("outputs/pair_score_stack_v0_1/pair_score_stack_eval.json"),
]


def ensure_bert_model() -> None:
    required = [
        PAIR_BERT_MODEL_DIR / "config.json",
        PAIR_BERT_MODEL_DIR / "model.safetensors",
        PAIR_BERT_MODEL_DIR / "tokenizer.json",
    ]
    if all(path.exists() for path in required):
        return
    if not PAIR_BERT_MODEL_REPO:
        missing = ", ".join(str(path) for path in required if not path.exists())
        raise RuntimeError(f"Missing BERT pair model files and PAIR_BERT_MODEL_REPO is not set: {missing}")
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError("huggingface_hub is required to download the external BERT pair model") from exc

    PAIR_BERT_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading pair BERT model from {PAIR_BERT_MODEL_REPO}...", flush=True)
    snapshot_download(
        repo_id=PAIR_BERT_MODEL_REPO,
        repo_type="model",
        local_dir=str(PAIR_BERT_MODEL_DIR),
        local_dir_use_symlinks=False,
        token=os.getenv("HF_TOKEN"),
    )
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise RuntimeError(f"Downloaded model is incomplete. Missing: {', '.join(missing)}")


def main() -> int:
    missing = [str(path) for path in REQUIRED_PATHS if not path.exists()]
    if missing:
        print("HF Space deployment is incomplete. Missing files:", flush=True)
        for path in missing:
            print(f"- {path}", flush=True)
        return 2
    try:
        ensure_bert_model()
    except Exception as exc:
        print(f"Cannot prepare pair BERT model: {exc}", flush=True)
        return 3

    port = os.getenv("PORT") or "7860"
    host = os.getenv("HOST") or "0.0.0.0"
    os.environ.setdefault("PAIR_STACK_SERVICE_URL", "http://127.0.0.1:8798")

    argv = [
        sys.executable,
        "ui_app.py",
        "--host",
        host,
        "--port",
        port,
    ]
    print(f"Starting AssertionGen UI on http://{host}:{port}/", flush=True)
    os.execv(sys.executable, argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
