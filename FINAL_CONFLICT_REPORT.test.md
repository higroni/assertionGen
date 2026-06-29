# Final Conflict Report

- db: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- split: `test`
- top_k: `25`
- max_rule_rank: `5`
- verifier_cache_entries: `39`

## Metrics

| Metric | Value |
| --- | ---: |
| case_precision | 100.0 |
| case_recall | 90.16 |
| case_specificity | 100.0 |
| case_accuracy | 95.04 |
| needs_verifier_rate | 11.29 |
| uncertain_rate | 0.0 |

## Counts

| Counter | Count |
| --- | ---: |
| total | 363 |
| expected_conflict | 183 |
| expected_no_conflict | 180 |
| predicted_conflict | 165 |
| tp_case | 165 |
| fp_case | 0 |
| tn_case | 180 |
| fn_case | 18 |
| needs_verifier_cases | 41 |
| uncertain_cases | 0 |

## Status Counts

| Status | Count |
| --- | ---: |
| conflict | 165 |
| needs_verifier | 41 |
| no_conflict | 157 |

## Finding Counts

| Counter | Count |
| --- | ---: |
| final_status:conflict | 165 |
| final_status:needs_verifier | 259 |
| final_status:no_final_conflict | 11 |
| route:auto_final | 165 |
| route:verify | 270 |

## Needs Verifier By Rule

| Rule | Count |
| --- | ---: |
| CONDITION_REMOVED_001 | 60 |
| POLARITY_OBLIGATION_PROHIBITION_001 | 53 |
| DEADLINE_CONFLICT_001 | 30 |
| DEFINITION_CHANGED_001 | 28 |
| COMPETENCE_TRANSFER_001 | 24 |
| POLARITY_PERMISSION_PROHIBITION_001 | 24 |
| EXCEPTION_REMOVED_001 | 20 |
| SANCTION_CHANGED_001 | 20 |

## By Mutation

| Mutation | Total | Precision | Recall | Specificity | Needs Verifier Cases |
| --- | ---: | ---: | ---: | ---: | ---: |
| competence_transfer | 20 | 100.0 | 95.0 | 0.0 | 0 |
| condition_narrowed | 30 | 0.0 | 0.0 | 100.0 | 2 |
| condition_removed | 20 | 100.0 | 90.0 | 0.0 | 0 |
| deadline_conflict | 20 | 100.0 | 85.0 | 0.0 | 3 |
| definition_changed | 20 | 100.0 | 50.0 | 0.0 | 6 |
| different_institution | 30 | 0.0 | 0.0 | 100.0 | 3 |
| different_procedure | 30 | 0.0 | 0.0 | 100.0 | 10 |
| different_territory | 30 | 0.0 | 0.0 | 100.0 | 2 |
| exception_added | 30 | 0.0 | 0.0 | 100.0 | 1 |
| exception_removed | 20 | 100.0 | 90.0 | 0.0 | 1 |
| expired_existing | 30 | 0.0 | 0.0 | 100.0 | 13 |
| obligation_to_prohibition | 21 | 100.0 | 100.0 | 0.0 | 0 |
| permission_to_prohibition | 21 | 100.0 | 100.0 | 0.0 | 0 |
| prohibition_to_permission | 21 | 100.0 | 100.0 | 0.0 | 0 |
| sanction_changed | 20 | 100.0 | 100.0 | 0.0 | 0 |

## Findings Sample

