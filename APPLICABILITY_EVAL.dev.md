# Applicability Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- dataset: `synthetic_assertion_pairs`
- split: `dev`
- top_k: `25`
- as_of_date: `2026-06-28`
- cases: `360`

## Metrics

| Metric | Value |
| --- | ---: |
| gold_pair_accuracy | 81.39 |
| expected_same_case_rate | 66.67 |
| gold_pair_same_case_rate | 84.72 |
| gold_candidate_found_rate | 98.33 |
| gold_candidate_same_case_rate | 90.83 |
| avg_candidate_reduction_percent | 59.52 |
| avg_applicable_candidates | 10.12 |

## By Mutation

| Mutation | Total | Gold Pair Acc | Expected Same | Filter Same | Gold Found | Gold Candidate Same | Avg Applicable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 95.0 | 13.2 |
| condition_narrowed | 30 | 100.0 | 100.0 | 100.0 | 96.67 | 96.67 | 10.33 |
| condition_removed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 10.75 |
| deadline_conflict | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 95.0 | 13.55 |
| definition_changed | 20 | 95.0 | 100.0 | 95.0 | 100.0 | 95.0 | 11.55 |
| different_institution | 30 | 36.67 | 0.0 | 63.33 | 96.67 | 60.0 | 8.27 |
| different_procedure | 30 | 20.0 | 0.0 | 80.0 | 100.0 | 76.67 | 9.33 |
| different_territory | 30 | 23.33 | 0.0 | 76.67 | 93.33 | 73.33 | 5.77 |
| exception_added | 30 | 100.0 | 100.0 | 100.0 | 96.67 | 96.67 | 11.07 |
| exception_removed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 8.25 |
| expired_existing | 30 | 100.0 | 0.0 | 0.0 | 96.67 | 96.67 | 12.97 |
| obligation_to_prohibition | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 9.25 |
| permission_to_prohibition | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 7.85 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 11.15 |
| sanction_changed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 10.0 |

## Gold Pair Failures

- `SYNCASE_000100` `different_territory` expected `False` got `True` blocking `[]`
- `SYNCASE_000131` `different_procedure` expected `False` got `True` blocking `[]`
- `SYNCASE_000192` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_000205` `different_territory` expected `False` got `True` blocking `[]`
- `SYNCASE_000237` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_000311` `different_procedure` expected `False` got `True` blocking `[]`
- `SYNCASE_000355` `different_territory` expected `False` got `True` blocking `[]`
- `SYNCASE_000416` `different_procedure` expected `False` got `True` blocking `[]`
- `SYNCASE_000447` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_000566` `different_procedure` expected `False` got `True` blocking `[]`
- `SYNCASE_000596` `different_procedure` expected `False` got `True` blocking `[]`
- `SYNCASE_000627` `different_institution` expected `False` got `True` blocking `[]`
