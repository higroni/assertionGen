# Tehnicki opis sistema za detekciju pravnih konflikata

Datum preseka: 2026-06-29

Ovaj dokument opisuje trenutno stanje sistema end-to-end: kako se od izvornog teksta propisa dolazi do normativne baze, kako se predlog zakona pretvara u isti format, kako se traze kandidati, kako pravila i LLM verifier donose odluku, sta je trenutno zavrseno i sta preostaje za sledece faze.

## 1. Cilj sistema

Cilj je sistem koji detektuje pravne konflikte izmedju predloga zakona i postojeceg korpusa vazecih propisa, uz vrlo visok precision za nalaze koji se automatski prijavljuju kao konflikt.

Radni cilj:

- precision za automatski finalne nalaze: preko 95%;
- recall se povecava kontrolisano, kroz `needs_verifier` sloj;
- finalni izvestaj mora biti pravno proverljiv kroz citate, source span i obrazlozenje;
- sistem ne sme da tretira slicnost teksta kao konflikt dok ne proveri da li se norme odnose na isti slucaj.

Osnovni princip:

1. prvo utvrditi da li se dve norme odnose na isti pravni slucaj;
2. tek zatim proveravati da li postoji kontradikcija;
3. ako pravila nisu dovoljno pouzdana, nalaz ide u `needs_verifier`, a ne u finalne konflikte.

## 2. Glavni direktorijumi i artefakti

### Source korpus

- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt`
- Izvorni `.txt` fajlovi vazecih propisa.
- Struktura podfoldera predstavlja pravne oblasti/poglavlja.

### Prvobitni assertion output

- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`
- JSON assertion-i generisani iz source `.txt` fajlova pozivom OpenAI API-ja.
- Output stablo replicira source stablo.

### Faze obrade korpusa

- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase3`
- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase5`
- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase6`

Faze dodaju migraciju seme, normalizaciju, canonical vrednosti, validnost, source span i dodatne slotove.

### Lokalna baza

- `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`
- SQLite baza, bez Docker/Postgres zavisnosti.
- U njoj su dokumenti, assertion-i, FTS indeks, link tabele za oblasti/institucije, conflict taxonomy i evaluacioni slucajevi.

### Test podaci

- Short konflikt testovi:
  - `D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti_short`
- Full konflikt testovi:
  - `D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti`
- Najnoviji output full testova:
  - `D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_newalgo`

## 3. End-to-end tok podataka

```mermaid
flowchart TD
    A["zakoni_txt: izvorni .txt propisi"] --> B["generate_assertions.py: LLM assertion extraction"]
    B --> C["zakoni_assertgen: osnovni JSON assertion-i"]
    C --> D["fix/migrate/normalize: local parsers"]
    D --> E["phase3/phase5/phase6 JSON stabla"]
    E --> F["phase8 retrieval JSONL"]
    F --> G["legal_assertions.db SQLite + FTS"]
    H["Predlog zakona .txt"] --> I["run_single_proposal_test.py"]
    I --> J["Proposal assertion-i: LLM ili postojeci JSON"]
    J --> K["SQLite retrieval kandidata"]
    G --> K
    K --> L["Applicability + rule_engine.py"]
    L --> M{"Auto final?"}
    M -->|da| N["Final conflict"]
    M -->|ne, ali sumnjivo| O["needs_verifier"]
    O --> P["llm_verifier.py"]
    P --> Q["Final report"]
    N --> Q
