"""Build and query a local vector index for a snapshot of the MK corpus."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
INDEX_VERSION = f"{MODEL}@{REVISION}:mean128-v1"


class Encoder:
    def __init__(self):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
        self.model = AutoModel.from_pretrained(
            MODEL, revision=REVISION, local_files_only=True,
            dtype=torch.float16 if self.device == "cuda" else torch.float32,
        ).to(self.device).eval()

    def encode(self, texts):
        inputs = self.tokenizer(texts, max_length=128, truncation=True, padding=True,
                                return_tensors="pt").to(self.device)
        with self.torch.inference_mode():
            tokens = self.model(**inputs).last_hidden_state.float()
            mask = inputs.attention_mask.unsqueeze(-1)
            return self.torch.nn.functional.normalize((tokens * mask).sum(1)).cpu().numpy()


def corpus_signature(connection):
    meta = dict(connection.execute("SELECT key, value FROM meta WHERE key IN ('source_commit', 'source_as_of', 'source_supplement')"))
    count, last_id = connection.execute("SELECT count(*), max(id) FROM corpus_units").fetchone()
    return json.dumps([meta, count, last_id, INDEX_VERSION], sort_keys=True)


def build(database, output):
    import numpy as np

    encoder = Encoder()
    ids, vectors = [], []
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        signature = corpus_signature(connection)
        rows = connection.execute(
            "SELECT id, act_title, markdown FROM corpus_units WHERE article_num IS NOT NULL ORDER BY id"
        )
        while batch := rows.fetchmany(256):
            ids.extend(row[0] for row in batch)
            texts = [" ".join((title + " " + markdown).split()) for _, title, markdown in batch]
            vectors.append(encoder.encode(texts).astype(np.float16))
            if len(vectors) % 50 == 0:
                print(f"Encoded {len(ids):,} articles", flush=True)

    with NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            np.savez(stream, ids=np.asarray(ids), vectors=np.concatenate(vectors), signature=signature)
        except BaseException:
            stream.close()
            temporary.unlink()
            raise
    temporary.replace(output)
    print(f"Saved {len(ids):,} articles to {output}", flush=True)


class SemanticIndex:
    def __init__(self, database, path):
        import numpy as np

        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
            expected = corpus_signature(connection)
        with np.load(path, allow_pickle=False) as index:
            if index["signature"].item() != expected:
                raise ValueError("Semantic index does not match this corpus snapshot")
            self.encoder = Encoder()
            self.ids = index["ids"]
            self.vectors = self.encoder.torch.as_tensor(index["vectors"], device=self.encoder.device)
            if self.encoder.device == "cpu":
                self.vectors = self.vectors.float()

    def search(self, text, limit=60):
        if not text.strip():
            return []
        torch = self.encoder.torch
        query = torch.as_tensor(self.encoder.encode([text])[0], dtype=self.vectors.dtype, device=self.encoder.device)
        indexes = (self.vectors @ query).topk(min(limit, len(self.ids))).indices.cpu().numpy()
        return self.ids[indexes].tolist()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.database, args.output)
