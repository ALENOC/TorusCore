<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.7: Carrier Electronics BOM (Cost-Minimized Baseline)

All component selections reflect the **6-specialist `pcb-pm` Rev. 1.4 baseline** in [DESIGN_SPEC.md](../DESIGN_SPEC.md) (`D-12..D-22`), including dual `1x2 SFP+` optical 10GbE cages + all `4x M.2 2230 NVMe` slots (`D-21`), `TPS548B28RWWR` promoted primary (`-$5.20`), `PI6CB33802ZLIEX` `85 Ohm` clock buffers, and verified `DS43471` / `DS12991` / TI datasheets. Machine-readable copy: [hardware/bom_toruscore_a4_rev1_4.csv](../hardware/bom_toruscore_a4_rev1_4.csv).

- **Scope:** Single-card `TorusCore-A4` (`PCB-A` + `PCB-B` carrier electronics + bare 8-layer PCBs, qty 5 prototype pricing).
- **Pricing Status:** `[MODEL][TO-VERIFY]` catalog estimates (DigiKey / Mouser / LCSC / JLCPCB) subject to live quotes at purchase.
- **Rollup with `NP-175F` boards:** **`$371.13 / card`** for the two carriers (`$364.21` with the `LM5069MM-2` P5 eFuse alternate). Rev. 1.6 was `$377.77`: the six MCIO connectors and the management header are gone (`D-34`). The bridge `TorusBridge_A4` is listed on its own in Section 2: `$38.62` of sockets plus the board, which has no quote yet.
- **Parts may change:** compare the lowest delivered price for stocked parts meeting all electrical and mechanical limits. The bare-board price excludes any premium for [D-46 loss qualification](simulations/signal-integrity.md#lowest-cost-qualification-path). The five-set TG155 and TG170 bids save $3.62 and $1.81 per card vs NP-175F. Tg alone does not establish loss, impedance or process compatibility. Request coupon data before selecting a cheaper bid. The port 1 retimer is included in the total. No redriver or premium laminate has been added.
- **Rev. 1.7 status:** connector, bridge, screw and total rows are updated to 2026-12-30, board prices to 2026-12-29. Other rows still list Rev. 1.4 parts; the KiCad projects are the source of truth for placed parts.

---

## 1. Carrier Electronics & Bare-PCB Rollup (1x `TorusCore-A4`)

| RefDes | Board | Qty | Selected MPN (Primary) | Alternate / P5 Option | Est. Unit (USD) | Est. Ext (USD) | Notes / Arbitrated Rule |
| :--- | :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `PCB_A`, `PCB_B` | A+B | 1 set | Unified 8L `JLC08161H-3313`, Nan Ya `NP-175F` TG170 (`D-30`) | `S1000-2M` (`$98.40/set`) | `$76.46` | `$76.46` | JLCPCB online quote 2026-12-29, 5 sets `$382.28`, without shipping and VAT. `1 oz` ext / `0.5 oz` int, filled and capped vias, ENIG |
| `U_SW` | A | 1 | Diodes `PI7C9X3G808GPCHFCEX` | None (active suffix `CHFCEX`, NOT EOL `BHFCEX`) | `$52.00` | `$52.00` | Zero NDA (`DS43471 Rev 7-2` verified), PCIe 3.1 Gen 3 `x4 + 4x1`, `196-HFCBGA`, `2.9 W` typ / `3.8 W` WC |
| `HS_SW` | A | 1 | `15 x 15 x 10 mm` Al heatsink (anodized) | Equivalent clip-on / tape HS (`R_th,JA <= 9.4 C/W`) | `$0.80` | `$0.80` | Required (`61.2 C` exhaust: `88.4 C` typ / `93.5 C` WC vs `109.4 C` bare, `DS43471` Table 13-1) |
| `J_M0..J_M3` | A+B | 4 | **HOLD `AX-5`:** TE `2513069-1` (embedded in the Axera STEP) | `CMM5C1001001A` / `2513067-1`, not checked against the 666-position footprint | `$22.50` | `$90.00` | `JESD318` 644-pin (`1.00 x 1.38 mm`, `82 A`, `<= 0.61 mOhm`). Used with the carrier windows (`D-31`) |
| `J_INT1/2`, `J_BRG`, `J_MGMT` | A+B | 0 | Edge fingers in the top edge of both boards (`D-34`) | None | `$0.00` | `$0.00` | Rev. 1.7: no connector on the carriers. Sockets are on the bridge, see Section 2. Hard gold on the fingers is an option for production |
| `U_POL_M0..M3` | A+B | 4 | TI **`TPS548B28RWWR`** (`20 A`, `RWW` `3x4 mm`) | `MP8796` (`$2.80`, `C3188858`) | `$1.50` | `$6.00` | Promoted primary Rev. 1.4 (`-$5.20`). Dual-side `25x25 mm` `L8` pad + gap pad to Al backplate (`T_J ~ 92.3 C`, `125 C` max) |
| `L_POL_M0..M3` | A+B | 4 | Bourns **`SRP1038A-1R2M`** (`1.2 uH +/-20%`) | Coilcraft `XAL7070` / equiv `10x10 mm` | `$1.10` | `$4.40` | `I_sat = 33 A`, `I_rms = 17 A`, `DCR <= 3.8 mOhm`, `10 x 10 x 3.8 mm` shielded |
| `L_DM_M0..M3` | A+B | 4 | Bourns **`SRP7028A-R47M`** (`0.47 uH`) | `SRP6030VA-R47M` / equiv `7x7 mm` | `$0.60` | `$2.40` | `I_sat = 17.5 A`, `DCR <= 4.2 mOhm`, `7 x 7 x 2.8 mm`; `35..42 dB @ 600 kHz` (`EMC-R12-G3-01`) |
| `U_EFUSE_A/B` | A | 2 | TI **`TPS259850RQPR`** (`60 A`, `26-VQFN-HR RQP`) | P5: `LM5069MM-2` + FET + shunt (`-$6.92/card`) | `$7.96` | `$15.92` | Exact TI `RQP0026A` p. 68 land pattern; `0.65 mOhm`, `IMON`, `50 ms` stagger, `20 V` abs max |
| `U_EFUSE_SLOT` | A | 1 | TI `TPS259621` (`2..2.5 A` eFuse) | Equivalent `12 V` `2..4 A` eFuse | `$0.65` | `$0.65` | Protects isolated `+12V_SLOT` (`~6 W` cont / `~9 W` pk) |
| `D_TVS_AUX` | A | 1 | **`SMDJ12A`** (`12 V` standoff, unidir.) | `SMDJ12A` equiv | `$0.61` | `$0.61` | Clamps below the `20 V` abs-max of `TPS259850` (`D-44`) |
| `U_3V3_A/B` | A+B | 2 | TI **`TPS566238PRQF`** (`6 A` FCCM, `9-RQF`) | `TPS566231` (`PCB-A` only) | `$0.90` | `$1.80` | `1.5 x 2.0 mm` RQF (NOT SOT563!). Handles `2x NVMe + 2x SFP+ + CLK + Fan + retimer` (`2.80 A <= 6 A`) |
| `U_SW_0V95` | A | 1 | TI `TPS566238PRQF` (`9-RQF`) | `TPS564247` (`4 A` FCCM) | `$0.70` | `$0.70` | `DS43471` Table 12-13: `3.70 A WC @ 125 C <= 6 A` |
| `U_SW_3V3_1V8` | A | 1 set | `TPS563201` (`3.3 V 3 A`) + `TLV75718PDRV` (`1.8 V 1 A`) | `AP7361C-18` SOT-223 (ban `SOT23-5`!) | `$0.75` | `$0.75` | `1.8 V`: `0.26 A WC @ 125 C`; monotonic `PGOOD -> EN` |
| `U_CLK_A/B` | A+B | 2 | Diodes **`PI6CB33802ZLIEX`** (`1:8`, `85 Ohm`) | Renesas `RC19008A` (`NDG40`) | `$3.00` | `$6.00` | Verified datasheet: `10 fs` typ / `30 fs` max additive, Domain B only (`7/8` A, `8/8` B) |
| `Y_CLK` | A | 1 | Abracon **`AK7HAF1-100.0000T2`** (`3.3 V <= 80 fs`) | `AK7HBF1` / verify `XUN7` Gen 5 | `$5.00` | `$5.00` | `86.0 fs` typ / `95.4 fs` WC cascaded jitter (limit `150 fs`) |
| `U_MCU` | A | 1 | ST **`STM32G030C8T6`** (`LQFP-48`, `DS12991 Rev 6`) | Pin-compat `STM32G031C8T6` | `$1.30` | `$1.30` | All 48 pins verified; `41/41` GPIOs used; see [mcu_pinout_a4.md](mcu_pinout_a4.md) |
| `U_MUX_USB/UART` | A | 2 | `TS3USB3000` (USB 2.0 4:1) + `SN74CB3Q3253` (UART 4:1) | `FSUSB74` / equiv | `$1.10` | `$2.20` | Controlled by `STM32G030C8T6` |
| `D_ESD_USB` | A | 1 | Semtech **`RClamp0524P`** | `TPD4E05U06` only after a pinout and layout check | `$0.65` | `$0.65` | Flow-through: pins 1-10, 2-9 and 4-7 are joined on the board. Protects D+, D- and `VBUS` |
| `FL_USB_CMC` | A | 1 | Murata **`DLW21SN900SQ2L`** (`0805`, `90 Ohm`) | Equiv `0805` `90..120 Ohm @ 100 MHz` CMC | `$0.40` | `$0.40` | `330 mA`, `350 mOhm` DCR; within `<= 10 mm` downstream of TVS |
| `J_PWR_AUX` | A | 1 | Molex **`219116-1161`** (`12V-2x6` RA, `300 W`) | Amphenol Minitek 12V-2x6 RA THT | `$1.20` | `$1.20` | `SENSE0/1` are MCU inputs (`10 kOhm` PU to `3.3V_STBY`) |
| `J_PWR_INT/B` | A+B | 1 set | Molex Micro-Fit+ **`215760-1006`** (6P RA THT) + harness | Molex Mega-Fit `0768250006` | `$3.50` | `$3.50` | `3.00 mm` pitch, `13 A/ckt` -> `3x +12V` = `39 A` (`40%` SF @ `15.5 A` pk) |
| `J_M2_0..3` | A+B | 4 sets | TE **`1-2199230-6`** (M.2 Key M, 67 pos) + Wurth **`9774025243R`** M2 standoff | Equivalent Key M `4.2 mm` class, only after a land pattern check | `$3.31` | `$13.24` | ALL 4 preserved: `M0/M1` muxed w/ `SFP+`, `M2/M3` dedicated (`D-32`) |
| `J_USBC` | A | 1 set | GCT **`USB4105-GF-A`** + `360-deg` EMI gasket | None verified | `$1.50` | `$1.50` | 16 pin USB 2.0 receptacle, about `$0.80..$1.00` alone; `Z_T <= 5 mOhm` gasket (`D-32`) |
| `C_BULK`, passives | A+B | 1 lot | `16x` KEMET **`T530X337M010AHE006`** + `0201`/`0402`/`0805` | `T530X337M010ATE010` (NO `6.3 V`!) | `$34.00` | `$34.00` | Case X (`7343`, `4.0 mm` max), `+125 C`; `4x`/SOM + `24x 0402` on `L1` |
| `U_I2C_MUX_SOM_A/B` | A+B | 2 | **`PCA9543APW`** | None | `$1.65` | `$3.30` | Module telemetry (`D-43`) |
| `Q_ILK1/2` + resistors | A | 1 lot | `2x BSS138` + `5x 0402` | `2N7002` | `$0.10` | `$0.10` | Cooling interlock (`D-42`) |
| `U_I2C_LVL`, `Q_PERST` | A | 1 set | TI `PCA9306DCU` + `2N7002` + pull-ups (`D-19`) | `TXS0102` | `$0.45` | `$0.45` | `3.3 V <-> 1.8 V` switch `I2C1` + open-drain `PERST_L` |
| `J_SFP01`, muxes | A | 1 set | Molex **`100113-0220`** `1x2` cage + 2x TE **`1888247-1`** + `2x TMUXHS4212RKS` + I2C mux and expander (`D-21`, `D-32`) | None verified | `$19.80` | `$19.80` | Cage about `$10.50`, connectors about `$2.00` each, electronics about `$5.30` `[MODEL]`. Dual `10GbE` sharing `M0/M1 PHY3` w/ `J_M2_0/1` |
| `U_RT_SFP1` and small parts | A | 1 set | TI **`DS110DF111SQ/NOPB`** + `ECS-2520MV-250-CN-TR` + passives (`D-47`) | None | `$26.00` | `$26.00` | Retimer for SFP+ port 1. Chip `$24.50` (DigiKey, 1 piece). See [sfp1_retimer.md](sfp1_retimer.md) |
| **TOTAL** | | | **Carrier Electronics + Bare 8L PCBs** | **(`$364.21` w/ `LM5069` alt)** | | **`$371.13`** | Without the bridge (Section 2) |

---

## 2. Separate Non-BOM Budgets (PCBA, Cables, Cooling, SOMs)

Detailed cooling BOM & SolidCraft B-Rep masses: [docs/thermal_cooling_design_a4.md](thermal_cooling_design_a4.md).

| Item | Est. Cost / Card (USD) | Notes |
| :--- | :---: | :--- |
| **SMT PCBA + `0.100 mm` laser stencil + X-ray** | `$80 .. $150` | Fine-pitch `0201` (`AR = 0.774`), `196-HFCBGA`, THT `12V-2x6` |
| **Bridge `TorusBridge_A4`, one card** | `$38.62` + board | `8x` TE `2327679-1` at `$4.83` (DigiKey, 10 pieces) and a 10-layer board `200 x 39.64 mm`. Board price `[TO-VERIFY]` |
| **Bridge `TorusBridge_A8`, two cards (proposal, pending Axera approval)** | `$77.25` + board, for both cards | `16x` TE `2327679-1` and a 10-layer board `200 x 81.28 mm`. Replaces the two A4 bridges |
| **Module fixing (`D-36`)** | `$8 .. $15` | `20x` ISO 7045 `M2.5 x 6` screws, `20x` threaded standoffs, spacers, support bars and film. Estimate `[TO-VERIFY]` |
| **Central C1100 Cu VC + 48-fin core (`17.80 mm`) + 2x Al backplates + shroud** | `$125 .. $240` | SolidCraft `.step` ready; prototype CNC qty 5; drops sharply in volume |
| **TIM, gap pads, Kapton/Formex liners & Ni-plated 0V bosses** | `$24 .. $46` | `4x PTM7950`, `32x` LPDDR5X pads (`D-39`), `4x` PoL pads, liners, M3 springs |
| **SSD heatsinks with pads (`D-39`)** | `$6 .. $14` | `4x`, aluminium, `20 x 25 mm`, `8` fins. Estimate `[TO-VERIFY]` |
| **Retimer for SFP+ port 1 (`D-47`)** | included above | Now in the carrier rollup. See [sfp1_retimer.md](sfp1_retimer.md) |
| **Hot fan kit (`D-48`), instead of the quiet kit** | `$47.26` | `2x` Mechatronics `MR4028W12B1+6-RSR` at `$23.63` (DigiKey, 322 in stock). Needed with air above 35 °C or above 215 W |
| **Optional Mode B ATX active dual-fan kit (`2x 40x20 mm` PWM)** | `$24 .. $40` | Not needed in Mode A 4U server chassis |
| **Sacrificial PCIe x16 riser extender** | `$10` (one-time) | Protects Rev-1 ENIG edge fingers during bench bring-up |
| **4x Axera A256S SOMs + 4x M.2 2230 NVMe + 2x SFP+ optics** | TBD (`AX-5`) | Dominated by LPDDR5X capacity (32 / 64 / 128 GB); bring up w/ 32 GB SOMs |
