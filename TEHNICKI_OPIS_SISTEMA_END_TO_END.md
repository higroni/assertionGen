# Tehnicki opis sistema end-to-end

Datum preseka: 2026-07-02

Ovaj dokument opisuje trenutno stanje sistema za detekciju konflikata izmedju predloga zakona i postojeceg korpusa vazecih propisa. Fokus je na stvarnom toku podataka koji danas radi: normativna baza, obrada predloga, retrieval, rule engine, lokalni pair-model verifier/ranker, opcioni LLM verifier kandidata, UI feedback i evaluacija.

## 1. Cilj sistema

Cilj je alat za sluzbenike koji pripremaju zakone i treba rano da vide:

- moguce sustinske konflikte sa vazecim propisima;
- formalne/metodoloske probleme teksta predloga;
- obrazlozene kandidate za proveru;
- citate iz predloga i vazeceg propisa, sa highlightovanom razlikom;
- trag ljudske odluke: potvrdi konflikt, false positive ili neizvesno.

Radni cilj za automatski crvene nalaze je precision preko 95%. Sistem zato ne sme da tretira slicnost teksta kao konflikt dok ne proveri da li se norme odnose na isti pravni slucaj.

Osnovno pravilo odluke:

1. pronadji slicne i pravno relevantne postojece norme;
2. proveri applicability: ista oblast, subjekti, institucije, teritorija, postupak, vreme, uslovi i izuzeci;
3. primeni rule engine za poznate tipove konflikata;
4. izracunaj lokalni pair-model score za svaki rule kandidat;
5. crvene nalaze prijavi kada su dovoljno jaki po rule/policy ili kada pair model predje red prag;
6. ostale nalaze posalji u kandidate, eventualno kroz LLM analizu kandidata;
7. konacna istina za tuning dolazi iz ljudskog feedbacka u UI-u.

## 2. Glavni artefakti

### Korpus vazecih propisa

- Source `.txt`: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt`
- Osnovni LLM JSON assertion output: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`
- Normalizovani/enriched output: `zakoni_phase3`, `zakoni_phase5`, `zakoni_phase6`
- Lokalna baza: `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`

Status korpusa:

- source/output fajlova: `7053 / 7053`
- assertion-a: `74314`
- invalid JSON fajlova: `0`
- `legal_assertions.db` koristi SQLite + FTS5, bez Docker/Postgres zavisnosti.

### UI i lokalna radna baza

- UI server: `ui_app.py`
- Launcher: `startServer.bat`
- UI baza: `ui_analyses.db`
- UI run artefakti: `ui_runs/<analysis_id>/`
- Feedback evaluator: `evaluate_ui_feedback.py`
- Trenutni feedback izvestaj: `UI_FEEDBACK_EVAL.md`, `ui_feedback_eval.json`
- Pair-model runtime: `pair_model_runtime.py`
- Trenutni pair model: `outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib` + metadata JSON

`ui_analyses.db` i `ui_runs/` su lokalni runtime artefakti i nisu namenjeni za commit. Evaluacioni izvestaji se mogu commitovati kao snapshot.

## 3. End-to-end tok

```mermaid
flowchart TD
    A["zakoni_txt: vazeci propisi"] --> B["generate_assertions.py"]
    B --> C["zakoni_assertgen JSON"]
    C --> D["fix/migrate/normalize/enrich"]
    D --> E["phase6 JSON + source_span"]
    E --> F["load_assertions_to_sqlite.py"]
    F --> G["legal_assertions.db + FTS5"]

    H["UI: paste/upload predloga"] --> I["preprocess: latinica, tekst, clanovi"]
    I --> J["run_single_proposal_test.py"]
    J --> K["proposal assertions"]
    G --> L["retrieval kandidata"]
    K --> L
    L --> M["applicability + rule_engine.py"]
    M --> PM["pair_model_runtime.py score"]
    PM --> N{"risk/rule/pair odluka"}
    N -->|jako| O["crveni konflikt"]
    N -->|sumnjivo| P["zuti kandidat"]
    P --> Q{"LLM analiza kandidata?"}
    Q -->|off| R["UI report"]
    Q -->|on| S["llm_verifier.py samo nad kandidatima"]
    S --> T["rerun report sa verifier cache"]
    T --> R
    O --> R
    R --> U["human feedback u SQLite"]
    U --> V["evaluate_ui_feedback.py"]
```

