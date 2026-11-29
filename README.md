# AssertionGen

## AssertionGen MK

Grana `assertionGenMK` pokreće lokalnu proveru predloga propisa na makedonskom korpusu. Interfejs je dostupan na makedonskom i srpskom. Pretraga koristi SQLite FTS5, a nalaze daju lokalna pravila za sadržinske kolizije i formalne nedostatke.

Iz korena repozitorijuma, uz Git i Python 3.12 ili noviji, pripremite bazu iz istog preseka [Lexifina korpusa](https://github.com/lexifina/north-macedonia-law) koji se koristi za demo:

```text
git clone --no-checkout https://github.com/lexifina/north-macedonia-law.git corpus_sources/north-macedonia-law
git -C corpus_sources/north-macedonia-law checkout --detach 85e022cfcc83d67695dcbdadf88f85bfff5cf03e
python import_mk_corpus.py
python import_mk_supplement.py
python ui_app.py --host 127.0.0.1 --port 8788
```

Uvoz pravi `legal_assertions_mk.db` i preskače akte koje izvor označava kao ukinute. Za uvoz u drugi fajl koristite opciju `--db`. Dopuna dodaje pet propisa sa izvornim izdanjima i vezama do stranica. Za postojeću bazu komanda `python import_mk_supplement.py --backup legal_assertions_mk_before_supplement.db` čuva rezervnu kopiju pre uvoza. [Dokumentacija stručne ocene](demo_documents/mk_holdout_v1/README.md). Za učitavanje tekstualnih PDF-ova instalirajte `pypdf`. TXT i DOCX rade uz Python standardnu biblioteku.

Otvorite [makedonski interfejs](http://127.0.0.1:8788/?lang=mk) ili [srpski interfejs](http://127.0.0.1:8788/?lang=sr). Ogledni nacrti su u `demo_documents/`. Provere rokova se pokreću komandama `python evaluate_mk_deadlines.py` i `python evaluate_mk_deadlines_corpus.py`.

[Dijagram i opis faza analize](docs/assertiongen-mk-pipeline.md)

U **Podešavanjima** može se uključiti **Dodatna LLM provera**. Podrazumevano je isključena. Kada je uključena, odlomci nacrta, njegov kontekst i do četiri već pronađena referentna člana po članu šalju se OpenAI-ju. Novi nalazi sa potvrđenim citatima prikazuju se u tabu **Za proveru**. Za proveru se koristi lokalni `OPENAI_API_KEY` iz ignorisanog `.env.local` ili iz okruženja. Podrazumevani model je `gpt-4.1-mini`, a može se zadati preko `OPENAI_MODEL`. Ako API provera ne uspe, aplikacija zadržava nalaze lokalnih pravila i prikazuje status API provere.

Opcija **Eksperimentalno izdvajanje normi pre poređenja** dodaje jedan OpenAI zahtev po proveravanom članu. Izdvojena polja sa citatom iz odgovarajućeg izvora služe kao pomoć modelu pri poređenju i dostupna su u lokalnom JSON izveštaju. Ako ekstrakcija na članu ne uspe, član ide kroz postojeće direktno poređenje.

## Osnovni AssertionGen za srpski korpus

AssertionGen je eksperimentalni legal-tech sistem za rano otkrivanje konflikata izmedju predloga propisa i postojeceg korpusa vazecih propisa Republike Srbije. Projekat kombinuje normativnu bazu assertion-a, SQLite/FTS retrieval, rule engine, lokalne pair modele, opcioni LLM verifier kandidata i UI za ljudski feedback.

Cilj nije da LLM sam "presudi" konflikt, vec da sistem pronadje relevantne postojece norme, proveri da li se odnose na isti pravni slucaj, objasni razliku i ostavi sluzbeniku pregledan, proverljiv trag odluke.

![Pipeline overview](docs/images/pipeline-overview.svg)

## Sta sistem radi

- Ucitava korpus vazecih propisa i pretvara ga u strukturisane pravne assertion-e.
- Cisti, normalizuje i obogacuje assertion-e: uslovi, izuzeci, scope, institucije, pravne oblasti, vremenska vazenja, sankcije i source span.
- Ucitava normativnu bazu u lokalni SQLite `legal_assertions.db` sa FTS5 indeksom.
- Prima predlog propisa kroz web UI: paste teksta ili upload `.txt`, `.docx` i tekstualnog `.pdf`.
- Latinizuje tekst ako je potrebno, uklanja non-text sadrzaj i deli tekst na clanove.
- Za svaki clan predloga pronalazi kandidate u vazecoj bazi.
- Primjenjuje rule engine i applicability filter da smanji false positives.
- Dodaje lokalni pair-model score kao nezavisni signal za ranking i kalibraciju.
- Opcionalno poziva LLM samo nad kandidatima koji zahtevaju dodatnu proveru.
- Prikazuje:
  - crvene nalaze kao verovatne konflikte;
  - zute nalaze kao kandidate za proveru;
  - formalne/metodoloske nalaze odvojeno od sustinskih konflikata.
- Cuva analizu, report i ljudski feedback u lokalnu SQLite UI bazu.

## Arhitektura

![Architecture](docs/images/architecture.svg)

Glavne komponente:

| Komponenta | Uloga |
| --- | --- |
| `generate_assertions.py` | LLM ekstrakcija assertion-a iz izvornog korpusa propisa. |
| `migrate_assertion_schema.py` | Prosirenje i stabilizacija JSON seme assertion-a. |
| `normalize_phase3.py` | Kanonizacija diskretnih vrednosti i osnovna normalizacija. |
| `build_phase4_dictionaries.py` / `approve_phase4_dictionaries.py` | Recnici pravnih oblasti, institucija, rola, procedura i teritorija. |
| `enrich_phase5.py` | Enrichment assertion-a pomocu recnika i dodatnih slotova. |
| `map_source_spans_phase6.py` | Povezivanje assertion-a sa izvornim tekstualnim segmentom. |
| `load_assertions_to_sqlite.py` | Ucitavanje assertion korpusa u SQLite + FTS5 bazu. |
| `run_single_proposal_test.py` | Glavni runtime pipeline za jedan predlog propisa. |
| `rule_engine.py` | Pravila za detekciju tipova konflikata. |
| `applicability_filter.py` | Provera da li se dve norme zaista odnose na isti pravni slucaj. |
| `pair_model_runtime.py` / `pair_stack_service.py` | Lokalni ML score za par predlog-vazeca norma. |
| `llm_verifier.py` | Opcioni LLM verifier za zute kandidate. |
| `ui_app.py` | Lokalni web UI za unos, analizu, prikaz i feedback. |

## End-to-end faze

| Faza | Ulaz | Proces | Izlaz |
| --- | --- | --- | --- |
| 1. Source korpus | Kolekcija aktivnih propisa u PDF formatu | Ekstrakcija i normalizacija teksta iz vazecih propisa. | Lista izvornih dokumenata. |
| 2. Assertion generation | Izvorni `.txt`, `prompt_assertions.txt`, LLM API | Ekstrakcija normativnih tvrdnji po dokumentu. | `zakoni_assertgen/*.json` |
| 3. Schema migration | Sirovi assertion JSON | Dodavanje `conditions`, `exceptions`, `scope`, `temporal`, `validity`, `sanction`, metadata. | Prosireni assertion JSON. |
| 4. Normalizacija | Prosireni assertion JSON | Canonical vrednosti, ciscenje mojibake-a, popravke conditions/temporal bez API-ja. | Phase3 JSON + audit report. |
| 5. Dictionary enrichment | Phase3 JSON + approved dictionaries | Mapiranje pravnih oblasti, institucija, rola, procedura, teritorija. | Phase5 JSON. |
| 6. Source spans | Phase5 JSON + izvorni tekst | Mapiranje assertion-a nazad na izvorni tekst. | Phase6 JSON sa `source_span`. |
| 7. SQLite load | Phase6 JSON | Ucitavanje u `documents`, `assertions`, FTS i link tabele. | `legal_assertions.db` |
| 8. UI priprema predloga | Paste/upload predloga | Latinica, ciscenje, segmentacija clanova, lokalni article assertions. | `ui_runs/<id>/proposal.txt` i `proposal.assertions.json` |
| 9. Retrieval | Proposal assertions + SQLite baza | FTS5, metadata score, doc prior, source similarity. | Kandidati za svaki clan/normu. |
| 10. Rules + applicability | Kandidatski parovi | Provera istog pravnog slucaja i tipa konflikta. | `conflict`, `needs_verifier`, `uncertain`, `no_final_conflict`. |
| 11. Pair model | Rule kandidati | TF-IDF/BERTic/stack score. | `pair_model_assessment` u reportu. |
| 12. LLM verifier | Samo zuti kandidati, kada je ukljucen | Konzervativna LLM procena kandidata. | `verifier_result` cache + rerun report. |
| 13. UI report + feedback | JSON/MD report | Human-readable prikaz sa citatima, highlightom i feedback dugmadima. | `ui_analyses.db`, `ui_runs/<id>/conflict_report.*` |

## UI workflow

![UI workflow](docs/images/ui-workflow.svg)

Tipicna upotreba:

1. Pokrenuti UI:

   ```bat
   startServer.bat
   ```

   ili direktno:

   ```powershell
   python ui_app.py --host 127.0.0.1 --port 8788
   ```

2. Otvoriti `http://127.0.0.1:8787/` ili port koji je naveden u komandi.
3. Nalepiti tekst predloga ili ucitati `.txt`, `.docx` ili tekstualni `.pdf`.
4. Izabrati tip dokumenta:
   - `Predlog propisa`: ukljucuje sustinsku i formalnu analizu;
   - `Vazeci/preciscen akt za test`: koristi se za no-conflict testove, bez punog formalnog review-a.
5. Izabrati parser:
   - `Brzi parser`: lokalni article-level fallback, bez API poziva;
   - `API parser`: LLM assertivizacija predloga, skuplje i sporije.
6. Po potrebi ukljuciti `LLM analiza kandidata`.
7. Kliknuti `Pokreni analizu`.
8. Pregledati tabove:
   - `Konflikti`;
   - `Kandidati`;
   - `Formalno`.
9. Za svaki nalaz dati feedback:
   - `Jeste`;
   - `Nije`;
   - `Proveriti`;
   - komentar.

## Assertion schema

Assertion je jedna strukturisana normativna tvrdnja. Skup assertion-a cini normativnu bazu koja se pretrazuje i poredi sa predlogom.

Skraceni primer:

```json
{
  "id": "9_000332_6_001",
  "doc_id": "9_000332",
  "article_num": "6",
  "source_text": "Clan zadruge moze biti samo student...",
  "subject": {
    "text": "clan zadruge",
    "legal_role": "zadrugar"
  },
  "action": {
    "text": "moze biti",
    "modality": "permission"
  },
  "object": {
    "text": "student, ucenik i nezaposleno lice od 15 do 35 godina",
    "normalized": "uslovi za clanstvo u zadruzi"
  },
  "conditions": [],
  "exceptions": [],
  "scope": {
    "persons": [],
    "institutions": [],
    "territory": "Republika Srbija",
    "time": "",
    "procedure": ""
  },
  "norm_polarity": "permission",
  "hierarchy_level": "bylaw",
  "temporal": {},
  "sanction": {},
  "validity": {
    "valid_from": "",
    "valid_to": ""
  }
}
```

Najvaznija polja za smanjenje false positives:

- `conditions`: "ako", "kada", "pod uslovom";
- `exceptions`: "osim", "izuzev";
- `scope`: lica, institucije, teritorija, vreme, postupak;
- `norm_polarity`: obligation/prohibition/permission/definition/competence/sanction;
- `hierarchy_level`: constitution/law/bylaw/decision/rulebook;
- `validity.valid_to`: za buduce ignorisanje normi koje prestanu da vaze.

## Retrieval i pravila

Sistem ne radi prosto poredjenje clanova. Kod novog zakona clan 5 predloga nema nikakvu obaveznu vezu sa clanom 5 postojeceg zakona. Zato se retrieval oslanja na:

- `source_text`;
- subject/action/object;
- legal area;
- institucije;
- role;
- procedure;
- teritoriju;
- vremenske i numericke signale;
- doc-context prior;
- source similarity.

Rule engine zatim pokriva tipicne pravne konflikte:

- promenjena nadlezna institucija;
- transfer nadleznosti;
- rok/deadline konflikt;
- promenjen subjekat ili rola norme;
- promenjen materijalni tekst norme;
- promenjena definicija;
- promenjena sankcija;
- zabrana nasuprot dozvoli;
- obaveza nasuprot zabrani;
- uklonjen uslov;
- uklonjen izuzetak;
- hijerarhijski konflikt;
- formalni/metodoloski problem teksta predloga.

## Klase konflikata

![Klase konflikata](docs/images/conflict-classes.svg)

Interna taksonomija projekta polazi od `131` tipa konflikta grupisanog u `9` sirih klasa. Te klase se koriste za:

- generisanje i balansiranje test/training primera;
- evaluaciju po oblastima, a ne samo kroz jedan ukupni F1 score;
- podesavanje pragova za crvene nalaze i zute kandidate;
- analizu false positive/false negative gresaka;
- buduce prosirenje rule engine-a bez promene UI ugovora.

| Klasa | Sta pokriva | Tipicni signali | Status u MVP-u |
| --- | --- | --- | --- |
| `normative` | Direktna kontradikcija obaveze, zabrane, dozvole ili materijalne norme. | promenjen materijalni tekst, zabrana nasuprot dozvoli, obaveza nasuprot zabrani, pogresna rola/subjekt | Dobro pokriveno pravilima i pair modelom. |
| `temporal` | Rokovi, stupanje na snagu, prelazni rezimi, vremenski scope i retroaktivnost. | `30 dana` nasuprot `2 dana`, datum u proslosti, drugi period vazenja | Pokriveno rule engine-om i formalnim review-om. |
| `hierarchical` | Konflikt izmedju razlicitih nivoa propisa ili preuzimanje ovlascenja koje ne pripada aktu. | Ustav vs zakon, zakon vs podzakonski akt, visi/nizi nivo norme | Delimicno pokriveno; postoji `hierarchy_level`, potrebna dalja kalibracija. |
| `procedural` | Razlike u postupku, nadleznosti u postupku, pravnom leku, izvestavanju ili redosledu koraka. | druga institucija u postupku, promenjen rok za postupanje, izostavljen korak | Delimicno pokriveno kroz procedure/scope i pravila nadleznosti. |
| `definitional` | Promene definicije pojma, klasifikacije ili uslova pripadnosti kategoriji. | izmenjena definicija, prosiren/suzen pojam, promenjeni uslovi clanstva/statusa | Pokriveno za najcesce slucajeve definicija i klasifikacija. |
| `scope` | Razlika u licima, institucijama, teritoriji, vremenu, predmetu ili izuzecima na koje se norma odnosi. | druga rola, druga teritorija, uklonjen uslov, uklonjen izuzetak | Kriticno za smanjenje false positives; pokriveno applicability filterom. |
| `interpretive` | Konflikti koji zavise od tumacenja, implicitnih posledica ili odnosa opsteg i posebnog pravila. | opste pravilo potiskuje poseban slucaj, nejasna implicitna kontradikcija | Uglavnom ide kroz kandidate, pair model i opcioni LLM verifier. |
| `implementation` | Konflikti u nacinu sprovodjenja norme, evidencijama, nadzoru, izvestavanju, sankcijama i tranziciji. | promenjena kazna, drugi organ nadzora, druga evidencija, drugaciji prelazni rok | Delimicno pokriveno kroz sankcije, rokove, institucije i procedure. |
| `other / semantic` | Slucajevi koji su semanticki slicni, ali nemaju dovoljno tvrd pravni signal za automatski crveni nalaz. | visoka slicnost teksta bez jasnog istog pravnog slucaja | Ne treba da postane crveno bez dodatnog pravila, LLM-a ili ljudske potvrde. |

Za javne dataset artefakte i Hugging Face prikaz koristi se grublja mapa klasa, kako bi benchmark izgledao profesionalno, ali bez otkrivanja pune interne taksonomije i detalja pravila:

| Javna familija | Interna osnova |
| --- | --- |
| `norm_substance` | `normative` |
| `temporal_scope` | `temporal` |
| `hierarchy` | `hierarchical` |
| `procedure` | `procedural` |
| `definition` | `definitional` |
| `scope_or_role` | `scope` |
| `interpretation` | `interpretive` |
| `implementation_or_transition` | `implementation` + deo `temporal` klase |
| `no_conflict` | kontrolni parovi bez konflikta |

UI trenutno prikazuje konkretan nalaz kroz rule/verifier oznake kao sto su `material_norm_text_changed`, `deadline_conflict`, `changed_competent_institution`, `competence_transfer`, `definition_changed`, `sanction_changed` i formalne nalaze. To je namerno uze od pune interne taksonomije: sluzbeniku treba citljiv razlog i dokaz, dok se finija klasifikacija cuva za evaluaciju, tuning i razvoj modela.

## Modeli

### 1. Structured TF-IDF + Logistic Regression

Primarni lokalni pair model:

- artefakt: `outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.joblib`;
- metadata: `outputs/pair_structured_fields_baseline_v1/tfidf_structured_fields_logreg.metadata.json`;
- scikit-learn verzija: `1.9.0`;
- model: TF-IDF word/char + structured legal fields + LogisticRegression;
- `C = 2.0`;
- `min_df = 2`;
- `word_max_features = 80000`;
- `char_max_features = 80000`;
- ukljuceni slot diff i structured fields;
- provenance polja i label source se namerno ne koriste kao feature da se izbegne leakage.

Dataset:

| Split | Rows | Conflict | No conflict |
| --- | ---: | ---: | ---: |
| Train | 1432 | 712 | 720 |
| Dev | 159 | 79 | 80 |
| Test | 398 | 198 | 200 |

Dev pragovi:

| Mode | Threshold | Precision | Recall | F1 | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 0.519936 | 0.9610 | 0.9367 | 0.9487 | 3 | 5 |
| candidate | 0.476361 | 0.9398 | 0.9873 | 0.9630 | 5 | 1 |
| f1 | 0.479591 | 0.9398 | 0.9873 | 0.9630 | 5 | 1 |

Test rezultati za isti model:

| Mode | Precision | Recall | F1 | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: |
| red | 0.9583 | 0.9293 | 0.9436 | 8 | 14 |
| candidate | 0.9317 | 0.9646 | 0.9479 | 14 | 7 |
| f1 | 0.9409 | 0.9646 | 0.9526 | 12 | 7 |

### 2. BERTic evidence cross-encoder

BERT model je treniran kao profesionalni evidence-aware reranker/verifier artefakt.

Credits: model koristi [CLASSLA `classla/bcms-bertic`](https://huggingface.co/classla/bcms-bertic) kao osnovni regionalni BERTic encoder za BCMS jezike.

- base model: `classla/bcms-bertic`;
- dataset: `public_artifacts/serbian_legal_conflict_pairs_v0_1`;
- output: `outputs/pair_bertic_evidence_v0_1`;
- train/dev/test: `1432 / 159 / 398`;
- test ROC AUC: `0.9866`.

Test rezultati:

| Mode | Precision | Recall | F1 | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: |
| red | 0.9474 | 0.9091 | 0.9278 | 10 | 18 |
| candidate | 0.9300 | 0.9394 | 0.9347 | 14 | 12 |
| f1 | 0.9126 | 0.9495 | 0.9307 | 18 | 10 |

### 3. Score stack

Score stack kombinuje structured TF-IDF i BERTic evidence score. U trenutnom MVP-u score se koristi kao dodatni signal i za feedback snapshot, a ne kao samostalna pravna odluka.

Primer najboljeg test snapshot-a iz `outputs/pair_score_stack_v0_1/pair_score_stack_eval.json`:

| Strategy | Weight BERT | Precision | Recall | F1 | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| weighted | 0.07 | 0.9598 | 0.9646 | 0.9622 | 8 | 7 |

Vazna napomena: document-level auto-promocija pair score-a nije ukljucena kao default. Raniji eksperiment je pokazao da pair-level score bez dodatne policy kalibracije moze podici recall, ali proizvodi previse false positives na nivou celog dokumenta.

## Performanse i metrika

![Metrics summary](docs/images/metrics-summary.svg)

### Normativna baza

Snapshot iz `SQLITE_LOAD_REPORT.md`:

| Metric | Value |
| --- | ---: |
| documents | 7011 |
| assertions | 74314 |
| fts_rows | 74314 |
| legal_area_links | 122704 |
| institution_links | 19129 |
| conflict_types | 131 |
| evaluation_cases | 2526 |

Quality gates:

| Gate | Status / value |
| --- | --- |
| Phase3 complete files | PASS |
| canonical discrete values | PASS |
| object_normalized_empty | 0.6809% |
| generic_institution_unresolved | 0.8626% |
| Phase5 required fields | PASS |
| legal_area_id_coverage | 92.1899% |
| institution_id_coverage | 20.9745% |

## Roadmap

1. Prikupiti jos realnog UI feedback-a nad razlicitim pravnim oblastima.
2. Razdvojiti metrike po tipu konflikta i pravnoj oblasti.
3. Kalibrisati per-rule pragove za crvene nalaze.
4. Uvesti trajnu feedback persistenciju za HF/private deployment.
5. Prosiriti formal review gold set.
6. Objaviti public-safe dataset i BERTic reranker kao profesionalne Hugging Face artefakte.
7. Dodati model cards, dataset cards i reproducibilne benchmark skripte.

## Status

Trenutni status: lokalni MVP radi end-to-end za unos predloga, retrieval nad normativnom bazom, rule/pair-model analizu, opcioni LLM verifier kandidata, formalni review i UI feedback.
