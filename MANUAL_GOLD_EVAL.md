# Manual Gold Evaluation

- gold: `manual_gold_conflicts.json`

## Summary

| Metric | Value |
| --- | ---: |
| tp | 36 |
| fp | 9 |
| fn | 2 |
| precision | 0.8 |
| recall | 0.9473684210526315 |

## Documents

| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 000084k | 7 | 9 | 6 | 3 | 1 | 0.6667 | 0.8571 |
| 000215k | 5 | 4 | 4 | 0 | 1 | 1.0 | 0.8 |
| 000218k | 3 | 6 | 3 | 3 | 0 | 0.5 | 1.0 |
| 000262k | 4 | 7 | 4 | 3 | 0 | 0.5714 | 1.0 |
| 000332k | 8 | 8 | 8 | 0 | 0 | 1.0 | 1.0 |
| 000505k | 8 | 8 | 8 | 0 | 0 | 1.0 | 1.0 |
| 000517k | 3 | 3 | 3 | 0 | 0 | 1.0 | 1.0 |

## Details

### False Positives `000084k`
- proposal article `10` -> `11_000084` article `10` type `material_norm_text_changed`
- proposal article `120` -> `11_000084` article `6` type `material_norm_text_changed`
- proposal article `3` -> `11_000084` article `1` type `material_norm_text_changed`

### False Negatives `000084k`
- proposal article `12` -> `11_000084` article `1` type `material_norm_text_changed`

### False Negatives `000215k`
- proposal article `11` -> `10_000215` article `11` type `changed_norm_subject`

### False Positives `000218k`
- proposal article `10` -> `3_000218` article `10` type `material_norm_text_changed`
- proposal article `37` -> `3_000218` article `37` type `material_norm_text_changed`
- proposal article `6` -> `3_000218` article `6` type `changed_norm_subject`

### False Positives `000262k`
- proposal article `11` -> `2_000262` article `11` type `deadline_conflict`
- proposal article `2` -> `2_000262` article `12` type `material_norm_text_changed`
- proposal article `2` -> `2_000262` article `14` type `material_norm_text_changed`
