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
| gold_pair_accuracy | 98.89 |
| expected_same_case_rate | 66.67 |
| gold_pair_same_case_rate | 67.22 |
| gold_candidate_found_rate | 98.33 |
| gold_candidate_same_case_rate | 73.89 |
| avg_candidate_reduction_percent | 63.49 |
| avg_applicable_candidates | 9.13 |

## By Mutation

| Mutation | Total | Gold Pair Acc | Expected Same | Filter Same | Gold Found | Gold Candidate Same | Avg Applicable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 95.0 | 13.2 |
| condition_narrowed | 30 | 100.0 | 100.0 | 100.0 | 96.67 | 96.67 | 10.33 |
| condition_removed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 10.75 |
| deadline_conflict | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 95.0 | 13.55 |
| definition_changed | 20 | 95.0 | 100.0 | 95.0 | 100.0 | 95.0 | 11.55 |
| different_institution | 30 | 93.33 | 0.0 | 6.67 | 100.0 | 3.33 | 4.0 |
| different_procedure | 30 | 96.67 | 0.0 | 3.33 | 100.0 | 3.33 | 6.1 |
| different_territory | 30 | 100.0 | 0.0 | 0.0 | 90.0 | 0.0 | 1.37 |
| exception_added | 30 | 100.0 | 100.0 | 100.0 | 96.67 | 96.67 | 11.07 |
| exception_removed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 8.25 |
| expired_existing | 30 | 100.0 | 0.0 | 0.0 | 96.67 | 96.67 | 12.97 |
| obligation_to_prohibition | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 9.25 |
| permission_to_prohibition | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 7.85 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 11.15 |
| sanction_changed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 10.0 |

## Gold Pair Failures

- `SYNCASE_000566` `different_procedure` expected `False` got `True` blocking `[]`
- `SYNCASE_001808` `definition_changed` expected `True` got `False` blocking `[]`
- `SYNCASE_002031` `different_institution` expected `False` got `True` blocking `[]`
- `SYNCASE_002085` `different_institution` expected `False` got `True` blocking `[]`
