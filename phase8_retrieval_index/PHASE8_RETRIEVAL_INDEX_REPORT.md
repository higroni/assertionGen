# Phase 8 Retrieval Index Report

Input: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase6`
Output JSONL: `phase8_retrieval_index\assertions.jsonl`

| Counter | Count |
| --- | ---: |
| records | 74314 |
| with_source_span | 71218 |
| with_legal_area_ids | 68510 |
| flag:unmapped_role | 39848 |
| flag:unmapped_person | 25282 |
| with_institution_ids | 15587 |
| flag:unmapped_institution | 13651 |
| flag:unmapped_procedure | 12739 |
| flag:unmapped_territory | 8064 |
| files_seen | 7053 |
| flag:source_span_article_fallback | 5086 |
| flag:source_span_not_found | 3096 |
| flag:unmapped_legal_area | 1776 |
| flag:generic_institution_resolved_by_local_alias | 1142 |
| flag:generic_institution_unresolved | 641 |
| flag:generic_ministry_resolved_by_context | 459 |
| flag:conditions_filled_from_conditional | 34 |
| flag:confidence_non_numeric | 4 |

## Top Values

### norm_polarity
- `obligation`: 39605
- `definition`: 19416
- `permission`: 6463
- `competence`: 3981
- `prohibition`: 3422
- `termination`: 728
- `sanction`: 589
- `modification`: 60
- `other`: 12
- `temporal`: 10
- `legal_effect`: 8
- `procedure`: 2

### action_type
- `obligation`: 38505
- `definition`: 21259
- `permission`: 6186
- `prohibition`: 3404
- `competence`: 3301
- `termination`: 952
- `sanction`: 442
- `modification`: 112
- `other`: 37
- `temporal`: 23
- `legal_effect`: 13
- `exception`: 9
- `procedure`: 8

### hierarchy_level
- `bylaw`: 30008
- `law`: 21667
- `decision`: 18561
- `rulebook`: 3761
- `constitution`: 317

### status
- `active`: 74314

### legal_area_ids
- `AREA_JAVNI_PRIHODI`: 4907
- `AREA_PRIVREDNO_PRAVO`: 4482
- `AREA_ZASTITA_PRIRODE`: 3994
- `AREA_ZIVOTNA_SREDINA`: 3915
- `AREA_UPRAVA`: 3007
- `AREA_FINANSIJSKO_POSLOVANJE`: 2628
- `AREA_PRAVOSUDJE`: 2492
- `AREA_DRZAVNO_UREDJENJE`: 2489
- `AREA_RADNI_ODNOSI`: 2282
- `AREA_PROSTORNO_PLANIRANJE`: 2224
- `AREA_DRZAVNA_UPRAVA`: 1737
- `AREA_FINANSIJSKO_PRAVO`: 1734
- `AREA_FINANSIJE`: 1676
- `AREA_ZASTITA_ZIVOTNE_SREDINE`: 1551
- `AREA_CARINSKA_TARIFA`: 1502

### institution_ids
- `INST_VLADA_REPUBLIKE_SRBIJE`: 1921
- `INST_NARODNA_BANKA_SRBIJE`: 959
- `RS_MIN_11`: 766
- `RS_MIN_01`: 709
- `RS_MIN_04`: 610
- `INST_REPUBLIKA_SRBIJA`: 542
- `RS_MIN_05`: 499
- `RS_MIN_02`: 449
- `INST_JEDINICA_LOKALNE_SAMOUPRAVE`: 375
- `INST_REPUBLICKA_IZBORNA_KOMISIJA`: 358
- `INST_SKUPSTINA_DRUSTVA`: 344
- `INST_PORESKA_UPRAVA`: 333
- `INST_NARODNA_SKUPSTINA`: 325
- `INST_CARINSKI_ORGANI_DRZAVA_CLANICA`: 312
- `RS_MIN_13`: 310
