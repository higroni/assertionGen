# Phase 9 Evaluation Datasets

## Dataset 1: Conflict Type Suite

Location: `conflict_type_suite`

Source: `D:\POSAO\OllamaProjects\GROOVE.AI\complete_conflict_test_suite_improved.json` and `modules/conflict_detector/conflict_types.py`.

Purpose:
- evaluates conflict type classification across the full taxonomy;
- contains `131` registry types;
- contains `126` covered examples;
- leaves `5` generic legacy types unsupported by examples.

Files:
- `conflict_type_registry.json`
- `conflict_type_eval_cases.jsonl`
- `conflict_type_openai_training.jsonl`
- `BASELINE_EVAL_REPORT.md`

Current baseline:
- exact type accuracy: `11.11%`
- category accuracy: `45.24%`

This is a deliberately weak keyword baseline. RAG/LLM verifier should beat it substantially.

## Dataset 2: Synthetic Assertion Pair Dataset

Location: `synthetic_dataset_v1`

Source: local Phase6 corpus with source spans.

Purpose:
- evaluates candidate retrieval recall;
- evaluates applicability filter false positives;
- evaluates first rule-engine behavior before LLM verification.

Files:
- `all_cases.jsonl`
- `train.jsonl`
- `dev.jsonl`
- `test.jsonl`
- `synthetic_dataset_manifest.json`
- `SYNTHETIC_DATASET_REPORT.md`

Current size:
- total cases: `2400`
- conflict: `1200`
- no_conflict: `1200`
- train/dev/test split: `1677 / 360 / 363`

Positive mutation families:
- permission to prohibition;
- prohibition to permission;
- obligation to prohibition;
- deadline conflict;
- competence transfer;
- exception removed;
- condition removed;
- definition changed;
- sanction changed.

Negative/adversarial families:
- different territory;
- different procedure;
- different institution;
- exception added;
- condition narrowed;
- expired existing.

## How To Use Next

1. Build a retrieval evaluator over `synthetic_dataset_v1/dev.jsonl`.
2. Query Phase8 index with `proposal_assertion`.
3. Check whether `retrieval_gold.must_retrieve_existing_assertion_id` appears in top-k.
4. Measure recall@10, recall@25, recall@50.
5. Run `applicability_filter.py` on retrieved pairs and measure whether negative/adversarial cases are blocked before conflict rules.
6. Add first rule engine for high-precision conflict families.
7. Evaluate conflict precision on `synthetic_dataset_v1/test.jsonl`.
8. Use `conflict_type_suite/conflict_type_eval_cases.jsonl` only after a candidate pair is already considered a likely conflict, to classify the exact conflict type.
