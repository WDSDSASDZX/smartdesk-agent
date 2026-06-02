/**
 * SmartDesk serial protocol for STM32.
 *
 * PC sends one ASCII command ending with '\n'. STM32 returns one line.
 */

#ifndef SMARTDESK_PROTOCOL_H
#define SMARTDESK_PROTOCOL_H

#include "stm32f4xx_hal.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void SmartDesk_BoardInit(void);
void SmartDesk_ProcessLine(const char *line, char *response, uint16_t response_size);
void SmartDesk_RunBlocking(UART_HandleTypeDef *huart);

#ifdef __cplusplus
}
#endif

#endif