```

## 4. Assertion schema

Assertion predstavlja jednu normativnu tvrdnju izvucenu iz clana/stava/tacke propisa.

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

Posebno vazna polja za smanjenje false positive nalaza:

- `conditions`: uslovi tipa "ako", "kada", "pod uslovom";
- `exceptions`: izuzeci tipa "osim", "izuzev";
- `scope.persons`: na koga se norma odnosi;
- `scope.institutions`: organi i institucije;
- `scope.territory`: teritorijalni opseg;
- `scope.time`: vremenski opseg;
- `scope.procedure`: postupak;
- `norm_polarity`: `obligation`, `prohibition`, `permission`, `definition`, `competence`, `sanction`;
- `hierarchy_level`: `constitution`, `law`, `bylaw`, `decision`, `rulebook`;
- `validity.valid_to`: trenutno uglavnom prazno/null jer je korpus tretiran kao vazeci, ali polje postoji da bi kasnije zastareli akti mogli da se ignorisu.

## 5. Generisanje assertion-a iz postojeceg korpusa

Glavna skripta:

- `generate_assertions.py`

Uloga:

- prolazi kroz `zakoni_txt` rekurzivno;
- za svaki `.txt` pravi matching `.json` u target stablu;
- koristi prompt iz `prompt_assertions.txt`;
- poziva OpenAI Chat API;
- podrzava `--top-prefix`, `--limit`, `--overwrite`, retry, timeout i output tokene;
- ne regenerise postojece JSON-ove osim ako se eksplicitno trazi `--overwrite`.

Tipicni ulazi:

- source root: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt`
- target root: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`
- prompt: `prompt_assertions.txt`
- API konfiguracija: `.env`

Status:

- kompletno source/output stablo je obradjeno;
- `7053 / 7053` fajlova;
- `74314` assertion-a;
- invalid JSON fajlova: `0`.

Napomena o API kljucu:

- kljuc se cita iz `.env` ili environment varijable;
- ne treba ga upisivati u dokumentaciju, commit ili izvestaje.

## 6. Lokalna migracija, normalizacija i enrichment

Nakon LLM extraction-a, veci deo kvaliteta se dobija lokalnim parserima i normalizatorima. Ovo je bitno jer LLM output nije dovoljan za precizan conflict detector.

### Uslovi, izuzeci i temporal

Skripta:

- `fix_existing_conditionals.py`

Uloga:

- popravlja `conditions`;
- popravlja `temporal`;
- radi bez API-ja;
- koristi tekstualne obrasce i lokalni parser.

### Migracija seme

Skripta:

- `migrate_assertion_schema.py`

Uloga:

- uvodi prosirenu semu;
- dodaje nedostajuca polja;
- normalizuje oblik podataka;
- dodaje validity default-e;
- koristi recnik ministarstava za preciznije institucije.

### Phase2 audit

Skripta:

- `phase2_quality_audit.py`

Izlazi:

- `PHASE2_QUALITY_AUDIT.md`
- `phase2_quality_audit.json`
- `phase2_schema_issues.json`
- `phase2_discrete_values.json`
- `phase2_generic_institutions.json`
- `phase2_mojibake.json`

Uloga:

- meri kvalitet seme;
- pronalazi nekanonske vrednosti;
- pronalazi generic institucije;
- pronalazi mojibake;
- pokazuje gde su polja prazna ili pogresnog tipa.

### Phase3 normalizacija

Skripta:

- `normalize_phase3.py`

Uloga:

- kanonizuje diskretne vrednosti;
- normalizuje `norm_polarity`, `hierarchy_level`, action type i slicne slotove;
- mapira poznate institucije;
- resava deo generic ministarstava iz konteksta;
- pravi Phase3 output.

### Phase4 dictionary sloj

Skripte:

- `build_phase4_dictionaries.py`
- `approve_phase4_dictionaries.py`

Uloga:

- pravi kandidate za recnike;
- odvaja automatski prihvacene vrednosti od onih koje traze ljudsku potvrdu;
- kreira approved dictionary sloj.

### Phase5 enrichment

Skripta:

- `enrich_phase5.py`

Uloga:

- dodaje canonical ID-eve za oblasti, institucije, teritorije, role, procedure i sankcije kada postoje mapiranja;
- dodaje quality flags za nepokrivene vrednosti;
- priprema podatke za retrieval i rule engine.

### Phase6 source span

Skripta:

- `map_source_spans_phase6.py`

Uloga:

- povezuje assertion sa pozicijom u originalnom tekstu;
- puni `source_span.char_start`, `source_span.char_end`;
- koristi article fallback kada precizan span ne moze pouzdano da se nadje.

Status:

- assertion-a sa source spanom: `71218 / 74314`;
- pokrivenost: `95.8339%`;
- `source_span_not_found`: `3096`;
- `source_span_article_fallback`: `5086`.

## 7. Quality gate status

Quality gate report:

- `QUALITY_GATE_REPORT.md`

Phase3:

| Gate | Status |
| --- | --- |
| complete_files | PASS |
| canonical_discrete_values | PASS |
| object_normalized_empty_under_1pct | PASS |
| generic_institution_under_2pct | PASS |

Phase3 kljucne metrike:

| Metrika | Vrednost |
| --- | ---: |
| object_normalized_empty | 0.6809% |
| generic_institution_unresolved | 0.8626% |

Phase5:

| Gate | Status |
| --- | --- |
| complete_files | PASS |
| required_phase5_fields_present | PASS |
| validity_defaults_ok | PASS |
| legal_area_id_coverage_over_90pct | PASS |
| institution_id_coverage_over_20pct | PASS |

Phase5 kljucne metrike:

| Metrika | Vrednost |
| --- | ---: |
| legal_area_id_coverage | 92.1899% |
| institution_id_coverage | 20.9745% |
| territory_id_coverage | 18.8228% |
| role_id_coverage | 10.644% |
| procedure_id_coverage | 3.7813% |
| person_id_coverage | 5.2036% |
| sanction_type_id_coverage | 1.46% |

Zakljucak:

- quality gates za nastavak su zadovoljeni;
- korpus je dovoljno dobar za retrieval i rule engine;
- role/procedure/person/sanction dictionary coverage je jos slab i ostaje vazan izvor buduceg poboljsanja.

## 8. SQLite baza

Glavna skripta:

- `load_assertions_to_sqlite.py`

Baza:

- `legal_assertions.db`

Tabele i brojke:

| Tabela | Broj redova |
| --- | ---: |
| `documents` | 7011 |
| `assertions` | 74314 |
| `assertions_fts` | 74314 |
| `assertion_legal_areas` | 122704 |
| `assertion_institutions` | 19129 |
| `assertion_quality_flags` | 111822 |
| `conflict_type_registry` | 131 |
| `evaluation_cases` | 2526 |

Bitni indeksi:

- `idx_assertions_doc_id`
- `idx_assertions_assertion_id`
- `idx_assertions_norm_polarity`
- `idx_assertions_hierarchy`
- `idx_assertions_action_type`
- `idx_assertions_territory`
- `idx_assertions_procedure`
- `idx_assertions_valid_to`
- `idx_assertion_legal_areas_area`
- `idx_assertion_institutions_inst`
- FTS tabela: `assertions_fts`

Zasto SQLite:

- jednostavno lokalno pokretanje;
- nema Docker zavisnosti;
- baza je jedan `.db` fajl;
- dovoljno dobro za trenutni obim od oko 74k assertion-a;
- moze se kasnije migrirati na Postgres/pgvector ako bude potreban veci obim ili konkurentni pristup.

## 9. Retrieval sloj

Glavna skripta za evaluaciju:

- `evaluate_sqlite_retrieval.py`

Retrieval koristi kombinaciju:

- SQLite FTS teksta;
- `search_text`;
- subject/action/object/source_text;
- `document_context_text`;
- legal area;
- institution;
- territory;
- procedure;
- norm polarity;
- hierarchy;
- numeric overlap;
- source similarity;
- doc context prior.

Bitna novija dopuna:

- `source_text` se koristi kao fallback kada parser nije dobro izdvojio slotove;
- `document_context_text` pomaze da se kandidat iz pravog dokumenta/podoblasti podigne u rankingu;
- doc-context prior se koristi da prepozna dominantni postojeci akt kada vise assertion-a iz predloga upucuje na isti izvorni dokument.

Retrieval ne sme da zavisi od broja clana kao glavnog signala.

Broj clana moze biti pomocni signal samo u uskom test scenariju ili kod redakcijski izmenjenog postojeceg akta. Za realni use case, predlog potpuno novog zakona ima svoje clanove od 1 do N koji nemaju vezu sa clanovima postojecih propisa.

## 10. Applicability filter

Skripta:

- `applicability_filter.py`

Uloga:

- proverava da li se dve norme odnose na isti slucaj;
- poredi scope, institucije, teritoriju, postupak, vreme, conditions, exceptions, validity;
- odvaja stvarni potencijalni konflikt od slicnog ali neprimenljivog teksta.

Primeri koji ne treba da budu konflikt:

- isti tekst, ali druga teritorija;
- isti tekst, ali drugi postupak;
- opste pravilo i posebni izuzetak;
- norma koja vazi u drugom vremenu;
- norma kojoj je popunjen `valid_to` pre `as_of_date`.

Trenutni status:

- filter postoji i koristi se u rule pipeline-u;
- potrebno je dalje jacanje za special case reasoning, narocito kod uslova i izuzetaka.

## 11. Rule engine

Glavna skripta:

- `rule_engine.py`

Uloga:

- prima proposal assertion i existing assertion;
- analizira par;
- vraca `possible_conflict` ili no-conflict obrazlozenje;
- dodeljuje rule id, confidence, conflict type i slot diffs.

Glavne porodice pravila:

- promenjena definicija;
- obligation vs prohibition;
- permission vs prohibition;
- competence transfer;
- deadline conflict;
- sanction changed;
- condition removed;
- exception removed;
- material norm text changed;
- changed norm subject.

Bitne zastite od false positive nalaza:

- ne prijavljivati poseban slucaj kao konflikt ako je zapravo narrower condition;
- ne prijavljivati exception kao konflikt kada je posebni izuzetak;
- numeric guard za specijalne uslove;
- provera validnosti kroz `as_of_date`;
- democija slabih kandidata iz pogresnog dokumenta kroz provenance gate.

Najnovije dopune:

- raw article fallback za krace normativne clanove;
- raw fallback moze da pomogne kada assertion parser promasi direktnu normu;
- raw fallback ne sme automatski u final conflict bez konkretne pod-razlike;
- prepoznaju se pod-razlike tipa:
  - numeric delta;
  - negation delta;
  - named marker delta;
- ignorisu se lazne razlike koje nastaju samo zbog numeracije liste;
- ignorisu se slucajevi gde je jedan tekst samo podskup/skraceni prikaz drugog bez materijalne promene;
- strozi guard za `NORM_SUBJECT_CHANGED_001` kada je tekst gotovo isti i razlika deluje kao parser varijacija.

## 12. Decision policy

Skripta:

- `conflict_decision_policy.py`

Uloga:

- odredjuje da li rule-engine nalaz ide u:
  - `auto_final`;
  - `verify`;
  - `ignore`;
  - `no_conflict`.

Princip:

- visokopouzdana pravila i rank 1 kandidati mogu u `auto_final`;
- slabiji ili nejasni nalazi idu u `needs_verifier`;
- LLM verifier treba da se koristi kao drugi sloj, ne kao prvi retrieval/rule sloj.

Najvazniji statusi u finalnim izvestajima:

- `conflict`: sistem ga smatra finalnim konfliktom;
- `needs_verifier`: kandidat je dovoljno sumnjiv da ide na LLM/ljudsku proveru;
- `no_conflict`: pravila su odbacila nalaz;
- `verifier_error`: verifier nije uspeo da donese odluku zbog greske.

## 13. LLM verifier

Skripta:

- `llm_verifier.py`

Uloga:

- prima vec filtrirane kandidate iz rule pipeline-a;
- proverava da li je nalaz stvarni pravni konflikt;
- daje structured output;
- koristi se narocito za `needs_verifier`, ne za sve parove.

Ulazi:

- final report JSON ili evaluacioni skup;
- rule result;
- proposal assertion;
- existing assertion;
- evidence quote;
- source/provenance.

Izlazi:

- verifier task JSON/MD;
- verifier result JSON/MD;
- analiza verifier rezultata.

Status:

- infrastruktura postoji;
- treba je jace povezati sa realnim proposal testovima;
- potrebno je napraviti standardni verifier prompt za produkcioni report, sa obaveznim obrazlozenjem i citatima.

## 14. Test jednog predloga zakona

Glavna skripta:

- `run_single_proposal_test.py`

Uloga:

- prima jedan proposal `.txt`;
- koristi postojeci proposal JSON ili ga generise kroz API;
- dodaje document context;
- dodaje raw article fallback;
- radi retrieval iz SQLite baze;
- pokrece rule engine;
- primenjuje decision policy;
- pise JSON, Markdown report i verifier queue.

Tipican poziv bez regenerisanja assertion-a:

```powershell
python .\run_single_proposal_test.py `
  --proposal-txt "D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\000332k.txt" `
  --proposal-json "D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results\000332k.assertions.json" `
  --db ".\legal_assertions.db" `
  --out-dir "D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_newalgo" `
  --top-k 25 `
  --max-rule-rank 10 `
  --max-md-findings 220
```

