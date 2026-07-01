# Pair Baseline Evaluation Report

- evaluated_at: `2026-07-01T18:29:20Z`
- split: `test`
- dataset: `datasets\legal_conflicts_v1\final\test.jsonl`
- model: `outputs\pair_structured_baseline_v1\tfidf_slots_logreg.joblib`
- threshold_name: `candidate`

## Overall Metrics

| Metric | Value |
|---|---:|
| total | 398 |
| TP | 180 |
| FP | 34 |
| TN | 166 |
| FN | 18 |
| precision | 0.8411 |
| recall | 0.9091 |
| specificity | 0.8300 |
| F1 | 0.8738 |
| accuracy | 0.8693 |
| threshold | 0.47200430 |

## Metrics By Category

| category | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| definitional | 63 | 0.8214 | 0.9583 | 0.8846 | 5 | 1 |
| hierarchical | 54 | 0.7500 | 0.8571 | 0.8000 | 6 | 3 |
| implementation | 10 | 1.0000 | 1.0000 | 1.0000 | 0 | 0 |
| interpretive | 8 | 1.0000 | 0.7500 | 0.8571 | 0 | 1 |
| normative | 117 | 0.8551 | 0.9219 | 0.8872 | 10 | 5 |
| procedural | 52 | 0.8696 | 0.7692 | 0.8163 | 3 | 6 |
| scope | 62 | 0.7619 | 0.9412 | 0.8421 | 10 | 2 |
| temporal | 32 | 1.0000 | 1.0000 | 1.0000 | 0 | 0 |

## Metrics By Source

| source | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| hneg_v1 | 121 | 0.0000 | 0.0000 | 0.0000 | 34 | 0 |
| pos_v2 | 105 | 1.0000 | 0.9238 | 0.9604 | 0 | 8 |
| pos_v3 | 93 | 1.0000 | 0.8925 | 0.9432 | 0 | 10 |
| realneg_v1 | 79 | 0.0000 | 0.0000 | 0.0000 | 0 | 0 |

## False Positives

