<!-- SPDX-License-Identifier: CERN-OHL-S-2.0 -->
# TorusCore-A4 Hardware (KiCad 10 & SolidCraft v0.47.0, Rev. 1.4)

Complete KiCad 10 PCB project and SolidCraft v0.47.0 cooling/mechanical CAD generated from the **Rev. 1.5 local baseline** in [../DESIGN_SPEC.md](../DESIGN_SPEC.md) (`D-01..D-26`).

## Contents

- `bom_toruscore_a4_rev1_4.csv`: Machine-readable cost-minimized carrier electronics BOM (`$340.57/card` Tier A incl. bare 8L PCBs; `$333.65` w/ `LM5069` P5 eFuse alternate). See [../docs/bom_carrier_a4.md](../docs/bom_carrier_a4.md).
- `libraries/`:
  - `a256s_pinout_verified.json`: Verified 644-pin A256S LPCAMM2 pinout (`AXERA-TECH/a256s-docs`).
  - `pi7c9x3g808gp_pinout_verified.json`: Verified 196-ball `PI7C9X3G808GPCHFCEX` pinout (`DS43471 Rev 7-2`).
  - `stm32g030c8t6_pinout_verified.json`: Verified 48-pin `STM32G030C8T6` pinout (`DS12991 Rev 6`).
  - `TorusCore_A4.kicad_sym`, `TorusCore_A4.pretty/`, & `TorusCore_A4.3dshapes/`: KiCad 10 symbols, 22 verified custom footprints, and 22 multi-material B-Rep 3D STEP models (**100% 3D coverage**: `295/295` total / `278/278` BOM subset on `PCB-A`, `164/164` total / `151/151` BOM subset on `PCB-B`, `missing=0`).
- `TorusCore_A4_Base/` (`PCB-A`): Unified 8L `JLC08161H-3313` (`D4 = 0.3664 mm`, `312.00 x 111.15 mm` exact **PCI-SIG PCIe CEM Rev. 4.0/5.0/5.1 x16** stepped outline, `1.57 mm` dielectric), **100% routed (`0` DRC errors, `0` warnings, `0` unconnected, `L2=0`, `L7=0`)**, `TorusCore_A4_Base.kisi.json` (`config-check`: `ok: true, 0/0`), `TorusCore_A4_Base.step` (`7.9 MB`), 7 hierarchical schematic sheets (`0` ERC), `1x2 SFP+` + `2x M.2 2230`, `PI7C9X3G808GP`, `STM32G030C8T6`, `M0/M1`.
- `TorusCore_A4_Mezz/` (`PCB-B`): Unified 8L `JLC08161H-3313` (`D4 = 0.3664 mm`, `245.00 x 98.00 mm` w/ `Z_B4_KO` cutout, `1.57 mm` dielectric), **100% routed (`0` DRC errors, `0` warnings, `0` unconnected, `L2=0`, `L7=0`)**, `TorusCore_A4_Mezz.kisi.json` (`config-check`: `ok: true, 0/0`), `TorusCore_A4_Mezz.step` (`1.6 MB`), 5 hierarchical schematic sheets (`0` ERC), `2x M.2 2230`, `M2/M3`.
- `mechanical/`: SolidCraft v0.47.0 Dual-Slot cooling & full-system CAD:
  - `toruscore_a4_cooling.{json,sc,step}`: Cooling-only parametric assembly (`80 x 176 x 17.80 mm` C1100 Cu VC + `42` fins `0.15 mm`, `2x 40x40x28 mm` tail fan kit, `0` B-Rep clashes across `255` bodies).
  - `toruscore_a4_full_assembly.{json,sc,step}`: Full-component assembly combining real `TorusCore_A4_Base.step` + `TorusCore_A4_Mezz.step` + cooling CAD (`10.66 MB` STEP; `BP_B_SMD_Pocket_2` clears all 8 `Al_Backplate_B <-> C_0201_0603Metric` clashes -> **`0` cooling-vs-PCB clashes**; `325` intra-STEP sub-body overlaps remain in `KEMET`/`MCIO`).
- `scripts/`:
  - `build_toruscore_a4.py`: Full end-to-end Rev. 1.4 pipeline runner.
  - `build_3d_models.py`, `build_libraries.py`, `build_schematics.py`, `build_pcbs.py`, `route_astar.py`, `build_cooling_solidcraft.py`.

## Gate 0 / Pre-Fabrication Holds (DO NOT FABRICATE)

- `AX-1..AX-5` (Axera): `AX-5` **`>= 1.69 mm`** tall-profile LPCAMM2 socket MPN & STEP confirmation (verified online `JESD318`: `CMM5C1001001A`/`2513067-1` are `1.00 mm`; `D-15`: no milled 8L pockets!).
- `FAB-1..FAB-2`: JLCPCB/PCBWay 8L `JLC08161H-3313` live quotes & separate 2D field-solver `85 Ohm +/-10%` W/S for Tier A (proto) and Tier B (prod).
- `MECH-1`: **CLOSED locally (Rev. 1.4)** - `PCB-B` mirrored in X (`X_new = 245.0 - X_old`) across PCBs & SolidCraft CAD; re-confirm pin-1 against `AX-5` STEP before G5.
- `THM-1`: 3D conjugate CFD sign-off using `mechanical/toruscore_a4_full_assembly.step`.

## CLI Verification

```bash
python3 docs/calc/check_a4.py && python3 docs/calc/thermal_a4.py && python3 docs/calc/thermal_sim_a4.py
python3 hardware/scripts/build_cooling_solidcraft.py --mode both
kicad-cli sch erc --severity-all --exit-code-violations hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_sch
kicad-cli pcb drc --severity-all --format json -o /tmp/drc_a.json hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kicad-cli pcb drc --severity-all --format json -o /tmp/drc_b.json hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```
