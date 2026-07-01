# Status sistema i plan narednih koraka

Datum: 2026-06-30

## 1. Kratak status

Sistem je sada u fazi funkcionalnog P0/P1 prototipa sa stvarnim end-to-end tokom:

1. postojeci propisi su pretvoreni u assertion korpus;
2. assertion-i su migrirani, normalizovani, enriched i ucitani u SQLite;
3. predlog zakona se unosi kroz UI kao paste/upload;
4. tekst se priprema i latinicizuje;
5. pokrece se retrieval + rule engine;
6. prikazuju se crveni konflikti, zuti kandidati i formalni nalazi;
7. opcioni LLM radi samo nad kandidatima;
8. sluzbenik daje feedback;
9. feedback se cuva u SQLite sa snapshotom nalaza;
10. evaluator meri kvalitet UI feedbacka.

Najnoviji feedback presek:

- feedback ukupno: `34`
- mapirano na report nalaze: `32`
- istorijski nemapirano: `2`
- confirmed: `31`
- false positive: `3`
- substantive feedback: `28`
- formal feedback: `6`
- red precision: `100.0%`
- yellow confirmation rate: `90.91%`
- formal confirmation rate: `100.0%`

LLM nalaz iz prakse:

- LLM je odbacio vise nalaza koje je covek potvrdio kao stvarne;
- zato je LLM ogranicen na `LLM analiza kandidata`;
- crveni auto/rule konflikti vise se ne salju LLM-u iz UI procesa.

## 2. Sta je uradjeno

### Normativna baza

- Obradjen ceo korpus vazecih propisa.
- Napravljeno `74314` assertion-a.
- SQLite baza `legal_assertions.db` sadrzi dokumente, assertion-e, FTS indeks, oblasti, institucije i conflict taxonomy.
- Uveden `assertion_uid` zbog duplih originalnih `assertion_id`.

### Kvalitet assertion-a

- Uvedeni `conditions`, `exceptions`, `scope`, `norm_polarity`, `hierarchy_level`, `temporal`, `sanction`, `validity`.
- Lokalno popravljeni uslovi i temporal bez API-ja.
- Normalizovane diskretne vrednosti.
- Uvedeni recnici za institucije, oblasti, role, procedure, teritorije i sankcije.
- Source span coverage je oko `95.83%`.

### Conflict pipeline

- Retrieval koristi SQLite FTS5 + metadata scoring.
- Rule engine pokriva glavne tipove konflikata.
- Broj clana nije glavni match signal.
- `source_text` je fallback u retrievalu.
- Kandidati se grupisu da se smanje duplikati.
- Highlight razlika radi i za tekstualne razlike i za rokove tipa `2 dana` vs `30 dana`.

### UI

- Lokalni server: `ui_app.py`
- Windows launcher: `startServer.bat`
- URL: `http://127.0.0.1:8787/`
- Upload/paste `.txt`, `.docx`, `.pdf`
- PDF upload radi za tekstualne PDF-ove uz `pypdf`; `.doc` se mora konvertovati u `.docx` ili `.txt`.
- UI analiza sada koristi `local_article_fallback` umesto obavezne LLM assertivizacije celog predloga.
- Opciono polje opisa analize.
- Checkbox `LLM analiza kandidata`, default off.
- Feedback dugmad: `Jeste`, `Nije`, `Proveriti`.
- Feedback cuva `finding_snapshot_json`.
- Dodat je mali feedback/policy dashboard u UI-u: ukupna potvrda, crveno/zuto/formalno i najvaznije zute grupe za buducu policy kalibraciju.

### Evaluacija

