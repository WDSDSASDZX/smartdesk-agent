"""End-to-end ingestion pipeline."""
from dataclasses import dataclass
from typing import List, Optional
from langchain_core.documents import Document
from app.ingestion.cleaner import clean_documents
from app.ingestion.dedup import dedup_documents
from app.ingestion.loader import load_file
from app.ingestion.registry import FileRegistry
from app.ingestion.splitter import TextSplitter
from app.storage.doc_store import DocStore
from app.storage.vector_store import VectorStore

@dataclass
class IngestionResult:
    file_path: str
    file_hash: str
    skipped: bool
    raw_count: int
    cleaned_count: int
    chunk_count: int
    stored_count: int

class IngestionPipeline:
    """Coordinate ingestion components behind one reusable interface."""

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        doc_store: Optional[DocStore] = None,
        registry: Optional[FileRegistry] = None,
        splitter: Optional[TextSplitter] = None,
    ):
        self.vector_store = vector_store or VectorStore()
        self.doc_store = doc_store or DocStore()
        self.registry = registry or FileRegistry()
        self.splitter = splitter or TextSplitter()

    @staticmethod
    #文档验证
    def _validate_docs(stage: str, docs: List[Document]) -> None:
        #1.判断是不是列表
        if not isinstance(docs, list):
            raise TypeError(f"{stage} must return a list of Document objects")
        for i, doc in enumerate(docs):
            #2.判断里面的元素是不是Document
            if not isinstance(doc, Document):
                raise TypeError(f"{stage}[{i}] is not a Document")
            if doc.metadata is None:
                doc.metadata = {}
#处理单个文件
    def ingest_file(self, file_path: str, force: bool = False) -> IngestionResult:
        """Ingest one file. Existing files are skipped unless force=True."""
        #1.调用文件注册表的file_hash方法，计算文件内容的哈希值
        file_hash = self.registry.file_hash(file_path)
        if not force and self.registry.is_ingested(file_path):
            record = self.doc_store.get_record(file_path) or {}
            return IngestionResult(
                file_path=file_path,
                file_hash=file_hash,
                skipped=True,
                raw_count=int(record.get("raw_doc_count", 0) or 0),
                cleaned_count=0,
                chunk_count=int(record.get("chunk_count", 0) or 0),
                stored_count=0,
            )

        raw_docs = load_file(file_path)
        self._validate_docs("load_file", raw_docs)
        self.doc_store.save_raw_documents(file_path, raw_docs)

        cleaned_docs = clean_documents(raw_docs)
        self._validate_docs("clean_documents", cleaned_docs)

        chunk_docs = self.splitter.split_documents(cleaned_docs)
        self._validate_docs("split_documents", chunk_docs)

        final_docs = dedup_documents(chunk_docs)
        self._validate_docs("dedup_documents", final_docs)
        if not final_docs:
            raise ValueError(f"No valid chunks generated from file: {file_path}")

        self.doc_store.save_chunk_mapping(file_path, final_docs)
        stored_count = self.vector_store.add_documents(final_docs)
        if stored_count != len(final_docs):
            raise RuntimeError(
                f"Vector store wrote {stored_count} chunks, expected {len(final_docs)}"
            )

        self.registry.register(
            file_path,
            raw_count=len(raw_docs),
            cleaned_count=len(cleaned_docs),
            chunk_count=len(final_docs),
            stored_count=stored_count,
            vector_store=getattr(self.vector_store, "collection_name", None),
        )
        return IngestionResult(
            file_path=file_path,
            file_hash=file_hash,
            skipped=False,
            raw_count=len(raw_docs),
            cleaned_count=len(cleaned_docs),
            chunk_count=len(final_docs),
            stored_count=stored_count,
        )


def process_and_ingest(
    file_path: str,
    vector_store: Optional[VectorStore] = None,
    force: bool = False,
) -> int:
    """Compatibility helper used by upload/API code. Returns stored chunk count."""
    result = IngestionPipeline(vector_store=vector_store).ingest_file(file_path, force=force)
    return result.stored_count



