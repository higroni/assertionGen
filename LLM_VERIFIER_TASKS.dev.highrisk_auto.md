# LLM Verifier Tasks

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- execute: `False`
- top_k: `25`
- max_rule_rank: `1`
- sample_mode: `first`
- sample_seed: `42`
- min_final_applicability_score: `0.7`
- include_auto: `True`
- tasks: `38`

## Counts

| Counter | Count |
| --- | ---: |
| tasks | 38 |
| auto_accepted | 38 |
| expected_candidate_conflict | 31 |
| expected_candidate_no_conflict | 7 |

## By Mutation

| Mutation | Tasks | Expected Candidate Conflict |
| --- | ---: | ---: |
| competence_transfer | 1 | 0 |
| deadline_conflict | 17 | 14 |
| definition_changed | 18 | 17 |
| different_territory | 1 | 0 |
| expired_existing | 1 | 0 |
