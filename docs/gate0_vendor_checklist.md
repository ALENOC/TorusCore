<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Questions for the suppliers

# Questions for the suppliers

These questions must be answered before boards, module connectors or heatsinks are ordered. "Blocking" means that nothing can be ordered without the answer. The results of the project itself are in the [status page](status.md).

## 1. Axera: module A256S with AX8860P

The technical questions are in the public request `AXERA-TECH/a256s-docs#1`, open since 2026-12-28.

| ID | Question | Effect | State |
| :---: | :--- | :--- | :---: |
| **AX-1** | **AXLink ring with 8 modules.** The public documents describe systems of 2 and 4 modules only. Is a ring of 8 modules on two cards with a rigid bridge supported? | Only for the A8 bridge (**proposal, pending Axera approval**, `D-38`). One card with 4 modules is a documented configuration | Open, does not block A4 |
| **AX-2** | **`PHY0` as PCIe Gen 3 x1 endpoint together with AXLink on `PHY1` and `PHY2`.** Each port can be root, endpoint or AXLink. The use of all three at the same time, with a start from eMMC or NOR, is not confirmed. The only documented start as an endpoint is x8 and joins `PHY0` and `PHY1` | **Blocking** for the structure of the card | Open |
| **AX-3** | **Modules with 128 GB.** They have no eMMC. Can U-Boot load the system from an NVMe SSD on `PHY3` (PCIe 3.0 x1)? | Only for the 128 GB version. The first cards use 32 or 64 GB modules with eMMC | Open |
| **AX-4** | **Electrical data of AXLink.** IBIS-AMI models and S-parameters of the module, with the traces between chip and connector. Largest channel loss at 16 GHz, impedance and termination of the receiver, clock rules between modules, largest jitter of the 100 MHz clock | **Blocking** for the 32 GT/s sign-off (`F-14`). The margin of the chosen bridge is only 0.76 dB, and the loss inside the module is not in it | Open |
| **AX-5** | **Heights and connector (`F-11`, `F-16`).** Which height is right for the main chip (3.97 mm in the 3D model, 2.00 mm in the drawing) and for the inductors (6.95 or 4.84 mm, 2.77 or 1.80 mm)? Confirmation of the connector TE `2513069-1`, its contacts, the torque and the board windows under the memory chips (`D-40`). Price, minimum order and delivery time of the modules. Is the connector sold with the module? | **Blocking** for the heatsink and for the connectors | Open |
| **AX-6** | **Signals and supply inside the module (`F-25`, `F-27`).** Which voltage range and which largest load step are allowed at `VSYS_5V0`, and how much capacitance has the module at this input? Which common-mode voltage has the input `PHY3 RX0` when it is connected directly to the switch chip `TMUXHS4212` (0 to 1.8 V)? The Axera carrier board has 220 nF there. Does the UART0 input `N4` have a pull-up inside the module? | Small change of parts on the next board version | Open |

## 2. Diodes Incorporated: PCIe switch and clock buffers

| ID | Question | Effect | State |
| :---: | :--- | :--- | :---: |
| DI-1 | Contact map of the 196-ball package, from the public data sheet `DS43471 Rev 7-2` | In [pi7c9x3g808gp_pinout_verified.json](../hardware/libraries/pi7c9x3g808gp_pinout_verified.json) | Closed |
| DI-2 | Supply currents: 3.70 A at 0.95 V and 0.26 A at 1.8 V, both at 125 °C (table 12-13) | `SY8388A` (8 A) and `AP7361C` (1 A) are large enough | Closed |
| DI-3 | Straps, I2C and JTAG. The strap ball `H4` was open and has its 5.1 kOhm resistor since `D-54` | Balls `P3` and `P4` stay open, a known deviation | Closed |
| **DI-4** | **Clock outputs `REFCLKOP/N` (`F-24`).** Do they need 49.9 Ohm to GND on each wire? The data sheet gives no termination and no current reference | **Blocking.** If yes, eight or more resistors must be added near `U_SW` | Open |
| DI-5 | `REFCLKIP/N` is connected to GND without the 330 Ohm resistors of the data sheet. Is this allowed? | Known deviation (`D-54`) | Open |

## 3. Board maker

| ID | Question | Effect | State |
| :---: | :--- | :--- | :---: |
| **FAB-1** | **Stack and mechanics.** Prices of 2026-12-29 for five sets, without shipping and tax: JLCPCB `NP-175F` $382.28, `S1000-2M` $491.98, PCBWay Tg170 $1,702.33. Real layer thicknesses, thickness tolerance, milled windows, and the points of the list below | Cost and PCIe tolerances | Prices known, rest open |
| **FAB-2** | **Impedance and loss.** 85 Ohm pairs of 0.140 mm with a gap of 0.180 mm, SFP+ pairs of 0.124 mm with a gap of 0.26 mm. The model gives about 84.5 Ohm (target 85 Ohm ±10 %). Test coupon for impedance and loss. Loss limits of `D-46`: carriers 0.090 dB/mm, bridge 0.050 dB/mm at 16 GHz | **Blocking** for the first order | Open |

Points that the board maker must confirm in writing:

- All vias in pads filled and capped, IPC-4761 type VII, on all four boards.
- Edge tongues of 18.48 ±0.10 mm. Bevel of 30 ±5 degrees, 0.62 ±0.13 mm deep on both faces, also inside the recess of 2.7 mm.
- Thickness over the gold contacts 1.57 ±0.13 mm.
- Bridge vias with 0.15 mm drill and 0.30 mm pad: ring 0.075 mm, depth to width 10.7 to 1.
- Black solder mask with openings almost equal to the pads: smallest bridge 0.13 mm.
- Panel rails with three marks (fiducials), added by the assembler. The boards have none.

## 4. Connectors and other parts

| ID | Question | Effect | State |
| :---: | :--- | :--- | :---: |
| **TE-1** | Drawing of the socket `2327679-1`: board thickness, insertion force of eight sockets on one bridge, plug cycles | Bridges | Open |
| **SRC-1** | SFP+ cage Molex `100113-0220`: is it still made, and which part has the same holes? | Shops call it obsolete | Open |
| **SRC-2** | Oscillator Abracon `AK7HAF1-100.0000T2`: stock, and jitter with the PCIe 5.0 filter (`F-26`) | Clock of the 32 GT/s lanes | Open |
| **SRC-3** | Bulk capacitors of 6 mOhm: stock, or a cheaper type of at most 7 mOhm with the same land pattern | $133 of each card, accepted by the owner (`D-61`), see [parts list](bom_carrier_a4.md#is-the-expensive-capacitor-necessary) | Open |

## 5. Mechanics and temperature

| ID | Question | Effect | State |
| :---: | :--- | :--- | :---: |
| MECH-1 | PCB-B is mounted upside down. Mirrored positions checked with the 3D assembly | 0 overlaps | Closed |
| **THM-1** | Temperatures with a full 3D flow and heat simulation, or on the first card. The heatsink model gives 0.134 °C/W | Before the tools of the heatsink are paid | Open |

Older questions about the Microchip switches `PM40028` and `PM40036` are closed: the project uses the Diodes switch (`D-12`).
