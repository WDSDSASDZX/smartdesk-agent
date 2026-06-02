# SmartDesk STM32 固件说明

本目录现在以可烧录运行的 ALIENTEK Apollo STM32F767 跑马灯工程为底座，新增 SmartDesk 智能桌面/环境控制执行端。

## 板端职责

- 通过 USART1，115200 8N1 接收电脑端命令。
- 根据命令切换智能工位状态：空闲、专注、休息提醒、异常告警。
- 根据命令控制桌面执行设备：台灯、风扇、蜂鸣提醒、继电器预留输出。
- 使用板载 LED 表达实际状态：LED0 表示台灯/专注，LED1 表示风扇/提醒/告警。
- 向电脑端返回 `OK`、`PONG` 或 `ERR` 响应，供 `smartdesk-agent` 判断工具调用结果。

## 关键文件

- `USER/main.c`：系统入口。初始化 Cache、HAL、系统时钟、延时、串口、LED，然后进入 `SmartDesk_Poll()` 和 `SmartDesk_Tick()` 主循环。
- `USER/smartdesk_protocol.h`：SmartDesk 协议对外接口声明。
- `USER/smartdesk_protocol.c`：串口命令解析和执行逻辑。
- `SYSTEM/usart/usart.c`：USART1 中断接收。已改为支持 `\n` 和 `\r\n` 两种行结束。
- `HARDWARE/LED/led.c`、`HARDWARE/LED/led.h`：原板载 LED 驱动，PB1 为 LED0，PB0 为 LED1，低电平点亮。
- `USER/LED.uvprojx`：Keil 工程文件。已加入 `smartdesk_protocol.c`。

## 已支持命令

- `PING`：返回 `PONG STM32F767_APOLLO FW=1.0.0`
- `STATUS`：返回设备、固件版本、工位模式、LED 状态、命令计数
- `MODE_FOCUS` / `WORK_START` / `STUDY_START`：进入专注/学习占用状态，LED0 常亮
- `MODE_IDLE` / `WORK_STOP` / `STUDY_STOP`：恢复空闲状态，LED0/LED1 关闭
- `BREAK_REMINDER`：进入休息/下课提醒状态，LED0 常亮、LED1 闪烁
- `ALERT_ON`：进入异常告警状态，LED1 闪烁
- `ACK_ALERT`：确认告警并恢复空闲状态
- `LAMP_ON` / `LAMP_OFF`：控制台灯/照明输出。未接继电器时用 LED0 模拟
- `FAN_ON` / `FAN_OFF`：控制风扇/散热输出。未接继电器时用 LED1 模拟
- `RELAY_ON` / `RELAY_OFF`：通用继电器输出，默认映射为台灯
- `READ_ENV`：读取桌面环境状态；温湿度/光照为传感器扩展位
- `AUTO_ENV_ON` / `AUTO_ENV_OFF`：开启/关闭环境自动调节策略预留
- `LED_ON` / `LED_OFF`：控制 LED0
- `LED1_ON` / `LED1_OFF`：控制 LED1
- `LED_TOGGLE` / `LED1_TOGGLE`：翻转 LED
- `READ_KEY`：预留本地确认按键接口
- `READ_SENSOR`：返回当前工位状态；温湿度/光照为后续传感器扩展位
- `BEEP_ON` / `BEEP_OFF`：蜂鸣器预留接口，当前由 LED1 闪烁模拟告警输出

## 电脑端测试

先确认 Windows 能看到 USB-UART 串口，例如 `COM3`：

```powershell
python -B -m serial.tools.list_ports -v
```

再发送命令：

```powershell
python -B scripts\serial_smoke.py PING --port COM3
python -B scripts\serial_smoke.py LAMP_ON --port COM3
python -B scripts\serial_smoke.py FAN_ON --port COM3
python -B scripts\serial_smoke.py READ_ENV --port COM3
python -B scripts\serial_smoke.py AUTO_ENV_ON --port COM3
python -B scripts\serial_smoke.py MODE_FOCUS --port COM3
python -B scripts\serial_smoke.py BREAK_REMINDER --port COM3
python -B scripts\serial_smoke.py ALERT_ON --port COM3
python -B scripts\serial_smoke.py ACK_ALERT --port COM3
python -B scripts\serial_smoke.py STATUS --port COM3
```

## 外接模块接线建议

当前固件默认按“已经接入外设”编译：

```c
#define SMARTDESK_USE_EXTERNAL_GPIO 1
```

默认引脚：

- `PF9`：台灯继电器
- `PF10`：风扇继电器
- `PE5`：蜂鸣器

默认继电器触发方式：

```c
#define SMARTDESK_RELAY_ACTIVE_LEVEL GPIO_PIN_RESET
```

也就是按常见低电平触发继电器模块处理。如果你的继电器是高电平触发，把它改成：

```c
#define SMARTDESK_RELAY_ACTIVE_LEVEL GPIO_PIN_SET
```

蜂鸣器默认高电平触发：

```c
#define SMARTDESK_BUZZER_ACTIVE_LEVEL GPIO_PIN_SET
```

继电器、风扇、蜂鸣器需要外部供电时，必须与 STM32 共地。

如果只能烧录但没有 `COM3`，说明 ST-LINK 下载链路是好的，但 USB-UART 串口线、驱动或板子的 USART1 跳线还没有接通。
