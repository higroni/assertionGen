# Score-Level Stack Reference

The local UI runtime uses a score-level stack that combines:

- structured TF-IDF/logistic-regression pair score,
- BERTic cross-encoder pair score,
- dev-tuned thresholds.

This is not uploaded as a standalone model repository in v0.1 because the goal of
the public Hugging Face release is to publish a clean, reusable BERTic reranker
and public-safe pair benchmark. The stack report is included as a methodological
reference for portfolio/reproducibility.

## Held-Out Test Result

Selected `f1` / `candidate` stack:

- strategy: `weighted`
- BERT weight: `0.18`
- threshold: `0.5658835946`
- test precision: `0.984211`
- test recall: `0.944444`
- test F1: `0.963918`
- false positives: `3`
- false negatives: `11`

## Interpretation

The stack substantially reduces false positives compared with using the BERTic
score alone or TF-IDF score alone. In the local product pipeline, this score is
stored separately from:

- the rule-engine assessment,
- the LLM verifier assessment,
- the human UI feedback assessment.

That separation is intentional. It keeps the system auditable and prevents a
single model score from being confused with a final legal conclusion.
