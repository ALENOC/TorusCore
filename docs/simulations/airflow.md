<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Airflow in the duct

# Airflow in the duct

A 2D flow simulation shows how the air moves through the duct, seen from above and from the side. It compares the sealed duct of the card with one that has two open gaps, 6 mm in total.

> [!NOTE]
> This is a 2D model. It cannot show swirl from the fans or air that returns inside the PC. The 3D simulation is still open (`THM-1`).

## Result

| Seen from above | Open gaps | Sealed |
| :--- | ---: | ---: |
| Air through the heatsink | 19.5&nbsp;CFM | 22.0&nbsp;CFM |
| Air lost | 11.3% | 0% |
| Pressure drop | 169&nbsp;Pa | 210&nbsp;Pa |
| Module temperature | 78.7&nbsp;°C | 76.7&nbsp;°C |

| Seen from the side | Open gaps | Sealed |
| :--- | ---: | ---: |
| Air through the heatsink | 19.9&nbsp;CFM | 22.0&nbsp;CFM |
| Air lost | 9.5% | 0% |
| Pressure drop | 262&nbsp;Pa | 302&nbsp;Pa |
| Module temperature | 78.4&nbsp;°C | 76.7&nbsp;°C |

Sealing the duct lowers the modules by about 2 °C. At full speed the fans keep 47 Pa in reserve in the harder of the two views.

The conditions are 215 W, 45 °C air and 25 CFM in total, of which 3 CFM flow around the heatsink.

## Sealed duct, seen from above

<p><img src="../assets/charts/airflow-xy-sealed.webp" width="100%" alt="Velocity, pressure, vorticity and temperature in the sealed duct, seen from above"></p>

The fans are on the right and the bracket is on the left. The air flows from right to left. A thin wall behind the fans separates the two streams.

## Sealed duct, seen from the side

<p><img src="../assets/charts/airflow-xz-sealed.webp" width="100%" alt="Velocity, pressure, vorticity and temperature in the sealed duct, seen from the side"></p>

<details>
<summary><b>Pictures of the duct with open gaps</b></summary>

<p><img src="../assets/charts/airflow-xy-open.webp" width="100%" alt="Fields in the duct with open gaps, seen from above"></p>

<p><img src="../assets/charts/airflow-xz-open.webp" width="100%" alt="Fields in the duct with open gaps, seen from the side"></p>

</details>

## Quality of the calculation

| Check | Largest value |
| :--- | ---: |
| Remaining error of the solver | 3.8e-09 |
| Error in the heat balance | 1.1e-15 |
| Mesh triangles | 1,596 to 4,176 |

## Repeat it

Needs `scikit-fem`, `scipy` and `Pillow`. It takes about 90 seconds.

```bash
python3 docs/calc/fem_cfd_a4.py --plots-dir /tmp/fem
```

Full output: [fem_cfd_a4.txt](data/fem_cfd_a4.txt).

---

Previous: [Temperature and noise](thermal.md) · Next: [Fast signals](signal-integrity.md)
