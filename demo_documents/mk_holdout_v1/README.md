# Stručna ocena makedonskih nacrta

Otvorite [Excel obrazac za stručnu ocenu](Strucna_ocena_nacrta.xlsx). Prvi list sadrži tekst svih 72 člana iz 12 nacrta. Drugi list sadrži uputstvo i popunjen primer.

Za svaki član pravnik utvrđuje koja odredba postojećeg propisa uređuje isto pitanje. U obrazac upisuje propis, član i stav, izvor ili verziju, ocenu i kratko obrazloženje. Ako ima više relevantnih odredbi, koristi zaseban red za svaku. Ako posle pregleda nema uporedive odredbe, beleži šta je proverio. Prazna ocena označava red koji čeka pregled.

Prvo se radi pravna ocena nacrta, pa se ocene upoređuju sa upozorenjima aplikacije. Dodatna upozorenja aplikacije takođe prolaze stručni pregled. Tako merimo propuštene kolizije i lažne uzbune.

## Tehnički unos

Popunjeni radni list, oznake stručne ocene i rezultati po pojedinačnim parovima čuvaju se lokalno. Repo sadrži obrazac, sintetičke nacrte, uputstvo i zbirne brojeve.

Sadržaj 12 dokumenata fiksiran je u manifestu. Nakon stručne ocene podatke iz Excela prenosimo u labels.json. Predložak se nalazi u labels.template.json. Svaki izvorni par sadrži document, proposal_article, reference_act, reference_article, expected, scenario i id. Rezultati pravne ocene mapiraju se na conflict, review i none kada postoji konkretan referentni par. Nedovoljno podataka beleži se za naknadnu proveru.

```sh
python evaluate_mk_edge_cases.py --suite-dir demo_documents/mk_holdout_v1 --out holdout_baseline.json
```

## Rezultat dostavljene stručne ocene

Dostavljeni Excel sadrži 83 ocene i pokriva svih 72 člana. Njih 68 povezano je sa tačno određenim propisom i članom u fiksiranoj verziji korpusa. Prilikom povezivanja provereni su tekst člana nacrta, naziv propisa ili identifikator LDBIS i broj člana. Pravne ocene preuzete su iz dostavljenog obrasca.

Upareni skup ima osam oznaka Kolizija, 13 oznaka Potrebna provera i 47 oznaka Nema kolizije. Još 14 redova upućuje na pet propisa kojih nema u korpusu. U tih 14 redova su četiri kolizije, četiri potrebne provere i šest negativnih ocena. Jedan dodatni red ima oznaku Nedovoljno podataka. Lista je u annotation_import.json. Povezivanje važi na nivou člana. Podudarnost svakog stava i pravne verzije sa onom koju je ocenjivač koristio treba proveriti pri analizi pojedinačnih nalaza.

| Režim | Nađene ciljane reference za upozorenja | Upozorenja na ocenjenim pozitivnim parovima | Dodatni neocenjeni nalazi |
|---|---:|---:|---:|
| Standardni lokalni | 2/21 | 0/21 | 0 |
| Lokalni hibridni | 2/21 | 0/21 | 0 |
| Hibridni sa cross-encoderom i LLM-om | 2/21 | 0/21 | 6 |

U punom toku LLM je dobio obe pronađene ciljne odredbe i izostavio upozorenje. Preostalih 19 pozitivnih parova prisutno je u korpusu, ali ih pretraga nije vratila. Još osam pozitivnih redova upućuje na propise van korpusa. Šest dodatnih nalaza odnosi se na parove bez dostavljene ocene. Oni tek treba da se provere kao moguće alternativne reference ili lažne uzbune.

Rezultati po paru nalaze se u holdout_local.json, holdout_hybrid_local.json i holdout_hybrid_llm.json. LLM merenje obuhvata jedan završen prolaz.

## Dopuna korpusa

Lokalni korpus dopunjen je sa pet zakona i 1.054 izdvojena člana. Povezane su sve 14 ranije nedostupne reference iz stručne ocene. Dopunjeni skup ima 82 para. Jedan red sa ocenom Nedovoljno podataka i dalje čeka razjašnjenje. Istorijska ocena od 68 parova dostupna je u labels.base.json. Manifest povezivanja za novu ocenu je annotation_supplement.json.

| Zakon | Članova | Verzija upisana u bazu |
|---|---:|---|
| Zaštita potrošača | 226 | Izvorni tekst 236/2022 |
| Poštanske usluge | 95 | Neslužbeni prečišćeni tekst Agencije za pošte kroz 37/2025 |
| Socijalna zaštita | 393 | Službeni prečišćeni tekst 32/2024. Izmena 192/2025 ostaje zaseban izvor za proveru. |
| Zdravstveno osiguranje | 110 | Redakcijski tekst zaključno sa 142/2016. Noviji dokument FZO kroz 154/2025 korišćen je za proveru relevantnog člana 29. |
| Autorsko i srodna prava | 230 | Neslužbeni prečišćeni tekst kroz 27/2016. Izmena 87/2025 dostupna je kao zaseban akt u osnovnom korpusu. |

