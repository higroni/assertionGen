# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `test`
- execute: `True`
- top_k: `25`
- max_rule_rank: `1`
- sample_mode: `first`
- sample_seed: `42`
- min_final_applicability_score: `0.7`
- include_auto: `True`
- tasks: `39`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 39 |
| auto_accepted | 39 |
| expected_candidate_conflict | 35 |
| expected_candidate_no_conflict | 4 |

## Verifier Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 11.43 |
| specificity | 100.0 |
| uncertain_rate | 10.26 |
| errors | 0 |

## Final Gate Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 11.43 |
| specificity | 100.0 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| deadline_conflict | 20 | 18 |
| definition_changed | 17 | 17 |
| different_institution | 1 | 0 |
| expired_existing | 1 | 0 |
