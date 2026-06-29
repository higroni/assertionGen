# Final Conflict Report

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `dev`
- top_k: `25`
- max_rule_rank: `5`
- verifier_cache_entries: `113`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 100.0 |
| case_recall | 89.44 |
| case_specificity | 100.0 |
| case_accuracy | 94.72 |
| needs_verifier_rate | 5.83 |
| uncertain_rate | 0.0 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 360 |
| expected_conflict | 180 |
| expected_no_conflict | 180 |
| predicted_conflict | 161 |
| tp_case | 161 |
| fp_case | 0 |
| tn_case | 180 |
| fn_case | 19 |
| needs_verifier_cases | 21 |
| uncertain_cases | 0 |

## Status Counts

| Status | Count |
| --- | ---: |
| conflict | 161 |
| needs_verifier | 21 |
| no_conflict | 178 |

## Finding Counts

| Counter | Count |
| --- | ---: |
| final_status:conflict | 162 |
| final_status:needs_verifier | 198 |
| final_status:no_final_conflict | 76 |
| final_status:uncertain | 6 |
| route:auto_final | 156 |
| route:verify | 286 |

## Needs Verifier By Rule

| Rule | Count |
| --- | ---: |
| CONDITION_REMOVED_001 | 46 |
| COMPETENCE_TRANSFER_001 | 34 |
| POLARITY_OBLIGATION_PROHIBITION_001 | 27 |
| DEADLINE_CONFLICT_001 | 26 |
| POLARITY_PERMISSION_PROHIBITION_001 | 22 |
| DEFINITION_CHANGED_001 | 20 |
| SANCTION_CHANGED_001 | 19 |
| EXCEPTION_REMOVED_001 | 4 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Needs Verifier Cases |
| --- | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 90.0 | 0.0 | 0 |
| condition_narrowed | 30 | 0.0 | 0.0 | 100.0 | 0 |
| condition_removed | 20 | 100.0 | 100.0 | 0.0 | 0 |
| deadline_conflict | 20 | 100.0 | 80.0 | 0.0 | 3 |
| definition_changed | 20 | 100.0 | 50.0 | 0.0 | 4 |
| different_institution | 30 | 0.0 | 0.0 | 100.0 | 3 |
| different_procedure | 30 | 0.0 | 0.0 | 100.0 | 4 |
| different_territory | 30 | 0.0 | 0.0 | 100.0 | 0 |
| exception_added | 30 | 0.0 | 0.0 | 100.0 | 0 |
| exception_removed | 20 | 100.0 | 90.0 | 0.0 | 0 |
| expired_existing | 30 | 0.0 | 0.0 | 100.0 | 7 |
| obligation_to_prohibition | 20 | 100.0 | 100.0 | 0.0 | 0 |
| permission_to_prohibition | 20 | 100.0 | 95.0 | 0.0 | 0 |
| prohibition_to_permission | 20 | 100.0 | 100.0 | 0.0 | 0 |
| sanction_changed | 20 | 100.0 | 100.0 | 0.0 | 0 |

## Findings Sample

### SYNCASE_000017 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000232`; assertion `2_000232_27_001`; article `27`; span `16374-17375`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\4. Policija, javni red i mir i javno okupljanje\000232.txt`
  - applicability: same_case `True` score `0.8`; matched `institutions, legal_area, legal_role, validity`; blocking `-`; uncertain `procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: uniformisani policijski službenici i ostali zaposleni u građanskom odelu može da uniformisani policijski službenik ne može da nosi bradu; može nositi brkove koji ne smeju prelaziti visinu linije gornje usne; ostali zaposleni u građanskom odelu mogu nositi brkove i bradu u prirodnoj boji koji moraju biti uređeni, čisti i takve veličine da ne izazivaju veliku pažnju; dugačke brade nisu primerene; uniformisani policijski službenici dužni su uredno održavati kosu po tačno propisanim pravilima.
  - existing: Uniformisani policijski službenik ne može da nosi bradu, a može da nosi brkove, koji ne smeju da prelaze visinu linije gornje usne. Ostali zaposleni koji policijske i druge unutrašnje poslove obavljaju u građanskom odelu, mogu nositi brkove i bradu u prirodnoj boji. Brkovi i brada, ako se nose, moraju biti uređeni i čisti i takve veličine dlake da ne izazivaju veliku pažnju, odnosno da ne izlaze van volumena lica. Dugačke brade nisu primerene. Uniformisani policijski službenik dužan je da održava kosu urednom, tako da kosa ne pokriva ušnu školjku i ne pada na kragnu, kao i da zulufi ne prel...
- `no_final_conflict` rank `2` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `verifier_did_not_return_conflict`
  - source: doc `2_000232`; assertion `2_000232_28_001`; article `28`; span `17554-17888`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\4. Policija, javni red i mir i javno okupljanje\000232.txt`
  - applicability: same_case `True` score `0.6917`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - verifier: verdict `no_conflict` confidence `0.94` type ``
  - proposal: uniformisani policijski službenici i ostali zaposleni u građanskom odelu može da uniformisani policijski službenik ne može da nosi bradu; može nositi brkove koji ne smeju prelaziti visinu linije gornje usne; ostali zaposleni u građanskom odelu mogu nositi brkove i bradu u prirodnoj boji koji moraju biti uređeni, čisti i takve veličine da ne izazivaju veliku pažnju; dugačke brade nisu primerene; uniformisani policijski službenici dužni su uredno održavati kosu po tačno propisanim pravilima.
  - existing: Uniformisani policijski službenik ne može da nosi vidljivo istaknute narukvice, ogrlice ili lančiće, osim jednog prstena, odnosno burme na ruci. Uniformisani policijski službenik ne može da nosi minđuše. Uniformisani policijski službenici ženskog pola ne mogu da nose više od jednog para minđuša, neupadljivog oblika, boje i veličine.
- `needs_verifier` rank `4` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `2_000232`; assertion `2_000232_29_002`; article `29`; span `18160-18520`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\4. Policija, javni red i mir i javno okupljanje\000232.txt`
  - applicability: same_case `True` score `0.6571`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `conditions, legal_role, procedure, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: uniformisani policijski službenici i ostali zaposleni u građanskom odelu može da uniformisani policijski službenik ne može da nosi bradu; može nositi brkove koji ne smeju prelaziti visinu linije gornje usne; ostali zaposleni u građanskom odelu mogu nositi brkove i bradu u prirodnoj boji koji moraju biti uređeni, čisti i takve veličine da ne izazivaju veliku pažnju; dugačke brade nisu primerene; uniformisani policijski službenici dužni su uredno održavati kosu po tačno propisanim pravilima.
  - existing: Na javnom mestu, uniformisani policijski službenik ne može da nosi naočare za sunce upadljivih boja i oblika, uređaje sa slušalicama za reprodukciju zvuka i slike, osim uređaja za razgovor mobilnim telefonom slobodnih ruku, kao i razne kese, džakove, veće pakete i druge predmete, osim kada je to potrebno radi vršenja policijskih i drugih unutrašnjih poslova.

### SYNCASE_000031 `permission_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `permission_to_prohibition` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000601`; assertion `2_000601_16_001`; article `16`; span `12232-13197`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\13. Zaštita od požara\000601.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, legal_area, procedure, validity`; blocking `-`; uncertain `institutions, legal_role, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `permission`; Permission and prohibition cannot both govern the same case.
  - proposal: privredno društvo odnosno drugo pravno lice koje želi da dobije ovlašćenje za izradu Glavnog projekta zaštite od požara ne sme da ovlašćenje za izradu Glavnog projekta zaštite od požara.
  - existing: Ovlašćenje za izradu Glavnog projekta zaštite od požara može dobiti privredno društvo, odnosno drugo pravno lice koje ispunjava zakonom propisane uslove za izradu glavnog projekta i koje: 1) ima najmanje dva stalno zaposlena lica sa stečenim visokim obrazovanjem na studijama drugog stepena (master akademske studije, specijalističke akademske studije, specijalističke strukovne studije), odnosno na osnovnim studijama u trajanju od najmanje četiri godine iz naučne, odnosno stručne oblasti mašinsko inženjerstvo, elektrotehničko i računarsko inženjerstvo, građevinsko inženjerstvo, arhitektura, t...

