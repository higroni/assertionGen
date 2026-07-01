# DATA PLAN: datasetovi za detektor konflikata propisa

Ovaj dokument opisuje kako od postojeceg projekta pravimo upotrebljive datasetove za razvoj, evaluaciju i kasnije eventualno objavljivanje modela/dataseta. Cilj nije samo imati mnogo JSON primera, nego napraviti kontrolisanu bazu primera koja meri i smanjuje false positives.

## 1. Cilj

Sistem treba da resi dva povezana zadatka:

1. **Substantive conflict detection**: da li odredba iz predloga propisa stvarno protivreci vazecoj normi.
2. **Conflict type classification**: kojoj kategoriji i tipu konflikta pripada nalaz, po registru od 131 tipa u 9 kategorija.

Za UI workflow treba razdvojiti:

- `red_conflict`: sistem sme da prikaze kao ozbiljan konflikt. Cilj precision >= 95%.
- `yellow_candidate`: kandidat za proveru. Cilj je visok recall, uz prihvatljivo vise false positives.
- `no_conflict`: slican ili povezan tekst, ali bez pravnog konflikta.
- `needs_human`: granicni slucaj, ne koristi se kao cist training label dok ga covek ne potvrdi.

## 2. Nivoi pouzdanosti podataka

Koristicemo vise nivoa labela, jer nisu svi primeri jednako pouzdani.

| Nivo | Naziv | Znacenje | Koriscenje |
|---|---|---|---|
| L0 | `manual_gold` | Rucno napravljeni i rucno potvrdjeni primeri | Zakljucani test/dev, nikad za overfit tuning |
| L1 | `reviewed_silver` | LLM/sinteticki primer, zatim potvrdjen kroz reviewer UI | Train/dev, deo moze u test ako je rucno pregledan |
| L2 | `llm_silver` | LLM generisan primer bez rucne potvrde | Train samo uz oprez, ne u finalni test |
| L3 | `weak_negative` | Automatski generisan negativan primer | Train za robustnost, ne za finalni test bez sampling provere |
| L4 | `candidate_unreviewed` | Sistem/LLM misli da je konflikt, covek nije pregledao | Samo backlog za review |

Pravilo: **finalni test set ne sme da sadrzi L2/L3 bez rucne provere**.

## 3. Izvori podataka koje vec imamo

### 3.1 Rucni gold pozitivni primeri

Postojeci fajlovi:

- `manual_gold_conflicts_all7.json`
- `manual_gold_conflicts.json`
- `manual_gold_review_import_audit.json`
- `gold_review_data.json`

Namena:

- koristiti kao najvazniji regresioni test;
- drzati mali, ali strogo kontrolisan;
- ne koristiti ga za masovno podesavanje pragova ako postoji rizik overfita.

### 3.2 Reviewed silver pozitivni primeri

Postojeci folder:

- `llm_positive_conflicts_v2_batch25/positive_conflict_pairs.jsonl`
- `llm_positive_conflicts_v2_batch25/silver_review.db`

Status:

- 500 primera;
- svi su obelezeni kao `confirmed` u SQLite reviewer bazi;
- ovo je prvi veliki `reviewed_silver_positive` set.

Namena:

- train set za verifier/ranker;
- dev set sampling;
- merenje recall-a po kategorijama i tipovima konflikata.

### 3.3 Novi LLM pozitivni primeri

Folder:

- `llm_positive_conflicts_v3_batch25/`

Parametri:

- cilj: 500 novih pozitivnih primera;
- batch size: 25;
- razlicit seed u odnosu na v2;
- isti schema kao v2.

Status:

- generisano i deduplikovano na 500 jedinstvenih primera;
- 491 primer iz glavnog run-a;
- 9 primera iz top-up batch-a;
- svi primeri su oznaceni kao `confirmed` u `llm_positive_conflicts_v3_batch25/silver_review.db`;
- merge report: `llm_positive_conflicts_v3_batch25/V3_TOPUP_MERGE_REPORT.md`.

Namena:

- prosiriti coverage;
- uraditi sampling review 50-100 primera;
- ako kvalitet ostane visok, ostatak moze biti `llm_silver`, a pregledani deo `reviewed_silver`.

### 3.4 Realni predlozi zakona bez konflikata

Izvor:

- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri`

Pretpostavka:

- stvarni predlozi koji su prosli institucionalnu proceduru mogu se koristiti kao pretezno `no_conflict`, ali ne kao savrsen gold bez provere.

Namena:

- easy negatives;
- realna distribucija duzine, stila i strukture;
- test performansi na dugim dokumentima.

Napomena:

- ovi dokumenti mogu sadrzati izmene postojecih zakona, pa se ne sme automatski tvrditi da su 100% bez konflikata;
- za finalni test treba uzeti samo rucno proverene segmente.

### 3.5 Vazeci propisi kao pseudo-predlozi bez konflikata

Izvor:

- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt`
- assertion baza `legal_assertions.db`

Ideja:

- vazeci propis, posmatran kao "predlog", uglavnom ne bi trebalo da bude u konfliktu sa samim sobom ili kompatibilnim delovima sistema;
- koristi se za no-conflict/paraphrase/near-match trening.

Rizik:

- ako u korpusu stvarno postoje neuskladjenosti, sistem bi mogao dobiti pogresan negativan label.

Mitigacija:

- koristiti kao `weak_negative`, ne kao gold;
- uzorkovati i rucno proveravati.

## 4. Tipovi datasetova koje pravimo

### 4.1 Positive conflict dataset

Sadrzaj:

- par `proposal_text` vs `existing_text`;
- label `conflict`;
- kategorija konflikta;
- tip konflikta;
- anchor na vazecu normu;
- `slot_diffs` koji objasnjavaju razliku.

Izvori:

- rucni gold;
- `llm_positive_conflicts_v2_batch25`;
- `llm_positive_conflicts_v3_batch25`;
- buduci dodatni batch-evi za retke tipove konflikata.

Ciljna kolicina za P1:

- minimum 1000 pozitivnih primera;
- minimum 20-30 primera po glavnoj kategoriji;
- za retke tipove minimum 3-5 primera, ako je pravno smisleno;
- za najcesce tipove 20+ primera.

### 4.2 Hard negative dataset

Ovo je kljucno za smanjenje false positives.

Hard negative znaci: tekstovi su slicni, tema je slicna, nekad je ista institucija ili ista uloga, ali **nema pravne protivrecnosti**.

Tipovi hard negativa:

1. Ista norma, drugacija formulacija, bez promene znacenja.
2. Poseban slucaj ili izuzetak koji ne ukida opste pravilo.
3. Razlicit personalni scope: npr. organizator putovanja nije isto sto i vlasnik privrednog lica.
4. Razlicit teritorijalni scope.
5. Razlicit vremenski scope koji se ne preklapa.
6. Razlicita procedura, ali kompatibilna.
7. Dopuna postojece norme, ne protivrecnost.
8. Uzi standard pored sireg standarda, ako nije zabranjen.
9. Ista institucija, ali drugo ovlascenje.
10. Isti clan/broj/referenca, ali drugo pitanje.

Izvori:

- automatsko generisanje iz vazecih propisa;
- realni predlozi zakona;
- LLM hard-negative generator na osnovu istih anchor-a kao pozitivni set;
- false positives iz UI feedback-a.

Implementacija:

- skripta `generate_llm_hard_negatives.py`;
- podrazumevani izvori su `llm_positive_conflicts_v2_batch25/positive_conflict_pairs.jsonl` i `llm_positive_conflicts_v3_batch25/positive_conflict_pairs.jsonl`;
- svaki red ima `label = no_conflict`, `negative_reason`, `why_it_is_hard` i referencu na stvarni `existing_anchor`.

Status:

- generisan je `llm_hard_negatives_v1_batch25/hard_negative_pairs.jsonl`;
- finalno sadrzi 500 jedinstvenih primera;
- 0 praznih tekstova;
- 0 redova sa `risk_notes` u finalnom output-u;
- svi primeri su oznaceni kao `confirmed` u reviewer bazi, sto za ovaj dataset znaci "ispravno nije konflikt";
- reviewer baza: `llm_hard_negatives_v1_batch25/hard_negative_review.db`;
- reviewer URL: `http://127.0.0.1:8793/`.

Ciljna kolicina za P1:

- minimum 1000 hard negativa;
- odnos positive:hard_negative oko 1:1;
- dodatno 500-1000 easy negativa iz realnih predloga i vazecih propisa.

### 4.3 Easy negative dataset

Easy negative su parovi koji ocigledno nisu konflikti:

- razlicite pravne oblasti;
- nepovezane institucije;
- razliciti predmeti regulisanja;
- opsti tekst bez normativne protivrecnosti.

