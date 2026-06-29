# Final Report Failure Audit

- report: `final_conflict_report.test.json`

## Counts

| Counter | Count |
| --- | ---: |
| total | 363 |
| expected_conflict | 183 |
| predicted_conflict | 165 |
| tp | 165 |
| tn | 180 |
| fn | 18 |

## False Negative Reasons

| Item | Count |
| --- | ---: |
| gold_candidate_rejected_by_verifier_or_gate | 10 |
| no_rule_findings_in_top_rank_window | 6 |
| gold_candidate_needs_verifier | 2 |

## False Negatives By Mutation

| Item | Count |
| --- | ---: |
| definition_changed | 10 |
| deadline_conflict | 3 |
| condition_removed | 2 |
| exception_removed | 2 |
| competence_transfer | 1 |

## False Negatives By Rule

| Item | Count |
| --- | ---: |
| DEFINITION_CHANGED_001 | 8 |
| DEADLINE_CONFLICT_001 | 3 |
| EXCEPTION_REMOVED_001 | 1 |

## False Negative Samples

- `SYNCASE_000128` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `8_000492_8_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `8_000478_11_001` reason `applicability_score_below_0.65` app `0.6`
- `SYNCASE_000454` `deadline_conflict` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `6_000094_13_002` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `3` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `12_000112_9_002` reason `applicability_score_below_0.65` app `0.5917`
  - rank `4` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `3_000242_7_001` reason `applicability_score_below_0.65` app `0.6`
- `SYNCASE_000458` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `10_000271_10_003` reason `verifier_did_not_return_conflict` app `0.625`
- `SYNCASE_000488` `definition_changed` reason `gold_candidate_needs_verifier` status `needs_verifier`
  - rank `5` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `4_000272_2_001` reason `candidate_requires_verifier` app `0.7`
- `SYNCASE_000668` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `4_000089_3_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `3` status `needs_verifier` rule `CONDITION_REMOVED_001` type `condition_removed` assertion `4_000083_5a_001` reason `candidate_requires_verifier` app `0.5786`
  - rank `4` status `needs_verifier` rule `CONDITION_REMOVED_001` type `condition_removed` assertion `4_000078_3_001` reason `candidate_requires_verifier` app `0.5714`
- `SYNCASE_000829` `deadline_conflict` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `12_000042_7_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `12_000042_7_002` reason `applicability_score_below_0.65` app `0.6`
  - rank `3` status `needs_verifier` rule `CONDITION_REMOVED_001` type `condition_removed` assertion `12_000042_4_001` reason `candidate_requires_verifier` app `0.5786`
- `SYNCASE_000893` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `10_000290_2_002` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `10_000290_2_001` reason `applicability_score_below_0.65` app `0.6`
  - rank `3` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `10_000290_2_003` reason `applicability_score_below_0.65` app `0.6`
- `SYNCASE_000952` `condition_removed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_000981` `exception_removed` reason `gold_candidate_needs_verifier` status `needs_verifier`
  - rank `2` status `needs_verifier` rule `EXCEPTION_REMOVED_001` type `exception_removed` assertion `10_000700_38_001` reason `candidate_requires_verifier` app `0.8357`
- `SYNCASE_001043` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `6_000142_2_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `6_000142_6_001` reason `applicability_score_below_0.65` app `0.6`
  - rank `3` status `needs_verifier` rule `CONDITION_REMOVED_001` type `condition_removed` assertion `6_000145_2_002` reason `candidate_requires_verifier` app `0.5786`
- `SYNCASE_001148` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `5_000261_3_001` reason `verifier_did_not_return_conflict` app `0.5786`
  - rank `2` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `5_000254_2_001` reason `applicability_score_below_0.65` app `0.5786`
  - rank `3` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `5_000258_2_001` reason `applicability_score_below_0.65` app `0.5786`
- `SYNCASE_001189` `deadline_conflict` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `8_000273_21_002` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `3` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `8_000275_5` reason `applicability_score_below_0.65` app `0.6`
  - rank `4` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `8_000273_24_001` reason `applicability_score_below_0.65` app `0.6`
- `SYNCASE_001418` `definition_changed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001477` `condition_removed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001508` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `9_000252_1_001` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_001685` `competence_transfer` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001763` `definition_changed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001866` `exception_removed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
