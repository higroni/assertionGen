# Pair Baseline Evaluation Report

- evaluated_at: `2026-07-01T18:39:55Z`
- split: `test`
- dataset: `datasets\legal_conflicts_v1\final\test.jsonl`
- model: `outputs\pair_structured_fields_baseline_v1\tfidf_structured_fields_logreg.joblib`
- threshold_name: `red`

## Overall Metrics

| Metric | Value |
|---|---:|
| total | 398 |
| TP | 184 |
| FP | 8 |
| TN | 192 |
| FN | 14 |
| precision | 0.9583 |
| recall | 0.9293 |
| specificity | 0.9600 |
| F1 | 0.9436 |
| accuracy | 0.9447 |
| threshold | 0.51993628 |

## Metrics By Category

| category | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| definitional | 63 | 1.0000 | 0.9583 | 0.9787 | 0 | 1 |
| hierarchical | 54 | 0.9091 | 0.9524 | 0.9302 | 2 | 1 |
| implementation | 10 | 1.0000 | 0.8333 | 0.9091 | 0 | 1 |
| interpretive | 8 | 1.0000 | 0.7500 | 0.8571 | 0 | 1 |
| normative | 117 | 0.9688 | 0.9688 | 0.9688 | 2 | 2 |
| procedural | 52 | 1.0000 | 0.8462 | 0.9167 | 0 | 4 |
| scope | 62 | 0.8824 | 0.8824 | 0.8824 | 4 | 4 |
| temporal | 32 | 1.0000 | 1.0000 | 1.0000 | 0 | 0 |

## Metrics By Source

| source | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| hneg_v1 | 121 | 0.0000 | 0.0000 | 0.0000 | 8 | 0 |
| pos_v2 | 105 | 1.0000 | 0.9238 | 0.9604 | 0 | 8 |
| pos_v3 | 93 | 1.0000 | 0.9355 | 0.9667 | 0 | 6 |
| realneg_v1 | 79 | 0.0000 | 0.0000 | 0.0000 | 0 | 0 |

## False Positives

- `hneg_v1__HNEG_0273_different_procedure_stage` score=0.7349 category=hierarchical source=hneg_v1 P: Ministarstvo nadležno za poslove zaštite spomen-obeležja donosi godišnji plan održavanja memorijala, a konačnu odluku o podizanju memorijala donosi Vlada. / E: Odluku o podizanju memorijala (spomen-obeležja) iz stava 1. ovog člana donosi Vlada na predlog ministarstva nadležnog za poslove zaštite spomen-obeležja.
- `hneg_v1__HNEG_0393_different_trigger_same_domain` score=0.6860 category=normative source=hneg_v1 P: Dozvolu za upravljanje rudarskim otpadom izdaje Ministarstvo nadležno za zaštitu životne sredine, nezavisno od procedura ministarstva nadležnog za rudarstvo i pokrajinskih organa. / E: Operater odlaže rudarski otpad i upravlja rudarskim otpadom na osnovu dozvole za upravljanje otpadom (u daljem tekstu: dozvola) koju izdaje ministarstvo nadležno za poslove ruda...
- `hneg_v1__HNEG_0113_same_institution_different_power` score=0.6457 category=hierarchical source=hneg_v1 P: Realizacija projekta smatra se opštinskim interesom za teritoriju opštine Valjevo i okolnih opština u skladu sa lokalnim planovima razvoja. / E: Realizacija projekta predstavlja opšti interes od značaja za sveukupni privredni razvoj Republike Srbije.
- `hneg_v1__HNEG_0337_different_legal_effect_same_subject` score=0.5826 category=scope source=hneg_v1 P: Članovi Komisije iz reda zaposlenih u Direktoratu imaju pravo na učešće u radu Komisije, ali bez prava na dodatne naknade, u skladu sa internim aktima Direktorata. / E: Članovi Komisije imenovani iz reda lica koja nisu zaposlena u Direktoratu imaju pravo na naknadu za rad u Komisiji.
- `hneg_v1__HNEG_0595_different_role_same_domain` score=0.5671 category=scope source=hneg_v1 P: Javno preduzeće koje upravlja sistemima za navodnjavanje mora da poseduje tehničku bazu na teritoriji koja je van sektora ili hidromelioracionih sistema definisanih operativnim... / E: Pored uslova iz stava 1. ovog člana, javno preduzeće, odnosno drugo pravno lice mora da po osnovu prava svojine, lizinga ili zakupa poseduje tehničku bazu za smeštaj potrebne me...
- `hneg_v1__HNEG_0428_different_object_same_institution` score=0.5290 category=scope source=hneg_v1 P: Obaveza postavljanja oznake „Zabranjeno pušenje zbog kvara na ventilacionom sistemu” odnosi se samo na ulaze u objekte gde je pušenje dozvoljeno, u skladu sa propisima o zaštiti... / E: Iznad vrata ili uz vrata prostorije za pušenje mora da postoji oznaka: „Prostorija za pušenje”, kao i broj lica koja u isto vreme mogu biti u prostoriji za pušenje, u zavisnosti...
- `hneg_v1__HNEG_0392_exception_preserved_non_derogation` score=0.5255 category=normative source=hneg_v1 P: Rešenjem Ministarstva zaštite životne sredine, broj 119-01-00027/2022-05 od 6. juna 2022. godine, osnovana je Radna grupa za izradu programa prilagođavanja na klimatske uslove s... / E: Rešenjem Ministarstva zaštite životne sredine, broj 119-01-00027/2022-05 od 6. juna 2022. godine, osnovana je Radna grupa za izradu Predloga programa prilagođavanja na izmenjene...
- `hneg_v1__HNEG_0574_different_territory_no_overlap` score=0.5214 category=scope source=hneg_v1 P: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je tržišni udeo dobavljača na tržištu elektronskih uređaja ne veći od 30% i da tržišni udeo neposrednog kupca na trži... / E: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je vrsta vertikalnog sporazuma takva da tržišni udeo dobavljača na relevantnom tržištu na kome prodaje ugovorenu robu...

