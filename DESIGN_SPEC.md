<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# DESIGN_SPEC: TorusCore-A4 / TorusCore-A8 Carrier (`PCB-A` + `PCB-B`) Rev. 1.7

- **Current Gate Status:** `REV 1.7 FULLY ROUTED WITH BRIDGE FINGERS AND THE AXERA R4 LAND PATTERN. BOTH CARRIERS AND BOTH BRIDGES DRC 0/0/0 WITH CUSTOM RULES ACTIVE, ERC 0. G6 FAB HOLD ON F-11, F-14, F-16, F-17, AX-1..AX-5, FAB-1/2, THM-1. See docs/status.md.`
- **Rev. 1.5 note:** the committed baseline previously closed local G1-G5 checks at `0/0/0` DRC and `0` ERC. Those results do not describe the uncommitted Rev. 1.6 boards. Carrier windows under the SOM reverse `D-15` and were approved by the owner on 2026-12-29 (`D-31`).
- **Project Type:** `pcb-create` (2 active PCBs: `TorusCore-A4_Base` [`PCB-A`] and `TorusCore-A4_Mezz` [`PCB-B`], plus two passive bridge PCBs, `TorusBridge_A4` for one card and `TorusBridge_A8` for two cards, `D-34`; A8 is a **proposal, pending Axera approval**, `D-38`)
- **Target IPC Class:** IPC-6012 Class 2 (fabrication), IPC-A-600J Class 2 (bare-board acceptability), IPC-A-610 Class 2 (assembly) `[MODEL]`
- **Target Fab & Tier:** **Unified 8-Layer Low-Cost Controlled-Impedance Pool** (`JLC08161H-3313` class for BOTH `PCB-A` and `PCB-B`, **flat PCB with owner-approved carrier windows under the SOM (`D-31`)**, `1.570 mm` dielectric / `1.64 mm` Cu-to-Cu -> `1.57 +/- 0.13 mm` PCI-SIG PCIe CEM Rev. 4.0/5.0/5.1, `1 oz` outer / `0.5 oz` inner, `+/-10%` impedance, **FREE POFV VIPPO IPC-4761 Type VII**, **100% ZERO-BACKDRILL target via planar `L6` `PHY1`**; **laminate Nan Ya `NP-175F` (TG170) for prototype and production (`D-30`)**; `S1000-2M` accepted as fallback; Rev-1 ENIG + `30 deg` bevel / Prod selective hard gold, `<= 0.50%` bow/twist) `[MODEL][TO-VERIFY on FAB-1/2]`
- **Target Standards:** PCI-SIG PCIe CEM Rev. 4.0/5.0/5.1 (FHFL Dual-Slot, `12V-2x6` 300 W, x16 edge connector), JEDEC `JESD318` / `SO-032` / `MO-357` (LPCAMM2 644-pin), FCC 47 CFR Part 15 Subpart B Class B (to 40 GHz), ICES-003 Class B, EU EMCD 2014/30/EU (EN 55032 / CISPR 32 Class B to 6 GHz, EN 55035 / CISPR 35), IEC 61000-4-2/-3/-4/-5/-6, IEC 62368-1 ES1 / PS3 (UL 94V-0), RoHS 3 (2015/863), REACH `[MODEL][TO-VERIFY]`
- **Active Domains & Mandatory Specialists:** `pcb-architect`, `pcb-dfm-ipc`, `pcb-power` (4x `TPS548B28RWWR` + 2x `TPS566238PRQF`, `~220 W` nom / `233 W` corner thermal), `pcb-emc` (regulatory EMC Class B + 32 GT/s edges), `pcb-si-pi` (PDN `3.33 mOhm` + split 100 MHz Gen 5 clock `86.6 typ / 95.4 max fs`), `pcb-highspeed` (32 GT/s AXLink 1.0 + 8 GT/s PCIe Gen 3 host)
- **Non-Applicable Domain:** `pcb-rf` = **N/A** (no RF antennas, transceivers, or wireless front-ends on carrier)
- **Upstream Baseline Reference:** `docs/toruscore_a4_spec.md`, `docs/thermal_cooling_design_a4.md` (`D-22, D-24`), `docs/bom_carrier_a4.md` (`$371.13/card`), `docs/decisions_a4.md`, `docs/gate0_vendor_checklist.md`, `docs/calc/check_a4.py`, `docs/calc/thermal_a4.py`, `docs/calc/thermal_sim_a4.py`, `hardware/mechanical/toruscore_a4_full_assembly.sc`

---

## 1. System Requirements, Written "It Works" Criteria, Block Diagram, and EMC Control Plan

### 1.1 Electrical Requirements

| Parameter | Requirement | Source / Tag |
| :--- | :--- | :--- |
| Host interface | PCIe CEM x16 edge finger; **Diodes Incorporated `PI7C9X3G808GPCHFCEX`** (PCIe 3.1 Gen 3, 8-port / 8-lane: `x4` upstream `~3.5 GB/s`, `196-HFCBGA 15 x 15 mm`, `2.9 W` typ @ `80 C`, `0.95 V` + `1.8 V`, integrated Gen 3 clock buffer, `I2C/SMBus/SPI/JTAG`, `< 150 ns` latency, ECC/AER/DPC, public datasheet **`DS43471`**, **ZERO NDA**, active suffix `CHFCEX` [do not use EOL `BHFCEX`], ~$50..$55 in stock DigiKey). Auto-negotiates without host bifurcation (saturates a chipset PCIe 3.0 x4 slot at 100%). | `D-12`; `DS43471` `[VERIFY FROM DS43471 PDF]` |
| Downstream host lanes | **4x PCIe Gen 3 x1** (`~900 MB/s` each) to `M0..M3 PHY0` (`8/8` lanes used: `4 up + 4x1 down`). Zero inference penalty because All-Reduce runs on AXLink 1.0 32 GT/s; in `PP=2` fallback, decode overhead `~20 us` (`< 0.2%`), prefill 8k `~34 ms` (`< 1.5%`). Optional switch-attached M.2 2280 aux removed. | `D-12`; `docs/calc/check_a4.py`; `[MODEL][TO-VERIFY]` AX-2 |
| Inter-node fabric | AXLink 1.0 x4 at 32 GT/s/lane (`16.0 GHz` Nyquist, `UI = 31.25 ps`, `16 GB/s/dir`) on `PHY1` and `PHY2`; 0 active muxes; `2` bridge socket mates (`D-34`); **`NP-175F` (`D-30`), routed copper:** worst cross-board `-26.8 dB` nom / `-29.7 dB` WC @ 16 GHz (`+1.2 / -1.7 dB` margin to 28 dB C2C, `F-14`) | `D-14, D-16, D-17`; `pcb-highspeed`; `[MODEL][TO-VERIFY]` AX-1, AX-4 |
| Local boot / weight storage | 4x M.2 2230 Key-M NVMe on `M0..M3 PHY3` (PCIe 3.0 x1, ~900 MB/s each) for weights. The 128 GB SOM has no eMMC and its boot from `PHY3` is not verified, so the first cards use 32 or 64 GB SOMs with eMMC | `docs/toruscore_a4_spec.md` Sec. 6.2; `[MODEL][TO-VERIFY]` AX-3 |
| LPCAMM2 644-pin socket | **HOLD `AX-5` BEFORE BUYING (`JEDEC JESD318 / SO-032 / MO-357` online verified):** standard 644-pin LPCAMM2 receptacles **Amphenol `CMM5C1001001A`** (`CMM5CP001` cover, `CMM5BP002` backplate, App Spec `S-DDR-016`) and **TE Connectivity `2513067-1`** (LGA644 10 uin Au) share **`1.00 mm` mated height**, `1.00 x 1.38 mm` pitch, `1.0 A/pin`, `500 VDC`, `25` cycles, LCP UL 94V-0, `0.18 +/- 0.015 N*m` torque, clashing `-0.13 mm` with `1.13 mm` A256S bottom LPDDR5X (taller `1.85..7.50 mm` sockets online are **DDR5 CAMM2**, not LPCAMM2). **Hard P2 BAN on milled 8L pockets (`D-15`).** Exact part still to be confirmed by Axera (`AX-5`). | `D-13, D-15, D-24`; `DFM G3-R1`; `ARCH-R12-01` |
| `+12V_AUX` domain (isolated) | 1x `12V-2x6` (PCIe CEM 5.1, 300 W cont / brief ATX 3.x peak excursion); `V_IN = 11.04..12.96 V` (`12.0 V +/- 8%`); load `227.1 W` cont (`20.57 A @ 11.04 V`) / `342.1 W` brief peak (`30.99 A @ 11.04 V`). **`SENSE0` and `SENSE1` are INPUTS on the AIC:** pull up via `10 kOhm` to `3.3V_STBY`, read by `STM32G030C8T6` (`U_MCU`), inhibit eFuses unless `>= 300 W` PSU cable is detected. | `pcb-power` G1-F1 (P1); `D-03, D-18` |
| `+12V_SLOT` & `+3V3_AUX` (isolated) | Feeds `PI7C9X3G808GP` (`2.9 W` typ + `0.95 V` FCCM buck + `1.8 V` WSON-6 LDO), `U_CLK_A` (+ XO), `U_MCU`, debug muxes (**`~6.0 W` cont / `~9.0 W` peak**, `TPS259621` `2..2.5 A` eFuse). **NEVER tie `+12V_AUX` to `+12V_SLOT`** (`>= 0.508 mm / 20.0 mil` separation on all layers). | `D-12, D-18`; `pcb-power` 2D |
| AUX protection & input damping | Dual TI **`TPS259850RQPR`** (`60 A` integrated, `0.65 mOhm`, `IMON`, `C6290347`, `$7.96` ea; P5 backup `LM5069MM-2` + FET + shunt), `50 ms` stagger via `U_MCU`. Input TVS **`SMDJ12A`** (`V_RWM = 12 V`, `D-44`, protects `20 V` abs-max ICs) + damped bulk (`2x 220..330 uF 25 V`, ESR `20..35 mOhm`/PCB, `|Z_out| < 0.378 Ohm`). | `D-18`; `pcb-power` 2B |
| Per-SOM PoL rails (`+5V0_M0..M3`) | 4x independent synchronous bucks `12 V -> 5.0 V +/- 3%`: **MPS `MP8796`** (`30 A`, `4x5 mm`, `C3188858`, `~$2.80`, `T_J ~ 88 C`; P5 alt `TPS548B28RWWR` `$1.50` w/ dual-side cooling + `25x25 mm` `L8` pad). **`180 deg` SYNC waived (COT bucks lack SYNC):** compensate with **`4x 22 uF 25 V` local MLCC hot loop + per-buck shielded `0.47..0.68 uH` DM input choke (`35..42 dB @ 600 kHz`) + staggered `f_sw` (`600/800 kHz`)**. `L = 1.2 uH` (`I_SAT >= 25 A`), `< 10.0 mm` from `VSYS_5V0`, ripple `< 50 mVpp`, PDN `Z_target = 3.33 mOhm`. | `D-18`; `pcb-power` 2A; `EMC-R12-G3-01` |
| Auxiliary `3.3 V` PoL rails | 2x TI **`TPS566238`** (`6 A` **FCCM forced-PWM**, `~$0.90` ea, prevents Eco-mode PFM spurs into `U_CLK_B`; `PCB-A` NVMe/fans, `PCB-B` NVMe/`U_CLK_B`). | `D-18`; `pcb-power` 2C |
| Inter-board `12 V` feed (`J_PWR_INT`) | **6-pin `>= 25 A` rated** connector (`3x +12V, 3x GND`, 16 AWG short interleaved harness, about `65 mm`, Micro-Fit+ 6-pin, RA `<= 10 mm` Z). Both headers sit on the top edge, one above the other (`D-37`). `PCB-B`: `115.5 W` cont / `171.3 W` pk (`61%` SF). | `pcb-power` G1-F4; `ARCH-G3-05` |
| Anti-backfeed (`VDDIO_*`) | All SOM pull-ups and SOM-side level-shifters MUST tie ONLY to SOM reference pins `VDDIO_1V8` (`P28`), `VDDIO_G0` (`P29`), `VDDIO_G3` (`P27`), `VDDIO_G4` (`P26`). | `docs/toruscore_a4_spec.md` Sec. 2.3 |
| Split 100 MHz REFCLK domains | **Domain A (Host CC):** `PI7C9X3G808GP` integrated Gen 3 buffer -> `M0..M3 PHY0` (2x spare `J_INT1` pairs AC-coupled `100 nF 0402`; backup `$1.50` 1:4 Gen 3 buf if `DS43471` limits drive). **Domain B (Local AXLink/NVMe):** **Abracon `AK7HBF1-100.0000T2`** (`<= 80 fs` RMS HCSL, `~$5.00`) + **`2x Renesas RC19008A`** (`1:8`, `~6 fs` additive, native `85 Ohm` LP-HCSL, `~$3.00` ea -> `7/8` `PCB-A`, `6/8` `PCB-B`). **NEVER merge Domains A & B into one `RC19013AGNG` (`P4 VETO`).** Cascaded jitter = **`85.9 fs RMS <= 150 fs`** (`64.1 fs` / `42%` margin). Damped LC VDD filters on XO + buffers. | `D-18`; `SI-12-03`; `[MODEL][TO-VERIFY]` AX-4, `DS43471` |

### 1.2 Mechanical, Thermal, and Regulatory Requirements (Dual Units)