### SYNCASE_000039 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000366`; assertion `2_000366_3_003`; article `3`; span `1082-1143`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\8. Putne isprave\000366.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Kazniće se novčanom kaznom od 5.000 do 150.000 dinara ili zatvorom do 30 dana ko tuđu putnu ispravu koristi kao...` vs existing `fine fine 5.000 do 150.000 dinara ili zatvor do 30 dana Kazniće se novčanom kaznom od 5.000 do 150.000 dinara ili zatvorom do 30 dana ko tuđu putnu ispravu k...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Kazniće se novčanom kaznom od 5.000 do 150.000 dinara ili zatvorom do 30 dana ko tuđu putnu ispravu koristi kao svoju ili svoju da drugome da se posluži u dvostruko većem iznosu.
  - existing: Putnu ispravu sme da koristi samo lice na čije ime je izdata.
- `needs_verifier` rank `2` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `applicability_score_below_0.65`
  - source: doc `9_000495`; assertion `9_000495_204_001`; article `204`; span `240752-240996`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\10. Stečaj\000495.txt`
  - applicability: same_case `True` score `0.5714`; matched `territory, validity`; blocking `-`; uncertain `conditions, institutions, legal_area, legal_role, +1 more`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - proposal: Za povredu norme izriče se Kazniće se novčanom kaznom od 5.000 do 150.000 dinara ili zatvorom do 30 dana ko tuđu putnu ispravu koristi kao svoju ili svoju da drugome da se posluži u dvostruko većem iznosu.
  - existing: Ko sudu u stečajnom postupku koji se vodi po odredbama ovog zakona prijavi lažno potraživanje podnošenjem lažnih dokumenata ili na drugi način, kazniće se zatvorom od jedne do tri godine i novčanom kaznom od 500.000 dinara do 10.000.000 dinara.
- `needs_verifier` rank `3` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `11_000052`; assertion `11_000052_31_001`; article `31`; span `21940-22242`; path `zakoni_txt\11 TRGOVINA, TURIZAM I UGOSTITELjSTVO\1. Trgovina, javne nabavke i zaštita potrošača\000052.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Kazniće se novčanom kaznom od 5.000 do 150.000 dinara ili zatvorom do 30 dana ko tuđu putnu ispravu koristi kao...` vs existing `fine fine 100.000 - 2.000.000 dinara Novčanom kaznom od 100.000 do 2.000.000 dinara kazniće se za prekršaj pravno lice ako upotrebljava u poslovnom imenu ozn...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Kazniće se novčanom kaznom od 5.000 do 150.000 dinara ili zatvorom do 30 dana ko tuđu putnu ispravu koristi kao svoju ili svoju da drugome da se posluži u dvostruko većem iznosu.
  - existing: Novčanom kaznom od 100.000 do 2.000.000 dinara kazniće se za prekršaj pravno lice ako upotrebljava u poslovnom imenu oznaku „robna berza”, suprotno članu 5. ovog zakona. Za radnje iz stava 1. ovog člana kazniće se za prekršaj i odgovorno lice u pravnom licu novčanom kaznom od 50.000 do 150.000 dinara.

### SYNCASE_000047 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `8_000526`; assertion `8_000526_10_001`; article `10`; span `6543-6824`; path `zakoni_txt\8 RAZVOJ\4. Kontrola predmeta od dragocenih metala i akreditacija\000526.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: ATS može da pružati konsultantske usluge telima za ocenjivanje usaglašenosti; obavljati poslove ili pružati usluge koje pružaju tela za ocenjivanje usaglašenosti; imati vlasnička i/ili upravljačka prava ili druge finansijske interese u telima za ocenjivanje usaglašenosti.
  - existing: ATS ne sme: 1) pružati konsultantske usluge telima za ocenjivanje usaglašenosti; 2) obavljati poslove ili pružati usluge koje pružaju tela za ocenjivanje usaglašenosti; 3) imati vlasnička i/ili upravljačka prava ili druge finansijske interese u telima za ocenjivanje usaglašenosti.

### SYNCASE_000063 `obligation_to_prohibition` final `conflict`
- `conflict` rank `2` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `verifier_conflict_passed_final_gate`
  - source: doc `4_001437`; assertion `4_001437_3_002`; article `3`; span `6033-6138`; path `zakoni_txt\4 JAVNI PRIHODI\8.17 Propisi objavljeni u 2009. godini\001437.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - verifier: verdict `conflict` confidence `0.93` type `obligation_to_prohibition`
  - proposal: Ova uredba ne sme da izvrši obavezu: u potpunosti i direktno primenljiva u svim državama članicama.
  - existing: Ova uredba će u potpunosti biti obavezujuća i direktno primenljiva u svim državama članicama.

### SYNCASE_000066 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000271`; assertion `10_000271_10_003`; article `10`; span `5785-5984`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\10. Ribarstvo\000271.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Lov živih mamaca za rekreativni ribolov obavlja se pomoćnim mrežarskim sredstvom, čerencem sa veličinom okaca od 10 mm i dimenzija 100 h 100 cm, osim na ribolovnim vodama čija je širina manja od 2 m. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Lov živih mamaca za rekreativni ribolov obavlja se pomoćnim mrežarskim sredstvom, čerencem sa veličinom okaca od 10 mm i dimenzija 100 h 100 cm, osim na ribolovnim vodama čija je širina manja od 2 m.

### SYNCASE_000079 `deadline_conflict` final `conflict`
- `conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000451`; assertion `10_000451_9_001`; article `9`; span `7060-7460`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\11. Životna sredina\000451.txt`
  - applicability: same_case `True` score `0.9`; matched `legal_area, legal_role, procedure, territory, +1 more`; blocking `-`; uncertain `institutions`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `conflict` confidence `0.9` type `deadline_conflict`
  - proposal: 9. Učešće javnosti u razmatranju Izveštaja o strateškoj proceni obezbeđuje se u okviru javnog uvida u Nacrt izmena i dopuna Prostornog plana područja posebne namene magistralnog gasovoda granica Republike Bugarske – granica Mađarske (u daljem tekstu: Izmene i dopune Prostornog plana), u trajanju od 45 dana, u zgradama skupština gradova i opština koje su u obuhvatu Izmena i dopuna Prostornog plana.
  - existing: 9. Učešće javnosti u razmatranju Izveštaja o strateškoj proceni obezbeđuje se u okviru javnog uvida u Nacrt izmena i dopuna Prostornog plana područja posebne namene magistralnog gasovoda granica Republike Bugarske – granica Mađarske (u daljem tekstu: Izmene i dopune Prostornog plana), u trajanju od 30 dana, u zgradama skupština gradova i opština koje su u obuhvatu Izmena i dopuna Prostornog plana.

### SYNCASE_000093 `obligation_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000148`; assertion `2_000148_3_001`; article `3`; span `938-1065`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\2. Vojska Srbije\000148.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: sredstva izdvojena u smislu tač. 1. i 2. ove odluke ne sme da izvrši obavezu: za izgradnju i kupovinu stanova i odobravanje stambenih kredita.
  - existing: Sredstva izdvojena u smislu tač. 1. i 2. ove odluke koriste se za izgradnju i kupovinu stanova i odobravanje stambenih kredita.

### SYNCASE_000096 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000698`; assertion `1_000698_8_002`; article `8`; span `6341-6570`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.2 Upravna inspekcija i inspekcijski nadzor\000698.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Izuzetno, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, sa vršenjem unutrašnje kontrole može se započeti bez prethodnog uručenja naloga ili obaveštenja o unutrašnjoj kontroli. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Izuzetno, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, sa vršenjem unutrašnje kontrole može se započeti bez prethodnog uručenja naloga ili obaveštenja o unutrašnjoj kontroli.
- `needs_verifier` rank `2` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `candidate_requires_verifier`
  - source: doc `1_000717`; assertion `1_000717_8_002`; article `8`; span `4679-4901`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.2 Upravna inspekcija i inspekcijski nadzor\000717.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Izuzetno, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, sa vršenjem unutrašnje kontrole može se započeti bez prethodnog uručenja naloga ili obaveštenja o unutrašnjoj kontroli. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu.
- `needs_verifier` rank `3` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `candidate_requires_verifier`
  - source: doc `1_000734`; assertion `1_000734_8_001`; article `8`; span `5483-6028`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.2 Upravna inspekcija i inspekcijski nadzor\000734.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Izuzetno, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, sa vršenjem unutrašnje kontrole može se započeti bez prethodnog uručenja naloga ili obaveštenja o unutrašnjoj kontroli. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Vršenje unutrašnje kontrole kontrolor započinje uručenjem pisanog naloga subjektu kontrole. Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu.

