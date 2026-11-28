# AssertionGen MK — faze analize propisa

AssertionGen MK pronalazi relevantne odredbe u makedonskom korpusu i sastavlja nalaze pomoću lokalnih pravila. Pune strelice prikazuju postojeći tok. Isprekidane označavaju predložene primene LLM-a.

```mermaid
flowchart LR
    source["Lexifina korpus"] --> ingest["1. Uvoz propisa"] --> index[("2. SQLite FTS5")]
    upload["3. Učitavanje nacrta"] --> extract["4. Ekstrakcija normi"] --> retrieve["5. Pretraga kandidata"]
    index --> retrieve --> compare["6. Poređenje odredbi"] --> report["8. Nalazi i izvori"] --> review(["Pregled pravnika"])
    upload --> formal["7. Formalna provera"] --> report
    extract -.-> llmExtract["LLM za dopunu ekstrakcije"]
    retrieve -.-> llmRank["LLM za rangiranje kandidata"]
    compare -.-> llmVerify["LLM za proveru spornih parova"]
```

Faze 1 i 2 pripremaju korpus. Faze 3 do 8 pokreću se pri radu na nacrtu. Formalna provera koristi tekst nacrta i radi bez pretrage korpusa.

| Faza | Šta se radi | Tehnologija |
| --- | --- | --- |
| 1. Uvoz propisa | Učitava se presek Lexifina korpusa. Preskaču se akti označeni kao ukinuti i čuvaju se datumi, statusi i veze do izvora. Demo presek od 9. novembra 2026. sadrži 16.428 akata. | Git, Python, Markdown i JSON u [uvozniku](../import_mk_corpus.py) |
| 2. Indeksiranje | U indeks ulaze naslovi, zaglavlja i tekst. Isti presek sadrži 159.422 tekstualne jedinice, uključujući članske i druge delove akata. | SQLite FTS5 i tokenizer `unicode61` u [uvozniku](../import_mk_corpus.py) |
| 3. Učitavanje nacrta | Učitava se TXT, DOCX, tekstualni PDF ili direktno unet tekst. Korisnik može da uredi tekst pre analize. | Python, `zipfile` i XML za DOCX, `pypdf` za PDF u [UI-ju](../ui_app.py) |
| 4. Ekstrakcija normi | Tekst se deli na članove i odredbe i iz njih se izdvajaju podržana polja, među kojima su rok, početni događaj, institucija, obaveza, uslov i izuzetak. | Python `re` i normalizacija u [analizi](../mk_conflict_analysis.py) i [pravilima](../mk_conflict_rules.py) |
| 5. Pretraga kandidata | Precizni upit koristi do pet termina, a dodatni prolaz pretražuje prefikse i poznate pravne pojmove iz celog člana. Rezultati se rangiraju i filtriraju prema datumu i statusu izvora. | FTS5 `MATCH`, BM25 i SQL filteri u [analizi](../mk_conflict_analysis.py), [pravni pojmovi](../mk_legal_context.py) |
| 6. Poređenje odredbi | Porede se izdvojena polja, eksplicitni opseg i podržani parovi različitih formulacija. Na primer, poredi se besplatan uvid sa obaveznim plaćanjem samog uvida. Promena početka roka ili nekonsolidovan izvor mogu zahtevati proveru pravnika. | Python [pravila za rokove](../mk_conflict_analysis.py), [pravila za ostala polja](../mk_conflict_rules.py) i [provera pravnog konteksta](../mk_legal_context.py) |
| 7. Formalna provera | Proveravaju se numeracija, duplikati, interna upućivanja kada je primenljivo i klauzula o stupanju na snagu. | Python `re` i [strukturna pravila](../mk_formal_review.py) |
| 8. Nalazi i pregled | Prikazuju se citati, razlike, razlozi i izvori. Korisnik može da oceni nalaz, izmeni nacrt i ponovo pokrene proveru. | HTML, CSS, JavaScript, Python HTTP server, lokalni SQLite i JSON u [UI-ju](../ui_app.py) |

## Gde LLM može pomoći

1. **Provera spornih parova.** Prvi pilot može proveravati samo nalaze iz taba „Za proveru“. Model dobija nacrt, pronađenu odredbu i njihove citate, pa procenjuje da li uređuju istog obveznika, postupak i uslove. Zaključak treba povezati sa tačnim citatima i ostaviti pravniku na pregled.
2. **Dopuna ekstrakcije.** Kada su obaveza, uslov ili izuzetak raspoređeni kroz više rečenica, model može da predloži strukturisana polja i poveže ih sa izvornim tekstom. Poređenje trajanja i računanje rokova ostaju u kodu.
3. **Dopuna pretrage.** Semantički vektori uz FTS5 mogu pronaći odredbe formulisane drugim rečima. Jezički model može dodatno rangirati objedinjenu listu kandidata. Provera i ponovno rangiranje rade samo nad članovima koji su već pronađeni.

Za pilot treba meriti koliko nerelevantnih nalaza model uklanja, koliko stvarnih kolizija propušta i da li svaki zaključak ima odgovarajući citat.
