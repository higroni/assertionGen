# Manual Gold Evaluation

- gold: `manual_gold_conflicts.json`

## Summary

| Metric | Value |
| --- | ---: |
| tp | 27 |
| fp | 11 |
| fn | 0 |
| precision | 0.7105263157894737 |
| recall | 1.0 |

## Documents

| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 000084k | 2 | 7 | 2 | 5 | 0 | 0.2857 | 1.0 |
| 000215k | 5 | 5 | 5 | 0 | 0 | 1.0 | 1.0 |
| 000218k | 1 | 3 | 1 | 2 | 0 | 0.3333 | 1.0 |
| 000262k | 3 | 4 | 3 | 1 | 0 | 0.75 | 1.0 |
| 000332k | 5 | 8 | 5 | 3 | 0 | 0.625 | 1.0 |
| 000505k | 8 | 8 | 8 | 0 | 0 | 1.0 | 1.0 |
| 000517k | 3 | 3 | 3 | 0 | 0 | 1.0 | 1.0 |

## Details

### False Positives `000084k`
- proposal article `120` -> `8_000382` article `28` type `definition_changed`
- proposal article `2` -> `11_000084` article `10` type `changed_norm_subject`
- proposal article `002` -> `11_000077` article `11` type `material_norm_text_changed`
- proposal article `5` -> `11_000084` article `10` type `material_norm_text_changed`
- proposal article `2` -> `11_000084` article `10` type `material_norm_text_changed`

### False Positives `000218k`
- proposal article `1` -> `3_000218` article `1` type `definition_changed`
- proposal article `3` -> `3_000218` article `3` type `material_norm_text_changed`

### False Positives `000262k`
- proposal article `10` -> `2_000262` article `10` type `material_norm_text_changed`

### False Positives `000332k`
- proposal article `1` -> `9_000332` article `1` type `definition_changed`
- proposal article `5` -> `9_000332` article `5` type `material_norm_text_changed`
- proposal article `9` -> `9_000332` article `9` type `deadline_conflict`
