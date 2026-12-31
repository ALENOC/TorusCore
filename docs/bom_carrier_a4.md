<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Parts list and cost

# Parts list and cost of one card

This page lists the parts of the two boards PCB-A and PCB-B of revision 1.7. A script reads the quantities from the board files, so the list always matches the boards. The complete list, with every reference and every small part, is in [bom_toruscore_a4_rev1_7.csv](../hardware/bom_toruscore_a4_rev1_7.csv).

> [!WARNING]
> **Do not order from this list yet.** Fabrication is on hold (`G6 FAB HOLD`). The module connector must be confirmed by Axera first (`AX-5`).

Prices are for 1 to 10 pieces, in US dollars, without shipping and tax. They were read on 2026-12-31. `estimate` means that no dated price was found.

## Parts

<!-- PARTS:BEGIN (written by hardware/scripts/build_bom.py) -->
| Part | Number | Type | Price each | Total | Source and stock | Note |
| :--- | ---: | :--- | ---: | ---: | :--- | :--- |
| **Bare boards** | | | | **$76.46** | | |
| `PCB_A, PCB_B` | 1 | JLCPCB `8 layers, JLC08161H-3313, NP-175F` | $76.46 | $76.46 | quote 2026-12-29 | Set of the two bare boards, five sets 382.28 USD, without shipping and tax |
| **Chips** | | | | **$106.82** | | |
| `U_SW` | 1 | Diodes `PI7C9X3G808GPCHFCEX` | $56.04 | $56.04 | DigiKey, 340 | PCIe switch. 45.91 USD from 10 pieces. New stock takes 40 weeks. No second source |
| `U_RT_SFP1` | 1 | TI `DS110DF111SQ/NOPB` | $17.10 | $17.10 | LCSC, 161 | Retimer of SFP+ port 1. 24.50 USD at DigiKey (2,521 in stock) |
| `U_CLK_A`, `U_CLK_B` | 2 | Diodes `PI6CB33802ZLIEX` | $4.21 | $8.42 | DigiKey, 24,000 | Clock buffer, 8 outputs, 85 Ohm, 48-TQFN 6 x 6 mm. Price from 10 pieces |
| `Y_CLK` | 1 | TI `LMK6HA10000ADLER` | $5.55 | $5.55 | DigiKey, 1,508 | 100 MHz oscillator, HCSL, 3.3 V, 3.2 x 2.5 mm. 4.25 USD from 10 pieces. Alternates on the same pads: Abracon AX3HAF1-100.0000T (380 at JLCPCB, 5.59 USD), SiTime SIT9375AI-04B2-3310-100.000000 |
| `U_I2C_MUX_SFP`, `U_I2C_MUX_SOM_A`, `U_I2C_MUX_SOM_B` | 3 | TI or NXP `PCA9543APW` | $1.65 | $4.95 | LCSC, 84 + 27 | I2C switch |
| `U_CLK_M2` | 1 | Diodes `PI6CB33402ZHIEX` | $3.80 | $3.80 | DigiKey, 4,090 | Clock buffer of the two SSDs of PCB-A, 4 outputs, 85 Ohm. Not PI6CB33401 (100 Ohm) |
| `U_MUX_SFP0`, `U_MUX_SFP1` | 2 | TI `TMUXHS4212RKSR` | $0.95 | $1.90 | LCSC, 12,479 | 10 Gb/s switch between SFP+ and SSD |
| `U_UMUX0`, `U_UMUX1`, `U_UMUX2` | 3 | SG Micro `SGM7227YMS10G/TR` | $0.61 | $1.83 | LCSC, 3,462 | USB 2.0 switch |
| `U_MCU` | 1 | ST `STM32G030C8T6` | $1.73 | $1.73 | LCSC, 5,781 | Controller |
| `Y_RT_SFP1` | 1 | ECS `ECS-2520MV-250-CN-TR` | $1.59 | $1.59 | LCSC, 1,228 | 25 MHz oscillator of the retimer. Alternate with the same pins: YXC OT252025MJBA4SL, 0.64 USD, 8,138 in stock |
| `U_EXP_SFP` | 1 | NXP `PCA9535PW,118` | $1.22 | $1.22 | LCSC, 5,436 | SFP+ status and control pins |
| `HS_SW` | 1 | any `heatsink 15 x 15 x 10 mm` | $0.80 | $0.80 | estimate | On the PCIe switch |
| `U_I2C_LVL` | 1 | TI `PCA9306DCUR` | $0.72 | $0.72 | LCSC, 24,936 | I2C level shifter. Compare the pin table before using another suffix |
| `U_UART_MUX` | 1 | Nexperia `74CBTLV3253PW,118` | $0.45 | $0.45 | LCSC, 11,295 | UART switch |
| `U_M2_RST_A` and 5 more | 6 | Nexperia or compatible `74LVC2G07GW` | $0.06 | $0.36 | LCSC, 4,089 | Reset and slot signals |
| `U_TEMP_EXH` | 1 | NXP or compatible `LM75BD` | $0.36 | $0.36 | LCSC, 5,147 | Temperature of the exhaust air |
| **Power** | | | | **$43.64** | | |
| `U_EFUSE_A`, `U_EFUSE_B` | 2 | TI `TPS259850RQPR` | $6.92 | $13.84 | DigiKey, 2,618 | 12 V main fuse chip, 60 A. Price from 10 pieces |
| `L_DM_M0`, `L_DM_M1`, `L_DM_M2`, `L_DM_M3` | 4 | Bourns `SRP7028A-R47M` | $2.03 | $8.12 | LCSC, 89 | Input filter. Irms 17.5 A, Isat 26 A. Checked alternate: SRP7028AA-R47M, about 0.80 USD, same pads, Isat 20 A, needed 7 A |
| `U_POL_M0`, `U_POL_M1`, `U_POL_M2`, `U_POL_M3` | 4 | TI `TPS548B28RWWR` | $1.59 | $6.36 | LCSC, 19,435 | 5 V converter, 20 A, one for each module |
| `L_POL_M0`, `L_POL_M1`, `L_POL_M2`, `L_POL_M3` | 4 | Bourns `SRP1038A-1R2M` | $1.10 | $4.40 | estimate | Irms 17 A, Isat 33 A, 10 x 10 x 3.8 mm |
| `U_EFUSE_FAN`, `U_EFUSE_SLOT` | 2 | Toshiba `TCKE812NA,RF` | $0.90 | $1.80 | LCSC, 5,307 | Fuse chip of the slot 12 V and of the fans |
| `L_3V3_A`, `L_3V3_B`, `L_FAN` | 3 | Bourns `SRP7028A-2R2M` | $0.56 | $1.68 | LCSC, 625 |  |
| `U_3V3_A`, `U_3V3_B`, `U_SW_0V95` | 3 | Silergy `SY8388ARHC` | $0.52 | $1.56 | LCSC, 2,088 | 3.3 V on both boards and 0.95 V of the switch, 8 A |
| `D_OVP_M0`, `D_OVP_M1`, `D_OVP_M2`, `D_OVP_M3` | 4 | any `SMDJ6.0A` | $0.29 | $1.16 | LCSC, 5,805 | 5 V clamp of each module |
| `F_M0`, `F_M1`, `F_M2`, `F_M3` | 4 | Littelfuse `0453010.MR` | $0.25 | $1.00 | LCSC, 2,380 | 10 A fuse of each module |
| `L_SW_0V95` | 1 | Bourns `SRP7028A-1R0M` | $0.79 | $0.79 | LCSC, 754 |  |
| `U_SW_3V3` | 1 | Silergy `SY8303AIC` | $0.70 | $0.70 | LCSC, 77,290 | 3.3 V supply of the switch |
| `D_TVS_AUX` | 1 | Littelfuse `SMDJ12A` | $0.61 | $0.61 | LCSC, 2,235 | 12 V input clamp |
| `U_SW_1V8` | 1 | Diodes `AP7361C-18Y5-13` | $0.34 | $0.34 | estimate | 1.8 V of the switch, SOT-89-5 |
| `D_ESD_FAN0`, `D_ESD_FAN1` | 2 | Nexperia `PESD15VL2BT,215` | $0.15 | $0.30 | LCSC, 79,359 | Fan connector protection |
| `D_TVS_FAN` | 1 | any `SMDJ14A` | $0.28 | $0.28 | LCSC, 2,962 | Fan supply clamp |
| `Q_FAN0_PWM` and 7 more | 8 | any `BSS138` | $0.03 | $0.24 | LCSC, 497,905 |  |
| `D_OVP_3V3_A`, `D_OVP_3V3_B` | 2 | any `SMAJ3.5A` | $0.10 | $0.20 | estimate | 3.3 V clamp |
| `L_SFP0`, `L_SFP1`, `L_SW_3V3` | 3 | Changjiang `FNR3015S4R7MT` | $0.04 | $0.12 | LCSC, 73,325 |  |
| `D_EFUSE_OUT_B`, `D_FAN_FLY` | 2 | any `SS34` | $0.04 | $0.08 | LCSC, 380,471 | Schottky diode in SMA, surge current above 50 A (LCSC C908680: 80 A) |
| `D_ESD_USB` | 1 | Semtech or compatible `RCLAMP0524PATCT` | $0.06 | $0.06 | LCSC, 156,058 | USB-C protection |
| **Connectors** | | | | **$117.63** | | |
| `M0`, `M1`, `M2`, `M3` | 4 | TE `2513069-1` | $22.50 | $90.00 | estimate | Module connector. HOLD: do not buy before Axera confirms the part (AX-5) |
| `J_M2_0`, `J_M2_1`, `J_M2_2`, `J_M2_3` | 4 | TE `1-2199230-6` | $2.00 | $8.00 | LCSC, 2,119 | M.2 socket, key M |
| `M.2 standoff` | 4 | Wurth `9774025243R` | $1.31 | $5.24 | DigiKey | M2 nut for each SSD |
| `J_PWR_INT`, `J_PWR_INT_B` | 2 | Molex `212528-0600` | $1.50 | $3.00 | JLCPCB, 700 | 12 V between the boards, Micro-Fit+ 2 x 3, right angle |
| `J_PWR_INT harness` | 1 | any `6 wires 16 AWG, 65 mm` | $3.00 | $3.00 | estimate | Two Molex housings 206461-0600 (0.64 USD) and twelve terminals 206460-0041 (0.09 USD) |
| `J_PWR_AUX` | 1 | Molex `219116-0161` | $2.46 | $2.46 | JLCPCB, 95 | 12V-2x6 input. 2191161161 (22 at LCSC, 379 at element14) has the same body and the same holes |
| `J_SFP01 cage` | 1 | UMAX `UMAX7212401` | $2.34 | $2.34 | JLCPCB, 337 | SFP+ cage 1 x 2, press-fit. Alternates in the same holes: TE 2007263-1 (327 at DigiKey), TE 2007263-3, Molex 74754-0210 |
| `J_SFP01 connector` | 2 | TE `1888247-1` | $0.72 | $1.44 | LCSC, 7,560 | SFP+ connector |
| `J_USBC` | 1 | GCT `USB4105-GF-A` | $1.02 | $1.02 | LCSC, 749 | USB-C |
| `J_USBC gasket` | 1 | any `conductive gasket` | $0.50 | $0.50 | estimate | Between USB-C shell and bracket |
| `J_FAN0`, `J_FAN1` | 2 | Molex `470531000` | $0.20 | $0.40 | LCSC, 35,481 | Fan connector |
| `FL_USB_CMC` | 1 | Murata `DLW21SN900SQ2L` | $0.13 | $0.13 | LCSC, 43,925 | USB-C filter |
| `J_SWD` | 1 | any `pin header 1 x 4, 2.54 mm` | $0.05 | $0.05 | estimate | Controller programming |
| `J_SW_JTAG` | 1 | any `pin header 1 x 6, 2.54 mm` | $0.05 | $0.05 | estimate | Switch test |
| **Bulk capacitors of the modules** | | | | **$37.72** | | |
| `C_M0_BLK0` and 19 more | 20 | Panasonic `6TPF330M9L` | $1.89 | $37.72 | JLCPCB, 5,120 | 330 uF, 6.3 V, 9 mOhm, 7.3 x 4.3 x 2.8 mm. Price from 10 pieces, five for each module (D-62) |
| **Small parts** | | | | **$14.10** | | |
| Ceramic and electrolytic capacitors | 362 | 23 types, see the CSV file | | $13.02 | | |
| Resistors, ferrite beads and LEDs | 180 | 39 types, see the CSV file | | $1.08 | | |
| **Total for one card, without the bridge** | | | | **$396.37** | | |
<!-- PARTS:END -->

