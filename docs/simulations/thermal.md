<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Temperature and noise

# Temperature and noise

The module tops and the memory packages below them must stay at or below 80 °C. With the card fans, the module top alone can give a false pass. At 233 W and 42 °C inlet the module reaches 79.2 °C but the bottom memory reaches **81.3 °C**.

**Keep 233 W disabled at 42 °C.** At 215 W, 42 °C is a nominal simulation point with less than 1 °C to spare. It is not a validated operating limit.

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
| Idle, 45 W, 25 °C air | 26% | 52.7&nbsp;°C | 27.7 |
| LLM decode, 120 W, 30 °C | 41% | 72.0&nbsp;°C | 37.6 |
| Full load, 200 W, 30 °C | 60% | 76.9&nbsp;°C | 45.9 |
| Sustained peak, 215 W, 35 °C | 72% | 78.3&nbsp;°C | 49.9 |
| Hot room, 215 W, 45 °C | 100% | 79.4&nbsp;°C | 57.0 |
| Emergency, 233 W, 42 °C | 100% | 79.2&nbsp;°C | 57.0 |

"Fan" is the fan speed. The power is the heat that reaches the heatsink. Two San Ace 40 fans are used. With 233 W and 45 °C air the modules would reach 82.3 °C.

The values are higher than those published for Rev. 1.6. The old model left out the loss of the air that leaves through the bracket, the losses in the intake and the drag of the SSD heatsinks. The [3D flow](airflow.md) showed both.

### Check the memory before choosing a fan speed

The table above describes module tops only. The [coupled check](data/cooling_limits.csv) solves the two parallel fans against duct resistance at each inlet temperature, then uses that thermal resistance in the backplate model. Each plate has 8 W of memory already included in the module budget and 10 W of extra loads. The contact calculation uses the larger pad gap (1.062 mm package depth), the longer aluminium pedestal, 1 W per package and a 12 W/(m² K) outside film coefficient. It checks the hotter of the coupled and standalone module estimates as well as the bottom package.

| Load / inlet | Fan | Bottom memory | With reduced pressure and worse contact | Minimum fan for 2 °C reserve in that case |
| :--- | ---: | ---: | ---: | ---: |
| 200 W / 30 °C | 60% | 77.47 °C | 79.34 °C | 63% |
| 215 W / 35 °C | 72% | 79.49 °C | 81.04 °C | 80% |
| 215 W / 42 °C | 100% | 79.06 °C | 80.11 °C | reduce load |
| 215 W / 45 °C | 100% | 82.15 °C | 83.21 °C | reduce load |
| 233 W / 42 °C | 100% | 81.30 °C | 82.42 °C | reduce load |
| 233 W / 35 °C | 100% | 74.07 °C | 75.16 °C | 89% |

The stress case scales available pressure by 0.90 and increases package contact resistance from 0.50 to 0.75 K/W. These are sensitivity inputs. The last column searches whole percentage points from 35% and targets 78 °C. Treat these speeds as test minima. Apply the controller's full-speed override above 72 °C and shed load if full speed is insufficient. Verify fan speed against PWM, actual inlet and flow, pad compression and the hottest underside package before setting limits. The transient plot below uses the older quiet curve and cannot qualify memory.

## Fifteen minutes of changing load

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/transient-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/transient-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/transient-dark.svg">
  <img src="../assets/charts/transient-light.svg" width="100%" alt="Load, module temperature and fan noise over 900 seconds at three room temperatures">
</picture>
</p>

The load goes from idle to decode, then to 215 W and for one minute to 233 W. The controller changes the fan speed by at most 5% per second, so the noise has no sudden jumps.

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

| Fans, full speed | Module | Result |
| :--- | ---: | :--- |
| 2x San Ace 40 9GA0412P3J01 | 79.4&nbsp;°C | **chosen** |
| 1x San Ace B97 9BMB12P2S01 | 78.8&nbsp;°C | passes |
| 2x San Ace 38 9GA0312P3J001 | 78.1&nbsp;°C | for two cards side by side |
| 2x Arctic S4028-15K | 89.3&nbsp;°C | too hot |
| 2x Arctic S4028-6K | 207&nbsp;°C | fails |
| 2x Noctua NF-A4x20 | 390&nbsp;°C | fails |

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
| Memory under the modules, server air | 79.6&nbsp;°C | 80&nbsp;°C |
| Memory under the modules, own fans, 215 W, 42 °C air | 79.1&nbsp;°C | 80&nbsp;°C |
| Memory under the modules, own fans, 215 W, 45 °C air | **82.2&nbsp;°C** | 80&nbsp;°C |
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
