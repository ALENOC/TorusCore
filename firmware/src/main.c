// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#include "board.h"
#include "bus.h"
#include "control.h"
#include "hal.h"
#include "status.h"
#include "stm32g030.h"

__attribute__((section(".status"), used)) volatile struct status torus_status;
uint8_t torus_console[CONSOLE_SIZE];
extern uint32_t stack_limit;

static struct control control;
static struct bus bus;

static void publish(const struct control *c, const struct inputs *in, uint8_t reset_flags, uint32_t took)
{
    volatile struct status *s = &torus_status;

    s->uptime_ms = c->now;
    s->state = (uint8_t)c->state;
    s->fault = (uint8_t)c->fault;
    s->fault_detail = c->fault_detail;
    s->reset_flags = reset_flags;
    s->flags = control_flags(c);
    s->cable = in->sense;
    s->rails = (uint8_t)(in->rails_a | in->rails_b << 4);
    s->duty = c->out.duty;
    s->limit_w = c->limit_w;
    s->power_w10 = (uint16_t)(c->power_mw / 100);
    s->exhaust_c10 = c->exhaust_c10;
    s->board_c10 = c->board_c10;
    s->standby_mv = c->vdd_mv;
    s->bus_errors = bus.errors;
    s->mux = c->out.mux;
    if (took > s->slowest_ms)
        s->slowest_ms = (uint8_t)(took > 255 ? 255 : took);
    for (unsigned n = 0; n < 2; n++) {
        s->current_ma[n] = c->current_ma[n];
        s->rpm[n] = c->fan[n].rpm;
        s->sfp[n] = c->sfp[n];
    }
    for (unsigned n = 0; n < MODULES; n++) {
        const struct module *m = &c->module[n];
        const uint32_t age = m->seen ? c->now - m->fresh_ms : UINT16_MAX;
        s->module[n].case_c10 = m->case_c10;
        s->module[n].memory_c10 = m->memory_c10;
        s->module[n].power_w10 = m->power_w10;
        s->module[n].age_ms = (uint16_t)(age > UINT16_MAX ? UINT16_MAX : age);
    }
    s->console_next = (uint16_t)((CONSOLE_SIZE - DMA1_CNDTR1) % CONSOLE_SIZE);
}

static void debugger_command(struct control *c)
{
    volatile struct status *s = &torus_status;

    if (s->key != COMMAND_KEY)
        return;
    s->key = 0;
    s->accepted = control_command(c, s->command, s->argument);
    s->done++;
}

int main(void)
{
    struct latch latch;
    struct inputs in;
    uint32_t next;

    stack_limit = COMMAND_KEY;
    hal_init();
    const uint8_t reset_flags = hal_latch_read(&latch);
    if (!latch.fault && latch.running) {    // the card had power and the controller restarted
        latch.fault = F_RESET;
        latch.detail = reset_flags;
    }
    control_init(&control, hal_ms(), (enum fault)latch.fault, latch.detail);
    bus_init(&bus, hal_ms());
    torus_status.magic = STATUS_MAGIC;
    torus_status.version = 1;
    torus_status.size = sizeof torus_status;
    torus_status.console = (uint32_t)(uintptr_t)torus_console;
    torus_status.console_size = CONSOLE_SIZE;

    next = hal_ms();
    for (;;) {
        while ((int32_t)(hal_ms() - next) < 0)
            hal_wait();
        const uint32_t start = hal_ms();
        next = start - next < LOOP_MS ? next + LOOP_MS : start + LOOP_MS;

        hal_read(&in);
        debugger_command(&control);
        control_step(&control, &in, start);
        latch = (struct latch){(uint8_t)control.fault, control.fault_detail, control.out.enable_a};
        hal_latch_write(latch);             // before the power, so that no reset can hide a fault
        hal_write(&control.out);
        bus_step(&bus, &control);
        publish(&control, &in, reset_flags, hal_ms() - start);
        if (stack_limit == COMMAND_KEY)     // the stack did not reach the variables
            hal_watchdog();
    }
}
