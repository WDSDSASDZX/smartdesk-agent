"""Shared hash helpers."""

import hashlib
from pathlib import Path
from typing import Union

PathLike = Union[str, Path]


def file_md5(file_path: PathLike, chunk_size: int = 1024 * 8) -> str:
    """Calculate a file MD5 hash without loading the whole file into memory."""
    md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)  # 调用lambda
            if chunk == b"":  # 检查是否等于哨兵值
                break
            md5.update(chunk)
    return md5.hexdigest()


def text_md5(text: str, *, normalize: bool = False) -> str:
    """Calculate a text MD5 hash."""
    if normalize:
        text = text.strip().lower()
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def vector_document_id(
    page_content: str,
    *,
    chunk_hash: str = "",
    source: str = "",
    source_chunk_id=0,
) -> str:
    # 生成一个唯一的、可哈希的字符串，用来判断两个文档块是否完全相同
    """Build a stable vector-store id for one chunk."""
    raw = "|".join([
        str(chunk_hash),
        str(source),
        str(source_chunk_id),
        page_content,
    ])
    return text_md5(raw)