## 4. Assertion schema

Assertion predstavlja jednu normativnu tvrdnju iz propisa ili predloga.

Najvaznija polja:

- `id`, `doc_id`, `source_path`
- `article_num`, `paragraph_num`, `item_num`
- `source_text`
- `source_span`
- `subject`
- `action`
- `object`
- `conditions`
- `exceptions`
- `scope`
- `norm_polarity`
- `hierarchy_level`
- `temporal`
- `sanction`
- `validity`
- `document_metadata`
- `normalized_slots`
- `quality_flags`

Polja koja su kljucna za smanjenje false positives:

- `conditions`: "ako", "kada", "pod uslovom";
- `exceptions`: "osim", "izuzev";
- `scope.persons`, `scope.institutions`, `scope.territory`, `scope.time`, `scope.procedure`;
- `norm_polarity`: obligation/prohibition/permission/definition/competence/sanction;
- `hierarchy_level`: constitution/law/bylaw/decision/rulebook;
- `validity.valid_to`: trenutno uglavnom prazno jer je korpus tretiran kao vazeci, ali omogucava buduce ignorisanje prestalih normi.

## 5. Obrada postojeceg korpusa

Glavne faze:

- `generate_assertions.py`: LLM extraction iz `zakoni_txt` u `zakoni_assertgen`;
- `fix_existing_conditionals.py`: lokalno popravlja conditions i temporal bez API-ja;
- `migrate_assertion_schema.py`: siri semu i dodaje default vrednosti;
- `normalize_phase3.py`: kanonizuje diskretne vrednosti;
- `build_phase4_dictionaries.py` i `approve_phase4_dictionaries.py`: recnici za institucije, oblasti, role, procedure itd;
- `enrich_phase5.py`: dodatni slotovi i dictionary enrichment;
- `map_source_spans_phase6.py`: povezivanje assertion-a sa izvornim tekstom;
- `load_assertions_to_sqlite.py`: ucitavanje u SQLite.

Quality gate stanje:

- Phase3 complete files: PASS
- canonical discrete values: PASS
- `object_normalized_empty`: oko `0.68%`
- `generic_institution_unresolved`: oko `0.86%`
- Phase5 required fields: PASS
- source span coverage: oko `95.83%`
- Phase8 retrieval index: `74314` zapisa

## 6. Retrieval i rule engine

Retrieval koristi SQLite FTS5 i metadata scoring. U obzir ulaze:

- `source_text` i normalizovani assertion tekst;
- subject/action/object;
- legal area;
- institucije, role, procedure, teritorija;
- numeric/deadline overlap;
- doc-context prior;
- source similarity.

Broj clana nije primarni signal za match, jer predlog novog zakona ima sopstvene clanove koji ne moraju imati nikakve veze sa clanovima vazeceg propisa. Broj clana moze biti slab pomocni signal samo u specificnim situacijama.

Rule engine prepoznaje izmedju ostalog:

- promenu nadlezne institucije;
- transfer nadleznosti;
- rok/deadline konflikt;
- promenu materijalnog teksta norme;
- promenu subjekta norme;
- zabrana/dozvola/obaveza polaritet;
- izuzetak uklonjen;
- uslov uklonjen;
- definicija promenjena;
- sankcija promenjena.

## 7. Pair-model verifier/ranker

Lokalni pair model je dodat kao srednji sloj izmedju rule engine-a i opcionog LLM-a.

Trenutno:

- model je scikit-learn `TF-IDF word/char + structured legal fields + LogisticRegression`;
- runtime helper je `pair_model_runtime.py`;
- `run_single_proposal_test.py` ga podrazumevano pokusava ucitati iz `outputs/pair_structured_fields_baseline_v1`;
- ako `.joblib` nije prisutan, pipeline ne pada nego u report upisuje `pair_model.loaded = false`;
- za svaki rule kandidat upisuje se `pair_model_assessment.score`, `bucket`, pragovi i model name;
- podrazumevano pair model ne promovise nalaze u crveno; score se koristi za ranking, prikaz i buducu kalibraciju;
- eksperimentalno se moze ukljuciti `--pair-model-promote`, ali prvi manual gold test je pokazao da pair-level red prag nije dovoljno kalibrisan za document-level automatsku promociju;
- postojece crvene rule nalaze pair model u ovoj iteraciji ne demotuje.

