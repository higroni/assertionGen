# Pair BERT Comparison

- compared_at: `2026-07-02T05:55:00Z`
- base_model: `classla/bcms-bertic`
- dataset: `public_artifacts/serbian_legal_conflict_pairs_v0_1`

## Test Metrics

| model | mode | precision | recall | F1 | AUC | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|
| BERTic text-only | red | 0.9846 | 0.6465 | 0.7805 | 0.9619 | 2 | 70 |
| BERTic text-only | candidate | 0.7866 | 0.9495 | 0.8604 | 0.9619 | 51 | 10 |
| BERTic text-only | f1 | 0.9344 | 0.8636 | 0.8976 | 0.9619 | 12 | 27 |
| BERTic evidence+context | red | 0.9474 | 0.9091 | 0.9278 | 0.9866 | 10 | 18 |
| BERTic evidence+context | candidate | 0.9300 | 0.9394 | 0.9347 | 0.9866 | 14 | 12 |
| BERTic evidence+context | f1 | 0.9126 | 0.9495 | 0.9307 | 0.9866 | 18 | 10 |

## Reference Sklearn Baseline

The previous strongest baseline, `tfidf_structured_fields_f1`, reached precision `0.9409`, recall `0.9646`, F1 `0.9526`, FP `12`, FN `7` on the same pair-level test split.

## Score Stack Result

The first score-level stack combines structured TF-IDF with evidence-aware BERTic scores. The best dev-tuned F1/candidate stack uses `weighted@bert=0.18` and reaches precision `0.9842`, recall `0.9444`, F1 `0.9639`, FP `3`, FN `11` on the held-out test split.

## Takeaways

- Text-only BERTic is strong as a semantic baseline but loses too much recall at the red threshold.
- Adding evidence slots and public context lifts AUC from `0.9619` to `0.9866` and substantially improves recall/precision balance.
- Evidence BERTic is not yet clearly better than the structured TF-IDF baseline; this is expected because the dataset contains engineered slot differences that linear models can exploit efficiently.
- The public/professional model should be positioned as `BERTic evidence-aware pair reranker`, not as a raw text-only classifier.
- The MVP runtime policy should use a score-level stack rather than replacing structured TF-IDF with BERTic.
