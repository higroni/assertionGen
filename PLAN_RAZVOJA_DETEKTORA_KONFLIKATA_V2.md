# Plan razvoja detektora konflikata V2

## Cilj V2

Cilj je sistem koji pronalazi stvarne pravne konflikte između predloga zakona i važećih propisa uz vrlo nizak broj false positive nalaza. Operativni cilj ostaje `precision >= 95%` za nalaze koje sistem označava kao pouzdane konflikte, uz jasno odvajanje slučajeva za ljudsku proveru.

V2 plan polazi od zaključka iz dosadašnjeg rada: najvažniji sledeći korak nije odmah finalni conflict detector, nego kvalitetna normativna baza. Detektor će biti precizan samo ako su assertion-i stabilni, normalizovani, vremenski filtrirani, proverljivi kroz source span i upoređivani tek posle applicability filtera.

## Osnovne pretpostavke

Trenutni korpus se tretira kao skup trenutno važećih akata. To znači:

- svi dokumenti u početnom korpusu dobijaju status `active`;
- `valid_to` ostaje `null` ili prazan string;
- kada se kasnije utvrdi da akt ili pojedinačna norma prestaje da važi, popunjava se `valid_to`;
- conflict engine uvek radi sa parametrom `as_of_date`;
- norme sa `valid_to <= as_of_date` se ignorišu, osim ako korisnik traži istorijsku proveru.

Ovo ostavlja sistem spremnim za buduće izmene propisa bez potrebe da se menja osnovna arhitektura.

## Arhitektura

Pipeline treba organizovati u sledeće slojeve:

1. Ingest i metadata propisa
2. Segmentacija na članove, stavove, tačke i alineje
3. Assertion extraction
4. Schema migration i local enrichment
5. Normalizacija i canonical dictionary sloj
6. Validity i versioning sloj
7. Applicability filter
8. Candidate retrieval
9. Rule-based conflict detector
10. LLM verifier
11. Evidence/report layer
12. Evaluation i quality dashboard

Najvažnije pravilo: sistem ne sme prvo da pita “da li su ove dve norme kontradiktorne”, nego prvo “da li se uopšte odnose na isti slučaj”.

## V2 assertion schema

Postojeća šema ostaje osnova, ali treba dodati unutrašnji V2 sloj. LLM ne mora uvek direktno da popunjava sva ova polja; deo se može dobiti parserom, rečnicima i migracijom.

```json
{
  "id": "",
  "doc_id": "",
  "source_path": "",
  "article_num": "",
  "paragraph_num": "",
  "item_num": "",
  "source_text": "",
  "source_span": {
    "char_start": null,
    "char_end": null,
    "page": null
  },
  "document_metadata": {
    "title": "",
    "act_type": "",
    "hierarchy_level": "",
    "gazette": "",
    "gazette_date": "",
    "consolidated_as_of": "",
    "valid_from": "",
    "valid_to": null,
    "status": "active"
  },
  "validity": {
    "valid_from": "",
    "valid_to": null,
    "inherits_from_document": true,
    "temporal_scope_text": ""
  },
  "subject": {
    "text": "",
    "normalized": "",
    "entity_type": "",
    "legal_role": "",
    "canonical_id": ""
  },
  "action": {
    "verb": "",
    "lemma": "",
    "modality": "",
    "negation": false,
    "action_type": ""
  },
  "object": {
    "text": "",
    "normalized": "",
    "canonical_id": ""
  },
  "conditions": [],
  "exceptions": [],
  "scope": {
    "persons": [],
    "institutions": [],
    "institution_ids": [],
    "territory": "",
    "time": "",
    "procedure": "",
    "procedure_id": ""
  },
  "norm_polarity": "",
  "legal_effect": {
    "creates": [],
    "modifies": [],
    "terminates": [],
    "defines": []
  },
  "references": {
    "internal": [],
    "external": [],
    "resolved_internal_ids": [],
    "resolved_external_doc_ids": []
  },
  "sanction": {
    "exists": false,
    "text": "",
    "amount": "",
    "type": "",
    "canonical_type": ""
  },
  "normalized_slots": {
    "actor_id": "",
    "actor_role_id": "",
    "right_holder_id": "",
    "obligation_bearer_id": "",
    "object_domain_id": "",
    "legal_area_ids": [],
    "deadline_days": null,
    "deadline_start_event": "",
    "condition_logic": "none",
    "exception_logic": "none"
  },
  "confidence": 0.0,
  "quality_flags": []
}
```

