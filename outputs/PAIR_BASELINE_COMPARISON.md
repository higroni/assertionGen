# Pair Baseline Comparison

- compared_at: `2026-07-01T18:39:59Z`

| baseline | threshold | precision | recall | F1 | accuracy | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| tfidf_red | 0.67237222 | 0.9574 | 0.4545 | 0.6164 | 0.7186 | 4 | 108 |
| tfidf_candidate | 0.36475905 | 0.7449 | 0.9141 | 0.8209 | 0.8015 | 62 | 17 |
| tfidf_f1 | 0.36576407 | 0.7510 | 0.9141 | 0.8246 | 0.8065 | 60 | 17 |
| lsa_red | 0.83907224 | 0.9474 | 0.2727 | 0.4235 | 0.6307 | 3 | 144 |
| lsa_candidate | 0.25016907 | 0.6073 | 0.9293 | 0.7345 | 0.6658 | 119 | 14 |
| lsa_f1 | 0.46813852 | 0.6947 | 0.7929 | 0.7406 | 0.7236 | 69 | 41 |
| tfidf_slots_red | 0.63568079 | 0.9560 | 0.7677 | 0.8515 | 0.8668 | 7 | 46 |
| tfidf_slots_candidate | 0.47200430 | 0.8411 | 0.9091 | 0.8738 | 0.8693 | 34 | 18 |
| tfidf_slots_f1 | 0.50650908 | 0.8794 | 0.8838 | 0.8816 | 0.8819 | 24 | 23 |
| tfidf_structured_fields_red | 0.51993628 | 0.9583 | 0.9293 | 0.9436 | 0.9447 | 8 | 14 |
| tfidf_structured_fields_candidate | 0.47636131 | 0.9317 | 0.9646 | 0.9479 | 0.9472 | 14 | 7 |
| tfidf_structured_fields_f1 | 0.47959100 | 0.9409 | 0.9646 | 0.9526 | 0.9523 | 12 | 7 |

## Takeaways

- `tfidf_structured_fields_red` is the best high-precision red-flag mode so far.
- Structured legal-field tokens materially improve recall while keeping red precision near the target band.
- `tfidf_candidate` keeps much better precision than `lsa_candidate` at similar recall, but structured variants improve it further.
- LSA compression loses useful lexical/legal distinctions on this dataset; keep it as a documented negative result, not the default.
