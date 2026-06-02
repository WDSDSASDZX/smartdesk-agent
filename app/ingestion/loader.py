"""Document loader adapters for supported file types."""

import os
from typing import List

from langchain_core.documents import Document
from langchain_community.document_loaders import (
    CSVLoader,
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)

from app.utils.document_utils import json_to_documents
from app.utils.json_utils import load_json_file


def _add_base_metadata(docs: List[Document], file_path: str, file_type: str) -> List[Document]:
    """Attach common source metadata to every loaded document."""
    file_name = os.path.basename(file_path)
    for i, doc in enumerate(docs):
        if doc.metadata is None:
            doc.metadata = {}
        doc.metadata.update({
            "source": file_path,
            "file_name": file_name,
            "file_type": file_type,
            "doc_index": i,
        })
    return docs


def load_txt(file_path: str) -> List[Document]:
    """Load a UTF-8 text file."""
    loader = TextLoader(file_path=file_path, encoding="utf-8")
    docs = loader.load()
    return _add_base_metadata(docs, file_path, "txt")


def load_md(file_path: str) -> List[Document]:
    """Load a Markdown file as semantic elements."""
    loader = UnstructuredMarkdownLoader(
        file_path=file_path,
        mode="elements",
        strategy="fast",
    )
    docs = loader.load()
    return _add_base_metadata(docs, file_path, "md")


def load_pdf(file_path: str) -> List[Document]:
    """Load a PDF page by page."""
    reader = PyPDFLoader(
        file_path=file_path,
        mode="page",
        pages_delimiter="\n\f",
    )
    docs = reader.load()
    return _add_base_metadata(docs, file_path, "pdf")


def load_csv(file_path: str) -> List[Document]:
    """Load a CSV file using comma-delimited settings."""
    reader = CSVLoader(
        file_path=file_path,
        csv_args={
            "delimiter": ",",
            "quotechar": '"',
        },
    )
    docs = reader.load()
    return _add_base_metadata(docs, file_path, "csv")


def load_json(file_path: str) -> List[Document]:
    """Load a JSON file without assuming a fixed jq schema."""
    data = load_json_file(file_path)
    docs = json_to_documents(data, file_path=file_path)
    return _add_base_metadata(docs, file_path, "json")


def load_file(file_path: str) -> List[Document]:
    """Dispatch to the proper loader by file extension."""
    #splitext只会返回路径前面和.后锥两部分
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".txt":
        return load_txt(file_path)
    if ext == ".json":
        return load_json(file_path)
    if ext == ".md":
        return load_md(file_path)
    if ext == ".pdf":
        return load_pdf(file_path)
    if ext == ".csv":
        return load_csv(file_path)
    raise ValueError(f"Unsupported file type: {ext}")


if __name__ == "__main__":
    loaded_docs = load_file("/mnt/e/pycharm/agent/smartdesk-agent/data/raw/手游精品推荐.txt")
    print(loaded_docs[0].metadata)