### SYNCASE_000097 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `8_000100`; assertion `8_000100_10_003`; article `10`; span `10410-10732`; path `zakoni_txt\8 RAZVOJ\1. Planiranje razvoja, regionalni razvoj i nerazvijena područja\000100.txt`
  - applicability: same_case `True` score `0.75`; matched `institutions, legal_area, procedure, validity`; blocking `-`; uncertain `conditions, legal_role, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Akreditaciona komisija primenjuje pravilo bez posebnog uslova: donošenje privremenog rešenja o obnovi akreditacije direktoru u slučaju nemogućnosti rešavanja zahteva u zakonom predviđenom roku.
  - existing: Ukoliko je akreditovana regionalna razvojna agencija podnela zahtev za obnovu akreditacije, a pojave se okolnosti zbog kojih zahtev ne može da bude rešen u skladu sa rokom predviđenim Zakonom o opštem upravnom postupku, Akreditaciona komisija može da predloži direktoru donošenje privremenog rešenja o obnovi akreditacije.

### SYNCASE_000107 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000608`; assertion `10_000608_10_001`; article `10`; span `4181-4322`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\12. Zaštita prirode\000608.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: kandidat koji nije položio opšti deo stručnog ispita može da polaganje ispita pre roka od 30 dana računajući od dana polaganja ispita.
  - existing: Kandidat koji nije položio opšti deo stručnog ispita, ne može ponovo da polaže ispit pre roka od 30 dana računajući od dana polaganja ispita.

### SYNCASE_000109 `deadline_conflict` final `conflict`
- `conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000649`; assertion `4_000649_2_002`; article `2`; span `1281-1627`; path `zakoni_txt\4 JAVNI PRIHODI\7. Igre na sreću\000649.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `no_conflict` confidence `0.92` type ``
  - proposal: Rešenje o saglasnosti na pravila igre iz stava 1. ovog člana donosi Uprava za igre na sreću (u daljem tekstu: Uprava). Pravnom licu koje je dobilo saglasnost Uprave na pravila igara, oduzeće se ta saglasnost u slučaju donošenja rešenja o odbijanju ili odbacivanju zahteva za priređivanje igara na sreću u roku od 45 dana od dana konačnosti istog.
  - existing: Rešenje o saglasnosti na pravila igre iz stava 1. ovog člana donosi Uprava za igre na sreću (u daljem tekstu: Uprava). Pravnom licu koje je dobilo saglasnost Uprave na pravila igara, oduzeće se ta saglasnost u slučaju donošenja rešenja o odbijanju ili odbacivanju zahteva za priređivanje igara na sreću u roku od 30 dana od dana konačnosti istog.

### SYNCASE_000124 `deadline_conflict` final `conflict`
- `conflict` rank `4` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `verifier_conflict_passed_final_gate`
  - source: doc `4_001218`; assertion `4_001218_3_001`; article `3`; span `8713-8805`; path `zakoni_txt\4 JAVNI PRIHODI\8.14 Propisi objavljeni u 2012. godini\001218.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `conflict` confidence `0.92` type `deadline_conflict`
  - proposal: Uredba izvršava radnju u roku od 35 dana: 20. dana od dana objavljivanja u Službenom listu Evropske unije.
  - existing: Ova uredba stupa na snagu 20. dana od dana objavljivanja u „Službenom listu Evropske unije”.

### SYNCASE_000142 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `8_000400`; assertion `8_000400_17_001`; article `17`; span `19102-20475`; path `zakoni_txt\8 RAZVOJ\2. Tehnički zahtevi za proizvode i ocenjivanje usaglašenosti\000400.txt`
  - applicability: same_case `True` score `0.6643`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `conditions, legal_role, procedure, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: isporučilac aparata koji nije usaglašen primenjuje pravilo bez posebnog uslova: neophodne korektivne radnje za usaglašavanje, povlačenje ili opoziv aparata bez odlaganja.
  - existing: Isporučilac obezbeđuje da, bez odlaganja, budu preduzete sve neophodne korektivne radnje kako bi aparat koji je isporučen na tržištu i/ili stavljen u upotrebu, a koji nije usaglašen ili postoje razlozi da isporučilac smatra da nije usaglašen sa zahtevima iz ovog pravilnika, bio usaglašen sa tim zahtevima, povučen ili, ako je potrebno, opozvan. Isporučilac, ako aparat koji je isporučen na tržištu i/ili stavljen u upotrebu, predstavlja rizik sa stanovišta zaštite javnog interesa, odnosno nije usaglašen sa zahtevima ovog pravilnika, o tome nadležnom organu tržišnog nadzora, bez odlaganja, dost...

### SYNCASE_000152 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000505`; assertion `4_000505_2_005`; article `2`; span `1358-1487`; path `zakoni_txt\4 JAVNI PRIHODI\1. Budžetski sistem i budžet\000505.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: primena metodologije može da visina takse u iznosu višem od najvišeg utvrđenog zakonom.
  - existing: Primenom Metodologije ne može se utvrditi visina takse u iznosu višem od najvišeg iznosa utvrđenog zakonom za odgovarajuću taksu.
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `4_000505`; assertion `4_000505_12a_003`; article `12a`; path `zakoni_txt\4 JAVNI PRIHODI\1. Budžetski sistem i budžet\000505.txt`
  - applicability: same_case `True` score `0.5625`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +2 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: primena metodologije može da visina takse u iznosu višem od najvišeg utvrđenog zakonom.
  - existing: Ako se rokovima ne objavi visina takse za 2014. godinu, u 2014. godini primenjivaće se visina takse utvrđena aktom za 2013. godinu na koji je data saglasnost.

### SYNCASE_000165 `expired_existing` final `needs_verifier`
- `needs_verifier` rank `4` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `4_000373`; assertion `4_000373_3_001`; article `3`; span `1221-1584`; path `zakoni_txt\4 JAVNI PRIHODI\4. Javni zajmovi\000373.txt`
  - applicability: same_case `True` score `0.5625`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +2 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Osnovicu za pretvaranje kratkoročnih potraživanja u dugoročne kredite, u smislu člana 1. stav 1. ovog zakona, predstavlja knjigovodstveno stanje tih potraživanja Narodne banke Jugoslavije sa stanjem na dan 31. decembra 1997. godine. Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala.
  - existing: Pretvaranje kratkoročnih potraživanja u dugoročne kredite bankama izvršiće se na osnovicu iz člana 2. ovog zakona, i to: 1) za ratarsku proizvodnju; 2) za stočarsku proizvodnju; 3) za zalihe osnovnih poljoprivrednih i prehrambenih proizvoda; 4) za pripremu turističkih usluga; 5) za tekuće održavanje u elektroprivredi, proizvodnji uglja i železničkom saobraćaju.
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `4_000373`; assertion `4_000373_6_001`; article `6`; span `2270-2464`; path `zakoni_txt\4 JAVNI PRIHODI\4. Javni zajmovi\000373.txt`
  - applicability: same_case `True` score `0.6375`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `conditions, legal_role, procedure, territory, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Osnovicu za pretvaranje kratkoročnih potraživanja u dugoročne kredite, u smislu člana 1. stav 1. ovog zakona, predstavlja knjigovodstveno stanje tih potraživanja Narodne banke Jugoslavije sa stanjem na dan 31. decembra 1997. godine. Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala.
  - existing: Narodna banka Jugoslavije će na osnovu podnetih zahteva banaka zaključiti sa svakom bankom ugovor o pretvaranju kratkoročnih potraživanja u dugoročni kredit, pod uslovima utvrđenim ovim zakonom.

