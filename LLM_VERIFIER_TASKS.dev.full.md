# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- execute: `False`
- top_k: `25`
- max_rule_rank: `5`
- include_auto: `False`
- tasks: `237`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 237 |
| auto_accepted | 0 |
| expected_candidate_conflict | 11 |
| expected_candidate_no_conflict | 226 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| competence_transfer | 45 | 2 |
| condition_removed | 21 | 1 |
| deadline_conflict | 14 | 2 |
| definition_changed | 23 | 1 |
| different_institution | 9 | 0 |
| different_procedure | 9 | 0 |
| different_territory | 3 | 0 |
| exception_removed | 15 | 1 |
| expired_existing | 17 | 0 |
| obligation_to_prohibition | 30 | 2 |
| permission_to_prohibition | 21 | 2 |
| prohibition_to_permission | 20 | 0 |
| sanction_changed | 10 | 0 |