- `evaluate_ui_feedback.py` cita direktno iz SQLite UI baze.
- Generise `UI_FEEDBACK_EVAL.md` i `ui_feedback_eval.json`.
- Izvestaj sada ukljucuje i human/LLM matricu.
- `calibrate_policy_from_feedback.py` generise `POLICY_FEEDBACK_CALIBRATION.md` i `policy_feedback_calibration.json`.
- Trenutno ima `34` feedbacka, ali samo `10` sa novim snapshot formatom, pa je jos rano za automatsko menjanje crveno/zuto politike.
- Test na dugom PDF predlogu `688f6c026cbd` je posle promene zavrsio za oko `29s` umesto timeout-a od `900s`.
- Dodat je `prepare_annotation_snippets.py` za sečenje dugih `.txt/.docx/.pdf` predloga u kraće `.txt` isečke za ručno ubacivanje konflikata.

Primer:

```powershell
python .\prepare_annotation_snippets.py "D:\putanja\predlog.pdf" --out-dir annotation_snippets --articles-per-snippet 6 --max-snippet-chars 30000
```
- Dodat je `generate_weak_negative_pairs.py` za automatsko pravljenje `weak_no_conflict` / hard-negative parova iz važećih propisa i realnih predloga.

Primer:

```powershell
python .\generate_weak_negative_pairs.py --proposal-dir "D:\putanja\predlozi" --out-dir hf_weak_negatives --existing-doc-limit 50 --assertions-per-doc 4 --pairs-per-assertion 15 --overwrite
```

## 3. Sta jos nije zavrseno

Najvaznije rupe:

- premalo rucno anotiranih realnih primera;
- nema dovoljno sistematske pokrivenosti svih cesta conflict porodica;
- LLM verifier prompt/policy jos nije dovoljno kalibrisan;
- formal review treba prosiriti novim pravilima iz metodoloskog dokumenta;
- nema UI dashboarda za trendove po verziji algoritma;
- nema verzionisanja algoritma u svakoj analizi;
- nema automatskog predloga "kako izmeniti clan da se konflikt ukloni";
- nema batch importa pravih predloga iz Skupstine;
- nema confidence calibration tabele po tipu konflikta.

## 4. Da li vredi generisati jos oko 100 fajlova na osnovu 7 rucnih testova?

Da, vredi, ali samo ako se uradi kontrolisano. Ne bih pravio 100 potpuno slobodnih LLM fantazija, jer bi to brzo dovelo do laznog osecaja kvaliteta. Najbolji pristup je "real-text mutation".

Drugim recima:

1. uzeti stvarne clanove iz postojeceg korpusa ili stvarnih predloga;
2. LLM koristiti da napravi minimalne pravne izmene;
3. svaka izmena mora imati gold label;
4. svaka izmena mora imati opis konflikta i ocekivani matching target;
5. zatim proveriti kroz UI/evaluator;
6. covek pregleda sporne ili granicne slucajeve.

Ovo bi nam donelo:

- bolji recall tuning;
- bolju pokrivenost tipova konflikata;
- vise primera za LLM verifier prompt;
- vise primera za deduplikaciju;
- bolju metriku po tipu konflikta;
- sigurniji razvoj bez overfittinga na 7 fajlova.

Rizik:

- ako LLM generise previse ocigledne konflikte, sistem ce izgledati bolje nego u realnosti;
- ako se mutacije uvek prave istim stilom, overfitovacemo se na taj stil;
- ako nema negativnih/adversarial primera, precision ce delovati lazno visok.

Preporuka: da, generisati oko 100 fajlova, ali u tri sloja:

- 50 pozitivnih konflikt fajlova;
- 30 negativnih/adversarial fajlova koji izgledaju slicno, ali nisu konflikti;
- 20 mixed fajlova sa 1-3 konflikta i mnogo ispravnog teksta.

## 5. Koje tipove konflikata treba najpre pokriti

Cilj nije odmah pokriti svih 127/131 tipova jednako. Za prakticnu vrednost treba pokriti tipove koji verovatno nose 80+% korisnih nalaza:

1. promena nadlezne institucije;
2. transfer nadleznosti;
3. razlicit rok za istu obavezu/postupak;
4. zabrana vs dozvola;
5. obaveza vs zabrana;
6. promena subjekta/role;
7. promena materijalnog objekta norme;
8. izuzetak uklonjen ili dodat na pogresan nacin;
9. uslov uklonjen ili prosiren;
10. promena definicije pojma;
11. sankcija promenjena;
12. teritorijalni scope konflikt;
13. vremenski scope konflikt;
14. hijerarhijski konflikt: zakon vs ustav/zakonik/podzakonski akt;
15. pogresno referenciranje organa, postupka ili propisa.

Za svaki tip treba napraviti:

- 5-8 pozitivnih primera;
- 3-5 negativnih slicnih primera;
- bar jedan primer sa dugim surrounding tekstom;
- bar jedan primer gde je konflikt u istom clanu sa vise normi.

## 6. Kako napraviti dodatnih 100 fajlova

Predlozeni generator:

```text
seed_text + mutation_plan -> mutated_proposal + gold_labels
```

### Ulazi

- 7 rucnih konflikt testova;
- stvarni clanovi iz postojeceg korpusa;
- stvarni predlozi zakona iz Skupstine;
- conflict taxonomy;
- lista ciljnih mutation porodica.

### Izlazi

Za svaki fajl:

- `proposal_text`;
- `gold_labels`;
- `mutation_manifest`;
- `expected_conflicts`;
- `expected_false_positives`;
- `source_seed`;
- `changed_spans`.

Predlozeni format gold labela:

```json
{
  "case_id": "",
  "source_seed": "",
  "proposal_file": "",
  "mutations": [
    {
      "article": "7",
      "conflict_type": "deadline_conflict",
      "proposal_span": "2 dana",
      "existing_doc_id": "3_000230",
      "existing_article": "7",
      "existing_span": "30 dana",
      "expected_verdict": "conflict",
      "rationale": "Ista obaveza/postupak ima razlicit rok."
    }
  ]
}
```

### Kontrola kvaliteta

Za svaku generisanu mutaciju:

- automatski proveriti da je izmenjeni span stvarno prisutan;
- automatski proveriti da target existing assertion postoji u bazi;
- zabraniti mutacije koje menjaju previse teksta;
- ograniciti jednu mutaciju na jednu pravnu razliku kad je cilj atomic test;
- za mixed testove dozvoliti vise mutacija.

## 7. Da li koristiti prave predloge zakona sa sajta Skupstine?

Da, ali ne kao direktan gold konflikt skup.

Stranica Narodne skupstine `Zakoni u proceduri` objavljuje realne predloge sa kolonama `Naziv`, `Datum`, `Predlagac`, `Preuzmi`. Za mnoge postoje i `PDF` i `DOC` linkovi.

Referenca: https://www.parlament.gov.rs/akti/zakoni-u-proceduri/zakoni-u-proceduri.1037.html

Relevantnost:

- realni su po formi i jeziku;
- sadrze obrazlozenja, prelazne odredbe, duge clanove i realnu strukturu;
- dobri su za testiranje parsera, UI-a i formal review-a;
- dobri su kao seed tekst za simulaciju konflikata.

Ogranicenje:

- ti predlozi su vec prosli politicko-pravnu proceduru;
- verovatno ne sadrze mnogo ociglednih konflikata;
- nemamo pouzdan gold label da "nema konflikta";
- direktna LLM obrada dugih PDF-ova moze biti skupa.

Preporuka:

1. prvo skidati DOC fajlove gde postoje;
2. PDF koristiti samo kao fallback;
3. ne analizirati ceo predlog LLM-om ako nije neophodno;
4. lokalno segmentirati na clanove;
5. prvo pustiti retrieval/rule bez LLM-a;
6. LLM koristiti samo za kandidate ili za generisanje kontrolisanih mutacija;
7. za sinteticne konflikte izabrati 5-15 clanova po predlogu, ne ceo dokument.

