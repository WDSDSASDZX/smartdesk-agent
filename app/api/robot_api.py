"""R20 robot API endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.tools.robot_tool import RobotTool

router = APIRouter(prefix="/robot", tags=["robot"])
robot_tool = RobotTool()


class RobotCommandIn(BaseModel):
    """Natural-language R20 robot command."""

    command: str


@router.post("/command")
def command_robot(body: RobotCommandIn):
    """Parse and execute an R20 robot command."""
    return {"result": robot_tool.run(body.command)}
