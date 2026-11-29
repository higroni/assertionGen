# Šira provera kolizija u makedonskim nacrtima

Osam sintetičkih predloga može se pojedinačno učitati u UI. Svaki ima osam članova. Član 1 daje kontekst, članovi 2–7 imaju po jedan bodovani referentni par, a član 8 je završna odredba. Oblasti su biblioteke, javni skupovi, uzbunjivači, matične knjige, pristup informacijama, lične karte, vatrogastvo i oglašavanje duvanskih proizvoda.

U `labels.json` svaki par ima obrazloženje, identifikator akta i broj člana. U `engine_v7.json` je i direktan link na tačnu verziju izvornog člana. Oznaka `text_decision` opisuje odnos prema tom tekstu. Postoje 24 tekstualne kolizije, osam neodređenih slučajeva i 16 kompatibilnih parova. Oznaka `expected` predstavlja očekivanu UI odluku. Kod sedam od osam akata lokalni korpus beleži izmene bez konsolidacije. Zbog toga 21 tekstualnu koliziju očekujemo u kategoriji „Za proveru“. Preostale tri pripadaju kategoriji „Verovatni konflikti“. Status preuzimamo iz fiksirane verzije korpusa. Za pravnu upotrebu potrebna je potvrda verzije člana i nezavisna stručna anotacija.

## Reprodukcija

Iz korena repozitorijuma, u Python okruženju aplikacije:

```sh
python evaluate_mk_edge_cases.py --suite-dir demo_documents/mk_wide_v1 --out demo_documents/mk_wide_v1/engine_v7.json
```

Za direktno poređenje sa LLM-om dodati `--openai` i zadati novi izlazni fajl. Za izdvajanje normi koristiti `--openai-extraction`. Pokretanje bez ovih opcija je lokalno. Raniji skup ostaje podrazumevani kada se izostavi `--suite-dir`.

## Nalaz na engineu v7

Od 32 para koja zahtevaju pažnju, za svih 32 evidentirani su kandidati, ali se tačan ciljni član pojavio za samo devet (28%). Svih devet ostalo je bez nalaza. Na 16 negativnih kontrola nije bilo uzbune. Ukupno nema ni dodatnih neocenjenih nalaza. Tačna odluka u tri kategorije je 16/48, odziv za upozorenja 0/32, a preciznost upozorenja je nedefinisana jer nijedno nije prikazano. Formalni pregled nije predmet bodovanja.

Na primer, pretraga je propustila član o roku za prijavu rođenja kada predlog dopušta ceo mesec (MK-WIDE-19). Vratila je član o teretu dokazivanja za uzbunjivača (MK-WIDE-14) i član o dostupnosti liste javnih informacija (MK-WIDE-26), ali provera nije označila preokret obaveze. Čist negativni rezultat ima različitu težinu kada je odredba stvarno razmotrena (MK-WIDE-28) i kada nije ni pronađena (MK-WIDE-35).

## Redosled eksperimenata

