<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Temperature and noise

# Temperature and noise

The four modules must stay at or below 80 °C, measured at the top of the module. In every condition tested the model stays under this limit. The smallest margin with the card's own fans is 2.7 °C.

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

| Condition | Fan | Module | dBA |
| :--- | ---: | ---: | ---: |
| Idle, 45 W, 25 °C air | 26% | 48.8&nbsp;°C | 27.7 |
| LLM decode, 120 W, 30 °C | 40% | 65.9&nbsp;°C | 37.1 |
| Full load, 200 W, 30 °C | 52% | 74.8&nbsp;°C | 42.8 |
| Sustained peak, 215 W, 35 °C | 64% | 74.8&nbsp;°C | 47.3 |
| Hot room, 215 W, 45 °C | 85% | 77.3&nbsp;°C | 53.5 |
| Emergency, 233 W, 45 °C | 100% | 76.5&nbsp;°C | 57.0 |

"Fan" is the fan speed. The power is the heat that reaches the heatsink. Two San Ace 40 fans are used.

## Fifteen minutes of changing load

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/transient-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/transient-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/transient-dark.svg">
  <img src="../assets/charts/transient-light.svg" width="100%" alt="Load, module temperature and fan noise over 900 seconds at three room temperatures">
</picture>
</p>

The load goes from idle to decode, then to 215 W and for one minute to 233 W. The controller changes the fan speed by at most 2.5% per second, so the noise has no sudden jumps.

| Air | Highest temperature | Noise at 215&nbsp;W |
| :--- | ---: | ---: |
| 30 °C | 71.5&nbsp;°C | 43.5&nbsp;dBA |
| 35 °C | 73.1&nbsp;°C | 46.1&nbsp;dBA |
| 45 °C | 77.2&nbsp;°C | 51.7&nbsp;dBA |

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

| Fans, full speed | Module | Result |
| :--- | ---: | :--- |
| 2x San Ace 40 9GA0412P3J01 | 74.1&nbsp;°C | **chosen** |
| 1x San Ace B97 9BMB12P2S01 | 74.1&nbsp;°C | passes |
| 2x San Ace 38 9GA0312P3J001 | 74.0&nbsp;°C | for two cards side by side |
| 2x Arctic S4028-15K | 81.2&nbsp;°C | too hot |
| 2x Arctic S4028-6K | 180&nbsp;°C | fails |
| 2x Noctua NF-A4x20 | 343&nbsp;°C | fails |

Load 215 W, 45 °C air. The last two values only show that the fans cannot cool the card.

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

The two modules near the bracket receive warmer air. The vapor chamber spreads the heat, so they are only 1.3 °C hotter than the others. With plain copper the difference would be 7.7 °C.

## Other parts

| Part | Result | Limit |
| :--- | ---: | ---: |
| Memory under the modules | 79.6&nbsp;°C | 80&nbsp;°C |
| Memory above the modules | 75.5&nbsp;°C | 76&nbsp;°C |
| SSD case | 68.4&nbsp;°C | 70&nbsp;°C |
| SFP+ case | 67.5&nbsp;°C | 70&nbsp;°C |
| Power stage chip | 92.3&nbsp;°C | 125&nbsp;°C |
| PCIe switch chip | 96.1&nbsp;°C | 125&nbsp;°C |

Air at 45 °C, highest load. The margins on memory, SSD and SFP+ are small and depend on estimated pad and contact values. They need a measurement.

At 2,000 m altitude with 35 °C air the modules reach 70.3 °C.

## In a server without own fans

If the server pushes 25 CFM through the card at 45 °C, the modules reach 74.1 °C at 200 W, 76.3 °C at 215 W and 78.7 °C at 233 W.

## What the model leaves out

- The air is not computed in 3D. Uneven flow is covered by estimated factors.
- The latest small changes to the duct are not included.
- The contact between module and heatsink uses an assumed 0.048 °C/W for each module.
- Noise comes from fan data sheets and a scaling law, not from a recording.

## Repeat it

```bash
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py --no-plots
```

Full output: [thermal_a4.txt](data/thermal_a4.txt), [thermal_sim_a4.txt](data/thermal_sim_a4.txt).

---

Next: [Airflow in the duct](airflow.md)
