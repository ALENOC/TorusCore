<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 / A8 (Rev. 1.7): Thermal & Mechanical Cooling Engineering Specification

Complete cooling, airflow, thermal-interface, and Dual-Slot mechanical dissipation architecture for **`TorusCore-A4`** (`PCB-A` + `PCB-B`, 4x Axera A256S) and the proposed **`TorusCore-A8`** (2 cards, 8x A256S, `D-38`).

- **Analytical Thermal & Coupled Simulation:**
  - [docs/calc/thermal_a4.py](calc/thermal_a4.py) (`ALL THERMAL CHECKS PASSED.`)
  - [docs/calc/thermal_sim_a4.py](calc/thermal_sim_a4.py) (`ALL THERMODYNAMIC SIMULATIONS PASSED.` - 6-fan PQ vs impedance, 50-CV 1D axial solver, 900 s transient + quiet PWM hysteresis)
- **Parametric 3D CAD (SolidCraft v0.47.0):**
  - Cooling-only assembly: [hardware/mechanical/toruscore_a4_cooling.sc](../hardware/mechanical/toruscore_a4_cooling.sc) / `.step` / `.json`
  - Full assembly with the real `PCB-A` and `PCB-B` STEP exports: [hardware/mechanical/toruscore_a4_full_assembly.sc](../hardware/mechanical/toruscore_a4_full_assembly.sc) / `.step.gz` / `.json`
  - Generator: [hardware/scripts/build_cooling_solidcraft.py](../hardware/scripts/build_cooling_solidcraft.py) (`--mode {cooling,full,both}`)
- **Status:** Rev. 1.7 (`D-29`, `D-31`, `D-32`, `D-34..D-40`). Section 0 is current. Sections 1 to 7 keep the Rev. 1.4 history and calculations. **G6 / manufacturing remains HOLD** pending `AX-5` STEP lock, `FAB-1/2`, and external 3D CFD sign-off (`THM-1`).

---

## 0. Rev. 1.7 Assembly (current)

| Layer | Z start (mm) | Z end (mm) | Notes |
| :--- | ---: | ---: | :--- |
| Backplate `PCB-A`, Al `1.00 mm` + Kapton `0.10 mm` | `-2.55` | `-1.45` | `0.12 mm` margin to the `2.67 mm` CEM limit |
| `PCB-A` | `0.00` | `1.64` | Copper to copper |
| SOM socket, SOM board, SoC (`M0`, `M1`) | `1.64` | `8.22` | Official 3106B heights: `1.013`, `1.600`, `3.967 mm` |
| Heatsink: `2x 1.20 mm` vapor-chamber plates, `44` fins `0.15 x 13.40 mm` | `8.34` | `24.14` | `0.12 mm` PTM7950 on each side |
| SoC, SOM board, socket (`M2`, `M3`) | `24.26` | `30.84` | Mirrored |
| `PCB-B` | `30.84` | `32.48` | With `Z_B4_KO` cutout |
| Backplate `PCB-B`, Al `1.34 mm`, with `0.05 mm` film in the gap below | `32.54` | `33.88` | `0.91 mm` margin to the `34.79 mm` CEM limit |

