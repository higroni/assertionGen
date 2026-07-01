# Dataset build report: legal_conflicts_v1

Built at: `2026-07-01T18:12:30Z`
Output directory: `datasets\legal_conflicts_v1`

## Summary

- total rows: 1989
- label counts: `{"conflict": 989, "no_conflict": 1000}`
- source counts: `{"hneg_v1": 500, "pos_v2": 500, "pos_v3": 489, "realneg_v1": 500}`
- duplicates dropped: 11

## Splits

| split | rows | labels |
|---|---:|---|
| train | 1432 | `{"conflict": 712, "no_conflict": 720}` |
| dev | 159 | `{"conflict": 79, "no_conflict": 80}` |
| test | 398 | `{"conflict": 198, "no_conflict": 200}` |

## Sources

| source | input | reviewed kept | skipped | missing reviews |
|---|---:|---:|---:|---:|
| pos_v2 | 500 | 500 | 0 | 0 |
| pos_v3 | 500 | 500 | 0 | 0 |
| hneg_v1 | 500 | 500 | 0 | 0 |
| realneg_v1 | 500 | 500 | 0 | 0 |

## Locked gold

- documents: 7
- expected conflicts: 28
- copied to: `datasets\legal_conflicts_v1\final\locked_gold_test.json`
