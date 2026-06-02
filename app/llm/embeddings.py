"""Embedding model factory with an offline fallback."""

from __future__ import annotations

import hashlib
import math
import os
from typing import Iterable, List
from app.utils import config


class LocalHashEmbeddings:
    """Deterministic lightweight embeddings for offline demos and tests."""

    def __init__(self, dimension: int = 384):
        self.dimension = dimension

    def _embed(self, text: str) -> List[float]:
        vector = [0.0] * self.dimension
        tokens = list(text or "")
        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.md5(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

    def embed_documents(self, texts: Iterable[str]) -> List[List[float]]:
        """Embed a batch of document strings."""
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> List[float]:
        """Embed one query string."""
        return self._embed(text)


def get_embeddings():
    """Return DashScope embeddings when configured, otherwise local embeddings."""
    api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("DASH_SCOPE_API_KEY")
    if api_key:
        try:
            from langchain_community.embeddings import DashScopeEmbeddings

            return DashScopeEmbeddings(model=config.embedding_model_name)
        except Exception:
            pass
    return LocalHashEmbeddings()