### SYNCASE_000167 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000663`; assertion `10_000663_19_001`; article `19`; span `10157-11179`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\13. Nacionalni parkovi i zaštićena područja\000663.txt`
  - applicability: same_case `True` score `0.8`; matched `institutions, legal_area, territory, validity`; blocking `-`; uncertain `legal_role, procedure`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: Biljke i gljive strogo zaštićenih i zaštićenih divljih vrsta i životinje na području Spomenika prirode može da biljke i gljive i životinje koje žive ili povremeno borave u slobodnoj prirodi na području Spomenika prirode sa statusom strogo zaštićenih ili zaštićenih vrsta.
  - existing: Biljke i gljive koje žive u slobodnoj prirodi na području Spomenika prirode, a kojima je Pravilnikom o proglašenju i zaštiti strogo zaštićenih i zaštićenih divljih vrsta utvrđen status strogo zaštićenih vrsta nije dozvoljeno seći, kidati, lomiti, čupati, sakupljati njihovo seme i plodove, ili ih na drugi način oštećivati i uništavati. Životinje koje žive ili povremeno borave u slobodnoj prirodi na području Spomenika prirode nije dozvoljeno rasterivati, uznemiravati, hvatati, ubijati i ranjavati, nehotično i namerno trovati, sakupljati jaja i druge razvojne oblike, uništavati i oštećivati gn...

### SYNCASE_000169 `deadline_conflict` final `needs_verifier`
- `no_final_conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `verifier_did_not_return_conflict`
  - source: doc `11_000035`; assertion `11_000035_10_001`; article `10`; span `7407-7553`; path `zakoni_txt\11 TRGOVINA, TURIZAM I UGOSTITELjSTVO\1. Trgovina, javne nabavke i zaštita potrošača\000035.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `uncertain` confidence `0.92` type `deadline_conflict`
  - proposal: Ova uredba stupa na snagu narednog dana od dana objavljivanja u „Službenom glasniku Republike Srbije ˮ i važi 135 dana od dana stupanja na snagu.
  - existing: Ova uredba stupa na snagu narednog dana od dana objavljivanja u „Službenom glasniku Republike Srbije ˮ i važi 150 dana od dana stupanja na snagu.
- `needs_verifier` rank `2` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `applicability_score_below_0.65`
  - source: doc `11_000037`; assertion `11_000037_7_001`; article `7`; span `2696-2845`; path `zakoni_txt\11 TRGOVINA, TURIZAM I UGOSTITELjSTVO\1. Trgovina, javne nabavke i zaštita potrošača\000037.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - proposal: Ova uredba stupa na snagu narednog dana od dana objavljivanja u „Službenom glasniku Republike Srbije ˮ i važi 135 dana od dana stupanja na snagu.
  - existing: Ova uredba stupa na snagu narednog dana od dana objavljivanja u „Službenom glasniku Republike Srbije ˮ i važi šest meseci od dana stupanja na snagu.
- `needs_verifier` rank `3` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `applicability_score_below_0.65`
  - source: doc `11_000037`; assertion `11_000037_7_002`; article `7`; span `2696-2845`; path `zakoni_txt\11 TRGOVINA, TURIZAM I UGOSTITELjSTVO\1. Trgovina, javne nabavke i zaštita potrošača\000037.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - proposal: Ova uredba stupa na snagu narednog dana od dana objavljivanja u „Službenom glasniku Republike Srbije ˮ i važi 135 dana od dana stupanja na snagu.
  - existing: Ova uredba stupa na snagu narednog dana od dana objavljivanja u „Službenom glasniku Republike Srbije ˮ i važi šest meseci od dana stupanja na snagu.

### SYNCASE_000184 `deadline_conflict` final `conflict`
- `conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `high_precision_rule_auto_accepted`
  - source: doc `12_000272`; assertion `12_000272_11_001`; article `11`; span `3013-3112`; path `zakoni_txt\12 GRAĐEVINARSTVO, GRAĐEVINSKO ZEMLjIŠTE I KOMUNALNOSTAMBENE DELATNOSTI\2. Prostorni planovi\000272.txt`
  - applicability: same_case `True` score `0.7`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `conflict` confidence `0.92` type `deadline_conflict`
  - proposal: Odluka o izradi Prostornog plana područja posebne namene sliva akumulacije Ključ izvršava radnju u roku od 23 dana: osmog dana od dana objavljivanja u Službenom glasniku Republike Srbije.
  - existing: Ova odluka stupa na snagu osmog dana od dana objavljivanja u „Službenom glasniku Republike Srbije”.
- `needs_verifier` rank `2` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `12_000272`; assertion `12_000272_1_001`; article `Odluka`; span `0-413`; path `zakoni_txt\12 GRAĐEVINARSTVO, GRAĐEVINSKO ZEMLjIŠTE I KOMUNALNOSTAMBENE DELATNOSTI\2. Prostorni planovi\000272.txt`
  - applicability: same_case `True` score `0.6375`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `conditions, legal_role, procedure, territory, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Odluka o izradi Prostornog plana područja posebne namene sliva akumulacije Ključ izvršava radnju u roku od 23 dana: osmog dana od dana objavljivanja u Službenom glasniku Republike Srbije.
  - existing: Na osnovu člana 24. stav 2. Zakona o planiranju i izgradnji („Službeni glasnik RS”, broj 47/03) i člana 9. stav 5. Zakona o strateškoj proceni uticaja na životnu sredinu („Službeni glasnik RS”, broj 135/04), Vlada, na predlog Republičke agencije za prostorno planiranje, donosi ODLUKU o izradi Prostornog plana područja posebne namene sliva akumulacije „Ključ” „Službeni glasnik RS“, broj 6 od 23. januara 2006.

### SYNCASE_000205 `different_territory` final `no_conflict`
- `no_final_conflict` rank `4` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `verifier_did_not_return_conflict`
  - source: doc `4_000261`; assertion `4_000261_19_001`; article `19`; span `30514-30997`; path `zakoni_txt\4 JAVNI PRIHODI\3. Takse i druge dažbine\000261.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - verifier: verdict `no_conflict` confidence `0.87` type ``
  - proposal: Danom početka primene ove odluke prestaje da važi Odluka o naknadama za korišćenje zaštićenog područja Predeo izuzetnih odlika „Avala” Nadzornog odbora Javnog preduzeća za gazdovanje šumama „Srbijašume” broj 115/2021-5 od 7. aprila 2021. godine. Ovo pravilo se primenjuje samo na teritoriji Autonomne pokrajine Vojvodine.
  - existing: Danom početka primene ove odluke prestaje da važi Odluka o naknadama za korišćenje zaštićenog područja Predeo izuzetnih odlika „Željin” Nadzornog odbora Javnog preduzeća za gazdovanje šumama „Srbijašume” broj 147/2023-6 od 13. oktobra 2023. godine, objavljena 25. oktobra 2023. godine u „Službenom glasniku RS”, broj 91/23. Postupci utvrđivanja naknade za korišćenje zaštićenog područja koji su započeti do dana početka primene ove odluke, okončaće se po odluci po kojoj su započeti.

### SYNCASE_000210 `expired_existing` final `no_conflict`
- `no_final_conflict` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `verifier_did_not_return_conflict`
  - source: doc `9_000227`; assertion `9_000227_23_001`; article `23`; span `8477-8571`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000227.txt`
  - applicability: same_case `True` score `0.5917`; matched `institutions, validity`; blocking `-`; uncertain `legal_area, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `tri izvrsna direktora` vs existing `tri izvršna direktora koji čine odbor direktora`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: Društvo ima tri direktora. Svi direktori su izvršni direktori. Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala.
  - existing: Društvo ima tri direktora. Svi direktori su izvršni direktori. Direktori čine Odbor direktora.

### SYNCASE_000211 `permission_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `permission_to_prohibition` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000002`; assertion `10_000002_5_003`; article `5`; span `3127-3247`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\1. Zemljište\000002.txt`
  - applicability: same_case `True` score `0.6143`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `permission`; Permission and prohibition cannot both govern the same case.
  - proposal: Uzorci zemljišta u lokalnoj mreži ne sme da na dubini od 0 do 10 cm u zavisnosti od načina korišćenja zemljišta.
  - existing: Uzorci zemljišta u lokalnoj mreži mogu se uzimati i na dubini od 0 do10 cm, u zavisnosti od načina korišćenja zemljišta.

### SYNCASE_000215 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `9_000327`; assertion `9_000327_20_002`; article `20`; span `10400-10624`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\3. Osiguranje\000327.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: sprovođenje odluka Upravnog odbora i sva pitanja vođenja poslova i tekućih poslova osim onih koji su u nadležnosti Upravnog odbora i Skupštine.
  - existing: Delokrug Izvršnog odbora uključuje sprovođenje odluka Upravnog odbora Agencije i sva pitanja povezana sa vođenjem poslova i tekućim poslovima Agencije, osim pitanja koja su u nadležnosti Upravnog odbora i Skupštine Agencije.