- **Sealed duct:** intake plenum with two San Ace 40 `9GA0412P3J01` fans (`40 x 40 x 28 mm`, `32 mm` mounting holes, hub and seven blades), bellmouth and splitter; EPDM seals along the fin core; exhaust duct with a separate channel for the PCIe switch heatsink.
- **Memory chips (`D-39`):** each module has four memory chips on each side. Copper blocks on the heatsink reach the inner ones, aluminium blocks on the backplates pass through the carrier windows and reach the outer ones. One thermal pad per chip, `32` in total.
- **Main chips:** thermal compound between each of the four SoCs and the heatsink.
- **Insulation:** polyimide film on the inner face of both backplates, `0.10 mm` on plate A and `0.05 mm` on plate B, with openings for the memory blocks and the screws. No film between module and carrier: both have solder mask and stand about `1 mm` apart.
- **SSDs:** four heatsinks, base `20 x 25 mm`, `7` fins `5.5 x 0.5 mm`, each with a thermal pad. They pass through the wall of the intake duct, so the fresh air cools them first. `65.9 C` at full load, `42 C` inlet and full fan speed, `67.9 C` at `30 C` and `45%` fan speed, the lowest speed allowed for a drive at `3 W`, limit `70 C` `[MODEL]`.
- **Retimer of SFP+ port 1 (`D-47`):** `0.56 W` typical, no heatsink. Its pad gives the heat to the board through nine ground vias, and the case is about `20 C` above the local air. `[MODEL][TO-VERIFY]`
- **Bracket:** dual-slot PCIe CEM face, `38.74 mm` wide, `0.86 mm` sheet, vent grille with `1055 mm2` of free area (`D-35`), chassis ear `11.43 mm` that points out of the PC case, with two `4.42 mm` screw holes, and a bottom tongue. SFP+ opening `29.90 x 10.40 mm` for the cage and USB-C opening `10.30 x 4.40 mm`. The cage front passes through the bracket.
- **Backplate windows:** both plates have through windows around the pin tails of through-hole connectors, at least `1.5 mm` from pin centre to metal. Plate B also has two windows over the rows of 0805 capacitors and two pockets over the input capacitors of the `M2` and `M3` converters, because the capacitors are almost as tall as the plate is thick. Cover all windows with Kapton.
- **Seals against small parts of `PCB-B`:** the upper seal stops `0.65 mm` below the board to clear the row of 0402 and 0201 parts, and has a relief over the I2C switch `U_I2C_MUX_SOM_B`. The rear seal has a relief over the same chip and a notch over the capacitor `C_SSDB_B2`. The gap is part of the `12%` bypass assumed in the simulation `[MODEL][TO-VERIFY on THM-1]`.
- **Clash check (SolidCraft 0.47.0):** `0` clashes in the cooling assembly (`402` bodies) and `0` between cooling parts, both routed boards and the bridge (`2320` bodies). In Rev. 1.6 each of the four official SOM models was also checked against the cooling parts and its board, with `0` clashes; this last check was not repeated for Rev. 1.7. Contacts between parts and pads of the same board, and inside a SOM model, are not counted.
- **SOM socket against the board:** the exact solid check of this one pair does not finish, so it was checked from the STEP vertices of `M1`. The three guide pegs fit their holes with `0.06` to `0.12 mm` radial clearance. The `666` spring contacts reach `0.28 mm` below the board surface because the model shows them uncompressed. The module uses `644` of them. No copper track, via or pour lies within `0.25 mm` of the `22` unused contacts on any of the four sites.
- **How to repeat:** `hardware/scripts/build_cooling_solidcraft.py --mode both` rebuilds the files and checks cooling parts against both boards. The boards must first be exported with `kicad-cli pcb export step --subst-models`. Run KiCad STEP exports one at a time in the same folder, because they share one temporary file name.

| Component | Mass (g) |
| :--- | ---: |
| Heatsink core (vapor chamber, fins and memory blocks) | `509.1` |
| Backplate `PCB-A`, with memory blocks | `87.8` |
| Backplate `PCB-B`, with memory blocks | `76.5` |
| SSD heatsinks | `26.7` |
| Thermal pads and compound | `15.3` |
| PCIe switch heatsink | `3.5` |
| Bracket and seals | `37.4` |
| Intake plenum and fans | `75.0` |
| Exhaust duct | `14.7` |
| Module screws and standoffs | `24.1` |
| 12 V harness between the boards | `5.7` |
| Bridge with sockets | `36.0` |
| Bare boards, SOM envelopes and other reference parts | `331.8` |
| **Total** | **1243.6** |

Simulation with this geometry: SoC case `74.2 C` at 215 W and 45 C inlet (1D axial model), transient peak `79.5 C` at 45 C with the quiet kit, limit `80 C`. These are model values; 3D CFD (`THM-1`) remains open.

---

## 1. Rev. 1.4 History: Executive Summary & Dual-Slot Z-Stack (`<= 34.79 mm` PCIe CEM 4.0/5.0/5.1)

