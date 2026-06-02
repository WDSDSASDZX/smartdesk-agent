"""Serial adapter for STM32/embedded boards."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any


class SerialDeviceAdapter:
    """Send normalized device commands to an embedded board over UART."""

    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1.5):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout

    def _payload(self, command: Any) -> dict:
        if is_dataclass(command):
            return asdict(command)
        return dict(command)

    def _target(self, command: Any) -> str:
        payload = getattr(command, "payload", {}) or {}
        return str(payload.get("target", "device")).lower()

    def _action(self, command: Any) -> str:
        return str(getattr(command, "action", "status")).lower()

    def _wire_command(self, command: Any) -> str:
        """Translate a normalized command into the STM32 line protocol."""
        target = self._target(command)
        action = self._action(command)

        if action in {"ping"}:
            return "PING"
        if action in {"status"}:
            return "STATUS"
        if action in {"set_idle", "idle", "stop_work", "stop_study"}:
            return "MODE_IDLE"
        if action in {"set_focus", "focus", "start_work", "start_study"}:
            return "MODE_FOCUS"
        if action in {"break_reminder", "rest_reminder"}:
            return "BREAK_REMINDER"
        if action in {"alert_on", "emergency_on"}:
            return "ALERT_ON"
        if action in {"alert_off", "ack_alert"}:
            return "ACK_ALERT"
        if action in {"read_env", "read_environment"}:
            return "READ_ENV"
        if action in {"auto_env", "auto_environment"}:
            return "AUTO_ENV_ON"
        if action in {"auto_env_off", "manual_env"}:
            return "AUTO_ENV_OFF"
        if target in {"lamp", "desk_lamp", "light"} and action == "turn_on":
            return "LAMP_ON"
        if target in {"lamp", "desk_lamp", "light"} and action == "turn_off":
            return "LAMP_OFF"
        if target in {"fan", "cooler"} and action == "turn_on":
            return "FAN_ON"
        if target in {"fan", "cooler"} and action == "turn_off":
            return "FAN_OFF"
        if target in {"relay", "socket", "plug"} and action == "turn_on":
            return "RELAY_ON"
        if target in {"relay", "socket", "plug"} and action == "turn_off":
            return "RELAY_OFF"
        if target in {"led", "status_led"} and action == "turn_on":
            return "LED_ON"
        if target in {"led", "status_led"} and action == "turn_off":
            return "LED_OFF"
        if target in {"buzzer", "beep"} and action == "turn_on":
            return "BEEP_ON"
        if target in {"buzzer", "beep"} and action == "turn_off":
            return "BEEP_OFF"
        if target in {"key", "button"} or action == "read_key":
            return "READ_KEY"
        if target in {"temperature", "humidity", "sensor"} or action == "read_sensor":
            return "READ_SENSOR"
        return "STATUS"

    def send_wire(self, wire_command: str, payload: dict | None = None) -> dict:
        """Send one raw line command and wait for one line response."""
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "adapter": "serial",
            "port": self.port,
            "baudrate": self.baudrate,
            "wire_command": wire_command,
            "command": payload or {"raw": wire_command},
        }

        try:
            import serial
        except ImportError as exc:
            event.update({
                "status": "error",
                "response": "pyserial is not installed. Run: python -m pip install pyserial",
                "error": str(exc),
            })
            return event

        try:
            with serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                write_timeout=self.timeout,
            ) as board:
                board.reset_input_buffer()
                board.write((wire_command + "\r\n").encode("ascii"))
                board.flush()
                response = board.readline().decode("utf-8", errors="replace").strip()
        except Exception as exc:
            event.update({
                "status": "error",
                "response": f"serial communication failed: {exc}",
                "error": str(exc),
            })
            return event

        if response.startswith(("OK", "PONG")):
            event.update({"status": "accepted", "response": response})
        elif response.startswith("ERR"):
            event.update({"status": "device_error", "response": response})
        elif response:
            event.update({
                "status": "unexpected_response",
                "response": response,
            })
        else:
            event.update({
                "status": "timeout",
                "response": "no response from STM32; check firmware, COM port, and baudrate",
            })
        return event

    def send(self, command: Any) -> dict:
        """Send one normalized command and wait for one line response."""
        return self.send_wire(self._wire_command(command), self._payload(command))
