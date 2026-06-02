"""FastAPI application entry point."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.chat_api import router as chat_router
from app.api.device_api import router as device_router
from app.api.eval_api import router as eval_router
from app.api.multimodal_api import router as multimodal_router
from app.api.robot_api import router as robot_router
from app.api.upload_api import router as upload_router

app = FastAPI(
    title="SmartDesk/R20 Agent",
    description="LLM-powered agent with RAG, tool calling, multimodal input, STM32 hooks, and R20 robot control.",
    version="0.3.0",
)


@app.get("/health")
def health():
    """Health-check endpoint for deployment and demos."""
    return {"status": "ok"}


app.include_router(chat_router)
app.include_router(upload_router)
app.include_router(eval_router)
app.include_router(robot_router)
app.include_router(device_router)
app.include_router(multimodal_router)
