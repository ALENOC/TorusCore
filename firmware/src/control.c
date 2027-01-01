// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
#include "control.h"
#include "board.h"

struct point { int16_t x; uint8_t percent; };

// Index: SENSE1, SENSE0 (0 = grounded). Power at start and after software configuration.
static const struct { uint16_t initial_w, sustained_w; } cable_table[4] = {
    {375, 600}, {225, 450}, {150, 300}, {0, 0}
};

static bool seen(uint8_t *count, bool bad, uint8_t limit)
{
    if (!bad)
        *count = 0;
    else if (*count < limit)
        ++*count;
    return *count == limit;
}

static void enter(struct control *c, enum state state)
{
    c->state = state;
    c->since = c->now;
}

static void forget_module(struct module *m)
{
    *m = (struct module){.case_c10 = TEMP_NONE, .memory_c10 = TEMP_NONE};
}

static void all_off(struct control *c)
{
    if (c->out.enable_a)
        c->off_ms = c->now;
    c->out.enable_a = c->out.enable_b = c->out.uart_tx = false;
    for (unsigned n = 0; n < MODULES; n++) {
        c->out.release[n] = c->out.boot_low[n] = false;
        forget_module(&c->module[n]);
    }
    for (unsigned n = 0; n < FANS; n++)
        c->fan[n].good = 0;
    c->guard = (struct cooling_guard){0};
    c->job = JOB_NONE;
    c->sfp_request = 0;
    c->sfp_ready = c->host_ready = c->throttle = c->no_telemetry = false;
}

static void trip(struct control *c, enum fault fault, uint8_t detail)
{
    if (c->state == ST_FAULT)
        return;
    all_off(c);
    c->fault = fault;
    c->fault_detail = detail;
    c->run = false;                         // no restart without a person
    enter(c, ST_FAULT);
}

void control_init(struct control *c, uint32_t now, enum fault latched, uint8_t detail)
{
    *c = (struct control){
        .now = now, .since = now, .run = true, .off_ms = now - OFF_MS,
        .board_c10 = TEMP_NONE, .exhaust_c10 = TEMP_NONE, .fan_c10 = TEMP_NONE,
        .sense = 3, .sense_ms = now, .bridge_ms = now, .supply_ms = now, .slow_ms = now, .duty_x100 = 10000, .out.duty = 100
    };
    all_off(c);
    if (latched != F_NONE)
        trip(c, latched, detail);
}

// ---------------------------------------------------------------- measurements

static int16_t board_temperature(uint16_t raw)
{
    // 10 kOhm NTC (B = 3434 K) to ground, 10 kOhm to the standby supply, -20 to 120 C in steps of 10 C
    static const uint16_t table[] = {3614, 3354, 3024, 2645, 2245, 1854, 1497, 1191, 941, 741, 584, 462, 368, 295, 239};
    enum { LAST = sizeof table / sizeof *table - 1 };
    unsigned i = 1;

    if (raw > table[0] || raw < table[LAST])
        return TEMP_NONE;                   // open or short circuit
    while (raw < table[i])
        i++;
    return (int16_t)(-200 + 100 * (int)i - 100 * (raw - table[i]) / (table[i - 1] - table[i]));
}

static void measure_fan(struct control *c, struct fan *f, const struct tach *t)
{
    const uint32_t pulses = t->pulses - f->before.pulses, ticks = t->last - f->before.last;
    const uint32_t rpm = pulses && ticks ? 300000 * pulses / ticks : 0;   // two pulses for each turn
    const bool running = c->guard.state == READY;
    const bool settled = c->now - c->full_ms >= FAN_SETTLE_MS;            // long enough at full speed

    f->before = *t;
    f->rpm = rpm > UINT16_MAX ? UINT16_MAX : (uint16_t)rpm;
    if (f->rpm >= (running && !settled ? FAN_RUN_RPM : FAN_START_RPM)) {
        f->good_ms = c->now;
        if (f->good < 3)
            f->good++;
    } else if (!running || c->now - f->good_ms >= FAN_LOST_MS) {
        f->good = 0;
    }
}

