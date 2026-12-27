<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.3: Carrier Electronics BOM (Cost-Minimized Baseline)

All component selections below reflect the **6-specialist `pcb-pm` Rev. 1.2 -> 1.3 arbitration** recorded in [DESIGN_SPEC.md](../DESIGN_SPEC.md) (`D-12..D-18`). Machine-readable copy: [hardware/bom_toruscore_a4_rev1_3.csv](../hardware/bom_toruscore_a4_rev1_3.csv).

- **Scope:** Single-card `TorusCore-A4` (`PCB-A` + `PCB-B` carrier electronics + bare 8-layer PCBs, qty 5 prototype pricing).
- **Pricing Status:** `[MODEL][TO-VERIFY]` catalog estimates (DigiKey / Mouser / LCSC / JLCPCB) subject to live quotes at purchase.
- **Target Rollup (Tier A `S1000-2M`):** **`$337.47 / card`** (`$325.35` with P5 power alternates; Tier B `FR408HR`/`TU-872SLK` adds **`+$26..$40 / card`**).

---

## 1. Carrier Electronics & Bare-PCB Rollup (1x `TorusCore-A4`)

| RefDes | Board | Qty | Selected MPN (Primary) | Alternate / P5 Option | Est. Unit (USD) | Est. Ext (USD) | Notes / Arbitrated Rule |
| :--- | :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `PCB_A`, `PCB_B` | A+B | 1 set | Unified 8L `JLC08161H-3313` Tier A (`S1000-2M`) | Tier B `FR408HR`/`TU-872SLK` (`+$26..$40`, **mandatory for prod**, W/S retune!) | `$60.00` | `$60.00` | `$44..$76/set` (5 sets). `1 oz` ext / `0.5 oz` int, FREE POFV, ENIG + `30 deg` bevel (rev-1) |
| `U_SW` | A | 1 | Diodes `PI7C9X3G808GPCHFCEX` | None (active suffix `CHFCEX`, NOT EOL `BHFCEX`) | `$52.00` | `$52.00` | Zero NDA (`DS43471`), PCIe 3.1 Gen 3 `x4 + 4x1`, `196-HFCBGA`, `2.9 W` |
| `HS_SW` | A | 1 | `15 x 15 x 8..10 mm` Al heatsink (anodized) | Equivalent clip-on / tape HS (`R_th,JA,eff <= 8 C/W`) | `$0.80` | `$0.80` | Required (`60..65 C` exhaust; bare BGA reaches `104..117 C`, `pcb-power`) |
| `J_M0..J_M3` | A+B | 4 | **HOLD `AX-5`:** `CMM5C1001001A` / `2513067-1` | Verify **`1.69 mm`** tall-profile MPN in Axera STEP | `$22.50` | `$90.00` | `JESD318` 644-pin (`1.00 x 1.38 mm`, `82 A`, `<= 0.61 mOhm`). Do NOT mill 8L pockets (`D-15`) |
| `J_INT1/2`, `J_BRG` | A+B | 6 | **Right-Angle** MCIO 4i 38-pin (SFF-TA-1016) | Amphenol / Molex / TE `~6.0 mm` mated Z | `$6.00` | `$36.00` | RA mandatory on all 6 ports (`D-16`); `360-deg` solid shell bond, `<= 1.0 mm` via pitch |
| `U_POL_M0..M3` | A+B | 4 | MPS **`MP8796`** (`30 A`, `4x5 mm`, `C3188858`) | P5: TI `TPS548B28RWWR` (`$1.50`, dual-side pad req!) | `$2.80` | `$11.20` | `T_J ~ 88 C` (`MP8796`) vs `94..97 C` (`TPS548B28` w/ `25x25 mm` `L8` pad); staggered `f_sw` |
| `L_POL_M0..M3` | A+B | 4 | `1.2 uH` shielded alloy (`I_sat >= 25 A`, `DCR <= 3.5 mOhm`) | Equivalent 7x7 / 10x10 mm molded inductor | `$1.50` | `$6.00` | Max height clear of coldplate/cavity |
| `L_DM_M0..M3` | A+B | 4 | `0.47..0.68 uH` shielded DM choke (`I_sat >= 15 A`, `DCR <= 4 mOhm`) | Equivalent low-DCR molded choke | `$0.65` | `$2.60` | `35..42 dB @ 600 kHz` DM filter (replaces waived `180 deg` SYNC, `EMC-R12-G3-01`) |
| `U_EFUSE_A/B` | A | 2 | TI **`TPS259850RQPR`** (`60 A`, `C6290347`) | P5: `LM5069MM-2` + `<= 2 mOhm` FET + `2 mOhm` shunt (`$4.50/ch`) | `$7.96` | `$15.92` | `0.65 mOhm`, `IMON` telemetry, `50 ms` stagger, `20 V` abs max |
| `U_EFUSE_SLOT` | A | 1 | TI `TPS259621` (`2..2.5 A` eFuse) | Equivalent `12 V` `2..4 A` eFuse | `$0.65` | `$0.65` | Protects isolated `+12V_SLOT` (`~6 W` cont / `~9 W` pk) |
| `D_TVS_AUX` | A | 1 | **`SMDJ14A`** (`14 V` standoff, unidir.) | `SMDJ14A` equiv (DO NOT use `SMDJ15A`!) | `$0.35` | `$0.35` | Clamps lower for `20 V` abs-max `TPS259850` / bucks |
| `U_3V3_A/B` | A+B | 2 | TI **`TPS566238`** (`6 A` FCCM) | `TPS566231` (Eco-mode; prefer FCCM on `PCB-B`) | `$0.90` | `$1.80` | Eliminates light-load PFM spurs near `U_CLK_B` |
| `U_SW_0V95` | A | 1 | TI `TPS566238` / `TPS564247` (`0.95 V` FCCM) | Confirm current/AVDD filter in `DS43471` | `$0.70` | `$0.70` | `Z_target = 10 mOhm` up to `50 MHz` |
| `U_SW_3V3_1V8` | A | 1 set | `TPS563201` (`3.3 V 3 A`) + `TLV75718PDRV` (`1.8 V 1 A` WSON-6) | `AP7361C-18` SOT-223 (ban `SOT23-5`!) | `$0.75` | `$0.75` | Monotonic `PGOOD -> EN` per `DS43471` |
| `U_CLK_A/B` | A+B | 2 | Renesas **`RC19008A`** (`1:8`, `85 Ohm` LP-HCSL) | `PI6CB33801` / `9DBV0841` (verify `85 Ohm`) | `$3.00` | `$6.00` | `~6 fs` Gen 5 additive (`7/8` A, `6/8` B). Domain B ONLY (`SI-12-03`) |
| `Y_CLK` | A | 1 | Abracon **`AK7HBF1-100.0000T2`** (`<= 80 fs` HCSL) | Verify `XUN7` Gen 5 grade before substituting | `$5.00` | `$5.00` | `85.9 fs RMS` cascaded jitter (`42%` margin vs `150 fs` Gen 5) |
| `U_MCU` | A | 1 | ST **`STM32G030C8T6`** (`LQFP-48`, 64 KB) | Pin-compat `STM32G031C8T6` | `$1.30` | `$1.30` | `41` usable GPIOs w/ SWD/NRST (`TSSOP-20` rejected, `ARCH-R12-02`) |
| `U_MUX_USB/UART` | A | 2 | `TS3USB3000` / `FSUSB74` (USB 2.0 4:1) + UART 4:1 mux | Equivalent low-Ron 4:1 muxes | `$1.10` | `$2.20` | Controlled by `STM32G030C8T6` |
| `U_ESD_USBC` | A | 1 | TI **`TPD4E05U06`** (`<= 0.5 pF`) + `VBUS` TVS/ferrite | Tech Public / equiv `<= 0.5 pF` | `$0.65` | `$0.65` | `<= 3.0 mm` zero-stub; separate `VBUS` TVS (`>= 5.5 V`) |
| `FL_USB_CMC` | A | 1 | `90 Ohm` USB 2.0 CM choke (`@ 100 MHz`) | Equiv `0805/0603` `90..120 Ohm` CMC | `$0.35` | `$0.35` | Within `<= 10 mm` downstream of TVS |
| `J_PWR_AUX` | A | 1 | `12V-2x6` RA receptacle (CEM 5.1, `300 W`) | Molex / Amphenol / XFCN THT | `$1.20` | `$1.20` | `SENSE0/1` are MCU inputs (`10 kOhm` PU to `3.3V_STBY`) |
| `J_PWR_INT/B` | A+B | 1 set | 6-pin `>= 25 A` Micro-Fit+ pair + 16 AWG harness | Equivalent `<= 10 mm` Z RA 6-pin | `$3.50` | `$3.50` | `3x +12V, 3x GND`, `15.5 A` pk (`61%` SF) |
| `J_M2_0..3` | A+B | 4 | M.2 Key-M `2230` receptacle | Standard low-profile SMD | `$0.75` | `$3.00` | On `M0..M3 PHY3` (`PCIe 3.0 x1`) |
| `J_USBC` | A | 1 set | USB-C debug receptacle + `360-deg` EMI gasket | Bracket-mount SMD+THT | `$1.50` | `$1.50` | `Z_T <= 5 mOhm` gasket to bracket |
| `C_BULK`, passives | A+B | 1 lot | `16x 330 uF 10 V <= 9 mOhm` polymer + `4x 220..330 uF 25 V` + `0201` `220 nF` + `0402/0805` MLCCs + headers/LEDs | Equivalent X7R/X5R/POSCAP | `$34.00` | `$34.00` | `4x 330 uF` bulk + `24x 0402` on `L1` per SOM (`PI-12-04`) |
| **TOTAL** | | | **Tier A Carrier Electronics + Bare 8L PCBs** | **(`$325.35` w/ P5 power alts)** | | **`$337.47`** | Target band `$300..$350/card` |

---

## 2. Separate Non-BOM Budgets (Not Included Above)

| Item | Est. Cost / Card (USD) | Notes |
| :--- | :---: | :--- |
| **SMT PCBA + `0.100 mm` laser stencil + X-ray** | `$80 .. $150` | Fine-pitch `0201` (`AR = 0.774`), `196-HFCBGA`, THT `12V-2x6` |
| **3x MCIO 4i straight-plug twinax cables** | `$45 .. $75` | `J_INT1` (~70 mm), `J_INT2` (~70 mm), `TorusLoop-A4` (~50 mm) (`85 Ohm`, Gen 5/6) |
| **Vapor-chamber heatsink (`17.80/19.00 mm`) + 2x Al backplates** | `$120 .. $250` | Prototype CNC qty 5; drops sharply in volume |
| **Sacrificial PCIe x16 riser extender** | `$10` (one-time) | Protects Rev-1 ENIG edge fingers during bench bring-up (`<= 10..15` insertions) |
| **4x Axera A256S SOMs + 4x M.2 2230 NVMe** | TBD (`AX-5`) | Dominated by LPDDR5X capacity (32 / 64 / 128 GB); bring up with 32 GB SOMs |
