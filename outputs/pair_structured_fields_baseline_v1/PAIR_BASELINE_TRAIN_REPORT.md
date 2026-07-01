# Pair Baseline Train Report

- trained_at: `2026-07-01T18:39:43Z`
- model: `tfidf_structured_fields_logreg`
- sklearn: `1.9.0`
- train rows: 1432
- dev rows: 159

## Thresholds Tuned On Dev

| threshold | mode | precision | recall | F1 | FP | FN | value |
|---|---|---:|---:|---:|---:|---:|---:|
| red | target_precision_met | 0.9610 | 0.9367 | 0.9487 | 3 | 5 | 0.51993628 |
| candidate | target_recall_met | 0.9398 | 0.9873 | 0.9630 | 5 | 1 | 0.47636131 |
| f1 |  | 0.9398 | 0.9873 | 0.9630 | 5 | 1 | 0.47959100 |

## Dev Metrics At Red Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 74 |
| FP | 3 |
| TN | 77 |
| FN | 5 |
| precision | 0.9610 |
| recall | 0.9367 |
| specificity | 0.9625 |
| F1 | 0.9487 |
| accuracy | 0.9497 |
| threshold | 0.51993628 |

## Dev Metrics At Candidate Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 78 |
| FP | 5 |
| TN | 75 |
| FN | 1 |
| precision | 0.9398 |
| recall | 0.9873 |
| specificity | 0.9375 |
| F1 | 0.9630 |
| accuracy | 0.9623 |
| threshold | 0.47636131 |