Aktuelni pair-level test rezultati najboljeg lokalnog modela:

| Rezim | Precision | Recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|
| red | 0.9583 | 0.9293 | 0.9436 | 8 | 14 |
| candidate | 0.9317 | 0.9646 | 0.9479 | 14 | 7 |
| f1 | 0.9409 | 0.9646 | 0.9526 | 12 | 7 |

Ovaj score se cuva u JSON reportu, Markdown reportu, UI prikazu i feedback snapshot-u, tako da kasnije mozemo meriti odnos `risk_algorithm_score`, `pair_model_score`, `llm_score` i ljudske ocene.

Document-level sanity check 2026-07-02:

- auto-promocija svih pair-model red kandidata na manual gold-u daje `tp=28 fp=133 fn=0`, pa nije bezbedna;
- score-only default na manual gold-u daje `tp=27 fp=0 fn=1`;
- score-only default na `synthetic_proposals_v1` daje strict precision `79.31%`, strict recall `25.56%`, surfaced recall `85.56%`;
- detalji su u `PAIR_MODEL_DOCUMENT_EVAL.md`.

## 8. LLM verifier

LLM verifier postoji, ali je u UI procesu namerno ogranicen.

Trenutno pravilo:

- checkbox `LLM analiza kandidata` je default off;
- kada je ukljucen, LLM se pokrece samo nad zutim kandidatima (`needs_verifier`);
- LLM se vise ne pokrece nad crvenim auto/rule konfliktima iz UI-a;
- razlog: LLM je u testu odbacio neke realne konflikte, pa ne sme da ima pravo da "obori" jak rule/risk konflikt;
- LLM moze pomoci da kandidat dobije dodatnu procenu, ali covek i rule/risk sloj ostaju odvojeni.

U svakom UI findingu postoje cetiri sloja:

- `algorithm_assessment`: risk/rule/final_source/final_status/confidence;
- `pair_model_assessment`: score/bucket/pragovi za ranking i buducu kalibraciju;
- `llm_assessment`: verdict/confidence/type/explanation ako je LLM pokrenut;
- `human feedback`: confirmed/false_positive/uncertain + komentar.

## 9. UI aplikacija

UI je lokalna single-page aplikacija na `http://127.0.0.1:8787/`.

Pokretanje:

```bat
D:\POSAO\OllamaProjects\assertionGen\startServer.bat
```

UI podrzava:

- paste teksta predloga;
- upload `.txt`, `.docx`, `.pdf`;
- `.pdf` upload radi za tekstualne PDF-ove uz Python paket `pypdf`; skenirani PDF zahteva budući OCR;
- stari Word `.doc` nije podržan i treba ga konvertovati u `.docx` ili `.txt`;
- latinicizaciju cirilicnog teksta;
- uklanjanje netekstualnog sadrzaja koliko parser dozvoljava;
- opis analize kao opciono polje;
- pokretanje conflict analize;
- opcioni checkbox `LLM analiza kandidata`;
- prikaz crvenih konflikata i zutih kandidata;
- prikaz pair-model score-a uz svaki sustinski nalaz;
- formalni/metodoloski review;
- twistie/details prikaz;
- highlight razlicitih delova u `PREDLOG` i `VAZECI`;
- posebno highlightovanje rokova tipa `2 dana` vs `30 dana`;
- inline feedback: `Jeste`, `Nije`, `Proveriti`;
- edit teksta predloga i cuvanje master teksta;
- cuvanje analize u SQLite pod jedinstvenim ID-em.
- feedback/policy dashboard sa stopama potvrde po crvenim nalazima, zutim kandidatima i formalnim nalazima.

Za UI analize predloga koristi se `local_article_fallback` assertion mode: sistem lokalno pravi jedan assertion po članu sa punim `source_text`, bez obavezne LLM assertivizacije celog dokumenta. Ovo sprečava timeout na dugim PDF predlozima i čuva dovoljno teksta za retrieval/rule engine. LLM ostaje opcioni sloj samo za analizu kandidata.

