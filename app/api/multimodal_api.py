"""Multimodal input inspection endpoints."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel

from app.multimodal.input_adapter import MultimodalInputAdapter
from app.utils import config

router = APIRouter(prefix="/multimodal", tags=["multimodal"])
adapter = MultimodalInputAdapter()


class SensorIn(BaseModel):
    """Sensor payload from an embedded node."""

    sensor_id: str
    values: dict


@router.post("/inspect_text")
def inspect_text(text: str = Form(...)):
    """Normalize plain text as a multimodal input."""
    return adapter.from_text(text)


@router.post("/inspect_file")
async def inspect_file(file: UploadFile = File(...), note: str | None = Form(default=None)):
    """Save and normalize an uploaded image, audio, or other file."""
    upload_dir = config.DATA_DIR / "multimodal"
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "upload.bin").name
    target = upload_dir / f"{uuid4().hex}_{safe_name}"
    target.write_bytes(await file.read())
    return adapter.from_file(str(target), note=note)


@router.post("/sensor")
def inspect_sensor(body: SensorIn):
    """Normalize sensor readings from embedded hardware."""
    return adapter.from_sensor(body.sensor_id, body.values)
