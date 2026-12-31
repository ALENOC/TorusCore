// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#include <assert.h>
#include "../cooling_guard.h"

static const struct cooling_inputs good = {true, true, true, true, true};

static void expect(struct cooling_guard *g, struct cooling_inputs in,
                   uint32_t ms, bool a, bool load)
{
    // Test fixture timeout only. Production requires measured spin-up time.
    struct cooling_permit out = cooling_step(g, in, ms, 1000);
    assert(out.a == a && out.load == load);
}

int main(void)
{
    for (unsigned bits = 0; bits < 16; ++bits) {
        struct cooling_guard g = {0};
        struct cooling_inputs in = {true, bits & 1, bits & 2, bits & 4, bits & 8};
        expect(&g, good, UINT32_MAX - 29, true, false);
        expect(&g, good, 19, true, false);
        expect(&g, good, 20, true, true);
        expect(&g, in, 21, bits == 15, bits == 15);
        expect(&g, (struct cooling_inputs){.healthy = true, .a_good = true,
                                          .tach0 = true, .tach1 = true}, 22, false, false);
        expect(&g, good, 23, bits == 15, false);
        assert((g.state == TRIPPED) == (bits != 15));
    }
    struct cooling_guard g = {0};
    struct cooling_inputs spin = {.request_a = true, .healthy = true};
    expect(&g, (struct cooling_inputs){0}, 0, false, false);
    expect(&g, spin, 1, true, false);
    spin.a_good = spin.tach0 = true;
    expect(&g, spin, 1000, true, false);
    expect(&g, good, 1001, false, false);
    assert(g.state == TRIPPED);
    g = (struct cooling_guard){0};
    expect(&g, spin, 0, true, false);
    spin.a_good = false;
    expect(&g, spin, 1, false, false);
    assert(g.state == TRIPPED);
}
