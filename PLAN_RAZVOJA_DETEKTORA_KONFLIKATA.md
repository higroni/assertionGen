# Plan razvoja detektora konflikata između predloga zakona i postojećih propisa

## Cilj

Cilj je sistem koji za predlog zakona pronalazi konflikte sa postojećim propisima uz visoku preciznost, sa ciljnom operativnom tačnošću preko 95% za nalaze koji se automatski označavaju kao `blocking` ili `warning`.

Važno: cilj od 95% ne treba meriti kao "LLM je pogodio sve". Treba ga meriti na nivou celog pipeline-a:

- visok recall u pronalaženju kandidata;
- visoka precision u konačnim nalazima;
- strogo odvajanje sigurnih konflikata od slučajeva za ekspertsku proveru;
- obavezno obrazloženje sa citatima i `slot_diffs`.

Praktična definicija uspeha:

- `precision >= 95%` za automatske `blocking` nalaze;
- `precision >= 90%` za `warning` nalaze;
- `recall >= 85%` za prioritetne/core tipove konflikata;
- svi ostali nalazi idu u `needs_expert_review`, ne u automatski konflikt.

## Osnovna arhitektura

Pipeline treba podeliti u 8 slojeva:

1. Ingest postojećih propisa i predloga zakona.
2. Normalizacija i segmentacija na članove, stavove, tačke.
3. Assertion extraction u stabilnu šemu.
4. Enrichment slotova: normativni polaritet, scope, rokovi, uslovi, izuzeci, reference, hijerarhija.
5. Indeksiranje i candidate retrieval.
6. Rule-based conflict detection.
7. LLM verifier samo za kandidate koji prođu pravila.
8. Evidence/report layer sa citatima, objašnjenjem i statusom nalaza.

LLM ne treba da bude glavni detektor. LLM treba da bude:

- ekstraktor strukture;
- pomoćni klasifikator za retke tipove;
- verifikator finalnih kandidata;
- generator obrazloženja.

Preciznost dolazi iz strukture, slotova, pravila, hijerarhije i evidencije.

## Stabilna assertion šema

Postojeća šema treba da ostane kompatibilna, ali za conflict engine kanonska polja treba da budu:

```json
{
  "id": "",
  "doc_id": "",
  "article_num": "",
  "subject": {},
  "action": {},
  "object": {},
  "conditions": [],
  "exceptions": [],
  "temporal": {
    "deadline_text": "",
    "deadline_days": null,
    "effective_date": ""
  },
  "scope": {
    "persons": [],
    "institutions": [],
    "territory": "",
    "time": "",
    "procedure": ""
  },
  "norm_polarity": "",
  "hierarchy_level": "",
  "legal_effect": {
    "creates": [],
    "modifies": [],
    "terminates": [],
    "defines": []
  },
  "references": {
    "internal": [],
    "external": []
  },
  "sanction": {
    "exists": false,
    "text": "",
    "amount": "",
    "type": ""
  },
  "source_text": "",
  "confidence": 0.0,
  "legal_areas": [],
  "source_path": ""
}
```

Kasnije treba dodati još jednu internu, ne nužno LLM-popunjenu, strukturu `normalized_slots`:

```json
{
  "actor": "",
  "actor_domain": "",
  "obligation_bearer": "",
  "right_holder": "",
  "action_lemma": "",
  "object_canonical": "",
  "object_domain": "",
  "amounts": [],
  "deadline": {
    "value": null,
    "unit": "",
    "days": null,
    "start_event": "",
    "end_event": "",
    "calendar_type": ""
  },
  "condition_logic": "none | cumulative | alternative | mixed",
  "source_rank": 0,
  "valid_from": "",
  "valid_to": ""
}
```

Ovo drugo može da puni parser/rule layer, ne mora model.

## Redosled daljih operacija

### Faza 1: Dovršiti korpus postojeće regulative

Trenutni batch treba završiti, zatim uraditi:

1. Retry missing fajlova.
2. Validaciju JSON šeme.
3. Lokalnu migraciju svih starih JSON-ova na novu šemu.
4. Statistiku pokrivenosti slotova po poglavlju.
5. Ručni audit uzorka od 200 assertion-a.

Obavezni quality checks:

- svi JSON fajlovi validni;
- svaki assertion ima `conditions`, `exceptions`, `scope`, `norm_polarity`, `hierarchy_level`, `legal_effect`, `references`, `sanction`;
- nema praznog `source_text`;
- nema assertion-a bez `doc_id`, `article_num`, `id`;
- procena kvaliteta ekstrakcije po tipu norme.

### Faza 2: Metadata sloj za propise

Treba napraviti `documents_index.jsonl` ili SQLite/Postgres tabelu:

```text
doc_id
title
document_type
hierarchy_level
source_rank
legal_area
subarea
publication
valid_from
valid_to
status
path_txt
path_assertions_json
```

Ovo je ključno za hijerarhijske konflikte. Model ne sme sam da nagađa da li je nešto zakon, uredba, pravilnik ili odluka ako se to može izvesti iz metapodataka.

Preporuka:

- prvo SQLite za brz razvoj;
- kasnije Postgres ako bude web aplikacija i više korisnika.

### Faza 3: Normalizacija slotova

Nakon ekstrakcije assertion-a, treba pustiti lokalne normalizatore:

- normalizacija modaliteta u `norm_polarity`;
- normalizacija rokova u dane;
- ekstrakcija iznosa i jedinica;
- ekstrakcija aktera i institucija;
- mapiranje sinonima institucija;
- kanonizacija pravnih oblasti;
- ekstrakcija referenci;
- detekcija "i/or" logike u uslovima;
- source rank iz `hierarchy_level`.

Tehnologije:

- Python;
- regex + `dateparser` ili sopstveni parser za srpske rokove;
- spaCy/Stanza samo ako stvarno pomaže za NER;
- custom dictionaries za institucije, pravne oblasti, tipove akata.

Ne bih se oslanjao na opšti NER za srpski kao jedini izvor. Pravne institucije i uloge treba rešiti domenskim rečnicima.

### Faza 4: Indeksi za candidate retrieval

Za svaki assertion treba napraviti više reprezentacija:

1. Dense embedding za semantičku sličnost.
2. BM25/full-text za tačne termine.
3. Structured filters po oblasti, hijerarhiji, norm_polarity, scope, instituciji.
4. Reference graph za upućivanja.

Preporučeni retrieval:

- Qdrant ili pgvector za embedding;
- SQLite FTS5, OpenSearch ili Tantivy/BM25 za full-text;
- Postgres za structured filters;
- opcionalno Neo4j/NetworkX za reference graph.

Za početak:

- Qdrant local + SQLite/Postgres je sasvim dovoljno.

Embedding modeli:

- `intfloat/multilingual-e5-large` kao jak baseline;
- `BAAI/bge-m3` za višejezični retrieval;
- ModernBERT/serbian/legal fine-tune kasnije, kada bude dovoljno parova.

Retrieval strategija:

1. Za draft assertion izvuci top 200 dense kandidata.
2. Izvuci top 200 BM25 kandidata.
3. Dodaj kandidate iz iste oblasti, istog objekta, istih referenci.
4. Spoji, deduplikuj, rerankuj.
5. Pravila se pokreću samo nad top 20-50 kandidata po assertion-u.

### Faza 5: Rule engine

Rule engine treba da radi nad slotovima, ne nad sirovim tekstom.

Svako pravilo treba da ima:

```yaml
rule_id: deadline_mismatch_v1
finding_type: deadline_mismatch
category: temporal
required_slots:
  - action
  - object
  - deadline.days
operators:
  - same_action_object
  - different_deadline
evidence_required:
  - draft_quote
  - corpus_quote
  - slot_diffs
fallback_mode: needs_expert_review
default_severity: high
```

Rezultat pravila:

```json
{
  "finding_type": "deadline_mismatch",
  "rule_id": "deadline_mismatch_v1",
  "status": "blocking | warning | needs_expert_review",
  "confidence": 0.0,
  "draft_assertion_id": "",
  "corpus_assertion_id": "",
  "slot_diffs": [],
  "draft_quote": "",
  "corpus_quote": "",
  "explanation": ""
}
```

Ključ za malo false positive nalaza:

- pravilo ne sme vratiti konflikt ako nedostaju ključni slotovi;
- ako su scope/conditions/exceptions različiti, status ide u `needs_expert_review`;
- ako je corpus nižeg ranga od drafta, hijerarhijsko pravilo mora proveriti relevantnost;
- ako je kandidat semantički sličan, ali normativni slotovi nisu uporedivi, nalaz se odbacuje.

### Faza 6: LLM verifier

LLM verifier dobija samo:

- draft assertion;
- corpus assertion;
- citate;
- slot_diffs koje je rule engine našao;
- listu dozvoljenih finding tipova.

Verifier ne sme da traži nove kandidate. Njegov zadatak je:

1. potvrdi konflikt;
2. odbaci false positive;
3. klasifikuj finding type;
4. napiši proverljivo obrazloženje;
5. označi šta nedostaje ako nije sigurno.

Output mora biti striktan JSON:

```json
{
  "verdict": "conflict | no_conflict | needs_expert_review",
  "finding_type": "",
  "confidence": 0.0,
  "reason": "",
  "critical_facts": [],
  "missing_information": []
}
```

Pragovi:

- `conflict` + confidence >= 0.90 -> automatski `blocking/warning`;
- 0.70-0.89 -> `needs_expert_review`;
- ispod 0.70 -> odbaci ili samo loguj.

## Mapiranje taksonomije 127 tipova

U postojećim dokumentima postoje dve srodne taksonomije:

- `CONFLICT_TYPES_SPECIFICATION.md`: 127 tipova kroz 8 kategorija;
- `MASTER_CONFLICT_TAXONOMY.md`: šira operativna taksonomija kroz više grupa i slotova.

Treba ih spojiti u jedan `conflict_type_registry.yaml`.

Svaki tip mora imati:

- `finding_type`;
- kategoriju;
- opis;
- default severity;
- potrebne slotove;
- rule family;
- primer pozitivnog slučaja;
- primer negativnog slučaja;
- status implementacije: `rule`, `llm_assisted`, `expert_only`;
- minimalni eval prag.

Prioritet implementacije:

1. Core rule-based tipovi.
2. LLM-assisted tipovi.
3. Expert-only tipovi sa trace-om.

Core tipovi za prvu verziju:

- permission vs prohibition;
- obligation vs discretion;
- deadline mismatch;
- effective date conflict;
- scope expanded/narrowed;
- condition added/removed/mismatch;
- exception added/removed;
- definition conflict;
- competence conflict;
- sanction amount/type mismatch;
- hierarchy/source rank conflict;
- reference stale/wrong/missing;
- procedure deadline/appeal conflict.

Ovo ne znači da ostalih 127 nisu podržani. Znači da ostali u prvoj verziji često završavaju kao `needs_expert_review` dok ne dobiju dovoljno primera.

## Kako napraviti test i training set bez pravih predloga zakona

Pošto nemaš pristup pravim predlozima, treba napraviti sintetičko-realni dataset iz postojećih propisa.

### 1. Mutation-based dataset

Uzmi postojeće assertion-e kao "corpus normu", pa generiši "draft normu" kontrolisanom mutacijom.

Primeri mutacija:

- promeni rok: 30 dana -> 15 dana;
- promeni modalitet: `dužan je` -> `može`;
- promeni zabranu u dozvolu;
- promeni instituciju: ministarstvo -> agencija;
- proširi scope: "pravna lica" -> "sva lica";
- suzi scope: "svi zaposleni" -> "zaposleni na neodređeno";
- dodaj uslov;
- ukloni uslov;
- dodaj izuzetak;
- ukloni izuzetak;
- promeni iznos kazne;
- promeni tip sankcije;
- promeni referencu na nepostojeći član;
- promeni hijerarhiju: pravilnik uvodi kaznu.