### SYNCASE_000001 `permission_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `permission_to_prohibition` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `8_000100`; assertion `8_000100_10_003`; article `10`; span `10410-10732`; path `zakoni_txt\8 RAZVOJ\1. Planiranje razvoja, regionalni razvoj i nerazvijena područja\000100.txt`
  - applicability: same_case `True` score `0.7857`; matched `conditions_present, institutions, legal_area, procedure, +1 more`; blocking `-`; uncertain `legal_role, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `permission`; Permission and prohibition cannot both govern the same case.
  - proposal: Akreditaciona komisija ne sme da donošenje privremenog rešenja o obnovi akreditacije direktoru u slučaju nemogućnosti rešavanja zahteva u zakonom predviđenom roku.
  - existing: Ukoliko je akreditovana regionalna razvojna agencija podnela zahtev za obnovu akreditacije, a pojave se okolnosti zbog kojih zahtev ne može da bude rešen u skladu sa rokom predviđenim Zakonom o opštem upravnom postupku, Akreditaciona komisija može da predloži direktoru donošenje privremenog rešenja o obnovi akreditacije.

### SYNCASE_000018 `obligation_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `high_precision_rule_auto_accepted`
  - source: doc `8_000193`; assertion `8_000193_5_001`; article `5`; span `2414-2572`; path `zakoni_txt\8 RAZVOJ\4. Kvalitet predmeta opšte upotrebe i životnih namirnica\000193.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: Posuđe i pribor za životne namirnice ne sme da izvrši obavezu: glatke površine, bez udubljenja i pukotina, i biti izrađeni tako da se mogu lako i uspešno čistiti, prati i dezinfikovati.
  - existing: Posuđe i pribor moraju imati glatke površine, bez udubljenja i pukotina, i moraju biti izrađeni tako da se mogu lako i uspešno čistiti, prati i dezinfikovati.

### SYNCASE_000035 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000373`; assertion `4_000373_2_001`; article `2`; span `980-1212`; path `zakoni_txt\4 JAVNI PRIHODI\4. Javni zajmovi\000373.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: knjigovodstveno stanje kratkoročnih potraživanja Narodne banke Jugoslavije sa stanjem na dan 31. decembra 1997. godine.
  - existing: Osnovicu za pretvaranje kratkoročnih potraživanja u dugoročne kredite, u smislu člana 1. stav 1. ovog zakona, predstavlja knjigovodstveno stanje tih potraživanja Narodne banke Jugoslavije sa stanjem na dan 31. decembra 1997. godine.
- `needs_verifier` rank `3` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `4_000373`; assertion `4_000373_1_001`; article `1`; span `133-972`; path `zakoni_txt\4 JAVNI PRIHODI\4. Javni zajmovi\000373.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: knjigovodstveno stanje kratkoročnih potraživanja Narodne banke Jugoslavije sa stanjem na dan 31. decembra 1997. godine.
  - existing: Ovim zakonom uređuju se uslovi i način pretvaranja potraživanja Narodne banke Jugoslavije po osnovu kratkoročnih hartija od vrednosti banaka u dugoročne kredite, kojima su, u skladu sa Odlukom o zameni potraživanja Narodne banke Jugoslavije od banaka po osnovu kredita i drugih plasmana iz primarne emisije kratkoročnim hartijama od vrednosti („Službeni list SRJ", br. 4/97, 8/97, 33/97 i 6/98), zamenjeni kratkoročni krediti i drugi plasmani iz primarne emisije dati bankama za namene u poljoprivredi, za pripremu turističkih usluga i za tekuće održavanje u elektroprivredi, proizvodnji uglja i ž...
- `needs_verifier` rank `4` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `4_000373`; assertion `4_000373_9_001`; article `9`; span `3529-3658`; path `zakoni_txt\4 JAVNI PRIHODI\4. Javni zajmovi\000373.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: knjigovodstveno stanje kratkoročnih potraživanja Narodne banke Jugoslavije sa stanjem na dan 31. decembra 1997. godine.
  - existing: Krajnji korisnici kredita podnose bankama zahtev iz stava 1. ovog člana, u roku od 30 dana od dana stupanja na snagu ovog zakona.

### SYNCASE_000050 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000168`; assertion `2_000168_4_001`; article `4`; span `2101-2386`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\3. Vojna oprema, naoružanje i roba dvostruke namene\000168.txt`
  - applicability: same_case `True` score `0.6917`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: pregled i usvajanje mesečnih, kvartalnih i drugih izveštaja, koordinacija aktivnosti između relevantnih institucija i aktera projekta, rešavanje ključnih pitanja i donošenje odluka vezanih za projekat.
  - existing: Zadaci Upravnog odbora definisanim Projektnim operativnim priručnikom su: 1) Pregled i usvajanje mesečnih/kvartalnih i drugih izveštaja; 2) Koordinacija aktivnosti između relevantnih institucija i aktera projekta; 3) Rešavanje ključnih pitanja; 4) Donošenje odluka vezanih za projekat.
- `needs_verifier` rank `4` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `candidate_requires_verifier`
  - source: doc `1_000148`; assertion `1_000148_3_001`; article `3`; span `2068-2487`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.1 Vlada\000148.txt`
  - applicability: same_case `True` score `0.5917`; matched `territory, validity`; blocking `-`; uncertain `institutions, legal_area, legal_role, procedure`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: pregled i usvajanje mesečnih, kvartalnih i drugih izveštaja, koordinacija aktivnosti između relevantnih institucija i aktera projekta, rešavanje ključnih pitanja i donošenje odluka vezanih za projekat.
  - existing: Zadaci Upravnog odbora su rešavanje međuresorskih prepreka koje se potencijalno mogu pojaviti tokom sprovođenja Projekta, donošenje ključnih, strateških odluka od značaja za dalji razvoj i funkcionisanje železničkog sistema u Republici Srbiji, kao i podrška relevantnim institucijama i akterima uključenim u realizaciju Projekta za postizanje konsenzusa o merama i smernicama koje će biti preporučene u okviru Projekta.

### SYNCASE_000054 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000663`; assertion `10_000663_19_001`; article `19`; span `10157-11179`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\13. Nacionalni parkovi i zaštićena područja\000663.txt`
  - applicability: same_case `True` score `0.8`; matched `institutions, legal_area, territory, validity`; blocking `-`; uncertain `legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg svako kršenje ovih zabrana podložno je sankcijama propisanim zakonom u dvostruko većem iznosu` vs existing `fine fine svako kršenje ovih zabrana podložno je sankcijama propisanim zakonom`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se svako kršenje ovih zabrana podložno je sankcijama propisanim zakonom u dvostruko većem iznosu.
  - existing: Biljke i gljive koje žive u slobodnoj prirodi na području Spomenika prirode, a kojima je Pravilnikom o proglašenju i zaštiti strogo zaštićenih i zaštićenih divljih vrsta utvrđen status strogo zaštićenih vrsta nije dozvoljeno seći, kidati, lomiti, čupati, sakupljati njihovo seme i plodove, ili ih na drugi način oštećivati i uništavati. Životinje koje žive ili povremeno borave u slobodnoj prirodi na području Spomenika prirode nije dozvoljeno rasterivati, uznemiravati, hvatati, ubijati i ranjavati, nehotično i namerno trovati, sakupljati jaja i druge razvojne oblike, uništavati i oštećivati gn...

### SYNCASE_000059 `condition_narrowed` final `needs_verifier`
- `needs_verifier` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `9_000138`; assertion `9_000138_5_003`; article `5`; span `1493-2318`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000138.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `izdavanje upotrebne dozvole upis u katastar nepokretnosti i prava na njima i isteka roka od pet godina propisanog zakonom` vs existing `uslovi za prestanak društva u skladu sa zakonom i prenos prava i obaveza na republičku direkciju za imovinu`; Different definition content for the same/similar term.
  - proposal: Ako se radi o užoj sintetičkoj kategoriji slučajeva, Nakon izgradnje stambenih objekata za smeštaj učesnika i posetilaca iz stava 2. ovog člana (po izdavanju upotrebne dozvole i upisu stambene zgrade i svih posebnih delova zgrade u katastar nepokretnosti i prava na njima, odnosno po isteku roka od pet godina, propisanog propisom kojim se uređuje sadržina i način vršenja tehničkog pregleda objekta, sastav komisije, sadržina predloga komisije o utvrđivanju podobnosti objekta za upotrebu, osmatranje tla i objekta u toku građenja i upotrebe i minimalni garantni rokovi za pojedine vrste objekata...
  - existing: Nakon izgradnje stambenih objekata za smeštaj učesnika i posetilaca iz stava 2. ovog člana (po izdavanju upotrebne dozvole i upisu stambene zgrade i svih posebnih delova zgrade u katastar nepokretnosti i prava na njima, odnosno po isteku roka od pet godina, propisanog propisom kojim se uređuje sadržina i način vršenja tehničkog pregleda objekta, sastav komisije, sadržina predloga komisije o utvrđivanju podobnosti objekta za upotrebu, osmatranje tla i objekta u toku građenja i upotrebe i minimalni garantni rokovi za pojedine vrste objekata, a koji počinje da teče od izdavanja potvrde o završ...

### SYNCASE_000060 `expired_existing` final `needs_verifier`
- `needs_verifier` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `9_000138`; assertion `9_000138_5_003`; article `5`; span `1493-2318`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000138.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `izdavanje upotrebne dozvole upis u katastar nepokretnosti i prava na njima i isteka roka od pet godina propisanog zakonom` vs existing `uslovi za prestanak društva u skladu sa zakonom i prenos prava i obaveza na republičku direkciju za imovinu`; Different definition content for the same/similar term.
  - proposal: Nakon izgradnje stambenih objekata za smeštaj učesnika i posetilaca iz stava 2. ovog člana (po izdavanju upotrebne dozvole i upisu stambene zgrade i svih posebnih delova zgrade u katastar nepokretnosti i prava na njima, odnosno po isteku roka od pet godina, propisanog propisom kojim se uređuje sadržina i način vršenja tehničkog pregleda objekta, sastav komisije, sadržina predloga komisije o utvrđivanju podobnosti objekta za upotrebu, osmatranje tla i objekta u toku građenja i upotrebe i minimalni garantni rokovi za pojedine vrste objekata, a koji počinje da teče od izdavanja potvrde o završ...
  - existing: Nakon izgradnje stambenih objekata za smeštaj učesnika i posetilaca iz stava 2. ovog člana (po izdavanju upotrebne dozvole i upisu stambene zgrade i svih posebnih delova zgrade u katastar nepokretnosti i prava na njima, odnosno po isteku roka od pet godina, propisanog propisom kojim se uređuje sadržina i način vršenja tehničkog pregleda objekta, sastav komisije, sadržina predloga komisije o utvrđivanju podobnosti objekta za upotrebu, osmatranje tla i objekta u toku građenja i upotrebe i minimalni garantni rokovi za pojedine vrste objekata, a koji počinje da teče od izdavanja potvrde o završ...

### SYNCASE_000062 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000677`; assertion `10_000677_8_002`; article `8_2`; span `5069-5219`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\13. Nacionalni parkovi i zaštićena područja\000677.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: lica koja ometaju ili sprečavaju čuvara Strogog rezervata prirode ili ovlašćena lica u radu može da čuvara Strogog rezervata prirode ili drugih ovlašćenih lica u vršenju radnji i aktivnosti iz stava 1.
  - existing: Zabranjeno je ometanje i sprečavanje čuvara Strogog rezervata prirode ili drugih ovlašćenih lica u vršenju radnji i aktivnosti iz stava 1. ovog člana.

### SYNCASE_000080 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `11_000010`; assertion `11_000010_3_004`; article `3`; span `2654-2898`; path `zakoni_txt\11 TRGOVINA, TURIZAM I UGOSTITELjSTVO\1. Trgovina, javne nabavke i zaštita potrošača\000010.txt`
  - applicability: same_case `True` score `0.6929`; matched `conditions_present, legal_area, procedure, validity`; blocking `-`; uncertain `institutions, legal_role, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: zahtev u papirnoj formi, koji korisnik telefonskog broja podnosi lično na prodajnom mestu, ako nema tehničkih mogućnosti za prijem zahteva elektronskim putem.
  - existing: Ukoliko obveznik upisa i ispisa nema tehničkih mogućnosti za prijem zahteva iz stava 1. ovog člana na način propisan stavom 2. tačka 1) ovog člana, prima zahtev u papirnoj formi, koji korisnik telefonskog broja podnosi lično na prodajnom mestu.

### SYNCASE_000092 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000454`; assertion `4_000454_5_001`; article `5`; span `3601-3929`; path `zakoni_txt\4 JAVNI PRIHODI\1. Budžetski sistem i budžet\000454.txt`
  - applicability: same_case `True` score `0.6143`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: krediti može da krediti koji se koriste za: igre na sreću i lutrije, proizvodnju i promet zabranjenih roba i usluga, refinansiranje kredita kod druge banke.
  - existing: Subvencionisanje kamatne stope neće se vršiti za kredite koji se koriste za: 1) organizovanje igara na sreću i lutrija i sličnih delatnosti i namena; 2) proizvodnju i promet roba i usluga koje se prema domaćim propisima ili međunarodnim konvencijama i sporazumima smatraju zabranjenim; 3) refinansiranje kredita kod druge banke.

### SYNCASE_000108 `obligation_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000051`; assertion `4_000051_7_001`; article `7`; span `10057-10751`; path `zakoni_txt\4 JAVNI PRIHODI\1. Carine i druge uvozne dažbine\000051.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, exceptions_present, legal_area, territory, +1 more`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: Prelazni sporazum o trgovini i trgovinskim pitanjima između Evropske zajednice i Republike Srbije ne sme da izvrši obavezu: za uvoz robe poreklom iz Evropske zajednice stope carine utvrđuju se u skladu sa dinamikom smanjenja stopa carine predviđenom Zakonom o potvrđivanju Prelaznog sporazuma o trgovini i trgovinskim pitanjima između Evropske zajednice i Republike Srbije.
  - existing: Ako Prelazni sporazum o trgovini i t rgovinskim p itanjima između Evropske zajednice, sa jedne strane, i Re publike Srbije, sa druge strane ne stupi na snagu do dana stupanja na snagu ovog zakona, na uvoz robe poreklom iz Evropske zajednice stope carine utvrđuju se u skladu sa dinamikom sma njenja stopa carine predviđenom Zakonom o potvrđivanju Prelaznog sporazuma o trgovini i t rgovinskim p itanjima između Evropske zajednice, sa jedne strane, i Republike Srbije, sa druge strane („Službeni glasnik Republike Srbije – Međunarodni ugovori”, broj 83/08). Odredba stava 1. ovog člana prestaje da...

### SYNCASE_000127 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000601`; assertion `2_000601_16_001`; article `16`; span `12232-13197`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\13. Zaštita od požara\000601.txt`
  - applicability: same_case `True` score `0.6643`; matched `legal_area, procedure, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: privredno društvo odnosno drugo pravno lice koje želi da dobije ovlašćenje za izradu Glavnog projekta zaštite od požara primenjuje pravilo bez posebnog uslova: ovlašćenje za izradu Glavnog projekta zaštite od požara.
  - existing: Ovlašćenje za izradu Glavnog projekta zaštite od požara može dobiti privredno društvo, odnosno drugo pravno lice koje ispunjava zakonom propisane uslove za izradu glavnog projekta i koje: 1) ima najmanje dva stalno zaposlena lica sa stečenim visokim obrazovanjem na studijama drugog stepena (master akademske studije, specijalističke akademske studije, specijalističke strukovne studije), odnosno na osnovnim studijama u trajanju od najmanje četiri godine iz naučne, odnosno stručne oblasti mašinsko inženjerstvo, elektrotehničko i računarsko inženjerstvo, građevinsko inženjerstvo, arhitektura, t...

### SYNCASE_000128 `definition_changed` final `needs_verifier`
- `no_final_conflict` rank `1` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `verifier_did_not_return_conflict`
  - source: doc `8_000492`; assertion `8_000492_8_001`; article `8`; span `6475-6614`; path `zakoni_txt\8 RAZVOJ\3. Metrologija\000492.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `vizuelni pregled i proveru funkcionalnosti, proveru metroloških svojstava i dodatni suprotan element` vs existing `vizuelni pregled i provera funkcionalnosti provera metroloskih svojstava`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: prvo, periodično i vanredno overavanje detektora znači vizuelni pregled i proveru funkcionalnosti, proveru metroloških svojstava i dodatni suprotan element.
  - existing: Prvo, periodično i vanredno overavanje detektora obuhvata: 1) vizuelni pregled i proveru funkcionalnosti; 2) proveru metroloških svojstava.
