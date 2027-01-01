<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Temperature and noise

# Temperature and noise

The main chips and the memory of the modules must stay at or below 80 °C. Two fan kits of the same size and with the same connector do this (`D-48`):

- **Quiet kit:** two San Ace 40 `9GA0412P3J01`, 18,000 rpm. For air up to 35 °C and up to 215 W.
- **Hot kit:** two Mechatronics `MR4028W12B1+6-RSR`, 24,000 rpm. For air up to 42 °C and up to 233 W, or air of 45 °C and up to 200 W.

**Do not use the quiet kit with air above 35 °C.** The hot kit is louder: about 5 dB more at the same airflow, and 68 dBA at full speed.

> [!NOTE]
> These are models. The card has not been built or measured.

**On this page:** [six conditions](#six-operating-conditions) · [lowest fan speed](#lowest-fan-speed) · [changing load](#fifteen-minutes-of-changing-load) · [fans](#choice-of-the-fans) · [heatsink](#choice-of-the-heatsink) · [other parts](#other-parts) · [ports and sensors](#pcie-switch-sfp-modules-and-sensors) · [server](#in-a-server-without-own-fans) · [limits of the model](#what-the-model-leaves-out)

## Six operating conditions

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Bar charts of chip temperature, memory temperature and fan noise in six conditions">
</picture>
</p>

| Load, air | Fans | Main chip |
| :--- | ---: | ---: |
| Idle, 45&nbsp;W, 25&nbsp;°C air | 35%<br>34.2&nbsp;dBA | 51.3&nbsp;°C |
| LLM decode, 120&nbsp;W, 30&nbsp;°C | 55%<br>44.0&nbsp;dBA | 69.5&nbsp;°C |
| Full load, 200&nbsp;W, 30&nbsp;°C | 78%<br>51.6&nbsp;dBA | 76.1&nbsp;°C |
| Sustained peak, 215&nbsp;W, 35&nbsp;°C | 93%<br>55.4&nbsp;dBA | 77.8&nbsp;°C |
| Hot room, 200&nbsp;W, 45&nbsp;°C, hot kit | 100%<br>68.0&nbsp;dBA | 77.4&nbsp;°C |
| Emer&shy;gency, 233&nbsp;W, 42&nbsp;°C, hot kit | 100%<br>68.0&nbsp;dBA | 78.2&nbsp;°C |

- **"Main chip"** is the surface of the hottest one of the four. "Fans" shows their speed and noise. The power is the heat that reaches the heatsink.
- **The fan speed is the one that the [firmware](../thermal_cooling_design_a4.md#fans-and-their-control) sets** (`D-71`). The first four rows use the quiet kit.
- **In the last two rows the memory is the hottest part:** 78.5 and 78.8 °C.
- **The noise target of 38 dBA during decode is not met.** The fans need 44.0 dBA. For the main chips alone 48% and 41.1 dBA would be enough, but the same air also cools the SSDs and the PCIe switch ([reasons](#other-parts)).

> [!IMPORTANT]
> **Older versions of this page were too optimistic.** They counted with a chip surface of 35 x 35 mm, the size of the package. The newest 3D model of Axera and its product picture show a bare chip of only 12.8 x 10.0 mm. The heat is much more concentrated, so the chips get hotter. The new [heatsink](../heatsink.md) (`D-70`) is calculated for this.

## Lowest fan speed

The surface of the chips is not the only limit. The memory on the far side of the modules is cooled through the boards and the backplates. This calculation follows the heat through module, board and backplate and finds the lowest fan speed at which chips and memory stay at or below 80 °C.

| Kit, load, air | Fans | Stress case |
| :--- | ---: | ---: |
| Quiet, 120&nbsp;W, 30&nbsp;°C | 47% | 50% |
| Quiet, 200&nbsp;W, 30&nbsp;°C | 72% | 80% |
| Quiet, 215&nbsp;W, 35&nbsp;°C | 88% | 99% |
| Hot, 200&nbsp;W, 30&nbsp;°C | 55% | 61% |
| Hot, 215&nbsp;W, 35&nbsp;°C | 67% | 76% |
| Hot, 233&nbsp;W, 35&nbsp;°C | 72% | 82% |
| Hot, 215&nbsp;W, 42&nbsp;°C | 86% | 100% |
| Hot, 233&nbsp;W, 42&nbsp;°C | 94% | 82.0&nbsp;°C |
| Hot, 200&nbsp;W, 45&nbsp;°C | 91% | 80.8&nbsp;°C |
| Hot, 215&nbsp;W, 45&nbsp;°C | 80.4&nbsp;°C | 83.1&nbsp;°C |

Where the table shows a temperature, full speed is not enough: it is the hottest part at 100%.

- **Stress case:** 10% less fan pressure, a layer of compound twice as thick and a worse contact of the memory pads (0.75 K/W in place of 0.50 K/W). These are assumptions. They show how much room is left.
- **215 W with 45 °C air** is about half a degree too much for the memory if no air moves behind the card. With slow air along the backplates the memory is 4 °C cooler. Without this air use at most 200 W.
- **The [firmware](../../firmware/README.md) asks for less load at 80 °C,** if full speed is not enough.
- **Measure on the first boards:** real fan speed and airflow, the pads and the hottest memory chip.

<details>
<summary><b>Inputs of this calculation and data of the hot fan</b></summary>

- One module gives 52 W: 44 W from the main chip and 1 W from each of its eight memory chips.
- Three layers on each side of the card: modules, carrier board, backplate. The heat flows along the layers and from one to the next, also through the contacts of the connector.
- The pads of the memory have 6 W/(m K). On the far side they sit on raised aluminium blocks in the windows of the boards.
- Each 5 V converter gives 2 W to its backplate.
- The outside of the backplates loses heat to still air, 12 W/(m² K).
- The hot fan is rated 909 Pa, 32.6 CFM, 65 dBA and 19.2 W. [DigiKey](https://www.digikey.com/en/products/detail/mechatronics-fan-group/MR4028W12B1-6-RSR/13428208) had 322 pieces at $23.63 on 2026-12-30.
- Two hot fans can draw 3.2 A. The resistor of the fan eFuse therefore changes from 30.1 kΩ to 24 kΩ, which raises the limit from about 3.5 A to about 4.4 A. This is an estimate from the data of the same eFuse family.

</details>

All values: [cooling_limits.csv](data/cooling_limits.csv).

## Fifteen minutes of changing load

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/transient-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/transient-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/transient-dark.svg">
  <img src="../assets/charts/transient-light.svg" width="100%" alt="Load, chip temperature and fan noise over 900 seconds at three air temperatures">
</picture>
</p>

The load goes from idle to decode, then to 215 W and for one minute to 233 W. The fans follow the curves of the [firmware](../thermal_cooling_design_a4.md#fans-and-their-control). Their speed changes by at most 6% per second, so the noise has no sudden jumps.

| Air, kit | Highest chip | Noise at 215&nbsp;W |
| :--- | ---: | ---: |
| 30&nbsp;°C, quiet | 73.7&nbsp;°C | 52.4&nbsp;dBA |
| 35&nbsp;°C, quiet | 77.2&nbsp;°C | 54.1&nbsp;dBA |
| 42&nbsp;°C, hot | 77.1&nbsp;°C | 65.7&nbsp;dBA |

## Choice of the fans

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/fan-curves-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/fan-curves-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/fan-curves-dark.svg">
  <img src="../assets/charts/fan-curves-light.svg" width="100%" alt="Pressure and airflow curves of seven fan options with the resistance curve of the card">
</picture>
</p>

A fan works where its curve meets the dashed resistance curve of the card (dots). Quiet PC fans do not have enough pressure for this heatsink.

Hottest chip in °C, with the fans at full speed and 215 W:

| Fans | Air 35&nbsp;°C | Air 45&nbsp;°C |
| :--- | ---: | ---: |
| 2x San Ace 40 `9GA0412P3J01`, **quiet kit** | 75.5 | 86.3 |
| 2x Mechatronics, **hot kit** | 68.9 | 79.4 |
| 1x San Ace B97 `9BMB12P2S01` | 74.5 | 85.3 |
| 2x San Ace 38 `9GA0312P3J001` | 73.3 | 84.0 |
| 2x Arctic `S4028-15K` | 89.9 | 101.6 |

2x Arctic `S4028-6K` and 2x Noctua `NF-A4x20` cannot cool the card at all.

## Choice of the heatsink

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/fin-sweep-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/fin-sweep-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/fin-sweep-dark.svg">
  <img src="../assets/charts/fin-sweep-light.svg" width="100%" alt="Thermal resistance and pressure drop against the number of fins">
</picture>
</p>

More fins cool better but slow the air. With 54 fins the thermal resistance from the plates to the air is 0.106 °C/W, the pressure drop is 44.1 mmH₂O at 22 CFM and the gap between fins is 1.31 mm, which is normal for stacked fins.

| Fins | Noise, 120&nbsp;W | Chip, 233&nbsp;W |
| ---: | ---: | ---: |
| 44 | 38.2&nbsp;dBA | 81.2&nbsp;°C |
| 48 | 39.2&nbsp;dBA | 79.6&nbsp;°C |
| **54** | **41.1&nbsp;dBA** | **78.3&nbsp;°C** |

- **Noise:** quiet kit, decode with 120 W and 30 °C air, chip at 78 °C. The card itself stays at 44.0 dBA, because SSDs and PCIe switch need the air.
- **Chip:** hot kit at full speed, 233 W and 42 °C air.

54 fins were chosen because the quality of heat pipes and compound is not known yet: [weak ones](../heatsink.md#open-points) cost 2 to 3 °C. If the first sample is good, a stack with fewer fins and larger heatsinks for SSDs and PCIe switch can make the card quieter. The [heatsink page](../heatsink.md#other-designs) compares also other materials.

## Along the card

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/axial-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/axial-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/axial-dark.svg">
  <img src="../assets/charts/axial-light.svg" width="100%" alt="Temperature of the heatsink plate along the card, with heat pipes and with solid copper">
</picture>
</p>

The two modules near the bracket receive warmer air. The heat pipes spread the heat, so these modules are only 2.8 °C hotter than the others. With plates of solid copper the difference would be 10.1 °C.

## Other parts

| Part | Result | Limit |
| :--- | ---: | ---: |
| Memory on the backplates, hot kit, 233&nbsp;W, 42&nbsp;°C air | 78.8&nbsp;°C | 80&nbsp;°C |
| Memory on the backplates, hot kit, 200&nbsp;W, 45&nbsp;°C air | 78.5&nbsp;°C | 80&nbsp;°C |
| Memory on the heatsink, hot kit, 233&nbsp;W, 42&nbsp;°C air | 72.9&nbsp;°C | 80&nbsp;°C |
| SSD at 3&nbsp;W, quiet kit at 93%, 35&nbsp;°C air | 61.9&nbsp;°C | 70&nbsp;°C |
| SSD at 3&nbsp;W, quiet kit at 55%, 30&nbsp;°C air | 68.0&nbsp;°C | 70&nbsp;°C |
| SSD at 3&nbsp;W, hot kit, 45&nbsp;°C air | 67.1&nbsp;°C | 70&nbsp;°C |
| Power stage chip | 92.3&nbsp;°C | 125&nbsp;°C |
| PCIe switch chip, quiet kit at 55%, 30&nbsp;°C air | 96.9&nbsp;°C | 125&nbsp;°C |

The margins on memory and SSD are small and depend on estimated pad and contact values. They need a measurement.

**Why the fans run at 55% while a model answers.** The controller cannot see the temperature of SSDs and PCIe switch. At 48%, enough for the main chips, a drive that writes at its full 3 W would reach 71.7 °C, and the switch 106.9 °C.

## PCIe switch, SFP+ modules and sensors

These parts stand at the front of PCB-A, below the exhaust duct. Hardly any air moves there, so they are almost as warm as the board around them.

| Part | Air 30&nbsp;°C | Air 45&nbsp;°C |
| :--- | ---: | ---: |
| PCIe switch, chip | 96.9&nbsp;°C | 91.4&nbsp;°C |
| Optical modules, 1.5&nbsp;W each | 74.9&nbsp;°C | 82.4&nbsp;°C |
| Optical modules, 1.0&nbsp;W each | 68.8&nbsp;°C | 76.3&nbsp;°C |
| Exhaust sensor | 72.1&nbsp;°C | 76.7&nbsp;°C |
| Board sensor | 73.2&nbsp;°C | 79.4&nbsp;°C |

- **Air of 30 °C:** the higher value of two conditions, 120 W with the fans at 55% and 200 W at 78%, quiet kit.
- **Air of 45 °C:** 200 W, hot kit at full speed.

What this means:

- **Take optical modules for 85 °C (`F-35`),** until their temperature is measured. Standard ones allow 70 °C on the case. In the model that is enough only with at most 1.0 W each in air of 30 °C.
- **Both sensors show the board, not the air.** The exhaust air has only about 60 °C. The limits of the [firmware](../thermal_cooling_design_a4.md#temperature-limits-in-the-firmware) take this into account (`D-71`).
- **How sure it is:** the slow air around these parts is an estimate. With other assumptions the sensors change by up to 5 °C and the switch by up to 7 °C. The optical modules would be up to 16 °C cooler if more air of the room reached them through the bracket. `cooling_limits.py --check` lists all cases. Measure all of these parts on the first boards.

## In a server without own fans

If the server pushes 25 CFM through the card, the chips reach 77.5 °C at 200 W and 79.6 °C at 215 W with air of 45 °C, and 78.4 °C at 233 W with air of 42 °C. At 2,000 m altitude with 35 °C air and 215 W they reach 73.4 °C.

The card needs a pressure of 72.6 mmH₂O (712 Pa) for this airflow. Only strong server fans reach it.

## What the model leaves out

- **Heatsink in 3D, air in 1D.** The heat flow in blocks, pipes and strips is a [3D calculation](../heatsink.md#repeat-it). The air between the fins comes from a formula. The loss of the duct and of the bracket grille comes from the [3D flow](airflow.md).
- **Heat pipes.** Wick and steam are assumed with values on the safe side.
- **Compound.** 0.08 °C·cm²/W, the highest value of the PTM7950 data sheet (0.04 to 0.08).
- **The limit itself.** The Axera specification gives 80 °C for the surface of the plate that takes the heat, and the chip slows down at 100 °C inside. This project keeps 80 °C already on the chip, which is stricter.
- **Air in the PC.** Its temperature is an input, not a result.
- **Noise** comes from fan data sheets and a scaling law, not from a recording.

## Repeat it

```bash
python3 docs/calc/heatsink_a4.py
python3 docs/calc/cooling_limits.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py
```

Full output: [heatsink_a4.txt](data/heatsink_a4.txt), [thermal_a4.txt](data/thermal_a4.txt), [thermal_sim_a4.txt](data/thermal_sim_a4.txt).

---

Next: [Airflow in the duct](airflow.md)
