# Rule Pipeline Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- top_k: `25`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 76.42 |
| case_recall_any_finding | 90.0 |
| case_specificity | 72.22 |
| case_accuracy | 81.11 |
| gold_retrieval_rate | 98.33 |
| gold_rule_recall | 81.11 |
| avg_findings_per_case | 2.894 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| expected_no_conflict | 180 |
| predicted_conflict | 212 |
| tp_case | 162 |
| fp_case | 50 |
| tn_case | 130 |
| fn_case | 18 |
| gold_retrieved | 354 |
| gold_rule_match | 146 |
| findings | 1042 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Gold Retrieved | Gold Rule Recall | Avg Findings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 95.0 | 9.55 |
| condition_narrowed | 30 | 0.0 | 0.0 | 90.0 | 96.67 | 0.0 | 0.1 |
| condition_removed | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 5.6 |
| deadline_conflict | 20 | 100.0 | 70.0 | 0.0 | 100.0 | 40.0 | 1.7 |
| definition_changed | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 95.0 | 6.1 |
| different_institution | 30 | 0.0 | 0.0 | 66.67 | 100.0 | 0.0 | 1.067 |
| different_procedure | 30 | 0.0 | 0.0 | 63.33 | 100.0 | 0.0 | 0.733 |
| different_territory | 30 | 0.0 | 0.0 | 83.33 | 90.0 | 0.0 | 0.233 |
| exception_added | 30 | 0.0 | 0.0 | 93.33 | 96.67 | 0.0 | 0.067 |
| exception_removed | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 2.75 |
| expired_existing | 30 | 0.0 | 0.0 | 36.67 | 96.67 | 0.0 | 3.2 |
| obligation_to_prohibition | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 6.6 |
| permission_to_prohibition | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 4.8 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 5.0 |
| sanction_changed | 20 | 100.0 | 45.0 | 0.0 | 100.0 | 0.0 | 1.9 |

## Failure Sample

- `SYNCASE_000039` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `11`
- `SYNCASE_000072` `different_institution` expected `False` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000124` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000164` `condition_narrowed` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000165` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000180` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000184` `deadline_conflict` expected `True` predicted `True` gold_rule `False` findings `2`
- `SYNCASE_000205` `different_territory` expected `False` predicted `True` gold_rule `False` findings `2`
- `SYNCASE_000210` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000234` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000237` `different_institution` expected `False` predicted `True` gold_rule `False` findings `3`
- `SYNCASE_000324` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `4`
- `SYNCASE_000330` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `12`
- `SYNCASE_000355` `different_territory` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000416` `different_procedure` expected `False` predicted `True` gold_rule `False` findings `1`
