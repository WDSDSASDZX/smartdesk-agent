"""Top-level SmartDesk/R20 agent coordinator."""

from __future__ import annotations

from typing import Any, Dict

from app.agent.intent_router import IntentRouter
from app.agent.planner import AgentPlan, TaskPlanner
from app.agent.reflection import ResultReflector
from app.rag.rag_pipeline import RAGPipeline
from app.tools.calc_tool import CalcTool
from app.tools.device_tool import DeviceTool
from app.tools.multimodal_tool import MultimodalTool
from app.tools.robot_tool import RobotTool
from app.tools.search_tool import SearchTool
from app.tools.sql_tool import SQLTool


class AgentCore:
    """Plan a user task, select a tool, execute it, and check the result."""

    def __init__(self, tools: Dict[str, Any] | None = None):
        self.router = IntentRouter()
        self.planner = TaskPlanner(self.router)
        self.reflector = ResultReflector()

        default_tools = {
            "rag": RAGPipeline(),
            "calc": CalcTool(),
            "sql": SQLTool(),
            "search": SearchTool(),
            "robot": RobotTool(),
            "device": DeviceTool(),
            "multimodal": MultimodalTool(),
        }
        if tools:
            default_tools.update(tools)
        self.tools = default_tools

    def _execute_plan(self, plan: AgentPlan) -> Any:
        """Execute each step and return the final step result."""
        result: Any = None
        for step in plan.steps:
            tool = self.tools.get(step.tool_name)
            if tool is None:
                return {"error": f"未找到工具 {step.tool_name}"}
            result = tool.run(plan.query)
        return result

    def run(self, query: str) -> str:
        """Run the full task-understanding, tool-calling, reflection loop."""
        plan = self.planner.plan(query)
        result = self._execute_plan(plan)
        reflection = self.reflector.inspect(plan, result)
        if reflection.passed:
            return str(result)
        return f"任务已识别为 {plan.primary_intent}，但执行未完成：{reflection.message}"

    def explain_plan(self, query: str) -> dict:
        """Expose the selected plan for demos, logs, or evaluation."""
        plan = self.planner.plan(query)
        return {
            "query": plan.query,
            "primary_intent": plan.primary_intent,
            "steps": [
                {
                    "intent": step.intent,
                    "tool_name": step.tool_name,
                    "instruction": step.instruction,
                }
                for step in plan.steps
            ],
        }


agent = AgentCore()
