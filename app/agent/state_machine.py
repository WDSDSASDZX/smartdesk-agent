"""State-machine style dispatcher used by tests and simple demos."""

from __future__ import annotations

from typing import Any

from app.agent.intent_router import route


class StateMachine:
    """Route the query and invoke the matching tool instance."""

    def __init__(self, tools: dict):
        self.tools = tools

    def handle(self, query: str) -> Any:
        """Execute the tool selected for this query."""
        intent = route(query)
        tool = self.tools.get(intent)
        if not tool:
            return {"error": "unsupported intent", "intent": intent}
        return tool.run(query)
