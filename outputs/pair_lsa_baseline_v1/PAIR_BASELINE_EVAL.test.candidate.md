# Pair Baseline Evaluation Report

- evaluated_at: `2026-07-01T18:27:17Z`
- split: `test`
- dataset: `datasets\legal_conflicts_v1\final\test.jsonl`
- model: `outputs\pair_lsa_baseline_v1\lsa_logreg.joblib`
- threshold_name: `candidate`

## Overall Metrics

| Metric | Value |
|---|---:|
| total | 398 |
| TP | 184 |
| FP | 119 |
| TN | 81 |
| FN | 14 |
| precision | 0.6073 |
| recall | 0.9293 |
| specificity | 0.4050 |
| F1 | 0.7345 |
| accuracy | 0.6658 |
| threshold | 0.25016907 |

## Metrics By Category

| category | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| definitional | 63 | 0.5610 | 0.9583 | 0.7077 | 18 | 1 |
| hierarchical | 54 | 0.4444 | 0.9524 | 0.6061 | 25 | 1 |
| implementation | 10 | 0.6667 | 1.0000 | 0.8000 | 3 | 0 |
| interpretive | 8 | 0.5714 | 1.0000 | 0.7273 | 3 | 0 |
| normative | 117 | 0.6404 | 0.8906 | 0.7451 | 32 | 7 |
| procedural | 52 | 0.6111 | 0.8462 | 0.7097 | 14 | 4 |
| scope | 62 | 0.6226 | 0.9706 | 0.7586 | 20 | 1 |
| temporal | 32 | 0.8261 | 1.0000 | 0.9048 | 4 | 0 |

## Metrics By Source

| source | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| hneg_v1 | 121 | 0.0000 | 0.0000 | 0.0000 | 99 | 0 |
| pos_v2 | 105 | 1.0000 | 0.9333 | 0.9655 | 0 | 7 |
| pos_v3 | 93 | 1.0000 | 0.9247 | 0.9609 | 0 | 7 |
| realneg_v1 | 79 | 0.0000 | 0.0000 | 0.0000 | 20 | 0 |

## False Positives

