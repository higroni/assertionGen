# Pair Score Stack Evaluation

- evaluated_at: `2026-07-02T05:59:58Z`
- tfidf_model: `outputs\pair_structured_fields_baseline_v1\tfidf_structured_fields_logreg.joblib`
- bert_model_dir: `outputs\pair_bertic_evidence_v0_1\model`
- target_precision: 0.95
- target_recall: 0.95

## Selected Dev-Tuned Modes

| selected_for | blend | dev precision | dev recall | dev F1 | test precision | test recall | test F1 | test FP | test FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| red | weighted@bert=0.16 | 0.9872 | 0.9747 | 0.9809 | 0.9791 | 0.9444 | 0.9614 | 4 | 11 |
| candidate | weighted@bert=0.18 | 1.0000 | 0.9747 | 0.9872 | 0.9842 | 0.9444 | 0.9639 | 3 | 11 |
| f1 | weighted@bert=0.18 | 1.0000 | 0.9747 | 0.9872 | 0.9842 | 0.9444 | 0.9639 | 3 | 11 |

## Reference Single Scores

| score | mode | test precision | test recall | test F1 | FP | FN |
|---|---|---:|---:|---:|---:|---:|
| tfidf | red | 0.9583 | 0.9293 | 0.9436 | 8 | 14 |
| tfidf | candidate | 0.9317 | 0.9646 | 0.9479 | 14 | 7 |
| tfidf | f1 | 0.9409 | 0.9646 | 0.9526 | 12 | 7 |
| bert | red | 0.9474 | 0.9091 | 0.9278 | 10 | 18 |
| bert | candidate | 0.9257 | 0.9444 | 0.9350 | 15 | 11 |
| bert | f1 | 0.9126 | 0.9495 | 0.9307 | 18 | 10 |

## Interpretation

- The stack is selected only on the dev split; test metrics are held-out.
- Use `selected_for=red` when the product needs high precision; this selector prioritizes dev F0.5 after meeting the precision target.
- Use `selected_for=candidate` when the UI should surface likely conflicts for human review.
- The current stack beats both individual scores on held-out F1 and substantially reduces false positives versus structured TF-IDF F1 mode.
