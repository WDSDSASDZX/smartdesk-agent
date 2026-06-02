"""Quick serial test for the STM32 SmartDesk firmware."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.hardware.serial_adapter import SerialDeviceAdapter
def main() -> None:
    parser = argparse.ArgumentParser(description="Send one SmartDesk command to STM32 over serial.")
    parser.add_argument(
        "command",
        nargs="?",
        default="PING",
        help="Wire command: PING, STATUS, LAMP_ON, FAN_ON, READ_ENV, AUTO_ENV_ON, MODE_FOCUS, ALERT_ON",
    )
    parser.add_argument("--port", default="COM3", help="Serial port, e.g. COM3")
    parser.add_argument("--baudrate", type=int, default=115200)
    args = parser.parse_args()

    wire = args.command.upper()
    adapter = SerialDeviceAdapter(args.port, args.baudrate)
    print(adapter.send_wire(wire))


if __name__ == "__main__":
    main()