Za svaki mutation template znaš tačan label.

To daje supervised eval set bez realnih predloga.

### 2. Negative pairs dataset

Da smanjiš false positives, negativni primeri su jednako važni kao pozitivni.

Treba praviti:

- semantički slične, ali nekonfliktne parove;
- isti predmet, ali različit scope;
- ista radnja, ali drugi adresat;
- isti rok, ali drugi start event;
- opšte pravilo i lex specialis koji nije konflikt;
- dozvola pod uslovom vs zabrana bez istog scope-a;
- definicije sličnih, ali različitih termina.

Najopasniji false positive slučajevi:

- corpus norma ima izuzetak koji draft samo ponavlja;
- draft uređuje poseban slučaj;
- isti termin u drugoj oblasti;
- niži akt detaljnije uređuje bez protivurečnosti;
- vremenski različita važenja;
- različit organ, ali različita faza postupka.

### 3. Synthetic draft documents

Od mutiranih assertion-a treba rekonstruisati male "predloge propisa":

- 5-20 članova po dokumentu;
- mešavina konfliktnih i nekonfliktnih normi;
- interni konflikti u nacrtu;
- reference na postojeće propise;
- prelazne i završne odredbe;
- obrazloženje i tabela usklađenosti za proceduralne nalaze.

Ovo testira ceo pipeline, ne samo par assertion-a.

### 4. Human-reviewed gold set

Za 95% precision treba ipak napraviti mali ručno provereni gold set.

Predlog:

- 500 parova assertion-a za početak;
- 100 sintetičkih draft dokumenata;
- po 5-10 primera za svaki core conflict type;
- po 1-3 primera za long-tail tipove;
- najmanje 50% negativnih primera.

Svaki primer treba da ima:

```json
{
  "draft_text": "",
  "corpus_text": "",
  "expected_verdict": "conflict | no_conflict | needs_expert_review",
  "finding_type": "",
  "category": "",
  "severity": "",
  "required_slots": {},
  "slot_diffs": [],
  "explanation": "",
  "false_positive_traps": []
}
```

### 5. Training set vs evaluation set

Ne treba odmah trenirati veliki model. Prvo treba eval.

Podela:

- `train/dev`: za podešavanje pravila i promptova;
- `gold_eval`: zaključan set, ne dira se;
- `stress_eval`: teški slučajevi i edge cases;
- `regression_eval`: svi bugovi koji su jednom pronađeni.

Odnos:

- 60% train/dev;
- 20% gold_eval;
- 20% stress/regression.

Za LLM verifier može se kasnije praviti fine-tuning set, ali tek kad imamo stabilne label-e.

## Predlog tehnologija

### Storage

Početak:

- JSONL za assertion-e;
- SQLite za metadata i lokalne eksperimente;
- Qdrant za embedding indeks.

Produkcija:

- Postgres;
- pgvector ili Qdrant;
- OpenSearch ako full-text postane važan;
- S3/local object store za sirove dokumente.

### NLP i retrieval

- Python;
- Pydantic za šeme;
- `rapidfuzz` za fuzzy matching termina;
- Qdrant + `bge-m3` ili `multilingual-e5-large`;
- BM25 preko SQLite FTS5/OpenSearch;
- cross-encoder reranker kasnije.

### Rule engine

- YAML/JSON registry;
- Python operatori;
- Pydantic models;
- pytest za regression;
- svaki rule mora imati testove.

### LLM

- OpenAI model za extraction/verifier;
- strogi JSON output;
- temperature 0;
- retry + JSON repair;
- prompt verzionisanje.

Ne oslanjati se na LLM za determinističke stvari:

- rokovi;
- iznosi;
- reference;
- source rank;
- postojanje fajla/člana;
- validnost JSON-a.