static bool measure(struct control *c, const struct inputs *in)
{
    const uint32_t reference = in->adc[ADC_REFERENCE];
    const uint32_t vdd = reference ? 3000u * in->reference_cal / reference : 0;
    const int16_t board = board_temperature(in->adc[ADC_BOARD]);
    int32_t power = 0;

    c->vdd_mv = vdd > UINT16_MAX ? UINT16_MAX : (uint16_t)vdd;
    for (unsigned n = 0; n < 2; n++) {
        const uint32_t ma = in->adc[ADC_CURRENT_A + n] * (uint32_t)c->vdd_mv / 4096 * IMON_MA_PER_MV;
        c->current_ma[n] = ma > UINT16_MAX ? UINT16_MAX : (uint16_t)ma;
        power += c->current_ma[n] * 12;
    }
    c->power_mw = (uint32_t)((int32_t)c->power_mw + (power - (int32_t)c->power_mw) / 64);
    if (board != TEMP_NONE) {
        c->board_c10 = board;
        c->board_ms = c->now;
    }
    if (c->now - c->slow_ms < 100)
        return false;
    c->slow_ms += 100;
    for (unsigned n = 0; n < FANS; n++)
        measure_fan(c, &c->fan[n], &in->tach[n]);
    if (c->guard.state == READY && c->now - c->full_ms >= FAN_SETTLE_MS)
        c->hot_kit = c->fan[0].rpm >= FAN_HOT_KIT_RPM && c->fan[1].rpm >= FAN_HOT_KIT_RPM;
    return true;
}

void control_exhaust(struct control *c, int16_t c10)
{
    c->exhaust_c10 = c10;
    c->exhaust_ms = c->now;
    seen(&c->exhaust_hot, c10 >= EXHAUST_TRIP, 3);
}

static bool fresh(const struct control *c, unsigned n)
{
    return c->module[n].seen && c->now - c->module[n].fresh_ms < TELEMETRY_TIMEOUT_MS;
}

static int16_t hottest(const struct control *c)
{
    int16_t hot = TEMP_NONE;
    for (unsigned n = 0; n < MODULES; n++) {
        const struct module *m = &c->module[n];
        const int16_t t = m->case_c10 > m->memory_c10 ? m->case_c10 : m->memory_c10;
        if (fresh(c, n) && t > hot)
            hot = t;
    }
    return hot;
}

// ---------------------------------------------------------------- faults

static uint8_t supply_problem(const struct control *c, const struct inputs *in)
{
    if (!in->slot_ok)
        return SUPPLY_SLOT;
    if (!in->switch_ok)
        return SUPPLY_SWITCH;
    return c->vdd_mv < VDD_MIN_MV || c->vdd_mv > VDD_MAX_MV ? SUPPLY_STANDBY : 0;
}

// Slot, standby supply and PCIe switch. The switch has its own supply from the slot and keeps running
// after a fault of the modules, so that the PC does not lose the link.
static uint8_t slot_side(struct control *c, const struct inputs *in)
{
    const uint8_t problem = supply_problem(c, in);
    const bool bad = seen(&c->bad_supply, problem != 0, 2);

    if (problem)
        c->supply_ms = c->now;
    if (bad) {
        c->out.switch_run = false;
        if (c->state == ST_CABLE)
            enter(c, ST_STANDBY);
    } else if (c->now - c->supply_ms >= SUPPLY_STABLE_MS) {
        c->out.switch_run = true;
    }
    return bad ? problem : 0;
}

// The first fault that is found while branch A has power
static enum fault look(struct control *c, const struct inputs *in, uint8_t supply, bool a_good, bool b_good,
                       uint8_t *detail)
{
    const uint32_t power_w = c->power_mw / 1000;

    if (seen(&c->bad_sense, in->sense != c->sense, 3))
        return *detail = in->sense, F_CABLE;
    if (supply)
        return *detail = supply, F_SUPPLY;
    if (seen(&c->bad_bridge, c->with_b && !(in->bridge_a && in->bridge_b), 2))
        return F_BRIDGE;

    *detail = RAILS_ALL & ~in->rails_a;
    if (!a_good && (c->guard.saw_a || c->now - c->since >= RAIL_TIMEOUT_MS))
        return F_RAIL_A;
    *detail = RAILS_ALL & ~in->rails_b;
    if (c->out.enable_b && !b_good && (c->state != ST_POWER_B || c->now - c->since >= RAIL_TIMEOUT_MS))
        return F_RAIL_B;

    if (c->now - c->exhaust_ms >= SENSOR_TIMEOUT_MS)
        return *detail = SENSOR_EXHAUST, F_SENSOR;
    if (c->now - c->board_ms >= SENSOR_TIMEOUT_MS)
        return *detail = SENSOR_BOARD, F_SENSOR;

    for (unsigned n = 0; n < MODULES; n++)
        if (c->module[n].hot >= 2)
            return *detail = (uint8_t)(TEMP_MODULE_0 + n), F_TEMPERATURE;
    if (c->exhaust_hot >= 3)
        return *detail = TEMP_EXHAUST, F_TEMPERATURE;
    if (c->board_c10 < BOARD_TRIP)
        c->board_ok_ms = c->now;
    if (c->now - c->board_ok_ms >= POWER_TIMEOUT_MS)
        return *detail = TEMP_BOARD, F_TEMPERATURE;

    *detail = 0;
    if (power_w <= c->limit_w + c->limit_w / 20u)
        c->power_ok_ms = c->now;
    if (c->now - c->power_ok_ms >= POWER_TIMEOUT_MS)
        return F_POWER;
    if (!c->no_telemetry || power_w <= NO_TELEMETRY_W)
        c->telemetry_ok_ms = c->now;
    if (c->now - c->telemetry_ok_ms >= NO_TELEMETRY_MS)
        return F_TELEMETRY;
    return F_NONE;
}

