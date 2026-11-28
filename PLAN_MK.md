# Plan za AssertionGen na makedonskom

Cilj prvog uvoza su svi dostupni propisi iz Lexifina repozitorijuma, uz preskakanje akata koje izvor označava kao ukinute. Za prezentaciju 2. decembra koristiti kratke, unapred proverene primere na makedonskoj ćirilici. Početna kopija je AssertionGen na commitu `5d411a9`. Sadrži kopiju srpske baze i modele za poređenje sa postojećom verzijom. Makedonski režim dobija zasebnu bazu i traži njenu eksplicitnu konfiguraciju.

## 1. Izabrati i evidentirati izvor

- Koristiti javni [lexifina/north-macedonia-law](https://github.com/lexifina/north-macedonia-law) i zaključati commit SHA. `ACTS.md` je katalog, `data/paths.json` mapira identifikatore na direktorijume, a `data/acts.json` sadrži metapodatke o aktima i vezama sa izmenama. Članovi su zasebni Markdown fajlovi. Uključiti i Ustav i posebnu putanju do Zakona o zaštiti ličnih podataka.
- Uvoznik treba da podrži sve tipove akata, sa izborom po vrsti ili po listi identifikatora. Prvi uvoz obuhvata sve vrste akata iz zaključanog commita osim ukinutih, uključujući zakone, pravilnike, uredbe, odluke i akte o izmenama. Ako je za demo bitna određena oblast, sastaviti spisak osnovnih zakona i povezanih podzakonskih akata na osnovu metapodataka i službenih izvora.
- Kao oblast za proveru uzeti zaštitu ličnih podataka, za koju repozitorijum prikazuje primenjene izmene. Pre prikazivanja pojedinačnih članova proveriti objavu, verziju i izmene u [LDBIS-u Ministarstva pravde](https://ldbis.pravda.gov.mk/Prebaruvanje.aspx) ili u Službenom vesniku.
- Po aktu i članu čuvati identifikator, naslov, broj službenog glasila, oznaku člana i stava, izvorni tekst, putanju i commit na GitHubu, vezu do službenog izvora gde je dostupna i poznate datume važenja. Evidentirati i razlog za svaki preskočeni akt. Tekstovi koji su izmenjeni i nisu konsolidovani ostaju označeni kao takvi. Za demo koristiti odredbe čije je stanje provereno.

## 2. Uvesti i indeksirati zakone

- Napraviti ponovljiv uvoznik koji čita članske Markdown fajlove bez PDF konverzije, odvaja napomene od normativnog teksta i zadržava stabilne identifikatore. Izvorni citati ostaju na makedonskoj ćirilici. Prvi prolaz lokalno upisuje članove i gradi SQLite FTS indeks bez API poziva. Izveštaj o uvozu prikazuje broj preuzetih, indeksiranih i preskočenih akata po vrsti.
- Radni indeks preskače ukinute akte prema oznaci izvora. Za ostale akte čuva status i poznate datume, kako bi analiza mogla da proveri primenljivost na izabrani datum. Starost akta nije kriterijum. Sačuvati veze do zakona o izmenama i po potrebi njihove tekstove kao istoriju. Kod izvornog teksta sa kasnijim izmenama označiti da akt nije konsolidovan i tražiti potvrdu relevantne odredbe pre konačnog nalaza.
- Strukturisane tvrdnje graditi odvojeno od osnovnog indeksa, prvo za prioritetnu oblast i demo primere, a zatim u serijama. Koristiti postojeću AssertionGen šemu sa izvorom, subjektom, radnjom, uslovima, izuzecima, rokom i opsegom. Prilagoditi `load_assertions_to_sqlite.py` i izgraditi `legal_assertions_mk.db`. Pretraga može da vrati i članove iz osnovnog indeksa, uz oznaku da još nemaju strukturisanu tvrdnju. Ponovni uvoz istog commita treba da daje iste identifikatore i broj zapisa.
- U `ui_app.py` i `run_single_proposal_test.py` povezati izbor makedonske baze, a UI istoriju i artefakte analiza čuvati zasebno. U izveštaj uključiti commit korpusa, datum preseka i link do citiranog člana.

## 3. Prilagoditi analizu makedonskom

- U oba parsera podržati `Член`, stavove, tačke, oznake poput `12-а` i upućivanja na druge članove. Za pretragu normalizovati Unicode, razmake i brojeve, uz očuvan izvorni ćirilični tekst. Podesiti pretragu tako da naslov akta i eksplicitna referenca na član pomažu izboru pravog izvora.
- Početi od rokova i nadležnosti. Dodati proverene obrasce poput `во рок од`, `дена` i `надлежен`, uz proveru da li se norme odnose na istog subjekta i postupak. Ako je predlog izričita izmena istog člana, prikazati je kao promenu odredbe. Potencijalni konflikt prikazati kad predlog i druga norma propisuju različite zahteve za isti slučaj.
- Za prezentaciju koristiti lokalna pravila i pretragu. Postojeći BCMS model tretirati kao eksperiment i uključiti ga tek kad poređenje pokaže korist na makedonskim primerima. Opciona LLM provera kandidata ostaje isključena za živi demo.

## 4. Srediti UI i dodati izbor jezika

- Unaprediti vizuelnu hijerarhiju glavnog toka od unosa predloga do nalaza. Istaknuti primarnu akciju, jasno razlikovati potencijalni konflikt, kandidata i formalni nalaz, a izvorni i predloženi tekst prikazati jedan uz drugi kad širina ekrana to dozvoljava. Proveriti čitljivost makedonske ćirilice i kontrast statusa, uključujući tekstualne oznake uz boje.
- Prikazati fazu obrade i napredak tamo gde aplikacija može da ga izmeri, posebno tokom provere kandidata. Za spor ili neuspešan zahtev prikazati jasnu poruku na makedonskom.
- Dodati izbor srpskog i makedonskog jezika sa makedonskim kao podrazumevanim. Izbor menja samo korisnički interfejs, dok oba jezika koriste istu makedonsku bazu. Prevesti korisnički interfejs na makedonsku ćirilicu, uključujući navigaciju, formu, statuse, greške, nalaze, izvore, istoriju i oznake u izveštaju. Zadržati izvorni tekst propisa i predloga u citatima. Proći kroz terminologiju sa govornikom makedonskog.
- Po potrebi prvo skicirati glavne ekrane u Figmi pa primeniti dizajn u lokalnom UI-ju. Zadatak je gotov kad se ceo tok od unosa do izveštaja može prikazati na projektoru na makedonskom, uz čitljive citate i jasne statuse.

## 5. Proveriti kvalitet i spremiti prezentaciju

- Pripremiti 8–10 označenih slučajeva na makedonskom. Uključiti očekivanu razliku u roku, promenu nadležnosti i nekoliko sličnih odredbi koje uređuju drugi postupak ili drugog subjekta. Za svaki zabeležiti očekivani akt, član, citat i ishod. Ogledne izmene jasno označiti kao demonstracione.
- Posebno proveriti da li je pravi član pronađen među kandidatima, da li su oba citata tačna i da li je konačna oznaka opravdana. Za živi prikaz odabrati jedan potvrđen nalaz i jedan negativan primer koji su prošli od uploada do izveštaja. Sačuvati izveštaje za rezervni prikaz.
- Ponoviti iste demo slučajeve nad punim indeksom makedonskih propisa i proveriti da proširenje ne potiskuje očekivani član iz vrha rezultata. Za procenu opšte tačnosti napraviti zaseban, ručno ocenjen skup po oblastima i vrstama konflikta. Pratiti koliko često pretraga nalazi pravi član, preciznost i odziv nalaza, kao i tačnost citata.

**Prvi implementacioni korak.** Uvoz svih dostupnih propisa osim ukinutih pokreće se komandom `python import_mk_corpus.py`. Skripta pravi `legal_assertions_mk.db` iz lokalne Lexifina kopije i beleži njen commit. Zatim proveriti pretragu i pripremiti strukturisane tvrdnje za oblast koja se prikazuje u lokalnom UI-ju.

## Prvi funkcionalni demo

Na lokalnom UI-ju na portu 8788 radi poređenje rokova. Pravilo traži isti tekst oko roka, istu jedinicu i isti tip dana, a prijavljuje razliku u broju. Ako je predlog označen kao izmena ili izvorni tekst zahteva proveru verzije, rezultat ostaje kandidat za pregled. Ovo pravilo još ne pokriva parafraze, nadležnosti i formalne provere.

U mapi demo_documents su tri ogledna fajla. Prvi prikazuje 10 prema 15 dana i otvara mogući sudir. Drugi koristi isti rok i nema nalaz. Treći koristi izmenjeni rok u tekstu označenom kao izmena i otvara kandidata za proveru. Referenca je član 20 Zakona o zaštiti ličnih podataka prema zaključanom preseku korpusa.

## Lokalna pravila za konflikte

Verzija mk-local-conflicts-v2 izveštava o pokrivenosti kataloga. Implementirana pravila i kontekstualni podtipovi pokrivaju 44 od 131 oznake, uz preostale oznake u polju coverage.unimplemented_types. To je pokrivenost pravila, a ne procena tačnosti. Pravila uglavnom porede odredbe čiji se tekst podudara oko relevantnog polja. Novi tipovi su kandidati za proveru sa dva citata i razlikom u polju. Za eventualnu suprotnost Ustavu poredi se eksplicitna obaveza ili dozvola sa zabranom. Šira hijerarhijska i interpretativna analiza traži dodatna pravila, pouzdane izvore i ocenjenu proveru na makedonskim dokumentima.

Četvrti ogledni fajl koristi član 16 Zakona o zaštiti ličnih podataka. Menja eksplicitnu obavezu u zabranu i daje kandidata za proveru.
