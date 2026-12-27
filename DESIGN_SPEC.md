<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# DESIGN_SPEC: TorusCore-A4 / TorusCore-A8 Carrier (`PCB-A` + `PCB-B`) Rev. 1.0

- **Current Gate Status:** `G1-G3 DESIGN LOCKED / FORMAL SIGN-OFF BLOCKED ON GATE 0 VENDOR NDA & FAB QUOTE`
- **Project Type:** `pcb-create` (2 active PCBs: `TorusCore-A4_Base` [`PCB-A`] and `TorusCore-A4_Mezz` [`PCB-B`], plus passive MCIO twinax assemblies `TorusLoop-A4` and `TorusBridge-A8`)
- **Target IPC Class:** IPC-6012 Class 2 (fabrication), IPC-A-600J Class 2 (bare-board acceptability), IPC-A-610 Class 2 (assembly) `[MODEL]`
- **Target Fab & Tier:** Advanced High-Speed Multilayer Tier (Panasonic Megtron 6 HVLP, 12L `PCB-A` / 10L `PCB-B`, +/-5% to +/-7% controlled differential impedance, IPC-4761 Type VII VIPPO, controlled-depth backdrill, ENIG body finish + selective electrolytic hard-gold chamfered PCIe edge fingers, `<= 0.50%` bow/twist) `[MODEL][TO-VERIFY]`
- **Target Standards:** PCIe CEM 5.1 (FHFL Dual-Slot, `12V-2x6` 300 W), SFF-TA-1016 (MCIO 8i/4i), FCC 47 CFR Part 15 Subpart B Class B (to 40 GHz), ICES-003 Class B, EU EMCD 2014/30/EU (EN 55032 / CISPR 32 Class B to 6 GHz, EN 55035 / CISPR 35), IEC 61000-4-2/-3/-4/-5/-6, IEC 62368-1 ES1 / PS3 (UL 94V-0), RoHS 3 (2015/863), REACH `[MODEL][TO-VERIFY]`
- **Active Domains & Mandatory Specialists:** `pcb-architect`, `pcb-dfm-ipc`, `pcb-power` (4x 20 A + 2x 6 A SMPS, 235 W / 247 W thermal), `pcb-emc` (regulatory EMC Class B + 32 GT/s edges), `pcb-si-pi` (PDN `3.33 mOhm` + split 100 MHz Gen 5 clock), `pcb-highspeed` (32 GT/s AXLink 1.0 + 16 GT/s PCIe Gen 4)
- **Non-Applicable Domain:** `pcb-rf` = **N/A** (no RF antennas, transceivers, or wireless front-ends on carrier)
- **Upstream Baseline Reference:** `docs/toruscore_a4_spec.md` (Rev. 1.0), `docs/decisions_a4.md`, `docs/gate0_vendor_checklist.md`, `docs/calc/check_a4.py`

---

## 1. System Requirements, Written "It Works" Criteria, Block Diagram, and EMC Control Plan

### 1.1 Electrical Requirements

| Parameter | Requirement | Source / Tag |
| :--- | :--- | :--- |
| Host interface | PCIe CEM x16 edge finger; Microchip `PM40028B1-F3EI` (`x8` Gen 4 up, 28 lane default) or pin-compatible drop-in `PM40036B1-F3EI` (`x16` Gen 4 up, 36 lane); auto-negotiates down to PCIe 3.0 x4 without host bifurcation (reference: Gigabyte Z370P D3 `PCIEX4_1` / `PCIEX4_2`) | `docs/toruscore_a4_spec.md` Sec. 3; `[MODEL][TO-VERIFY]` MC-1, MC-4 |
| Downstream host lanes | 4x PCIe Gen 4 x4 to `M0..M3 PHY0` + 1x PCIe Gen 4 x4 to optional M.2 2280 NVMe (`28/28` lanes on `PM40028`, `36/36` on `PM40036`) | `docs/toruscore_a4_spec.md` Sec. 3.2; `[MODEL][TO-VERIFY]` AX-2, MC-1 |
| Inter-node fabric | AXLink 1.0 x4 at 32 GT/s/lane (`16.0 GHz` Nyquist, `UI = 31.25 ps`, `16 GB/s/dir`) on `PHY1` and `PHY2`; 0 active muxes; `<= 2` MCIO mates max; remediated worst-case loss `-17.7 dB @ 16 GHz` (`+10.3 dB` margin to 28 dB C2C) | `pcb-highspeed`; `[MODEL][TO-VERIFY]` AX-1, AX-4 |
| Local boot / weight storage | 4x M.2 2230 Key-M NVMe on `M0..M3 PHY3` (PCIe 3.0 x1, ~900 MB/s each) for 128 GB SOM variant (no eMMC) | `docs/toruscore_a4_spec.md` Sec. 6.2; `[MODEL][TO-VERIFY]` AX-3 |
| `+12V_AUX` domain (isolated) | 1x `12V-2x6` (PCIe CEM 5.1, 300 W cont / brief ATX 3.x peak excursion); `V_IN = 11.04..12.96 V` (`12.0 V +/- 8%`); load `227.1 W` cont (`20.57 A @ 11.04 V`) / `342.1 W` brief peak (`30.99 A @ 11.04 V`). **`SENSE0` and `SENSE1` are INPUTS on the AIC:** pull up via `10 kOhm` to `3.3V_STBY`, monitor with `U_MCU`, and inhibit eFuses unless `>= 300 W` PSU cable is detected. Never hard-tie `SENSE0` to GND. | `pcb-power` G1-F1 (P1); `[MODEL][TO-VERIFY]` CEM 5.1 |
| `+12V_SLOT` & `+3V3_AUX` (isolated) | Feeds `PM40028`/`PM40036`, `U_CLK_A` (+ XO), `U_MCU`, debug muxes (`20.0 W` cont / `25.0 W` peak = `1.81 A / 2.26 A @ 11.04 V`, protected by dedicated `4 A` eFuse). Note: optional M.2 2280 aux should draw from `+12V_AUX` (or be restricted to 75 W x16 slots) to respect 25 W legacy slot budgets. **NEVER tie `+12V_AUX` to `+12V_SLOT`** (`>= 0.508 mm / 20.0 mil` copper-to-copper separation on all layers). | `pcb-power` G1-F3, G1-F7; `pcb-dfm-ipc` G1-F3 |
| AUX protection & input damping | Dual `>= 25 A` eFuses (one for `PCB-A`, one for `PCB-B`, replacing 15 A `TPS25982` which hits `15.88 A` peak at `11.04 V`), `I_LIM >= 20 A`, soft-start `>= 10 ms`, `50 ms` stagger via `U_MCU`. Input `15 V` unidirectional TVS (`SMDJ15A` class) at `J_PWR_AUX` + damped bulk (`2x 220..330 uF 25 V`, ESR `20..35 mOhm` per PCB, `C_bulk >= 4x C_cer`) ensuring `Q <= 1` and `|Z_out| < |R_IN| = 0.378 Ohm` at `11.04 V` / `322.6 W` peak. | `pcb-power` G1-F2, G1-F5; `pcb-emc` G3-04 |
| Per-SOM PoL rails (`+5V0_M0..M3`) | 4x independent synchronous bucks `12 V -> 5.0 V +/- 3%`, `20.0 A` rated (`10.0 A` cont / `15.0 A` peak Axera req), `f_sw = 600 kHz`, `180 deg` phase interleaving (`M0/M1`, `M2/M3`), shielded alloy inductor (`L = 1.2 uH`, `I_SAT >= 25 A`, `I_RMS >= 18 A`, `DCR <= 3.5 mOhm`), `< 10.0 mm (393.7 mil)` from 82-pin `VSYS_5V0`, ripple `< 50 mVpp`, PDN `Z_target = 3.33 mOhm` up to ~20 MHz. | `pcb-power` G1-F8; `pcb-si-pi` PI-G2-05; `[MODEL][TO-VERIFY]` |
| Auxiliary `3.3 V` PoL rails | 2x synchronous bucks `12 V -> 3.3 V`, `6.0 A` rated (1x on `PCB-A` for 2x M.2 2230 NVMe + fans; 1x on `PCB-B` for 2x M.2 2230 NVMe + `U_CLK_B`; total `3.64 A` cont / `4.85 A` peak). | `pcb-power` G1-F3; `[MODEL][TO-VERIFY]` |
| Inter-board `12 V` feed (`J_PWR_INT`) | **6-pin `>= 25 A` rated** connector (`3x +12V, 3x GND`, 16 AWG short interleaved harness `<= 60..100 mm`, e.g., Molex Micro-Fit+ 6-pin, right-angle mated Z `<= 10 mm`). Load on `PCB-B`: `115.5 W` cont (`10.46 A @ 11.04 V`) / `171.3 W` peak (`15.52 A @ 11.04 V`, SF = `61%` at `25.5 A`). | `pcb-power` G1-F4; `pcb-architect` ARCH-G3-05; `[MODEL][TO-VERIFY]` |
| Anti-backfeed (`VDDIO_*`) | All SOM pull-ups and SOM-side level-shifters MUST tie ONLY to SOM reference pins `VDDIO_1V8` (`P28`), `VDDIO_G0` (`P29`), `VDDIO_G3` (`P27`), `VDDIO_G4` (`P26`). | `docs/toruscore_a4_spec.md` Sec. 2.3 |
| Split 100 MHz REFCLK domains | **Domain A (Host CC):** `PM40028` + `M0..M3 PHY0` + M.2 aux via `U_CLK_A` (`1:12` `85 Ohm` LP-HCSL). **Domain B (Local AXLink/NVMe):** local `<= 80 fs RMS` 100 MHz XO (`SiT9365` / `Si545` class) feeding `M0..M3 PHY1/2/3` via `U_CLK_A` / `U_CLK_B` (`1:12` LP-HCSL on `PCB-B` for BOM reuse + spares). Cascaded jitter on `PCB-B` = `sqrt(80^2 + 25^2 + 25^2 + 30^2) = 92.5 fs RMS <= 150 fs` Gen 5 limit (`57.5 fs` margin). AC-couple inter-board `J_INT1` REFCLK (`100 nF 0402`) to block cross-domain backfeed when `+12V_AUX` is off. Damped LC VDD filters (`1 uH + 2.2 Ohm + 2x 47 nF + 10 uF`) on all clock ICs and XO. | `pcb-si-pi` SI-G2-04, SI-G3-01; `pcb-power` G1-F6; `[MODEL][TO-VERIFY]` AX-4 |