| Layer (Bottom -> Top, `+Z`) | Z Start (mm) | Z End (mm) | Thickness (mm) | Material / Notes |
| :--- | :---: | :---: | :---: | :--- |
| **`Backplate_PCB_A`** | `-2.55` | `-1.55` | `1.00` | 6061-T6 Al w/ `J_SWD` service cutout; **`2.55 mm <= 2.67 mm` CEM** (`0.12 mm` margin) |
| `Kapton_Liner_A` (insulation) | `-1.55` | `-1.45` | `0.10` | UL 94V-0 Kapton; clears `PCB-A` `B.Cu` `0805` caps (`-1.335 mm`) & pin tails |
| **`PCB-A`** (`TorusCore_A4_Base`) | `0.00` | `1.57` | `1.57` | Flat 8L `JLC08161H-3313` (`1.57 +/- 0.13 mm`, `1.64 mm` Cu-to-Cu in STEP) |
| `M0`/`M1` LPCAMM2 sockets (`AX-5` HOLD) | `1.57` | `3.26` | `1.69` | Tall-profile socket clears `1.13 mm` bottom LPDDR5X (`D-15`) |
| `M0`/`M1` A256S SOM PCBs | `3.26` | `4.86` | `1.60` | `78.00 x 78.00 mm` |
| `M0`/`M1` `AX8860P` SoC dies (`35 x 35 mm`) | `4.86` | `6.86` | `2.00` | `PTM7950` `0.25 mm` PCM TIM (`Z = 6.93` incl. STEP Cu offset) |
| **`Central_VC_Heatsink` (VC + Fins)** | **`6.86`** | **`24.66`** | **`17.80`** | `2x 1.50 mm` Cu VC plates + `14.80 mm` zipper/skived C1100 Cu fins (`42` fins, `0.15 mm`) |
| `M2`/`M3` `AX8860P` SoC dies (facing down) | `24.66` | `26.66` | `2.00` | `PTM7950` `0.25 mm` PCM TIM |
| `M2`/`M3` A256S SOM PCBs | `26.66` | `28.26` | `1.60` | `78.00 x 78.00 mm` |
| `M2`/`M3` LPCAMM2 sockets (`AX-5` HOLD) | `28.26` | `29.95` | `1.69` | Tall-profile socket (`AX-5` verify) |
| **`PCB-B`** (`TorusCore_A4_Mezz`) | `29.95` | `31.52` | `1.57` | Flat 8L `JLC08161H-3313` w/ `Z_B4_KO` cutout |
| **`Backplate_PCB_B`** | `31.52` | `33.32` | `1.80` | 6061-T6 Al w/ `Z_B4_KO`, `J_MGMT_INT` window, `1.35 mm` CNC SMD pocket & `J_PWR_INT` pocket |
| **TOTAL PRIMARY Z** | **`0.00`** | **`33.32`** | **`33.32`** | **`<= 34.79 mm` PCIe CEM (`1.47 mm` nominal / `1.33 mm` STEP Cu margin)** |

**`TorusCore-A8` Dual-Card Pitch:** Standard Dual-Slot pitch is `40.64 mm` -> **`7.32 mm` inter-card intake gap** (`40.64 - 33.32 = 7.32 mm`). Mode B1 removable ATX tail fan kit (`2x 40x40x28 mm`) spans `40.00 mm` Z (`0.64 mm` clearance to adjacent Dual-Slot card).

---

## 2. Complete Heat-Load & Component Junction Budget

