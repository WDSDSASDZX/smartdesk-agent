"""File-backed chat message history."""

import os
from typing import Sequence
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, messages_from_dict, message_to_dict
from app.utils.json_utils import load_json_file, save_json_file


class FileChatMessageHistory(BaseChatMessageHistory):
    """Persist LangChain chat messages as JSON per session."""

    def __init__(self, session_id: str, storage_path: str = "./data/chat_history"):
        # Each session maps to one JSON file under the storage directory.
        self.session_id = session_id
        self.storage_path = storage_path
        self.file_path = os.path.join(storage_path, session_id)
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)

    @property
    def messages(self) -> list[BaseMessage]:
        """Load all messages for the current session."""
        data = load_json_file(self.file_path, default=[])
        return messages_from_dict(data or [])

    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        """Append messages to the session history file."""
        all_messages = list(self.messages)
        all_messages.extend(messages)
        save_json_file(self.file_path, [message_to_dict(m) for m in all_messages])

    def clear(self) -> None:
        """Reset the current session history to an empty list."""
        save_json_file(self.file_path, [])