Datoteka data/mk_supplement/acts.json sadrži otiske izvora i izvučene članove sa vezama do stranica. PDF izvori su dostupni na adresama zabeleženim uz propise. Importer ažurira SQLite i FTS u jednoj transakciji. Rezervna kopija baze pre dopune je legal_assertions_mk_before_supplement.db. Obnovljeni vektorski indeks sadrži 130.653 člana i vezan je za otisak dopunjenog korpusa.

Pri izdvajanju poštanskog teksta iz PDF-a nedostaju čl. 17 i 20. Zdravstveni tekst ima dva para istih oznaka 86-a i 86-b. Te odredbe čekaju proveru i dopunu iz odgovarajućih izdanja. Svih 14 referenci iz dostavljene ocene je u bazi.

Na dopunjenoj bazi standardna lokalna pretraga vraća 3/29 referenci za očekivana upozorenja, a hibridna 4/29. Lokalna pravila daju 0/29 u oba režima. Rezultati su u holdout_supplement_local.json i holdout_supplement_hybrid.json.

## Provera sa unapred datim referentnim članom

Za svaki od 82 ocenjena para model je dobio ceo član nacrta, ceo referentni član iz dopunjene baze i kontekst nacrta. Očekivane ocene i obrazloženja iz Excela korišćeni su za bodovanje. Pravila su takođe dobila unapred poznate parove.

| Režim | Kolizije označene za proveru | Potrebne provere označene | Uzbune na negativnim kontrolama |
|---|---:|---:|---:|
| Lokalna pravila | 0/12 | 0/17 | 0/53 |
| LLM sa dosadašnjim promptom | 4/12 | 4/17 | 10/53 |
| LLM sa strožim promptom | 3/12 | 6/17 | 9/53 |

Četiri upozorenja iz dosadašnjeg prompta imaju obrazloženje koje izričito opisuje odredbe kao usklađene. Trenutni izlaz prihvata validan citat i obrazloženje u listi upozorenja. Za sledeći ogled predviđena je eksplicitna odluka za svaki par, uz prikaz upozorenja prema odluci.

Među prvih 30 kandidata hibridna pretraga nalazi bar jedan član odgovarajućeg zakona u 17/29 pozitivnih parova. U 4/29 nalazi tačan član. To ostavlja 12 promašaja na nivou zakona i 13 na nivou člana unutar nađenog zakona. Ovaj test je rađen na istim nacrtima i dopunjenom korpusu. Brojke predstavljaju po jedan LLM prolaz po režimu, a pojedini referentni tekstovi u korpusu stariji su od verzija iz stručne ocene.

Izlazi su holdout_known_pairs.json, holdout_known_pairs_compatibility.json i holdout_law_article.json.

## Eksplicitna odluka i numerisani citati

Eksperimentalni izlaz zahteva po jednu odluku za svaki referentni član. Usklađeni i neprimenljivi parovi prolaze bez upozorenja. Za koliziju ili osnov za proveru model mora dati obrazloženje i citate. Duplikati, nedostajuća odluka i nevažeći citati ne proizvode upozorenje za taj par.

| Provera sa unapred datim referentnim članom | Očekivana upozorenja | Uzbune na označenim negativnim kontrolama | Odbijeni nalazi |
|---|---:|---:|---:|
| Dosadašnji prompt | 8/29 | 10/53 | 12 |
| Eksplicitna odluka i citat iz modela | 3/29 | 0/53 | 5 |
| Eksplicitna odluka i numerisani odlomci | 5/29 | 0/53 | 0 |

U prvoj verziji sa eksplicitnom odlukom pet dodatnih odluka o upozorenju pripada očekivanim pozitivnim parovima, ali model nije vratio citate koje validator prihvata. Sa numerisanim odlomcima aplikacija preuzima tekst direktno iz izvora, a odlomak još treba pravno proveriti. Brojke potiču iz po jednog prolaza. Postojeći prompt ostaje podrazumevani zbog nižeg odziva novih režima.

Za ponavljanje koristiti evaluate_mk_known_pairs.py uz opcije `--openai --full-text` i jedan od režima `--explicit-verdict` ili `--numbered-evidence`. Rezultati su u holdout_known_pairs_verdict.json i holdout_known_pairs_numbered.json.

U grupnoj proveri potvrđen je identičan redosled kandidata. Uporedivi rezultat obuhvata 11 od 12 nacrta. Nacrt 05.txt izostavljen je jer režim sa eksplicitnom odlukom ni posle ponavljanja nije završio obradu. Na 11 nacrta oba režima daju 1/25 očekivanih upozorenja i 0/49 uzbuna na označenim kontrolama. Dosadašnji prompt daje tri dodatna neocenjena upozorenja, a režim sa eksplicitnom odlukom jedno. Zbir je u holdout_group_verdict_comparison.json.