| Subsystem | Qty | Typ (W) | Nom (W) | WC (W) | Cooling Path | Modeled Temp (`45 C` in) | Limit | Source / Tag |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :--- |
| **Axera A256S SOMs** | 4 | `180.0` | `200.0` | `208.0` | `PTM7950` -> Central Cu VC + 48 fins | `72.4 C` nom / `74.4 C` (`215 W`) / `76.6 C` (`233 W`) `T_TTP` | `<= 80 C` `T_TTP` | `thermal_a4.py` `[MODEL]` |
| **`TPS548B28RWWR` PoL** | 4 | `13.6` | `15.05` (`2.50 W` IC + `1.26 W` L ea) | `15.65` | `25x25 mm` `L8` GND pad + `>= 20` VIPPO + `1.0 mm` `6 W/mK` gap pad -> Al backplates | `92.3 C` `T_J` (vs `116.3 C` bare EVM) | `125 C` `T_J,max` | TI DS p. 6 Table 6.4 (`R_thJA=24.1` EVM) + `[MODEL]` |
| **`PI7C9X3G808GP` Switch** | 1 | `2.9` | `2.9` | `3.8` | `15 x 15 x 10 mm` anodized Al HS in Slot 2 exhaust (`61.2 C` mixed air) | `88.4 C` typ / `93.5 C` WC `T_J` (vs `109.4 C` bare) | `125 C` `T_J,max` | `DS43471` p. 311 Table 13-1 (`theta_JA=9.38` w/ HS) |
| **`1x2` Optical `SFP+`** | 2 | `2.0` | `3.0` | `3.0` | Vented press-fit cage in Slot 1 + riding Al cap / intake bleed | `67.5 C` `T_case` | `70 C` SFF-8431 | `[MODEL][TO-VERIFY]` |
| **`M.2 2230` NVMe SSDs** | 4 | `8.0` | `10.0` | `12.0` | Rev. 1.7: own heatsink with pad in the intake duct (`D-39`) | `65.9 C` at `42 C` inlet | `70 C` typical | `[MODEL][TO-VERIFY]` |
| **Misc (`U_CLK`, MCU, 3V3)** | - | `2.5` | `3.0` | `3.0` | Local copper spreading + `7.0 CFM` bypass air | `< 70 C` | `85..105 C` | `[MODEL]` |
| **Total Card** | - | **`209.0`** | **`234.0`** | **`245.5`** | Central HS (`200/215/233 W`) + backplates/plenum | **All PASS** | - | `thermal_a4.py` |

---

## 3. Central Vapor-Chamber + Zipper/Skived Copper Core (`D-22` / `D-24` Quiet Pareto Baseline)

Why **`80.0 mm` fin width, `42` fins @ `0.15 mm` (`s_fin = 1.80 mm`)**:
1. Clears both the **PCI-SIG PCIe CEM `12.75 mm` bottom step** (`Y_kicad = 98.40 mm`, `1.05 mm` margin) AND **ALL 6 RA MCIO 4i** courtyards (`Y_kicad = 17.00 mm`, `0.35 mm` margin).
2. Thinning C1100 Cu zipper fins from `0.20 mm` (`44` fins) to **`0.15 mm` (`42` fins)** increases air channel gap to `1.80 mm`, cutting pressure drop from `26.93` -> **`22.77 mmH2O` (`-15.4%`)** while keeping `R_th,sa = 0.1351 C/W` (`T_TTP = 76.5 C @ 215 W / 45 C`, `79.0 C @ 233 W`) so PWM fans run substantially quieter.

### Exact Core Geometry
- **Material:** C1100 electrolytic tough-pitch copper (`k = 385 W/(m*K)`), nickel-plated finish (`2..5 um`).
- **Outer envelope:** `176.00 mm` length (`X = 59.0..235.0 mm`, w/ north-tail corner notch clearing `C_DAMP_A1` at `X = 237.25, Y_mech = 86.56`) x `80.00 mm` width (`Y_mech = 13.80..93.80 mm` / `Y_A = 17.35..97.35 mm`) x `17.80 mm` height.
- **Vapor-chamber plates (`2x`):** `1.50 mm` thick sintered-wick Cu VC plates wrapping around pocket cutouts.
- **Fin array:** **`N_fin = 42`** brazed zipper/skived C1100 Cu fins, `H_fin = 14.80 mm`, **`t_fin = 0.15 mm`**, **`s_fin = 1.80 mm`** (`1.948 mm` pitch).
- **CNC Inductor Pockets (`MECH-1` mirrored, deep opposite shallow):** `3.85 mm` deep (`0.86 mm` clr w/ `0.15 mm` Kapton) and `1.80 mm` shallow (`0.85 mm` clr), retaining `12.15 mm` solid core between opposing pockets.
- **Fin Notches for `0V` Bosses:** `r = 3.1 mm` cutouts clearing coaxial conductive `0V` bosses (`H_GND`).

