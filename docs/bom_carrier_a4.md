<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Parts list and cost

# Parts list and cost of one card

This page lists the parts of the two boards PCB-A and PCB-B of revision 1.8. A script reads the quantities from the board files, so the list always matches the boards. The complete list, with every reference and every small part, is in [bom_toruscore_a4_rev1_8.csv](../hardware/bom_toruscore_a4_rev1_8.csv).

> [!WARNING]
> **Do not order from this list yet.** Fabrication is on hold (`G6 FAB HOLD`). The module connector must be confirmed by Axera first (`AX-5`).

Prices are for 1 to 10 pieces, in US dollars, without shipping and tax. They were read on 2026-12-31. "Estimated" means that no dated price was found.

## Parts

<!-- PARTS:BEGIN (written by hardware/scripts/build_bom.py) -->
| Group | Cost |
| :--- | ---: |
| Bare boards | $76.46 |
| Chips | $106.82 |
| Power | $43.64 |
| Connectors | $117.63 |
| Bulk capacitors of the modules | $37.72 |
| Small parts | $14.10 |
| **Total for one card, without the bridge** | **$396.37** |

The two boards carry 659 parts. Select a group to see them.

<details>
<summary><b>Bare boards: $76.46</b></summary>

- **1 x JLCPCB `8 layers, JLC08161H-3313, NP-175F`, $76.46.** Set of the two bare boards. Five sets cost 382.28 USD, without shipping and tax. Quote 2026-12-29. (`PCB_A, PCB_B`)

</details>

<details>
<summary><b>Chips: $106.82</b></summary>

- **1 x Diodes `PI7C9X3G808GPCHFCEX`, $56.04.** PCIe switch. 45.91 USD from 10 pieces. New stock takes 40 weeks. No second source. DigiKey at $56.04, 340 in stock. (`U_SW`)
- **1 x TI `DS110DF111SQ/NOPB`, $17.10.** Retimer of SFP+ port 1. 24.50 USD at DigiKey (2,521 in stock). LCSC at $17.10, 161 in stock. (`U_RT_SFP1`)
- **2 x Diodes `PI6CB33802ZLIEX`, $8.42.** Clock buffer, 8 outputs, 85 Ω, 48-TQFN 6 x 6 mm. Price from 10 pieces. DigiKey at $4.21, 24,000 in stock. (`U_CLK_A`, `U_CLK_B`)
- **1 x TI `LMK6HA10000ADLER`, $5.55.** 100 MHz oscillator, HCSL, 3.3 V, 3.2 x 2.5 mm. 4.25 USD from 10 pieces. Alternates on the same pads: Abracon AX3HAF1-100.0000T (380 at JLCPCB, 5.59 USD), SiTime SIT9375AI-04B2-3310-100.000000. DigiKey at $5.55, 1,508 in stock. (`Y_CLK`)
- **3 x TI or NXP `PCA9543APW`, $4.95.** I2C switch. LCSC at $1.65, 84 + 27 in stock. (`U_I2C_MUX_SFP`, `U_I2C_MUX_SOM_A`, `U_I2C_MUX_SOM_B`)
- **1 x Diodes `PI6CB33402ZHIEX`, $3.80.** Clock buffer of the two SSDs of PCB-A, 4 outputs, 85 Ω. Not PI6CB33401 (100 Ω). DigiKey at $3.80, 4,090 in stock. (`U_CLK_M2`)
- **2 x TI `TMUXHS4212RKSR`, $1.90.** 10 Gb/s switch between SFP+ and SSD. LCSC at $0.95, 12,479 in stock. (`U_MUX_SFP0`, `U_MUX_SFP1`)
- **3 x SG Micro `SGM7227YMS10G/TR`, $1.83.** USB 2.0 switch. LCSC at $0.61, 3,462 in stock. (`U_UMUX0`, `U_UMUX1`, `U_UMUX2`)
- **1 x ST `STM32G030C8T6`, $1.73.** Controller. LCSC at $1.73, 5,781 in stock. (`U_MCU`)
- **1 x ECS `ECS-2520MV-250-CN-TR`, $1.59.** 25 MHz oscillator of the retimer. Alternate with the same pins: YXC OT252025MJBA4SL, 0.64 USD, 8,138 in stock. LCSC at $1.59, 1,228 in stock. (`Y_RT_SFP1`)
- **1 x NXP `PCA9535PW,118`, $1.22.** SFP+ status and control pins. LCSC at $1.22, 5,436 in stock. (`U_EXP_SFP`)
- **1 x `heatsink 15 x 15 x 10 mm`, $0.80.** On the PCIe switch. Estimated at $0.80. (`HS_SW`)
- **1 x TI `PCA9306DCUR`, $0.72.** I2C level shifter. Compare the pin table before using another suffix. LCSC at $0.72, 24,936 in stock. (`U_I2C_LVL`)
- **1 x Nexperia `74CBTLV3253PW,118`, $0.45.** UART switch. LCSC at $0.45, 11,295 in stock. (`U_UART_MUX`)
- **6 x Nexperia or compatible `74LVC2G07GW`, $0.36.** Reset and slot signals. LCSC at $0.06, 4,089 in stock. (`U_M2_RST_A` and 5 more)
- **1 x NXP or compatible `LM75BD`, $0.36.** Temperature of the exhaust air. LCSC at $0.36, 5,147 in stock. (`U_TEMP_EXH`)

