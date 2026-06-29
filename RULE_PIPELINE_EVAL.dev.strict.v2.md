# Rule Pipeline Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- top_k: `25`
- max_rule_rank: `5`
- auto_accept_rule_ranks: `COMPETENCE_TRANSFER_001:1, CONDITION_REMOVED_001:1, DEADLINE_CONFLICT_001:5, DEFINITION_CHANGED_001:1, EXCEPTION_REMOVED_001:1, POLARITY_OBLIGATION_PROHIBITION_001:1, POLARITY_PERMISSION_PROHIBITION_001:1, SANCTION_CHANGED_001:1`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 94.94 |
| case_recall_any_finding | 83.33 |
| case_specificity | 95.56 |
| case_accuracy | 89.44 |
| gold_retrieval_rate | 98.33 |
| gold_rule_recall | 84.44 |
| gold_auto_recall | 77.22 |
| avg_findings_per_case | 0.511 |
| avg_verifier_candidates_per_case | 0.578 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| expected_no_conflict | 180 |
| predicted_conflict | 158 |
| tp_case | 150 |
| fp_case | 8 |
| tn_case | 172 |
| fn_case | 30 |
| gold_retrieved | 354 |
| gold_rule_match | 152 |
| gold_auto_match | 139 |
| findings | 184 |
| verifier_candidates | 208 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Gold Retrieved | Gold Rule Recall | Gold Auto Recall | Avg Findings | Avg Verifier Candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 95.0 | 80.0 | 1.3 | 1.95 |
| condition_narrowed | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 | 0.0 | 0.0 |
| condition_removed | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 95.0 | 1.1 | 0.95 |
| deadline_conflict | 20 | 100.0 | 70.0 | 0.0 | 100.0 | 70.0 | 70.0 | 1.3 | 0.1 |
| definition_changed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 95.0 | 85.0 | 1.0 | 1.15 |
| different_institution | 30 | 0.0 | 0.0 | 93.33 | 100.0 | 0.0 | 0.0 | 0.067 | 0.267 |
| different_procedure | 30 | 0.0 | 0.0 | 96.67 | 100.0 | 0.0 | 0.0 | 0.033 | 0.267 |
| different_territory | 30 | 0.0 | 0.0 | 90.0 | 90.0 | 0.0 | 0.0 | 0.1 | 0.067 |
| exception_added | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 | 0.0 | 0.0 |
| exception_removed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 100.0 | 90.0 | 1.05 | 0.7 |
| expired_existing | 30 | 0.0 | 0.0 | 93.33 | 96.67 | 0.0 | 0.0 | 0.067 | 0.533 |
| obligation_to_prohibition | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 100.0 | 90.0 | 0.9 | 1.5 |
| permission_to_prohibition | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 100.0 | 85.0 | 0.95 | 1.05 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 1.0 | 1.0 |
| sanction_changed | 20 | 100.0 | 20.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.2 | 0.3 |

## Failure Sample

- `SYNCASE_000039` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000063` `obligation_to_prohibition` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000184` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000205` `different_territory` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000234` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000324` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000459` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000476` `different_procedure` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_000504` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000519` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000564` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000618` `obligation_to_prohibition` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000639` `sanction_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_000756` `exception_removed` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000774` `sanction_changed` expected `True` predicted `True` gold_rule `False` findings `1`
