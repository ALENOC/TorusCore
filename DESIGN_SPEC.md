<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](README.md) / Design specification

# Design specification, revision 1.8

Requirements, rules, decisions and findings of the TorusCore-A4 card. The KiCad files are the reference for parts and positions. The [simulation pages](docs/simulations/README.md) are the reference for calculated values.

> [!IMPORTANT]
> **Fabrication is on hold (`G6 FAB HOLD`).** All boards are routed and pass the rule checks of KiCad, but no card has been built or measured. The [status page](docs/status.md) lists what is still open.

**On this page:**

1. [Requirements](#1-requirements): electrical, mechanics, when the card works, electromagnetic compatibility, risks
2. [Net classes](#2-net-classes-and-constraints): width, distance and length of the copper
3. [Stack, material and signal loss](#3-stack-material-loss-and-supply)
4. [Layout, footprints and first start](#4-layout-footprints-and-first-start)
5. [Gates](#5-gates): the steps of the project
6. [Decision log](#6-decision-log): `D-01` to `D-71`
7. [Findings](#7-findings): `F-01` to `F-35`
8. [Older results](#8-older-results)

**Codes used in the project:**

- **`[MODEL]`** is a calculated value. **`[TO-VERIFY]`** must be confirmed by a measurement or by a supplier.
- **`M0` to `M3`** are the four AI modules. PCB-A carries `M0` and `M1`, PCB-B carries `M2` and `M3`.
- **`PHY0` to `PHY3`** are the four fast ports of a module: PC, neighbour on the same board, neighbour through the bridge, SSD.
- **`P1` to `P5`** give the order when two goals clash: safety, manufacturing, electromagnetic compatibility, performance (signals, power, heat), cost.
- **`AX`, `DI`, `TE`, `FAB`, `THM`** are questions for suppliers and open tests, see the [supplier page](docs/gate0_vendor_checklist.md).

## 1. Requirements

### 1.1 Electrical requirements

**Data**

- **PC.** PCIe x16 edge contact with four lanes in use, PCIe 3.0, about 3.5 GB/s. The switch Diodes `PI7C9X3G808GPCHFCEX` (8 ports, 8 lanes, 2.9 W typical) shares them between the modules, so the PC does not have to divide the slot. Its data sheet `DS43471` is public. The older suffix `BHFCEX` is end of life: do not use it (`D-12`).
- **Modules to the switch (`PHY0`).** One PCIe 3.0 lane for each module, about 900 MB/s. The heavy data between modules does not pass here.
- **AXLink (`PHY1`, `PHY2`).** Four lanes in each direction between neighbours, 32 GT/s for each lane, 16 GB/s in each direction. One ring: `M0`, `M1`, `M3`, `M2`. No active chip in the path.
- **SSD (`PHY3`).** One M.2 2230 socket for each module, one PCIe 3.0 lane. Modules with 128 GB have no built-in storage, so the first cards use modules with 32 or 64 GB.
- **SFP+.** Two ports of 10 Gb/s. They share `PHY3` of `M0` and `M1` with the SSD. Two `TMUXHS4212RKSR` select one or the other (`D-21`). Port 1 has a [retimer](docs/sfp1_retimer.md).
- **USB-C.** Service port on the bracket. It reaches one module at a time.

**Supply**

- **12 V cable (`+12V_AUX`).** Connector 12V-2x6, 12 V ±8%. With 50 W for each module and the fans at full speed the card takes 247 W (20.6 A), for short moments up to about 31 A. The controller reads the sense contacts `SENSE0` and `SENSE1` and starts the modules only with a cable for 300 W or more (`D-03`).
- **12 V of the slot (`+12V_SLOT`).** Only for the PCIe switch and its supplies, about 6 W and at most 9 W. It is never joined to the cable supply. The copper of the two stays at least 0.508 mm apart.
- **Protection.** One eFuse `TPS259850RQPR` for each board, branch A and branch B. An eFuse is a chip that opens when the current is too high. Branch B starts 0.5 s after branch A. An `SMDJ12A` diode limits voltage peaks at the input (`D-44`).
- **5 V for the modules.** One converter `TPS548B28RWWR` for each module, 20 A, 4.83 to 5.16 V in the worst case. Each one has its own input filter, a 10 A fuse and a clamp diode.
- **3.3 V.** One `SY8388ARHC` on each board, 8 A, for SSD, SFP+, retimer and clocks.
- **12 V between the boards.** Molex Micro-Fit+ 2 x 3 (`212528-0600`) with six wires of 16 AWG, about 65 mm (`D-37`, `D-65`). PCB-B takes about 115 W, for short moments up to 171 W.

**Control and clocks**

- **Controller.** `STM32G030C8T6`. It checks cable, fans, temperatures and supplies and switches both branches. See the [firmware](firmware/README.md) and the [pins](docs/mcu_pinout_a4.md).
- **Reference clocks.** Two groups that are never joined (`D-08`). The first comes from the PC through the PCIe switch and serves `PHY0`. The second comes from the 100 MHz oscillator `LMK6HA10000ADLER` through two `PI6CB33802ZLIEX` and serves AXLink and the SSDs. With both buffers its jitter is at most 87 fs, limit 150 fs (PCIe 5.0 filter).
- **Pull-up resistors of module signals** go only to the supply pins of the module itself (`VDDIO_1V8`, `VDDIO_G0`, `VDDIO_G3`, `VDDIO_G4`). A module without power must not get current through its signal pins.

### 1.2 Mechanics, heat and standards

- **Card.** Full height, full length, two slots, slot distance 40.64 mm.
- **PCB-A.** 312.00 x 111.15 mm, 1.57 ±0.13 mm thick, edge contact of PCIe CEM 4.0 to 5.1 (`D-23`).
- **PCB-B.** 245.00 x 98.00 mm, same thickness, mounted face down above the heatsink. A cut-out in one corner leaves room for the 12 V plug.
- **Height.** 33.88 mm from the underside of PCB-A, limit 34.79 mm. The margin is 0.91 mm, or 0.60 mm with tolerances. Below PCB-A there are 2.55 mm, limit 2.67 mm.
- **Flatness.** At most 0.50% over the board and 0.10 mm under each module.
- **Heat.** 234 W at nominal load: 50 W from each module and 34 W from the other parts. Main chips and memory stay at or below 80 °C. The quiet fan kit is for air up to 35 °C, the hot kit allows 233 W at 42 °C and 200 W at 45 °C (`D-48`). See [temperature and noise](docs/simulations/thermal.md), the [cooling design](docs/thermal_cooling_design_a4.md) and the [heatsink](docs/heatsink.md).
- **Noise.** Target 38 dBA while a model answers (120 W, 30 °C air). Not met: 44 dBA in the model.
- **Surface.** First boards: gold over nickel (ENIG) everywhere, with the PCIe contact bevelled at 30°. Series: hard gold on the edge contacts, at least 0.76 µm.
- **Colour.** Black solder mask, white print.
- **Manufacturing class.** IPC-6012, IPC-A-600 and IPC-A-610, Class 2.
- **Safety.** IEC 62368-1, laminate and insulating films UL 94 V-0, RoHS 3, REACH.
- **Environment.** Air of 0 to 35 °C in a PC and 0 to 45 °C in a server, 10 to 85% humidity without condensation. Storage from -20 to 70 °C.

### 1.3 When the card works

1. **PCB-A alone, modules `M0` and `M1`.** All supplies stay within ±3% and under 50 mV of ripple with a load step from 0 to 15 A. A module place without power has less than 0.1 V on its `VDDIO` pins. The card does not start with a cable below 300 W. An older PC with PCIe 3.0 and a newer one find the switch and both modules without errors. AXLink between `M0` and `M1` runs for 24 hours at 32 GT/s without errors. The modules start from their built-in storage.
2. **Complete card with the A4 bridge.** The ring of four modules runs at 32 GT/s with four lanes and never falls back to a lower speed. The PC finds all four modules. After 24 hours at about 220 W the main chips and the memory are at or below 80 °C. The card reaches at least 85% of the calculated speed for language models.
3. **Two cards.** Both fit at a distance of 40.64 mm and run as two separate rings of four. The PC shares the requests. One ring of eight modules with the A8 bridge is a **proposal, pending Axera approval** (`D-38`).

### 1.4 Block diagram

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/blocks-dark.svg">
  <img src="docs/assets/charts/blocks-light.svg" width="100%" alt="Block diagram: four modules in a ring, a PCIe switch to the PC slot, SFP+ and USB-C">
</picture>
</p>

Everything that goes from one board to the other passes through the [bridge](docs/bridges.md), except the 12 V supply of PCB-B.

### 1.5 Electromagnetic compatibility: limits

The target is **Class B**, for homes and offices, with 6 dB of margin. Nothing has been measured yet.

- **Emission through the mains cable of the PC,** 0.15 to 30 MHz: FCC 15.107 and EN 55032. Limits 66 to 56, 56 and 60 dBµV (quasi-peak).
- **Radiated emission below 1 GHz:** FCC 15.109 and EN 55032. 29.5 dBµV/m up to 230 MHz and 35.5 dBµV/m above, at 10 m.
- **Radiated emission above 1 GHz:** EN 55032 up to 6 GHz and FCC 15.33 up to 40 GHz. 50 and 54 dBµV/m average, 70 and 74 dBµV/m peak, at 3 m.
- **Current on an outside cable:** at most 5.06 µA at 50 MHz for 1 m of cable, target 2.5 µA.
- **Static discharge (IEC 61000-4-2):** ±4 kV by contact and ±8 kV through air. Own test with ±5 and ±10 kV.
- **Other immunity tests:** IEC 61000-4-3 and -4-6 with 3 V/m and 3 V, -4-4 with ±1 kV on the mains and ±0.5 kV on signals, -4-5 with ±2 and ±1 kV.

**Main sources of noise:** the 32 GT/s lanes, the 8 GT/s lanes, the 100 MHz clocks and the switching nodes of the converters (600 and 800 kHz). The modules can also pass noise to the heatsink and to the backplates.

**Tests to do:** one card in a normal PC with 1 m of USB-C cable, and two cards at full load in a PC and in a server.

### 1.6 Electromagnetic compatibility: design rules

1. **One ground plane on each board, never divided.** Only the 12 V copper of cable and slot is separate. The reference of the 32 GT/s lanes is the solid ground on `L7`. On their other side, `L5` is ground or 12 V, has splits and in some places no copper.
2. **The bracket meets the ground of the board at one place,** beside the USB-C connector (`R_CHASSIS_0` to `R_CHASSIS_3`, 0 Ω). Capacitors can take these places if a test asks for them.
3. **Heatsink and backplates are joined to ground at several points** through their screws, so that they do not work as antennas. Spring contacts near the bracket are an option for the first tests.
4. **USB-C filter.** Protection `RClamp0524P` about 5 mm from the connector, choke `DLW21SN900SQ2L`, 100 pF and 1 nF on the supply, conductive gasket to the bracket.
5. **Bridge.** Every pair has a ground contact on both sides, and all signal layers lie between ground planes.
6. **Board edge.** Fast signals should stay 2 mm from the edge, except at the edge contacts. The row of ground vias along the edges and around the windows is only partly present.
7. **No ferrite beads** in the 5 V supply of the modules and in the fast lanes.

### 1.7 Risks

- **R-01, AXLink software may allow only four modules in one group.** Two cards therefore run as two rings of four.
- **R-02, `PHY0` and `PHY1` of a module may not work together in the needed modes.** Test on a development kit or on the first board. Plan B: the PC link over `PHY3`.
- **R-03, modules with 128 GB may not start from the SSD.** The first cards use modules with 32 or 64 GB.
- **R-04, height of the card.** Closed: 0.91 mm of margin. The height of the main chip is open (`F-16`).
- **R-05, loss of the 32 GT/s lanes.** In the model all lanes work, with reserve. Vendor models are needed (`F-14`).
- **R-06, supply of parts.** The PCIe switch has one source and 40 weeks of delivery time for new stock: buy it early. The module connector must not be bought before Axera confirms it (`AX-5`).
- **R-07, pins of the PCIe switch.** Closed: 196 of 196 contacts checked against the data sheet.
- **R-08, current through the signal pins of a module without power.** Rule for the pull-up resistors, see [1.1](#11-electrical-requirements).
- **R-09, warped boards or bad solder joints under the chips.** Flatness limit, filled vias, stiff backplates, X-ray of all boards, first tests with the cheapest modules.

## 2. Net classes and constraints

A net class is a group of connections with the same rules. Every class has its own width, distance and via size in the KiCad files.

### Fast pairs

| Pairs | Target | Width / gap |
| :--- | ---: | ---: |
| AXLink, 32 GT/s | 85&nbsp;Ω | 0.140 / 0.18&nbsp;mm |
| PCIe 3.0 and clocks | 85&nbsp;Ω | 0.140 / 0.18&nbsp;mm |
| SFP+ | 100&nbsp;Ω | 0.124 / 0.26&nbsp;mm |
| USB 2.0 | 90&nbsp;Ω | 0.125 / 0.152&nbsp;mm |

All impedances have a tolerance of ±10%. Widths are for the inner layers `L3` and `L6`. On the outer layers pairs of 85 Ω are 0.160 mm wide and SFP+ pairs 0.135 mm. The board maker gives the final widths (`FAB-1`).

**AXLink, 32 GT/s: class `NC_AXLINK_32G`**

- On `L6`, with short pieces on `L1` and `L8`. Every via joins `L1` with `L6` or `L8`, so at most 0.25 mm of it stays unused.
- Lanes of opposite direction: at least 0.30 mm apart on every run of 1.8 mm or more (`D-57`). Their vias are checked with a [3D simulation](docs/simulations/signal-integrity.md#vias-of-neighbouring-lanes) (`D-68`). Lanes of the same direction come as close as 0.113 mm.
- At least 0.508 mm to tracks of other classes.
- The two wires of a pair have the same length, target 0.10 mm.
- Ground via beside every lane via: target 0.80 mm, accepted up to 1.80 mm (`D-50`).

**PCIe 3.0 and clocks: classes `NC_PCIE_G3_8G`, `NC_PCIE_G3_8G_HOST` (PC slot) and `NC_CLK_100M_HCSL`**

- On `L3` between the ground planes of `L2` and `L4`.
- The two wires of a pair match within 0.15 mm, of a clock pair within 0.10 mm. The short pair of the 100 MHz oscillator is an exception.
- Target distance: 0.508 mm to other fast signals, 0.762 mm between clocks and switching nodes.

**SFP+ and USB: classes `NC_SFP_10G_100D` and `NC_USB2_90D`**

- SFP+ pairs keep 0.254 mm from every other track. Each wire has 2 to 4 vias (`D-51`).
- USB pairs match within 0.15 mm.

**Coupling capacitors of the fast lanes**

- 220 nF in size 0201, both capacitors side by side on `L1`, on the transmit side only. They stand 6 to 13 mm from the module contacts. On the lanes from `M2` to the bridge they stand behind the bridge contacts, about 18 mm away (`D-67`).
- Below them `L2` has an opening and `L3` a ground patch with its own vias. This keeps the impedance near 85 Ω. Without the patch it would be 155 to 165 Ω at this place (`D-17`).

### Supplies and other signals

| Use | Current | Main copper |
| :--- | ---: | :--- |
| 12 V from the cable | 20.6&nbsp;A<br>peak 31&nbsp;A | Areas on `L1`, `L5`, `L8` |
| 5 V of each module | 10&nbsp;A<br>peak 15&nbsp;A | Areas on `L1` and `L4` |
| 12 V from the slot | 0.5&nbsp;A<br>peak 0.8&nbsp;A | Own area on `L5` |
| Other supplies | up to 6&nbsp;A | Areas and wide tracks |
| Switching nodes | up to 20&nbsp;A | Small areas on `L1` only |
| Ground | return | Solid `L2` and `L7`, filled areas elsewhere |

The classes are `NC_PWR_12V_AUX`, `NC_PWR_5V_SOM`, `NC_PWR_12V_SLOT`, `NC_PWR_LOW_V`, `NC_SW_NODE` and `NC_GND`.

- **Switching nodes** keep 0.254 mm from other tracks. No fast signal runs below them.
- **Cable and slot 12 V** keep 0.508 mm from each other on every layer.
- **`NC_QSPI_50SE`** is for the optional memory of the PCIe switch, 50 Ω.
- **`NC_CTRL_DEFAULT`** is for slow control signals: I2C, UART, resets, fans, lights.

## 3. Stack, material, loss and supply

### 3.1 Low-cost laminate lock (`D-14`, `D-30`)

Both carriers use the same 8-layer stack `JLC08161H-3313`, with windows under the modules (`D-31`). The laminate is Nan Ya `NP-175F` (TG170), until a test coupon confirms it.

- **Material data.** Glass type 3313: Dk 4.1, Df 0.016. Cores: Dk 4.3, Df 0.015, at 10 GHz, from the supplier table.
- **Loss at 16 GHz.** 0.080 dB/mm nominal and 0.096 dB/mm worst case `[MODEL][TO-VERIFY]`. Nominal is a typical lot. Worst case is a lot of the same laminate with 20% more loss: an assumption of the project, not a limit of the supplier ([exact meaning](docs/simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).
- **Limits for buying (`D-46`), at 16 GHz.** Bridge at most 0.050 dB/mm, in a low-loss laminate. Carriers at most 0.090 dB/mm, in the standard laminate, checked on a coupon. With a standard bridge the carriers would need 0.080 dB/mm.
- **Not included in any price yet:** coupons and a guaranteed loss. Other laminates need a new quote first. See the [choice of the material](docs/simulations/signal-integrity.md#lowest-cost-qualification-path).
- **Shengyi `S1000-2M` is not a tested replacement.** An older estimate gives it 0.091 and 0.109 dB/mm.

Online quotes of 2026-12-29 for five pieces of each board, 8 layers, 1.6 mm, ENIG, filled vias, without shipping and tax:

| Offer | PCB-A and PCB-B | Both |
| :--- | ---: | ---: |
| JLCPCB TG155 | $187.98 and $176.20 | $364.18 |
| JLCPCB TG170 | $192.72 and $180.51 | $373.23 |
| **JLCPCB NP-175F, chosen** | $197.46 and $184.82 | **$382.28** |
| JLCPCB S1000-2M | $253.82 and $238.16 | $491.98 |
| PCBWay Tg170 | $968.74 and $733.59 | $1,702.33 |

One card costs **$396.37** for parts and bare boards, without modules, cooling, assembly and bridge ([parts page](docs/bom_carrier_a4.md)).

### 3.2 Stack of both carriers

| Layer | Thickness | Use |
| :--- | ---: | :--- |
| Mask | 0.020&nbsp;mm | Black, open at the edge contacts |
| **`L1`** | 0.035&nbsp;mm | Parts, short fast pieces, 5 V and 12 V areas |
| Glass 3313 | 0.0994&nbsp;mm | |
| **`L2`** | 0.0152&nbsp;mm | **Solid ground** |
| Core | 0.100&nbsp;mm | |
| **`L3`** | 0.0152&nbsp;mm | PCIe 3.0, clocks, SFP+, control |
| Core | 0.3568&nbsp;mm | |
| **`L4`** | 0.0152&nbsp;mm | Ground and 5 V, 3.3 V areas |
| Core | 0.3664&nbsp;mm | |
| **`L5`** | 0.0152&nbsp;mm | Ground and 12 V areas |
| Core | 0.3568&nbsp;mm | |
| **`L6`** | 0.0152&nbsp;mm | **All 32 GT/s lanes** |
| Core | 0.100&nbsp;mm | |
| **`L7`** | 0.0152&nbsp;mm | **Solid ground** |
| Glass 3313 | 0.0994&nbsp;mm | |
| **`L8`** | 0.035&nbsp;mm | Ground, 12 V, capacitors, PCIe contacts |
| Mask | 0.020&nbsp;mm | Black, open at the edge contacts |

- **Thickness.** 1.64 mm with copper, inside the 1.57 ±0.13 mm of PCIe CEM.
- **Copper.** 1 oz outside and 0.5 oz inside, to avoid an extra charge.
- **Openings.** `L2` is open under the 0201 capacitors of the fast lanes and under the edge contacts, `L7` under the contacts of `L8`.
- **12 V.** A wide area on `L8` runs along the lower side of the boards and is joined to `L5` with many vias.
- **Glass.** The long fast lanes should not run parallel to the glass threads. This limits the time difference between the two wires of a pair.
- **No back-drilling.** The vias of the 32 GT/s lanes leave at most 0.25 mm unused. On `L3` the unused piece is 1.3 mm, which does no harm at 8 GT/s and 10 Gb/s in the model.

The bridge has its own stack of 10 layers, see [bridge boards](docs/bridges.md#layers).

### 3.3 Signal loss and eyes

Loss of the worst lane from module to module, with 5 dB at each end for module and connector. Carriers and bridge in `NP-175F`. The target is 28 dB at 32 GT/s and 22 dB at 8 GT/s.

| Link | Nominal | Worst case |
| :--- | ---: | ---: |
| 32 GT/s through the bridge | 26.2&nbsp;dB | 29.0&nbsp;dB |
| 32 GT/s on one board | 23.1&nbsp;dB | 25.7&nbsp;dB |
| 8 GT/s through the bridge | 14.5&nbsp;dB | 16.3&nbsp;dB |

- **With worst-case material 4 of 16 lanes through the bridge are over 28 dB.** With the limits for buying of [3.1](#31-low-cost-laminate-lock-d-14-d-30) the worst lane has 26.89 dB.
- **All 32 lanes have an open eye in the model,** at least 56.7 mV and 0.53 UI with the chosen material. A receiver of PCIe 5.0 must work with 15 mV and 0.30 UI. See the [eye diagrams](docs/simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).
- **Longest lanes:** 121 mm of carrier copper through the bridge, 148 mm on one board.
- **PC slot:** 43 to 52 mm of copper between the contact and the switch. The estimate for 55 mm is 3.9 dB, limit 8.0 dB.

### 3.4 Supply of the modules

The 5 V supply of each module should have at most 3.33 mΩ of impedance (50 mV for a step of 15 A) up to about 20 MHz. Above that the connector decides.

- **Fitted for each module:** five polymer capacitors of 330 µF and 9 mΩ (Panasonic `6TPF330M9L`, `D-62`), four ceramic capacitors of 47 µF and sixteen of 2.2 µF. All 2.2 µF parts are on `L1`, close to the 82 supply contacts.
- **Result `[MODEL]`.** A step of 10 A changes the voltage by less than 50 mV for the whole life of the capacitors. A step of 15 A can reach 73 mV. The impedance is over the limit near 3 MHz, without the capacitors inside the module (`F-25`). See [load steps](docs/simulations/power-integrity.md#load-steps-on-the-5-v-supply).
- **Test pads** `TP_M0_PDN1` to `TP_M3_PDN1` are for the measurement on the first boards.

## 4. Layout, footprints and first start

### 4.1 Where the main parts are

Centres in millimetres, seen from the side with the parts. X starts at the left edge, Y at the lower edge. On PCB-A the bracket is on the left and the PCIe contact is at the lower edge.

| PCB-A | X | Y |
| :--- | ---: | ---: |
| USB-C `J_USBC` | 3 | 59 |
| Controller `U_MCU` | 15 | 43 |
| SFP+ cage `J_SFP01` | 21 | 92 |
| Oscillator `Y_CLK` | 44 | 66 |
| PCIe switch `U_SW` | 45 | 43 |
| Clock buffer `U_CLK_A` | 57 | 58 |
| **Module `M0`** | 104 | 53 |
| **Module `M1`** | 190 | 53 |
| 5 V converters `M0`, `M1` | 96, 157 | 97 |
| Retimer `U_RT_SFP1` | 189 | 97 |
| Bridge contacts | 77, 125, 195, 244 | 105 |
| SSD sockets | 250, 283 | 33 |
| 12 V to PCB-B `J_PWR_INT` | 272 | 107 |
| Main eFuses A, B | 285, 296 | 77 |
| 12 V input `J_PWR_AUX` | 297 | 105 |

| PCB-B | X | Y |
| :--- | ---: | ---: |
| 3.3 V converter `U_3V3_B` | 20 | 39 |
| SSD sockets | 35, 59 | 22 |
| 12 V from PCB-A `J_PWR_INT_B` | 41 | 94 |
| Clock buffer `U_CLK_B` | 60 | 72 |
| Bridge contacts | 64, 113, 183, 231 | 92 |
| **Module `M3`** | 118 | 40 |
| **Module `M2`** | 204 | 40 |
| 5 V converters `M3`, `M2` | 132, 203 | 84 |

PCB-B is mounted face down, so its left and right are swapped in the card.

### 4.2 Footprints and assembly

- **Module contacts.** 644 gold pads without solder paste, from the public Axera drawing `A256S_3106B_TOP_DDR_R4` (`D-40`). Vias inside the pads are filled and capped (IPC-4761 Type VII, 0.20 mm hole, 0.45 mm pad). The connector belongs to the module and is pressed on.
- **Module fixing.** Five M2.5 screws into threaded standoffs, 0.18 ±0.015 N·m (`D-36`). The copper starts 0.2 mm from the holes and is insulated by the mask and a film.
- **Stencil.** 0.100 mm, for the 0201 capacitors. Chips with a ground pad: paste on 50 to 70% of the pad. The retimer needs 78% and nine vias of 0.20 mm (TI drawing 4222815/A).
- **X-ray.** Empty areas in the solder under power chips: target 25%, at most 50%.
- **12V-2x6 pins.** Four copper bridges of 0.45 to 0.50 mm join each pin to the inner areas, so that the hole fills with solder.
- **Custom footprints** were compared with the drawings of the makers (`D-41`, `D-55`, `D-65`).

### 4.3 Main rules in KiCad

| Rule | Value |
| :--- | ---: |
| Track width and distance | 0.102 mm |
| Via for signals, hole / pad | 0.20 / 0.45&nbsp;mm |
| Via for power, hole / pad | 0.30 / 0.60&nbsp;mm |
| Ring around a hole | 0.125 mm |
| Hole to copper | 0.203 mm |
| Hole to hole | 0.200 mm |
| Copper to board edge | 0.30 mm |
| Copper to edge, PCIe contact | 0.20 mm |
| Part pad to board edge | 0.85 mm |
| Cable 12 V to slot 12 V | 0.508 mm |
| 32 GT/s track to other tracks | 0.508 mm |
| SFP+ track to other tracks | 0.254 mm |
| Chassis copper to tracks | 0.5 mm |
| Mask opening around a pad | 0.01 mm |

All rules are in the `.kicad_dru` and `.kicad_pro` files of each board. A new rule needs a test case that must fail (`D-56`).

### 4.4 First start

0. **Bare boards.** Electrical test and X-ray. More than 10 MΩ between cable 12 V and slot 12 V.
1. **Firmware first.** Write the [firmware](firmware/README.md#write-it-into-the-controller) into the controller before the 12 V cable is connected.
2. **PCB-A without modules** on a laboratory supply: all voltages, load step from 0 to 15 A, less than 0.1 V on the `VDDIO` contacts, PCIe switch over I2C and JTAG.
3. **PCB-A with two modules** of 32 GB in an older and in a newer PC, then AXLink for 24 hours.
4. **PCB-B** on the laboratory supply.
5. **Complete card,** 24 hours at about 220 W with main chips and memory at or below 80 °C.
6. **Two cards** with their own bridges. One ring of eight modules only after the approval of Axera.

## 5. Gates

The project has six steps. A step is closed only when nothing important is open in it.

- **`G1`, requirements and parts.** Open: module connector and chip height (`AX-5`).
- **`G2`, stack and net classes.** Open: confirmation of the board maker (`FAB-1`, `FAB-2`).
- **`G3`, schematic and placement.** Corrected after two reviews. Open: `F-16`, `F-24`, `F-27`, `F-35`.
- **`G4`, routing, signals, supplies.** Routed, no rule errors. Open: 32 GT/s sign-off (`F-14`), `F-25`.
- **`G5`, final review.** Blocked by the open points above.
- **`G6`, release for fabrication.** **`G6 FAB HOLD`**.

The review of 2026-12-31 found no new critical error but 12 serious ones, and the verdict for `G3`, `G4` and `G5` was "not passed". All 38 corrections are done (`D-51` to `D-60`). No external review has been done and no Gerber files are published.

## 6. Decision log

The letter and number in brackets is the priority (see the codes at the top of the page). "Owner" marks a decision of the project owner. Newest decisions come first. The older texts are shortened: decisions that were replaced are kept with their number and the decision that replaced them. Revision 1.8 has `D-51` to `D-71`, revision 1.7 has `D-34` to `D-50`.

### Heatsink and temperature limits, 2027-01-01

- **`D-71`, fan curve and temperature limits for bare chips (P1, P4, owner).** The values of the firmware came from the older heat model (`F-34`). The boards do not change.
  - **Main chips and memory:** less load at 80 °C (before 75), stop at 83 °C (78), stop at once at 86 °C (82), full fan speed at 78.5 °C (70).
  - **Sensors on PCB-A:** they stand on a warm place of the board and show more than the exhaust air (`F-35`). Exhaust sensor: less load at 84 °C (before 65), stop at 87 °C (70), stop by hardware at 90 °C (80). Board sensor: stop at 90 °C (85). With the older limits the simulated card stops at 200 W in air of 35 °C.
  - **Fans while a model answers:** 55%, because SSDs and PCIe switch need this air. The main chips alone would need 48%. With the older values the sensors of the model drive the fans to nearly 100%.
  - **Errors corrected:** at exactly 140, 235 or 253 W the older curve gave full speed. The power curve now leaves out the fans, so they do not drive themselves.
  - **Result `[MODEL][TO-VERIFY]`:** 44.0 dBA while a model answers, target 38 dBA. Main chips at 69.5 °C there, 76.1 °C at 200 W in air of 30 °C. If the grille is blocked at 200 W, the card asks for less load after 7 seconds. If the software does not react, it stops after 13 seconds, and the hottest chip reaches 83.6 °C. All limits are on the [cooling page](docs/thermal_cooling_design_a4.md#temperature-limits-in-the-firmware).
- **`D-70`, heatsink that a low-cost maker can build (P5, P4, owner).** The chips of the modules have no lid (`F-34`), so the older heatsink did not cool them well enough, and its two vapour chambers and very thin copper fins would have been expensive. The boards do not change.
  - **Common parts:** eight straight heat pipes of 6 mm pressed to 2.0 mm, copper strips, 54 stacked aluminium fins of 0.20 mm, one soldering step, one milling pass on each side.
  - **Raised copper (owner):** four blocks of 24 x 24 mm for the main chips and eight bars of 12 x 40 mm for the memory, all at the same height. 19.00 ±0.05 mm between the two sides.
  - **Less force:** 0.20 MPa on each bare chip (26 N) in place of 294 N.
  - **Result `[MODEL][TO-VERIFY]`:** chips at 75.5 °C with the quiet kit at full speed (215 W, air of 35 °C) and at 78.3 °C with the hot kit (233 W, 42 °C). For the main chips alone 41 dBA would be enough while a model answers, target 38 dBA. Weight 567 g.
  - **If Axera gives another chip height,** only the finished height of blocks and bars changes. Drawing, parts and open points are on the [heatsink page](docs/heatsink.md).

### Revision number and fast lanes, 2027-01-01

- **`D-69`, revision 1.8 (P2, owner).** The boards have a new number. After 2026-12-30 they changed several times, but the files still said 1.7. One number for different boards is a risk: since `D-53` the controller switches the 12 V branches with other pins, so the present firmware does not fit the first files of revision 1.7. Copper and parts are the same as in the last files marked 1.7 (commit `5d4d949`): only the number and the printed text changed. Name and revision are now printed on both sides of PCB-A and PCB-B, before only on the bridges. On PCB-A the text is above the PCIe contacts, so it can also be read on a closed card.
- **`D-68`, vias of neighbouring 32 GT/s lanes moved (P4).** A 3D simulation of the real copper showed that some vias of lanes with opposite direction disturbed each other as much as the traces did before `D-57` (`F-33`).
  - **PCB-A:** the vias of `J2_M0_TX3_RAW`, `J2_M0_RX3`, `AX_M1_M0_L3` and the second pair of `J2_M0_RX2` have new places. `BA_M1_TX0` and `BA_M1_RX1` keep more distance from their neighbours. Two ground vias were added.
  - **PCB-B:** the vias of `AX_M2_M3_L3_RAW`, the second pair of `BB_M3_TX1` and one via of `AX_M3_M2_L1` have new places. `BB_M3_RX1`, `BB_M3_TX1_RAW` and `BB_M3_TX2_RAW` keep more distance.
  - **Result `[MODEL][TO-VERIFY]`:** the strongest coupling in the eight calculated places is -29.7 dB, before -23.8 dB. The smallest eye of the 32 lanes grew from 43.8 to 56.7 mV. With worst-case material 4 of 16 lanes are over 28 dB, before 5. No rule errors, no part moved, same cost.
  - **Redrivers were considered and are not needed.** They would add cost, heat and two more transitions to every lane. See [the reasons](docs/simulations/signal-integrity.md#are-redrivers-needed).
- **`D-67`, shorter lanes between `M2` and the bridge (P4).** These eight lanes were routed again on PCB-B. They have up to 17 mm less copper and 6 vias on each wire, before 6 to 12, counted on both boards. The capacitors `C_M2_P2T0` to `C_M2_P2T3` moved from the module to the bridge contacts. The worst case fell from 29.7 to 29.0 dB. With the limits of `D-46` the margin grew from 0.76 to 1.11 dB. Same parts, same cost.

### Parts and firmware, 2026-12-31

- **`D-66`, firmware (P1).** The controller has a complete program in [`firmware`](firmware/README.md), about 10 KB. It starts the branches in order, needs both fans at speed before the modules start, and stores every fault. It passes 94 cases with simulated faults, 400 random runs and a test in an emulator. Two known defects of the chip are handled (ST `ES0486`, 2.2.10 and 2.8.2). It has not run on a card yet.
- **`D-65`, 12 V connectors (P1, P2).** Both connectors had contacts that did not match the real part (`F-28`, `F-29`). New footprints from the Molex drawings: `219116-0161` (12V-2x6, in a notch of the board edge) and `212528-0600` (Micro-Fit+ 2 x 3). `AP7361C-18Y5` has the pads of its data sheet.
- **`D-64`, SFP+ cage (P2, P5).** The Molex cage was no longer made. The new one is `UMAX7212401`, $2.34. TE `2007263-1`, TE `2007263-3` and Molex `74754-0210` fit in the same holes. Six ground holes were added and the board edge below the cage moved back by 3.2 mm (`F-30`).
- **`D-63`, 100 MHz oscillator (P4, P5).** TI `LMK6HA10000ADLER` replaces a part without stock and without a jitter value for PCIe 5.0 (`F-26`). Abracon `AX3HAF1` and SiTime `SIT9375` fit on the same pads.
- **`D-62`, bulk capacitors of the modules (P5, P4).** Five Panasonic `6TPF330M9L` (9 mΩ) for each module replace four of 6 mΩ: $37.72 in place of $133.44 for one card. At the end of their life a step of 10 A changes the supply by 49.6 mV at most, limit 50 mV `[MODEL]`.

<details>
<summary><b>Second review, 2026-12-31: D-51 to D-61</b></summary>

- **`D-61`, cost (P5, owner).** $499.33 for one card was accepted for the parts that correct function needs. `D-62` to `D-65` then lowered it to $396.37. A cheaper part may replace another one only after a calculation or a measurement.
- **`D-60`, parts list (P5).** The list is made from the board files with `hardware/scripts/build_bom.py`: 659 parts today.
- **`D-59`, signals between parts with and without supply (P4).** Power-good signals are pulled up to the supply of their own converter. The I2C switches reset with the supply of their board, so a trip of one branch cannot block the bus.
- **`D-58`, missing power parts (P1, P4).** Capacitors at the inputs of both main eFuses, at pin 10 of the 5 V converters, at the 3.3 V converters, SSD sockets and clock buffers. 2.2 µF and a Schottky diode at the output of branch B. Empty places `C_FF_M0` to `C_FF_M3` for the control loop.
- **`D-57`, distance between 32 GT/s lanes (P4, P3).** Lanes of opposite direction are at least 0.30 mm apart on every run of 1.8 mm or more. Before, 15 runs were closer, down to 0.121 mm. The coupling fell from -25 to -37 dB in the model. Lanes of the same direction stay, down to 0.113 mm.
- **`D-56`, rules that never worked (P2).** The rules for the distance of SFP+ pairs and of the silkscreen had no effect. They are corrected and tested with a case that must fail. With the corrected rule the older PCB-A had three errors, so its published result of 0 was not valid. New rule: 0.5 mm between chassis copper and tracks.
- **`D-55`, footprints and edge contacts (P2).** `SY8388A` rebuilt from the package drawing (pitch 0.45 mm, before 0.40). One mask window for each group of edge contacts, and no inner copper in the bevel.
- **`D-54`, PCIe switch (P4).** One setting pin (`H4`) was open and the 3.3 V supply could stay off with a low input. Both corrected. Accepted: pins `P3` and `P4` stay open and the unused clock input goes to ground without resistors.
- **`D-53`, empty controller (P1).** A new controller without firmware starts a boot loader that drives two pins. These pins turned on both main eFuses. The enable signals moved to `PA8` and `PC7`, which the boot loader does not use.
- **`D-52`, reference clocks (P4).** The input of `U_CLK_B` has a defined level of 0.35 V. The clocks of `M2` and `M3` pass through 0 Ω links in place of capacitors. Both buffers work without their PLL. `U_CLK_M2` is `PI6CB33402ZHIEX` (85 Ω).
- **`D-51`, SFP+ pairs (P4).** All were routed again with 2 to 4 vias on each wire. The first layout had 13 vias on one path and a dip of 13.8 dB at 4.6 GHz, which the check at one frequency missed. The script now judges the whole band.

</details>

<details>
<summary><b>First review, 2026-12-30: D-41 to D-50</b></summary>

- **`D-50`, distance of ground vias (P4).** Up to 1.80 mm is accepted. A 3D simulation shows less than 0.1 dB of difference. The target for new lanes stays 0.80 mm, with ground vias in pairs.
- **`D-49`, input of the 5 V converters (P1, P4).** 1 µF directly at pin 21 of each converter, as TI asks. The converters of the branch that stays on see 15.1 V at most when the other eFuse opens at 84 A, limit 16 V `[MODEL][TO-VERIFY]`.
- **`D-48`, two fan kits (P1, owner).** Quiet kit San Ace 40 `9GA0412P3J01` for air up to 35 °C and 215 W. Hot kit Mechatronics `MR4028W12B1+6-RSR` for 233 W at 42 °C or 200 W at 45 °C (since `D-70`, before 215 W at 45 °C). Same size and same connector.
- **`D-47`, retimer for SFP+ port 1 (P4, owner).** TI `DS110DF111SQ/NOPB` beside the bridge notch. One chip serves both directions, and resistors set it. See [the retimer page](docs/sfp1_retimer.md).
- **`D-46`, low-loss laminate for the bridge only (P4, P5).** Limits at 16 GHz: bridge 0.050 dB/mm, carriers 0.090 dB/mm. All 16 lanes are then under 28 dB `[MODEL][TO-VERIFY]`. The bridge traces are 0.19 mm wide, before 0.10 mm, and have 84.7 Ω.
- **`D-45`, ground vias and boot resistors (P4, P5).** Ground vias were added near the 32 GT/s vias. `AX_M1_M0_L2` keeps 15 mm on `L8` as an exception. The optional boot resistors are no longer required.
- **`D-44`, input clamp (P1).** `SMDJ12A` in place of `SMDJ14A`: 17.3 V at most in the model, before 20.4 V.
- **`D-43`, I2C to the modules (P5).** One `PCA9543APW` on each board connects the controller with the modules, one channel for each.
- **`D-42`, cooling interlock in hardware (P1).** Without the fan supply branch B stays off. The exhaust sensor `LM75BD` turns branch A off at 90 °C, a value that the firmware writes into it (`D-71`), at 80 °C without the firmware. Both work also against the controller.
- **`D-41`, footprints and connections that KiCad cannot check (P1, P2).** Three TI footprints rebuilt from the drawings (`RWW0021A`, `RKS0020A`, `RQP0026A`). USB-C lines joined through their protection chip. UART0 of the modules moved to `J24` and `N4`, I2C0 pull-ups to `VDDIO_G3`.

</details>

<details>
<summary><b>Bridges, bracket, modules and cooling, 2026-12-30: D-34 to D-40</b></summary>

- **`D-40`, module contacts (P2, owner).** Contacts, holes and four through slots follow the public Axera drawing `A256S_3106B_TOP_DDR_R4`. The windows under the memory stay, although the drawing asks for an intact board there: Axera must confirm this (`AX-5`).
- **`D-39`, contact of memory and SSDs (P1, P2, owner).** Raised blocks on the backplates and on the heatsink (copper bars since `D-70`) reach every memory chip through 32 thermal pads. Thermal compound on the four main chips. An insulating film on both backplates. One small heatsink for each SSD.
- **`D-38`, A8 is a proposal (P5, owner).** The public Axera documents describe only systems of two and four modules. Two cards work as two rings of four. The A8 bridge stays in the repository as a proposal, pending Axera approval. It changes nothing on the carriers.
- **`D-37`, 12 V between the boards (P1, P2).** `J_PWR_INT_B` moved to the top edge of PCB-B, out of the air duct. The harness is about 65 mm long.
- **`D-36`, fixing of the modules (P2, owner).** Five M2.5 screws for each module into standoffs in the backplates, support bars behind the two connectors of PCB-A, 0.18 ±0.015 N·m. To be confirmed by Axera and TE.
- **`D-35`, grille in the bracket (P3, P4, owner).** 31 openings of 5.3 x 6.6 mm with 1,055 mm² of free area. A first version with 50 small holes lost too much pressure.
- **`D-34`, bridges in place of cables (P4, P5, owner).** Both carriers have contacts in recesses of the top edge. A rigid board with sockets TE `2327679-1` joins them. It replaces six connectors and three cables for each card. See [bridge boards](docs/bridges.md).

</details>

<details>
<summary><b>Revision 1.6, 2026-12-29: D-27 to D-33</b></summary>

- **`D-33`, copper to the board edge (P2).** 0.30 mm at the edge and at the windows, 0.20 mm at the PCIe contact. An error in the rule file had switched off all custom rules: corrected.
- **`D-32`, three connectors that matched no real part (P2, owner).** M.2, SFP+ and USB-C connectors replaced by real parts (`F-13`).
- **`D-31`, windows under the modules (P2, owner).** Approved on 2026-12-29. This reverses `D-15` for windows that go through the whole board. Pockets that do not go through stay forbidden.
- **`D-30`, laminate `NP-175F` (P5, P4, owner).** For prototype and series, $382.28 for five sets. Low-loss laminates are no longer required for the carriers.
- **`D-29`, quiet cooling core and sealed duct (P4).** 44 fins of 0.15 mm, two vapour chamber plates of 1.20 mm. The duct stays, the heatsink is replaced by `D-70`.
- **`D-28`, fewer parts with only one source (P5).** Other makers where possible: `TCKE812NA`, `SY8388A`, `LM75BD`, `AP7361C`.
- **`D-27`, windows under the lower module parts (P2).** With the 1.00 mm connector the lower parts of the module would touch a closed board. Approved with `D-31`.

</details>

<details>
<summary><b>Revisions 1.0 to 1.5: D-01 to D-26</b></summary>

- **`D-26`, official 3D model of Axera checked.** The connector in the model is TE `2513069-1`, and its inductors are higher than in the drawing. All voltage drops are under 5% since then.
- **`D-25`, first complete routing of both boards.** No rule errors. The copper loss of PCB-A fell from 24.4 to 6.9 W.
- **`D-24`, fans and fins.** Two PWM fans San Ace 40, or one blower San Ace B97. 42 fins, now 54 (`D-70`).
- **`D-23`, PCIe contact as in the standard.** Board thickness 1.57 mm, 3D model for every part.
- **`D-22`, first complete cooling design in CAD.** Replaced by `D-24`.
- **`D-21`, two SFP+ ports (owner).** They share the SSD lanes of `M0` and `M1`. The 5 V converter is `TPS548B28RWWR`.
- **`D-20`, length of the lanes between `M0` and `M1`.** Calculated for 84 mm. The current lengths are in [3.3](#33-signal-loss-and-eyes).
- **`D-19`, control of the PCIe switch.** Level shifter for its 1.8 V I2C and an open-drain reset.
- **`D-18`, first low-cost parts list.** $337.47. Controller `STM32G030C8T6`, main eFuse `TPS259850RQPR`.
- **`D-17`, ground patch under the 0201 capacitors,** wide 12 V area on `L8`, no back-drilling.
- **`D-16`, right-angle connectors for the cables.** Replaced by the bridge (`D-34`).
- **`D-15`, no milled openings in the boards.** Reversed for the windows by `D-31`.
- **`D-14`, one low-cost 8-layer stack for both boards (owner).** The first plan with 10 and 12 layers in low-loss laminate cost $1,800 to $3,200 for five sets.
- **`D-13`, module connector.** 644 contacts, JEDEC `JESD318`. Two possible parts, to be confirmed by Axera.
- **`D-12`, PCIe switch of Diodes (owner).** `PI7C9X3G808GPCHFCEX` replaces a Microchip switch: public data sheet, 2.9 W in place of 15 W, about $50 in place of $243.
- **`D-11`, height of the heatsink.** Lower core and deeper pockets for the inductors of the modules. Current values in `D-70`.
- **`D-10`, distance between converters and fast connectors.** At least 15 mm. The USB-C filter moved beside the bracket.
- **`D-09`, links between the boards above the modules.** Before, they were at the end of the card and the lanes were 240 mm long. The cut-out in the corner of PCB-B dates from here.
- **`D-08`, separate reference clocks** for the PC side and for AXLink.
- **`D-07`, low-loss laminate for both boards.** Replaced by `D-14` and `D-30`.
- **`D-06`, 32 GT/s lanes on a deep inner layer.** Almost no unused via piece remains.
- **`D-05`, standards and margins fixed.** See [1.5](#15-electromagnetic-compatibility-limits).
- **`D-04`, stronger 12 V input.** One eFuse for each branch, separate supply from the slot, six contacts between the boards.
- **`D-03`, sense contacts of the 12 V cable (P1).** The controller reads them and starts only with a cable for 300 W or more.
- **`D-02`, a PCIe switch on the card (owner).** So that older PCs, which cannot divide the slot, work too.
- **`D-01`, areas of work.** The card has no radio parts. Power, electromagnetic compatibility and fast signals are mandatory areas.

</details>

## 7. Findings

### Open

- **`F-14`, high: loss of the 32 GT/s lanes.** The first length limits (60 and 55 mm) are not met: the longest lanes have 121 mm plus the bridge, and 148 mm on one board. In the model all 32 lanes pass with the limits of PCIe 5.0, also with 8 dB more loss. The smallest eye has 56.7 mV and 0.53 UI. The loss target of 28 dB is met with the limits of `D-46` (margin 1.1 dB) and missed by 4 of 16 lanes with worst-case material. The model contains the disturbance between the lanes, but not the traces and the real receiver of the modules. Eight lanes are still 23 to 37 mm longer than the direct way: `M1-M3.3` and seven that stay on one board. Needed: vendor models (IBIS-AMI) and a test coupon.
- **`F-16`, critical: height of the main chip.** The public sources of Axera do not agree: 2.00 mm in the drawing, 3.97 mm in the first 3D model `3106B` and 2.44 mm in its [newest version](https://huggingface.co/AXERA-TECH/A256S-Community-Hub/tree/main/hardware) of 2026-12-24. The tall inductors have 6.95 mm in the models and 4.84 mm in the drawing. The heatsink follows the newest model. In that model the board of the module is also up to 0.15 mm thinner. Do not order heatsinks for the card before Axera confirms the value or a real module is measured (`AX-5`). The boards do not change.
- **`F-11`, critical: connector of the module.** The public 3D model contains TE `2513069-1`, 1.01 mm between carrier and module. The 1.69 mm in the Axera table are most likely not its height. Do not buy it before Axera confirms the part number (`AX-5`).
- **`F-24`, high: clock outputs of the PCIe switch.** The public data sheet does not say if they need 49.9 Ω to ground. Ask Diodes before fabrication.
- **`F-25`, medium: 5 V supply of the modules.** A step of 15 A can reach 73 mV, and the impedance is over 3.33 mΩ near 3 MHz. Axera must give the allowed range (`AX-6`). Measure on the first boards.
- **`F-27`, medium: two signals inside the module.** Voltage level of `PHY3 RX0` with the switch `TMUXHS4212`, and a pull-up on the UART input `N4` (`AX-6`).
- **`F-32`, medium: temperature data of the modules.** The modules answer as an I2C device at address `0x64`. It is not verified that the driver of the A256S can do this. Without the data the fans stay at full speed and the card stops above 150 W.
- **`F-35`, medium: warm front of PCB-A.** Hardly any air moves below the exhaust duct. In the model two optical modules with 1.5 W each reach 73.5 °C while a model answers and 82.4 °C in air of 45 °C. The usual limit of optical modules is 70 °C. **Take modules for 85 °C until the temperature is measured.** The usual ones are enough only with at most 1.0 W each in air of 30 °C. The result depends much on the air that reaches the cage through the bracket. The exhaust sensor and the board sensor also show this warm place, not the exhaust air. The limits of `D-71` take this into account. Measure modules, PCIe switch and both sensors on the first boards. See [the values](docs/simulations/thermal.md#pcie-switch-sfp-modules-and-sensors).
- **`F-01`, critical: answers of the suppliers.** `AX-4` to `AX-6`, `FAB-1` and `FAB-2`, see the [supplier page](docs/gate0_vendor_checklist.md).
- **`F-09`, high: confirmation of stack, temperature and signals** by the board maker, by vendor models and by measurements.

### Closed in the design, to be tested on the first boards

- **`F-34`, high: the main chips have no lid.** The newest 3D model and the product picture of Axera show bare silicon of 12.8 x 10.0 mm with a metal frame around it. All calculations before `D-70` counted with the package of 35 x 35 mm. So the published temperatures were too low, and the planned force (294 N) would have been 2.3 MPa on the chip. Corrected with the new heatsink (`D-70`) and with new limits in the firmware (`D-71`).
- **`F-17`, high: SFP+ loss.** All six paths are under 8.2 dB in the model after `D-51`.
- **`F-18`, high: cooling interlock.** In hardware (`D-42`) and in the firmware (`D-66`).
- **`F-20`, high: peaks on the 12 V input.** `D-44` and `D-49`.
- **`F-23`, high: 5 V converters.** Capacitors added. Measure the phase margin of all four: at least 50 degrees.

### Accepted

- **`F-15`, medium: cost of the parts.** $396.37 for one card. The first target was $378 (`D-61`).
- **`F-21`, high: geometry of the AXLink lanes.** Some lanes run more than 5 mm on `L8`. PCB-A: `AX_M1_M0_L2` (15 mm), `BA_M1_RX1`, `BA_M1_RX3_P`, `J2_M0_RX3_P` (5 to 7 mm). PCB-B: `BB_M3_TX0`, `BB_M3_TX2`, `BB_M3_TX3`, `AX_M3_M2_L0`, `AX_M2_M3_L1_N` (5 to 11 mm). 48 of 208 lane vias on PCB-A and 42 of 208 on PCB-B have their ground via farther than 0.80 mm, at most 1.71 mm (`D-50`).

<details>
<summary><b>Closed</b></summary>

- **`F-33`, high: vias of neighbouring 32 GT/s lanes.** Coupling up to -23.8 dB between lanes of opposite direction. Vias moved (`D-68`).
- **`F-31`, medium: narrow copper at `C_M0_BLK0`.** 7.4 mΩ, more than the capacitor itself. Wider copper, now 1.4 mΩ.
- **`F-30`, high: SFP+ cage.** Six ground contacts had no hole and the board reached too far under the cage (`D-64`).
- **`F-29`, critical: 12 V connector between the boards.** The chosen part had one row, the board needs two (`D-65`).
- **`F-28`, critical: 12 V input connector.** Holes and board edge did not match the real part (`D-65`).
- **`F-26`, medium: oscillator** without jitter value and without stock (`D-63`).
- **`F-22`, medium: boot resistors** no longer required (`D-45`).
- **`F-19`, high: no I2C path from the controller to the modules** (`D-43`).
- **`F-13`, critical: footprints that matched no real connector** (`D-32`, `D-41`, `D-55`, `D-65`). All custom footprints are now compared with the drawings.
- **`F-12`, critical: contacts of the PCIe switch.** 196 of 196 checked against the data sheet.
- **`F-10`, medium: pins of the controller** and supplies of the PCIe switch checked.
- **`F-02` to `F-08`, critical, from the first plan:** 12 V input, height and heatsink, stack, places of the links between the boards, clocks, compatibility rules, manufacturing rules. Solved with `D-03` to `D-18`. The parts of today are in [1.1](#11-electrical-requirements).

</details>

## 8. Older results

Revisions 1.4 and 1.5 improved the supply copper step by step. First layout, revision 1.4, revision 1.5:

- **Copper loss of PCB-A:** 24.4 W, 6.9 W, 4.8 W.
- **Copper loss of PCB-B:** 3.5 W, 2.3 W, 2.0 W.
- **Voltage drop of `+12V_AUX_A`:** 1,719 mV, 243 mV, 241 mV.
- **Voltage drop of `+0V95_SW`:** 1,016 mV, 170 mV, 41 mV.
- **Voltage drop of `+3V3_A`:** 902 mV, 631 mV, 95 mV.

The values of today are on the [power page](docs/simulations/power-integrity.md). The complete older texts are in the history of the repository.