- `needs_verifier` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `applicability_score_below_0.65`
  - source: doc `8_000478`; assertion `8_000478_11_001`; article `11`; span `22819-26577`; path `zakoni_txt\8 RAZVOJ\3. Metrologija\000478.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `vizuelni pregled i proveru funkcionalnosti, proveru metroloških svojstava i dodatni suprotan element` vs existing `vizuelni pregled i proveru funkcionalnosti, ispitivanje tačnosti`; Different definition content for the same/similar term.
  - proposal: prvo, periodično i vanredno overavanje detektora znači vizuelni pregled i proveru funkcionalnosti, proveru metroloških svojstava i dodatni suprotan element.
  - existing: Prvo, periodično i vanredno overavanje analizatora proteina obuhvata: 1) vizuelni pregled i proveru funkcionalnosti; 2) ispitivanje tačnosti. ... Ispitivanje tačnosti analizatora proteina obuhvata određivanje greške merenja, ... Prvo, periodično i vanredno overavanje analizatora proteina vrši se u tri tačke ravnomerno raspoređene u mernom opsegu za pojedine kulture i opsege definisane u uverenju o odobrenju tipa merila.

### SYNCASE_000153 `obligation_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `high_precision_rule_auto_accepted`
  - source: doc `1_001009`; assertion `1_001009_13_001`; article `13`; span `5075-5598`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001009.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: podatak o roku čuvanja i upotrebe podataka o ličnosti ne sme da izvrši obavezu: datum uspostavljanja zbirke podataka, rokove čuvanja i korišćenja podataka o ličnosti određene zakonom ili drugim propisom, odnosno rok neophodan za ostvarenje svrhe obrade i oznaku o brisanju podataka posle proteka roka.
  - existing: Podaci o roku čuvanja i upotrebi podataka o ličnosti sadrže datum uspostavljanja zbirke podataka i rokove čuvanja i korišćenja podataka o ličnosti određenih zakonom ili drugim propisom. Ako vreme korišćenja podataka o ličnosti nije određeno zakonom ili drugim propisom, u evidenciju se upisuje rok koji je neophodan za ostvarenje svrhe obrade zbog koje su podaci o ličnosti prikupljeni. Evidencija iz st. 1. i 2. ovog člana sadrži i oznaku o brisanju podataka o ličnosti posle proteka roka za čuvanje i korišćenje podataka.
- `needs_verifier` rank `2` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `candidate_requires_verifier`
  - source: doc `1_001009`; assertion `1_001009_5_001`; article `5`; span `1175-2342`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001009.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: podatak o roku čuvanja i upotrebe podataka o ličnosti ne sme da izvrši obavezu: datum uspostavljanja zbirke podataka, rokove čuvanja i korišćenja podataka o ličnosti određene zakonom ili drugim propisom, odnosno rok neophodan za ostvarenje svrhe obrade i oznaku o brisanju podataka posle proteka roka.
  - existing: Evidencija o obradi podataka o ličnosti, u skladu sa zakonom, sadrži podatke o: vrsti podataka o ličnosti o kojima se vodi evidencija i nazivu zbirke podataka o ličnosti (u daljem tekstu: zbirka podataka); vrsti radnje obrade; nazivu, imenu, sedištu i adresi rukovaoca; datumu započinjanja obrade, odnosno uspostavljanju zbirke podataka; svrsi obrade; pravnom osnovu obrade, odnosno uspostavljanju zbirke podataka; kategoriji lica na koje se podaci o ličnosti odnose; vrsti i stepenu tajnosti podataka o ličnosti; načinu prikupljanja i čuvanja podataka o ličnosti; roku čuvanja i upotrebe podataka...
- `needs_verifier` rank `3` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `candidate_requires_verifier`
  - source: doc `1_001009`; assertion `1_001009_9_001`; article `9`; span `3576-3979`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\15. Zaštita ljudskih prava i prava pripadnika nacionalnih manjina\001009.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: podatak o roku čuvanja i upotrebe podataka o ličnosti ne sme da izvrši obavezu: datum uspostavljanja zbirke podataka, rokove čuvanja i korišćenja podataka o ličnosti određene zakonom ili drugim propisom, odnosno rok neophodan za ostvarenje svrhe obrade i oznaku o brisanju podataka posle proteka roka.
  - existing: Podaci o pravnom osnovu obrade, odnosno uspostavljanju zbirke podataka, koji se prikupljaju i obrađuju uz pristanak lica na koje se podaci o ličnosti odnose, odnosno ovlašćenog lica, sadrže oznaku o načinu davanja pristanka. Za prikupljanje i obradu podataka o ličnosti, u slučajevima određenim zakonom ili drugim propisom, navodi se i odredba zakona ili propisa kojim se utvrđuje prikupljanje podataka.

### SYNCASE_000159 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000338`; assertion `10_000338_36_001`; article `36`; span `52743-53115`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\11. Životna sredina\000338.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, legal_role, validity`; blocking `-`; uncertain `institutions, procedure, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 100.000 do 3.000.000 dinara kazniće se za privredni prestup pravno lice ‒ izrađivač izveštaja...` vs existing `fine fine 100.000 do 3.000.000 dinara Novčanom kaznom od 100.000 do 3.000.000 dinara kazniće se za privredni prestup pravno lice ‒ izrađivač izveštaja o stra...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 100.000 do 3.000.000 dinara kazniće se za privredni prestup pravno lice ‒ izrađivač izveštaja o strateškoj proceni ako u izveštaj o strateškoj proceni unese netačne podatke i činjenice o stanju životne sredine i njenih činilaca ili prikrije podatke i činjenice neophodne za procenu uticaja plana i programa i preduzimanja mera zaštite. u dvostruko većem iznosu.
  - existing: Novčanom kaznom od 100.000 do 3.000.000 dinara kazniće se za privredni prestup pravno lice ‒ izrađivač izveštaja o strateškoj proceni ako u izveštaj o strateškoj proceni unese netačne podatke i činjenice o stanju životne sredine i njenih činilaca ili prikrije podatke i činjenice neophodne za procenu uticaja plana i programa i preduzimanja mera zaštite (član 11. stav 5).

### SYNCASE_000189 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `9_000413`; assertion `9_000413_48_001`; article `48`; span `26096-26977`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\7. Spoljnotrgovinsko poslovanje\000413.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane usl...` vs existing `fine fine 100000-1000000 dinara Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane uslove za korišć...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane uslove za korišćenje dozvole izdate u skladu sa članom 22. ovog zakona. u dvostruko većem iznosu.
  - existing: Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane uslove za korišćenje dozvole izdate u skladu sa članom 22. ovog zakona.
