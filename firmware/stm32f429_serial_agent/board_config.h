/**
 * Board mapping for ALIENTEK APOLLO STM32F429.
 *
 * Defaults:
 * - DS0 red LED:   PB1
 * - DS1 green LED: PB0
 * - KEY0:          PH3, active low
 *
 * If your existing Keil/CubeMX project already has LED/KEY definitions, keep
 * this file as the only place to adjust pin mapping.
 */

#ifndef SMARTDESK_BOARD_CONFIG_H
#define SMARTDESK_BOARD_CONFIG_H

#include "stm32f4xx_hal.h"

#define SD_LED0_GPIO_PORT GPIOB
#define SD_LED0_GPIO_PIN GPIO_PIN_1
#define SD_LED1_GPIO_PORT GPIOB
#define SD_LED1_GPIO_PIN GPIO_PIN_0

#define SD_KEY0_GPIO_PORT GPIOH
#define SD_KEY0_GPIO_PIN GPIO_PIN_3

/* ALIENTEK board LEDs are usually active-low. Change to GPIO_PIN_SET if needed. */
#define SD_LED_ON_LEVEL GPIO_PIN_RESET
#define SD_LED_OFF_LEVEL GPIO_PIN_SET

/* KEY0 is usually active-low. */
#define SD_KEY_PRESSED_LEVEL GPIO_PIN_RESET

/* Set to 1 and fill the pin mapping if you add a buzzer later. */
#define SD_HAS_BUZZER 0
#define SD_BUZZER_GPIO_PORT GPIOB
#define SD_BUZZER_GPIO_PIN GPIO_PIN_8
#define SD_BUZZER_ON_LEVEL GPIO_PIN_SET
#define SD_BUZZER_OFF_LEVEL GPIO_PIN_RESET

#endif
