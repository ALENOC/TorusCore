<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Questions for the suppliers

# Questions for the suppliers

These questions must be answered before boards, module connectors or heatsinks are ordered. **Blocking** means that nothing can be ordered without the answer. The results of the project itself are on the [status page](status.md).

| Supplier | Open | Blocking |
| :--- | :--- | :--- |
| [Axera](#1-axera-module-a256s-with-ax8860p), module | AX-4, AX-5, AX-6 | AX-4, AX-5 |
| [Diodes](#2-diodes-incorporated-pcie-switch), PCIe switch | DI-4, DI-5 | DI-4 |
| [Board maker](#3-board-maker) | FAB-1, FAB-2 | FAB-2 |
| [TE](#4-connectors-and-other-parts), bridge socket | TE-1 | - |
| [Own test](#5-mechanics-and-temperature), temperature | THM-1 | - |

## 1. Axera: module A256S with AX8860P

Heights, connector and electrical data are also in the public request [`AXERA-TECH/a256s-docs#1`](https://github.com/AXERA-TECH/a256s-docs/issues/1), open since 2026-12-28.

### AX-4: electrical data of AXLink (open, blocking)

- **Models.** IBIS-AMI models and S-parameters of the module, with the traces between chip and connector.
- **Limits.** Largest channel loss at 16 GHz, termination of the receiver, smallest eye at its input, largest jitter of the 100 MHz clock.
- **Why.** Needed for the 32 GT/s sign-off (`F-14`). In the [model](simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes) all lanes work with the limits of PCIe 5.0, but the loss inside the module is an assumption (5 dB).

### AX-5: heights and connector (open, blocking)

- **Main chip (`F-16`).** Which height is right? The drawing has 2.00 mm, the first 3D model 3.97 mm and the [newest 3D model](https://huggingface.co/AXERA-TECH/A256S-Community-Hub/tree/main/hardware) (2026-12-24) 2.44 mm. This model and the picture on the [product page](https://www.axera-tech.com/en/product/3296.html) show a chip without lid: is this also so on the modules that are sold?
- **Force on the chip.** Which pressure is allowed on the bare chip, and where does the limit of 80 °C of the specification apply: on the chip or on the plate of the cooler?
- **Inductors.** 6.95 or 4.84 mm, and 2.77 or 1.80 mm?
- **Connector (`F-11`).** Is TE `2513069-1` the right part, with its contacts and its torque? Is it sold with the module?
- **Board windows under the memory chips (`D-40`).** Are they allowed?
- **Purchase.** Price, smallest order and delivery time of the modules.
- **Why.** Needed for the heatsink and for the connectors.

### AX-6: signals and supply inside the module (open)

- **5 V supply (`F-25`).** Which voltage range and which largest load step are allowed at `VSYS_5V0`? How much capacitance has the module at this input?
- **`PHY3 RX0` (`F-27`).** Which common-mode voltage has this input when it is connected directly to the switch chip `TMUXHS4212` (0 to 1.8 V)? The Axera carrier board has 220 nF there.
- **UART0 input `N4`.** Does it have a pull-up inside the module?
- **Why.** The answers can change a few small parts on the next board version.

## 2. Diodes Incorporated: PCIe switch

### DI-4: clock outputs `REFCLKOP/N` (open, blocking)

- **Question (`F-24`).** Do they need 49.9 Ω to ground on each wire? The data sheet gives no termination and no current reference.
- **Why.** If yes, eight or more resistors must be added near `U_SW`, so the board changes.

### DI-5: unused clock input `REFCLKIP/N` (open)

- **Question.** It is connected to ground without the 330 Ω resistors of the data sheet. Is this allowed?
- **Why.** Known deviation (`D-54`).

<details>
<summary><b>Closed: DI-1, DI-2, DI-3</b></summary>

- **DI-1, contact map.** All 196 contacts are taken from the public data sheet `DS43471 Rev 7-2`, see [pi7c9x3g808gp_pinout_verified.json](../hardware/libraries/pi7c9x3g808gp_pinout_verified.json).
- **DI-2, supply currents.** 3.70 A at 0.95 V and 0.26 A at 1.8 V, both at 125 °C (table 12-13). `SY8388A` (8 A) and `AP7361C` (1 A) are large enough.
- **DI-3, setting pins, I2C and JTAG.** The pin `H4` was open and has its 5.1 kΩ resistor since `D-54`. `P3` and `P4` stay open, a known deviation.

</details>

## 3. Board maker

### FAB-1: stack and mechanics (prices known, rest open)

- **Prices of 2026-12-29** for five sets, without shipping and tax: JLCPCB `NP-175F` $382.28, `S1000-2M` $491.98, PCBWay Tg170 $1,702.33.
- **Open:** real layer thicknesses, thickness tolerance, milled windows and the points of the list below.

### FAB-2: impedance and loss (open, blocking)

- **Impedance.** Pairs of 85 Ω ±10%: 0.140 mm with a gap of 0.180 mm. SFP+ pairs: 0.124 mm with a gap of 0.26 mm. The model gives about 84.5 Ω for the first ones.
- **Loss (`D-46`).** At 16 GHz at most 0.090 dB/mm for the carriers and 0.050 dB/mm for the bridge.
- **Proof.** A test coupon for impedance and loss on every panel.

### To confirm in writing

- **Filled vias.** All vias in pads filled and capped, IPC-4761 type VII, on all four boards.
- **Edge contacts.** Tongues of 18.48 ±0.10 mm. Bevel of 30 ±5 degrees, 0.62 ±0.13 mm deep on both faces, also inside the recess of 2.7 mm. Thickness over the gold contacts 1.57 ±0.13 mm.
- **Bridge vias.** 0.15 mm drill and 0.30 mm pad: ring 0.075 mm, depth to width 10.7 to 1.
- **Solder mask.** Black, with openings almost equal to the pads: smallest mask bridge 0.13 mm.
- **Panel.** Rails with three marks (fiducials), added by the assembler. The boards have none.
- **Notch of the 12V-2x6 connector** in the top edge of PCB-A: 12.30 ±0.08 mm wide. Its two round corners have a radius of 1.50 ±0.05 mm, with centres 10.70 ±0.05 mm apart (Molex drawing [`2191161161-SD`](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/219/219116/2191161161_sd.pdf)). Molex asks for a board of 1.57 ±0.05 mm at this place. The real tolerance of the board is larger: agree on it.
- **Step under the SFP+ cage.** 3.2 mm in the edge: at most 35.4 mm from the guide holes to the edge.

## 4. Connectors and other parts

### TE-1: drawing of the bridge socket `2327679-1` (open)

- **Question.** Board thickness, insertion force of eight sockets on one bridge, number of plug cycles.
- **Why.** Needed before the bridges are ordered.

<details>
<summary><b>Closed: SRC-1, SRC-2, SRC-3</b></summary>

- **SRC-1, SFP+ cage that is still made.** UMAX `UMAX7212401`, with TE `2007263-1` in the same holes (`D-64`).
- **SRC-2, 100 MHz oscillator in stock with a known jitter for PCIe 5.0.** TI `LMK6HA10000ADLER`, 70 fs at most, limit 150 fs (`D-63`).
- **SRC-3, cheaper bulk capacitors in stock.** Five Panasonic `6TPF330M9L` for each module (`D-62`), see the [parts list](bom_carrier_a4.md#how-the-cost-went-from-499-to-396).

</details>

## 5. Mechanics and temperature

### THM-1: temperatures (open)

- **Question.** A full 3D simulation of air and heat, or a measurement on the first card. The model of the [heatsink](heatsink.md) gives 0.106 °C/W from its plates to the air and 77.8 °C on the chips at 215 W.
- **Why.** The margins are small. One sample of the heatsink can be measured first, before more are ordered.

**Closed:** MECH-1, mirrored positions of PCB-B, checked in the 3D assembly with 0 overlaps. Older questions about the Microchip switches `PM40028` and `PM40036`: the project uses the Diodes switch (`D-12`).
