"""Normalize multimodal inputs before they enter the agent."""

from __future__ import annotations

import mimetypes
import wave
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class NormalizedInput:
    """Common representation for text, file, image, audio, and sensor inputs."""

    modality: str
    content: str
    metadata: Dict[str, Any]

    def to_dict(self) -> dict:
        """Return a JSON-serializable representation."""
        return asdict(self)


class MultimodalInputAdapter:
    """Convert supported inputs into one structure consumed by tools/models."""

    def from_text(self, text: str) -> dict:
        """Normalize plain text input."""
        return NormalizedInput(
            modality="text",
            content=text,
            metadata={"length": len(text or "")},
        ).to_dict()

    def from_file(self, file_path: str, note: Optional[str] = None) -> dict:
        """Normalize a file path and infer a coarse modality from its MIME type."""
        path = Path(file_path)
        mime_type, _ = mimetypes.guess_type(path.name)
        modality = "file"
        if mime_type:
            if mime_type.startswith("image/"):
                modality = "image"
            elif mime_type.startswith("audio/"):
                modality = "audio"
            elif mime_type.startswith("text/"):
                modality = "text_file"

        metadata: Dict[str, Any] = {
            "file_name": path.name,
            "file_path": str(path),
            "mime_type": mime_type,
            "exists": path.exists(),
        }
        if path.exists():
            metadata["size_bytes"] = path.stat().st_size
        if note:
            metadata["note"] = note

        if modality == "audio" and path.suffix.lower() == ".wav" and path.exists():
            metadata.update(self._read_wav_metadata(path))

        return NormalizedInput(
            modality=modality,
            content=str(path),
            metadata=metadata,
        ).to_dict()

    def from_sensor(self, sensor_id: str, values: Dict[str, Any]) -> dict:
        """Normalize embedded sensor readings."""
        return NormalizedInput(
            modality="sensor",
            content=sensor_id,
            metadata={"sensor_id": sensor_id, "values": values},
        ).to_dict()

    def _read_wav_metadata(self, path: Path) -> Dict[str, Any]:
        """Read basic WAV metadata without pulling in heavy audio dependencies."""
        try:
            with wave.open(str(path), "rb") as audio:
                frames = audio.getnframes()
                rate = audio.getframerate()
                return {
                    "channels": audio.getnchannels(),
                    "sample_rate": rate,
                    "duration_seconds": round(frames / float(rate), 3) if rate else 0,
                }
        except wave.Error:
            return {"audio_metadata_error": "invalid wav file"}
