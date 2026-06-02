"""R20 robot adapter using ROS topics through rosbridge."""

from __future__ import annotations

import json
import math
import os
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Protocol

from app.utils import config
from app.utils.json_utils import load_json_file, save_json_file


@dataclass
class R20RobotCommand:
    """Normalized command for a TARKBOT R20 robot."""

    action: str
    linear_x: float = 0.0
    linear_y: float = 0.0
    angular_z: float = 0.0
    duration: float = 0.0
    payload: Dict[str, Any] = field(default_factory=dict)


class R20Adapter(Protocol):
    """Adapter interface used by RobotTool."""

    def send(self, command: R20RobotCommand) -> dict:
        """Send one robot command and return an acknowledgement."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _twist_msg(linear_x: float, linear_y: float, angular_z: float) -> dict:
    return {
        "linear": {"x": linear_x, "y": linear_y, "z": 0.0},
        "angular": {"x": 0.0, "y": 0.0, "z": angular_z},
    }


class MockR20Adapter:
    """Record robot commands locally when no physical R20 is connected."""

    def __init__(self, event_path: str | None = None):
        self.event_path = Path(event_path or config.DATA_DIR / "robot_events.json")
        self.event_path.parent.mkdir(parents=True, exist_ok=True)

    def send(self, command: R20RobotCommand) -> dict:
        event = {
            "timestamp": _utc_now(),
            "adapter": "mock_r20",
            "robot_id": config.r20_robot_id,
            "status": "accepted",
            "command": asdict(command),
            "response": "MOCK_R20_OK",
        }
        events = load_json_file(str(self.event_path), default=[]) or []
        events.append(event)
        save_json_file(str(self.event_path), events)
        return event


class RosbridgeR20Adapter:
    """Publish R20 ROS commands through rosbridge_server.

    Expected robot-side setup:
    1. The R20 ROS bringup is running.
    2. rosbridge_server is running, usually on ws://<robot-ip>:9090.
    """

    def __init__(
        self,
        url: str,
        cmd_vel_topic: str = "/cmd_vel",
        goal_topic: str = "/move_base_simple/goal",
        beep_topic: str = "/beep",
        light_service: str = "/Light_Server",
        timeout: float = 2.0,
    ):
        self.url = url
        self.cmd_vel_topic = cmd_vel_topic
        self.goal_topic = goal_topic
        self.beep_topic = beep_topic
        self.light_service = light_service
        self.timeout = timeout

    def _connect(self):
        try:
            import websocket
        except ImportError as exc:
            raise RuntimeError(
                "websocket-client is not installed. Run: pip install websocket-client"
            ) from exc
        return websocket.create_connection(self.url, timeout=self.timeout)

    def _send_json(self, ws: Any, payload: dict) -> None:
        ws.send(json.dumps(payload, ensure_ascii=False))

    def _publish(self, topic: str, msg_type: str, msg: dict) -> None:
        ws = self._connect()
        try:
            self._send_json(ws, {"op": "advertise", "topic": topic, "type": msg_type})
            self._send_json(ws, {"op": "publish", "topic": topic, "msg": msg})
        finally:
            try:
                self._send_json(ws, {"op": "unadvertise", "topic": topic})
            finally:
                ws.close()

    def _call_service(self, service: str, args: dict, wait_seconds: float = 2.0) -> dict | None:
        ws = self._connect()
        call_id = f"call_{int(time.time() * 1000)}"
        deadline = time.time() + wait_seconds
        try:
            self._send_json(
                ws,
                {
                    "op": "call_service",
                    "id": call_id,
                    "service": service,
                    "args": args,
                },
            )
            while time.time() < deadline:
                raw = ws.recv()
                data = json.loads(raw)
                if data.get("op") == "service_response" and data.get("id") == call_id:
                    return data
        finally:
            ws.close()
        return None

    def _subscribe_once(self, topic: str, msg_type: str, wait_seconds: float = 1.5) -> dict | None:
        ws = self._connect()
        deadline = time.time() + wait_seconds
        try:
            self._send_json(
                ws,
                {
                    "op": "subscribe",
                    "topic": topic,
                    "type": msg_type,
                    "queue_length": 1,
                    "throttle_rate": 0,
                },
            )
            while time.time() < deadline:
                raw = ws.recv()
                data = json.loads(raw)
                if data.get("op") == "publish" and data.get("topic") == topic:
                    return data.get("msg")
        finally:
            try:
                self._send_json(ws, {"op": "unsubscribe", "topic": topic})
            finally:
                ws.close()
        return None

    def publish_twist(self, linear_x: float, linear_y: float, angular_z: float) -> None:
        self._publish(
            self.cmd_vel_topic,
            "geometry_msgs/Twist",
            _twist_msg(linear_x, linear_y, angular_z),
        )

    def publish_beep(self, value: int) -> None:
        self._publish(self.beep_topic, "std_msgs/Int8", {"data": int(value)})

    def call_light(self, mode: int, style: int, interval: int, red: int, green: int, blue: int) -> dict | None:
        return self._call_service(
            self.light_service,
            {
                "RGB_M_": int(mode),
                "RGB_S_": int(style),
                "RGB_T_": int(interval),
                "RGB_R_": int(red),
                "RGB_G_": int(green),
                "RGB_B_": int(blue),
            },
        )

    def publish_goal(self, x: float, y: float, yaw: float = 0.0) -> None:
        half = yaw / 2.0
        msg = {
            "header": {
                "frame_id": "map",
                "stamp": {"secs": 0, "nsecs": 0},
            },
            "pose": {
                "position": {"x": x, "y": y, "z": 0.0},
                "orientation": {
                    "x": 0.0,
                    "y": 0.0,
                    "z": math.sin(half),
                    "w": math.cos(half),
                },
            },
        }
        self._publish(self.goal_topic, "geometry_msgs/PoseStamped", msg)

    def read_status(self) -> dict:
        battery = self._subscribe_once(
            os.getenv("R20_BATTERY_TOPIC", config.r20_battery_topic),
            "std_msgs/Float32",
        )
        odom = self._subscribe_once(
            os.getenv("R20_ODOM_TOPIC", config.r20_odom_topic),
            "nav_msgs/Odometry",
        )
        return {"battery": battery, "odom": odom}

    def send(self, command: R20RobotCommand) -> dict:
        event = {
            "timestamp": _utc_now(),
            "adapter": "rosbridge",
            "robot_id": config.r20_robot_id,
            "url": self.url,
            "command": asdict(command),
            "status": "accepted",
        }
        try:
            if command.action == "status":
                event["response"] = self.read_status()
                return event

            if command.action == "navigate_goal":
                goal = command.payload.get("goal", {})
                self.publish_goal(float(goal["x"]), float(goal["y"]), float(goal.get("yaw", 0.0)))
                event["response"] = f"GOAL_PUBLISHED topic={self.goal_topic}"
                return event

            if command.action == "beep":
                self.publish_beep(int(command.payload.get("value", 1)))
                event["response"] = f"BEEP_PUBLISHED topic={self.beep_topic}"
                return event

            if command.action == "set_light":
                light = command.payload.get("light", {})
                response = self.call_light(
                    int(light.get("mode", 1)),
                    int(light.get("style", 1)),
                    int(light.get("interval", 0)),
                    int(light.get("red", 0)),
                    int(light.get("green", 255)),
                    int(light.get("blue", 0)),
                )
                event["response"] = response or f"LIGHT_SERVICE_CALLED service={self.light_service}"
                return event

            if command.action in {"move", "stop"}:
                self.publish_twist(command.linear_x, command.linear_y, command.angular_z)
                if command.duration > 0:
                    time.sleep(command.duration)
                    self.publish_twist(0.0, 0.0, 0.0)
                event["response"] = (
                    f"TWIST_PUBLISHED topic={self.cmd_vel_topic} "
                    f"linear_x={command.linear_x:.3f} linear_y={command.linear_y:.3f} "
                    f"angular_z={command.angular_z:.3f}"
                )
                return event

            event.update({"status": "unsupported", "response": f"unsupported action: {command.action}"})
            return event
        except Exception as exc:
            event.update({"status": "error", "response": str(exc), "error": str(exc)})
            return event


def build_default_r20_adapter() -> R20Adapter:
    """Build the R20 adapter selected by environment/config."""
    backend = os.getenv("R20_ROBOT_BACKEND", config.r20_backend).lower()
    if backend == "rosbridge":
        return RosbridgeR20Adapter(
            url=os.getenv("R20_ROSBRIDGE_URL", config.r20_rosbridge_url),
            cmd_vel_topic=os.getenv("R20_CMD_VEL_TOPIC", config.r20_cmd_vel_topic),
            goal_topic=os.getenv("R20_GOAL_TOPIC", config.r20_goal_topic),
            beep_topic=os.getenv("R20_BEEP_TOPIC", config.r20_beep_topic),
            light_service=os.getenv("R20_LIGHT_SERVICE", config.r20_light_service),
        )
    return MockR20Adapter()


def safe_motion_command(
    action: str,
    linear_x: float,
    angular_z: float,
    duration: float,
    linear_y: float = 0.0,
) -> R20RobotCommand:
    """Clamp motion values to conservative demo-safe limits."""
    max_linear = float(os.getenv("R20_MAX_LINEAR_SPEED", config.r20_max_linear_speed))
    max_angular = float(os.getenv("R20_MAX_ANGULAR_SPEED", config.r20_max_angular_speed))
    max_duration = float(os.getenv("R20_MAX_DURATION", config.r20_max_duration))
    return R20RobotCommand(
        action=action,
        linear_x=_clamp(linear_x, -max_linear, max_linear),
        linear_y=_clamp(linear_y, -max_linear, max_linear),
        angular_z=_clamp(angular_z, -max_angular, max_angular),
        duration=_clamp(duration, 0.0, max_duration),
    )