### 1.2 Mechanical, Thermal, and Regulatory Requirements (Dual Units)

| Parameter | Metric Value | Imperial Value | Source / Tag |
| :--- | :--- | :--- | :--- |
| Form factor | PCIe CEM 5.1 FHFL Dual-Slot sandwich | Pitch `1600.0 mil` (`40.64 mm`) | `docs/toruscore_a4_spec.md` Sec. 7 |
| `PCB-A` outline & thickness | `312.00 x 111.15 mm`, **`1.57 +/- 0.13 mm`** over edge fingers (`1.560 mm` Cu-to-Cu / `1.600 mm` over mask) | `12283.5 x 4376.0 mil`, **`61.8 +/- 5.1 mil`** | `pcb-dfm-ipc` G1-F1; `pcb-highspeed` HS-06 |
| `PCB-B` outline & thickness | `245.00 x 99.00 mm`, `1.60 +/- 0.13 mm` (origin at `X_global = 63.00 mm`, `Y_global = 11.00 mm`, cutout `Z_B4_KO` clears `12V-2x6`) | `9645.7 x 3897.6 mil`, `63.0 +/- 5.1 mil` | `pcb-architect` ARCH-G3-04; `pcb-dfm-ipc` |
| Primary-side Z-height | **`33.38 mm` nominal** (`<= 34.79 mm` CEM limit, **`1.41 mm` margin**): `1.60` `PCB-A` + `5.29` `M0/M1` to SoC + **`17.80` central heatsink** + `5.29` `M2/M3` to SoC + `1.60` `PCB-B` + **`1.80` `PCB-B` backplate** | **`1314.2 mil` nom** (`<= 1369.7 mil`, `55.5 mil` margin) | `pcb-architect` ARCH-G3-01 |
| Secondary-side Z-height (`PCB-A`) | `<= 2.50 mm` (backplate + Kapton/Formex liner + countersunk fasteners; CEM limit `2.67 mm`); under-BGA MLCCs strictly `0402/0201` (`<= 0.55 mm`) | `<= 98.4 mil` (`<= 105.1 mil` limit; MLCC `<= 21.7 mil`) | `pcb-si-pi` SI-G3-01; `pcb-architect` |
| SOM inductor pocket depth | **`>= 3.80 mm`** in both coldplates (with `0.10..0.15 mm` Kapton/Nomex liner) over `2.84 mm` step (`8.13 - 5.29 mm`) -> **`0.96 mm` nominal clearance** (retains `10.20 mm` inner channel between opposing pockets) | **`>= 149.6 mil`** (`37.8 mil` clearance over `111.8 mil` step) | `pcb-power` G3-F1 |
| Flatness (bow & twist) | `<= 0.50%` global; `<= 0.10 mm` local under `78.00 x 78.00 mm` LPCAMM2 compression footprint | `<= 3.94 mil` local under `3070.9 x 3070.9 mil` | `pcb-dfm-ipc` G1-F4 |
| Thermal budget (`TorusCore-A4`) | `235 W` cont (`247 W` w/ M.2 aux), `T_TTPmax <= 80 C` (throttling at `T_j = 100 C`), **longitudinal vapor chamber** + `96 mm` wide skived copper fins (**`R_th,sa <= 0.115 C/W`** @ `T_amb = 45 C`, `25..30 CFM`, `20..30 mmH2O`) -> `T_TTP ~ 72.1 C`; dedicated `20..25 mm` tall heatsink on `PM40028` (**`R_th,sa <= 1.2 C/W`**); thermal gap pad on 4x 20 A bucks (**`R_th,JA,eff <= 12 C/W`**, `T_j <= 96 C`); max operating altitude `2000 m` (+25% airflow derating) | Fins `3779.5 mil` wide; Switchtec HS `787..984 mil` tall | `pcb-power` G3-F2, G3-F3, G3-F4, G3-F6 |
| Surface finish | Body: **ENIG** (`Ni 3..6 um`, `Au 0.05..0.10 um`, IPC-4552B; verify thick-Au need for LPCAMM2 under `AX-5`). `PCB-A` edge fingers: **selective hard electrolytic gold** (`Au >= 0.76 um / 30 uin` over `Ni 2.54..3.81 um / 100..150 uin`) + `20 deg +/- 5 deg` double chamfer | `118..236 uin` Ni / `2..4 uin` Au body; `30 uin` Au fingers | `pcb-dfm-ipc` `[MODEL][TO-VERIFY]` |
| Solder mask / Silkscreen | **Green LPI** (`0.102 mm` web, `0.051 mm` min dam; rev-1 debug visibility); white silk (`>= 0.15 mm` stroke, `>= 1.00..1.27 mm` height) | `4.0 mil` web, `2.0 mil` min dam; `5.9 mil` stroke, `39..50 mil` height | `pcb-dfm-ipc`; `pcb-architect` |
| Safety / Environment | IEC 62368-1 ES1 / PS3 (`> 100 W` -> **UL 94V-0** laminate and insulator mandatory); Pollution Degree 2; RoHS 3 / REACH; `0..45 C` server / `0..35 C` workstation, `-20..70 C` storage, `10..85% RH` non-condensing | N/A | `pcb-dfm-ipc` G1-F3; `pcb-architect` |

### 1.3 Written "It Works" Criteria

1. **Stage 1 (`PCB-A` Standalone Bring-Up, 2x A256S `M0, M1`):** All power rails within `+/-3%` DC and `< 50 mVpp` ripple under `0..15 A` step load; eFuse inrush controlled; `< 0.1 V` backfeed on unpowered SOM `VDDIO_*` pins; `12V-2x6` cable-sense inhibits startup on `< 300 W` cables. Gigabyte Z370P D3 (`PCIEX4_1`, PCIe 3.0 x4) and Gen 4 host enumerate `PM40028`, `M0`, `M1` with zero AER errors and passing ChipLink eye. `M0 <-> M1` AXLink 1.0 trains at 32 GT/s x4 error-free for 24 h. 128 GB SOM boots from `PHY3` M.2 2230 NVMe (or confirmed G0 fallback).
2. **Stage 2 (`TorusCore-A4` Sandwich, 4x A256S `M0..M3` + `TorusLoop-A4`):** 4-node Ring (`M0-M1-M3-M2-M0`) trains at 32 GT/s x4 across `J_INT2` and `TorusLoop-A4` with zero downgrades; all 4 SOMs enumerate via Switchtec (`J_INT1`). Continuous 24 h `235 W` soak holds `T_TTP <= 80 C` (`T_j < 100 C`) and `PM40028` within datasheet `T_Jmax`. Achieves `>= 85%` of analytical LLM decode/prefill targets.
3. **Stage 3 (`TorusCore-A8` Dual Card, 8x A256S + `TorusBridge-A8`, 1 TB):** Two Dual-Slot cards mount at `40.64 mm (1600.0 mil)` pitch without interference; 1 TB model runs continuously via 8-node AXLink Ring (`TP=8`) or guaranteed fallback (`2x TP=4 + PP=2`).

### 1.4 System Block Diagram (ASCII)