Feedback tabela sada cuva i `finding_snapshot_json`, tako da ljudska ocena ostaje vezana za tacan nalaz koji je sluzbenik video, cak i ako se kasnije promeni algoritam ili grouping.

## 10. UI feedback evaluacija

Evaluator:

```powershell
python .\evaluate_ui_feedback.py
```

Trenutni snapshot:

- feedback total: `34`
- matched to report findings: `32`
- unmatched istorijski feedback: `2`
- confirmed: `31`
- false positive: `3`
- substantive feedback: `28`
- formal feedback: `6`
- red precision: `100.0%`
- yellow confirmation rate: `90.91%`
- formal confirmation rate: `100.0%`

Human/LLM matrica iz poslednjeg snapshot-a:

- `confirmed|not_run`: `24`
- `false_positive|not_run`: `1`
- `confirmed|conflict`: `1`
- `confirmed|no_conflict`: `5`
- `false_positive|no_conflict`: `1`

Zakljucak: LLM je korisna pomoc nad kandidatima, ali nije dovoljno pouzdan da automatski odbacuje konflikt. Zato je UI flow promenjen na LLM-only-for-candidates.

## 11. Formal review

Formalni deo je odvojen od sustinskog konflikta. Cilj je da se tekst predloga proverava i prema metodoloskim pravilima za izradu propisa.

Postojeci formalni nalazi ukljucuju:

- nedostajucu klauzulu o stupanju na snagu;
- datum stupanja na snagu u proslosti;
- rupe u numeraciji clanova;
- prekid recenice / losu strukturu;
- nedostajuce obrazlozenje;
- potencijalno nevalidne reference.

Formalni nalaz ne mora uvek biti pravni konflikt sa vazecim propisom. U UI-u se prikazuje odvojeno, jer sluzbeniku jeste koristan.

## 12. Evaluacioni slojevi

Postoje sledeci evaluacioni artefakti:

- `manual_gold_conflicts*.json`: rucni gold primeri;
- `run_manual_gold_regression.py`;
- `evaluate_manual_gold.py`;
- `evaluate_rule_engine.py`;
- `evaluate_rule_pipeline.py`;
- `evaluate_sqlite_retrieval.py`;
- `evaluate_formal_review_gold.py`;
- `evaluate_ui_feedback.py`;
- `calibrate_policy_from_feedback.py`;
- `generate_mutated_proposals.py`;
- `evaluate_mutated_proposals.py`;
- `analyze_mutated_eval_failures.py`;
- `analyze_retrieval_misses.py`;
- `synthetic_proposals_v1/*`;
- `conflict_type_suite/*`;
- `synthetic_dataset_v2/*`.

Najvazniji izvor za dalji tuning postaje UI feedback, jer je to jedini sloj koji hvata realnu procenu korisnika nad stvarnim nalazom.

`calibrate_policy_from_feedback.py` koristi isti payload kao UI endpoint `/api/feedback-dashboard` i pravi policy snapshot. Trenutni presek: 34 feedbacka ukupno, 10 sa novim `finding_snapshot_json`; zuti kandidati imaju 5 potvrda i 1 false positive u snapshotovanom delu. To znaci da se signal skuplja, ali jos nema dovoljno uzorka za automatsko podizanje konkretnih zuto->crveno pravila.

Za pripremu novog rucnog anotacionog batch-a postoji `prepare_annotation_snippets.py`. Skripta cita `.txt`, `.docx` i tekstualne `.pdf` predloge, koristi isti cleanup/latinizaciju kao UI i pravi krace `.txt` isecke po clanovima. Ako je pojedinacni clan predug, deli ga u nastavke, tako da sluzbenik moze brzo da ubaci 1-3 konflikta i pusti manji fajl kroz UI.

Za automatsko punjenje negativne klase postoji `generate_weak_negative_pairs.py`. Skripta koristi važeće propise kao pseudo-predloge i realne predloge iz foldera, pušta retrieval, izbacuje same-document kandidate i generiše tekstualno slične `weak_no_conflict` parove. Ti parovi su korisni za trening/reranking, ali ne smeju biti korišćeni kao finalni gold test bez ručne provere uzorka.