Tipican poziv sa generisanjem proposal assertion-a:

```powershell
python .\run_single_proposal_test.py `
  --proposal-txt "D:\path\to\proposal.txt" `
  --generate `
  --db ".\legal_assertions.db" `
  --out-dir "D:\path\to\results"
```

Vazne opcije:

- `--top-k`: broj retrieval kandidata;
- `--max-rule-rank`: do kog ranka se pokrece rule engine;
- `--raw-article-fallback` / `--no-raw-article-fallback`;
- `--doc-context-prior` / `--no-doc-context-prior`;
- `--provenance-gate-auto-final` / `--no-provenance-gate-auto-final`;
- `--as-of-date`;
- `--verifier-json`;
- `--limit-assertions`.

## 15. Najnoviji full manual test

Test folder:

- `D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti`

Output:

- `D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_newalgo`

Napomena:

- `000084k` je preskocen jer nema pripremljen `results\000084k.assertions.json`.

Rezultat poslednjeg prolaza:

| Fajl | Proposal assertions | Final conflicts | Needs verifier |
| --- | ---: | ---: | ---: |
| `000215k` | 39 | 6 | 71 |
| `000218k` | 48 | 3 | 18 |
| `000332k` | 42 | 7 | 8 |
| `000505k` | 16 | 6 | 40 |
| `000517k` | 23 | 3 | 29 |

