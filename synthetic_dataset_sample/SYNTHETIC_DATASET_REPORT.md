# Synthetic Dataset V1 Report

| Counter | Count |
| --- | ---: |
| cases | 200 |
| label:conflict | 100 |
| label:no_conflict | 100 |
| mutation:different_territory | 17 |
| mutation:different_procedure | 17 |
| mutation:different_institution | 17 |
| mutation:exception_added | 17 |
| mutation:condition_narrowed | 16 |
| mutation:expired_existing | 16 |
| mutation:permission_to_prohibition | 12 |
| mutation:prohibition_to_permission | 11 |
| mutation:obligation_to_prohibition | 11 |
| mutation:deadline_conflict | 11 |
| mutation:competence_transfer | 11 |
| mutation:exception_removed | 11 |
| mutation:condition_removed | 11 |
| mutation:definition_changed | 11 |
| mutation:sanction_changed | 11 |

## Splits

### train
- total: `130`
- conflict: `64`
- no_conflict: `66`

### dev
- total: `34`
- conflict: `18`
- no_conflict: `16`

### test
- total: `36`
- no_conflict: `18`
- conflict: `18`
