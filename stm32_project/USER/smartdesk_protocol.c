#include "smartdesk_protocol.h"
#include "led.h"
#include "usart.h"

#include <stdio.h>
#include <string.h>

#define SMARTDESK_FW_VERSION "1.0.0"
#define SMARTDESK_DEVICE_ID  "STM32F767_APOLLO"

#define SMARTDESK_USE_EXTERNAL_GPIO 1

#define SMARTDESK_RELAY_ACTIVE_LEVEL GPIO_PIN_RESET
#define SMARTDESK_BUZZER_ACTIVE_LEVEL GPIO_PIN_SET

#if SMARTDESK_USE_EXTERNAL_GPIO
#define SMARTDESK_LAMP_GPIO_PORT GPIOF
#define SMARTDESK_LAMP_GPIO_PIN  GPIO_PIN_9
#define SMARTDESK_FAN_GPIO_PORT  GPIOF
#define SMARTDESK_FAN_GPIO_PIN   GPIO_PIN_10
#define SMARTDESK_BEEP_GPIO_PORT GPIOE
#define SMARTDESK_BEEP_GPIO_PIN  GPIO_PIN_5
#endif

typedef enum {
    SMARTDESK_MODE_IDLE = 0,
    SMARTDESK_MODE_FOCUS,
    SMARTDESK_MODE_BREAK,
    SMARTDESK_MODE_ALERT
} SmartDeskMode;

static u8 g_led0_on = 0;
static u8 g_led1_on = 0;
static u8 g_led1_blink = 0;
static u8 g_beep_output_on = 0;
static u8 g_lamp_on = 0;
static u8 g_fan_on = 0;
static u8 g_beep_on = 0;
static u8 g_env_auto = 0;
static u32 g_command_count = 0;
static u32 g_focus_sessions = 0;
static u32 g_break_reminders = 0;
static u32 g_alert_count = 0;
static u32 g_last_blink_ms = 0;
static SmartDeskMode g_mode = SMARTDESK_MODE_IDLE;

#if SMARTDESK_USE_EXTERNAL_GPIO
static GPIO_PinState SmartDesk_OutputLevel(u8 on, GPIO_PinState active_level)
{
    if (on) {
        return active_level;
    }
    return active_level == GPIO_PIN_SET ? GPIO_PIN_RESET : GPIO_PIN_SET;
}

static void SmartDesk_InitExternalIo(void)
{
    GPIO_InitTypeDef GPIO_Initure;

    __HAL_RCC_GPIOE_CLK_ENABLE();
    __HAL_RCC_GPIOF_CLK_ENABLE();

    GPIO_Initure.Pin = SMARTDESK_LAMP_GPIO_PIN | SMARTDESK_FAN_GPIO_PIN;
    GPIO_Initure.Mode = GPIO_MODE_OUTPUT_PP;
    GPIO_Initure.Pull = GPIO_NOPULL;
    GPIO_Initure.Speed = GPIO_SPEED_HIGH;
    HAL_GPIO_Init(GPIOF, &GPIO_Initure);

    GPIO_Initure.Pin = SMARTDESK_BEEP_GPIO_PIN;
    HAL_GPIO_Init(GPIOE, &GPIO_Initure);

    HAL_GPIO_WritePin(
        SMARTDESK_LAMP_GPIO_PORT,
        SMARTDESK_LAMP_GPIO_PIN,
        SmartDesk_OutputLevel(0, SMARTDESK_RELAY_ACTIVE_LEVEL)
    );
    HAL_GPIO_WritePin(
        SMARTDESK_FAN_GPIO_PORT,
        SMARTDESK_FAN_GPIO_PIN,
        SmartDesk_OutputLevel(0, SMARTDESK_RELAY_ACTIVE_LEVEL)
    );
    HAL_GPIO_WritePin(
        SMARTDESK_BEEP_GPIO_PORT,
        SMARTDESK_BEEP_GPIO_PIN,
        SmartDesk_OutputLevel(0, SMARTDESK_BUZZER_ACTIVE_LEVEL)
    );
}

static void SmartDesk_WriteExternalIo(void)
{
    HAL_GPIO_WritePin(
        SMARTDESK_LAMP_GPIO_PORT,
        SMARTDESK_LAMP_GPIO_PIN,
        SmartDesk_OutputLevel(g_lamp_on, SMARTDESK_RELAY_ACTIVE_LEVEL)
    );
    HAL_GPIO_WritePin(
        SMARTDESK_FAN_GPIO_PORT,
        SMARTDESK_FAN_GPIO_PIN,
        SmartDesk_OutputLevel(g_fan_on, SMARTDESK_RELAY_ACTIVE_LEVEL)
    );
    HAL_GPIO_WritePin(
        SMARTDESK_BEEP_GPIO_PORT,
        SMARTDESK_BEEP_GPIO_PIN,
        SmartDesk_OutputLevel(g_beep_output_on, SMARTDESK_BUZZER_ACTIVE_LEVEL)
    );
}
#else
static void SmartDesk_InitExternalIo(void)
{
}

