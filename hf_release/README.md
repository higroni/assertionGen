# Hugging Face Release Package

This directory packages the public-facing Hugging Face assets for the Serbian
legal conflict detection project.

It is intentionally narrower than the full local system. The release focuses on
portfolio-safe, reproducible assets:

- `dataset/`: dataset card for the public-safe pair benchmark.
- `model/`: model card and inference example for the BERTic pair reranker.
- `stack/`: short report for the score-level stack used by the local UI runtime.
- `push_to_hf.py`: upload helper that reads the Hugging Face token from `HF_TOKEN`.
- `RELEASE_MANIFEST.json`: source paths and metrics included in this release.

Private/local assets are not part of this release:

- OpenAI or Hugging Face tokens.
- `.env` files.
- SQLite databases.
- the full assertion corpus.
- UI feedback database.
- internal rule-engine details beyond high-level methodology.
- local run logs and generated caches.

## Suggested Hugging Face Repositories

- Dataset: `serbian-legal-conflict-pairs-v0.1`
- Model: `serbian-legal-conflict-reranker-bertic-v0.1`

Use your Hugging Face namespace or organization as the prefix.

## Local Verification

```powershell
.\.venv_bert\Scripts\python.exe -m py_compile hf_release\push_to_hf.py hf_release\model\inference_example.py
```

## Upload

Do not put tokens in files. Set the token only in the current shell:

```powershell
$env:HF_TOKEN = "<your_huggingface_token>"
.\.venv_bert\Scripts\python.exe hf_release\push_to_hf.py --dry-run
.\.venv_bert\Scripts\python.exe hf_release\push_to_hf.py
```

The script stages generated upload folders under `hf_release/_staging/`, which is
gitignored.