Namena:

- bazicno treniranje klasifikatora;
- sanity check da model ne vidi konflikt svuda.

Oprez:

- easy negatives nisu dovoljni za precision >95%;
- ne smeju dominirati test setom jer daju lazno dobru metriku.

### 4.4 Real-document evaluation dataset

Ovo nije samo par recenica, nego ceo dokument predloga.

Sadrzaj:

- ulazni dokument;
- segmenti/clanovi;
- ocekivani nalazi;
- ocekivani no-conflict delovi;
- link ka report-u koji sistem generise.

Izvori:

- 7 rucno napravljenih konflikt test dokumenata;
- duzi realni predlozi zakona u koje korisnik ubacuje konflikte;
- realni predlozi bez ubacenih konflikata kao no-conflict evaluation.

Namena:

- merenje end-to-end sistema, ne samo pair classifier-a;
- merenje duplikata, ranking-a, grouping-a i UI nalaza.

## 5. Jedinstveni schema za sve parove

Svaki par treba normalizovati u JSONL red ovog oblika:

```json
{
  "case_id": "unique_id",
  "dataset_id": "legal_conflicts_v1",
  "source_kind": "manual_gold | reviewed_silver | llm_silver | weak_negative | hard_negative | ui_feedback",
  "label": "conflict | no_conflict | uncertain",
  "label_strength": "manual_gold | reviewed_silver | llm_silver | weak",
  "review_status": "confirmed | false_positive | uncertain | unreviewed | skip",
  "expected_category": "normative | temporal | procedural | hierarchical | definitional | scope | implementation | interpretive",
  "expected_conflict_type": "deadline_conflict",
  "legal_area": "",
  "proposal_text": "",
  "existing_text": "",
  "proposal_context": "",
  "existing_context": "",
  "slot_diffs": [
    {
      "slot": "deadline",
      "proposal": "2 dana",
      "existing": "30 dana",
      "reason": "Predlog menja rok koji vazeca norma propisuje."
    }
  ],
  "anchor": {
    "assertion_uid": "",
    "assertion_id": "",
    "doc_id": "",
    "article_num": "",
    "hierarchy_level": "",
    "source_path": ""
  },
  "negative_reason": "",
  "review": {
    "reviewer": "human | codex | llm",
    "verdict": "confirmed | false_positive | uncertain | skip",
    "note": "",
    "updated_at": ""
  },
  "split_group": {
    "doc_id": "",
    "anchor_assertion_uid": "",
    "source_document_id": ""
  }
}
```

Obavezna polja:

- `case_id`
- `label`
- `label_strength`
- `review_status`
- `proposal_text`
- `existing_text`
- `source_kind`

Za pozitivne konflikte dodatno obavezno:

- `expected_category`
- `expected_conflict_type`
- `slot_diffs`
- `anchor.assertion_uid` ili drugo stabilno anchor polje.

Za negativne primere dodatno obavezno:

- `negative_reason`, da znamo zasto nije konflikt.

## 6. Folder struktura

Predlog strukture:

```text
datasets/
  legal_conflicts_v1/
    raw/
      manual_gold/
      llm_positive_v2/
      llm_positive_v3/
      real_proposals/
      weak_negatives/
      hard_negatives/
      ui_feedback/
    interim/
      normalized_pairs.jsonl
      normalized_documents.jsonl
      validation_report.json
      validation_report.md
    reviewed/
      reviewed_positive_pairs.jsonl
      reviewed_negative_pairs.jsonl
      review_audit.json
    final/
      train.jsonl
      dev.jsonl
      test.jsonl
      locked_gold_test.jsonl
      document_eval.jsonl
      dataset_card.md
      manifest.json
```

Ovaj folder ne mora odmah u git ako je veliki. U git idu skripte, dokumentacija, mali sample i manifest; veliki dataset moze biti lokalno ili kasnije Hugging Face dataset.

## 7. Split pravila

Najvaznije pravilo: **ne splitovati nasumicno po redovima ako isti zakon/anchor ulazi u train i test**.

Split se radi po grupama:

- `anchor.assertion_uid`
- `anchor.doc_id`
- izvorni dokument predloga
- rucni test dokument

Pravila:

1. Isti `assertion_uid` ne sme biti i u train i u test.
2. Isti rucni dokument ne sme biti iseckan preko splitova.
3. Ako jedan LLM batch napravi varijacije oko istog anchor-a, sve idu u isti split.
4. `manual_gold` prioritetno ide u `locked_gold_test` i mali deo u `dev`.
5. `llm_silver` bez review-a ne ide u `test`.

