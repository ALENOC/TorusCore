// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Model of the card around the controller: supplies, fans, heat and the chips on I2C1.
// It is simple on purpose. It checks the order of events and the reaction to faults. Its temperatures
// follow the heat models in docs/calc within 2 C. The real ones need bench tests.
#ifndef TORUS_CARD_H
#define TORUS_CARD_H

#include "../src/control.h"
#include "../src/hal.h"

struct card {
    // What a test can change
    bool slot_12v, switch_rail, aux_12v;    // supplies from the PC
    uint8_t sense;
    bool bridge;                            // bridge and PCB-B fitted
    uint8_t rail_lost;                      // bits 0 to 3 PCB-A, 4 to 7 PCB-B
    double rise_s;                          // from 12 V to the last supply of a board
    bool fan_supply_lost;
    double fan_power[2];                    // 1 = normal, 0 = blocked
    double fan_rpm;                         // at full speed
    double inlet, airflow;                  // Celsius, 1 = free grille
    double load[MODULES];                   // watts
    double obeys;                           // share of the load that the software keeps when the card asks for less, 1 = ignores it
    bool software[MODULES];                 // the module sends its record
    bool frozen[MODULES];                   // it sends always the same record
    bool configured[MODULES];               // it reports that the PC has set up the slot
    double boot_s;                          // time from reset to the first record
    bool holds_bus[MODULES];                // the crashed module holds I2C low until its reset
    bool holds_bus_in_reset;
    bool sfp[2];                            // something is in the cage
    bool silent_exhaust, silent_expander;
    int ntc;                                // 0 = normal, 1 = open, 2 = short
    double vdd;
    double offset;                          // error of the module temperature, Celsius
    double resolution;                      // step of the module temperature, Celsius

    // What the model computes
    double time;                            // seconds
    double volts_a, volts_b;
    double up_a, up_b;                      // seconds since the 12 V of the branch is good
    uint8_t rails_a, rails_b;
    double rpm[2], turns[2];
    struct tach tach[2];
    double chip[MODULES];                   // surface of the chips, Celsius
    double sink, boards;                    // heatsink, mass of the boards behind it
    double exhaust, board;                  // at the two sensors on PCB-A
    double watts_a, watts_b;
    double awake[MODULES];                  // seconds since the reset ended
    uint8_t memory[MODULES][256];
    unsigned records;
    double hottest;                         // highest temperature of a chip since the start
    double over_s;                          // how long a chip has been above 80 C
    bool too_hot;                           // state of the output of the exhaust sensor

    // Registers of the chips
    uint8_t sensor[4][2], expander[8], channel[3];
    unsigned conflicts;                     // two channels open, or a pin driven without supply
    double driven_s;                        // how long the expander drives pins without supply
    struct outputs out;
};

extern struct card card;

void card_start(void);
void card_advance(double seconds);          // steps of at most 1 ms
void card_inputs(struct inputs *in);
enum i2c_result card_i2c(uint8_t address, const uint8_t *tx, uint8_t tx_length, uint8_t *rx, uint8_t rx_length);
bool card_i2c_free(void);

#endif
