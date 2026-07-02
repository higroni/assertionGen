# Pair BERT Cross-Encoder Report

- trained_at: `2026-07-02T05:53:19Z`
- base_model: `classla/bcms-bertic`
- output_dir: `outputs\pair_bertic_evidence_v0_1`
- dataset_dir: `public_artifacts\serbian_legal_conflict_pairs_v0_1`

## Dataset

- train rows: 1432
- dev rows: 159
- test rows: 398

## Thresholds Tuned On Dev

| threshold | mode | precision | recall | F1 | FP | FN | value |
|---|---|---:|---:|---:|---:|---:|---:|
| red | target_precision | 0.9726 | 0.8987 | 0.9342 | 2 | 8 | 0.92379886 |
| candidate | target_recall | 0.9059 | 0.9747 | 0.9390 | 8 | 2 | 0.45403713 |
| f1 | max_f1 | 0.8977 | 1.0000 | 0.9461 | 9 | 0 | 0.26645270 |

## Test Metrics

- `red`: precision=0.9474, recall=0.9091, f1=0.9278, fp=10, fn=18
- `candidate`: precision=0.9300, recall=0.9394, f1=0.9347, fp=14, fn=12
- `f1`: precision=0.9126, recall=0.9495, f1=0.9307, fp=18, fn=10
