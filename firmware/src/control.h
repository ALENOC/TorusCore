// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Decisions of the controller. This part does not touch the hardware, so the same
// code runs on the card, in the tests on a PC and in the emulator.
#ifndef TORUS_CONTROL_H
#define TORUS_CONTROL_H

#include <stdbool.h>
#include <stdint.h>
#include "../cooling_guard.h"

enum { MODULES = 4, FANS = 2, MODULE_NONE = 0xFF, TEMP_NONE = INT16_MIN };

// Order of the bits is the same for PCB-A (M0, M1) and PCB-B (M2, M3)
enum rail { RAIL_EFUSE = 1, RAIL_3V3 = 2, RAIL_5V_FIRST = 4, RAIL_5V_SECOND = 8, RAILS_ALL = 15 };

enum adc { ADC_CURRENT_A, ADC_CURRENT_B, ADC_BOARD, ADC_REFERENCE, ADC_INPUTS };

struct tach { uint32_t pulses, last; };     // last pulse in steps of 0.1 ms

struct inputs {
    bool slot_ok, switch_ok;                // 12 V of the slot, 0.95 V of the PCIe switch
    uint8_t rails_a, rails_b;               // enum rail
    bool bridge_a, bridge_b;                // true: contact closed, bridge fitted
    uint8_t sense;                          // bit 0 SENSE0, bit 1 SENSE1, 0 = grounded
    uint16_t adc[ADC_INPUTS];               // 12 bits
    uint16_t reference_cal;                 // value of ADC_REFERENCE at 3.000 V
    struct tach tach[FANS];
};

struct outputs {
    bool enable_a, enable_b;
    bool switch_run;                        // false: PCIe switch in reset
    bool release[MODULES];                  // false: module and its SSD socket in reset
    bool boot_low[MODULES];                 // true: BOOT_MODE4 low
    bool uart_tx;                           // false: PA2 stays an input
    bool no_pcb_b;                          // true: pull-downs on the power-good inputs of PCB-B
    bool led_heartbeat, led_bridge, led_fault;
    uint8_t mux;                            // module on USB-C and UART
    uint8_t duty;                           // percent at the fan connectors
};

enum state {
    ST_STANDBY, ST_CABLE, ST_POWER_A, ST_RELEASE_A, ST_RUN_A,
    ST_POWER_B, ST_RELEASE_B, ST_RUN_AB, ST_STOPPED, ST_FAULT
};

// The number is also the number of flashes of the red LED
enum fault {
    F_NONE, F_NO_CABLE, F_CABLE, F_SUPPLY, F_RAIL_A, F_RAIL_B, F_FAN,
    F_TEMPERATURE, F_SENSOR, F_POWER, F_RESET, F_BRIDGE, F_TELEMETRY
};

enum supply_detail { SUPPLY_SLOT = 1, SUPPLY_SWITCH = 2, SUPPLY_STANDBY = 3 };
enum rail_detail { RAIL_ON_BEFORE_START = 0x80 };   // otherwise the missing rails
enum sensor_detail { SENSOR_EXHAUST = 1, SENSOR_BOARD = 2, SENSOR_EXPANDER = 3 };
enum temp_detail { TEMP_MODULE_0 = 0, TEMP_EXHAUST = 4, TEMP_BOARD = 5 };

enum flags {
    FLAG_THROTTLE = 1, FLAG_FULL_FAN = 2, FLAG_NO_TELEMETRY = 4, FLAG_HOST_READY = 8,
    FLAG_BRIDGE = 16, FLAG_BRANCH_B = 32, FLAG_HOT_KIT = 64
};

enum command {
    CMD_NONE, CMD_CLEAR_FAULT, CMD_START, CMD_STOP, CMD_RESET, CMD_RECOVER, CMD_SELECT, CMD_HOST_READY
};

enum sfp { SFP_FAULT = 1, SFP_EMPTY = 4, SFP_NO_LIGHT = 8, SFP_SELECTED = 128 };

enum job { JOB_NONE, JOB_RESET, JOB_RECOVER };

struct module {
    bool seen;                              // at least one good record since the last reset
    uint8_t sequence, hot;
    uint32_t fresh_ms;
    int16_t case_c10, memory_c10;
    uint16_t power_w10;
};

struct fan {
    struct tach before;
    uint16_t rpm;
    uint8_t good;                           // good measurements in a row
    uint32_t good_ms;
};

struct control {
    enum state state;
    uint32_t now, since;                    // since: start of the state
    struct outputs out;
    struct cooling_guard guard;

    enum fault fault;
    uint8_t fault_detail;
    bool run;                               // false after a stop or a cleared fault

    // measurements
    uint16_t vdd_mv, current_ma[2];
    uint32_t power_mw;                      // average of about 0.6 s
    int16_t board_c10, exhaust_c10;
    uint32_t board_ms, exhaust_ms;          // last good value
    uint8_t exhaust_hot;
    struct fan fan[FANS];
    struct module module[MODULES];
    uint32_t slow_ms;                       // clock for the steps of 100 ms

    // cable, bridge and limits
    uint8_t sense;
    uint32_t sense_ms, bridge_ms, off_ms;
    bool bridge, with_b, host_ready, hot_kit, throttle, no_telemetry;
    uint16_t limit_w;
    uint32_t supply_ms, power_ok_ms, telemetry_ok_ms, board_ok_ms, full_ms, ready_ms;

    // filters: number of bad samples in a row
    uint8_t bad_sense, bad_supply, bad_a, bad_b, bad_bridge;

    uint16_t duty_x100;
    int16_t fan_c10;                        // temperature for the fan curve, with hysteresis

    // work shared with the I2C part
    uint8_t sfp_request;                    // ports to set up, bit 0 and bit 1
    bool sfp_ready;
    uint8_t sfp[2];                         // state of each port, enum sfp
    uint8_t card_sequence;
    enum job job;
    uint8_t job_module;
    uint32_t job_ms;
};

void control_init(struct control *c, uint32_t now, enum fault latched, uint8_t detail);
void control_step(struct control *c, const struct inputs *in, uint32_t now);
bool control_command(struct control *c, uint16_t command, uint16_t argument);
void control_exhaust(struct control *c, int16_t c10);
bool control_reset_module(struct control *c, uint8_t n);
uint8_t control_flags(const struct control *c);

// Records exchanged with the software of the modules, see README
enum { MODULE_RECORD = 16, CARD_RECORD = 24, CARD_OFFSET = 0x40 };
uint8_t crc8(const uint8_t *data, unsigned length);
bool control_module(struct control *c, uint8_t n, const uint8_t record[MODULE_RECORD]);
void control_card(struct control *c, uint8_t n, uint8_t record[CARD_RECORD]);

static inline bool control_powered(const struct control *c)
{
    return c->state >= ST_POWER_A && c->state <= ST_RUN_AB;
}

#endif
