# Publish plan: Hugging Face portfolio za AI consulting pozicioniranje

Datum: 2026-07-01

## 1. Cilj

Cilj nije samo "staviti kod na internet". Cilj je napraviti profesionalan javni portfolio artefakt koji pokazuje da umeš da:

- prepoznaš realan poslovno-pravni problem;
- dizajniraš AI sistem koji ne zavisi samo od jednog prompta;
- kombinuješ LLM, retrieval, rule engine, evaluaciju i human feedback;
- meriš kvalitet, false positives i rizike;
- razumeš kako se AI uvodi u kompanije na kontrolisan, proverljiv i odgovoran način.

Za CV i konsultantsko pozicioniranje, ovaj projekat treba predstaviti kao:

> Serbian Legal AI Conflict Detection System: retrieval + rules + human feedback platform for detecting potential conflicts between draft regulations and existing legal norms.

Naglasak treba da bude na **AI governance, domain-specific evaluation, human-in-the-loop workflow i smanjenju false positives**, ne samo na "napravio sam chatbot".

## 2. Šta realno treba objaviti

Na Hugging Face ima smisla objaviti tri stvari, redom:

1. **Dataset / benchmark**
2. **Demo Space**
3. **Mali specijalizovani model ili reranker**

Ne treba odmah objavljivati ceo lokalni sistem, celu bazu propisa, API ključeve, runtime baze, UI feedback bazu ili interne fajlove.

Najbolji profesionalni format je:

| Artefakt | Gde | Svrha |
| --- | --- | --- |
| `serbian-legal-conflict-benchmark` | Hugging Face Dataset | Pokazuje da razumeš evaluaciju, gold labels i false positives |
| `serbian-legal-conflict-demo` | Hugging Face Space | Interaktivni portfolio demo |
| `serbian-legal-conflict-reranker` | Hugging Face Model | Pokazuje ML/fine-tuning sposobnost |
| GitHub repo | GitHub | Kod, metodologija, reproducibility |
| Tehnički blog / case study | LinkedIn / Medium / GitHub Pages | Konsultantski narativ |

Hugging Face model cards, dataset cards i Spaces su posebno korisni za portfolio jer su javni, pregledni i standardizovani. Hugging Face dokumentuje da su model cards `README.md` fajlovi sa metapodacima za discoverability i reproducibility, dataset cards služe za odgovorno objašnjenje skupa podataka, a Spaces su namenjeni za hostovanje demo aplikacija i ML portfolija.

Reference:

- Hugging Face Model Cards: https://huggingface.co/docs/hub/en/model-cards
- Hugging Face Dataset Cards: https://huggingface.co/docs/hub/en/datasets-cards
- Hugging Face Spaces: https://huggingface.co/docs/hub/en/spaces

## 3. Najbolji model za ovaj projekat

Ne bih prvo pravio "veliki legal LLM". To bi bilo skupo, teško za evaluaciju i ne bi pokazalo dobru AI arhitekturu.

Najbolji model za prvi javni release je:

## Serbian Legal Conflict Candidate Reranker

Tip modela:

- ulaz: par tekstova;
- tekst A: član ili normativna tvrdnja iz predloga propisa;
- tekst B: kandidat iz postojećeg propisa;
- izlaz: skor ili labela:
  - `no_conflict`
  - `candidate`
  - `likely_conflict`
  - opcionalno `conflict_type`

Zašto baš ovo:

- direktno rešava usko grlo sistema: razlikovanje pravih konflikata od sličnih, ali nerelevantnih kandidata;
- ne pokušava da zameni rule engine;
- može da se trenira na relativno malom broju parova;
- može da poboljša ranking i smanji false positives;
- lako se objašnjava kompanijama: "model ne donosi konačnu pravnu odluku, nego pomaže da se kandidati bolje poređaju".

Preporučena arhitektura:

1. Retrieval nalazi širi skup kandidata.
2. Rule engine izračuna normativne razlike.
3. Reranker model sortira i filtrira kandidate.
4. LLM verifier objašnjava samo granične slučajeve.
5. Čovek potvrđuje nalaz u UI-u.

Time pokazuješ zrelu konsultantsku poruku: **LLM nije sistem; LLM je jedan kontrolisani sloj u sistemu**.

## 4. Koji osnovni model koristiti

Za srpski pravni tekst ima smisla krenuti od multilingual modela, ne od English-only modela.

Praktične opcije:

| Svrha | Preporuka |
| --- | --- |
| Embedding retrieval baseline | `intfloat/multilingual-e5-base` ili `BAAI/bge-m3` |
| Cross-encoder/reranker | `xlm-roberta-base` ili multilingual sentence-transformer reranker |
| Brzi CPU demo | manji multilingual MiniLM / e5-small model |
| Kasniji ozbiljniji model | BGE-M3 embeddings + XLM-R cross-encoder |

