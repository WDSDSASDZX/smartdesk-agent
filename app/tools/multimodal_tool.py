"""Multimodal task tool."""

from __future__ import annotations

from app.multimodal.input_adapter import MultimodalInputAdapter
from app.tools.base_tool import BaseTool


class MultimodalTool(BaseTool):
    """Normalize image, audio, text, and sensor tasks into structured context."""

    def __init__(self, adapter: MultimodalInputAdapter | None = None):
        self.adapter = adapter or MultimodalInputAdapter()

    def run(self, query: str) -> str:
        """Return a structured explanation for a multimodal task request."""
        normalized = self.adapter.from_text(query)
        return (
            "已识别为多模态任务，可接入图片识别、OCR、语音识别或传感器解析。"
            f" 当前结构化输入：{normalized}"
        )
