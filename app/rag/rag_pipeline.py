"""Retrieval-augmented generation pipeline."""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.llm.llm_factory import get_chat_model
from app.rag.retriever import RetrieverService


class RAGPipeline:
    """Retrieve relevant documents and answer from grounded context."""

    def __init__(self, retriever_service: RetrieverService | None = None, llm=None):
        self.retriever_service = retriever_service or RetrieverService()
        self.llm = llm if llm is not None else get_chat_model()
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", "你是严谨的知识库助手。只能基于参考材料回答，材料不足时说明不足。"),
            ("system", "参考材料:\n{context}"),
            ("user", "{input}"),
        ])

    def _format_docs(self, docs: list[Document]) -> str:
        """Convert retrieved documents into a readable context block."""
        if not docs:
            return "没有检索到参考材料。"

        parts = []
        for index, doc in enumerate(docs, start=1):
            source = self._source_label(doc)
            parts.append(f"[{index}] 来源: {source}\n内容: {doc.page_content}")
        return "\n\n".join(parts)

    def _source_label(self, doc: Document) -> str:
        """Extract a human-readable source label from direct or dedup metadata."""
        metadata = doc.metadata or {}
        if metadata.get("file_name") or metadata.get("source"):
            return metadata.get("file_name") or metadata.get("source")
        references = metadata.get("references")
        if isinstance(references, list) and references:
            first = references[0] or {}
            return first.get("file_name") or first.get("source") or "unknown"
        return "unknown"

    def _offline_answer(self, query: str, docs: list[Document]) -> str:
        """Return a deterministic answer when no online LLM is configured."""
        if not docs:
            return "知识库中暂未检索到相关材料，请先上传资料或补充问题背景。"

        snippets = []
        for index, doc in enumerate(docs[:3], start=1):
            text = doc.page_content.strip().replace("\n", " ")
            if len(text) > 180:
                text = text[:180] + "..."
            source = self._source_label(doc)
            snippets.append(f"{index}. {text}（来源：{source}）")
        return "根据当前知识库检索结果，可参考：\n" + "\n".join(snippets)

    def run(self, query: str) -> str:
        """Retrieve context and generate an answer."""
        docs = self.retriever_service.retrieve(query)
        if self.llm is None:
            return self._offline_answer(query, docs)

        context = self._format_docs(docs)
        chain = self.prompt | self.llm | StrOutputParser()
        try:
            return chain.invoke({"input": query, "context": context})
        except Exception as exc:
            fallback = self._offline_answer(query, docs)
            return f"{fallback}\n\n模型调用失败，已使用离线回答兜底：{exc}"


def answer_query(query: str, vector_store=None, llm=None) -> str:
    """Compatibility helper for older tool wrappers."""
    retriever_service = RetrieverService(vector_store=vector_store) if vector_store else None
    return RAGPipeline(retriever_service=retriever_service, llm=llm).run(query)
