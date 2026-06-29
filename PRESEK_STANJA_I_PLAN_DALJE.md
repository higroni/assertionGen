# Presek stanja i plan daljeg razvoja

Datum preseka: 2026-06-28

## Cilj

Gradimo sistem za detekciju konflikata između predloga zakona i trenutno važećih propisa, sa ciljem da automatski označeni nalazi imaju vrlo visoku preciznost i malo false positive rezultata. Trenutna arhitektura se namerno gradi slojevito:

1. normativna assertion baza;
2. normalizacija i canonical ID-evi;
3. validity/provenance;
4. retrieval kandidata;
5. applicability filter;
6. rule engine;
7. LLM verifier;
8. finalni pravno proverljiv report.

Ključno pravilo ostaje: sistem prvo mora da utvrdi da li se dve norme odnose na isti slučaj, pa tek onda da proverava kontradikciju.

## Šta je urađeno

### 1. Generisanje assertion korpusa

Završen je batch nad celim source stablom.

- Source: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_txt`
- Osnovni JSON output: `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_assertgen`
- Broj source/output fajlova: `7053 / 7053`
- Broj assertion-a: `74314`
- Invalid JSON fajlova: `0`

Posebno veliki/problematični fajlovi su rešeni, uključujući wrapper pristup za veliki dokument.

### 2. Schema migration, normalizacija i enrichment

Izgrađeni su lokalni parseri i migracioni slojevi:

- `fix_existing_conditionals.py`
- `migrate_assertion_schema.py`
- `normalize_phase3.py`
- `build_phase4_dictionaries.py`
- `approve_phase4_dictionaries.py`
- `enrich_phase5.py`
- `repair_phase3_contextual_institutions.py`

Bitne dopune u assertion šemi:

- `conditions`
- `exceptions`
- `scope`
- `norm_polarity`
- `hierarchy_level`
- `document_metadata`
- `validity`
- `source_span`
- `normalized_slots`
- canonical ID polja za oblasti, institucije, teritorije, role, procedure i sankcije gde su dostupna.

### 3. Phase3/Phase5 quality gates

Quality gate report: `QUALITY_GATE_REPORT.md`

Phase3:

- `complete_files`: PASS
- `canonical_discrete_values`: PASS
- `object_normalized_empty_under_1pct`: PASS
- `generic_institution_under_2pct`: PASS

Ključne metrike:

- `object_normalized_empty`: `0.6809%`
- `generic_institution_unresolved`: `0.8626%`

Phase5:

- `complete_files`: PASS
- `required_phase5_fields_present`: PASS
- `validity_defaults_ok`: PASS
- `legal_area_id_coverage_over_90pct`: PASS
- `institution_id_coverage_over_20pct`: PASS

Ključne metrike:

- `legal_area_id_coverage`: `92.1899%`
- `institution_id_coverage`: `20.9745%`
- `territory_id_coverage`: `18.8228%`
- `role_id_coverage`: `10.644%`
- `procedure_id_coverage`: `3.7813%`

Zaključak: quality gates za nastavak su ispunjeni, ali role/procedure/person dictionary pokrivenost ostaje oblast za kasnije poboljšanje.

### 4. Source span provenance

Phase6 output:

- `D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase6`
- Skript: `map_source_spans_phase6.py`

Metrike:

- assertion-a sa source spanom: `71218 / 74314`
- pokrivenost: `95.8339%`
- `source_span_not_found`: `3096`
- `source_span_article_fallback`: `5086`

Zaključak: za većinu normi možemo prikazati proverljiv izvorni citat. Deo spanova je širi article-level fallback, što je prihvatljivo za retrieval i preliminarni report, ali finalni pravni report treba da označi takve citate kao širi dokazni opseg.

### 5. Retrieval snapshot

Phase8 indeks:

- `phase8_retrieval_index/assertions.jsonl`
- Skript: `build_phase8_retrieval_index.py`
- Broj zapisa: `74314`

Indeks sadrži:

- `search_text`
- tokenizovane pojmove
- metadata filtere
- conflict slots
- provenance
- quality flags

Hijerarhija je očišćena na kanonske vrednosti:

- `constitution`
- `law`
- `bylaw`
- `decision`
- `rulebook`

### 6. Conflict type taxonomy

Importovana je taksonomija iz GROOVE.AI.

Output folder:

- `conflict_type_suite`

Fajlovi:

- `conflict_type_registry.json`
- `conflict_type_eval_cases.jsonl`
- `conflict_type_openai_training.jsonl`
- `CONFLICT_TYPE_SUITE_IMPORT_REPORT.md`
- `BASELINE_EVAL_REPORT.md`

Stanje:

- registry tipova: `131`
- test primera: `126`
- nepokrivenih generičkih/legacy tipova: `5`

Baseline keyword klasifikator:

- exact conflict type accuracy: `11.11%`
- category accuracy: `45.24%`

Zaključak: baseline je namerno slab, ali sada imamo meru koju RAG/LLM verifier mora jasno da nadmaši.

### 7. Synthetic dataset

Napravljen je kontrolisani sintetički dataset iz našeg Phase6 korpusa.

Aktivni dataset:

- `synthetic_dataset_v2`

Stanje:

- ukupno slučajeva: `2400`
- conflict: `1200`
- no_conflict: `1200`
- train/dev/test: `1677 / 360 / 363`

Pozitivne mutation porodice:

- `permission_to_prohibition`
- `prohibition_to_permission`
- `obligation_to_prohibition`
- `deadline_conflict`
- `competence_transfer`
- `exception_removed`
- `condition_removed`
- `definition_changed`
- `sanction_changed`

Negativne/adversarial porodice:

- `different_territory`
- `different_procedure`
- `different_institution`
- `exception_added`
- `condition_narrowed`
- `expired_existing`

V2 dataset je popravljen tako da negativni `different_territory/procedure/institution` primeri nastaju samo kada postojeća norma stvarno ima taj slot. Time se izbegava nepravedan gold label protiv filtera.

### 8. SQLite baza

Po odluci da se ne koristi Docker/Postgres u ovoj fazi, assertion-i su učitani u lokalnu SQLite bazu.

Baza:

- `D:\POSAO\OllamaProjects\assertionGen\legal_assertions.db`

Loader:

- `load_assertions_to_sqlite.py`

Tabele i brojke:

- `documents`: `7011`
- `assertions`: `74314`
- `assertions_fts`: `74314`
- `assertion_legal_areas`: `122704`
- `assertion_institutions`: `19129`
- `conflict_type_registry`: `131`
- `evaluation_cases`: `2526`

Važna korekcija:

- otkriveno je `21` dupliranih originalnih `assertion_id`;
- uveden je interni `assertion_uid`;
- originalni `assertion_id` ostaje za prikaz, gold evaluaciju i povezivanje sa izvornim podacima.

SQLite koristi FTS5 full-text indeks, bez dodatnog servera i bez Dockera.

### 9. Retrieval evaluacija preko SQLite

Evaluator:

- `evaluate_sqlite_retrieval.py`

Dev rezultat:

- recall@1: `90.28%`
- recall@5: `96.67%`
- recall@10: `98.33%`
- recall@25: `99.17%`
- recall@50: `99.44%`
- MRR: `0.9281`

Test rezultat:

- recall@1: `93.11%`
- recall@5: `96.69%`
- recall@10: `97.8%`
- recall@25: `98.62%`
- recall@50: `99.17%`
- MRR: `0.9494`

Zaključak: lokalni SQLite FTS + metadata scoring već daje dovoljno visok retrieval recall za nastavak. Prag `retrieval recall >= 95%` je ispunjen za top-10 i veće.

### 10. Applicability filter

Filter:

- `applicability_filter.py`

Evaluator:

- `evaluate_applicability.py`

Bitna korekcija:

- `competence_transfer` ne sme biti odbačen samo zato što se razlikuje institucija;
- za competence norme razlika u instituciji ide u `uncertain`, ne automatski u hard block.

Dev rezultat:

- gold-pair accuracy: `98.89%`
- prosečno smanjenje top-25 kandidata: `63.49%`
- prosečan broj primenljivih kandidata: `9.13`

Test rezultat:

- gold-pair accuracy: `98.35%`
- prosečno smanjenje top-25 kandidata: `64.67%`
- prosečan broj primenljivih kandidata: `8.83`

Zaključak: applicability sloj je dovoljno dobar za prelazak na rule engine. On već značajno smanjuje broj kandidata pre skupe/verifikacione faze.

### 11. Rule engine i high-precision pipeline gate

Implementiran je prvi visokoprecizni rule engine i evaluator.

Fajlovi:

- `rule_engine.py`
- `evaluate_rule_engine.py`
- `evaluate_rule_pipeline.py`
- `run_regression_tests.py`

Trenutno pokrivena pravila:

- `POLARITY_PERMISSION_PROHIBITION_001`
- `POLARITY_OBLIGATION_PROHIBITION_001`
- `DEADLINE_CONFLICT_001`
- `COMPETENCE_TRANSFER_001`
- `EXCEPTION_REMOVED_001`
- `CONDITION_REMOVED_001`
- `DEFINITION_CHANGED_001`
- `SANCTION_CHANGED_001`

Gold-pair evaluacija, kada se poredi sintetički predlog direktno sa svojim gold postojećim assertion-om:

- dev precision: `100.0%`
- dev recall: `99.44%`
- test precision: `100.0%`
- test recall: `98.91%`

Pipeline evaluacija, kada sistem prvo radi SQLite retrieval pa tek onda rule engine nad kandidatima:

- dev precision: `98.82%`
- dev recall: `93.33%`
- dev specificity: `98.89%`
- dev gold rule recall: `98.33%`
- test precision: `99.43%`
- test recall: `95.63%`
- test specificity: `99.44%`
- test gold rule recall: `96.17%`

Aktivni reporti:

- `RULE_ENGINE_EVAL.dev.v2.md`
- `RULE_ENGINE_EVAL.test.v2.md`
- `RULE_PIPELINE_EVAL.dev.strict.v4.md`
- `RULE_PIPELINE_EVAL.test.strict.v4.md`
- `RULE_PIPELINE_EVAL.dev.strict.v5.md`
- `RULE_PIPELINE_EVAL.test.strict.v5.md`
- `SQLITE_PHASE6_SLOT_ENRICHMENT_REPORT.md`

Regression test:

- skript: `run_regression_tests.py`
- pokriva temporal parser i SQLite phase6 slot enrichment;
- trenutni rezultat: PASS.

Dodate su dve bitne zaštite:

- `evaluate_rule_pipeline.py` razlikuje automatski prihvaćene nalaze od kandidata za verifier;
- `rule_engine.py` sada parsira i rokove izražene rečima i jedinicama kao što su `osam dana`, `tri meseca`, `dve godine`, uz zaštitu od pogrešnog tumačenja kalendarskih godina.

Nakon toga je dodat i SQLite enrichment iz phase6 fajlova:

- skript: `enrich_sqlite_phase6_slots.py`;
- dodate kolone: `sanction_json`, `temporal_json`;
- ažurirano redova: `74314`;
- efekat: `sanction_changed` sada ima `100%` recall na dev i test splitu.

Poslednja dopuna u `applicability_filter.py` dodaje usko temporal-scope poređenje godina tipa `za 2017. godinu`. Efekat je uklanjanje lažnih konflikata između godišnjih/budžetskih normi za različite godine.

Auto-accept politika je namerno konzervativna: automatski se prihvataju samo nalazi sa kandidata ranga `1`. Ostali `possible_conflict` nalazi ostaju kao `verifier_candidates`.

Exit kriterijum za ovu fazu je ispunjen:

- automatski conflict nalazi su iznad ciljanog praga `>= 95%` precision na dev i test splitu;
- nejasni i slabije rangirani nalazi nisu izgubljeni, nego su sačuvani za LLM verifier;
- preostali recall dug je mali i uglavnom dolazi iz retrieval/applicability ivica, slabije rangiranih gold kandidata i nekoliko definition/exception/condition slučajeva.

### 12. LLM verifier scaffold

Napravljen je prvi `llm_verifier.py`.

Karakteristike:

- podrazumevano radi dry-run i samo priprema verifier taskove;
- API se poziva samo eksplicitno preko `--execute`;
- koristi postojeći `.env`/OpenAI API pattern iz `generate_assertions.py`;
- prima samo kandidate koje je rule engine označio kao `possible_conflict`, ali ih auto-gate nije prihvatio;
- čuva strogi JSON izlaz sa `verdict`, `conflict_type`, `confidence`, `matched_scope`, `slot_diffs`, `evidence` i `explanation`;
- pre slanja modelu lokalno popravlja mojibake u payload tekstu, bez izmene baze.

Dry-run obim:

- dev verifier candidates: `276`
- test verifier candidates: `260`

Smoke API test:

- fajlovi: `LLM_VERIFIER_RESULTS.dev.smoke.md`, `llm_verifier_results.dev.smoke.json`
- broj poziva: `3`
- parsabilan JSON: `3 / 3`
- expected candidate conflicts u uzorku: `0`
- verifier false positives u uzorku: `0`

Stratifikovani dev uzorak:

- fajlovi: `LLM_VERIFIER_RESULTS.dev.strat75.md`, `llm_verifier_results.dev.strat75.json`
- analiza: `LLM_VERIFIER_ANALYSIS.dev.strat75.md`, `llm_verifier_analysis.dev.strat75.json`
- uzorak: `75` verifier kandidata;
- expected candidate conflicts: `14`;
- raw LLM precision: `66.67%`;
- raw LLM recall: `57.14%`;
- raw LLM specificity: `93.44%`;
- raw uncertain rate: `8.0%`;
- final gate precision sa `min_applicability_score >= 0.7`: `100.0%`;
- final gate recall: `42.86%`;
- final gate specificity: `100.0%`.

Targeted auto-FP verifier test:

- dev fajlovi: `LLM_VERIFIER_RESULTS.dev.auto_fp.md`, `llm_verifier_results.dev.auto_fp.json`;
- test fajlovi: `LLM_VERIFIER_RESULTS.test.auto_fp.md`, `llm_verifier_results.test.auto_fp.json`;
- proverena su 4 preostala auto false positive slučaja iz rule pipeline-a;
- verifier je sva 4 odbio kao `no_conflict`;
- zaključak: high-risk auto nalazi, naročito `DEFINITION_CHANGED_001` i deo `DEADLINE_CONFLICT_001`, mogu ići kroz verifier pre finalnog conflict statusa.

High-risk auto verifier batch:

- dev fajlovi: `LLM_VERIFIER_ANALYSIS.dev.highrisk_auto.md`, `llm_verifier_results.dev.highrisk_auto.json`;
- test fajlovi: `LLM_VERIFIER_ANALYSIS.test.highrisk_auto.md`, `llm_verifier_results.test.highrisk_auto.json`;
- dev: `38` high-risk auto nalaza, raw/final precision `100.0%`, recall `9.68%`;
- test: `39` high-risk auto nalaza, raw/final precision `100.0%`, recall `11.43%`.

Zaključak iz high-risk batch-a:

- verifier odlično čuva precision;
- ali je previše konzervativan ako se svi `DEFINITION_CHANGED_001` i `DEADLINE_CONFLICT_001` auto nalazi šalju kroz njega;
- policy zato ne prebacuje sve high-risk auto nalaze na verifier, nego samo slabije-applicability slučajeve.

Zaključak: verifier sloj je tehnički spreman, ali raw LLM nije dovoljno precizan kao samostalan sudija. Mora da ostane iza deterministic gate-a: finalni `conflict` se prihvata samo ako LLM kaže `conflict`, nema blocking applicability razlika i applicability score prelazi prag.

### 13. Decision policy

Definisana je prva policy matrica za spajanje rule engine-a i LLM verifier-a.

Fajlovi:

- `conflict_decision_policy.py`
- `CONFLICT_DECISION_POLICY.md`

Politika:

- `DEFINITION_CHANGED_001` i `DEADLINE_CONFLICT_001` idu na verifier ako je `applicability.score < 0.65`;
- jasniji polarity, competence, exception, condition, definition, deadline i sanction rule nalazi mogu u `auto_final` ako su auto-prihvaćeni i imaju dovoljno jak applicability;
- posle verifier-a finalni automatski `conflict` traži `verdict=conflict`, bez blocking applicability razlika i `applicability.score >= 0.7`.

Razlog:

- raw verifier na stratifikovanom uzorku ima precision `66.67%`;
- deterministic final gate na istom uzorku ima precision `100.0%`;
- cilj sistema je visokoprecizni automatski sloj, dok se slabiji slučajevi šalju u `uncertain` ili ručnu proveru.

### 14. Finalni report layer i end-to-end provera

Implementiran je finalni report sloj koji spaja:

- SQLite retrieval;
- applicability filter;
- rule engine;
- decision policy;
- opcioni LLM verifier cache;
- source provenance iz Phase6;
- dokazne citate, slot diff i pravno čitljivo obrazloženje.

Fajlovi:

- `final_conflict_report.py`
- `final_conflict_report.dev.json`
- `FINAL_CONFLICT_REPORT.dev.md`
- `final_conflict_report.test.json`
- `FINAL_CONFLICT_REPORT.test.md`
- `analyze_final_report_failures.py`
- `FINAL_REPORT_FAILURE_AUDIT.dev.md`
- `FINAL_REPORT_FAILURE_AUDIT.test.md`
- `LLM_VERIFIER_QUEUE.dev.final_needs.md`
- `LLM_VERIFIER_QUEUE.test.final_needs.md`

Skript ne poziva API. Koristi samo postojeći verifier cache ako je prosleđen preko `--verifier-json`; kandidati bez verifier rezultata ostaju u statusu `needs_verifier`.

Dev rezultat:

- cases: `360`
- precision: `100.0%`
- recall: `89.44%`
- specificity: `100.0%`
- accuracy: `94.72%`
- needs verifier cases: `21`
- needs verifier findings: `198`

Test rezultat:

- cases: `363`
- precision: `100.0%`
- recall: `90.16%`
- specificity: `100.0%`
- accuracy: `95.04%`
- needs verifier cases: `41`
- needs verifier findings: `259`

Report sada prikazuje:

- source path, član, paragraf/stav gde postoji i source span;
- proposal i existing quote;
- rule id, conflict type i confidence;
- applicability score, matched/blocking/uncertain dimenzije;
- slot diff;
- verifier verdict kada postoji u cache-u.

Zaključak: visokoprecizni automatski sloj zadovoljava cilj `>95%` precision na dev i test splitu. Recall u finalnom reportu je namerno niži od rule pipeline recall-a jer se nepopunjeni verifier kandidati ne proglašavaju automatskim konfliktom. To je ispravno ponašanje za pravni proizvod: nejasni nalazi se ne gube, nego ostaju u `needs_verifier` redu.

Dodato je i ograničeno temporal-scope pravilo u `applicability_filter.py`: godine tipa `za 2017. godinu` i eksplicitni `scope.time` / `temporal.effective_date` porede se kao vremenski opseg. Time je uklonjen test false positive gde je sistem mešao budžetske norme za različite godine (`2017` naspram `2015`), bez pada ukupnog dev+test recall-a.

Failure audit:

- dev: `19` FN, `0` FP;
- test: `18` FN, `0` FP;
- najveći FN dug je `DEFINITION_CHANGED_001`, zatim `DEADLINE_CONFLICT_001`;
- deo FN slučajeva dolazi iz ranijih verifier/gate odbijanja;
- deo dolazi iz toga što top-5 rule window ne proizvodi gold finding.

Precizan `needs_verifier` queue:

- dev: `198` taskova, `0` gold candidate conflict;
- test: `259` taskova, `3` gold candidate conflict.

Zaključak za sledeću fazu: slepo API popunjavanje celog `needs_verifier` reda neće mnogo podići recall, jer je većina tih kandidata negativna. Prvo treba uraditi FN/gold audit i razdvojiti stvarne promašaje od slabih sintetičkih labela, posebno kod `definition_changed`.

## Poznate rupe i rizici

### 1. Source span nije potpun

Oko `4.1661%` assertion-a nema source span. Deo normi je parafraziran/spojen tako da se ne može pošteno mapirati na tačan tekst.

Plan:

- koristiti ih za retrieval;
- u finalnom reportu preferirati norme sa preciznim spanom;
- za `source_span_article_fallback` jasno označiti da je dokazni opseg širi.

### 2. Role/procedure/person dictionary pokrivenost je niska

Naročito:

- `role_id_coverage`: `10.644%`
- `procedure_id_coverage`: `3.7813%`
- `person_id_coverage`: `5.2036%`

Plan:

- ne blokirati razvoj rule engine-a zbog toga;
- ali pre produkcije dodati drugi dictionary review pass za role/procedure/person;
- posebno raditi na proceduralnim konfliktima jer oni zavise od procedure slotova.

### 3. Synthetic dataset nije zamena za realne predloge zakona

Dataset je odličan za merenje pipeline-a, ali sintetičke mutacije su kontrolisane i čistije od realnih predloga.

Plan:

- koristiti synthetic dataset za regression testing;
- kasnije dodati ručno anotirane realistične predloge ili simulirane predloge celih članova;
- uvesti adversarial slučajeve koji liče na konflikt, ali nisu konflikt.

### 4. SQLite je dobar za razvoj, ali ne mora biti finalna produkciona baza

SQLite je sada pravi izbor: lokalno, brzo, bez servisa. Za više korisnika, paralelni API i vektorsku pretragu, kasnije će verovatno trebati PostgreSQL + pgvector ili kombinacija PostgreSQL + Qdrant.

Plan:

- zadržati SQLite dok se razvija logika;
- schema dizajnirati tako da kasnije migrira u PostgreSQL bez velikog prepisivanja.

### 5. Verifier queue još nije kompletno popunjen

Finalni report je visokoprecizan, ali deo potencijalnih nalaza ostaje u `needs_verifier`.

Trenutno:

- dev: `21` slučaj i `198` finding-a traže verifier;
- test: `41` slučaj i `259` finding-a traže verifier.

Plan:

- ne obarati precision tako što ćemo ove nalaze automatski prihvatiti;
- ne trošiti API slepo, jer dev queue trenutno nema gold candidate conflict, a test ima samo `3`;
- prvo uraditi FN/gold audit i proveriti da li su `definition_changed` sintetičke mutacije dovoljno pravno realistične;
- zatim ciljano popuniti verifier cache samo za kandidate koji mogu promeniti case-level odluku.

## Plan za dalje

### Faza A: Prvi rule engine

Prioritet: implementirati mali broj visokopreciznih pravila, ne svih 131 tip odmah.

Prva pravila:

1. `permission_to_prohibition`
2. `prohibition_to_permission`
3. `obligation_to_prohibition`
4. `deadline_conflict`
5. `competence_transfer`
6. `definition_changed`
7. `sanction_changed`
8. `exception_removed`
9. `condition_removed`

Izlaz pravila:

```json
{
  "rule_id": "",
  "preliminary_verdict": "possible_conflict | no_conflict | uncertain",
  "confidence": 0.0,
  "conflict_type": "",
  "slot_diffs": [],
  "evidence": []
}
```

Exit kriterijum:

- visoka precision na synthetic test setu;
- nema automatskog conflict nalaza bez evidence i slot diff-a;
- nejasni slučajevi idu u `uncertain`.

### Faza B: Rule engine evaluator

Napraviti:

- `rule_engine.py`
- `evaluate_rule_engine.py`

Metrike:

- precision za `conflict`;
- recall za conflict porodice;
- false positive rate na `different_*`, `exception_added`, `condition_narrowed`, `expired_existing`;
- broj `uncertain` slučajeva.

Prag za nastavak:

- za automatske `conflict` nalaze ciljati precision `>= 95%`;
- ako recall bude niži, to je prihvatljivo u ovoj fazi.

### Faza C: LLM verifier

LLM verifier ne treba da radi nad svim kandidatima, već samo nad parovima koji su prošli:

1. SQLite retrieval;
2. applicability filter;
3. rule engine kao `possible_conflict` ili `uncertain`.

Verifier mora vraćati strogi JSON:

```json
{
  "verdict": "conflict | no_conflict | uncertain",
  "conflict_type": "",
  "confidence": 0.0,
  "blocking_reason_if_no_conflict": "",
  "matched_scope": {},
  "slot_diffs": [],
  "evidence": [],
  "explanation": ""
}
```

Pravilo za precision:

- `uncertain` nije neuspeh;
- finalni automatski `conflict` mora biti konzervativan.

### Faza D: Conflict type classifier/RAG

Koristiti:

- `conflict_type_suite/conflict_type_registry.json`
- `conflict_type_suite/conflict_type_eval_cases.jsonl`
- `conflict_type_suite/conflict_type_openai_training.jsonl`

Prvi cilj:

- category accuracy značajno iznad baseline `45.24%`;
- exact type accuracy značajno iznad baseline `11.11%`.

Predlog:

1. prvo few-shot/RAG nad conflict type primerima;
2. tek kasnije fine-tuning ako RAG nije dovoljan;
3. ne mešati conflict-type classification sa osnovnim yes/no conflict verifierom dok se ne izmeri zasebno.

### Faza E: Finalni report layer

Report za pravnika mora imati:

- postojeću normu;
- normu iz predloga;
- source quote i član;
- tip konflikta;
- slot diff;
- applicability obrazloženje;
- rule/LLM obrazloženje;
- confidence;
- status: `conflict`, `no_conflict`, `uncertain`.

Za svaku normu bez preciznog source span-a report mora označiti slabiji provenance.

Status: implementirano kroz `final_conflict_report.py` i izmereno na dev/test splitu.

### Faza F: FN/gold audit i policy calibration

Sledeće treba razdvojiti tri vrste recall duga:

- pravi rule/retrieval propust;
- verifier/gate odbijanje koje je previše konzervativno;
- sintetički gold label koji nije dovoljno pravno ubedljiv, naročito kod `definition_changed`.

Prioritet:

1. pregledati FN uzorke iz `FINAL_REPORT_FAILURE_AUDIT.dev.md` i `FINAL_REPORT_FAILURE_AUDIT.test.md`;
2. označiti svaki FN kao `real_miss`, `overconservative_verifier`, `synthetic_label_weak` ili `retrieval_window_miss`;
3. posebno proveriti `DEFINITION_CHANGED_001`, jer LLM često tretira dodatak `dodatni suprotan element` kao proširenje, ne kao konflikt;
4. tek zatim ciljano pokrenuti verifier nad malim setom kandidata koji mogu promeniti case-level ishod;
5. napraviti per-rule policy tabelu: `auto_final`, `verify_if_score_below`, `always_verify`, `manual_review`;
6. ponovo generisati `FINAL_CONFLICT_REPORT.dev.md` i `FINAL_CONFLICT_REPORT.test.md`.

Exit kriterijum:

- final report precision `>= 95%` na dev i test;
- jasno meren `needs_verifier_rate`;
- svaki automatski `conflict` ima source quote, slot diff i applicability obrazloženje.

### Faza G: Poboljšanje dictionary sloja

Raditi paralelno sa rule engine-om:

- role dictionary;
- procedure dictionary;
- person/addressat dictionary;
- dodatno institution disambiguation;
- bolja normalizacija proceduralnih izraza.

Ovo posebno utiče na proceduralne i scope konflikte.

## Preporučeni neposredni sledeći korak

Rule engine faza, SQLite phase6 slot enrichment, `llm_verifier.py` scaffold, decision policy i finalni report layer su završeni. Sledeći konkretan rad treba da bude:

1. uraditi ručni/strukturirani audit FN slučajeva iz `FINAL_REPORT_FAILURE_AUDIT.*.md`;
2. popraviti sintetički generator ili gold label tamo gde je mutacija pravno slaba;
3. ciljano popuniti verifier cache samo za nalaze koji mogu promeniti case-level ishod;
4. kalibrisati decision policy po rule tipu, bez spuštanja precision-a ispod `95%`.

Ovim nastavljamo istim principom: svaka nova karika prvo dobija merljiv dev/test rezultat, pa tek onda prelazimo na sledeću.
