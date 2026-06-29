# Manual Gold Evaluation

- gold: `manual_gold_conflicts.json`

## Summary

| Metric | Value |
| --- | ---: |
| tp | 29 |
| fp | 4 |
| fn | 9 |
| precision | 0.8787878787878788 |
| recall | 0.7631578947368421 |

## Documents

| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 000084k | 7 | 7 | 7 | 0 | 0 | 1.0 | 1.0 |
| 000215k | 5 | 5 | 5 | 0 | 0 | 1.0 | 1.0 |
| 000218k | 3 | 3 | 3 | 0 | 0 | 1.0 | 1.0 |
| 000262k | 4 | 4 | 4 | 0 | 0 | 1.0 | 1.0 |
| 000332k | 8 | 6 | 6 | 0 | 2 | 1.0 | 0.75 |
| 000505k | 8 | 6 | 2 | 4 | 6 | 0.3333 | 0.25 |
| 000517k | 3 | 2 | 2 | 0 | 1 | 1.0 | 0.6667 |

## Details

### False Negatives `000332k`
- proposal article `17` -> `9_000332` article `17` type `material_norm_text_changed`
- proposal article `17` -> `9_000332` article `17` type `material_norm_text_changed`

### False Positives `000505k`
- proposal article `10` -> `9_000504` article `2a` type `material_norm_text_changed`
- proposal article `14` -> `9_000523` article `15` type `deadline_conflict`
- proposal article `15` -> `9_000523` article `16` type `material_norm_text_changed`
- proposal article `17` -> `9_000523` article `22` type `material_norm_text_changed`

### False Negatives `000505k`
- proposal article `13` -> `9_000505` article `13` type `material_norm_text_changed`
- proposal article `14` -> `9_000505` article `14` type `material_norm_text_changed`
- proposal article `7` -> `9_000505` article `7` type `material_norm_text_changed`
- proposal article `8` -> `9_000505` article `8` type `material_norm_text_changed`
- proposal article `8` -> `9_000505` article `8` type `material_norm_text_changed`
- proposal article `9` -> `9_000505` article `9` type `material_norm_text_changed`

### False Negatives `000517k`
- proposal article `4` -> `9_000517` article `4` type `material_norm_text_changed`
