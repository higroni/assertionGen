# MVP and Hugging Face Publication Plan

Datum: 2026-07-02

## 1. Cilj

Ovaj dokument zakljucava sledeci pravac razvoja bez daljeg sirenja scope-a.

Imamo dva paralelna cilja:

1. **MVP kvalitet**: sistem mora dovoljno pouzdano da prikazuje stvarne konflikte i da ne zatrpava korisnika lazno pozitivnim nalazima.
2. **Javni profesionalni artefakt**: projekat treba upakovati kao ozbiljan AI/legal-tech benchmark + baseline model + public-safe pipeline, pogodan za Hugging Face, GitHub i CV/konsultantski portfolio.

Ne ciljamo odmah produkcionu tvrdnju "95%+ tacnost u svim pravnim oblastima". Ciljamo profesionalan, merljiv, iskren MVP/public benchmark koji pokazuje metodologiju, evaluaciju i dobar AI engineering.

## 2. Gde smo sada

Vec postoji dosta materijala za MVP/public artefakt:

- UI za unos predloga, upload fajlova, prikaz konflikata/kandidata/formalnih nalaza i feedback.
- Lokalna SQLite baza za analize i feedback.
- Baza assertion-a iz vazeceg korpusa.
- Retrieval + rule engine + pair model score-only + opcioni LLM verifier.
- Manual gold regresija na 7 dokumenata: trenutno `tp=28 fp=0 fn=0`.
- Rezim dokumenta:
  - `proposal`: puni formalni review;
  - `consolidated_test`: za vazece/preciscene akte kao no-conflict test, formalni review iskljucen.
- LLM/sinteticki pozitivni i negativni primeri, deo vec pregledan kroz reviewer UI.
- Public-safe pair dataset export je dodat kroz `export_public_dataset.py`.
- Prvi public-safe export ima 1.989 parova:
  - `conflict`: 989;
  - `no_conflict`: 1.000;
  - validation: 0 critical, 0 warning, 0 private path/secret hits, 0 mojibake rows.
- Prvi BERTic benchmark je uradjen:
  - text-only BERTic: test AUC 0.962, F1 prag 0.898;
  - evidence+context BERTic: test AUC 0.987, F1 prag 0.931;
  - structured TF-IDF baseline je i dalje jaci na ovom pair datasetu u F1 modu, sto znaci da BERT model treba pozicionirati kao evidence-aware reranker/verifier, ne kao raw text-only classifier.
- Prvi stacked score benchmark je uradjen:
  - structured TF-IDF + evidence BERTic;
  - najbolji dev-tuned F1/candidate stack: test precision 0.984, recall 0.944, F1 0.964, FP 3, FN 11;
  - red stack: test precision 0.979, recall 0.944, F1 0.961, FP 4, FN 11;
  - zakljucak: za MVP pipeline najbolji pravac je score-level stack, a za Hugging Face public asset BERTic evidence reranker ostaje profesionalni model artefakt.
- Planovi i dokumentacija:
  - `DATA_PLAN.MD`
  - `publish_plan.MD`
  - `TEHNICKI_OPIS_SISTEMA_END_TO_END.md`

Zakljucak: za **profesionalan demo/MVP artefakt** smo blizu. Za ozbiljan claim produkcione tacnosti na sirokom pravnom prostoru treba vise nezavisne validacije.

## 3. Sta postojece podatke jos ne cini dovoljnim datasetom

Podaci postoje, ali nisu jos profesionalno upakovani kao javni dataset/benchmark.

Problemi koje treba resiti:

- deo primera je document-level, deo pair-level;
- labeli imaju razlicite nivoe pouzdanosti: manual gold, reviewed silver, LLM silver, weak negative;
- lokalne putanje i interni nazivi ne smeju u javni dataset;
- nije sve u jednom schema formatu;
- nema zakljucanog train/dev/test splita za javni benchmark;
- treba jasno odvojiti:
  - substantive conflict detection;
  - formal review;
  - no-conflict document tests;
- public dataset ne sme da otkrije privatna pravila, promptove, ceo taxonomy ili kompletnu bazu propisa.

Dakle, ne pravimo dataset od nule. Radimo **normalizaciju, filtriranje i public-safe export** postojeceg materijala.

