/**
 * Minimal integration example for CubeMX/Keil HAL projects.
 *
 * Do not replace your whole generated main.c blindly. In most projects you
 * only need:
 *
 *   #include "smartdesk_protocol.h"
 *
 *   SmartDesk_BoardInit();
 *   SmartDesk_RunBlocking(&huart1);
 *
 * Put those two calls after MX_USART1_UART_Init().
 */

#include "main.h"
#include "usart.h"
#include "gpio.h"
#include "smartdesk_protocol.h"
#include <string.h>

void SystemClock_Config(void);

int main(void)
{
    HAL_Init();
    SystemClock_Config();

    MX_GPIO_Init();
    MX_USART1_UART_Init();

    SmartDesk_BoardInit();

    const char *boot = "BOOT SMARTDESK_STM32 READY\r\n";
    HAL_UART_Transmit(&huart1, (uint8_t *)boot, strlen(boot), 1000);

    SmartDesk_RunBlocking(&huart1);

    while (1) {
    }
}
