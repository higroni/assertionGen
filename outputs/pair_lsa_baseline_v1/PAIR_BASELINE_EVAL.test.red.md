# Pair Baseline Evaluation Report

- evaluated_at: `2026-07-01T18:27:17Z`
- split: `test`
- dataset: `datasets\legal_conflicts_v1\final\test.jsonl`
- model: `outputs\pair_lsa_baseline_v1\lsa_logreg.joblib`
- threshold_name: `red`

## Overall Metrics

| Metric | Value |
|---|---:|
| total | 398 |
| TP | 54 |
| FP | 3 |
| TN | 197 |
| FN | 144 |
| precision | 0.9474 |
| recall | 0.2727 |
| specificity | 0.9850 |
| F1 | 0.4235 |
| accuracy | 0.6307 |
| threshold | 0.83907224 |

## Metrics By Category

| category | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| definitional | 63 | 1.0000 | 0.0833 | 0.1538 | 0 | 22 |
| hierarchical | 54 | 0.8333 | 0.2381 | 0.3704 | 1 | 16 |
| implementation | 10 | 0.0000 | 0.0000 | 0.0000 | 0 | 6 |
| interpretive | 8 | 0.0000 | 0.0000 | 0.0000 | 0 | 4 |
| normative | 117 | 0.9474 | 0.2812 | 0.4337 | 1 | 46 |
| procedural | 52 | 1.0000 | 0.1923 | 0.3226 | 0 | 21 |
| scope | 62 | 0.8750 | 0.2059 | 0.3333 | 1 | 27 |
| temporal | 32 | 1.0000 | 0.8947 | 0.9444 | 0 | 2 |

## Metrics By Source

| source | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| hneg_v1 | 121 | 0.0000 | 0.0000 | 0.0000 | 3 | 0 |
| pos_v2 | 105 | 1.0000 | 0.2762 | 0.4328 | 0 | 76 |
| pos_v3 | 93 | 1.0000 | 0.2688 | 0.4237 | 0 | 68 |
| realneg_v1 | 79 | 0.0000 | 0.0000 | 0.0000 | 0 | 0 |

## False Positives

- `hneg_v1__HNEG_0517_additional_documentation_no_substantive_change` score=0.8825 category=hierarchical source=hneg_v1 P: Dozvoljeno je preduzimanje radova u bezbednosnom pojasu žičare do 50 metara sa obe strane od ose, uz prethodnu saglasnost upravljača žičarom i dodatnu dokumentaciju o bezbednosn... / E: Zabranjeno je preduzimanje radova ili drugih radnji u bezbednosnom pojasu žičare, bez prethodne saglasnosti upravljača žičarom. Zabranjeno je preduzimanje radova ili drugih radn...
- `hneg_v1__HNEG_0475_different_object_same_institution` score=0.8573 category=normative source=hneg_v1 P: Visina naknade za korišćenje državnog šumskog zemljišta može se prilagođavati svake godine u zavisnosti od tržišnih uslova, nezavisno od prosečne cene zakupa poljoprivrednog zem... / E: Visina naknade iz člana 12. ove uredbe može se povećati svake treće godine ako dođe do povećanja prosečne cene zakupa po hektaru državnog poljoprivrednog zemljišta na teritoriji...
- `hneg_v1__HNEG_0516_different_territory_no_overlap` score=0.8465 category=scope source=hneg_v1 P: Pojedini izrazi u smislu ovog pravilnika imaju značenje na teritoriji opštine Niš, gde je konvoj organizovana grupa vozila od najmanje dva vozila pod pratnjom vozila registrovan... / E: Pojedini izrazi u smislu ovog pravilnika imaju sledeće značenje: 1) Konvoj je organizovana grupa od najmanje dva vozila ili skupa vozila koja obavljaju vanredni prevoz pod pratn...

## False Negatives

