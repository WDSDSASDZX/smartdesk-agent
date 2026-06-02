"""External-search tool placeholder."""

from __future__ import annotations

from app.tools.base_tool import BaseTool


class SearchTool(BaseTool):
    """Return a clear message until a real search API is configured."""

    def run(self, query: str) -> str:
        """Describe how the search request would be handled."""
        return (
            "已识别为联网搜索任务。当前离线版本尚未配置搜索 API，"
            f"待搜索问题为：{query}"
        )