- `no_final_conflict` rank `2` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `verifier_did_not_return_conflict`
  - source: doc `9_000278`; assertion `9_000278_15_003`; article `15`; span `6283-6565`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000278.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - verifier: verdict `uncertain` confidence `0.9` type `competence_transfer`
  - proposal: Vlada Republike Srbije je nadležna za: sprovođenje odluka Upravnog odbora i sva pitanja vođenja poslova i tekućih poslova osim onih koji su u nadležnosti Upravnog odbora i Skupštine.
  - existing: Delokrug izvršnog odbora uključuje sprovođenje odluka upravnog odbora Društva i sva pitanja povezana sa vođenjem poslova i tekućim poslovima Društva, osim pitanja koja su u nadležnosti upravnog odbora i skupštine Društva. Delokrug izvršnog odbora bliže se određuje statutom Društva.
- `needs_verifier` rank `4` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `9_000282`; assertion `9_000282_20_001`; article `20`; span `10425-10762`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000282.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: sprovođenje odluka Upravnog odbora i sva pitanja vođenja poslova i tekućih poslova osim onih koji su u nadležnosti Upravnog odbora i Skupštine.
  - existing: Statutom Železničkog preduzeća uređuju se unutrašnja organizacija preduzeća, delokrug rada organa, broj i delokrug članova izvršnog odbora direktora, prava i obaveze delova Železničkog preduzeća u pravnom prometu, ovlašćenja u pogledu raspolaganja sredstvima od strane delova preduzeća i druga pitanja od značaja za poslovanje preduzeća.

### SYNCASE_000217 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000488`; assertion `4_000488_1_001`; article `1`; span `539-1198`; path `zakoni_txt\4 JAVNI PRIHODI\1. Budžetski sistem i budžet\000488.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: procesi i postupci funkcionisanja izvršenja budžeta primenjuje pravilo bez posebnog uslova: Sistem za pripremu, izvršenje, računovodstvo i izveštavanje.
  - existing: Ovim pravilnikom propisuju se procesi i postupci funkcionisanja izvršenja budžeta, koji se sprovode kroz Sistem za pripremu, izvršenje, računovodstvo i izveštavanje (u daljem tekstu: Sistem), koji se vodi u Ministarstvu finansija – Upravi za trezor (u daljem tekstu: Uprava za trezor), a kojima se evidentiraju ostvareni prihodi i primanja i izvršavaju rashodi i izdaci korisnika budžetskih sredstava Republike Srbije i korisnika budžetskih sredstava autonomnih pokrajina i jedinica lokalne samouprave, utvrđeni zakonom o budžetu Republike Srbije, odlukom o budžetu autonomnih pokrajina i jedinica...

### SYNCASE_000227 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `1_001106`; assertion `1_001106_5_001`; article `5`; span `4187-4394`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001106.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: pripadnici nacionalnih manjina može da zbog izražavanja svoje nacionalne pripadnosti ili zbog uzdržavanja od takvog činjenja.
  - existing: U skladu sa Ustavom Republike Srbije zajemčenom slobodom izražavanja nacionalne pripadnosti, niko ne sme pretrpeti štetu zbog izražavanja svoje nacionalne pripadnosti ili zbog uzdržavanja od takvog činjenja.
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `1_000035`; assertion `1_000035_11_001`; article `11`; span `4272-4434`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\5. Službena upotreba jezika i pisama\000035.txt`
  - applicability: same_case `True` score `0.6643`; matched `legal_area, territory, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: pripadnici nacionalnih manjina može da zbog izražavanja svoje nacionalne pripadnosti ili zbog uzdržavanja od takvog činjenja.
  - existing: Na teritoriji jedinice lokalne samouprave gde tradicionalno žive pripadnici nacionalnih manjina, njihov jezik i pismo može biti u ravnopravnoj službenoj upotrebi.

### SYNCASE_000231 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000634`; assertion `1_000634_14_001`; article `14`; span `21184-22048`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.1 Državna uprava\000634.txt`
  - applicability: same_case `True` score `0.8187`; matched `conditions_present, institutions, legal_area, legal_role, +2 more`; blocking `-`; uncertain `exceptions, territory`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Obveznik upisa i obveznik upisa u Evidenciju upisuje podatke u vezi sa novim, odnosno izmenama ili ukidanjem postojećeg postupka, odnosno neporeskog prihoda, u skladu sa propisanim rokovima i to: 1) ako je pravni osnov propis, najkasnije do dana stupanja na snagu tog propisa, osim u slučaju iz tačke 3) ovog stava; 2) ako je pravni osnov opšti akt na koji prethodnu saglasnost daje Vlada, odnosno organ državne uprave, najkasnije do dana podnošenja tog akta Vladi, odnosno organu državne uprave radi pribavljanja te saglasnosti; 3) ako je pravni osnov propis koji donosi imalac javnih ovlašćenja...
  - existing: Obveznik upisa i obveznik upisa u Evidenciju upisuje podatke u vezi sa novim, odnosno izmenama ili ukidanjem postojećeg postupka, odnosno neporeskog prihoda, u skladu sa propisanim rokovima i to: 1) ako je pravni osnov propis, najkasnije do dana stupanja na snagu tog propisa, osim u slučaju iz tačke 3) ovog stava; 2) ako je pravni osnov opšti akt na koji prethodnu saglasnost daje Vlada, odnosno organ državne uprave, najkasnije do dana podnošenja tog akta Vladi, odnosno organu državne uprave radi pribavljanja te saglasnosti; 3) ako je pravni osnov propis koji donosi imalac javnih ovlašćenja...

### SYNCASE_000234 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000854`; assertion `10_000854_12_001`; article `12`; span `13695-14345`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\14. Zaštita od zračenja i nuklearna sigurnost\000854.txt`
  - applicability: same_case `True` score `0.9`; matched `institutions, legal_area, legal_role, procedure, +1 more`; blocking `-`; uncertain `territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `sanction sanction dvostruko veći iznos od postojećeg Agencija će u roku od 30 dana od dana prijema obaveštenja ili rešenja inspektora za nuklearnu sigurnost...` vs existing `sanction sanction Agencija će u roku od 30 dana od dana prijema obaveštenja ili rešenja inspektora za nuklearnu sigurnost odlučiti o oduzimanju licence za ob...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Agencija će u roku od 30 dana od dana prijema obaveštenja ili rešenja inspektora za nuklearnu sigurnost odlučiti o oduzimanju licence za obavljanje nuklearne aktivnosti ukoliko su ispunjeni određeni uslovi u dvostruko većem iznosu.
  - existing: Nosilac licence obavezan je da prijavi Agenciji svaku promenu podataka o ispunjenosti uslova na osnovu kojih je dobio licencu za obavljanje nuklearnih aktivnosti najkasnije 30 dana od dana nastanka promene. Agencija će u roku od 30 dana od dana prijema obaveštenja ili prijema rešenja inspektora za nuklearnu sigurnost odlučiti o oduzimanju licence za obavljanje nuklearne aktivnosti. Nosiocu licence biće oduzeta licenca ukoliko je: 1. istekao rok važenja licence, a nije zatraženo njeno produženje; 2. prestao da obavlja delatnost za koju mu je izdata licenca; 3. došlo do odstupanja od uslova z...

### SYNCASE_000237 `different_institution` final `needs_verifier`
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `8_000099`; assertion `8_000099_4_001`; article `4`; span `4410-5042`; path `zakoni_txt\8 RAZVOJ\1. Planiranje razvoja, regionalni razvoj i nerazvijena područja\000099.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Sintetički nezavisni organ primenjuje posebno pravilo: ministarstvo.
  - existing: Registar sadrži sledeće grupe podataka o merama i podsticajima regionalnog razvoja i to o: 1) vrsti mere regionalnog razvoja i nazivu pravnog akta koji se odnosi na podsticanje regionalnog razvoja; 2) identifikaciji podsticaja: osnovni podaci o podsticaju, namena podsticaja i vrsta finansijskog podsticaja; 3) davaocima odnosno realizatorima mera i podsticaja; 4) korisnicima podsticaja: pojedinačnom i grupnom korisniku podsticaja, odnosno krajnjim korisnicima podsticaja; 5) finansijskim podacima: izvoru finansiranja i iznosu sredstava podsticaja; 6) statusu realizacije podsticaja; 7) i drugi...

### SYNCASE_000242 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `6_000151`; assertion `6_000151_XIII_001`; article `XIII`; span `5075-5138`; path `zakoni_txt\6 SVOJINSKI I OBLIGACIONI, PORODIČNI I BRAČNI ODNOSI\6. Autorsko i srodna prava\000151.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: ukupno obračunati popusti može da 75% popusta.
  - existing: Ukupno obračunati popusti, po svim osnovama, ne mogu preći 75%.
