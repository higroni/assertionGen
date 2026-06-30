# UI Feedback Evaluation

## Summary

- DB: `ui_analyses.db`
- Analyses considered: 10
- Analyses with reports: 5
- Feedback total: 34
- Matched to report findings: 32
- Unmatched feedback: 2
- Missing reports: 5
- Analysis versions: {'legacy-before-versioning': 10}
- Feedback by algorithm version: {'legacy-before-versioning': 34}
- Feedback by LLM enabled: {'false': 24, 'true': 10}
- Red precision: 100.0%
- Yellow confirmation rate: 90.91%
- Formal confirmation rate: 100.0%
- Match scopes: {'visible': 15, 'raw_report': 7, 'feedback_snapshot': 10}
- Human/LLM matrix: {'confirmed|not_run': 24, 'false_positive|not_run': 1, 'confirmed|conflict': 1, 'confirmed|no_conflict': 5, 'false_positive|no_conflict': 1}

## By UI Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| candidates | 20 | 2 | 0 | 22 | 90.91% |
| conflicts | 4 | 0 | 0 | 4 | 100.0% |
| formal | 6 | 0 | 0 | 6 | 100.0% |

## By Type

| Type | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| article_numbering_gap | 2 | 0 | 0 | 2 | 100.0% |
| changed_competent_institution | 7 | 0 | 0 | 7 | 100.0% |
| competence_transfer | 4 | 1 | 0 | 5 | 80.0% |
| deadline_conflict | 3 | 0 | 0 | 3 | 100.0% |
| material_norm_text_changed | 10 | 1 | 0 | 11 | 90.91% |
| missing_commencement_clause | 2 | 0 | 0 | 2 | 100.0% |
| missing_explanatory_statement | 2 | 0 | 0 | 2 | 100.0% |

## False Positives

- `f6c9549ef7bb` `NEEDS_VERIFIER_0008` candidates competence_transfer čl. 10 - nije isti legal domain
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0010` candidates material_norm_text_changed čl. 5

## LLM Rejected Human-Confirmed

- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0006` candidates material_norm_text_changed čl. 1 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0005` candidates competence_transfer čl. 10 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0004` candidates competence_transfer čl. 10 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0012` candidates material_norm_text_changed čl. 7 LLM `no_conflict`
- `566ce7ebeeb5` `NO_FINAL_CONFLICT_0014` candidates deadline_conflict čl. 7 LLM `no_conflict`

## Unmatched Feedback

- `f6c9549ef7bb` `NEEDS_VERIFIER_0019` confirmed
- `f6c9549ef7bb` `NEEDS_VERIFIER_0015` false_positive
