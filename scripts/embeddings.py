"""Turn text into vectors, so that texts with a similar meaning end up close together."""

import os
from pathlib import Path

import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
CACHE_DIR = Path.home() / ".cache" / "uni_ai"


class EmbeddingGenerator:
    """
    A small sentence model that runs on an ordinary CPU, without PyTorch.

    The first run downloads the model (about 90 MB) and keeps a copy. Set
    UNI_AI_EMBEDDING_PATH to a folder that already holds it to work offline.
    """

    def __init__(self, model_name: str = MODEL_NAME):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(
            model_name,
            cache_dir=str(CACHE_DIR),
            specific_model_path=os.environ.get("UNI_AI_EMBEDDING_PATH") or None,
        )

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """One row per text, scaled to length 1 so a dot product is the cosine similarity."""
        vectors = np.array(list(self.model.embed(texts)), dtype=np.float32)
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
