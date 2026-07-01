# Mutated Proposal Evaluation

- dataset: `synthetic_proposals_v1`
- out_dir: `synthetic_proposals_v1\eval_results_pairmodel_scoreonly`
- db: `legal_assertions.db`

## Metrics

| Metric | Value |
| --- | ---: |
| strict_precision_red | 79.31% |
| strict_recall_red | 25.56% |
| surfaced_recall_red_or_yellow | 85.56% |
| red_false_positive_rate_vs_red | 20.69% |
| no_conflict_red_fp_rate | 4.0% |

## Counts

| Counter | Count |
| --- | ---: |
| expected_conflicts | 90 |
| expected_non_conflicts | 50 |
| predicted_on_expected_conflict | 79 |
| predicted_red | 29 |
| predicted_yellow | 414 |
| red_fp | 6 |
| red_fp_on_expected_non_conflict | 2 |
| red_fp_unmatched | 4 |
| strict_fn | 67 |
| strict_tp | 23 |
| surfaced_fn | 13 |
| surfaced_tp | 77 |
| yellow_noise | 360 |
| yellow_noise_on_expected_non_conflict | 45 |

## By Mutation

| Mutation | Expected conflicts | Strict TP | Surfaced TP | Strict recall | Surfaced recall | Expected non-conflicts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `changed_competent_institution` | 10 | 0 | 10 | 0.0% | 100.0% | 0 |
| `changed_norm_subject` | 8 | 0 | 4 | 0.0% | 50.0% | 0 |
| `competence_transfer` | 10 | 1 | 4 | 10.0% | 40.0% | 0 |
| `condition_narrowed` | 0 | 0 | 0 | 0.0% | 0.0% | 5 |
| `condition_removed` | 6 | 0 | 5 | 0.0% | 83.33% | 0 |
| `deadline_conflict` | 10 | 8 | 10 | 80.0% | 100.0% | 0 |
| `definition_changed` | 7 | 0 | 7 | 0.0% | 100.0% | 0 |
| `different_institution` | 0 | 0 | 0 | 0.0% | 0.0% | 10 |
| `different_legal_domain` | 0 | 0 | 0 | 0.0% | 0.0% | 3 |
| `different_procedure` | 0 | 0 | 0 | 0.0% | 0.0% | 10 |
| `different_territory` | 0 | 0 | 0 | 0.0% | 0.0% | 10 |
| `exception_added` | 0 | 0 | 0 | 0.0% | 0.0% | 8 |
| `exception_removed` | 6 | 0 | 6 | 0.0% | 100.0% | 0 |
| `hierarchy_conflict` | 1 | 1 | 1 | 100.0% | 100.0% | 0 |
| `material_object_changed` | 8 | 0 | 8 | 0.0% | 100.0% | 0 |
| `obligation_to_prohibition` | 8 | 7 | 8 | 87.5% | 100.0% | 0 |
| `permission_to_prohibition` | 8 | 4 | 7 | 50.0% | 87.5% | 0 |
| `same_rule_with_explanation` | 0 | 0 | 0 | 0.0% | 0.0% | 4 |
| `sanction_changed` | 3 | 0 | 3 | 0.0% | 100.0% | 0 |
| `territory_scope_conflict` | 2 | 1 | 1 | 50.0% | 50.0% | 0 |
| `time_scope_conflict` | 2 | 0 | 2 | 0.0% | 100.0% | 0 |
| `wrong_reference` | 1 | 1 | 1 | 100.0% | 100.0% | 0 |

## Failure Samples

### `SYNPROP_0001_changed_competent_institution.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 1, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `changed_competent_institution` existing `2_000485` article `2`

### `SYNPROP_0002_changed_competent_institution.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 8, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 7, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `changed_competent_institution` existing `1_000391` article `7`

### `SYNPROP_0003_changed_competent_institution.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 2, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 1, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `changed_competent_institution` existing `3_000035` article `61_6`

### `SYNPROP_0004_changed_competent_institution.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 1, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `changed_competent_institution` existing `2_000063` article `4`

### `SYNPROP_0005_changed_competent_institution.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 8, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 7, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `changed_competent_institution` existing `1_000317` article `8`

### `SYNPROP_0006_competence_transfer.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 5, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 4, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `competence_transfer` existing `4_000022` article `9`

### `SYNPROP_0007_competence_transfer.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 0, 'strict_tp': 0, 'surfaced_tp': 0, 'strict_fn': 1, 'surfaced_fn': 1, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 0}`
- FN article `1` mutation `competence_transfer` existing `3_000237` article `14`

### `SYNPROP_0008_competence_transfer.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 2, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 1, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `competence_transfer` existing `1_000273` article `12`

### `SYNPROP_0009_competence_transfer.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 8, 'strict_tp': 0, 'surfaced_tp': 0, 'strict_fn': 1, 'surfaced_fn': 1, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 8, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 0}`
- FN article `1` mutation `competence_transfer` existing `1_000973` article `2`

### `SYNPROP_0010_competence_transfer.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 1, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `competence_transfer` existing `1_000986` article `9`

### `SYNPROP_0015_deadline_conflict.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 1, 'predicted_yellow': 7, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 1, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 1, 'yellow_noise': 6, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `deadline_conflict` existing `12_000229` article `6`
- FP article `1` status `conflict` existing `12_000212` article `6` type `deadline_conflict`

### `SYNPROP_0017_permission_to_prohibition.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 0, 'strict_tp': 0, 'surfaced_tp': 0, 'strict_fn': 1, 'surfaced_fn': 1, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 0}`
- FN article `1` mutation `permission_to_prohibition` existing `3_000098` article `29`

### `SYNPROP_0018_permission_to_prohibition.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 7, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 6, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `permission_to_prohibition` existing `1_000926` article `1`

### `SYNPROP_0024_changed_norm_subject.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 2, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 1, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `changed_norm_subject` existing `2_000440` article `12`

### `SYNPROP_0025_changed_norm_subject.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 0, 'strict_tp': 0, 'surfaced_tp': 0, 'strict_fn': 1, 'surfaced_fn': 1, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 0}`
- FN article `1` mutation `changed_norm_subject` existing `3_000345` article `5`

### `SYNPROP_0026_changed_norm_subject.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 0, 'strict_tp': 0, 'surfaced_tp': 0, 'strict_fn': 1, 'surfaced_fn': 1, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 0}`
- FN article `1` mutation `changed_norm_subject` existing `10_000285` article `10`

### `SYNPROP_0027_changed_norm_subject.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 1, 'strict_tp': 0, 'surfaced_tp': 0, 'strict_fn': 1, 'surfaced_fn': 1, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 1, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 0}`
- FN article `1` mutation `changed_norm_subject` existing `2_000018` article `12`

### `SYNPROP_0028_material_object_changed.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 3, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 2, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 2}`
- FN article `1` mutation `material_object_changed` existing `2_000222` article `21`

### `SYNPROP_0029_material_object_changed.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 1, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `material_object_changed` existing `3_000045` article `20`

### `SYNPROP_0030_material_object_changed.txt`
- counts: `{'expected_conflicts': 1, 'expected_non_conflicts': 0, 'predicted_red': 0, 'predicted_yellow': 1, 'strict_tp': 0, 'surfaced_tp': 1, 'strict_fn': 1, 'surfaced_fn': 0, 'red_fp': 0, 'red_fp_on_expected_non_conflict': 0, 'red_fp_unmatched': 0, 'yellow_noise': 0, 'yellow_noise_on_expected_non_conflict': 0, 'predicted_on_expected_conflict': 1}`
- FN article `1` mutation `material_object_changed` existing `1_000013` article `7`
