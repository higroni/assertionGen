# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `test`
- execute: `False`
- top_k: `25`
- max_rule_rank: `5`
- sample_mode: `first`
- sample_seed: `42`
- min_final_applicability_score: `0.7`
- include_auto: `False`
- tasks: `259`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 259 |
| auto_accepted | 0 |
| expected_candidate_conflict | 3 |
| expected_candidate_no_conflict | 256 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| competence_transfer | 26 | 0 |
| condition_narrowed | 2 | 0 |
| condition_removed | 25 | 0 |
| deadline_conflict | 30 | 0 |
| definition_changed | 22 | 1 |
| different_institution | 3 | 0 |
| different_procedure | 11 | 0 |
| different_territory | 2 | 0 |
| exception_added | 1 | 0 |
| exception_removed | 22 | 1 |
| expired_existing | 16 | 0 |
| obligation_to_prohibition | 36 | 0 |
| permission_to_prohibition | 22 | 0 |
| prohibition_to_permission | 18 | 0 |
| sanction_changed | 23 | 1 |