| Korak | Izmena ili ogled | Kako donosimo odluku |
|---|---|---|
| 1. Provera izvora i oznaka | Pravnik proverava par, relevantan stav, izuzetke i verziju na datum nacrta. Prihvatiti i drugu verziju ili ekvivalentan član kada pravnik potvrdi isti pravni osnov. Posebno pregledati svaki novi nalaz van označenih parova. | Voditi odvojene rezultate za tekstualnu neusaglašenost i UI ozbiljnost. Čuvati revizije oznaka uz isti izlaz svih upoređenih sistema. |
| 2. Pronalaženje izvora | Zadržati FTS5 kao osnovu. Dodati upit sa nazivom predloga i predmetom iz člana 1, normalizaciju makedonskih oblika i spajanje reči prelomljenih crticom. Kada predlog eksplicitno citira zakon i član, razrešiti citat direktno. Spojiti rezultate više upita po rangovima. | Na istoj listi pratiti odziv za tačan ili potvrđeno ekvivalentan član na prvih 4, 10 i 20 mesta, uz vreme po dokumentu. Sadašnjih 9/32 meri ceo posmatrani skup kandidata, ne prva četiri. |
| 3. Provera pravila | Dati pravilima poznati referentni član direktno. Raščlaniti aktera, radnju, predmet, obavezu ili dozvolu, negaciju, izuzetak i vremenski okidač. Porediti prvo oblast primene. Mesec čuvati kao kalendarsku jedinicu. Jedan mesec sigurno prelazi 15 dana, a 60 dana i dva meseca traže posebnu procenu. | Bodovati i pozitivan i odgovarajući negativan primer uz garantovanu referencu. Time merimo odlučivanje bez uticaja pretrage. Posebno pratiti prenos nadležnosti naspram poveravanja tehničkog posla. |
| 4. LLM kao proveravalac | Prvo dati modelu iste poznate parove kao pravilima, zatim isti stvarni uži izbor. Tražiti citat sa obe strane, obrazloženje preklapanja oblasti i mogućnost da obe norme važe istovremeno. Za nedostajući kontekst dozvoliti „za proveru“. Modelu ne prosleđivati oznake ni očekivana obrazloženja. | Uporediti engine, engine + sadašnji LLM i engine + novi prompt pri istom modelu i budžetu kandidata. Meriti dodatne ispravne nalaze, lažne uzbune, validnost citata, broj poziva, trošak i trajanje. Za nekonsolidovane tekstove zadržati ograničenje ozbiljnosti. |
| 5. Semantička pretraga i rangiranje | Ako FTS propušta parafraze, dodati eksperiment sa višejezičnim embedding modelom nad istim člancima. Kombinovati sa FTS rezultatima. Zasebno meriti LLM ili lokalni reranker prvih 20 kandidata koji bira četiri za konačnu proveru. | Embedding opravdava složenost ako dovede prethodno nedostupne reference. Reranker opravdava trošak ako reference iz šire liste češće dovede među prve četiri. Za pilot je dovoljan lokalni indeks. |
| 6. Selektivno izdvajanje normi | Pokretati dodatnu LLM ekstrakciju samo za višestruke obaveze, izuzetke ili nejasnu parafrazu. Raniji razvojni ogled je udvostručio broj poziva bez bolje odluke na 24 označena para. | Porediti sa direktnim LLM pregledom pod istim kriterijumima. Uključiti dodatni korak samo gde izmereni dobitak opravdava cenu. |

### Kriterijum za sledeću verziju

Predloženi razvojni prag je da među prvih 20 kandidata stigne najmanje 24/32 ciljnih referenci, a krajnji sistem označi najmanje 16/32 uz najviše jednu uzbunu na 16 označenih negativnih parova. To su ciljevi za narednu iteraciju. Posle svake pojedinačne izmene ponoviti i stari razvojni skup, a dodatne nalaze poslati na ocenu pre izračunavanja preciznosti za ceo dokument.

Pošto smo ovaj skup već dijagnostički otvorili, za procenu spremnosti za korisnike unapred izdvojiti nove kompletne nacrte i zakone iz drugih oblasti. Uključiti čiste dokumente, izmene i dopune, vremenske prelaze, upućivanja između članova i prirodne nacrte uz dozvolu vlasnika. Dva pravnika nezavisno označavaju parove i usaglašavaju razlike pre testa. Zamrznuti verziju korpusa, model, prompt, budžet i oznake. Izvestiti po dokumentu, oblasti i tipu problema, uz raspon između ponovljenih LLM pokretanja i broj dodatnih upozorenja koje pravnik mora da pročita.

## Prvo merenje sa pretragom v8