- `hneg_v1__HNEG_0517_additional_documentation_no_substantive_change` score=0.8825 category=hierarchical source=hneg_v1 P: Dozvoljeno je preduzimanje radova u bezbednosnom pojasu žičare do 50 metara sa obe strane od ose, uz prethodnu saglasnost upravljača žičarom i dodatnu dokumentaciju o bezbednosn... / E: Zabranjeno je preduzimanje radova ili drugih radnji u bezbednosnom pojasu žičare, bez prethodne saglasnosti upravljača žičarom. Zabranjeno je preduzimanje radova ili drugih radn...
- `hneg_v1__HNEG_0475_different_object_same_institution` score=0.8573 category=normative source=hneg_v1 P: Visina naknade za korišćenje državnog šumskog zemljišta može se prilagođavati svake godine u zavisnosti od tržišnih uslova, nezavisno od prosečne cene zakupa poljoprivrednog zem... / E: Visina naknade iz člana 12. ove uredbe može se povećati svake treće godine ako dođe do povećanja prosečne cene zakupa po hektaru državnog poljoprivrednog zemljišta na teritoriji...
- `hneg_v1__HNEG_0516_different_territory_no_overlap` score=0.8465 category=scope source=hneg_v1 P: Pojedini izrazi u smislu ovog pravilnika imaju značenje na teritoriji opštine Niš, gde je konvoj organizovana grupa vozila od najmanje dva vozila pod pratnjom vozila registrovan... / E: Pojedini izrazi u smislu ovog pravilnika imaju sledeće značenje: 1) Konvoj je organizovana grupa od najmanje dva vozila ili skupa vozila koja obavljaju vanredni prevoz pod pratn...
- `hneg_v1__HNEG_0454_exception_preserved_non_derogation` score=0.8214 category=scope source=hneg_v1 P: Na teritoriji Republike Srbije određuju se osam aglomeracija, uključujući i opštine Senta i Kikinda, pri čemu se broj aglomeracija ne menja, u skladu sa važećim propisima. / E: Na teritoriji Republike Srbije određuju se osam aglomeracija: 1) Aglomeracija „Beograd”, koja obuhvata teritoriju grada Beograda; 2) Aglomeracija „Novi Sad”, koja obuhvata terit...
- `hneg_v1__HNEG_0573_different_object_same_institution` score=0.8213 category=definitional source=hneg_v1 P: Saglasnost plodouživalaca nije potrebna za upis prava korišćenja na nepokretnosti ako postoji dokaz o prethodnoj pravnoj dozvoli za korišćenje. / E: U slučaju da Korisnik obezbedi saglasnost svih plodouživalaca iz stava 5. ovog člana, overenu kod javnog beležnika, plodouživanje se, u smislu ove uredbe, neće smatrati teretom.
- `hneg_v1__HNEG_0459_additional_documentation_no_substantive_change` score=0.8080 category=normative source=hneg_v1 P: Prilikom davanja državnog poljoprivrednog zemljišta u korišćenje, pravna lica mogu priložiti dodatnu dokumentaciju o registraciji u poljoprivrednoj delatnosti, što ne utiče na p... / E: Državno poljoprivredno zemljište iz člana 2. ove uredbe može se dati na korišćenje fizičkom ili pravnom licu.
- `hneg_v1__HNEG_0179_different_territory_no_overlap` score=0.7806 category=scope source=hneg_v1 P: Poslovi Nacionalne konferencije obuhvataju praćenje realizacije Strategije upravljanja vodama na teritoriji AP Vojvodine, ne dotičući obaveze na teritoriji Republike Srbije. / E: Poslovi Nacionalne konferencije su da prati realizaciju Strategije upravljanja vodama na teritoriji Republike Srbije i plana upravljanja vodama...
- `hneg_v1__HNEG_0120_separate_reporting_obligation` score=0.7754 category=procedural source=hneg_v1 P: Za svaki zahtev podnet po Programu, korisnik je dužan da priloži naziv i veličinu privrednog subjekta, opis projekta, datum početka i kraja projekta, lokaciju i detaljan pregled... / E: Po Programu se može podneti samo jedan zahtev. Zahtev za korišćenje sredstava mora da sadrži naziv i veličinu privrednog subjekta, opis projekta, datum početka i kraja projekta,...
- `hneg_v1__HNEG_0574_different_territory_no_overlap` score=0.7704 category=scope source=hneg_v1 P: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je tržišni udeo dobavljača na tržištu elektronskih uređaja ne veći od 30% i da tržišni udeo neposrednog kupca na trži... / E: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je vrsta vertikalnog sporazuma takva da tržišni udeo dobavljača na relevantnom tržištu na kome prodaje ugovorenu robu...
- `hneg_v1__HNEG_0389_different_object_same_institution` score=0.7679 category=definitional source=hneg_v1 P: Pod pojmom šumsko zemljište smatraju se površine koje su pod šumom ili su namenjene za pošumljavanje, uključujući šumske puteve i objekte unutar šumskog zemljišta. / E: Pod posečenim drvetom, u smislu ovog pravilnika, smatraju se drvni proizvodi u šumarstvu nastali sečom drveća u šumi ili šumskog drveća van šume.
- `hneg_v1__HNEG_0035_different_object_same_institution` score=0.7581 category=definitional source=hneg_v1 P: Ministarstvo dostavlja zahtev za izdavanje dozvole za lov bez uslova potpune dokumentacije, a mišljenja pribavlja od drugih ministarstava uključenih u koordinaciju zaštite prirode. / E: Ministarstvo zahtev sa potpunom dokumentacijom, u smislu člana 3. stav 2. ove uredbe, dostavlja ministarstvima čiji su predstavnici imenovani u DNA i zainteresovanim organima i...
- `hneg_v1__HNEG_0322_different_legal_effect_same_subject` score=0.7534 category=normative source=hneg_v1 P: Za tehničku dokumentaciju, evidencija o malim izmenama vodi se radi internih kontrola, bez menjanja obaveze revizije na izmenjenim elementima. / E: Manje izmene tehničke dokumentacije zahtevaju revizije projekta samo na elementima na kojima su vršene izmene.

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