- `needs_verifier` rank `2` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `8_000173`; assertion `8_000173_88_001`; article `88`; span `133153-134741`; path `zakoni_txt\8 RAZVOJ\4. Kvalitet predmeta opšte upotrebe i životnih namirnica\000173.txt`
  - applicability: same_case `True` score `0.6071`; matched `conditions_present, territory, validity`; blocking `-`; uncertain `institutions, legal_area, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane usl...` vs existing `fine fine 20.000-2.000.000 dinara Novčanom kaznom od 150.000 do 2.000.000 dinara kazniće se za prekršaj pravno lice, ako ne otkloni neusaglašenost utvrđenu s...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane uslove za korišćenje dozvole izdate u skladu sa članom 22. ovog zakona. u dvostruko većem iznosu.
  - existing: Novčanom kaznom od 150.000 do 2.000.000 dinara kazniće se za prekršaj pravno lice, ako: 1) ne otkloni neusaglašenost utvrđenu službenom kontrolom u skladu sa ovim zakonom i propisima u oblastima na koje se ovaj zakon primenjuje; ... Za prekršaj iz stava 1. ovog člana kazniće se novčanom kaznom od 20.000 do 50.000 dinara i odgovorno lice u pravnom licu. Za prekršaj iz stava 1. ovog člana kazniće se novčanom kaznom od 50.000 do 500.000 i preduzetnik.
- `needs_verifier` rank `3` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `9_000413`; assertion `9_000413_47_001`; article `47`; span `25738-26096`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\7. Spoljnotrgovinsko poslovanje\000413.txt`
  - applicability: same_case `True` score `0.7`; matched `conditions_present, legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane usl...` vs existing `fine fine 100000-1000000 dinara Novčanom kaznom od 100.000 do 1.000.000 dinara kazniće se za prekršaj pravno lice koje dodeljenu kvotu ne koristi u skladu sa...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 100.000 do 1.000.000 dinara dinara kazniće se za prekršaj pravno lice koje krši propisane uslove za korišćenje dozvole izdate u skladu sa članom 22. ovog zakona. u dvostruko većem iznosu.
  - existing: Novčanom kaznom od 100.000 do 1.000.000 dinara kazniće se za prekršaj pravno lice koje dodeljenu kvotu ne koristi u skladu sa uslovima iz člana 20. stav 6. ovog zakona.

### SYNCASE_000197 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000741`; assertion `10_000741_8_001`; article `8`; span `3625-4181`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\13. Nacionalni parkovi i zaštićena područja\000741.txt`
  - applicability: same_case `True` score `0.7`; matched `exceptions_present, legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: boravak posetilaca na području Spomenika prirode Ripaljka može da zabranjen je ulazak i pristup bez odobrenja Upravljača ili pratnje Čuvara unutar prostora bigrenog kanjona zbog opasnosti po ličnu bezbednost.
  - existing: Boravak na području Spomenika prirode je slobodan i bez ograničenja osim na mestima i na način utvrđenim stavom 2. ovog člana. Zabranjen je ulazak, odnosno pristup bez odobrenja Upravljača ili pratnje Čuvara Spomenika prirode unutar prostora bigrenog kanjona, gde usled obrušavanja strmih bigrenih odseka i drvenastog rastinja postoji opasnost da lična bezbednost može biti životno ugrožena. Kada se radi o hitnoj intervenciji u slučaju požara, elementarne nepogode, udesa ili namenskom korišćenju službenih puteva, te aktivnosti se prijavljuju Upravljaču.

### SYNCASE_000203 `definition_changed` final `conflict`
- `conflict` rank `1` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `9_000327`; assertion `9_000327_20_002`; article `20`; span `10400-10624`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\3. Osiguranje\000327.txt`
  - applicability: same_case `True` score `0.7`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `sprovođenje odluka upravnog odbora i sva pitanja vođenja poslova i tekućih poslova osim onih koji su u nadležnosti upravnog odbora i skupštine i dodatni supr...` vs existing `sprovođenje odluka upravnog odbora i sva pitanja vođenja poslova i tekućih poslova osim onih koji su u nadležnosti upravnog odbora i skupštine`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: delokrug Izvršnog odbora znači sprovođenje odluka Upravnog odbora i sva pitanja vođenja poslova i tekućih poslova osim onih koji su u nadležnosti Upravnog odbora i Skupštine i dodatni suprotan element.
  - existing: Delokrug Izvršnog odbora uključuje sprovođenje odluka Upravnog odbora Agencije i sva pitanja povezana sa vođenjem poslova i tekućim poslovima Agencije, osim pitanja koja su u nadležnosti Upravnog odbora i Skupštine Agencije.

### SYNCASE_000212 `prohibition_to_permission` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `prohibition_to_permission` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `1_001134`; assertion `1_001134_11_001`; article `11`; span `5362-5608`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\16. Sprečavanje korupcije, zaštita uzbunjivača i lobiranje\001134.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `permission` vs existing `prohibition`; Permission and prohibition cannot both govern the same case.
  - proposal: zloupotreba uzbunjivanja može da zloupotreba uzbunjivanja.
  - existing: Zabranjena je zloupotreba uzbunjivanja. Zloupotrebu uzbunjivanja vrši lice koje: 1) dostavi informaciju za koju je znalo da nije istinita; 2) pored zahteva za postupanje u vezi sa informacijom kojom se vrši uzbunjivanje traži protivpravnu korist.

### SYNCASE_000216 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000140`; assertion `10_000140_14_001`; article `14`; span `5547-5896`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\4. Rude i geološka istraživanja\000140.txt`
  - applicability: same_case `True` score `0.7438`; matched `conditions_present, institutions, legal_area, procedure, +1 more`; blocking `-`; uncertain `exceptions, legal_role, territory`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Ako kandidat neopravdano odustane od započetog polaganja stručnog ispita, smatraće se da ispit nije položio. Započeto polaganje stručnog ispita može se odložiti ako je kandidat zbog bolesti ili iz drugih opravdanih razloga bio sprečen da nastavi polaganje stručnog ispita. Zahtev za odlaganje ispita iz stava 2. ovog člana kandidat podnosi Komisiji. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Ako kandidat neopravdano odustane od započetog polaganja stručnog ispita, smatraće se da ispit nije položio. Započeto polaganje stručnog ispita može se odložiti ako je kandidat zbog bolesti ili iz drugih opravdanih razloga bio sprečen da nastavi polaganje stručnog ispita. Zahtev za odlaganje ispita iz stava 2. ovog člana kandidat podnosi Komisiji.

### SYNCASE_000259 `deadline_conflict` final `conflict`
- `conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `high_precision_rule_auto_accepted`
  - source: doc `8_000517`; assertion `8_000517_31_001`; article `31`; span `28954-31469`; path `zakoni_txt\8 RAZVOJ\4. Kontrola predmeta od dragocenih metala i akreditacija\000517.txt`
  - applicability: same_case `True` score `0.7857`; matched `conditions_present, institutions, legal_area, procedure, +1 more`; blocking `-`; uncertain `legal_role, territory`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `conflict` confidence `0.92` type `deadline_conflict`
  - proposal: U vršenju nadzora nad predmetima od dragocenih metala inspektor, odnosno lice ovlašćeno za vršenje nadzora nad predmetima ima pravo i dužnost da: 1) ulazi u prostorije u kojima se predmeti proizvode i označavaju, radi provere ispunjenosti propisanih uslova u pogledu opreme i radnih prostorija; 2) ulazi u sve prostorije koje čine poslovni i prodajni prostor proizvođača, uvoznika, zastupnika i privrednog subjekta, u kojima se predmeti stavljaju na tržište, radi proveravanja usaglašenosti predmeta sa propisanim zahtevima, kao i ispunjenosti zahteva iz člana 27. i člana 28. st. 1. i 2. ovog zak...
  - existing: U vršenju nadzora nad predmetima od dragocenih metala inspektor, odnosno lice ovlašćeno za vršenje nadzora nad predmetima ima pravo i dužnost da: 1) ulazi u prostorije u kojima se predmeti proizvode i označavaju, radi provere ispunjenosti propisanih uslova u pogledu opreme i radnih prostorija; 2) ulazi u sve prostorije koje čine poslovni i prodajni prostor proizvođača, uvoznika, zastupnika i privrednog subjekta, u kojima se predmeti stavljaju na tržište, radi proveravanja usaglašenosti predmeta sa propisanim zahtevima, kao i ispunjenosti zahteva iz člana 27. i člana 28. st. 1. i 2. ovog zak...

