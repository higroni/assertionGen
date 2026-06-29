# P0 scope progress

Datum: 2026-06-29

Ovaj dokument belezi sta je uradjeno u P0 fazi posle tehnickog opisa sistema.

## 1. Dedup/agregacija finalnih nalaza

Implementirano u:

- `run_single_proposal_test.py`

Dodato:

- `conflict_signature`;
- delta-based signature preko sub-findings;
- `dedup_status`;
- `duplicate_conflicts`;
- `duplicate_conflict` status za duplikate;
- kanonski nalaz zadrzava compact listu duplikata;
- Markdown report prikazuje samo kanonske finalne konflikte;
- JSON i dalje cuva duplikate kao audit trag.

Dedup pravilo spaja nalaze koji imaju isti:

- proposal article;
- existing doc;
- existing article;
- isti konkretni delta kada postoji sub-finding;
- fallback na rule/conflict type kada sub-finding ne postoji.

## 2. P0 exit kriterijumi za dedup

### `000332k` clan 9

Pre dedup:

- direct nalaz;
- raw article nalaz.

Posle dedup:

- jedan kanonski finalni konflikt;
- jedan `duplicate_conflict`.

Status: PASS.

### `000215k` clan 17

Pre dedup:

- direct deadline nalaz;
- raw article deadline nalaz.

Posle dedup:

- jedan kanonski finalni konflikt;
- jedan `duplicate_conflict`.

Status: PASS.

### Numeracija liste nije konflikt

Popravljeno:

- `numeric_values` ignorise list item markere tipa `1)`, `2)`, `3)`.

Primer:

- `000215k` clan 2 vise nije final conflict.

Status: PASS.

## 3. Full manual rerun status

Svi full primeri su rerunovani bez API regenerisanja, nad postojecim proposal assertion JSON-ovima.

Folder:

- `D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_newalgo`

| Fajl | Assertions | Final conflicts | Duplicate conflicts | Needs verifier |
| --- | ---: | ---: | ---: | ---: |
| `000084k` | 53 | 7 | 3 | 76 |
| `000215k` | 39 | 5 | 1 | 71 |
| `000218k` | 48 | 3 | 0 | 18 |
| `000262k` | 41 | 4 | 3 | 51 |
| `000332k` | 42 | 6 | 1 | 8 |
| `000505k` | 16 | 6 | 0 | 40 |
| `000517k` | 23 | 2 | 0 | 30 |

## 4. Manual gold evaluator

Dodato:

- `evaluate_manual_gold.py`
- `manual_gold_conflicts.json`
- `manual_gold_eval.json`
- `MANUAL_GOLD_EVAL.md`

`manual_gold_conflicts.json` je trenutno bootstrap seed iz aktuelnih dedupliranih reportova.

Vazno:

- trenutni gold nije pravno potvrdjen;
- svaki red ima `review_status: candidate_from_current_report`;
- dokumenti imaju `review_status: needs_human_review`;
- zato trenutni precision/recall 1.0 znaci samo da evaluator radi protiv bootstrap seed-a, ne da je model dostigao 100% tacnost.

Evaluator sada koristi multiset match:

- `proposal_article`;
- `existing_doc_id`;
- `existing_article`;
- `conflict_type` ili `rule_id`.

Time se ne gube slucajevi gde dva razlicita konflikta postoje za isti par clanova.

## 5. Trenutni manual gold eval

Komanda:

```powershell
python .\evaluate_manual_gold.py `
  --gold .\manual_gold_conflicts.json `
  --report-root "D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_newalgo" `
  --out-json .\manual_gold_eval.json `
  --out-md .\MANUAL_GOLD_EVAL.md
```

Rezultat protiv bootstrap seed-a:

| Metric | Value |
| --- | ---: |
| tp | 33 |
| fp | 0 |
| fn | 0 |
| precision | 1.0 |
| recall | 1.0 |

## 6. Sta jos nije zavrseno u P0

### Human review gold fajla

Potrebno je rucno pregledati:

- `manual_gold_conflicts.json`

Za svaki `candidate_from_current_report` treba postaviti:

- `review_status: confirmed`;
- ili ukloniti/oznaciti kao false positive;
- dopisati false negative ako sistem nesto propusta.

Tek posle toga `MANUAL_GOLD_EVAL.md` postaje stvarna metrika.

### Smanjenje `needs_verifier` queue-a

Dedup je smanjio finalne duplikate, ali `needs_verifier` je i dalje visok:

- `000084k`: 76;
- `000215k`: 71;
- `000262k`: 51;
- `000505k`: 40;
- `000517k`: 30.

Sledeci P0 rad:

- dedup i za verifier queue;
- democija raw/article kandidata bez specific sub-findings;
- strozi provenance gate za zavrsne odredbe koje matchuju drugi dokument;
- uklanjanje parser-varijanti i OCR/typo razlika iz queue-a;
- merenje queue reduction bez pada recall-a na potvrdjenom gold setu.

## 7. Verifikacija

Sintaksa proverena:

```powershell
python -m py_compile run_single_proposal_test.py evaluate_manual_gold.py
```

Status: PASS.
