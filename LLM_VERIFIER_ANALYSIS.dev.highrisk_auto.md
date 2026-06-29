# LLM Verifier Analysis

- input: `D:\POSAO\OllamaProjects\assertionGen\llm_verifier_results.dev.highrisk_auto.json`
- min_final_applicability_score: `0.7`

## Raw LLM Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 9.68 |
| specificity | 100.0 |
| uncertain_rate | 7.89 |

## Final Gate Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 9.68 |
| specificity | 100.0 |

## Counts

| Counter | Raw | Final |
| --- | ---: | ---: |
| total | 38 | 38 |
| tp | 3 | 3 |
| fp | 0 | 0 |
| tn | 7 | 7 |
| fn | 28 | 28 |

## By Mutation

| Mutation | Total | Expected Conflict | Raw Conflict | Final Conflict | Raw FP | Final FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 1 | 0 | 0 | 0 | 0 | 0 |
| deadline_conflict | 17 | 14 | 2 | 2 | 0 | 0 |
| definition_changed | 18 | 17 | 1 | 1 | 0 | 0 |
| different_territory | 1 | 0 | 0 | 0 | 0 | 0 |
| expired_existing | 1 | 0 | 0 | 0 | 0 | 0 |

## Failure Sample

- `SYNCASE_000109` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000169` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `uncertain` final `False` app_score `0.6`
- `SYNCASE_000244` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.7857`
- `SYNCASE_000263` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000323` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000338` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000368` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `uncertain` final `False` app_score `0.6`
- `SYNCASE_000413` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000428` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000593` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000604` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `1.0`
- `SYNCASE_000638` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6143`
- `SYNCASE_000664` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `uncertain` final `False` app_score `0.6`
- `SYNCASE_000679` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000683` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000709` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000773` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.8`
- `SYNCASE_000818` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000833` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_001103` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
