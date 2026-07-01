# Manual Gold Evaluation

- gold: `manual_gold_conflicts.json`

## Summary

| Metric | Value |
| --- | ---: |
| tp | 27 |
| fp | 0 |
| fn | 1 |
| precision | 1.0 |
| recall | 0.9642857142857143 |

## Documents

| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 000084k | 2 | 2 | 2 | 0 | 0 | 1.0 | 1.0 |
| 000215k | 5 | 4 | 4 | 0 | 1 | 1.0 | 0.8 |
| 000218k | 2 | 2 | 2 | 0 | 0 | 1.0 | 1.0 |
| 000262k | 3 | 3 | 3 | 0 | 0 | 1.0 | 1.0 |
| 000332k | 5 | 5 | 5 | 0 | 0 | 1.0 | 1.0 |
| 000505k | 8 | 8 | 8 | 0 | 0 | 1.0 | 1.0 |
| 000517k | 3 | 3 | 3 | 0 | 0 | 1.0 | 1.0 |

## Details

### False Negatives `000215k`
- proposal article `14` -> `10_000215` article `14` type `sanction_changed`
