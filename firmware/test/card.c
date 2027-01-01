// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#include <math.h>
#include <string.h>
#include "card.h"

struct card card;

static double toward(double value, double target, double step)
{
    return value < target ? fmin(value + step, target) : fmax(value - step, target);
}

void card_start(void)
{
    card = (struct card){
        .slot_12v = true, .switch_rail = true, .aux_12v = true, .sense = 0, .bridge = true,
        .fan_power = {1, 1}, .fan_rpm = 15000, .inlet = 30, .airflow = 1, .load = {12, 12, 12, 12},
        .software = {true, true, true, true}, .boot_s = 8, .rise_s = 0.04, .vdd = 3.3, .obeys = 1, .resolution = 0.1,
        .chip = {30, 30, 30, 30}, .sink = 30, .boards = 30, .exhaust = 30, .board = 30,
        .sensor = {{30, 0}, {0, 0}, {75, 0}, {80, 0}},
        .expander = {0, 0, 0xFF, 0xFF, 0, 0, 0xFF, 0xFF}
    };
}

static uint8_t crc(const uint8_t *data, unsigned length)    // own copy: the test must not trust the firmware
{
    unsigned rest = 0;
    for (unsigned i = 0; i < 8 * length; i++) {
        rest = rest << 1 ^ ((data[i / 8] >> (7 - i % 8) & 1u) << 8);
        if (rest & 0x100)
            rest ^= 0x107;
    }
    return (uint8_t)rest;
}

static void put(uint8_t *p, int value)
{
    p[0] = (uint8_t)(value & 0xFF);
    p[1] = (uint8_t)(value >> 8 & 0xFF);
}

static double watts(unsigned n)             // the software sees the order to slow down in the record of the card
{
    const uint8_t *r = card.memory[n] + 0x40;
    return card.load[n] * (r[0] == 'C' && r[3] & 1 ? card.obeys : 1);
}

static void module_software(unsigned n, double step)
{
    uint8_t *r = card.memory[n];
    const bool power = n < 2 ? card.volts_a > 11 : card.volts_b > 11;

    if (!power || !card.out.release[n]) {
        card.awake[n] = 0;
        memset(r, 0, sizeof card.memory[n]);
        if (!card.holds_bus_in_reset || !power)
            card.holds_bus[n] = false;
        return;
    }
    const double before = card.awake[n];
    card.awake[n] += step;
    if (!card.software[n] || card.awake[n] < card.boot_s || card.holds_bus[n])
        return;
    if (floor(before * 2) == floor(card.awake[n] * 2) && r[0] == 'T')
        return;                             // a new record twice per second
    const uint8_t sequence = card.frozen[n] ? r[2] : (uint8_t)(r[2] + 1);
    r[0] = 'T';
    r[1] = 1;
    r[2] = sequence;
    r[3] = card.configured[n];
    put(r + 4, (int)lround(round((card.chip[n] + card.offset) / card.resolution) * card.resolution * 10));
    put(r + 6, INT16_MIN);
    put(r + 8, (int)lround(watts(n) * 10));
    memset(r + 10, 0, 5);
    r[15] = crc(r, 15);
}

