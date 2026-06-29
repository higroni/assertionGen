# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `test`
- execute: `False`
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

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| deadline_conflict | 20 | 18 |
| definition_changed | 17 | 17 |
| different_institution | 1 | 0 |
| expired_existing | 1 | 0 |