Bitni zakljucci:

- full test vise ne prijavljuje ocigledne false positive nalaze zbog same numeracije liste;
- skinuti su slucajevi gde je jedan tekst samo podskup/skracan prikaz drugog;
- `000332k` sada hvata i vise pod-konflikata u istom clanu;
- raw fallback je koristan za parser propuste;
- preostaje dedup/agregacija direct i raw nalaza;
- `needs_verifier` je i dalje visok kod `000215k`, `000505k`, `000517k`, sto znaci da precision finalnih nalaza napreduje, ali queue jos treba cistiti.

Primeri korisnih popravki iz poslednjeg testa:

- `000215k` clan 2 je uklonjen kao FP jer je razlika bila samo numeracija liste;
- `000215k` clan 6 je demotovan jer je proposal tekst ukljucivao siri kontekst, bez stvarne materijalne razlike;
- `000517k` clan 12 je demotovan jer je razlika bila parser varijacija subjekta;
- `000332k` clanovi 14, 15 i 17 ostaju detektovani kroz raw fallback zbog negacije, brojeva i named-marker razlika.

## 16. Evaluacioni skupovi

### Synthetic dataset

Folder:

- `synthetic_dataset_v2`

Status:

- ukupno slucajeva: `2400`;
- conflict: `1200`;
- no_conflict: `1200`;
- train/dev/test: `1677 / 360 / 363`.

