# Plan UI aplikacije za analizu predloga zakona

Datum: 2026-06-29

Ovaj dokument opisuje plan za prvu UI verziju aplikacije namenjene sluzbenicima koji rade na pripremi zakona. Cilj je jedna radna stranica u kojoj korisnik unosi ili uploaduje tekst predloga, sistem ga priprema za analizu, pokrece formalnu i sustinsku proveru, prikazuje nalaze, omogucava edit spornog clana i cuva celu analizu pod jedinstvenim ID-em.

## 1. Cilj prve verzije

Prva verzija treba da bude jednostavna, radna i proverljiva. Nije landing page i nije prezentacioni sajt. To je alat za svakodnevni rad sluzbenika.

Glavni workflow:

1. korisnik paste-uje tekst predloga zakona u veliki text box ili uploaduje `.docx`, `.txt` ili `.pdf`;
2. sistem ekstraktuje tekst;
3. sistem latinizuje tekst ako je ulaz cirilican;
4. sistem cisti non-text sadrzaj;
5. sistem priprema tekst za assertivizaciju;
6. sistem pokrece formalnu proveru uskladjenosti sa metodoloskim pravilima;
7. sistem pokrece sustinsku conflict analizu prema postojecim propisima;
8. rezultati se prikazuju ispod editora;
9. svaki nalaz ima twisty/accordion detalje;
10. sluzbenik moze da edituje sporni clan direktno iz nalaza;
11. snimanje izmene azurira master dokument;
12. moze se pokrenuti ponovna analiza samo za izmenjeni deo;
13. sluzbenik daje feedback: stvarni konflikt ili false positive;
14. cela analiza se cuva u bazi i kasnije ucitava po jedinstvenom ID-u.

## 2. Korisnik i kontekst upotrebe

Primarni korisnici:

- sluzbenici koji pripremaju nacrte i predloge zakona;
- pravnici u ministarstvima i strucnim sluzbama;
- interni kontrolori kvaliteta propisa;
- eventualno sekretarijati ili sluzbe koje daju misljenje na tekst.

Korisnicki cilj:

- brzo videti gde tekst predloga ima formalne nedostatke;
- brzo videti gde tekst predloga ulazi u konflikt sa vazecim propisima;
- imati citate i obrazlozenja dovoljno jasna da se nalaz proveri;
- izmeniti sporni clan bez izlaska iz aplikacije;
- sacuvati trag rada i feedback.

## 3. Glavni koncept UI-ja

Stranica treba da ima tri vertikalne zone:

1. **Unos i dokument**
   - upload/paste;
   - status pripreme teksta;
   - master editor latinizovanog teksta.

2. **Rezultati analize**
   - kartice/tabs: `Sustinski konflikti`, `Formalna uskladjenost`, `Istorija i feedback`;
   - crveni nalazi za finalne konflikte;
   - zuti nalazi za kandidate/verifier nalaze;
   - neutralni/sivi nalazi za informativna upozorenja.

3. **Detalj nalaza i edit**
   - accordion/twisty po nalazu;
   - citati proposal/existing;
   - tip nalaza;
   - pravno obrazlozenje;
   - edit spornog clana;
   - feedback dugmad;
   - rerun dugme za izmenjeni deo.

Na desktopu se moze koristiti split layout:

- levo: master dokument;
- desno: panel sa nalazima;
- ispod ili u desnom panelu: detalji selektovanog nalaza.

Na manjim ekranima:

- editor iznad;
- rezultati ispod;
- detalji u accordion-u.

## 4. Prva stranica: struktura ekrana

### 4.1 Header

Header treba da bude tih i funkcionalan.

Elementi:

- naziv aplikacije, npr. `Analiza predloga propisa`;
- status analize:
  - `Nije pokrenuto`;
  - `Priprema teksta`;
  - `Formalna provera`;
  - `Sustinska analiza`;
  - `Zavrseno`;
  - `Greska`;
- analiza ID;
- dugme `Ucitaj analizu`;
- dugme `Sacuvaj`;
- dugme `Izvezi izvestaj`.

### 4.2 Input zona

Kontrole:

- veliko text area polje za paste teksta;
- upload zona za `.docx`, `.txt`, `.pdf`;
- dugme `Pripremi tekst`;
- dugme `Pokreni analizu`;
- opcija `Samo formalna provera`;
- opcija `Samo sustinska analiza`;
- opcija `Pokreni obe provere`.

Validacije:

- prazno polje nije dozvoljeno;
- za upload ograniciti tipove fajlova;
- prikazati gresku ako PDF nema extractable text;
- prikazati upozorenje ako je tekst kratak ili ne lici na propis;
- prikazati upozorenje ako nisu detektovani clanovi.

### 4.3 Master document editor

Editor prikazuje latinizovani i ocisceni tekst.

Funkcije:

- monospaced ili pravno-citljiv serif/sans font;
- brojevi linija opciono;
- detekcija clanova;
- highlight clanova sa nalazima;
- klik na nalaz skroluje do clana;
- edit teksta direktno u editoru;
- verzionisanje izmena;
- indikator nesnimljenih izmena.

Minimalno za V1:

- jedan veliki editable text area;
- clanovi se mapiraju na offsets;
- klik iz nalaza fokusira relevantan opseg;
- nakon izmene korisnik klikne `Sacuvaj izmenu`.

Kasnije:

- rich editor sa strukturiranim clanovima;
- inline highlights;
- diff prikaz izmedju verzija;
- tracked changes.

## 5. Priprema teksta

Ulazni formati:

- `.txt`;
- `.docx`;
- `.pdf`;
- paste plain text.

Pipeline pripreme:

1. `extract_text`
   - `.txt`: citanje teksta i detekcija encoding-a;
   - `.docx`: ekstrakcija paragrafa, tabela i footnote teksta ako je relevantno;
   - `.pdf`: tekstualna ekstrakcija; OCR nije obavezan za V1, ali treba ga planirati.

2. `clean_text`
   - ukloniti slike;
   - ukloniti binary/non-text sadrzaj;
   - normalizovati whitespace;
   - ukloniti header/footer artefakte ako su ocigledni;
   - sacuvati clanove, naslove i numeraciju.

3. `latinize`
   - ako je tekst cirilican, transliterovati u latinicu;
   - sacuvati originalni tekst u bazi;
   - sve analize raditi nad latinizovanom verzijom;
   - u reportu oznaciti da je izvrsena transliteracija.

4. `segment`
   - detektovati naziv propisa;
   - detektovati clanove;
   - detektovati stavove, tacke, podtacke i alineje;
   - kreirati mapu `article_id -> text span`.

5. `prepare_for_assertions`
   - napraviti tekst bez slika i non-text sadrzaja;
   - podeliti na chunk-ove po clanovima;
   - proslediti u postojece assertion/conflict pipeline skripte.

Podaci koje treba sacuvati:

- original filename;
- original mime type;
- original text;
- latinized text;
- cleaned text;
- article map;
- extraction warnings;
- preprocessing version.

## 6. Sustinska conflict analiza

Ovaj deo koristi postojeci backend pipeline:

- `run_single_proposal_test.py`;
- `legal_assertions.db`;
- retrieval;
- applicability filter;
- `rule_engine.py`;
- `conflict_decision_policy.py`;
- `llm_verifier.py` za kandidate ako se ukljuci.

### 6.1 Backend tok

1. UI salje cleaned/latinized proposal text.
2. Backend kreira `analysis_id`.
3. Backend cuva ulazni tekst i status `preprocessing_done`.
4. Backend generise proposal assertion-e ili koristi cache ako tekst nije promenjen.
5. Backend pokrece retrieval iz SQLite baze.
6. Backend pokrece rule engine.
7. Backend razdvaja:
   - finalne konflikte;
   - verify kandidate;
   - odbacene/no-conflict kandidate.
8. Backend cuva report JSON i Markdown/human summary.
9. UI osvezava prikaz.

### 6.2 Statusi sustinskih nalaza

Predlozeni statusi:

- `conflict`
  - crveno;
  - sistem smatra da je stvarni konflikt;
  - dobija jedinstveni broj tipa `S-0001`.

- `candidate`
  - zuto;
  - nalaz zahteva verifier ili ljudsku proveru;
  - dobija jedinstveni broj tipa `K-0001`.

- `rejected`
  - sivo;
  - ne prikazuje se defaultno;
  - moze biti vidljivo u debug modu.

- `resolved`
  - zeleno/sivo;
  - korisnik je izmenio tekst i nalaz vise nije aktivan ili je oznacen kao resen.

### 6.3 Polja za prikaz konflikta

Svaki konflikt treba da ima:

- jedinstveni broj nalaza;
- status;
- tip konflikta;
- kategoriju konflikta;
- kratak naslov;
- affected proposal article;
- existing document title/path;
- existing article/stav/tacka;
- proposal quote;
- existing quote;
- rule id;
- conflict type id;
- confidence;
- auto/verifier/manual source;
- explanation;
- same-case/applicability explanation;
- changed slots:
  - subject;
  - action;
  - object;
  - conditions;
  - exceptions;
  - scope;
  - temporal;
  - sanction;
- source span quality;
- feedback status;
- history of edits.

### 6.4 Human readable format

Umesto sirovog JSON-a:

Naslov:

`S-0004: Suprotna norma o roku - clan 17`

Sazetak:

`Predlog dozvoljava nastavak koriscenja najduze 45 dana, dok vazeci propis dozvoljava nastavak pod ranijim uslovima do donosenja odluke, odnosno najduze 3 godine.`

Detalji:

- Tip: `Rok / temporalni konflikt`
- Pravilo: `DEADLINE_CONFLICT_001`
- Predlog: `Clan 17`
- Vazeci propis: `Zakon o banjama, clan 17`
- Status: `Automatski konflikt`
- Pouzdanost: `visoka`

Evidence:

- proposal citat;
- existing citat;
- link na source span ako postoji.

### 6.5 Twisties/accordion

Svaki nalaz u listi ima collapsed prikaz:

- broj;
- status boja;
- clan;
- tip;
- kratak summary;
- dugmad: `Otvori`, `Idi na clan`, `Edituj`, `Feedback`.

Expanded prikaz:

- detalji;
- citati;
- slot diffs;
- edit editor;
- feedback;
- rerun controls;
- audit history.

## 7. Edit spornog clana

Korisnik treba da moze da izmeni sporni clan odmah u okviru konflikta.

### 7.1 Minimalni V1 workflow

1. Korisnik otvori twisty nalaza.
2. Klikne `Edituj clan`.
3. UI prikaze text area samo za taj clan.
4. Korisnik izmeni tekst.
5. Klikne `Sacuvaj`.
6. Backend:
   - validira da clan i dalje postoji;
   - azurira master document text;
   - cuva novu verziju dokumenta;
   - oznacava stare nalaze za taj clan kao `stale`;
   - pokrece ponovnu analizu samo za izmenjeni clan ili clan chunk;
   - merge-uje nove nalaze u report.
7. UI osvezi master dokument i nalaze.

### 7.2 Tehnicki detalj parcijalne reanalize

Potrebno je cuvati:

- `article_id`;
- `article_num`;
- `char_start`;
- `char_end`;
- hash clana pre izmene;
- hash clana posle izmene;
- lista nalaza vezanih za clan.

Parcijalni rerun:

- rebuild proposal assertion-e samo za izmenjeni clan;
- retrieval samo za te assertion-e;
- rule engine samo za nove parove;
- ukloniti ili arhivirati stare nalaze vezane za prethodni hash clana;
- zadrzati feedback istoriju, ali oznaciti da se odnosila na staru verziju teksta.

Ako parcijalna analiza nije dovoljno pouzdana:

- UI nudi `Pokreni punu analizu`.

### 7.3 Master document update

Kada korisnik snimi izmenu iz nalaza:

- master tekst se azurira odmah;
- article map se preracuna za taj clan i sve kasnije offsete;
- nalaz dobija status `edited`;
- nova verzija dokumenta dobija version number.

## 8. Feedback sistem

Feedback dugmad po nalazu:

- `Jeste konflikt`;
- `Nije konflikt / false positive`;
- `Nije sigurno`;
- opciono `Duplikat`;
- opciono `Vec reseno izmenom`.

Uz feedback:

- komentar korisnika;
- izbor razloga za false positive:
  - drugi postupak;
  - drugi subjekt;
  - drugi organ;
  - drugi vremenski opseg;
  - poseban slucaj/izuzetak;
  - pogresan candidate;
  - pogresna assertivizacija;
  - pogresna formalna interpretacija;
  - drugo.

Zasto je feedback bitan:

- pravi gold set iz realnog rada;
- pomaze tuning pravila;
- pomaze retraining verifier-a;
- pomaze smanjenje false positive nalaza.

## 9. Cuvanje analiza u bazi

Svaka analiza mora imati jedinstveni ID.

Predlog ID formata:

- `ANL-20260629-000001`;
- ili UUID, uz human-readable display code.

### 9.1 Entiteti

Minimalne tabele:

#### `analyses`

