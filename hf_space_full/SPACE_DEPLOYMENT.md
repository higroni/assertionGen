# Full Private Hugging Face Space Deployment

This folder contains the deployment template for a private Hugging Face Docker
Space that runs the same local AssertionGen pipeline and database.

## Recommended Shape

- Space SDK: Docker.
- App port: `7860`.
- Visibility: private.
- Hardware: start with CPU Upgrade; use a GPU only if pair scoring latency is too high.
- Database: include `legal_assertions.db` through Git LFS in the private Space repo, or mount it from a private dataset/bucket.
- BERTic pair model: keep it in a separate private model repo and set `PAIR_BERT_MODEL_REPO`; this keeps the Space repo below the 1 GB limit.
- Feedback persistence: for short demos, local `ui_analyses.db` is enough; for longer use, attach a Storage Bucket or periodically sync `ui_analyses.db` to a private dataset repo.

## Build The Deployable Folder

From the project root:

```powershell
python hf_space_full\build_space_bundle.py
```

The script creates:

```text
hf_space_full\_bundle\assertiongen-private-space
```

That generated folder is the root of the Hugging Face Space repository.

## Upload The External Pair Model

The Space expects the BERTic pair model in a private model repo:

```powershell
.\.venv_bert\Scripts\python.exe hf_space_full\upload_pair_bert_model.py --repo-id higroni/assertiongen-pair-bertic-evidence-v0.1
```

Set the Space secret `HF_TOKEN` so the private Space can download the private
model during startup.

## Push Manually

Inside the generated bundle:

```powershell
git init
git lfs install
git lfs track "*.db" "*.safetensors" "*.joblib" "*.pt" "*.bin"
git add .
git commit -m "Initial private AssertionGen Space"
git remote add origin https://huggingface.co/spaces/higroni/assertiongen-private-mvp
git push -u origin main
```

Create the Space as private before pushing, or create it from the Hugging Face UI
with Docker SDK and then push this bundle to it.

## Push With Python Helper

If `huggingface_hub` is installed and you are logged in:

```powershell
.\.venv_bert\Scripts\python.exe hf_space_full\upload_space_bundle.py --repo-id higroni/assertiongen-private-mvp
```

The helper creates or updates a private Docker Space and uploads the generated
bundle. Authentication must come from `huggingface-cli login` or `HF_TOKEN`;
tokens must not be written into files.

You can also run the helper from inside the generated bundle:

```powershell
python upload_space_bundle.py --repo-id higroni/assertiongen-private-mvp --bundle-dir .
```

## Secrets

Set these in the Space settings only if needed:

- `HF_TOKEN`: required when `PAIR_BERT_MODEL_REPO` is private.
- `PAIR_BERT_MODEL_REPO`: defaults to `higroni/assertiongen-pair-bertic-evidence-v0.1`.
- `OPENAI_API_KEY`: enables optional LLM analysis of candidates.
- `OPENAI_MODEL`: optional override, default comes from the code.
- `PAIR_STACK_SERVICE_URL`: optional; default is `http://127.0.0.1:8798`.

Never commit `.env` or API keys.

## Persistence Note

Hugging Face Docker Space runtime disk is not the right long-term store for
important feedback. Keep the Space private and add durable persistence before
production use.