FTS5 sada kombinuje ranije upite sa pretragom po delovima reči iz člana i kontekstom naslova i prvog člana nacrta. Na širem skupu v7 je našao devet od 32 ciljne reference, a v8 ukupno 22. Među prva četiri kandidata stiže 14, među prvih deset 18, a među prvih dvadeset 21. Na ranijem razvojnom skupu pravila i dalje nalaze 8/14 očekivanih upozorenja, uz 0/10 lažnih uzbuna na kontrolama.

| Širi skup, jedno pokretanje | Označeni pozitivni parovi | Uzbune na negativnim kontrolama |
|---|---:|---:|
| Pravila, redovna pretraga | 0/32 | 0/16 |
| Pravila, unapred zadat referentni član | 0/32 | 0/16 |
| Redovna pretraga i LLM, do četiri kandidata | 9/32 | 0/16 |
| LLM, samo zadati referentni član | 26/32 | 9/16 |

Redovan LLM tok dao je i sedam dodatnih nalaza koji čekaju pravnu ocenu. Direktan test meri odluku kada je pred modelom samo jedan izabrani par, pa se njegov rezultat ne može direktno preneti na tok sa četiri kandidata. U tom testu model je, na primer, pogrešno povezao tehnički pregled vozila sa zakonskom ocenom uslova za rad biblioteke. Za prijavu rođenja sa rokom od mesec dana (MK-WIDE-19) ciljni član je dvanaesti, izvan redovnog izbora za LLM. Sledeći ogled treba da testira rangiranje više kandidata na istom budžetu od četiri i, odvojeno, proveru da li obe obaveze mogu istovremeno da se ispune. Promene oceniti i na novim nacrtima.

Rezultati po paru su u fajlovima engine_v8.json, openai_v8.json i known_pairs_v8.json. Poznate parove ponovo meri komanda:

```sh
python evaluate_mk_known_pairs.py --openai --out demo_documents/mk_wide_v1/known_pairs_v8.json
```

## Rangiranje četiri kandidata i provera kompatibilnosti

Lokalno rangiranje čuva prva dva kandidata iz pretrage. Preostala dva bira prema preklapanju reči iz članova, kontekstu predloga i prvobitnoj poziciji. Broj kandidata i LLM poziva ostaje isti.

| Širi skup, redovan tok | Ciljne reference među četiri poslate | Tačna upozorenja | Uzbune na negativnim kontrolama | Dodatni neocenjeni nalazi |
|---|---:|---:|---:|---:|
| Prethodni redosled i dosadašnji prompt | 14/32 | 9/32 | 0/16 | 7 |
| Novo rangiranje i dosadašnji prompt | 17/32 | 14/32 | 1/16 | 4 |
| Novo rangiranje i stroži prompt | 17/32 | 9/32 | 0/16 | 3 |

U ogledu sa zadatim referentnim članom oba prompta daju 26/32 tačnih upozorenja. Stroži prompt daje 8/16 lažnih uzbuna, a dosadašnji 9/16. U redovnom toku dobitak u broju uzbuna prati pad od pet tačnih upozorenja. Podrazumevani tok koristi novo rangiranje i dosadašnji prompt. Na primeru MK-WIDE-19 tačan referentni član je i dalje izvan prve četiri pozicije.

Rezultati potiču iz po jednog pokretanja na radnim sintetičkim oznakama. Upozorenja van označenih parova čekaju pravnu ocenu. Poređenje je moguće ponoviti istim sintetičkim skupom:

```sh
python evaluate_mk_edge_cases.py --openai --suite-dir demo_documents/mk_wide_v1 --out demo_documents/mk_wide_v1/openai_rerank.json
python evaluate_mk_edge_cases.py --openai --compatibility-check --suite-dir demo_documents/mk_wide_v1 --out demo_documents/mk_wide_v1/openai_rerank_compatibility.json
python evaluate_mk_known_pairs.py --openai --compatibility-check --out demo_documents/mk_wide_v1/known_pairs_compatibility.json
```

Opcija `--legacy-ranking` ponavlja izbor po prvobitnom redosledu pretrage v8.

