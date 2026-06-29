# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- execute: `False`
- top_k: `25`
- max_rule_rank: `5`
- include_auto: `False`
- tasks: `20`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 20 |
| auto_accepted | 0 |
| expected_candidate_conflict | 2 |
| expected_candidate_no_conflict | 18 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| competence_transfer | 1 | 0 |
| deadline_conflict | 4 | 1 |
| different_territory | 1 | 0 |
| exception_removed | 4 | 0 |
| expired_existing | 3 | 0 |
| obligation_to_prohibition | 1 | 1 |
| prohibition_to_permission | 3 | 0 |
| sanction_changed | 3 | 0 |