| Parameter | Metric Value | Imperial Value | Source / Tag |
| :--- | :--- | :--- | :--- |
| Form factor | PCIe CEM 5.1 FHFL Dual-Slot sandwich | Pitch `1600.0 mil` (`40.64 mm`) | `docs/toruscore_a4_spec.md` Sec. 7 |
| `PCB-A` outline & thickness | `312.00 x 111.15 mm` stepped **PCI-SIG PCIe CEM Rev. 4.0/5.0/5.1 x16** (`X_B1 = 45.65 mm`, key notch `56.20..58.10 mm`, `12.75 mm` bottom step, `0.70 x 4.20 mm` std / `0.70 x 3.20 mm` short PRSNT pads `A1/B17/B31/B48/B81`, `0.200 mm` notch edge rule), **`1.57 +/- 0.13 mm`** nominal dielectric (`1.64 mm` Cu-to-Cu) | `12283.5 x 4376.0 mil`, **`61.8 +/- 5.1 mil`** | `D-23`; `pcb-dfm-ipc` G1-F1 |
| `PCB-B` outline & thickness | `245.00 x 98.00 mm`, `1.57 +/- 0.13 mm` dielectric (origin `X_global = 63.00`, `Y_global = 13.00 mm`, cutout `Z_B4_KO` clears `12V-2x6`) | `9645.7 x 3858.3 mil`, `61.8 +/- 5.1 mil` | `pcb-architect` ARCH-G3-04; `D-23` |
| Primary-side Z-height | **`33.32 mm` nominal** (`33.46 mm` incl. KiCad STEP outer Cu; `<= 34.79 mm` CEM limit, **`1.33..1.47 mm` margin**): `1.57` `PCB-A` + `5.29` `M0/M1` + **`17.80` central heatsink** + `5.29` `M2/M3` + `1.57` `PCB-B` + **`1.80` `PCB-B` backplate** (w/ `1.35 mm` CNC SMD pocket) | **`1311.8 mil` nom** (`<= 1369.7 mil`) | `pcb-architect` ARCH-G3-01; `D-23` |
| Secondary-side Z-height (`PCB-A`) | **`2.55 mm`** (`1.00 mm` Al 6061-T6 + `0.10 mm` Kapton @ `Z = -2.55..-1.45` clearing `B.Cu` `0805` caps + `J_SWD` window; CEM limit `2.67 mm`, `0.12 mm` margin); under-BGA MLCCs strictly `0402/0201` (`<= 0.55 mm`) | `<= 100.4 mil` (`<= 105.1 mil` limit) | `pcb-si-pi` SI-G3-01; `D-23` |
| SOM inductor pocket depth | **`3.85 mm`** deep / **`1.80 mm`** shallow in C1100 Cu coldplates (w/ `0.15 mm` Kapton liner) -> **`0.86 / 0.85 mm` clearance** (`MECH-1`: deep opposite shallow, `12.15 mm` core) | **`151.6 / 70.9 mil`** | `pcb-power` G3-F1; `D-22` |
| Flatness (bow & twist) | `<= 0.50%` global; `<= 0.10 mm` local under `78.00 x 78.00 mm` LPCAMM2 compression footprint | `<= 3.94 mil` local under `3070.9 x 3070.9 mil` | `pcb-dfm-ipc` G1-F4 |
| Thermal budget (`TorusCore-A4`) | `~185 W` typ / **`~220 W` nom max (`233 W` WC corner)**, `T_TTPmax <= 80 C`, **central C1100 Cu VC (`2x 1.20 mm` plates) + `44` zipper/skived fins (`13.40 x 0.15 mm`, `s_fin = 1.71 mm`, `80.0 x 176.0 mm`, clear of RA MCIO 4i & PCIe CEM `12.75 mm` step per `D-24`, `D-29`)** -> **`R_th,sa = 0.1337 C/W`**, **`dP = 24.82 mmH2O`** at `22 CFM` -> Mode A **`T_TTP = 74.1 C` (`200 W`) / `76.3 C` (`215 W`) / `78.7 C` (`233 W`) @ `45 C`**. Quiet Mode B1 **`2x Sanyo Denki San Ace 40 9GA0412P3J01` (`40x40x28 mm`)** via `STM32G030C8T6` `25 kHz` PWM: `27.7 dBA` idle, `37.1 dBA` decode, `42.8 dBA` (`200 W`, `30 C`), `47.3 dBA` (`215 W`, `35 C`), `53.5 dBA` (`215 W`, `45 C`, `85%` PWM); Mode B2 **`1x San Ace B97 9BMB12P2S01` (`97x97x33 mm` blower)**. All values are model results `[MODEL]`; 3D CFD (`THM-1`) is open. **3D model on every footprint: `438/438` `PCB-A`, `186/186` `PCB-B`**. Rev. 1.7 with the losses of grille, intake and SSD heatsinks: `76.9 C` (`200 W`, `30 C`, `45.9 dBA`), `78.3 C` (`215 W`, `35 C`, `49.9 dBA`), rated inlet `42 C`. SolidCraft assembly: see `docs/thermal_cooling_design_a4.md` Section 0. | `80.0 x 176.0 mm` (`3149.6 x 6929.1 mil`) | `D-12, D-16, D-22, D-24, D-25, D-26, D-29`; `docs/thermal_cooling_design_a4.md` |
| Surface finish | **Rev-1 Prototype:** Full-board **ENIG** (`Ni 3..6 um`, `Au 0.05..0.10 um`, IPC-4552B) including edge fingers + **`30 deg` beveling** (JLCPCB gold-finger option, zero hard-gold tooling fee, ~10..20 insertions). **Production:** selective hard electrolytic gold (`Au >= 0.76 um / 30 uin` over `Ni 2.54..3.81 um / 100..150 uin`) + `20 deg +/- 5 deg` double chamfer on same Gerber. | `118..236 uin` Ni / `2..4 uin` Au body; `30 uin` Au fingers (prod) | `D-14`; `pcb-dfm-ipc` `[MODEL][TO-VERIFY]` |
| Solder mask / Silkscreen | **Green LPI** (`0.102 mm` web, `0.051 mm` min dam; rev-1 debug visibility); white silk (`>= 0.15 mm` stroke, `>= 1.00..1.27 mm` height) | `4.0 mil` web, `2.0 mil` min dam; `5.9 mil` stroke, `39..50 mil` height | `pcb-dfm-ipc`; `pcb-architect` |
| Safety / Environment | IEC 62368-1 ES1 / PS3 (`> 100 W` -> **UL 94V-0** laminate and insulator mandatory); Pollution Degree 2; RoHS 3 / REACH; `0..45 C` server / `0..35 C` workstation, `-20..70 C` storage, `10..85% RH` non-condensing | N/A | `pcb-dfm-ipc` G1-F3; `pcb-architect` |

### 1.3 Written "It Works" Criteria

1. **Stage 1 (`PCB-A` Standalone Bring-Up, 2x A256S `M0, M1`):** All power rails within `+/-3%` DC and `< 50 mVpp` ripple under `0..15 A` step load; eFuse inrush controlled; `< 0.1 V` backfeed on unpowered SOM `VDDIO_*` pins; `12V-2x6` cable-sense inhibits startup on `< 300 W` cables. A Z370 host (PCIe 3.0 x4 slot) and a Gen 4 host enumerate `PI7C9X3G808GP`, `M0`, `M1` with zero AER errors. `M0 <-> M1` AXLink 1.0 trains at 32 GT/s x4 error-free for 24 h. 128 GB SOM boots from `PHY3` M.2 2230 NVMe (or confirmed G0 fallback).
2. **Stage 2 (`TorusCore-A4` Sandwich, 4x A256S `M0..M3` + `TorusBridge_A4`):** 4-node Ring (`M0-M1-M3-M2-M0`) trains at 32 GT/s x4 across `J_INT2` and the ring contacts of the bridge with zero downgrades; all 4 SOMs enumerate via `PI7C9X3G808GP` (`J_INT1`). Continuous 24 h `~220 W` soak holds `T_TTP <= 80 C` (`T_j < 100 C`) and `PI7C9X3G808GP` within `80 C` operating junction budget. Achieves `>= 85%` of analytical LLM decode/prefill targets.
3. **Stage 3 (two cards):** two Dual-Slot cards mount at `40.64 mm (1600.0 mil)` pitch without interference and run as two independent AXLink rings of four modules, with the host sharing the requests. **`TorusCore-A8` (one 8-node ring, `1 TB` for one model, `TorusBridge_A8`) is a proposal, pending Axera approval (`D-38`).**

### 1.4 System Block Diagram (ASCII)

