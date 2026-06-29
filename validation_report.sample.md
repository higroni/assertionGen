# Assertion Validation Report

Generated: `2026-06-28T09:13:17`
Target root: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`

## Summary

| Metric | Value |
| --- | --- |
| Files scanned | 100 |
| Valid JSON files | 100 |
| Invalid JSON files | 0 |
| Non-list JSON files | 0 |
| Assertions | 1313 |
| Invalid assertion items | 0 |

## Issue Counts

| Code | Count |
| --- | --- |
| generic_institution | 33 |
| missing_field | 237 |
| type_error | 15 |
| unknown_discrete_value | 86 |

## Empty Fields

| Field | Count | Percent of assertions |
| --- | --- | --- |
| sanction.amount | 1313 | 100.00% |
| sanction.type | 1303 | 99.24% |
| sanction.text | 1303 | 99.24% |
| exceptions | 1298 | 98.86% |
| legal_effect.modifies | 1291 | 98.32% |
| legal_effect.terminates | 1286 | 97.94% |
| temporal.deadline_days | 1277 | 97.26% |
| temporal.deadline_text | 1273 | 96.95% |
| scope.procedure | 1258 | 95.81% |
| scope.persons | 1253 | 95.43% |
| scope.territory | 1245 | 94.82% |
| references.internal | 1241 | 94.52% |
| temporal.effective_date | 1232 | 93.83% |
| legal_effect.creates | 1206 | 91.85% |
| scope.time | 1194 | 90.94% |
| conditional.condition_text | 1130 | 86.06% |
| conditions | 1129 | 85.99% |
| references.external | 1022 | 77.84% |
| scope.institutions | 956 | 72.81% |
| legal_effect.defines | 870 | 66.26% |

## Unknown Discrete Values

| Field | Value | Count |
| --- | --- | --- |
| action.action_type | prestanak_važenja | 1 |
| action.modality | dovoljeno | 34 |
| action.modality | obaveza | 13 |
| action.modality | dopusteno | 4 |
| action.modality | dopušteno | 3 |
| subject.entity_type | DOC | 23 |
| subject.entity_type | ACT | 6 |
| subject.entity_type | LEGAL | 1 |
| subject.entity_type | EVENT | 1 |

## Discrete Value Distributions

### action.action_type

| Value | Count | Percent |
| --- | --- | --- |
| obaveza | 648 | 49.35% |
| definicija | 440 | 33.51% |
| dovoljeno | 170 | 12.95% |
| zabrana | 54 | 4.11% |
| prestanak_važenja | 1 | 0.08% |

### action.modality

| Value | Count | Percent |
| --- | --- | --- |
| nije_definisano | 1212 | 92.31% |
| dovoljeno | 34 | 2.59% |
| zabranjeno | 30 | 2.28% |
| obavezno | 17 | 1.29% |
| obaveza | 13 | 0.99% |
| dopusteno | 4 | 0.30% |
| dopušteno | 3 | 0.23% |

### action.negation

| Value | Count | Percent |
| --- | --- | --- |
| False | 1275 | 97.11% |
| True | 38 | 2.89% |

### conditional.is_conditional

| Value | Count | Percent |
| --- | --- | --- |
| False | 1130 | 86.06% |
| True | 183 | 13.94% |

### hierarchy_level

| Value | Count | Percent |
| --- | --- | --- |
| law | 1077 | 82.03% |
| decision | 94 | 7.16% |
| constitution | 92 | 7.01% |
| rulebook | 50 | 3.81% |

### norm_polarity

| Value | Count | Percent |
| --- | --- | --- |
| obligation | 648 | 49.35% |
| definition | 428 | 32.60% |
| permission | 170 | 12.95% |
| prohibition | 57 | 4.34% |
| sanction | 10 | 0.76% |

### sanction.exists

| Value | Count | Percent |
| --- | --- | --- |
| False | 1303 | 99.24% |
| True | 10 | 0.76% |

### sanction.type

| Value | Count | Percent |
| --- | --- | --- |
|  | 1303 | 99.24% |
| zatvor | 6 | 0.46% |
| sanction | 4 | 0.30% |

### subject.entity_type

| Value | Count | Percent |
| --- | --- | --- |
| ORG | 637 | 48.51% |
| OTHER | 352 | 26.81% |
| PER | 293 | 22.32% |
| DOC | 23 | 1.75% |
| ACT | 6 | 0.46% |
| LEGAL | 1 | 0.08% |
| EVENT | 1 | 0.08% |


## Normalization Candidates Preview

### action.action_type

| Value | Count |
| --- | --- |
| obaveza | 648 |
| definicija | 440 |
| dovoljeno | 170 |
| zabrana | 54 |
| prestanak_važenja | 1 |

### action.modality

| Value | Count |
| --- | --- |
| nije_definisano | 1212 |
| dovoljeno | 34 |
| zabranjeno | 30 |
| obavezno | 17 |
| obaveza | 13 |
| dopusteno | 4 |
| dopušteno | 3 |

### hierarchy_level

| Value | Count |
| --- | --- |
| law | 1077 |
| decision | 94 |
| constitution | 92 |
| rulebook | 50 |

### legal_areas

| Value | Count |
| --- | --- |
| državna uprava | 687 |
| ustavno pravo | 39 |
| uprava | 39 |
| javno preduzeće | 37 |
| javna uprava | 34 |
| radni odnosi | 26 |
| lokalna samouprava | 22 |
| finansije | 21 |
| međunarodni odnosi | 20 |
| organizacija rada | 18 |
| državno uređenje | 17 |
| zdravstvena politika | 16 |
| kancelarijsko poslovanje | 15 |
| zdravstvo | 14 |
| evropske integracije | 14 |
| bezbednost | 14 |
| upravno organizovanje | 13 |
| upravno pravo | 12 |
| antikorupcija | 12 |
| pravo civilnog društva | 12 |

### norm_polarity

| Value | Count |
| --- | --- |
| obligation | 648 |
| definition | 428 |
| permission | 170 |
| prohibition | 57 |
| sanction | 10 |

### sanction.type

| Value | Count |
| --- | --- |
| zatvor | 6 |
| sankcija | 4 |

### scope.institutions

| Value | Count |
| --- | --- |
| Ministarstvo unutrašnjih poslova | 25 |
| Ministarstvo građevinarstva | 21 |
| Ministarstvo finansija | 19 |
| opština | 12 |
| Vlada | 7 |
| Ministarstvo pravde | 7 |
| Ministarstvo poljoprivrede | 6 |
| Ministarstvo državne uprave i lokalne samouprave | 6 |
| Ministarstvo spoljnih poslova | 6 |
| Ministarstvo zdravlja | 6 |
| Ministarstvo za rad | 6 |
| organ | 5 |
| Ministarstvo za evropske integracije | 5 |
| agencija | 5 |
| Ministarstvo trgovine | 4 |
| Ministarstvo | 4 |
| komisija koju obrazuje Zaštitnik građana | 3 |
| Ministarstvo za ljudska i manjinska prava i društveni dijalog | 3 |
| Ministarstvo prosvete | 3 |
| zavod za statistiku | 3 |

### scope.persons

| Value | Count |
| --- | --- |
| lice | 3 |
| lice koje predaje dužnost | 3 |
| lice lice adresat zabrane ne može vršiti moći vršiti državnu ili javnu funkciju koja je u sukobu sa njegovim drugim funkcijama | 1 |
| lice se bira birati se na vreme od osam godina | 1 |
| državljanin Republike Srbije koji ispunjava sledeće uslove: 1) da ima stečeno visoko obrazovanje na osnovnim akademskim studijama u obimu od najmanje 240 ESPB bodova ili visoko obrazovanje stečeno na osnovnim studijama u trajanju od najmanje četiri godine | 1 |
| državljanin Republike Srbije koji ispunjava određene uslove: stečeno visoko obrazovanje | 1 |
| državljanin republike srbije sa stečenim visokim obrazovanjem | 1 |
| pravno lice | 1 |
| pravno lice svako fizičko ili pravno lice podnosilac pritužbe može podneti moći podneti pritužbu Zaštitniku građana zbog povrede ljudskog ili manjinskog prava i sloboda aktom | 1 |
| lice zamenik zaštitnika pomoćnik zaštitnika za materijalno finansijske poslove pomoćnik zaštitnika za opšte poslove ili drugo lice | 1 |
| zaposleni na radnim mestima u Kabinetu Zaštitnika građana zasnivaju radni odnos na određeno vreme do kraja mandata zaštitnika | 1 |
| zaposleni na radnim mestima u Kabinetu Zaštitnika građana šef kabineta i zaposleni na radnim mestima u kabinetu zaštitnika građana zaposleni zasnivaju radni odnos zasnovati radni odnos na određeno vreme do kraja mandata zaštitnika radni odnos na određeno vreme do kraja mandata zaštitnika | 1 |
| zaposleni na položaju postavlja i razrešava postaviti i razrešiti zaštitnik zaštitnik | 1 |
| lice postavljeno lice zaštitnik građana državni službenik stručna služba zaštitnik građana drugo angažovano lice neophodno radi identifikacija prilikom obavljanje posao nadležnost zaštitnik građana | 1 |
| lice koje on ovlasti | 1 |
| lice koje on ovlasti izdati overiti | 1 |
| lice sa izjašnjenjem o nestanku | 1 |
| lice zaštitnik građana ovlašćeno lice | 1 |
| lice Zaštitnik građana izuzev službena legitimacija Zaštitnik građana koju izdaje i overava ovlašćeno lice | 1 |
| korisnik legitimacije koriste koristiti službenu legitimaciju za identifikovanje prilikom obavljanja službenih radnji Zaštitnika građana i ne mogu da je koriste u druge svrhe službena legitimacija identifikovanje prilikom obavljanje službeni radnja zaštitnik građana ne može korišćenje druge svrhe | 1 |

### scope.procedure

| Value | Count |
| --- | --- |
| postupku izrade pregovaračkih pozicija učestvuju: | 2 |
| postupku i način njihove provere | 2 |
| postupak pred Zaštitnikom građana kao nezavisnim državnim organom koji štiti prava građana i kontroliše rad organa državne uprave, organa nadležnog za pravnu zaštitu imovinskih prava i interesa Republike Srbije, kao i drugih organa i organizacija, preduzeća i ustanova kojima su poverena javna ovlašćenja (u daljem tekstu: organi uprave) | 1 |
| postupku koji vodi Zaštitnik građana | 1 |
| postupak po pritužbi građana ili po sopstvenoj inicijativi | 1 |
| postupak Zaštitnika građana u roku koji odredi, koji ne može biti duži od 15 dana | 1 |
| postupak, te da mu omoguće pristup prostorijama, u skladu sa Zakonom o Zaštitniku građana | 1 |
| postupak koji vodi, odnosno za ostvarenje cilja njegovog preventivnog delovanja, bez obzira na stepen njihove tajnosti, osim kada je to u suprotnosti sa zakonom | 1 |
| Postupak utvrđivanja potreba za stručnim usavršavanjem državnih službenika Zaštitnika građana koje je zasnovano na programima posebnog stručnog usavršavanja počinje 1 | 1 |
| postupku pripreme propisa na predloge zakona i drugih propisa, ako se njima uređuju pitanja koja su od značaja za zaštitu socijalnih i kulturnih prava, ekonomskih i imovinskih prava i prava lica lišenih slobode kao i kod pripremanja predloga za pokretanje postupka pred Ustavnim sudom za ocenu ustavnosti i zakonitosti zakona, drugih propisa i opštih akata, analiza i ocena stanja u različitim oblastima prava lica lišenih slobode, odnosno obrada slučajeve od posebnog značaja i drugi poslovi iz delokruga rada Sektora | 1 |
| upravni postupak u oblastima iz delokruga ministarstva, u skladu sa zakonom | 1 |
| postupku i preduzimaju upravne radnje, organi državne uprave dužni su da koriste ona sredstva koja su za stranku najpovoljnija ako se i njima postižu svrha i cilj zakona | 1 |
| inspekcijski nadzor neposrednim uvidom u poslovanje i postupanje fizičkih i pravnih lica i izriču mere na koje su ovlašćeni inspekcijski nadzor neposrednim uvidom u poslovanje i postupanje fizička i pravna lica i izriču mere na koje su ovlašćeni | 1 |
| postupak istupanja odnosno odustajanja od sporazuma, prava i obaveze zaposlenih kao i druga pitanja od značaja za osnivanje, rad i prestanak rada, u skladu sa zakonom | 1 |
| postupku, nadležni organi jedinica lokalne samouprave zadržavaju svoju nadležnost u drugostepenom postupku, u skladu sa zakonom | 1 |
| postupku, u skladu sa zakonom | 1 |
| upravni postupak rešavajući o pravima, obavezama i pravnim interesima stranaka | 1 |
| postupku podnosioci u postupku stranka u postupku podnose podneti podneske i drugi dokumentarni materijal elektronskim putem, neposredno u pisarnici organa i putem pošte podneske i drugi dokumentarni materijal elektronskim putem neposredno u pisarnici organa i putem poste | 1 |
| postupku jedinstvena identifikaciona oznaka predmeta i drugi podaci o postupku | 1 |
| postupak za obnavljanje | 1 |

### scope.territory

| Value | Count |
| --- | --- |
| u Republici Srbiji | 14 |
| na teritoriji Republike Srbije | 5 |
| u Republici Srbiji (u daljem tekstu: Koordinaciono telo) | 5 |
| grada Beograda | 4 |
| na području upravnog okruga a obrazovane su za područje šire ili uže od područja upravnog okruga | 4 |
| autonomne pokrajine | 3 |
| u Republici Srbiji („Službeni glasnik RS” | 3 |
| autonomne pokrajine ili jedinice lokalne samouprave | 2 |
| u Republici Srbiji za period 2022–2027 | 2 |
| u Republici Srbiji za period 2023–2027 | 2 |
| na teritoriji Republike Srbije teritorija republika srbija | 1 |
| U Republici Srbiji u službenoj upotrebi su srpski jezik i ćiriličko pismo | 1 |
| u Republici Srbiji moraju biti saglasni sa Ustavom | 1 |
| opštine Preševo | 1 |
| autonomne pokrajine i jedinica lokalne samouprave | 1 |
| autonomne pokrajine opštine gradovi grad beograd javna preduzeća ustanove javne agencije druge organizacije | 1 |
| opštine odnosno grada | 1 |
| grada Beograda u poverenom delokrugu | 1 |
| grada Beograda nacin obavljanja kancelarijskog poslovanja organa drzavne uprave sluzbi narodne skupstine predsednika republike vlade svih imalaca javnih ovlascenja kao i organa autonomnih pokrajina opstina gradova i grada beograda | 1 |
| u Republici Srbiji u skladu sa Strategijom za socijalno uključivanje Roma i Romkinja u Republici Srbiji za period od 2022 | 1 |

### subject.entity_type

| Value | Count |
| --- | --- |
| ORG | 637 |
| OTHER | 352 |
| PER | 293 |
| DOC | 23 |
| ACT | 6 |
| LEGAL | 1 |
| EVENT | 1 |

### subject.legal_role

| Value | Count |
| --- | --- |
| adresat obaveze | 62 |
| subjekt | 45 |
| organizacija | 30 |
| pravni akt | 26 |
| obavljač poslova | 26 |
| adresat obaveza | 23 |
| član radnog tima | 23 |
| adresat | 18 |
| organ | 18 |
| objekat obrazovanja | 17 |
| osnivač | 14 |
| akt | 13 |
| rukovodilac | 12 |
| član | 12 |
| imenovani | 12 |
| ustanovljeno telo | 12 |
| obaveznik | 11 |
| nosilac funkcije | 11 |
| donosioc rešenja | 11 |
| obavljači poslova | 11 |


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