</details>

<details>
<summary><b>Power: $43.64</b></summary>

- **2 x TI `TPS259850RQPR`, $13.84.** 12 V main fuse chip, 60 A. Price from 10 pieces. DigiKey at $6.92, 2,618 in stock. (`U_EFUSE_A`, `U_EFUSE_B`)
- **4 x Bourns `SRP7028A-R47M`, $8.12.** Input filter. Irms 17.5 A, Isat 26 A. Checked alternate: SRP7028AA-R47M, about 0.80 USD, same pads, Isat 20 A, needed 7 A. LCSC at $2.03, 89 in stock. (`L_DM_M0`, `L_DM_M1`, `L_DM_M2`, `L_DM_M3`)
- **4 x TI `TPS548B28RWWR`, $6.36.** 5 V converter, 20 A, one for each module. LCSC at $1.59, 19,435 in stock. (`U_POL_M0`, `U_POL_M1`, `U_POL_M2`, `U_POL_M3`)
- **4 x Bourns `SRP1038A-1R2M`, $4.40.** Inductor of the 5 V converters. Irms 17 A, Isat 33 A, 10 x 10 x 3.8 mm. Estimated at $1.10. (`L_POL_M0`, `L_POL_M1`, `L_POL_M2`, `L_POL_M3`)
- **2 x Toshiba `TCKE812NA,RF`, $1.80.** Fuse chip of the slot 12 V and of the fans. LCSC at $0.90, 5,307 in stock. (`U_EFUSE_FAN`, `U_EFUSE_SLOT`)
- **3 x Bourns `SRP7028A-2R2M`, $1.68.** Inductor of the 3.3 V converters and of the fan supply. LCSC at $0.56, 625 in stock. (`L_3V3_A`, `L_3V3_B`, `L_FAN`)
- **3 x Silergy `SY8388ARHC`, $1.56.** 3.3 V on both boards and 0.95 V of the switch, 8 A. LCSC at $0.52, 2,088 in stock. (`U_3V3_A`, `U_3V3_B`, `U_SW_0V95`)
- **4 x `SMDJ6.0A`, $1.16.** 5 V clamp of each module. LCSC at $0.29, 5,805 in stock. (`D_OVP_M0`, `D_OVP_M1`, `D_OVP_M2`, `D_OVP_M3`)
- **4 x Littelfuse `0453010.MR`, $1.00.** 10 A fuse of each module. LCSC at $0.25, 2,380 in stock. (`F_M0`, `F_M1`, `F_M2`, `F_M3`)
- **1 x Bourns `SRP7028A-1R0M`, $0.79.** Inductor of the 0.95 V converter of the PCIe switch. LCSC at $0.79, 754 in stock. (`L_SW_0V95`)
- **1 x Silergy `SY8303AIC`, $0.70.** 3.3 V supply of the switch. LCSC at $0.70, 77,290 in stock. (`U_SW_3V3`)
- **1 x Littelfuse `SMDJ12A`, $0.61.** 12 V input clamp. LCSC at $0.61, 2,235 in stock. (`D_TVS_AUX`)
- **1 x Diodes `AP7361C-18Y5-13`, $0.34.** 1.8 V of the switch, SOT-89-5. Estimated at $0.34. (`U_SW_1V8`)
- **2 x Nexperia `PESD15VL2BT,215`, $0.30.** Fan connector protection. LCSC at $0.15, 79,359 in stock. (`D_ESD_FAN0`, `D_ESD_FAN1`)
- **1 x `SMDJ14A`, $0.28.** Fan supply clamp. LCSC at $0.28, 2,962 in stock. (`D_TVS_FAN`)
- **8 x `BSS138`, $0.24.** Small transistor for fans, lights and the cooling interlock. LCSC at $0.03, 497,905 in stock. (`Q_FAN0_PWM` and 7 more)
- **2 x `SMAJ3.5A`, $0.20.** 3.3 V clamp. Estimated at $0.10. (`D_OVP_3V3_A`, `D_OVP_3V3_B`)
- **3 x Changjiang `FNR3015S4R7MT`, $0.12.** Inductor of the SFP+ supply filters and of the 3.3 V converter of the PCIe switch. LCSC at $0.04, 73,325 in stock. (`L_SFP0`, `L_SFP1`, `L_SW_3V3`)
- **2 x `SS34`, $0.08.** Schottky diode in SMA, surge current above 50 A (LCSC C908680: 80 A). LCSC at $0.04, 380,471 in stock. (`D_EFUSE_OUT_B`, `D_FAN_FLY`)
- **1 x Semtech or compatible `RCLAMP0524PATCT`, $0.06.** USB-C protection. LCSC at $0.06, 156,058 in stock. (`D_ESD_USB`)

