"""Shared interface for agent tools."""

from abc import ABC, abstractmethod


class BaseTool(ABC):
    """All concrete tools expose a ``run(query)`` method."""

    @abstractmethod
    def run(self, query: str) -> str:
        """Execute the tool for one user query."""
        pass
