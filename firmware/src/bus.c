// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#include "bus.h"
#include "board.h"
#include "hal.h"

#define EXHAUST_MS 250
#define LIMITS_MS 5000
#define MODULE_MS 250                       // one module each time, so every module once per second
#define SFP_MS 1000
#define RETRY_MS 100
#define BLOCKED_MS 300                      // then the module that blocks the bus gets a reset
#define PAUSE_MS 30000                      // and is left alone while it starts

// PCA9535: port 0 of the expander is cage 0, port 1 is cage 1
enum { IO_INPUT = 0, IO_OUTPUT = 2, IO_DIRECTION = 6 };
enum { TX_FAULT = 1, TX_DISABLE = 2, EMPTY = 4, NO_LIGHT = 8, RATE_0 = 16, RATE_1 = 32, SELECT_0 = 64, SELECT_1 = 128 };

static bool write(struct bus *b, uint8_t address, const uint8_t *data, uint8_t length)
{
    const bool ok = hal_i2c(address, data, length, 0, 0) == I2C_OK;
    if (!ok)
        b->errors++;
    return ok;
}

static bool read(struct bus *b, uint8_t address, uint8_t reg, uint8_t *data, uint8_t length)
{
    const bool ok = hal_i2c(address, &reg, 1, data, length) == I2C_OK;
    if (!ok)
        b->errors++;
    return ok;
}

// While PCB-A has no 3.3 V, no expander pin may drive a chip without supply.
// All pins as inputs: the lasers are off and the switches select the SSD.
static bool expander_off(struct bus *b)
{
    return write(b, ADDR_SFP_IO, (const uint8_t[]){IO_DIRECTION, 0xFF, 0xFF}, 3);
}

// The module chooses between SSD and SFP+ while it is in reset: SFP+ when something is in the cage
static bool expander_setup(struct bus *b, struct control *c)
{
    uint8_t in[2], out[2], direction[2], check[2];

    if (!read(b, ADDR_SFP_IO, IO_INPUT, in, 2))
        return false;
    for (unsigned n = 0; n < 2; n++)
        if (c->sfp_request & 1u << n)
            c->sfp[n] = in[n] & EMPTY ? 0 : SFP_SELECTED;

    // The outputs of the chip are high after power-up: write the values before the directions
    out[0] = out[1] = 0;
    direction[0] = TX_FAULT | TX_DISABLE | EMPTY | NO_LIGHT | RATE_0 | RATE_1;      // selection lines: always outputs
    direction[1] = TX_FAULT | TX_DISABLE | EMPTY | NO_LIGHT | RATE_0 | RATE_1;      // the two free pins: outputs, low
    for (unsigned n = 0; n < 2; n++) {
        if (!(c->sfp[n] & SFP_SELECTED))
            continue;
        out[n] |= RATE_0 | RATE_1;                                                  // 10 Gb/s, laser on
        out[0] |= n ? SELECT_1 : SELECT_0;
        direction[n] &= (uint8_t)~(TX_DISABLE | RATE_0 | RATE_1);
    }
    b->expander_safe = false;
    if (!write(b, ADDR_SFP_IO, (const uint8_t[]){IO_OUTPUT, out[0], out[1]}, 3) ||
        !write(b, ADDR_SFP_IO, (const uint8_t[]){IO_DIRECTION, direction[0], direction[1]}, 3) ||
        !read(b, ADDR_SFP_IO, IO_DIRECTION, check, 2) || check[0] != direction[0] || check[1] != direction[1] ||
        !read(b, ADDR_SFP_IO, IO_OUTPUT, check, 2) || check[0] != out[0] || check[1] != out[1])
        return false;
    c->sfp_request = 0;
    c->sfp_ready = true;
    return true;
}

static void expander_status(struct bus *b, struct control *c)
{
    uint8_t in[2];

    if (!read(b, ADDR_SFP_IO, IO_INPUT, in, 2))
        return;
    for (unsigned n = 0; n < 2; n++)
        c->sfp[n] = (uint8_t)((c->sfp[n] & SFP_SELECTED) | (in[n] & (TX_FAULT | EMPTY | NO_LIGHT)));
}

static void exhaust(struct bus *b, struct control *c)
{
    uint8_t t[2];

    if (read(b, ADDR_EXHAUST, 0, t, 2))     // 11 bits, 0.125 C each
        control_exhaust(c, (int16_t)((int16_t)(t[0] << 8 | t[1]) / 32 * 10 / 8));
}

