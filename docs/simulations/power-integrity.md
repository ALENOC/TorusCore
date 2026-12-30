<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Power supply

# Power supply

Current through copper loses a little voltage on the way to each chip. This test computes the loss on every supply rail of the routed boards at full load.

## Voltage drop

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/dc-drop-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/dc-drop-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/dc-drop-dark.svg">
  <img src="../assets/charts/dc-drop-light.svg" width="100%" alt="The ten supply rails with the largest voltage drop in percent">
</picture>
</p>

The largest drop is 2.02%, on the 3.3 V rail of PCB-A. The project limit is 5%.

The table shows the boards after the corrections of `D-41`. The chart was made just before them.

| Rail | Board | Load | Drop |
| :--- | :---: | ---: | ---: |
| `+12V_AUX_A` | A | 10.9&nbsp;A | 171.7&nbsp;mV |
| `+12V_AUX_B` | B | 9.6&nbsp;A | 132.4&nbsp;mV |
| `+3V3_A` | A | 3.0&nbsp;A | 66.6&nbsp;mV |
| `+12V_AUX_B` | A | 9.6&nbsp;A | 30.1&nbsp;mV |
| `+5V0_M3` | B | 10.0&nbsp;A | 26.8&nbsp;mV |
| `+5V0_M1` | A | 10.0&nbsp;A | 19.0&nbsp;mV |
| `+0V95_SW` | A | 2.6&nbsp;A | 12.5&nbsp;mV |

No via carries more than its estimated capacity for a 10 °C rise.

The 12 V rails lose more than in revision 1.6, because the 12 V layer now passes between groups of vias near the bridge contacts. In a few gaps of less than 1 mm the current density is high, up to about 1,100 A/mm² on `+12V_AUX_A`. The copper around these gaps is wide and carries the heat away, but a thermal test on the first boards must confirm it.

## Power balance

| | PCB-A | PCB-B |
| :--- | ---: | ---: |
| Power in | 250.0&nbsp;W | 115.1&nbsp;W |
| Power to the loads | 239.9&nbsp;W | 106.5&nbsp;W |
| Lost on the board | 10.1&nbsp;W | 8.6&nbsp;W |

PCB-A also feeds PCB-B, so the input of PCB-A is the total of the card. It includes 50 W for each module. The 12 V cable connector carries 20.5 A.

## What the test leaves out

- It is a DC calculation. Fast load steps and the capacitors are not included.
- The copper is at room temperature. Warm copper has more resistance.
- Converter efficiencies are data sheet or estimated values.

## Repeat it

```bash
kisi power hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kisi power hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```

Data: [dc_drop.csv](data/dc_drop.csv).

---

Previous: [Fast signals](signal-integrity.md) · Next: [Board and assembly checks](board-checks.md)