Na ranijem skupu novo rangiranje sa dosadašnjim promptom daje 10/14 tačnih upozorenja, 1/10 uzbuna na negativnim kontrolama i četiri neocenjena nalaza. Raniji sačuvani LLM rezultat je 10/14, 0/10 i tri neocenjena nalaza. To poređenje obuhvata i prelazak sa pretrage v7 na v8. Stroži prompt uz novo rangiranje na istom skupu daje 9/14, 1/10 i tri neocenjena nalaza.

## Ogled sa lokalnim cross-encoder modelom

BAAI model bge-reranker-v2-m3 (revizija 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e) svaku odredbu nacrta ocenjuje zajedno sa svakim kandidatom iz iste FTS5 liste. Obe metode izuzimaju parove koje su pravila već označila i biraju do četiri člana. Model radi lokalno. Rezultati obuhvataju 48 označenih parova na širem i 24 na ranijem skupu.

| Skup | Pozitivni parovi za LLM | Leksičko rangiranje u prva četiri | Cross-encoder u prva četiri | Dva mesta iz izvornog redosleda + dva po modelu |
|---|---:|---:|---:|---:|
| Širi | 32 | 17 | 21 | 18 |
| Raniji | 6 | 6 | 4 | 6 |

Za širi skup GPU je ocenio 1.886 parova za 21,85 s, a za raniji 1.253 para za 16,37 s. To je vreme rangiranja članova sa oznakama, bez učitavanja modela, FTS i LLM poziva. Član o prijavi rođenja (MK-WIDE-19) prelazi sa 12. mesta u FTS listi na prvo po modelu. Kombinovani izbor ga stavlja na treće mesto.

U Python okruženju sa PyTorchom i Transformers bibliotekom prvo preuzeti fiksiranu reviziju modela:

```sh
python -c "from huggingface_hub import snapshot_download; snapshot_download('BAAI/bge-reranker-v2-m3', revision='953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e', allow_patterns=['*.json','model.safetensors','sentencepiece.bpe.model'])"
python evaluate_mk_cross_encoder.py --suite-dir demo_documents/mk_wide_v1 --suite-dir demo_documents/mk_edge_cases --out demo_documents/mk_wide_v1/cross_encoder.json
python evaluate_mk_edge_cases.py --openai --cross-encoder --suite-dir demo_documents/mk_wide_v1 --out demo_documents/mk_wide_v1/openai_cross_encoder.json
```

U celom toku sa istim LLM promptom i limitom od četiri kandidata, cross-encoder na širem skupu daje 13/32 tačnih upozorenja, 0/16 uzbuna na negativnim kontrolama i tri neocenjena nalaza. Leksička verzija daje 14/32, 1/16 i četiri neocenjena nalaza. Na ranijem skupu brojevi cross-encodera su 9/14, 1/10 i šest neocenjenih nalaza, prema 10/14, 1/10 i četiri kod leksičke verzije. U ovom ogledu bolji odziv rangiranja na širem skupu nije povećao odziv konačne odluke. Cross-encoder je dostupan kroz benchmark opciju. Aplikacija koristi leksičko rangiranje kao podrazumevano. Kombinovani izbor je meren na nivou prve četiri pozicije.

## Grupna provera četiri kandidata i pojedinačna provera prvog

Na oba skupa ponovili smo grupni režim i pokrenuli pojedinačni, uz isti cross-encoder, model i prompt. Grupni i pojedinačni režim imaju po jedan API poziv po članu nacrta. Pojedinačni režim koristi prvog kandidata iz grupne liste. Prve pozicije su proverene u uparenim izveštajima.

| Skup i režim | Tačna upozorenja | Uzbune na negativnim kontrolama | Neocenjeni nalazi | Pozivi |
|---|---:|---:|---:|---:|
| Širi, grupno | 16/32 | 1/16 | 4 | 64 |
| Širi, samo prvi | 15/32 | 0/16 | 4 | 64 |
| Raniji, grupno | 9/14 | 1/10 | 8 | 48 |
| Raniji, samo prvi | 8/14 | 1/10 | 11 | 48 |