Za prvi javni model preporučujem:

> `xlm-roberta-base` fine-tuned kao pair classifier/reranker.

Razlog: XLM-R je stabilan multilingual izbor za srpski i druge jezike regiona. Dovoljno je poznat, ne deluje egzotično, a lako se objašnjava u model card-u.

Alternativa ako želiš više "retrieval engineering" priču:

> Sentence-transformers bi-encoder za `same_legal_issue` + poseban rule engine za konflikt.

Ali za promociju je cross-encoder/reranker ubedljiviji jer direktno rangira parove i bolje hvata suptilne razlike.

## 5. Šta dataset treba da sadrži

Dataset ne treba da bude "svi zakoni Srbije". To je pravno i reputaciono nepotrebno rizično za prvi release.

Prvi javni dataset treba da bude kontrolisan benchmark:

```json
{
  "id": "case_0001",
  "proposal_text": "Nadležni organ donosi odluku u roku od 15 dana.",
  "existing_text": "Nadležni organ donosi odluku u roku od 30 dana.",
  "label": "likely_conflict",
  "conflict_type": "deadline_conflict",
  "proposal_span": "15 dana",
  "existing_span": "30 dana",
  "rationale": "Isti postupak ima različit rok.",
  "source_type": "synthetic_mutation",
  "language": "sr-Latn",
  "gold_origin": "human_reviewed"
}
```

Minimalna polja:

- `id`
- `proposal_text`
- `existing_text`
- `label`
- `conflict_type`
- `rationale`
- `proposal_span`
- `existing_span`
- `source_type`
- `human_reviewed`
- `split`: `train/dev/test`

Label schema:

| Label | Značenje |
| --- | --- |
| `no_conflict` | sličan tekst, ali nema pravnog konflikta |
| `candidate` | mogući konflikt, treba provera |
| `likely_conflict` | konflikt prema gold anotaciji |

Conflict type primeri:

- `deadline_conflict`
- `competence_transfer`
- `changed_competent_institution`
- `permission_to_prohibition`
- `obligation_to_prohibition`
- `condition_removed`
- `exception_removed`
- `definition_changed`
- `sanction_changed`
- `territory_scope_conflict`
- `time_scope_conflict`
- `material_text_changed`

## 6. Koliko primera treba za prvu javnu verziju

Za v0 ne treba ogroman dataset. Treba dataset koji izgleda profesionalno i pošteno.

Preporuka:

| Verzija | Primeri | Svrha |
| --- | ---: | --- |
| v0.1 | 150-250 parova | Public benchmark + demo |
| v0.2 | 500-800 parova | Prvi ozbiljan reranker |
| v1.0 | 2.000+ parova | Model koji može da se ozbiljno poredi |

Za v0.1:

- 60% `no_conflict`
- 25% `likely_conflict`
- 15% `candidate`

Zašto više negativnih primera:

- cilj projekta je smanjenje false positives;
- u realnosti će većina sličnih normi ipak biti ne-konflikt;
- profesionalno deluje kada pokažeš da si dizajnirao dataset protiv lažnih pozitivnih nalaza.

## 7. Odakle uzeti podatke

Bezbedan redosled:

1. koristiti ručno pripremljene snippet-e iz realnih predloga;
2. koristiti sintetičke mutacije na kratkim segmentima;
3. koristiti samo ograničene citate potrebne za benchmark;
4. ne objavljivati celu lokalnu normativnu bazu;
5. ne objavljivati celu UI feedback bazu;
6. ne objavljivati API ključeve, logove, runtime `.db`, niti interne radne foldere.

Važno:

Pre objave dataset-a proveriti pravni status izvora. Iako su zakoni javno dostupni, to ne znači automatski da treba javno hostovati veliki repackaged corpus. Za portfolio je dovoljno objaviti **benchmark parove i sintetički generisane/mutirane kratke primere**, uz transparentno navođenje metodologije.

U dataset card-u napisati:

> This dataset is intended for research and demonstration of legal AI evaluation workflows. It is not a source of legal advice and should not be used as an authoritative legal database.

## 8. Demo Space

Demo Space treba da bude jednostavan, brz i profesionalan.

Ne treba objaviti punu lokalnu aplikaciju sa svim fajlovima. Treba napraviti "portfolio demo" verziju.

Funkcionalnosti:

1. textbox za tekst predloga;
2. dugme "Analyze";
3. prikaz 3-10 najrelevantnijih kandidata;
4. oznake:
   - red: likely conflict;
   - yellow: review candidate;
   - gray: no conflict / low priority;
