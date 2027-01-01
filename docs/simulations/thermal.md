<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Temperature and noise

# Temperature and noise

The module tops and the memory packages below them must stay at or below 80 °C. The memory gets hot first when the air is warm. The card therefore has two fan kits of the same size and with the same connector (`D-48`):

- **Quiet kit:** two San Ace 40 `9GA0412P3J01`, 18,000 rpm. For air up to 35 °C and up to 215 W.
- **Hot kit:** two Mechatronics `MR4028W12B1+6-RSR`, 24,000 rpm. For up to 215 W at 45 °C and up to 233 W at 42 °C.

**Do not use the quiet kit with air above 35 °C.** The hot kit is louder: about 5 dB more at the same airflow, and up to 66 dBA at 92% speed.

> [!NOTE]
> These are 1D models. The card has not been built or measured.

## Six operating conditions

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Bar charts of module temperature and fan noise in six conditions">
</picture>
</p>

| Load, air | Fans | Module |
| :--- | ---: | ---: |
| Idle, 45 W, 25 °C air | 26%<br>27.7&nbsp;dBA | 52.7&nbsp;°C |
| LLM decode, 120 W, 30 °C | 41%<br>37.6&nbsp;dBA | 72.0&nbsp;°C |
| Full load, 200 W, 30 °C | 60%<br>45.9&nbsp;dBA | 76.9&nbsp;°C |
| Sustained peak, 215 W, 35 °C | 72%<br>49.9&nbsp;dBA | 78.3&nbsp;°C |
| Hot room, 215 W, 45 °C | 100%<br>57.0&nbsp;dBA | 79.4&nbsp;°C |
| Emer&shy;gency, 233 W, 42 °C | 100%<br>57.0&nbsp;dBA | 79.2&nbsp;°C |

"Fans" shows their speed and their noise. The power is the heat that reaches the heatsink. This table shows the quiet kit and the module only. In the last two rows the memory is over 80 °C, so they need the hot kit (see below). With 233 W and 45 °C air the modules would reach 82.3 °C.

The values are higher than those published for Rev. 1.6. The old model left out the loss of the air that leaves through the bracket, the losses in the intake and the drag of the SSD heatsinks. The [3D flow](airflow.md) showed both.

### Check the memory before choosing a fan speed

The table above shows the module tops only. A second calculation also checks the memory chips on the underside of the modules, which touch the backplates. It finds the airflow at which the two fans meet the resistance of the duct, and uses it for the modules and for the backplates.

| Kit, load, air | Fans | Memory, stress case |
| :--- | ---: | ---: |
| Quiet, 200&nbsp;W, 30&nbsp;°C | 63%<br>47&nbsp;dBA | 75.8&nbsp;°C<br>77.5&nbsp;°C |
| Quiet, 215&nbsp;W, 35&nbsp;°C | 80%<br>52&nbsp;dBA | 76.6&nbsp;°C<br>78.0&nbsp;°C |
| Hot, 200&nbsp;W, 30&nbsp;°C | 48%<br>52&nbsp;dBA | 75.7&nbsp;°C<br>77.4&nbsp;°C |
| Hot, 215&nbsp;W, 35&nbsp;°C | 61%<br>57&nbsp;dBA | 76.5&nbsp;°C<br>77.9&nbsp;°C |
| Hot, 215&nbsp;W, 42&nbsp;°C | 85%<br>65&nbsp;dBA | 77.0&nbsp;°C<br>78.0&nbsp;°C |
| Hot, 215&nbsp;W, 45&nbsp;°C | 92%<br>66&nbsp;dBA | 78.9&nbsp;°C<br>79.8&nbsp;°C |
| Hot, 233&nbsp;W, 35&nbsp;°C | 70%<br>60&nbsp;dBA | 75.8&nbsp;°C<br>77.0&nbsp;°C |
| Hot, 233&nbsp;W, 42&nbsp;°C | 92%<br>66&nbsp;dBA | 77.8&nbsp;°C<br>78.7&nbsp;°C |

- **Stress case:** 10% less fan pressure, and 0.75 K/W in place of 0.50 K/W between a memory chip and its pad. Both are assumptions. They show how much room is left.
- **233 W at 45 °C is not allowed with any kit.**
- **The fan speeds are starting points for the tests.** The [data file](data/cooling_limits.csv) also has the lowest speed that keeps the memory at 78 °C. The [firmware](../../firmware/README.md) uses full speed above 70 °C and asks for less load if this is not enough. Measure the real fan speed and airflow, the pads and the hottest memory chip on the first boards.

<details>
<summary><b>Inputs of this calculation and data of the hot fan</b></summary>