</details>

<details>
<summary><b>Connectors: $117.63</b></summary>

- **4 x TE `2513069-1`, $90.00.** Module connector. HOLD: do not buy before Axera confirms the part (AX-5). Estimated at $22.50. (`M0`, `M1`, `M2`, `M3`)
- **4 x TE `1-2199230-6`, $8.00.** M.2 socket, key M. LCSC at $2.00, 2,119 in stock. (`J_M2_0`, `J_M2_1`, `J_M2_2`, `J_M2_3`)
- **4 x Wurth `9774025243R`, $5.24.** M2 nut for each SSD. DigiKey at $1.31. (`M.2 standoff`)
- **2 x Molex `212528-0600`, $3.00.** 12 V between the boards, Micro-Fit+ 2 x 3, right angle. JLCPCB at $1.50, 700 in stock. (`J_PWR_INT`, `J_PWR_INT_B`)
- **1 x `6 wires 16 AWG, 65 mm`, $3.00.** Two Molex housings 206461-0600 (0.64 USD) and twelve terminals 206460-0041 (0.09 USD). Estimated at $3.00. (`J_PWR_INT harness`)
- **1 x Molex `219116-0161`, $2.46.** 12V-2x6 input. 2191161161 (22 at LCSC, 379 at element14) has the same body and the same holes. JLCPCB at $2.46, 95 in stock. (`J_PWR_AUX`)
- **1 x UMAX `UMAX7212401`, $2.34.** SFP+ cage 1 x 2, press-fit. Alternates in the same holes: TE 2007263-1 (327 at DigiKey), TE 2007263-3, Molex 74754-0210. JLCPCB at $2.34, 337 in stock. (`J_SFP01 cage`)
- **2 x TE `1888247-1`, $1.44.** SFP+ connector. LCSC at $0.72, 7,560 in stock. (`J_SFP01 connector`)
- **1 x GCT `USB4105-GF-A`, $1.02.** USB-C. LCSC at $1.02, 749 in stock. (`J_USBC`)
- **1 x `conductive gasket`, $0.50.** Between USB-C shell and bracket. Estimated at $0.50. (`J_USBC gasket`)
- **2 x Molex `470531000`, $0.40.** Fan connector. LCSC at $0.20, 35,481 in stock. (`J_FAN0`, `J_FAN1`)
- **1 x Murata `DLW21SN900SQ2L`, $0.13.** USB-C filter. LCSC at $0.13, 43,925 in stock. (`FL_USB_CMC`)
- **1 x `pin header 1 x 4, 2.54 mm`, $0.05.** Controller programming. Estimated at $0.05. (`J_SWD`)
- **1 x `pin header 1 x 6, 2.54 mm`, $0.05.** Switch test. Estimated at $0.05. (`J_SW_JTAG`)

