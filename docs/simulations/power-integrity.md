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

The 12 V rails lose more than in revision 1.6, because the 12 V layer now passes between groups of vias near the bridge contacts. In a few gaps of less than 1 mm the current density is high, up to about 1,100 A/mm² on `+12V_AUX_A`. The copper around these gaps is wide and carries the heat away, but a thermal test on the first boards must confirm it.

## Power balance

| | PCB-A | PCB-B |
| :--- | ---: | ---: |
| Power in | 250.0&nbsp;W | 115.1&nbsp;W |
| Power to the loads | 239.9&nbsp;W | 106.5&nbsp;W |
| Lost on the board | 10.1&nbsp;W | 8.6&nbsp;W |

PCB-A also feeds PCB-B, so the input of PCB-A is the total of the card. It includes 50 W for each module. The 12 V cable connector carries 20.5 A.

## Loss of cooling

A single open fan supply after the branch split, for example a disconnected fan header, can stop one fan while `+12V_FAN` remains present. Both eFuses can stay enabled. If the common fan eFuse opens, the hardware interlock inhibits **B only**. A can still power M0 and M1. Without moving air the exhaust sensor may never see the module hot spot. A blocked grille can even leave both tachometers valid.

The [cooling guard](../../firmware/cooling_guard.h) gates load permission on fresh pulses from both fans, A power good and valid telemetry. Losing any one after spin-up latches shutdown. This has no extra parts cost. It depends on a running controller and qualified inputs. It cannot catch a blocked duct by RPM alone. Use independent overtemperature or airflow protection for that case and verify the watchdog disables the outputs on a frozen controller. The exhaust trip must not be the only temperature check.

On the first boards inject both tach losses separately, fan rail loss, airflow obstruction, stuck telemetry, watchdog reset and A power loss. Record PA9, PA10, both eFuse enables, fan rail, resets, rail decay and bottom memory temperature. Do not retry on sensor hysteresis. Require shutdown before the hottest package reaches its limit, including detection and rail decay.

## Input protection

The 17.3 V estimate for opening at 84 A applies at the input. [TPS25985x, electrical characteristics, p. 7](https://www.ti.com/lit/ds/symlink/tps25985.pdf#page=7) gives a rising overvoltage threshold of 15.7 to 17.9 V. A device at the upper end may remain on throughout a 17.3 V pulse. The threshold is not a clamp. [TPS548B28, ratings and operating conditions, p. 5](https://www.ti.com/lit/ds/symlink/tps548b28.pdf#page=5) gives 16 V maximum operating VIN and 18 V absolute maximum. The worst threshold leaves just 0.1 V to absolute maximum before delay or ringing.

Probe both sides of each eFuse and each buck input relative to its local ground on simultaneous and single-branch trips. Include high line, hot TVS, harness inductance and load release. Require operation within the recommended range or documented transient acceptance from the manufacturer. Revisit the clamp or protection circuit if that cannot be shown. No transient clearance follows from the DC results.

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
