# Pair Baseline Evaluation Report

- evaluated_at: `2026-07-01T18:21:50Z`
- split: `test`
- dataset: `datasets\legal_conflicts_v1\final\test.jsonl`
- model: `outputs\pair_baseline_v1\tfidf_logreg.joblib`
- threshold_name: `candidate`

## Overall Metrics

| Metric | Value |
|---|---:|
| total | 398 |
| TP | 181 |
| FP | 62 |
| TN | 138 |
| FN | 17 |
| precision | 0.7449 |
| recall | 0.9141 |
| specificity | 0.6900 |
| F1 | 0.8209 |
| accuracy | 0.8015 |
| threshold | 0.36475905 |

## Metrics By Category

| category | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| definitional | 63 | 0.6571 | 0.9583 | 0.7797 | 12 | 1 |
| hierarchical | 54 | 0.6207 | 0.8571 | 0.7200 | 11 | 3 |
| implementation | 10 | 0.8333 | 0.8333 | 0.8333 | 1 | 1 |
| interpretive | 8 | 1.0000 | 1.0000 | 1.0000 | 0 | 0 |
| normative | 117 | 0.8108 | 0.9375 | 0.8696 | 14 | 4 |
| procedural | 52 | 0.7778 | 0.8077 | 0.7925 | 6 | 5 |
| scope | 62 | 0.6596 | 0.9118 | 0.7654 | 16 | 3 |
| temporal | 32 | 0.9048 | 1.0000 | 0.9500 | 2 | 0 |

## Metrics By Source

| source | total | precision | recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| hneg_v1 | 121 | 0.0000 | 0.0000 | 0.0000 | 56 | 0 |
| pos_v2 | 105 | 1.0000 | 0.9238 | 0.9604 | 0 | 8 |
| pos_v3 | 93 | 1.0000 | 0.9032 | 0.9492 | 0 | 9 |
| realneg_v1 | 79 | 0.0000 | 0.0000 | 0.0000 | 6 | 0 |

## False Positives

