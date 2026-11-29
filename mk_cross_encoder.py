"""Local multilingual reranking for Macedonian candidate experiments."""

from mk_openai_review import compact

MODEL = "BAAI/bge-reranker-v2-m3"
REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"


class CrossEncoder:
    def __init__(self):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            MODEL, revision=REVISION, local_files_only=True,
            dtype=torch.float16 if self.device == "cuda" else torch.float32,
        ).to(self.device).eval()

    def rank(self, body, rows):
        proposal = compact(body)[:5000]
        scores = []
        with self.torch.inference_mode():
            for start in range(0, len(rows), 16):
                batch = rows[start:start + 16]
                references = [f"{row['act_title']}\n{compact(row['markdown'])[:2600]}" for row in batch]
                inputs = self.tokenizer(
                    [proposal] * len(batch), references, padding=True,
                    truncation=True, max_length=1024, return_tensors="pt",
                ).to(self.device)
                scores.extend(self.model(**inputs).logits.flatten().float().cpu().tolist())
        order = sorted(range(len(rows)), key=scores.__getitem__, reverse=True)
        return [rows[index] for index in order]