static void supervise(struct control *c, const struct inputs *in, uint8_t supply)
{
    const bool a_good = !seen(&c->bad_a, in->rails_a != RAILS_ALL, 2);
    const bool b_good = !seen(&c->bad_b, in->rails_b != RAILS_ALL, 2);
    const bool tach0 = c->fan[0].good == 3, tach1 = c->fan[1].good == 3;
    uint8_t detail = 0;
    enum fault fault = look(c, in, supply, a_good, b_good, &detail);
    const enum cooling_state before = c->guard.state;
    const struct cooling_permit permit = cooling_step(&c->guard, (struct cooling_inputs){
        .request_a = true, .healthy = fault == F_NONE, .a_good = a_good, .tach0 = tach0, .tach1 = tach1
    }, c->now, SPINUP_TIMEOUT_MS);

    if (fault == F_NONE && !permit.a) {
        fault = F_FAN;
        detail = (uint8_t)((tach0 ? 0 : 1) | (tach1 ? 0 : 2));
    }
    if (fault != F_NONE)
        trip(c, fault, detail);
    else if (before != READY && permit.load)
        c->ready_ms = c->full_ms = c->now;
}

// ---------------------------------------------------------------- sequence

static void release_module(struct control *c, unsigned n)
{
    forget_module(&c->module[n]);
    c->out.release[n] = true;
}

// Everything that must be true before branch A may be switched on
static bool ready_to_start(struct control *c, const struct inputs *in)
{
    const uint32_t waited = c->now - c->since;

    if (!c->run || !cable_table[c->sense].initial_w || c->now - c->sense_ms < CABLE_STABLE_MS) {
        c->since = c->now;
        return false;
    }
    if (waited >= SENSOR_TIMEOUT_MS && c->now - c->exhaust_ms >= SENSOR_TIMEOUT_MS)
        return trip(c, F_SENSOR, SENSOR_EXHAUST), false;
    if (waited >= SENSOR_TIMEOUT_MS && c->now - c->board_ms >= SENSOR_TIMEOUT_MS)
        return trip(c, F_SENSOR, SENSOR_BOARD), false;
    if (waited >= OFF_MS && in->rails_a & RAIL_EFUSE)
        return trip(c, F_RAIL_A, RAIL_ON_BEFORE_START), false;     // the switch of branch A does not open
    return !(in->rails_a & RAIL_EFUSE) && c->now - c->off_ms >= OFF_MS &&
           c->exhaust_c10 != TEMP_NONE && c->now - c->exhaust_ms < SENSOR_TIMEOUT_MS && c->exhaust_c10 < START_MAX &&
           c->board_c10 != TEMP_NONE && c->now - c->board_ms < SENSOR_TIMEOUT_MS && c->board_c10 < START_MAX &&
           c->now - c->bridge_ms >= CABLE_STABLE_MS;
}

