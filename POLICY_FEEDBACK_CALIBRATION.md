# Policy Feedback Calibration

## Summary

- Analyses total: 10
- Feedback total: 34
- Feedback with snapshot: 10
- Overall positive rate: 91.18%
- Verdicts: `{'confirmed': 31, 'false_positive': 3}`

## By Bucket

| Bucket | Confirmed | False positive | Uncertain | Decided | Positive rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| candidates | 5 | 1 | 0 | 6 | 83.33% |
| conflicts | 1 | 0 | 0 | 1 | 100.0% |
| formal | 6 | 0 | 0 | 6 | 100.0% |
| substantive | 19 | 2 | 0 | 21 | 90.48% |

## Yellow Candidate Policy Groups

| Rule/type | Confirmed | False positive | Decided | Positive rate | Recommendation |
| --- | ---: | ---: | ---: | ---: | --- |
| `COMPETENCE_TRANSFER_001` | 2 | 0 | 2 | 100.0% | `needs_more_feedback` |
| `DEADLINE_CONFLICT_001` | 1 | 0 | 1 | 100.0% | `needs_more_feedback` |
| `MATERIAL_TEXT_CHANGED_001` | 2 | 1 | 3 | 66.67% | `needs_more_feedback` |

## Interpretation

- `candidate_for_auto_red_review`: enough confirmed feedback to inspect the rule for possible promotion to red.
- `candidate_for_stronger_rule`: promising, but still needs cautious review before changing final policy.
- `needs_more_feedback`: not enough decided human labels yet.
- `keep_yellow_or_tighten`: false positives exist; keep as candidate or tighten applicability.
