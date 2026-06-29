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
- tasks: `2`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 2 |
| auto_accepted | 2 |
| expected_candidate_conflict | 0 |
| expected_candidate_no_conflict | 2 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| different_institution | 1 | 0 |
| expired_existing | 1 | 0 |