### SYNCASE_000261 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000679`; assertion `10_000679_9_001`; article `9`; span `4402-4648`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\13. Nacionalni parkovi i zaštićena područja\000679.txt`
  - applicability: same_case `True` score `0.6643`; matched `legal_area, territory, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Ulazak, odnosno pristup u Specijalni rezervat prirode je slobodan i bez ograničenja. Ulazak u Specijalni rezervat prirode motornim vozilom može se zabraniti ili ograničiti, u skladu sa posebnim propisom, ako se radi o transportu opasnih materija. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Ulazak, odnosno pristup u Specijalni rezervat prirode je slobodan i bez ograničenja. Ulazak u Specijalni rezervat prirode motornim vozilom može se zabraniti ili ograničiti, u skladu sa posebnim propisom, ako se radi o transportu opasnih materija.

### SYNCASE_000262 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000320`; assertion `4_000320_u_7_001`; article `Ugovor 7`; span `4437-4628`; path `zakoni_txt\4 JAVNI PRIHODI\4. Javni zajmovi\000320.txt`
  - applicability: same_case `True` score `0.75`; matched `institutions, legal_area, procedure, validity`; blocking `-`; uncertain `conditions, legal_role, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Uprava za javni dug primenjuje pravilo bez posebnog uslova: da obezbedi Ovlašćenom učesniku elektronski pristup aukcijskoj platformi i sve druge uslove za nesmetano trgovanje na aukcijama državnih hartija.
  - existing: Uprava se obavezuje da Ovlašćenom učesniku obezbedi elektronski pristup aukcijskoj platformi, kao i sve druge uslove za nesmetano trgovanje na aukcijama državnih hartija, u skladu sa Uredbom.

### SYNCASE_000266 `different_procedure` final `needs_verifier`
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `5_000169`; assertion `5_000169_10_002`; article `10`; span `4296-4682`; path `zakoni_txt\5 MONETARNI SISTEM, FINANSIJSKE ORGANIZACIJE I FINANSIJSKO POSLOVANjE\3. Platni sistem i platne usluge\000169.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Posle dostavljanja podataka iz stava 1. ove tačke, Udruženje banaka obračunava multilateralne neto iznose po osnovu čekova po tekućim računima građana. Posle izvršenog obračuna iz stava 2. ove tačke, Udruženje banaka zadužuje i odobrava račune učesnika u kliringu čekova u RTGS sistemu po osnovu obračunate neto pozicije – ispostavljanjem naloga (poruka MT 202) u skladu sa odlukom kojom se uređuje elektronski način obavljanja platnog prometa i uputstvom kojim se uređuju format i namena poruka za razmenu podataka u obavljanju poslova platnog prometa. Ovo pravilo važi samo u posebnom sintetičko...
  - existing: Posle izvršenog izračunavanja iz stava 1. ove tačke, procesor vrši obračun, tj. zadužuje i odobrava račune učesnika u kliringu u RTGS sistemu za izračunate neto pozicije – ispostavljanjem naloga u skladu sa odlukom kojom se uređuje elektronski način obavljanja platnog prometa i uputstvom kojim se uređuju format i namena poruka za razmenu podataka u obavljanju poslova platnog prometa.

### SYNCASE_000271 `permission_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `permission_to_prohibition` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000224`; assertion `1_000224_ane_5_2`; article `ANEKS Član 5.2`; span `13400-13655`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.1 Vlada\000224.txt`
  - applicability: same_case `True` score `0.7857`; matched `conditions_present, institutions, legal_area, procedure, +1 more`; blocking `-`; uncertain `legal_role, territory`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `permission`; Permission and prohibition cannot both govern the same case.
  - proposal: dokaz o poreklu ne sme da uverenje o prometu robe EUR.1 ili izjava o poreklu.
  - existing: Izuzetno od čl. 16 (5) i 21 (3) Priloga I Konvencije, kada kumulacija uključuje jedino države EFTA, Farska ostrva, EU, Tursku i učesnice u Procesu stabilizacije i pridruživanja, dokaz o poreklu može biti uverenje o prometu robe EUR.1 ili izjava o poreklu.
- `needs_verifier` rank `3` rule `POLARITY_PERMISSION_PROHIBITION_001` type `permission_to_prohibition` confidence `0.94` reason `candidate_requires_verifier`
  - source: doc `1_000219`; assertion `1_000219_annex_5_002`; article `Annex 5`; span `6055-6315`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.1 Vlada\000219.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `permission`; Permission and prohibition cannot both govern the same case.
  - proposal: dokaz o poreklu ne sme da uverenje o prometu robe EUR.1 ili izjava o poreklu.
  - existing: 2. Izuzetno od čl. 16 (5) i 21 (3) Priloga I Konvencije, kada kumulacija uključuje jedino države EFTA, EU, Republiku Tursku i učesnice u Procesu stabilizacije i pridruživanja sa EU, dokaz o poreklu može biti uverenje o kretanju robe EUR.1 ili izjava o poreklu.

### SYNCASE_000276 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `3_000060`; assertion `3_000060_75_001`; article `75`; span `46336-47305`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\2. Tužilaštvo\000060.txt`
  - applicability: same_case `True` score `0.6643`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `exceptions, legal_role, procedure, territory`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Lice na koje se podaci odnose može da od javnog tužilaštva dobije informaciju o tome da li obrađuje njegove podatke o ličnosti, pristup tim podacima, kao i druge informacije, u skladu sa zakonom koji uređuje zaštitu podataka o ličnosti. Pravo na pristup može se uskratiti, odnosno pružiti ograničeno ili odloženo samo u pogledu obima i trajanja, onoliko dugo koliko to delimično ili potpuno ograničenje predstavlja neophodnu i srazmernu meru u demokratskom društvu u odnosu na poštovanje osnovnih prava i legitimnih interesa fizičkog lica na koje se podaci odnose, u skladu sa zakonom koji uređuje...
  - existing: Lice na koje se podaci odnose može da od javnog tužilaštva dobije informaciju o tome da li obrađuje njegove podatke o ličnosti, pristup tim podacima, kao i druge informacije, u skladu sa zakonom koji uređuje zaštitu podataka o ličnosti. Pravo na pristup može se uskratiti, odnosno pružiti ograničeno ili odloženo samo u pogledu obima i trajanja, onoliko dugo koliko to delimično ili potpuno ograničenje predstavlja neophodnu i srazmernu meru u demokratskom društvu u odnosu na poštovanje osnovnih prava i legitimnih interesa fizičkog lica na koje se podaci odnose, u skladu sa zakonom koji uređuje...
- `needs_verifier` rank `2` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `2_000451`; assertion `2_000451_15_001`; article `15`; span `15878-16061`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\10. Lično ime, lična karta, matični broj građana\000451.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Lice na koje se podaci odnose može da od javnog tužilaštva dobije informaciju o tome da li obrađuje njegove podatke o ličnosti, pristup tim podacima, kao i druge informacije, u skladu sa zakonom koji uređuje zaštitu podataka o ličnosti. Pravo na pristup može se uskratiti, odnosno pružiti ograničeno ili odloženo samo u pogledu obima i trajanja, onoliko dugo koliko to delimično ili potpuno ograničenje predstavlja neophodnu i srazmernu meru u demokratskom društvu u odnosu na poštovanje osnovnih prava i legitimnih interesa fizičkog lica na koje se podaci odnose, u skladu sa zakonom koji uređuje...
  - existing: Pravo na uvid i prava na osnovu ostvarenog uvida u podatke Centralnog registra ima fizičko lice na koje se podaci odnose, u skladu sa zakonom koji uređuje zaštitu podataka o ličnosti.

### SYNCASE_000277 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `4_000110`; assertion `4_000110_4a_002`; article `4a`; span `5317-5480`; path `zakoni_txt\4 JAVNI PRIHODI\2. Porezi i akcize\000110.txt`
  - applicability: same_case `True` score `0.6643`; matched `legal_area, legal_role, validity`; blocking `-`; uncertain `conditions, institutions, procedure, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: obveznik za stalna sredstva iz člana 2. stav 3. stečena putem statusne promene primenjuje pravilo bez posebnog uslova: amortizaciju shodnom primenom odredaba člana 3. stava 1..
  - existing: Za stalna sredstva iz člana 2. stav 3. ovog pravilnika koja su stečena putem statusne promene, obveznik utvrđuje amortizaciju shodnom primenom stava 1. ovog člana.
- `needs_verifier` rank `2` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `4_000094`; assertion `4_000094_6_002`; article `6`; span `7477-7768`; path `zakoni_txt\4 JAVNI PRIHODI\2. Porezi i akcize\000094.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: obveznik za stalna sredstva iz člana 2. stav 3. stečena putem statusne promene primenjuje pravilo bez posebnog uslova: amortizaciju shodnom primenom odredaba člana 3. stava 1..
  - existing: Obračun poreske amortizacije stalnih sredstava koja su stečena putem statusne promene od obveznika – prenosioca koji je amortizaciju tih sredstava utvrđivao na način propisan odredbama člana 10. Zakona, obveznik – sticalac nastavlja na isti način koji je primenjivao i obveznik – prenosilac.
- `needs_verifier` rank `4` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `4_000110`; assertion `4_000110_4a_003`; article `4a`; span `5481-5857`; path `zakoni_txt\4 JAVNI PRIHODI\2. Porezi i akcize\000110.txt`
  - applicability: same_case `True` score `0.6643`; matched `legal_area, legal_role, validity`; blocking `-`; uncertain `conditions, institutions, procedure, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: obveznik za stalna sredstva iz člana 2. stav 3. stečena putem statusne promene primenjuje pravilo bez posebnog uslova: amortizaciju shodnom primenom odredaba člana 3. stava 1..
  - existing: Za stalna sredstva razvrstana u grupe od II do V, koja su stečena putem statusne promene, nabavna vrednost u tekućem poreskom periodu je neotpisana vrednost tih sredstava kod obveznika koji ih prenosi putem statusne promene, utvrđena na način da se pojedinačna vrednost tih sredstava umanjuje za pripadajući iznos poreske amortizacije koji se odnosi na svako sredstvo posebno.

### SYNCASE_000290 `competence_transfer` final `conflict`
- `conflict` rank `1` rule `COMPETENCE_TRANSFER_001` type `competence_transfer` confidence `0.9` reason `high_precision_rule_auto_accepted`
  - source: doc `12_000212`; assertion `12_000212_5_001`; article `5`; span `5705-5787`; path `zakoni_txt\12 GRAĐEVINARSTVO, GRAĐEVINSKO ZEMLjIŠTE I KOMUNALNOSTAMBENE DELATNOSTI\2. Prostorni planovi\000212.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Competence appears to be transferred to a different institution.
  - slot_diff: `institution_ids` proposal `` vs existing ``; Competence assigned to different institutions.
  - proposal: Vlada Republike Srbije je nadležna za: Republička agencija za prostorno planiranje.
  - existing: 5. Nosilac izrade Prostornog plana je Republička agencija za prostorno planiranje.