static void SmartDesk_WriteExternalIo(void)
{
}
#endif

static void SmartDesk_SetLed0(u8 on)
{
    g_led0_on = on ? 1 : 0;
    if (g_led0_on) {
        LED0(0);
    } else {
        LED0(1);
    }
}

static void SmartDesk_SetLed1(u8 on)
{
    g_led1_on = on ? 1 : 0;
    if (g_led1_on) {
        LED1(0);
    } else {
        LED1(1);
    }
}

static void SmartDesk_ApplyIndicators(void)
{
    u8 led0_should_on;
    u8 led1_should_on;

    led0_should_on = (g_mode == SMARTDESK_MODE_FOCUS) || g_lamp_on;
    led1_should_on = g_fan_on || g_beep_on ||
                     (g_mode == SMARTDESK_MODE_BREAK) ||
                     (g_mode == SMARTDESK_MODE_ALERT);

    g_led1_blink = g_beep_on ||
                   (g_mode == SMARTDESK_MODE_BREAK) ||
                   (g_mode == SMARTDESK_MODE_ALERT);
    g_beep_output_on = g_beep_on;

    SmartDesk_SetLed0(led0_should_on);

    if (g_led1_blink) {
        SmartDesk_SetLed1(1);
        g_last_blink_ms = HAL_GetTick();
    } else {
        SmartDesk_SetLed1(led1_should_on);
    }

    SmartDesk_WriteExternalIo();
}