static void step(double dt)
{
    struct card *k = &card;
    double heat = 0, hot = 0;

    // The output of the exhaust sensor holds the enable of branch A low, the fan supply that of B
    const double limit = k->sensor[3][0], again = k->sensor[2][0];
    k->too_hot = k->too_hot ? k->exhaust > again : k->exhaust >= limit;
    const bool fan_supply = k->volts_a > 10 && !k->fan_supply_lost;
    const bool on_a = k->out.enable_a && k->aux_12v && !k->too_hot;
    const bool on_b = k->out.enable_b && k->aux_12v && fan_supply;
    k->volts_a = toward(k->volts_a, on_a ? 12 : 0, on_a ? 1900 * dt : 6000 * dt);
    k->volts_b = toward(k->volts_b, on_b ? 12 : 0, on_b ? 1900 * dt : 6000 * dt);
    k->up_a = k->volts_a > 11.9 ? k->up_a + dt : 0;
    k->up_b = k->volts_b > 11.9 && k->bridge ? k->up_b + dt : 0;
    k->rails_a = (uint8_t)((k->up_a > 0.001 ? RAIL_EFUSE : 0) | (k->up_a > k->rise_s / 3 ? RAIL_3V3 : 0) |
                           (k->up_a > k->rise_s ? RAIL_5V_FIRST | RAIL_5V_SECOND : 0)) & ~k->rail_lost & 15;
    k->rails_b = (uint8_t)((k->volts_b > 11.9 ? RAIL_EFUSE : 0) | (k->up_b > k->rise_s / 3 ? RAIL_3V3 : 0) |
                           (k->up_b > k->rise_s ? RAIL_5V_FIRST | RAIL_5V_SECOND : 0)) & ~(k->rail_lost >> 4) & 15;

    double speed = 0;
    for (unsigned n = 0; n < 2; n++) {
        const double target = fan_supply ? k->fan_rpm * k->out.duty / 100 * k->fan_power[n] : 0;
        k->rpm[n] += (target - k->rpm[n]) * dt / 0.6;
        const double before = k->turns[n];
        k->turns[n] += k->rpm[n] / 60 * dt;
        if (floor(before * 2) != floor(k->turns[n] * 2)) {
            k->tach[n].pulses++;
            k->tach[n].last = (uint32_t)(k->time * 1e4);
        }
        speed += k->rpm[n] / k->fan_rpm / 2;
    }

    for (unsigned n = 0; n < MODULES; n++) {
        const bool runs = (n < 2 ? k->rails_a : k->rails_b) == RAILS_ALL && k->out.release[n];
        const double load = runs ? watts(n) : 0;
        heat += load;
        k->chip[n] += (k->sink + 0.21 * load - k->chip[n]) * dt / 0.84;
        module_software(n, dt);
        hot = fmax(hot, k->chip[n]);
    }
    k->hottest = fmax(k->hottest, hot);
    k->over_s = hot > 80 ? k->over_s + dt : 0;
    const bool hot_kit = k->fan_rpm > 19000;
    const double fan_watts = (hot_kit ? 38.4 : 11.8) * pow(speed, 3);
    k->watts_a = k->volts_a > 11 ? ((k->out.release[0] ? watts(0) : 1) + (k->out.release[1] ? watts(1) : 1)) / 0.93 + 9 + fan_watts : 0;
    k->watts_b = k->volts_b > 11 ? ((k->out.release[2] ? watts(2) : 1) + (k->out.release[3] ? watts(3) : 1)) / 0.93 + 5 : 0;

    // Heatsink with 250 J/K and boards with 478 J/K. Air in CFM, 17.8 with the quiet kit and 25.2 with the hot kit at full speed.
    // Both sensors stand under the duct. They show the board, which the parts around them heat, more than the air.
    const double air = fmax((hot_kit ? 25.2 : 17.8) * pow(speed, 1.4) * k->airflow, 0.3);
    const double to_boards = (k->sink - k->boards) / 0.14, rise = k->sink - k->inlet;
    const bool on = k->volts_a > 11;        // the PCIe switch stays warm without the cable
    k->sink += (heat - rise / (0.026 + 1.96 / air) - to_boards) * dt / 250;
    k->boards += to_boards * dt / 478;
    k->exhaust += (k->inlet + 0.46 * rise + 0.29 * fmin(70, on ? 1.8 * (heat + 10) / air : 0) + (on ? 16.5 : 7) - k->exhaust) * dt / 100;
    k->board += (k->inlet + 0.63 * rise + (on ? 20.5 : 8) - k->board) * dt / 100;
    k->sensor[0][0] = (uint8_t)(int8_t)floor(k->exhaust);
    k->sensor[0][1] = (uint8_t)((unsigned)floor((k->exhaust - floor(k->exhaust)) * 8) << 5);

    // Chips on boards without supply lose their channels
    if (!(k->rails_a & RAIL_3V3))
        k->channel[0] = k->channel[1] = 0;
    if (!(k->rails_b & RAIL_3V3))
        k->channel[2] = 0;
    if ((k->channel[0] != 0) + (k->channel[1] != 0) + (k->channel[2] != 0) > 1 || k->channel[1] == 3 || k->channel[2] == 3)
        k->conflicts++;
    // High levels into chips without 3.3 V
    if (!(k->rails_a & RAIL_3V3) && ((k->expander[2] & ~k->expander[6]) | (k->expander[3] & ~k->expander[7])))
        k->driven_s += dt;
    k->time += dt;
}

void card_advance(double seconds)
{
    while (seconds > 1e-9) {
        const double dt = fmin(seconds, 1e-3);
        step(dt);
        seconds -= dt;
    }
}

