// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Work on I2C1: exhaust sensor, SFP+ expander and the software of the modules.
#ifndef TORUS_BUS_H
#define TORUS_BUS_H

#include "control.h"

struct bus {
    uint32_t exhaust_ms, limits_ms, module_ms, sfp_ms, retry_ms, blocked_ms;
    uint32_t pause_ms[MODULES];             // no access to this module before this time
    bool paused[MODULES];
    bool expander_safe, blocked;
    uint8_t next, open;                     // module whose channel is open, or MODULE_NONE
    uint16_t errors;
};

void bus_init(struct bus *b, uint32_t now);
void bus_step(struct bus *b, struct control *c);    // at most one job for each call

#endif