static void SmartDesk_SetLamp(u8 on)
{
    g_lamp_on = on ? 1 : 0;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_SetFan(u8 on)
{
    g_fan_on = on ? 1 : 0;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_SetBeep(u8 on)
{
    g_beep_on = on ? 1 : 0;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_CopyCommand(char *dst, u16 dst_size)
{
    u16 i;
    u16 len;
    char c;

    len = USART_RX_STA & 0x3FFF;
    if (len >= dst_size) {
        len = dst_size - 1;
    }

    for (i = 0; i < len; i++) {
        c = (char)USART_RX_BUF[i];
        if (c >= 'a' && c <= 'z') {
            c = (char)(c - 'a' + 'A');
        }
        if (c == ' ' || c == '\t' || c == '-') {
            c = '_';
        }
        if (c == '\r' || c == '\n') {
            break;
        }
        dst[i] = c;
    }
    dst[i] = '\0';
}

static u8 SmartDesk_CommandEquals(const char *cmd, const char *expected)
{
    return strcmp(cmd, expected) == 0;
}

static const char *SmartDesk_ModeName(void)
{
    switch (g_mode) {
    case SMARTDESK_MODE_FOCUS:
        return "FOCUS";
    case SMARTDESK_MODE_BREAK:
        return "BREAK";
    case SMARTDESK_MODE_ALERT:
        return "ALERT";
    default:
        return "IDLE";
    }
}

static void SmartDesk_SetIdle(void)
{
    g_mode = SMARTDESK_MODE_IDLE;
    g_lamp_on = 0;
    g_fan_on = 0;
    g_beep_on = 0;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_SetFocus(void)
{
    g_mode = SMARTDESK_MODE_FOCUS;
    g_lamp_on = 1;
    g_beep_on = 0;
    g_focus_sessions++;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_SetBreakReminder(void)
{
    g_mode = SMARTDESK_MODE_BREAK;
    g_beep_on = 1;
    g_break_reminders++;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_SetAlert(void)
{
    g_mode = SMARTDESK_MODE_ALERT;
    g_beep_on = 1;
    g_alert_count++;
    SmartDesk_ApplyIndicators();
}

static void SmartDesk_PrintEnvironment(void)
{
    printf("OK ENV MODE=%s LAMP=%u FAN=%u BEEP=%u AUTO=%u TEMP=NA HUM=NA LIGHT=NA SENSOR=OPTIONAL\r\n",
           SmartDesk_ModeName(),
           g_lamp_on,
           g_fan_on,
           g_beep_on,
           g_env_auto);
}

static void SmartDesk_PrintStatus(void)
{
    printf("OK STATUS DEVICE=%s FW=%s MODE=%s LAMP=%u FAN=%u BEEP=%u AUTO=%u LED0=%u LED1=%u COMMANDS=%lu FOCUS=%lu BREAKS=%lu ALERTS=%lu\r\n",
           SMARTDESK_DEVICE_ID,
           SMARTDESK_FW_VERSION,
           SmartDesk_ModeName(),
           g_lamp_on,
           g_fan_on,
           g_beep_on,
           g_env_auto,
           g_led0_on,
           g_led1_on,
           (unsigned long)g_command_count,
           (unsigned long)g_focus_sessions,
           (unsigned long)g_break_reminders,
           (unsigned long)g_alert_count);
}

static void SmartDesk_HandleCommand(const char *cmd)
{
    g_command_count++;

    if (cmd[0] == '\0') {
        printf("ERR EMPTY\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "PING")) {
        printf("PONG %s FW=%s\r\n", SMARTDESK_DEVICE_ID, SMARTDESK_FW_VERSION);
    } else if (SmartDesk_CommandEquals(cmd, "STATUS")) {
        SmartDesk_PrintStatus();
    } else if (SmartDesk_CommandEquals(cmd, "MODE_IDLE") ||
               SmartDesk_CommandEquals(cmd, "IDLE") ||
               SmartDesk_CommandEquals(cmd, "WORK_STOP") ||
               SmartDesk_CommandEquals(cmd, "STUDY_STOP")) {
        SmartDesk_SetIdle();
        printf("OK MODE=IDLE OCCUPANCY=0 LAMP=OFF FAN=OFF BEEP=OFF LED0=OFF LED1=OFF\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "MODE_FOCUS") ||
               SmartDesk_CommandEquals(cmd, "FOCUS_ON") ||
               SmartDesk_CommandEquals(cmd, "WORK_START") ||
               SmartDesk_CommandEquals(cmd, "STUDY_START")) {
        SmartDesk_SetFocus();
        printf("OK MODE=FOCUS OCCUPANCY=1 LAMP=ON FAN=%u BEEP=OFF LED0=ON LED1=%s\r\n",
               g_fan_on,
               g_fan_on ? "ON" : "OFF");
    } else if (SmartDesk_CommandEquals(cmd, "MODE_BREAK") ||
               SmartDesk_CommandEquals(cmd, "BREAK_REMINDER") ||
               SmartDesk_CommandEquals(cmd, "REST_REMINDER")) {
        SmartDesk_SetBreakReminder();
        printf("OK MODE=BREAK OCCUPANCY=1 LAMP=%u FAN=%u BEEP=ON LED1=BLINK REMINDER=ON\r\n",
               g_lamp_on,
               g_fan_on);
    } else if (SmartDesk_CommandEquals(cmd, "ALERT_ON") ||
               SmartDesk_CommandEquals(cmd, "MODE_ALERT") ||
               SmartDesk_CommandEquals(cmd, "EMERGENCY_ON")) {
        SmartDesk_SetAlert();
        printf("OK MODE=ALERT OCCUPANCY=0 BEEP=ON LED1=BLINK ALERT=ON\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "ALERT_OFF") ||
               SmartDesk_CommandEquals(cmd, "ACK_ALERT") ||
               SmartDesk_CommandEquals(cmd, "ACK")) {
        SmartDesk_SetIdle();
        printf("OK MODE=IDLE ALERT=ACK LAMP=OFF FAN=OFF BEEP=OFF LED0=OFF LED1=OFF\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "LAMP_ON") ||
               SmartDesk_CommandEquals(cmd, "DESK_LAMP_ON") ||
               SmartDesk_CommandEquals(cmd, "RELAY_ON")) {
        SmartDesk_SetLamp(1);
        printf("OK LAMP=ON OUTPUT=%s LED0=ON\r\n",
               SMARTDESK_USE_EXTERNAL_GPIO ? "GPIO_RELAY" : "LED0_SIM");
    } else if (SmartDesk_CommandEquals(cmd, "LAMP_OFF") ||
               SmartDesk_CommandEquals(cmd, "DESK_LAMP_OFF") ||
               SmartDesk_CommandEquals(cmd, "RELAY_OFF")) {
        SmartDesk_SetLamp(0);
        printf("OK LAMP=OFF OUTPUT=%s LED0=%s\r\n",
               SMARTDESK_USE_EXTERNAL_GPIO ? "GPIO_RELAY" : "LED0_SIM",
               g_led0_on ? "ON" : "OFF");
    } else if (SmartDesk_CommandEquals(cmd, "FAN_ON")) {
        SmartDesk_SetFan(1);
        printf("OK FAN=ON OUTPUT=%s LED1=ON\r\n",
               SMARTDESK_USE_EXTERNAL_GPIO ? "GPIO_RELAY" : "LED1_SIM");
    } else if (SmartDesk_CommandEquals(cmd, "FAN_OFF")) {
        SmartDesk_SetFan(0);
        printf("OK FAN=OFF OUTPUT=%s LED1=%s\r\n",
               SMARTDESK_USE_EXTERNAL_GPIO ? "GPIO_RELAY" : "LED1_SIM",
               g_led1_on ? "ON" : "OFF");
    } else if (SmartDesk_CommandEquals(cmd, "AUTO_ENV_ON") ||
               SmartDesk_CommandEquals(cmd, "ENV_AUTO_ON") ||
               SmartDesk_CommandEquals(cmd, "AUTO_ENV")) {
        g_env_auto = 1;
        printf("OK AUTO_ENV=ON POLICY=LIGHT_AND_TEMPERATURE SENSOR=OPTIONAL\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "AUTO_ENV_OFF") ||
               SmartDesk_CommandEquals(cmd, "ENV_AUTO_OFF")) {
        g_env_auto = 0;
        printf("OK AUTO_ENV=OFF\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "READ_ENV")) {
        SmartDesk_PrintEnvironment();
    } else if (SmartDesk_CommandEquals(cmd, "LED_ON") ||
               SmartDesk_CommandEquals(cmd, "LED0_ON") ||
               SmartDesk_CommandEquals(cmd, "LIGHT_ON")) {
        g_mode = SMARTDESK_MODE_FOCUS;
        SmartDesk_SetLed0(1);
        printf("OK MODE=FOCUS LED0=ON\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "LED_OFF") ||
               SmartDesk_CommandEquals(cmd, "LED0_OFF") ||
               SmartDesk_CommandEquals(cmd, "LIGHT_OFF")) {
        g_mode = SMARTDESK_MODE_IDLE;
        SmartDesk_SetLed0(0);
        printf("OK MODE=IDLE LED0=OFF\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "LED1_ON")) {
        g_led1_blink = 0;
        SmartDesk_SetLed1(1);
        printf("OK LED1=ON\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "LED1_OFF")) {
        g_led1_blink = 0;
        SmartDesk_SetLed1(0);
        printf("OK LED1=OFF\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "LED_TOGGLE") ||
               SmartDesk_CommandEquals(cmd, "LED0_TOGGLE")) {
        SmartDesk_SetLed0(!g_led0_on);
        printf("OK LED0=%s\r\n", g_led0_on ? "ON" : "OFF");
    } else if (SmartDesk_CommandEquals(cmd, "LED1_TOGGLE")) {
        SmartDesk_SetLed1(!g_led1_on);
        printf("OK LED1=%s\r\n", g_led1_on ? "ON" : "OFF");
    } else if (SmartDesk_CommandEquals(cmd, "READ_KEY")) {
        printf("OK KEY VALUE=NA STATE=OPTIONAL_CONFIRM_BUTTON\r\n");
    } else if (SmartDesk_CommandEquals(cmd, "READ_SENSOR")) {
        SmartDesk_PrintEnvironment();
    } else if (SmartDesk_CommandEquals(cmd, "BEEP_ON")) {
        SmartDesk_SetBeep(1);
        printf("OK BEEP=ON OUTPUT=%s LED1=BLINK\r\n",
               SMARTDESK_USE_EXTERNAL_GPIO ? "GPIO_BUZZER" : "LED1_SIM");
    } else if (SmartDesk_CommandEquals(cmd, "BEEP_OFF")) {
        SmartDesk_SetBeep(0);
        printf("OK BEEP=OFF OUTPUT=%s LED1=%s\r\n",
               SMARTDESK_USE_EXTERNAL_GPIO ? "GPIO_BUZZER" : "LED1_SIM",
               g_led1_on ? "ON" : "OFF");
    } else {
        printf("ERR UNKNOWN CMD=%s\r\n", cmd);
    }
}

void SmartDesk_Init(void)
{
    SmartDesk_InitExternalIo();
    SmartDesk_SetIdle();
}

void SmartDesk_SendBoot(void)
{
    printf("OK BOOT DEVICE=%s FW=%s PROTO=SMARTDESK_UART_V1\r\n",
           SMARTDESK_DEVICE_ID,
           SMARTDESK_FW_VERSION);
}

void SmartDesk_Tick(void)
{
    u32 now;

    if (!g_led1_blink) {
        return;
    }

    now = HAL_GetTick();
    if ((now - g_last_blink_ms) >= 350) {
        SmartDesk_SetLed1(!g_led1_on);
        if (g_beep_on) {
            g_beep_output_on = g_led1_on;
            SmartDesk_WriteExternalIo();
        }
        g_last_blink_ms = now;
    }
}

void SmartDesk_Poll(void)
{
    char command[USART_REC_LEN + 1];

    if ((USART_RX_STA & 0x8000) == 0) {
        return;
    }

    SmartDesk_CopyCommand(command, sizeof(command));
    USART_RX_STA = 0;
    memset(USART_RX_BUF, 0, sizeof(USART_RX_BUF));

    SmartDesk_HandleCommand(command);
}