```text
[HOST PCIe x16 SLOT] (Gen 3 x4 .. Gen 5 x16; +12V_SLOT <= 66W; +3V3_AUX; Host 100MHz CC)
  |  |
  |  +-- (ISOLATED +12V_SLOT -> 2A/4A eFuse & +3V3_AUX) ---------+
  v                                                             v
+-----------------------------------+  I2C/SPI/JTAG    +-----------------------------------+
| DIODES PI7C9X3G808GPCHFCEX        |<---->[Cfg/Mgmt]  | PCB-A CONTROL, CLOCK & USB-C I/O  |
| PCIe 3.1 Gen 3, 8-Port / 8-Lane   |  (0.95V + 1.8V)  | - Switch VRMs (+12V_SLOT, ~2.9W)  |
| x4 Up + 4x x1 Down, 196-HFCBGA    |                  | - U_MCU (STM32G0 / RP2040)        |
| 15x15mm, DS43471 (ZERO NDA)       |                  | - Bracket USB-C + ESD <=1pF + CMC |
+-----------------------------------+                  | - USB 2.0 4:1 Mux + UART 4:1 Mux  |
  |       |            \                               | - U_CLK_A (1:12 85R LP-HCSL)      |
  |Gen3x1 |Gen3x1       \ Gen3 2x x1 + AC-coupled      | - Local <=80fs 100MHz XO (AXLink) |
  |       |              \ REFCLK (2 lanes spare)      +-----------------------------------+
  |       |               +------------------> [J_INT1: MCIO 4i (X=65..95mm, PCB-A)]
  |       |                                        || ~70mm Twinax 85R (2 mates)
  v       v                                        vv
+------------------+  AXLink 32GT/s  +------------------+   [J_INT1_B: MCIO 4i (PCB-B)]
| M0: A256S SOM    |<====(PHY1)=====>| M1: A256S SOM    |      |       |       |
| (PCB-A, LPCAMM2) | 85R, L6/L3      | (PCB-A, LPCAMM2) |      |Gen3x1 |Gen3x1 |100MHz
| PHY0: Gen3 x1    | <=45mm, 220nF   | PHY0: Gen3 x1    |      |       |       v
| PHY3->M.2 2230   |                 | PHY3->M.2 2230   |      |       |  [U_CLK_B 1:12]
+------------------+                 +------------------+      v       v  (85R LP-HCSL)
   ^          |                         ^          |     +------------------+  AXLink 32GT/s  +------------------+
   |5V 20A    |PHY2 (<=25mm)            |5V 20A    |PHY2 | M2: A256S SOM    |<====(PHY1)=====>| M3: A256S SOM    |
[PoL_M0]   [J_INT2: MCIO 4i]         [PoL_M1]  [J_BRG_A] | (PCB-B, LPCAMM2) | 85R, L6/L3      | (PCB-B, LPCAMM2) |
   ^          || ~70mm 32GT/s           ^      (MCIO 4i) | PHY0: Gen3 x1    | <=45mm, 220nF   | PHY0: Gen3 x1    |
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

> Rev. 1.7: every `MCIO 4i` block and every cable in this diagram is now a row of edge contacts and a bridge PCB (`D-34`). The links and their numbers are the same.

### 1.5 EMC Control Plan - Part I (Standards, Margins, Threat Matrix)

Target **Class B** composite limits (covers both residential ATX workstations and 4U servers):

| Domain | Standard | Band | Class B Limit | Target Margin |
| :--- | :--- | :--- | :--- | :--- |
| Conducted Emissions (Host AC via PSU) | FCC 15.107 / EN 55032 Class B | `0.15..30 MHz` | `66..56` / `56` / `60 dBuV` QP (`56..46` / `46` / `50` AVG) | `>= 6 dB` |
| Radiated Emissions (< 1 GHz) | FCC 15.109 / EN 55032 Class B | `30..1000 MHz` | `29.5 dBuV/m` (`30..230`), `35.5 dBuV/m` (`230..1000`) QP @ 10 m | `>= 6 dB` |
| Radiated Emissions (> 1 GHz) | EN 55032 (`<= 6 GHz`) / FCC 15.33 (`<= 40 GHz`) | `1..3 / 3..40 GHz` | `50 / 54 dBuV/m` AVG, `70 / 74 dBuV/m` PK @ 3 m | `>= 6 dB` |
| External Cable CM Current | Derived Class B (1 m cable @ 50 MHz) | `30..250 MHz` | `<= 5.06 uA` (`14 dBuA`) | `>= 6 dB` (`<= 2.5 uA`) |
| ESD Immunity | EN 55035 / IEC 61000-4-2 | `0.8 ns` edge | `+/-4 kV` contact (`15 A`), `+/-8 kV` air (`30 A`), Crit. B | `+/-5 kV / +/-10 kV` precomp |
| RF / EFT / Surge Immunity | IEC 61000-4-3 / -4-6 / -4-4 / -4-5 | `150 kHz..6 GHz` | `3 V/m` & `3 Vrms` (Crit. A); EFT `+/-1 kV` AC / `+/-0.5 kV` sig; Surge `+/-2/1 kV` (Crit. B) | Representative chassis test |

**Test Configurations:** (1) Single `TorusCore-A4` + `TorusLoop-A4` + `1 m` USB-C cable in ATX workstation (blower); (2) Dual `TorusCore-A8` + `2x TorusBridge-A8` (`40.64 mm` pitch) in 4U server chassis (passive) and ATX workstation under full `220..235 W/card` All-Reduce + DMA load.

**Primary Emission Sources:** (a) 32 GT/s AXLink 1.0 (`16 GHz` Nyquist, `~12..15 ps` edge); (b) 8 GT/s PCIe Gen 3 host (`4 GHz` Nyquist); (c) 100 MHz Gen 5 LP-HCSL clock tree harmonics; (d) 4x 20 A + 2x 6 A buck SW nodes (`dv/dt ~ 2..5 V/ns`, `600 kHz`); (e) capacitive coupling from `AX8860P` (`1.65 GHz`) / LPDDR5X (`8533 Mbps`) into shared heatsink and backplates.

### 1.6 EMC Control Plan - Part II (Grounding, Bonding, I/O, Shielding)

1. **Unified Solid `0V/GND` Plane:** Single unbroken `GND` reference on both `PCB-A` and `PCB-B`. Zero `GND` splits under any fast signal, clock, connector, or between `+12V_SLOT` and `+12V_AUX` (isolate only the `+12V` copper islands).
2. **Bracket `CHASSIS_GND` Bond (`X = 0..15 mm` / `0..591 mil`):** Bond unpainted nickel/tin-plated PCIe bracket to `CHASSIS_GND` at both mounting ears; bond `CHASSIS_GND` to `PCB-A` unified `0V` at **one concentrated low-Z I/O cluster** (`L/W <= 3:1`, `>= 4` parallel points beside USB-C, with `0 Ohm` default / `4x 10 nF 1 kV` DNP tuning pads). No random multipoint chassis bonds at the card tail (`X = 312 mm`).
3. **Anti-Top-Hat Multipoint `0V` Bonding (Heatsink & Backplates):** Bond shared central heatsink and **both Kapton-insulated backplates** to `PCB-A`/`PCB-B` `0V` via **6 to 8 distributed nickel-plated conductive screw bosses** (`>= 6.0 mm / 236 mil` dia, cutting windows in Kapton/Formex liner at boss pads stitched with `>= 6` vias each). Add EMI spring contacts near `PI7C9X3G808GP` / bracket perimeter (`<= 15 mm` target spacing).
4. **Bracket USB-C ESD & CM Filter:** Flow-through ultra-low-C TVS (`<= 0.5..1.0 pF`, `>= +/-15 kV` air / `+/-8 kV` contact, e.g. `TPD4E05U06`) `<= 3.0 mm (118 mil)` from receptacle with zero stub + `90 Ohm` USB 2.0 CM choke (`Z_CM >= 90..120 Ohm @ 100 MHz`) downstream within `<= 10 mm` + `VBUS` ferrite/TVS/`100 pF||1 nF` + `360-deg` conductive EMI gasket to bracket (`Z_T <= 5 mOhm`).
5. **Board-to-board links (Rev. 1.7, `D-34`):** the bridge PCB has no cable and no shield. Every third contact is GND, all bridge signal layers lie between GND planes, and the sockets stand on the edge of the closed duct. The MCIO text below is kept for the Rev. 1.6 history. **MCIO 4i Shield Termination:** Continuous `360-deg` unmasked `L1 GND` land soldered to every MCIO shell/hold-down tab (`<= 1.0 mm / 39.4 mil` via pitch, `L_mount < 0.5 nH`); PCIe 5.0/6.0 certified twinax cables with `360-deg` metallic backshells at both ends (zero pigtails); unbroken anti-pad copper webs across pin rows.
6. **Reconciled `20H` & Perimeter Fence:** Do **NOT** pull back `PWR` planes by `20H` (keeps interplane C; standard `0.508 mm / 20 mil` edge pullback). Apply `20H` (`>= 2.0 mm / 79 mil`) as a fast-signal-to-edge keep-out. Perimeter GND fence: staggered dual-row vias at `2.0..2.5 mm (79..98 mil)` inline pitch (`1.0..1.25 mm` effective staggered pitch) plus `<= 5.0 mm (197 mil)` open-field GND stitching grid. **Zero ferrite beads on any multi-Gbit/s SerDes or `VSYS_5V0` rail.**

### 1.7 Risk Register (Summary)

| ID | Risk | L / I | Mitigation / Plan B |
| :--- | :--- | :---: | :--- |
| **R-01** | AXLink 1.0 SDK capped at 4 nodes/domain (`AX-1`) | Poss / High | Built-in Plan B: 2x `TP=4` AXLink rings + `PP=2` via Switchtec PCIe (`< 30 us/tok` even on PCIe 3.0 x4). |
| **R-02** | `PHY0` EP x4 conflicts with `PHY1` AXLink x4 (`AX-2`) | Poss / Crit | Blocking G0 item; verify on 2x A256S devkits at G1 before schematic freeze. Plan B: `PHY3` host + 3D Cube `Q_3` (if `AXCL` supports). |
| **R-03** | 128 GB SOM cannot boot from `PHY3` NVMe (`AX-3`) | Poss / High | First cards use 32 or 64 GB SOMs. Other fallbacks: QSPI NOR + PCIe/network boot or 64 GB eMMC SOMs for rev-1 bring-up. |
| **R-04** | Dual-Slot Z overrun / inductor clash | Closed in Spec | `17.80 mm` heatsink + `1.80 mm` backplate (`1.41 mm` margin); `3.80 mm` pockets (`0.96 mm` clearance). |
| **R-05** | 32 GT/s channel closure (`J_INT2` 240 mm) | Closed in Spec | Relocated `J_INT2`/`J_INT2_B` above `M0`/`M2` (`<= 25 mm/board`, `60 mm` total). The `60 mm` premise is not met by the Rev. 1.6 placement (`F-14`). Rev. 1.7 routed copper with the bridge: worst `SDD21 = -26.8 dB` nom / `-29.7 dB` WC against 28 dB. (`D-14, D-30, D-34`) |
| **R-06** | `PI7C9X3G808GPCHFCEX` & LPCAMM2 socket supply | Low / Med | **CLOSED (Rev 1.1):** ~460 pcs `PI7C9X3G808GPCHFCEX` in stock DigiKey; ~190-329 pcs `CMM5C1001001A` / `2513067-1` in stock Mouser/DigiKey (`D-12, D-13`). |
| **R-07** | `PI7C9X3G808GP` `DS43471` ball-map ingestion & rail review | Low / Med | Public PDF `DS43471` (no NDA). Parse exact 196-ball grid & `0.95 V / 1.8 V` VRM in next session before schematic freeze. |
| **R-08** | SOM `VDDIO_*` backfeed corrupting `BOOTMODE` | Poss / High | Strict `VDDIO_*` (`P26..P29`) pull-up rule + DNP 0-Ohm isolation jumpers on rev-1. |
| **R-09** | LPCAMM2 warpage / BGA solder joint faults | Poss / High | `<= 0.50%` bow/twist, VIPPO Type VII, rigid backplates, automated SMT + 100% X-ray, rev-1 bring-up with 32 GB SOMs. |

---

## 2. Net Classes and Constraints (All 13 Classes)

| Class ID | Example Nets | Z0 / Zdiff & Tol | I_max | Min Width / Intra-Space (mm / mil) | Inter-Class Space (mm / mil) | Skew / Stub Limit | Layers & Return |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `NC_GND` | Unified `GND` | Solid low-Z | `<= 30 A` ret | Positive solid planes (`1 oz / 35 um` or `1/2 oz` ref) | `0.508 mm` (`20.0 mil`) edge | Zero splits under HS/CLK | Dedicated GND layers |
| `NC_AXLINK_32G` | `M0..M3 PHY1/PHY2` (32 pairs/card) | `85 Ohm +/-10%` (`RL = -26.4 dB`) | `< 20 mA` | `0.127 / 0.178 mm` (`5.0 / 7.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.635 mm` (`25.0 mil`); `>= 1.5 mm` TX/RX guard on `L6`; `>= 0.762 mm` to CLK/SW | `<= 0.10 mm` (`3.94 mil`); stub `<= 0.250 mm` (`9.8 mil`) | **Unified 8L: ALL `PHY2` TX/RX + `PHY1` TX on stubless `L6`; `PHY1` RX on `L3` (16-via BD outside dense grid, or planar `L6` if `AX-5` clears).** No microstrip `> 3..5 mm`. Paired GND vias `<= 0.80 mm`. |
| `NC_PCIE_G3_8G_HOST` | Edge x4 <-> `PI7C9X3G808GP` <-> `M0..M3 PHY0` (16 diff pairs total) | `85 Ohm +/-10%` diff | `< 20 mA` | `0.120..0.127 / 0.165..0.178 mm` (`4.7..5.0 / 6.5..7.0 mil`) | `>= 0.508 mm` (`20.0 mil`); `>= 0.762 mm` to CLK/SW | `<= 0.15 mm` (`5.91 mil`); zero backdrill needed | **Unified 8L inner stripline `L3`**, GND ref (`L2 GND1` + `L4` solid GND flood under `L3` HS), GND vias `<= 1.0 mm` (`39.4 mil`). |
| `NC_PCIE_G3_8G` | `M0..M3 PHY3` <-> M.2 2230 NVMe | `85 Ohm +/-10%` diff | `< 20 mA` | `0.120..0.127 / 0.165..0.178 mm` (`4.7..5.0 / 6.5..7.0 mil`) | `>= 0.400 mm` (`15.7 mil`) | `<= 0.15 mm` (`5.91 mil`); zero backdrill needed | Inner stripline `L3`, solid GND ref, `220 nF 0201` TX AC-cap. |
| `NC_CLK_100M_HCSL` | Host CC, local XO, `U_CLK_A` (10p), `U_CLK_B` (8p) | **`85 Ohm +/-10%` diff locked** (`100 Ohm` only if `AX8860P` mandates) | `< 20 mA` | `0.127 / 0.178 mm` (`5.0 / 7.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.762 mm` (`30.0 mil`) to HS/SW; `>= 0.508 mm` (`20 mil`) inter-CLK | `<= 0.05..0.10 mm` (`2..4 mil`) intra; flight skew `<= 3.5 ns` vs `12 ns` CC | Buried stripline `L3` (shielded `L2 GND1` + `L4` GND flood), 1:1 point-to-point, zero stubs. |
| `NC_USB2_90D` | USB-C <-> 4:1 Mux <-> `M0..M3 USB_DP/DM` | **`90 Ohm +/-10%` diff** | `< 20 mA` | `0.102 / 0.152 mm` (`4.0 / 6.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.380 mm` (`15.0 mil`) | `<= 0.15 mm` (`5.91 mil`); zero mux stubs | Over solid GND; TVS `<= 3.0 mm` from port + `90 Ohm` CMC. |
| `NC_QSPI_50SE` | `PI7C9X3G808GP` optional SPI/I2C cfg | **`50 Ohm +/-10%` SE** | `< 25 mA` | `0.127 / 0.254 mm` (`5.0 / 10.0 mil`) `[MODEL][TO-VERIFY]` | `>= 0.380 mm` (`15.0 mil`) (`>= 2w..3w`) | Total `<= 30.0 mm` (`1181 mil`); `22..33 Ohm` series | Inner/outer over solid GND. |
| `NC_SW_NODE` | 4x 20 A + 2x 6 A + `PI7C9X3G808GP` `0.95/1.8 V` `SW`/`BOOT` | Min C & L (`16..30 V` peak) | `20.0 A` peak | Short `L1`-only copper (`<= 25..40 mm^2`) | `>= 0.254 mm` (`10.0 mil`) bare A6; `>= 15.0 mm` (`591 mil`) to MCIO | Hot loop `<= 1.5..5.0 mm` (`<= 2.0 nH`) | `L1` only; zero vias; unbroken `L2 GND1` beneath; zero HS/CLK in vertical shadow. |
| `NC_PWR_5V_SOM` | `+5V0_M0..M3` -> 82-pin `VSYS_5V0` | PDN `Z_target = 3.33 mOhm` | `10 A` cont / `15 A` pk / `20 A` rated | **`30 mm` pour (`L1 1 oz + L4 0.5 oz = 1.5 oz` eff)** -> `0.114 mOhm`, `1.71 mV @ 15 A` | `>= 0.254 mm` (`10.0 mil`) | Center-fed, `< 10.0 mm` (`394 mil`) from inductor; `0.011 W` cont | `L4` local top-strip island + `L1` pour, `>= 20` power vias. |
| `NC_PWR_12V_AUX` | `12V-2x6` -> `>= 25 A` eFuses -> PoLs + `J_PWR_INT` | N/A | `20.6 A` cont / `31.0 A` pk (`PCB-A`); `10.5 / 15.5 A` (`PCB-B`) | **`20 mm` pour (`L1 1 oz + L8 1 oz + L5 0.5 oz = 2.5 oz` eff)** -> `0.202 mOhm`, `6.26 mV @ 31 A` pk | **`>= 0.508 mm` (`20.0 mil`) to `NC_PWR_12V_SLOT`** | `>= 20` power vias at `12V-2x6`; `0.085 W` cont (`< 2 C` rise) | `L5` local power zone + `L1/L8` parallel entry pours. |
| `NC_PWR_12V_SLOT` | Edge finger `+12V_SLOT` -> `2 A/4 A` eFuse -> `PI7C9X3G808GP` VRMs | N/A | `0.54 A` cont / `0.82 A` pk | `>= 1.50 mm` (`59.1 mil`) | **`>= 0.508 mm` (`20.0 mil`) to `NC_PWR_12V_AUX`** | Never tied to `+12V_AUX` | Dedicated island on `L5` (`PCB-A`). |
| `NC_PWR_LOW_V` | `+3V3_STBY`, `+3V3_NVME`, `PI7C9X3G808GP` **`0.95 V / 1.8 V`** (`DS43471`), `VDDIO_*` | Per `DS43471` | `0.05..6 A` | `>= 0.508 mm` (`20.0 mil`) or local plane | `>= 0.254 mm` (`10.0 mil`) | `VDDIO_*` pulls/level-shifters only | Local pours / `L4`/`L5` islands. |
| `NC_CTRL_DEFAULT` | I2C, UART, `SYS_RSTN`, `BOOTMODE*`, `PRSNT_N`, Fan PWM, LEDs | Uncontrolled | `< 0.1 A` | `0.150 / 0.150 mm` (`5.9 / 5.9 mil`) | `>= 0.254 mm` (`10.0 mil`) | Continuous GND ref | Non-HS signal layers; avoid SW shadow. |

**Mandatory `220 nF 0201` TX AC-Coupling Rule (`HS-R12-01` fix):** Place discrete `0201` `220 nF` X5R/X7R low-ESL caps side-by-side on `L1` (`<= 5.0 mm` from TX pins, never duplicated on RX). Cut a unified rectangular void in `L2 (GND1)` beneath both pads (`~0.80 x 0.80 mm / 31.5 x 31.5 mil`) **AND place a dedicated local via-stitched GND reference patch on `L3`** (`>= 4` perimeter GND vias `<= 0.80 mm` to `L2` -> **`h_eff = 0.2146 mm / 8.45 mil`**, `Z_diff ~ 85..88 Ohm`, eliminating the `155..165 Ohm` inductive spike to `L4`!). Keep ALL `L3` signal traces out of this patch; keep solid `L4` GND flood beneath. Confirm `SDD11 < -20 dB @ 24 GHz` in 3D EM.

---

## 3. Stack-Up, Materials, Loss Budgets, Backdrill Matrix, and PDN

### 3.1 Low-Cost Laminate Lock (`D-14`, `D-30`)
Both carriers use the **8-layer `JLC08161H-3313` pool stack-up** with through windows under the SOM (`D-31`). Nan Ya `NP-175F` (TG170) is the cost baseline pending coupon qualification.

- **Material data:** `3313` layers `Dk 4.1`, `Df 0.016`; cores `Dk 4.3`, `Df 0.015` at 10 GHz (supplier table). Loss at 16 GHz: `0.080 dB/mm` nominal, `0.096 dB/mm` worst case `[MODEL][TO-VERIFY on FAB-1/2]`.
- **Procurement limits for A4 (`D-46`), at 16 GHz:** bridge `0.050 dB/mm` maximum (low-loss laminate, Dk about `3.6`), carriers `0.090 dB/mm` maximum (standard laminate, checked on a coupon). Alternative with a standard bridge: carriers `0.080 dB/mm` maximum. No current price includes a loss guarantee. The previous `S1000-2M` estimate (`0.091 / 0.109 dB/mm`) cannot be used as a qualified fallback.
- **Unpriced alternatives:** Get a separate quote before changing to a special laminate. See the [channel options](docs/simulations/signal-integrity.md#lowest-cost-qualification-path).
- **Coupon:** VNA Delta-L and TDR coupon on the panel rail, plus an IBIS-AMI check, remain mandatory.

Online quotes of 2026-12-29 for 5 pieces, 8 layers, 1.6 mm, ENIG, filled and capped vias, without shipping and VAT:

| Supplier and material | PCB-A | PCB-B | Both, 5 sets |
| :--- | ---: | ---: | ---: |
| JLCPCB TG155 | `$187.98` | `$176.20` | `$364.18` |
| JLCPCB TG170 | `$192.72` | `$180.51` | `$373.23` |
| **JLCPCB `NP-175F` TG170 (selected)** | **`$197.46`** | **`$184.82`** | **`$382.28`** |
| JLCPCB `S1000-2M` | `$253.82` | `$238.16` | `$491.98` |
| PCBWay Tg170 | `$968.74` | `$733.59` | `$1,702.33` |

- **Glass-Weave & Copper:** `3313` prepreg + mandatory **`10 deg` routing angle** (`7.81 mm` sweep over `45 mm` -> `< 1.8 ps` skew). **`1 oz (35 um)` outer / `0.5 oz (15.2 um)` inner finished** (zero `2 oz` surcharge).
- **Mandatory Southern `+12V_AUX` `L8 1 oz` Busbar (`DFM G2-R1`, `PWR G2`, `SI-12-01`):** Route continuous **`>= 20..30 mm` wide `1 oz` `+12V_AUX` busbar on `L8`** stitched every `15..20 mm` to `L5 (0.5 oz)` strictly in the southern corridor (`Y = 20..55 mm`), branching vertically into `PoL_M0..M3` (`51..59 mV` pk @ `85 C`, `0.33..0.42 W` cont). Guarantees `L5` is **100% solid GND** (`>= 1.50 mm` halo) under ALL `L6` 32 GT/s traces! Stitch `L4/L5` PWR-island perimeters (GND side) at `<= 2.50 mm` (`98.4 mil`).

### 3.2 Unified Symmetric 8-Layer Stack-Up for BOTH `PCB-A` and `PCB-B` (`JLC08161H-3313`, `1.574 mm / 62.0 mil` Cu+Diel)

| Layer | Type / Function (`PCB-A` & `PCB-B`) | Cu Weight / Glass | Thick mm (mil) | Dk | Role & Reference Rule |
| :---: | :--- | :--- | :---: | :---: | :--- |
| Mask | Top LPI Green (absent on edge fingers) | LPI `~0.015..0.030` | `0.020 (0.79)` | `3.8` | Standard Green (lowest cost) |
| **L1** | Comp / `<= 3..5 mm` escape / `+5V0_Mx` & `+12V_AUX` pours | `1 oz` (`35.0 um`) | `0.0350 (1.38)` | - | `220 nF 0201` TX caps; zero HS `> 5 mm` |
| D1 | `3313` Prepreg x1 | `3313` spread | `0.0994 (3.91)` | `4.1` | Refs L1 |
| **L2** | **`GND1` (Solid)**; void under 0201 AC caps & edge fingers | `0.5 oz` (`15.2 um`) | `0.0152 (0.60)` | - | Unbroken ref for L1, L3 |
| D2 | Core / Prepreg | `3313` class | `0.1000 (3.94)` | `4.1` | L3 stripline spacing |
| **L3** | **Signal 1: PCIe Gen 3 (`8 GT/s`), `100 MHz` REFCLK, ctrl, `PHY1` RX** | `0.5 oz` (`15.2 um`) | `0.0152 (0.60)` | - | Zero BD on G3/CLK; 16-via BD on `PHY1` RX (or planar L6) |
| D3 | Core | `NP-175F` | `0.3568 (14.05)` | `4.3` | Thick symmetric core |
| **L4** | **`PWR1` (`+5V_M0/M1` or `M2/M3`, `+3V3_NVME`) + SOLID `GND` flood** | `0.5 oz` (`15.2 um`) | `0.0152 (0.60)` | - | **Solid GND everywhere under `L3` HS/CLK!** |
| D4 | Center Core | `NP-175F` | `0.3664 (14.43)` | `4.3` | Isolates PWR1 / PWR2 (`JLC08161H-3313` synced w/ `kisi` configs) |
| **L5** | **`PWR2` (`+12V_AUX` / isolated `+12V_SLOT`) + SOLID `GND` flood** | `0.5 oz` (`15.2 um`) | `0.0152 (0.60)` | - | **Solid GND everywhere under `L6` 32 GT/s!** `>= 0.508 mm` rail gap |
| D5 | Core | `NP-175F` | `0.3568 (14.05)` | `4.3` | Mirrors D3 |
| **L6** | **Signal 2 (STUBLESS): ALL 32 GT/s (`PHY2` + planar `PHY1` TX/RX)** | `0.5 oz` (`15.2 um`) | `0.0152 (0.60)` | - | **`0.250 mm` stub! `0.50 mm` GND guard (`<= 1.0 mm` vias)** |
| D6 | Core / Prepreg | `3313` class | `0.1000 (3.94)` | `4.1` | Mirrors D2 |
| **L7** | **`GND2` (Solid)**; void under L8 edge fingers | `0.5 oz` (`15.2 um`) | `0.0152 (0.60)` | - | Unbroken ref for L6, L8 |
| D7 | `3313` Prepreg x1 | `3313` spread | `0.0994 (3.91)` | `4.1` | Mirrors D1 |
| **L8** | Bot `GND` Flood / PCIe Edge Finger (`PCB-A`) / `0402/0201` decap / `+12V_AUX` pour | `1 oz` (`35.0 um`) | `0.0350 (1.38)` | - | Parallel `12V` entry pour (`2.5 oz` eff) |
| Mask | Bot LPI Green (absent on edge fingers) | LPI `~0.015..0.030` | `0.020 (0.79)` | `3.8` | Standard Green (lowest cost) |

**Track geometry for `NP-175F` (model):** 85 Ohm pairs `0.140 / 0.180 mm` on L3/L6 and `0.160 mm` on outer layers; SFP+ 100 Ohm `0.110 / 0.274 mm`; USB 90 Ohm `0.125 mm`. Coupled runs compute to about `84.5 Ohm`.

*(Exact Cu+diel total = `1.5736 mm / 62.0 mil`, centered inside `1.57 +/- 0.13 mm` PCIe CEM tolerance! Exact `85 Ohm +/-10%` W/S to be locked from JLCPCB impedance calculator / 2D field solver in `FAB-1`.)*

### 3.3 Channel Loss Budgets & Via Stub / Backdrill Matrix

- **32 GT/s AXLink 1.0 (`16.0 GHz` Nyquist), routed copper with `TorusBridge_A4`, `NP-175F`:**
  - Cross-board, 16 lanes: worst `-26.8 dB` nominal (`+1.2 dB` vs 28 dB C2C) and `-29.7 dB` worst case (`-1.7 dB`, 8 lanes over). Longest lane `128 mm` of carrier copper.
  - On-board, longest lane `149 mm`: `-23.1 dB` nominal (`+4.9 dB`) and `-25.7 dB` worst case (`+2.3 dB`).
  - The older `60 mm` and `55 mm` length premises do not describe this layout (`F-14`).
- **8 GT/s PCIe Gen 3 (`4.0 GHz` Nyquist, `0.030 dB/mm`):** `J_INT1` (`155 mm + 70 mm`): **`-9.8 dB`** (`+12.2 dB` vs `22 dB`); Upstream (`55 mm`): **`-3.9 dB`** (`+4.1 dB` vs `8.0 dB` AIC).
- **100% ZERO-BACKDRILL Target (`Dk = 4.2`):** **`L6`** natural stub = **`0.250 mm (9.8 mil)` -> `146.5 GHz` unloaded / `131.9 GHz` loaded -> ZERO BD.** Target planar non-crossing `L6` for ALL `PHY1` TX/RX (`>= 5 mm` separation, 0 BD on both PCBs). **`L3` Gen 3/REFCLK** (`1.309 mm` stub, `24.6 GHz` loaded = `6.15x f_Nyq`, `|S11| = -17.2 dB`) -> **ZERO BD.** Only fall back to 16-via `L3` BD if `AX-5` blocks planar `L6`.
- **Estimated Single-Card Carrier Electronics + Bare-PCB Cost (`docs/bom_carrier_a4.md`):** **`$337.47 / card` Tier A** in the Rev. 1.4 estimate, **`$377.77`** in Rev. 1.6 with real connectors and dated board quotes (`F-15`), now **`$341.47`** without the MCIO connectors (`D-34`). Separate non-BOM: PCBA/stencil/X-ray (`$80..$150`), bridge `TorusBridge_A4` (`$38.62` of sockets + board), vapor-chamber HS + 2x backplates (`$120..$250`), `$10` sacrificial riser, A256S SOMs (`AX-5`).

### 3.4 Quantified PDN `Z_target` & Decoupling (`VSYS_5V0` per SOM)

- **`Z_target = 50 mV / 15 A = 3.33 mOhm`** (`5.00 mOhm @ 10 A` step) up to `~20 MHz` connector inductive barrier (`L_conn ~ 20..30 pH` `[MODEL][TO-VERIFY]`).
- **3-Tier Decoupling Right at 82 `VSYS_5V0` Pins (per module):**
  1. **Bulk (`DC..500 kHz`):** **`4x 330 uF 10 V`** (`1320 uF`) ultra-low-ESR conductive polymer (**`<= 6..9 mOhm`** ea -> `1.5..2.25 mOhm` parallel; absorbs `0.72 mOhm` LPCAMM2 `LLCR`, total mid-band `2.66 mOhm <= 3.33 mOhm` per `PI-12-04`).
  2. **Mid-Freq (`300 kHz..5 MHz`):** `10x 47 uF 10..16 V` `0805/1206` X5R/X7R (derated `~150..200 uF` eff).
  3. **HF (`5..25 MHz`):** **`24x 1..2.2 uF 10..16 V` `0402` equal-value X7R/X5R STRICTLY ON `L1`** over the `0.0994 mm` `L1 (+5V0)/L2 (GND1)` cavity (`Z_pcb = 3.01 mOhm @ 20 MHz`, **NEVER on `L8`**!). Add local `L8 1 oz` `+5V0` stitch pour under the 82 `VSYS_5V0` vias.
- **Mandatory 3D PDN verification** (since `Z_target < 50 mOhm`) + **2x 2-port `Z(f)` test pad pairs per `5V0_Mx` rail** (`1.12 mm` capture / `0.76 mm` drill, spaced `>= 25.4 mm`).
- **`PI7C9X3G808GP` PDN:** Public **`DS43471`** (`0.95 V` core + `1.8 V` I/O, `2.9 W` typ); size local synchronous bucks and `0402/0201` (`<= 0.55 mm`) under-BGA decaps directly from `DS43471` PDF.

---

## 4. Floorplan, Thermal/Mechanical, Land Patterns, Bring-Up & KiCad DRC Rules

> Rev. 1.7: the zones `J_INT1`, `J_INT2` and `J_BRIDGE` of both maps now hold edge fingers in recesses of the top edge instead of MCIO connectors (`D-34`). The maps show the Rev. 1.4 floorplan; the KiCad boards are the reference for positions.

### 4.1 `PCB-A` Zone Map (`312.00 x 111.15 mm` / `12283.5 x 4376.0 mil`, Origin Bottom-Left)

| Zone | X Range (mm) | Y Range (mm) | Contents & Mandatory Arbitrated Rules |
| :--- | :--- | :--- | :--- |
| `Z_A0` | `0.00..110.00` | `0.00..12.00` | PCIe x16 hard-gold chamfered edge finger (`X = 13.7..102.7 mm`); `L2/L11` GND void beneath fingers; `0.00 mm` keep-out. |
| `Z_A1` | `0.51..25.00` | `70.00..105.00` | **Clean I/O Bracket Zone:** USB-C debug + `TPD4E05U06` (`<= 0.5 pF`, `<= 3.0 mm`) + `VBUS` TVS/ferrite + `90 Ohm` CMC + `CHASSIS_GND` bond + **`STM32G030C8T6` (`LQFP-48`, 41 GPIOs)** + USB/UART 4:1 muxes + `PI7C9X3G808GP` `I2C/SMBus + JTAG` header (`>= 45 mm` from `U_CLK_A`). |
| `Z_A2` | `28.00..63.00` | `18.00..78.00` | **`PI7C9X3G808GPCHFCEX` (`15 x 15 mm`, `196-HFCBGA`, `2.9 W`, no 25 mm HS)** + optional SPI/I2C cfg; `U_CLK_A` (`1:12`) + `<= 80 fs` local XO at `X = 45..63`, `Y = 55..75` (stitched local GND island). |
| `Z_A2P` | `22.00..65.00` | `90.00..110.64` | Switch `0.95 V` + `1.8 V` small VRMs (`+12V_SLOT` via `2 A/4 A` eFuse, `~6 W` total); `>= 15 mm` from USB-C, `>= 10 mm` from `U_CLK_A`/fingers. |
| `Z_A3` | `65.00..143.00` | `12.00..90.00` | `M0` A256S LPCAMM2 644-pin (`CMM5C1001001A` / `2513067-1`, `78 x 78 mm`, connector top `Y ~ 78..90`); `0.00 mm` keep-out under bottom LPDDR5X. |
| `Z_A3_GAP` | `143.00..149.00` | `12.00..90.00` | `6.00 mm` gap; `M0.PHY1 <-> M1.PHY1` 32 GT/s AXLink (`L6/L3`, `<= 45 mm`) + `220 nF 0201` TX caps. |
| `Z_A4` | `149.00..227.00` | `12.00..90.00` | `M1` A256S LPCAMM2 644-pin (`CMM5C1001001A` / `2513067-1`, `78 x 78 mm`, connector top); `0.00 mm` keep-out under bottom LPDDR5X. |
| `Z_A5_INT1` | `65.00..95.00` | `92.00..110.64` | **RELOCATED `J_INT1` (`MCIO 4i`):** `PI7C9X3G808GP` -> `M2/M3 PHY0` (`2x Gen 3 x1` + AC-coupled REFCLK, 2 lanes spare). |
| `Z_A5_P0` | `96.00..114.00` *(check w/ `AX-5`)* | `91.00..109.50` | `PoL_M0` (`20 A` buck, `< 10 mm` to `VSYS_5V0`); `>= 15.0 mm` from `J_INT2` / `J_INT1` MCIO ports (verify exact `VSYS_5V0` vs `PHY2` X-coords at `AX-5`!). |
| `Z_A5_INT2` | `115.00..143.00` | `94.00..110.64` | **RELOCATED `J_INT2` (MCIO 4i):** `M0.PHY2 <-> M2.PHY2` 32 GT/s AXLink (`<= 25 mm/board`, `-17.5 dB` total). |
| `Z_A5_P1` | `152.00..182.00` | `91.00..109.50` | `PoL_M1` (`20 A` buck, `180 deg` interleaved w/ `PoL_M0`, `< 10 mm` to `VSYS_5V0`); `>= 15.0 mm` from `J_BRIDGE_A`. |
| `Z_A5_BRG` | `198.00..226.00` | `96.00..110.64` | `J_BRIDGE_A` (MCIO 4i, `M1.PHY2` external Ring port, `<= 25 mm` trace). |
| `Z_A6_PWR` | `278.00..311.49` | `60.00..110.64` | `J_PWR_AUX` (`12V-2x6` RA), `SMDJ15A` TVS, damped bulk, dual `>= 25 A` eFuses (`50 ms` stagger), `J_PWR_INT` (6-pin `>= 25 A`), `3.3 V 6 A` buck, PWM fan header. |
| `Z_A6_NVME` | `229.00..311.49` | `0.51..58.00` | **2x M.2 2230 NVMe** (`M0.PHY3`, `M1.PHY3`). *(Optional switch M.2 2280 aux removed in Rev. 1.1.)* |

### 4.2 `PCB-B` Zone Map (`245.00 x 99.00 mm` / `9645.7 x 3897.6 mil`, Aligned at `X_global = 63.00`, `Y_global = 11.00 mm`)

| Zone | X_B Range (mm) | Y_B Range (mm) | Contents & Mandatory Arbitrated Rules |
| :--- | :--- | :--- | :--- |
| `Z_B1` | `2.00..80.00` | `1.00..79.00` | `M2` A256S LPCAMM2 644-pin (`>= 1.50 mm` left edge keep-out restored), mirrored vs `M0`. |
| `Z_B1_GAP` | `80.00..86.00` | `1.00..79.00` | `6.00 mm` gap; `M2.PHY1 <-> M3.PHY1` 32 GT/s AXLink (`L6/L3`, `<= 45 mm`). |
| `Z_B2` | `86.00..164.00` | `1.00..79.00` | `M3` A256S LPCAMM2 644-pin, mirrored vs `M1`. |
| `Z_B3_INT1` | `2.00..32.00` | `80.00..98.49` | **RELOCATED `J_INT1_B` (`MCIO 4i`):** mates to `PCB-A J_INT1` (`2x Gen 3 x1` + AC-coupled REFCLK). |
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
- **LPCAMM2 644-pin (`CMM5C1001001A` / `2513067-1`):** **ZERO solder paste**; **FREE POFV VIPPO (IPC-4761 Type VII, `0.20/0.45 mm`, `<= 25 um` plated cap)** on any via inside a compression pad; ENIG; precision datum NPTH; 5x screw/standoff Cu keep-out `>= 0.508 mm`.
- **12V-2x6 THT pins:** Heavy 4-spoke thermal reliefs (`0.45..0.50 mm` spokes) on `0.5 oz` inner planes + `1 oz` outer pours for `>= 75%` barrel fill.
- **Exported KiCad `.kicad_dru` baseline:** `min_track = 0.102 mm (4.0 mil)` (avoids `< 3.5 mil` surcharge!), `min_clearance = 0.102 mm` (`0.254 mm / 10 mil` on `SW/BOOT` bare leads; **`0.508 mm / 20 mil` `+12V_AUX` vs `+12V_SLOT`**), `VIA_HS = 0.200/0.450/0.650 mm`, `VIA_PWR = 0.300/0.610/0.810 mm`, `min_annular = 0.125 mm (4.92 mil)`, `min_hole_clearance = 0.203 mm (8.0 mil)`, `min_hole_to_hole = 0.200 mm (7.87 mil)`, `min_copper_edge = 0.508 mm (20 mil)` (exempt PCIe fingers), `min_hole_to_edge = 0.300 mm (11.8 mil)`, `solder_mask_min_width = 0.102 mm (4.0 mil)` (`0.051 mm` hard floor), `backdrill keep-out = 0.457 mm` radial.

### 4.4 Placement/Routing Order & Staged Bring-Up
- **Placement order:** (1) Fixed mechanical/edge/LPCAMM2/MCIO/`12V-2x6`/M.2 -> (2) USB-C ESD + eFuses + TVS -> (3) `PI7C9X3G808GP` + clock buffers/XO -> (4) 4x 20 A + 2x 6 A PoLs & hot loops -> (5) `220 nF 0201` TX caps + decoupling -> (6) MCU, muxes, `I2C/SPI/JTAG`, `VDDIO_*` straps, LEDs, test points -> (7) 3D STEP clash check.
- **Routing order:** Foundation (`NC_GND`, PWR islands) -> `NC_AXLINK_32G` (`L6` stubless + `L3` `PHY1` RX) -> `NC_PCIE_G3_8G_HOST` (`L3`) -> `NC_PCIE_G3_8G` (`L3`) -> `NC_CLK_100M_HCSL` (`L3`) -> `NC_USB2_90D` / `NC_QSPI_50SE` -> `NC_SW_NODE` + Kelvin sense -> `NC_CTRL_DEFAULT` -> repour GND + DRC.
- **Bring-Up Stages:** (0) Bare DMM/X-ray/isolation (`> 10 MOhm` `+12V_AUX` vs `+12V_SLOT`) -> (1) `PCB-A` unpopulated bench power (`0->15 A` step, `< 0.1 V` `VDDIO_*` backfeed check, `PI7C9X3G808GP` `I2C/SPI/JTAG`) -> (2) `PCB-A` standalone 2x 32 GB SOM (`M0+M1`, Z370 + Gen 4 host, 24 h AXLink) -> (3) `PCB-B` bench power -> (4) `TorusCore-A4` sandwich + 24 h `~220 W` thermal soak (`T_TTP <= 80 C`) -> (5) `TorusCore-A8` 1 TB dual-card stress.

---

## 5. Gate Status (Arbitrated by `pcb-pm`)

| Gate | Specialist Verdicts (Rev. 1.2 -> 1.3) | `pcb-pm` Status | Blockers to Formal Sign-Off |
| :---: | :--- | :---: | :--- |
| **G1** | `architect=FAIL(fixed D-15/D-18)`, `dfm-ipc=PASS(cond)`, `power=PASS(cond)`, `emc=PASS` | **REMEDIATED (`D-15, D-18`)** | Formal sign-off awaits `AX-1..AX-5` (`F-11` `1.69 mm` socket), `DI-1..DI-3`, `FAB-1` tol. |
| **G2** | `emc=PASS`, `dfm-ipc=PASS(cond)`, `power=FAIL->FIXED(L8)`, `si-pi=VETO lifted`, `highspeed=VETO->FIXED(L3/TierB)` | **REMEDIATED (`D-14, D-17`)** | Formal sign-off awaits `FAB-1/2` 2D solver W/S (Tier A & B separately) and IBIS-AMI (`F-09`). |
| **G3** | `emc=PASS`, `power=PASS(cond)`, `architect=FAIL->FIXED(RA MCIO/MCU)`, `dfm-ipc=VETO(F-11/F-12)`, `si-pi/hs=cond` | **BLOCKED ON `F-11`/`F-12`** | Close `AX-5` (`1.69 mm` socket, zero milled pockets!) and `DS43471` (`0.80 vs 1.00 mm` BGA pitch) before routing/fab. |
| **G4** | `si-pi`/`highspeed`=`PASS WITH CONDITIONS`; `power`/`emc`/`dfm-ipc`=`PASS WITH CONDITIONS` | **REV 1.4 COMPLETE / CONDITIONAL** | Both PCBs 100% routed (`0/0/0` DRC, `0` ERC, `L2=0`, `L7=0`), `kisi` verified (`D-25`). Rev. 1.5 pre-fab refinements + Gate 0 (`AX-1..AX-5`, `FAB-1/2`, `THM-1`) remain open. |
| **G5** | `si-pi`/`highspeed`=`PASS WITH CONDITIONS`; `power`/`emc`/`dfm-ipc`=`PASS WITH CONDITIONS` | **REV 1.4 COMPLETE / CONDITIONAL** | Zero P1 violations; commit OK. Clear Rev. 1.5 IR-drop/single-via/crosstalk/backplate items before Gerber release. |
| **G6** | `pcb-pm`=`HOLD` | **`G6 FAB HOLD`** | Rev. 1.7 boards are routed (`0/0/0` DRC, `0` ERC). No independent review was done. Blocked on 32 GT/s loss and sign-off (`F-14`, `F-09`), two SFP+ paths still over 8.2 dB on NP-175F (`F-17`, `D-47`), the A256S socket and height data (`F-11`, `F-16`), and Gate 0 (`AX-1..AX-5`, `FAB-1/2`, `THM-1`). See `docs/status.md`. |

---

## 6. Decision Log (Conflict Arbitration Record)

| ID | Gate | Conflict / Topic | Priority | Decision / Resolution | Override |
| :---: | :---: | :--- | :---: | :--- | :---: |
| **D-01** | Kick-off | Domain scoping (`pcb-rf`) | Process | `pcb-rf` = N/A; `power`, `emc`, `highspeed` promoted to mandatory. | None |
| **D-02** | Kick-off | Legacy host compatibility (Z370 chipset, no bifurcation) vs zero-switch cost | P4 / P5 | Mandate Microchip `PM40028B1-F3EI` (`x8` up) with pin-compatible `PM40036B1-F3EI` (`x16` up) PCB routing. | Owner directive |
| **D-03** | G1 | `12V-2x6` `SENSE0/SENSE1` hard-tied to GND vs cable-sense safety | **P1** | Treat `SENSE0/SENSE1` as MCU-read inputs (`10 kOhm` pull-up to `3.3V_STBY`); inhibit eFuses unless `>= 300 W` cable sensed. | None |
| **D-04** | G1 | `TPS25982` (15 A) & 4-pin `J_PWR_INT` vs `11.04 V` (-8% CEM) peak current (`15.88 A`) | **P1 / P4** | Replace with `>= 25 A` eFuses per branch (+ `4 A` eFuse on `+12V_SLOT`); upgrade `J_PWR_INT` to 6-pin `>= 25 A`; add 2x `3.3 V 6 A` bucks, `SMDJ15A` TVS, damped bulk caps, `180 deg` interleaving, `>= 4 oz` Cu entry. | None |
| **D-05** | G1 | Missing regulatory suite, EMC Control Plan, and `PCB-A` thickness tolerance | **P1 / P2 / P3** | Lock FCC/CISPR 32 Class B (`>= 6 dB` margin), IEC 61000-4-2, IEC 62368-1 PS3 (UL 94V-0), unified `0V/GND` plane, multipoint heatsink/backplate bonding, `PCB-A` thickness **`1.57 +/- 0.13 mm`**. | None |
| **D-06** | G2 | Outer microstrip `L1/L12` routing vs buried stripline + backdrill DFM (`0.914 mm` keep-out fails `1.0 mm` BGA) | **P2 / P3 / P4** | Ban `L1/L12` microstrip `> 3..5 mm`; route 32 GT/s TX on **stubless bottom stripline (`L10` `PCB-A` / `L8` `PCB-B`)** (`0.219..0.254 mm` natural stub, zero backdrill in pin fields) and RX on `L3` (backdrill only at `>= 1.27 mm` pitch). | None |
| **D-07** | G2 | `TU-872SLK` (`Df ~ 0.006..0.008`) & `PCB-B` core symmetry (`L5/L6` 2 oz alone warps) | **P2 / P4** | Lock **Panasonic Megtron 6 HVLP** (`Dk = 3.35..3.40`, `Df = 0.0020..0.0030`, spread-glass `1067/1078/3313` + 10 deg routing). Enforce symmetric core Cu (`L4..L7` equal on `PCB-B`; `1 oz` DFM fallback w/ `L1` pours). | None |
| **D-08** | G2 | Legacy PCIe 3.0 REFCLK (`<= 1000 fs`) into 32 GT/s AXLink (`<= 150 fs`) + `85/100 Ohm` ambiguity | **P4** | **Split clock domains:** Host CC for `PM40028 + PHY0`; local `<= 80 fs RMS` XO for `PHY1/2/3` (`92.5 fs` cascaded). Lock `85 Ohm +/-7%` LP-HCSL; AC-couple `J_INT1` REFCLK; use `1:12` buffer on BOTH `PCB-A` and `PCB-B`; damped LC VDD filters. | None |
| **D-09** | G3 | Tail `J_INT2` (`240 mm`, `-25.6..-36.4 dB`) & tail `J_INT1` (`335 mm`) | **P4** | Relocate `J_INT2`/`J_INT2_B` above `M0`/`M2` (`<= 25 mm/board`, `-17.5 dB`); relocate `J_INT1`/`J_INT1_B` to `X = 65..95 mm` (`155 mm`, `-12.5 dB`); shift `PCB-B` origin `-2.0 mm` + add `Z_B4_KO` cutout for `12V-2x6`. | None |
| **D-10** | G3 | Top-strip congestion: 20 A bucks vs `J_BRIDGE_A/B` (32 GT/s) & USB-C vs `U_CLK_A` | **P3** | `P3 > P4`: enforce **`>= 15.0 mm` (`591 mil`)** horizontal keep-out from buck SW/inductor to MCIO + vertical SW-shadow ban; relocate USB-C ESD/CMC to `X = 0..25, Y = 70..105 mm` (`>= 45 mm` from `U_CLK_A`). | None |
| **D-11** | G3 | Dual-Slot Z tolerance (`0.01 mm`), `3.00 mm` pocket collision, thermal serial air preheat, missing `PM40028` HS | **P4** | Reduce central heatsink to `17.80 mm` & `PCB-B` backplate to `1.80 mm` (`1.41 mm` margin); deepen pockets to **`>= 3.80 mm`** (`0.96 mm` clearance); longitudinal vapor chamber + `96 mm` fins (`R_th,sa <= 0.115 C/W`); add `20..25 mm` `PM40028` HS + buck gap pads (HS superseded by `D-12`). | None |
| **D-12** | G1-G3 (Reopen) | Microchip `PM40028` NDA blocker, ~$243 cost, ~15 W heat, 753-BBGA vs zero-NDA low-cost stocked switch | **P4 / P5** | **Migrate to Diodes `PI7C9X3G808GPCHFCEX`** (PCIe 3.1 Gen 3, `x4` up + `4x x1` down, `196-HFCBGA 15x15 mm`, `2.9 W`, `0.95 V/1.8 V`, public **`DS43471`**, ~$50-$55 in stock DigiKey, **ZERO NDA**). `MC-1..MC-5` CLOSED/N/A; `J_INT1` shrinks `MCIO 8i -> 4i`; switch 25 mm HS removed; M.2 2280 aux removed. **0% inference penalty** on AXLink 32 GT/s (`< 0.2%` decode / `< 1.5%` prefill in `PP=2`). Reopens switch subset of G1-G3 per `pcb-pm` F2 (evaluate unified 10L `PCB-A` option). | Owner directive |
| **D-13** | G1 / G3 | LPCAMM2 644-pin socket MPN & CAD uncertainty (`AX-5`) | **P2 / P5** | **Lock JEDEC `JESD318` (`SO-032` Var. C) MPNs:** **Amphenol `CMM5C1001001A`** (~20.69 EUR Mouser, `CMM5BP00X`, `S-DDR-016`) and **TE `2513067-1`** (~20.50 EUR Mouser/DigiKey, public DXF/STEP/3D PDF). `1.00 x 1.38 mm` pitch, `1.0 A/pin` (`82 A` max), `LLCR <= 50 mOhm`, `ENIG + VIPPO Type VII`, torque `0.18 +/- 0.015 N*m`. Confirm only `1.69 mm` vs `1.00 mm` height in Axera STEP. | None |
| **D-14** | G2 (Reopen) | Bare-PCB cost minimization: Megtron 6 12L+10L (`$1,800-$3,200+` / 5 sets) vs lowest-cost pool stack-up | **P5 / P4 / P2** | **Unified 8-Layer `JLC08161H-3313` for BOTH `PCB-A` & `PCB-B`** (`1 oz` outer / `0.5 oz` inner, `1.574 mm` Cu+diel, **FREE POFV VIPPO Type VII**, ENIG + `30 deg` bevel rev-1 / selective hard gold prod, `>= 0.102 mm` track/space). **Tier A (`S1000-2M`) = Rev-1 proto-only** (`-20.5..-21.5 dB`, `~$44-$76/set`); **Tier B (`FR408HR`/`TU-872SLK`) = mandatory prod** (`-18.2..-18.7 dB`, requires W/S retune & fresh Gerbers!). Overrides Rev. 1.0 `D-07`. | Owner directive |
| **D-15** | G1 / G3 (Rev 1.3) | LPCAMM2 `1.00 mm` height vs `1.13 mm` A256S bottom LPDDR5X (`-0.13 mm` clash) & blind-pocket VETO | **P2 > P5** | **HARD P2 BAN on milled blind pockets in 8L PCB** (`0.50 mm` slices through `L1/L2/L3` into `L4`). Keep **100% flat unmilled 8L PCB**; HOLD `CMM5C1001001A`/`2513067-1` purchase until `AX-5` STEP confirms Axera's **`1.69 mm`** tall-profile socket MPN. | None |
| **D-16** | G3 (Rev 1.3) | Vertical MCIO 4i clash on `J_BRIDGE_A/B` (`+Z/-Z`) & `27 mm` cavity + `96 mm` fin width collision | **P2 / P3 / P4** | Lock **Right-Angle MCIO 4i** (`~6.0 mm` mated Z) on ALL 6 ports (`360-deg` solid shell bond, `<= 1.0 mm` vias; tie unused `J_INT1` pairs to GND). Notch central heatsink fins to **`<= 78.00 mm` (`Y = 12..90 mm`)** in all MCIO zones (confirm `R_th,sa <= 0.125 C/W` in 3D CFD). | None |
| **D-17** | G2 / G3 (Rev 1.3) | `0201` `L2->L4` spike (`155..165 Ohm`), `L5` `0.5 oz` `185 mm` drop (`212 mV`), `L3` BD cost, `0.80 mm` BGA VIPPO | **P2 / P3 / P4** | Fix `0201` void to **`L2` void + `L3` stitched GND patch (`h_eff = 0.215 mm`, `~85-88 Ohm`)**. Target **100% ZERO-BD** via planar `L6` `PHY1` (`0.50 mm` GND guard `<= 1.0 mm` vias on `PHY2`). Mandate **`L8 1 oz >= 20..30 mm` southern `+12V_AUX` busbar** (`Y = 20..55 mm`, leaving `L5` solid GND under `L6`). On `PI7C9X3G808GP`, if `DS43471` is `0.80 mm` pitch, mandate **dog-bone** (`0.35 mm` NSMD + `0.20/0.45 mm` diag POFV + `<= 0.600 mm` anti-pad). | None |
| **D-18** | G1 / G3 (Rev 1.3) | Low-cost carrier BOM arbitration (`$337.47/card` Tier A, `docs/bom_carrier_a4.md`) | **P1 / P3 / P4 / P5** | Lock **`STM32G030C8T6`** (`LQFP-48`, 41 GPIOs, rejects `TSSOP-20`), **`AK7HBF1` + `2x RC19008A`** (`85.9 fs`, Domain B only), **`MP8796`** (P4 primary; superseded in Rev. 1.4 by `TPS548B28RWWR` w/ dual-side `L8` pad) + **`0.47..0.68 uH` DM choke**, **`TPS259850RQPR`** (P5 `LM5069`) + **`SMDJ14A`**, **`TPS566238PRQF`** FCCM, **`$0.80` `15x15x10 mm` switch HS**, `4x 330 uF <= 9 mOhm` bulk + `24x 0402` on `L1`, `TPD4E05U06` + `VBUS` TVS, `$10` sacrificial bring-up riser. | None |
| **D-19** | G3 (Rev 1.4) | Verified `DS43471 Rev 7-2` `1.8 V` switch `I2C`/`PERST_L` interface & `DS12991 Rev 6` MCU pinout | **P1 / P4** | Lock **`PCA9306DCU`** (`3.3 V <-> 1.8 V` `I2C1` translator) + **`2N7002`** open-drain `PERST_L` driver (`Q_PERST`), `TPS566238PRQF` (`0.95 V`, `3.70 A WC <= 6 A`), `TLV75718PDRV` (`1.8 V`, `0.26 A WC <= 1 A`). **Closes `DI-1..DI-3`, `F-10`, `F-12`.** | None |
| **D-20** | G3 (Rev 1.4) | Actual upright `M0.PHY1 <-> M1.PHY1` planar `L6` path length (`84 mm` vs `55 mm` estimate) | **P4** | Verified zero-BD planar `L6` budget at `84 mm`: Tier A `-18.8..-20.4 dB` (`+7.6 dB` margin), Tier B `-16.4 dB` (`+11.6 dB` margin). | None |
| **D-21** | G1-G3 (Rev 1.4) | Dual optical `SFP+` (`10GbE 10GBASE-R`) inter-card expansion while keeping ALL `4x M.2 2230 NVMe` slots | **P3 / P4 / P5** | Add `1x2` ganged RA `SFP+` cage (`J_SFP01`, Slot 1 bracket) sharing `M0/M1 PHY3` with `J_M2_0/1` via **`2x TI TMUXHS4212RKS`** (`TCA9543A` + `TCA9535` I2C/LOS/TX_DIS); `J_M2_2/3` remain dedicated on `PCB-B`. Tier A BOM **`$340.57/card`** (`$333.65` w/ `LM5069` alt). Promoted **`TPS548B28RWWR`** primary (`-$5.20`) and **`AK7HAF1 + 2x PI6CB33802ZLIEX`** (`86.0 typ / 95.4 max fs`). | Owner directive |
| **D-22** | G3 (Rev 1.4) | Complete Dual-Slot cooling & heatsink CAD (**SolidCraft v0.47.0**, `docs/thermal_cooling_design_a4.md`) | **P1 / P2 / P3 / P4** | Initial `eps-NTU` model (`docs/calc/thermal_a4.py`) replaced `76 x 13.8 mm` core with `88.0 x 176.0 x 17.80 mm` (`48` fins `0.20 mm`). Superseded in `D-24` by PCIe-CEM-clear **`80.0 x 176.0 x 17.80 mm`, `42` fins `0.15 mm`** (`s_fin = 1.80 mm`). | Owner directive |
| **D-23** | G3 (Rev 1.4) | PCIe CEM x16 edge connector conformance, `1.57 mm` stackup, 100% 3D STEP & full SolidCraft assembly | **P1 / P2** | Aligned `J_PCIE` to exact **PCI-SIG PCIe CEM Rev. 4.0/5.0/5.1 x16** (`X_B1 = 45.65 mm`, notch `56.20..58.10 mm`, short PRSNT pads `A1/B17/B31/B48/B81`, `12.75 mm` stepped card, `1.57 mm` dielectric, `Edge_Clearance_PCIe_Fingers = 0.200 mm`, `min_copper_edge_clearance = 0.20 mm` -> **`0` DRC errors on both PCBs**). Generated 22 custom multi-material STEP models (`100%` coverage: `266/266` `PCB-A`, `140/140` `PCB-B`), board STEPs (`7.9 MB` / `1.6 MB`), and `toruscore_a4_full_assembly.{json,sc,step}` (`0` cross-component cooling-vs-PCB clashes; `2.55 mm` `PCB-A` sec + `Al_Backplate_B` CNC SMD/pin pockets). | Owner directive |
| **D-24** | G3 (Rev 1.4) | Quiet PWM fan regulation, Pareto fin core, thermodynamic/transient simulation & online LPCAMM2 check | **P1 / P4 / P5** | Locked Pareto quiet core **`80.0 x 176.0 x 17.80 mm`, `42` C1100 Cu fins `0.15 mm`** (`s_fin = 1.80 mm`, `dP = 22.77 mmH2O` `-15.4%`, `R_th,sa = 0.1351 C/W`). Verified 5+ PWM fans in `docs/calc/thermal_sim_a4.py`: `NF-A4x20` & `Arctic S4028-6K` stall/overheat; locked **Mode B1 `2x Sanyo Denki San Ace 40 9GA0412P3J01` (`40x40x28 mm`)** and **Mode B2 `1x San Ace B97 9BMB12P2S01` (`97x97x33 mm` blower)**. `STM32G030C8T6` `25 kHz` PWM (`3 C` hysteresis, `+6%/-2.5%/s` slew): `27.7 dBA` idle, `37.1 dBA` decode, `43.6..46.6 dBA` 200..215 W, `52.2 dBA` @ `45 C` (`79.8 C`, 20% emergency reserve); 50-CV 1D axial solver (`0.00000%` energy residual, `dT_SOM = 1.04 C` VC vs `7.29 C` solid Cu); `900 s` transient peak `72.6 C` (`30 C`) / `74.3 C` (`35 C`). Verified online `JESD318` LPCAMM2 `CMM5C1001001A`/`2513067-1` (`1.00 mm`) reinforcing **`AX-5` HOLD**. | Owner directive |
| **D-25** | G4/G5 (Rev 1.4) | 100% routing completion (`0/0/0` DRC), `kisi` SI/PI/EMI optimization, `D4 = 0.3664 mm` sync, formal G4/G5 specialist reviews & G6 HOLD | **P1 / P2 / P3 / P4** | Both PCBs 100% routed with **`0` DRC errors, `0` warnings, `0` unconnected, `0` parity issues, `0` ERC violations** (`L2=0`, `L7=0` tracks). `D4 = 0.3664 mm` synced in `JLC08161H-3313` and `*.kisi.json` (`config-check`: `ok: true, 0/0`). `kisi` BEFORE -> AFTER: **`PCB-A`** (`95.0% -> 98.1%` field solver) Cu loss **`24.355 -> 6.947 W` (`-71.5%`)**, `+12V_AUX_A` unified `L5` T-polygon (`10,489.8 mm^2`) **`1719.0 -> 242.9 mV` (`-85.9%`, `2.02%`)**, `+0V95_SW` `L5`/`L4` spines **`1015.6 -> 169.8 mV` (`-83.3%`)**, `+3V3_A` **`902.3 -> 631.2 mV` (`-30.0%`)**, `via_warnings: 4 -> 2`, `CHECK: 17G/57Y/28R -> 18G/59Y/25R`; **`PCB-B`** (`98.6% -> 100.0%` field solver) Cu loss **`3.496 -> 2.346 W` (`-32.9%`)**, `+3V3_B` **`391.8 -> 223.1 mV` (`over_vias: 2 -> 0`)**, `+12V_AUX_B_M2_F` **`142.4 -> 64.0 mV`**, `+12V_AUX_B_M3_F` **`170.6 -> 71.7 mV`**, `via_warnings: 2 -> 0`, `CHECK: 7G/29Y/27R -> 8G/28Y/27R`. Independent `pcb-highspeed`+`pcb-si-pi` and `pcb-power`+`pcb-emc`+`pcb-dfm-ipc` reviews: **ZERO P1 violations, `PASS WITH CONDITIONS / G6 HOLD`**. Rev. 1.5 pre-fab backlog logged in Sec. 8; **G6 fabrication HOLD maintained** on `AX-1..AX-5`, `FAB-1/2`, `THM-1`. | Owner directive |
| **D-26** | G4/G5 (Rev 1.5 local) | Official Axera 3D STEP audit (`TE 2513069-1` discovery), `Al_Backplate_B` pocket fix, PI `< 5%` DC drop & `0` `via_warnings` on both PCBs | **P1 / P2 / P3 / P4** | Downloaded & audited Axera's official `3D_8860SOM_3106B_202612181730.step` + `mechanical_drawing.png` (GitHub release `hardware-3d-20261218`): PCB `78.00 x 78.00 x 1.60 mm` and all 5 mounting holes match **`0.00 mm`**, SoC `35 x 35 mm` matches within `0.64 mm`, `4.84/2.80 mm` inductor pockets match `Central_VC_Heatsink`. **Key finding:** embedded connector is **`TE Connectivity 2513069-1` (`LGA666`, 666 pos)** (not `2513067-1`), and `3106B` STEP uses `MWSA0503S` (`2.80 mm`) at `Y=5.19 mm` vs `1.80 mm` in `mechanical_drawing.png` (follow-up comment posted on `AXERA-TECH/a256s-docs#1`). Added `BP_B_SMD_Pocket_2` to `Al_Backplate_B` (`build_cooling_solidcraft.py`), clearing all 8 `0.049 mm^3` `C_0201_0603Metric` clashes (`toruscore_a4_cooling`: `255/0/0`; `toruscore_a4_full_assembly`: `333 -> 325`, `0` cooling-vs-PCB clashes). Rev. 1.5 PI/EMC pass achieved **`0/0/0` DRC, `0` ERC, `L2=0`, `L7=0`, `via_warnings = 0`, and ALL power rails `< 4.30%` DC drop on BOTH boards**: **`PCB-A`** (`99%` field solver) Cu loss **`24.355 -> 4.787 W` (`-80.3%`)**, `+0V95_SW` **`1015.6 -> 40.9 mV` (`4.30%`)**, `+3V3_A` **`902.3 -> 94.5 mV` (`2.86%`, `over=0`)**, `+1V8_SW` **`97.8 -> 77.4 mV` (`4.30%`)**, `+5V0_M0` **`34.3 -> 23.8 mV`** (worst via `10.00 -> 3.29 A`), `+12V_AUX` **`90.7 -> 60.2 mV`** (`10.39 -> 4.24 A`), `via_warnings: 4 -> 0`; **`PCB-B`** (`100%` field solver) Cu loss **`3.496 -> 1.976 W` (`-43.5%`)**, `+3V3_B` **`391.8 -> 89.9 mV` (`2.72%`, `over=0`)**, `+12V_AUX_B` **`122.5 -> 113.5 mV` (`0.95%`, `over=0`)**, `+5V0_M2` **`26.1 -> 16.6 mV`** (`10.00 -> 3.58 A`), `via_warnings: 2 -> 0`. **G6 fabrication HOLD maintained** on Gate 0 (`AX-1..AX-5`, `FAB-1/2`, `THM-1`). | Owner directive |
| **D-27** | G3 (Rev 1.6) | Bottom parts of the A256S collide with a flat carrier when the `1.00 mm` socket is used | **P2** | Carrier windows under bottom DRAM, `SOT23_8`, `WSON8` and four `C1206` banks. No high-speed copper within `1.50 mm` of a window; `2.2 mm` GND stitching ring. Approval recorded in `D-31`. | See `D-31` |
| **D-28** | G3 (Rev 1.6) | Cost and sourcing: too many single-source parts | **P5** | Non-TI replacements where practical (`TCKE812NA`, `SY8388A`, `LM75BD`, `AP7361C`, others). `TPS548B28RWWR`, `TPS259850RQPR` and `TMUXHS4212RKS` stay. | None |
| **D-29** | G3 (Rev 1.6) | Quiet cooling core and sealed duct | **P4** | `44` fins `0.15 mm`, `13.40 mm` high, `2x 1.20 mm` vapor-chamber plates, sealed intake and exhaust duct. The laminate named in `D-29` is replaced by `D-30`. | None |
| **D-30** | G2 (Rev 1.6, 2026-12-29) | Low-loss laminate cost against 32 GT/s loss | **P5 / P4** | **Nan Ya `NP-175F` (TG170) on `JLC08161H-3313` for prototype and production.** Model at 16 GHz: `0.080 dB/mm` nom, `0.096 dB/mm` WC (`S1000-2M`: `0.091 / 0.109`). Quote for 5 sets: `$382.28` against `$491.98` for `S1000-2M` (Section 3.1). `FR408HR`/`TU-872SLK` are no longer mandatory for production. Supersedes the tier rule of `D-14`/`D-17`. | Owner directive |
| **D-31** | G3 (Rev 1.6, 2026-12-29) | `D-15` ban on milled openings against the SOM bottom parts | **P2 (owner override)** | **Carrier windows under the SOM approved by the owner.** `D-15` is reversed for the through windows of `D-27`. Blind pockets stay forbidden. | **Owner approval 2026-12-29** |
| **D-32** | G3/G4 (Rev 1.6, 2026-12-29) | Three land patterns matched no real connector (`F-13`) | **P2** | TE `1-2199230-6` + Wurth `9774025243R` standoff (M.2), Molex `100113-0220` + 2x TE `1888247-1` (SFP+), GCT `USB4105-GF-A` (USB-C). Placement shifted only near these parts, both boards rerouted. Track widths retuned for `NP-175F` on the same centrelines. | Owner directive |
| **D-33** | G3 (Rev 1.6, 2026-12-29) | Copper to board edge, `0.20 mm` in the previous fill | **P2** | **`0.30 mm` copper to routed edge and windows**, edge fingers `0.20 mm`. JLCPCB accepts `0.20 mm`, PCBWay `0.25 mm`. A syntax error had silently disabled the whole custom rule file of both projects: fixed, all rules now active. | None |
| **D-34** | G2/G3 (Rev 1.7, 2026-12-30) | Six MCIO connectors and three twinax cables per card: cost, assembly time, and no straight way to join two cards | **P4 / P5** | **Rigid bridge PCBs.** Both carriers get recessed edge fingers in the top edge (`0.60 mm` pitch, contact rows on `L1` and `L8`) between milled notches. `TorusBridge_A4` (`200 x 39.64 mm`, 8 sockets, `1.0 mm` narrower than the slot pitch so that two cards fit side by side) joins the two boards of one card, `TorusBridge_A8` (`200 x 81.28 mm`, 16 sockets) joins two cards at `40.64 mm` pitch. Socket TE `2327679-1`. Black solder mask, white print. Supersedes `D-16` for the six MCIO ports. | Owner directive |
| **D-35** | G3 (Rev 1.7) | Open window in the bracket | **P3 / P4** | **Vent grille:** `31` rounded rectangular holes, `5.3 x 6.6 mm`, `0.9 mm` bars, `1055 mm2` free. A first version with `50` hexagons of `4.5 mm` lost about `240 Pa` at the exit and was rejected. Losses of intake, ramps and grille now come from the 3D flow: `21.0 CFM` at full speed, rated inlet `42 C`. | Owner directive |
| **D-36** | G3 (Rev 1.7) | The module connector is a press-on type and nothing held the modules on the carrier | **P2** | **Five `M2.5 x 6` pan head screws per module** into threaded standoffs seated in the backplates, `1.0 mm` spacers at the two lower holes, aluminium support bars with insulating film behind the two connectors of `PCB-A`. `0.18 +/- 0.015 N m`, modules first, then the heatsink. The connector belongs to the module and appears only in the assembly. `[TO-VERIFY]` torque and height with Axera and TE. | Owner directive |
| **D-37** | G3 (Rev 1.7) | `J_PWR_INT_B` stood inside the intake duct with an inductor and a diode in front of the plug | **P1 / P2** | **Moved to the top edge of `PCB-B`** (KiCad `40.5, 8.5`), above `J_PWR_INT`. Harness about `65 mm`, `6x 16 AWG`. | None |
| **D-38** | G1 / G3 (Rev 1.7, 2026-12-30) | The public Axera documents describe AXLink systems of `2` and `4` modules only; an 8-module ring over two cards is not confirmed (`AX-1`) | **P5** | **A8 becomes a proposal, pending Axera approval.** The product is `TorusCore-A4`: two cards run as two independent rings of four, each with its own `TorusBridge_A4`, and the host shares the requests. `TorusBridge_A8` stays in the repository because it uses the same edge fingers and changes nothing on `PCB-A` and `PCB-B`. No order before software support and the 32 GT/s loss of its lanes are solved. | Owner directive |
| **D-39** | G3 (Rev 1.7, 2026-12-30) | Memory chips and SSDs relied on air and on the plates without a defined contact | **P1 / P2** | **Raised aluminium blocks** on both backplates pass through the carrier windows to the memory chips on the lower side of each module, raised copper blocks on the heatsink reach the upper ones, `32` thermal pads in total. Thermal compound on the four SoCs. Polyimide film on the inner face of both backplates (`0.10 mm` A, `0.05 mm` B), none between module and carrier. **Four SSD heatsinks**, base `20 x 25 mm`, `7` fins `5.5 x 0.5 mm` in the intake duct, with a pad: `65.9 C` at `42 C` inlet and full fan speed `[MODEL]`. | Owner directive |
| **D-40** | G3 (Rev 1.7, 2026-12-30) | The module land pattern came from the 3D model; the public Axera drawing `A256S_3106B_TOP_DDR_R4` gives the exact values | **P2** | **Land pattern from the drawing:** pads `0.56 mm`, pitch `1.38 x 1.00 mm`, fixing holes `3.6 mm`, post holes `2.0 / 2.2 / 2.4 mm`, four through slots `C1..C4` of `11 x 5 mm`. Both carriers rerouted: DRC `0/0/0`. **The windows under the memory chips stay** (`D-31`), because the blocks of `D-39` pass through them. The Axera drawing asks for an intact board there and its notes call the cut not necessary: to be confirmed (`AX-5`). | Owner directive (windows) |
| **D-41** | G3/G4 (Rev 1.7, 2026-12-30) | Design review: land patterns and connections that DRC and ERC cannot detect | **P1 / P2** | **Rebuilt from the TI drawings:** `RWW0021A` (4x `TPS548B28`), `RKS0020A` (2x `TMUXHS4212`), `RQP0026A` (2x `TPS259850`), local copper rerouted. **USB-C** lines joined through `RClamp0524P` (1-10, 2-9, 4-7). **UART0** moved to `J24`/`N4`, I2C0 pull-ups to `VDDIO_G3`. Ground vias added at the converters. DRC `0/0/0`, ERC `0`, `0` vias over the estimated capacity on both boards `[MODEL]`. | None |
| **D-42** | G3 (Rev 1.7, 2026-12-30) | `F-18`: branch B could stay on without airflow | **P1** | **Hardware interlock.** `Q_ILK1`/`Q_ILK2` (`BSS138`) hold `EFUSE_B_ON` low without `+12V_FAN`. The open-drain output of `U_TEMP_EXH` (`LM75BD`, `80 C` / `75 C` at power-up, active low) holds `EFUSE_A_ON` low. `1 k` between each MCU output and its eFuse lets both paths win against the controller. | None |
| **D-43** | G3 (Rev 1.7, 2026-12-30) | `F-19`: no path from the controller to the modules | **P5** | **`PCA9543APW` on each board**, `0x71` on `PCB-A` (`M0`, `M1`) and `0x72` on `PCB-B` (`M3`, `M2`), on `I2C1`. Part already in the BOM. All channels are off after power-up. | None |
| **D-44** | G3 (Rev 1.7, 2026-12-30) | `F-20`: input clamping voltage | **P1** | **`SMDJ12A` at `D_TVS_AUX`**: `VBR 13.3..14.7 V`, `19.9 V` at `150.8 A`, the part used in the TI design example of the eFuse. Model with `0.15..0.8 uH` and an opening at `42 A` and `84 A`: `17.3 V` maximum, `20.4 V` with `SMDJ14A` `[MODEL][TO-VERIFY]`. | None |
| **D-45** | G3 (Rev 1.7, 2026-12-30) | `F-21`, `F-22` | **P4 / P5** | **Ground vias added near the 32 GT/s lane vias.** **`AX_M1_M0_L2` keeps `15 mm` on `L8`** as an exception to the `5 mm` limit: on `L3` the vias would leave a `1.38 mm` stub and the worst-case margin would fall from `+3.6` to `+1.1 dB` `[MODEL]`. **Boot strap options removed from the requirements:** they alone do not give a working x8 link and would add up to `48` parts. | None |
| **D-46** | G3/G4 (Rev 1.7, 2026-12-30) | `F-14`: 8 of 16 A4 lanes over 28 dB with worst-case material; bridge traces at about `116 Ohm` | **P4 / P5** | **Low-loss laminate for the bridge only.** Limits at 16 GHz: bridge `0.050 dB/mm`, carriers `0.090 dB/mm` on `NP-175F`. Worst lane `27.24 dB`, 0 of 16 over the limit `[MODEL][TO-VERIFY]`. Bridge pairs widened from `0.10` to `0.19 mm`: `84.7 Ohm`. Both bridges DRC `0/0/0`. The A8 bridge stays a proposal, pending Axera approval. | None |
| **D-47** | G3 (Rev 1.7, 2026-12-30) | `F-17`: SFP+ port 1 over the limit | **P4** | **Retimer TI `DS110DF111SQ/NOPB`** beside the bridge notch, between the cage and `U_MUX_SFP1`, one chip for both directions, settings by resistors. [Specification](docs/sfp1_retimer.md). On the schematic and on `PCB-A`. | Owner directive |
| **D-48** | G3 (Rev 1.7, 2026-12-30) | `THM-1`: memory over `80 C` with hot inlet air | **P1** | **Two fan kits, same size and connector.** Quiet kit `9GA0412P3J01` up to `35 C` inlet and `215 W`. Hot kit Mechatronics `MR4028W12B1+6-RSR` (`24000 rpm`) above `35 C` or above `215 W`, limits `215 W / 45 C` and `233 W / 42 C`. `R_FAN_ILIM` from `30.1k` to `24k` for `3.2 A` of fan current. | Owner directive |
| **D-49** | G3 (Rev 1.7, 2026-12-30) | `F-20`, `F-23`: input of the 5 V converters | **P1 / P4** | **`1 uF` `0402` at VIN pin 21** of the four `TPS548B28`, required by the TI layout rules and missing before. The first bulk capacitor behind it is now `10 uF` `0603`. The branch that stays on reaches `15.1 V` at most when the other eFuse opens at `84 A` `[MODEL][TO-VERIFY]`. | None |
| **D-50** | G4 (Rev 1.7, 2026-12-30) | `F-21`: ground vias farther than `0.80 mm` | **P4** | **Accepted up to `1.80 mm`** for symmetric via pairs. 3D FDTD: the differential loss at `16 GHz` changes by less than `0.1 dB` between no ground via and any tested distance. `0.80 mm` remains the target for new routing. | None |