- `id`;
- `display_code`;
- `title`;
- `created_at`;
- `updated_at`;
- `created_by`;
- `status`;
- `input_type`;
- `original_filename`;
- `source_hash`;
- `current_version_id`;
- `analysis_config_json`;
- `formal_status`;
- `substantive_status`.

#### `analysis_documents`

- `id`;
- `analysis_id`;
- `version_no`;
- `original_text`;
- `latinized_text`;
- `cleaned_text`;
- `article_map_json`;
- `preprocessing_warnings_json`;
- `created_at`;
- `created_by`;
- `change_summary`.

#### `analysis_runs`

- `id`;
- `analysis_id`;
- `document_version_id`;
- `run_type`;
- `scope`;
- `scope_article_nums`;
- `started_at`;
- `finished_at`;
- `status`;
- `error_message`;
- `backend_version`;
- `pipeline_config_json`.

`run_type`:

- `formal`;
- `substantive`;
- `both`;
- `partial_formal`;
- `partial_substantive`.

#### `findings`

- `id`;
- `analysis_id`;
- `run_id`;
- `finding_no`;
- `finding_kind`;
- `status`;
- `severity`;
- `article_num`;
- `article_span_json`;
- `title`;
- `summary`;
- `details_json`;
- `proposal_quote`;
- `existing_quote`;
- `existing_doc_id`;
- `existing_assertion_id`;
- `conflict_type_id`;
- `rule_id`;
- `confidence`;
- `source`;
- `is_stale`;
- `superseded_by_finding_id`.

`finding_kind`:

- `substantive_conflict`;
- `substantive_candidate`;
- `formal_violation`;
- `formal_warning`;
- `formal_info`.

#### `finding_feedback`

- `id`;
- `finding_id`;
- `analysis_id`;
- `document_version_id`;
- `feedback_value`;
- `reason_code`;
- `comment`;
- `created_by`;
- `created_at`.

#### `article_edits`

- `id`;
- `analysis_id`;
- `document_version_before_id`;
- `document_version_after_id`;
- `article_num`;
- `old_text`;
- `new_text`;
- `old_hash`;
- `new_hash`;
- `created_by`;
- `created_at`;
- `triggered_rerun_id`.

### 9.2 Sta cuvati kao JSON

Treba sacuvati kompletan raw output:

- proposal assertions;
- conflict report JSON;
- needs verifier queue;
- formal compliance report JSON;
- feedback;
- edit history.

Razlog:

- UI koristi normalizovane tabele za pretragu i prikaz;
- raw JSON ostaje audit/debug artefakt.

## 10. Formal compliance modul

Formalna provera je odvojena od sustinske conflict analize.

Ulaz:

- latinizovani i ocisceni tekst predloga;
- segmentacija na naziv, preambulu, delove, glave, odeljke, clanove, stavove, tacke;
- metodoloska pravila iz:
  - `D:\POSAO\OllamaProjects\LEGALFILES\METODOLOŠKA PRAVILA ZA IZRADU PROPISA.txt`

Izlaz:

- formalni nalazi;
- severity;
- clan/opseg;
- obrazlozenje;
- preporuka izmene;
- link/reference na metodolosko pravilo.

### 10.1 Formalne kategorije provere

#### Struktura propisa

Provere:

- da li propis ima naziv;
- da li ima uvodni deo;
- da li ima glavni deo;
- da li ima zavrsni deo;
- da li obimniji propis ima posebno oznacene prelazne/zavrsne odredbe;
- da li prilozi postoje i da li su oznaceni.

Relevantna pravila:

- clan 3;
- clan 6;
- clan 8;
- clan 12;
- clan 18.

#### Naziv propisa

Provere:

- da li je naziv kratak;
- da li sadrzi skracenice;
- da li naziv odgovara sadrzaju;
- da li naziv ukazuje na izmene/dopune kada je tekst takav.

Relevantna pravila:

- clan 4;
- clan 49.

#### Preambula

Provere:

- da li postoji kada je potrebna;
- da li sadrzi pravni osnov;
- da li navodi organ koji donosi propis;
- da li su skracenice izbegnute;
- da li je navedena saglasnost drugog organa kada se pominje u tekstu.

Relevantno:

- clan 5.

#### Uvodne/osnovne odredbe

Provere:

- da li uvodni deo sadrzi predmet uredjivanja;
- da li definicije dolaze posle predmeta uredjivanja;
- da li je naziv dela `Uvodne odredbe` ili `Osnovne odredbe` u odgovarajucem slucaju.

Relevantno:

- clan 6;
- clan 7.

#### Glavni deo

Provere:

- da li se materijalnopravne odredbe nalaze pre procesnih;
- da li su ovlascenja za podzakonske akte jasna;
- da li je odredjen organ i obim podzakonskog propisa;
- da li su kaznene odredbe posle prava/obaveza/ovlascenja.

Relevantno:

- clan 8;
- clan 9;
- clan 10;
- clan 11.

#### Kaznene odredbe

Provere:

- da li kaznena odredba ima kaznjivu radnju;
- da li ima sankciju;
- da li je subjekt odgovornosti precizan;
- da li se sankcije propisuju u granicama zakonskog minimuma/maksimuma ako je proverljivo;
- da li se krivicna dela/sankcije propisuju van krivicnog zakona.

Relevantno:

- clan 11.

#### Prelazne odredbe

Provere:

- da li prelazne odredbe uredjuju odnos starog i novog propisa;
- da li uredjuju postupke u toku;
- da li sadrze rokove za donosenje podzakonskih propisa;
- da li pogresno daju nova ovlascenja za podzakonske propise.

Relevantno:

- clan 13.

#### Zavrsne odredbe

Provere:

- da li je jasno navedeno sta prestaje da vazi;
- da li je prestanak vazenja naveden po rangu i vremenu donosenja;
- da li akt stavlja van snage samo akt istog ili nizeg ranga;
- da li je odredjen dan stupanja na snagu.

Relevantno:

- clan 14.

#### Retroaktivnost i stupanje na snagu

Provere:

- da li postoji retroaktivno dejstvo;
- da li je posebno obrazlozen opsti interes;
- da li tekst predvidja stupanje na snagu pre osmog dana;
- da li je obrazlozen razlog za ranije stupanje na snagu.

Relevantno:

- clan 15;
- clan 16;
- clan 59.

#### Unutrasnja podela

Provere:

- da li su clanovi numerisani redom;
- da li je format `Clan 1.`;
- da li clan ima jednu logicnu celinu;
- da li clan/stav/tacka/podtacka/alineja imaju prihvatljivu strukturu;
- da li su glave/deo/odeljci oznaceni propisanim stilom;
- da li se tacke/podtacke/alineje pravilno koriste.

Relevantno:

- clan 19;
- clan 21;
- clan 24;
- clan 25;
- clan 26;
- clan 30-36.

#### Izmene i dopune

Provere:

- da li se koristi ispravna formula `menja se i glasi`;
- da li se naziv propisa pravilno formira kao izmena/dopuna;
- da li se clanovi dodaju kao `5a`, `5b`, itd;
- da li se brisanja i zamene formulisaju jasno.

Relevantno:

- clan 49;
- clan 50;
- clan 51;
- clan 52-58.

#### Obrazlozenje predloga

Ako se u inputu nalazi i obrazlozenje, proveriti da li sadrzi:

- pravni osnov;
- razloge za donosenje;
- analizu stanja;
- ciljeve;
- razmatrane alternative;
- objasnjenje instituta;
- analizu efekata;
- finansijska sredstva;
- opsti interes za retroaktivnost;
- razlog za hitan postupak;
- razlog za stupanje na snagu pre osmog dana.

Relevantno:

- clan 59.

### 10.2 Formalni nalaz

Predlog strukture:

```json
{
  "finding_no": "F-0007",
  "kind": "formal_violation",
  "severity": "high",
  "rule_ref": {
    "document": "Jedinstvena metodoloska pravila za izradu propisa",
    "article": "14",
    "paragraph": "2"
  },
  "article_num": "72",
  "title": "Nejasno stavljanje propisa van snage",
  "summary": "Zavrsna odredba ne navodi jasno svaki propis koji prestaje da vazi.",
  "evidence": "Prestaju da vaze propisi koji nisu u skladu sa ovim zakonom.",
  "recommendation": "Navesti svaki propis koji prestaje da vazi punim nazivom i podacima o objavljivanju.",
  "auto_fix_possible": false
}
```

### 10.3 Formalni statusi

- `formal_violation`
  - crveno;
  - ocigledno krsenje metodoloskog pravila.

- `formal_warning`
  - zuto;
  - potencijalno odstupanje ili nedovoljno jasno mesto.

- `formal_info`
  - sivo/plavo;
  - informativni nalaz.

## 11. Vizuelni dizajn

Ovo je operativni alat, ne marketing stranica.

Stil:

- miran, gust, pregledan;
- bez velikih hero sekcija;
- bez dekorativnih kartica;
- fokus na tekst, nalaze i akcije;
- crvena za finalne konflikte/formalne povrede;
- zuta za kandidate/upozorenja;
- zelena samo za reseno/potvrdjeno;
- siva za informativno/arhivirano.

Komponente:

- tabs za `Sustinski` / `Formalni` / `Feedback`;
- accordion/twisty za nalaze;
- badge za status;
- icon buttons za:
  - otvori/zatvori;
  - idi na clan;
  - edit;
  - rerun;
  - export;
- tooltips za ikonice;
- filters za status, severity, clan, tip;
- search u nalazima;
- sticky summary bar.

### 11.1 Summary bar

Iznad rezultata prikazati:

- ukupno finalnih konflikata;
- ukupno kandidata;
- ukupno formalnih povreda;
- ukupno formalnih upozorenja;
- broj izmenjenih clanova;
- status poslednje analize.

Primer:

`Sustinski: 6 konflikata, 18 kandidata | Formalni: 4 povrede, 9 upozorenja | Verzija dokumenta: v3`

## 12. API plan

### `POST /api/analyses`

Kreira analizu.

Input:

- text ili file;
- filename;
- options.

Output:

- `analysis_id`;
- `display_code`;
- preprocessing status.

### `GET /api/analyses/{id}`

Vraca analizu:

- metadata;
- current document;
- latest formal report;
- latest substantive report;
- findings summary.

### `POST /api/analyses/{id}/prepare`

Pokrece ekstrakciju, ciscenje, latinizaciju i segmentaciju.

### `POST /api/analyses/{id}/run`

Pokrece analizu.

Body:

```json
{
  "run_type": "both",
  "scope": "full",
  "article_nums": []
}
```

### `POST /api/analyses/{id}/articles/{article_num}/edit`

Menja jedan clan.

Body:

```json
{
  "new_text": "Clan 17. ..."
}
```

Output:

- new document version;
- stale findings;
- optional rerun job id.

### `POST /api/analyses/{id}/rerun`

Pokrece parcijalnu ili punu reanalizu.

Body:

```json
{
  "scope": "article",
  "article_nums": ["17"],
  "run_type": "both"
}
```

### `POST /api/findings/{finding_id}/feedback`

Cuva feedback.

Body:

```json
{
  "feedback_value": "false_positive",
  "reason_code": "different_scope",
  "comment": "Ovo je poseban slucaj, nije konflikt sa opstim pravilom."
}
```

### `GET /api/analyses/{id}/export`

Export:

- JSON;
- Markdown;
- PDF kasnije;
- Word report kasnije.

## 13. Backend arhitektura

Preporuka za V1:

- Python backend;
- FastAPI;
- SQLite za application state;
- postojeci `legal_assertions.db` za assertion korpus;
- background jobs kroz jednostavan worker;
- frontend kao React/Vite ili Next.js bez server-side kompleksnosti.

Razdvojiti baze:

1. `legal_assertions.db`
   - read-only ili mostly read-only normativna baza;
   - postojeci propisi.

2. `proposal_analysis.db`
   - UI/application baza;
   - analize, dokumenti, findings, feedback, edits.

Razlog:

- ne mesati korisnicke analize i master korpus;
- laksi backup;
- laksa migracija.

### 13.1 Backend moduli

- `document_ingest`
  - upload;
  - text extraction;
  - latinization;
  - cleaning.

- `proposal_store`
  - analyses;
  - document versions;
  - article maps;
  - feedback.

- `formal_compliance`
  - rules parser;
  - formal checks;
  - report builder.

- `substantive_conflicts`
  - wrapper oko `run_single_proposal_test.py`;
  - ili refaktor u importable service funkcije.

- `rerun_service`
  - parcijalni rerun;
  - stale finding handling;
  - merge nalaza.

- `report_service`
  - human readable report;
  - JSON report;
  - export.

## 14. Tehnologije

### Frontend

Preporuka:

- React + TypeScript + Vite;
- TanStack Query za API state;
- Zustand ili Redux Toolkit samo ako state postane slozen;
- CodeMirror ili Monaco za master text editor;
- Tailwind ili postojeci CSS sistem;
- Lucide icons;
- Radix UI ili shadcn-style primitives za accordion/tabs/dialogs, ako se uvodi component system.

Zasto:

- dobra podrska za tekstualne editore;
- brzo pravljenje single-page radnog alata;
- lako pravljenje accordion nalaza i filters.

### Backend

Preporuka:

- FastAPI;
- Pydantic modeli;
- SQLite;
- SQLAlchemy ili SQLModel;
- python-docx za `.docx`;
- PyMuPDF ili pdfplumber za `.pdf`;
- charset-normalizer za `.txt`;
- custom Serbian Cyrillic -> Latin transliteration;
- background tasks ili RQ/Celery kasnije.

Za V1 ne uvoditi:

- Docker kao obavezan runtime;
- Postgres;
- kompleksan auth sistem;
- workflow engine.

### Kasnije

- OCR za skenirane PDF-ove;
- role-based auth;
- multi-user comments;
- audit export;
- vector DB ako FTS + scoring postane usko grlo.

## 15. Formal compliance engine: implementacioni pristup

### Faza A: Rule registry

Napraviti registry metodoloskih pravila:

```json
{
  "rule_id": "FORM_STRUCTURE_001",
  "article_ref": "3",
  "title": "Propis treba da ima osnovnu strukturu",
  "severity": "high",
  "check_type": "structural",
  "description": "Propis ima naziv, uvodni deo, glavni deo i zavrsni deo."
}
```

### Faza B: Segmentacija predloga

Iz teksta izdvojiti:

- title;
- preamble;
- parts;
- chapters;
- sections;
- articles;
- paragraphs;
- points;
- explanation section.

### Faza C: Deterministicke provere

Deterministicki proveravati:

- numeraciju clanova;
- postojanje naziva;
- postojanje zavrsnih odredbi;
- format clana;
- redosled clanova;
- da li ima `stupa na snagu`;
- da li ima `prestaje da vazi`;
- da li ima `retroaktivno`, `povratno dejstvo`;
- da li ima `hitan postupak`.

### Faza D: LLM-assisted formal review

Za stvari koje nisu lako deterministicke:

- da li naziv odgovara sadrzaju;
- da li je definicija nedvosmislena;
- da li je kaznjiva radnja dovoljno precizna;
- da li obrazlozenje stvarno pokriva ciljeve i efekte;
- da li odstupanje od strukture ima obrazlozenje.

LLM ne treba da bude prvi sloj. Prvo lokalna pravila, zatim LLM za semanticke formalne procene.

## 16. Rerun i verzionisanje

Svaka izmena dokumenta pravi novu verziju.

Primer:

- v1: initial upload;
- v2: korisnik promenio clan 17;
- v3: korisnik promenio clan 14.

Nalazi moraju biti vezani za verziju dokumenta.

Ako je clan promenjen:

- stari nalazi za taj clan postaju `stale`;
- novi run pravi nove nalaze;
- UI moze prikazati istoriju:
  - `S-0005 resen izmenom u v2`;
  - `S-0011 novi nalaz posle izmene`.

## 17. Security i audit

Za V1 lokalno:

- sacuvati svaki upload;
- sacuvati original i cleaned tekst;
- sacuvati ko je pokrenuo analizu ako postoji korisnik;
- sacuvati ko je dao feedback;
- sacuvati svaku izmenu clana.

Kasnije:

- autentikacija;
- role:
  - editor;
  - reviewer;
  - admin;
- audit log;
- export audit trail.

## 18. MVP scope

MVP treba da sadrzi:

1. jedan page;
2. paste text;
3. upload `.txt` i `.docx`;
4. PDF ako ima extractable text;
5. latinization;
6. cleaned text editor;
7. full conflict analysis;
8. formal compliance analysis basic;
9. crveni final conflicts;
10. zuti candidates;
11. accordion detalji;
12. edit clana iz nalaza;
13. update master text;
14. rerun za jedan clan;
15. feedback dugmad;
16. cuvanje i ucitavanje analize po ID-u.

Van MVP-a:

- skenirani PDF OCR;
- Word export sa tracked changes;
- multi-user collaboration;
- advanced auth;
- full UI za dictionary curation;
- real-time collaborative editing.

## 19. Predlozeni redosled izrade

### Korak 1: Data model i API skeleton

- napraviti `proposal_analysis.db`;
- napraviti FastAPI skeleton;
- implementirati `POST /analyses`, `GET /analyses/{id}`;
- cuvati original/latinized/cleaned text.

### Korak 2: Text ingest

- paste text;
- `.txt`;
- `.docx`;
- `.pdf` text extraction;
- latinization;
- article segmentation.

### Korak 3: UI shell

- header;
- upload/paste panel;
- master editor;
- results tabs;
- empty states.

### Korak 4: Substantive analysis integration