Posebno: `synthetic_proposals_v1` je UI/pipeline regresioni skup, a ne LLM training skup. Svaki fajl je proposal `.txt`, a `gold_labels.json` cuva ocekivane konflikte i negativne kontrole. Evaluator pokrece isti backend kao UI, ali bez API poziva, preko lokalnih article-level assertiona. Failure analyzer zatim deli propuste na retrieval, rule/applicability, policy i false-positive kategorije, sto omogucava tuning bez nagadjanja.

Trenutni skup:

- 100 proposal fajlova;
- 140 oznacenih mutacija;
- 90 ocekivanih konflikata;
- 50 negativnih/no-conflict kontrola;
- 22 mutation kategorije.

Aktuelni lokalni baseline nad 100 sinteticno-mutiranih predloga, bez API/LLM poziva:

- strict red precision: 79.31%;
- strict red recall: 25.56%;
- surfaced red/yellow recall: 86.67%;
- red false positive rate vs red: 20.69%;
- no-conflict red FP rate: 4.0%.

`analyze_retrieval_misses.py` pokazuje da je broj retrieval miss-eva pao na 6. Svi preostali miss-evi postoje u FTS bazenu, a 83.33% se nadje tek u siroj rerank listi. Test globalnog sirenja na `top_k=300` nije prihvatljiv kao default: vreme je poraslo sa oko 24s na oko 559s, a recall dobitak je bio mali uz veliki rast zutih/noise kandidata. Zakljucak je da retrieval tuning mora biti selektivan, dok je glavni naredni rad policy kalibracija: sta ostaje kandidat, a sta sme automatski u crveno.

## 13. Spoljni realni predlozi zakona

Narodna skupstina na stranici "Zakoni u proceduri" objavljuje predloge zakona sa kolonama `Naziv`, `Datum`, `Predlagac`, `Preuzmi`, i za mnoge predloge nudi `PDF` i `DOC` fajlove.

Referenca: https://www.parlament.gov.rs/akti/zakoni-u-proceduri/zakoni-u-proceduri.1037.html

Relevantnost:

- ti predlozi su realni po stilu, strukturi, formulacijama i obrazlozenjima;
- nisu dobar direktan gold za konflikte, jer su prosli neku proceduru i verovatno su konflikti vec smanjeni;
- odlicni su kao seed za simuliranje konflikata;
- DOC varijante treba koristiti pre PDF-a, jer su jeftinije i cistije za parsing;
- PDF fallback koristiti samo kad nema DOC-a ili za proveru rendering/layout problema.

Preporuka: praviti "clean proposal corpus" od realnih predloga, pa na njemu kontrolisano ubrizgavati konfliktne izmene.

## 14. Poznati rizici

- Mali broj rucno anotiranih primera moze dovesti do overfittinga.
- LLM verifier je pokazao false negative rizik.
- PDF parsing moze biti skup i losiji od DOC/DOCX obrade.
- Sinteticki primeri mogu biti previse "cisti" ako se ne prave iz realnih clanova.
- Broj clana se ne sme koristiti kao glavni match signal.
- Role/procedure/person dictionary pokrivenost je jos ogranicena.

## 15. Kratak status

Sistem danas ima:

- kompletan assertion korpus vazecih propisa;
- SQLite normativnu bazu;
- retrieval + rule engine;
- lokalni pair-model verifier/ranker integrisan u document-level pipeline;
- UI za unos predloga;
- formalni i sustinski report;
- opcioni LLM samo za kandidate;
- ljudski feedback sa snapshotom nalaza;
- feedback evaluator.

Najvazniji sledeci korak je kalibracija decision policy-ja na vecem, kontrolisanom eval skupu i UI feedbacku:

- 7 rucnih konflikt test fajlova;
- 100 novih sinteticno-mutiranih realnih predloga u `synthetic_proposals_v1`;
- najcesce tipove konflikata koji nose vecinu prakticne vrednosti;
- UI feedback kao finalni gold sloj;
- dalje prosirenje skupa samo tamo gde failure analyzer pokaze rupu po tipu konflikta.