---

## 7. Finding Log & Open `[MODEL][TO-VERIFY]` Register

| ID | Sev | Domain | Summary | Status |
| :--- | :---: | :--- | :--- | :---: |
| **F-01** | `CRITICAL` | `architect`/`dfm-ipc` | `MC-1..MC-5` CLOSED (`D-12`). Remaining Gate 0: Axera `AX-1..AX-5`, public `DS43471` (`DI-1..DI-3`), `FAB-1/2` quote & 2D solver. | `OPEN_GATE0` |
| **F-02** | `CRITICAL` | `power` | `12V-2x6` `SENSE0/1` inputs, `TPS259850RQPR`, `TPS259621`, `TPS566238` FCCM, **`SMDJ14A`** TVS, damped bulk (`D-03, D-04, D-18`) | `RESOLVED_IN_SPEC` |
| **F-03** | `CRITICAL` | `power` | `3.80 mm` pockets, `17.80/19.00 mm` vapor chamber (`<= 78 mm` notched fins), `MP8796` (or `TPS548B28` dual-side), `$0.80` `15x15x10 mm` switch HS (`D-11, D-16, D-18`) | `RESOLVED_IN_SPEC` (CFD `F-09`) |
| **F-04** | `CRITICAL` | `highspeed`/`si-pi`/`emc` | Unified 8L `JLC08161H-3313` (`D-14, D-17`): **`L3` `0201` GND patch**, planar `L6` zero-BD, `0.50 mm` `L6` guard, laminate `NP-175F` (`D-30`) | `RESOLVED_IN_SPEC` (IBIS-AMI `F-09`) |
| **F-05** | `CRITICAL` | `highspeed`/`architect` | Relocated `J_INT2`/`J_INT1` + **Right-Angle MCIO 4i all 6 ports** (`D-09, D-16`); `Z_B4_KO` cutout | `RESOLVED_IN_SPEC` |
| **F-06** | `CRITICAL` | `si-pi` | Split clocks (`AK7HBF1` + `2x RC19008A`, `85.9 fs RMS`); `4x 330 uF <= 9 mOhm` bulk + `24x 0402` on `L1`; southern `L8 1 oz` `+12V_AUX` (`D-08, D-17, D-18`) | `RESOLVED_IN_SPEC` (`AX-4` `[TO-VERIFY]`) |
| **F-07** | `CRITICAL` | `emc` | `pcb-emc` **G2/G3 PASS** (`0.5 oz` GND OK, `TPD4E05U06` + `VBUS` TVS, per-buck DM choke, `360-deg` RA MCIO bond, tie unused `J_INT1` to GND) | `RESOLVED_IN_SPEC` |
| **F-08** | `CRITICAL` | `dfm-ipc` | `pcb-dfm-ipc` **G1/G2 PASS** (`1.574 mm`, `L8 1 oz` busbar, FREE POFV, ENIG `30 deg` bevel + riser saver, `0.100 mm` stencil) | `RESOLVED_IN_SPEC` (`FAB-1/2`) |
| **F-09** | `HIGH` | `highspeed`/`si-pi`/`power` | `FAB-1/2` quotes + 2D solver W/S (Tier A & B separately), 3D EM (`0201` `L3` patch, `L6` guard), 3D PDN, 3D CFD (`<= 78 mm` notched fins), IBIS-AMI + VNA Delta-L coupon | `OPEN_PRE_G4` |
| **F-10** | `MEDIUM` | `power`/`architect` | `STM32G030C8T6` pinout vs `DS12991 Rev 6` (48/48 pins), `DS43471` `0.95/1.8 V` VRM sizing & sequencing, `2000 m` altitude thermal check | `CLOSED (Rev. 1.4)` |
| **F-11** | `CRITICAL` | `architect`/`dfm-ipc` | **LPCAMM2 socket:** the official STEP embeds TE `2513069-1` with `1.01 mm` board to SOM height, used with the approved carrier windows (`D-31`). The `1.69 mm` in the Axera table is most likely not the socket height: the drawing defines it as the socket overhang below the lowest component (`1.13 + 1.69 = 2.82 mm`), which equals the guide post tips in the STEP (`2.81 mm`). Hold the socket purchase until Axera confirms the part number (`AX-5`). | `OPEN_GATE0` |
| **F-12** | `CRITICAL` | `dfm-ipc`/`highspeed` | **`PI7C9X3G808GP` `196-HFCBGA` ball map (`DI-1`):** 196/196 balls verified from `DS43471 Rev 7-2` in `pi7c9x3g808gp_pinout_verified.json` | `CLOSED (Rev. 1.4)` |
| **F-13** | `CRITICAL` | `dfm-ipc`/`architect` | **Rev. 1.6 footprints that matched no real connector:** replaced by TE `1-2199230-6` (M.2 Key M), Molex `100113-0220` cage with 2x TE `1888247-1` (SFP+) and GCT `USB4105-GF-A` (USB-C), then rerouted locally (`D-32`). `TPS548B28`, `TPS259850` and `TMUXHS4212` corrected in `D-41`. Not yet checked against drawings: `SY8388A`, A256S socket, Molex power parts. | `CLOSED (Rev. 1.6)` |
| **F-14** | `HIGH` | `highspeed`/`si-pi` | **32 GT/s length:** the `60 mm` cross-board and `55 mm` on-board premises (`R-05`, Section 3.3) are not met. Rev. 1.7 routed maximum `128 mm` plus the bridge and `149 mm`. On `NP-175F` the worst cross-board margin is `+1.2 dB` nominal and `-1.7 dB` worst case; on-board `+4.9 dB` and `+2.3 dB` `[MODEL][TO-VERIFY]`. With the limits of `D-46` the worst cross-board lane has `+0.76 dB`. Needs vendor IBIS-AMI models and a Delta-L coupon. | `OPEN_AMI` |
| **F-15** | `MEDIUM` | `architect` | **Carrier BOM above target:** real connector prices and dated bare-board quotes brought the Rev. 1.6 estimate to `$377.77/card` against the `$300..$350` target. Rev. 1.7 is `$371.13` without the bridge, including the port 1 retimer. The 1x2 SFP+ cage is the largest increase. | `ACCEPTED (owner, 2026-12-29)` |
| **F-16** | `CRITICAL` | `architect`/`power` | **A256S height conflict between two official Axera sources:** the STEP `3106B` (December 2026) puts the top of the SoC body at `3.97 mm` above the SOM board and the DrMOS inductors at `6.95 mm`. The mechanical drawing (made from the October 2026 STEP) and the online table give `2.00 mm` and `4.84 mm`. The heatsink follows the STEP. If `2.00 mm` is right, the cold plates stay `1.97 mm` away from every SoC. The PCBs do not change in either case as long as the gap between them is kept: only the heatsink core does. Do not order the heatsink before Axera confirms (`AX-5`). | `OPEN_GATE0` |
| **F-17** | `HIGH` | `highspeed` | **SFP+ at `10.3125 Gb/s`, limit `8.2 dB` at `5.16 GHz` `[MODEL]`:** port 0 `7.4 dB` receive and `8.6 dB` transmit. The retimer (`D-47`) is on PCB-A. Port 1 receive from the cage to the retimer is `8.4 dB`. The other port 1 paths are under the limit. Both paths over `8.2 dB` pass with HVLP copper. | `OPEN, RETIMER ON PCB-A` |
| **F-18** | `HIGH` | `power`/`architect` | **Cooling interlock:** hardware shutdown of B without fan supply and of A at `80 C` exhaust (`D-42`). The controller must cover the other single faults with both tachometers, module temperatures and the watchdog. No complete firmware yet. Bench test on the first boards. | `CLOSED_IN_DESIGN (firmware and bench test)` |
| **F-19** | `HIGH` | `architect` | **Module I2C0** reaches `I2C1` through one switch per board (`D-43`). Role of the module on the bus to be confirmed in software. | `CLOSED_IN_DESIGN` |
| **F-20** | `HIGH` | `power` | **12 V transients:** `SMDJ12A` fitted (`D-44`). The converters of the branch that stays on see `15.1 V` at most in the model, under their `16 V` limit (`D-49`). To be measured. | `CLOSED_IN_DESIGN (bench test)` |
| **F-21** | `HIGH` | `highspeed`/`emc` | **AXLink geometry:** `AX_M1_M0_L2` on `L8` accepted as an exception (`D-45`). Ground via farther than `0.80 mm` for `50/208` lane vias on `PCB-A` and `68/248` on `PCB-B`, maximum `1.71` and `1.79 mm`: accepted after a 3D simulation (`D-50`). | `ACCEPTED [MODEL]` |
| **F-22** | `MEDIUM` | `architect` | **Boot strap options** removed from the requirements (`D-45`). | `CLOSED` |
| **F-23** | `HIGH` | `power` | **5 V converters:** the `1 uF` capacitor that TI requires at VIN pin 21 was missing on all four. Added (`D-49`). The second one, recommended at pin 10, has no free place between the chip and the module capacitors: check the switch node on the first boards. | `CLOSED_IN_DESIGN` |

