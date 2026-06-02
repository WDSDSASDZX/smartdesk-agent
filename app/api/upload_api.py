"""File upload and ingestion API."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile

from app.ingestion.pipeline import process_and_ingest
from app.storage.vector_store import VectorStore
from app.utils import config

router = APIRouter()


@router.post("/upload")
async def upload(file: UploadFile = File(...)):
    """Persist an uploaded file under data/uploads and ingest it into the vector store."""
    upload_dir = config.DATA_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_name = Path(file.filename or "upload.bin").name
    target = upload_dir / f"{uuid4().hex}_{safe_name}"
    content = await file.read()
    target.write_bytes(content)

    vector_store = VectorStore()
    ingested_count = process_and_ingest(str(target), vector_store)
    return {
        "file_name": safe_name,
        "stored_path": str(target),
        "ingested_chunks": ingested_count,
    }