## 4. MVP quality target

MVP treba meriti odvojeno za sustinske konflikte i formalni review.

### 4.1 Sustinski konflikti

Minimalni MVP ciljevi:

| Metrika | MVP cilj | Napomena |
| --- | ---: | --- |
| Red conflict precision | >= 95% | Crveni nalaz sme da bude ozbiljan signal |
| Surfaced recall | >= 90% | Konflikt treba da bude bar u crvenim ili zutim nalazima |
| Red FP per 20-30 clanova | <= 1 | Da korisnik ne izgubi poverenje |
| Kandidati po dokumentu | cilj <= 10-15 | Ako je vise, potrebna je bolja filtracija/ranking |
| Explainability | 100% nalaza | Predlog, vazeci tekst, tip, razlog, skorovi |

### 4.2 Formalni review

Formalni review ne mesati sa sustinskim konfliktima.

Minimalni MVP ciljevi:

| Metrika | MVP cilj |
| --- | ---: |
| Formal findings imaju severity | 100% |
| Formal findings imaju metodoloski osnov | 100% |
| Formal review iskljuciv za `consolidated_test` | 100% |
| Formal feedback metrika posebno | da |

## 5. Minimalni dodatni eval set

Da ne potrosimo jos nedelju dana, cilj je mali ali koristan eval set.

### 5.1 Sta je dovoljno za MVP/public benchmark

Minimalno:

- 7 postojecih manual gold konflikt dokumenata;
- 20 realnih/no-conflict dokumenata:
  - vazece/preciscene akte;
  - realne predloge koji su prosli proceduru;
- 100-200 reviewed positive conflict pair-ova iz vec generisanih LLM primera;
- 200-400 reviewed/weak hard negative pair-ova.

Ovo nije dovoljno za jak produkcioni claim, ali jeste dovoljno za:

- public benchmark v0.1;
- baseline model;
- profesionalnu demonstraciju procesa;
- jasnu pricu o human-in-the-loop evaluaciji.

### 5.2 Koliko korisnickog vremena treba

Cilj je da korisnik ne radi masovnu anotaciju.

Korisnik treba samo:

- potvrditi sta sme javno;
- eventualno pregledati uzorak 20-50 primera;
- potvrditi naziv i positioning projekta.

Ostalo treba automatizovati:

- export;
- ciscenje lokalnih putanja;
- split;
- metrika;
- baseline trening;
- model card;
- dataset card.

## 6. Hugging Face/public artefakti

Ne objavljujemo ceo lokalni sistem. Objavljujemo public-safe edition.

### 6.1 Dataset

Predlog naziva:

`serbian-legal-conflict-pairs`

Sadrzaj:

| Polje | Opis |
| --- | --- |
| `pair_id` | stabilan ID |
| `proposal_text` | tekst predloga ili sinteticki predlog |
| `existing_text` | referentni tekst postojece norme |
| `label` | `conflict` / `no_conflict` |
| `conflict_family` | siri tip, ne pun interni taxonomy |
| `conflict_type_public` | javni grublji tip |
| `legal_area_public` | javna/gruba pravna oblast |
| `label_source` | `manual_gold`, `reviewed_silver`, `weak_negative` |
| `split` | `train`, `dev`, `test` |
| `notes_public` | kratko objasnjenje bez internog know-how |

Ne objavljujemo:

- lokalne putanje;
- ceo taxonomy od 131 tipa ako je asset;
- interne rule ID detalje ako ne zelimo;
- promptove;
- punu bazu propisa;
- UI feedback bazu.

### 6.2 Primarni public model: BERT cross-encoder

Predlog naziva:

`serbian-legal-conflict-pair-bertic-reranker`

Model:

- BERT-family cross-encoder, preporuceno `classla/bcms-bertic` za prvi prolaz;
- ulaz: `proposal_text` + `existing_text`;
- izlaz: verovatnoca `conflict`;
- pragovi:
  - `red`: visokoprecizni prag, cilj >= 95% precision;
  - `candidate`: visoko-recall prag, cilj >= 95% recall;
  - `f1`: balansirani benchmark prag.

Izbor base modela posle provere BalkanBench-a:

