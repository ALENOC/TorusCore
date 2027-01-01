<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / Simulations

# Simulations

All tests of the TorusCore-A4 card, revision 1.8. Each page shows the result, the limits of the method, the data and the commands to repeat it.

> [!NOTE]
> Every figure is a calculation. No card has been built or measured.

## Results

| Test | Main result and state |
| :--- | :--- |
| [Temperature and noise](thermal.md) | Chips at 77.8&nbsp;°C with 215&nbsp;W in 35&nbsp;°C air, limit 80&nbsp;°C.<br>**Passes in the model, noise over the target** |
| [Airflow in the duct](airflow.md) | The sealed duct lowers the chips by 2&nbsp;°C.<br>**Measurement open** |
| [Fast signals, eyes](signal-integrity.md#eye-diagrams-of-the-32-lanes) | Smallest eye 56.7&nbsp;mV and 0.53&nbsp;UI, limit 15&nbsp;mV and 0.30&nbsp;UI.<br>**Passes in the model, vendor models needed** |
| [Fast signals, loss](signal-integrity.md#loss-between-the-boards) | 26.2&nbsp;dB nominal, 29.0&nbsp;dB worst case, target 28&nbsp;dB.<br>**Over the target in the worst case** |
| [Power supply](power-integrity.md) | 2.37% largest drop, limit 5%.<br>**Passes in the model** |
| [Board and assembly checks](board-checks.md) | 0 rule errors, 0 clashes.<br>**Chip height open** |

**Nominal** and **worst case** describe the board material: a typical lot of the standard laminate, and a lot of the same laminate with 20% more loss. [Exact meaning](signal-integrity.md#what-nominal-and-worst-case-mean).

### Temperature and noise

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Chip temperature, memory temperature and fan noise in six operating conditions">
</picture>
</p>

### Eye diagrams

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Eye diagrams of the weakest 32 GT/s lane on one board and through the bridge, with the smaller test eye of PCIe 5.0 inside">
</picture>
</p>

The weakest of the 32 fast lanes on one board and through the bridge. The receiver can tell a 1 from a 0 inside the empty area. The red diamond is the smallest eye with which a receiver of PCIe 5.0 must still work. [All 32 lanes and how to read them](signal-integrity.md#eye-diagrams-of-the-32-lanes).

## Data files

The charts are drawn from these files and from the scripts in [docs/calc](../calc).

**Temperature and air**

- [heatsink_a4.txt](data/heatsink_a4.txt) and [heatsink_a4.csv](data/heatsink_a4.csv): sizes, temperatures, forces and weight of the [heatsink](../heatsink.md)
- [thermal_a4.txt](data/thermal_a4.txt): heat of the card, fins, heights and temperatures of other parts
- [thermal_sim_a4.txt](data/thermal_sim_a4.txt): fans, operating conditions and changing load
- [cooling_limits.csv](data/cooling_limits.csv): chip and memory temperature, lowest fan speed
- [fem_cfd_a4.txt](data/fem_cfd_a4.txt): 2D airflow
- [flow3d_a4.txt](data/flow3d_a4.txt) and [flow3d_swirl_a4.txt](data/flow3d_swirl_a4.txt): 3D airflow

**Fast signals**

- [channels_cross_board.csv](data/channels_cross_board.csv): loss of every complete lane
- [eye_pcie5.csv](data/eye_pcie5.csv): eye of the 32 lanes with the reference receiver of PCIe 5.0
- [eye_pcie5_diagrams.npz](data/eye_pcie5_diagrams.npz): the eye pictures, for numpy
- [lane_eye.csv](data/lane_eye.csv): eye of every complete lane after a simple equaliser
- [axlink_options.csv](data/axlink_options.csv): lane loss for each choice of laminate
- [lane_coupling.csv](data/lane_coupling.csv): coupling between traces of neighbouring 32 GT/s lanes
- [via_neighbours_3d.csv](data/via_neighbours_3d.csv): coupling between vias of neighbouring lanes, 3D
- [via_pair_3d.csv](data/via_pair_3d.csv): 3D simulation of one via pair and its ground vias
- [return_vias.csv](data/return_vias.csv): ground via next to every lane via
- [channel_screen.csv](data/channel_screen.csv): every piece of fast copper on both boards
- [sfp_options.csv](data/sfp_options.csv): SFP+ paths up to 5.16 GHz

**Power**

- [dc_drop.csv](data/dc_drop.csv): every supply rail
- [pdn_5v.csv](data/pdn_5v.csv) and [pdn_5v_impedance.csv](data/pdn_5v_impedance.csv): load steps and impedance of the 5 V supply of one module
- [input_transient.csv](data/input_transient.csv): 12 V input when one eFuse opens

**KiCad reports**

- PCB-A: [layout](data/pcb-a_drc.json), [schematic](data/pcb-a_erc.json)
- PCB-B: [layout](data/pcb-b_drc.json), [schematic](data/pcb-b_erc.json)
- Bridges: [A4](data/bridge-a4_drc.json), [A8](data/bridge-a8_drc.json)

The screen of the fast copper and the voltage drops come from `kisi` 0.3.4, a board analysis tool. [si_routed_a4.txt](data/si_routed_a4.txt) is an older result of revision 1.6, with cables between the boards. It is kept only for the history.

To draw the charts again:

```bash
python3 docs/assets/src/make_charts.py      # needs numpy, Pillow and matplotlib
```
