# LLM Verifier Analysis

- input: `D:\POSAO\OllamaProjects\assertionGen\llm_verifier_results.test.highrisk_auto.json`
- min_final_applicability_score: `0.7`

## Raw LLM Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 11.43 |
| specificity | 100.0 |
| uncertain_rate | 10.26 |

## Final Gate Metrics

| Metric | Value |
| --- | ---: |
| precision | 100.0 |
| recall | 11.43 |
| specificity | 100.0 |

## Counts

| Counter | Raw | Final |
| --- | ---: | ---: |
| total | 39 | 39 |
| tp | 4 | 4 |
| fp | 0 | 0 |
| tn | 4 | 4 |
| fn | 31 | 31 |

## By Mutation

| Mutation | Total | Expected Conflict | Raw Conflict | Final Conflict | Raw FP | Final FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| deadline_conflict | 20 | 18 | 3 | 3 | 0 | 0 |
| definition_changed | 17 | 17 | 1 | 1 | 0 | 0 |
| different_institution | 1 | 0 | 0 | 0 | 0 | 0 |
| expired_existing | 1 | 0 | 0 | 0 | 0 | 0 |

## Failure Sample

- `SYNCASE_000128` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000203` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000308` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000454` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `uncertain` final `False` app_score `0.6`
- `SYNCASE_000458` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.625`
- `SYNCASE_000499` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000529` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `uncertain` final `False` app_score `0.7857`
- `SYNCASE_000619` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.8`
- `SYNCASE_000668` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000754` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.8`
- `SYNCASE_000799` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_000829` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000893` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_000964` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.8714`
- `SYNCASE_001009` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.8`
- `SYNCASE_001013` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.7`
- `SYNCASE_001043` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_001084` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.8`
- `SYNCASE_001148` `definition_changed` rank `1` rule `DEFINITION_CHANGED_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
- `SYNCASE_001189` `deadline_conflict` rank `1` rule `DEADLINE_CONFLICT_001` expected `True` raw `no_conflict` final `False` app_score `0.6`