### Fin-Count Parametric Sweep (`W = 80.0 mm, H = 14.80 mm, L = 176.0 mm, t_fin = 0.15 mm, 22.0 CFM Core, 45 C Inlet`)

| `N_fin` | `s_fin` (mm) | `v_ch` (m/s) | `Re_Dh` | `eps` | `A_eff` (`m^2`) | `R_th,sa` (`C/W`) | `dP` (`mmH2O`) | `T_VC` (`215 W`) | `T_VC` (`233 W`) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `36` | `2.13` | `9.82` | `1971` | `0.62` | `0.199` | `0.1558` | `16.92` | `78.5 C` | `81.3 C` |
| `40` | `1.90` | `9.90` | `1804` | `0.69` | `0.218` | `0.1411` | `20.66` | `75.3 C` | `77.9 C` |
| **`42`** | **`1.80`** | **`9.94`** | **`1730`** | **`0.72`** | **`0.228`** | **`0.1351`** | **`22.77`** | **`74.0 C`** | **`76.5 C`** |
| `44` | `1.71` | `9.98` | `1663` | `0.75` | `0.237` | `0.1299` | `25.04` | `72.9 C` | `75.3 C` |
| `46` | `1.62` | `10.02` | `1600` | `0.78` | `0.246` | `0.1255` | `27.49` | `72.0 C` | `74.2 C` |
| `48` | `1.55` | `10.06` | `1542` | `0.81` | `0.256` | `0.1217` | `30.12` | `71.2 C` | `73.4 C` |

---

## 4. Quiet PWM Fan Selection, Regulation & Thermodynamic Simulation (`docs/calc/thermal_sim_a4.py`)

Airflow enters at **tail (`X = 312 mm`) -> front Dual-Slot bracket (`X = 0 mm`)**, exhausting out Slot 2 (`80.5 x 17.0 mm` cutout) while Slot 1 holds `J_SFP01` (`1x2 SFP+`) and `J_USBC`.

### Mode A: 4U Server Passive Ducted Shroud
- `29.0 CFM` total (`22.0 CFM` core / `7.0 CFM` bypass) at `>= 23 mmH2O`: sea-level `45 C` **`T_TTP = 74.4 C` (`200 W`) / `76.5 C` (`215 W`) / `79.0 C` (`233 W`)**; `2000 m` alt `35 C` -> `R_th,sa = 0.1541 C/W`, **`T_TTP = 70.6 C` (`215 W`)**.

> The Mode B, PWM curve and transient tables below are the Rev. 1.4 to 1.6 values, without the loss of the grille and of the intake. The current Rev. 1.7 values are in [simulations/thermal.md](simulations/thermal.md) and are higher.

### Mode B: Verified PWM Fan Comparison (`45 C` Ambient, `215 W` WC, `100%` PWM)

| Fan Option (Datasheet Ratings) | `Q_tot` (CFM) | `dP` (`mmH2O`) | `R_th,sa` (`C/W`) | `T_TTP` (`45 C`) | Max SPL (`dBA`) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `2x Noctua NF-A4x20 PWM` (`40x20`, `2.26 mmH2O`) | `2.8` | `2.02` | `1.2470` | `315.7 C` | `17.9` | **FAIL (stall)** |
| `2x Arctic S4028-6K` (`40x28`, `4.20 mmH2O`) | `5.1` | `3.42` | `0.5926` | `175.0 C` | `28.0` | **FAIL (overheat)** |
| `2x Arctic S4028-15K` (`40x28`, `26.50 mmH2O`) | `21.8` | `16.12` | `0.1598` | `81.9 C` | `50.0` | **FAIL (`> 80 C`)** |
| **`2x San Ace 40 9GA0412P3J01` (`40x28`, `54.55 mmH2O`) [Mode B1]** | **`32.1`** | **`25.89`** | **`0.1277`** | **`75.0 C`** | **`57.0`** | **PASS (compact `340 mm` ATX)** |
| **`1x San Ace B97 9BMB12P2S01` (`97x33`, `62.20 mmH2O`) [Mode B2]** | **`31.4`** | **`25.24`** | **`0.1291`** | **`75.3 C`** | **`59.0`** | **PASS (low-pitch blower, `33 mm` Z)** |
| `2x San Ace 38 9GA0312P3J001` (`38x28`, `73.42 mmH2O`) [Alt] | `31.2` | `25.03` | `0.1296` | `75.4 C` | `60.5` | PASS (`Alt` server) |