## Faza 1: Finalizacija i kompletiranje assertion korpusa

Cilj ove faze je da se završi generisanje svih JSON fajlova i zatvore rupe.

Operacije:

- završiti batch generisanje;
- pustiti retry pass za failed/missing fajlove;
- ukloniti stale `.lock` fajlove samo kada nema aktivnih workera;
- ponovo pokrenuti `validate_assertions.py` nad finalnim korpusom;
- napraviti finalni snapshot izveštaja.

Izlazi:

- kompletno target stablo `zakoni_assertgen`;
- `validation_report.json`;
- `validation_report.md`;
- lista missing/failed fajlova ako ih još ima.

## Faza 2: Validation report kao corpus profiler

Validation report ne treba da bude samo tehnička validacija JSON-a. On treba da kaže kakav je korpus stvarno.

Treba meriti:

- procenat praznih `conditions`, `exceptions`, `scope`, `temporal`;
- distribuciju `norm_polarity`;
- distribuciju `hierarchy_level`;
- distribuciju `action.action_type` i `action.modality`;
- sve nekanonske vrednosti;
- generičke institucije tipa `Ministarstvo`, `organ`, `sud`, `opština`;
- potencijalni mojibake;
- assertion-e bez `source_text`;
- assertion-e bez `object.normalized`;
- nevalidne tipove polja;
- prosečan broj assertion-a po dokumentu i po pravnoj oblasti.

Posebno korisni warning tipovi:

- `generic_institution`;
- `unknown_discrete_value`;
- `missing_required_field`;
- `possible_mojibake`;
- `conditional_without_conditions`;
- `sanction_without_text`;
- `invalid_object_shape`;
- `empty_source_text`.

## Faza 3: Normalizacija diskretnih vrednosti

Interni conflict engine treba da koristi kanonske kodove, a UI može prikazivati srpske nazive. To smanjuje broj lažnih razlika.

Primer:

```json
{
  "obaveza": "obligation",
  "obligation": "obligation",
  "duty": "obligation",
  "zabrana": "prohibition",
  "prohibition": "prohibition",
  "dovoljeno": "permission",
  "permission": "permission"
}
```

Rečnici koje treba razviti:

- `normalization_dictionary.json` za opšte diskretne vrednosti;
- `ministries_dictionary.json` za ministarstva;
- `roles_dictionary.json` za pravne role;
- `institutions_dictionary.json` za organe i organizacije;
- `procedures_dictionary.json` za postupke;
- `legal_areas_dictionary.json` za oblasti prava;
- `sanctions_dictionary.json` za vrste sankcija;
- `territory_dictionary.json` za teritorijalni opseg.

Kriterijum završetka faze:

- manje od 1% nekanonskih vrednosti u ključnim diskretnim poljima;
- sve vrednosti `norm_polarity` u kanonskom skupu;
- sve vrednosti `hierarchy_level` u kanonskom skupu;
- generičke institucije jasno označene ili razrešene.

## Faza 4: Entity resolution i canonical IDs

Tekstualna vrednost nije dovoljna za stabilno poređenje. Treba uvesti canonical ID-e.

Primer:

```json
{
  "name": "Ministarstvo pravde",
  "canonical_id": "RS_MIN_JUSTICE",
  "type": "ministry",
  "aliases": [
    "ministarstvo nadležno za pravosuđe",
    "ministarstvo nadležno za poslove pravosuđa"
  ]
}
```

Prioriteti:

- ministarstva;
- Vlada;
- Narodna skupština;
- sudovi i tužilaštva;
- nezavisni organi;
- agencije;
- fondovi i zavodi;
- opština/grad kao generički teritorijalno-lokalni organi;
- pravne role: obveznik, korisnik, investitor, poslodavac, zaposleni, vlasnik.

Za ministarstva koristiti redosled:

1. eksplicitni naziv odmah posle reči `ministarstvo`;
2. prethodno uveden puni naziv u istom članu/pasusu/dokumentu;
3. `ministries_dictionary.json` preko legal area keyworda;
4. ako i dalje nije sigurno, ostaviti `generic_institution` i poslati na review.

## Faza 5: Validity i versioning sloj

Trenutni korpus je aktivan, ali sistem mora od početka imati polja za važenje.

Minimalna pravila:

- `document_metadata.status = "active"` za sve trenutne akte;
- `document_metadata.valid_to = null`;
- `validity.valid_to = null`;
- assertion nasleđuje važenje dokumenta ako nema posebno pravilo;
- ako norma ima poseban datum primene ili prestanka, to ide u `validity` i `temporal`;
- conflict detector prima `as_of_date`;
- norme koje ne važe na `as_of_date` se izbacuju pre retrieval-a.

Kasniji update pipeline:

- ingest novog akta;
- utvrditi da li menja/dopunjuje/ukida postojeći akt;
- povezati reference na stare doc_id/assertion_id;
- popuniti `valid_to` za ukinute ili izmenjene norme;
- pokrenuti reindex samo za pogođene dokumente.

## Faza 6: Source span provenance

Za pravni proizvod nije dovoljno da sistem kaže “konflikt postoji”. Mora pokazati odakle je došao zaključak.

Svaki assertion treba da ima:

- `source_path`;
- `doc_id`;
- `article_num`;
- `paragraph_num` ako je moguće;
- `item_num` ako je moguće;
- `source_text`;
- `source_span.char_start`;
- `source_span.char_end`;
- originalni citat u finalnom reportu.

Ako char span nije odmah dostupan, može se uvesti u drugom prolazu parserom koji mapira `source_text` nazad na izvorni `.txt`.

## Faza 7: Applicability filter

Ovo je ključ za smanjenje false positive-a. Pre nego što se proverava kontradikcija, sistem proverava da li se norme odnose na isti slučaj.

Porede se:

- adresati/persons;
- institucije;
- teritorija;
- vreme;
- postupak;
- conditions;
- exceptions;
- legal area;
- hierarchy;
- validity;
- posebni/opšti režim.

Primeri gde nema konflikta iako tekst deluje suprotno:

- opšte pravilo i izuzetak;
- različiti adresati;
- različite teritorije;
- različiti postupci;
- različiti vremenski periodi;
- poseban zakon uređuje poseban slučaj;
- jedna norma je prestala da važi.

Applicability verdict:

```json
{
  "same_case": true,
  "score": 0.92,
  "matched_dimensions": ["persons", "procedure", "institution"],
  "blocking_differences": [],
  "uncertain_dimensions": ["condition"]
}
```

## Faza 8: Candidate retrieval

Retrieval ne sme zavisiti samo od embedding sličnosti. Treba kombinovati:

- BM25/keyword pretragu;
- srpski semantic embedding;
- ModernBERT ili sličan model za semantičko povezivanje;
- filtere po legal area;
- filtere po institution_id;
- filtere po procedure_id;
- filtere po norm_polarity;
- filtere po validity/as_of_date.

Predlog tehnologija:

- PostgreSQL + pgvector za produkcioni indeks;
- Elasticsearch/OpenSearch ili Tantivy za BM25;
- Python service za enrichment i rule engine;
- parquet/jsonl snapshot za offline eksperimente.

Retrieval cilj:

- visok recall kandidata;
- dovoljno širok top-k za rule engine;
- ali bez slanja hiljada normi LLM-u.

## Faza 9: Rule-based conflict detector

LLM ne treba da bude prvi sudija. Pravila treba da uhvate jasne kontradikcije i odbace očigledne false positive slučajeve.

Tipovi pravila:

- prohibition vs permission;
- obligation vs prohibition;
- competence conflict;
- deadline conflict;
- sanction conflict;
- definition conflict;
- scope expansion/restriction;
- exception removed;
- condition changed;
- hierarchy conflict;
- lex specialis;
- lex posterior;
- lex superior.

Svako pravilo treba da vrati strukturisan nalaz:

```json
{
  "candidate_id": "",
  "rule_id": "PROHIBITION_PERMISSION_001",
  "preliminary_verdict": "possible_conflict",
  "confidence": 0.0,
  "slot_diffs": [],
  "why_not_rejected": []
}
```

## Faza 10: LLM verifier

LLM verifier radi samo nad kandidatima koji su prošli retrieval, validity filter, applicability filter i rule engine.

Verifier mora vraćati strogi JSON:

```json
{
  "verdict": "conflict | no_conflict | uncertain",
  "conflict_type": "",
  "confidence": 0.0,
  "blocking_reason_if_no_conflict": "",
  "matched_scope": {},
  "slot_diffs": [],
  "evidence": [
    {
      "assertion_id": "",
      "quote": "",
      "article": ""
    }
  ],
  "explanation": ""
}
```

