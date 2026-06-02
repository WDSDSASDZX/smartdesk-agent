"""Embedded-device command tool."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Protocol

from app.hardware.serial_adapter import SerialDeviceAdapter
from app.tools.base_tool import BaseTool
from app.utils import config
from app.utils.json_utils import load_json_file, save_json_file


@dataclass
class DeviceCommand:
    """Normalized command sent to an embedded-device adapter."""

    device_id: str
    action: str
    payload: Dict[str, Any]


class DeviceAdapter(Protocol):
    """Protocol implemented by mock, serial, HTTP, or MQTT adapters."""

    def send(self, command: DeviceCommand) -> dict:
        """Send a command to the device and return an acknowledgement."""


class MockDeviceAdapter:
    """Persist device commands locally when no physical device is connected."""

    def __init__(self, event_path: str | None = None):
        self.event_path = Path(event_path or config.DATA_DIR / "device_events.json")
        self.event_path.parent.mkdir(parents=True, exist_ok=True)

    def send(self, command: DeviceCommand) -> dict:
        """Record the command and return a deterministic acknowledgement."""
        events = load_json_file(str(self.event_path), default=[]) or []
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "adapter": "mock",
            "command": asdict(command),
            "status": "accepted",
            "response": "MOCK_OK",
        }
        events.append(event)
        save_json_file(str(self.event_path), events)
        return event


def build_default_adapter() -> DeviceAdapter:
    """Build the configured hardware adapter."""
    adapter = os.getenv("SMARTDESK_DEVICE_ADAPTER", config.device_adapter).lower()
    if adapter == "serial":
        return SerialDeviceAdapter(
            port=os.getenv("SMARTDESK_SERIAL_PORT", config.device_serial_port),
            baudrate=int(os.getenv("SMARTDESK_SERIAL_BAUDRATE", config.device_serial_baudrate)),
            timeout=float(os.getenv("SMARTDESK_SERIAL_TIMEOUT", config.device_serial_timeout)),
        )
    return MockDeviceAdapter()


class DeviceTool(BaseTool):
    """Parse natural-language device tasks and dispatch them to an adapter."""

    def __init__(self, adapter: DeviceAdapter | None = None):
        self.adapter = adapter or build_default_adapter()

    def _parse(self, query: str) -> DeviceCommand:
        q = (query or "").lower()
        device_id = config.device_default_id
        action = "status"
        payload: Dict[str, Any] = {"raw_query": query}

        if any(word in q for word in ("ping", "握手", "测试连接", "硬件连接")):
            action = "ping"
        elif any(word in q for word in ("关闭自动", "退出自动", "手动环境", "关闭联动")):
            action = "auto_env_off"
            payload["target"] = "environment"
        elif any(word in q for word in ("自动调节", "自动环境", "环境联动", "如果太暗", "太暗", "温度高", "太热", "自动开灯", "自动开风扇")):
            action = "auto_env"
            payload["target"] = "environment"
        elif any(word in q for word in ("确认告警", "解除告警", "清除告警", "告警关闭", "报警关闭", "已处理", "确认处理", "ack")):
            action = "ack_alert"
            payload["target"] = "workspace"
        elif any(word in q for word in ("告警", "报警", "异常", "紧急", "危险", "警示", "alert", "emergency")):
            action = "alert_on"
            payload["target"] = "workspace"
        elif any(word in q for word in ("休息提醒", "下课提醒", "久坐提醒", "喝水提醒", "break", "rest")):
            action = "break_reminder"
            payload["target"] = "workspace"
        elif any(word in q for word in ("专注模式", "开始学习", "开始工作", "进入学习", "进入专注", "自习", "工位占用", "占用工位", "focus")):
            action = "set_focus"
            payload["target"] = "workspace"
        elif any(word in q for word in ("空闲模式", "结束学习", "结束工作", "离开工位", "恢复空闲", "工位空闲", "idle")):
            action = "set_idle"
            payload["target"] = "workspace"
        elif any(word in q for word in ("打开", "开启", "点亮", "亮灯", "open", "on")):
            action = "turn_on"
        elif any(word in q for word in ("关闭", "关掉", "熄灭", "灭灯", "close", "off")):
            action = "turn_off"
        elif any(word in q for word in ("读取按键", "按键状态", "key", "button")):
            action = "read_key"
        elif any(word in q for word in ("读取环境", "环境状态", "采集环境", "温湿度", "光照", "亮度", "read env")):
            action = "read_env"
        elif any(word in q for word in ("读取", "采集", "温度", "湿度", "传感器", "sensor", "read")):
            action = "read_sensor"

        if "target" in payload:
            pass
        elif any(word in q for word in ("风扇", "降温", "散热", "通风", "fan", "cooler")):
            payload["target"] = "fan"
        elif any(word in q for word in ("台灯", "灯光", "照明", "开灯", "关灯", "desk lamp", "lamp")):
            payload["target"] = "lamp"
        elif any(word in q for word in ("插座", "电源", "继电器", "relay", "socket", "plug")):
            payload["target"] = "relay"
        elif any(word in q for word in ("环境", "温湿度", "光照", "亮度", "温度", "湿度", "传感器", "sensor")):
            payload["target"] = "environment"
        elif any(word in q for word in ("工位", "桌面", "学习", "工作", "专注", "休息", "告警", "报警", "提醒", "workspace", "desk")):
            payload["target"] = "workspace"
        elif any(word in q for word in ("led", "状态灯", "板载灯")):
            payload["target"] = "led"
        elif any(word in q for word in ("蜂鸣器", "蜂鸣", "beep", "buzzer")):
            payload["target"] = "buzzer"
        elif any(word in q for word in ("按键", "按钮", "key", "button")):
            payload["target"] = "key"
        elif any(word in q for word in ("灯", "light")):
            payload["target"] = "lamp"
        else:
            payload["target"] = "device"

        if "esp32" in q:
            device_id = "esp32-01"
        elif "stm32" in q or "32" in q or "开发板" in q:
            device_id = "stm32f767-apollo"
        elif "树莓派" in q or "raspberry" in q:
            device_id = "raspberrypi-01"
        elif "jetson" in q:
            device_id = "jetson-01"

        return DeviceCommand(device_id=device_id, action=action, payload=payload)

    @staticmethod
    def _scene_label(action: str, target: str) -> str:
        labels = {
            "set_focus": "专注/学习占用状态",
            "set_idle": "空闲/离开工位状态",
            "break_reminder": "休息或下课提醒",
            "alert_on": "异常告警状态",
            "ack_alert": "告警确认/恢复空闲",
            "auto_env": "桌面环境自动调节",
            "auto_env_off": "关闭环境自动调节",
            "turn_on": "打开桌面执行设备",
            "turn_off": "关闭桌面执行设备",
            "read_env": "桌面环境状态查询",
            "read_sensor": "工位状态/传感器查询",
            "read_key": "本地按键确认查询",
            "ping": "硬件连接检测",
            "status": "硬件状态查询",
        }
        return labels.get(action, f"{target} 控制")

    def run(self, query: str) -> str:
        """Dispatch the parsed command and return a human-readable result."""
        command = self._parse(query)
        ack = self.adapter.send(command)
        target = command.payload.get("target")
        scene = self._scene_label(command.action, str(target))
        wire = ack.get("wire_command", "MOCK")
        response = ack.get("response", "")
        status = ack.get("status", "unknown")
        if status == "accepted":
            return (
                "智能工位硬件已执行："
                f"scene={scene}, device={command.device_id}, target={target}, action={command.action}, "
                f"wire={wire}, response={response}"
            )
        return (
            "智能工位硬件执行失败："
            f"scene={scene}, device={command.device_id}, target={target}, action={command.action}, "
            f"wire={wire}, status={status}, response={response}"
        )
