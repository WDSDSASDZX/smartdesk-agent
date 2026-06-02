"""Safe arithmetic tool."""

from __future__ import annotations

import ast
import re
from typing import Any

from app.tools.base_tool import BaseTool


ALLOWED_NODES = {
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.USub,
    ast.UAdd,
    ast.FloorDiv,
    ast.Tuple,
}


class CalcTool(BaseTool):
    """Evaluate arithmetic expressions after AST validation."""

    REPLACEMENTS = {
        "加上": "+",
        "加": "+",
        "减去": "-",
        "减": "-",
        "乘以": "*",
        "乘": "*",
        "除以": "/",
        "除": "/",
        "的平方": "**2",
        "平方": "**2",
    }

    def _normalize(self, query: str) -> str:
        expr = query.strip()
        for old, new in self.REPLACEMENTS.items():
            expr = expr.replace(old, new)
        expr = expr.replace("，", ",").replace("。", "")
        matches = re.findall(r"[\d\.\+\-\*\/\%\(\)\s,]+(?:\*\*[\d\.]+)?", expr)
        if matches:
            expr = max(matches, key=len).strip(" ,")
        return expr

    def _safe_eval(self, expr: str) -> Any:
        node = ast.parse(expr, mode="eval")
        for item in ast.walk(node):
            if type(item) not in ALLOWED_NODES:
                raise ValueError("表达式包含不允许的语法")
        return eval(compile(node, "<calc>", "eval"), {"__builtins__": {}}, {})

    def run(self, query: str) -> str:
        """Parse, validate, and calculate a user expression."""
        expr = self._normalize(query)
        if not expr:
            return "没有识别到可计算的表达式。"
        try:
            result = self._safe_eval(expr)
        except Exception as exc:
            return f"计算失败：{exc}"
        return f"{expr} = {result}"