Važno pravilo za precision: `uncertain` nije neuspeh. Za proizvod koji cilja visoku preciznost, bolje je poslati nejasan slučaj na ljudsku proveru nego ga pogrešno označiti kao konflikt.

## Faza 11: Test i training set bez pravih predloga zakona

Pošto nema dostupnih pravih predloga zakona, treba generisati kontrolisane sintetičke predloge iz postojećih normi.

Pozitivni primeri konflikata:

- promeniti dozvolu u zabranu;
- promeniti zabranu u dozvolu;
- promeniti rok sa 30 dana na 15 dana;
- prebaciti nadležnost sa jednog organa na drugi;
- ukloniti izuzetak;
- proširiti normu na dodatne adresate;
- promeniti teritorijalni opseg;
- promeniti sankciju;
- promeniti definiciju pojma.

Negativni primeri koji liče na konflikt:

- dodati izuzetak koji objašnjava razliku;
- promeniti samo drugi postupak;
- promeniti drugu teritoriju;
- promeniti drugi vremenski period;
- posebni režim za užu grupu lica;
- norma koja se odnosi na drugi organ;
- norma koja ne važi na `as_of_date`.

Dataset struktura:

```json
{
  "proposal_assertion": {},
  "existing_assertion": {},
  "label": "conflict | no_conflict | uncertain",
  "conflict_type": "",
  "gold_reason": "",
  "applicability_gold": {
    "same_case": true,
    "blocking_differences": []
  }
}
```

Podela:

- train set za normalizaciju i tuning pravila;
- dev set za izbor pragova;
- test set koji se ne dira do evaluacije;
- adversarial set za false positive kontrolu.

## Faza 12: Evaluation i quality gates

Meriti odvojeno:

- extraction quality;
- normalization quality;
- retrieval recall;
- applicability precision;
- conflict precision;
- conflict recall;
- verifier calibration;
- broj `uncertain` slučajeva;
- broj false positive nalaza po tipu konflikta.

Predloženi quality gates:

- `0` invalid JSON fajlova;
- manje od `1%` unknown diskretnih vrednosti u ključnim poljima;
- manje od `2%` generičkih institucija u normama gde institucija utiče na konflikt;
- `retrieval recall >= 95%` na synthetic/dev setu;
- `blocking conflict precision >= 95%`;
- svaki finalni nalaz ima evidence quote;
- svaki finalni nalaz ima explainable `slot_diffs`.

## Redosled sledećih operacija

1. Završiti batch i retry za missing/failed fajlove.
2. Pustiti finalni `validate_assertions.py`.
3. Napraviti migracioni normalizer za diskretne vrednosti.
4. Proširiti `ministries_dictionary.json` aliasima i canonical ID-evima.
5. Napraviti `roles_dictionary.json`, `procedures_dictionary.json`, `legal_areas_dictionary.json`.
6. Dodati `document_metadata` i `validity` polja svim JSON-ima.
7. Napraviti source span mapper.
8. Napraviti applicability filter i testirati ga na negativnim primerima.
9. Napraviti synthetic proposal generator.
10. Napraviti prvi retrieval indeks.
11. Implementirati pravila za 10 najvažnijih konflikt tipova.
12. Dodati LLM verifier.
13. Napraviti evaluation harness i dashboard.
14. Tek tada širiti pravila na svih 127 tipova konflikata.

## Dodatna stvar koju ne treba preskočiti

Treba uvesti `review_queue`. Sistem ne sme imati samo binarni izlaz. Najbolji proizvod za pravnike ima tri izlaza:

- `conflict`: dovoljno sigurno, ide u finalni report;
- `no_conflict`: odbačeno uz razlog;
- `uncertain`: ide na ručnu proveru.

Ovo je praktičan način da se postigne visoka preciznost bez lažnog osećaja da sistem mora automatski rešiti svaki slučaj.

## Sažetak

V2 strategija je:

1. očistiti i normalizovati assertion bazu;
2. uvesti canonical ID-eve i rečnike;
3. dodati važenje akata kroz `valid_from` i `valid_to`;
4. dokazati svaku normu kroz source span;
5. pre konflikta proveriti applicability;
6. kombinovati retrieval, pravila i LLM verifier;
7. meriti kvalitet kroz negativne i adversarial testove.

Ovim se conflict detector gradi kao proverljiv pravni sistem, ne kao običan semantic search nad zakonima.
