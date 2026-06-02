"""LangChain Document conversion helpers."""

import json
from pathlib import Path
from typing import Any, Dict, List

from langchain_core.documents import Document

from app.utils.json_utils import json_safe


def document_to_dict(doc: Document) -> Dict[str, Any]:
    """Convert a LangChain Document to a JSON-safe dictionary."""
    return {
        "page_content": doc.page_content,
        "metadata": json_safe(doc.metadata or {}),
    }


def dict_to_document(data: Dict[str, Any]) -> Document:
    """Convert a dictionary back to a LangChain Document."""
    return Document(
        page_content=data.get("page_content", ""),
        metadata=data.get("metadata", {}) or {},
    )


def json_value_to_text(value: Any) -> str:
    """Convert a JSON value into text suitable for embedding."""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=2)


def json_to_documents(data: Any, *, file_path: str = "") -> List[Document]:
    """Convert common JSON shapes into readable Documents."""
    file_stem = Path(file_path).stem if file_path else ""

    def make_doc(value: Any, metadata: Dict[str, Any]) -> Document:
        if file_stem:
            metadata["file_stem"] = file_stem
        return Document(page_content=json_value_to_text(value), metadata=metadata)

    if isinstance(data, list):
        return [
            make_doc(item, {"json_path": f"$[{i}]"})
            for i, item in enumerate(data)
        ]

    if isinstance(data, dict):
        for key in ("quiz", "items", "data", "records", "documents"):
            value = data.get(key)
            if isinstance(value, list):
                return [
                    make_doc(item, {"json_path": f"$.{key}[{i}]", "json_key": key})
                    for i, item in enumerate(value)
                ]
        return [make_doc(data, {"json_path": "$"})]

    return [make_doc(data, {"json_path": "$"})]
