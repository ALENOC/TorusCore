<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Retimer for SFP+ port 1

# Retimer for SFP+ port 1

Port 1 is far from its module, about 250 mm of copper. Without help the signal lost up to 13.0 dB at 10.3125 Gb/s, and the project limit is 8.2 dB. The project therefore uses a retimer (`D-47`). A retimer receives the weak signal, recovers the clock and sends a new clean signal.

> **Status: checked, corrected and routed again on 2026-12-31.** The circuit was correct. The first copper around it was not, see [what the review found](#what-the-review-found). All paths are now under the limit in the whole band with the standard laminate. The values come from a model. **G6 FAB HOLD.**

## Part

**TI [`DS110DF111SQ/NOPB`](https://www.ti.com/product/DS110DF111)**, WQFN-24, 4 x 4 mm. One chip has two channels, so it serves both directions of the port.

| | |
| :--- | :--- |
| Data rates | 1.25 and 10.3125 Gb/s only. 2.5 Gb/s does not pass. The control bus (SMBus) is not wired |
| Input equaliser | Up to 34 dB of boost at 5.65 GHz |
| Output, as strapped | 700 mV on both outputs, 0 dB of de-emphasis toward the module, -3.5 dB toward the cage |
| Supply | 3.3 V, 170 mA typical (0.56 W), up to 300 mA while it searches the signal |
| Price and stock | $17.10 for one, 161 in stock (LCSC, 2026-12-31). $24.50 at DigiKey |

Data: [TI SNLS461A](https://www.ti.com/lit/ds/symlink/ds110df111.pdf).

## Position and loss

The chip is at X = 189.2 mm, Y = 13.9 mm, rotated 90 degrees, beside the bridge notch. It sits between the cage and `U_MUX_SFP1`. The oscillator is at X = 184.1 mm, Y = 11.2 mm. The SSD path does not pass through the retimer.

Each row is one copper path plus 0.65 dB for the connector or for the switch chip. The value is the largest loss between 0.05 and 5.156 GHz on NP-175F, from [sfp_options.csv](simulations/data/sfp_options.csv). The limit is 8.2 dB. `[MODEL][TO-VERIFY]`

| Path | First layout, at 5.156&nbsp;GHz | Now, largest in the band |
| :--- | ---: | ---: |
| Receive, cage to retimer | 8.38&nbsp;dB | **6.09&nbsp;dB** |
| Receive, retimer to module | 5.11&nbsp;dB | **3.98&nbsp;dB** |
| Transmit, module to retimer | 4.02&nbsp;dB | **3.78&nbsp;dB** |
| Transmit, retimer to cage | 6.75&nbsp;dB | **5.81&nbsp;dB** |

The loss is flat up to 5.16 GHz. The first layout had 13 vias on each wire of the receive path. They made a dip of 13.8 dB at 4.6 GHz (copper alone), which the old check at one frequency did not show. The path now has 3 vias on each wire.

## Circuit

| Pins | Connection |
| :--- | :--- |
| `INA+/-` (24, 23) | `SFP1_RD_N/P` from the cage: `RD+` goes to `INA-` (23), `RD-` to `INA+` (24). The SFP+ module contains the coupling capacitors |
| `OUTA+/-` (7, 8) | `SFP1_RD_RT_N/P`, then 2 x 100 nF to the receive input of `U_MUX_SFP1`. This second swap cancels the first one |
| `INB+/-` (11, 12) | Transmit output of `U_MUX_SFP1`, through 2 x 100 nF (`C_RT1_TDP`, `C_RT1_TDN`). They are needed in addition to the capacitors at `M1` |
| `OUTB+/-` (20, 19) | `SFP1_TD_P/N` to the cage. The SFP+ module contains the coupling capacitors |
| `VIN` (15) | `+3V3_A`, 10 uF (`C_RT1_VIN2`) and 1 uF (`C_RT1_VIN`) |
| `VDD` (21, 22) | Internal 2.5 V output, 2 x 220 nF. Do not connect it to a supply |
| `LPF_CP/REF_A` (2, 1) and `_B` (17, 18) | 22 nF between the two pins of each channel |
| `REFCLK_IN` (14) | 25 MHz oscillator `ECS-2520MV-250-CN-TR`, 3.3 V |
| `ENSMB` (3) and `DEMA` (4) | Tied together, 499 Ω to GND: settings by resistors, no software |
| `LBK` (6) | 1 kΩ to 3.3 V: A to A, B to B |
| `DEMB` (5) | Left open |
| `VODA`, `VODB` (9, 10) | Tied together, 10 kΩ to GND |
| `LOCK` (16) | Test point `TP_RT1_LOCK` |
| `LOS` (13) | 10 kΩ to 3.3 V, test point `TP_RT1_LOS` |
| Pad (25) | GND, nine vias |

Capacitor types: 220 nF X5R 10 %, 22 nF X7R, 10 uF X5R.

## What the review found

| Finding | Correction |
| :--- | :--- |
| The input `VIN` had only 1 uF. TI asks for 10 uF too | `C_RT1_VIN2`, 10 uF, on the bottom side, 1 mm from pin 15 |
| The receive pair of port 1 had 13 vias on each wire, port 0 had 10 and 6 | All SFP+ pairs routed again with 2 to 4 vias on each wire |
| Two distance rules for the SFP+ pairs did not work, so the check showed 0 errors. With the rule corrected, PCB-A had three places at 0.2395 mm, and the rule asks for 0.254 mm | Rules corrected, copper moved, 0 errors now |
| The first retimer layout removed ground vias beside two 32 GT/s lanes | One via placed again. The other place has no free room and stays at 0.77 mm, inside the 0.80 mm rule |

## Limits of use

- The SFP+ ports are for **optical modules**. Passive copper cables are not qualified.
- Take modules for a case temperature of 85 °C: the cages get [too warm for the usual limit of 70 °C](simulations/thermal.md#pcie-switch-sfp-modules-and-sensors) (`F-35`).
- Port 1 runs at 1.25 or 10.3125 Gb/s. A 2.5 Gb/s module does not work there.
- Leave cage 1 empty when `M1` uses its SSD, or test the SSD with traffic on port 1.
- The controller cannot read the state of the retimer. `LOCK` and `LOS` are only on test points. They are under the backplate: use them before it is fitted.
- TI recommends a distance of five times the trace gap between pairs. The board does not reach it. The largest computed near-end crosstalk is -33 dB, on one piece of 4 mm near `U_MUX_SFP1`. On the long runs to the cage it is below -45 dB `[MODEL]`.

## Tests on the first board

1. Noise on pin 15: less than 10 mVpp above 10 MHz.
2. `LOCK` is high and stays high with an optical module at 10.3125 Gb/s.
3. Error rate of port 1 in both directions, cold and at full load.