## 8. Troskovi LLM-a

Najskuplje je:

- assertivizovati dugi PDF;
- slati veliki surrounding tekst verifieru;
- ponavljati LLM nad svim nalazima.

Jeftiniji model rada:

- DOC/DOCX/TXT parsing lokalno;
- local segmentation na clanove;
- LLM extraction samo po clanu ili grupi clanova;
- retrieval/rule lokalno;
- LLM verifier samo za kandidate;
- cache svakog LLM rezultata;
- za tuning koristiti short/mutated fajlove pre full fajlova.

Prakticna preporuka:

- za 100 dodatnih fajlova ne praviti 100 dugih predloga;
- napraviti 60 short fajlova, 25 medium fajlova, 15 full/mixed fajlova;
- LLM koristiti u generatoru i verifieru selektivno;
- svaku LLM generaciju sacuvati sa manifestom da ne mora da se ponavlja.

## 9. Predlozeni redosled narednih operacija

### Korak 1: Zakljucati UI feedback model

- dodati `algorithm_version`;
- dodati `prompt_version`;
- dodati `llm_model`;
- dodati `llm_enabled`;
- dodati `analysis_options_json`;
- cuvati ove vrednosti u svakoj analizi.

### Korak 2: Napraviti generator dodatnih testova

Nova skripta:

- `generate_mutated_proposals.py`

Ulazi:

- seed folder;
- mutation plan;
- target count;
- allowed conflict types.

Izlazi:

- `synthetic_proposals_v1/proposals/*.txt`
- `synthetic_proposals_v1/gold_labels.json`
- `synthetic_proposals_v1/MANIFEST.md`

### Korak 3: Napraviti importer za Skupstinu

Nova skripta:

- `fetch_parliament_proposals.py`

Funkcije:

- procita stranicu Skupstine;
- nadje DOC/PDF linkove;
- preuzme samo metadata + fajl po izboru;
- preferira DOC;
- sacuva source URL i datum preuzimanja;
- ne pokrece LLM automatski.

### Korak 4: Napraviti evaluator za synthetic proposals

Nova skripta:

- `evaluate_mutated_proposals.py`

Meri:

- recall po konflikt tipu;
- precision crvenih;
- candidate recall;
- false positives po tipu;
- LLM disagreement;
- highlight span accuracy.

### Korak 5: Kalibrisati policy

Na osnovu novih 100 fajlova:

- poostriti tipove koji prave FP;
- ojacati tipove sa FN;
- definisati koji tipovi smeju automatski u crveno;
- definisati koji tipovi uvek moraju ostati kandidati.

### Korak 6: UI dashboard

Dodati stranicu ili panel:

- broj analiza;
- broj feedbacka;
- precision crvenih;
- confirmation rate kandidata;
- LLM false negative count;
- FP po tipu;
- najgori rule_id;
- trend po verziji algoritma.

## 10. Moj savet

Najbolji naredni potez je kombinacija:

1. ne dirati sada previse rule engine na osnovu 7 fajlova;
2. napraviti generator za 100 kontrolisanih mutiranih predloga;
3. seedovati deo iz 7 rucnih fajlova, deo iz realnih predloga Skupstine, deo iz postojeceg korpusa;
4. pokriti 12-15 najcescih konflikt porodica;
5. praviti i negativne/adversarial primere;
6. pustiti batch evaluaciju;
7. tek onda podesavati threshold-e, rule policy i LLM prompt.

Ovo daje najbolji odnos cena/kvalitet: realan jezik + kontrolisan gold + dovoljno pokrivenosti da se ne overfitujemo na mali skup primera.

## 11. Dodatak: izvrseno posle plana

Implementirano je prvo kontrolisano prosirenje evaluacionog skupa:

- `generate_mutated_proposals.py`
- `synthetic_proposals_v1/proposals/*.txt`
- `synthetic_proposals_v1/gold_labels.json`
- `synthetic_proposals_v1/MANIFEST.md`
- `evaluate_mutated_proposals.py`

Skup trenutno ima:

- 100 proposal fajlova;
- 140 oznacenih mutacija;
- 90 ocekivanih konflikata;
- 50 negativnih/no-conflict kontrola;
- 22 mutation kategorije.

Prvi lokalni baseline bez API/LLM poziva:

- strict precision za crvene nalaze: 62.5%;
- strict recall za crvene nalaze: 16.67%;
- surfaced recall kroz crveno ili zuto: 64.44%;
- red false positive rate u odnosu na crvene: 37.5%;
- red false positive rate na no-conflict kontrolama: 4.0%.

Posle prve ciljane optimizacije generatora/evaluatora i sanction routing-a:

- strict precision za crvene nalaze: 62.5%;
- strict recall za crvene nalaze: 16.67%;
- surfaced recall kroz crveno ili zuto: 75.56%;
- definition_changed surfaced recall: 100%;
- sanction_changed surfaced recall: 100%;
- red false positive rate u odnosu na crvene: 37.5%;
- red false positive rate na no-conflict kontrolama: 4.0%.

Posle audita retrieval miss-eva i popravke sintetičkih mutacija:

- `generate_mutated_proposals.py` vise ne pravi genericke konflikt recenice za rokove i obaveza/zabrana polaritet;
- deadline mutacije se prave samo kad source tekst ima eksplicitan obrazac `u roku od N dana`;
- obligation/prohibition mutacije sada menjaju originalnu recenicu, umesto da generisu novu recenicu bez konteksta;
- condition/exception removed primeri zadrzavaju originalni clan i dodaju kontrolisanu spornu formulaciju.

Novi lokalni baseline bez API/LLM poziva:

- strict precision za crvene nalaze: 79.31%;
- strict recall za crvene nalaze: 25.56%;
- surfaced recall kroz crveno ili zuto: 86.67%;
- red false positive rate u odnosu na crvene: 20.69%;
- red false positive rate na no-conflict kontrolama: 4.0%;
- retrieval miss broj je pao sa 14 na 6.

Audit `analyze_retrieval_misses.py`:

- 6 preostalih retrieval miss-eva;
- 100% preostalih miss-eva postoji u FTS bazenu;
- 83.33% se nadje tek u siroj rerank listi;
- globalno sirenje na `top_k=300` nije dobar smer: evaluacija je skocila sa oko 24s na oko 559s, a surfaced recall je porastao samo sa 75.56% na 77.78%, uz veliki rast zutih/noise kandidata.

Zakljucak: ne uvoditi brute-force wide retrieval kao default. Sledeci retrieval tuning treba da bude selektivan i uslovljen jakim signalima, dok je glavni naredni rad kalibracija politike koja odlucuje sta iz zutog prelazi u crveno.

Tumacenje: sistem trenutno relativno oprezno stavlja nalaze u crveno, ali sve veci deo pravih konflikata dolazi bar do kandidata. To potvrdjuje da je trenutna arhitektura dobra za UI workflow: rule/retrieval sloj siri kandidatni skup, LLM analiza kandidata i covek zatim donose finalnu odluku. Sledeci tuning treba meriti odvojeno za `red auto-conflict` i za `surfaced candidate recall`.

Dodato je i `analyze_mutated_eval_failures.py`, koji promašaje deli na `retrieval_miss`, `outside_rule_window`, `rule_not_triggered`, `policy_left_yellow`, `strict_tp` i `red_false_positive`. Trenutno najveci preostali problem vise nije cist retrieval, nego policy kalibracija: veliki broj stvarnih konflikata sistem vec pronalazi, ali ih opravdano drzi kao zute kandidate dok ne postoji dovoljno anotiranih podataka da se bezbedno podignu u crveno.