5. objašnjenje:
   - conflict type;
   - proposal span;
   - existing span;
   - rationale;
6. disclaimer da nije pravni savet.

Preporuka za tehnologiju:

- Gradio Space za najbrži profesionalni demo;
- eventualno Docker Space ako treba SQLite indeks i više lokalnih fajlova;
- ne koristiti privatne API ključeve u javnom Space-u;
- ako se koristi OpenAI ili drugi API, ključ mora ići kroz Hugging Face Secrets, nikad u repo.

Prvi demo može raditi bez LLM-a:

- koristi mali ugrađeni demo corpus;
- koristi lokalni embedding/reranker ili čak unapred izračunate kandidate;
- pokazuje workflow i objašnjenja.

To je dovoljno za portfolio. Niko ne očekuje da javni besplatni demo hostuje celu bazu i industrijski kapacitet.

## 9. Kako napraviti model

### Faza A: dataset export

Napraviti skriptu:

```text
export_hf_conflict_dataset.py
```

Ulazi:

- `synthetic_proposals_v1/gold_labels.json`
- UI feedback iz `ui_analyses.db`
- ručno anotirani snippet batch-evi

Izlazi:

```text
hf_release/
  dataset/
    train.jsonl
    validation.jsonl
    test.jsonl
    README.md
```

### Faza B: baseline bez treniranja

Pre treniranja modela, obavezno objaviti baseline:

- BM25/FTS retrieval baseline;
- multilingual embedding cosine baseline;
- rule-only baseline;
- current hybrid baseline.

Metrike:

- precision@k
- recall@k
- candidate recall
- red precision
- false positive rate
- macro F1 po conflict type

Za konsultantski positioning je jako važno da pokažeš **pre i posle**, ne samo jedan broj.

### Faza C: treniranje rerankera

Format trening primera:

```text
[CLS] proposal_text [SEP] existing_text [SEP]
```

Label:

- classification: `no_conflict`, `candidate`, `likely_conflict`;
- ili regression score: `0.0`, `0.5`, `1.0`.

Preporuka za v0.1:

- classification model;
- `xlm-roberta-base`;
- 3 epohe;
- mali learning rate;
- class weights zbog imbalance-a;
- early stopping na validation macro F1.

Objaviti model kao:

```text
higroni/serbian-legal-conflict-reranker-v0
```

Model card mora jasno reći:

- ovo nije pravni savet;
- model je prototype/research;
- dataset je mali;
- najbolja upotreba je reranking kandidata, ne finalna odluka;
- finalna odluka mora imati rule/human review.

## 10. Predložena Hugging Face struktura

### Dataset repo

Naziv:

```text
higroni/serbian-legal-conflict-benchmark
```

Struktura:

```text
README.md
data/train.jsonl
data/validation.jsonl
data/test.jsonl
schemas/conflict_pair.schema.json
examples/example_cases.md
```

Dataset card treba da ima:

- Summary
- Supported Tasks
- Dataset Structure
- Label Definitions
- Annotation Process
- Data Sources
- Limitations
- Ethical / Legal Considerations
- Citation
- Contact

### Model repo

Naziv:

```text
higroni/serbian-legal-conflict-reranker
```

Struktura:

```text
README.md
config.json
model.safetensors
tokenizer.json
tokenizer_config.json
training_args.json
eval_results.json
```

### Space repo

Naziv:

```text
higroni/serbian-legal-conflict-demo
```

Struktura:

```text
README.md
app.py
requirements.txt
demo_cases.json
src/
  retrieval.py
  rules.py
  formatting.py
```

## 11. Profesionalni demo narativ

Demo ne treba predstaviti kao "AI pravnik".

Bolja poruka:

> A human-in-the-loop AI system for surfacing potential legal inconsistencies early in the drafting process.

Ili:

> A decision-support prototype showing how retrieval, deterministic rules, LLM verification and human feedback can be combined to reduce false positives in legal AI workflows.

Ovo direktno podržava konsultantski positioning:

- ne prodaješ magiju;
- prodaješ metodologiju;
- pokazuješ da umeš da uvedeš AI kontrolisano i merljivo.

## 12. Šta staviti na CV

Predlog CV bullet-a:

> Built a Serbian Legal AI conflict-detection prototype combining SQLite/FTS retrieval, structured legal assertions, deterministic rule engine, optional LLM verification and human feedback calibration. Designed a Hugging Face-ready benchmark and demo workflow for evaluating false positives and candidate recall in legal AI systems.

Kraća verzija:

> Developed a human-in-the-loop Legal AI system for detecting conflicts between draft laws and existing regulations, with retrieval, rule-based reasoning, LLM-assisted verification and evaluation dashboards.

Konsultantska verzija:

> Designed an end-to-end AI governance pattern for high-stakes document analysis: domain-specific extraction, retrieval, deterministic controls, LLM verification, feedback capture and measurable quality gates.

## 13. LinkedIn / portfolio naslov

Mogući naslovi:

1. **Building Reliable Legal AI: Beyond Prompting**
2. **How to Reduce False Positives in Legal AI Workflows**
3. **Human-in-the-loop Conflict Detection for Draft Regulations**
4. **A Serbian Legal AI Benchmark for Norm Conflict Detection**
5. **From Legal Texts to Verifiable AI Decisions**

Najbolji za konsultantsku promociju:

> Building Reliable Legal AI: Retrieval, Rules, LLM Verification and Human Feedback

## 14. Šta nikako ne objavljivati

Ne objavljivati:

- `.env`
- OpenAI API ključ;
- `ui_analyses.db`;
- `legal_assertions.db` ako nisi siguran za licencu i veličinu;
- kompletan `zakoni_assertgen` corpus;
- privatne korisničke anotacije ako sadrže komentare koji nisu za javnost;
- pune PDF-ove preuzete sa tuđih izvora bez provere uslova korišćenja;
- tvrdnju da sistem daje pravni savet;
- tvrdnju o 95% tačnosti dok nemaš dovoljno gold testa.

Umesto toga objaviti:

- benchmark subset;
- schema;
- methodology;
- demo cases;
- model weights ako su trenirani na dozvoljenom/bezbednom skupu;
- evaluation report;
- limitations.

## 15. Roadmap do javne objave

### Nedelja 1: dataset i metodologija

- završiti 20 novih anotiranih dokumenata;
- izvesti parove za `train/dev/test`;
- očistiti dataset od predugačkih citata;
- napisati dataset card;
- napraviti benchmark baseline.

Output:

```text
hf_release/dataset/*
```

### Nedelja 2: demo Space

- napraviti Gradio demo;
- ubaciti 5-10 demo slučajeva;
- prikazati conflict/candidate/no-conflict;
- dodati disclaimer;
- povezati na GitHub.

Output:

```text
higroni/serbian-legal-conflict-demo
```

### Nedelja 3: prvi reranker

- trenirati XLM-R pair classifier;
- porediti protiv baseline-a;
- napisati model card;
- objaviti model.

Output:

```text
higroni/serbian-legal-conflict-reranker-v0
```

### Nedelja 4: promocija

- napisati LinkedIn post;
- napisati tehnički case study;
- dodati projekat na CV;
- napraviti kratki demo video/gif;
- kontaktirati 5-10 potencijalnih korisnika/konsultanata.

## 16. Kako da izgleda "maksimalno profesionalno"

Profesionalnost ne dolazi iz velikih tvrdnji, nego iz discipline.

Obavezno imati:

- jasne disclaimere;
- reproducible split;
- evaluaciju po tipu konflikta;
- false positive analizu;
- model/dataset cards;
- changelog;
- limitations;
- human review workflow;
- primer gde sistem greši i kako se to meri;
- jasnu arhitekturu.

Izbegavati:

- "AI lawyer";
- "automatski proverava zakonitost";
- "95% tačnost" bez jakog testa;
- previše komplikovan demo;
- zavisnost od privatnog API ključa u javnom demo-u.

## 17. Predloženi javni README tagline

```text
Serbian Legal Conflict Detection is a research prototype for surfacing potential inconsistencies between draft legislation and existing legal norms. It combines retrieval, structured legal assertions, deterministic conflict rules, optional LLM verification and human feedback calibration, with a focus on reducing false positives in high-stakes AI workflows.
```

## 18. Moj preporučeni prvi javni release

Za prvi release ne bih objavio model odmah. Objavio bih:

1. Dataset/benchmark v0.1
2. Demo Space bez skupog LLM-a
3. Tehnički case study

Tek onda bih trenirao model.

Zašto:

- dataset + demo već izgledaju profesionalno;
- smanjuješ rizik da objaviš slab model;
- pokazuješ da razumeš evaluaciju;
- dobijaš priču za CV i LinkedIn odmah;
- model dolazi kao sledeći dokaz, ne kao osnova cele priče.

Najbolja prva javna rečenica:

> I built a Serbian legal AI benchmark and human-in-the-loop prototype for detecting potential norm conflicts in draft legislation, focusing on measurable false-positive reduction rather than black-box legal automation.

To je tačno, profesionalno i dobro pozicionirano za konsultantsku karijeru.