// The sensor stops branch A without the controller, output active low. After power-up its limit is 80 C
static void exhaust_limits(struct bus *b)
{
    static const struct { uint8_t reg, length, value[2]; } wanted[] = {
        {1, 1, {0}}, {2, 2, {EXHAUST_AGAIN_C, 0}}, {3, 2, {EXHAUST_HARD_C, 0}}
    };
    uint8_t value[2] = {0};

    for (unsigned i = 0; i < 3; i++) {
        if (!read(b, ADDR_EXHAUST, wanted[i].reg, value, wanted[i].length))
            return;
        if (value[0] != wanted[i].value[0] || (wanted[i].length > 1 && value[1] != wanted[i].value[1]))
            write(b, ADDR_EXHAUST, (const uint8_t[]){wanted[i].reg, wanted[i].value[0], wanted[i].value[1]},
                  (uint8_t)(1 + wanted[i].length));
    }
}

static enum i2c_result channel(struct bus *b, uint8_t n, bool open)
{
    static const struct { uint8_t address, bit; } path[MODULES] = {
        {ADDR_MUX_A, 1}, {ADDR_MUX_A, 2}, {ADDR_MUX_B, 2}, {ADDR_MUX_B, 1}
    };
    const enum i2c_result result = hal_i2c(path[n].address, (const uint8_t[]){open ? path[n].bit : 0}, 1, 0, 0);
    if (result != I2C_OK)
        b->errors++;
    return result;
}

static void close_channel(struct bus *b, const struct control *c)
{
    // Without supply the switch chip is in reset and all channels are off
    if (channel(b, b->open, false) == I2C_OK || !(b->open < 2 ? c->out.enable_a : c->out.enable_b))
        b->open = MODULE_NONE;
}

static void talk(struct bus *b, struct control *c, uint8_t n)
{
    uint8_t in[MODULE_RECORD], out[1 + CARD_RECORD] = {CARD_OFFSET};
    const enum i2c_result opened = channel(b, n, true);

    if (opened == I2C_NO_ANSWER)
        return;                             // the switch chip did not take the order, the channel is still off
    b->open = n;
    if (opened == I2C_OK) {
        // A module without the software does not answer: normal while it starts, not an error
        const uint8_t start = 0;
        if (hal_i2c(ADDR_MODULE, &start, 1, in, sizeof in) == I2C_OK) {
            control_module(c, n, in);
            control_card(c, n, out + 1);
            write(b, ADDR_MODULE, out, sizeof out);
        }
    }
    close_channel(b, c);
}

// A module can hold the lines low. Nine clocks help when it only lost a clock.
// Otherwise the module with the open channel gets a reset. If that is not enough,
// the exhaust sensor stays silent and the card stops with a sensor fault.
static void unblock(struct bus *b, struct control *c)
{
    if (!b->blocked) {
        b->blocked = true;
        b->blocked_ms = c->now;
    }
    b->errors++;
    hal_i2c_clear();
    if (b->open != MODULE_NONE && c->now - b->blocked_ms >= BLOCKED_MS && control_reset_module(c, b->open)) {
        b->paused[b->open] = true;
        b->pause_ms[b->open] = c->now + PAUSE_MS;
    }
}

void bus_init(struct bus *b, uint32_t now)
{
    // The first temperature is ready 100 ms after power-up
    *b = (struct bus){.exhaust_ms = now, .limits_ms = now - LIMITS_MS, .module_ms = now, .sfp_ms = now,
                      .retry_ms = now - RETRY_MS, .open = MODULE_NONE};
}

void bus_step(struct bus *b, struct control *c)
{
    const uint32_t now = c->now;

    if (!hal_i2c_free()) {
        unblock(b, c);
        return;
    }
    b->blocked = false;
    if (b->open != MODULE_NONE) {           // before anything else: the module bus can have the same addresses
        close_channel(b, c);
    } else if (!c->out.enable_a && !b->expander_safe && now - b->retry_ms >= RETRY_MS) {
        b->retry_ms = now;
        b->expander_safe = expander_off(b);
        c->sfp[0] = c->sfp[1] = 0;
    } else if (c->sfp_request) {
        expander_setup(b, c);
    } else if (now - b->exhaust_ms >= EXHAUST_MS) {
        b->exhaust_ms = now;
        exhaust(b, c);
    } else if (now - b->module_ms >= MODULE_MS) {
        const uint8_t n = b->next;
        b->module_ms = now;
        b->next = (uint8_t)((n + 1) % MODULES);
        if (b->paused[n] && (int32_t)(now - b->pause_ms[n]) >= 0)
            b->paused[n] = false;
        if (c->out.release[n] && !b->paused[n])
            talk(b, c, n);
    } else if (now - b->limits_ms >= LIMITS_MS) {
        b->limits_ms = now;
        exhaust_limits(b);
    } else if (now - b->sfp_ms >= SFP_MS && !b->expander_safe) {
        b->sfp_ms = now;
        expander_status(b, c);
    }
}
