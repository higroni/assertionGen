# Phase 2 Quality Audit

Generated: `2026-06-28T10:28:59`
Target root: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`

## Summary

| Metric | Value |
| --- | --- |
| Files | 7053 |
| Assertions | 74314 |
| Invalid files | 0 |
| Schema issue count | 11553 |
| Generic institution count | 2271 |
| Mojibake samples | 27 |

## Top Schema Issues

| Issue | Count |
| --- | --- |
| missing:object.normalized | 10176 |
| missing:scope.procedure | 543 |
| missing:references.external | 337 |
| missing:subject.legal_role | 276 |
| missing:legal_effect.defines | 37 |
| missing:legal_effect.modifies | 30 |
| missing:legal_effect.terminates | 29 |
| missing:object | 26 |
| type:object | 26 |
| missing:legal_effect.creates | 13 |
| missing:references.internal | 13 |
| missing:scope.time | 12 |
| missing:subject.entity_type | 8 |
| missing:confidence | 4 |
| missing:source_path | 4 |
| missing:legal_areas | 4 |
| missing:sanction.type | 3 |
| missing:sanction.text | 3 |
| missing:sanction.amount | 3 |
| missing:object.text | 3 |
| missing:scope.persons | 2 |
| missing:exceptions | 1 |

## Generic Institutions

| Value | Count |
| --- | --- |
| Komisija | 471 |
| Ministarstvo | 343 |
| ministarstvo | 340 |
| komisija | 294 |
| Agencija | 188 |
| sud | 120 |
| agencija | 117 |
| organ | 80 |
| zavod | 65 |
| opština | 52 |
| Fond | 47 |
| Zavod | 23 |
| fond | 23 |
| Komisija) | 22 |
| Ministarstvo) | 19 |
| grad | 15 |
| organ) | 11 |
| Organ | 8 |
| komisija) | 5 |
| ministarstvo) | 5 |
| AGENCIJA” | 4 |
| Agencija) | 4 |
| Sud | 4 |
| Fond) | 4 |
| AGENCIJA" | 2 |
| Sud) | 1 |
| zavod) | 1 |
| Grad | 1 |
| agencija” | 1 |
| agencija) | 1 |

## Unknown Discrete Values

### action.action_type

| Value | Count |
| --- | --- |
| definition | 2823 |
| competence | 2809 |
| obligation | 2651 |
| permission | 2368 |
| terminacija | 759 |
| kompetencija | 477 |
| sanction | 435 |
| prohibition | 172 |
| modifikacija | 82 |
| termination | 80 |
| terminates | 76 |
| modifies | 22 |
| temporal | 20 |
| ukidanje | 19 |
| kompetenca | 14 |
| norma | 10 |
| modification | 8 |
| procedure | 8 |
| izuzetak | 7 |
| legal_effect | 6 |
| kazna | 5 |
| dozvoljeno | 4 |
| terminiranje | 4 |
| dovoljenje | 4 |
| prestanak važenja | 3 |

### action.modality

| Value | Count |
| --- | --- |
| obligation | 4080 |
| obaveza | 1615 |
| dovoljeno | 1590 |
| permission | 736 |
| prohibition | 159 |
| zabrana | 78 |
| dopušteno | 66 |
| competence | 53 |
| dopusteno | 51 |
| obligatorno | 47 |
| definition | 34 |
| sanction | 19 |
| obligacija | 17 |
| definisano | 14 |
| pravo | 12 |
| kompetencija | 10 |
| nie_definisano | 9 |
| sankcija | 8 |
| definicija | 5 |
| permitovano | 5 |
| dopustjeno | 5 |
| obedvezno | 4 |
| zabranjeno i obavezno | 4 |
| obavezno uz saglasnost | 4 |
| dovoljno | 3 |

### hierarchy_level

| Value | Count |
| --- | --- |
| agreement | 20 |
| code | 13 |
| other | 12 |
| competence | 7 |
| 'law, plan or strategy implied' | 1 |
| 'plan, strateški dokument implied' | 1 |

### norm_polarity

| Value | Count |
| --- | --- |
| terminates | 376 |
| termination | 237 |
| terminacija | 104 |
| modification | 29 |
| modifies | 17 |
| temporal | 8 |
| legal_effect | 6 |
| norma | 6 |
| modifikacija | 3 |
| terminating | 2 |
| procedure | 2 |
| terminus | 2 |
| effect | 1 |
| kompetencija | 1 |
| terminate | 1 |
| prestanak | 1 |
| normativni_akt | 1 |
| terminated | 1 |
| terminacja | 1 |
| terminatio | 1 |

### sanction.type

| Value | Count |
| --- | --- |
| prohibition | 24 |
| novcana_kazna_zatvor | 21 |
| novcana_kazna_prekrsaj | 18 |
| novcana_kazna_zastitna_mera | 12 |
| novcana_kazna_privredni_prestup | 6 |
| privredni_prestup_prekrsaj_krivicno_delo | 6 |
| disciplinska_mera | 5 |
| disciplinska_sankcija | 5 |
| disciplinska_odgovornost | 5 |
| novcana_kaznaprekrsaj | 4 |
| administrativna_mera | 4 |
| nistavost | 3 |
| pravna_posledica | 3 |
| oduzimanje_ovlascenja | 3 |
| novcana_kazna_prekrsaj_zastitna_mera | 3 |
| zabrana_polaganja_ispita | 3 |
| novcana_kazna_i_zastitna_mera | 3 |
| odgovornost_za_stetu | 3 |
| None | 3 |
| neuspeh_na_ispitu | 3 |
| novcana_kazna_rad_u_javnom_interesu | 3 |
| finansijska_sankcija | 3 |
| oduzimanje_licence | 3 |
| tuzba_za_naknadu_stete | 3 |
| administrativna_sankcija | 2 |

### subject.entity_type

| Value | Count |
| --- | --- |
| DOC | 60 |
| LAW | 38 |
| TIME | 20 |
| EVENT | 13 |
| ORG_PER | 13 |
| ACTION | 11 |
| None | 8 |
| ACT | 7 |
| PROCEDURE | 4 |
| MONEY | 4 |
| DATE | 3 |
| PER_ORG | 3 |
| TERRITORY | 2 |
| PROC | 2 |
| FINANCE | 2 |
| LEGAL | 1 |
| PERSON | 1 |
| ORG-PER | 1 |
| PER_ORD | 1 |
| ORG/PER | 1 |
| LEGAL_ACT | 1 |
| CONTRACT | 1 |
| DECISION | 1 |

## Next Phase Priority

- Normalize action.action_type, action.modality, norm_polarity, hierarchy_level, subject.entity_type, sanction.type.
- Resolve generic institutions using ministries_dictionary and later institutions_dictionary.
- Patch schema shape problems: object as string/missing object.normalized/type mismatches.
- Fix or regenerate possible mojibake cases.
- Patch conditional_without_conditions by copying conditional.condition_text into conditions when safe.
