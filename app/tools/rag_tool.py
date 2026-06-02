"""Tool wrapper around the RAG pipeline."""

from __future__ import annotations

from app.rag.rag_pipeline import RAGPipeline
from app.tools.base_tool import BaseTool


class RagTool(BaseTool):
    """Expose retrieval-augmented generation through the common tool interface."""

    def __init__(self, pipeline: RAGPipeline | None = None):
        self.pipeline = pipeline or RAGPipeline()

    def run(self, query: str) -> str:
        """Answer the query with retrieval-augmented generation."""
        return self.pipeline.run(query)
