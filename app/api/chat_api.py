"""Chat API endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.agent.agent_core import agent

router = APIRouter()


class ChatIn(BaseModel):
    """Request body for the chat endpoint."""

    message: str
    show_plan: bool = False


class ChatOut(BaseModel):
    """Response body returned to the frontend/client."""

    reply: str
    plan: dict | None = None


@router.post("/chat", response_model=ChatOut)
def chat_endpoint(body: ChatIn):
    """Run the agent on one user message."""
    plan = agent.explain_plan(body.message) if body.show_plan else None
    reply = agent.run(body.message)
    return {"reply": reply, "plan": plan}
