"""Intent routing for the SmartDesk/R20 agent."""

from __future__ import annotations


class IntentRouter:
    """Map user input to one of the supported backend capabilities."""

    CALC_KEYWORDS = (
        "计算",
        "算一下",
        "加上",
        "减去",
        "乘以",
        "除以",
        "平方",
        "开方",
    )
    SQL_KEYWORDS = ("数据库", "sql", "查询表", "统计", "数量", "记录", "select ")
    SEARCH_KEYWORDS = ("搜索", "最新", "网上", "查一下", "联网", "新闻")
    ROBOT_KEYWORDS = (
        "机器人",
        "小车",
        "巡检",
        "巡航",
        "底盘",
        "r20",
        "tarkbot",
        "xtark",
        "ros",
        "cmd_vel",
        "move_base",
        "前进",
        "后退",
        "左转",
        "右转",
        "急停",
        "停止机器人",
        "导航到",
        "电量",
        "电池",
        "里程计",
        "位姿",
        "robot",
        "patrol",
        "navigate",
        "forward",
        "backward",
        "turn left",
        "turn right",
    )
    DEVICE_KEYWORDS = (
        "设备",
        "开发板",
        "板子",
        "传感器",
        "嵌入式",
        "stm32",
        "esp32",
        "apollo",
        "串口",
        "com3",
        "uart",
        "gpio",
        "led",
        "灯",
        "打开灯",
        "关闭灯",
        "点亮",
        "熄灭",
        "蜂鸣器",
        "按键",
        "按钮",
        "key",
        "ping",
        "继电器",
        "温度",
        "湿度",
        "光照",
        "亮度",
        "台灯",
        "照明",
        "灯光",
        "开灯",
        "关灯",
        "风扇",
        "散热",
        "通风",
        "插座",
        "电源",
        "自动调节",
        "自动环境",
        "环境联动",
        "太暗",
        "太热",
        "工位",
        "桌面",
        "专注",
        "学习",
        "自习",
        "开始学习",
        "结束学习",
        "开始工作",
        "结束工作",
        "休息提醒",
        "下课提醒",
        "久坐提醒",
        "喝水提醒",
        "告警",
        "报警",
        "异常",
        "紧急",
        "空闲",
        "占用",
        "focus",
        "alert",
        "emergency",
    )
    MULTIMODAL_KEYWORDS = (
        "图片",
        "图像",
        "照片",
        "语音",
        "音频",
        "摄像头",
        "ocr",
        "多模态",
    )

    def _looks_like_math(self, query: str) -> bool:
        math_chars = set("0123456789+-*/(). ")
        stripped = query.strip()
        return bool(stripped) and any(op in stripped for op in "+-*/") and all(
            ch in math_chars for ch in stripped
        )

    def route(self, query: str) -> str:
        """Return calc, sql, search, robot, device, multimodal, or rag."""
        q = (query or "").strip().lower()
        if not q:
            return "rag"

        if any(keyword in q for keyword in self.ROBOT_KEYWORDS):
            return "robot"
        if any(keyword in q for keyword in self.DEVICE_KEYWORDS):
            return "device"
        if self._looks_like_math(q) or any(keyword in q for keyword in self.CALC_KEYWORDS):
            return "calc"
        if any(keyword in q for keyword in self.SQL_KEYWORDS):
            return "sql"
        if any(keyword in q for keyword in self.MULTIMODAL_KEYWORDS):
            return "multimodal"
        if any(keyword in q for keyword in self.SEARCH_KEYWORDS):
            return "search"
        return "rag"


def route(query: str) -> str:
    """Compatibility function used by older state-machine code."""
    return IntentRouter().route(query)
