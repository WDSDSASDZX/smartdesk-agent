# SmartDesk STM32 串口固件

这套代码用于把 SmartDesk Agent 接到 STM32F429 开发板。PC 端通过 `COM3` 发送一行 ASCII 命令，STM32 执行 GPIO/按键动作后返回一行结果。

## 串口参数

```text
Port: COM3
Baudrate: 115200
Data bits: 8
Stop bits: 1
Parity: none
Line ending: \n
```

## 已支持命令

```text
PING        -> PONG SMARTDESK_STM32
STATUS      -> OK STATUS LED0=0 LED1=0 KEY0=0
LED_ON      -> OK LED ON
LED_OFF     -> OK LED OFF
LED1_ON     -> OK LED1 ON
LED1_OFF    -> OK LED1 OFF
BEEP_ON     -> OK BEEP NOT_CONFIGURED
BEEP_OFF    -> OK BEEP NOT_CONFIGURED
READ_KEY    -> OK KEY0=0
READ_SENSOR -> OK SENSOR TEMP=NA HUM=NA
```

## 接入 Keil/CubeMX 工程

1. 把这三个文件复制到你的 STM32 工程 `User` 或 `App` 目录：

```text
board_config.h
smartdesk_protocol.h
smartdesk_protocol.c
```

2. 在 Keil 里把 `smartdesk_protocol.c` 加入工程编译。

3. 确认工程启用了 USART1，波特率 `115200`。如果你的 USB 串口不是 `USART1`，把示例里的 `huart1` 换成你的 `huart2`、`huart3` 等。

4. 在 `main.c` 顶部加入：

```c
#include "smartdesk_protocol.h"
```

5. 在 `MX_USART1_UART_Init();` 之后加入：

```c
SmartDesk_BoardInit();
SmartDesk_RunBlocking(&huart1);
```

`SmartDesk_RunBlocking` 会进入阻塞循环，专门等待 PC 端命令。如果你后面要同时跑 LCD、定时器或传感器任务，可以把它改成非阻塞轮询版本。

## 默认引脚

当前 `board_config.h` 默认：

```text
DS0/LED0: PB1，低电平点亮
DS1/LED1: PB0，低电平点亮
KEY0:     PH3，低电平按下
```

如果你的工程里 LED 亮灭反了，把 `SD_LED_ON_LEVEL` 和 `SD_LED_OFF_LEVEL` 对调即可。

## PC 端测试

烧录固件后，在项目根目录执行：

```powershell
python -B scripts\serial_smoke.py PING --port COM3
python -B scripts\serial_smoke.py LED_ON --port COM3
python -B scripts\serial_smoke.py LED_OFF --port COM3
python -B scripts\serial_smoke.py READ_KEY --port COM3
```

再启动 SmartDesk API：

```powershell
python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

在 `/chat` 里发送：

```json
{
  "message": "打开开发板的 LED",
  "show_plan": true
}
```
