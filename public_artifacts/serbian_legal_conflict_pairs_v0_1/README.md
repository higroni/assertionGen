---
language:
- sr
license: other
task_categories:
- text-classification
pretty_name: Serbian Legal Conflict Pairs
---

# serbian_legal_conflict_pairs_v0_1

Public-safe benchmark for pair-level Serbian legal conflict detection.

Each row contains a proposed legal norm snippet, a reference norm snippet,
a binary label, broad public conflict family, and limited evidence slot data.
The dataset is intended for research, benchmarking and portfolio/demo use; it
is not legal advice and it is not a production-grade legal review system by itself.

## Files

- `train.jsonl`
- `dev.jsonl`
- `test.jsonl`
- `manifest.json`
- `validation_report.json`

## Public Schema

- `pair_id`: stable public identifier
- `proposal_text`: candidate/proposed norm text
- `existing_text`: existing/reference norm text
- `label`: `conflict` or `no_conflict`
- `conflict_family`: broad public family
- `conflict_type_public`: coarse public type
- `legal_area_public`: broad legal area
- `label_source`: provenance class without internal paths
- `evidence_slots`: limited slot-level differences when available

## Current Snapshot

- rows: 1989
- labels: `{"conflict": 989, "no_conflict": 1000}`
- families: `{"definition": 122, "hierarchy": 121, "implementation_or_transition": 58, "interpretation": 20, "no_conflict": 1000, "norm_substance": 239, "procedure": 160, "scope_or_role": 122, "temporal_scope": 147}`
- label sources: `{"reviewed_real_no_conflict": 500, "reviewed_silver_hard_negative": 500, "reviewed_silver_positive": 989}`
- critical validation issues: 0
- warnings: 0

## Public/Private Boundary

This export intentionally excludes local paths, API keys, prompts, full rule-engine
heuristics, full assertion corpus ids, and private UI feedback records.

## License Note

License/publication terms should be confirmed before uploading to Hugging Face,
especially because snippets may be derived from official legal texts and
synthetic review examples.

## Recommended Baselines

Start with `classla/bcms-bertic` as a compact BCMS cross-encoder over
`proposal_text [SEP] existing_text`. Compare it against a lightweight
TF-IDF/logistic-regression sanity baseline, then run a second pass with
`permitt/galton-modernbertic-large` if GPU/Hugging Face access is ready.
