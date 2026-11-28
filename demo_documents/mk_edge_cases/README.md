# AssertionGen MK — testovi na celim nacrtima

Šest fiktivnih predloga na makedonskom imaju po osam članova. Svaki nacrt uređuje novu oblast ili proceduru i sadrži i kontekst i obične odredbe koje ulaze u analizu. Fajlovi su spremni za učitavanje u lokalni UI.

| Nacrt | Šta proverava |
| --- | --- |
| [Jedinstveni nalog za opštinske usluge](01_opstinski_uslugi.txt) | Pravo na ispravku izraženo drugim rečima, zabrana brisanja, različiti primaoci obaveštenja i anonimni podaci |
| [Portal otvorenih opštinskih troškova](02_otvoreni_trosoci.txt) | Isključenje kanala i žalbe, naplata uvida i sličan rok za drugu uslugu |
| [Elektronski postupak u sporovima male vrednosti](03_elektronsko_postapuvanje.txt) | Promena nadležnosti i uslova za odlučivanje, sličan tekst u drugom postupku i kompatibilna dopuna |
| [Revizija lokalnih grantova](04_revizija_lokalni_grantovi.txt) | Ista rečenica u dva različita postupka, razdvojena ovlašćenja i sužavanje mesta državne revizije |
| [Digitalne usluge za zanatlije](05_zanaetciski_uslugi.txt) | Promena nadležnosti, pauza u programu naspram obustave delatnosti, donja naspram gornje granice roka i dodatni kanal objave |
| [Integritet u javnim uslugama](06_integritet_javni_uslugi.txt) | Uslovi prijavljivanja, anonimna statistika i teret dokazivanja uz nekonsolidovan izvor |

[Očekivani ishodi](labels.json) određeni su pre pokretanja engine-a za 24 para člana nacrta i člana iz zaključanog preseka korpusa. Svaki par ima obrazloženje i jednu od tri oznake: `conflict`, `review` ili `none`. Oznaka `review` rezervisana je za neslaganje sa izvorom koji u korpusu nije prečišćen. Ovo su scenariji za tehničku evaluaciju. Recenzija oznaka od strane pravnika i provera važećih verzija propisa tek predstoje.

## Početno merenje

Verzija `mk-local-conflicts-v6` analizirana je nad celim nacrtima. [Rezultati po slučaju](baseline.json) sadrže i poveznice do referentnih članova, SHA-256 testa i korpusni commit. Za prosečan dokument se ovde ne procenjuje učestalost kolizija. Skup namerno izlaže engine težim slučajevima.

| Mera | Rezultat |
| --- | ---: |
| Očekivani verovatni konflikti / za proveru / negativne kontrole | 11 / 3 / 10 |
| Tačno pogođena kategorija | 10/24 |
| Pronađen referentni član kod parova koje treba prijaviti | 1/14 |
| Ispravno prijavljeni parovi | 1/14 |
| Lažno pozitivni među označenim negativnim kontrolama | 1/10 |
| Preciznost / odziv prijave na označenim parovima | 50% / 7,1% |
| Dodatni nalazi izvan označenih parova | 2 |

Pri prijavi se računaju i „Verovatni konflikti“ i „Za proveru“. Tačnost kategorije zahteva poklapanje sa konkretnom očekivanom oznakom. Dva dodatna nalaza odnose se na član 20 Zakona o reviziji instrumenta pretpristupne pomoći. Evidentirani su odvojeno radi ocenjivanja i ne ulaze u gornji obračun preciznosti. Ocenjivanje formalnih pravila van je obuhvata ovog skupa.

Kontrola sa revizijom je najdirektnija. Ista rečenica o deset radnih dana u članu 3 nacrta uređuje opštinsku proveru, a u članu 4 zahtev Državnog zavoda. Engine je ispravno prijavio član 4 i lažno prijavio član 3. Kod preostalih 13 parova koje treba prijaviti, očekivani izvor nije ušao među kandidate za odgovarajući član nacrta.

## Ponovljeno merenje posle optimizacije

Na istoj bateriji, uz nepromenjene oznake i korpus, verzija `mk-local-conflicts-v7` pronašla je 14/14 očekivanih izvora i ispravno prijavila 8/14 parova (sedam verovatnih konflikata i jedan za proveru). Pogođena je tačna kategorija u 18/24 slučaja. Svih deset negativnih kontrola ostalo je bez nalaza. [Rezultati po slučaju](optimized_v7.json)

Drugi prolaz FTS5 koristi prefikse, termine iz člana i ručno definisane pravne pojmove. Provera opsega razdvaja eksplicitno označene vrste revizije. Pravila za poređenje različitih formulacija pokrivaju ograničen broj pravnih obrazaca. Ova baterija je korišćena za razvoj pravila. Rezultat treba ponoviti na nezavisnom skupu.

## Ponovljivo poređenje

Iz korena repozitorijuma pokrenuti:

```powershell
python evaluate_mk_edge_cases.py --out _tmp/mk-edge-baseline.json --write-reports _tmp/mk-edge-baseline
```

Za buduću verziju engine-a sa LLM-om koristiti iste ulazne TXT fajlove i zaključani korpus. U direktorijum s rezultatima sačuvati po jedan MK JSON izveštaj za svaki nacrt, sa istim imenom kao TXT i ekstenzijom `.json`. Evaluator očekuje postojeću strukturu iz `conflict_report.json`, uključujući identitet algoritma, korpusni commit i statuse `conflict`, `needs_verifier` ili `none` za nalaze.

```powershell
python evaluate_mk_edge_cases.py --reports-dir _tmp/mk-edge-llm --out _tmp/mk-edge-llm.json
```

Za izolovanje efekta LLM provere zadržati isti skup kandidata, pa posebno izmeriti varijantu sa proširenom pretragom. Uz spoljne izveštaje evaluator ocenjuje odluke. Za poređenje pretrage treba zabeležiti i listu pronađenih izvora pre odluke. Oznake ne treba uključivati u prompt. Pre podešavanja sistema na ovom skupu treba odvojiti drugi skup za završnu proveru.