Predlog splitova za P1:

| Split | Sadrzaj | Namena |
|---|---|---|
| `train` | 70-80% reviewed silver + weak/hard negatives | treniranje i podesavanje |
| `dev` | 10-15% rucno provereni/sampling provereni | pragovi, promptovi, ranking |
| `test` | 10-15% rucno provereni | finalna metrika |
| `locked_gold_test` | samo najpouzdaniji rucni gold | anti-overfit regresija |
| `document_eval` | celokupni predlozi/dokumenti | end-to-end evaluacija |

## 8. Review workflow

Za svaki novi set:

1. Generator napravi JSONL.
2. Reviewer UI ucita JSONL i upise ocene u SQLite `.db`.
3. Svaka ocena se snima odmah.
4. Export iz UI je samo prakticna kopija; SQLite review DB je source of truth.
5. Import skripta spaja JSONL + DB u `reviewed/*.jsonl`.

Review statusi:

- `confirmed`: primer se koristi kao pozitivan/negativan prema labelu;
- `false_positive`: ako je LLM tvrdio conflict, a nije, prebacuje se u hard negative;
- `uncertain`: ne koristi se za training, ide u human backlog;
- `skip`: izbacuje se iz finalnog dataseta.

Sampling strategija za velike LLM setove:

- ako je generator prethodno dokazano visokog kvaliteta, ne mora se rucno pregledati svih 500;
- minimum sampling: 10-20% po kategoriji;
- ako neka kategorija ima vise od 10% gresaka u sample-u, pregleda se cela kategorija.

## 9. Hard-negative generator

Treba napraviti novu skriptu:

```text
generate_llm_hard_negatives.py
```

Ulazi:

- pozitivni anchor-i iz `positive_conflict_pairs.jsonl`;
- registri institucija i rola;
- primeri false positive-a iz UI feedback-a;
- realni predlozi bez konflikata.

Izlaz:

- `hard_negative_pairs.jsonl`
- `hard_negative_pairs.review.json`
- `summary.json`

Prompt zadatak:

- za svaki anchor napravi proposal_text koji je slican i relevantan, ali ne protivreci existing_text-u;
- obavezno objasni `negative_reason`;
- obavezno navedi zasto bi naivan sistem mogao pogresno da ga flaguje.

Primer negativnog zapisa:

```json
{
  "label": "no_conflict",
  "source_kind": "llm_generated_hard_negative",
  "proposal_text": "Organizator putovanja je duzan da putniku dostavi potvrdu o uplati pre pocetka putovanja.",
  "existing_text": "Vlasnik privrednog drustva duzan je da cuva poslovnu dokumentaciju pet godina.",
  "negative_reason": "Tekstovi sadrze obavezu i privredni subjekt, ali uredjuju razlicite role i razlicite pravne situacije."
}
```

## 10. Automatski no-conflict set

Treba napraviti skriptu:

```text
generate_real_no_conflict_pairs.py
```

Izvori:

- realni predlozi iz procedure;
- vazeci propisi;
- postojece assertion-e iz SQLite baze.

Metode:

1. Easy negative: upariti odredbe iz udaljenih pravnih oblasti.
2. Near negative: vektorski pronaci slicne norme, pa zadrzati one gde pravila ne vide konflikt.
3. Same-law compatible: upariti clanove istog propisa koji se dopunjuju, ali se ne iskljucuju.
4. Real proposal candidate: pustiti sistem nad realnim predlogom i uzeti nalaze koje reviewer oznaci kao false positive.

Oznaka:

- automatski primeri dobijaju `label_strength = weak`;
- sampling review ih moze podici na `reviewed_silver`.

## 11. Validacija dataseta

Treba napraviti skriptu:

```text
validate_training_corpus.py
```

Provere:

1. Prazan `proposal_text` ili `existing_text`: 0 dozvoljeno.
2. Duplikati po `(proposal_text, existing_text)`: 0 u finalnom splitu.
3. Duplikati `case_id`: 0.
4. Mojibake znakovi: 0 u finalnom splitu.
5. Label vrednosti samo iz dozvoljenog skupa.
6. Category vrednosti samo iz 9 kategorija.
7. Conflict type vrednosti samo iz registra 131 tipa.
8. Za pozitivne primere `slot_diffs` ne sme biti prazan.
9. Za negativne primere `negative_reason` ne sme biti prazan.
10. Nema leakage-a istog `anchor.assertion_uid` preko train/dev/test.
11. Nema `llm_silver` unreviewed primera u finalnom testu.