- `pos_v2__LLMPOS_0422_scope_jurisdiction_scope_conflict` score=0.1196 category=scope type=jurisdiction_scope_conflict P: Članovi Komisije imenovani iz reda lica zaposlenih u Direktoratu nemaju pravo na naknadu za rad u Komisiji. / E: Članovi Komisije imenovani iz reda lica koja nisu zaposlena u Direktoratu imaju pravo na naknadu za rad u Komisiji.
- `pos_v3__LLMPOS_0070_normative_conflicting_standard` score=0.1304 category=normative type=conflicting_standard P: Nezavisni stručnjak nema pravo na naknadu za rad u stručnoj komisiji, jer troškove snosi lokalna samouprava. / E: Nezavisnom stručnjaku pripada naknada za rad u stručnoj komisiji koju snosi nadležni organ koji ju je obrazovao.
- `pos_v2__LLMPOS_0273_procedural_enforcement_procedure_conflict` score=0.1321 category=procedural type=enforcement_procedure_conflict P: Poslovi Radne grupe su da nadzire realizaciju projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3”, bez predlaganja mera i aktivnosti za realizaciju projekta. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v3__LLMPOS_0115_normative_conflicting_eligibility` score=0.1457 category=normative type=conflicting_eligibility P: Poslovi Nacionalne konferencije uključuju i sprovođenje edukacije javnosti o zaštiti vode i racionalizaciji potrošnje, kao i direktnu kontrolu nad vodnim objektima. / E: Poslovi Nacionalne konferencije su... daje predloge za edukaciju javnosti o značaju vode, o potrebi racionalizacije potrošnje vode i zaštite vode i ulozi vodnih objekata u obezb...
- `pos_v2__LLMPOS_0218_procedural_application_procedure_conflict` score=0.1462 category=procedural type=application_procedure_conflict P: Radna grupa treba da utvrdi postojeće stanje u realizaciji projekata, da izveštaje dostavi nadležnim organima na mesečnom nivou i da koordinira aktivnosti sa lokalnim samoupravama. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v3__LLMPOS_0214_procedural_registration_procedure_conflict` score=0.1610 category=procedural type=registration_procedure_conflict P: Fond će sredstva za realizaciju Programa prenositi Fondu na namenski račun isključivo po završetku svakog kvartala, uz tehničku podršku Agencije za osiguranje i finansiranje izv... / E: Program sprovodi Ministarstvo privrede (u daljem tekstu: Ministarstvo) u saradnji sa Fondom. ... Fond će za potrebe realizacije Programa otvoriti poseban namenski račun u trezor...
- `pos_v3__LLMPOS_0073_normative_contradictory_permission` score=0.1635 category=normative type=contradictory_permission P: Fizička lica koja stavljaju drvo u promet za sopstvene potrebe vode evidenciju o količini i vrsti drveta, uključujući detalje o isporuci i stanju zaliha. / E: Lice koje stavlja drvo u promet, osim fizičkog lica koje stavlja u promet drvo za sopstvene potrebe vodi evidenciju o: primljenom, utrošenom i prodatom, odnosno isporučenom drve...
- `pos_v3__LLMPOS_0002_normative_conflicting_definition` score=0.1732 category=normative type=conflicting_definition P: Član tehničke komisije može svoje mišljenje dostaviti predsedniku komisije samo usmeno tokom sednice. / E: Član tehničke komisije koji je sprečen da prisustvuje sednici može svoje mišljenje sa predlogom za ocenu studije i za eventualnim izmenama i dopunama studije dostaviti predsedni...
- `pos_v2__LLMPOS_0036_normative_conflicting_exception` score=0.1761 category=normative type=conflicting_exception P: Pristup službenom oružju ima samo lice koje je prošlo posebnu obuku i poseduje licencu, ne nužno ovlašćeno lice. / E: Pristup službenom oružju ima ovlašćeno lice, u skladu sa propisima kojima se uređuje oružje i municija.
- `pos_v2__LLMPOS_0278_procedural_registration_procedure_conflict` score=0.1789 category=procedural type=registration_procedure_conflict P: Organ koji vodi postupak rešenjem imenuje samo administratora organa koji omogućava pristup podacima, bez imenovanja administratora koji podnosi elektronski zahtev. / E: Organ koji vodi postupak rešenjem imenuje, odnosno razrešava administratora organa koji podnosi elektronski zahtev za uvid, pribavljanje, obrađivanje i ustupanje, odnosno dostav...
- `pos_v3__LLMPOS_0335_hierarchical_administrative_rule_conflict` score=0.1823 category=hierarchical type=administrative_rule_conflict P: Kulturne manifestacije koje se finansiraju iz javnih sredstava mogu imati logo ispisan na latinici ili ćirilici, uz uslov da to bude u skladu sa organizacionim aktom manifestacije. / E: Kulturne i druge manifestacije koje se finansiraju ili sufinasiraju iz javnih sredstava moraju imati logo ispisan na ćiriličkom pismu, u skladu sa propisima prema kojima se orga...
- `pos_v2__LLMPOS_0069_normative_conflicting_jurisdiction` score=0.1855 category=normative type=conflicting_jurisdiction P: Nacionalna konferencija nema nadležnost za davanje predloga u procesu planiranja i donošenja odluka, već tu nadležnost ima Ministarstvo zaštite životne sredine. / E: Poslovi Nacionalne konferencije su... daje predloge za poboljšanje učešća javnosti u procesu planiranja, donošenja odluka i kontrole njihovog sprovođenja...