- `needs_verifier` rank `2` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `candidate_requires_verifier`
  - source: doc `6_000155`; assertion `6_000155_X_001`; article `X`; span `4931-5068`; path `zakoni_txt\6 SVOJINSKI I OBLIGACIONI, PORODIČNI I BRAČNI ODNOSI\6. Autorsko i srodna prava\000155.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: ukupno obračunati popusti može da 75% popusta.
  - existing: Svi popusti primenjuju se kumulativno. Ukupno obračunati popusti, po svim osnovama, ne mogu preći 75% minimalne naknade utvrđene Tarifom.
- `no_final_conflict` rank `3` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `verifier_did_not_return_conflict`
  - source: doc `6_000151`; assertion `6_000151_VIII_001`; article `VIII`; span `3552-3919`; path `zakoni_txt\6 SVOJINSKI I OBLIGACIONI, PORODIČNI I BRAČNI ODNOSI\6. Autorsko i srodna prava\000151.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - verifier: verdict `no_conflict` confidence `0.87` type ``
  - proposal: ukupno obračunati popusti može da 75% popusta.
  - existing: Pod uslovom da se opšti uslovi ispune, Sokoj će odobriti i dodatne popuste, i to: – 5% popusta za redovna plaćanja naknade – do 5. u mesecu za prethodni mesec; – 10% popusta za uplatu šest meseci unapred, odnosno do 5. u mesecu za taj i narednih pet meseci; – 25% popusta za plaćanje dvanaest meseci unapred, odnosno do 5. u mesecu za taj i narednih jedanaest meseci.

### SYNCASE_000244 `deadline_conflict` final `conflict`
- `conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `high_precision_rule_auto_accepted`
  - source: doc `3_000357`; assertion `3_000357_24_004`; article `24`; span `12216-13283`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\11. Postupci u oblasti građanskog prava, upravni i ostali postupci\000357.txt`
  - applicability: same_case `True` score `0.7857`; matched `conditions_present, institutions, legal_area, procedure, +1 more`; blocking `-`; uncertain `legal_role, territory`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `no_conflict` confidence `0.9` type ``
  - proposal: Postupak posredovanja okončava se protekom roka od 45 dana od dana zaključenja sporazuma o pristupanju posredovanju, osim ukoliko se strane ne sporazumeju drugačije.
  - existing: Postupak posredovanja okončava se protekom roka od 60 dana od dana zaključenja sporazuma o pristupanju posredovanju, osim ukoliko se strane ne sporazumeju drugačije.
- `no_final_conflict` rank `5` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `verifier_did_not_return_conflict`
  - source: doc `3_000357`; assertion `3_000357_13_001`; article `13`; span `6744-7200`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\11. Postupci u oblasti građanskog prava, upravni i ostali postupci\000357.txt`
  - applicability: same_case `True` score `0.5875`; matched `conditions_present, procedure, validity`; blocking `-`; uncertain `exceptions, institutions, legal_area, legal_role, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - verifier: verdict `no_conflict` confidence `0.88` type ``
  - proposal: Postupak posredovanja okončava se protekom roka od 45 dana od dana zaključenja sporazuma o pristupanju posredovanju, osim ukoliko se strane ne sporazumeju drugačije.
  - existing: Svi podaci, predlozi i izjave iz postupka posredovanja ili u vezi sa postupkom posredovanja su poverljivi, ako se strane nisu drugačije sporazumele, osim onih koji se moraju saopštiti na osnovu zakona, radi zaštite javnog poretka, posebno kada je to potrebno radi osiguranja zaštite najboljeg interesa deteta ili radi sprečavanja nanošenja štete fizičkom ili psihičkom integritetu lica, kao i u slučaju ako je to potrebno radi sprovođenja sporazuma strana.

### SYNCASE_000263 `definition_changed` final `conflict`
- `conflict` rank `1` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `12_000212`; assertion `12_000212_5_001`; article `5`; span `5705-5787`; path `zakoni_txt\12 GRAĐEVINARSTVO, GRAĐEVINSKO ZEMLjIŠTE I KOMUNALNOSTAMBENE DELATNOSTI\2. Prostorni planovi\000212.txt`
  - applicability: same_case `True` score `0.7`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `republička agencija za prostorno planiranje i dodatni suprotan element` vs existing `republička agencija za prostorno planiranje`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: Nosilac izrade Prostornog plana znači Republička agencija za prostorno planiranje i dodatni suprotan element.
  - existing: 5. Nosilac izrade Prostornog plana je Republička agencija za prostorno planiranje.
- `no_final_conflict` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `verifier_did_not_return_conflict`
  - source: doc `12_000229`; assertion `12_000229_5_001`; article `5`; span `2918-3000`; path `zakoni_txt\12 GRAĐEVINARSTVO, GRAĐEVINSKO ZEMLjIŠTE I KOMUNALNOSTAMBENE DELATNOSTI\2. Prostorni planovi\000229.txt`
  - applicability: same_case `True` score `0.5917`; matched `institutions, validity`; blocking `-`; uncertain `legal_area, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `republička agencija za prostorno planiranje i dodatni suprotan element` vs existing `republička agencija za prostorni planiranje`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: Nosilac izrade Prostornog plana znači Republička agencija za prostorno planiranje i dodatni suprotan element.
  - existing: 5. Nosilac izrade Prostornog plana je Republička agencija za prostorno planiranje.
- `no_final_conflict` rank `3` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `verifier_did_not_return_conflict`
  - source: doc `12_000219`; assertion `12_000219_5_001`; article `5`; span `2692-2774`; path `zakoni_txt\12 GRAĐEVINARSTVO, GRAĐEVINSKO ZEMLjIŠTE I KOMUNALNOSTAMBENE DELATNOSTI\2. Prostorni planovi\000219.txt`
  - applicability: same_case `True` score `0.5917`; matched `institutions, validity`; blocking `-`; uncertain `legal_area, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `republička agencija za prostorno planiranje i dodatni suprotan element` vs existing `republicka agencija za prostorno planiranje`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: Nosilac izrade Prostornog plana znači Republička agencija za prostorno planiranje i dodatni suprotan element.
  - existing: 5. Nosilac izrade Prostornog plana je Republička agencija za prostorno planiranje.

### SYNCASE_000287 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `7_000068`; assertion `7_000068_5_001`; article `5`; span `1831-1984`; path `zakoni_txt\7 RADNI ODNOSI I ZAPOŠLjAVANjE\1. Radni odnosi, zaštita na radu i evidencije u oblasti rada\000068.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: zlostavljanje na radu i u vezi sa radom, zloupotreba prava na zaštitu od zlostavljanja može da bilo koji vid zlostavljanja na radu i u vezi sa radom, zloupotreba prava na zaštitu od zlostavljanja.
  - existing: Zabranjen je bilo koji vid zlostavljanja na radu i u vezi sa radom (u daljem tekstu: zlostavljanje), kao i zloupotreba prava na zaštitu od zlostavljanja.
- `no_final_conflict` rank `2` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `verifier_did_not_return_conflict`
  - source: doc `7_000171`; assertion `7_000171_3_001`; article `10`; span `5436-5510`; path `zakoni_txt\7 RADNI ODNOSI I ZAPOŠLjAVANjE\6. Kolektivni ugovori\000171.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - verifier: verdict `uncertain` confidence `0.94` type `prohibition_to_permission`
  - proposal: zlostavljanje na radu i u vezi sa radom, zloupotreba prava na zaštitu od zlostavljanja može da bilo koji vid zlostavljanja na radu i u vezi sa radom, zloupotreba prava na zaštitu od zlostavljanja.
  - existing: Zabranjen je svaki vid zlostavljanja zaposlenih na radu i u vezi sa radom.

### SYNCASE_000305 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000491`; assertion `1_000491_5_001`; article `5`; span `1367-1466`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000491.txt`
  - applicability: same_case `True` score `0.7357`; matched `legal_area, territory, time, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: stručne i administrativno-tehničke poslove za Odbor.
  - existing: 5. Stručne i administrativno-tehničke poslove za Odbor obavlja Ministarstvo rudarstva i energetike.
