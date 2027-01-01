// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Numbers of TorusCore-A4 revision 1.8 and limits of the controller.
// Values with "bench" are first settings: confirm them on the first boards.
#ifndef TORUS_BOARD_H
#define TORUS_BOARD_H

// I2C1, 7-bit addresses
#define ADDR_EXHAUST 0x48           // U_TEMP_EXH, LM75BD
#define ADDR_SFP_IO 0x21            // U_EXP_SFP, PCA9535
#define ADDR_MUX_A 0x71             // U_I2C_MUX_SOM_A: channel 0 = M0, channel 1 = M1
#define ADDR_MUX_B 0x72             // U_I2C_MUX_SOM_B: channel 0 = M3, channel 1 = M2
#define ADDR_MODULE 0x64            // software on every module, see README

// Times in milliseconds
#define LOOP_MS 10
#define SUPPLY_STABLE_MS 100        // before the PCIe switch leaves reset
#define SUPPLY_TIMEOUT_MS 1000
#define CABLE_STABLE_MS 200
#define OFF_MS 2000                 // shortest time without power between two starts
#define RAIL_TIMEOUT_MS 500         // bench
#define SPINUP_TIMEOUT_MS 5000      // bench: measure cold starts
#define RESET_HOLD_MS 100           // also PERST# of the SSD sockets
#define SETUP_TIMEOUT_MS 1000       // SFP+ expander
#define BRANCH_B_DELAY_MS 500       // at least 50 ms after branch A
#define SENSOR_TIMEOUT_MS 2000
#define TELEMETRY_TIMEOUT_MS 3000
#define NO_TELEMETRY_MS 10000       // longest time above NO_TELEMETRY_W without module data
#define POWER_TIMEOUT_MS 1000

// Power, 12 V side, both branches and fans together
#define CARD_LIMIT_W 300
#define FULL_BUDGET_W 275           // 246 W with the quiet kit, more with the hot kit
#define NO_TELEMETRY_W 150
#define THROTTLE_MARGIN_W 20
#define IMON_MA_PER_MV 50           // 18.19 uA/A on 1.10 kOhm = 20 mV per ampere

// Standby supply in millivolts, measured with the internal reference
#define VDD_MIN_MV 3000
#define VDD_MAX_MV 3600

// Temperatures in tenths of a degree, from docs/calc/cooling_limits.py and thermal_sim_a4.py (D-71).
// CASE is the surface of a main chip, or the memory if the module sends its temperature.
#define CASE_FULL_FAN 785
#define CASE_THROTTLE 800           // highest temperature at continuous load
#define CASE_TRIP 830               // two records in a row
#define CASE_TRIP_NOW 860
// Both sensors on PCB-A stand under the duct and show the board there, not the air. In allowed conditions they
// reach 77 C and 79 C in the heat model: bench
#define EXHAUST_FULL_FAN 800
#define EXHAUST_THROTTLE 840
#define EXHAUST_TRIP 870
#define EXHAUST_HARD_C 90           // whole degrees, written into the sensor: it stops branch A without the controller
#define EXHAUST_AGAIN_C 80
#define BOARD_FULL_FAN 820
#define BOARD_TRIP 900
#define START_MAX 700               // both sensors before a start
#define HYSTERESIS 30               // until the request for less load ends
#define FAN_HYSTERESIS 15           // until the fans slow down

// Fans. Both kits give two pulses for each turn
#define FAN_START_RPM 9000          // both kits: at least 15000 at full speed
#define FAN_RUN_RPM 2500            // bench: lowest speed at the lowest duty
#define FAN_HOT_KIT_RPM 19000       // above: hot kit, 24000 rpm
#define FAN_LOST_MS 300
#define FAN_SETTLE_MS 5000
#define FAN_MIN_QUIET 35            // percent at the fan connector
#define FAN_MIN_HOT 26
#define FAN_QUIET_W 12              // both fans at full speed
#define FAN_HOT_W 38

#endif