*(Low-RPM `40x20`/`40x28` fans physically stall against a dense Dual-Slot fin core. High-SP server fans throttled to `26..62%` PWM run whisper-quiet while holding `20%` emergency reserve!)*

### Quiet `STM32G030C8T6` `25 kHz` PWM Curve (Mode B1: `2x 9GA0412P3J01`, `PA9` + `10 kOhm` Fail-Safe Pull-Up -> `100%`)
- **The firmware uses its own curve since 2026-12-31**, the highest of four values: module case (`45 C -> 26%`, `60 C -> 50%`, `70 C -> 100%`), exhaust (`48 C -> 26%`, `58 C -> 100%`), board (`60 C -> 26%`, `70 C -> 100%`) and input power (`60 W -> 26%`, `140 W -> 45%`, `235 W -> 65%`, `253 W -> 82%`, `270 W -> 100%`). Lowest setting `35%` with the quiet kit. It asks the modules to slow down at `75 C` and stops the card at `78 C`. The table below was computed with the older curve in the next line.
- Piecewise curve: `<= 45 C -> 24%` | `45..60 C -> 24..36%` | `60..72 C -> 36..55%` | `72..78 C -> 55..80%` | `78..82 C -> 80..100%` | `>= 85 C -> THROTTLE_N` | `>= 92 C -> EN shutdown`.
- Anti-hunting acoustics: **`3.0 C` ramp-down hysteresis deadband**, asymmetric slew (**`+6.0%/s` rise, `-2.5%/s` fall**), tach-fault escalation (`< 1000 RPM` -> `100%` surviving fan + `ALERT`).

| Scenario | Load (W) | `T_amb` | PWM | `Q_tot` (CFM) | `dP` (`mmH2O`) | `T_TTP` | SPL (`dBA @ 1 m`) `[MODEL]` | `P_fan` (W) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Idle | `45.0` | `25 C` | `26%` | `4.9` | `2.88` | `48.3 C` | **`27.7 dBA`** | `1.13` |
| LLM Decode | `120.0` | `30 C` | `40%` | `9.4` | `5.98` | `66.1 C` | **`37.1 dBA`** | `1.63` |
| Full AI (`30 C`) | `200.0` | `30 C` | `54%` | `14.4` | `9.74` | `73.9 C` | **`43.6 dBA`** | `2.64` |
| WC Sustained (`35 C`) | `215.0` | `35 C` | `62%` | `17.4` | `12.17` | `77.0 C` | **`46.6 dBA`** | `3.52` |
| Hot Ambient (`45 C`) | `215.0` | `45 C` | `80%` | `24.2` | `18.28` | **`79.8 C`** | **`52.2 dBA`** | `6.48` |
| Emergency Burst | `233.0` | `45 C` | `100%` | `32.1` | `25.90` | `77.6 C` | `57.0 dBA` | `11.76` |

### 1D Axial 50-CV Solver & `900 s` Transient Results (`docs/calc/thermal_sim_a4.py`)
- **50-CV Streamwise Profile (`X = 312 -> 0 mm`, `29 CFM` total / `22 CFM` core, `45 C`, `215 W`):**
  - **Sintered Cu VC (`k_eff = 9000 W/mK`):** `M1/M3 T_TTP = 73.3 C`, `M0/M2 T_TTP = 74.3 C` (**`dT_SOM = 1.04 C`** vs `7.29 C` solid C1100 Cu ref!).
  - Core air out `64.1 C` -> mixed w/ bypass `61.3 C` -> exhaust post `U_SW`+`SFP+` **`61.8 C`**, `dP = 23.18 mmH2O`.
  - **Energy conservation residuals:** **`0.00000%` (core) and `0.00000%` (total `248.9 W` card)**.