- `needs_verifier` rank `2` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `1_000495`; assertion `1_000495_5_001`; article `5`; span `1751-1863`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000495.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: stručne i administrativno-tehničke poslove za Odbor.
  - existing: Stručne i administrativno-tehničke poslove za potrebe Radne grupe obavljaće Ministarstvo rudarstva i energetike.
- `needs_verifier` rank `3` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `1_000360`; assertion `1_000360_8_001`; article `8`; span `2722-2834`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000360.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: stručne i administrativno-tehničke poslove za Odbor.
  - existing: Stručne i administrativno-tehničke poslove za potrebe Radne grupe obavljaće Ministarstvo rudarstva i energetike.

### SYNCASE_000323 `definition_changed` final `needs_verifier`
- `no_final_conflict` rank `1` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `verifier_did_not_return_conflict`
  - source: doc `10_000894`; assertion `10_000894_9_004`; article `9`; span `10429-10611`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\15. Upravljanje otpadom\000894.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `od obezbeđenog ograđenog i/ili odvojenog prostora prostorije i/ili objekta sa kontrolisanim pristupom i dodatni suprotan element` vs existing `od obezbeđenog ograđenog i/ili odvojenog prostora prostorije i/ili objekta sa kontrolisanim pristupom`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: mesto za skladištenje farmaceutskog otpada znači od obezbeđenog ograđenog i/ili odvojenog prostora prostorije i/ili objekta sa kontrolisanim pristupom i dodatni suprotan element.
  - existing: Mesto za skladištenje farmaceutskog otpada iz stava 1. ovog člana, sastoji se od obezbeđenog, ograđenog i/ili odvojenog prostora, prostorije i/ili objekta sa kontrolisanim pristupom.
- `needs_verifier` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `applicability_score_below_0.65`
  - source: doc `10_000894`; assertion `10_000894_9_001`; article `9`; span `9942-10081`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\15. Upravljanje otpadom\000894.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `od obezbeđenog ograđenog i/ili odvojenog prostora prostorije i/ili objekta sa kontrolisanim pristupom i dodatni suprotan element` vs existing `privremeno skladištenje farmaceutskog otpada u skladu sa zakonom kojim se uređuje upravljanje otpadom`; Different definition content for the same/similar term.
  - proposal: mesto za skladištenje farmaceutskog otpada znači od obezbeđenog ograđenog i/ili odvojenog prostora prostorije i/ili objekta sa kontrolisanim pristupom i dodatni suprotan element.
  - existing: Proizvođač farmaceutskog otpada vrši privremeno skladištenje farmaceutskog otpada u skladu sa zakonom kojim se uređuje upravljanje otpadom.

### SYNCASE_000324 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `3_000113`; assertion `3_000113_125_001`; article `125`; span `101341-101899`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\4. Advokatura, javno beležništvo i besplatna pravna pomoć\000113.txt`
  - applicability: same_case `True` score `0.8`; matched `legal_area, legal_role, procedure, validity`; blocking `-`; uncertain `institutions, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `disciplinary_liability disciplinary_liability dvostruko veći iznos od postojećeg Nepoštovanje ovog poslovnika ima za posledicu disciplinsku odgovornost javno...` vs existing `disciplinary_liability disciplinary_liability Nepoštovanje ovog poslovnika ima za posledicu disciplinsku odgovornost javnog beležnika, ako je to predviđeno z...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Nepoštovanje ovog poslovnika ima za posledicu disciplinsku odgovornost javnog beležnika, ako je to predviđeno zakonom ili Statutom Javnobeležničke komore. u dvostruko većem iznosu.
  - existing: Javni beležnik je dužan da se u svom radu pridržava pravila ovog poslovnika. Nepoštovanje ovog poslovnika ima za posledicu disciplinsku odgovornost javnog beležnika, ako je to predviđeno zakonom ili Statutom Javnobeležničke komore.
- `needs_verifier` rank `4` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `candidate_requires_verifier`
  - source: doc `3_000114`; assertion `3_000114_19_001`; article `19`; span `24141-25231`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\4. Advokatura, javno beležništvo i besplatna pravna pomoć\000114.txt`
  - applicability: same_case `True` score `0.6643`; matched `legal_area, legal_role, validity`; blocking `-`; uncertain `exceptions, institutions, procedure, territory`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Za povredu norme izriče se Nepoštovanje ovog poslovnika ima za posledicu disciplinsku odgovornost javnog beležnika, ako je to predviđeno zakonom ili Statutom Javnobeležničke komore. u dvostruko većem iznosu.
  - existing: Javni beležnik i lica zaposlena kod javnog beležnika imaju dužnost čuvanja javnobeležničke tajne, u skladu sa zakonom. Obaveza čuvanja javnobeležničke tajne postoji i nakon prestanka vršenja javnobeležničke delatnosti, odnosno nakon prestanka rada kod javnog beležnika. Javni beležnik se oslobađa dužnosti čuvanja javnobeležničke tajne u slučajevima propisanim zakonom.

### SYNCASE_000330 `expired_existing` final `needs_verifier`
- `needs_verifier` rank `2` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `1_001009`; assertion `1_001009_9_001`; article `9`; span `3576-3979`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001009.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Podaci o roku čuvanja i upotrebi podataka o ličnosti sadrže datum uspostavljanja zbirke podataka i rokove čuvanja i korišćenja podataka o ličnosti određenih zakonom ili drugim propisom. Ako vreme korišćenja podataka o ličnosti nije određeno zakonom ili drugim propisom, u evidenciju se upisuje rok koji je neophodan za ostvarenje svrhe obrade zbog koje su podaci o ličnosti prikupljeni. Evidencija iz st. 1. i 2. ovog člana sadrži i oznaku o brisanju podataka o ličnosti posle proteka roka za čuvanje i korišćenje podataka. Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala.
  - existing: Podaci o pravnom osnovu obrade, odnosno uspostavljanju zbirke podataka, koji se prikupljaju i obrađuju uz pristanak lica na koje se podaci o ličnosti odnose, odnosno ovlašćenog lica, sadrže oznaku o načinu davanja pristanka. Za prikupljanje i obradu podataka o ličnosti, u slučajevima određenim zakonom ili drugim propisom, navodi se i odredba zakona ili propisa kojim se utvrđuje prikupljanje podataka.
- `needs_verifier` rank `3` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `1_001009`; assertion `1_001009_5_001`; article `5`; span `1175-2342`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001009.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Podaci o roku čuvanja i upotrebi podataka o ličnosti sadrže datum uspostavljanja zbirke podataka i rokove čuvanja i korišćenja podataka o ličnosti određenih zakonom ili drugim propisom. Ako vreme korišćenja podataka o ličnosti nije određeno zakonom ili drugim propisom, u evidenciju se upisuje rok koji je neophodan za ostvarenje svrhe obrade zbog koje su podaci o ličnosti prikupljeni. Evidencija iz st. 1. i 2. ovog člana sadrži i oznaku o brisanju podataka o ličnosti posle proteka roka za čuvanje i korišćenje podataka. Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala.
  - existing: Evidencija o obradi podataka o ličnosti, u skladu sa zakonom, sadrži podatke o: vrsti podataka o ličnosti o kojima se vodi evidencija i nazivu zbirke podataka o ličnosti (u daljem tekstu: zbirka podataka); vrsti radnje obrade; nazivu, imenu, sedištu i adresi rukovaoca; datumu započinjanja obrade, odnosno uspostavljanju zbirke podataka; svrsi obrade; pravnom osnovu obrade, odnosno uspostavljanju zbirke podataka; kategoriji lica na koje se podaci o ličnosti odnose; vrsti i stepenu tajnosti podataka o ličnosti; načinu prikupljanja i čuvanja podataka o ličnosti; roku čuvanja i upotrebe podataka...
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `1_001009`; assertion `1_001009_6_003`; article `6`; span `2568-2726`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001009.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Podaci o roku čuvanja i upotrebi podataka o ličnosti sadrže datum uspostavljanja zbirke podataka i rokove čuvanja i korišćenja podataka o ličnosti određenih zakonom ili drugim propisom. Ako vreme korišćenja podataka o ličnosti nije određeno zakonom ili drugim propisom, u evidenciju se upisuje rok koji je neophodan za ostvarenje svrhe obrade zbog koje su podaci o ličnosti prikupljeni. Evidencija iz st. 1. i 2. ovog člana sadrži i oznaku o brisanju podataka o ličnosti posle proteka roka za čuvanje i korišćenje podataka. Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala.
  - existing: Ako naziv zbirke podataka nije određen posebnim zakonom, naziv određuje rukovalac posebnom odlukom kojom se određuje način i svrha obrade podataka o ličnosti.

### SYNCASE_000335 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `5_000006`; assertion `5_000006_8_001`; article `8`; span `4668-4991`; path `zakoni_txt\5 MONETARNI SISTEM, FINANSIJSKE ORGANIZACIJE I FINANSIJSKO POSLOVANjE\1. Narodna banka\000006.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: aktivnosti iz oblasti mikroprudencijalne i makroprudencijalne politike radi smanjenja sistemskog rizika i očuvanja i jačanja stabilnosti finansijskog sistema.
  - existing: Narodna banka Srbije sprovodiće aktivnosti iz oblasti mikroprudencijalne i makroprudencijalne politike radi smanjenja sistemskog rizika i očuvanja i jačanja stabilnosti finansijskog sistema, vodeći računa o tome da se te aktivnosti sprovode transparentno i da ne umanjuju efikasnost osnovnog instrumenta monetarne politike.
