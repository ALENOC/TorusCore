<!-- SPDX-License-Identifier: CERN-OHL-S-2.0 -->
# TorusCore-A4 Hardware (KiCad 10 and SolidCraft v0.47.0)

The boards are a routed Rev. 1.7 draft on fabrication HOLD. Read [../docs/status.md](../docs/status.md) before rebuilding or routing.

## Contents

- `bom_toruscore_a4_rev1_7.csv`: Parts list of Rev. 1.7, made from the board files with `scripts/build_bom.py`. The total is `$396.37/card` with bare boards, without the bridge. See [../docs/bom_carrier_a4.md](../docs/bom_carrier_a4.md).
- `bom_toruscore_a4_rev1_4.csv`: Older parts list of Rev. 1.4, kept only for the history. **Do not order from it.**
- `libraries/`:
  - `a256s_pinout_verified.json`: Verified 644-pin A256S LPCAMM2 pinout (`AXERA-TECH/a256s-docs`).
  - `pi7c9x3g808gp_pinout_verified.json`: Verified 196-ball `PI7C9X3G808GPCHFCEX` pinout (`DS43471 Rev 7-2`).
  - `stm32g030c8t6_pinout_verified.json`: 48-pin `STM32G030C8T6` pinout (`DS12991 Rev 6`), checked against the board: 48 of 48 pins agree.
  - `TorusCore_A4.kicad_sym`, `TorusCore_A4.pretty/`, and `TorusCore_A4.3dshapes/`: KiCad 10 symbols, custom footprints, and STEP models. The official SOM model is `Axera_A256S_Official_3106B.step`.
- `TorusCore_A4_Base/` (`PCB-A`): Unified 8L `JLC08161H-3313` (`D4 = 0.3664 mm`, `312.00 x 111.15 mm` PCI-SIG PCIe CEM x16 outline). Fully routed: DRC 0 violations and 0 unconnected items with all custom rules active and with zones filled again, ERC 0. The `.step` file is the Rev. 1.7 export.
- `TorusCore_A4_Mezz/` (`PCB-B`): Unified 8L `JLC08161H-3313` (`D4 = 0.3664 mm`, `245.00 x 98.00 mm` with `Z_B4_KO` cutout). Fully routed: DRC 0 violations and 0 unconnected items with all custom rules active and with zones filled again, ERC 0. The `.step` file is the Rev. 1.7 export.
- `TorusBridge_A4/`: Rigid 10-layer bridge between the two boards of one card (`D-34`). DRC 0, ERC 0.
- `TorusBridge_A8/`: Proposed bridge for a ring of two cards, pending Axera approval (`D-38`). DRC 0, ERC 0.
- `mechanical/`: SolidCraft v0.47.0 Dual-Slot cooling and full-system CAD, rebuilt for Rev. 1.7.
  - `toruscore_a4_cooling.{json,sc,step}`: Cooling-only parametric assembly (`80 x 176 x 15.80 mm` C1100 Cu core, `44` fins `0.15 mm`, dual-slot PCIe bracket with chassis ear, `2x` San Ace 40 `40x40x28 mm` fans with hub and blades, duct, seals, insulated backplates with memory blocks, SSD heatsinks, module screws, bridge). `402` bodies, `0` clashes.
  - `toruscore_a4_full_assembly.{json,sc,step.gz}`: Full assembly with the Rev. 1.7 board exports. `2320` bodies checked, `0` clashes between cooling parts and both boards. The STEP file is compressed because it is larger than 100 MB.
- `scripts/`:
  - `build_bom.py`: makes the parts list and the tables of the parts page from the boards. `--check` compares them with the committed files.
  - `build_cooling_solidcraft.py`: cooling parts and full assembly. It stops with an error if parts overlap.
  - `build_3d_models.py`, `build_libraries.py`: footprints and 3D models.
  - `build_schematics.py`, `build_pcbs.py`, `route_astar.py`, `build_toruscore_a4.py`: generators of the Rev. 1.4 to 1.6 drafts. **Do not run them on the project files.** The Rev. 1.7 sheets and boards were edited after them, so they would remove the corrections. `schematic_pin_net_manifest.json` is an output of the older generator and is not up to date.

## Gate 0 / Pre-Fabrication Holds (DO NOT FABRICATE)

- `AX-4..AX-6` (Axera): the official STEP uses a `1.00 mm` socket body. The carriers have windows under the lower memory of the modules (`D-31`). The land pattern follows the public Axera drawing R4 (`D-40`). The connector part number and the windows must be confirmed by Axera, so `AX-5` stays open.
- `DI-4` (Diodes): termination of the clock outputs of the PCIe switch (`F-24`). The answer can change the boards.
- `FAB-1..FAB-2`: the points that the board maker must confirm in writing are in [../docs/gate0_vendor_checklist.md](../docs/gate0_vendor_checklist.md#3-board-maker). JLCPCB online quotes of 2026-12-29 are in `DESIGN_SPEC.md` Section 3.1. Still open: confirmation of the `NP-175F` stack-up and of `85 Ohm +/-10%` by the fabricator, with a TDR and Delta-L coupon.
- `MECH-1`: **CLOSED locally (Rev. 1.4)** - `PCB-B` mirrored in X (`X_new = 245.0 - X_old`) across PCBs & SolidCraft CAD; re-confirm pin-1 against `AX-5` STEP before G5.
- `THM-1`: 3D conjugate CFD sign-off using `mechanical/toruscore_a4_full_assembly.step.gz`.

## CLI Verification

```bash
python3 docs/calc/check_a4.py && python3 docs/calc/thermal_a4.py && python3 docs/calc/thermal_sim_a4.py
python3 docs/calc/check_bridge17.py
python3 docs/calc/lane_coupling.py --boards
python3 hardware/scripts/build_bom.py --check
python3 docs/calc/check_docs.py
python3 hardware/scripts/build_cooling_solidcraft.py --mode both     # needs about 16 GB of memory
for b in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  kicad-cli sch erc --severity-all --exit-code-violations -o /tmp/$b-erc.rpt hardware/$b/$b.kicad_sch
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity --exit-code-violations \
    -o /tmp/$b-drc.rpt hardware/$b/$b.kicad_pcb
done
```

A full check of `PCB-A` needs about 5 GB of memory and 6 to 10 minutes. `--refill-zones` is important: without it the check uses the copper areas that are saved in the file.

![Module lifted from the carrier, with its press-on connector](../docs/assets/renders/module-connector.webp)
