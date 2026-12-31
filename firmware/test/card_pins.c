// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// The model of the card with simple functions, for test/emulate.py
#include <string.h>
#include "card.h"

// Bits: 0 and 1 enables, 2 PCIe switch, 3 to 6 resets released, 7 to 10 boot straps low
void pins_out(unsigned bits, unsigned duty)
{
    card.out.enable_a = bits & 1;
    card.out.enable_b = bits & 2;
    card.out.switch_run = bits & 4;
    for (unsigned n = 0; n < MODULES; n++) {
        card.out.release[n] = bits >> (3 + n) & 1;
        card.out.boot_low[n] = bits >> (7 + n) & 1;
    }
    card.out.duty = (uint8_t)duty;
}

// Bits: 0 slot, 1 switch supply, 2 to 5 PCB-A, 6 to 9 PCB-B, 10 and 11 bridge, 12 and 13 cable, 14 I2C free
unsigned pins_in(uint16_t adc[ADC_INPUTS])
{
    struct inputs in;
    card_inputs(&in);
    memcpy(adc, in.adc, sizeof in.adc);
    return in.slot_ok | in.switch_ok << 1 | in.rails_a << 2 | in.rails_b << 6 | in.bridge_a << 10 | in.bridge_b << 11 |
           in.sense << 12 | card_i2c_free() << 14;
}

unsigned pins_tach(unsigned n)
{
    return card.tach[n].pulses;
}

void set(const char *name, unsigned n, double value)
{
    struct card *k = &card;
    if (!strcmp(name, "sense")) k->sense = (uint8_t)value;
    else if (!strcmp(name, "fan")) k->fan_power[n] = value;
    else if (!strcmp(name, "rail_lost")) k->rail_lost = (uint8_t)value;
    else if (!strcmp(name, "boot_s")) k->boot_s = value;
    else if (!strcmp(name, "holds_bus")) k->holds_bus[n] = value != 0;
    else if (!strcmp(name, "sfp")) k->sfp[n] = value != 0;
    else if (!strcmp(name, "load")) k->load[n] = value;
    else if (!strcmp(name, "aux_12v")) k->aux_12v = value != 0;
}

double get(const char *name, unsigned n)
{
    const struct card *k = &card;
    if (!strcmp(name, "rpm")) return k->rpm[n];
    if (!strcmp(name, "exhaust")) return k->exhaust;
    if (!strcmp(name, "watts")) return k->watts_a + k->watts_b;
    if (!strcmp(name, "conflicts")) return k->conflicts;
    if (!strcmp(name, "driven_s")) return k->driven_s;
    if (!strcmp(name, "records")) return k->records;
    if (!strcmp(name, "expander")) return k->expander[n];
    if (!strcmp(name, "holds_bus")) return k->holds_bus[n];
    if (!strcmp(name, "awake")) return k->awake[n];
    return -1;
}
