<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Board and assembly checks

# Board and assembly checks

These checks compare the boards with their rules, their schematics and the mechanical parts around them. All were run on 2026-12-30 with KiCad 10.0.9.

## Electrical and layout rules

| Check | PCB-A | PCB-B |
| :--- | ---: | ---: |
| Layout rule errors (DRC) | 0 | 0 |
| Missing connections | 0 | 0 |
| Schematic errors (ERC) | 0 | 0 |
| Pads that differ from the schematic | 0 | 0 |
| Parts equal to the library | 471 of 471 | 190 of 190 |

All severities are on, together with 13 project rules for each board. The library test inside KiCad is switched off, because some silkscreen text was moved. A separate comparison of all pads replaces it.

Reports: PCB-A [DRC](data/pcb-a_drc.json) and [ERC](data/pcb-a_erc.json), PCB-B [DRC](data/pcb-b_drc.json) and [ERC](data/pcb-b_erc.json).

## Clashes in 3D

<p><img src="../assets/renders/card-open.webp" width="100%" alt="Card without the upper board and backplate"></p>

| Pair of parts | Bodies | Clashes |
| :--- | ---: | ---: |
| Cooling parts, pads, screws and module envelopes with each other | 393 | 0 |
| The same parts with both boards and the bridge | 2,187 | 0 |

The detailed Axera model of each module has thousands of bodies and is not part of the second check. It was checked against the card in revision 1.6 (0 clashes). In revision 1.7 the modules are represented by envelopes with the official heights and by their memory chips.

## Height inside the slot

| Level | Height |
| :--- | ---: |
| Lower backplate, below PCB-A | 2.55&nbsp;mm |
| PCB-A | 0 to 1.64&nbsp;mm |
| Heatsink | 8.34 to 24.14&nbsp;mm |
| PCB-B | 30.84 to 32.48&nbsp;mm |
| Top of the upper backplate | 33.88&nbsp;mm |
| Limit for a dual-slot card | 34.79&nbsp;mm |

The margin is 0.91 mm, and 0.56 mm with normal production tolerances. If every tolerance adds up in the worst direction, the card is 0.21 mm too high.

> [!WARNING]
> The module height is not certain. The Axera 3D model gives 3.97 mm for the main chip and the Axera drawing gives 2.00 mm. The heatsink follows the 3D model. Do not order it before Axera confirms the value (`F-16`).

## Mass

| Part | Mass |
| :--- | ---: |
| Heatsink | 509&nbsp;g |
| Backplates | 165&nbsp;g |
| SSD heatsinks, thermal pads and compound | 42&nbsp;g |
| Fans and intake duct | 75&nbsp;g |
| Bracket and seals | 37&nbsp;g |
| Exhaust duct | 15&nbsp;g |
| Bridge with sockets | 36&nbsp;g |
| Screws, standoffs and 12 V harness | 29&nbsp;g |
| Switch heatsink | 4&nbsp;g |
| Boards, modules and other parts | 336&nbsp;g |
| **Total** | **1,248&nbsp;g** |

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
