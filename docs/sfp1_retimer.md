<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Retimer for SFP+ port 1

Before the retimer, port 1 lost up to 13.0 dB at 10.3125 Gb/s. The limit is 8.2 dB. A better laminate or a new route was not enough ([calculation](simulations/signal-integrity.md#sfp-at-103125-gbs)). The project therefore uses a retimer (`D-47`). A retimer receives the weak signal, recovers the clock and sends a new clean signal.

> **Status: on the schematic and on PCB-A.** `U_RT_SFP1` sits beside the bridge notch, between the cage and `U_MUX_SFP1`. PCB-A DRC, missing connections, schematic parity and ERC are 0. Two copper paths are still over 8.2 dB on NP-175F and pass with smooth copper. **G6 FAB HOLD.**

## Part

**TI [`DS110DF111SQ/NOPB`](https://www.ti.com/product/DS110DF111)**, WQFN-24, 4 x 4 mm. One chip has two channels, so it serves both directions of the port.

| | |
| :--- | :--- |
| Data rates | 1.25 and 10.3125 Gb/s without software |
| Input equalizer | Up to 34 dB of boost at 5.65 GHz |
| Output | 600 to 1300 mV, de-emphasis 0 to -12 dB |
| Supply | 3.3 V, about 200 mW per channel |
| Price and stock | $24.50 for one, $19.66 for ten, 2,521 in stock (DigiKey, 2026-12-30) |

Data: [TI SNLS461A](https://www.ti.com/lit/ds/symlink/ds110df111.pdf).

## Position and loss

The chip is at X = 189.2 mm, Y = 13.9 mm, rotated 90 degrees. The oscillator is at X = 184.1 mm, Y = 11.2 mm. The SSD path does not pass through the retimer.

Each row is one copper path plus 0.65 dB for the connector or for the switch chip. The values are the NP-175F rows of [sfp_options.csv](simulations/data/sfp_options.csv). `[MODEL][TO-VERIFY]`

| Path | NP-175F | NP-175F, smooth copper |
| :--- | ---: | ---: |
| Receive, cage to retimer | **8.38** | 7.51 |
| Receive, retimer to module | 5.11 | 4.76 |
| Transmit, module to retimer | 4.02 | 3.69 |
| Transmit, retimer to cage | 6.75 | 6.04 |

The receive path from the cage is 0.18 dB over the 8.2 dB screen on NP-175F. The equalizer of the retimer accepts that input. With smooth copper the same path is 7.51 dB.

## Circuit

| Pins | Connection |
| :--- | :--- |
| `INA+/-` (24, 23) | `SFP1_RD_P/N` from the cage. The SFP+ module contains the coupling capacitors |
| `OUTA+/-` (7, 8) | `U_MUX_SFP1` receive input, through 2 x 100 nF |
| `INB+/-` (11, 12) | `U_MUX_SFP1` transmit output. The capacitors at the module `M1` are already there |
| `OUTB+/-` (20, 19) | `SFP1_TD_P/N` to the cage. The SFP+ module contains the coupling capacitors |
| `VIN` (15) | `+3V3_A`, 1 uF |
| `VDD` (21, 22) | Internal 2.5 V output, 2 x 0.22 uF. Do not connect it to a supply |
| `LPF_CP/REF_A` (2, 1) and `_B` (17, 18) | 22 nF between the two pins of each channel |
| `REFCLK_IN` (14) | 25 MHz oscillator `ECS-2520MV-250-CN-TR`, 3.3 V |
| `ENSMB` (3) and `DEMA` (4) | Tied together, 499 ohm to GND: settings by resistors, no software |
| `LBK` (6) | 1 k to 3.3 V: A to A, B to B |
| `DEMB` (5) | Left open |
| `VODA`, `VODB` (9, 10) | Tied together, 10 k to GND |
| `LOCK` (16) | Test point |
| `LOS` (13) | 10 k to 3.3 V, test point |
| Pad | GND |

## Board checks

Zones were refilled. DRC with all severities, missing connections and schematic parity are 0. ERC is 0. The four `SW_*` pours are still one island each.

Added cost: about $26 per card, for one piece. This amount is now in the carrier rollup.
