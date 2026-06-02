"""Lightweight result checks for agent executions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.agent.planner import AgentPlan


@dataclass
class ReflectionResult:
    """Post-execution quality signal."""

    passed: bool
    message: str


class ResultReflector:
    """Validate whether a tool result is usable before returning it."""

    def inspect(self, plan: AgentPlan, result: Any) -> ReflectionResult:
        """Return a simple quality assessment for the current response."""
        if result is None:
            return ReflectionResult(False, "工具没有返回结果。")

        if isinstance(result, dict) and result.get("error"):
            return ReflectionResult(False, str(result["error"]))

        text = str(result).strip()
        if not text:
            return ReflectionResult(False, "工具返回了空结果。")

        if plan.primary_intent in {"device", "robot"} and "unsupported" in text.lower():
            return ReflectionResult(False, "当前适配器暂不支持该硬件指令。")

        return ReflectionResult(True, "结果可用。")