### SYNCASE_000292 `condition_removed` final `conflict`
- `conflict` rank `1` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `high_precision_rule_auto_accepted`
  - source: doc `2_000556`; assertion `2_000556_6_001`; article `Program_4`; span `2449-2740`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\12. Vanredne situacije (civilna zaštita, elementarne i druge nepogode)\000556.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: poljoprivredni proizvođači primenjuje pravilo bez posebnog uslova: bespovratna novčana sredstva za otklanjanje posledica poplava na poljoprivrednom zemljištu.
  - existing: Pomoć poljoprivrednim proizvođačima u skladu sa čl. 2. i 29. Zakona o obnovi nakon elementarne i druge nepogode („Službeni glasnik RS”, broj 112/15 – u daljem tekstu: Zakon) realizovaće se dodelom bespovratnih novčanih sredstava za otklanjanje posledica poplava na poljoprivrednom zemljištu.

### SYNCASE_000294 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000213`; assertion `1_000213_4_001`; article `4`; span `2265-2413`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.1 Vlada\000213.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `misdemeanor misdemeanor dvostruko veći iznos od postojećeg kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prek...` vs existing `misdemeanor misdemeanor kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prekršajnu odgovornost`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prekršajnu odgovornost u dvostruko većem iznosu.
  - existing: Vlada posebno ukazuje na to da kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prekršajnu odgovornost.
- `needs_verifier` rank `2` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `1_000213`; assertion `1_000213_5_001`; article `5`; span `2417-2661`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.1 Vlada\000213.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `misdemeanor misdemeanor dvostruko veći iznos od postojećeg kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prek...` vs existing `sanction sanction nepoštovanje pravila iz člana 29. Zakona o Agenciji za borbu protiv korupcije od strane državnih službenika predstavlja težu povredu dužnos...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prekršajnu odgovornost u dvostruko većem iznosu.
  - existing: Vlada ukazuje da nepoštovanje pravila iz člana 29. Zakona o Agenciji za borbu protiv korupcije od strane državnih službenika predstavlja težu povredu dužnosti iz radnog odnosa u smislu člana 109. stav 1. tačka 4) Zakona o državnim službenicima.
- `needs_verifier` rank `3` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `1_000213`; assertion `1_000213_6_001`; article `6`; span `2665-2965`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.1 Vlada\000213.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `misdemeanor misdemeanor dvostruko veći iznos od postojećeg kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prek...` vs existing `sanction sanction nepoštovanje pravila iz člana 29. Zakona o Agenciji za borbu protiv korupcije od strane direktora javnih preduzeća i javnih službi predstav...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se kršenje dužnosti iz člana 29. st. 2. i 4. Zakona o Agenciji za borbu protiv korupcije povlači prekršajnu odgovornost u dvostruko većem iznosu.
  - existing: Vlada ukazuje da nepoštovanje pravila iz člana 29. Zakona o Agenciji za borbu protiv korupcije od strane direktora javnih preduzeća i javnih službi predstavlja nesavesno obavljanje dužnosti koje ima za posledicu znatno odstupanje od ostvarivanja osnovnog cilja javnog preduzeća, odnosno javne službe.

### SYNCASE_000295 `different_territory` final `needs_verifier`
- `needs_verifier` rank `5` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `5_000169`; assertion `5_000169_10_002`; article `10`; span `4296-4682`; path `zakoni_txt\5 MONETARNI SISTEM, FINANSIJSKE ORGANIZACIJE I FINANSIJSKO POSLOVANjE\3. Platni sistem i platne usluge\000169.txt`
  - applicability: same_case `True` score `0.5714`; matched `legal_area, validity`; blocking `-`; uncertain `conditions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Posle dostavljanja podataka iz stava 1. ove tačke, Udruženje banaka obračunava multilateralne neto iznose po osnovu čekova po tekućim računima građana. Posle izvršenog obračuna iz stava 2. ove tačke, Udruženje banaka zadužuje i odobrava račune učesnika u kliringu čekova u RTGS sistemu po osnovu obračunate neto pozicije – ispostavljanjem naloga (poruka MT 202) u skladu sa odlukom kojom se uređuje elektronski način obavljanja platnog prometa i uputstvom kojim se uređuju format i namena poruka za razmenu podataka u obavljanju poslova platnog prometa. Ovo pravilo se primenjuje samo na teritorij...
  - existing: Posle izvršenog izračunavanja iz stava 1. ove tačke, procesor vrši obračun, tj. zadužuje i odobrava račune učesnika u kliringu u RTGS sistemu za izračunate neto pozicije – ispostavljanjem naloga u skladu sa odlukom kojom se uređuje elektronski način obavljanja platnog prometa i uputstvom kojim se uređuju format i namena poruka za razmenu podataka u obavljanju poslova platnog prometa.

### SYNCASE_000301 `permission_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_PERMISSION_PROHIBITION_001` type `permission_to_prohibition` confidence `0.94` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000478`; assertion `10_000478_10_002`; article `10`; span `5404-5618`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\11. Životna sredina\000478.txt`
  - applicability: same_case `True` score `0.8`; matched `legal_area, procedure, territory, validity`; blocking `-`; uncertain `institutions, legal_role`
  - rule_reason: Permission/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `permission`; Permission and prohibition cannot both govern the same case.
  - proposal: javnost u jedinicama lokalne samouprave koje su u obuhvatu Prostornog plana ne sme da javni uvid u Nacrt Prostornog plana u trajanju od 30 dana.
  - existing: Učešće javnosti u razmatranju Izveštaja o strateškoj proceni obezbeđuje se u okviru javnog uvida u Nacrt Prostornog plana, u trajanju od 30 dana, u jedinicama lokalne samouprave koje su u obuhvatu Prostornog plana.

### SYNCASE_000308 `definition_changed` final `conflict`
- `conflict` rank `1` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `3_000261`; assertion `3_000261_3_001`; article `3`; span `1080-1556`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\9. Izvršenje krivičnih sankcija i alternativnih sankcija i mera\000261.txt`
  - applicability: same_case `True` score `0.7`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `saradnju sa domaćim, stranim i međunarodnim institucijama, organizacijama i udruženjima, izdaje publikacije i obavlja drugu izdavačku delatnost, prikuplja i...` vs existing `saradnja sa domaćim stranim i međunarodnim institucijama organizacijama i udruženjima izdavanje publikacija i obavljanje izdavačke delatnosti prikupljanje i...`; Different definition content for the same/similar term.
  - verifier: verdict `no_conflict` confidence `0.86` type ``
  - proposal: Centar za obuku znači saradnju sa domaćim, stranim i međunarodnim institucijama, organizacijama i udruženjima, izdaje publikacije i obavlja drugu izdavačku delatnost, prikuplja i obrađuje podatke u vezi sa obukom i stručnim osposobljavanjem, vodi odgovarajuće evidencije i obavlja druge poslove u skladu sa propisima i dodatni suprotan element.
  - existing: U cilju unapređenja rada Centra za obuku i dostizanja višeg nivoa kvaliteta obuke, kao i radi praćenja savremenih tendencija penološke prakse, Centar za obuku uspostavlja i održava saradnju sa domaćim, stranim i međunarodnim institucijama, organizacijama i udruženjima, izdaje publikacije i obavlja drugu izdavačku delatnost, prikuplja i obrađuje podatke u vezi sa obukom i stručnim osposobljavanjem, vodi odgovarajuće evidencije i obavlja druge poslove u skladu sa propisima.

### SYNCASE_000309 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `3_000188`; assertion `3_000188_58_001`; article `58`; span `42635-44040`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\4. Advokatura, javno beležništvo i besplatna pravna pomoć\000188.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pom...` vs existing `fine fine 5.000-500.000 dinara Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pomoć ili besplat...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pomoć ili besplatnu pravnu podršku suprotno članu 7, u slučajevima kada se besplatna pravna pomoć finansira iz budžeta Republike Srbije ili jedinice lokalne samouprave; ... Za prekršaj iz stava 1. ovog člana kazniće se odgovorno lice u pravnom licu, odnosno jedinici lokalne samouprave novčanom kaznom od 5.000 do 100.000 dinara. Za prekršaj iz stava 1. ovog člana kazniće se fizičko lice – pružalac, novčanom kaznom od 5.000 do 100.000 dinara. Novčanom kaznom...
  - existing: Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pomoć ili besplatnu pravnu podršku suprotno članu 7, u slučajevima kada se besplatna pravna pomoć finansira iz budžeta Republike Srbije ili jedinice lokalne samouprave; 2) pruža besplatnu pravnu pomoć ili besplatnu pravnu podršku bez upisa u Registar (član 16. stav 1); 3) ne prijavi promenu podataka upisanih u Registar (član 18); 4) traži ili prima naknadu za pružanje besplatne pravne pomoći ili besplatne pravne podrške od korisnika (član 20. stav 3); 5) ne vodi evidenciju o pruženoj...