static void sequence(struct control *c, const struct inputs *in)
{
    const uint32_t elapsed = c->now - c->since;

    switch (c->state) {
    case ST_STANDBY:
        if (c->out.switch_run)
            enter(c, ST_CABLE);
        else if (elapsed >= SUPPLY_TIMEOUT_MS)
            trip(c, F_SUPPLY, supply_problem(c, in));
        break;
    case ST_CABLE:
        if (ready_to_start(c, in)) {
            c->with_b = c->bridge;
            c->bad_sense = c->bad_bridge = c->exhaust_hot = 0;
            c->bad_a = c->bad_b = 2;        // not good until all supplies are seen
            c->power_mw = 0;
            c->power_ok_ms = c->telemetry_ok_ms = c->board_ok_ms = c->full_ms = c->now;
            c->out.enable_a = true;
            enter(c, ST_POWER_A);
        }
        break;
    case ST_POWER_A:
        if (c->guard.state == READY) {      // supplies good, both fans at speed
            c->sfp_ready = false;
            c->sfp_request = 3;
            enter(c, ST_RELEASE_A);
        }
        break;
    case ST_RELEASE_A:
        if (elapsed >= RESET_HOLD_MS && c->sfp_ready) {
            release_module(c, 0);
            release_module(c, 1);
            enter(c, ST_RUN_A);
        } else if (elapsed >= SETUP_TIMEOUT_MS) {
            trip(c, F_SENSOR, SENSOR_EXPANDER);
        }
        break;
    case ST_RUN_A:
        // Without the bridge, or while the cable allows less than the full budget, branch B stays off.
        if (c->with_b && c->limit_w >= FULL_BUDGET_W && elapsed >= BRANCH_B_DELAY_MS) {
            c->out.enable_b = true;
            enter(c, ST_POWER_B);
        }
        break;
    case ST_POWER_B:
        if (in->rails_b == RAILS_ALL)
            enter(c, ST_RELEASE_B);
        break;
    case ST_RELEASE_B:
        if (elapsed >= RESET_HOLD_MS) {
            release_module(c, 2);
            release_module(c, 3);
            enter(c, ST_RUN_AB);
        }
        break;
    case ST_STOPPED:
        if (c->run)
            enter(c, ST_STANDBY);
        break;
    case ST_RUN_AB:
    case ST_FAULT:
        break;
    }
}

// The order comes between two steps, so the times count from one step before
static void module_job(struct control *c)
{
    const uint8_t n = c->job_module;
    const uint32_t t = c->now - c->job_ms;

    if (c->job == JOB_RESET && t >= RESET_HOLD_MS + LOOP_MS && (n > 1 || c->sfp_ready || t >= SETUP_TIMEOUT_MS)) {
        release_module(c, n);
        c->sfp_request = 0;
        c->job = JOB_NONE;
    } else if (c->job == JOB_RECOVER) {     // BOOT_MODE4 low across a reset of 20 ms
        if (t >= 20 && t < 40)
            c->out.release[n] = false;
        else if (t >= 40 && !c->out.release[n])
            release_module(c, n);
        if (t >= 150) {
            c->out.boot_low[n] = false;
            c->job = JOB_NONE;
        }
    }
}

bool control_reset_module(struct control *c, uint8_t n)
{
    if (n >= MODULES || c->job != JOB_NONE || !c->out.release[n])
        return false;
    c->job = JOB_RESET;
    c->job_module = n;
    c->job_ms = c->now;
    c->out.release[n] = false;
    c->sfp_ready = false;
    c->sfp_request = n < 2 ? (uint8_t)(1u << n) : 0;
    return true;
}

bool control_command(struct control *c, uint16_t command, uint16_t argument)
{
    const uint8_t n = argument < MODULES ? (uint8_t)argument : MODULE_NONE;

    switch (command) {
    case CMD_CLEAR_FAULT:
        if (c->state != ST_FAULT)
            return false;
        c->fault = F_NONE;
        c->fault_detail = 0;
        enter(c, ST_STOPPED);
        return true;
    case CMD_START:
        if (c->state == ST_FAULT)
            return false;
        c->run = true;
        return true;
    case CMD_STOP:
        if (c->state == ST_FAULT)
            return false;
        c->run = false;
        all_off(c);
        enter(c, ST_STOPPED);
        return true;
    case CMD_RESET:
        return control_reset_module(c, n);
    case CMD_RECOVER:
        if (n == MODULE_NONE || c->job != JOB_NONE || !c->out.release[n])
            return false;
        c->job = JOB_RECOVER;
        c->job_module = c->out.mux = n;
        c->job_ms = c->now;
        c->out.boot_low[n] = true;
        return true;
    case CMD_SELECT:
        if (n == MODULE_NONE || c->job != JOB_NONE)
            return false;
        c->out.mux = n;
        return true;
    case CMD_HOST_READY:
        c->host_ready = control_powered(c);
        return c->host_ready;
    default:
        return false;
    }
}

