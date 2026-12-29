<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Continue TorusCore-A4 Rev. 1.6

## Checkpoint, 2026-12-29 evening

**G6 FAB HOLD.** Both boards are fully routed with real connectors. Revision 1.6 is committed on branch `rev-1.6`. Do not regenerate placement, rebuild the boards from the generators or run a router on the working files: the generators do not reproduce this layout.

| Board | DRC violations | Missing connections | ERC | SHA-256 of PCB |
|---|---:|---:|---:|---|
| Base (PCB-A) | 0 | 0 | 0 | `3cf2fa56546e6469048de3a654ffde774fdee05c167d12c20fd5b6c1a17ee18f` |
| Mezz (PCB-B) | 0 | 0 | 0 | `667f262d98f6c18204293a2a90369b0a90782d2c99fe7087cc303aab32462958` |

KiCad 10.0.9, all severities. The `lib_footprint_mismatch` test is switched off on purpose: the silkscreen of small passives was moved to the fabrication layer. A separate comparison shows the pads of all 438 and 186 footprints equal to the library. All pad nets and values match the schematic netlist on both boards.

### What changed in this pass

- **Custom rules were not active before.** One invalid line in both `.kicad_dru` files made KiCad ignore the whole file, so earlier "0 violations" results did not include the project rules. The line is removed and both boards were corrected.
- **Real connectors (`D-32`):** TE `1-2199230-6` with Wurth `9774025243R` standoff for the four M.2 slots, Molex `100113-0220` cage with two TE `1888247-1` for SFP+, GCT `USB4105-GF-A` for USB-C. Nearby parts moved and both boards were rerouted.
- **Laminate (`D-30`):** Nan Ya `NP-175F` TG170. Prices are in `DESIGN_SPEC.md` Section 3.1.
- **Track widths** retuned for that laminate on the same centrelines: 85 Ohm pairs `0.140 mm` inner and `0.160 mm` outer, SFP+ `0.110 / 0.121 mm`, USB `0.125 / 0.140 mm`.
- **Board edge (`D-33`):** `0.30 mm` from copper to routed edge and windows. The edge fingers keep `0.20 mm`.
- **Carrier windows** approved by the owner on 2026-12-29 (`D-31`).

### Results

All values are `[MODEL][TO-VERIFY]`.

- Impedance, median per class: AXLink `86.9` (Base) and `87.3 Ohm` (Mezz), PCIe `88 Ohm`, clocks `86 Ohm`, SFP+ `100` and `102 Ohm`, USB `90` and `94 Ohm`. The coupled runs compute to `84.5 Ohm`. The medians are higher because they include the short uncoupled escapes at pads. The highest values are on short nets between AC coupling capacitors and sockets, up to `102 Ohm`.
- Cross-board 32 GT/s, 24 lanes: worst P to N mismatch `0.043 mm` against `0.10 mm`. Worst loss `-24.1 dB` nominal and `-25.9 dB` worst case against 28 dB. No closed eye in the linear screen of `router/bridge_exact.py`.
- Cross-board 8 GT/s, 4 lanes: worst loss `-12.5 dB` nominal and `-13.8 dB` worst case against 22 dB.
- On-board AXLink: longest lane `146 mm`, estimated margin `5.1 dB` nominal and `2.8 dB` worst case.
- The full channel screen gives Base 19 green, 62 yellow, 27 red and Mezz 4 green, 32 yellow, 29 red. Of the 56 red sections, 54 are AXLink, one is PCIe (`M1_P0_TX`, 177 mm) and one is SFP+ (`SFP1_RD`, 211 mm). All are red for the eye height of a linear model without vendor equalisation. Do not read this as a pass.
- Lane `AX_M2_M3_L2` on Mezz: P and N differ by `2.4 mm` at the coupling capacitors, and the long section after them corrects it. The long section alone loses `28.9 dB` at 16 GHz, the whole lane `16.1 dB`. Check this lane first with the vendor models (`F-14`).
- Worst DC drop: `+12V_AUX_A` 75.1 mV, `+12V_AUX_B` 30.0 mV on Base and 63.2 mV on Mezz, `+3V3_A` 37.6 mV, `+5V0_M3` 27.1 mV. No warning and no via above its estimated capacity.
- L2 and L7 are one GND island each. L4 and L5 carry no signal tracks. No track or via is inside a carrier window.
- `docs/calc/si_bridge_a4.py --layout` underestimates routed lengths. Use `docs/calc/si_routed_a4.py`, which follows shared endpoints.

