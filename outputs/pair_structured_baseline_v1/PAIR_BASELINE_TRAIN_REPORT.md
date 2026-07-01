# Pair Baseline Train Report

- trained_at: `2026-07-01T18:29:07Z`
- model: `tfidf_slots_logreg`
- sklearn: `1.9.0`
- train rows: 1432
- dev rows: 159

## Thresholds Tuned On Dev

| threshold | mode | precision | recall | F1 | FP | FN | value |
|---|---|---:|---:|---:|---:|---:|---:|
| red | target_precision_met | 0.9643 | 0.6835 | 0.8000 | 2 | 25 | 0.63568079 |
| candidate | target_recall_met | 0.8085 | 0.9620 | 0.8786 | 18 | 3 | 0.47200430 |
| f1 |  | 0.8721 | 0.9494 | 0.9091 | 11 | 4 | 0.50650908 |

## Dev Metrics At Red Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 54 |
| FP | 2 |
| TN | 78 |
| FN | 25 |
| precision | 0.9643 |
| recall | 0.6835 |
| specificity | 0.9750 |
| F1 | 0.8000 |
| accuracy | 0.8302 |
| threshold | 0.63568079 |

## Dev Metrics At Candidate Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 76 |
| FP | 18 |
| TN | 62 |
| FN | 3 |
| precision | 0.8085 |
| recall | 0.9620 |
| specificity | 0.7750 |
| F1 | 0.8786 |
| accuracy | 0.8679 |
| threshold | 0.47200430 |

