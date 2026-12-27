<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.3: Carrier Electronics BOM (Cost-Minimized Baseline)

All component selections below reflect the **6-specialist `pcb-pm` Rev. 1.2 -> 1.3 arbitration** recorded in [DESIGN_SPEC.md](../DESIGN_SPEC.md) (`D-12..D-18`). Machine-readable copy: [hardware/bom_toruscore_a4_rev1_3.csv](../hardware/bom_toruscore_a4_rev1_3.csv).

- **Scope:** Single-card `TorusCore-A4` (`PCB-A` + `PCB-B` carrier electronics + bare 8-layer PCBs, qty 5 prototype pricing).
- **Pricing Status:** `[MODEL][TO-VERIFY]` catalog estimates (DigiKey / Mouser / LCSC / JLCPCB) subject to live quotes at purchase.
- **Target Rollup (Tier A `S1000-2M`):** **`$335.72 / card`** (`$323.60` with P5 power alternates; Tier B `FR408HR`/`TU-872SLK` adds **`+$26..$40 / card`**).

---

## 1. Carrier Electronics & Bare-PCB Rollup (1x `TorusCore-A4`)

| RefDes | Board | Qty | Selected MPN (Primary) | Alternate / P5 Option | Est. Unit (USD) | Est. Ext (USD) | Notes / Arbitrated Rule |
| :--- | :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `PCB_A`, `PCB_B` | A+B | 1 set | Unified 8L `JLC08161H-3313` Tier A (`S1000-2M`) | Tier B `FR408HR`/`TU-872SLK` (`+$26..$40`, **mandatory for prod**, W/S retune!) | `$60.00` | `$60.00` | `$44..$76/set` (5 sets). `1 oz` ext / `0.5 oz` int, FREE POFV, ENIG + `30 deg` bevel (rev-1) |
| `U_SW` | A | 1 | Diodes `PI7C9X3G808GPCHFCEX` | None (active suffix `CHFCEX`, NOT EOL `BHFCEX`) | `$52.00` | `$52.00` | Zero NDA (`DS43471`), PCIe 3.1 Gen 3 `x4 + 4x1`, `196-HFCBGA`, `2.9 W` |
| `HS_SW` | A | 1 | `15 x 15 x 8..10 mm` Al heatsink (anodized) | Equivalent clip-on / tape HS (`R_th,JA,eff <= 8 C/W`) | `$0.80` | `$0.80` | Required (`60..65 C` exhaust; bare BGA reaches `104..117 C`, `pcb-power`) |
| `J_M0..J_M3` | A+B | 4 | **HOLD `AX-5`:** `CMM5C1001001A` / `2513067-1` | Verify **`1.69 mm`** tall-profile MPN in Axera STEP | `$22.50` | `$90.00` | `JESD318` 644-pin (`1.00 x 1.38 mm`, `82 A`, `<= 0.61 mOhm`). Do NOT mill 8L pockets (`D-15`) |
| `J_INT1/2`, `J_BRG` | A+B | 6 | Amphenol ICC **`G97R21312HR`** (RA MCIO 4i 38P) | Molex / TE SFF-TA-1016 RA (`~6.0 mm` mated Z) | `$6.00` | `$36.00` | `85 Ohm`, `30 uin` Au, `1.5 mm` peg, `5.0..6.0 mm` profile; `360-deg` shell bond, `<= 1.0 mm` vias (`D-16`) |
| `U_POL_M0..M3` | A+B | 4 | MPS **`MP8796`** (`30 A`, `4x5 mm`, `C3188858`) | P5: TI `TPS548B28RWWR` (`$1.50`, dual-side pad req!) | `$2.80` | `$11.20` | `T_J ~ 88 C` (`MP8796`) vs `94..97 C` (`TPS548B28` w/ `25x25 mm` `L8` pad); staggered `f_sw` |
| `L_POL_M0..M3` | A+B | 4 | Bourns **`SRP1038A-1R2M`** (`1.2 uH +/-20%`) | Coilcraft `XAL7070` / equiv `10x10 mm` | `$1.10` | `$4.40` | `I_sat = 33 A`, `I_rms = 17 A`, `DCR <= 3.8 mOhm`, `10 x 10 x 3.8 mm` shielded |
| `L_DM_M0..M3` | A+B | 4 | Bourns **`SRP7028A-R47M`** (`0.47 uH`) | `SRP6030VA-R47M` / equiv `7x7 mm` | `$0.60` | `$2.40` | `I_sat = 17.5 A`, `DCR <= 4.2 mOhm`, `7 x 7 x 2.8 mm`; `35..42 dB @ 600 kHz` (`EMC-R12-G3-01`) |
| `U_EFUSE_A/B` | A | 2 | TI **`TPS259850RQPR`** (`60 A`, `26-VQFN-HR RQP`, `C6290347`) | P5: `LM5069MM-2` + `<= 2 mOhm` FET + `2 mOhm` shunt (`$4.50/ch`) | `$7.96` | `$15.92` | `4.5 x 5.0 mm`, `0.65 mOhm`, `IMON`, `50 ms` stagger, `20 V` abs max |
| `U_EFUSE_SLOT` | A | 1 | TI `TPS259621` (`2..2.5 A` eFuse) | Equivalent `12 V` `2..4 A` eFuse | `$0.65` | `$0.65` | Protects isolated `+12V_SLOT` (`~6 W` cont / `~9 W` pk) |
| `D_TVS_AUX` | A | 1 | **`SMDJ14A`** (`14 V` standoff, unidir.) | `SMDJ14A` equiv (DO NOT use `SMDJ15A`!) | `$0.35` | `$0.35` | Clamps lower for `20 V` abs-max `TPS259850` / bucks |
| `U_3V3_A/B` | A+B | 2 | TI **`TPS566238`** (`6 A` FCCM, **`9-HotRod QFN RQF`**) | `TPS566231` (Eco-mode; prefer FCCM on `PCB-B`) | `$0.90` | `$1.80` | `1.5 x 2.0 mm` RQF (NOT SOT563!). Eliminates PFM spurs near `U_CLK_B` |
| `U_SW_0V95` | A | 1 | TI `TPS566238` (`9-RQF`) / `TPS564247` (`4 A` FCCM) | Confirm current/AVDD filter in `DS43471` | `$0.70` | `$0.70` | `Z_target = 10 mOhm` up to `50 MHz` |
| `U_SW_3V3_1V8` | A | 1 set | `TPS563201` (`3.3 V 3 A`) + `TLV75718PDRV` (`1.8 V 1 A` WSON-6) | `AP7361C-18` SOT-223 (ban `SOT23-5`!) | `$0.75` | `$0.75` | Monotonic `PGOOD -> EN` per `DS43471` |
| `U_CLK_A/B` | A+B | 2 | Renesas **`RC19008A`** (`1:8`, `40-VFQFPN NDG40`) | `PI6CB33801` / `9DBV0841` (verify `85 Ohm`) | `$3.00` | `$6.00` | `5.0 x 5.0 mm`, `0.4 mm` pitch, `~6 fs` Gen 5 additive (`7/8` A, `6/8` B). Domain B only |
| `Y_CLK` | A | 1 | Abracon **`AK7HBF1-100.0000T2`** (`<= 80 fs` HCSL) | Verify `XUN7` Gen 5 grade before substituting | `$5.00` | `$5.00` | `85.9 fs RMS` cascaded jitter (`42%` margin vs `150 fs` Gen 5) |
| `U_MCU` | A | 1 | ST **`STM32G030C8T6`** (`LQFP-48`, 64 KB) | Pin-compat `STM32G031C8T6` | `$1.30` | `$1.30` | `41` usable GPIOs w/ SWD/NRST; pinout in [mcu_pinout_a4.md](mcu_pinout_a4.md) |
| `U_MUX_USB/UART` | A | 2 | `TS3USB3000` / `FSUSB74` (USB 2.0 4:1) + UART 4:1 mux | Equivalent low-Ron 4:1 muxes | `$1.10` | `$2.20` | Controlled by `STM32G030C8T6` |
| `U_ESD_USBC` | A | 1 | TI **`TPD4E05U06`** (`<= 0.5 pF`) + `VBUS` TVS/ferrite | Tech Public / equiv `<= 0.5 pF` | `$0.65` | `$0.65` | `<= 3.0 mm` zero-stub; separate `VBUS` TVS (`>= 5.5 V`) |
| `FL_USB_CMC` | A | 1 | Murata **`DLW21SN900SQ2L`** (`0805`, `90 Ohm`) | Equiv `0805` `90..120 Ohm @ 100 MHz` CMC | `$0.40` | `$0.40` | `330 mA`, `350 mOhm` DCR; within `<= 10 mm` downstream of TVS |
| `J_PWR_AUX` | A | 1 | Molex **`219116-1161`** (`12V-2x6` RA, `300 W`) | Amphenol Minitek 12V-2x6 RA THT | `$1.20` | `$1.20` | `SENSE0/1` are MCU inputs (`10 kOhm` PU to `3.3V_STBY`) |
| `J_PWR_INT/B` | A+B | 1 set | Molex Micro-Fit+ **`215760-1006`** (6P RA THT) + 16 AWG harness | Molex Mega-Fit `0768250006` (if height allows) | `$3.50` | `$3.50` | `3.00 mm` pitch, `13 A/ckt` -> `3x +12V` = `39 A` (`40%` SF @ `15.5 A` pk) |
| `J_M2_0..3` | A+B | 4 | M.2 Key-M `2230` receptacle | Standard low-profile SMD | `$0.75` | `$3.00` | On `M0..M3 PHY3` (`PCIe 3.0 x1`) |
| `J_USBC` | A | 1 set | USB-C debug receptacle + `360-deg` EMI gasket | Bracket-mount SMD+THT | `$1.50` | `$1.50` | `Z_T <= 5 mOhm` gasket to bracket |
| `C_BULK`, passives | A+B | 1 lot | `16x` KEMET **`T530X337M010AHE006`** (`330 uF 10 V 6 mOhm`) + `4x 220..330 uF 25 V` + `0201` `220 nF` + `0402/0805` MLCCs + headers/LEDs | `T530X337M010ATE010` (`10 mOhm`; **NO `6.3 V` parts!**) | `$34.00` | `$34.00` | Case X (`7343`, `4.0 mm` max), `+125 C`; `4x`/SOM + `24x 0402` on `L1` (`PI-12-04`) |
| **TOTAL** | | | **Tier A Carrier Electronics + Bare 8L PCBs** | **(`$323.60` w/ P5 power alts)** | | **`$335.72`** | Target band `$300..$350/card` |

---

## 2. Separate Non-BOM Budgets (Not Included Above)

| Item | Est. Cost / Card (USD) | Notes |
| :--- | :---: | :--- |
| **SMT PCBA + `0.100 mm` laser stencil + X-ray** | `$80 .. $150` | Fine-pitch `0201` (`AR = 0.774`), `196-HFCBGA`, THT `12V-2x6` |
| **3x MCIO 4i straight-plug twinax cables** | `$45 .. $75` | `J_INT1` (~70 mm), `J_INT2` (~70 mm), `TorusLoop-A4` (~50 mm) (`85 Ohm`, Gen 5/6) |
| **Vapor-chamber heatsink (`17.80/19.00 mm`) + 2x Al backplates** | `$120 .. $250` | Prototype CNC qty 5; drops sharply in volume |
| **Sacrificial PCIe x16 riser extender** | `$10` (one-time) | Protects Rev-1 ENIG edge fingers during bench bring-up (`<= 10..15` insertions) |
| **4x Axera A256S SOMs + 4x M.2 2230 NVMe** | TBD (`AX-5`) | Dominated by LPDDR5X capacity (32 / 64 / 128 GB); bring up with 32 GB SOMs |
