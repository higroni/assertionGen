# Synthetic Dataset V1 Report

| Counter | Count |
| --- | ---: |
| cases | 2400 |
| label:conflict | 1200 |
| label:no_conflict | 1200 |
| mutation:different_territory | 200 |
| mutation:different_procedure | 200 |
| mutation:different_institution | 200 |
| mutation:exception_added | 200 |
| mutation:condition_narrowed | 200 |
| mutation:expired_existing | 200 |
| mutation:permission_to_prohibition | 134 |
| mutation:prohibition_to_permission | 134 |
| mutation:obligation_to_prohibition | 134 |
| mutation:deadline_conflict | 133 |
| mutation:competence_transfer | 133 |
| mutation:exception_removed | 133 |
| mutation:condition_removed | 133 |
| mutation:definition_changed | 133 |
| mutation:sanction_changed | 133 |

## Splits

### train
- total: `1677`
- conflict: `837`
- no_conflict: `840`

### dev
- total: `360`
- no_conflict: `180`
- conflict: `180`

### test
- total: `363`
- no_conflict: `180`
- conflict: `183`
