<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Board and assembly checks

# Board and assembly checks

These checks compare the boards with their rules, their schematics and the mechanical parts around them. All were run with KiCad 10.0.9 on the final board files. All four boards were checked again on 2027-01-01 as revision 1.8, after the changes of the fast lanes (`D-67`, `D-68`). The complete card in 3D was checked on 2027-01-01 after `D-67`. The last change (`D-68`) moved only vias and tracks, no part, so the 3D result is the same.

## Electrical and layout rules

| Check | PCB-A | PCB-B |
| :--- | ---: | ---: |
| Layout rule errors (DRC) | 0 | 0 |
| Missing connections | 0 | 0 |
| Schematic errors (ERC) | 0 | 0 |
| Pads that differ from the schematic | 0 | 0 |
| Parts equal to the library | 498 of 498 | 211 of 211 |

All severities are on, together with the project rules: 18 for PCB-A, 15 for PCB-B. The library test inside KiCad is switched off, because some silkscreen text was moved. A separate comparison of all pads replaces it.

> [!IMPORTANT]
> **The earlier results of 0 errors were not complete.** Two of the project rules, for the distance of the SFP+ pairs and for the silkscreen, contained a wrong condition and never reported anything. They were corrected on 2026-12-31 (`D-56`). With the corrected rule the older PCB-A had three errors: 0.2395 mm where the rule asks for 0.254 mm. The boards were changed, and the table above is made with the corrected rules.

The rules cannot find everything. These extra checks also pass on both boards:

| Check | Result |
| :--- | :--- |
| Copper areas that hang on a connection thinner than 0.09 mm | None on 432 nets of PCB-A and 189 nets of PCB-B, without the ground net |
| Switch nodes of the converters | One piece of copper each |
| Copper under the edge contacts and in their bevel | None, except the contacts |
| Vias in pads | Marked as filled and capped on all four boards |
| Distance of 32 GT/s lanes of opposite direction | At least 0.30 mm on every run of 1.8 mm or more ([script](../calc/lane_coupling.py)) |

Reports: PCB-A [DRC](data/pcb-a_drc.json) and [ERC](data/pcb-a_erc.json), PCB-B [DRC](data/pcb-b_drc.json) and [ERC](data/pcb-b_erc.json).

## Clashes in 3D

<p><img src="../assets/renders/card-open.webp" width="100%" alt="Card without the upper board and backplate"></p>

| Pair of parts | Bodies | Clashes |
| :--- | ---: | ---: |
| Cooling parts, pads, screws and module envelopes with each other | 476 | 0 |
| The same parts with both boards and the bridge | 2,382 | 0 |

The table is from 2027-01-01, with the new [heatsink](../heatsink.md) (`D-70`).

The detailed Axera model of each module has thousands of bodies and is not part of these two checks: it needs too much memory. In the first check the modules are simple bodies with the heights of the newest Axera model: board, bare chip with its frame, memory chips and tall inductors. In addition all 1,151 parts of the newest detailed model were compared with the heatsink, each one as a simple box: apart from the main chip and its frame, none is closer than 0.64 mm.

## Height inside the slot

| Level | Height |
| :--- | ---: |
| Lower backplate, below PCB-A | 2.55&nbsp;mm |
| PCB-A | 0 to 1.64&nbsp;mm |
| Heatsink with its raised areas | 6.74 to 25.74&nbsp;mm |
| PCB-B | 30.84 to 32.48&nbsp;mm |
| Top of the upper backplate | 33.88&nbsp;mm |
| Limit for a dual-slot card | 34.79&nbsp;mm |

The margin is 0.91 mm, and 0.60 mm with normal production tolerances. If every tolerance adds up in the worst direction, the card is 0.06 mm too high.

> [!WARNING]
> The height of the main chip is not certain. The newest Axera 3D model gives 2.44 mm, the older one 3.97 mm and the drawing 2.00 mm. The heatsink follows the newest model. Do not order it before Axera confirms the value or a real module is measured (`F-16`).

## Mass

| Part | Mass |
| :--- | ---: |
| Heatsink with solder | 567&nbsp;g |
| Backplates | 164&nbsp;g |
| SSD heatsinks, thermal pads and compound | 45&nbsp;g |
| Fans and intake duct | 75&nbsp;g |
| Bracket and seals | 38&nbsp;g |
| Exhaust duct | 15&nbsp;g |
| Bridge with sockets | 36&nbsp;g |
| Screws, standoffs and 12 V harness | 30&nbsp;g |
| Switch heatsink | 4&nbsp;g |
| Boards, modules and other parts | 313&nbsp;g |
| **Total** | **1,287&nbsp;g** |

## Repeat it

The layout check of PCB-A takes about 6 minutes.

```bash
for b in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  f=hardware/$b/$b
  kicad-cli sch erc --severity-all --exit-code-violations $f.kicad_sch
  kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations $f.kicad_pcb
done
python3 hardware/scripts/build_cooling_solidcraft.py --mode both
```

The last command rebuilds the cooling assembly and repeats the first two clash checks. It needs SolidCraft and a STEP export of both boards.

---

Previous: [Power supply](power-integrity.md)
