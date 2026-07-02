# UI Feedback Evaluation

## Summary

- DB: `ui_analyses.db`
- Analyses considered: 15
- Analyses with reports: 9
- Feedback total: 74
- Matched to report findings: 72
- Unmatched feedback: 2
- Feedback with pair model: 21
- Missing reports: 6
- Analysis versions: {'legacy-before-versioning': 10, 'ui-pipeline-2026-06-30.2': 1, 'ui-pipeline-2026-06-30.3': 2, 'ui-pipeline-2026-07-02.1': 1, 'ui-pipeline-2026-07-02.3': 1}
- Feedback by algorithm version: {'legacy-before-versioning': 34, 'ui-pipeline-2026-06-30.3': 14, 'ui-pipeline-2026-07-02.1': 16, 'ui-pipeline-2026-07-02.3': 10}
- Feedback by LLM enabled: {'false': 64, 'true': 10}
- Red precision: 68.42%
- Yellow confirmation rate: 66.67%
- Formal confirmation rate: 42.86%
- Match scopes: {'visible': 15, 'raw_report': 7, 'feedback_snapshot': 50}
- Human/LLM matrix: {'confirmed|not_run': 36, 'false_positive|not_run': 27, 'confirmed|conflict': 1, 'confirmed|no_conflict': 5, 'false_positive|no_conflict': 1, 'uncertain|not_run': 2}

## By UI Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| candidates | 20 | 10 | 0 | 30 | 66.67% |
| conflicts | 13 | 6 | 0 | 19 | 68.42% |
| formal | 9 | 12 | 2 | 21 | 42.86% |

## By Pair Model Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| below_candidate | 3 | 5 | 0 | 8 | 37.5% |
| missing | 24 | 4 | 0 | 28 | 85.71% |
| red_conflict | 6 | 7 | 0 | 13 | 46.15% |

## By Pair Model Score Range

| Score range | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| 0.520-0.700 | 5 | 2 | 0 | 7 | 71.43% |
| 0.700-0.850 | 4 | 4 | 0 | 8 | 50.0% |
| 0.850-0.900 | 0 | 1 | 0 | 1 | 0.0% |
| <0.476 | 0 | 5 | 0 | 5 | 0.0% |
| missing | 24 | 4 | 0 | 28 | 85.71% |

## By Type

| Type | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| article_header_missing_period | 0 | 1 | 0 | 1 | 0.0% |
| article_numbering_duplicate | 0 | 1 | 1 | 1 | 0.0% |
| article_numbering_gap | 2 | 0 | 1 | 2 | 100.0% |
| broad_classification_under_20_articles | 1 | 0 | 0 | 1 | 100.0% |
| changed_competent_institution | 7 | 0 | 0 | 7 | 100.0% |
| competence_transfer | 4 | 1 | 0 | 5 | 80.0% |
| deadline_conflict | 3 | 0 | 0 | 3 | 100.0% |
| early_commencement_requires_reasoning | 0 | 1 | 0 | 1 | 0.0% |
| effective_date_in_past | 0 | 8 | 0 | 8 | 0.0% |
| material_norm_text_changed | 19 | 15 | 0 | 34 | 55.88% |
| missing_commencement_clause | 2 | 0 | 0 | 2 | 100.0% |
| missing_explanatory_statement | 4 | 1 | 0 | 5 | 80.0% |

## False Positives

- `f6c9549ef7bb` `NEEDS_VERIFIER_0008` candidates competence_transfer čl. 10 - nije isti legal domain
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0010` candidates material_norm_text_changed čl. 5
- `6eba893ee9ba` `CONFLICT_0002` conflicts material_norm_text_changed
- `6eba893ee9ba` `NEEDS_VERIFIER_0001` candidates material_norm_text_changed
- `6eba893ee9ba` `FORMAL_0005` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0007` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0009` formal effective_date_in_past čl. 40
- `6eba893ee9ba` `FORMAL_0011` formal effective_date_in_past čl. 40
- `6eba893ee9ba` `FORMAL_0012` formal effective_date_in_past čl. 40
- `6eba893ee9ba` `FORMAL_0006` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0008` formal effective_date_in_past čl. 7
- `6eba893ee9ba` `FORMAL_0010` formal effective_date_in_past čl. 40
- `1c25fb45541d` `NEEDS_VERIFIER_0006` conflicts material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0007` conflicts material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0008` conflicts material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0014` conflicts material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0016` conflicts material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0009` candidates material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0015` candidates material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0004` candidates material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0013` candidates material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0017` candidates material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0029` candidates material_norm_text_changed
- `1c25fb45541d` `NEEDS_VERIFIER_0001` candidates material_norm_text_changed
- `1c25fb45541d` `FORMAL_0002` formal article_numbering_duplicate
- `1c25fb45541d` `FORMAL_0003` formal early_commencement_requires_reasoning
- `1c25fb45541d` `FORMAL_0004` formal missing_explanatory_statement
- `1c25fb45541d` `FORMAL_0001` formal article_header_missing_period čl. 3a

## LLM Rejected Human-Confirmed

- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0006` candidates material_norm_text_changed čl. 1 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0005` candidates competence_transfer čl. 10 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0004` candidates competence_transfer čl. 10 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0012` candidates material_norm_text_changed čl. 7 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0014` candidates deadline_conflict čl. 7 LLM `no_conflict`

## Unmatched Feedback

- `f6c9549ef7bb` `NEEDS_VERIFIER_0019` confirmed
- `f6c9549ef7bb` `NEEDS_VERIFIER_0015` false_positive