</details>

<details>
<summary><b>Bulk capacitors of the modules: $37.72</b></summary>

- **20 x Panasonic `6TPF330M9L`, $37.72.** 330 µF, 6.3 V, 9 mΩ, 7.3 x 4.3 x 2.8 mm. Price from 10 pieces, five for each module (D-62). JLCPCB at $1.89, 5,120 in stock. (`C_M0_BLK0` and 19 more)

</details>

<details>
<summary><b>Small parts: $14.10</b></summary>

- **362 ceramic and electrolytic capacitors, $13.02.** 23 types, all in the CSV file.
- **180 resistors, ferrite beads and lights, $1.08.** 39 types, all in the CSV file.

</details>
<!-- PARTS:END -->

Four places stay empty on purpose: `C_FF_M0`, `C_FF_M1`, `C_FF_M2` and `C_FF_M3`. They can correct the control loop of the 5 V converters after the first measurements.

## Why the first exact list was more expensive

The estimate before 2026-12-31 was $371.13. It had all capacitors and small parts in one line of $34.00. The new list counts every part with its own price. Its first total was $499.33:

- **Bulk capacitors.** The sixteen capacitors of 6 mΩ cost $133.44. They were hidden in the line of $34.00.
- **Parts that were missing in the list:** the clock buffer of the SSDs, fuses, voltage clamps, inductors, fan connectors, the temperature sensor and the reset chips.
- **Wrong part names.** The older list named six chips of revision 1.4 that are not on the boards.
- **Cheaper sources.** The retimer costs $17.10 at LCSC, before $24.50. The SFP+ connectors cost $0.72, before about $2.00.

## How the cost went from $499 to $396

On 2026-12-31 the parts that were expensive or hard to buy were replaced. Each new part does the same job in the calculation or in the data sheet.

