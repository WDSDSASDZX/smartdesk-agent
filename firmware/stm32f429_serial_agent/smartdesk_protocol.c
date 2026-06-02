/**
 * SmartDesk serial protocol implementation for STM32 HAL projects.
 */

#include "smartdesk_protocol.h"
#include "board_config.h"

#include <stdio.h>
#include <string.h>

#define SD_RX_BUFFER_SIZE 96
#define SD_TX_BUFFER_SIZE 128

static uint8_t sd_led0_on = 0;
static uint8_t sd_led1_on = 0;

static void set_led0(uint8_t on)
{
    sd_led0_on = on ? 1 : 0;
    HAL_GPIO_WritePin(
        SD_LED0_GPIO_PORT,
        SD_LED0_GPIO_PIN,
        on ? SD_LED_ON_LEVEL : SD_LED_OFF_LEVEL
    );
}

static void set_led1(uint8_t on)
{
    sd_led1_on = on ? 1 : 0;
    HAL_GPIO_WritePin(
        SD_LED1_GPIO_PORT,
        SD_LED1_GPIO_PIN,
        on ? SD_LED_ON_LEVEL : SD_LED_OFF_LEVEL
    );
}

static uint8_t read_key0(void)
{
    return HAL_GPIO_ReadPin(SD_KEY0_GPIO_PORT, SD_KEY0_GPIO_PIN) == SD_KEY_PRESSED_LEVEL;
}

static void set_buzzer(uint8_t on)
{
#if SD_HAS_BUZZER
    HAL_GPIO_WritePin(
        SD_BUZZER_GPIO_PORT,
        SD_BUZZER_GPIO_PIN,
        on ? SD_BUZZER_ON_LEVEL : SD_BUZZER_OFF_LEVEL
    );
#else
    (void)on;
#endif
}

static void trim_line(char *line)
{
    size_t len = strlen(line);
    while (len > 0 && (line[len - 1] == '\r' || line[len - 1] == '\n' || line[len - 1] == ' ')) {
        line[len - 1] = '\0';
        len--;
    }
}

void SmartDesk_BoardInit(void)
{
    GPIO_InitTypeDef GPIO_InitStruct = {0};

    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOH_CLK_ENABLE();

    HAL_GPIO_WritePin(SD_LED0_GPIO_PORT, SD_LED0_GPIO_PIN, SD_LED_OFF_LEVEL);
    HAL_GPIO_WritePin(SD_LED1_GPIO_PORT, SD_LED1_GPIO_PIN, SD_LED_OFF_LEVEL);

    GPIO_InitStruct.Pin = SD_LED0_GPIO_PIN | SD_LED1_GPIO_PIN;
    GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
    GPIO_InitStruct.Pull = GPIO_NOPULL;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);

    GPIO_InitStruct.Pin = SD_KEY0_GPIO_PIN;
    GPIO_InitStruct.Mode = GPIO_MODE_INPUT;
    GPIO_InitStruct.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(SD_KEY0_GPIO_PORT, &GPIO_InitStruct);

#if SD_HAS_BUZZER
    HAL_GPIO_WritePin(SD_BUZZER_GPIO_PORT, SD_BUZZER_GPIO_PIN, SD_BUZZER_OFF_LEVEL);
    GPIO_InitStruct.Pin = SD_BUZZER_GPIO_PIN;
    GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
    GPIO_InitStruct.Pull = GPIO_NOPULL;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(SD_BUZZER_GPIO_PORT, &GPIO_InitStruct);
#endif

    set_led0(0);
    set_led1(0);
}

void SmartDesk_ProcessLine(const char *line, char *response, uint16_t response_size)
{
    char command[SD_RX_BUFFER_SIZE];

    if (response_size == 0) {
        return;
    }
    response[0] = '\0';

    snprintf(command, sizeof(command), "%s", line ? line : "");
    trim_line(command);

    if (strcmp(command, "PING") == 0) {
        snprintf(response, response_size, "PONG SMARTDESK_STM32");
    } else if (strcmp(command, "STATUS") == 0) {
        snprintf(
            response,
            response_size,
            "OK STATUS LED0=%u LED1=%u KEY0=%u",
            sd_led0_on,
            sd_led1_on,
            read_key0()
        );
    } else if (strcmp(command, "LED_ON") == 0) {
        set_led0(1);
        snprintf(response, response_size, "OK LED ON");
    } else if (strcmp(command, "LED_OFF") == 0) {
        set_led0(0);
        snprintf(response, response_size, "OK LED OFF");
    } else if (strcmp(command, "LED1_ON") == 0) {
        set_led1(1);
        snprintf(response, response_size, "OK LED1 ON");
    } else if (strcmp(command, "LED1_OFF") == 0) {
        set_led1(0);
        snprintf(response, response_size, "OK LED1 OFF");
    } else if (strcmp(command, "BEEP_ON") == 0) {
        set_buzzer(1);
        snprintf(response, response_size, SD_HAS_BUZZER ? "OK BEEP ON" : "OK BEEP NOT_CONFIGURED");
    } else if (strcmp(command, "BEEP_OFF") == 0) {
        set_buzzer(0);
        snprintf(response, response_size, SD_HAS_BUZZER ? "OK BEEP OFF" : "OK BEEP NOT_CONFIGURED");
    } else if (strcmp(command, "READ_KEY") == 0) {
        snprintf(response, response_size, "OK KEY0=%u", read_key0());
    } else if (strcmp(command, "READ_SENSOR") == 0) {
        snprintf(response, response_size, "OK SENSOR TEMP=NA HUM=NA");
    } else {
        snprintf(response, response_size, "ERR UNKNOWN_CMD %s", command);
    }
}

void SmartDesk_RunBlocking(UART_HandleTypeDef *huart)
{
    uint8_t rx;
    uint16_t index = 0;
    char rx_buffer[SD_RX_BUFFER_SIZE] = {0};
    char tx_buffer[SD_TX_BUFFER_SIZE] = {0};

    while (1) {
        if (HAL_UART_Receive(huart, &rx, 1, HAL_MAX_DELAY) != HAL_OK) {
            continue;
        }

        if (rx == '\r') {
            continue;
        }

        if (rx == '\n') {
            rx_buffer[index] = '\0';
            SmartDesk_ProcessLine(rx_buffer, tx_buffer, sizeof(tx_buffer));
            strncat(tx_buffer, "\r\n", sizeof(tx_buffer) - strlen(tx_buffer) - 1);
            HAL_UART_Transmit(huart, (uint8_t *)tx_buffer, strlen(tx_buffer), 1000);
            index = 0;
            memset(rx_buffer, 0, sizeof(rx_buffer));
            memset(tx_buffer, 0, sizeof(tx_buffer));
            continue;
        }

        if (index < sizeof(rx_buffer) - 1) {
            rx_buffer[index++] = (char)rx;
        } else {
            index = 0;
            snprintf(tx_buffer, sizeof(tx_buffer), "ERR LINE_TOO_LONG\r\n");
            HAL_UART_Transmit(huart, (uint8_t *)tx_buffer, strlen(tx_buffer), 1000);
            memset(rx_buffer, 0, sizeof(rx_buffer));
            memset(tx_buffer, 0, sizeof(tx_buffer));
        }
    }
}