void card_inputs(struct inputs *in)
{
    const struct card *k = &card;
    const double ntc = 10000 * exp((k->board >= 25 ? 3434 : 3380) * (1 / (k->board + 273.15) - 1 / 298.15));

    *in = (struct inputs){
        .slot_ok = k->slot_12v, .switch_ok = k->switch_rail && k->slot_12v,
        .rails_a = k->rails_a, .rails_b = k->bridge ? k->rails_b : k->rails_b & RAIL_EFUSE,
        .bridge_a = k->bridge, .bridge_b = k->bridge, .sense = k->sense, .reference_cal = 1655
    };
    in->adc[ADC_CURRENT_A] = (uint16_t)fmin(4095, k->watts_a / 12 * 0.020009 / k->vdd * 4096);
    in->adc[ADC_CURRENT_B] = (uint16_t)fmin(4095, k->watts_b / 12 * 0.020009 / k->vdd * 4096);
    in->adc[ADC_BOARD] = k->ntc == 1 ? 4095 : k->ntc == 2 ? 0 : (uint16_t)(4096 * ntc / (ntc + 10000));
    in->adc[ADC_REFERENCE] = (uint16_t)(1.2122 / k->vdd * 4096);
    in->tach[0] = k->tach[0];
    in->tach[1] = k->tach[1];
}

// ---------------------------------------------------------------- I2C1

static bool module_open(unsigned n)
{
    static const uint8_t bit[MODULES] = {1, 2, 2, 1};
    return card.channel[n < 2 ? 1 : 2] & bit[n];
}

bool card_i2c_free(void)
{
    for (unsigned n = 0; n < MODULES; n++)
        if (module_open(n) && card.holds_bus[n])
            return false;
    return true;
}

enum i2c_result card_i2c(uint8_t address, const uint8_t *tx, uint8_t tx_length, uint8_t *rx, uint8_t rx_length)
{
    struct card *k = &card;
    uint8_t *data = 0;
    unsigned size = 0;

    if (!card_i2c_free())
        return I2C_FAILED;
    if (address >= 0x70 && address <= 0x72) {
        const unsigned chip = address - 0x70u;
        if (!((chip == 2 ? k->bridge ? k->rails_b : 0 : k->rails_a) & RAIL_3V3))
            return I2C_NO_ANSWER;
        if (tx_length)
            k->channel[chip] = tx[tx_length - 1] & 3;
        for (unsigned i = 0; i < rx_length; i++)
            rx[i] = k->channel[chip];
        // a module that crashed holds the lines as soon as its channel is open
        return I2C_OK;
    }
    if (address == 0x48 && !k->silent_exhaust) {
        if (tx_length && tx[0] > 3)
            return I2C_NO_ANSWER;
        static unsigned pointer;
        if (tx_length)
            pointer = tx[0];
        data = k->sensor[pointer];
        size = 2;
        for (unsigned i = 1; i < tx_length && pointer; i++)
            data[i - 1] = tx[i];
        for (unsigned i = 0; i < rx_length; i++)
            rx[i] = data[i % size];
        return I2C_OK;
    }
    if (address == 0x21 && !k->silent_expander) {
        static unsigned command;
        if (tx_length)
            command = tx[0] & 7;
        for (unsigned i = 1; i < tx_length; i++, command ^= 1)
            if (command > 1)
                k->expander[command] = tx[i];
        const bool supply = k->rails_a & RAIL_3V3;
        for (unsigned port = 0; port < 2; port++) {     // levels at the pins
            const uint8_t outside = (uint8_t)(supply ? (k->sfp[port] ? 0 : 4) : 0);
            k->expander[port] = (uint8_t)((k->expander[2 + port] & ~k->expander[6 + port]) | (outside & k->expander[6 + port]));
        }
        for (unsigned i = 0; i < rx_length; i++, command ^= 1)
            rx[i] = k->expander[command];
        return I2C_OK;
    }
    for (unsigned n = 0; n < MODULES; n++) {
        if (!module_open(n) || address != 0x64 || !k->software[n] || k->awake[n] < k->boot_s)
            continue;
        uint8_t position = tx_length ? tx[0] : 0;
        for (unsigned i = 1; i < tx_length; i++)
            k->memory[n][position++] = tx[i];
        for (unsigned i = 0; i < rx_length; i++)
            rx[i] = k->memory[n][position++];
        k->records++;
        return I2C_OK;
    }
    return I2C_NO_ANSWER;
}
