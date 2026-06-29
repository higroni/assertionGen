# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- execute: `False`
- top_k: `25`
- max_rule_rank: `5`
- sample_mode: `first`
- sample_seed: `42`
- min_final_applicability_score: `0.7`
- include_auto: `False`
- tasks: `198`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 198 |
| auto_accepted | 0 |
| expected_candidate_conflict | 0 |
| expected_candidate_no_conflict | 198 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| competence_transfer | 35 | 0 |
| condition_removed | 15 | 0 |
| deadline_conflict | 19 | 0 |
| definition_changed | 17 | 0 |
| different_institution | 4 | 0 |
| different_procedure | 4 | 0 |
| exception_removed | 9 | 0 |
| expired_existing | 13 | 0 |
| obligation_to_prohibition | 23 | 0 |
| permission_to_prohibition | 15 | 0 |
| prohibition_to_permission | 16 | 0 |
| sanction_changed | 28 | 0 |