- Each backplate gets 8 W from the memory, which is part of the module power, and 10 W from other parts.
- One memory chip has 1 W. Its package is 1.062 mm deep, the largest value of the drawing, and the longer aluminium block is used.
- The outside of the backplate loses heat to still air, 12 W/(m² K).
- The value in the table is always the hotter one of module top and memory chip.
- The hot fan is rated 909 Pa, 32.6 CFM, 65 dBA and 19.2 W. [DigiKey](https://www.digikey.com/en/products/detail/mechatronics-fan-group/MR4028W12B1-6-RSR/13428208) had 322 pieces at $23.63 on 2026-12-30.
- Two hot fans can draw 3.2 A. The resistor of the fan eFuse therefore changes from 30.1 kΩ to 24 kΩ, which raises the limit from about 3.5 A to about 4.4 A. This is an estimate from the data of the same eFuse family.

</details>

## Fifteen minutes of changing load

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/transient-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/transient-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/transient-dark.svg">
  <img src="../assets/charts/transient-light.svg" width="100%" alt="Load, module temperature and fan noise over 900 seconds at three room temperatures">
</picture>
</p>

The load goes from idle to decode, then to 215 W and for one minute to 233 W. The chart uses an older curve of the quiet kit and shows the modules only, not the memory. In this simulation the fan speed changes by at most 5% per second, so the noise has no sudden jumps. The [firmware](../../firmware/README.md) uses 6% per second up and 2.5% down, and full speed at once after a fault or above 70 °C.

| Air | Highest temperature | Noise at 215&nbsp;W |
| :--- | ---: | ---: |
| 30 °C | 73.3&nbsp;°C | 46.8&nbsp;dBA |
| 35 °C | 75.1&nbsp;°C | 49.3&nbsp;dBA |
| 45 °C | 79.5&nbsp;°C | 54.8&nbsp;dBA |

## Choice of the fans

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/fan-curves-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/fan-curves-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/fan-curves-dark.svg">
  <img src="../assets/charts/fan-curves-light.svg" width="100%" alt="Pressure and airflow curves of six fan options with the resistance curve of the card">
</picture>
</p>

A fan works where its curve meets the dashed resistance curve of the card (dots). Quiet PC fans do not have enough pressure for this heatsink.

Hottest module with the fans at full speed, 215 W and air of 45 °C:

- **2x San Ace 40 `9GA0412P3J01`:** 79.4 °C. This is the **quiet kit**, only up to 35 °C because of the memory.
- **2x Mechatronics `MR4028W12B1+6-RSR`:** 74.1 °C. This is the **hot kit**.
- **1x San Ace B97 `9BMB12P2S01`:** 78.8 °C, passes.
- **2x San Ace 38 `9GA0312P3J001`:** 78.1 °C, for two cards side by side.
- **2x Arctic `S4028-15K`:** 89.3 °C, too hot.
- **2x Arctic `S4028-6K`:** 207 °C, fails.
- **2x Noctua `NF-A4x20`:** 390 °C, fails.

The last two values only show that the fans cannot cool the card.

## Choice of the heatsink

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/fin-sweep-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/fin-sweep-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/fin-sweep-dark.svg">
  <img src="../assets/charts/fin-sweep-light.svg" width="100%" alt="Thermal resistance and pressure drop against the number of fins">
</picture>
</p>

More fins cool better but slow the air. With 44 fins the thermal resistance is 0.134 °C/W, the pressure drop is 24.8 mmH₂O and the gap between fins is 1.71 mm, which can still be manufactured.

## Along the card

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/axial-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/axial-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/axial-dark.svg">
  <img src="../assets/charts/axial-light.svg" width="100%" alt="Air and metal temperature along the length of the card">
</picture>
</p>

The two modules near the bracket receive warmer air. The vapour chamber spreads the heat, so they are only 1.3 °C hotter than the others. With plain copper the difference would be 7.7 °C.

## Other parts

| Part | Result | Limit |
| :--- | ---: | ---: |
| Memory under the modules, server air | 79.6&nbsp;°C | 80&nbsp;°C |
| Memory under the modules, hot kit at 85%, 215 W, 42 °C air | 77.0&nbsp;°C | 80&nbsp;°C |
| Memory under the modules, hot kit at 92%, 215 W, 45 °C air | 78.9&nbsp;°C | 80&nbsp;°C |
| Memory above the modules | 75.5&nbsp;°C | 76&nbsp;°C |
| SSD at 3 W, own heatsink, 42 °C air, full fan speed | 65.9&nbsp;°C | 70&nbsp;°C |
| SSD at 3 W, own heatsink, 30 °C air, 45% fan speed | 67.9&nbsp;°C | 70&nbsp;°C |
| SFP+ case | 67.5&nbsp;°C | 70&nbsp;°C |
| Power stage chip | 92.3&nbsp;°C | 125&nbsp;°C |
| PCIe switch chip | 96.1&nbsp;°C | 125&nbsp;°C |

Air at 45 °C where not stated, 215 W, no air movement behind the backplates. A slow stream of air along the backplates lowers the memory by 3 to 8 °C. The margins on memory, SSD and SFP+ are small and depend on estimated pad and contact values. They need a measurement.

A drive that writes at its full 3 W needs at least 45% fan speed. At the 41% of the decode condition it would reach about 70 °C.

At 2,000 m altitude with 35 °C air the modules reach 70.3 °C.

## In a server without own fans

If the server pushes 25 CFM through the card at 45 °C, the modules reach 74.1 °C at 200 W, 76.3 °C at 215 W and 78.7 °C at 233 W.

## What the model leaves out

- These pages use a 1D model. The loss of the duct and of the bracket grille comes from the [3D flow](airflow.md), which has not been measured either.
- The temperature of the air inside the PC case is an input, not a result.
- The contact between module and heatsink uses an assumed 0.048 °C/W for each module.
- Noise comes from fan data sheets and a scaling law, not from a recording.

## Repeat it

```bash
python3 docs/calc/cooling_limits.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py --no-plots
```

Full output: [thermal_a4.txt](data/thermal_a4.txt), [thermal_sim_a4.txt](data/thermal_sim_a4.txt).

---

Next: [Airflow in the duct](airflow.md)