Izlazi:

- `validation_report.json`
- `validation_report.md`
- lista problem redova za popravku.

Exit kriterijum za P1:

- 0 praznih tekstova;
- 0 duplih case_id;
- 0 duplikata u finalnim splitovima;
- 0 registry-invalid conflict types;
- test split sadrzi samo rucno potvrdjene ili sampling potvrdjene primere.

## 12. Metrike koje cemo meriti

Pair-level:

- precision za `conflict`;
- recall za `conflict`;
- F1;
- precision/recall po 9 kategorija;
- precision/recall po najcescim tipovima konflikata;
- confusion matrix conflict vs no_conflict;
- confusion matrix category/type.

Document-level:

- broj true conflicts po dokumentu;
- broj false positives po dokumentu;
- broj duplikata po stvarnom konfliktu;
- da li je svaki rucno ubaceni konflikt nadjen bar jednom;
- da li je pravi konflikt u top N kandidata.

UI-level:

- koliko nalaza je covek potvrdio;
- koliko je false positive;
- koliko je uncertain;
- prosecan broj nalaza po dokumentu;
- feedback po kategorijama.

Glavna poslovna metrika:

- `red_conflict_precision >= 95%`;
- `yellow_candidate_recall >= 95%` za vazne kategorije;
- duplikati po konfliktu minimalni, cilj < 1.3 nalaza po stvarnom konfliktu.

## 13. Kako se dataset koristi u razvoju sistema

### 13.1 Rule engine

Koriscenje:

- podesavanje pragova;
- provera novih pravila;
- merenje false positives na hard negatives.

Svaka promena rule_engine-a mora da pokrene:

```powershell
python .\evaluate_rule_pipeline.py --dataset datasets\legal_conflicts_v1\final\dev.jsonl
python .\evaluate_rule_pipeline.py --dataset datasets\legal_conflicts_v1\final\locked_gold_test.jsonl
```

### 13.2 Retriever

Koriscenje:

- proveriti da li relevantni existing anchor ulazi u top K;
- meriti recall@5, recall@10, recall@20;
- posebno meriti nove zakone gde broj clana predloga nema veze sa vazecim clanom.

### 13.3 LLM verifier

Koriscenje:

- LLM verifier se pusta samo nad kandidatima;
- dataset meri da li LLM smanjuje false positives bez gubitka stvarnih konflikata.

### 13.4 Eventualni model za Hugging Face

Moguci modeli:

1. Cross-encoder/reranker: ulaz `proposal_text + existing_text`, izlaz conflict score.
2. Multi-task classifier: binary conflict + category + type.
3. Lightweight verifier dataset bez treniranja modela: samo dataset + baseline notebook.

Najprofesionalnije za promociju:

- objaviti dataset card;
- objaviti baseline evaluator;
- objaviti mali model ili notebook koji reprodukuje metrike;
- jasno napisati da je deo podataka synthetic/reviewed silver.

## 14. Konkretni naredni koraci

### Korak 1: zavrsiti drugi positive set

Output:

- `llm_positive_conflicts_v3_batch25/positive_conflict_pairs.jsonl`
- `summary.json`
- `LLM_POSITIVE_CONFLICT_REPORT.md`
- `V3_TOPUP_MERGE_REPORT.md`

Ako finalna deduplikacija ostavi manje od 500 primera:

- napraviti top-up batch od 25;
- spojiti i ponovo deduplikovati.

Utility za ovaj korak:

```powershell
python .\merge_positive_topup.py --base-dir llm_positive_conflicts_v3_batch25 --topup-jsonl llm_positive_conflicts_v3_topup25\positive_conflict_pairs.jsonl --target-total 500
```

### Korak 2: reviewer za novi positive set

Pokrenuti:

```powershell
python .\silver_review_app.py --dataset llm_positive_conflicts_v3_batch25\positive_conflict_pairs.jsonl --db llm_positive_conflicts_v3_batch25\silver_review.db --port 8792
```

Review:

- prvo sampling 50-100 primera;
- ako je kvalitet isti kao prethodni set, oznaciti ostatak kao `confirmed` ili ostaviti kao `llm_silver` uz napomenu.

### Korak 3: napraviti hard-negative generator