// ---------------------------------------------------------------- limits, fans and lights

static uint8_t curve(const struct point *p, int32_t x)
{
    // points in rising order, the last one has 100 %
    if (x <= p->x)
        return p->percent;
    while (p[1].percent < 100 && x >= p[1].x)
        p++;
    if (x >= p[1].x)
        return 100;
    return (uint8_t)(p->percent + (p[1].percent - p->percent) * (x - p->x) / (p[1].x - p->x));
}

static uint8_t larger(uint8_t a, uint8_t b)
{
    return a > b ? a : b;
}

static void limits(struct control *c, const struct inputs *in)
{
    const uint32_t power_w = c->power_mw / 1000;
    const int16_t hot = hottest(c);
    const int16_t cool = c->throttle ? HYSTERESIS : 0;          // more distance before the request ends
    const uint32_t spare = THROTTLE_MARGIN_W + (c->throttle ? THROTTLE_MARGIN_W : 0);
    const bool bridge = in->bridge_a && in->bridge_b;

    if (!control_powered(c) && in->sense != c->sense) {
        c->sense = in->sense;
        c->sense_ms = c->now;
    }
    if (bridge != c->bridge) {
        c->bridge = bridge;
        c->bridge_ms = c->now;
    }
    c->limit_w = c->host_ready ? cable_table[c->sense].sustained_w : cable_table[c->sense].initial_w;
    if (c->limit_w > CARD_LIMIT_W)
        c->limit_w = CARD_LIMIT_W;

    c->no_telemetry = false;
    for (unsigned n = 0; n < MODULES; n++)
        c->no_telemetry |= c->out.release[n] && !fresh(c, n);
    c->throttle = control_powered(c) &&
        (hot >= CASE_THROTTLE - cool || c->exhaust_c10 >= EXHAUST_THROTTLE - cool ||
         power_w + spare > c->limit_w || (c->no_telemetry && power_w + spare > NO_TELEMETRY_W));
}

static void fans(struct control *c, bool slow)
{
    static const struct point by_case[] = {{600, 26}, {720, 45}, {CASE_FULL_FAN, 100}};
    static const struct point by_exhaust[] = {{700, 26}, {EXHAUST_FULL_FAN, 100}};
    static const struct point by_board[] = {{720, 26}, {BOARD_FULL_FAN, 100}};
    // Watts at the 12 V input without the fans. 230 W and 246 W are 200 W and 215 W of heat in the thermal model. The point
    // at 140 W is for the parts that the controller cannot see: SSDs and PCIe switch need 55 % there.
    static const struct point by_power[] = {{60, 26}, {140, 55}, {230, 65}, {246, 82}, {260, 100}};
    const int32_t duty = c->out.duty, fans_w = (c->hot_kit ? FAN_HOT_W : FAN_QUIET_W) * duty * duty * duty / 1000000;
    const int16_t hot = hottest(c);
    uint8_t target = c->hot_kit ? FAN_MIN_HOT : FAN_MIN_QUIET;

    if (hot > c->fan_c10)
        c->fan_c10 = hot;
    else if (hot < c->fan_c10 - FAN_HYSTERESIS)
        c->fan_c10 = (int16_t)(hot + FAN_HYSTERESIS);

    if (c->guard.state != READY || c->now - c->ready_ms < FAN_SETTLE_MS + 1000 || c->no_telemetry ||
        c->job != JOB_NONE || hot >= CASE_FULL_FAN) {
        c->duty_x100 = 10000;               // at once, not in steps
    } else if (slow) {
        target = larger(target, curve(by_case, c->fan_c10));
        target = larger(target, curve(by_exhaust, c->exhaust_c10));
        target = larger(target, curve(by_board, c->board_c10));
        target = larger(target, curve(by_power, (int32_t)(c->power_mw / 1000) - fans_w));
        if (c->duty_x100 + 60 < target * 100)
            c->duty_x100 += 60;             // 6 % per second up, 2.5 % per second down: no sudden noise
        else if (c->duty_x100 > target * 100 + 25)
            c->duty_x100 -= 25;
        else
            c->duty_x100 = (uint16_t)(target * 100);
    }
    c->out.duty = (uint8_t)(c->duty_x100 / 100);
    if (c->out.duty < 100)
        c->full_ms = c->now;
}

