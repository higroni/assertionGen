# Rule Pipeline Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `test`
- top_k: `25`
- max_rule_rank: `5`
- auto_accept_rule_ranks: `COMPETENCE_TRANSFER_001:1, CONDITION_REMOVED_001:1, DEADLINE_CONFLICT_001:5, DEFINITION_CHANGED_001:1, EXCEPTION_REMOVED_001:1, POLARITY_OBLIGATION_PROHIBITION_001:1, POLARITY_PERMISSION_PROHIBITION_001:1, SANCTION_CHANGED_001:1`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 98.62 |
| case_recall_any_finding | 78.14 |
| case_specificity | 98.89 |
| case_accuracy | 88.43 |
| gold_retrieval_rate | 97.8 |
| gold_rule_recall | 78.14 |
| gold_auto_recall | 76.5 |
| avg_findings_per_case | 0.419 |
| avg_verifier_candidates_per_case | 0.584 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 363 |
| expected_conflict | 183 |
| expected_no_conflict | 180 |
| predicted_conflict | 145 |
| tp_case | 143 |
| fp_case | 2 |
| tn_case | 178 |
| fn_case | 40 |
| gold_retrieved | 355 |
| gold_rule_match | 143 |
| gold_auto_match | 140 |
| findings | 152 |
| verifier_candidates | 212 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Gold Retrieved | Gold Rule Recall | Gold Auto Recall | Avg Findings | Avg Verifier Candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 95.0 | 95.0 | 1.0 | 1.2 |
| condition_narrowed | 30 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 | 0.067 |
| condition_removed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 90.0 | 90.0 | 0.9 | 1.25 |
| deadline_conflict | 20 | 100.0 | 40.0 | 0.0 | 95.0 | 30.0 | 30.0 | 0.7 | 0.3 |
| definition_changed | 20 | 100.0 | 85.0 | 0.0 | 100.0 | 90.0 | 85.0 | 0.85 | 1.15 |
| different_institution | 30 | 0.0 | 0.0 | 96.67 | 96.67 | 0.0 | 0.0 | 0.033 | 0.067 |
| different_procedure | 30 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 | 0.367 |
| different_territory | 30 | 0.0 | 0.0 | 100.0 | 83.33 | 0.0 | 0.0 | 0.0 | 0.067 |
| exception_added | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 | 0.0 | 0.033 |
| exception_removed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 95.0 | 90.0 | 0.9 | 1.1 |
| expired_existing | 30 | 0.0 | 0.0 | 96.67 | 100.0 | 0.0 | 0.0 | 0.033 | 0.533 |
| obligation_to_prohibition | 21 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 95.24 | 1.0 | 1.714 |
| permission_to_prohibition | 21 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 1.0 | 1.048 |
| prohibition_to_permission | 21 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 1.0 | 0.857 |
| sanction_changed | 20 | 0.0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 | 0.1 |

## Failure Sample

- `SYNCASE_000054` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000159` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000189` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000294` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000309` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000354` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000379` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000429` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000444` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000454` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000488` `definition_changed` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000499` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000549` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000600` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000619` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
