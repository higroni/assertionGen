# Rule Pipeline Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- top_k: `25`
- max_rule_rank: `5`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 87.21 |
| case_recall_any_finding | 83.33 |
| case_specificity | 87.78 |
| case_accuracy | 85.56 |
| gold_retrieval_rate | 98.33 |
| gold_rule_recall | 81.11 |
| avg_findings_per_case | 1.006 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| expected_no_conflict | 180 |
| predicted_conflict | 172 |
| tp_case | 150 |
| fp_case | 22 |
| tn_case | 158 |
| fn_case | 30 |
| gold_retrieved | 354 |
| gold_rule_match | 146 |
| findings | 362 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Gold Retrieved | Gold Rule Recall | Avg Findings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 95.0 | 3.2 |
| condition_narrowed | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 |
| condition_removed | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 2.05 |
| deadline_conflict | 20 | 100.0 | 45.0 | 0.0 | 100.0 | 40.0 | 0.5 |
| definition_changed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 95.0 | 2.05 |
| different_institution | 30 | 0.0 | 0.0 | 83.33 | 100.0 | 0.0 | 0.3 |
| different_procedure | 30 | 0.0 | 0.0 | 80.0 | 100.0 | 0.0 | 0.267 |
| different_territory | 30 | 0.0 | 0.0 | 90.0 | 90.0 | 0.0 | 0.1 |
| exception_added | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 |
| exception_removed | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 100.0 | 1.6 |
| expired_existing | 30 | 0.0 | 0.0 | 73.33 | 96.67 | 0.0 | 0.567 |
| obligation_to_prohibition | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 2.4 |
| permission_to_prohibition | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 100.0 | 2.0 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 2.0 |
| sanction_changed | 20 | 100.0 | 30.0 | 0.0 | 100.0 | 0.0 | 0.45 |

## Failure Sample

- `SYNCASE_000039` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000124` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000165` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `2`
- `SYNCASE_000184` `deadline_conflict` expected `True` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000205` `different_territory` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000210` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000234` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000237` `different_institution` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000324` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000330` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000355` `different_territory` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000447` `different_institution` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000459` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000504` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000519` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
