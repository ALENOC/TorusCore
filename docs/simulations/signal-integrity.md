<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Fast signals

# Fast signals

The modules talk to each other at 32 GT/s. At this speed the copper and the board material weaken the signal, so length, impedance and symmetry matter.

> [!IMPORTANT]
> This is **not a sign-off**. With nominal board material every lane of one card is inside the limit. With worst-case material 8 of the 16 lanes between the boards are over it. The final answer needs the electrical models from Axera (`F-14`).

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

| Link | Worst nominal | Worst case | Limit |
| :--- | ---: | ---: | ---: |
| 32 GT/s, one card, 16 lanes through the bridge | 26.8&nbsp;dB | 29.7&nbsp;dB | 28&nbsp;dB |
| 32 GT/s, 16 lanes that stay on one board | 23.1&nbsp;dB | 25.7&nbsp;dB | 28&nbsp;dB |
| 8 GT/s, 4 lanes through the bridge | 14.5&nbsp;dB | 16.3&nbsp;dB | 22&nbsp;dB |
| 32 GT/s, ring of two cards (proposal) | 29.5&nbsp;dB | 33.0&nbsp;dB | 28&nbsp;dB |

The worst case uses 20% more loss in the board material. The longest 32 GT/s lane of one card has 128 mm of copper on the two boards, plus the bridge. Lanes that stay on one board are up to 149 mm long.

To gain margin there are three options: a low-loss laminate for the bridge only, a low-loss laminate for both carriers, or a retimer. The first is the cheapest.

## Length match inside the pairs

The two wires of a pair must have the same length. The target is 0.10 mm. All 32 GT/s lanes meet it from end to end, except `M0-M2.1` with 0.175 mm. This is 1.2 ps, about 4% of one bit. At 8 GT/s the largest difference is 0.147 mm.

In some lanes the two wires differ before the coupling capacitors and match again after them. The mismatch still turns part of the signal into common-mode noise, so these lanes should be checked with the vendor models.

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
| AXLink 32 GT/s | 85&nbsp;Ω | 88.5&nbsp;Ω | 88.6&nbsp;Ω |
| PCIe Gen 3, modules | 85&nbsp;Ω | 87.9&nbsp;Ω | 88.1&nbsp;Ω |
| PCIe Gen 3, PC slot | 85&nbsp;Ω | 89.7&nbsp;Ω | - |
| Clocks | 85&nbsp;Ω | 87.1&nbsp;Ω | 85.8&nbsp;Ω |
| USB 2.0 | 90&nbsp;Ω | 91.4&nbsp;Ω | 92.5&nbsp;Ω |
| SFP+ | 100&nbsp;Ω | 97.2&nbsp;Ω | 94.3&nbsp;Ω |

26 sections are more than 10% away from the target. Most of them are short pieces that join a module to its coupling capacitors. The longest is `HOST_RX3`, 47 mm, 1.6 Ω outside the band. The solver now covers the whole length of every section, so a few values moved without a change of the copper.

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
| AXLink 32 GT/s | 0 | 24 | 56 |
| PCIe Gen 3 | 7 | 27 | 2 |
| SFP+ 10G | 1 | 14 | 1 |
| Clocks | 6 | 24 | 0 |
| USB 2.0 | 9 | 1 | 0 |

The tables and charts show the boards after `D-45`. The new ground vias next to the 32 GT/s lanes lower the loss of about 28 sections in this model, by up to 4 dB. One section, `AX_M3_M2_L2_RAW`, loses 0.3 dB more than before.

How to read it:

- **Red** means that the eye height is under 40% of the signal in a linear model. The model has no vendor equaliser, which is essential at 32 GT/s.
- `SFP1_RD`, the receive pair of the second SFP+ port, is 245 mm long and loses 7.2 dB on the board. With about 1.3 dB for the connector and the switch chip it reaches 8.5 dB, over the usual limit of 8.2 dB (`F-17`). The transmit pair is between 5.8 and 8.3 dB, depending on the estimate. Port 0 is inside the limit.
- All clock sections are compared with a 100 Ω profile, but this project uses 85 Ω on purpose.
- The screen looks at each copper section alone, without the devices at its ends. Its skew is a phase value that includes reflections, so it is larger than the copper mismatch above.

## Repeat it

The first command needs the Python module of KiCad 10.

```bash
python3 docs/calc/si_bridge17.py --out docs/simulations/data/channels_cross_board.csv
kisi check hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb --all
```

Data: [channels_cross_board.csv](data/channels_cross_board.csv), [channel_screen.csv](data/channel_screen.csv).

---

Previous: [Airflow in the duct](airflow.md) · Next: [Power supply](power-integrity.md)
