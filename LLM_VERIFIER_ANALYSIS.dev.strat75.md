# LLM Verifier Analysis

- input: `D:\POSAO\OllamaProjects\assertionGen\llm_verifier_results.dev.strat75.json`
- min_final_applicability_score: `0.7`

## Raw LLM Metrics

| Metric | Value |
| --- | ---: |
| precision | 66.67 |
| recall | 57.14 |
| specificity | 93.44 |
| uncertain_rate | 8.0 |

## Final Gate Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 42.86 |
| specificity | 100.0 |

## Counts

| Counter | Raw | Final |
| --- | ---: | ---: |
| total | 75 | 75 |
| tp | 8 | 6 |
| fp | 4 | 0 |
| tn | 57 | 61 |
| fn | 6 | 8 |

## By Mutation

| Mutation | Total | Expected Conflict | Raw Conflict | Final Conflict | Raw FP | Final FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 7 | 2 | 1 | 0 | 0 | 0 |
| condition_removed | 6 | 1 | 0 | 0 | 0 | 0 |
| deadline_conflict | 10 | 5 | 4 | 3 | 1 | 0 |
| definition_changed | 6 | 1 | 1 | 1 | 0 | 0 |
| different_institution | 5 | 0 | 0 | 0 | 0 | 0 |
| different_procedure | 5 | 0 | 0 | 0 | 0 | 0 |
| different_territory | 4 | 0 | 0 | 0 | 0 | 0 |
| exception_removed | 6 | 1 | 1 | 0 | 1 | 0 |
| expired_existing | 5 | 0 | 0 | 0 | 0 | 0 |
| obligation_to_prohibition | 7 | 2 | 3 | 2 | 1 | 0 |
| permission_to_prohibition | 6 | 2 | 1 | 0 | 0 | 0 |
| prohibition_to_permission | 4 | 0 | 0 | 0 | 0 | 0 |
| sanction_changed | 4 | 0 | 1 | 0 | 1 | 0 |

## Failure Sample

- `SYNCASE_001895` `competence_transfer` rank `2` rule `COMPETENCE_TRANSFER_001` expected `True` raw `no_conflict` final `False` app_score `0.6917`
- `SYNCASE_001507` `condition_removed` rank `2` rule `CONDITION_REMOVED_001` expected `True` raw `no_conflict` final `False` app_score `0.6643`
- `SYNCASE_001354` `deadline_conflict` rank `2` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.8`
- `SYNCASE_001369` `deadline_conflict` rank `4` rule `DEADLINE_CONFLICT_001` expected `True` raw `uncertain` final `False` app_score `0.6`
- `SYNCASE_001564` `deadline_conflict` rank `3` rule `DEADLINE_CONFLICT_001` expected `False` raw `conflict` final `False` app_score `0.5917`
- `SYNCASE_001296` `exception_removed` rank `3` rule `EXCEPTION_REMOVED_001` expected `True` raw `no_conflict` final `False` app_score `0.9214`
- `SYNCASE_001566` `exception_removed` rank `2` rule `CONDITION_REMOVED_001` expected `False` raw `conflict` final `False` app_score `0.5786`
- `SYNCASE_001638` `obligation_to_prohibition` rank `2` rule `POLARITY_OBLIGATION_PROHIBITION_001` expected `False` raw `conflict` final `False` app_score `0.6`
- `SYNCASE_001771` `permission_to_prohibition` rank `2` rule `POLARITY_PERMISSION_PROHIBITION_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000039` `sanction_changed` rank `4` rule `CONDITION_REMOVED_001` expected `False` raw `conflict` final `False` app_score `0.6643`