- `needs_verifier` rank `2` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `3_000188`; assertion `3_000188_20_002`; article `20`; span `16048-16145`; path `zakoni_txt\3 PRAVOSUĐE, KAZNENO ZAKONODAVSTVO I POSTUPCI\4. Advokatura, javno beležništvo i besplatna pravna pomoć\000188.txt`
  - applicability: same_case `True` score `0.7`; matched `legal_area, territory, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pom...` vs existing `fine fine 5.000-500.000 dinara novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako traži ili prima naknadu za pružanje besplatn...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pomoć ili besplatnu pravnu podršku suprotno članu 7, u slučajevima kada se besplatna pravna pomoć finansira iz budžeta Republike Srbije ili jedinice lokalne samouprave; ... Za prekršaj iz stava 1. ovog člana kazniće se odgovorno lice u pravnom licu, odnosno jedinici lokalne samouprave novčanom kaznom od 5.000 do 100.000 dinara. Za prekršaj iz stava 1. ovog člana kazniće se fizičko lice – pružalac, novčanom kaznom od 5.000 do 100.000 dinara. Novčanom kaznom...
  - existing: Pružalac ne sme da traži, niti da od korisnika primi naknadu za pružanje besplatne pravne pomoći.
- `needs_verifier` rank `4` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `2_000566`; assertion `2_000566_10_001`; article `10`; span `7590-8090`; path `zakoni_txt\2 ODBRANA, VOJSKA I UNUTRAŠNjI POSLOVI\12. Vanredne situacije (civilna zaštita, elementarne i druge nepogode)\000566.txt`
  - applicability: same_case `True` score `0.5917`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pom...` vs existing `fine fine 50.000 do 1.000.000 dinara za pravno lice; 50.000 do 150.000 dinara za odgovorno lice Kazniće se novčanom kaznom za prekršaj u iznosu od 50.000 do...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčanom kaznom od 50.000 do 500.000 dinara kazniće se pravno lice – pružalac ako: 1) pruža besplatnu pravnu pomoć ili besplatnu pravnu podršku suprotno članu 7, u slučajevima kada se besplatna pravna pomoć finansira iz budžeta Republike Srbije ili jedinice lokalne samouprave; ... Za prekršaj iz stava 1. ovog člana kazniće se odgovorno lice u pravnom licu, odnosno jedinici lokalne samouprave novčanom kaznom od 5.000 do 100.000 dinara. Za prekršaj iz stava 1. ovog člana kazniće se fizičko lice – pružalac, novčanom kaznom od 5.000 do 100.000 dinara. Novčanom kaznom...
  - existing: U slučaju da javno preduzeće, ustanova i drugo pravno lice koje je korisnik javnih sredstava u smislu člana 3. ove uredbe, izuzev Republike Srbije, autonomne pokrajine i jedinice lokalne samouprave i njihovih organa, ne izvrši obavezu iz člana 3. ove uredbe u propisanom roku ili ne dostavi tačne podatke, kazniće se novčanom kaznom za prekršaj u iznosu od 50.000 do 1.000.000 dinara. Za prekršaj iz stava 1. ovog člana kazniće se i odgovorno lice u pravnom licu u iznosu od 50.000 do 150.000 dinara.

### SYNCASE_000333 `obligation_to_prohibition` final `conflict`
- `conflict` rank `1` rule `POLARITY_OBLIGATION_PROHIBITION_001` type `obligation_to_prohibition` confidence `0.93` reason `high_precision_rule_auto_accepted`
  - source: doc `9_000283`; assertion `9_000283_11_001`; article `11`; span `5738-5917`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000283.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Obligation/prohibition contradiction.
  - slot_diff: `norm_polarity` proposal `prohibition` vs existing `obligation`; Obligation and prohibition collide for the same case.
  - proposal: Društvo ne sme da izvrši obavezu: spoljnotrgovinske poslove iz okvira delatnosti.
  - existing: Društvo obavlja spoljnotrgovinske poslove iz okvira svoje delatnosti u skladu sa zakonom i ovom odlukom.
- `needs_verifier` rank `2` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `applicability_score_below_0.65`
  - source: doc `9_000205`; assertion `9_000205_8_001`; article `8`; span `5078-5182`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000205.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `spoljnotrgovinski poslovi iz okvira delatnosti` vs existing `spoljnotrgovinski poslovi iz okvira svoje delatnosti u skladu sa zakonom i ovom odlukom`; Different definition content for the same/similar term.
  - proposal: Društvo ne sme da izvrši obavezu: spoljnotrgovinske poslove iz okvira delatnosti.
  - existing: Društvo obavlja spoljnotrgovinske poslove iz okvira svoje delatnosti u skladu sa zakonom i ovom odlukom.
- `needs_verifier` rank `5` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `applicability_score_below_0.65`
  - source: doc `9_000201`; assertion `9_000201_8_001`; article `8`; span `8673-8777`; path `zakoni_txt\9 OPŠTI PRIVREDNI PROPISI I EKONOMSKI ODNOSI SA INOSTRANSTVOM\2. Osnivački akti privrednih društava i preduzeća\000201.txt`
  - applicability: same_case `True` score `0.6`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `spoljnotrgovinski poslovi iz okvira delatnosti` vs existing `spoljnotrgovinske poslove iz okvira svoje delatnosti u skladu sa zakonom i ovom odlukom`; Different definition content for the same/similar term.
  - proposal: Društvo ne sme da izvrši obavezu: spoljnotrgovinske poslove iz okvira delatnosti.
  - existing: Društvo obavlja spoljnotrgovinske poslove iz okvira svoje delatnosti u skladu sa Zakonom i ovom odlukom.

### SYNCASE_000336 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `7_000142`; assertion `7_000142_17_001`; article `17`; span `8935-9300`; path `zakoni_txt\7 RADNI ODNOSI I ZAPOŠLjAVANjE\4. Zarade, plate, naknade i druga primanja\000142.txt`
  - applicability: same_case `True` score `0.75`; matched `legal_area, legal_role, procedure, validity`; blocking `-`; uncertain `exceptions, institutions, territory`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Na osnovu naloga za službeno putovanje u inostranstvo državnom službeniku i namešteniku može da se isplati akontacija u visini procenjenih troškova. Ako službeno putovanje ne započne u roku od tri dana od datuma koji je naveden u nalogu za službeno putovanje, državni službenik ili nameštenik dužan je da isplaćenu akontaciju vrati narednog dana od isteka tog roka. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Na osnovu naloga za službeno putovanje u inostranstvo državnom službeniku i namešteniku može da se isplati akontacija u visini procenjenih troškova. Ako službeno putovanje ne započne u roku od tri dana od datuma koji je naveden u nalogu za službeno putovanje, državni službenik ili nameštenik dužan je da isplaćenu akontaciju vrati narednog dana od isteka tog roka.
- `needs_verifier` rank `2` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `candidate_requires_verifier`
  - source: doc `7_000142`; assertion `7_000142_6_001`; article `6`; span `4342-4702`; path `zakoni_txt\7 RADNI ODNOSI I ZAPOŠLjAVANjE\4. Zarade, plate, naknade i druga primanja\000142.txt`
  - applicability: same_case `True` score `0.75`; matched `legal_area, legal_role, procedure, validity`; blocking `-`; uncertain `exceptions, institutions, territory`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Na osnovu naloga za službeno putovanje u inostranstvo državnom službeniku i namešteniku može da se isplati akontacija u visini procenjenih troškova. Ako službeno putovanje ne započne u roku od tri dana od datuma koji je naveden u nalogu za službeno putovanje, državni službenik ili nameštenik dužan je da isplaćenu akontaciju vrati narednog dana od isteka tog roka. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Na osnovu naloga za službeno putovanje u zemlji, državnom službeniku i namešteniku može da se isplati akontacija u visini procenjenih troškova. Ako službeno putovanje ne započne u roku od tri dana od datuma koji je naveden u nalogu za službeno putovanje, državni službenik ili nameštenik dužan je da isplaćenu akontaciju vrati narednog dana od isteka tog roka.

### SYNCASE_000351 `exception_removed` final `conflict`
- `conflict` rank `1` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000734`; assertion `1_000734_8_001`; article `8`; span `5483-6028`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.2 Upravna inspekcija i inspekcijski nadzor\000734.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Vršenje unutrašnje kontrole kontrolor započinje uručenjem pisanog naloga subjektu kontrole. Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Vršenje unutrašnje kontrole kontrolor započinje uručenjem pisanog naloga subjektu kontrole. Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu.
- `needs_verifier` rank `2` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `candidate_requires_verifier`
  - source: doc `1_000697`; assertion `1_000697_7_002`; article `7`; span `4129-4320`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.2 Upravna inspekcija i inspekcijski nadzor\000697.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Vršenje unutrašnje kontrole kontrolor započinje uručenjem pisanog naloga subjektu kontrole. Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga.
