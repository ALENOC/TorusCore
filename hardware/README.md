<!-- SPDX-License-Identifier: CERN-OHL-S-2.0 -->
# TorusCore-A4 Hardware Scaffold (KiCad 10, Rev. 1.3)

KiCad 10 project scaffold generated from the **6-specialist `pcb-pm` Rev. 1.3 arbitrated baseline** in `../DESIGN_SPEC.md` (`D-01..D-18`).

## Contents

- `bom_toruscore_a4_rev1_3.csv`: Machine-readable cost-minimized carrier electronics BOM (`$337.47/card` Tier A incl. bare 8L PCBs; `$325.35` w/ P5 power alternates; license `CERN-OHL-S-2.0`). See `../docs/bom_carrier_a4.md` for full rationale and non-BOM budgets.
- `libraries/a256s_pinout_verified.json`: Verified 644-pin A256S LPCAMM2 pin mapping parsed directly from `AXERA-TECH/a256s-docs` (`105` signals/refs, `82 VSYS_5V0`, `453 GND`, `4 NC`).
- `libraries/TorusCore_A4.kicad_sym`: KiCad symbol library with the complete 644-pin multi-unit `Axera_A256S_LPCAMM2` symbol and Rev. 1.3 carrier symbols (`PI7C9X3G808GP_196BGA_PLACEHOLDER`, `STM32G030C8T6_LQFP48`, `ClockBuf_1to8_RC19008A`, `TPS259850RQPR`, `MP8796_or_TPS548B28`, Right-Angle `MCIO_4i_38P_Placeholder`, `M2_KeyM_2230_Placeholder`).
- `TorusCore_A4_Base/` (`PCB-A`): **Flat Unified 8-layer `JLC08161H-3313`** (`1 oz` outer / `0.5 oz` inner, `312.00 x 111.15 mm`, `1.57 +/- 0.13 mm`, FREE POFV, ENIG + `30 deg` bevel rev-1; **Tier A `S1000-2M` proto-only / Tier B `FR408HR` prod w/ W/S retune**), 13 Net Classes, custom `.kicad_dru`, `M0/M1` 5-hole keep-outs, `Z_A0..Z_A6`, 7 hierarchical schematic sheets.
- `TorusCore_A4_Mezz/` (`PCB-B`): **Flat Unified 8-layer `JLC08161H-3313`** (`245.00 x 99.00 mm` with `Z_B4_KO` cutout clearing `12V-2x6`), 13 Net Classes, custom `.kicad_dru`, `M2/M3` 5-hole keep-outs, `Z_B1..Z_B4`, 5 hierarchical schematic sheets.
- `scripts/generate_kicad_scaffold.py`: Reproducible, self-contained generator script.

## Gate 0 Blockers (DO NOT FABRICATE)

- `AX-1..AX-4` (Axera): `PHY0` Gen 3 x1 EP + `PHY1/2` AXLink x4 co-existence, 8-node AXLink SDK support, 128 GB `PHY3` boot, and per-PHY independent REFCLK / IBIS-AMI models.
- `AX-5` (`F-11` CRITICAL): **HOLD LPCAMM2 purchase (`1.00 mm` `CMM5C1001001A`/`2513067-1` clashes `-0.13 mm` with `1.13 mm` bottom LPDDR5X; zero milled pockets on 8L!)**; confirm Axera's **`1.69 mm`** tall-profile socket MPN and `VSYS_5V0`/`PHY2` X-coords in official STEP.
- `DI-1..DI-3` (`F-12` CRITICAL, public `DS43471`, ZERO NDA): ingest 196-HFCBGA ball map (if `0.80 mm` pitch -> dog-bone `0.35 mm` NSMD + `<= 0.600 mm` anti-pad), `0.95/1.8 V` VRM sizing, and strapping/I2C/SPI config.
- `FAB-1..FAB-2`: confirm JLCPCB/PCBWay 8L `JLC08161H-3313` quote, thickness tol (`+/-8%` prod), `30 deg` bevel cutback, and separate 2D field-solver `85 Ohm +/-10%` W/S for Tier A and Tier B.

## CLI Verification

```bash
python3 hardware/scripts/generate_kicad_scaffold.py
kicad-cli sym export svg hardware/libraries/TorusCore_A4.kicad_sym -o /tmp/toruscore_sym_check
kicad-cli pcb drc --format json --output /tmp/pcba_drc.json hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kicad-cli pcb drc --format json --output /tmp/pcbb_drc.json hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```