```text
[HOST PCIe x16 SLOT] (Gen 3 x4 .. Gen 4 x8/x16; +12V_SLOT <= 66W; +3V3_AUX; Host 100MHz CC)
  |  |
  |  +-- (ISOLATED +12V_SLOT -> 4A eFuse & +3V3_AUX) -----------+
  v                                                             v
+-----------------------------------+  QSPI (50R SE)   +-----------------------------------+
| MICROCHIP SWITCHTEC PFX Gen 4     |<---->[QSPI NOR]  | PCB-A CONTROL, CLOCK & USB-C I/O  |
| PM40028B1-F3EI (28L, x8 up) /     |  TWI/UART/JTAG   | - Switchtec VRMs (+12V_SLOT)      |
| PM40036B1-F3EI (36L, x16 up)      |<---->[ChipLink]  | - U_MCU (STM32G0 / RP2040)        |
| 753-BBGA (29x29mm) + 25mm HS      |                  | - Bracket USB-C + ESD <=1pF + CMC |
+-----------------------------------+                  | - USB 2.0 4:1 Mux + UART 4:1 Mux  |
  |       |        |          \                        | - U_CLK_A (1:12 85R LP-HCSL)      |
  |Gen4x4 |Gen4x4  |Gen4x4     \ Gen4 x8 (2x x4)       | - Local <=80fs 100MHz XO (AXLink) |
  |       |        v            \ + AC-coupled REFCLK  +-----------------------------------+
  |       |  [M.2 2280 Aux]      +----------> [J_INT1: MCIO 8i (X=65..95mm, PCB-A)]
  |       |  (Optional NVMe)                        || ~70mm Twinax 85R (2 mates)
  v       v                                         vv
+------------------+  AXLink 32GT/s  +------------------+   [J_INT1_B: MCIO 8i (PCB-B)]
| M0: A256S SOM    |<====(PHY1)=====>| M1: A256S SOM    |      |       |       |
| (PCB-A, LPCAMM2) | 85R, L10/L3     | (PCB-A, LPCAMM2) |      |Gen4x4 |Gen4x4 |100MHz
| PHY0: Gen4 x4    | <=45mm, 220nF   | PHY0: Gen4 x4    |      |       |       v
| PHY3->M.2 2230   |                 | PHY3->M.2 2230   |      |       |  [U_CLK_B 1:12]
+------------------+                 +------------------+      v       v  (85R LP-HCSL)
   ^          |                         ^          |     +------------------+  AXLink 32GT/s  +------------------+
   |5V 20A    |PHY2 (<=25mm)            |5V 20A    |PHY2 | M2: A256S SOM    |<====(PHY1)=====>| M3: A256S SOM    |
[PoL_M0]   [J_INT2: MCIO 4i]         [PoL_M1]  [J_BRG_A] | (PCB-B, LPCAMM2) | 85R, L8/L3      | (PCB-B, LPCAMM2) |
   ^          || ~70mm 32GT/s           ^      (MCIO 4i) | PHY0: Gen4 x4    | <=45mm, 220nF   | PHY0: Gen4 x4    |
   |          vv                        |          ||    | PHY3->M.2 2230   |                 | PHY3->M.2 2230   |
   |       [J_INT2_B: MCIO 4i] ---------+----------+     +------------------+                 +------------------+
   |       (Top above M2, <=25mm)       |          ||       ^          ^                         ^          |
   |                                    |          ||       |5V 20A    |PHY2 (<=25mm)            |5V 20A    |PHY2
   +-- [+12V_AUX: 12V-2x6 300W] --------+          ||    [PoL_M2]   [J_INT2_B]                [PoL_M3]  [J_BRG_B]
       SENSE0/1 -> U_MCU (10k PU)                  ||       ^                                    ^      (MCIO 4i)
       TVS 15V + Damped Bulk                       ||       +------ [J_PWR_INT_B: 6-pin 25A] ----+          ||
       +-> eFuse_A (>=25A) -> M0, M1, 3.3V Buck    ||                         ^                             ||
       +-> eFuse_B (>=25A, 50ms stagger) -> J_PWR_INT -> PCB-B (+ 3.3V Buck)  |                             ||
                                                   ++===[ TorusLoop-A4 (~50mm TX/RX Cross) -> 4-Node Ring ]==++
                                                   ++===[ TorusBridge-A8 (2x ~70mm Cables) -> 8-Node 1TB ]===++
```

### 1.5 EMC Control Plan - Part I (Standards, Margins, Threat Matrix)

Target **Class B** composite limits (covers both residential ATX workstations like Z370P D3 and 4U servers):

| Domain | Standard | Band | Class B Limit | Target Margin |
| :--- | :--- | :--- | :--- | :--- |
| Conducted Emissions (Host AC via PSU) | FCC 15.107 / EN 55032 Class B | `0.15..30 MHz` | `66..56` / `56` / `60 dBuV` QP (`56..46` / `46` / `50` AVG) | `>= 6 dB` |
| Radiated Emissions (< 1 GHz) | FCC 15.109 / EN 55032 Class B | `30..1000 MHz` | `29.5 dBuV/m` (`30..230`), `35.5 dBuV/m` (`230..1000`) QP @ 10 m | `>= 6 dB` |
| Radiated Emissions (> 1 GHz) | EN 55032 (`<= 6 GHz`) / FCC 15.33 (`<= 40 GHz`) | `1..3 / 3..40 GHz` | `50 / 54 dBuV/m` AVG, `70 / 74 dBuV/m` PK @ 3 m | `>= 6 dB` |
| External Cable CM Current | Derived Class B (1 m cable @ 50 MHz) | `30..250 MHz` | `<= 5.06 uA` (`14 dBuA`) | `>= 6 dB` (`<= 2.5 uA`) |
| ESD Immunity | EN 55035 / IEC 61000-4-2 | `0.8 ns` edge | `+/-4 kV` contact (`15 A`), `+/-8 kV` air (`30 A`), Crit. B | `+/-5 kV / +/-10 kV` precomp |
| RF / EFT / Surge Immunity | IEC 61000-4-3 / -4-6 / -4-4 / -4-5 | `150 kHz..6 GHz` | `3 V/m` & `3 Vrms` (Crit. A); EFT `+/-1 kV` AC / `+/-0.5 kV` sig; Surge `+/-2/1 kV` (Crit. B) | Representative chassis test |

**Test Configurations:** (1) Single `TorusCore-A4` + `TorusLoop-A4` + `1 m` USB-C cable in ATX workstation (blower); (2) Dual `TorusCore-A8` + `2x TorusBridge-A8` (`40.64 mm` pitch) in 4U server chassis (passive) and ATX workstation under full `235 W/card` All-Reduce + DMA load.

**Primary Emission Sources:** (a) 32 GT/s AXLink 1.0 (`16 GHz` Nyquist, `~12..15 ps` edge); (b) 16 GT/s PCIe Gen 4 (`8 GHz` Nyquist); (c) 100 MHz Gen 5 LP-HCSL clock tree harmonics; (d) 4x 20 A + 2x 6 A buck SW nodes (`dv/dt ~ 2..5 V/ns`, `600 kHz`); (e) capacitive coupling from `AX8860P` (`1.65 GHz`) / LPDDR5X (`8533 Mbps`) into shared heatsink and backplates.

### 1.6 EMC Control Plan - Part II (Grounding, Bonding, I/O, Shielding)

1. **Unified Solid `0V/GND` Plane:** Single unbroken `GND` reference on both `PCB-A` and `PCB-B`. Zero `GND` splits under any fast signal, clock, connector, or between `+12V_SLOT` and `+12V_AUX` (isolate only the `+12V` copper islands).
2. **Bracket `CHASSIS_GND` Bond (`X = 0..15 mm` / `0..591 mil`):** Bond unpainted nickel/tin-plated PCIe bracket to `CHASSIS_GND` at both mounting ears; bond `CHASSIS_GND` to `PCB-A` unified `0V` at **one concentrated low-Z I/O cluster** (`L/W <= 3:1`, `>= 4` parallel points beside USB-C, with `0 Ohm` default / `4x 10 nF 1 kV` DNP tuning pads). No random multipoint chassis bonds at the card tail (`X = 312 mm`).
3. **Anti-Top-Hat Multipoint `0V` Bonding (Heatsink & Backplates):** Bond shared central heatsink and **both Kapton-insulated backplates** to `PCB-A`/`PCB-B` `0V` via **6 to 8 distributed nickel-plated conductive screw bosses** (`>= 6.0 mm / 236 mil` dia, cutting windows in Kapton/Formex liner at boss pads stitched with `>= 6` vias each). Add EMI spring contacts around `PM40028` heatsink perimeter (`<= 15 mm` target spacing).
4. **Bracket USB-C ESD & CM Filter:** Flow-through ultra-low-C TVS (`<= 0.5..1.0 pF`, `>= +/-15 kV` air / `+/-8 kV` contact, e.g. `TPD4E05U06`) `<= 3.0 mm (118 mil)` from receptacle with zero stub + `90 Ohm` USB 2.0 CM choke (`Z_CM >= 90..120 Ohm @ 100 MHz`) downstream within `<= 10 mm` + `VBUS` ferrite/TVS/`100 pF||1 nF` + `360-deg` conductive EMI gasket to bracket (`Z_T <= 5 mOhm`).
5. **MCIO 8i/4i Shield Termination:** Continuous `360-deg` unmasked `L1 GND` land soldered to every MCIO shell/hold-down tab (`<= 1.0 mm / 39.4 mil` via pitch, `L_mount < 0.5 nH`); PCIe 5.0/6.0 certified twinax cables with `360-deg` metallic backshells at both ends (zero pigtails); unbroken anti-pad copper webs across pin rows.
6. **Reconciled `20H` & Perimeter Fence:** Do **NOT** pull back `PWR` planes by `20H` (keeps interplane C; standard `0.508 mm / 20 mil` edge pullback). Apply `20H` (`>= 2.0 mm / 79 mil`) as a fast-signal-to-edge keep-out. Perimeter GND fence: staggered dual-row vias at `2.0..2.5 mm (79..98 mil)` inline pitch (`1.0..1.25 mm` effective staggered pitch) plus `<= 5.0 mm (197 mil)` open-field GND stitching grid. **Zero ferrite beads on any multi-Gbit/s SerDes or `VSYS_5V0` rail.**

