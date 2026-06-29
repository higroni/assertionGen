# Assertion Validation Report

Generated: `2026-06-28T10:25:54`
Target root: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`

## Summary

| Metric | Value |
| --- | --- |
| Files scanned | 7053 |
| Valid JSON files | 7053 |
| Invalid JSON files | 0 |
| Non-list JSON files | 0 |
| Assertions | 74314 |
| Invalid assertion items | 0 |

## Issue Counts

| Code | Count |
| --- | --- |
| conditional_without_conditions | 34 |
| generic_institution | 2271 |
| missing_field | 11527 |
| possible_mojibake | 27 |
| sanction_without_text | 1 |
| type_error | 26 |
| unknown_discrete_value | 22993 |

## Empty Fields

| Field | Count | Percent of assertions |
| --- | --- | --- |
| sanction.amount | 73461 | 98.85% |
| sanction.text | 73228 | 98.54% |
| sanction.type | 73226 | 98.54% |
| legal_effect.modifies | 72751 | 97.90% |
| exceptions | 71450 | 96.15% |
| legal_effect.terminates | 71339 | 96.00% |
| temporal.effective_date | 70022 | 94.22% |
| temporal.deadline_days | 62945 | 84.70% |
| scope.time | 61624 | 82.92% |
| conditional.condition_text | 60021 | 80.77% |
| conditions | 59590 | 80.19% |
| references.internal | 59067 | 79.48% |
| legal_effect.defines | 58636 | 78.90% |
| scope.procedure | 58231 | 78.36% |
| temporal.deadline_text | 54513 | 73.35% |
| scope.territory | 52262 | 70.33% |
| references.external | 51753 | 69.64% |
| scope.persons | 45163 | 60.77% |
| scope.institutions | 45076 | 60.66% |
| subject.legal_role | 26280 | 35.36% |
| legal_effect.creates | 26258 | 35.33% |
| legal_areas | 4024 | 5.41% |
| hierarchy_level | 1441 | 1.94% |
| article_num | 567 | 0.76% |
| object.text | 477 | 0.64% |
| object.normalized | 346 | 0.47% |
| action.action_type | 63 | 0.08% |
| norm_polarity | 40 | 0.05% |
| references | 12 | 0.02% |
| action.lemma | 7 | 0.01% |
| action.verb | 7 | 0.01% |
| subject.entity_type | 4 | 0.01% |
| subject.normalized | 3 | 0.00% |
| object | 3 | 0.00% |
| subject.text | 2 | 0.00% |
| source_text | 1 | 0.00% |

## Unknown Discrete Values

| Field | Value | Count |
| --- | --- | --- |
| action.action_type | definition | 2823 |
| action.action_type | competence | 2809 |
| action.action_type | obligation | 2651 |
| action.action_type | permission | 2368 |
| action.action_type | terminacija | 759 |
| action.action_type | kompetencija | 477 |
| action.action_type | sanction | 435 |
| action.action_type | prohibition | 172 |
| action.action_type | modifikacija | 82 |
| action.action_type | termination | 80 |
| action.action_type | terminates | 76 |
| action.action_type | modifies | 22 |
| action.action_type | temporal | 20 |
| action.action_type | ukidanje | 19 |
| action.action_type | kompetenca | 14 |
| action.action_type | norma | 10 |
| action.action_type | modification | 8 |
| action.action_type | procedure | 8 |
| action.action_type | izuzetak | 7 |
| action.action_type | legal_effect | 6 |
| action.modality | obligation | 4080 |
| action.modality | obaveza | 1615 |
| action.modality | dovoljeno | 1590 |
| action.modality | permission | 736 |
| action.modality | prohibition | 159 |
| action.modality | zabrana | 78 |
| action.modality | dopušteno | 66 |
| action.modality | competence | 53 |
| action.modality | dopusteno | 51 |
| action.modality | obligatorno | 47 |
| action.modality | definition | 34 |
| action.modality | sanction | 19 |
| action.modality | obligacija | 17 |
| action.modality | definisano | 14 |
| action.modality | pravo | 12 |
| action.modality | kompetencija | 10 |
| action.modality | nie_definisano | 9 |
| action.modality | sankcija | 8 |
| action.modality | definicija | 5 |
| action.modality | permitovano | 5 |
| hierarchy_level | agreement | 20 |
| hierarchy_level | code | 13 |
| hierarchy_level | other | 12 |
| hierarchy_level | competence | 7 |
| hierarchy_level | 'law, plan or strategy implied' | 1 |
| hierarchy_level | 'plan, strateški dokument implied' | 1 |
| norm_polarity | terminates | 376 |
| norm_polarity | termination | 237 |
| norm_polarity | terminacija | 104 |
| norm_polarity | modification | 29 |
| norm_polarity | modifies | 17 |
| norm_polarity | temporal | 8 |
| norm_polarity | legal_effect | 6 |
| norm_polarity | norma | 6 |
| norm_polarity | modifikacija | 3 |
| norm_polarity | terminating | 2 |
| norm_polarity | procedure | 2 |
| norm_polarity | terminus | 2 |
| norm_polarity | effect | 1 |
| norm_polarity | kompetencija | 1 |
| norm_polarity | terminate | 1 |
| norm_polarity | prestanak | 1 |
| norm_polarity | normativni_akt | 1 |
| norm_polarity | terminated | 1 |
| norm_polarity | terminacja | 1 |
| norm_polarity | terminatio | 1 |
| sanction.type | prohibition | 24 |
| sanction.type | novcana_kazna_zatvor | 21 |
| sanction.type | novcana_kazna_prekrsaj | 18 |
| sanction.type | novcana_kazna_zastitna_mera | 12 |
| sanction.type | novcana_kazna_privredni_prestup | 6 |
| sanction.type | privredni_prestup_prekrsaj_krivicno_delo | 6 |
| sanction.type | disciplinska_mera | 5 |
| sanction.type | disciplinska_sankcija | 5 |
| sanction.type | disciplinska_odgovornost | 5 |
| sanction.type | novcana_kaznaprekrsaj | 4 |
| sanction.type | administrativna_mera | 4 |
| sanction.type | nistavost | 3 |
| sanction.type | pravna_posledica | 3 |
| sanction.type | oduzimanje_ovlascenja | 3 |
| sanction.type | novcana_kazna_prekrsaj_zastitna_mera | 3 |
| sanction.type | zabrana_polaganja_ispita | 3 |
| sanction.type | novcana_kazna_i_zastitna_mera | 3 |
| sanction.type | odgovornost_za_stetu | 3 |
| sanction.type | None | 3 |
| sanction.type | neuspeh_na_ispitu | 3 |
| subject.entity_type | DOC | 60 |
| subject.entity_type | LAW | 38 |
| subject.entity_type | TIME | 20 |
| subject.entity_type | EVENT | 13 |
| subject.entity_type | ORG_PER | 13 |
| subject.entity_type | ACTION | 11 |
| subject.entity_type | None | 8 |
| subject.entity_type | ACT | 7 |
| subject.entity_type | PROCEDURE | 4 |
| subject.entity_type | MONEY | 4 |
| subject.entity_type | DATE | 3 |
| subject.entity_type | PER_ORG | 3 |
| subject.entity_type | TERRITORY | 2 |
| subject.entity_type | PROC | 2 |
| subject.entity_type | FINANCE | 2 |
| subject.entity_type | LEGAL | 1 |
| subject.entity_type | PERSON | 1 |
| subject.entity_type | ORG-PER | 1 |
| subject.entity_type | PER_ORD | 1 |
| subject.entity_type | ORG/PER | 1 |

## Discrete Value Distributions

### action.action_type

| Value | Count | Percent |
| --- | --- | --- |
| obaveza | 35851 | 48.24% |
| definicija | 18436 | 24.81% |
| dovoljeno | 3803 | 5.12% |
| zabrana | 3228 | 4.34% |
| definition | 2823 | 3.80% |
| competence | 2809 | 3.78% |
| obligation | 2651 | 3.57% |
| permission | 2368 | 3.19% |
| terminacija | 759 | 1.02% |
| kompetencija | 477 | 0.64% |
| sanction | 435 | 0.59% |
| prohibition | 172 | 0.23% |
| modifikacija | 82 | 0.11% |
| termination | 80 | 0.11% |
| terminates | 76 | 0.10% |
|  | 63 | 0.08% |
| modifies | 22 | 0.03% |
| temporal | 20 | 0.03% |
| ukidanje | 19 | 0.03% |
| kompetenca | 14 | 0.02% |

### action.modality

| Value | Count | Percent |
| --- | --- | --- |
| nije_definisano | 53239 | 71.64% |
| obavezno | 8088 | 10.88% |
| obligation | 4080 | 5.49% |
| zabranjeno | 3073 | 4.14% |
| obaveza | 1615 | 2.17% |
| dovoljeno | 1590 | 2.14% |
| dozvoljeno | 1195 | 1.61% |
| permission | 736 | 0.99% |
| prohibition | 159 | 0.21% |
| zabrana | 78 | 0.10% |
| dopušteno | 66 | 0.09% |
| competence | 53 | 0.07% |
| dopusteno | 51 | 0.07% |
| obligatorno | 47 | 0.06% |
| definition | 34 | 0.05% |
| sanction | 19 | 0.03% |
| obligacija | 17 | 0.02% |
| definisano | 14 | 0.02% |
| pravo | 12 | 0.02% |
| kompetencija | 10 | 0.01% |

### action.negation

| Value | Count | Percent |
| --- | --- | --- |
| False | 72007 | 96.90% |
| True | 2307 | 3.10% |

### conditional.is_conditional

| Value | Count | Percent |
| --- | --- | --- |
| False | 60021 | 80.77% |
| True | 14293 | 19.23% |

### hierarchy_level

| Value | Count | Percent |
| --- | --- | --- |
| bylaw | 29988 | 40.35% |
| law | 20247 | 27.25% |
| decision | 18535 | 24.94% |
| rulebook | 3753 | 5.05% |
|  | 1441 | 1.94% |
| constitution | 296 | 0.40% |
| agreement | 20 | 0.03% |
| code | 13 | 0.02% |
| other | 12 | 0.02% |
| competence | 7 | 0.01% |
| 'law, plan or strategy implied' | 1 | 0.00% |
| 'plan, strateški dokument implied' | 1 | 0.00% |

### norm_polarity

| Value | Count | Percent |
| --- | --- | --- |
| obligation | 39605 | 53.29% |
| definition | 19415 | 26.13% |
| permission | 6463 | 8.70% |
| competence | 3980 | 5.36% |
| prohibition | 3422 | 4.60% |
| sanction | 589 | 0.79% |
| terminates | 376 | 0.51% |
| termination | 237 | 0.32% |
| terminacija | 104 | 0.14% |
|  | 40 | 0.05% |
| modification | 29 | 0.04% |
| modifies | 17 | 0.02% |
| temporal | 8 | 0.01% |
| legal_effect | 6 | 0.01% |
| norma | 6 | 0.01% |
| modifikacija | 3 | 0.00% |
| terminating | 2 | 0.00% |
| procedure | 2 | 0.00% |
| terminus | 2 | 0.00% |
| effect | 1 | 0.00% |

### sanction.exists

| Value | Count | Percent |
| --- | --- | --- |
| False | 73236 | 98.55% |
| True | 1078 | 1.45% |

### sanction.type

| Value | Count | Percent |
| --- | --- | --- |
|  | 73226 | 98.54% |
| novcana_kazna | 617 | 0.83% |
| sanction | 88 | 0.12% |
| prekrsaj | 40 | 0.05% |
| zatvor | 37 | 0.05% |
| prohibition | 24 | 0.03% |
| novcana_kazna_zatvor | 21 | 0.03% |
| novcana_kazna_prekrsaj | 18 | 0.02% |
| zastitna_mera | 17 | 0.02% |
| novcana_kazna_zastitna_mera | 12 | 0.02% |
| novcana_kazna_privredni_prestup | 6 | 0.01% |
| privredni_prestup_prekrsaj_krivicno_delo | 6 | 0.01% |
| disciplinska_mera | 5 | 0.01% |
| disciplinska_sankcija | 5 | 0.01% |
| disciplinska_odgovornost | 5 | 0.01% |
| novcana_kaznaprekrsaj | 4 | 0.01% |
| administrativna_mera | 4 | 0.01% |
| nistavost | 3 | 0.00% |
| pravna_posledica | 3 | 0.00% |
| oduzimanje_ovlascenja | 3 | 0.00% |

### subject.entity_type

| Value | Count | Percent |
| --- | --- | --- |
| OTHER | 39342 | 52.94% |
| ORG | 20399 | 27.45% |
| PER | 14371 | 19.34% |
| DOC | 60 | 0.08% |
| LAW | 38 | 0.05% |
| TIME | 20 | 0.03% |
| EVENT | 13 | 0.02% |
| ORG_PER | 13 | 0.02% |
| ACTION | 11 | 0.01% |
| None | 8 | 0.01% |
| ACT | 7 | 0.01% |
|  | 4 | 0.01% |
| PROCEDURE | 4 | 0.01% |
| MONEY | 4 | 0.01% |
| DATE | 3 | 0.00% |
| PER_ORG | 3 | 0.00% |
| TERRITORY | 2 | 0.00% |
| PROC | 2 | 0.00% |
| FINANCE | 2 | 0.00% |
| LEGAL | 1 | 0.00% |


## Normalization Candidates Preview

### action.action_type

| Value | Count |
| --- | --- |
| obaveza | 35851 |
| definicija | 18436 |
| dovoljeno | 3803 |
| zabrana | 3228 |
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

### action.modality

| Value | Count |
| --- | --- |
| nije_definisano | 53239 |
| obavezno | 8088 |
| obligation | 4080 |
| zabranjeno | 3073 |
| obaveza | 1615 |
| dovoljeno | 1590 |
| dozvoljeno | 1195 |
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

### hierarchy_level

| Value | Count |
| --- | --- |
| bylaw | 29988 |
| law | 20247 |
| decision | 18535 |
| rulebook | 3753 |
| constitution | 296 |
| agreement | 20 |
| code | 13 |
| other | 12 |
| competence | 7 |
| 'law, plan or strategy implied' | 1 |
| 'plan, strateški dokument implied' | 1 |

### legal_areas

| Value | Count |
| --- | --- |
| javni prihodi | 4907 |
| privredno pravo | 4482 |
| zaštita prirode | 3941 |
| životna sredina | 3886 |
| uprava | 3007 |
| finansijsko poslovanje | 2628 |
| državno uređenje | 2450 |
| radni odnosi | 2282 |
| pravosuđe | 2236 |
| prostorno planiranje | 2224 |
| finansijsko pravo | 1734 |
| državna uprava | 1733 |
| finansije | 1676 |
| zaštita životne sredine | 1531 |
| carinska tarifa | 1502 |
| monetarni sistem | 1375 |
| porezi | 1372 |
| upravno pravo | 1257 |
| odbrana | 1241 |
| budžetski sistem | 980 |

### norm_polarity

| Value | Count |
| --- | --- |
| obligation | 39605 |
| definition | 19412 |
| permission | 6455 |
| competence | 3980 |
| prohibition | 3378 |
| sanction | 589 |
| terminates | 376 |
| termination | 237 |
| terminacija | 104 |
| zabrana | 44 |
| modification | 29 |
| modifies | 17 |
| dovoljeno | 8 |
| temporal | 8 |
| legal_effect | 6 |
| norma | 6 |
| modifikacija | 3 |
| definicija | 3 |
| terminating | 2 |
| procedure | 2 |

### sanction.type

| Value | Count |
| --- | --- |
| novčana kazna | 617 |
| sankcija | 53 |
| prekršaj | 40 |
| zatvor | 37 |
| sanction | 30 |
| zabrana | 24 |
| novčana kazna, zatvor | 21 |
| novčana kazna, prekršaj | 18 |
| zaštitna mera | 17 |
| novčana kazna, zaštitna mera | 12 |
| novčana kazna, privredni prestup | 6 |
| disciplinska mera | 5 |
| kazna | 5 |
| disciplinska sankcija | 5 |
| disciplinska odgovornost | 5 |
| novčana kazna/prekršaj | 4 |
| administrativna mera | 4 |
| privredni prestup, prekršaj, krivično delo | 4 |
| ništavost | 3 |
| pravna posledica | 3 |

### scope.institutions

| Value | Count |
| --- | --- |
| Vlada Republike Srbije | 810 |
| Narodna banka Srbije | 582 |
| Ministarstvo unutrašnjih poslova | 572 |
| Društvo | 561 |
| Komisija | 471 |
| vlada | 460 |
| Vlada | 459 |
| narodna banka srbije | 377 |
| Republika Srbija | 365 |
| nadležni organ | 356 |
| Ministarstvo | 343 |
| ministarstvo | 340 |
| Upravljač | 335 |
| carinski organi država članica | 309 |
| Ministarstvo finansija | 294 |
| komisija | 294 |
| Poreska uprava | 285 |
| Komisija za hartije od vrednosti | 282 |
| Republička izborna komisija | 279 |
| Radna grupa | 274 |

### scope.persons

| Value | Count |
| --- | --- |
| zaposleni | 443 |
| pravna lica | 398 |
| preduzetnici | 324 |
| podnosilac zahteva | 304 |
| fizička lica | 278 |
| kandidat | 275 |
| imalac obavezujuće tarifne informacije | 269 |
| pravno lice | 249 |
| preduzetnik | 248 |
| korisnici | 240 |
| korisnik | 227 |
| banka | 226 |
| posetioci | 219 |
| javnost | 212 |
| fizičko lice | 204 |
| proizvođači | 200 |
| direktor društva | 176 |
| proizvođač | 175 |
| poslodavac | 174 |
| građani | 161 |

### scope.procedure

| Value | Count |
| --- | --- |
| izrada Strateške procene | 70 |
| vođenje evidencije | 63 |
| podnošenje zahteva | 50 |
| postupak overavanja | 47 |
| objavljivanje u Službenom glasniku Republike Srbije | 46 |
| disciplinski postupak | 45 |
| dostavljanje izveštaja | 41 |
| polaganje stručnog ispita | 40 |
| polaganje ispita | 36 |
| postupak javne nabavke | 35 |
| izveštavanje | 34 |
| javni uvid | 34 |
| razmatranje Izveštaja o strateškoj proceni | 34 |
| inspekcijski nadzor | 32 |
| postupku | 32 |
| upis u registar | 32 |
| podnošenje poreske prijave | 32 |
| objavljivanje odluke | 31 |
| objavljivanje u Službenom glasniku | 29 |
| podnošenje prijave | 28 |

### scope.territory

| Value | Count |
| --- | --- |
| Republika Srbija | 11867 |
| republika srbija | 1845 |
| države članice Evropske unije | 563 |
| Savezna Republika Jugoslavija | 154 |
| države članice EU | 131 |
| teritorija Republike Srbije | 100 |
| u Republici Srbiji | 78 |
| zaštićeno područje | 77 |
| Srbija | 71 |
| države članice Evropskih zajednica | 66 |
| područje Spomenika prirode | 61 |
| Socijalistička Federativna Republika Jugoslavija | 61 |
| Beograd | 59 |
| Jugoslavija | 59 |
| teritorija republike srbije | 54 |
| Kosovo i Metohija | 53 |
| države članice Evropske zajednice | 50 |
| inostranstvo | 49 |
| republika Srbija | 42 |
| kosovo i metohija | 39 |

### subject.entity_type

| Value | Count |
| --- | --- |
| OTHER | 39342 |
| ORG | 20399 |
| PER | 14371 |
| DOC | 60 |
| LAW | 38 |
| TIME | 20 |
| EVENT | 13 |
| ORG_PER | 13 |
| ACTION | 11 |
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

### subject.legal_role

| Value | Count |
| --- | --- |
| adresat obaveze | 3135 |
| obveznik | 710 |
| adresat zabrane | 703 |
| adresat prava | 660 |
| pravni akt | 654 |
| propis | 548 |
| adresat obaveza | 475 |
| podnosilac zahteva | 411 |
| pravno lice | 397 |
| organ | 365 |
| osnivač | 357 |
| akt | 349 |
| subjekt | 323 |
| direktor | 285 |
| adresat | 279 |
| nadležni organ | 255 |
| upravljač | 245 |
| korisnik prava | 240 |
| objekat zaštite | 238 |
| postupak | 237 |


## Possible Mojibake

| File | Assertion count |
| --- | --- |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000651.json | 11 |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\1. Sud\000007.json | 10 |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001070.json | 2 |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000637.json | 1 |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\13. Izbori, referendum i narodna inicijativa\000911.json | 1 |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000384.json | 1 |
| D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000396.json | 1 |

## Sample Issues

| Severity | Code | Assertion | File | Message |
| --- | --- | --- | --- | --- |
| warning | generic_institution | 1_000001_2_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\1. Ustav\000001.json | scope.institutions contains generic institution: 'organ' |
| warning | unknown_discrete_value | 1_000004_21_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\1. Ustav\000004.json | action.modality has non-canonical value: 'obaveza' |
| warning | unknown_discrete_value | 1_000004_32_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\1. Ustav\000004.json | action.modality has non-canonical value: 'dovoljeno' |
| warning | generic_institution | 1_000004_32_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\1. Ustav\000004.json | scope.institutions contains generic institution: 'sud' |
| warning | unknown_discrete_value | 1_000004_58_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\1. Ustav\000004.json | action.modality has non-canonical value: 'dovoljeno' |
| warning | unknown_discrete_value | 1_000004_202_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\1. Ustav\000004.json | action.modality has non-canonical value: 'dovoljeno' |
| warning | unknown_discrete_value | 1_000541_25_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\10. Zaštitnik građana\000541.json | action.modality has non-canonical value: 'dovoljeno' |
| warning | unknown_discrete_value | 1_000541_28_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\10. Zaštitnik građana\000541.json | action.modality has non-canonical value: 'dovoljeno' |
| warning | unknown_discrete_value | 1_000544_2_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\10. Zaštitnik građana\000544.json | action.modality has non-canonical value: 'dovoljeno' |
| error | missing_field | 1_000551_2_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_2_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| warning | generic_institution | 1_000551_2_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | scope.institutions contains generic institution: 'opština' |
| error | missing_field | 1_000551_2_005 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_2_005 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_2_006 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_2_006 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_2_007 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_2_007 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| warning | generic_institution | 1_000551_3_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | scope.institutions contains generic institution: 'opština' |
| warning | generic_institution | 1_000551_3_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | scope.institutions contains generic institution: 'grad' |
| error | missing_field | 1_000551_4_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_4_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_5_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_5_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_5_004 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_5_004 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_6_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_6_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| warning | generic_institution | 1_000551_7_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | scope.institutions contains generic institution: 'opština' |
| error | missing_field | 1_000551_7_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_7_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_7_005 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_7_005 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_7_008 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_7_008 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_8_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_8_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_8_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_8_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_8_003 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_8_003 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000551_9_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | Missing field: object |
| error | type_error | 1_000551_9_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000551.json | object should be an object |
| error | missing_field | 1_000552_1_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | Missing field: object.normalized |
| error | missing_field | 1_000552_1_002 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | Missing field: object.normalized |
| error | missing_field | 1_000552_1_003 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | Missing field: object.normalized |
| warning | generic_institution | 1_000552_1_003 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | scope.institutions contains generic institution: 'opština' |
| error | missing_field | 1_000552_1_004 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | Missing field: object.normalized |
| warning | generic_institution | 1_000552_1_004 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | scope.institutions contains generic institution: 'organ' |
| error | missing_field | 1_000552_2_001 | D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000552.json | Missing field: object.normalized |
