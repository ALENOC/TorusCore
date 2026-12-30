// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#ifndef TORUS_COOLING_GUARD_H
#define TORUS_COOLING_GUARD_H

#include <stdbool.h>
#include <stdint.h>

// Local fans only. Initialize to zero at cold start. A trip survives a
// withdrawn request. The caller must preserve the latch across warm resets.
enum cooling_state { OFF, SPINUP, READY, TRIPPED };

struct cooling_guard {
    enum cooling_state state;
    uint32_t started_ms;
    bool saw_a;
};

struct cooling_inputs {
    bool request_a;      // separate sequencer checks cable and startup budget
    bool healthy;        // fresh telemetry, safe temperatures and no faults
    bool a_good;         // all four required A power-good inputs
    bool tach0, tach1;   // fresh, speed-qualified pulse trains, not pin levels
};

struct cooling_permit {
    bool a;
    bool load;           // permits reset release and B, subject to sequencer
};

static inline struct cooling_permit cooling_step(struct cooling_guard *g,
    struct cooling_inputs in, uint32_t now_ms, uint32_t timeout_ms)
{
    if (g->state == TRIPPED)
        return (struct cooling_permit){false, false};

    if (g->state == OFF && in.request_a) {
        g->state = SPINUP;
        g->started_ms = now_ms;
        g->saw_a = false;
    }

    bool cooled = in.tach0 && in.tach1 && in.a_good;
    uint32_t elapsed = now_ms - g->started_ms;
    if (g->state != OFF) {
        if (!in.healthy || (g->saw_a && !in.a_good) ||
            (g->state == READY && !cooled) ||
            (g->state == SPINUP && elapsed >= timeout_ms)) {
            g->state = TRIPPED;
        } else if (!in.request_a) {
            g->state = OFF;
        } else if (g->state == SPINUP && cooled && elapsed >= 50) {
            g->state = READY;
        }
        g->saw_a |= in.a_good;
    }
    return (struct cooling_permit){g->state == SPINUP || g->state == READY,
                                   g->state == READY};
}
#endif
