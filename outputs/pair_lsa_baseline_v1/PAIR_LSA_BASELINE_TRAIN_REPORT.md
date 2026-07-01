# Pair LSA Baseline Train Report

- trained_at: `2026-07-01T18:27:04Z`
- model: `lsa_logreg`
- sklearn: `1.9.0`
- train rows: 1432
- dev rows: 159

## Model

- word components: 192
- char components: 192
- word max features: 90000
- char max features: 90000

## Thresholds Tuned On Dev

| threshold | mode | precision | recall | F1 | FP | FN | value |
|---|---|---:|---:|---:|---:|---:|---:|
| red | target_precision_met | 1.0000 | 0.2532 | 0.4040 | 0 | 59 | 0.83907224 |
| candidate | target_recall_met | 0.5846 | 0.9620 | 0.7273 | 54 | 3 | 0.25016907 |
| f1 |  | 0.6765 | 0.8734 | 0.7624 | 33 | 10 | 0.46813852 |

## Dev Metrics At Red Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 20 |
| FP | 0 |
| TN | 80 |
| FN | 59 |
| precision | 1.0000 |
| recall | 0.2532 |
| specificity | 1.0000 |
| F1 | 0.4040 |
| accuracy | 0.6289 |
| threshold | 0.83907224 |

## Dev Metrics At Candidate Threshold

| Metric | Value |
|---|---:|
| total | 159 |
| TP | 76 |
| FP | 54 |
| TN | 26 |
| FN | 3 |
| precision | 0.5846 |
| recall | 0.9620 |
| specificity | 0.3250 |
| F1 | 0.7273 |
| accuracy | 0.6415 |
| threshold | 0.25016907 |

