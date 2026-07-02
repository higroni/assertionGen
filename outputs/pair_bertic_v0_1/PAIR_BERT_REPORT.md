# Pair BERT Cross-Encoder Report

- trained_at: `2026-07-02T05:50:33Z`
- base_model: `classla/bcms-bertic`
- output_dir: `outputs\pair_bertic_v0_1`
- dataset_dir: `public_artifacts\serbian_legal_conflict_pairs_v0_1`

## Dataset

- train rows: 1432
- dev rows: 159
- test rows: 398

## Thresholds Tuned On Dev

| threshold | mode | precision | recall | F1 | FP | FN | value |
|---|---|---:|---:|---:|---:|---:|---:|
| red | target_precision | 0.9815 | 0.6709 | 0.7970 | 1 | 26 | 0.97409195 |
| candidate | target_recall | 0.7525 | 0.9620 | 0.8444 | 25 | 3 | 0.01815951 |
| f1 | max_f1 | 0.9296 | 0.8354 | 0.8800 | 5 | 13 | 0.61572349 |

## Test Metrics

- `red`: precision=0.9846, recall=0.6465, f1=0.7805, fp=2, fn=70
- `candidate`: precision=0.7866, recall=0.9495, f1=0.8604, fp=51, fn=10
- `f1`: precision=0.9344, recall=0.8636, f1=0.8976, fp=12, fn=27