---

## 8. Rev. 1.4 / Rev. 1.5 `kisi` Verification Summary & Remaining Pre-Fab Backlog (`D-25, D-26`)

### 8.1 BEFORE vs Rev. 1.4 vs Rev. 1.5 `kisi` SI / PI / EMI Summary (`JLC08161H-3313`, `D4 = 0.3664 mm`)

| Board | Metric | BEFORE | Rev. 1.4 (`D-25`) | Rev. 1.5 (`D-26`) | Total Delta / Notes |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`PCB-A`** (`TorusCore_A4_Base`) | KiCad 10 DRC / ERC | routed pass | `0/0/0` / `0` | **`0/0/0` / `0` ERC** | `L2 = 0`, `L7 = 0` tracks |
| **`PCB-A`** | `kisi check` (`G/Y/R`) | `17 / 57 / 28` | `18 / 59 / 25` | **`18 / 58 / 26`** | **`99%`** field-solver; reds are passive `eye_h` |
| **`PCB-A`** | Plane-crossing `via_warnings` | `4` | `2` | **`0`** | Cleared (`+4` GND stitch vias) |
| **`PCB-A`** | Total Cu loss (`kisi power`) | `24.355 W` | `6.947 W` | **`4.787 W`** | **`-80.3%`** |
| **`PCB-A`** | `+12V_AUX_A` IR drop (`10.38 A`) | `1,719.0 mV` | `242.9 mV` | **`241.3 mV` (`2.01%`)** | **`-86.0%`**, `1.68 W` |
| **`PCB-A`** | `+0V95_SW` IR drop (`2.60 A`) | `1,015.6 mV` | `169.8 mV` | **`40.9 mV` (`4.30%`)** | **`-96.0%`**, `0.11 W` (`L4` unbroken) |
| **`PCB-A`** | `+3V3_A` IR drop (`2.95 A`) | `902.3 mV` | `631.2 mV` | **`94.5 mV` (`2.86%`)** | **`-89.5%`**, `0.09 W`, `over=0` |
| **`PCB-A`** | `+1V8_SW` IR drop (`0.25 A`) | `97.8 mV` | `97.8 mV` | **`77.4 mV` (`4.30%`)** | `119` segments widened |
| **`PCB-A`** | `+5V0_M0` / `+5V0_M1` (`10 A`) | `34.3 / 34.9 mV` | `34.3 / 25.8 mV` | **`23.8 / 23.3 mV`** | `M0` worst via `10.00 -> 3.29 A` |
| **`PCB-A`** | `+12V_AUX` (`19.99 A`) | `90.7 mV` | `72.6 mV` | **`60.2 mV` (`0.50%`)** | Worst via `10.39 -> 4.24 A` |
| **`PCB-B`** (`TorusCore_A4_Mezz`) | KiCad 10 DRC / ERC | routed pass | `0/0/0` / `0` | **`0/0/0` / `0` ERC** | `L2 = 0`, `L7 = 0` tracks |
| **`PCB-B`** | `kisi check` (`G/Y/R`) | `7 / 29 / 27` | `8 / 28 / 27` | **`8 / 28 / 27`** | **`100.0%`** field-solver; reds are passive `eye_h` |
| **`PCB-B`** | Plane-crossing `via_warnings` | `2` | `0` | **`0`** | Clean return paths |
| **`PCB-B`** | Total Cu loss (`kisi power`) | `3.496 W` | `2.346 W` | **`1.976 W`** | **`-43.5%`** |
| **`PCB-B`** | `+3V3_B` IR drop (`1.98 A`) | `391.8 mV` | `223.1 mV` | **`89.9 mV` (`2.72%`)** | **`-77.1%`**, `0.03 W`, `over=0` |
| **`PCB-B`** | `+12V_AUX_B` (`9.59 A`) | `122.5 mV` | `114.5 mV` | **`113.5 mV` (`0.95%`)** | `over=0` |
| **`PCB-B`** | `+12V_AUX_B_M2_F` / `_M3_F` | `142.4 / 170.6 mV` | `64.0 / 71.7 mV` | **`64.0 / 70.6 mV`** | `-55.1%` / `-58.6%` |
| **`PCB-B`** | `+5V0_M2` / `+5V0_M3` (`10 A`) | `26.1 / 41.2 mV` | `26.3 / 31.5 mV` | **`16.6 / 28.5 mV`** | `M2` `10.00 -> 3.58 A`; `M3` `4.05 -> 2.19 A` |