Kada je ciljna odredba prva, na širem skupu grupni režim označi 14/18, a pojedinačni 15/18. Na ranijem skupu odnos je 1/3 prema 0/3. Primer prijave rođenja (MK-WIDE-19) oba režima označavaju za proveru. U prethodnom grupnom pokretanju sa istim rangiranjem taj nalaz je izostao. Model, prompt i rangiranje zato sami po sebi ne garantuju ponovljivu odluku.

Simulacija dopunske provere samo za članove bez ikakvog grupnog nalaza dodaje 43 poziva na širem skupu i otkriva još dva označena problema i tri neocenjena nalaza. Na ranijem skupu dodatna 33 poziva daju pet neocenjenih nalaza i nijedan dodatni označeni problem. Obe simulacije imaju isto toliko uzbuna na poznatim negativnim kontrolama kao grupni režim. Grupna provera ostaje podrazumevana.

Za reprodukciju dodati opciju `--top-candidate-only` uz `--openai --cross-encoder`. Sačuvani upareni izlazi imaju sufikse `_group_paired.json` i `_single_paired.json` u oba testna direktorijuma.

## Pretraga zakon → član i lokalni vektorski indeks

Pretraga zakon → član bira do četiri zakona prema terminima iz predmeta nacrta i člana, pa traži odredbe unutar svakog zakona. Kada tekst navodi broj člana i tačan naziv zakona, ta odredba dobija prednost. Vektorska grana koristi lokalni indeks od 129.599 članova. Rezultati se spajaju po poziciji i zadržavaju samo izvore koji prolaze proveru statusa i datuma iz korpusa.

| Pretraga na širem skupu | Prvih 10 | Prvih 20 | Prvih 30 |
|---|---:|---:|---:|
| FTS | 18/32 | 21/32 | 22/32 |
| FTS i zakon → član | 18/32 | 21/32 | 23/32 |
| FTS i vektori | 22/32 | 24/32 | 25/32 |
| Sve tri grane | 21/32 | 24/32 | 26/32 |

Indeks se gradi iz fiksirane lokalne baze. Izlaz sadrži identitet korpusa i verziju enkodera. Git ignoriše vektorsku datoteku. Benchmark koristi ove komande u okruženju sa lokalno keširanim MiniLM modelom:

```sh
python mk_semantic_index.py legal_assertions_mk.db legal_assertions_mk.vectors.npz
python evaluate_mk_edge_cases.py --scoped-retrieval --semantic-index legal_assertions_mk.vectors.npz --suite-dir demo_documents/mk_wide_v1 --out demo_documents/mk_wide_v1/retrieval_hybrid_v9.json
```

Pravilo v9 poredi rokove prijave rođenja ili ličnog imena kada obe odredbe imaju isti predmet i rok teče od rođenja. Mesec koristi konzervativne granice trajanja, pa upozorenje razlikuje sigurno prekoračenje od ishoda koji zavisi od datuma. Na širem skupu daje dva ciljana nalaza uz 0/16 uzbuna na negativnim kontrolama. U proverenih 42 prethodna slučaja rokova, institucija i uslova očekivane odluke se poklapaju. Nove grane pretrage dostupne su kroz opcije benchmarka. Lokalno pravilo primenjuje se u redovnoj analizi.

U jednom pokretanju hibridne pretrage sa cross-encoderom i grupnom LLM proverom dobili smo 18/32 očekivana upozorenja, 0/16 uzbuna na poznatim negativnim kontrolama i dva dodatna neocenjena nalaza. Prethodno upareno grupno pokretanje sa istim cross-encoderom i starom pretragom dalo je 16/32, 1/16 i četiri neocenjena nalaza. Nova konfiguracija uključuje i dva deterministička nalaza o rokovima. Razvojni pragovi od 28/32 pronađenih izvora i 24/32 konačna upozorenja ostaju cilj. Nezavisni skup je pripremljen za stručnu anotaciju.