| Kandidat | Uloga u nasem planu | Razlog |
| --- | --- | --- |
| `classla/bcms-bertic` | default prvi trening | 110M, otvoren, jak na srpskom/BCMS, jeftiniji za trening |
| `permitt/galton-modernbertic-large` | drugi kvalitetni benchmark | najbolji BalkanBench-SR rezultat, 395M, 8K context, ali moze traziti HF prihvatanje uslova i jaci GPU |
| `permitt/galton-modernbertic-base` | opcija za brzinu/domain adaptation | 149M, 8K context, ali slabiji od BERTic-a na SuperGLUE-SR |
| `classla/xlm-r-bertic` | fallback/eksperiment | veci model, ali slabiji i nestabilniji na BalkanBench-SR od BERTic-a |
| `xlm-roberta-base` | samo genericki fallback | stabilan multilingual model, ali nije najbolji izbor kad imamo BCMS-specific modele |

Zasto BERT prvo:

- izgleda mnogo profesionalnije kao HF model asset;
- bolje hvata semantiku u parovima gde sama leksika nije dovoljna;
- prirodno je upakovati ga kao `transformers` model;
- moze da sluzi kao reranker/verifier iza retrieval + rule sloja;
- dovoljno je mali scope ako se radi samo pair-level, bez sirenja na ceo UI/rule engine.

Prakticna procena:

- 0.5 dana: dataset export i validacija;
- 0.5 dana: instalacija BERT dependency-ja i prvi trening;
- 0.5-1 dan: metrika, threshold tuning, error analiza;
- ukupno 2-3 radna dana ako nema GPU/dependency problema;
- 3-5 radnih dana ako moramo dodatno cistiti split leakage, tekstove ili trening okruzenje.

TF-IDF + Logistic Regression ostaje kao sanity baseline i brza kontrola. Ne treba ga prodavati kao glavni profesionalni HF asset, ali je koristan jer pokazuje da BERT stvarno dodaje vrednost u odnosu na jednostavan baseline.

### 6.3 Public demo/pipeline

Predlog naziva:

`assertiongen-public-demo`

Objaviti samo:

- minimalan pipeline;
- dataset loader;
- BERT pair scorer;
- TF-IDF sanity baseline scorer;
- eval script;
- par demo primera;
- model/dataset cards.

Ne objavljujemo:

- pun rule engine;
- kompletne heuristike;
- lokalnu bazu propisa;
- API kljuceve;
- interne promptove;
- kompletan UI feedback workflow ako otkriva previse.

## 7. Public/private granica

### 7.1 Javno

Javno sme da ide:

- apstrahovan dataset;
- BERT pair model;
- jednostavan sanity baseline za poredjenje;
- eval rezultati;
- metodologija;
- opis hybrid AI arhitekture;
- demo nad bezbednim primerima;
- ogranicenja i disclaimer.

### 7.2 Privatno

Privatno ostaje:

- cela baza vazecih propisa;
- full assertion corpus;
- pun rule engine i heuristike;
- promptovi koji nose know-how;
- kompletan taxonomy od 131 tipa ako je poslovna vrednost;
- UI feedback baza;
- lokalni pathovi i radni fajlovi;
- API konfiguracija.

## 8. Redosled rada

### Faza A: Zakljucavanje scope-a

Trajanje: 0.5 dana

Zadaci:

- potvrditi da MVP meri samo:
  - substantive conflicts;
  - formal review odvojeno;
  - no-conflict document behavior;
- dokumentovati public/private granicu;
- potvrditi nazive artefakata.

Exit kriterijum:

- ovaj dokument odobren;
- nema novih feature zahteva za MVP/HF release.

### Faza B: Dataset export v0.1

Trajanje: 0.5-1 dan

Zadaci:

- napraviti skriptu za export pair-level dataset-a;
- spojiti:
  - manual gold;
  - reviewed positive synthetic;
  - reviewed/weak hard negatives;
  - no-conflict document-derived pairs;
- ocistiti lokalne pathove;
- mapirati interne tipove na public conflict families;
- napraviti train/dev/test split.

Exit kriterijum:

- jedan `jsonl` ili HF dataset folder;
- schema validacija prolazi;
- nema lokalnih pathova ni privatnih promptova.

### Faza C: Baseline model

Trajanje: 0.5-1 dan

