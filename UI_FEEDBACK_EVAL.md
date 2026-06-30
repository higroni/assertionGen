# UI Feedback Evaluation

## Summary

- DB: `ui_analyses.db`
- Analyses considered: 8
- Analyses with reports: 3
- Feedback total: 24
- Matched to report findings: 22
- Unmatched feedback: 2
- Missing reports: 5
- Red precision: 100.0%
- Yellow confirmation rate: 93.75%
- Formal confirmation rate: 100.0%
- Match scopes: {'visible': 15, 'raw_report': 7}

## By UI Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| candidates | 15 | 1 | 0 | 16 | 93.75% |
| conflicts | 3 | 0 | 0 | 3 | 100.0% |
| formal | 3 | 0 | 0 | 3 | 100.0% |

## By Type

| Type | Confirmed | False positive | Uncertain | Decided | Positive rate |
|---|---:|---:|---:|---:|---:|
| article_numbering_gap | 1 | 0 | 0 | 1 | 100.0% |
| changed_competent_institution | 6 | 0 | 0 | 6 | 100.0% |
| competence_transfer | 2 | 1 | 0 | 3 | 66.67% |
| deadline_conflict | 2 | 0 | 0 | 2 | 100.0% |
| material_norm_text_changed | 8 | 0 | 0 | 8 | 100.0% |
| missing_commencement_clause | 1 | 0 | 0 | 1 | 100.0% |
| missing_explanatory_statement | 1 | 0 | 0 | 1 | 100.0% |

## False Positives

- `f6c9549ef7bb` `NEEDS_VERIFIER_0008` candidates competence_transfer čl. 10 - nije isti legal domain

## Unmatched Feedback

- `f6c9549ef7bb` `NEEDS_VERIFIER_0019` confirmed
- `f6c9549ef7bb` `NEEDS_VERIFIER_0015` false_positive