### 3D assembly

The cooling and full assemblies in `hardware/mechanical/` are rebuilt from the boards above. The check against the real boards found clashes that the old check had missed: it stopped at 20000 body pairs and did not report it. Fixed in `hardware/scripts/build_cooling_solidcraft.py`:

- windows in both backplates around the pins of through-hole connectors, and over two rows of 0805 capacitors on PCB-B;
- shorter steps in the intake plenum near two electrolytic capacitors, and three notches over 0805 capacitors;
- shorter seals near the 0402 and 0201 parts, and `0.30 mm` more height for the exhaust duct over a SOIC-8.

Result: `0` clashes between cooling parts, both boards and the four official SOM models. Total mass of the cooling assembly model is `1119.7 g`, of which `345.3 g` are boards, SOMs and other reference parts. Details are in `docs/thermal_cooling_design_a4.md` Section 0. The simulation is a 1D model; the plenum changes are not in it, and 3D CFD (`THM-1`) is still open.

### Open items before fabrication

1. **32 GT/s sign-off (`F-14`)** needs vendor IBIS-AMI models, 3D models of vias and connector launches, and the fabricator stack. The `60 mm` and `55 mm` length premises are not met by this placement.
2. **Carrier BOM (`F-15`)** is estimated at `$377.77/card`. The owner accepted it on 2026-12-29.
3. **Footprints not yet checked against drawings:** MCIO `G97R21312HR`, `TPS548B28` RWW, `TPS259850` RQP, `TMUXHS4212` RKS, `SY8388A`, the A256S socket and the Molex power parts.
4. **A256S height (`F-16`):** the Axera STEP and the Axera drawing disagree by `1.97 mm` on the SoC. The heatsink follows the STEP. Confirm before ordering the heatsink; the PCBs are not affected.
5. `AX-1` to `AX-5`, `FAB-1/2` and `THM-1` remain open. The message for Axera is in `docs/gate0_vendor_checklist.md` Section 1.

### Evidence, in `rev16-work/`

- `final/base`, `final/mezz`: DRC, ERC, power, channel and pair length reports of the boards above. `final/si_bridge_exact`: cross-board channel budget. `final/assembly`: clash logs per SOM, socket check and pictures.
- `router/`: router source, import, audit and measurement scripts, and the last route files.
- `connector_drawings/`: manufacturer drawings and laminate data. `quotes/`: saved price pages.
- `backup_before_connectors/`: the project as it was before the real connectors.
- `specs/`, `thermal/`, `si_bridge/`: duct specification and earlier simulation logs. `rev16-som-audit/` holds the SOM model audit.

To repeat the checks from the repository root (the Base DRC takes about 4 minutes):

```bash
for b in Base Mezz; do
  f=hardware/TorusCore_A4_$b/TorusCore_A4_$b
  kicad-cli pcb drc --severity-all --format json -o /tmp/drc_$b.json $f.kicad_pcb
  kicad-cli sch erc --severity-all --format json -o /tmp/erc_$b.json $f.kicad_sch
  node ~/.local/opt/kisi-release/kisi.mjs power $f.kicad_pcb > /tmp/power_$b.json
done
```

For a layout change, work on a scratch copy, refill the zones, repeat DRC and confirm that each `SW_*` pour is still one island before replacing the file here.

## Owner constraints

These constraints override the earlier Rev. 1.6 plan wherever they conflict.

- MCU stays `STM32G030C8T6`.
- Keep G6 / fabrication HOLD. Do not order parts or PCBs.
- Do not push to remote unless the owner asks. Do not commit unless the owner asks.
- No em dash or en dash in repository text.
- No tool or assistant attribution in the repository.
- Re-check power integrity on both boards. Where space exists, widen power traces and pours for margin rather than staying at the minimum.
- Avoid TI parts where a practical alternative exists. Prefer the cheapest parts that are easy to buy.
- Prefer parts stocked by the owner's preferred distributor. Never name that distributor in commits or repository documentation.
- Fan electrical requirements stay: dual-channel 25 kHz PWM, fail-safe full speed on MCU reset, TACH immune to a 12 V short, and independent fan-rail protection that does not trip the main eFuse.
- The current schematic already replaced the older fan eFuse and temperature sensor. `U_EFUSE_FAN` is `TCKE812NA` and `U_TEMP_EXH` is `LM75BD`. Do not restore the earlier TI fan part list.
- The KiCad tree is the source of truth for placed parts and coordinates. The original duct specification is in `rev16-work/specs/aero_duct_mechanical_spec.md`.
- Low-loss laminates are rejected for cost. Any laminate proposal needs a price comparison first.

