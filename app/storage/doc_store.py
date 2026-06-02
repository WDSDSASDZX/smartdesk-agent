"""JSON-backed document store for raw documents and chunk mappings."""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document

from app.utils import config
from app.utils.document_utils import dict_to_document, document_to_dict
from app.utils.hash_utils import file_md5
from app.utils.json_utils import load_json_file, save_json_file


class DocStore:
    """Persist loaded source documents and generated chunk mappings."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir or config.doc_store_path)
        self.raw_dir = self.base_dir / "raw"
        self.chunk_map_dir = self.base_dir / "chunk_map"
        self.index_path = self.base_dir / "index.json"

        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.chunk_map_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_path.exists():
            self._save_index({})

    def _load_index(self) -> Dict[str, Any]:
        return load_json_file(self.index_path, default={}) or {}

    def _save_index(self, data: Dict[str, Any]) -> None:
        save_json_file(self.index_path, data)

    def save_raw_documents(self, file_path: str, raw_docs: List[Document]) -> str:
        """Save loader output and return the file hash."""
        file_hash = file_md5(file_path)
        file_name = os.path.basename(file_path)
        raw_path = self.raw_dir / f"{file_hash}.json"

        payload = {
            "file_hash": file_hash,
            "file_name": file_name,
            "file_path": os.path.abspath(file_path),
            "raw_docs": [document_to_dict(doc) for doc in raw_docs],
        }
        save_json_file(raw_path, payload)

        index = self._load_index()
        record = index.get(file_hash, {})
        record.update({
            "file_hash": file_hash,
            "file_name": file_name,
            "file_path": os.path.abspath(file_path),
            "raw_path": str(raw_path),
            "raw_doc_count": len(raw_docs),
        })
        index[file_hash] = record
        self._save_index(index)
        return file_hash

    def save_chunk_mapping(self, file_path: str, chunk_docs: List[Document]) -> str:
        """Save final chunks and their metadata/source references."""
        file_hash = file_md5(file_path)
        file_name = os.path.basename(file_path)
        chunk_map_path = self.chunk_map_dir / f"{file_hash}.json"

        payload = {
            "file_hash": file_hash,
            "file_name": file_name,
            "file_path": os.path.abspath(file_path),
            "chunk_count": len(chunk_docs),
            "chunks": [
                {
                    "chunk_index": i,
                    **document_to_dict(doc),
                }
                for i, doc in enumerate(chunk_docs)
            ],
        }
        save_json_file(chunk_map_path, payload)

        index = self._load_index()
        record = index.get(file_hash, {
            "file_hash": file_hash,
            "file_name": file_name,
            "file_path": os.path.abspath(file_path),
        })
        record.update({
            "chunk_map_path": str(chunk_map_path),
            "chunk_count": len(chunk_docs),
        })
        index[file_hash] = record
        self._save_index(index)
        return file_hash

    def get_raw_documents(self, file_path: str) -> List[Document]:
        record = self.get_record(file_path)
        if not record or not record.get("raw_path"):
            return []
        raw_path = Path(record["raw_path"])
        if not raw_path.exists():
            return []
        payload = load_json_file(raw_path, default={}) or {}
        return [dict_to_document(item) for item in payload.get("raw_docs", [])]

    def get_chunk_mapping(self, file_path: str) -> Dict[str, Any]:
        record = self.get_record(file_path)
        if not record or not record.get("chunk_map_path"):
            return {}
        chunk_map_path = Path(record["chunk_map_path"])
        if not chunk_map_path.exists():
            return {}
        return load_json_file(chunk_map_path, default={}) or {}

    def get_record(self, file_path: str) -> Optional[Dict[str, Any]]:
        file_hash = file_md5(file_path)
        return self._load_index().get(file_hash)

    def exists(self, file_path: str) -> bool:
        return self.get_record(file_path) is not None


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "sample.txt"
        source.write_text("hello storage", encoding="utf-8")
        store = DocStore(base_dir=str(Path(tmp) / "doc_store"))
        docs = [Document(page_content="hello storage", metadata={"source": str(source)})]
        file_hash = store.save_raw_documents(str(source), docs)
        store.save_chunk_mapping(str(source), docs)
        assert store.exists(str(source))
        assert store.get_raw_documents(str(source))[0].page_content == "hello storage"
        assert store.get_chunk_mapping(str(source))["chunk_count"] == 1
        assert store.get_record(str(source))["file_hash"] == file_hash
        print("DocStore smoke test passed")
