"""Natural-language tool for TARKBOT R20 robot control."""

from __future__ import annotations

import os
import re
from typing import Any, Dict

from app.hardware.r20_adapter import (
    R20Adapter,
    R20RobotCommand,
    build_default_r20_adapter,
    safe_motion_command,
)
from app.tools.base_tool import BaseTool
from app.utils import config


class RobotTool(BaseTool):
    """Parse robot tasks and dispatch safe R20 ROS commands."""

    def __init__(self, adapter: R20Adapter | None = None):
        self.adapter = adapter or build_default_r20_adapter()

    def _duration(self, query: str) -> float:
        q = query.lower()
        match = re.search(r"(\d+(?:\.\d+)?)\s*(秒|s|sec|second)", q)
        if match:
            return float(match.group(1))
        return float(os.getenv("R20_DEFAULT_DURATION", config.r20_default_duration))

    def _speed(self, query: str, default: float, max_value: float) -> float:
        q = query.lower()
        match = re.search(r"(速度|speed)\s*[:：=]?\s*(\d+(?:\.\d+)?)", q)
        if match:
            return min(float(match.group(2)), max_value)
        return default

    def _goal(self, query: str) -> Dict[str, float] | None:
        q = query.lower()
        if not any(word in q for word in ("导航", "去到", "到达", "goal", "navigate")):
            return None
        numbers = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", q)]
        if len(numbers) >= 2:
            return {
                "x": numbers[0],
                "y": numbers[1],
                "yaw": numbers[2] if len(numbers) >= 3 else 0.0,
            }
        return None

    def _light_payload(self, query: str) -> Dict[str, int]:
        q = query.lower()
        color = {"red": 0, "green": 255, "blue": 0}
        if any(word in q for word in ("红灯", "红色", "red")):
            color = {"red": 255, "green": 0, "blue": 0}
        elif any(word in q for word in ("蓝灯", "蓝色", "blue")):
            color = {"red": 0, "green": 0, "blue": 255}
        elif any(word in q for word in ("白灯", "白色", "white")):
            color = {"red": 255, "green": 255, "blue": 255}
        elif any(word in q for word in ("黄灯", "黄色", "yellow")):
            color = {"red": 255, "green": 180, "blue": 0}
        elif any(word in q for word in ("关灯", "关闭灯光", "light off")):
            color = {"red": 0, "green": 0, "blue": 0}

        mode = 1
        style = 1
        interval = 0
        if any(word in q for word in ("闪烁", "报警灯", "警示灯", "blink", "flash")):
            mode = 2
            interval = 120
        return {"mode": mode, "style": style, "interval": interval, **color}

    def _parse(self, query: str) -> R20RobotCommand:
        q = (query or "").lower()
        duration = self._duration(q)
        linear = self._speed(q, float(config.r20_linear_speed), float(config.r20_max_linear_speed))
        angular = self._speed(q, float(config.r20_angular_speed), float(config.r20_max_angular_speed))

        goal = self._goal(q)
        if goal:
            return R20RobotCommand(action="navigate_goal", payload={"raw_query": query, "goal": goal})

        if any(word in q for word in ("蜂鸣器", "蜂鸣", "鸣笛", "响一下", "beep", "buzzer")):
            return R20RobotCommand(action="beep", payload={"raw_query": query, "value": 1})

        if any(word in q for word in ("灯光", "rgb", "红灯", "绿灯", "蓝灯", "白灯", "黄灯", "报警灯", "警示灯")):
            return R20RobotCommand(
                action="set_light",
                payload={"raw_query": query, "light": self._light_payload(q)},
            )

        if any(word in q for word in ("停止", "急停", "刹车", "停下", "stop", "halt", "emergency")):
            return safe_motion_command("stop", 0.0, 0.0, 0.0)

        if any(word in q for word in ("状态", "电量", "电池", "里程计", "位姿", "odom", "battery", "status")):
            return R20RobotCommand(action="status", payload={"raw_query": query})

        if any(word in q for word in ("后退", "倒退", "backward", "back")):
            cmd = safe_motion_command("move", -linear, 0.0, duration)
        elif any(word in q for word in ("左移", "向左平移", "左平移", "横向左", "strafe left")):
            cmd = safe_motion_command("move", 0.0, 0.0, duration, linear_y=linear)
        elif any(word in q for word in ("右移", "向右平移", "右平移", "横向右", "strafe right")):
            cmd = safe_motion_command("move", 0.0, 0.0, duration, linear_y=-linear)
        elif any(word in q for word in ("左转", "向左", "turn left", "left")):
            cmd = safe_motion_command("move", 0.0, angular, duration)
        elif any(word in q for word in ("右转", "向右", "turn right", "right")):
            cmd = safe_motion_command("move", 0.0, -angular, duration)
        elif any(word in q for word in ("巡航", "巡检", "patrol", "inspect")):
            cmd = safe_motion_command("move", linear * 0.8, 0.0, min(duration, 1.0))
            cmd.payload["mode"] = "patrol_demo_step"
        elif any(word in q for word in ("前进", "直行", "向前", "forward", "ahead", "go")):
            cmd = safe_motion_command("move", linear, 0.0, duration)
        else:
            return R20RobotCommand(action="status", payload={"raw_query": query})

        cmd.payload["raw_query"] = query
        return cmd

    @staticmethod
    def _scene(command: R20RobotCommand) -> str:
        if command.action == "stop":
            return "机器人停止/急停"
        if command.action == "status":
            return "机器人状态读取"
        if command.action == "navigate_goal":
            return "机器人导航目标点发布"
        if command.action == "beep":
            return "机器人蜂鸣器提示"
        if command.action == "set_light":
            return "机器人RGB灯光控制"
        if command.linear_x > 0:
            return "机器人前进"
        if command.linear_x < 0:
            return "机器人后退"
        if command.linear_y > 0:
            return "机器人左移"
        if command.linear_y < 0:
            return "机器人右移"
        if command.angular_z > 0:
            return "机器人左转"
        if command.angular_z < 0:
            return "机器人右转"
        return "机器人运动控制"

    def run(self, query: str) -> str:
        command = self._parse(query)
        ack = self.adapter.send(command)
        scene = self._scene(command)
        status = ack.get("status", "unknown")
        response = ack.get("response", "")
        adapter = ack.get("adapter", "unknown")

        if status == "accepted":
            return (
                f"R20机器人指令已执行：scene={scene}, adapter={adapter}, "
                f"action={command.action}, linear_x={command.linear_x:.3f}, "
                f"linear_y={command.linear_y:.3f}, "
                f"angular_z={command.angular_z:.3f}, duration={command.duration:.2f}s, "
                f"response={response}"
            )
        return (
            f"R20机器人指令执行失败：scene={scene}, adapter={adapter}, "
            f"action={command.action}, status={status}, response={response}"
        )
