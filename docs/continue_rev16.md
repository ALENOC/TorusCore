<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.6: status

## Status, 2026-12-29

**G6 FAB HOLD.** Both boards are fully routed with real connectors. Do not regenerate placement, rebuild the boards from the generators or run a router on the working files: the generators do not reproduce this layout.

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
- **Carrier windows** under the modules are part of the design since 2026-12-29 (`D-31`).

### Results

All values are `[MODEL][TO-VERIFY]`.

- Impedance, median per class: AXLink `86.9` (Base) and `87.3 Ohm` (Mezz), PCIe `88 Ohm`, clocks `86 Ohm`, SFP+ `100` and `102 Ohm`, USB `90` and `94 Ohm`. The coupled runs compute to `84.5 Ohm`. The medians are higher because they include the short uncoupled escapes at pads. The highest values are on short nets between AC coupling capacitors and sockets, up to `102 Ohm`.
- Cross-board 32 GT/s, 24 lanes: worst P to N mismatch `0.043 mm` against `0.10 mm`. Worst loss `-24.1 dB` nominal and `-25.9 dB` worst case against 28 dB. No closed eye in the linear screen.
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
- shorter seals near the 0402 and 0201 parts, and `0.30 mm` more height for the exhaust duct over a SOIC-8;
- dual-slot PCIe bracket with the chassis ear, two screw holes and the bottom tongue;
- San Ace 40 fan models with frame, mounting holes, hub and blades.

Result: `0` clashes between cooling parts and both boards (`1278` bodies). Total mass of the cooling assembly model is `1092.8 g`, of which `345.3 g` are boards, SOMs and other reference parts. Details are in `docs/thermal_cooling_design_a4.md` Section 0. The simulation is a 1D model; the plenum changes are not in it, and 3D CFD (`THM-1`) is still open.

### Open items before fabrication

1. **32 GT/s sign-off (`F-14`)** needs vendor IBIS-AMI models, 3D models of vias and connector launches, and the fabricator stack. The `60 mm` and `55 mm` length premises are not met by this placement.
2. **Carrier BOM (`F-15`)** is estimated at `$377.77/card`. This value was accepted on 2026-12-29.
3. **Footprints not yet checked against drawings:** MCIO `G97R21312HR`, `TPS548B28` RWW, `TPS259850` RQP, `TMUXHS4212` RKS, `SY8388A`, the A256S socket and the Molex power parts.
4. **A256S height (`F-16`):** the Axera STEP and the Axera drawing disagree by `1.97 mm` on the SoC. The heatsink follows the STEP. Confirm before ordering the heatsink; the PCBs are not affected.
5. `AX-1` to `AX-5`, `FAB-1/2` and `THM-1` remain open. The message for Axera is in `docs/gate0_vendor_checklist.md` Section 1.
6. `docs/mcu_pinout_a4.md` still describes the single-fan pin map of Rev. 1.4. The current pins are in `hardware/libraries/stm32g030c8t6_pinout_verified.json`: `FAN0_TACH` 2, `FAN1_TACH` 9, `FAN0_PWM` 28, `FAN1_PWM` 46. Some rows of `docs/bom_carrier_a4.md` are also older than Rev. 1.6.

### Repeat the checks

Results and data files are in [simulations](simulations/README.md). From the repository root (the Base DRC takes about 4 minutes):

```bash
for b in Base Mezz; do
  f=hardware/TorusCore_A4_$b/TorusCore_A4_$b
  kicad-cli pcb drc --severity-all --format json -o /tmp/drc_$b.json $f.kicad_pcb
  kicad-cli sch erc --severity-all --format json -o /tmp/erc_$b.json $f.kicad_sch
  kisi power $f.kicad_pcb > /tmp/power_$b.json
done
```

## Rules for changes

- Fabrication stays on HOLD (`G6`). Do not order parts or boards from these files.
- The KiCad files are the source of truth for parts and positions. The generators rebuild libraries, schematics and placement only. Do not run `build_pcbs.py` on the project files: it discards the routed layout. `build_cooling_solidcraft.py` is safe to run.
- For a layout change, work on a copy, refill the zones, repeat the DRC and confirm that each `SW_*` pour is still one island.
- The controller stays `STM32G030C8T6`.
- Fans: two channels of 25 kHz PWM, full speed when the controller resets, tachometer inputs that survive a short to 12 V, and a fan supply protection that does not trip the main eFuse. `U_EFUSE_FAN` is `TCKE812NA` and `U_TEMP_EXH` is `LM75BD`.
- A new laminate needs a price comparison first.
- The connectors between the boards must stay aligned: `dX = 0.00 mm` and `dY = 0.00 mm`. The five mounting holes of each module must stay within `0.1 mm` of the Axera model.

## Next steps

1. Check the remaining footprints against manufacturer drawings (open item 3).
2. Get the answers from Axera (`AX-1` to `AX-5`) and from the board maker (`FAB-1/2`).
3. Update `docs/mcu_pinout_a4.md` and the older rows of `docs/bom_carrier_a4.md`.
