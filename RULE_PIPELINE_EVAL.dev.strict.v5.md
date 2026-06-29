# Rule Pipeline Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- top_k: `25`
- max_rule_rank: `5`
- auto_accept_rule_ranks: `COMPETENCE_TRANSFER_001:1, CONDITION_REMOVED_001:1, DEADLINE_CONFLICT_001:1, DEFINITION_CHANGED_001:1, EXCEPTION_REMOVED_001:1, POLARITY_OBLIGATION_PROHIBITION_001:1, POLARITY_PERMISSION_PROHIBITION_001:1, SANCTION_CHANGED_001:1`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 98.82 |
| case_recall_any_finding | 93.33 |
| case_specificity | 98.89 |
| case_accuracy | 96.11 |
| gold_retrieval_rate | 98.33 |
| gold_rule_recall | 98.33 |
| gold_auto_recall | 88.33 |
| avg_findings_per_case | 0.472 |
| avg_verifier_candidates_per_case | 0.756 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| expected_no_conflict | 180 |
| predicted_conflict | 170 |
| tp_case | 168 |
| fp_case | 2 |
| tn_case | 178 |
| fn_case | 12 |
| gold_retrieved | 354 |
| gold_rule_match | 177 |
| gold_auto_match | 159 |
| findings | 170 |
| verifier_candidates | 272 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Gold Retrieved | Gold Rule Recall | Gold Auto Recall | Avg Findings | Avg Verifier Candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 95.0 | 80.0 | 0.9 | 2.05 |
| condition_narrowed | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 | 0.0 | 0.0 |
| condition_removed | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 95.0 | 1.0 | 1.05 |
| deadline_conflict | 20 | 100.0 | 85.0 | 0.0 | 100.0 | 95.0 | 70.0 | 0.85 | 1.45 |
| definition_changed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 95.0 | 85.0 | 0.9 | 1.15 |
| different_institution | 30 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 | 0.3 |
| different_procedure | 30 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 | 0.3 |
| different_territory | 30 | 0.0 | 0.0 | 96.67 | 90.0 | 0.0 | 0.0 | 0.033 | 0.133 |
| exception_added | 30 | 0.0 | 0.0 | 100.0 | 96.67 | 0.0 | 0.0 | 0.0 | 0.0 |
| exception_removed | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 100.0 | 90.0 | 0.9 | 0.75 |
| expired_existing | 30 | 0.0 | 0.0 | 96.67 | 96.67 | 0.0 | 0.0 | 0.033 | 0.6 |
| obligation_to_prohibition | 20 | 100.0 | 90.0 | 0.0 | 100.0 | 100.0 | 90.0 | 0.9 | 1.5 |
| permission_to_prohibition | 20 | 100.0 | 95.0 | 0.0 | 100.0 | 100.0 | 85.0 | 0.95 | 1.05 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 1.0 | 1.0 |
| sanction_changed | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 1.0 | 1.6 |

## Failure Sample

- `SYNCASE_000063` `obligation_to_prohibition` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000124` `deadline_conflict` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000618` `obligation_to_prohibition` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000756` `exception_removed` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_000904` `deadline_conflict` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_001178` `definition_changed` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_001186` `permission_to_prohibition` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_001296` `exception_removed` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_001680` `expired_existing` expected `False` predicted `True` gold_rule `False` findings `1`
- `SYNCASE_001790` `competence_transfer` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_001808` `definition_changed` expected `True` predicted `False` gold_rule `False` findings `0`
- `SYNCASE_001879` `deadline_conflict` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_001895` `competence_transfer` expected `True` predicted `False` gold_rule `True` findings `0`
- `SYNCASE_002335` `different_territory` expected `False` predicted `True` gold_rule `False` findings `1`
