"""Task planning primitives for the SmartDesk/R20 agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from app.agent.intent_router import IntentRouter


@dataclass
class PlanStep:
    """One executable step in an agent plan."""

    intent: str
    tool_name: str
    instruction: str


@dataclass
class AgentPlan:
    """A compact plan that can be shown in logs or evaluated in tests."""

    query: str
    primary_intent: str
    steps: List[PlanStep] = field(default_factory=list)


class TaskPlanner:
    """Create a short execution plan from a user query."""

    TOOL_BY_INTENT = {
        "rag": "rag",
        "calc": "calc",
        "sql": "sql",
        "search": "search",
        "robot": "robot",
        "device": "device",
        "multimodal": "multimodal",
    }

    INSTRUCTION_BY_INTENT = {
        "rag": "检索本地知识库并基于引用内容回答。",
        "calc": "提取算式并进行安全计算。",
        "sql": "执行受限数据库查询或返回查询建议。",
        "search": "调用外部搜索能力或返回联网搜索建议。",
        "robot": (
            "解析 R20 机器人运动、状态或导航任务，优先保证停止/限速/限时安全，"
            "再通过 ROS /cmd_vel 或导航目标点下发控制命令。"
        ),
        "device": "解析智能工位状态、提醒、告警或传感器任务，并下发 STM32 硬件指令。",
        "multimodal": "解析图像、音频或传感器输入并生成结构化说明。",
    }

    def __init__(self, router: IntentRouter | None = None):
        self.router = router or IntentRouter()

    def plan(self, query: str) -> AgentPlan:
        """Build a single-step plan that can later grow into multi-step planning."""
        intent = self.router.route(query)
        tool_name = self.TOOL_BY_INTENT.get(intent, "rag")
        instruction = self.INSTRUCTION_BY_INTENT.get(intent, self.INSTRUCTION_BY_INTENT["rag"])
        return AgentPlan(
            query=query,
            primary_intent=intent,
            steps=[PlanStep(intent=intent, tool_name=tool_name, instruction=instruction)],
        )
