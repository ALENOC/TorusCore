// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Runs the decision and the bus code of the firmware against the model of the card.
// After every step it checks the rules that must hold in every situation.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/board.h"
#include "../src/bus.h"
#include "card.h"

static struct control control;
static struct bus bus;
static struct latch latch;
static uint32_t now;
static const char *title;
static unsigned done;

#define CHECK(condition) \
    do { if (!(condition)) fail(#condition, __LINE__); } while (0)

static void fail(const char *text, int line)
{
    fprintf(stderr, "FAILED in \"%s\", line %d: %s\n  time %.2f s, state %d, fault %d/%d, power %u mW, exhaust %.1f C, hottest chip %.1f C\n",
            title, line, text, card.time, (int)control.state, (int)control.fault, control.fault_detail,
            (unsigned)control.power_mw, card.exhaust, card.hottest);
    exit(1);
}

enum i2c_result hal_i2c(uint8_t address, const uint8_t *tx, uint8_t tx_length, uint8_t *rx, uint8_t rx_length)
{
    return card_i2c(address, tx, tx_length, rx, rx_length);
}
bool hal_i2c_free(void) { return card_i2c_free(); }
void hal_i2c_clear(void) { }

// Rules for every moment, compared with the model and not with the variables of the firmware
static void rules(void)
{
    static double off_since, cable_bad;
    const struct outputs *o = &control.out;
    const bool a_good = card.rails_a == RAILS_ALL, b_good = card.rails_b == RAILS_ALL;

    if (card.time < 0.02)
        off_since = cable_bad = 0;
    CHECK(!o->enable_b || o->enable_a);                             // B only together with A
    CHECK(!o->enable_b || control.with_b);
    for (unsigned n = 0; n < MODULES; n++)                          // no module runs without its enable
        CHECK(!o->release[n] || (n < 2 ? o->enable_a : o->enable_b));
    cable_bad = card.sense == 3 ? cable_bad + 0.01 : 0;
    CHECK(cable_bad < 0.05 || !o->enable_a);
    off_since = card.rails_a & RAIL_3V3 ? 0 : off_since + 0.01;
    CHECK(card.driven_s < 0.15);                                    // no expander pin drives a chip without supply
    CHECK(off_since < 0.3 || card.silent_expander || !((card.expander[2] & ~card.expander[6]) | (card.expander[3] & ~card.expander[7])));
    CHECK(card.conflicts == 0);
    CHECK(card_i2c_free() == false || bus.open != MODULE_NONE || !(card.channel[0] | card.channel[1] | card.channel[2]));
    CHECK(control.state != ST_FAULT || (!o->enable_a && !o->enable_b && control.fault != F_NONE));
    CHECK(card.hottest < 90);                                       // at 100 C inside the chips slow down by themselves
    CHECK(o->duty >= FAN_MIN_HOT && o->duty <= 100);
    if (control.fault != F_NONE && !a_good && !b_good)
        CHECK(!o->uart_tx);
    CHECK(latch.running || !o->enable_a);
}

static void step(void)
{
    struct inputs in;

    card_inputs(&in);
    control_step(&control, &in, now);
    latch = (struct latch){(uint8_t)control.fault, control.fault_detail, control.out.enable_a};
    card.out = control.out;
    bus_step(&bus, &control);
    rules();
    card_advance(LOOP_MS / 1000.0);
    now += LOOP_MS;
}

static void run(double seconds)
{
    for (int n = (int)lround(seconds * 1000 / LOOP_MS); n > 0; n--)
        step();
}

static void boot(enum fault fault, uint8_t detail)
{
    now = 1;
    control_init(&control, now, fault, detail);
    bus_init(&bus, now);
}

static void begin(const char *name)
{
    title = name;
    card_start();
    boot(F_NONE, 0);
    done++;
}

// Normal start with everything fitted, until all modules send data
static void start(const char *name)
{
    begin(name);
    run(25);
    CHECK(control.state == ST_RUN_AB);
    CHECK(!control.no_telemetry);
}

static void wait_for(const bool *flag, double longest)
{
    for (const double end = card.time + longest; !*flag; step())
        CHECK(card.time < end);
}

// Waits for the fault and returns the time until both branches are off
static double expect(enum fault fault, int detail, double longest)
{
    const double from = card.time;
    while (control.state != ST_FAULT) {
        CHECK(card.time - from <= longest + 0.011);
        step();
    }
    CHECK(control.fault == fault);
    CHECK(detail < 0 || control.fault_detail == detail);
    CHECK(!card.out.enable_a && !card.out.enable_b);
    const double reaction = card.time - 0.01 - from;
    printf("  %-58s fault %2d/%-3d after %6.2f s\n", title, (int)fault, control.fault_detail, reaction);
    run(5);                                                         // it stays off by itself
    CHECK(control.state == ST_FAULT && !control.out.enable_a);
    return reaction;
}

static void test_start(void)
{
    begin("start with a 600 W cable");
    double enable_a = 0, enable_b = 0, release_a = 0, release_b = 0, good_a = 0, good_b = 0;
    bool fast_a = false;
    while (card.time < 25) {
        step();
        if (!enable_a && card.out.enable_a) enable_a = card.time;
        if (!good_a && card.rails_a == RAILS_ALL) good_a = card.time;
        if (!release_a && card.out.release[0]) { release_a = card.time; fast_a = card.rpm[0] > 8500 && card.rpm[1] > 8500; }
        if (!enable_b && card.out.enable_b) enable_b = card.time;
        if (!good_b && card.rails_b == RAILS_ALL) good_b = card.time;
        if (!release_b && card.out.release[2]) release_b = card.time;
    }
    printf("  A on %.2f s, M0 and M1 start %.2f s, B on %.2f s, M2 and M3 start %.2f s\n", enable_a, release_a, enable_b, release_b);
    CHECK(control.state == ST_RUN_AB && control.fault == F_NONE);
    CHECK(control.out.release[1] && control.out.release[3]);
    CHECK(fast_a);                                                  // both fans at speed before the modules start
    CHECK(release_a - good_a >= 0.1 && release_b - good_b >= 0.1);
    CHECK(enable_b - enable_a >= 0.05);
    CHECK(!control.no_telemetry && !control.throttle);
    run(60);
    CHECK(control.out.duty >= FAN_MIN_QUIET && control.out.duty < 50);      // quiet at idle, no fault
    CHECK(control.fault == F_NONE && !control.hot_kit);
    CHECK(fabs(control.power_mw / 1000.0 - card.watts_a - card.watts_b) < 3);
    CHECK(fabs(control.board_c10 / 10.0 - card.board) < 1);
    CHECK(fabs(control.exhaust_c10 / 10.0 - card.exhaust) < 0.6);
    for (unsigned n = 0; n < MODULES; n++)
        CHECK(fabs(control.module[n].case_c10 / 10.0 - card.chip[n]) < 0.6);
}

static void test_slow_supplies(void)
{
    for (unsigned ms = 0; ms <= 450; ms += 50) {
        begin("slow supplies");
        card.rise_s = ms / 1000.0;
        run(20);
        CHECK(control.state == ST_RUN_AB && control.fault == F_NONE);
    }
}

static void load(double watts)
{
    for (unsigned n = 0; n < MODULES; n++)
        card.load[n] = watts / MODULES;
}

// What the card must support: no request for less load, no chip above 80 C, steady fans
static void test_allowed(void)
{
    static const struct { const char *name; double air, rpm, watts; int least, most; } point[] = {
        {"idle, 25 C air, quiet kit", 25, 15000, 45, 35, 35},
        {"a model answers, 30 C air, quiet kit", 30, 15000, 120, 55, 56},
        {"full load, 30 C air, quiet kit", 30, 15000, 200, 75, 82},
        {"highest load, 35 C air, quiet kit", 35, 15000, 208, 86, 96},
        {"full load, 30 C air, hot kit", 30, 24000, 200, 57, 67},
        {"highest load, 42 C air, hot kit", 42, 24000, 208, 82, 95},
        {"full load, 45 C air, hot kit", 45, 24000, 200, 90, 100},
    };
    for (unsigned i = 0; i < sizeof point / sizeof *point; i++) {
        begin(point[i].name);
        card.inlet = card.sink = card.boards = card.exhaust = card.board = point[i].air;
        card.fan_rpm = point[i].rpm;
        run(25);
        load(point[i].watts);
        int least = 100, most = 0;
        for (int n = 0; n < 90000; n++) {
            step();
            CHECK(!control.throttle && card.hottest < 80);
            if (n >= 60000) {                                       // the last 5 minutes
                least = control.out.duty < least ? control.out.duty : least;
                most = control.out.duty > most ? control.out.duty : most;
            }
        }
        CHECK(control.state == ST_RUN_AB && control.hot_kit == (point[i].rpm > 19000));
        CHECK(least >= point[i].least && most <= point[i].most && most - least <= 1);
        printf("  %-40s fans %3d %%, chip %.1f C, exhaust sensor %.1f C, board %.1f C, %.0f W\n", title, most,
               card.chip[0], card.exhaust, card.board, control.power_mw / 1000.0);
    }

    static const struct { double watts; int duty; } by_power[] = {{120, 55}, {200, 65}, {215, 79}};
    for (unsigned i = 0; i < 6; i++) {
        begin(i < 3 ? "chip sensors show too little: fans by power, quiet kit" : "chip sensors show too little: fans by power, hot kit");
        card.fan_rpm = i < 3 ? 15000 : 24000;
        card.offset = -35;
        run(25);
        load(by_power[i % 3].watts);
        run(300);
        CHECK(control.state == ST_RUN_AB && abs(control.out.duty - by_power[i % 3].duty) <= 1 && card.hottest < 80);
    }

    start("load rises slowly: no jump of the fans at any power");
    for (int n = 0, before = control.out.duty; n < 60000; n++, before = control.out.duty) {
        load(40 + n * 168.0 / 60000);
        step();
        CHECK(n < 2000 || control.out.duty <= before + 1);
        CHECK(n < 2000 || control.out.duty >= before - 1);
        CHECK(n < 2000 || (control.out.duty < 100 && !control.throttle));
    }

    start("sudden full load after a pause, 35 C air");
    card.inlet = 35;
    run(600);
    for (int n = 0; n < 4; n++) {
        load(n % 2 ? 45 : 208);
        run(240);
        CHECK(control.state == ST_RUN_AB && card.hottest < 80);
        CHECK(n % 2 ? control.out.duty <= 40 : control.out.duty >= 80);     // in the pause the fans slow down again
    }
    start("chip sensor shows 5 C too much");                        // inside the chip it is warmer than on its surface
    card.offset = 5;
    load(200);
    run(600);
    CHECK(control.state == ST_RUN_AB && !control.throttle);
}

static void test_cable(void)
{
    begin("no cable");
    card.sense = 3;
    unsigned flashes = 0;
    bool light = false;
    for (int n = 0; n < 1600; n++) {
        step();
        flashes += control.out.led_fault && !light;
        light = control.out.led_fault;
        CHECK(!control.out.enable_a);
    }
    CHECK(flashes == 10);                                           // one flash every 1.6 s
    card.sense = 0;                                                 // the cable arrives: normal start
    run(20);
    CHECK(control.state == ST_RUN_AB);

    begin("cable contact not stable");
    for (int n = 0; n < 2000; n++) {
        card.sense = n % 15 < 8 ? 0 : 3;
        step();
        CHECK(!control.out.enable_a);
    }

    static const struct { uint8_t sense; int initial; } small[] = {{2, 150}, {1, 225}};
    for (unsigned i = 0; i < 2; i++) {
        begin(i ? "225 W at start" : "150 W at start");
        card.sense = small[i].sense;
        run(30);
        CHECK(control.state == ST_RUN_A && control.limit_w == small[i].initial && !control.out.enable_b);
        card.configured[1] = true;                                  // the driver on the PC has set up the slot
        run(20);
        CHECK(control.state == ST_RUN_AB && control.limit_w == 300);
    }
    for (unsigned code = 1; code < 4; code++) {
        start("cable code changes while running");
        card.sense = (uint8_t)code;
        CHECK(expect(F_CABLE, (int)code, 0.05) <= 0.05);
    }
    begin("150 W at start, too much load before the set-up");
    card.sense = 2;
    run(25);
    card.load[0] = card.load[1] = 75;
    expect(F_POWER, 0, 6);
}

static void test_supplies(void)
{
    start("12 V of the slot lost");
    card.slot_12v = false;
    expect(F_SUPPLY, SUPPLY_SLOT, 0.05);
    CHECK(!control.out.switch_run);
    start("0.95 V of the PCIe switch lost");
    card.switch_rail = false;
    expect(F_SUPPLY, SUPPLY_SWITCH, 0.05);
    CHECK(!control.out.switch_run);
    start("standby supply too low");
    card.vdd = 2.9;
    expect(F_SUPPLY, SUPPLY_STANDBY, 0.05);
    begin("0.95 V never comes");
    card.switch_rail = false;
    expect(F_SUPPLY, SUPPLY_SWITCH, 1.1);
    for (unsigned bit = 0; bit < 8; bit++) {
        start(bit < 4 ? "one supply of PCB-A lost" : "one supply of PCB-B lost");
        card.rail_lost = (uint8_t)(1u << bit);
        expect(bit < 4 ? F_RAIL_A : F_RAIL_B, 1 << bit % 4, 0.05);
        CHECK(control.out.switch_run);                              // the PCIe switch stays alive
        begin(bit < 4 ? "one supply of PCB-A never comes" : "one supply of PCB-B never comes");
        card.rail_lost = (uint8_t)(1u << bit);
        wait_for(bit < 4 ? &control.out.enable_a : &control.out.enable_b, 25);
        CHECK(expect(bit < 4 ? F_RAIL_A : F_RAIL_B, bit ? 1 << bit % 4 : -1, 0.6) >= 0.48);
    }
    begin("12 V of the cable missing");
    card.aux_12v = false;
    wait_for(&control.out.enable_a, 25);
    CHECK(expect(F_RAIL_A, 15, 0.6) >= 0.48);
    start("12 V of the cable lost while running");
    card.aux_12v = false;
    expect(F_RAIL_A, -1, 0.05);
}

static void test_fans(void)
{
    for (unsigned n = 0; n < 2; n++) {
        begin("one fan does not start");
        card.fan_power[n] = 0;
        expect(F_FAN, 1 << n, 8);
        CHECK(card.records == 0);                                   // no module was started
        begin("one fan too slow at start");
        card.fan_power[n] = 0.5;
        expect(F_FAN, 1 << n, 8);
        start("one fan stops while running");
        card.fan_power[n] = 0;
        CHECK(expect(F_FAN, 1 << n, 3) < 2.5);
        start("one fan loses half its speed at full load");
        for (unsigned i = 0; i < MODULES; i++)
            card.load[i] = 62;
        run(20);
        CHECK(control.out.duty == 100);
        card.fan_power[n] = 0.5;
        expect(F_FAN, 1 << n, 8);
    }
    start("fan supply lost");
    card.fan_supply_lost = true;
    step(); step();
    CHECK(card.volts_b < 12);                                       // the hardware reacts first
    expect(F_RAIL_B, -1, 0.2);
    begin("fan supply never comes");
    card.fan_supply_lost = true;
    expect(F_FAN, 3, 8);
}

static void test_heat(void)
{
    start("grille closed at full load");
    load(200);
    run(300);
    card.airflow = 0.05;
    wait_for(&control.throttle, 30);
    CHECK(expect(F_TEMPERATURE, -1, 30) >= 3);                      // the software has time to react
    CHECK(card.hottest < 86);
    printf("    hottest chip %.1f C\n", card.hottest);
    start("grille closed at idle");
    card.airflow = 0.02;
    expect(F_TEMPERATURE, TEMP_EXHAUST, 2000);
    printf("    hottest chip %.1f C\n", card.hottest);

    for (int reacts = 0; reacts < 2; reacts++) {
        start(reacts ? "air too warm, the software reduces the load" : "air too warm, the software does nothing");
        load(200);
        card.obeys = reacts ? 0.6 : 1;
        run(300);
        card.inlet = 48;
        if (reacts) {
            for (int n = 0; n < 60000; n++) {
                step();
                CHECK(card.over_s < 5);
            }
            CHECK(control.state == ST_RUN_AB);
        } else {
            expect(F_TEMPERATURE, -1, 300);
            CHECK(card.hottest < 84);
        }
    }
    start("one module reports too much heat");
    card.offset = 60;
    expect(F_TEMPERATURE, -1, 3);
    start("exhaust sensor silent");
    card.silent_exhaust = true;
    expect(F_SENSOR, SENSOR_EXHAUST, 2.1);
    begin("exhaust sensor missing at start");
    card.silent_exhaust = true;
    expect(F_SENSOR, SENSOR_EXHAUST, 3);
    for (int kind = 1; kind < 3; kind++) {
        start(kind == 1 ? "board sensor open" : "board sensor shorted");
        card.ntc = kind;
        expect(F_SENSOR, SENSOR_BOARD, 2.1);
    }
    begin("sensor limits changed");
    card.sensor[3][0] = 100;
    card.sensor[1][0] = 4;
    run(12);
    CHECK(card.sensor[3][0] == 90 && card.sensor[2][0] == 80 && card.sensor[1][0] == 0);
    begin("card still hot: it waits");
    card.exhaust = card.board = card.inlet = 75;
    run(10);
    CHECK(control.state == ST_CABLE && !control.out.enable_a);
    card.inlet = 30;
    run(300);
    CHECK(control.state == ST_RUN_AB);
}

static void test_telemetry(void)
{
    begin("no software on the modules, idle");
    for (unsigned n = 0; n < MODULES; n++)
        card.software[n] = false;
    run(300);
    CHECK(control.state == ST_RUN_AB && control.no_telemetry && control.out.duty == 100);
    for (unsigned n = 0; n < MODULES; n++)
        card.load[n] = 40;
    title = "no software on the modules, load";
    expect(F_TELEMETRY, 0, 12);
    start("the software of one module hangs");
    card.frozen[2] = true;
    run(5);
    CHECK(control.no_telemetry && control.out.duty == 100 && control.state == ST_RUN_AB);
    card.frozen[2] = false;
    run(5);
    CHECK(!control.no_telemetry);

    start("a module holds the bus until its reset");
    const uint32_t before = control.module[0].sequence;
    card.holds_bus[1] = true;
    run(20);
    CHECK(control.state == ST_RUN_AB && !card.holds_bus[1]);
    CHECK(control.module[0].sequence != before);
    run(40);
    CHECK(!control.no_telemetry);                                   // it answers again after the pause
    start("a module holds the bus also in reset");
    card.holds_bus[2] = card.holds_bus_in_reset = true;
    expect(F_SENSOR, SENSOR_EXHAUST, 4);

    start("more than 300 W");
    for (unsigned n = 0; n < MODULES; n++)
        card.load[n] = 72;
    run(1.2);
    CHECK(control.throttle && control.fault == F_NONE);             // the modules are asked to slow down first
    expect(F_POWER, 0, 6);
}

static void test_bridge(void)
{
    begin("PCB-A alone");
    card.bridge = false;
    run(30);
    CHECK(control.state == ST_RUN_A && !control.out.enable_b && !control.out.led_bridge && control.out.no_pcb_b);
    start("bridge removed while running");
    CHECK(control.out.led_bridge && !control.out.no_pcb_b);
    card.bridge = false;
    expect(F_BRIDGE, -1, 0.05);
}

static void test_sfp(void)
{
    for (unsigned mask = 0; mask < 4; mask++) {
        begin("choice between SSD and SFP+");
        card.sfp[0] = mask & 1;
        card.sfp[1] = mask & 2;
        while (!control.out.release[0]) {
            step();
            CHECK(card.time < 10);
        }
        const uint8_t out[2] = {card.expander[2], card.expander[3]}, dir[2] = {card.expander[6], card.expander[7]};
        CHECK((out[0] >> 6 & 3) == mask && (dir[0] & 0xC0) == 0 && (dir[1] & 0xC0) == 0);
        for (unsigned n = 0; n < 2; n++) {
            const bool on = mask >> n & 1;
            CHECK((dir[n] & 0x0D) == 0x0D);                         // the status pins stay inputs
            CHECK((dir[n] & 0x32) == (on ? 0 : 0x32));
            CHECK(!on || (out[n] & 0x32) == 0x30);                  // laser on, both rate pins high
        }
        run(20);
        CHECK(((control.sfp[0] & SFP_SELECTED) != 0) == (mask & 1));
        card.sfp[0] = card.sfp[1] = true;                           // later changes wait for a reset of the module
        run(3);
        CHECK((card.expander[2] >> 6 & 3) == mask);
        CHECK(control_command(&control, CMD_RESET, 0));
        run(3);
        CHECK((card.expander[2] >> 6 & 3) == (mask | 1));
        card.rail_lost = 2;
        run(0.1);
        CHECK(card.expander[6] == 0xFF && card.expander[7] == 0xFF);
    }
    begin("SFP+ expander silent");
    card.silent_expander = true;
    expect(F_SENSOR, SENSOR_EXPANDER, 6);
    CHECK(card.records == 0);
}

static void test_commands(void)
{
    start("commands");
    CHECK(!control_command(&control, CMD_CLEAR_FAULT, 0) && !control_command(&control, 99, 0));
    CHECK(!control_command(&control, CMD_RECOVER, 4) && !control_command(&control, CMD_SELECT, 4));
    for (uint16_t n = 0; n < MODULES; n++) {
        CHECK(control_command(&control, CMD_RECOVER, n));
        CHECK(!control_command(&control, CMD_RESET, n) && !control_command(&control, CMD_SELECT, 0));
        double boot_low = 0, reset = 0, before = 0, after = 0;
        for (int i = 0; i < 40; i++) {
            step();
            const bool low = control.out.boot_low[n], held = !control.out.release[n];
            boot_low += low;
            reset += held;
            before += low && !held && !reset;
            after += low && !held && reset > 0;
            CHECK(control.out.mux == n);
            for (unsigned other = 0; other < MODULES; other++)
                CHECK(other == n || (control.out.release[other] && !control.out.boot_low[other]));
        }
        CHECK(reset == 2 && before >= 1 && after >= 5 && boot_low == before + reset + after);   // steps of 10 ms
        CHECK(control.state == ST_RUN_AB);
        run(12);
    }
    CHECK(control_command(&control, CMD_STOP, 0));
    step();
    CHECK(!control.out.enable_a && control.state == ST_STOPPED && control.fault == F_NONE);
    run(5);
    CHECK(control.state == ST_STOPPED);
    CHECK(control_command(&control, CMD_START, 0));
    run(20);
    CHECK(control.state == ST_RUN_AB);

    card.rail_lost = 1;
    run(1);
    CHECK(control.state == ST_FAULT);
    card.rail_lost = 0;
    CHECK(!control_command(&control, CMD_START, 0) && !control_command(&control, CMD_STOP, 0));
    run(10);
    CHECK(!control.out.enable_a);
    CHECK(control_command(&control, CMD_CLEAR_FAULT, 0));
    run(10);
    CHECK(control.state == ST_STOPPED && !control.out.enable_a);    // clearing does not start the card
    CHECK(control_command(&control, CMD_START, 0));
    run(20);
    CHECK(control.state == ST_RUN_AB);

    begin("start after a reset of the controller while running");
    boot(F_RESET, 0x20);
    unsigned flashes = 0;
    bool light = false;
    for (int n = 0; n < 520; n++) {
        step();
        flashes += control.out.led_fault && !light;
        light = control.out.led_fault;
        CHECK(!control.out.enable_a);
    }
    CHECK(flashes == F_RESET);                                      // ten flashes, then a pause
    CHECK(control.fault_detail == 0x20 && control.out.switch_run);
}

static void test_records(void)
{
    start("records");
    const uint8_t *r = card.memory[3] + CARD_OFFSET;
    CHECK(r[0] == 'C' && r[1] == 1 && r[21] == 3 && crc8(r, 23) == r[23]);
    CHECK(r[4] == ST_RUN_AB && (r[6] | r[7] << 8) == 300 && r[3] == control_flags(&control));
    uint8_t good[MODULE_RECORD] = {'T', 1, 7, 0, 0x2C, 0x01, 0x00, 0x80}, bad[MODULE_RECORD];
    good[15] = crc8(good, 15);
    CHECK(control_module(&control, 0, good) && control.module[0].case_c10 == 300 && control.module[0].memory_c10 == TEMP_NONE);
    CHECK(!control_module(&control, 0, good));                      // same sequence number
    for (unsigned bit = 0; bit < 8 * MODULE_RECORD; bit++) {        // every single wrong bit is seen
        memcpy(bad, good, sizeof bad);
        bad[2] = 9;
        bad[15] = crc8(bad, 15);
        bad[bit / 8] ^= (uint8_t)(1u << bit % 8);
        CHECK(!control_module(&control, 0, bad));
    }
    CHECK(crc8((const uint8_t *)"123456789", 9) == 0xF4);           // published check value of CRC-8
}

// Random events at random times. Only the rules are checked.
static void test_random(void)
{
    unsigned stopped = 0;
    for (unsigned seed = 1; seed <= 400; seed++) {
        begin("random events");
        done--;
        srand(seed);
        card.boot_s = 2;
        card.rise_s = rand() % 200 / 1000.0;
        card.sense = (uint8_t)(rand() % 3);
        card.bridge = rand() % 5 != 0;
        for (unsigned event = 0; event < 6; event++) {
            run(rand() % 400 / 100.0);
            const unsigned n = (unsigned)rand() % 4;
            switch (rand() % 16) {
            case 0: card.sense = (uint8_t)n; break;
            case 1: card.rail_lost = (uint8_t)(1 << rand() % 8); break;
            case 2: card.fan_power[n % 2] = rand() % 100 / 100.0; break;
            case 3: card.airflow = rand() % 100 / 100.0 + 0.02; break;
            case 4: card.load[n] = rand() % 75; break;
            case 5: card.software[n] = !card.software[n]; break;
            case 6: card.frozen[n] = !card.frozen[n]; break;
            case 7: card.holds_bus[n] = true; break;
            case 8: card.configured[n] = true; break;
            case 9: card.slot_12v = !card.slot_12v; break;
            case 10: card.aux_12v = !card.aux_12v; break;
            case 11: card.silent_exhaust = !card.silent_exhaust; break;
            case 12: card.fan_supply_lost = !card.fan_supply_lost; break;
            case 13: card.sfp[n % 2] = !card.sfp[n % 2]; break;
            case 14: control_command(&control, (uint16_t)(rand() % 8), (uint16_t)n); break;
            default: card.rail_lost = 0; card.slot_12v = card.aux_12v = true; card.sense = 0; break;
            }
        }
        run(6);
        stopped += control.state == ST_FAULT;
    }
    printf("  400 random runs, %u of them ended with the card off\n", stopped);
    done++;
}

int main(void)
{
    test_start();
    test_slow_supplies();
    test_allowed();
    test_cable();
    test_supplies();
    test_fans();
    test_heat();
    test_telemetry();
    test_bridge();
    test_sfp();
    test_commands();
    test_records();
    test_random();
    printf("ALL %u TESTS PASSED\n", done);
    return 0;
}
