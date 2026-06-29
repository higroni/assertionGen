# SQLite Retrieval Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- dataset: `synthetic_assertion_pairs`
- split: `test`
- cases: `363`

## Metrics

| Metric | Value |
| --- | ---: |
| recall@1 | 94.21 |
| recall@5 | 97.8 |
| recall@10 | 98.9 |
| recall@25 | 99.17 |
| recall@50 | 99.72 |
| mrr | 0.9584 |

## By Mutation

| Mutation | Total | R@1 | R@5 | R@10 | R@25 | R@50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| condition_narrowed | 30 | 90.0 | 96.67 | 100.0 | 100.0 | 100.0 |
| condition_removed | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| deadline_conflict | 20 | 90.0 | 90.0 | 95.0 | 95.0 | 100.0 |
| definition_changed | 20 | 95.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| different_institution | 30 | 96.67 | 96.67 | 96.67 | 96.67 | 100.0 |
| different_procedure | 30 | 83.33 | 96.67 | 96.67 | 96.67 | 96.67 |
| different_territory | 30 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| exception_added | 30 | 86.67 | 93.33 | 96.67 | 100.0 | 100.0 |
| exception_removed | 20 | 95.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| expired_existing | 30 | 93.33 | 100.0 | 100.0 | 100.0 | 100.0 |
| obligation_to_prohibition | 21 | 95.24 | 95.24 | 100.0 | 100.0 | 100.0 |
| permission_to_prohibition | 21 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| prohibition_to_permission | 21 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| sanction_changed | 20 | 95.0 | 100.0 | 100.0 | 100.0 | 100.0 |