### 1.7 Risk Register (Summary)

| ID | Risk | L / I | Mitigation / Plan B |
| :--- | :--- | :---: | :--- |
| **R-01** | AXLink 1.0 SDK capped at 4 nodes/domain (`AX-1`) | Poss / High | Built-in Plan B: 2x `TP=4` AXLink rings + `PP=2` via Switchtec PCIe (`< 30 us/tok` even on PCIe 3.0 x4). |
| **R-02** | `PHY0` EP x4 conflicts with `PHY1` AXLink x4 (`AX-2`) | Poss / Crit | Blocking G0 item; verify on 2x A256S devkits at G1 before schematic freeze. Plan B: `PHY3` host + 3D Cube `Q_3` (if `AXCL` supports). |
| **R-03** | 128 GB SOM cannot boot from `PHY3` NVMe (`AX-3`) | Poss / High | Blocking G0 item; fallback QSPI NOR + PCIe/network boot or 64 GB eMMC SOMs for rev-1 bring-up. |
| **R-04** | Dual-Slot Z overrun / inductor clash | Closed in Spec | `17.80 mm` heatsink + `1.80 mm` backplate (`1.41 mm` margin); `3.80 mm` pockets (`0.96 mm` clearance). |
| **R-05** | 32 GT/s channel closure (`J_INT2` 240 mm) | Closed in Spec | Relocated `J_INT2`/`J_INT2_B` above `M0`/`M2` (`<= 25 mm/board`); Megtron 6 HVLP; `SDD21 = -17.5 dB` (`+10.5 dB` margin). |
| **R-06** | `PM40028` (~32 wk) / LPCAMM2 socket lead time (`AX-5`, `MC-5`) | Likely / High | Order 5-10 Switchtec + 20 LPCAMM2 sockets right after G0; `PM40036` drop-in backup. |
| **R-07** | Switchtec NDA power rails/sequencing (`MC-1`, `MC-2`) | Poss / High | Close before schematic freeze; reserve `+8.0 mm` right-shift margin for `M0/M1`. |
| **R-08** | SOM `VDDIO_*` backfeed corrupting `BOOTMODE` | Poss / High | Strict `VDDIO_*` (`P26..P29`) pull-up rule + DNP 0-Ohm isolation jumpers on rev-1. |
| **R-09** | LPCAMM2 warpage / BGA solder joint faults | Poss / High | `<= 0.50%` bow/twist, VIPPO Type VII, rigid backplates, automated SMT + 100% X-ray, rev-1 bring-up with 32 GB SOMs. |

---

## 2. Net Classes and Constraints (All 13 Classes)