- **`900 s` Transient (`Idle 45 W -> Decode 120 W -> Full 215 W -> Burst 233 W -> Cooldown`, exact CAD mass `C_vc = 200 J/K`):**
  - `30 C` nom: decode `58.9 C / 34.3 dBA`, `215 W` `70.9 C / 43.3 dBA`, peak **`72.6 C`**, max slew **`2.50%/s`**.
  - `35 C` WC: decode `61.9 C / 36.6 dBA`, `215 W` `73.1 C / 45.7 dBA`, peak **`74.3 C`**, max slew **`2.50%/s`** (zero pitch hunting).

---

## 5. Rev. 1.4 History: SolidCraft B-Rep Verification & Mass Rollup

- **`toruscore_a4_cooling.sc` (`1.91 MB` STEP):** `inspect.interference` checked **`255`** bodies -> **`0` clashes, `0` unchecked** (`1134.8 g` incl. `320.5 g` ref electronics).
- **`toruscore_a4_full_assembly.sc` (`10.61 MB` STEP, real full-component `PCB-A` + `PCB-B`):** **`0` cross-component cooling-vs-PCB clashes** across `1,133` body pairs (`325` intra-footprint/pad-seat STEP touches inside KiCad sub-parts).

| SolidCraft Component | Bodies | Material (`g/cm^3`) | Exact B-Rep Mass (g) | Notes |
| :--- | :---: | :--- | :---: | :--- |
| **`Central_VC_Heatsink`** | `198` | C1100 Cu (`8.96`) | **`519.8`** | `42` fins `0.15 mm`, `80 x 176 mm`, `C_DAMP_A1` notch, `MECH-1` pockets |
| **`Backplate_PCB_A`** | `2` | 6061-T6 Al + Kapton | **`84.1`** | `1.00 mm` Al + `0.10 mm` Kapton @ `Z = -2.55..-1.45` + `J_SWD` window |
| **`Backplate_PCB_B`** | `1` | 6061-T6 Al (`2.70`) | **`99.2`** | `1.80 mm` w/ `Z_B4_KO`, `J_MGMT_INT` window, `1.35 mm` SMD + `J_PWR_INT` pockets |
| **`Switch_Heatsink_U_SW`** | `8` | Anodized Al (`2.70`) | **`3.5`** | `15 x 15 x 10 mm`, 7 fins over `PI7C9X3G808GP` |
| **`DualSlot_Bracket_Shroud`** | `5` | 6061-T6 / Anodized Al | **`107.6`** | Dual-Slot bracket + core shroud strips + `2x 40x40x28 mm` tail fan housings |
| **Total Cooling Hardware** | **`214`** | - | **`814.2 g`** | Real `PCB-A` (`64.5 g`) + `PCB-B` (`44.9 g`) + `4x A256S` (`80.4 g`) + connectors (`~994 g` dry) |

*(Note: verify PCIe slot structural bracket support / anti-sag brace in ATX workstations for `~1.2 kg` FHFL card mass.)*

---

## 6. TIM, Gap-Pad, Liner, Fastener & EMC Bonding BOM (Non-BOM Cooling Appendix)

