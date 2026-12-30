<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Retimer for SFP+ port 1

Port 1 loses up to 13.0 dB at 10.3125 Gb/s. The limit is 8.2 dB. A better laminate or a new route is not enough ([calculation](simulations/signal-integrity.md#sfp-at-103125-gbs)). The project therefore uses a retimer (`D-47`). A retimer receives the weak signal, recovers the clock and sends a new clean signal.

> **Status: chosen and specified, not yet in the schematic or on PCB-A.** The board files of Rev. 1.7 do not contain this part. Until it is added, port 1 is for 1 Gb/s only, if the module supports it. **G6 FAB HOLD.**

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

The chip goes on the port side of `U_MUX_SFP1`, close to it. The SSD path does not pass through it.

| Direction | Before the retimer | After the retimer |
| :--- | ---: | ---: |
| Receive, cage to module | 11.2 dB, within the 34 dB of the equalizer | 1.8 dB |
| Transmit, module to cage | 2.5 dB | 7.6 dB, under the limit of 8.2 dB |

The values are from the NP-175F row of [sfp_options.csv](simulations/data/sfp_options.csv). The 1.3 dB for connector and switch chip is divided equally. `[MODEL][TO-VERIFY]`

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
| `REFCLK_IN` (14) | 25 MHz oscillator, 3.3 V, +/-100 ppm |
| `ENSMB` (3) | 1 k to GND: settings by resistors, no software |
| `LBK` (6) | 1 k to 3.3 V: A to A, B to B |
| `DEMA`, `DEMB`, `VODA`, `VODB` (4, 5, 9, 10) | Resistor options, final values on the first board |
| `LOCK` (16) | Test point |
| `LOS` (13) | 10 k to 3.3 V, test point |
| Pad | GND, at least 4 vias |

## Work on the board

1. Free the area at the right of `U_MUX_SFP1` (X = 232 to 251 mm, Y = 11 to 19 mm). About fifteen slow control signals cross it on layer 1 and must move.
2. Add the chip, the oscillator and the small parts. Make four short 100 Ω pairs.
3. Repeat DRC, ERC and `docs/calc/sfp_options.py`.

Added cost: about $26 per card, for one piece.
