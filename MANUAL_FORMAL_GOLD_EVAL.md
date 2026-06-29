# Manual Formal Review Gold Evaluation

- gold: `manual_formal_gold.json`

## Summary

| Metric | Value |
| --- | ---: |
| tp | 17 |
| fp | 4 |
| fn | 0 |
| precision | 0.8095 |
| recall | 1.0 |

## By Type

| Type | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| `article_numbering_duplicate` | 1 | 0 | 0 | 1.0 | 1.0 |
| `article_numbering_gap` | 1 | 0 | 0 | 1.0 | 1.0 |
| `broad_classification_under_20_articles` | 1 | 1 | 0 | 0.5 | 1.0 |
| `early_commencement_requires_reasoning` | 1 | 0 | 0 | 1.0 | 1.0 |
| `effective_date_in_past` | 5 | 0 | 0 | 1.0 | 1.0 |
| `missing_commencement_clause` | 1 | 0 | 0 | 1.0 | 1.0 |
| `missing_explanatory_statement` | 6 | 1 | 0 | 0.8571 | 1.0 |
| `possible_text_omission` | 1 | 2 | 0 | 0.3333 | 1.0 |

## Documents

| Doc | Expected | Predicted | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 000084k | 9 | 9 | 9 | 0 | 0 | 1.0 | 1.0 |
| 000215k | 1 | 1 | 1 | 0 | 0 | 1.0 | 1.0 |
| 000218k | 0 | 3 | 0 | 3 | 0 | 0.0 |  |
| 000262k | 2 | 2 | 2 | 0 | 0 | 1.0 | 1.0 |
| 000332k | 2 | 2 | 2 | 0 | 0 | 1.0 | 1.0 |
| 000505k | 1 | 1 | 1 | 0 | 0 | 1.0 | 1.0 |
| 000517k | 2 | 3 | 2 | 1 | 0 | 0.6667 | 1.0 |

## Details

### False Positives `000218k`
- article `-`, type `missing_explanatory_statement`, methodology `Član 66` - Uz predlog propisa dostavlja se obrazloženje; u ulaznom tekstu nije prepoznata sekcija obrazloženja.
- article `8`, type `possible_text_omission`, methodology `Član 34 i Član 35` - Tekst predloga izgleda kao početak važeće norme, ali važeća norma ima dodatni nastavak.
- article `10`, type `possible_text_omission`, methodology `Član 34 i Član 35` - Tekst predloga izgleda kao početak važeće norme, ali važeća norma ima dodatni nastavak.

### False Positives `000517k`
- article `-`, type `broad_classification_under_20_articles`, methodology `Član 26` - Propis koji sadrži manje od 20 članova, po pravilu, ne sadrži šire klasifikacione jedinice.