Nova skripta:

```text
generate_llm_hard_negatives.py
```

Prvi cilj:

- 500 hard negativa;
- batch size 25;
- isti reviewer workflow.

### Korak 4: napraviti real no-conflict generator

Nova skripta:

```text
generate_real_no_conflict_pairs.py
```

Prvi cilj:

- 500 easy/medium negativa bez LLM-a;
- sampling review 50 primera.

Status 2026-07-01:

- skripta `generate_real_no_conflict_pairs.py` je implementirana;
- generisan je `real_no_conflicts_v1/real_no_conflict_pairs.jsonl`;
- generisano je tacno 500 `no_conflict` primera bez API/LLM poziva;
- svi redovi su bulk potvrdjeni kao `confirmed` nakon korisnicke kontrole kvaliteta;
- review baza je `real_no_conflicts_v1/real_no_conflict_review.db`;
- report je `real_no_conflicts_v1/REAL_NO_CONFLICT_REPORT.md`;
- sastav: 198 primera iz tekstualnih realnih predloga i 302 primera iz vazecih propisa kao pseudo-predloga;
- 15 PDF fajlova iz foldera predloga nije imalo tekstualni sloj i preskoceni su uz evidenciju u reportu;
- 8 duplikata je uklonjeno tokom generisanja;
- brza kontrola: nema praznih tekstova, nema nedostajucih anchor-a, nema duplicate text-pair hash-eva.

Distribucija:

| Kategorija | Broj |
|---|---:|
| definitional | 133 |
| temporal | 107 |
| normative | 104 |
| hierarchical | 91 |
| scope | 31 |
| procedural | 19 |
| implementation | 15 |

Ovi primeri su sada ukljuceni u trening/test split. `build_training_corpus.py` ih vidi kao opcioni izvor
`realneg_v1` i uzima ih kada imaju review verdict `confirmed`.

### Korak 5: konsolidacija dataseta

Nova skripta:

```text
build_training_corpus.py
```

Ulazi:

- manual gold;
- reviewed silver positives;
- llm silver positives;
- hard negatives;
- real no-conflict negatives;
- UI feedback false positives.

Izlazi:

- `datasets/legal_conflicts_v1/interim/normalized_pairs.jsonl`
- `datasets/legal_conflicts_v1/final/train.jsonl`
- `datasets/legal_conflicts_v1/final/dev.jsonl`
- `datasets/legal_conflicts_v1/final/test.jsonl`
- `datasets/legal_conflicts_v1/final/locked_gold_test.json`
- `datasets/legal_conflicts_v1/final/document_eval.json`
- `datasets/legal_conflicts_v1/final/manifest.json`

Status 2026-07-01:

- skripta `build_training_corpus.py` je implementirana;
- konsolidovan je dataset `datasets/legal_conflicts_v1`;
- ulazi: positive v2, positive v3, hard negatives v1 i rucni document-level gold;
- opcioni ulaz `realneg_v1` je dodat u builder i sada je ukljucen jer je potvrdjen;
- ukupno pair-level redova posle deduplikacije: 1989;
- izbaceno je 11 tacnih duplikata tekst-parova;
- rucni gold je kopiran kao locked document-level test, ne kao pair-level train materijal.

Konsolidovani split:

| Split | Redova | Konflikt | Nije konflikt |
|---|---:|---:|---:|
| train | 1432 | 712 | 720 |
| dev | 159 | 79 | 80 |
| test | 398 | 198 | 200 |

Ukupno:

- `conflict`: 989;
- `no_conflict`: 1000;
- unique docs: 961;
- unique anchors: 1390.

### Korak 6: dataset validation

Nova skripta:

```text
validate_training_corpus.py
```

Exit kriterijum:

- validacija prolazi bez kriticnih gresaka;
- report pokazuje balans pozitivnih/negativnih primera;
- nema split leakage-a.

Status 2026-07-01:

- skripta `validate_training_corpus.py` je implementirana;
- validacija za `datasets/legal_conflicts_v1` prolazi sa 0 kriticnih gresaka i 0 upozorenja;
- reporti su:
  - `datasets/legal_conflicts_v1/DATASET_BUILD_REPORT.md`;
  - `datasets/legal_conflicts_v1/dataset_build_report.json`;
  - `datasets/legal_conflicts_v1/VALIDATION_REPORT.md`;
  - `datasets/legal_conflicts_v1/validation_report.json`.

