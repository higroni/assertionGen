# Pair Baseline Comparison

- compared_at: `2026-07-01T18:29:45Z`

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

## Takeaways

- `tfidf_slots_red` is the best high-precision red-flag mode so far.
- Structured slot values materially improve recall while keeping red precision above 95%.
- `tfidf_candidate` keeps much better precision than `lsa_candidate` at similar recall, but `tfidf_slots_candidate` improves it further.
- LSA compression loses useful lexical/legal distinctions on this dataset; keep it as a documented negative result, not the default.
