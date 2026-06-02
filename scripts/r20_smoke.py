"""Smoke-test R20 robot control without starting the full Agent API."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.tools.robot_tool import RobotTool


EXAMPLES = {
    "STOP": "停止机器人",
    "FORWARD": "机器人前进1秒",
    "BACKWARD": "机器人后退1秒",
    "LEFT": "机器人左转0.8秒",
    "RIGHT": "机器人右转0.8秒",
    "STRAFE_LEFT": "机器人左移0.8秒",
    "STRAFE_RIGHT": "机器人右移0.8秒",
    "STATUS": "读取机器人状态和电量",
    "BEEP": "机器人蜂鸣器响一下",
    "LIGHT_GREEN": "机器人打开绿色灯光",
    "LIGHT_RED": "机器人打开红色警示灯",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Send one natural-language command to the R20 robot tool.")
    parser.add_argument(
        "command",
        nargs="?",
        default="STOP",
        help="Command alias or natural-language text: STOP, FORWARD, LEFT, STATUS, or '机器人前进1秒'",
    )
    parser.add_argument("--backend", choices=["mock", "rosbridge"], default=None)
    parser.add_argument("--url", default=None, help="rosbridge URL, e.g. ws://192.168.1.100:9090")
    args = parser.parse_args()

    if args.backend:
        os.environ["R20_ROBOT_BACKEND"] = args.backend
    if args.url:
        os.environ["R20_ROSBRIDGE_URL"] = args.url

    command = EXAMPLES.get(args.command.upper(), args.command)
    print(RobotTool().run(command))


if __name__ == "__main__":
    main()
