<!-- SPDX-License-Identifier: CERN-OHL-S-2.0 -->
[TorusCore](../README.md) / Hardware files

# Hardware files

KiCad 10 projects, parts list, 3D models and the scripts that make them, all for revision 1.8.

> [!WARNING]
> **Do not order or build the boards.** They are routed and pass the rule checks, but fabrication is on hold (`G6 FAB HOLD`). No Gerber files are published. The [status page](../docs/status.md) lists what is open.

<p><img src="../docs/assets/renders/module-connector.webp" width="100%" alt="Module lifted from the carrier, with its press-on connector"></p>

## Boards

| Folder | Board |
| :--- | :--- |
| [`TorusCore_A4_Base`](TorusCore_A4_Base) | PCB-A, lower board, 312 x 111.15 mm, 8 layers |
| [`TorusCore_A4_Mezz`](TorusCore_A4_Mezz) | PCB-B, upper board, 245 x 98 mm, 8 layers |
| [`TorusBridge_A4`](TorusBridge_A4) | Bridge between the two boards of a card, 10 layers |
| [`TorusBridge_A8`](TorusBridge_A8) | Bridge for two cards, 10 layers. **Proposal, pending Axera approval** (`D-38`) |

All four have 0 rule errors, 0 missing connections and 0 schematic errors, with all rules active and the copper areas filled again. PCB-A and PCB-B also have a STEP file of revision 1.8. PCB-B is mounted face down, so it is mirrored against PCB-A.

**Every board has its name and revision printed on it.** PCB-A has them above the PCIe contacts, where you can read them also on a closed card. PCB-B has them below its power connector. Both carriers have the text on both sides. A carrier without this text comes from older files.

## Parts list

- [`bom_toruscore_a4_rev1_8.csv`](bom_toruscore_a4_rev1_8.csv): every part with reference, maker, number, price and stock. **$396.37 for one card** with the bare boards, without the bridge. Explained on the page [parts list](../docs/bom_carrier_a4.md).
- [`bom_toruscore_a4_rev1_4.csv`](bom_toruscore_a4_rev1_4.csv): older list, kept only for the history. **Do not order from it.**

## Libraries

Folder [`libraries`](libraries):

- **Symbols, footprints and 3D models:** `TorusCore_A4.kicad_sym`, `TorusCore_A4.pretty`, `TorusCore_A4.3dshapes`. The module is the official Axera model `Axera_A256S_Official_3106B.step`.
- **Contact tables, compared with the data sheets:** `a256s_pinout_verified.json` (644 contacts of the module), `pi7c9x3g808gp_pinout_verified.json` (196 contacts of the PCIe switch), `stm32g030c8t6_pinout_verified.json` (48 pins of the controller).

## 3D models of the card

Folder [`mechanical`](mechanical), made with SolidCraft 0.47.0:

- **Heatsink:** `toruscore_a4_heatsink`, as `.sc`, `.step` and `.json`, and the [drawing for the maker](mechanical/toruscore_a4_heatsink_drawing.pdf). 150 bodies, 0 clashes. Explained on the [heatsink page](../docs/heatsink.md).
- **Cooling parts alone:** `toruscore_a4_cooling`, as `.sc`, `.step` and `.json`. Heatsink, backplates, duct, fans, bracket, screws, pads and bridge. 476 bodies, 0 clashes.
- **Complete card:** `toruscore_a4_full_assembly`, as `.sc`, `.step.gz` and `.json`. The same parts with both real boards. 2382 bodies, 0 clashes. The STEP file is compressed because it is larger than 100 MB.

Sizes, materials and assembly are on the page [cooling design](../docs/thermal_cooling_design_a4.md).

## Scripts

Folder [`scripts`](scripts):

- **`build_bom.py`** makes the parts list and the list on the parts page from the boards. With `--check` it only compares them.
- **`build_heatsink_solidcraft.py`** makes the 3D model and the drawing of the heatsink.
- **`build_cooling_solidcraft.py`** makes the 3D models of the card and stops if parts overlap.
- **`build_3d_models.py`, `build_libraries.py`** make footprints and 3D models of parts.
- **`build_schematics.py`, `build_pcbs.py`, `route_astar.py`, `build_toruscore_a4.py`** made the drafts of revisions 1.4 to 1.6. **Do not run them on the project files:** the boards were changed by hand after them, and the scripts would remove all corrections. Their output `schematic_pin_net_manifest.json` is out of date.

## What must be closed before fabrication

- **Axera (`AX-4` to `AX-6`):** connector and windows of the module, height of its main chip, electrical models of the 32 GT/s lanes, supply data.
- **Diodes (`DI-4`):** the clock outputs of the PCIe switch may need resistors. The answer can change the boards.
- **Board maker (`FAB-1`, `FAB-2`):** stack, impedance of 85 Ω ±10% and loss, with a test coupon. The list is on the [supplier page](../docs/gate0_vendor_checklist.md#3-board-maker), the prices in the [design specification](../DESIGN_SPEC.md#31-low-cost-laminate-lock-d-14-d-30).
- **Temperature (`THM-1`):** a full 3D simulation of air and heat or a measurement, best with a first sample of the heatsink.

## Repeat the checks

From the main folder, with the Python of KiCad 10:

```bash
python3 docs/calc/check_a4.py
python3 docs/calc/check_bridge17.py
python3 docs/calc/lane_coupling.py --boards
python3 hardware/scripts/build_bom.py --check
python3 docs/calc/check_docs.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py
python3 docs/calc/heatsink_a4.py
python3 hardware/scripts/build_heatsink_solidcraft.py
python3 hardware/scripts/build_cooling_solidcraft.py --mode both
for b in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  kicad-cli sch erc --severity-all --exit-code-violations \
    -o /tmp/$b-erc.rpt hardware/$b/$b.kicad_sch
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity \
    --exit-code-violations -o /tmp/$b-drc.rpt hardware/$b/$b.kicad_pcb
done
```

- **PCB-A** needs about 5 GB of memory and 6 to 10 minutes. `--refill-zones` is important: without it the check uses the copper areas saved in the file.
- **`build_cooling_solidcraft.py`** needs about 16 GB of memory, SolidCraft and the STEP files of both boards.
