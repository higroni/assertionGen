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
- tasks: `2`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 2 |
| auto_accepted | 2 |
| expected_candidate_conflict | 0 |
| expected_candidate_no_conflict | 2 |

## Verifier Metrics

| Metric | Value |
| --- | ---: |
| precision | 0.0 |
| recall | 0.0 |
| specificity | 100.0 |
| uncertain_rate | 0.0 |
| errors | 0 |

## Final Gate Metrics

| Metric | Value |
| --- | ---: |
| precision | 0.0 |
| recall | 0.0 |
| specificity | 100.0 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| different_institution | 1 | 0 |
| expired_existing | 1 | 0 |
