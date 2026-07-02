---
language:
- sr
- bs
- hr
- me
license: other
base_model: classla/bcms-bertic
library_name: transformers
pipeline_tag: text-classification
tags:
- serbian
- legal
- conflict-detection
- reranker
- text-pair-classification
- bertic
- human-in-the-loop
metrics:
- precision
- recall
- f1
- roc_auc
---

# Serbian Legal Conflict Reranker BERTic v0.1

This is a research-preview cross-encoder/reranker for Serbian legal conflict
candidate pairs. It scores whether a proposed legal norm and an existing legal
norm are likely to be in substantive conflict.

The model is intended as one component in a larger legal review pipeline:

1. retrieval finds candidate existing norms,
2. rule-based logic extracts legal differences,
3. this model reranks or filters candidate pairs,
4. an LLM verifier may explain borderline cases,
5. a human reviewer makes the final decision.

It is not a standalone legal expert and must not be used as automated legal
advice.

## Model Details

- Base model: `classla/bcms-bertic`
- Architecture: `ElectraForSequenceClassification`
- Labels:
  - `0`: `no_conflict`
  - `1`: `conflict`
- Input: text pair, using `proposal_text` as text A and `existing_text` as text B.
- Optional evidence-aware formatting appends slot differences and public context
  to the two texts.

## Training Data

The model was trained on `Serbian Legal Conflict Pair Benchmark v0.1`.

Dataset split:

| Split | Rows | Conflict | No conflict |
| --- | ---: | ---: | ---: |
| Train | 1,432 | 712 | 720 |
| Dev | 159 | 79 | 80 |
| Test | 398 | 198 | 200 |

The dataset combines reviewed positive conflict examples, reviewed hard
negatives, and reviewed real no-conflict examples. It is public-safe and excludes
private local paths, API keys, prompts, internal rule ids, full assertion corpus
ids and private UI feedback records.

## Held-Out Test Metrics

Thresholds are tuned on the dev split and then evaluated on the held-out test
split.

| Mode | Threshold | Precision | Recall | F1 | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `red` | 0.923799 | 0.9474 | 0.9091 | 0.9278 | 10 | 18 |
| `candidate` | 0.454037 | 0.9300 | 0.9394 | 0.9347 | 14 | 12 |
| `f1` | 0.266453 | 0.9126 | 0.9495 | 0.9307 | 18 | 10 |

ROC-AUC on the held-out test split: `0.9866`.

## Score-Level Stack

The local product pipeline also evaluates a score-level stack that combines this
BERTic model with a structured TF-IDF/logistic-regression baseline. On the same
held-out test split, the selected weighted stack reached:

- precision: `0.9842`
- recall: `0.9444`
- F1: `0.9639`
- false positives: `3`
- false negatives: `11`

The stack is included as a methodological reference in this release package; the
uploaded model itself is the BERTic cross-encoder.

## Quick Inference

```python
from transformers import AutoModelForSequenceClassification, AutoTokenizer
import torch

model_id = "YOUR_NAMESPACE/serbian-legal-conflict-reranker-bertic-v0.1"
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForSequenceClassification.from_pretrained(model_id)

proposal_text = "Rukovodilac Posebnog odeljenja postavlja se na šest godina."
existing_text = "Rukovodilac Posebnog odeljenja postavlja se na četiri godine."

inputs = tokenizer(proposal_text, existing_text, truncation=True, return_tensors="pt")
with torch.no_grad():
    logits = model(**inputs).logits
score = torch.softmax(logits, dim=-1)[0, 1].item()
print(score)
```

See `inference_example.py` for evidence-aware formatting.

## Limitations

- This is a research-preview model trained on a small benchmark.
- The evaluation set includes reviewed synthetic and semi-synthetic examples.
- The model does not replace legal review by qualified professionals.
- It should be used as a reranking/filtering aid, not as final legal authority.
- Performance on new legal domains, OCR-heavy documents, very long provisions or
  unseen conflict types may differ from the reported benchmark.

## Ethical and Professional Use

Recommended use is human-in-the-loop review, audit support, candidate ranking,
and internal legal AI experimentation. Any production deployment should include
domain expert validation, audit logs, feedback loops, and clear escalation paths.