## What the working tree already changed

Design and generators, not a finished board:

1. Official Axera STEP `Axera_A256S_Official_3106B.step` is in the 3D library. `build_libraries.py` seats it with offset `(18.297, 60.979, 2.650)` and socket height `1.00 mm`.
2. The A256S footprint was regenerated from the STEP audit in `rev16-som-audit/`: row Y from `73.98`, split columns from `X = 5.766` and `X = 72.229`, three alignment-post holes, and carrier windows under bottom DRAM, `SOT23_8`, `WSON8`, and four `C1206` banks. Those windows reverse the earlier `D-15` "no milled pockets" rule. The owner approved them on 2026-12-29 (`D-31`).
3. Dual fan connectors `J_FAN0` and `J_FAN1` are placed on PCB-A. MCU pins in `stm32g030c8t6_pinout_verified.json`: pin 2 `FAN0_TACH`, pin 9 `FAN1_TACH`, pin 28 `FAN0_PWM`, pin 46 `FAN1_PWM`. `docs/mcu_pinout_a4.md` still describes the Rev. 1.4 single-fan map and is stale.
4. Per-module fuse and protection parts, buck input/output ceramic banks, MCU decoupling, and a `74LVC1G07GW` host-reset buffer `U_PERST` were added in the generators. `Q_PERST` is still present on the switch sheet and in `build_schematics.py`.
5. PCB-B connector targets in `build_pcbs.py`: `J_INT1_B (231.0, 9.85)`, `J_INT2_B (183.5, 9.85)`, `J_BRIDGE_B (113.0, 9.85)`, `J_MGMT_INT_B (48.6, 6.0, 90)`. PCB-A mates: `J_INT1 (77.0, 10.0)`, `J_INT2 (124.5, 10.0)`, `J_BRIDGE_A (195.0, 10.0)`, `J_MGMT_INT (236.5, 6.0, 90)`. Re-measure coaxial alignment on the placed boards. The acceptance check remains `dX = 0.00 mm` and `dY = 0.00 mm`.
6. `docs/calc/thermal_a4.py` and `docs/calc/thermal_sim_a4.py` were updated. Saved logs: `rev16-work/thermal/thermal.log` and `sim.log`. The thermal script reports bottom DRAM case below `80 C` under its stated plate assumption, and it also records that the previous `1.40 mm` Z margin and `6 mm` inter-card gap are lost. `THM-1` stays open.
7. `docs/calc/fem_cfd_a4.py` ran. Saved log: `rev16-work/thermal/fem.log`. Repeated on 2026-12-29 with the 44-fin geometry: sealed 2D sections estimate isothermal TTP about `76.7 C` at `215 W`, open sections `78.4 C` to `78.7 C`. The script states that this is not 3D CFD and not a THM-1 close.
8. `docs/calc/si_bridge_a4.py` ran the Section 3 budget, not the unfinished routed lengths. Saved log: `rev16-work/si_bridge/budget.log`. The routed run is described in the routing checkpoint.
9. SolidCraft cooling and full assemblies are rebuilt for Rev. 1.6. See "3D assembly" above.

## Resume order

1. Read the checkpoint at the top of this file. The boards in the working tree are the source of truth.
2. Check the remaining footprints against manufacturer drawings (open item 3).
3. Get the Axera answers (`AX-1` to `AX-5`) and the fabricator confirmation (`FAB-1/2`).
4. Update `docs/mcu_pinout_a4.md` and the remaining Rev. 1.4/1.5 rows of `docs/bom_carrier_a4.md`.
5. Keep G6 HOLD. Commit locally only if the owner wants a commit. Do not push.

The generators rebuild libraries, schematics and placement. Do not run `build_pcbs.py` on the working files: it discards the routed layout. `build_cooling_solidcraft.py` is safe to run.

## Stop conditions

Re-plan and ask the owner if:

- official SOM STEP alignment cannot bring the five mounting holes within `0.1 mm`
- board STEP export exceeds 95 MB or SolidCraft import fails
- either board cannot reach `0/0/0` DRC after 2 route iterations
- FEM Navier-Stokes does not converge
- a required Axera or stack-up fact is still missing under Gate 0
- a TI part remains where a practical cheaper alternative exists and the owner constraint has not been waived

Do not fabricate Rev. 1.5 or the current Rev. 1.6 working tree.