| Item | Qty | Material / Spec | Thickness | Purpose / Location | Est. Cost (USD, qty 5) `[MODEL][TO-VERIFY]` |
| :--- | :---: | :--- | :---: | :--- | :---: |
| Central VC + Zipper/Skived Core | 1 | C1100 Cu, Ni-plated, CNC pockets | `17.80 mm` | `M0..M3` shared coldplate (`toruscore_a4_cooling.step`) | `$85 .. $165` |
| `PCB-A` & `PCB-B` Al Backplates | 2 | 6061-T6 Al, anodized (bare pads at 0V) | `1.50` / `1.80 mm` | Rigidity + PoL/NVMe cooling + EMC shield | `$25 .. $45` |
| Dual-Slot Bracket + Shroud | 1 | Stainless/Al bracket + Al shroud | `1.20 mm` | Slot 1 `SFP+`/`USB-C`, Slot 2 exhaust | `$15 .. $30` |
| `PTM7950` Phase-Change TIM | 4 | Honeywell `PTM7950` (`35 x 35 mm`) | `0.25 mm` | `AX8860P` SoC die -> VC (`~35 psi` spring clamp) | `$6 .. $10` |
| LPDDR5X Gap Pads (`D-39`) | 32 | `6 W/mK` compressible silicone | see CAD | `4x` LPDDR5X per side of each SOM: inner side -> heatsink blocks, outer side -> backplate blocks | `$8 .. $16` |
| SSD heatsinks with pads (`D-39`) | 4 | 6061-T6 Al, `20 x 25 mm`, `7` fins + `6 W/mK` pad `1.50 mm` | `8.5 mm` | One per `M.2 2230` drive, in the intake duct | `$6 .. $14` |
| PoL Gap Pads | 4 | `6 W/mK` silicone | `1.00` / `1.50 mm` | `4x TPS548B28` `L8` pads -> backplates | `$2 .. $4` |
| Pocket & Backplate Liners | 1 set | UL 94V-0 Kapton / Formex | `0.05` / `0.10` / `0.15 mm` | Plate B, plate A, inductor pocket dielectric (w/ 0V cutouts) | `$3 .. $6` |
| Conductive `0V` Bosses & Springs | 1 set | Ni-plated brass M3 + shoulder springs | - | `H_GND0..7` (`PCB-A`), `H_GND0..5` (`PCB-B`), LPCAMM2 clamp | `$6 .. $12` |
| Mode B Active Fan Kit (opt.) | 2 | `40x40x20 mm` PWM high-SP (12 V) | `20.0 mm` | Optional ATX workstation tail module (`J_FAN`) | `$24 .. $40` |

**Fastener & Torque Sequence (Critical for `JESD318` LPCAMM2):**
1. Torque the 4x `M0..M3` LPCAMM2 sockets FIRST using a calibrated torque driver: **`0.18 +/- 0.015 N*m`** in cross pattern (per Amphenol `S-DDR-016` / TE `2513067-1`).
2. Clamp the `Central_VC_Heatsink` using **decoupled spring-loaded shoulder screws** so SoC die pressure (`~35 psi`) does not overload the LPCAMM2 compression contacts.
3. Bond both backplates and central VC heatsink to unified **`0V/GND`** via nickel-plated `6.0 mm` bosses (`H_GND0..7` on `PCB-A`, `H_GND0..5` on `PCB-B`) through die-cut windows in the Kapton/Formex liners (**anti-top-hat EMC rule**, `pcb-emc` P3).

---

## 7. Open Mechanical & Thermal `[VERIFY]` Items

1. **`AX-5` STEP Lock:** Confirm the SoC and inductor heights before releasing the heatsink: `3.97` and `6.95 mm` in the `3106B` STEP (used here) against `2.00` and `4.84 mm` in the drawing (`F-16`). Confirm also the socket part number and the SoC flatness.
2. **`PCB-B` X-Chirality Mirror Check (`MECH-1`, CLOSED locally in Rev. 1.4):** `PCB-B` is mirrored in X (`X_new = 245.0 - X_old`) across `build_pcbs.py`, `route_astar.py`, and `build_cooling_solidcraft.py` so flipping `PCB-B` `180 deg` face-down aligns `Z_B4_KO` over `J_PWR_AUX`, `M2/M3` opposite `M0/M1`, and `J_INT1_B`/`J_INT2_B`/`J_BRIDGE_B` above `PCB-A` (`deep` opposite `shallow`, `12.15 mm` core). Re-confirm pin-1 orientations against Axera `AX-5` STEP before G5 Gerbers.
3. **3D Conjugate CFD Sign-Off:** Validate analytical `eps-NTU` numbers (`R_th,sa = 0.1251 C/W`, `dP = 23.66 mmH2O`), local fin pocket velocity deficit, `TPS548B28` dual-side `14.5 C/W`, `1x2 SFP+` `T_case`, and `PI7C9X3G808GP` exhaust mixing using [toruscore_a4_cooling.step](../hardware/mechanical/toruscore_a4_cooling.step) in OpenFOAM / Ansys Icepak / Flotherm prior to production tooling.
4. **Structural Anti-Sag Check:** Confirm ATX slot-retention / rear support bracket for `~1.2 kg` Dual-Slot FHFL card mass.