Zadaci:

- trenirati brz TF-IDF + Logistic Regression sanity baseline;
- izracunati precision/recall/F1/AUC;
- izracunati metrike po conflict family;
- sacuvati model artefakte;
- napraviti reproducible training script.

Exit kriterijum:

- model se trenira jednim komandnim pozivom;
- test metrika upisana u `eval_results.json`;
- model ima jasne pragove i ogranicenja.

### Faza D: BERT cross-encoder

Trajanje: 1-2 dana

Zadaci:

- instalirati opcioni BERT stack iz `requirements-bert.txt`;
- trenirati `classla/bcms-bertic` cross-encoder kroz `train_pair_bert.py`;
- tunovati `red`, `candidate` i `f1` pragove na dev splitu;
- evaluirati na test splitu;
- napraviti error audit po:
  - conflict family;
  - label source;
  - false positives;
  - false negatives;
- porediti BERT protiv TF-IDF sanity baseline-a.

Exit kriterijum:

- BERT model se trenira jednom komandom;
- test metrika je zapisana u `outputs/pair_bertic_v0_1/bert_eval_report.json`;
- postoji `PAIR_BERT_REPORT.md`;
- imamo jasnu odluku da li BERT v0.1 prelazi MVP/public prag.

### Faza E: Public packaging

Trajanje: 0.5 dana

Zadaci:

- napraviti `README.md`;
- napraviti `DATASET_CARD.md`;
- napraviti `MODEL_CARD.md`;
- napraviti minimalni notebook ili demo script;
- pripremiti public-safe GitHub/HF folder.

Exit kriterijum:

- artefakt moze da se objavi bez otkrivanja internog sistema;
- sve komande u README-u rade;
- nema tajni, lokalnih pathova, privatnih baza.

### Faza F: Optional HF Space

Trajanje: 0.5-1 dan

Zadaci:

- jednostavan demo:
  - korisnik unese dva teksta;
  - model da skor;
  - prikaze public explanation;
- bez cele baze propisa i bez internog rule engine-a.

Exit kriterijum:

- demo pokazuje kompetenciju, ali ne reverse-engineeruje sistem.

## 9. Definition of Done za public MVP

Public MVP je gotov kada postoji:

- `dataset/` sa public-safe datasetom;
- `model/` sa BERT pair modelom;
- `baseline/` sa TF-IDF sanity baseline-om;
- `eval_results.json`;
- `README.md`;
- `DATASET_CARD.md`;
- `MODEL_CARD.md`;
- jedna reproduktivna training komanda;
- jedna reproduktivna evaluation komanda;
- jasna napomena da je sistem research/prototype, nije pravni savet;
- GitHub repo bez tajni;
- opcionalno HF dataset/model/space linkovi.

## 10. Sta ne radimo sada

Da ne bismo potrosili jos nedelju dana, sada ne radimo:

- punu javnu verziju UI-ja;
- objavu celog rule engine-a;
- objavu cele baze propisa;
- masovnu novu rucnu anotaciju;
- claim produkcione tacnosti na celom pravnom sistemu;
- pokrivanje svih 131 tipova konflikata u public v0.1.
- vise BERT varijanti pre nego sto izmerimo prvi XLM-R rezultat.

## 11. Najkraci sledeci korak

Sledeci konkretan korak:

1. instalirati opcioni BERT stack:

   ```powershell
   python -m pip install -r requirements-bert.txt
   ```

2. potvrditi da export i dalje prolazi:

   ```powershell
   python export_public_dataset.py
   ```

3. pokrenuti prvi BERT trening:

   ```powershell
   python train_pair_bert.py --model-preset bertic --epochs 3 --train-batch-size 8 --eval-batch-size 16
   ```

4. proveriti automatski:
   - nema lokalnih pathova;
   - nema API kljuceva;
   - nema privatnih promptova;
   - label source i split postoje za svaki red;
5. uporediti BERT sa TF-IDF sanity baseline-om.

Procena: prvi BERT rezultat moze biti gotov za 1-2 radna dana od trenutka kada dependency-ji rade. Ako metrika bude blizu cilja, odmah se pakuje HF model card; ako ne bude, radi se samo ogranicen error audit bez sirenja scope-a.
