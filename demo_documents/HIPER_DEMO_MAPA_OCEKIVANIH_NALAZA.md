# Hiper-Demo MVP Dokument

Glavni fajl za upload u UI je:

`D:\POSAO\OllamaProjects\assertionGen\demo_documents\HIPER_DEMO_PREDLOG_ZAKONA_MVP.txt`

Mini formalna varijanta za poseban prikaz preranog stupanja na snagu je:

`D:\POSAO\OllamaProjects\assertionGen\demo_documents\HIPER_DEMO_FORMAL_PRERANO_STUPANJE.txt`

Proveren kratak fajl za prikaz “žuti kandidat -> LLM potvrdi konflikt” je:

`D:\POSAO\OllamaProjects\assertionGen\demo_documents\HIPER_DEMO_LLM_KANDIDATI_KRATKO.txt`

## Pokriveni Suštinski Tipovi

Ovaj tekst je napravljen da pogodi tipove koje rule engine trenutno ume da emituje i UI prikaže:

| Rule ID | Tip | Primer u demo tekstu |
| --- | --- | --- |
| `MATERIAL_TEXT_CHANGED_001` | materijalna izmena norme | čl. 5, 12, 16, 19, 20 |
| `DEFINITION_CHANGED_001` | promenjena definicija / osnovni pojam | čl. 3, 18, 20 |
| `NORM_SUBJECT_CHANGED_001` | promenjen adresat / subjekt norme | čl. 11, 14, 22 |
| `COMPETENCE_TRANSFER_001` | preneta/promenjena nadležnost | čl. 6, 12 |
| `DEADLINE_CONFLICT_001` | različit rok | čl. 8, 10, 17, 18, 19 |
| `SANCTION_CHANGED_001` | promenjena sankcija | čl. 16 |
| `POLARITY_OBLIGATION_PROHIBITION_001` | obaveza/zabrana ili dozvola/zabrana | čl. 9, 19 |
| `POLARITY_PERMISSION_PROHIBITION_001` | dozvola nasuprot zabrani | čl. 19 |
| `CONDITION_REMOVED_001` | uklonjen uslov | čl. 9 i čl. 17 su namenjeni da daju slične kandidate |
| `EXCEPTION_REMOVED_001` | uklonjen izuzetak | čl. 19 je namenjen da da slične kandidate, zavisi od retrieval-a |

Napomena: poslednja dva tipa zavise od toga da li retrieval vrati važeću normu sa eksplicitno parsiranim `conditions` / `exceptions`. Zato su dobri za prikaz kandidata, ali ih ne bih obećavao publici kao siguran crveni nalaz bez prethodnog probnog puštanja.

## Kandidati U Glavnom Hiper-Demo Fajlu

Ovi primeri u glavnom fajlu daju dobre `needs_verifier` kandidate u rule-pass proveri. LLM verifier je za zamenu institucije konzervativan, pa ove primere koristi kao prikaz da sistem ume da ostavi nejasne slučajeve u kandidatima, ne kao garantovan “LLM podiže u konflikt”.

| Član | Zašto je kandidat | Zašto LLM treba da ga digne |
| --- | --- | --- |
| čl. 3 | Tekst liči na osnovnu normu o saradnji sa Međunarodnim krivičnim sudom, ali koristi drugi državni organ | Umesto Međunarodnog krivičnog suda ubacuje se Ministarstvo poljoprivrede |
| čl. 22 | Tekst liči na osnovnu normu o saradnji sa Međunarodnim krivičnim sudom, ali koristi drugi državni organ | Umesto Međunarodnog krivičnog suda ubacuje se Ministarstvo finansija |

Član 21 takođe može pokazati dodatni žuti nalaz, ali isti član trenutno dobija i automatski crveni nalaz, pa ga ne treba koristiti kao čist primer za “LLM prelama kandidata”.

## Proveren LLM-Prelama Demo

Za sigurnu demonstraciju uključi `LLM analiza kandidata` i učitaj `HIPER_DEMO_LLM_KANDIDATI_KRATKO.txt`.
Rule-pass na ovom kratkom fajlu daje žute kandidate bez potrebe za generisanjem novih assertion-a preko API-ja. Raniji UI run je za član 10 dao početni rule kandidat `NORM_SUBJECT_CHANGED_001`, a LLM ga je potvrdio kao `changed_competent_institution` konflikt. Najnoviji ciljani QA run je potvrdio da član 11 daje LLM `conflict` protiv važeće norme o nadležnosti Višeg suda.

| Predlog | Važeći tekst | LLM zaključak |
| --- | --- | --- |
| Nadležan je Opštinski sud u Beogradu | Nadležan je Viši sud u Beogradu | isti predmet i ista teritorija, različit nadležni sud |
| Nadležan je Opštinski sud u Beogradu | Nadležno je Više javno tužilaštvo u Beogradu | isti predmet i ista teritorija, druga institucija nadležnosti |
| Nadležno je Ministarstvo finansija | Nadležan je Viši sud u Beogradu | isti predmet i teritorija, ali upravni organ umesto suda |
| Nadležno je Ministarstvo pravde | Nadležan je Viši sud u Beogradu | isti predmet i teritorija, ali drugo telo preuzima sudsku nadležnost |

LLM je namerno konzervativan kod nadležnosti, pa pre javnog nastupa treba pustiti generalku u UI i izabrati nalaze koji su u toj verziji sistema ostali najčistiji za prikaz.

## Pokriveni Formalni Tipovi U Glavnom Fajlu

| Formalni tip | Kako je izazvan |
| --- | --- |
| `article_header_missing_period` | `Član 2` nema tačku |
| `article_numbering_not_starting_at_one` | prvi član je 2 |
| `article_numbering_gap` | preskočeni su brojevi, npr. 4 i 7 |
| `article_numbering_duplicate` | dva puta postoji `Član 5.` |
| `broad_classification_under_20_articles` | postoje šire klasifikacione jedinice, a tekst ima manje od 20 članova |
| `missing_commencement_clause` | nema formule `stupa na snagu` |
| `missing_explanatory_statement` | nema sekcije `Obrazloženje` |
| `effective_date_in_past` | čl. 30: primena od 1. januara 2002. godine |

## Formalni Tip Koji Je Odvojen

`early_commencement_requires_reasoning` traži frazu `stupa na snagu narednog dana/danom/prvog dana`.
To poništava `missing_commencement_clause`, pa je za čist demo stavljen u poseban mini fajl
`HIPER_DEMO_FORMAL_PRERANO_STUPANJE.txt`.

## Prezentaciona Upotreba

1. U UI učitati `HIPER_DEMO_PREDLOG_ZAKONA_MVP.txt`.
2. Kliknuti `Pripremi`, zatim `Pokreni analizu`.
3. Za brzi glavni demo opcija `LLM analiza kandidata` može ostati isključena.
4. Za poseban LLM slide učitati `HIPER_DEMO_LLM_KANDIDATI_KRATKO.txt`, uključiti `LLM analiza kandidata`, pa pokazati kako žuti kandidati dobijaju LLM ocenu.
5. Za formalni slide o preranom stupanju na snagu učitati `HIPER_DEMO_FORMAL_PRERANO_STUPANJE.txt`.

## Važna Presenter Napomena

Ovo nije gold benchmark fajl. Ovo je scenski demo fajl sa mnogo konflikata u jednom tekstu. Namenjen je da prikaže širinu sistema, twisties, highlight razlika, feedback dugmad i formalni/suštinski deo izveštaja.