Pozitivne mutation porodice:

- `permission_to_prohibition`;
- `prohibition_to_permission`;
- `obligation_to_prohibition`;
- `deadline_conflict`;
- `competence_transfer`;
- `exception_removed`;
- `condition_removed`;
- `definition_changed`;
- `sanction_changed`.

Negativne/adversarial porodice:

- `different_territory`;
- `different_procedure`;
- `different_institution`;
- `exception_added`;
- `condition_narrowed`;
- `expired_existing`.

### Conflict type taxonomy

Folder:

- `conflict_type_suite`

Status:

- conflict type registry: `131`;
- test primera: `126`;
- evaluation cases u SQLite: `2526`.

Napomena:

- korisnik ima dokument sa 127 tipova u 9 kategorija;
- trenutni registry ima 131 zapisa jer ukljucuje dodatne/legacy/generic tipove;
- treba uraditi canonical mapping da se konacno uskladi 127/9 taksonomija sa runtime rule ids.

## 17. Sta sistem trenutno radi dobro

1. Ima kompletan lokalni assertion korpus.
2. Ima SQLite bazu pogodnu za lokalni razvoj.
3. Ima FTS retrieval i metadata scoring.
4. Ima source text fallback kada slot parser omane.
5. Ima document context prior za prepoznavanje dominantnog izvornog akta.
6. Ima applicability sloj koji sprecava deo pogresnih konflikata.
7. Ima rule engine za najvaznije porodice konflikata.
8. Ima `needs_verifier` sloj, umesto da sve sumnjive stvari proglasi konfliktom.
9. Ima LLM verifier infrastrukturu.
10. Ima manual full/short konflikt testove.
11. Ima synthetic dataset za dev/test evaluaciju.
12. Ima source span za vecinu assertion-a.

