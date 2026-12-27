<!-- SPDX-License-Identifier: CERN-OHL-S-2.0 -->
# TorusCore-A4 Hardware Scaffold (KiCad 10)

KiCad 10 project scaffold generated from the arbitrated `pcb-pm` baseline in `../DESIGN_SPEC.md` (Gates G1-G3 design lock).

## Contents

- `libraries/a256s_pinout_verified.json`: Verified 644-pin A256S LPCAMM2 pin mapping parsed directly from `AXERA-TECH/a256s-docs` (`105` signals/refs, `82 VSYS_5V0`, `453 GND`, `4 NC`).
- `libraries/TorusCore_A4.kicad_sym`: KiCad symbol library with the complete 644-pin multi-unit `Axera_A256S_LPCAMM2` symbol and carrier placeholder symbols (NDA parts explicitly marked `GATE-0 NDA HOLD`).
- `TorusCore_A4_Base/` (`PCB-A`): 12-layer symmetric Megtron 6 HVLP carrier (`312.00 x 111.15 mm`, `1.57 +/- 0.13 mm` PCIe CEM target), 13 Net Classes, custom `.kicad_dru`, `M0/M1` 5-hole LPCAMM2 keep-outs, functional zone map (`Z_A0..Z_A6`), and 7 hierarchical schematic sheets.
- `TorusCore_A4_Mezz/` (`PCB-B`): 10-layer symmetric Megtron 6 HVLP mezzanine (`245.00 x 99.00 mm` with `Z_B4_KO` cutout clearing `12V-2x6`), 13 Net Classes, custom `.kicad_dru`, `M2/M3` 5-hole LPCAMM2 keep-outs, functional zone map (`Z_B1..Z_B4`), and 5 hierarchical schematic sheets.
- `scripts/generate_kicad_scaffold.py`: Reproducible generator script.

## Gate 0 Blockers (DO NOT FABRICATE)

- `AX-1..AX-5` (Axera): exact LPCAMM2 644-pin receptacle CAD footprint, ENIG vs thick-Au contact durability, `VSYS_5V0` vs `PHY2` X-coordinates, `PHY0` EP x4 + `PHY1` AXLink co-existence, 128 GB `PHY3` boot, and per-PHY independent REFCLK support.
- `MC-1..MC-5` (Microchip): NDA `PM40028B1-F3EI` / `PM40036B1-F3EI` 753-BBGA ball map, exact pitch/pad geometry, power rail/sequencing specs, and QSPI config Flash.
- Fab house written confirmation of Megtron 6 HVLP 12L/10L stack-up, pressed dielectric widths, `2 oz` resin fill, and backdrill depth tolerance.

## CLI Verification

```bash
kicad-cli sym export svg hardware/libraries/TorusCore_A4.kicad_sym -o /tmp/toruscore_sym_check
kicad-cli pcb drc --format json --output /tmp/pcba_drc.json hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kicad-cli pcb drc --format json --output /tmp/pcbb_drc.json hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```
