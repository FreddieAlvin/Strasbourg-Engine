"""Turn every fact paragraph into a vector (semantic search, setups S2 and S3).

Input:  data/processed/paragraphs.jsonl     (src/prepare.py)
Output: data/processed/paragraphs.npy       float32, one row per line of paragraphs.jsonl, unit length (git-ignored)
        data/processed/paragraphs.npy.ids   the paragraph id of each row, so index.py can check the order

Model: BAAI/bge-small-en-v1.5, a bi-encoder with 384 dimensions that reads up to 512 tokens. Cases are far longer
(median about 1,000 words) but paragraphs are short (median 46 words), so almost none is cut off.
The same model encodes the queries (src/semantic.py); the vectors of two models cannot be compared.

Usage:  .venv/bin/python src/embed.py
"""
import json
import time
from pathlib import Path

import numpy as np

from semantic import load_model

ROOT = Path(__file__).resolve().parents[1]
PARAGRAPHS = ROOT / "data" / "processed" / "paragraphs.jsonl"
VECTORS = ROOT / "data" / "processed" / "paragraphs.npy"
IDS = ROOT / "data" / "processed" / "paragraphs.npy.ids"


def main():
    ids, texts = [], []
    with open(PARAGRAPHS, encoding="utf-8") as f:
        for line in f:
            paragraph = json.loads(line)
            ids.append(paragraph["id"])
            texts.append(paragraph["text"])
    model = load_model()
    start = time.time()
    vectors = model.encode(texts, batch_size=128, normalize_embeddings=True, show_progress_bar=True)
    np.save(VECTORS, np.asarray(vectors, dtype=np.float32))
    IDS.write_text("\n".join(ids) + "\n", encoding="utf-8")
    print(f"{len(ids)} paragraphs, {vectors.shape[1]} dimensions, {time.time() - start:.0f}s -> {VECTORS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