- backend wrapper oko `run_single_proposal_test.py`;
- sacuvati JSON report;
- mapirati findings u UI model;
- prikazati crvene/zute nalaze.

### Korak 5: Formal compliance V1

- registry osnovnih metodoloskih pravila;
- deterministicke provere:
  - title;
  - clan numbering;
  - struktura;
  - zavrsne odredbe;
  - stupanje na snagu;
  - retroaktivnost/hitan postupak markers;
- prikaz formalnih nalaza.

### Korak 6: Edit i parcijalni rerun

- edit clana iz nalaza;
- azuriranje master dokumenta;
- document versioning;
- rerun samo za clan;
- stale findings.

### Korak 7: Feedback

- dugmad za feedback;
- reason codes;
- cuvanje komentara;
- export feedback-a kao gold data.

### Korak 8: Report export

- Markdown/JSON export;
- kasnije PDF/DOCX.

## 20. Acceptance kriterijumi za MVP

MVP je prihvatljiv ako:

- korisnik moze da paste-uje predlog zakona;
- korisnik moze da uploaduje `.txt`, `.docx`, `.pdf` sa tekstom;
- sistem prikaze latinizovan cleaned tekst;
- sistem detektuje clanove;
- sistem pokrene sustinsku conflict analizu;
- sistem pokrene formalnu compliance analizu;
- finalni konflikti su crveni;
- candidates su zuti;
- svaki nalaz ima jedinstveni broj;
- nalaz ima human readable summary i detalje iz JSON-a;
- korisnik moze da edituje sporni clan iz nalaza;
- snimanje izmene menja master dokument;
- korisnik moze da pokrene rerun za izmenjeni clan;
- korisnik moze da oznaci nalaz kao stvarni konflikt ili false positive;
- analiza se cuva pod ID-em;
- analiza se moze kasnije ucitati.

## 21. Rizici

### PDF kvalitet

Problem:

- PDF moze biti skeniran ili imati los tekstualni layer.

Mitigacija:

- za V1 podrzati samo extractable PDF;
- prikazati jasnu gresku;
- OCR ostaviti za sledecu fazu.

### Latinizacija i pravni citati

Problem:

- transliteracija moze promeniti originalni izgled citata.

Mitigacija:

- cuvati originalni i latinizovani tekst;
- analiza radi nad latinicom;
- report moze prikazati original ako je potrebno.

### Partial rerun pouzdanost

Problem:

- izmena jednog clana moze uticati na definicije ili reference u drugim clanovima.

Mitigacija:

- partial rerun za brz feedback;
- UI prikazuje upozorenje;
- ponuditi full rerun;
- ako je izmenjen definicioni clan, preporuciti full rerun.

### False positives

Problem:

- previse zutila moze usporiti korisnika.

Mitigacija:

- default prikaz prvo final conflicts;
- candidates u posebnom filteru;
- feedback se koristi za tuning.

### Formalna pravila nisu sva deterministicka

Problem:

- neka pravila traze pravnu procenu.

Mitigacija:

- razdvojiti `violation` od `warning`;
- LLM-assisted formal review samo za semanticke provere;
- prikazati confidence i obrazlozenje.

## 22. Prva tehnicka implementacija koju bih napravio

1. `proposal_analysis.db` schema.
2. `document_ingest.py`:
   - txt/docx/pdf extract;
   - latinize;
   - clean;
   - article segmentation.
3. `formal_compliance.py`:
   - rule registry;
   - 15-20 deterministickih provera iz metodoloskih pravila.
4. `analysis_api.py` FastAPI.
5. React single page:
   - upload/paste;
   - editor;
   - result tabs;
   - accordion findings.
6. Adapter koji `run_single_proposal_test.py` poziva kao service ili subprocess.
7. Mapper iz conflict report JSON-a u UI findings.
8. Edit/rerun/feedback loop.

## 23. Napomena o integraciji sa postojecim sistemom

Postojeci conflict pipeline ne treba bacati niti prepisivati.

UI treba da bude tanki orkestrator preko postojeceg rada:

- `legal_assertions.db` ostaje master normativna baza;
- `run_single_proposal_test.py` ostaje prvi backend za sustinsku analizu;
- formal compliance je novi paralelni modul;
- `proposal_analysis.db` cuva rad korisnika, tekstove, nalaze, feedback i verzije.

Najvazniji proizvodni zahtev: svaki UI nalaz mora imati stabilan ID, citat, status, feedback i vezu sa verzijom dokumenta na koju se odnosi.
