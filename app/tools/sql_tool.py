"""SQLite query tool."""

from __future__ import annotations

import re
from typing import Any

from app.storage.db import DB
from app.tools.base_tool import BaseTool


class SQLTool(BaseTool):
    """Execute read-only SQL queries through the local SQLite helper."""

    def __init__(self, db_conn: DB | None = None):
        self.db = db_conn or DB()

    def _extract_sql(self, query: str) -> str | None:
        match = re.search(r"(select\s+.+)", query, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip().rstrip(";")
        return None

    def run(self, query: str) -> str:
        """Run a read-only SQL statement or return guidance for natural language."""
        sql = self._extract_sql(query)
        if not sql:
            return "已识别为数据库任务。请提供 SELECT 查询语句，或接入自然语言转 SQL 模块。"
        if not sql.lower().startswith("select"):
            return "出于安全考虑，SQLTool 当前只允许 SELECT 查询。"

        try:
            rows: list[dict[str, Any]] = self.db.query(sql)
        except Exception as exc:
            return f"SQL 查询失败：{exc}"

        if not rows:
            return "查询成功，但没有返回记录。"
        return str(rows[:20])


SqlTool = SQLTool
