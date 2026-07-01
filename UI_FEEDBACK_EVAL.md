# UI Feedback Evaluation

## Summary

- DB: `ui_analyses.db`
- Analyses considered: 13
- Analyses with reports: 7
- Feedback total: 48
- Matched to report findings: 46
- Unmatched feedback: 2
- Feedback with pair model: 0
- Missing reports: 6
- Analysis versions: {'legacy-before-versioning': 10, 'ui-pipeline-2026-06-30.2': 1, 'ui-pipeline-2026-06-30.3': 2}
- Feedback by algorithm version: {'legacy-before-versioning': 34, 'ui-pipeline-2026-06-30.3': 14}
- Feedback by LLM enabled: {'false': 38, 'true': 10}
- Red precision: 80.0%
- Yellow confirmation rate: 86.96%
- Formal confirmation rate: 50.0%
- Match scopes: {'visible': 15, 'raw_report': 7, 'feedback_snapshot': 24}
- Human/LLM matrix: {'confirmed|not_run': 26, 'false_positive|not_run': 11, 'confirmed|conflict': 1, 'confirmed|no_conflict': 5, 'false_positive|no_conflict': 1, 'uncertain|not_run': 2}

## By UI Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| candidates | 20 | 3 | 0 | 23 | 86.96% |
| conflicts | 4 | 1 | 0 | 5 | 80.0% |
| formal | 8 | 8 | 2 | 16 | 50.0% |

## By Pair Model Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| missing | 24 | 4 | 0 | 28 | 85.71% |

## By Pair Model Score Range

| Score range | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| missing | 24 | 4 | 0 | 28 | 85.71% |

## By Type

| Type | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| article_numbering_duplicate | 0 | 0 | 1 | 0 | n/a% |
| article_numbering_gap | 2 | 0 | 1 | 2 | 100.0% |
| broad_classification_under_20_articles | 1 | 0 | 0 | 1 | 100.0% |
| changed_competent_institution | 7 | 0 | 0 | 7 | 100.0% |
| competence_transfer | 4 | 1 | 0 | 5 | 80.0% |
| deadline_conflict | 3 | 0 | 0 | 3 | 100.0% |
| effective_date_in_past | 0 | 8 | 0 | 8 | 0.0% |
| material_norm_text_changed | 10 | 3 | 0 | 13 | 76.92% |
| missing_commencement_clause | 2 | 0 | 0 | 2 | 100.0% |
| missing_explanatory_statement | 3 | 0 | 0 | 3 | 100.0% |

## False Positives

- `f6c9549ef7bb` `NEEDS_VERIFIER_0008` candidates competence_transfer čl. 10 - nije isti legal domain
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0010` candidates material_norm_text_changed čl. 5
- `6eba893ee9ba` `CONFLICT_0002` conflicts material_norm_text_changed čl. 
- `6eba893ee9ba` `NEEDS_VERIFIER_0001` candidates material_norm_text_changed čl. 
- `6eba893ee9ba` `FORMAL_0005` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0007` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0009` formal effective_date_in_past čl. 40
- `6eba893ee9ba` `FORMAL_0011` formal effective_date_in_past čl. 40
- `6eba893ee9ba` `FORMAL_0012` formal effective_date_in_past čl. 40
- `6eba893ee9ba` `FORMAL_0006` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0008` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0010` formal effective_date_in_past čl. 40

## LLM Rejected Human-Confirmed

- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0006` candidates material_norm_text_changed čl. 1 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0005` candidates competence_transfer čl. 10 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0004` candidates competence_transfer čl. 10 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0012` candidates material_norm_text_changed čl. 7 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0014` candidates deadline_conflict čl. 7 LLM `no_conflict`

## Unmatched Feedback

- `f6c9549ef7bb` `NEEDS_VERIFIER_0019` confirmed
- `f6c9549ef7bb` `NEEDS_VERIFIER_0015` false_positive
