"""Retriever service backed by the configured vector store."""

from __future__ import annotations

from app.storage.vector_store import VectorStore


class RetrieverService:
    """Expose vector-store retrieval behind a small service class."""

    def __init__(self, vector_store: VectorStore | None = None, k: int = 4):
        self.vector_store = vector_store or VectorStore()
        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": k})

    def retrieve(self, query: str):
        """Return documents relevant to the query."""
        return self.retriever.invoke(query)