### 8.2 Remaining Pre-Fab Items (After Rev. 1.5 Local Pass)

1. **CLOSED in Rev. 1.5 (`D-26`):** All DC rail drops `< 4.30%` on both boards; `via_warnings = 0` on both boards; `10 A` single-via choke points broken into parallel arrays (`3.29..4.24 A` max); all 8 `Al_Backplate_B <-> C_0201_0603Metric` micro-clashes cleared via `BP_B_SMD_Pocket_2` (`0` cooling-vs-PCB clashes).
2. **Pre-Fab SI / PDN / Via Polish (Before Final Gerber):** Add direct ceramic/bulk decoupling on `+12V_AUX_A` near `U_3V3_A`/`U_EFUSE_A` (`11.1 Ohm` AR @ `20 MHz`) and tighter HF caps on `+0V95_SW` near `U_SW`; reduce crosstalk `NEXT` on worst pairs (`CLK_M0_P3_N`, `CLK_M1_P3_N`, `M1_USB_DN`, `AX_*`); retune `AX_*` routed length, skew (`<= 5 ps`), via stubs (`14.6..19.3 GHz` resonance vs `16 GHz` Nyquist), and any remaining `> 1.19 A` `0.20 mm` vias with the `NP-175F` stack (`D-30`, `FAB-1/2`).
3. **Gate 0 External Blockers (`AX-1..AX-5`, `FAB-1/2`, `THM-1`):** Confirm `TE Connectivity 2513069-1` (`LGA666`) height/pin-map & `MWSA0503S` (`2.80` vs `1.80 mm`) inductor clearance (`AXERA-TECH/a256s-docs#1`); get the fabricator stack report and a Delta-L coupon for `NP-175F` (`D-30`); complete 3D CFD (`THM-1`) + `PI_THERMAL` `kisi thermal` re-run; generate final CAM/Gerber/IPC-356A/CPL/0.100 mm stencil release package.
