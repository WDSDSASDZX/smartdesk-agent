"""Chat model factory."""

from __future__ import annotations

import os
from typing import Optional

from app.utils import config


def get_chat_model() -> Optional[object]:
    """Create the configured chat model when credentials are available."""
    api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("DASH_SCOPE_API_KEY")
    if not api_key:
        return None

    try:
        from langchain_community.chat_models import ChatTongyi

        model_name = getattr(config, "chat_model_name", "qwen-turbo")
        return ChatTongyi(model=model_name)
    except Exception:
        return None