- **Bulk capacitors of the modules (`D-62`), $95.72 less.** Before: 16 KEMET `T530X337M010ATE006`, 6 mΩ, $8.34 each, no stock. Now: 20 Panasonic [`6TPF330M9L`](https://jlcpcb.com/partdetail/C403808), 9 mΩ, $1.89 each, 5,120 in stock.
- **SFP+ cage (`D-64`), $8.11 less.** Before: Molex `100113-0220`, no longer made. Now: UMAX [`UMAX7212401`](https://jlcpcb.com/partdetail/C19267508), 337 in stock.
- **100 MHz oscillator (`D-63`), $0.55 more.** Before: Abracon `AK7HAF1`, no stock, price estimated. Now: TI [`LMK6HA10000ADLER`](https://www.ti.com/lit/ds/symlink/lmk6h.pdf), 1,508 in stock.
- **12 V connectors and harness (`D-65`), $0.33 more.** Before: two part numbers with a wrong footprint. Now: Molex `219116-0161` and `212528-0600`.

**Why five capacitors of 9 mΩ.** A load step of 10 A may change the 5 V supply of a module by 50 mV at most. With five new parts of 9 mΩ the change is 33 mV, and 49 mV when they are old (49.6 mV with the copper of the boards). Four of them are not enough: 58 mV. The four expensive ones gave 47 mV. All these are worst-case values of a model, so measure them on the first boards. See [load steps on the 5 V supply](simulations/power-integrity.md#load-steps-on-the-5-v-supply).

**More savings that are possible:**

- The inductor [`SRP7028AA-R47M`](https://www.bourns.com/docs/Product-Datasheets/SRP7028AA.pdf) (about $0.80) fits the same pads and carries 18 A, saturation 20 A. This place needs about 7 A at the 15 A peak of a module.
- The alternate oscillator of the retimer, see the note in the list of chips.
- Round polymer capacitors with wires would save about $35 more. They were not chosen: they are 8 mm high, and only 6.7 mm are free under the heatsink.

## Parts to check before an order

Situation on 2026-12-31:

- **Buy early: PCIe switch.** 340 at DigiKey, new stock takes 40 weeks, no second source.
- **Buy early: clock buffers.** In stock, but new stock takes 28 to 52 weeks.
- **Buy early: 12V-2x6 connector `219116-0161`.** 95 at JLCPCB and 379 of `2191161161` at element14, enough for the first boards.
- **SFP+ cage.** 337 at JLCPCB. TE `2007263-1` (327 at DigiKey) has the same holes.
- **100 MHz oscillator `Y_CLK`.** 1,508 at DigiKey. The pads also take Abracon `AX3HAF1-100.0000T` and SiTime `SIT9375AI-04B2-3310-100.000000`.
- **Bulk capacitors.** 5,120 at JLCPCB. Another type needs at most 9 mΩ, 330 µF, 6.3 V, 7.3 x 4.3 mm and at most 4 mm of height.

**These parts do not fit in place of the listed ones,** because their contacts are different: `LM5069MM-2`, `MP8796`, `RC19008A`, `XAL7070` and the Molex connector `215760-1006`, which has only one row.

## What is not in the total

Cost for one card, where nothing else is stated:

- **Modules, SSDs and optical modules: not known.** Four modules, four SSDs, two optical SFP+ modules for 85 °C (`F-35`). The memory size decides the price (`AX-5`).
- **Assembly of the boards: $80 to $150.** With stencil and X-ray. Parts of 0201 size, one chip with 196 contacts, connectors with pins.
- **Bridge `TorusBridge_A4`: $38.64 and the bare board.** Eight sockets TE `2327679-1` at $4.83 (DigiKey, 10 pieces). The 10-layer board of 200 x 39.64 mm has no price yet.
- **Low-loss material and test coupons of the bridge (`D-46`): no price yet.** See [fast signals](simulations/signal-integrity.md#lowest-cost-qualification-path).
- **[Heatsink](heatsink.md) (`D-70`): no price yet.** It is made of common parts so that small workshops can offer it. Only the heat pipes have a known price: about $4 each, so $30 to $40 for the eight. Ask several makers with the [drawing](../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf).
- **Two backplates and the ducts: no price yet.** Milled aluminium and printed plastic.
- **Quiet fan kit (`D-48`), the standard one: about $35.50.** Two San Ace `9GA0412P3J01` at about $17.73.
- **Hot fan kit (`D-48`), in place of the quiet one: $47.26.** Two Mechatronics `MR4028W12B1+6-RSR` at $23.63. For air above 35 °C or power above 215 W.
- **Thermal pads, compound and insulating films: $24 to $46.** Estimate.
- **Screws, standoffs, support bars and film (`D-36`): $8 to $15.** Estimate.
- **Four SSD heatsinks with pads (`D-39`): $6 to $14.** Estimate.
- **PCIe extension card for the first tests: $10, once.** It protects the gold contacts.
- **Bridge `TorusBridge_A8` (proposal, pending Axera approval): $77.28 and the bare board, for two cards.** Sixteen sockets. It replaces the two A4 bridges.

## Make the list again

The first command needs the Python module of KiCad 10.

```bash
python3 hardware/scripts/build_bom.py           # writes the CSV file and the list above
python3 hardware/scripts/build_bom.py --check   # stops with an error if they are not up to date
python3 docs/calc/check_a4.py                   # compares the total with every page
```
