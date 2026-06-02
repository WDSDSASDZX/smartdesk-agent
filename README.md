# SmartDesk/R20 Agent

SmartDesk/R20 Agent is a Python-based AI Agent system that combines local RAG,
tool calling, STM32 embedded control, and TARKBOT R20 robot control.

The project is designed for large-model and intelligent-agent demos where an
Agent can understand user tasks, select tools, call hardware interfaces, and
return execution feedback.

## What It Does

- RAG knowledge-base question answering
- Agent intent routing and task planning
- Tool calling for calculator, SQL, search, multimodal placeholder, STM32 device
  control, and R20 robot control
- STM32 serial command bridge for embedded-device demos
- R20 ROS/rosbridge adapter for robot motion, status, beep, and RGB light control
- FastAPI backend and Streamlit demo frontend

## Project Structure

```text
app/
  agent/       intent routing, planning, reflection, and Agent orchestration
  tools/       Agent-callable tools, including robot_tool and device_tool
  hardware/    serial and R20 rosbridge adapters
  ingestion/   document loading, cleaning, splitting, deduplication
  rag/         retrieval and RAG pipeline
  storage/     vector store and local document store
  api/         FastAPI routers
frontend/      Streamlit demo app
scripts/       local smoke-test scripts
stm32_project/ STM32 firmware project
docs/r20/      R20 integration notes
```

## Install

```powershell
cd E:\pycharm\agent\smartdesk-agent
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Run The Backend

```powershell
python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Health check:

```text
http://127.0.0.1:8000/health
```

## Run The Frontend

```powershell
streamlit run frontend\streamlit_app.py
```

## STM32 Serial Demo

Default serial settings are in `app/utils/config.py`.

```powershell
python -B scripts\serial_smoke.py PING --port COM3
python -B scripts\serial_smoke.py STATUS --port COM3
python -B scripts\serial_smoke.py LAMP_ON --port COM3
```

## R20 Robot Demo

The R20 adapter supports mock mode and rosbridge mode.

Mock mode:

```powershell
python -B scripts\r20_smoke.py FORWARD --backend mock
python -B scripts\r20_smoke.py STOP --backend mock
python -B scripts\r20_smoke.py LIGHT_RED --backend mock
```

Real R20 mode:

On the robot computer:

```bash
roslaunch tarkbot_robot robot.launch
roslaunch rosbridge_server rosbridge_websocket.launch
```

On the Windows project machine:

```powershell
$env:R20_ROBOT_BACKEND="rosbridge"
$env:R20_ROSBRIDGE_URL="ws://192.168.101.144:9090"
python -B scripts\r20_smoke.py STOP
python -B scripts\r20_smoke.py STATUS
```

Try motion only after `STOP` and `STATUS` work:

```powershell
python -B scripts\r20_smoke.py FORWARD
python -B scripts\r20_smoke.py LEFT
python -B scripts\r20_smoke.py STRAFE_LEFT
```

## Example Agent Commands

```text
机器人前进1秒
机器人左转0.8秒
机器人左移0.8秒
停止机器人
读取机器人状态和电量
机器人蜂鸣器响一下
机器人打开红色警示灯
打开台灯
读取环境状态
```

## Notes

Runtime data, local vector stores, Keil generated files, vendor PDFs, and vendor
R20 source packages are intentionally ignored by Git. Keep those files locally
and commit only the project code and integration notes.
