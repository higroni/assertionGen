# Rule Engine Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- dataset: `synthetic_assertion_pairs`
- split: `test`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 98.91 |
| specificity | 100.0 |
| accuracy | 99.45 |
| false_positive_rate | 0.0 |
| uncertain_rate | 3.31 |
| type_accuracy_on_true_conflicts | 98.91 |
| type_accuracy_on_predicted_conflicts | 100.0 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 363 |
| expected_conflict | 183 |
| expected_no_conflict | 180 |
| predicted_conflict | 181 |
| predicted_uncertain | 12 |
| predicted_no_conflict | 170 |
| tp | 181 |
| fp | 0 |
| tn | 180 |
| fn | 2 |
| type_correct | 181 |

## By Mutation

| Mutation | Total | Expected Conflict | Predicted Conflict | Precision | Recall | Specificity | Accuracy | Type Acc |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 20 | 19 | 100.0 | 95.0 | 0.0 | 95.0 | 95.0 |
| condition_narrowed | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| condition_removed | 20 | 20 | 19 | 100.0 | 95.0 | 0.0 | 95.0 | 95.0 |
| deadline_conflict | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| definition_changed | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| different_institution | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| different_procedure | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| different_territory | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| exception_added | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| exception_removed | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| expired_existing | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| obligation_to_prohibition | 21 | 21 | 21 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| permission_to_prohibition | 21 | 21 | 21 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| prohibition_to_permission | 21 | 21 | 21 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| sanction_changed | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |

## By Rule

- `APPLICABILITY_BLOCK_001`: 88
- `POLARITY_PERMISSION_PROHIBITION_001`: 42
- `VALIDITY_BLOCK_001`: 30
- `SPECIAL_EXCEPTION_NO_CONFLICT_001`: 29
- `NARROWER_CONDITION_NO_CONFLICT_001`: 23
- `POLARITY_OBLIGATION_PROHIBITION_001`: 21
- `SANCTION_CHANGED_001`: 20
- `DEFINITION_CHANGED_001`: 20
- `EXCEPTION_REMOVED_001`: 20
- `DEADLINE_CONFLICT_001`: 20
- `COMPETENCE_TRANSFER_001`: 19
- `CONDITION_REMOVED_001`: 19
- `NO_RULE_MATCH_001`: 12

## Failure Sample

- `SYNCASE_000952` `condition_removed` expected `conflict` got `no_conflict` rule `APPLICABILITY_BLOCK_001` type ``
- `SYNCASE_001685` `competence_transfer` expected `conflict` got `uncertain` rule `NO_RULE_MATCH_001` type ``