- `hneg_v1__HNEG_0516_different_territory_no_overlap` score=0.7430 category=scope source=hneg_v1 P: Pojedini izrazi u smislu ovog pravilnika imaju značenje na teritoriji opštine Niš, gde je konvoj organizovana grupa vozila od najmanje dva vozila pod pratnjom vozila registrovan... / E: Pojedini izrazi u smislu ovog pravilnika imaju sledeće značenje: 1) Konvoj je organizovana grupa od najmanje dva vozila ili skupa vozila koja obavljaju vanredni prevoz pod pratn...
- `hneg_v1__HNEG_0273_different_procedure_stage` score=0.6851 category=hierarchical source=hneg_v1 P: Ministarstvo nadležno za poslove zaštite spomen-obeležja donosi godišnji plan održavanja memorijala, a konačnu odluku o podizanju memorijala donosi Vlada. / E: Odluku o podizanju memorijala (spomen-obeležja) iz stava 1. ovog člana donosi Vlada na predlog ministarstva nadležnog za poslove zaštite spomen-obeležja.
- `hneg_v1__HNEG_0517_additional_documentation_no_substantive_change` score=0.6850 category=hierarchical source=hneg_v1 P: Dozvoljeno je preduzimanje radova u bezbednosnom pojasu žičare do 50 metara sa obe strane od ose, uz prethodnu saglasnost upravljača žičarom i dodatnu dokumentaciju o bezbednosn... / E: Zabranjeno je preduzimanje radova ili drugih radnji u bezbednosnom pojasu žičare, bez prethodne saglasnosti upravljača žičarom. Zabranjeno je preduzimanje radova ili drugih radn...
- `hneg_v1__HNEG_0475_different_object_same_institution` score=0.6792 category=normative source=hneg_v1 P: Visina naknade za korišćenje državnog šumskog zemljišta može se prilagođavati svake godine u zavisnosti od tržišnih uslova, nezavisno od prosečne cene zakupa poljoprivrednog zem... / E: Visina naknade iz člana 12. ove uredbe može se povećati svake treće godine ako dođe do povećanja prosečne cene zakupa po hektaru državnog poljoprivrednog zemljišta na teritoriji...
- `hneg_v1__HNEG_0573_different_object_same_institution` score=0.6528 category=definitional source=hneg_v1 P: Saglasnost plodouživalaca nije potrebna za upis prava korišćenja na nepokretnosti ako postoji dokaz o prethodnoj pravnoj dozvoli za korišćenje. / E: U slučaju da Korisnik obezbedi saglasnost svih plodouživalaca iz stava 5. ovog člana, overenu kod javnog beležnika, plodouživanje se, u smislu ove uredbe, neće smatrati teretom.
- `realneg_v1__REALNEG_dbaa5ed57b05c849` score=0.6517 category=temporal source=realneg_v1 P: Danom stupanja na snagu ove uredbe prestaje da važi Uredba o sredstvima reprezentacije i načinu njihovog korišćenja i održavanja („Službeni glasnik RS”, br. 27/96, 7/97, 54/02,... / E: Danom stupanja na snagu ove uredbe, prestaje da važi Uredba o uslovima i načinu dodele i korišćenja kreditnih sredstava za podsticanje kvaliteta turističke ponude („Službeni gla...
- `hneg_v1__HNEG_0547_different_trigger_same_domain` score=0.6388 category=normative source=hneg_v1 P: Ministarstvo dostavlja jedinici lokalne samouprave izveštaj o stanju zemljišta na čijoj se teritoriji zemljište nalazi, bez obaveze slanja kopije investicionog plana, saglasnost... / E: Ukoliko Komisija da saglasnost na investicioni plan, ministarstvo dostavlja jedinici lokalne samouprave na čijoj se teritoriji nalazi zemljište koje je predmet zahteva, kopiju z...
- `hneg_v1__HNEG_0428_different_object_same_institution` score=0.6332 category=scope source=hneg_v1 P: Obaveza postavljanja oznake „Zabranjeno pušenje zbog kvara na ventilacionom sistemu” odnosi se samo na ulaze u objekte gde je pušenje dozvoljeno, u skladu sa propisima o zaštiti... / E: Iznad vrata ili uz vrata prostorije za pušenje mora da postoji oznaka: „Prostorija za pušenje”, kao i broj lica koja u isto vreme mogu biti u prostoriji za pušenje, u zavisnosti...
- `hneg_v1__HNEG_0106_different_object_same_institution` score=0.6207 category=definitional source=hneg_v1 P: Podnosilac zahteva za zaštitu podataka mora navesti vrstu podataka za koje traži zaštitu, bez obaveze da precizira gde se tačno ti podaci nalaze u podnesku. / E: Stranka, podnosilac inicijative za ispitivanje ocene usklađenosti, odnosno lice kojem pripadaju podaci, kao i lice na koje se podaci odnose (u daljem tekstu: podnosilac zahteva)...
- `hneg_v1__HNEG_0574_different_territory_no_overlap` score=0.6123 category=scope source=hneg_v1 P: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je tržišni udeo dobavljača na tržištu elektronskih uređaja ne veći od 30% i da tržišni udeo neposrednog kupca na trži... / E: Izuzeće iz člana 4. ove uredbe primenjuje se pod uslovom da je vrsta vertikalnog sporazuma takva da tržišni udeo dobavljača na relevantnom tržištu na kome prodaje ugovorenu robu...
- `hneg_v1__HNEG_0179_different_territory_no_overlap` score=0.5954 category=scope source=hneg_v1 P: Poslovi Nacionalne konferencije obuhvataju praćenje realizacije Strategije upravljanja vodama na teritoriji AP Vojvodine, ne dotičući obaveze na teritoriji Republike Srbije. / E: Poslovi Nacionalne konferencije su da prati realizaciju Strategije upravljanja vodama na teritoriji Republike Srbije i plana upravljanja vodama...
- `hneg_v1__HNEG_0387_additional_documentation_no_substantive_change` score=0.5916 category=definitional source=hneg_v1 P: Ako se lice kome je opredeljeno zemljište pismeno ne izjasni ili dostavi dodatnu dokumentaciju, smatra se da je odustao od prijave, a zemljište se opredeljuje za davanje u zakup... / E: Ako se lice kome je opredeljeno zemljište pismeno ne izjasni ili se izjasni da ne prihvata uslove i poljoprivredno zemljište koje mu je opredeljeno Godišnjim programom u skladu...

## False Negatives

- `pos_v2__LLMPOS_0218_procedural_application_procedure_conflict` score=0.1184 category=procedural type=application_procedure_conflict P: Radna grupa treba da utvrdi postojeće stanje u realizaciji projekata, da izveštaje dostavi nadležnim organima na mesečnom nivou i da koordinira aktivnosti sa lokalnim samoupravama. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v3__LLMPOS_0214_procedural_registration_procedure_conflict` score=0.1684 category=procedural type=registration_procedure_conflict P: Fond će sredstva za realizaciju Programa prenositi Fondu na namenski račun isključivo po završetku svakog kvartala, uz tehničku podršku Agencije za osiguranje i finansiranje izv... / E: Program sprovodi Ministarstvo privrede (u daljem tekstu: Ministarstvo) u saradnji sa Fondom. ... Fond će za potrebe realizacije Programa otvoriti poseban namenski račun u trezor...
- `pos_v2__LLMPOS_0273_procedural_enforcement_procedure_conflict` score=0.2074 category=procedural type=enforcement_procedure_conflict P: Poslovi Radne grupe su da nadzire realizaciju projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3”, bez predlaganja mera i aktivnosti za realizaciju projekta. / E: Poslovi Radne grupe su da utvrdi postojeće stanje u realizaciji projekata za završetak izgradnje TE „Kolubara B” i TE „Nikola Tesla B3” (u daljem tekstu: projekti), da razmotri...
- `pos_v3__LLMPOS_0307_hierarchical_framework_law_conflict` score=0.2342 category=hierarchical type=framework_law_conflict P: Izveštaje o napretku u sprovođenju akcionog plana priprema Ministarstvo zaštite životne sredine, bez korišćenja Jedinstvenog informacionog sistema (JIS), u skladu sa internim ak... / E: Izveštaje o napretku u sprovođenju akcionog plana priprema MZŽS, kroz Jedinstveni informacioni sistem za planiranje, praćenje sprovođenja, koordinaciju javnih politika i izvešta...
- `pos_v3__LLMPOS_0073_normative_contradictory_permission` score=0.2554 category=normative type=contradictory_permission P: Fizička lica koja stavljaju drvo u promet za sopstvene potrebe vode evidenciju o količini i vrsti drveta, uključujući detalje o isporuci i stanju zaliha. / E: Lice koje stavlja drvo u promet, osim fizičkog lica koje stavlja u promet drvo za sopstvene potrebe vodi evidenciju o: primljenom, utrošenom i prodatom, odnosno isporučenom drve...
- `pos_v2__LLMPOS_0072_normative_contradictory_obligation` score=0.2666 category=normative type=contradictory_obligation P: U slučaju nastupanja uslova za otvaranje stečajnog postupka nad javnim vodoprivrednim preduzećem, Narodna skupština ne preduzima mere za obezbeđenje uslova za nesmetan rad predu... / E: U slučaju nastupanja uslova za otvaranje i sprovođenje stečajnog postupka nad javnim vodoprivrednim preduzećem, Narodna skupština Republike Srbije preduzima mere za obezbeđenje...
- `pos_v2__LLMPOS_0316_hierarchical_superior_regulation_conflict` score=0.2675 category=hierarchical type=superior_regulation_conflict P: Boje dresova su crvena, bela i plava, sa obaveznim belim šortsima i crvenim čarapama, u skladu sa praksom međunarodnih federacija. / E: 4) boje dresova jesu boje zastave Republike Srbije (crvena, plava, bela), što znači: crveni dres, plavi šorts i bele čarape, ali treba postupati i u skladu sa pravilima i prakso...
- `pos_v3__LLMPOS_0235_procedural_approval_procedure_conflict` score=0.2746 category=procedural type=approval_procedure_conflict P: Ovim pravilnikom bliže se propisuje način i postupak izbora članova komisije za stručnu kontrolu planskih dokumenata, uz obaveznu prethodnu saglasnost Ministarstva za urbanizam. / E: Ovim pravilnikom bliže se propisuje način i postupak izbora članova komisije za stručnu kontrolu planskih dokumenata, komisije za kontrolu usklađenosti planskih dokumenata, komi...
- `pos_v3__LLMPOS_0115_normative_conflicting_eligibility` score=0.2843 category=normative type=conflicting_eligibility P: Poslovi Nacionalne konferencije uključuju i sprovođenje edukacije javnosti o zaštiti vode i racionalizaciji potrošnje, kao i direktnu kontrolu nad vodnim objektima. / E: Poslovi Nacionalne konferencije su... daje predloge za edukaciju javnosti o značaju vode, o potrebi racionalizacije potrošnje vode i zaštite vode i ulozi vodnih objekata u obezb...
- `pos_v3__LLMPOS_0335_hierarchical_administrative_rule_conflict` score=0.2850 category=hierarchical type=administrative_rule_conflict P: Kulturne manifestacije koje se finansiraju iz javnih sredstava mogu imati logo ispisan na latinici ili ćirilici, uz uslov da to bude u skladu sa organizacionim aktom manifestacije. / E: Kulturne i druge manifestacije koje se finansiraju ili sufinasiraju iz javnih sredstava moraju imati logo ispisan na ćiriličkom pismu, u skladu sa propisima prema kojima se orga...
- `pos_v2__LLMPOS_0410_scope_material_scope_conflict` score=0.3283 category=scope type=material_scope_conflict P: Za potrebe stručne kontrole planskih dokumenata prostornog plana područja posebne namene i regionalnog prostornog plana na teritoriji cele Republike Srbije, nadležni organ Repub... / E: Za potrebe stručne kontrole planskih dokumenata prostornog plana područja posebne namene i regionalnog prostornog plana za područja koja su u celini na teritoriji autonomne pokr...
- `pos_v3__LLMPOS_0444_scope_authority_scope_conflict` score=0.3372 category=scope type=authority_scope_conflict P: Ovaj pravilnik primenjuje se na projektovanje i izradu tehničke dokumentacije za građenje svih stambenih zgrada, uključujući zgrade koje pripadaju kategoriji „A”. / E: Ovaj pravilnik primenjuje se na projektovanje, odnosno izradu tehničke dokumentacije za građenje stambenih zgrada odnosno delova zgrada koji u skladu sa podzakonskim aktom kojim...
