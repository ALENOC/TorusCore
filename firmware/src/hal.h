// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// The only way from the logic to the hardware. The tests replace these functions with a model of the card.
#ifndef TORUS_HAL_H
#define TORUS_HAL_H

#include "control.h"

enum i2c_result { I2C_OK, I2C_NO_ANSWER, I2C_FAILED };

void hal_init(void);                        // all outputs safe first, then the watchdog, then the rest
uint32_t hal_ms(void);
void hal_wait(void);                        // sleep until the next interrupt
void hal_watchdog(void);
void hal_read(struct inputs *in);
void hal_write(const struct outputs *out);

// Write, then read with a repeated start. Either length can be 0.
enum i2c_result hal_i2c(uint8_t address, const uint8_t *tx, uint8_t tx_length, uint8_t *rx, uint8_t rx_length);
bool hal_i2c_free(void);                    // both lines high
void hal_i2c_clear(void);                   // up to nine clocks and a stop

// Memory that survives a reset, but not a power cycle
struct latch { uint8_t fault, detail; bool running; };
uint8_t hal_latch_read(struct latch *latch);        // returns the reset flags, 0 after a power cycle
void hal_latch_write(struct latch latch);

#endif