- `hneg_v1__HNEG_0574_different_territory_no_overlap` score=0.7835 category=scope source=hneg_v1 P: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je tržišni udeo dobavljača na tržištu elektronskih uređaja ne veći od 30% i da tržišni udeo neposrednog kupca na trži... / E: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je vrsta vertikalnog sporazuma takva da tržišni udeo dobavljača na relevantnom tržištu na kome prodaje ugovorenu robu...
- `hneg_v1__HNEG_0516_different_territory_no_overlap` score=0.7818 category=scope source=hneg_v1 P: Pojedini izrazi u smislu ovog pravilnika imaju značenje na teritoriji opštine Niš, gde je konvoj organizovana grupa vozila od najmanje dva vozila pod pratnjom vozila registrovan... / E: Pojedini izrazi u smislu ovog pravilnika imaju sledeće značenje: 1) Konvoj je organizovana grupa od najmanje dva vozila ili skupa vozila koja obavljaju vanredni prevoz pod pratn...
- `hneg_v1__HNEG_0573_different_object_same_institution` score=0.7366 category=definitional source=hneg_v1 P: Saglasnost plodouživalaca nije potrebna za upis prava korišćenja na nepokretnosti ako postoji dokaz o prethodnoj pravnoj dozvoli za korišćenje. / E: U slučaju da Korisnik obezbedi saglasnost svih plodouživalaca iz stava 5. ovog člana, overenu kod javnog beležnika, plodouživanje se, u smislu ove uredbe, neće smatrati teretom.
- `hneg_v1__HNEG_0428_different_object_same_institution` score=0.7266 category=scope source=hneg_v1 P: Obaveza postavljanja oznake „Zabranjeno pušenje zbog kvara na ventilacionom sistemu” odnosi se samo na ulaze u objekte gde je pušenje dozvoljeno, u skladu sa propisima o zaštiti... / E: Iznad vrata ili uz vrata prostorije za pušenje mora da postoji oznaka: „Prostorija za pušenje”, kao i broj lica koja u isto vreme mogu biti u prostoriji za pušenje, u zavisnosti...
- `hneg_v1__HNEG_0517_additional_documentation_no_substantive_change` score=0.6684 category=hierarchical source=hneg_v1 P: Dozvoljeno je preduzimanje radova u bezbednosnom pojasu žičare do 50 metara sa obe strane od ose, uz prethodnu saglasnost upravljača žičarom i dodatnu dokumentaciju o bezbednosn... / E: Zabranjeno je preduzimanje radova ili drugih radnji u bezbednosnom pojasu žičare, bez prethodne saglasnosti upravljača žičarom. Zabranjeno je preduzimanje radova ili drugih radn...
- `hneg_v1__HNEG_0120_separate_reporting_obligation` score=0.6531 category=procedural source=hneg_v1 P: Za svaki zahtev podnet po Programu, korisnik je dužan da priloži naziv i veličinu privrednog subjekta, opis projekta, datum početka i kraja projekta, lokaciju i detaljan pregled... / E: Po Programu se može podneti samo jedan zahtev. Zahtev za korišćenje sredstava mora da sadrži naziv i veličinu privrednog subjekta, opis projekta, datum početka i kraja projekta,...
- `hneg_v1__HNEG_0595_different_role_same_domain` score=0.6448 category=scope source=hneg_v1 P: Javno preduzeće koje upravlja sistemima za navodnjavanje mora da poseduje tehničku bazu na teritoriji koja je van sektora ili hidromelioracionih sistema definisanih operativnim... / E: Pored uslova iz stava 1. ovog člana, javno preduzeće, odnosno drugo pravno lice mora da po osnovu prava svojine, lizinga ili zakupa poseduje tehničku bazu za smeštaj potrebne me...
- `hneg_v1__HNEG_0317_separate_reporting_obligation` score=0.6336 category=scope source=hneg_v1 P: Putevi se kategorizuju kao državni putevi IM reda (motoput) na osnovu saobraćajne povezanosti i tehničkih karakteristika, dok dodatni uslovi za biciklistički saobraćaj podležu p... / E: Putevi se kategorišu kao državni putevi IM reda (motoput) ako: 1) saobraćajno povezuju privredno značajna naselja na teritoriji države; 2) su namenjeni isključivo za motorni sao...
- `hneg_v1__HNEG_0369_different_trigger_same_domain` score=0.6273 category=hierarchical source=hneg_v1 P: Podsticanje izvoza i unapređenje konkurentnosti predstavljaju opšti interes od značaja za privredni razvoj Republike Srbije. / E: Realizacija projekta EXPO BELGRADE 2027 predstavlja opšti interes od značaja za sveukupni privredni razvoj Republike Srbije.
- `hneg_v1__HNEG_0106_different_object_same_institution` score=0.6253 category=definitional source=hneg_v1 P: Podnosilac zahteva za zaštitu podataka mora navesti vrstu podataka za koje traži zaštitu, bez obaveze da precizira gde se tačno ti podaci nalaze u podnesku. / E: Stranka, podnosilac inicijative za ispitivanje ocene usklađenosti, odnosno lice kojem pripadaju podaci, kao i lice na koje se podaci odnose (u daljem tekstu: podnosilac zahteva)...
- `hneg_v1__HNEG_0273_different_procedure_stage` score=0.6201 category=hierarchical source=hneg_v1 P: Ministarstvo nadležno za poslove zaštite spomen-obeležja donosi godišnji plan održavanja memorijala, a konačnu odluku o podizanju memorijala donosi Vlada. / E: Odluku o podizanju memorijala (spomen-obeležja) iz stava 1. ovog člana donosi Vlada na predlog ministarstva nadležnog za poslove zaštite spomen-obeležja.
- `hneg_v1__HNEG_0400_additional_documentation_no_substantive_change` score=0.6107 category=scope source=hneg_v1 P: Ova uredba ne primenjuje se na vertikalne sporazume koji su izuzeti od zabrane na osnovu drugog propisa o izuzeću sporazuma od zabrane, osim ako tim propisom nije drugačije prop... / E: Ova uredba ne primenjuje se na vertikalne sporazume koji su izuzeti od zabrane na osnovu drugog propisa o izuzeću sporazuma od zabrane po kategorijama, osim ako tim propisom nij...

## False Negatives

