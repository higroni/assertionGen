# Applicability Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- dataset: `synthetic_assertion_pairs`
- split: `test`
- top_k: `25`
- as_of_date: `2026-06-28`
- cases: `363`

## Metrics

| Metric | Value |
| --- | ---: |
| gold_pair_accuracy | 98.35 |
| expected_same_case_rate | 66.94 |
| gold_pair_same_case_rate | 67.49 |
| gold_candidate_found_rate | 97.8 |
| gold_candidate_same_case_rate | 74.38 |
| avg_candidate_reduction_percent | 64.67 |
| avg_applicable_candidates | 8.83 |

## By Mutation

| Mutation | Total | Gold Pair Acc | Expected Same | Filter Same | Gold Found | Gold Candidate Same | Avg Applicable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 9.15 |
| condition_narrowed | 30 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 12.93 |
| condition_removed | 20 | 95.0 | 100.0 | 95.0 | 100.0 | 90.0 | 9.9 |
| deadline_conflict | 20 | 100.0 | 100.0 | 100.0 | 95.0 | 95.0 | 8.1 |
| definition_changed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 95.0 | 12.85 |
| different_institution | 30 | 86.67 | 0.0 | 13.33 | 96.67 | 13.33 | 6.53 |
| different_procedure | 30 | 100.0 | 0.0 | 0.0 | 100.0 | 0.0 | 5.87 |
| different_territory | 30 | 100.0 | 0.0 | 0.0 | 83.33 | 0.0 | 3.67 |
| exception_added | 30 | 96.67 | 100.0 | 96.67 | 96.67 | 93.33 | 11.13 |
| exception_removed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 95.0 | 10.85 |
| expired_existing | 30 | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 9.4 |
| obligation_to_prohibition | 21 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 10.57 |
| permission_to_prohibition | 21 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 7.24 |
| prohibition_to_permission | 21 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 6.9 |
| sanction_changed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 9.2 |

## Gold Pair Failures

- `SYNCASE_000327` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_000417` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_000952` `condition_removed` expected `True` got `False` blocking `[]`
- `SYNCASE_001182` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_001212` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_001333` `exception_added` expected `True` got `False` blocking `[]`
