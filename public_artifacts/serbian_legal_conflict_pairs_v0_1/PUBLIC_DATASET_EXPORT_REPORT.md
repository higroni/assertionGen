# Public Dataset Export Report

- dataset_id: `serbian_legal_conflict_pairs_v0_1`
- exported_at: `2026-07-02T05:40:52Z`
- source_dataset_dir: `datasets\legal_conflicts_v1`
- out_dir: `public_artifacts\serbian_legal_conflict_pairs_v0_1`

## Summary

- rows: 1989
- labels: `{"conflict": 989, "no_conflict": 1000}`
- families: `{"definition": 122, "hierarchy": 121, "implementation_or_transition": 58, "interpretation": 20, "no_conflict": 1000, "norm_substance": 239, "procedure": 160, "scope_or_role": 122, "temporal_scope": 147}`
- label sources: `{"reviewed_real_no_conflict": 500, "reviewed_silver_hard_negative": 500, "reviewed_silver_positive": 989}`
- critical issues: 0
- warnings: 0

## Splits

| split | rows | labels |
|---|---:|---|
| train | 1432 | `{"conflict": 712, "no_conflict": 720}` |
| dev | 159 | `{"conflict": 79, "no_conflict": 80}` |
| test | 398 | `{"conflict": 198, "no_conflict": 200}` |