## 18. Glavne poznate slabosti

### 18.1 Visok `needs_verifier` queue

Na full testu:

- `000215k`: 71;
- `000505k`: 40;
- `000517k`: 29.

To nije isto sto i false positive u finalnom reportu, ali je operativni problem:

- trosi LLM verifier;
- otezava ljudsku proveru;
- pokazuje da retrieval/rule sloj jos generise dosta slabih kandidata.

### 18.2 Duplikati direct/raw nalaza

Isti konflikt moze biti prijavljen:

- jednom kroz normalan proposal assertion;
- drugi put kroz raw article fallback.

Primer:

- `000332k` clan 9;
- `000215k` clan 17.

Potrebna je dedup/agregacija po:

- proposal article;
- existing assertion/doc/article;
- conflict type;
- normalized evidence signature;
- numeric/negation/named-marker delta.

### 18.3 Parser propusti u proposal assertion-ima

LLM assertion parser ponekad:

- preskoci kratku normu;
- pogresno sazetim subject-om napravi lazni `NORM_SUBJECT_CHANGED`;
- spoji vise recenica u jedan assertion;
- izgubi uslove/izuzetke iz slozenog clana.

Raw fallback to delimicno popravlja, ali nije idealan trajni model.

### 18.4 Role/procedure/person dictionary coverage

Coverage je jos nizak:

- role: `10.644%`;
- procedure: `3.7813%`;
- person: `5.2036%`;
- sanction type: `1.46%`.

To ogranicava applicability filter i objasnjenja.

### 18.5 Source span nije uvek precizan

Pokrivenost je dobra, ali deo spanova je article-level fallback.

Za finalni pravni report treba razlikovati:

- precise span;
- article fallback;
- missing span.

### 18.6 Conflict taxonomy nije do kraja spojena sa rule ids

Postoji conflict registry, ali treba napraviti potpun mapping:

- rule id -> conflict type id;
- conflict type id -> kategorija;
- conflict type -> primeri;
- conflict type -> verifier rubrika;
- conflict type -> report explanation template.

## 19. Preostali rad po prioritetu

### P0: Dedup/agregacija finalnih nalaza

Cilj:

- jedan stvarni konflikt treba da bude prikazan jednom;
- raw i direct evidence se mogu spojiti kao dodatni dokazi, ne kao odvojeni konflikti.

Implementacija:

- dodati `conflict_signature`;
- signature graditi od:
  - proposal doc/article;
  - existing doc/assertion/article;
  - rule/conflict type;
  - normalized changed slots;
  - numeric/negation/named-marker delta;
- spojiti direct/raw nalaze;
- zadrzati najjaci evidence i dodati alternative evidence.

Exit kriterijum:

- `000332k` clan 9 postaje jedan konflikt;
- `000215k` clan 17 postaje jedan konflikt;
- final report ne gubi nijedan stvarni konflikt.

### P0: Smanjenje `needs_verifier` queue-a

Cilj:

- smanjiti verifier queue bez gubitka finalnih konflikata.

Pravila za demociju:

- tekstualni podskup bez materijalne razlike;
- razlika samo u numeraciji liste;
- subject parser variation;
- candidate iz slabog dokumenta kada postoji dominantni doc prior;
- source similarity visoka, ali nema slot delta;
- raw article bez specific sub_findings.

Exit kriterijum:

- full manual test zadrzava iste finalne konflikte;
- `needs_verifier` se smanjuje bar 30-50% na `000215k`, `000505k`, `000517k`;
- nema regresije na short testovima.

### P0: Formalni gold set za 5 manual dokumenata