## Pravila za nadležnosti, izuzetke i obaveze

V10 traži usklađene obrasce u nacrtu i izvoru, uz proveru zakona i konteksta nacrta. Kada nacrt sadrži obrazac nove provere, FTS dodatno traži ključne izraze iz referentne odredbe. Ovo pomaže kada terminologija nacrta i propisa odstupa. U izveštaj ulaze citati obe odredbe.

Provere obuhvataju nadležnost za osnivanje biblioteke i izdavanje lične karte, uslove za obavljanje bibliotečke delatnosti, obavezno obaveštavanje i odobrenje za javne skupove, zaštitu identiteta i sudsku zaštitu uzbunjivača, pristup informacijama, objavu liste informacija, određivanje službenog lica i štampano upozorenje o duvanu. Upozorenja za nekonsolidovane izvore idu na pravnu proveru.

Na širem skupu lokalna pravila daju 14/32 očekivana upozorenja i 0/16 uzbuna na označenim negativnim kontrolama. Pokrivena su sva tri očekivana verovatna konflikta. Na ranijem skupu daju 8/14 i 0/10, kao u v9. Prošle su i 42 ranije regresione provere rokova, nadležnosti i uslova.

Lokalni rezultati su u engine_v10.json. Test je moguće ponoviti komandom:

```sh
python evaluate_mk_edge_cases.py --suite-dir demo_documents/mk_wide_v1 --out demo_documents/mk_wide_v1/engine_v10.json
```

Hibridni prolaz sa grupnom LLM proverom daje 24/32 očekivana upozorenja, prema 18/32 u v9. Na označenim negativnim kontrolama oba prolaza daju 0/16 uzbuna. V10 daje šest dodatnih nalaza za stručnu ocenu, prema dva u v9. Tačan ishod u tri kategorije dobili smo za 40/48 označenih parova. Prvih 30 kandidata sadrži 26/32 ciljna člana, prema razvojnom cilju od 28/32.

To je jedno LLM pokretanje na razvojnom skupu koji je korišćen pri izradi pravila. Nezavisni skup i stručna ocena dodatnih nalaza potrebni su za procenu tačnosti na novim nacrtima. Izlaz je openai_hybrid_v10.json.

## Kontekst nacrta i brojčani pragovi

V11 poredi brojčane pragove nakon provere predmeta i područja primene. Pravilo za prodaju cigareta poredi navršenu starost iz dozvole sa donjom starosnom granicom izvora. Pravilo za vatrogasne jedinice proverava čime je jedinica definisana, da li opština pripada obuhvaćenoj kategoriji i da li je predloženi broj vatrogasaca ispod minimuma. U tri dopunske provere, vrednosti na granici nisu proizvele upozorenje.

Druga semantička pretraga upoređuje član uz naslov i predmet nacrta, dok prva koristi sam član. Najbolje četiri pozicije iz postojeće liste čuvaju se pre dodavanja novih kandidata. Na širem razvojnom skupu nova konfiguracija nalazi 28/32 ciljnih članova među prvih 30, prema 26/32 u v10. Pretraga koja dodaje susedne članove u probnom ogledu daje 26/32.

Lokalna pravila nalaze 16/32 očekivanih upozorenja, prema 14/32 u v10, uz 0/16 uzbuna na označenim negativnim kontrolama. Lokalni rezultat je u retrieval_hybrid_v11.json. Dodatna semantička pretraga dostupna je uz opcije `--semantic-index legal_assertions_mk.vectors.npz --contextual-retrieval`.