- `needs_verifier` rank `2` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `5_000003`; assertion `5_000003_12_001`; article `12`; span `4593-4812`; path `zakoni_txt\5 MONETARNI SISTEM, FINANSIJSKE ORGANIZACIJE I FINANSIJSKO POSLOVANjE\1. Narodna banka\000003.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: aktivnosti iz oblasti mikroprudencijalne i makroprudencijalne politike radi smanjenja sistemskog rizika i očuvanja i jačanja stabilnosti finansijskog sistema.
  - existing: Narodna banka Srbije sprovodiće mere u okviru mikroprudencijalne i makroprudencijalne politike s ciljem očuvanja stabilnosti finansijskog sistema, sprečavanja nastanka sistemskih rizika i ublažavanja njihovih posledica.

### SYNCASE_000338 `definition_changed` final `conflict`
- `conflict` rank `1` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000749`; assertion `10_000749_4_001`; article `4`; span `1694-2153`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\13. Nacionalni parkovi i zaštićena područja\000749.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `režim zaštite i i ii stepena i dodatni suprotan element` vs existing `režim zaštite i i ii stepena`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: područje Specijalnog rezervata prirode Bagremara u Gazdinskoj jedinici Bagremara znači režim zaštite I i II stepena i dodatni suprotan element.
  - existing: Na području Specijalnog rezervata prirode „Bagremara“, u Gazdinskoj jedinici „Bagremara“, utvrđuje se režim zaštite I i II stepena.

### SYNCASE_000355 `different_territory` final `no_conflict`
- `no_final_conflict` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `verifier_did_not_return_conflict`
  - source: doc `6_000136`; assertion `6_000136_2_001`; article `2`; span `1852-3397`; path `zakoni_txt\6 SVOJINSKI I OBLIGACIONI, PORODIČNI I BRAČNI ODNOSI\6. Autorsko i srodna prava\000136.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `interpretacija proizvodjac fonograma fonogram naknada repertoar predmet zastite prihod` vs existing `značenje`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: Izrazi upotrebljeni u tarifi imaju sledeće značenje: Izraz interpretacija, podrazumeva interpretaciju koja je zabeležena na fonogram od čijeg je zakonitog izdavanja, odnosno ukoliko fonogram nije izdat, po njegovom objavljivanju, proteklo 50 godina, pa do isteka perioda zaštite, a počevši od fonograma izdatih 1953. godine pa nadalje. Pod proizvođačem fonograma podrazumeva se pravno ili fizičko lice koje je u tekućoj godini imalac odnosno nosilac prava proizvođača fonograma za dati fonogram i to za pravo umnožavanja, stavljanja u promet i/ili činjenja dostupnim fonograma javnosti, i koje mož...
  - existing: Pojedini izrazi upotrebljeni u ovoj tarifi imaju sledeće značenje: 1. Javno saopštavanje muzičkih dela, interpretacija i fonograma je: a) javno saopštavanje muzičkih dela, interpretacija i fonograma koji se emituju; b) javno saopštavanje muzičkih dela, interpretacija i fonograma sa nosača zvuka i nosača zvuka i slike. 2. Organizacije za kolektivno ostvarivanje autorskog i srodnih prava (u daljem tekstu: organizacije) su Organizacija muzičkih autora Srbije – Sokoj, Mišarska 12–14, 11000, Beograd (u daljem tekstu: organizacija Sokoj), Organizacija za kolektivno ostvarivanje prava interpretato...

### SYNCASE_000366 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `5_000048`; assertion `5_000048_12_002`; article `12`; span `7674-8011`; path `zakoni_txt\5 MONETARNI SISTEM, FINANSIJSKE ORGANIZACIJE I FINANSIJSKO POSLOVANjE\1. Narodna banka\000048.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Izuzetno od stava 2. ove tačke, pored konačnih podataka iz tog stava, banke u skladu sa uputstvom iz tog stava za prethodni mesec dostavljaju i preliminarne podatke o kamatnim stopama na kredite i depozite na nove poslove za sektor stanovništva i nefinansijski sektor, i to najkasnije trećeg radnog dana u tekućem mesecu do 12.00 časova. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Izuzetno od stava 2. ove tačke, pored konačnih podataka iz tog stava, banke u skladu sa uputstvom iz tog stava za prethodni mesec dostavljaju i preliminarne podatke o kamatnim stopama na kredite i depozite na nove poslove za sektor stanovništva i nefinansijski sektor, i to najkasnije trećeg radnog dana u tekućem mesecu do 12.00 časova.


## Failure Sample

- `SYNCASE_000169` `deadline_conflict` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '11_000035_10_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '11_000037_7_001'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '11_000037_7_002'}]`
- `SYNCASE_000323` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '10_000894_9_004'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '10_000894_9_001'}]`
- `SYNCASE_000368` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '8_000209_2_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'CONDITION_REMOVED_001', 'assertion_id': '8_000209_3_001'}]`
- `SYNCASE_000413` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '1_000720_3_002'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '1_000720_3_001'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '1_000715_2_002'}, {'rank': 5, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '1_000705_2_002'}]`
- `SYNCASE_000428` `definition_changed` expected `True` final `no_conflict` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '3_000359_8_002'}]`
- `SYNCASE_000638` `definition_changed` expected `True` final `no_conflict` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '3_000049_2_001'}]`
- `SYNCASE_000664` `deadline_conflict` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '1_000445_7_001'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '1_000356_4_001'}, {'rank': 5, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '1_000345_6_001'}]`
- `SYNCASE_000756` `exception_removed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_000818` `definition_changed` expected `True` final `no_conflict` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '1_000727_1_001'}]`
- `SYNCASE_000833` `definition_changed` expected `True` final `no_conflict` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '6_000007_1_003'}, {'rank': 3, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '6_000007_1_002'}]`
- `SYNCASE_000904` `deadline_conflict` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001103` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '3_000309_2_008'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '3_000309_2_010'}, {'rank': 5, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '3_000309_2_007'}]`
- `SYNCASE_001178` `definition_changed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001186` `permission_to_prohibition` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001296` `exception_removed` expected `True` final `no_conflict` findings `[{'rank': 3, 'status': 'no_final_conflict', 'rule_id': 'EXCEPTION_REMOVED_001', 'assertion_id': '4_000304_5_001'}]`
- `SYNCASE_001369` `deadline_conflict` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '6_000081_9_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '6_000074_9_001'}, {'rank': 4, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '12_000191_17_001'}, {'rank': 5, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '12_000219_11_001'}]`
- `SYNCASE_001790` `competence_transfer` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001808` `definition_changed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001895` `competence_transfer` expected `True` final `no_conflict` findings `[{'rank': 2, 'status': 'no_final_conflict', 'rule_id': 'COMPETENCE_TRANSFER_001', 'assertion_id': '4_000592_1_001'}]`
