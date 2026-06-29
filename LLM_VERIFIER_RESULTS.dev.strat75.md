# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- execute: `True`
- top_k: `25`
- max_rule_rank: `5`
- sample_mode: `stratified`
- sample_seed: `20260628`
- include_auto: `False`
- tasks: `75`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 75 |
| auto_accepted | 0 |
| expected_candidate_conflict | 14 |
| expected_candidate_no_conflict | 61 |

## Verifier Metrics

| Metric | Value |
| --- | ---: |
| precision | 66.67 |
| recall | 57.14 |
| specificity | 92.86 |
| uncertain_rate | 8.0 |
| errors | 0 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| competence_transfer | 7 | 2 |
| condition_removed | 6 | 1 |
| deadline_conflict | 10 | 5 |
| definition_changed | 6 | 1 |
| different_institution | 5 | 0 |
| different_procedure | 5 | 0 |
| different_territory | 4 | 0 |
| exception_removed | 6 | 1 |
| expired_existing | 5 | 0 |
| obligation_to_prohibition | 7 | 2 |
| permission_to_prohibition | 6 | 2 |
| prohibition_to_permission | 4 | 0 |
| sanction_changed | 4 | 0 |