Four places stay empty on purpose: `C_FF_M0`, `C_FF_M1`, `C_FF_M2` and `C_FF_M3`. They can correct the control loop of the 5 V converters after the first measurements.

## Why the first exact list was more expensive

The estimate before 2026-12-31 was $371.13. It had all capacitors and small parts in one line of $34.00. The new list counts every part with its own price. Its first total was $499.33:

- **Bulk capacitors.** The sixteen capacitors of 6 mOhm cost $133.44. They were hidden in the line of $34.00.
- **Parts that were missing in the list:** the clock buffer of the SSDs, fuses, voltage clamps, inductors, fan connectors, the temperature sensor and the reset chips.
- **Wrong part names.** The older list named six chips of revision 1.4 that are not on the boards.
- **Cheaper sources.** The retimer costs $17.10 at LCSC, before $24.50. The SFP+ connectors cost $0.72, before about $2.00.

## How the cost went from $499 to $396

On 2026-12-31 the parts that were expensive or hard to buy were replaced. Each new part does the same job in the calculation or in the data sheet.

| Part | Before | Now | Saving for one card |
| :--- | :--- | :--- | ---: |
| Bulk capacitors of the modules (`D-62`) | 16 KEMET `T530X337M010ATE006`, 6 mOhm, $8.34 each, no stock | 20 Panasonic [`6TPF330M9L`](https://jlcpcb.com/partdetail/C403808), 9 mOhm, $1.89 each, 5,120 in stock | $95.72 |
| SFP+ cage (`D-64`) | Molex `100113-0220`, obsolete | UMAX [`UMAX7212401`](https://jlcpcb.com/partdetail/C19267508), 337 in stock | $8.11 |
| 100 MHz oscillator (`D-63`) | Abracon `AK7HAF1`, no stock, price estimated | TI [`LMK6HA10000ADLER`](https://www.ti.com/lit/ds/symlink/lmk6h.pdf), 1,508 in stock | -$0.55 |
| 12 V connectors and harness (`D-65`) | Two part numbers with a wrong footprint | Molex `219116-0161` and `212528-0600` | -$0.33 |

**Why five capacitors of 9 mOhm.** A load step of 10 A may change the 5 V supply of a module by 50 mV at most. With five new parts of 9 mOhm the change is 33 mV, and 49 mV when they are old (49.6 mV with the copper of the boards). Four of them are not enough: 58 mV. The four expensive ones gave 47 mV. All these are worst-case values of a model, so measure them on the first boards. See [load steps on the 5 V supply](simulations/power-integrity.md#load-steps-on-the-5-v-supply).

**More savings that are possible:**

- The inductor [`SRP7028AA-R47M`](https://www.bourns.com/docs/Product-Datasheets/SRP7028AA.pdf) (about $0.80) fits the same pads and carries 18 A, saturation 20 A. This place needs about 7 A at the 15 A peak of a module.
- The alternate oscillator of the retimer, see the note in the table.
- Round polymer capacitors with wires would save about $35 more. They were not chosen: they are 8 mm high, and only 6.7 mm are free under the heatsink.

## Parts to check before an order

| Part | Situation on 2026-12-31 | What to do |
| :--- | :--- | :--- |
| PCIe switch | 340 at DigiKey, new stock takes 40 weeks, no second source | Buy early |
| 12V-2x6 connector `219116-0161` | 95 at JLCPCB, 379 of `2191161161` at element14 | Enough for the first boards. Buy early |
| SFP+ cage | 337 at JLCPCB. TE `2007263-1` (327 at DigiKey) has the same holes | Nothing |
| 100 MHz oscillator `Y_CLK` | 1,508 at DigiKey. The pads also take Abracon `AX3HAF1-100.0000T` and SiTime `SIT9375AI-04B2-3310-100.000000` | Nothing |
| Bulk capacitors | 5,120 at JLCPCB. Another type needs at most 9 mOhm, 330 µF, 6.3 V, 7.3 x 4.3 mm and at most 4 mm of height | Nothing |
| Clock buffers | In stock, new stock takes 28 to 52 weeks | Buy early |

**These parts do not fit in place of the listed ones,** because their contacts are different: `LM5069MM-2`, `MP8796`, `RC19008A`, `XAL7070` and the Molex connector `215760-1006`, which has only one row.

## What is not in the total

| Item | Cost for one card | Note |
| :--- | :---: | :--- |
| Assembly of the boards | $80 to $150 | With stencil and X-ray. Parts of 0201 size, one chip with 196 balls, connectors with pins |
| Bridge `TorusBridge_A4` | $38.64 and the bare board | Eight TE `2327679-1` at $4.83 (DigiKey, 10 pieces). The 10-layer board of 200 x 39.64 mm has no price yet |
| Bridge `TorusBridge_A8` (proposal, pending Axera approval) | $77.28 and the bare board, for two cards | Sixteen sockets. It replaces the two A4 bridges |
| Low-loss material and test coupons of the bridge (`D-46`) | no price yet | See [fast signals](simulations/signal-integrity.md#lowest-cost-qualification-path) |
| Screws, standoffs, support bars and film (`D-36`) | $8 to $15 | Estimate |
| Heatsink, two backplates, ducts | $125 to $240 | Estimate for five sets, milled. The price falls with the quantity |
| Thermal pads, compound and insulation films | $24 to $46 | Estimate |
| Four SSD heatsinks with pads (`D-39`) | $6 to $14 | Estimate |
| Quiet fan kit (`D-48`), the standard one | about $35.50 | Two Sanyo Denki `9GA0412P3J01` at about $17.73 |
| Hot fan kit (`D-48`), in place of the quiet kit | $47.26 | Two Mechatronics `MR4028W12B1+6-RSR` at $23.63. For air above 35 °C or power above 215 W |
| PCIe extension card for the first tests | $10, once | Protects the gold contacts |
| Four modules, four SSDs, two optical SFP+ modules | not known | The memory size decides the price (`AX-5`) |

## Make the list again

The first command needs the Python module of KiCad 10.

```bash
python3 hardware/scripts/build_bom.py           # writes the CSV file and the table above
python3 hardware/scripts/build_bom.py --check   # stops with an error if they are not up to date
python3 docs/calc/check_a4.py                   # compares the total with every page
```