Cilj:

- prestati sa rucnim ad hoc poredjenjem;
- imati machine-readable gold label fajl.

Format:

```json
{
  "doc_id": "000332k",
  "expected_conflicts": [
    {
      "proposal_article": "14",
      "existing_doc_id": "9_000332",
      "existing_article": "9",
      "conflict_type": "permission_vs_prohibition",
      "description": "Zadruga moze/ne moze biti posrednik za isplatu licima koja nisu clanovi."
    }
  ]
}
```

Exit kriterijum:

- skripta automatski meri TP/FP/FN po fajlu;
- svaki buduci tuning ima objektivan score.

### P1: Bolji proposal assertion parser

Cilj:

- manje oslanjanja na raw fallback;
- bolje razdvajanje vise normi u istom clanu.

Pristup:

- chunk po clanu i stavu;
- LLM prompt koji trazi vise assertion-a po recenici ako ima vise normi;
- obavezni `conditions` i `exceptions`;
- obavezni `source_text` kao tacan podstring;
- lokalna validacija da je `source_text` zaista nadjen u proposal tekstu;
- fallback parser za modalne obrasce.

Exit kriterijum:

- short/full manual primeri ne zavise od raw fallback-a za osnovne kratke konfliktne norme;
- raw fallback ostaje samo safety net.

### P1: Potpun taxonomy mapping

Cilj:

- svaki nalaz ima standardizovan conflict type iz 127/9 taksonomije.

Implementacija:

- `rule_id_to_conflict_type.json`;
- mapping legacy/generic tipova;
- kategorije;
- report templates;
- verifier rubric po kategoriji.

Exit kriterijum:

- svaki final conflict ima:
  - `conflict_type_id`;
  - `conflict_category_id`;
  - human label;
  - explanation template.

### P1: LLM verifier za real proposal reports

Cilj:

- verifier da obradjuje `needs_verifier` iz `run_single_proposal_test.py`, ne samo synthetic/final pipeline.

Implementacija:

- standardni verifier input iz `needs_verifier_queue.json`;
- cache rezultata po stable key-u;
- batch mode;
- retry i timeout;
- final merge u report.

Exit kriterijum:

- za jedan full manual fajl dobija se report sa:
  - auto final conflicts;
  - verifier accepted conflicts;
  - verifier rejected candidates;
  - obrazlozenjem i citatima.

### P1: Evidence/report layer

Cilj:

- izvestaj koji pravnik moze da proveri brzo.

Report treba da prikaze:

- proposal citat;
- existing citat;
- izvorni fajl;
- clan/stav/tacka;
- source span kvalitet;
- konflikt tip;
- zasto je isti slucaj;
- zasto postoji kontradikcija;
- zasto nije samo izuzetak/poseban slucaj;
- confidence/routing;
- verifier status.

Exit kriterijum:

- finalni report je kratak, citljiv i auditabilan;
- JSON report ostaje potpun za masinsku obradu.

### P2: Dictionary coverage

Cilj:

- podici applicability kvalitet.

Prioriteti:

1. procedure dictionary;
2. role dictionary;
3. person/entity type dictionary;
4. sanction dictionary;
5. institution aliases;
6. legal area subdomains.

Exit kriterijum:

- procedure coverage znacajno iznad trenutnih `3.7813%`;
- role coverage znacajno iznad `10.644%`;
- manje `metadata_incomplete_relaxed` slucajeva u applicability rezultatu.

### P2: Versioning i update pipeline

Cilj:

- sistem da izdrzi buduce izmene propisa.

Potrebno:

- `valid_from`;
- `valid_to`;
- document version id;
- relation `replaces/amends`;
- ability to ignore expired norms by `as_of_date`;
- audit log ucitavanja novih propisa.

Exit kriterijum:

- ako se `valid_to` popuni, retrieval/rule engine ignorise normu za datume posle prestanka vazenja.

### P2: UI ili pregledni lokalni viewer

Cilj:

- brza rucna provera konflikata.

Minimum:

- lista nalaza;
- filter po statusu;
- proposal/existing citati jedan pored drugog;
- dugmad: accept, reject, needs more review;
- export gold labels.

## 20. Predlozeni redosled sledecih koraka