### Korak 7: evaluacija sistema

Pair-level baseline evaluator/trainer je dodat za `train/dev/test` fajlove. Postojeci
`evaluate_rule_pipeline.py` ostaje koristan za document-level pipeline, a novi pair-level baseline meri
da li pojedinacni par `proposal_text` / `existing_text` treba tretirati kao konflikt.

```powershell
python .\train_pair_baseline.py --train datasets\legal_conflicts_v1\final\train.jsonl --dev datasets\legal_conflicts_v1\final\dev.jsonl --out-dir outputs\pair_baseline_v1
python .\evaluate_pair_baseline.py --model outputs\pair_baseline_v1\tfidf_logreg.joblib --metadata outputs\pair_baseline_v1\tfidf_logreg.metadata.json --dataset datasets\legal_conflicts_v1\final\test.jsonl --threshold-name red
python .\evaluate_pair_baseline.py --model outputs\pair_baseline_v1\tfidf_logreg.joblib --metadata outputs\pair_baseline_v1\tfidf_logreg.metadata.json --dataset datasets\legal_conflicts_v1\final\test.jsonl --threshold-name candidate
```

Implementirano:

- `pair_sklearn_common.py`;
- `train_pair_baseline.py`;
- `evaluate_pair_baseline.py`;
- `train_pair_lsa_baseline.py`;
- `compare_pair_baselines.py`;
- `requirements.txt` sa `scikit-learn` i `joblib`.

Baseline:

- `scikit-learn` 1.9.0;
- `FeatureUnion(TfidfVectorizer word 1-2gram + char_wb 3-5gram)`;
- `LogisticRegression(class_weight="balanced")`;
- ulaz koristi tekst predloga, tekst vazece norme i opste numericke/modalne markere;
- ne koristi `source_dataset` ni `label_strength`, da ne nauci poreklo primera umesto pravne razlike.

Dev pragovi:

| Prag | Svrha | Precision | Recall | FP | FN |
|---|---|---:|---:|---:|---:|
| red | visoka preciznost | 0.9655 | 0.3544 | 1 | 51 |
| candidate | visok recall | 0.7170 | 0.9620 | 30 | 3 |

Test rezultati:

| Prag | Precision | Recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|
| red | 0.9574 | 0.4545 | 0.6164 | 4 | 108 |
| candidate | 0.7449 | 0.9141 | 0.8209 | 62 | 17 |
| f1 | 0.7510 | 0.9141 | 0.8246 | 60 | 17 |

Zakljucak:

- TF-IDF baseline je dobar kao transparentna donja referenca i vec postize ciljanu preciznost za crvene nalaze;
- samostalno nije dovoljan za visok recall uz precision 95%+;
- false positives uglavnom dolaze iz hard negativa koji su tekstualno veoma slicni stvarnim konfliktima;
- false negatives su cesto proceduralni, scope i hijerarhijski konflikti gde je razlika pravna, a ne samo tekstualna;
- zato je dodat i model koji koristi strukturisane slot razlike i deterministicke pravne feature-e.

LSA, slot i structured-fields baseline:

- dodat je `train_pair_lsa_baseline.py`;
- model je `TfidfVectorizer + TruncatedSVD + LogisticRegression`;
- ovo je lokalni latent semantic analysis embedding baseline, ne transformer;
- dodat je `TF-IDF + slot values` baseline u `outputs/pair_structured_baseline_v1`;
- dodat je `TF-IDF + structured legal fields` baseline u `outputs/pair_structured_fields_baseline_v1`;
- structured-fields model dodaje eksplicitne tokene za norm polarity, temporalne rokove/datume, sankcije, institucije/scope, role i tipove slot razlika;
- meta slotovi kao `source_similarity` i `document_scope` se preskacu, da ne bi doslo do provenance leakage-a;
- reporti su u `outputs/pair_lsa_baseline_v1`, `outputs/pair_structured_baseline_v1` i `outputs/pair_structured_fields_baseline_v1`;
- poredjenje je u `outputs/PAIR_BASELINE_COMPARISON.md`.

Test poredjenje:

| Model | Prag | Precision | Recall | F1 | FP | FN |
|---|---|---:|---:|---:|---:|---:|
| TF-IDF | red | 0.9574 | 0.4545 | 0.6164 | 4 | 108 |
| TF-IDF | candidate | 0.7449 | 0.9141 | 0.8209 | 62 | 17 |
| LSA | red | 0.9474 | 0.2727 | 0.4235 | 3 | 144 |
| LSA | candidate | 0.6073 | 0.9293 | 0.7345 | 119 | 14 |
| TF-IDF + slot values | red | 0.9560 | 0.7677 | 0.8515 | 7 | 46 |
| TF-IDF + slot values | candidate | 0.8411 | 0.9091 | 0.8738 | 34 | 18 |
| TF-IDF + structured fields | red | 0.9583 | 0.9293 | 0.9436 | 8 | 14 |
| TF-IDF + structured fields | candidate | 0.9317 | 0.9646 | 0.9479 | 14 | 7 |
| TF-IDF + structured fields | f1 | 0.9409 | 0.9646 | 0.9526 | 12 | 7 |

Zakljucak iz poredjenja:

- LSA kompresija gubi fine tekstualno-pravne razlike;
- TF-IDF ostaje bolji lokalni baseline;
- najkorisniji lokalni pomak dolazi od strukturisanih pravnih feature-a iznad samog teksta;
- `slot_diffs.reason` se ne koristi u feature tekstu da bi se izbegao label leakage;
- trenutni najbolji red rezim prelazi ciljanu precision granicu od 95% uz mnogo veci recall nego raniji baseline;
- sledeci semantic korak ne treba da bude LSA tuning, nego pravi sentence-transformer/ModernBERT reranker i analiza preostalih false negative / false positive primera.

## 15. P1 target sastav dataseta

Predlog minimalnog P1 dataseta:

| Tip | Kolicina | Status |
|---|---:|---|
| Manual gold positives | 7+ dokumenata / svi rucni konflikti | gold |
| Reviewed silver positives v2 | 500 | confirmed |
| Reviewed silver positives v3 | 500 generisano / 489 u konsolidovanom setu posle deduplikacije | confirmed |
| LLM hard negatives | 500 | confirmed |
| Real/automatic no-conflict | 500 | confirmed |
| UI false positives | svi dostupni | reviewed hard negative |
| Consolidated `legal_conflicts_v1` | 1989 pair-level redova + 7 locked gold dokumenata | built + validated |

Ukupno pair-level:

- trenutno 989 positive;
- trenutno 1000 reviewed negative;
- plus document-level eval.

## 16. P2 target sastav dataseta

Kada P1 workflow proradi:

- 3000-5000 parova ukupno;
- najmanje 1000 hard negativa;
- najmanje 20 realnih dugih dokumenata za document-level eval;
- ciljano dopuniti retke conflict type-ove;
- napraviti posebne testove za:
  - sankcije;
  - rokove;
  - institucije;
  - scope;
  - izuzetke/uslove;
  - hijerarhiju propisa.

## 17. Pravilo protiv overfita

Ne smemo optimizovati sistem samo na 7 rucnih dokumenata ili na sinteticne obrasce koje LLM ponavlja.

Zato:

- finalni test mora imati realne dokumente;
- hard negatives moraju biti jaki;
- split mora biti po anchor/document grupama;
- UI feedback mora kontinuirano ulaziti u dataset;
- svaki novi tip greske ide u regression set.

## 18. Kratka odluka

Nastavljamo ovim redom:

1. Analizirati preostale greske `tfidf_structured_fields_red`: 8 false positives i 14 false negatives.
2. DONE 2026-07-02: integrisan je structured-fields score u `run_single_proposal_test.py` kao dodatni lokalni verifier/ranker; score se cuva u JSON/MD reportu, UI prikazu i feedback snapshot-u.
3. DONE 2026-07-02: prvi manual gold test sa automatskom pair-model promocijom dao je recall 100%, ali neprihvatljiv FP skok (`tp=28 fp=133 fn=0`); zato je promocija iskljucena po defaultu dok se ne kalibrise document-level prag/policy.
4. Izmeriti document-level efekat pair model score-a bez automatske promocije na 7 rucnih/gold dokumenata i `synthetic_proposals_v1`.
5. Dodati pravi sentence-transformer/ModernBERT reranker kada bude smisleno povuci/hostovati model.
6. Ukljuciti UI false positives kao dodatne hard negative cim ih bude dovoljno.
7. Tek zatim raditi tuning retrieval/risk algoritma i LLM verifier-a.
8. Locked gold document-level test koristiti za regresiju, ne za agresivno podesavanje pragova.
9. Posle stabilne metrike razmatrati fine-tuning ili Hugging Face objavu.
