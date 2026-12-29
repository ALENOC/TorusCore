<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Fast signals

# Fast signals

The modules talk to each other at 32 GT/s. At this speed the copper and the board material weaken the signal, so length, impedance and symmetry matter.

> [!IMPORTANT]
> The loss is inside the limit, but this is **not a sign-off**. In a simple test without the module's equaliser, 54 of 80 AXLink sections have a signal that is too small. The final answer needs the electrical models from Axera (`F-14`).

## Loss between the boards

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/channel-loss-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/channel-loss-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/channel-loss-dark.svg">
  <img src="../assets/charts/channel-loss-light.svg" width="100%" alt="Loss of every lane between the two boards for three kinds of link">
</picture>
</p>

Each dot is one lane, from module to module, with both boards and the link between them.

| Speed | Worst nominal | Worst case | Limit |
| :--- | ---: | ---: | ---: |
| 32 GT/s, 24 lanes | 24.1&nbsp;dB | 25.9&nbsp;dB | 28&nbsp;dB |
| 8 GT/s, 4 lanes | 12.5&nbsp;dB | 13.8&nbsp;dB | 22&nbsp;dB |

The worst case uses 20% more loss in the board material. The longest 32 GT/s lane has 113 mm of copper on the two boards.

Lanes that stay on one board are up to 146 mm long. Their estimated margin is 5.1 dB nominal and 2.8 dB in the worst case.

## Length match inside the pairs

The two wires of a pair must have the same length. From end to end the largest difference is 0.046 mm. The target is 0.10 mm.

In some lanes the two wires differ before the coupling capacitors and match again after them. The largest case is `AX_M2_M3_L2` on PCB-B, with 2.4 mm. The table shows this lane and two others, computed from module to module.

| Lane | Loss, long section | Loss, whole lane |
| :--- | ---: | ---: |
| `AX_M2_M3_L2` | 28.9&nbsp;dB | 16.1&nbsp;dB |
| `AX_M2_M3_L3` | 14.9&nbsp;dB | 19.1&nbsp;dB |
| `AX_M1_M0_L3` | 9.4&nbsp;dB | 14.6&nbsp;dB |

The whole lane is in line with the others, because the second section corrects the first. The mismatch still turns part of the signal into common-mode noise. This lane should be checked first with the vendor models.

## Impedance

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/impedance-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/impedance-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/impedance-dark.svg">
  <img src="../assets/charts/impedance-light.svg" width="100%" alt="Impedance of all fast pairs by class with the target band">
</picture>
</p>

| Class | Target | Median A | Median B |
| :--- | ---: | ---: | ---: |
| AXLink 32 GT/s | 85&nbsp;Ω | 86.9&nbsp;Ω | 87.1&nbsp;Ω |
| PCIe Gen 3 | 85&nbsp;Ω | 87.8&nbsp;Ω | 87.5&nbsp;Ω |
| Clocks | 85&nbsp;Ω | 86.5&nbsp;Ω | 85.8&nbsp;Ω |
| USB 2.0 | 90&nbsp;Ω | 90.4&nbsp;Ω | 94.0&nbsp;Ω |
| SFP+ | 100&nbsp;Ω | 100.0&nbsp;Ω | 100.7&nbsp;Ω |

The 23 sections outside the band are all 30 mm long or less. Most of them join a module to its coupling capacitors.

## Screen of every section

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/channel-screen-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/channel-screen-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/channel-screen-dark.svg">
  <img src="../assets/charts/channel-screen-light.svg" width="100%" alt="Number of sections that meet or miss the criteria, by class">
</picture>
</p>

| Class | All met | Outside target | Red |
| :--- | ---: | ---: | ---: |
| AXLink 32 GT/s | 0 | 26 | 54 |
| PCIe Gen 3 | 7 | 28 | 1 |
| SFP+ 10G | 1 | 14 | 1 |
| Clocks | 5 | 25 | 0 |
| USB 2.0 | 10 | 1 | 0 |

How to read it:

- **Red** means that the eye height is under 40% of the signal in a linear model. The model has no vendor equaliser, which is essential at 32 GT/s.
- The two red sections outside AXLink are `M1_P0_TX` (PCIe, 177 mm) and `SFP1_RD` (SFP+, 211 mm). They are the longest of their class.
- All clock sections are compared with a 100 Ω profile, but this project uses 85 Ω on purpose.
- The screen looks at each copper section alone, without the devices at its ends. Its skew is a phase value that includes reflections, so it is larger than the copper mismatch above.

## Repeat it

The first command needs the Python module of KiCad 10.

```bash
python3 docs/calc/si_routed_a4.py --out-dir /tmp/si_routed
kisi check hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb --all
```

Data: [channels_cross_board.csv](data/channels_cross_board.csv), [channel_screen.csv](data/channel_screen.csv), [si_routed_a4.txt](data/si_routed_a4.txt).

---

Previous: [Airflow in the duct](airflow.md) · Next: [Power supply](power-integrity.md)