- `pos_v2__LLMPOS_0218_procedural_application_procedure_conflict` score=0.2027 category=procedural type=application_procedure_conflict P: Radna grupa treba da utvrdi postojeće stanje u realizaciji projekata, da izveštaje dostavi nadležnim organima na mesečnom nivou i da koordinira aktivnosti sa lokalnim samoupravama. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v3__LLMPOS_0307_hierarchical_framework_law_conflict` score=0.2857 category=hierarchical type=framework_law_conflict P: Izveštaje o napretku u sprovođenju akcionog plana priprema Ministarstvo zaštite životne sredine, bez korišćenja Jedinstvenog informacionog sistema (JIS), u skladu sa internim ak... / E: Izveštaje o napretku u sprovođenju akcionog plana priprema MZŽS, kroz Jedinstveni informacioni sistem za planiranje, praćenje sprovođenja, koordinaciju javnih politika i izvešta...
- `pos_v3__LLMPOS_0214_procedural_registration_procedure_conflict` score=0.3039 category=procedural type=registration_procedure_conflict P: Fond će sredstva za realizaciju Programa prenositi Fondu na namenski račun isključivo po završetku svakog kvartala, uz tehničku podršku Agencije za osiguranje i finansiranje izv... / E: Program sprovodi Ministarstvo privrede (u daljem tekstu: Ministarstvo) u saradnji sa Fondom. ... Fond će za potrebe realizacije Programa otvoriti poseban namenski račun u trezor...
- `pos_v3__LLMPOS_0073_normative_contradictory_permission` score=0.3357 category=normative type=contradictory_permission P: Fizička lica koja stavljaju drvo u promet za sopstvene potrebe vode evidenciju o količini i vrsti drveta, uključujući detalje o isporuci i stanju zaliha. / E: Lice koje stavlja drvo u promet, osim fizičkog lica koje stavlja u promet drvo za sopstvene potrebe vodi evidenciju o: primljenom, utrošenom i prodatom, odnosno isporučenom drve...
- `pos_v3__LLMPOS_0115_normative_conflicting_eligibility` score=0.3694 category=normative type=conflicting_eligibility P: Poslovi Nacionalne konferencije uključuju i sprovođenje edukacije javnosti o zaštiti vode i racionalizaciji potrošnje, kao i direktnu kontrolu nad vodnim objektima. / E: Poslovi Nacionalne konferencije su... daje predloge za edukaciju javnosti o značaju vode, o potrebi racionalizacije potrošnje vode i zaštite vode i ulozi vodnih objekata u obezb...
- `pos_v2__LLMPOS_0207_procedural_decision_procedure_conflict` score=0.3851 category=procedural type=decision_procedure_conflict P: Organ nadležan za vođenje registra podataka uspostavlja tehničke uslove za uvid i pribavljanje podataka iz registara elektronskim putem, osim dostavljanja podataka iz registra p... / E: Organ nadležan za vođenje registra uspostavlja tehničke uslove za uvid, pribavljanje, obrađivanje i ustupanje, odnosno dostavljanje podataka iz registara podataka elektronskim p...
- `pos_v2__LLMPOS_0498_interpretive_historical_contemporary_conflict` score=0.3910 category=interpretive type=historical_contemporary_conflict P: Delatnost javnog vodoprivrednog preduzeća obuhvata isključivo gazdovanje vodnim resursima i usklađivanje potreba za vodom korisnika prema propisima iz 1990. godine. / E: Delatnost javnog vodoprivrednog preduzeća je:* gazdovanje vodnim resursima i usklađivanje potrebe za vodom raznih korisnika; praćenje, održavanje i unapređivanje vodnog režima;...
- `pos_v2__LLMPOS_0273_procedural_enforcement_procedure_conflict` score=0.3942 category=procedural type=enforcement_procedure_conflict P: Poslovi Radne grupe su da nadzire realizaciju projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3”, bez predlaganja mera i aktivnosti za realizaciju projekta. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v2__LLMPOS_0316_hierarchical_superior_regulation_conflict` score=0.3994 category=hierarchical type=superior_regulation_conflict P: Boje dresova su crvena, bela i plava, sa obaveznim belim šortsima i crvenim čarapama, u skladu sa praksom međunarodnih federacija. / E: 4) boje dresova jesu boje zastave Republike Srbije (crvena, plava, bela), što znači: crveni dres, plavi šorts i bele čarape, ali treba postupati i u skladu sa pravilima i prakso...
- `pos_v3__LLMPOS_0335_hierarchical_administrative_rule_conflict` score=0.4028 category=hierarchical type=administrative_rule_conflict P: Kulturne manifestacije koje se finansiraju iz javnih sredstava mogu imati logo ispisan na latinici ili ćirilici, uz uslov da to bude u skladu sa organizacionim aktom manifestacije. / E: Kulturne i druge manifestacije koje se finansiraju ili sufinasiraju iz javnih sredstava moraju imati logo ispisan na ćiriličkom pismu, u skladu sa propisima prema kojima se orga...
- `pos_v2__LLMPOS_0441_scope_temporal_scope_conflict` score=0.4505 category=scope type=temporal_scope_conflict P: Država nema zakonski okvir za dozvoljavanje istraživanja i eksploatacije mineralnih resursa bez sudskog odobrenja. / E: Država (odnosno Vlada kao predstavnik izvršne vlasti) ima pravni i zakonski okvir (definisan u Narodnoj skupštini kao predstavništvu zakonodavne vlasti i regulisan kroz sudsku v...
- `pos_v3__LLMPOS_0444_scope_authority_scope_conflict` score=0.4560 category=scope type=authority_scope_conflict P: Ovaj pravilnik primenjuje se na projektovanje i izradu tehničke dokumentacije za građenje svih stambenih zgrada, uključujući zgrade koje pripadaju kategoriji „A”. / E: Ovaj pravilnik primenjuje se na projektovanje, odnosno izradu tehničke dokumentacije za građenje stambenih zgrada odnosno delova zgrada koji u skladu sa podzakonskim aktom kojim...
