<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / Simulations

# Simulations

All tests of the TorusCore-A4 card, revision 1.6. Each page shows the result, the limits of the method, the data and the commands to repeat it.

> [!NOTE]
> Every figure is a calculation. No card has been built or measured.

| Test | Main result | Status |
| :--- | :--- | :--- |
| [Temperature and noise](thermal.md) | 77.3&nbsp;°C at 215&nbsp;W in 45&nbsp;°C air, limit 80&nbsp;°C | passes in the model |
| [Airflow in the duct](airflow.md) | The sealed duct lowers the modules by 2&nbsp;°C | 3D simulation open |
| [Fast signals](signal-integrity.md) | 25.9&nbsp;dB of loss, limit 28&nbsp;dB | vendor models needed |
| [Power supply](power-integrity.md) | 1.2% largest drop, limit 5% | passes in the model |
| [Board and assembly checks](board-checks.md) | 0 rule errors, 0 clashes | module height open |

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Module temperature and fan noise in six operating conditions">
</picture>
</p>

## Data files

The charts are drawn from these files and from the scripts in [docs/calc](../calc).

| File | Content |
| :--- | :--- |
| [thermal_a4.txt](data/thermal_a4.txt) | Heatsink, height and part temperatures |
| [thermal_sim_a4.txt](data/thermal_sim_a4.txt) | Fans, axial model and changing load |
| [fem_cfd_a4.txt](data/fem_cfd_a4.txt) | 2D airflow |
| [channels_cross_board.csv](data/channels_cross_board.csv) | Every lane between the boards |
| [si_routed_a4.txt](data/si_routed_a4.txt) | Summary of those lanes |
| [channel_screen.csv](data/channel_screen.csv) | Every fast section on both boards |
| [dc_drop.csv](data/dc_drop.csv) | Every supply rail |
| `pcb-*_drc.json`, `pcb-*_erc.json` | KiCad reports |

The signal and power files come from `kisi` 0.3.4 and `docs/calc/si_routed_a4.py`.

To draw the charts again:

```bash
python3 docs/assets/src/make_charts.py
```
