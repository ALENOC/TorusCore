<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / Simulations

# Simulations

All tests of the TorusCore-A4 card, revision 1.7. Each page shows the result, the limits of the method, the data and the commands to repeat it.

> [!NOTE]
> Every figure is a calculation. No card has been built or measured.

| Test | Main result | Status |
| :--- | :--- | :--- |
| [Temperature and noise](thermal.md) | 78.3&nbsp;°C at 215&nbsp;W in 35&nbsp;°C air, limit 80&nbsp;°C | passes in the model |
| [Airflow in the duct](airflow.md) | The sealed duct lowers the modules by 2&nbsp;°C | 3D simulation open |
| [Fast signals](signal-integrity.md) | 26.8&nbsp;dB nominal, 29.7&nbsp;dB worst case, limit 28&nbsp;dB | over the limit in the worst case, vendor models needed |
| [Power supply](power-integrity.md) | 2.37% largest drop, limit 5% | passes in the model |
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
| [lane_eye.csv](data/lane_eye.csv) | Eye of every complete lane after a simple equaliser |
| [channel_screen.csv](data/channel_screen.csv) | Every piece of fast copper on both boards |
| [dc_drop.csv](data/dc_drop.csv) | Every supply rail |
| [pdn_5v.csv](data/pdn_5v.csv), [pdn_5v_impedance.csv](data/pdn_5v_impedance.csv) | Load steps and impedance of the 5 V supply of one module |
| [axlink_options.csv](data/axlink_options.csv) | Lane loss for each choice of laminate |
| [sfp_options.csv](data/sfp_options.csv) | SFP+ paths up to 5.16 GHz |
| [lane_coupling.csv](data/lane_coupling.csv) | Coupling between neighbouring 32 GT/s lanes |
| [via_pair_3d.csv](data/via_pair_3d.csv) | 3D simulation of a via pair |
| [input_transient.csv](data/input_transient.csv) | 12 V input when one eFuse opens |
| [return_vias.csv](data/return_vias.csv) | Ground via next to every lane via |
| [cooling_limits.csv](data/cooling_limits.csv) | Module and memory temperature against fan speed |
| [si_routed_a4.txt](data/si_routed_a4.txt) | Older result of revision 1.6, with cables between the boards. Kept only for the history |
| `pcb-*_drc.json`, `bridge-*_drc.json`, `pcb-*_erc.json` | KiCad reports |

The signal and power files come from `kisi` 0.3.4 and `docs/calc/si_bridge17.py`.

To draw the charts again:

```bash
python3 docs/assets/src/make_charts.py
```
