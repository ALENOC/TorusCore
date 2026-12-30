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

The largest drop is 2.08%, on the 3.3 V rail of PCB-A. The project limit is 5%.

| Rail | Board | Load | Drop |
| :--- | :---: | ---: | ---: |
| `+12V_AUX_A` | A | 10.9&nbsp;A | 175.7&nbsp;mV |
| `+12V_AUX_B` | B | 9.6&nbsp;A | 134.0&nbsp;mV |
| `+3V3_A` | A | 3.0&nbsp;A | 68.7&nbsp;mV |
| `+12V_AUX_B` | A | 9.6&nbsp;A | 30.1&nbsp;mV |
| `+5V0_M3` | B | 10.0&nbsp;A | 26.9&nbsp;mV |
| `+5V0_M1` | A | 10.0&nbsp;A | 19.2&nbsp;mV |
| `+0V95_SW` | A | 2.6&nbsp;A | 12.5&nbsp;mV |

No via carries more than its estimated capacity for a 10 °C rise.

The 12 V rails lose more than in revision 1.6, because the 12 V layer now passes between groups of vias near the bridge contacts. In a few gaps of less than 1 mm the current density is high, up to about 1,100 A/mm² on `+12V_AUX_A`. The copper around these gaps is wide and carries the heat away ([estimate](#current-density-in-narrow-gaps)).

## Power balance

| | PCB-A | PCB-B |
| :--- | ---: | ---: |
| Power in | 250.0&nbsp;W | 115.1&nbsp;W |
| Power to the loads | 239.9&nbsp;W | 106.5&nbsp;W |
| Lost on the board | 10.1&nbsp;W | 8.6&nbsp;W |

PCB-A also feeds PCB-B, so the input of PCB-A is the total of the card. It includes 50 W for each module. The 12 V cable connector carries 20.5 A.

## Current density in narrow gaps

At 1,100 A/mm² a copper neck of 1 mm between two wide areas becomes about 9 °C warmer than its ends. A neck of 0.5 mm becomes about 2 °C warmer. The formula is J² ρ L² / 8k with warm copper and without any help from the board material. The gaps in this layout are shorter than 1 mm, so they are accepted.

## Loss of cooling

Each single fault has at least one way to turn the modules off:

| Fault | What stops the modules |
| :--- | :--- |
| One fan stops | Its tachometer, then the controller |
| Fan supply fails | Hardware turns branch B off. Both tachometers, then the controller, turn A off |
| Grille blocked, fans turn | Module temperatures over I2C, then the controller. The exhaust sensor turns A off at 80 °C in hardware |
| Temperature data missing or old | The controller treats it as a fault |
| Controller frozen | Watchdog reset. The enable resistors then turn both branches off |

Two faults together, for example a frozen controller without a working watchdog and a stopped fan, are not covered. The [cooling guard](../../firmware/cooling_guard.h) contains the decision logic and a test. The complete firmware is not written yet, and the card must not run without it.

On the first boards test each line of the table. Record both eFuse enables, the fan supply, the resets and the memory temperature. The shutdown must come before the hottest part reaches its limit.

## Input protection

When one eFuse opens at 84 A, the energy in the cable raises the 12 V input. The older estimate was 17.3 V at the input with both branches off. A branch that is off does not see this voltage. The converters matter only on the branch that stays on, and there their own capacitors share the energy.

| Branch that stays on | Highest voltage at its converters | Operating limit |
| :--- | ---: | ---: |
| A | 15.1 V | 16 V |
| B | 15.0 V | 16 V |

This is the worst of 16 cases: 0.15 and 0.8 µH of cable, 42 and 84 A, two capacitor and clamp corners, supply 12.6 V. [Data](data/input_transient.csv), script `docs/calc/input_transient.py`. [TPS548B28, p. 5](https://www.ti.com/lit/ds/symlink/tps548b28.pdf#page=5) gives 16 V as operating limit and 18 V as absolute limit. Fast ringing is not in the model: measure it on the first boards.

## 5 V converters

A check against the TI layout rules found a missing part. TI requires a 1 µF capacitor directly at VIN pin 21. The boards had only a 22 µF capacitor 2.9 mm away. All four converters now have the 1 µF part at the pin, and a 10 µF part behind it (`D-49`). The second small capacitor, which TI recommends at pin 10, has no free place. Check the ringing of the switch node on the first boards.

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