1. Napraviti gold label JSON za 5 manual full dokumenata.
2. Dodati evaluacionu skriptu za `results_newalgo` koja meri TP/FP/FN.
3. Implementirati dedup/agregaciju direct/raw nalaza.
4. Smanjiti `needs_verifier` queue kroz dodatne demotion guard-ove.
5. Povezati `needs_verifier_queue.json` sa `llm_verifier.py`.
6. Napraviti finalni report koji spaja auto + verifier nalaze.
7. Mapirati rule ids na 127/9 conflict taxonomy.
8. Poboljsati proposal assertion parser da manje zavisi od raw fallback-a.
9. Prosiriti dictionary coverage za procedure/role/person/sanction.
10. Uvesti update/versioning workflow za nove ili izmenjene propise.

## 21. Minimalni acceptance kriterijumi za sledecu iteraciju

Sledeca iteracija se smatra uspesnom ako:

- 5 manual full dokumenata imaju machine-readable gold labels;
- evaluaciona skripta daje TP/FP/FN;
- final conflict report nema direct/raw duplikate;
- `000332k` i dalje hvata sve poznate konflikte iz clana 17;
- `000215k` ne vraca numeraciju liste kao konflikt;
- `000517k` ne vraca parser-varijantu clana 12 kao konflikt;
- `needs_verifier` queue je smanjen bez pada recall-a na manual setu;
- `python -m py_compile` prolazi za glavne skripte.

## 22. Glavne skripte i njihova uloga

| Skripta | Uloga |
| --- | --- |
| `generate_assertions.py` | LLM extraction assertion-a iz source korpusa |
| `fix_existing_conditionals.py` | Lokalna popravka conditions/temporal |
| `migrate_assertion_schema.py` | Migracija na prosirenu assertion semu |
| `validate_assertions.py` | Validacija i corpus profiling |
| `phase2_quality_audit.py` | Dublji audit schema/discrete/generic/mojibake problema |
| `normalize_phase3.py` | Kanonizacija i normalizacija |
| `build_phase4_dictionaries.py` | Kandidati za recnike |
| `approve_phase4_dictionaries.py` | Approved dictionary sloj |
| `enrich_phase5.py` | Canonical ID enrichment |
| `repair_phase3_contextual_institutions.py` | Popravka generic institucija iz konteksta |
| `map_source_spans_phase6.py` | Source span/provenance |
| `build_phase8_retrieval_index.py` | JSONL retrieval indeks |
| `load_assertions_to_sqlite.py` | Ucitavanje u SQLite |
| `evaluate_sqlite_retrieval.py` | Retrieval evaluacija |
| `applicability_filter.py` | Same-case/applicability provera |
| `rule_engine.py` | Rule-based conflict detection |
| `conflict_decision_policy.py` | Auto final / verify / ignore routing |
| `llm_verifier.py` | LLM proverava sumnjive nalaze |
| `final_conflict_report.py` | Finalni report za evaluacione skupove |
| `run_single_proposal_test.py` | End-to-end test jednog predloga zakona |

## 23. Trenutna ocena stanja

Sistem je prosao najrizicniji prelaz iz "imamo assertion JSON-e" u "imamo radni local RAG/rule pipeline nad bazom".

Najvaznije sto sada postoji:

- kompletna assertion baza;
- lokalna SQLite baza;
- retrieval;
- applicability;
- rule engine;
- verifier queue;
- manual full testovi;
- synthetic dataset;
- source evidence;
- pocetni false-positive guard-ovi.

Najvaznije sto jos nedostaje za pouzdan proizvod:

- formalni gold set;
- automatska TP/FP/FN evaluacija realnih manual testova;
- dedup finalnih nalaza;
- smanjenje verifier queue-a;
- bolji proposal parser;
- potpun taxonomy mapping;
- produkcioni final report;
- UI ili pregledni review alat;
- versioning/update pipeline za buduce izmene propisa.

Zakljucak: trenutni sistem je dobar razvojni prototip sa stvarnom normativnom bazom i sve boljim FP kontrolama. Sledeca faza treba da bude manje "dodaj jos pravila naslepo", a vise "meri na gold setu, dedupliraj, smanjuj verifier queue i tek onda siri rule coverage".
