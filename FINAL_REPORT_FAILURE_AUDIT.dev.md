# Final Report Failure Audit

- report: `final_conflict_report.dev.json`

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| predicted_conflict | 161 |
| tp | 161 |
| tn | 180 |
| fn | 19 |

## False Negative Reasons

| Item | Count |
| --- | ---: |
| gold_candidate_rejected_by_verifier_or_gate | 13 |
| no_rule_findings_in_top_rank_window | 6 |

## False Negatives By Mutation

| Item | Count |
| --- | ---: |
| definition_changed | 10 |
| deadline_conflict | 4 |
| competence_transfer | 2 |
| exception_removed | 2 |
| permission_to_prohibition | 1 |

## False Negatives By Rule

| Item | Count |
| --- | ---: |
| DEFINITION_CHANGED_001 | 8 |
| DEADLINE_CONFLICT_001 | 3 |
| COMPETENCE_TRANSFER_001 | 1 |
| EXCEPTION_REMOVED_001 | 1 |

## False Negative Samples

- `SYNCASE_000169` `deadline_conflict` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `11_000035_10_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `11_000037_7_001` reason `applicability_score_below_0.65` app `0.5786`
  - rank `3` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `11_000037_7_002` reason `applicability_score_below_0.65` app `0.5786`
- `SYNCASE_000323` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `10_000894_9_004` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `10_000894_9_001` reason `applicability_score_below_0.65` app `0.6`
- `SYNCASE_000368` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `8_000209_2_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `CONDITION_REMOVED_001` type `condition_removed` assertion `8_000209_3_001` reason `candidate_requires_verifier` app `0.5786`
- `SYNCASE_000413` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `1_000720_3_002` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `1_000720_3_001` reason `applicability_score_below_0.65` app `0.6`
  - rank `3` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `1_000715_2_002` reason `applicability_score_below_0.65` app `0.6`
- `SYNCASE_000428` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `3_000359_8_002` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_000638` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `3_000049_2_001` reason `verifier_did_not_return_conflict` app `0.6143`
- `SYNCASE_000664` `deadline_conflict` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `1_000445_7_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `4` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `1_000356_4_001` reason `applicability_score_below_0.65` app `0.6`
  - rank `5` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `1_000345_6_001` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_000756` `exception_removed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_000818` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `1_000727_1_001` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_000833` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `6_000007_1_003` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `3` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `6_000007_1_002` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_000904` `deadline_conflict` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001103` `definition_changed` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `3_000309_2_008` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `4` status `needs_verifier` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `3_000309_2_010` reason `applicability_score_below_0.65` app `0.6`
  - rank `5` status `no_final_conflict` rule `DEFINITION_CHANGED_001` type `definition_changed` assertion `3_000309_2_007` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_001178` `definition_changed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001186` `permission_to_prohibition` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001296` `exception_removed` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `3` status `no_final_conflict` rule `EXCEPTION_REMOVED_001` type `exception_removed` assertion `4_000304_5_001` reason `verifier_did_not_return_conflict` app `0.9214`
- `SYNCASE_001369` `deadline_conflict` reason `gold_candidate_rejected_by_verifier_or_gate` status `needs_verifier`
  - rank `1` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `6_000081_9_001` reason `verifier_did_not_return_conflict` app `0.6`
  - rank `2` status `needs_verifier` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `6_000074_9_001` reason `applicability_score_below_0.65` app `0.6`
  - rank `4` status `no_final_conflict` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` assertion `12_000191_17_001` reason `verifier_did_not_return_conflict` app `0.6`
- `SYNCASE_001790` `competence_transfer` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001808` `definition_changed` reason `no_rule_findings_in_top_rank_window` status `no_conflict`
- `SYNCASE_001895` `competence_transfer` reason `gold_candidate_rejected_by_verifier_or_gate` status `no_conflict`
  - rank `2` status `no_final_conflict` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` assertion `4_000592_1_001` reason `verifier_did_not_return_conflict` app `0.7357`
