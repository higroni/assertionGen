# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- execute: `True`
- top_k: `25`
- max_rule_rank: `5`
- include_auto: `False`
- tasks: `3`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 3 |
| auto_accepted | 0 |
| expected_candidate_conflict | 0 |
| expected_candidate_no_conflict | 3 |

## Verifier Metrics

| Metric | Value |
| --- | ---: |
| precision | 0.0 |
| recall | 0.0 |
| specificity | 100.0 |
| uncertain_rate | 0.0 |
| errors | 0 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| prohibition_to_permission | 2 | 0 |
| sanction_changed | 1 | 0 |