## False Negatives

- `pos_v3__LLMPOS_0214_procedural_registration_procedure_conflict` score=0.2792 category=procedural type=registration_procedure_conflict P: Fond će sredstva za realizaciju Programa prenositi Fondu na namenski račun isključivo po završetku svakog kvartala, uz tehničku podršku Agencije za osiguranje i finansiranje izv... / E: Program sprovodi Ministarstvo privrede (u daljem tekstu: Ministarstvo) u saradnji sa Fondom. ... Fond će za potrebe realizacije Programa otvoriti poseban namenski račun u trezor...
- `pos_v3__LLMPOS_0073_normative_contradictory_permission` score=0.3594 category=normative type=contradictory_permission P: Fizička lica koja stavljaju drvo u promet za sopstvene potrebe vode evidenciju o količini i vrsti drveta, uključujući detalje o isporuci i stanju zaliha. / E: Lice koje stavlja drvo u promet, osim fizičkog lica koje stavlja u promet drvo za sopstvene potrebe vodi evidenciju o: primljenom, utrošenom i prodatom, odnosno isporučenom drve...
- `pos_v2__LLMPOS_0498_interpretive_historical_contemporary_conflict` score=0.3836 category=interpretive type=historical_contemporary_conflict P: Delatnost javnog vodoprivrednog preduzeća obuhvata isključivo gazdovanje vodnim resursima i usklađivanje potreba za vodom korisnika prema propisima iz 1990. godine. / E: Delatnost javnog vodoprivrednog preduzeća je:* gazdovanje vodnim resursima i usklađivanje potrebe za vodom raznih korisnika; praćenje, održavanje i unapređivanje vodnog režima;...
- `pos_v3__LLMPOS_0444_scope_authority_scope_conflict` score=0.4110 category=scope type=authority_scope_conflict P: Ovaj pravilnik primenjuje se na projektovanje i izradu tehničke dokumentacije za građenje svih stambenih zgrada, uključujući zgrade koje pripadaju kategoriji „A”. / E: Ovaj pravilnik primenjuje se na projektovanje, odnosno izradu tehničke dokumentacije za građenje stambenih zgrada odnosno delova zgrada koji u skladu sa podzakonskim aktom kojim...
- `pos_v3__LLMPOS_0307_hierarchical_framework_law_conflict` score=0.4387 category=hierarchical type=framework_law_conflict P: Izveštaje o napretku u sprovođenju akcionog plana priprema Ministarstvo zaštite životne sredine, bez korišćenja Jedinstvenog informacionog sistema (JIS), u skladu sa internim ak... / E: Izveštaje o napretku u sprovođenju akcionog plana priprema MZŽS, kroz Jedinstveni informacioni sistem za planiranje, praćenje sprovođenja, koordinaciju javnih politika i izvešta...
- `pos_v3__LLMPOS_0232_procedural_review_procedure_conflict` score=0.4401 category=procedural type=review_procedure_conflict P: Ako Tehnička komisija izda mišljenje da dokumenta operatera ne odgovaraju činjeničnom stanju, Ministarstvo može samostalno izmeniti i dopuniti dokumenta operatera bez njihove sa... / E: Ako Tehnička komisija izda mišljenje da dokumenta operatera ne odgovaraju činjeničnom stanju na kompleksu operatera, ili da ne ispunjavaju uslove za izdavanje saglasnosti u skla...
- `pos_v2__LLMPOS_0218_procedural_application_procedure_conflict` score=0.4574 category=procedural type=application_procedure_conflict P: Radna grupa treba da utvrdi postojeće stanje u realizaciji projekata, da izveštaje dostavi nadležnim organima na mesečnom nivou i da koordinira aktivnosti sa lokalnim samoupravama. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v2__LLMPOS_0278_procedural_registration_procedure_conflict` score=0.4896 category=procedural type=registration_procedure_conflict P: Organ koji vodi postupak rešenjem imenuje samo administratora organa koji omogućava pristup podacima, bez imenovanja administratora koji podnosi elektronski zahtev. / E: Organ koji vodi postupak rešenjem imenuje, odnosno razrešava administratora organa koji podnosi elektronski zahtev za uvid, pribavljanje, obrađivanje i ustupanje, odnosno dostav...
- `pos_v2__LLMPOS_0369_definitional_terminology_conflict` score=0.5003 category=definitional type=terminology_conflict P: Članovi stručne komisije koji su dostavili mišljenje usmeno, a ne pisanim putem, smatraju se da su učestvovali u oceni izveštaja o strateškoj proceni. / E: Članovi stručne komisije koji su dostavili svoje mišljenje, odnosno ocenu pisanim putem u skladu sa st. 4. i 6. ovog člana, smatra se da su učestvovali u oceni izveštaja o strat...
- `pos_v2__LLMPOS_0114_normative_conflicting_definition` score=0.5016 category=normative type=conflicting_definition P: Javno vodoprivredno preduzeće ima pravo da osnuje preduzeća samo sa domaćim licima za obavljanje delatnosti vezanih za upravljanje vodnim resursima. / E: Javno vodoprivredno preduzeće može samostalno ili sa stranim, odnosno domaćim licima da osnuje preduzeća za obavljanje pojedinih delatnosti iz predmeta svog poslovanja ako te de...
- `pos_v3__LLMPOS_0451_scope_limitation_scope_conflict` score=0.5017 category=scope type=limitation_scope_conflict P: Samo članovi Tehničke komisije imaju obavezu da čuvaju službenu i drugu tajnu i štite poverljive informacije do kojih dođu u vršenju poslova ocene dokumenata operatera. / E: Sva lica koja učestvuju u radu Tehničke komisije dužna su da čuvaju službenu ili drugu tajnu i štite poverljive informacije do kojih dođu u vršenju poslova ocene dokumenata oper...
- `pos_v2__LLMPOS_0490_implementation_audit_requirement_conflict` score=0.5094 category=implementation type=audit_requirement_conflict P: Vlada: 1) daje saglasnost na statut javnog vodoprivrednog preduzeća; 2) daje saglasnost na program prestruktuiranja; 3) daje saglasnost na statusne promene preduzeća; 4) daje sa... / E: Vlada: 1) daje saglasnost na statut javnog vodoprivrednog preduzeća; 2) daje saglasnost na program prestruktuiranja; 3) daje saglasnost na statusne promene preduzeća; 4) daje sa...
