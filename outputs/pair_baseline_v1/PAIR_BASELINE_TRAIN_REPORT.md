# Pair Baseline Train Report

- trained_at: `2026-07-01T18:21:37Z`
- model: `tfidf_logreg`
- sklearn: `1.9.0`
- train rows: 1432
- dev rows: 159

## Thresholds Tuned On Dev

| threshold | mode | precision | recall | F1 | FP | FN | value |
|---|---|---:|---:|---:|---:|---:|---:|
| red | target_precision_met | 0.9655 | 0.3544 | 0.5185 | 1 | 51 | 0.67237222 |
| candidate | target_recall_met | 0.7170 | 0.9620 | 0.8216 | 30 | 3 | 0.36475905 |
| f1 |  | 0.7170 | 0.9620 | 0.8216 | 30 | 3 | 0.36576407 |

## Dev Metrics At Red Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 28 |
| FP | 1 |
| TN | 79 |
| FN | 51 |
| precision | 0.9655 |
| recall | 0.3544 |
| specificity | 0.9875 |
| F1 | 0.5185 |
| accuracy | 0.6730 |
| threshold | 0.67237222 |

## Dev Metrics At Candidate Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 76 |
| FP | 30 |
| TN | 50 |
| FN | 3 |
| precision | 0.7170 |
| recall | 0.9620 |
| specificity | 0.6250 |
| F1 | 0.8216 |
| accuracy | 0.7925 |
| threshold | 0.36475905 |