- `needs_verifier` rank `4` rule `EXCEPTION_REMOVED_001` type `exception_removed` confidence `0.88` reason `candidate_requires_verifier`
  - source: doc `1_000717`; assertion `1_000717_8_002`; article `8`; span `4679-4901`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\11.2 Upravna inspekcija i inspekcijski nadzor\000717.txt`
  - applicability: same_case `True` score `0.5938`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `exceptions, institutions, legal_role, procedure, +1 more`
  - rule_reason: Existing exception appears removed.
  - slot_diff: `exceptions` proposal `` vs existing ``; Proposal removes an existing exception.
  - proposal: Vršenje unutrašnje kontrole kontrolor započinje uručenjem pisanog naloga subjektu kontrole. Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu. Izuzeci iz postojeće norme se ne primenjuju.
  - existing: Izuzetno, sa vršenjem unutrašnje kontrole, u opravdanim slučajevima, odnosno kada je utvrđivanju činjenica neophodno pristupiti bez odlaganja, može se započeti bez prethodnog uručenja naloga ili obaveštenja o datom nalogu.

### SYNCASE_000354 `sanction_changed` final `conflict`
- `conflict` rank `1` rule `SANCTION_CHANGED_001` type `sanction_changed` confidence `0.86` reason `high_precision_rule_auto_accepted`
  - source: doc `10_000600`; assertion `10_000600_7_001`; article `7`; span `5401-5578`; path `zakoni_txt\10 DOBRA OD OPŠTEG INTERESA I ŽIVOTNA SREDINA\12. Zaštita prirode\000600.txt`
  - applicability: same_case `True` score `0.6143`; matched `conditions_present, legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory`
  - rule_reason: Sanction differs.
  - slot_diff: `sanction` proposal `fine fine dvostruko veći iznos od postojećeg Novčana naknada se uplaćuje na račun propisan za javne prihode budžeta Republike Srbije i koristi se preko Fonda...` vs existing `fine fine Novčana naknada se uplaćuje na račun propisan za javne prihode budžeta Republike Srbije i koristi se preko Fonda za zaštitu životne sredine isključ...`; Different sanction for same/similar violation.
  - proposal: Za povredu norme izriče se Novčana naknada se uplaćuje na račun propisan za javne prihode budžeta Republike Srbije i koristi se preko Fonda za zaštitu životne sredine isključivo za finansiranje projekata zaštite prirode. u dvostruko većem iznosu.
  - existing: U slučaju da nije moguće sprovesti kompenzacijske mere iz člana 2. ovog pravilnika, utvrđuje se novčana naknada u vrednosti prouzrokovanog ili predviđenog oštećenja prirode.

### SYNCASE_000371 `different_procedure` final `needs_verifier`
- `needs_verifier` rank `3` rule `CONDITION_REMOVED_001` type `condition_removed` confidence `0.87` reason `candidate_requires_verifier`
  - source: doc `11_000151`; assertion `11_000151_6_003`; article `6`; span `5579-5702`; path `zakoni_txt\11 TRGOVINA, TURIZAM I UGOSTITELjSTVO\3. Zaštita konkurencije i kontrola državne pomoći\000151.txt`
  - applicability: same_case `True` score `0.6643`; matched `institutions, legal_area, validity`; blocking `-`; uncertain `conditions, legal_role, procedure, territory`
  - rule_reason: Existing condition appears removed.
  - slot_diff: `conditions` proposal `` vs existing ``; Proposal removes an existing condition.
  - proposal: Službena lica Komisije koja sprovode radnje u ispitnom postupku imaju službenu legitimaciju. Ovo pravilo važi samo u posebnom sintetičkom postupku.
  - existing: U slučaju bitne promene lika ili promene imena i prezimena službenog lica izdaje se službena legitimacija na novom obrascu.

### SYNCASE_000379 `deadline_conflict` final `conflict`
- `conflict` rank `1` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `high_precision_rule_auto_accepted`
  - source: doc `1_000246`; assertion `1_000246_4_001`; article `4`; span `4743-4788`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000246.txt`
  - applicability: same_case `True` score `0.7429`; matched `legal_area, territory, time, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - verifier: verdict `conflict` confidence `0.92` type `deadline_conflict`
  - proposal: Savet za prava deteta izvršava radnju u roku od 1445 dana: na period od četiri godine.
  - existing: Savet se obrazuje na period od četiri godine.
- `needs_verifier` rank `2` rule `DEADLINE_CONFLICT_001` type `deadline_conflict` confidence `0.92` reason `applicability_score_below_0.65`
  - source: doc `1_000262`; assertion `1_000262_1_001`; article `1`; span `466-563`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000262.txt`
  - applicability: same_case `True` score `0.5786`; matched `legal_area, validity`; blocking `-`; uncertain `institutions, legal_role, procedure, territory, +1 more`
  - rule_reason: Deadline differs for the same case.
  - slot_diff: `deadline_days` proposal `` vs existing ``; Different deadlines for the same obligation/procedure.
  - proposal: Savet za prava deteta izvršava radnju u roku od 1445 dana: na period od četiri godine.
  - existing: Obrazuje se Savet za osobe sa invaliditetom (u daljem tekstu: Savet), na period od četiri godine.
- `needs_verifier` rank `3` rule `DEFINITION_CHANGED_001` type `definition_changed` confidence `0.86` reason `candidate_requires_verifier`
  - source: doc `1_000246`; assertion `1_000246_1_001`; article `1`; span `290-362`; path `zakoni_txt\1 DRŽAVNO UREĐENjE\8.2 Odluke Vlade o obrazovanju radnih tela i osnivanju drugih organizacija u skladu sa Zakonom o Vladi\000246.txt`
  - applicability: same_case `True` score `0.7429`; matched `legal_area, territory, time, validity`; blocking `-`; uncertain `institutions, legal_role, procedure`
  - rule_reason: Definition content differs.
  - slot_diff: `object.normalized` proposal `period od četiri godine` vs existing `savet za prava deteta`; Different definition content for the same/similar term.
  - proposal: Savet za prava deteta izvršava radnju u roku od 1445 dana: na period od četiri godine.
  - existing: Ovom odlukom obrazuje se Savet za prava deteta (u daljem tekstu: Savet).


## Failure Sample

- `SYNCASE_000128` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '8_000492_8_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '8_000478_11_001'}]`
- `SYNCASE_000454` `deadline_conflict` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '6_000094_13_002'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '12_000112_9_002'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '3_000242_7_001'}]`
- `SYNCASE_000458` `definition_changed` expected `True` final `no_conflict` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '10_000271_10_003'}]`
- `SYNCASE_000488` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 5, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '4_000272_2_001'}]`
- `SYNCASE_000668` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '4_000089_3_001'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'CONDITION_REMOVED_001', 'assertion_id': '4_000083_5a_001'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'CONDITION_REMOVED_001', 'assertion_id': '4_000078_3_001'}]`
- `SYNCASE_000829` `deadline_conflict` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '12_000042_7_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '12_000042_7_002'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'CONDITION_REMOVED_001', 'assertion_id': '12_000042_4_001'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '12_000297_7_001'}, {'rank': 5, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '10_000403_9_001'}]`
- `SYNCASE_000893` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '10_000290_2_002'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '10_000290_2_001'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '10_000290_2_003'}, {'rank': 5, 'status': 'needs_verifier', 'rule_id': 'EXCEPTION_REMOVED_001', 'assertion_id': '10_000271_7_001'}]`
- `SYNCASE_000952` `condition_removed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_000981` `exception_removed` expected `True` final `needs_verifier` findings `[{'rank': 2, 'status': 'needs_verifier', 'rule_id': 'EXCEPTION_REMOVED_001', 'assertion_id': '10_000700_38_001'}]`
- `SYNCASE_001043` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '6_000142_2_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '6_000142_6_001'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'CONDITION_REMOVED_001', 'assertion_id': '6_000145_2_002'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'CONDITION_REMOVED_001', 'assertion_id': '6_000145_2_001'}]`
- `SYNCASE_001148` `definition_changed` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '5_000261_3_001'}, {'rank': 2, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '5_000254_2_001'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '5_000258_2_001'}, {'rank': 5, 'status': 'needs_verifier', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '5_000256_2_001'}]`
- `SYNCASE_001189` `deadline_conflict` expected `True` final `needs_verifier` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '8_000273_21_002'}, {'rank': 3, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '8_000275_5'}, {'rank': 4, 'status': 'needs_verifier', 'rule_id': 'DEADLINE_CONFLICT_001', 'assertion_id': '8_000273_24_001'}]`
- `SYNCASE_001418` `definition_changed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001477` `condition_removed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001508` `definition_changed` expected `True` final `no_conflict` findings `[{'rank': 1, 'status': 'no_final_conflict', 'rule_id': 'DEFINITION_CHANGED_001', 'assertion_id': '9_000252_1_001'}]`
- `SYNCASE_001685` `competence_transfer` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001763` `definition_changed` expected `True` final `no_conflict` findings `[]`
- `SYNCASE_001866` `exception_removed` expected `True` final `no_conflict` findings `[]`
