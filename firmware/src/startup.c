// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#include <stddef.h>
#include "stm32g030.h"

extern uint32_t stack_top, data_load, data_start, data_end, bss_start, bss_end;
int main(void);
void SysTick_Handler(void);

void Reset_Handler(void)
{
    uint32_t *to = &data_start;

    for (const uint32_t *from = &data_load; to < &data_end;)
        *to++ = *from++;
    for (to = &bss_start; to < &bss_end;)
        *to++ = 0;
    main();
    for (;;)
        ;
}

// Any unexpected exception: both branches off (PC7, PA8), then the watchdog resets the controller
static void Stop_Handler(void)
{
    GPIO_BSRR(2) = BIT(7 + 16);
    GPIO_BSRR(0) = BIT(8 + 16);
    for (;;)
        ;
}

// The compiler uses these two for structures
void *memcpy(void *restrict to, const void *restrict from, size_t length)
{
    for (size_t i = 0; i < length; i++)
        ((volatile char *)to)[i] = ((const char *)from)[i];
    return to;
}

void *memset(void *to, int value, size_t length)
{
    for (size_t i = 0; i < length; i++)
        ((volatile char *)to)[i] = (char)value;
    return to;
}

typedef void (*handler)(void);
__attribute__((section(".vectors"), used)) static const struct { uint32_t *stack; handler vector[47]; } vectors = {
    &stack_top,
    {Reset_Handler, Stop_Handler, Stop_Handler, [10] = Stop_Handler, [13] = Stop_Handler, [14] = SysTick_Handler,
     [15 ... 46] = Stop_Handler}
};
