<!-- SPDX-License-Identifier: CERN-OHL-S-2.0 -->
# TorusCore-A4 Hardware (KiCad 10 and SolidCraft v0.47.0)

The boards are a routed Rev. 1.7 draft on fabrication HOLD. Read [../docs/status.md](../docs/status.md) before rebuilding or routing.

## Contents

- `bom_toruscore_a4_rev1_4.csv`: Machine-readable Rev. 1.4 parts list, kept for reference. The current Rev. 1.7 total is `$371.13/card` with bare boards, without the bridge. See [../docs/bom_carrier_a4.md](../docs/bom_carrier_a4.md).
- `libraries/`:
  - `a256s_pinout_verified.json`: Verified 644-pin A256S LPCAMM2 pinout (`AXERA-TECH/a256s-docs`).
  - `pi7c9x3g808gp_pinout_verified.json`: Verified 196-ball `PI7C9X3G808GPCHFCEX` pinout (`DS43471 Rev 7-2`).
  - `stm32g030c8t6_pinout_verified.json`: Verified 48-pin `STM32G030C8T6` pinout (`DS12991 Rev 6`).
  - `TorusCore_A4.kicad_sym`, `TorusCore_A4.pretty/`, and `TorusCore_A4.3dshapes/`: KiCad 10 symbols, custom footprints, and STEP models. The official SOM model is `Axera_A256S_Official_3106B.step`.
- `TorusCore_A4_Base/` (`PCB-A`): Unified 8L `JLC08161H-3313` (`D4 = 0.3664 mm`, `312.00 x 111.15 mm` PCI-SIG PCIe CEM x16 outline). Fully routed: DRC 0 violations and 0 unconnected items with all custom rules active, ERC 0. The `.step` file is the Rev. 1.7 export.
- `TorusCore_A4_Mezz/` (`PCB-B`): Unified 8L `JLC08161H-3313` (`D4 = 0.3664 mm`, `245.00 x 98.00 mm` with `Z_B4_KO` cutout). Fully routed: DRC 0 violations and 0 unconnected items with all custom rules active, ERC 0. The `.step` file is the Rev. 1.7 export.
- `TorusBridge_A4/`: Rigid 10-layer bridge between the two boards of one card (`D-34`). DRC 0, ERC 0.
- `TorusBridge_A8/`: Proposed bridge for a ring of two cards, pending Axera approval (`D-38`). DRC 0, ERC 0.
- `mechanical/`: SolidCraft v0.47.0 Dual-Slot cooling and full-system CAD, rebuilt for Rev. 1.7.
  - `toruscore_a4_cooling.{json,sc,step}`: Cooling-only parametric assembly (`80 x 176 x 15.80 mm` C1100 Cu core, `44` fins `0.15 mm`, dual-slot PCIe bracket with chassis ear, `2x` San Ace 40 `40x40x28 mm` fans with hub and blades, duct, seals, insulated backplates with memory blocks, SSD heatsinks, module screws, bridge). `393` bodies, `0` clashes.
  - `toruscore_a4_full_assembly.{json,sc,step.gz}`: Full assembly with the Rev. 1.7 board exports. `2187` bodies checked, `0` clashes between cooling parts and both boards. The STEP file is compressed because it is larger than 100 MB.
- `scripts/`:
  - `build_toruscore_a4.py`: Full end-to-end Rev. 1.4 pipeline runner.
  - `build_3d_models.py`, `build_libraries.py`, `build_schematics.py`, `build_pcbs.py`, `route_astar.py`, `build_cooling_solidcraft.py`.

## Gate 0 / Pre-Fabrication Holds (DO NOT FABRICATE)

- `AX-1..AX-5` (Axera): the official STEP uses a `1.00 mm` socket body. The carriers have windows under the lower memory of the modules (`D-31`). The land pattern follows the public Axera drawing R4 (`D-40`). The connector part number and the windows must be confirmed by Axera, so `AX-5` stays open.
- `FAB-1..FAB-2`: JLCPCB online quotes of 2026-12-29 are in `DESIGN_SPEC.md` Section 3.1. Still open: confirmation of the `NP-175F` stack-up and of `85 Ohm +/-10%` by the fabricator, with a TDR and Delta-L coupon.
- `MECH-1`: **CLOSED locally (Rev. 1.4)** - `PCB-B` mirrored in X (`X_new = 245.0 - X_old`) across PCBs & SolidCraft CAD; re-confirm pin-1 against `AX-5` STEP before G5.
- `THM-1`: 3D conjugate CFD sign-off using `mechanical/toruscore_a4_full_assembly.step.gz`.

## CLI Verification

```bash
python3 docs/calc/check_a4.py && python3 docs/calc/thermal_a4.py && python3 docs/calc/thermal_sim_a4.py
python3 hardware/scripts/build_cooling_solidcraft.py --mode both
kicad-cli sch erc --severity-all --exit-code-violations hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_sch
kicad-cli pcb drc --severity-all --format json -o /tmp/drc_a.json hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kicad-cli pcb drc --severity-all --format json -o /tmp/drc_b.json hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```

![Module lifted from the carrier, with its press-on connector](../docs/assets/renders/module-connector.webp)
