// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Block at 0x20000000 for the debug port. A debugger can read it while the card runs,
// and can write a command. tools/torusctl.py knows the same layout.
#ifndef TORUS_STATUS_H
#define TORUS_STATUS_H

#include "control.h"

#define STATUS_MAGIC 0x34535254u            // "TRS4"
#define COMMAND_KEY 0x21444D43u             // "CMD!"
#define CONSOLE_SIZE 1024u

struct status {
    uint32_t magic;                         // 0
    uint16_t version, size;                 // 4
    uint32_t uptime_ms;                     // 8
    uint8_t state, fault, fault_detail, reset_flags;    // 12
    uint8_t flags, cable, rails, duty;      // 16, rails: bits 0 to 3 PCB-A, 4 to 7 PCB-B
    uint16_t limit_w, power_w10;            // 20
    uint16_t current_ma[2];                 // 24
    int16_t exhaust_c10, board_c10;         // 28
    uint16_t rpm[2];                        // 32
    uint16_t standby_mv, bus_errors;        // 36
    uint8_t sfp[2], mux, slowest_ms;        // 40
    struct { int16_t case_c10, memory_c10; uint16_t power_w10, age_ms; } module[MODULES];   // 44
    uint32_t console;                       // 76, address of the last 1024 characters of the selected module
    uint16_t console_next, console_size;    // 80
    uint32_t key;                           // 84, written last by the debugger
    uint16_t command, argument;             // 88
    uint16_t done, accepted;                // 92, number of commands and result of the last one
};

_Static_assert(sizeof(struct status) == 96, "the debug tool depends on this layout");

extern uint8_t torus_console[CONSOLE_SIZE];

#endif