static void leds(struct control *c)
{
    const bool waiting = c->state == ST_CABLE && !cable_table[c->sense].initial_w;
    const uint32_t code = c->state == ST_FAULT ? (uint32_t)c->fault : waiting ? F_NO_CABLE : 0;
    const uint32_t t = c->now - (c->state == ST_FAULT ? c->since : 0);

    c->out.led_fault = code && t % (code * 400 + 1200) < code * 400 && t % (code * 400 + 1200) % 400 < 200;
    c->out.led_bridge = c->bridge;
    if (c->state == ST_RUN_A || c->state == ST_RUN_AB)
        c->out.led_heartbeat = c->now % 2000 < 1000;
    else if (control_powered(c))
        c->out.led_heartbeat = c->now % 200 < 100;
    else
        c->out.led_heartbeat = c->now % 2000 < 50;
}

void control_step(struct control *c, const struct inputs *in, uint32_t now)
{
    c->now = now;
    const bool slow = measure(c, in);
    limits(c, in);
    const uint8_t supply = slot_side(c, in);
    if (control_powered(c))
        supervise(c, in, supply);
    sequence(c, in);
    module_job(c);
    fans(c, slow);
    c->out.uart_tx = c->out.release[c->out.mux];
    c->out.no_pcb_b = !c->bridge;           // the pull-ups of these lines are on PCB-B
    leds(c);
}

// ---------------------------------------------------------------- records for the modules

uint8_t control_flags(const struct control *c)
{
    return (uint8_t)((c->throttle ? FLAG_THROTTLE : 0) | (c->out.duty == 100 ? FLAG_FULL_FAN : 0) |
                     (c->no_telemetry ? FLAG_NO_TELEMETRY : 0) | (c->host_ready ? FLAG_HOST_READY : 0) |
                     (c->bridge ? FLAG_BRIDGE : 0) | (c->out.enable_b ? FLAG_BRANCH_B : 0) |
                     (c->hot_kit ? FLAG_HOT_KIT : 0));
}

uint8_t crc8(const uint8_t *data, unsigned length)
{
    uint8_t crc = 0;                        // polynomial 0x07, the same as SMBus PEC
    while (length--) {
        crc ^= *data++;
        for (unsigned bit = 0; bit < 8; bit++)
            crc = (uint8_t)(crc & 0x80 ? crc << 1 ^ 0x07 : crc << 1);
    }
    return crc;
}

static int16_t get16(const uint8_t *p)
{
    return (int16_t)(p[0] | p[1] << 8);
}

static void put16(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

bool control_module(struct control *c, uint8_t n, const uint8_t r[MODULE_RECORD])
{
    struct module *m = &c->module[n];
    const int16_t temperature = get16(r + 4), memory = get16(r + 6);

    if (r[0] != 'T' || r[1] != 1 || crc8(r, MODULE_RECORD - 1) != r[MODULE_RECORD - 1])
        return false;
    if (m->seen && r[2] == m->sequence)
        return false;                       // the software on the module does not run
    if (temperature < -400 || temperature > 1250 || (memory != TEMP_NONE && (memory < -400 || memory > 1250)))
        return false;
    m->sequence = r[2];
    m->seen = true;
    m->fresh_ms = c->now;
    m->case_c10 = temperature;
    m->memory_c10 = memory;
    m->power_w10 = (uint16_t)get16(r + 8);
    if (r[3] & 1)
        c->host_ready = true;               // the driver on the PC has configured the slot
    if (temperature >= CASE_TRIP_NOW || memory >= CASE_TRIP_NOW)
        m->hot = 2;
    else
        seen(&m->hot, temperature >= CASE_TRIP || memory >= CASE_TRIP, 2);
    return true;
}

void control_card(struct control *c, uint8_t n, uint8_t r[CARD_RECORD])
{
    r[0] = 'C';
    r[1] = 1;
    r[2] = ++c->card_sequence;
    r[3] = control_flags(c);
    r[4] = (uint8_t)c->state;
    r[5] = (uint8_t)c->fault;
    put16(r + 6, c->limit_w);
    put16(r + 8, c->power_mw / 100);
    put16(r + 10, (uint16_t)c->exhaust_c10);
    put16(r + 12, (uint16_t)c->board_c10);
    put16(r + 14, c->fan[0].rpm);
    put16(r + 16, c->fan[1].rpm);
    r[18] = c->out.duty;
    r[19] = c->sfp[0];
    r[20] = c->sfp[1];
    r[21] = n;
    r[22] = 0;
    r[23] = crc8(r, CARD_RECORD - 1);
}
