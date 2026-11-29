# AssertionGen MK — faze analize propisa

```mermaid
flowchart LR
    subgraph corpus["Priprema referentne baze"]
        source["Lexifina i zvanične dopune"] --> ingest["Uvoz akata"] --> index[("SQLite FTS5")]
    end
    subgraph analysis["Analiza predloga"]
        upload["Učitavanje nacrta"] --> extract["Podela na članove i izdvajanje normi"]
        extract --> retrieve["Pretraga referentnih odredbi"] --> compare["Poređenje lokalnim pravilima"]
        extract --> formal["Formalna provera"]
        compare --> report["Nalazi, citati i izvori"]
        formal --> report
        report --> review["Odluke pravnika"] --> export["Izvoz u Word"]
    end
    index --> retrieve
    compare -.-> shortlist["Lokalno rangiranje kandidata"]
    shortlist -.-> llm["Opciona LLM provera"]
    shortlist -.-> llmExtract["Opciona LLM ekstrakcija normi"]
    llmExtract -.-> llm
    llm -.-> report
```

Pune strelice prikazuju podrazumevani tok iz interfejsa. Isprekidane strelice prikazuju faze koje se uključuju u Podešavanjima.

| Faza | Šta se radi | Tehnologija |
| --- | --- | --- |
| Uvoz propisa | Presek od 9. novembra 2026. i pet naknadno dodatih propisa daju 16.433 akta. Pri uvozu preseka preskočeno je 3.636 akata označenih kao ukinuti. Čuvaju se datumi, statusi i veze do izvora. | Git, Python, Markdown i JSON u [uvozniku](../import_mk_corpus.py) i [uvozniku dopuna](../import_mk_supplement.py) |
| Indeksiranje | Indeks sadrži 160.476 tekstualnih jedinica, od kojih 130.653 imaju oznaku člana. Lokalni semantički indeks sadrži 130.653 vektora (multilingual MiniLM). | SQLite FTS5 i tokenizer `unicode61` |
| Učitavanje nacrta | Učitava se TXT, DOCX, tekstualni PDF ili direktno unet tekst. Formatirani izvorni DOCX čuva se za kasniji izvoz. | Python, ZIP i XML za DOCX, `pypdf` za PDF u [UI-ju](../ui_app.py) |
| Ekstrakcija normi | Tekst se deli na članove i izdvajaju se podržana polja, među kojima su rok, početni događaj, obveznik, obaveza i uslov. | Python `re` i normalizacija u [analizi](../mk_conflict_analysis.py) i [pravilima](../mk_conflict_rules.py) |
| Pretraga kandidata | Precizni upiti po terminima dopunjuju se prefiksima i pravnim pojmovima iz člana. Rezultati se rangiraju i filtriraju prema datumu i statusu izvora. | FTS5 `MATCH`, BM25 i SQL filteri u [analizi](../mk_conflict_analysis.py) |
| Poređenje i formalna provera | Porede se izdvojena polja i pravni kontekst. Zasebna formalna provera u predlogu traži nepravilnu numeraciju, duplikate, nepostojeća interna upućivanja i izostanak klauzule o stupanju na snagu. | [Lokalna pravila](../mk_conflict_rules.py), [pravila o pravnom kontekstu](../mk_legal_context.py) i [strukturna pravila](../mk_formal_review.py) |
| Opciona LLM provera | Lokalno rangiranje pravi uži izbor do četiri već pronađene odredbe po članu. Model proverava parove i citate. Dodatno se može uključiti izdvajanje strukturisanih polja sa citatima pre LLM poređenja. | [Lokalno rangiranje i OpenAI provera](../mk_openai_review.py) |
| Nalazi i pregled | Prikazuju se razlike, razlozi i izvori. Pravnik ocenjuje nalaze. Izvoz u Word zadržava formatiranje i beleži praćene izmene ili komentare prema ishodu. | HTML, CSS, JavaScript, Python i SQLite u [UI-ju](../ui_app.py), [Word izvoz](../word_review.py) |

[Presek Lexifina korpusa](https://github.com/lexifina/north-macedonia-law/tree/85e022cfcc83d67695dcbdadf88f85bfff5cf03e) · [LDBIS](https://ldbis.pravda.gov.mk/)
