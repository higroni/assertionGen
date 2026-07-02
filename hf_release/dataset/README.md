---
language:
- sr
- bs
- hr
- me
license: other
task_categories:
- text-classification
pretty_name: Serbian Legal Conflict Pair Benchmark
tags:
- serbian
- legal
- conflict-detection
- text-pair-classification
- human-in-the-loop
- synthetic-data
size_categories:
- 1K<n<10K
---

# Serbian Legal Conflict Pair Benchmark v0.1

This dataset is a public-safe benchmark for pair-level Serbian legal conflict
detection. Each row contains:

- a proposed legal norm snippet,
- an existing/reference legal norm snippet,
- a binary label: `conflict` or `no_conflict`,
- a broad public conflict family,
- limited evidence slots when available.

The dataset is intended for research, benchmarking and portfolio/demo use. It is
not legal advice and it is not a production legal review system by itself.

## Files

- `train.jsonl`
- `dev.jsonl`
- `test.jsonl`
- `manifest.json`
- `validation_report.json`
- `PUBLIC_DATASET_EXPORT_REPORT.md`

## Schema

| Field | Description |
| --- | --- |
| `pair_id` | Stable public identifier. |
| `proposal_text` | Candidate/proposed legal norm text. |
| `existing_text` | Existing/reference legal norm text. |
| `label` | `conflict` or `no_conflict`. |
| `conflict_family` | Broad public conflict family. |
| `conflict_type_public` | Coarse public conflict type. |
| `legal_area_public` | Broad legal area. |
| `label_source` | Public provenance class without internal paths. |
| `evidence_slots` | Limited slot-level differences when available. |

## Snapshot

- Total rows: 1,989
- Train rows: 1,432
- Dev rows: 159
- Test rows: 398
- Labels: 989 `conflict`, 1,000 `no_conflict`
- Critical validation issues: 0
- Warnings: 0

Label sources:

- `reviewed_silver_positive`: 989
- `reviewed_real_no_conflict`: 500
- `reviewed_silver_hard_negative`: 500

Conflict families:

- `definition`: 122
- `hierarchy`: 121
- `implementation_or_transition`: 58
- `interpretation`: 20
- `norm_substance`: 239
- `procedure`: 160
- `scope_or_role`: 122
- `temporal_scope`: 147
- `no_conflict`: 1,000

## Intended Use

The primary use case is training and evaluating a pair-level reranker or
classifier that helps distinguish likely legal conflicts from merely similar
legal text.

Recommended pipeline role:

1. Retrieval finds candidate existing norms.
2. Rule-based or structured features extract legal differences.
3. A pair model reranks or filters candidate pairs.
4. Human reviewers confirm or reject findings.

## Not Intended For

- Automated legal advice.
- Fully autonomous legislative review.
- Production claims of legal correctness without legal expert validation.
- Training a general-purpose legal LLM.

## Public/Private Boundary

The export intentionally excludes:

- local paths,
- API keys,
- prompts,
- full internal rule-engine heuristics,
- full assertion corpus identifiers,
- private UI feedback records.

## License Note

Publication terms should be reviewed before public release, especially because
some snippets may be derived from official legal texts and synthetic review
examples. For that reason this release is marked as `license: other` and should
be treated as a research-preview dataset.

## Citation

If you use this dataset, cite the accompanying project repository and model card.
