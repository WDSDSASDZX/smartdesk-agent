"""Embedded-device API endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.tools.device_tool import DeviceTool

router = APIRouter(prefix="/device", tags=["device"])
device_tool = DeviceTool()


class DeviceCommandIn(BaseModel):
    """Natural-language device command."""

    command: str


@router.post("/command")
def command_device(body: DeviceCommandIn):
    """Parse and record a device command."""
    return {"result": device_tool.run(body.command)}
