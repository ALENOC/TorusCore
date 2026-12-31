// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Registers of the STM32G030 used by this firmware. Source: ST RM0454, known defects: ST ES0486.
#ifndef TORUS_STM32G030_H
#define TORUS_STM32G030_H

#include <stdint.h>

#define REG(address) (*(volatile uint32_t *)(address))
#define BIT(n) (1u << (n))

// Clocks and reset flags. After a reset the core runs from the internal 16 MHz oscillator.
#define RCC_IOPENR REG(0x40021034)
#define RCC_AHBENR REG(0x40021038)
#define RCC_APBENR1 REG(0x4002103C)
#define RCC_APBENR2 REG(0x40021040)
#define RCC_BDCR REG(0x4002105C)
#define RCC_CSR REG(0x40021060)
#define CLOCK_HZ 16000000u

// Ports: A = 0, B = 1, C = 2, D = 3, F = 5
#define GPIO(port) (0x50000000u + 0x400u * (port))
#define GPIO_MODER(port) REG(GPIO(port) + 0x00)
#define GPIO_OTYPER(port) REG(GPIO(port) + 0x04)
#define GPIO_PUPDR(port) REG(GPIO(port) + 0x0C)
#define GPIO_IDR(port) REG(GPIO(port) + 0x10)
#define GPIO_BSRR(port) REG(GPIO(port) + 0x18)
#define GPIO_AFRL(port) REG(GPIO(port) + 0x20)
#define GPIO_AFRH(port) REG(GPIO(port) + 0x24)

#define EXTI_FTSR1 REG(0x40021804)
#define EXTI_FPR1 REG(0x40021810)
#define EXTI_EXTICR1 REG(0x40021860)
#define EXTI_EXTICR4 REG(0x4002186C)
#define EXTI_IMR1 REG(0x40021880)

#define PWR_CR1 REG(0x40007000)
#define TAMP_BKP0R REG(0x4000B100)
#define TAMP_BKP1R REG(0x4000B104)

#define DBG_APB_FZ1 REG(0x40015808)

#define IWDG_KR REG(0x40003000)
#define IWDG_PR REG(0x40003004)
#define IWDG_RLR REG(0x40003008)
#define IWDG_SR REG(0x4000300C)

#define ADC_ISR REG(0x40012400)
#define ADC_CR REG(0x40012408)
#define ADC_CFGR2 REG(0x40012410)
#define ADC_SMPR REG(0x40012414)
#define ADC_CHSELR REG(0x40012428)
#define ADC_DR REG(0x40012440)
#define ADC_CCR REG(0x40012708)
#define VREFINT_CAL (*(const volatile uint16_t *)0x1FFF75AA)

#define TIM1_CR1 REG(0x40012C00)
#define TIM1_EGR REG(0x40012C14)
#define TIM1_CCMR1 REG(0x40012C18)
#define TIM1_CCER REG(0x40012C20)
#define TIM1_ARR REG(0x40012C2C)
#define TIM1_CCR2 REG(0x40012C38)
#define TIM1_BDTR REG(0x40012C44)
#define TIM17_CR1 REG(0x40014800)
#define TIM17_EGR REG(0x40014814)
#define TIM17_CCMR1 REG(0x40014818)
#define TIM17_CCER REG(0x40014820)
#define TIM17_ARR REG(0x4001482C)
#define TIM17_CCR1 REG(0x40014834)
#define TIM17_BDTR REG(0x40014844)

#define I2C1_CR1 REG(0x40005400)
#define I2C1_CR2 REG(0x40005404)
#define I2C1_TIMINGR REG(0x40005410)
#define I2C1_ISR REG(0x40005418)
#define I2C1_ICR REG(0x4000541C)
#define I2C1_RXDR REG(0x40005424)
#define I2C1_TXDR REG(0x40005428)

#define USART2_CR1 REG(0x40004400)
#define USART2_CR3 REG(0x40004408)
#define USART2_BRR REG(0x4000440C)
#define USART2_RDR_ADDRESS 0x40004424u
#define DMA1_CCR1 REG(0x40020008)
#define DMA1_CNDTR1 REG(0x4002000C)
#define DMA1_CPAR1 REG(0x40020010)
#define DMA1_CMAR1 REG(0x40020014)
#define DMAMUX1_C0CR REG(0x40020800)

#define SYSTICK_CSR REG(0xE000E010)
#define SYSTICK_RVR REG(0xE000E014)
#define SYSTICK_CVR REG(0xE000E018)

#endif