| Class ID | Example Nets | Z0 / Zdiff & Tol | I_max | Min Width / Intra-Space (mm / mil) | Inter-Class Space (mm / mil) | Skew / Stub Limit | Layers & Return |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `NC_GND` | Unified `GND` | Solid low-Z | `<= 30 A` ret | Positive solid planes (`1 oz / 35 um` or `1/2 oz` ref) | `0.508 mm` (`20.0 mil`) edge | Zero splits under HS/CLK | Dedicated GND layers |
| `NC_AXLINK_32G` | `M0..M3 PHY1/PHY2` (32 pairs/card) | `85 Ohm +/-7%` diff | `< 20 mA` | `0.127 / 0.178 mm` (`5.0 / 7.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.635 mm` (`25.0 mil`) `>= 5.3H`; `>= 0.762 mm` (`30 mil`) to CLK/SW | `<= 0.10 mm` (`3.94 mil`); stub `<= 0.254 mm` (`10.0 mil`) | **TX on `L10` (`PCB-A`) / `L8` (`PCB-B`) stubless; RX on `L3` backdrilled.** No microstrip `> 3..5 mm`. Paired GND vias `<= 0.80 mm` (`31.5 mil`). |
| `NC_PCIE_G4_16G` | Edge x16 <-> Switchtec <-> `PHY0` & M.2 2280 | `85 Ohm +/-7%` diff | `< 20 mA` | `0.120..0.127 / 0.165..0.178 mm` (`4.7..5.0 / 6.5..7.0 mil`) | `>= 0.508 mm` (`20.0 mil`) `>= 4H`; `>= 0.762 mm` to CLK/SW | `<= 0.15 mm` (`5.91 mil`); stub `<= 0.254 mm` (`10.0 mil`) | Inner stripline `L3, L5, L8` (`PCB-A`) / `L3` (`PCB-B`), GND ref only, GND vias `<= 1.0 mm` (`39.4 mil`). |
| `NC_PCIE_G3_8G` | `M0..M3 PHY3` <-> M.2 2230 NVMe | `85 Ohm +/-7%` diff | `< 20 mA` | `0.120..0.127 / 0.165..0.178 mm` (`4.7..5.0 / 6.5..7.0 mil`) | `>= 0.400 mm` (`15.7 mil`) | `<= 0.15 mm` (`5.91 mil`); stub `<= 0.40 mm` (`15.7 mil`) | Inner stripline, GND ref, `220 nF 0201` TX AC-cap. |
| `NC_CLK_100M_HCSL` | Host CC, local XO, `U_CLK_A` (11p), `U_CLK_B` (8p) | **`85 Ohm +/-7%` diff locked** (`100 Ohm` only if `AX8860P` mandates) | `< 20 mA` | `0.127 / 0.178 mm` (`5.0 / 7.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.762 mm` (`30.0 mil`) to HS/SW; `>= 0.508 mm` (`20 mil`) inter-CLK | `<= 0.05..0.10 mm` (`2..4 mil`) intra; flight skew `<= 3.5 ns` vs `12 ns` CC | Buried stripline `L3` (shielded GND-SIG-GND), 1:1 point-to-point, zero stubs. |
| `NC_USB2_90D` | USB-C <-> 4:1 Mux <-> `M0..M3 USB_DP/DM` | **`90 Ohm +/-10%` diff** | `< 20 mA` | `0.102 / 0.152 mm` (`4.0 / 6.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.380 mm` (`15.0 mil`) | `<= 0.15 mm` (`5.91 mil`); zero mux stubs | Over solid GND; TVS `<= 3.0 mm` from port + `90 Ohm` CMC. |
| `NC_QSPI_50SE` | Switchtec <-> QSPI NOR Flash | **`50 Ohm +/-10%` SE** | `< 25 mA` | `0.127 / 0.254 mm` (`5.0 / 10.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.380 mm` (`15.0 mil`) (`>= 2w..3w`) | Total `<= 30.0 mm` (`1181 mil`); `22..33 Ohm` series | Inner/outer over solid GND. |
| `NC_SW_NODE` | 4x 20 A + 2x 6 A + Switchtec buck `SW`/`BOOT` | Min C & L (`16..30 V` peak) | `20.0 A` peak | Short `L1`-only copper (`<= 25..40 mm^2`) | `>= 0.254 mm` (`10.0 mil`) bare A6; `>= 15.0 mm` (`591 mil`) to MCIO | Hot loop `<= 1.5..5.0 mm` (`<= 2.0 nH`) | `L1` only; zero vias; unbroken `L2 GND1` beneath; zero HS/CLK in vertical shadow. |
| `NC_PWR_5V_SOM` | `+5V0_M0..M3` -> 82-pin `VSYS_5V0` | PDN `Z_target = 3.33 mOhm` | `10 A` cont / `15 A` pk / `20 A` rated | `>= 25..31 mm` (`984..1220 mil`) local pour (`2 oz` inner + `1 oz` top) | `>= 0.254 mm` (`10.0 mil`) on `2 oz` | Center-fed, `< 10.0 mm` (`394 mil`) from inductor; drop `<= 13.5 mV` (`0.27%`) | `L6` (`PCB-A`) / `L5` (`PCB-B`) + `L1` pour, `>= 20` power vias. |
| `NC_PWR_12V_AUX` | `12V-2x6` -> `>= 25 A` eFuses -> PoLs + `J_PWR_INT` | N/A | `20.6 A` cont / `31.0 A` pk (`PCB-A`); `10.5 / 15.5 A` (`PCB-B`) | **`>= 4 oz` effective parallel Cu (`L1 + L12 + inner`)** from `12V-2x6` to eFuses; `>= 15..20 mm` strip after | **`>= 0.508 mm` (`20.0 mil`) to `NC_PWR_12V_SLOT`** | `>= 20` power vias at `12V-2x6`; `12V` drop `<= 47.1 mV` | `L7` (`PCB-A`) / `L6` (`PCB-B`) + outer pours. |
| `NC_PWR_12V_SLOT` | Edge finger `+12V_SLOT` -> `4 A` eFuse -> Switchtec VRMs | N/A | `1.8 A` cont / `2.3 A` pk | `>= 1.50 mm` (`59.1 mil`) | **`>= 0.508 mm` (`20.0 mil`) to `NC_PWR_12V_AUX`** | Never tied to `+12V_AUX` | Dedicated island on `L7` (`PCB-A`). |
| `NC_PWR_LOW_V` | `+3V3_STBY`, `+3V3_NVME`, Switchtec rails (`MC-2`), `VDDIO_*` | Per `MC-2` | `0.05..10 A` | `>= 0.508 mm` (`20.0 mil`) or local plane | `>= 0.254 mm` (`10.0 mil`) | `VDDIO_*` pulls/level-shifters only | Local pours / inner planes. |
| `NC_CTRL_DEFAULT` | I2C, UART, `SYS_RSTN`, `BOOTMODE*`, `PRSNT_N`, Fan PWM, LEDs | Uncontrolled | `< 0.1 A` | `0.150 / 0.150 mm` (`5.9 / 5.9 mil`) | `>= 0.254 mm` (`10.0 mil`) | Continuous GND ref | Non-HS signal layers; avoid SW shadow. |

**Mandatory `220 nF 0201` TX AC-Coupling Rule:** Place discrete `0201` `220 nF` X5R/X7R low-ESL caps side-by-side on `L1` (`<= 5.0 mm` from TX pins, never duplicated on RX). Cut a unified rectangular void in `L2 (GND1)` beneath both pads (`~0.85 x 0.85 mm / 33.5 x 33.5 mil`, tune in 3D EM to `SDD11 < -20 dB @ 24 GHz`), referencing `L4 (GND2)`. Enforce a routing keep-out on `L3` directly beneath every `L2` void (`+0.25 mm / 10 mil` halo).

---

## 3. Stack-Up, Materials, Loss Budgets, Backdrill Matrix, and PDN

### 3.1 Laminate & Copper Foil Lock
- **Primary Baseline:** **Panasonic Megtron 6 (`R-5775` core / `R-5670` prepreg)**, `Dk = 3.35..3.40 @ 10..16 GHz`, `Df = 0.0020..0.0025 @ 10 GHz` (`0.0030 @ 16 GHz`), `Tg = 185 C` DSC / `210 C` DMA, moisture `~0.10%`, **UL 94V-0** `[MODEL][TO-VERIFY with fab]`.
- **Qualified Alternates (never mix vendors in one board):** `ITEQ IT-988G`, `TUC TU-883` / `TU-933+`, `Isola Tachyon 100G` (`ITEQ IT-968` borderline at `Df ~ 0.0038..0.0045`). **REJECTED:** `TUC TU-872SLK` (`Df ~ 0.006..0.008`, fails `<= 0.004` spec).
- **Copper Roughness:** **HVLP (`Rz <= 1.5..2.0 um`, `h_rms <= 0.45 um`)** mandatory on all high-speed layers (`0.5 oz / 18 um`) and adjacent GND planes (`1.0 oz / 35 um`), smooth side toward dielectric reference.
- **Glass-Weave Mitigation:** Spread-glass **`1067`, `1078`, `3313` ONLY** (ban `1080`, `106`, `7628` on HS openings); route 32 GT/s pairs `> 25 mm` at **10..11.3 deg** angle (or symmetric zig-zag).

### 3.2 `PCB-A` Locked Symmetric 12-Layer Stack-Up (`1.560 mm / 61.4 mil` Edge Finger, `1.600 mm / 63.0 mil` Over Mask)

| Layer | Type / Function | Cu Weight / Glass | Thick mm (mil) | Dk @ 10..16 GHz | `85 Ohm +/-7%` W/S mm (mil) `[MODEL][TO-VERIFY]` |
| :---: | :--- | :--- | :---: | :---: | :--- |
| Mask | Top LPI Green (absent on fingers) | Taiyo PSR-4000 | `0.020 (0.79)` | `~3.6` | - |
| **L1** | Comp / `<= 3..5 mm` escape / `12V`/`5V` pours | `1 oz` (`35 um`) plated (HVLP base) | `0.035 (1.38)` | - | Escape only: `0.130 / 0.152 (5.1 / 6.0)` |
| D1 | Prepreg (R-5670) | `1x 1078` spread | `0.070 (2.76)` | `3.35` | - |
| **L2** | **`GND1` (Solid)**; void under 0201 AC caps & edge fingers | `1 oz` (`35 um`) HVLP | `0.035 (1.38)` | - | Ref for L1, L3 |
| D2 | Core 1 (R-5775) | `2x 1067` spread | `0.114 (4.49)` | `3.40` | L3 paired w/ L2 on same core |
| **L3** | **Dual-GND Stripline: AXLink RX (BD) + PCIe G4 + REFCLK** | `0.5 oz` (`18 um`) HVLP | `0.018 (0.71)` | - | `0.127 / 0.178 (5.0 / 7.0)` |
| D3 | Prepreg (R-5670) | `2x 1067` spread | `0.120 (4.72)` | `3.40` | - |
| **L4** | **`GND2` (Solid)** | `1 oz` (`35 um`) HVLP | `0.035 (1.38)` | - | Ref for L3, L5 |
| D4 | Core 2 (R-5775) | `1x 3313` spread | `0.100 (3.94)` | `3.40` | L5 paired w/ L4 on same core |
| **L5** | **Stripline: PCIe Gen 4 + Gen 3 + Slow** | `0.5 oz` (`18 um`) HVLP | `0.018 (0.71)` | - | `0.120 / 0.165 (4.7 / 6.5)` |
| D5 | Prepreg (R-5670, high-resin `>= 62%` RC) | `2x 1078` spread | `0.140 (5.51)` | `3.35` | Prevents `2 oz` resin starvation *(alt `1 oz` + `0.125 mm`)* |
| **L6** | **`PWR1` (`+5V_M0`, `+5V_M1`, Switchtec rails)** | `2 oz` (`70 um`) *(`1 oz` DFM alt.)* | `0.070 (2.76)` | - | Core 3 symmetric `2/2 oz` |
| D6 | Center Core 3 (R-5775) | `2x 1067` spread | `0.080 (3.15)` | `3.40` | Isolates `+5V` / `+12V` |
| **L7** | **`PWR2` (`+12V_AUX` / isolated `+12V_SLOT`)** | `2 oz` (`70 um`) *(`1 oz` DFM alt.)* | `0.070 (2.76)` | - | `>= 0.508 mm` (`20 mil`) rail gap |
| D7 | Prepreg (R-5670, high-resin `>= 62%` RC) | `2x 1078` spread | `0.140 (5.51)` | `3.35` | Mirrors D5 |
| **L8** | **Stripline: PCIe Gen 4 (`PM40028 -> J_INT1/M0/M1`)** | `0.5 oz` (`18 um`) HVLP | `0.018 (0.71)` | - | `0.120 / 0.165 (4.7 / 6.5)` |
| D8 | Core 4 (R-5775) | `1x 3313` spread | `0.100 (3.94)` | `3.40` | Mirrors D4 |
| **L9** | **`GND3` (Solid)** | `1 oz` (`35 um`) HVLP | `0.035 (1.38)` | - | Ref for L8, L10 |
| D9 | Prepreg (R-5670) | `2x 1067` spread | `0.120 (4.72)` | `3.40` | Mirrors D3 |
| **L10** | **Dual-GND Stripline: PRIMARY 32 GT/s AXLink TX (STUBLESS)** | `0.5 oz` (`18 um`) HVLP | `0.018 (0.71)` | - | `0.127 / 0.178 (5.0 / 7.0)` |
| D10 | Core 5 (R-5775) | `2x 1067` spread | `0.114 (4.49)` | `3.40` | Natural stub to L12 `<= 0.254 mm` (`10 mil`) |
| **L11** | **`GND4` (Solid)**; void under L12 edge fingers | `1 oz` (`35 um`) HVLP | `0.035 (1.38)` | - | Ref for L10, L12 |
| D11 | Prepreg (R-5670) | `1x 1078` spread | `0.070 (2.76)` | `3.35` | Mirrors D1 |
| **L12** | Bot Edge Finger / GND Flood / `0402/0201` decap | `1 oz` (`35 um`) plated (HVLP base) | `0.035 (1.38)` | - | Escape only: `0.130 / 0.152 (5.1 / 6.0)` |
| Mask | Bot LPI Green (absent on fingers) | Taiyo PSR-4000 | `0.020 (0.79)` | `~3.6` | - |

*(Note: verify exact pressed dielectric total with fab house to hit `1.57 +/- 0.13 mm / 61.8 +/- 5.1 mil` over edge fingers; D5/D7 adjusted `+0.015 mm` for `2 oz` resin fill -> `~1.590 mm` bare Cu / `1.630 mm` masked, well inside `1.44..1.70 mm` PCIe CEM tolerance.)*

### 3.3 `PCB-B` Locked Symmetric 10-Layer Stack-Up (`1.600 +/- 0.13 mm / 63.0 +/- 5.1 mil`)

*Core copper symmetry rule (`pcb-dfm-ipc` G2-F1):* In 10L foil lamination (`4 cores + 5 prepregs`), Core 2 = `L4/L5` and Core 3 = `L6/L7`. **Therefore `L4, L5, L6, L7` MUST share identical copper weight** (`1 oz / 35 um` DFM-preferred paired with `L1` pours, OR `2 oz / 70 um` on all four layers with `>= 0.165 mm / 6.5 mil` high-resin prepreg on `L5-L6`). Layer order: `L1(Comp) - L2(GND1) - L3(HS1_BD: PCIe G4 + AXLink RX + REFCLK) - L4(GND2) - L5(PWR1: +5V_M2/+5V_M3) - L6(PWR2: +12V_AUX/+3V3) - L7(GND3) - L8(HS2_STUBLESS: PRIMARY 32 GT/s AXLink TX) - L9(GND4) - L10(Bot GND Flood)`. `L3` and `L8` use identical `0.127 / 0.178 mm (5.0 / 7.0 mil)` `85 Ohm` geometry as `PCB-A`.

### 3.4 Channel Loss Budgets & Via Stub / Backdrill Matrix

- **32 GT/s AXLink 1.0 (`16.0 GHz` Nyquist, Megtron 6 HVLP `0.045 dB/mm` budgeted w/ +25% margin):**
  - Intra-PCB (`M0<->M1`, `M2<->M3`, `45 mm`): `SDD21 = -13.0 dB` (`+15.0 dB` vs 28 dB C2C).
  - Inter-Plane `J_INT2` remediated (`60 mm` total PCB + `70 mm` twinax): `SDD21 = -17.5 dB` (`+10.5 dB` vs 28 dB C2C / `+18.5 dB` vs 36 dB PCIe 5). *(Old tail `J_INT2` at `240 mm` was `-25.6..-36.4 dB`, REJECTED.)*
  - Inter-Card Bridge (`60 mm` total PCB + `80 mm` twinax): `SDD21 = -17.7 dB` (`+10.3 dB` vs 28 dB C2C / `+18.3 dB` vs 36 dB PCIe 5).
- **16 GT/s PCIe Gen 4 (`8.0 GHz` Nyquist, `0.025 dB/mm` budgeted):**
  - Upstream Edge Finger -> `PM40028` (`65 mm`): `-5.1 dB` (`-2.9 dB` board-only vs `<= 8.0 dB` AIC limit).
  - Downstream Intra-A (`140 mm` to `M1`): `-9.8 dB` (`+18.2 dB` vs 28 dB).
  - Downstream `J_INT1` remediated (`X = 65..95 mm`, `155 mm` total PCB + `70 mm` twinax): `-12.5 dB` (`+15.5 dB` vs 28 dB).
- **Quarter-Wave Stub Resonance (`Dk = 3.40`, `f_res = c / (4 * L_stub * sqrt(Dk))`):**
  - `L_stub <= 0.254 mm (10.0 mil)` -> `f_res = 160.0 GHz` unloaded / **`144.0 GHz` loaded** (`~50 fF` cap).
  - **`PCB-A L10` / `PCB-B L8`:** Natural stub from `L1` through-via is **`0.219..0.254 mm (8.6..10.0 mil)` -> NO BACKDRILL REQUIRED** (safe inside `1.0 mm` BGA / LPCAMM2 pin fields!).
  - **`PCB-A L3/L5/L8` / `PCB-B L3`:** Stub `0.527..1.288 mm` -> **BACKDRILL MANDATORY** from Bottom (`D_bd = D_drill + 0.203 mm / +8 mil`, keep-out `0.914 mm / 36 mil` dia, **only outside `>= 1.27 mm` dense pin grids**; stub `<= 0.254 mm`).
- **TDR & Loss Coupons:** Mandatory on panel rail for every controlled layer (`L3, L5, L8, L10` on `PCB-A`; `L3, L8` on `PCB-B`), agreed TDR rise time (`35..50 ps` validation, `125..175 ps` production), plus stepped edge stacking stripes.

### 3.5 Quantified PDN `Z_target` & Decoupling (`VSYS_5V0` per SOM)

- **`Z_target = 50 mV / 15 A = 3.33 mOhm`** (`5.00 mOhm @ 10 A` step) up to `~20 MHz` connector inductive barrier (`L_conn ~ 20..30 pH` `[MODEL][TO-VERIFY]`).
- **3-Tier Decoupling Right at 82 `VSYS_5V0` Pins (per module):**
  1. **Bulk (`DC..500 kHz`):** `3..4x 330 uF 10 V` conductive polymer (POSCAP/KO-CAP, `ESR ~ 9..12 mOhm`, `6 vias/pad`, ban wet electrolytic).
  2. **Mid-Freq (`300 kHz..5 MHz`):** `10x 47 uF 10..16 V` `0805/1206` X5R/X7R (derated `~150..200 uF` eff).
  3. **HF (`5..25 MHz`):** **`24x 1..2.2 uF 10..16 V` `0402` equal-value X7R/X5R** distributed along all 82 pins (dedicated dual vias, zero shared GND vias; ban `1/0.1/0.01 uF` triad).
- **Mandatory 3D PDN verification** (since `Z_target < 50 mOhm`) + **2x 2-port `Z(f)` test pad pairs per `5V0_Mx` rail** (`1.12 mm` capture / `0.76 mm` drill, spaced `>= 25.4 mm`).
- **`PM40028`/`PM40036` PDN:** Pending NDA `MC-2`; est. `VDD_CORE Z_target ~ 3.25 mOhm`; bulk on TOP, `0402/0201` (`<= 0.55 mm`) under-BGA on BOTTOM.

---

## 4. Floorplan, Thermal/Mechanical, Land Patterns, Bring-Up & KiCad DRC Rules

### 4.1 `PCB-A` Zone Map (`312.00 x 111.15 mm` / `12283.5 x 4376.0 mil`, Origin Bottom-Left)

| Zone | X Range (mm) | Y Range (mm) | Contents & Mandatory Arbitrated Rules |
| :--- | :--- | :--- | :--- |
| `Z_A0` | `0.00..110.00` | `0.00..12.00` | PCIe x16 hard-gold chamfered edge finger (`X = 13.7..102.7 mm`); `L2/L11` GND void beneath fingers; `0.00 mm` keep-out. |
| `Z_A1` | `0.51..25.00` | `70.00..105.00` | **Relocated Clean I/O Bracket Zone:** USB-C debug + `<= 1 pF` TVS (`<= 3.0 mm`) + `90 Ohm` CMC + `CHASSIS_GND` single-point bond + `U_MCU` + USB/UART 4:1 muxes + ChipLink header. **`>= 45 mm` from `U_CLK_A`!** |
| `Z_A2` | `28.00..63.00` | `18.00..78.00` | `PM40028/36` (`29 x 29 mm`, `X = 28..57`, `Y = 18..47`, dedicated `20..25 mm` HS) + QSPI NOR (`< 15 mm`); `U_CLK_A` (`1:12`) + `<= 80 fs` local XO at `X = 45..63`, `Y = 55..75` (stitched local GND island). |
| `Z_A2P` | `22.00..65.00` | `90.00..110.64` | Switchtec VRMs (`+12V_SLOT` via `4 A` eFuse); `>= 15 mm` from USB-C, `>= 10 mm` from `U_CLK_A`/fingers. |
| `Z_A3` | `65.00..143.00` | `12.00..90.00` | `M0` A256S LPCAMM2 644-pin (`78 x 78 mm`, connector top `Y ~ 78..90`); `0.00 mm` keep-out under bottom LPDDR5X. *(Reserve `+8 mm` right-shift margin pending `MC-2`.)* |
| `Z_A3_GAP` | `143.00..149.00` | `12.00..90.00` | `6.00 mm` gap; `M0.PHY1 <-> M1.PHY1` 32 GT/s AXLink (`L10/L3`, `<= 45 mm`) + `220 nF 0201` TX caps. |
| `Z_A4` | `149.00..227.00` | `12.00..90.00` | `M1` A256S LPCAMM2 644-pin (`78 x 78 mm`, connector top); `0.00 mm` keep-out under bottom LPDDR5X. |
| `Z_A5_INT1` | `65.00..95.00` | `92.00..110.64` | **RELOCATED `J_INT1` (MCIO 8i):** Switchtec -> `M2/M3 PHY0` + AC-coupled REFCLK (`155 mm` Gen 4 max -> `-12.5 dB`). *(Coordinate micro-placement with `PoL_M0` to keep `>= 15 mm` from SW node.)* |
| `Z_A5_P0` | `96.00..114.00` *(check w/ `AX-5`)* | `91.00..109.50` | `PoL_M0` (`20 A` buck, `< 10 mm` to `VSYS_5V0`); `>= 15.0 mm` from `J_INT2` / `J_INT1` MCIO ports (verify exact `VSYS_5V0` vs `PHY2` X-coords at `AX-5`!). |
| `Z_A5_INT2` | `115.00..143.00` | `94.00..110.64` | **RELOCATED `J_INT2` (MCIO 4i):** `M0.PHY2 <-> M2.PHY2` 32 GT/s AXLink (`<= 25 mm/board`, `-17.5 dB` total). |
| `Z_A5_P1` | `152.00..182.00` | `91.00..109.50` | `PoL_M1` (`20 A` buck, `180 deg` interleaved w/ `PoL_M0`, `< 10 mm` to `VSYS_5V0`); `>= 15.0 mm` from `J_BRIDGE_A`. |
| `Z_A5_BRG` | `198.00..226.00` | `96.00..110.64` | `J_BRIDGE_A` (MCIO 4i, `M1.PHY2` external Ring port, `<= 25 mm` trace). |
| `Z_A6_PWR` | `278.00..311.49` | `60.00..110.64` | `J_PWR_AUX` (`12V-2x6` RA), `SMDJ15A` TVS, damped bulk, dual `>= 25 A` eFuses (`50 ms` stagger), `J_PWR_INT` (6-pin `>= 25 A`), `3.3 V 6 A` buck, PWM fan header. |
| `Z_A6_NVME` | `229.00..311.49` | `0.51..58.00` | 1x optional M.2 2280 NVMe (bottom strip) + 2x M.2 2230 NVMe (`M0.PHY3`, `M1.PHY3`). |

### 4.2 `PCB-B` Zone Map (`245.00 x 99.00 mm` / `9645.7 x 3897.6 mil`, Aligned at `X_global = 63.00`, `Y_global = 11.00 mm`)

| Zone | X_B Range (mm) | Y_B Range (mm) | Contents & Mandatory Arbitrated Rules |
| :--- | :--- | :--- | :--- |
| `Z_B1` | `2.00..80.00` | `1.00..79.00` | `M2` A256S LPCAMM2 644-pin (`>= 1.50 mm` left edge keep-out restored), mirrored vs `M0`. |
| `Z_B1_GAP` | `80.00..86.00` | `1.00..79.00` | `6.00 mm` gap; `M2.PHY1 <-> M3.PHY1` 32 GT/s AXLink (`L8/L3`, `<= 45 mm`). |
| `Z_B2` | `86.00..164.00` | `1.00..79.00` | `M3` A256S LPCAMM2 644-pin, mirrored vs `M1`. |
| `Z_B3_INT1` | `2.00..32.00` | `80.00..98.49` | **RELOCATED `J_INT1_B` (MCIO 8i):** mates to `PCB-A J_INT1` (Gen 4 x8 + AC-coupled REFCLK). |
| `Z_B3_P2` | `33.00..51.00` *(check w/ `AX-5`)* | `80.00..98.00` | `PoL_M2` (`20 A` buck, `< 10 mm` to `VSYS_5V0`); `>= 15.0 mm` from `J_INT2_B` SW node. |
| `Z_B3_INT2` | `52.00..80.00` | `81.00..98.49` | **RELOCATED `J_INT2_B` (MCIO 4i):** staggered `10 mm` from `J_INT2` for smooth `70 mm` twinax loop. |
| `Z_B3_P3` | `89.00..119.00` | `80.00..98.00` | `PoL_M3` (`20 A` buck, `180 deg` interleaved w/ `PoL_M2`). |
| `Z_B3_BRG` | `135.00..163.00` | `83.00..98.49` | `J_BRIDGE_B` (MCIO 4i, `M3.PHY2` external Ring port, `<= 25 mm`). |
| `Z_B4_CLK` | `166.00..210.00` | `56.00..98.00` | `U_CLK_B` (**`1:12` `85 Ohm` LP-HCSL** for BOM reuse + spares, damped LC VDD filter). |
| `Z_B4_NVME` | `166.00..212.00` | `1.50..34.00` | 2x M.2 2230 NVMe (`M2.PHY3`, `M3.PHY3`). |
| `Z_B4_PWR` | `214.00..244.00` | `1.50..46.00` | `J_PWR_INT_B` (6-pin `>= 25 A`), `3.3 V 6 A` buck (`M2/M3` NVMe + `U_CLK_B`), LEDs, test points. |
| `Z_B4_KO` | `212.00..245.00` | `48.00..99.00` | **Mandatory physical corner cutout** clearing `PCB-A` `J_PWR_AUX` (`12V-2x6` plug). |

### 4.3 Critical Land Patterns, Stencil, VIPPO & Exportable KiCad DRC Rules

- **Stencil:** **`0.100 mm (3.94 mil)` laser-cut nano-coated stainless** mandatory for `0201` AC-coupling caps (`AR = 0.774 >= 0.66`; `0.125 mm` fails at `0.619`). QFN exposed pads: `50%..70%` cross-hatch paste coverage, `0.30 mm` IPC-4761 Type VII VIPPO thermal vias (`>= 20/buck`), zero thermal vias on `SW`, X-ray voiding `<= 25%` target (`<= 50%` max).
- **LPCAMM2 644-pin:** **ZERO solder paste**; **IPC-4761 Type VII VIPPO mandatory** for any via inside a compression pad (`<= 0.025 mm` dimple); ENIG (verify thick-Au under `AX-5`); precision datum NPTH; 5x screw/standoff Cu keep-out `>= 0.508 mm`.
- **12V-2x6 THT pins:** Heavy 4-spoke thermal reliefs (`0.45..0.50 mm` spokes) on `2 oz` inner planes for `>= 75%` barrel fill.
- **Exported KiCad `.kicad_dru` baseline:** `min_track = 0.102 mm (4.0 mil)` (`0.090 mm / 3.54 mil` inside BGA escape room), `min_clearance = 0.102 mm` (`0.254 mm / 10 mil` on `2 oz` planes and `SW/BOOT` bare leads; **`0.508 mm / 20 mil` `+12V_AUX` vs `+12V_SLOT`**), `VIA_HS = 0.200/0.460/0.660 mm`, `VIA_PWR = 0.300/0.610/0.810 mm`, `min_annular = 0.125 mm (4.92 mil)`, `min_hole_clearance = 0.203 mm (8.0 mil)`, `min_hole_to_hole = 0.200 mm (7.87 mil)`, `min_copper_edge = 0.508 mm (20 mil)` (exempt PCIe fingers), `min_hole_to_edge = 0.300 mm (11.8 mil)`, `solder_mask_min_width = 0.102 mm (4.0 mil)` (`0.051 mm` hard floor), `backdrill keep-out = 0.457 mm` radial.

### 4.4 Placement/Routing Order & Staged Bring-Up
- **Placement order:** (1) Fixed mechanical/edge/LPCAMM2/MCIO/`12V-2x6`/M.2 -> (2) USB-C ESD + eFuses + TVS -> (3) Switchtec + clock buffers/XO -> (4) 4x 20 A + 2x 6 A PoLs & hot loops -> (5) `220 nF 0201` TX caps + decoupling -> (6) MCU, muxes, QSPI, `VDDIO_*` straps, LEDs, test points -> (7) 3D STEP clash check.
- **Routing order:** Foundation (`NC_GND`, PWR planes) -> `NC_AXLINK_32G` -> `NC_PCIE_G4_16G` -> `NC_PCIE_G3_8G` -> `NC_CLK_100M_HCSL` -> `NC_USB2_90D` / `NC_QSPI_50SE` -> `NC_SW_NODE` + Kelvin sense -> `NC_CTRL_DEFAULT` -> repour GND + DRC.
- **Bring-Up Stages:** (0) Bare DMM/X-ray/isolation (`> 10 MOhm` `+12V_AUX` vs `+12V_SLOT`) -> (1) `PCB-A` unpopulated bench power (`0->15 A` step, `< 0.1 V` `VDDIO_*` backfeed check, ChipLink TWI/UART) -> (2) `PCB-A` standalone 2x 32 GB SOM (`M0+M1`, Z370P D3 + Gen 4 host, 24 h AXLink) -> (3) `PCB-B` bench power -> (4) `TorusCore-A4` sandwich + 24 h `235 W` thermal soak (`T_TTP <= 80 C`) -> (5) `TorusCore-A8` 1 TB dual-card stress.

---

## 5. Gate Status (Arbitrated by `pcb-pm`)

| Gate | Specialist Verdicts | `pcb-pm` Status | Blockers to Formal Sign-Off |
| :---: | :--- | :---: | :--- |
| **G1** | `architect=FAIL`, `dfm-ipc=FAIL`, `power=VETO(P1/P4)`, `emc=FAIL` | **BLOCKED (remediated in spec)** | Technical gaps resolved in `DESIGN_SPEC.md` (`D-03..D-05`); formal sign-off awaits `AX-1..AX-5`, `MC-1..MC-5`, fab selection, preliminary peer review. |
| **G2** | `si-pi=VETO(P4)`, `emc=VETO(P3)`, `dfm-ipc=VETO(P2)`, `highspeed=VETO(P4)`, `power=FAIL` | **BLOCKED (remediated in spec)** | Symmetric 12L/10L Megtron 6 HVLP stack-ups locked (`D-06..D-08`); formal sign-off awaits written fab stack-up/resin-fill/2D field-solver confirmation & `MC-2`. |
| **G3** | `architect=FAIL`, `dfm-ipc=VETO(P2)`, `power=VETO(P4)`, `emc=VETO(P3)`, `highspeed=VETO(P4)`, `si-pi=FAIL` | **BLOCKED (remediated in spec)** | Relocated `J_INT2`/`J_INT1`, Z-height `33.38 mm`, `3.80 mm` pockets, ESD/keep-outs locked (`D-09..D-11`); formal sign-off awaits `AX-5`/`MC-1` footprints, 3D CFD, and schematic review T3. |
| **G4** | - | `PENDING` | Blocked on G1-G3 formal sign-off & Gate 0 NDA ball maps/footprints |
| **G5** | - | `PENDING` | Blocked on G4 |
| **G6** | - | `PENDING` | Blocked on G5 |

---

## 6. Decision Log (Conflict Arbitration Record)

| ID | Gate | Conflict / Topic | Priority | Decision / Resolution | Override |
| :---: | :---: | :--- | :---: | :--- | :---: |
| **D-01** | Kick-off | Domain scoping (`pcb-rf`) | Process | `pcb-rf` = N/A; `power`, `emc`, `highspeed` promoted to mandatory. | None |
| **D-02** | Kick-off | Legacy host compatibility (Z370P D3, no bifurcation) vs zero-switch cost | P4 / P5 | Mandate Microchip `PM40028B1-F3EI` (`x8` up) with pin-compatible `PM40036B1-F3EI` (`x16` up) PCB routing. | Owner directive |
| **D-03** | G1 | `12V-2x6` `SENSE0/SENSE1` hard-tied to GND vs cable-sense safety | **P1** | Treat `SENSE0/SENSE1` as MCU-read inputs (`10 kOhm` pull-up to `3.3V_STBY`); inhibit eFuses unless `>= 300 W` cable sensed. | None |
| **D-04** | G1 | `TPS25982` (15 A) & 4-pin `J_PWR_INT` vs `11.04 V` (-8% CEM) peak current (`15.88 A`) | **P1 / P4** | Replace with `>= 25 A` eFuses per branch (+ `4 A` eFuse on `+12V_SLOT`); upgrade `J_PWR_INT` to 6-pin `>= 25 A`; add 2x `3.3 V 6 A` bucks, `SMDJ15A` TVS, damped bulk caps, `180 deg` interleaving, `>= 4 oz` Cu entry. | None |
| **D-05** | G1 | Missing regulatory suite, EMC Control Plan, and `PCB-A` thickness tolerance | **P1 / P2 / P3** | Lock FCC/CISPR 32 Class B (`>= 6 dB` margin), IEC 61000-4-2, IEC 62368-1 PS3 (UL 94V-0), unified `0V/GND` plane, multipoint heatsink/backplate bonding, `PCB-A` thickness **`1.57 +/- 0.13 mm`**. | None |
| **D-06** | G2 | Outer microstrip `L1/L12` routing vs buried stripline + backdrill DFM (`0.914 mm` keep-out fails `1.0 mm` BGA) | **P2 / P3 / P4** | Ban `L1/L12` microstrip `> 3..5 mm`; route 32 GT/s TX on **stubless bottom stripline (`L10` `PCB-A` / `L8` `PCB-B`)** (`0.219..0.254 mm` natural stub, zero backdrill in pin fields) and RX on `L3` (backdrill only at `>= 1.27 mm` pitch). | None |
| **D-07** | G2 | `TU-872SLK` (`Df ~ 0.006..0.008`) & `PCB-B` core symmetry (`L5/L6` 2 oz alone warps) | **P2 / P4** | Lock **Panasonic Megtron 6 HVLP** (`Dk = 3.35..3.40`, `Df = 0.0020..0.0030`, spread-glass `1067/1078/3313` + 10 deg routing). Enforce symmetric core Cu (`L4..L7` equal on `PCB-B`; `1 oz` DFM fallback w/ `L1` pours). | None |
| **D-08** | G2 | Legacy PCIe 3.0 REFCLK (`<= 1000 fs`) into 32 GT/s AXLink (`<= 150 fs`) + `85/100 Ohm` ambiguity | **P4** | **Split clock domains:** Host CC for `PM40028 + PHY0`; local `<= 80 fs RMS` XO for `PHY1/2/3` (`92.5 fs` cascaded). Lock `85 Ohm +/-7%` LP-HCSL; AC-couple `J_INT1` REFCLK; use `1:12` buffer on BOTH `PCB-A` and `PCB-B`; damped LC VDD filters. | None |
| **D-09** | G3 | Tail `J_INT2` (`240 mm`, `-25.6..-36.4 dB`) & tail `J_INT1` (`335 mm`) | **P4** | Relocate `J_INT2`/`J_INT2_B` above `M0`/`M2` (`<= 25 mm/board`, `-17.5 dB`); relocate `J_INT1`/`J_INT1_B` to `X = 65..95 mm` (`155 mm`, `-12.5 dB`); shift `PCB-B` origin `-2.0 mm` + add `Z_B4_KO` cutout for `12V-2x6`. | None |
| **D-10** | G3 | Top-strip congestion: 20 A bucks vs `J_BRIDGE_A/B` (32 GT/s) & USB-C vs `U_CLK_A` | **P3** | `P3 > P4`: enforce **`>= 15.0 mm` (`591 mil`)** horizontal keep-out from buck SW/inductor to MCIO + vertical SW-shadow ban; relocate USB-C ESD/CMC to `X = 0..25, Y = 70..105 mm` (`>= 45 mm` from `U_CLK_A`). | None |
| **D-11** | G3 | Dual-Slot Z tolerance (`0.01 mm`), `3.00 mm` pocket collision, thermal serial air preheat, missing `PM40028` HS | **P4** | Reduce central heatsink to `17.80 mm` & `PCB-B` backplate to `1.80 mm` (`1.41 mm` margin); deepen pockets to **`>= 3.80 mm`** (`0.96 mm` clearance); longitudinal vapor chamber + `96 mm` fins (`R_th,sa <= 0.115 C/W`); add `20..25 mm` `PM40028` HS + buck gap pads. | None |

---

## 7. Finding Log & Open `[MODEL][TO-VERIFY]` Register

| ID | Sev | Domain | Summary | Status |
| :--- | :---: | :--- | :--- | :---: |
| **F-01** | `CRITICAL` | `architect`/`dfm-ipc` | Gate 0 NDA blockers (`AX-1..AX-5`, `MC-1..MC-5`): LPCAMM2 644-pin CAD/VIPPO/Au spec & `PM40028/36` ball map/power rails | `OPEN_GATE0` |
| **F-02** | `CRITICAL` | `power` | `12V-2x6` `SENSE0/SENSE1` inputs, `>= 25 A` eFuses, `4 A` slot eFuse, 2x `3.3 V 6 A` bucks, `SMDJ15A` TVS + damped bulk | `RESOLVED_IN_SPEC` (`D-03, D-04`) |
| **F-03** | `CRITICAL` | `power` | `3.80 mm` inductor pocket, vapor chamber `R_th,sa <= 0.115 C/W`, `PM40028` HS, buck gap pads (confirm w/ 3D CFD) | `RESOLVED_IN_SPEC` (`D-11`, CFD `[TO-VERIFY]`) |
| **F-04** | `CRITICAL` | `highspeed`/`si-pi`/`emc` | Ban `L1/L12` microstrip `> 3..5 mm`; Megtron 6 HVLP; `L10/L8` stubless + `L3` BD; `TU-872SLK` rejected | `RESOLVED_IN_SPEC` (`D-06, D-07`) |
| **F-05** | `CRITICAL` | `highspeed`/`architect` | Relocate `J_INT2` (`<= 25 mm/board`) & `J_INT1` (`X = 65..95 mm`); `PCB-B` `Z_B4_KO` cutout; `33.38 mm` Z | `RESOLVED_IN_SPEC` (`D-09, D-11`) |
| **F-06** | `CRITICAL` | `si-pi` | Split clock domain (local `<= 80 fs` XO -> `92.5 fs <= 150 fs`); 3-tier `VSYS_5V0` PDN (`3.33 mOhm`); TX/RX layer split | `RESOLVED_IN_SPEC` (`D-08`, `AX-4` `[TO-VERIFY]`) |
| **F-07** | `CRITICAL` | `emc` | Class B EMC Control Plan, multipoint heatsink/backplate 0V bonding, USB-C ESD/CMC, `>= 15 mm` buck-to-MCIO, DM Pi-filters | `RESOLVED_IN_SPEC` (`D-05, D-10`) |
| **F-08** | `CRITICAL` | `dfm-ipc` | `PCB-A` `1.57 +/- 0.13 mm`, `PCB-B` `L4..L7` Cu symmetry, `>= 4 oz` `12V-2x6` entry Cu, `0.100 mm` laser stencil, VIPPO Type VII | `RESOLVED_IN_SPEC` (`D-05, D-07`, fab `[TO-VERIFY]`) |
| **F-09** | `HIGH` | `highspeed`/`si-pi`/`power` | Confirm exact fab stack-up, 2D field solver W/S, 3D EM (0201 void, vias, edge fingers), 3D PDN, 3D CFD, and IBIS-AMI eyes | `OPEN_PRE_G4` |
| **F-10** | `MEDIUM` | `power`/`architect` | Verify `PM40036` TDP for 25 W legacy slots, exact `VSYS_5V0` vs `PHY2` X-coords (`AX-5`), altitude `2000 m` derating, `BOOTMODE` DNP pads | `OPEN_GATE0` |
