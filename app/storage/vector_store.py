"""Vector-store abstraction for SmartDesk knowledge retrieval."""
import math
from pathlib import Path
from typing import Iterable, List, Optional
from langchain_core.documents import Document
from app.llm.embeddings import get_embeddings
from app.utils import config
from app.utils.document_utils import dict_to_document, document_to_dict
from app.utils.hash_utils import text_md5, vector_document_id
from app.utils.json_utils import load_json_file, save_json_file
from langchain_chroma import Chroma

class MemoryRetriever:
    """Retriever facade compatible with LangChain's ``invoke`` shape."""
    def __init__(self, store: "VectorStore", k: int = 4):
        self.store = store
        self.k = k

    def invoke(self, query: str):
        """Return the top-k locally ranked documents."""
        return self.store.similarity_search(query, k=self.k)


class VectorStore:
    """Use Chroma when available and a JSON-backed memory index as fallback."""

    def __init__(
        self,
        # collection_name: Optional[str] = None,
        # persist_directory: Optional[str] = None,
        # embedding_function=None,
    ):
        self.collection_name =config.collection_name
        self.persist_directory = Path(config.persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.embedding_function = get_embeddings()
        self.memory_path = self.persist_directory / "memory_vector_store.json"
        self._memory_docs = self._load_memory_docs()
        self._store = self._build_chroma()

    def _build_chroma(self):
        return Chroma(
                collection_name=self.collection_name,
                persist_directory=str(self.persist_directory),
                embedding_function=self.embedding_function,
            )

    def _load_memory_docs(self) -> list[dict]:
        data = load_json_file(str(self.memory_path), default=[]) or []
        return data if isinstance(data, list) else []

    def _save_memory_docs(self) -> None:
        save_json_file(str(self.memory_path), self._memory_docs)

    @staticmethod
    def _first_reference(metadata: dict) -> dict:
        references = metadata.get("references")
        if isinstance(references, list) and references and isinstance(references[0], dict):
            return references[0]
        return {}

    def _metadata_source(self, metadata: dict) -> str:
        reference = self._first_reference(metadata)
        return str(metadata.get("source") or reference.get("source") or "")

    def _metadata_source_chunk_id(self, metadata: dict):
        reference = self._first_reference(metadata)
        for key_source in (metadata, reference):
            if key_source.get("source_chunk_id") is not None:
                return key_source["source_chunk_id"]
        for key_source in (metadata, reference):
            if key_source.get("chunk_id") is not None:
                return key_source["chunk_id"]
        return 0

    def _doc_id(self, doc: Document) -> str:
        metadata = doc.metadata or {}
        return vector_document_id(
            doc.page_content,
            chunk_hash=str(metadata.get("chunk_hash", "")),
            source=self._metadata_source(metadata),
            source_chunk_id=self._metadata_source_chunk_id(metadata),
        )

    def _add_memory_documents(self, docs: Iterable[Document]) -> int:
        existing_ids = {item["id"] for item in self._memory_docs if "id" in item}
        processed = 0
        added = 0
        for doc in docs:
            processed += 1
            doc_id = self._doc_id(doc)
            if doc_id in existing_ids:
                continue
            self._memory_docs.append({
                "id": doc_id,
                "document": document_to_dict(doc),
                "embedding": self.embedding_function.embed_query(doc.page_content),
            })
            existing_ids.add(doc_id)
            added += 1
        if added:
            self._save_memory_docs()
        return processed

    @staticmethod
    # 余弦相似度计算函数
    def _cosine(left: list[float], right: list[float]) -> float:
        total = sum(a * b for a, b in zip(left, right))
        left_norm = math.sqrt(sum(a * a for a in left)) or 1.0
        right_norm = math.sqrt(sum(b * b for b in right)) or 1.0
        return total / (left_norm * right_norm)

    def add_documents(self, docs: List[Document]) -> int:
        """Add documents to the active vector store."""
        if not docs:
            return 0
        if self._store is not None:
            ids = [self._doc_id(doc) for doc in docs]
            self._store.add_documents(docs, ids=ids)
            if hasattr(self._store, "persist"):
                self._store.persist()
            self._add_memory_documents(docs)
            return len(docs)
        self._store = None
        return self._add_memory_documents(docs)

    def similarity_search(self, query: str, k: int = 4) -> list[Document]:
        """Search documents with Chroma or the offline memory index."""
        if self._store is not None:
            try:
                docs = self._store.similarity_search(query, k=k)
                if docs or not self._memory_docs:
                    return docs
            except Exception:
                self._store = None

        query_embedding = self.embedding_function.embed_query(query)
        scored = []
        for item in self._memory_docs:
            embedding = item.get("embedding") or []
            score = self._cosine(query_embedding, embedding)
            scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)

        docs = []
        for score, item in scored[:k]:
            doc = dict_to_document(item["document"])
            if doc.metadata is None:
                doc.metadata = {}
            doc.metadata["score"] = score
            docs.append(doc)
        return docs

    def as_retriever(self, search_kwargs: Optional[dict] = None):
        """Return a retriever object for RAG pipeline use."""
        kwargs = search_kwargs or {"k": 4}
        return MemoryRetriever(self, k=int(kwargs.get("k", 4)))

    def count(self) :
        """返回去重后的文档总数"""
        return len({item.get("id") for item in self._memory_docs if item.get("id")})
