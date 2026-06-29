# SQLite Retrieval Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- dataset: `synthetic_assertion_pairs`
- split: `dev`
- cases: `360`

## Metrics

| Metric | Value |
| --- | ---: |
| recall@1 | 90.28 |
| recall@5 | 96.67 |
| recall@10 | 98.33 |
| recall@25 | 99.17 |
| recall@50 | 99.44 |
| mrr | 0.9281 |

## By Mutation

| Mutation | Total | R@1 | R@5 | R@10 | R@25 | R@50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 85.0 | 95.0 | 95.0 | 100.0 | 100.0 |
| condition_narrowed | 30 | 86.67 | 96.67 | 96.67 | 100.0 | 100.0 |
| condition_removed | 20 | 95.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| deadline_conflict | 20 | 75.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| definition_changed | 20 | 90.0 | 95.0 | 100.0 | 100.0 | 100.0 |
| different_institution | 30 | 96.67 | 96.67 | 100.0 | 100.0 | 100.0 |
| different_procedure | 30 | 86.67 | 100.0 | 100.0 | 100.0 | 100.0 |
| different_territory | 30 | 90.0 | 90.0 | 93.33 | 93.33 | 96.67 |
| exception_added | 30 | 93.33 | 93.33 | 96.67 | 100.0 | 100.0 |
| exception_removed | 20 | 90.0 | 95.0 | 100.0 | 100.0 | 100.0 |
| expired_existing | 30 | 90.0 | 96.67 | 96.67 | 96.67 | 96.67 |
| obligation_to_prohibition | 20 | 90.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| permission_to_prohibition | 20 | 85.0 | 95.0 | 100.0 | 100.0 | 100.0 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| sanction_changed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |

## Failure Sample

- `SYNCASE_002377` `different_territory` gold `1_000392_8_001`