## Evaluacija

Metrike:

- candidate recall@50;
- verifier precision;
- end-to-end precision;
- end-to-end recall;
- false positive rate po tipu;
- false negative rate po tipu;
- coverage po 127 tipova;
- procenat `needs_expert_review`;
- prosečan broj nalaza po dokumentu.

Ciljni pragovi:

```text
candidate_recall@50 >= 97%
blocking_precision >= 95%
warning_precision >= 90%
core_type_recall >= 85%
false_positive_rate <= 5% za blocking
json_validity = 100%
evidence_completeness >= 99%
```

Evidence completeness znači da svaki nalaz ima:

- draft citat;
- corpus citat;
- rule id;
- slot diffs;
- obrazloženje;
- confidence;
- status.

## Strategija za smanjenje false positives

Pravila:

1. Nema konflikta bez istog ili kompatibilnog scope-a.
2. Nema konflikta ako se conditions/exceptions ne preklapaju.
3. Nema konflikta ako je corpus norma van važenja.
4. Nema konflikta ako je corpus nižeg ranga i draft ga legitimno menja.
5. Nema konflikta ako je draft lex specialis i ne krši viši akt.
6. Nema automatskog konflikta bez citata obe strane.
7. Nema automatskog konflikta ako rule nema required slots.
8. LLM verifier mora moći da kaže `no_conflict`.

U praksi, bolje je imati više `needs_expert_review` nalaza nego false positive `blocking` nalaza.

## Redosled implementacije

### Sprint 1: Data foundation

- Završiti assertion generation.
- Retry missing.
- Validirati JSON.
- Napraviti metadata index.
- Napraviti JSONL export svih assertion-a.

### Sprint 2: Slot enrichment

- Normalizatori za rokove, iznose, reference, source rank.
- Rečnici institucija i pravnih oblasti.
- Validacija scope/conditions/exceptions.

### Sprint 3: Retrieval

- Qdrant embedding indeks.
- BM25 indeks.
- Hybrid retrieval.
- Candidate recall eval.

### Sprint 4: Rule engine v1

- Implementirati 15-25 core pravila.
- Napraviti `conflict_type_registry.yaml`.
- Svaki rule sa pozitivnim i negativnim testom.

### Sprint 5: Synthetic dataset generator

- Mutation templates po conflict type-u.
- Negative pair generator.
- Synthetic draft generator.
- Gold set format.

### Sprint 6: LLM verifier

- Strict JSON verifier.
- Evidence-grounded prompts.
- Abstention/needs_review politika.
- Regression eval.

### Sprint 7: UI/report

- Nalaz po nalaz;
- citati;
- slot diffs;
- filter po severity/tipu/statusu;
- export u Word/PDF.

### Sprint 8: Calibration

- Ručno pregledati 200-500 nalaza.
- Podesiti pragove.
- Dodati hard negative primere.
- Zaključati gold eval.

## Šta ne treba raditi prerano

- Ne trenirati model pre nego što imamo dobar eval.
- Ne gurati svih 127 tipova u automatski blocking režim.
- Ne koristiti samo embedding sličnost kao dokaz konflikta.
- Ne meriti uspeh samo brojem pronađenih konflikata.
- Ne ignorisati negative examples.
- Ne dozvoliti nalaze bez citata i slot diff-a.

## Kratka preporuka

Najbolji put ka preko 95% preciznosti je hibrid:

1. LLM ekstrakcija structured assertion-a.
2. Lokalna normalizacija slotova.
3. Hybrid retrieval.
4. Rule engine za core konflikte.
5. LLM verifier za smanjenje false positives.
6. Stroga eval disciplina sa synthetic + human-reviewed testovima.

Takav sistem neće pokušavati da "pogodi" konflikt direktno iz teksta. On će prvo dokazati da su dve norme uporedive, zatim dokazati gde se slotovi razlikuju, zatim dati citate, a tek onda tvrditi da postoji konflikt.
