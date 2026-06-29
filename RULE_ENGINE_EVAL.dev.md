# Rule Engine Evaluation

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- dataset: `synthetic_assertion_pairs`
- split: `dev`
- as_of_date: `2026-06-28`

## Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 99.44 |
| specificity | 100.0 |
| accuracy | 99.72 |
| false_positive_rate | 0.0 |
| uncertain_rate | 3.33 |
| type_accuracy_on_true_conflicts | 99.44 |
| type_accuracy_on_predicted_conflicts | 100.0 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| expected_no_conflict | 180 |
| predicted_conflict | 179 |
| predicted_uncertain | 12 |
| predicted_no_conflict | 169 |
| tp | 179 |
| fp | 0 |
| tn | 180 |
| fn | 1 |
| type_correct | 179 |

## By Mutation

| Mutation | Total | Expected Conflict | Predicted Conflict | Precision | Recall | Specificity | Accuracy | Type Acc |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| condition_narrowed | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| condition_removed | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| deadline_conflict | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| definition_changed | 20 | 20 | 19 | 100.0 | 95.0 | 0.0 | 95.0 | 95.0 |
| different_institution | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| different_procedure | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| different_territory | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| exception_added | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| exception_removed | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| expired_existing | 30 | 0 | 0 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| obligation_to_prohibition | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| permission_to_prohibition | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| prohibition_to_permission | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |
| sanction_changed | 20 | 20 | 20 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 |

## By Rule

- `APPLICABILITY_BLOCK_001`: 88
- `POLARITY_PERMISSION_PROHIBITION_001`: 40
- `SPECIAL_EXCEPTION_NO_CONFLICT_001`: 30
- `VALIDITY_BLOCK_001`: 30
- `NARROWER_CONDITION_NO_CONFLICT_001`: 21
- `SANCTION_CHANGED_001`: 20
- `POLARITY_OBLIGATION_PROHIBITION_001`: 20
- `EXCEPTION_REMOVED_001`: 20
- `DEADLINE_CONFLICT_001`: 20
- `CONDITION_REMOVED_001`: 20
- `COMPETENCE_TRANSFER_001`: 20
- `DEFINITION_CHANGED_001`: 19
- `NO_RULE_MATCH_001`: 12

## Failure Sample

- `SYNCASE_001808` `definition_changed` expected `conflict` got `no_conflict` rule `APPLICABILITY_BLOCK_001` type ``