U jednom hibridnom prolazu sa LLM-om v11 daje 23/32 očekivana upozorenja i 0/16 uzbuna na označenim negativnim kontrolama. V10 je dao 24/32 i 0/16. Broj dodatnih neocenjenih nalaza je tri u v11, prema šest u v10. V11 dostiže cilj za pretragu. Njegov ukupni odziv u ovom prolazu je ispod cilja od 24/32. Poređenje je razvojno, sa po jednim LLM pokretanjem po konfiguraciji. Na starijem skupu lokalna pravila uz hibridnu pretragu daju 8/14, 0/10 i nalaze svih 14 ciljnih odredbi. Prošle su sve 42 prethodne regresione provere.

## Ponovljivost v10 i v11 uz zamrznute kandidate

Na istih osam nacrta izvršena su po tri prolaza za svaku verziju sa modelom gpt-4.1-mini i 64 poziva po prolazu. Za svaku verziju identični su redosled kandidata za svih osam dokumenata, otisci tekstova i oznake. V10 je reprodukovan bez dve brojčane provere i dodatne semantičke pretrage v11. Između verzija 46 od 64 člana dobilo je potpuno istu listu kandidata u istom redosledu.

| Razvojni skup | Tačna upozorenja po prolazu | Upozorenja u sva tri prolaza | Uzbune na 16 označenih negativnih kontrola | Dodatni neocenjeni nalazi |
|---|---:|---:|---:|---:|
| v10 | 22, 22, 22 | 22 | 0, 0, 0 | 6, 6, 5 |
| v11 | 23, 24, 24 | 22 | 0, 0, 0 | 5, 7, 5 |

Kod v11 odluka se promenila za tri označena para iako je svaki put model dobio iste izvore istim redom. Slučajevi se odnose na teret dokazivanja, istovremeno važenje dve lične karte i obaveznu zaštitnu opremu. V11 je po broju nalaza kandidat za nezavisnu proveru. Broj stabilno otkrivenih upozorenja je isti za obe konfiguracije. Dodatni nalazi još čekaju stručnu ocenu.

Komanda ispod prvo zamrzava listu u prolazu 3. Istu komandu sa opcijama `--run 1` i `--run 2` koristiti za ponavljanja. Ponoviti i za v10.

```sh
python evaluate_mk_repeatability.py v11 --run 3 --suite-dir demo_documents/mk_wide_v1 --semantic-index legal_assertions_mk.vectors.npz --out-dir demo_documents/mk_wide_v1/repeatability
```

Zbirni i pojedinačni rezultati dostupni su u direktorijumu repeatability.

## Regresija na dopunjenom korpusu

Sve ranije determinističke provere su prošle. Rezultat je 14/14 za rokove, 4/4 za nadležnosti i uslove i 24/24 za rokove u korpusu. Dva demo dokumenta daju iste konfliktne parove i iste formalne nalaze sa bazom pre dopune i sa dopunjenom bazom.

| Skup | Lokalna upozorenja ranije i sada | LLM upozorenja ranije → sada | Lažne uzbune LLM-a |
|---|---:|---:|---:|
| Raniji | 8/14 → 8/14 | 10/14 → 9/14 | 1/10 → 2/10 |
| Širi | 16/32 → 16/32 | 23/32 → 23/32 | 0/16 → 0/16 |

Sve pojedinačne lokalne odluke su identične istorijskim rezultatima. Na ranijem skupu dva promenjena LLM ishoda imaju identične liste i redosled kandidata u staroj i dopunjenoj bazi. Uz tri ponavljanja na istim kandidatima granični rok označen je dvaput, a dodatni kanal prijave pogrešno jednom. Na širem skupu promenila su se dva ishoda uz isti zbir. Lista kandidata ostala je ista za 63 od 64 člana prema sačuvanoj listi v11. Do sada neocenjeni LLM nalazi su dva na ranijem skupu i četiri na širem.

Izlazi su regression_current_local.json i regression_current_llm.json u oba direktorijuma. Ciljana ponavljanja su u mk_edge_cases/regression_current_targeted_repeats.json.
