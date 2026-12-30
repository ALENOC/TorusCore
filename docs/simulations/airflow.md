<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Airflow in the duct

# Airflow in the duct

Two fans push air through a closed duct: intake, heatsink, exhaust and the grille of the bracket. This page shows a 3D calculation of the whole path and an older 2D comparison between a sealed and a leaking duct.

> [!NOTE]
> These are model results. The real fan profile, leaks and the air inside the PC case are not included. A validated 3D study and a measurement are still open (`THM-1`).

## The flow in 3D

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Animation: air enters at the fans, warms up in the heatsink and leaves through the grille of the bracket"></p>

The upper covers, the Mezz board and the bridge are hidden in this picture. The colour is the air temperature, from 45 °C at the fans to 62 °C after the heatsink. The animation is slowed down: air needs about 0.03 seconds from the fans to the bracket.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/flow3d-cut-dark.svg">
  <img src="../assets/charts/flow3d-cut-light.svg" width="100%" alt="Air speed in two cuts through the duct and pressure along the card">
</picture>
</p>

Conditions: 215 W, 45 °C air, 24.6 CFM through the heatsink.

| Section | Pressure lost |
| :--- | ---: |
| Intake, from the fans to the heatsink | 166&nbsp;Pa |
| Heatsink | 302&nbsp;Pa |
| Exhaust duct | 23&nbsp;Pa |
| Grille and exit into the open | 174&nbsp;Pa |

What the calculation shows:

- **The exit costs as much as the intake.** The air that leaves the grille does not give its speed back as pressure. The first version of the grille, with 50 hexagonal holes of 4.5 mm, had a loss of about 240 Pa. The present grille has 31 larger rectangular holes, 1,055 mm² of free area, and no side longer than 6.6 mm.
- **The fans work at 21.0 CFM, not at 25 CFM.** This value is used for the [temperatures](thermal.md).
- **The lower half of the heatsink receives more air.** The speed varies by 24% across the middle of the fins.
- **There is a zone of slow air behind the exhaust ramp.** It does no harm, but the ramp could be made shorter in a later revision.

### Method

- The solid parts are read from the CAD command list, so the ducts, the bracket and the slots of the PC case are the real ones.
- Lattice Boltzmann method (D3Q19) with 716,000 cells of 0.9 mm and a Smagorinsky model for the eddies.
- The fins are too fine for this grid. They are a porous block with the pressure drop of the fin formula in `thermal_a4.py`.
- The bases of the four SSD heatsinks are in the model. Their fins are too thin for this grid, so their drag (26 Pa) is calculated in `thermal_a4.py`.
- The fans are an even stream through their open ring, without swirl. A second run adds a swirl of half the axial speed at the rim, at 21.3 CFM: the loss at the grille becomes 1.58 times the even-flow value, against 1.53 without swirl. This is about 3% more at the grille. The real swirl of the fans is not known.

| Check | Result |
| :--- | ---: |
| Air in against air out | 24.64 and 24.64&nbsp;CFM |
| Air temperature after the heatsink, 3D and heat balance | 61.8 and 61.8&nbsp;°C |
| Straight test channel against the exact pressure drop | +5% |
| Free area of the grille on the grid | 4.5% too small |

## The bracket

The grille has two rows of 14 holes in the second slot and three holes for the channel of the PCIe switch. The rib between the two slots of the case stays closed, because the case covers it.

## Sealed duct against open gaps, in 2D

The sealed duct is compared with one that has two open gaps, 6 mm in total. The flow is fixed at 25 CFM, of which 3 CFM flow around the heatsink.

| Seen from above | Open gaps | Sealed |
| :--- | ---: | ---: |
| Air through the heatsink | 19.5&nbsp;CFM | 22.0&nbsp;CFM |
| Air lost | 11.3% | 0% |
| Pressure drop | 169&nbsp;Pa | 293&nbsp;Pa |
| Module temperature | 78.7&nbsp;°C | 76.7&nbsp;°C |

| Seen from the side | Open gaps | Sealed |
| :--- | ---: | ---: |
| Air through the heatsink | 19.9&nbsp;CFM | 22.0&nbsp;CFM |
| Air lost | 9.4% | 0% |
| Pressure drop | 260&nbsp;Pa | 391&nbsp;Pa |
| Module temperature | 78.3&nbsp;°C | 76.7&nbsp;°C |

Sealing the duct lowers the modules by about 2 °C at the same flow. In the view from the side the fans would miss 43 Pa at 25 CFM. This agrees with the 3D result: the real flow is lower.

<p><img src="../assets/charts/airflow-xy-sealed.webp" width="100%" alt="Velocity, pressure, vorticity and temperature in the sealed duct, seen from above"></p>

The fans are on the right and the bracket is on the left. The air flows from right to left. A thin wall behind the fans separates the two streams.

<details>
<summary><b>Other 2D pictures</b></summary>

<p><img src="../assets/charts/airflow-xz-sealed.webp" width="100%" alt="Velocity, pressure, vorticity and temperature in the sealed duct, seen from the side"></p>

<p><img src="../assets/charts/airflow-xy-open.webp" width="100%" alt="Fields in the duct with open gaps, seen from above"></p>

<p><img src="../assets/charts/airflow-xz-open.webp" width="100%" alt="Fields in the duct with open gaps, seen from the side"></p>

</details>

| Check of the 2D model | Largest value |
| :--- | ---: |
| Remaining error of the solver | 3.8e-09 |
| Error in the heat balance | 1.1e-15 |
| Mesh triangles | 1,752 to 4,176 |

## Repeat it

The 2D model needs `scikit-fem`, `scipy` and `Pillow` and takes about one minute. The 3D model needs `numpy` and `gcc` and takes about 10 minutes on 5 cores.

```bash
python3 docs/calc/fem_cfd_a4.py --plots-dir /tmp/fem
python3 docs/calc/flow3d_a4.py --steps 18000 --average 8000 --out /tmp/flow3d.npz
python3 docs/assets/src/make_flow3d.py /tmp/flow3d.npz
```

Full output: [fem_cfd_a4.txt](data/fem_cfd_a4.txt), [flow3d_a4.txt](data/flow3d_a4.txt), [flow3d_swirl_a4.txt](data/flow3d_swirl_a4.txt) (`--cfm 21.3 --swirl 0.5`).

The output of the 3D run still names the old factor 1.35 for the uneven flow at the grille. This run gave a higher loss, so `thermal_a4.py` now uses 1.40.

---

Previous: [Temperature and noise](thermal.md) · Next: [Fast signals](signal-integrity.md)
