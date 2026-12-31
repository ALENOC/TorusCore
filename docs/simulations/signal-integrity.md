<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Fast signals

# Fast signals

The modules talk to each other at 32 GT/s. At this speed the copper and the board material weaken the signal, so length, impedance and symmetry matter.

> [!IMPORTANT]
> This is **not a sign-off**. With nominal board material every lane of one card is inside the limit. With worst-case material 5 of the 16 lanes between the boards are over it. The final answer needs the electrical models from Axera (`F-14`). The model does not include the traces inside the two modules, between the AX8860P and the module connector, nor the crosstalk between lanes. Every margin on this page is reduced by them.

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
| 32 GT/s, one card, 16 lanes through the bridge | 26.2&nbsp;dB | 29.0&nbsp;dB | 28&nbsp;dB |
| 32 GT/s, 16 lanes that stay on one board | 23.1&nbsp;dB | 25.7&nbsp;dB | 28&nbsp;dB |
| 8 GT/s, 4 lanes through the bridge | 14.5&nbsp;dB | 16.3&nbsp;dB | 22&nbsp;dB |
| 32 GT/s, ring of two cards (proposal) | 29.5&nbsp;dB | 33.0&nbsp;dB | 28&nbsp;dB |

The worst case uses 20% more loss in the board material. The longest 32 GT/s lane of one card has 121 mm of copper on the two boards, plus the bridge. Lanes that stay on one board are up to 149 mm long.

### Lowest-cost qualification path

**Choice (`D-46`): a low-loss laminate for the small bridge only, and the standard laminate for both carriers.** The bridge needs at most 0.050 dB/mm at 16 GHz. The carriers need at most 0.090 dB/mm, between the nominal 0.080 and the worst case 0.096. All 16 lanes of the A4 card are then under 28 dB in the model. The worst lane has 26.89 dB, a margin of 1.11 dB (row PLP).

Since the lanes of `M2` are shorter (`D-67`), one measure alone also brings all lanes under 28 dB: the better bridge (rows WLW and WHW), or carriers of at most 0.085 dB/mm (row QWQ). The margin is then only 0.3 to 0.5 dB, so the choice stays. If the carrier lot is good, 0.080 dB/mm at most, a standard bridge has a margin of 1.1 dB (row RWR). No supplier has confirmed these limits yet.

| A / bridge / B | Worst dB | Over 28 dB | Minimum eye mV / UI |
| :--- | ---: | ---: | ---: |
| WWW, current worst case | 28.980 | 5 | 12.5 / 0.41 |
| QWQ, qualify only the carriers at 0.085 | 27.555 | 0 | - |
| QQQ, qualify all three at 0.085 | 27.132 | 0 | 21.8 / 0.547 |
| RWR, qualify both carriers at 0.080 | 26.908 | 0 | 23.3 / 0.562 |
| WLW, low loss bridge at 0.050 | 27.674 | 0 | - |
| WHW, low loss bridge at 0.045 | 27.540 | 0 | 21.4 / 0.547 |
| **PLP, low loss bridge at 0.050, carriers at 0.090 (chosen)** | **26.893** | **0** | **24.1 / 0.578** |
| PHP, bridge at 0.045, carriers at 0.090 | 26.759 | 0 | 25.6 / 0.578 |
| WWM, change only PCB-B to M | 26.169 | 0 | - |
| MWM, both carriers M | 24.661 | 0 | - |

[Lane results](data/axlink_options.csv) use positive insertion loss. N and W are the existing nominal and worst cases. P, Q and R keep the W dielectric inputs (4.25, 0.0192) and limit the total loss to 0.090, 0.085 and 0.080 dB/mm. M uses 3.68, 0.0074 and 0.062 dB/mm. L and H use 3.34, 0.0037 and the two bridge loss limits above. These are comparison points. The Dk and Df for M and L/H are based on Panasonic [R-5725](https://industrial.panasonic.com/content/data/EM/PDF/DataS_MEGTRON4_R-5725_jp_202410.pdf) and [R-5775(N)](https://industrial.panasonic.com/content/data/EM/PDF/CDS_MEGTRON6_R-5775%28N%29_220401.pdf) at 13 GHz. Total loss includes copper and is a coupon requirement, not a catalog value.

The bridge has 79 cm² of board, the two carriers have about 486 cm², so the expensive material stays on the small part. No price for the low-loss bridge is known yet. The price of the carriers in [the design specification](../../DESIGN_SPEC.md#31-low-cost-laminate-lock-d-14-d-30) does not include coupons or a guaranteed loss.

Use short and long 85 ohm differential coupons on the actual signal layers with the same foil, weave, plating and reference planes. Subtract fixture losses by Delta-L, divide the loss difference by the extra length and include measurement uncertainty and operating temperature in the upper bound. Check TDR within 85 ohm ±10%, re-solve track geometry after any stack change and repeat the channel sweep with measured material and socket data. Reject a lot that misses the agreed bound.

**Cross-check.** A separate scikit-rf S-matrix cascade agrees with the ABCD solver within 0.000001 dB on every N and W lane at 16 GHz. Both share routed geometry, assumed via discontinuities, 1.2 dB per bridge mate and 5 dB per end. This checks the calculation, not the physical socket. The wideband reference model also finds zero decision errors in the 2,048-bit sequence for QQQ, RWR, WHW, PHP and PLP. The eye minima are separate minima across lanes. This short test cannot establish BER or cover crosstalk, jitter and manufacturing spread.

## Eye of the complete lanes

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/lane-eye-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/lane-eye-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/lane-eye-dark.svg">
  <img src="../assets/charts/lane-eye-light.svg" width="100%" alt="Eye height of every 32 GT/s lane and of the worst lane when more loss is added">
</picture>
</p>

The eye shows how much room the receiver has to tell a 1 from a 0. Each dot is one complete lane, from module to module, with the chosen materials (`D-46`). The model has both boards, the bridge, the coupling capacitors, 5 dB at each end for the module and its connector, and a simple equaliser (12 dB and three taps).

**What the equaliser is.** Copper weakens the fast parts of a signal more than the slow ones, so a signal of 32 GT/s arrives blurred. The equaliser is a circuit inside the receiving chip that lifts the fast parts again. Every receiver at this speed has one. It is not a part on these boards and costs nothing. Axera does not publish how strong the one in the module is, so this model uses a simple one. The [chart of the single pieces](#screen-of-every-section) is without equaliser, so use this chart to judge a lane.

| Lanes | Worst loss | Smallest height | Smallest width | Bit errors |
| :--- | ---: | ---: | ---: | ---: |
| 32 GT/s, 16 lanes on one board | 24.7&nbsp;dB | 36.1&nbsp;mV | 0.66&nbsp;UI | 0 |
| 32 GT/s, 16 lanes through the bridge | 26.9&nbsp;dB | 24.1&nbsp;mV | 0.58&nbsp;UI | 0 |
| 8 GT/s, 8 lanes between the PCIe switch and the modules | 14.9&nbsp;dB | 120.0&nbsp;mV | 0.81&nbsp;UI | 0 |

- **All 40 eyes are open.** Axera does not publish a limit for AXLink. For comparison, the receiver test of PCIe 5.0 uses an eye of 15 mV and 0.3 UI ([Tektronix](https://www.tek.com.cn/-/media/china-marketing-documents/pcie/pci-express-gen-5-solving-32-gts-receiver-compliance-and-validation-challenges.pdf)). That eye already contains noise, jitter and crosstalk. The eyes of this model do not, so the real margin is smaller.
- **The lanes through the bridge have little reserve.** The right side of the chart adds loss that is not known yet, for example inside the modules. With 1 dB more the smallest eye has 18.6 mV, with 2 dB 13.4 mV, and from 4 dB there are bit errors. The lanes on one board have no errors up to 5 dB.
- **The lanes of `M2` were routed again on 2027-01-01 (`D-67`).** They have up to 17 mm less copper and 6 vias on each wire, counted on both boards, before 6 to 12. The coupling capacitors of the four lanes that leave `M2` stand behind the bridge contacts. These eight lanes lose 0.5 to 2.3 dB less, and the smallest eye through the bridge grew from 20.7 to 24.1 mV without a better material.
- **The layout can still improve a little.** Every mm costs about 0.09 dB. The longest detour through the bridge is now on `M1-M3.3`: 24 mm more than the direct path between its pads.

[Values of every lane](data/lane_eye.csv), script `docs/calc/lane_eye.py`. `[MODEL][TO-VERIFY]`

## Bridge, vias and coupling

### Impedance of the bridge

The first bridge layout had traces of 0.10 mm. With the layers in the board file they give about 116 Ω, not 85 Ω. The loss tables did not show this, because the lane model assumes a line with the correct impedance. The traces are now 0.19 mm wide (USB 0.18 mm), with short necks of 0.10 mm between the contacts. The field solver gives 84.7 Ω on layers `In6` and `In8` and 90.1 Ω on `In4`, which only the A8 proposal uses. The board file also named a standard laminate next to the values of a low-loss one (Dk 3.6, Df 0.005). The name is now correct.

### Ground vias next to the lane vias

[Every lane via](data/return_vias.csv) is listed with its nearest ground via. Farther than 0.80 mm are 50 of 208 on PCB-A and 41 of 208 on PCB-B, at most 1.71 mm and 1.58 mm. Before the lanes of `M2` were routed again (`D-67`), PCB-B had 248 lane vias, 68 of them too far.

A 3D simulation (openEMS, FDTD) shows that these vias can be accepted (`D-50`). It models one via pair from layer 1 to layer 6 with 4 mm of trace on each side. Results at 16 GHz:

| Ground via | Differential loss | Change to common mode |
| :--- | ---: | ---: |
| None | 0.84 dB | -69 dB |
| Two, one on each side at 0.60 mm | 0.81 dB | -66 dB |
| Only one, at 0.80 mm | 0.83 dB | -28 dB |
| Only one, at 1.80 mm | 0.77 dB | -35 dB |

The loss changes by less than 0.1 dB, because the two wires of a pair carry the return current of each other. A single ground via on one side makes some common-mode noise, and a near one makes more than a far one. New layouts should therefore place ground vias in pairs, one on each side. The simple section model below gave up to 4 dB for these vias and is too pessimistic here. The simulation does not cover crosstalk between lanes. [Data](data/via_pair_3d.csv), script `docs/calc/via_pair_3d.py`.

### SFP+ at 10.3125 Gb/s

Port 0 is copper from the cage to the switch chip and from there to the module, plus 1.3 dB for the connector and the switch chip. The [retimer](../sfp1_retimer.md) divides each direction of port 1 into two paths. Each of those paths has 0.65 dB for the connector or for the switch chip.

The project limit is 8.2 dB from 0.05 to 5.156 GHz. The table shows the largest loss in this band in dB. [All values](data/sfp_options.csv).

| Path | First layout, only at 5.156 GHz | Now, NP-175F | Now, smooth copper | Now, low-loss laminate, smooth copper |
| :--- | ---: | ---: | ---: | ---: |
| Port 0, receive | 7.44 | **6.76** | 6.09 | 3.71 |
| Port 0, transmit | 8.57 | **6.98** | 6.32 | 4.13 |
| Port 1, receive, cage to retimer | 8.38 | **6.08** | 5.34 | 3.00 |
| Port 1, receive, retimer to module | 5.11 | **3.98** | 3.65 | 2.16 |
| Port 1, transmit, module to retimer | 4.02 | **3.78** | 3.44 | 2.29 |
| Port 1, transmit, retimer to cage | 6.75 | **5.81** | 5.07 | 2.87 |

- **All paths are under the limit with the standard laminate.** The smallest margin is 1.2 dB. Smooth copper or a better laminate is not needed.
- **The old check used one frequency and missed an error.** The receive path of port 1 had 13 vias on each wire. They made a dip of 13.8 dB at 4.6 GHz, but only 7.7 dB at 5.156 GHz (copper alone, without the connector). All SFP+ pairs were routed again (`D-51`) with 2 to 4 vias on each wire. The loss is now flat, and the script judges the whole band.
- The largest computed near-end crosstalk between SFP+ pairs is -33 dB, on one piece of 4 mm. On the long runs to the cages it is below -45 dB.

### Coupling between 32 GT/s lanes

Two lanes that run side by side disturb each other. The disturbance is worst when they work in opposite directions, because the strong signal of a transmitter passes beside a weak received one. The review found 15 runs of up to 23 mm where such lanes were closer than 0.30 mm, some only 0.12 mm. The lanes were moved (`D-57`): every run of 1.8 mm or more now has at least 0.30 mm.

| Distance between the pairs | Near-end coupling (opposite direction) | Far-end coupling after 24 mm (same direction) |
| ---: | ---: | ---: |
| 0.12 mm | -25.1 dB | -44.7 dB |
| 0.16 mm | -27.4 dB | -45.6 dB |
| 0.23 mm | -32.4 dB | -47.2 dB |
| **0.30 mm** | **-37.0 dB** | -49.9 dB |
| 0.51 mm | -49.7 dB | -59.4 dB |

These are the largest values between 1 and 16 GHz, from a 2D field solution of two pairs on layer 6. Lanes of the same direction are still as close as 0.11 mm in a few places. Their coupling is about 20 dB weaker, so they stay. Vias and connectors are not in this model: they belong to the 3D model of `F-14`. [Data](data/lane_coupling.csv), script `docs/calc/lane_coupling.py`. `[MODEL][TO-VERIFY]`

## Length match inside the pairs

The two wires of a pair must have the same length. The target is 0.10 mm. All 32 GT/s lanes meet it from end to end, except `M0-M2.1` with 0.175 mm. This is 1.2 ps, about 4% of one bit. At 8 GT/s the largest difference is 0.147 mm.

In some lanes the two wires differ before the coupling capacitors and match again after them. The largest difference in one section is about 2.2 mm (`M1-M3.3`), about 15 ps. The mismatch still turns part of the signal into common-mode noise, so these lanes should be checked with the vendor models.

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
| AXLink 32 GT/s | 85&nbsp;Ω | 88.4&nbsp;Ω | 88.4&nbsp;Ω |
| PCIe Gen 3, modules | 85&nbsp;Ω | 87.8&nbsp;Ω | 88.1&nbsp;Ω |
| PCIe Gen 3, PC slot | 85&nbsp;Ω | 89.7&nbsp;Ω | - |
| Clocks | 85&nbsp;Ω | 87.2&nbsp;Ω | 85.7&nbsp;Ω |
| USB 2.0 | 90&nbsp;Ω | 91.4&nbsp;Ω | 92.5&nbsp;Ω |
| SFP+ | 100&nbsp;Ω | 96.9&nbsp;Ω | 94.4&nbsp;Ω |

30 sections are more than 10% away from the target. Most of them are short pieces that join a module, the retimer or the bridge contacts to the coupling capacitors. The longest is `HOST_RX3`, 47 mm, 1.6 Ω outside the band. The 100 MHz pair `XO_100M` between the oscillator and `U_CLK_A` has 91.2 Ω. One of its wires is 3 mm longer than the other. At this frequency and length no failure is expected.

## Screen of every section

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/channel-screen-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/channel-screen-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/channel-screen-dark.svg">
  <img src="../assets/charts/channel-screen-light.svg" width="100%" alt="Number of copper pieces that meet or miss the criteria, by class">
</picture>
</p>

**This chart compares pieces of copper. It does not say if a lane works.** A lane is cut into pieces at the coupling capacitors and at the bridge, and each piece is judged alone, without an equaliser. At 32 GT/s almost every piece longer than a few centimetres then has an eye under 40% of the signal. The result of the complete lanes is in [the section above](#eye-of-the-complete-lanes).

| Class | All met | Outside target | Eye under 40% before the equaliser |
| :--- | ---: | ---: | ---: |
| AXLink 32 GT/s | 0 | 23 | 57 |
| PCIe Gen 3 | 7 | 27 | 2 |
| SFP+ 10G | 5 | 15 | 0 |
| Clocks | 6 | 25 | 0 |
| USB 2.0 | 9 | 1 | 0 |

The table and the charts show the boards of 2027-01-01. The chart is useful to find the pieces to improve first.

How to read it:

- **Eye under 40%** (`red` in the data file) is a value of a linear model. Some short pieces have it only because the two wires differ inside that piece and match again after the capacitor.
- **The two pieces of PCIe Gen 3** are long: `J1_M3_RX` has 155 mm, `M1_P0_TX` 194 mm. Their complete lanes have an eye of at least 120 mV after the equaliser.
- The SFP+ profile uses 6.25 Gb/s, so its values are at 3.125 GHz. Use the [10G calculation](#sfp-at-103125-gbs) instead.
- All clock sections are compared with a 100 Ω profile, but this project uses 85 Ω on purpose.
- The screen looks at each copper section alone, without the devices at its ends. Its skew is a phase value that includes reflections, so it is larger than the copper mismatch above.

## Repeat it

The first command needs the Python module of KiCad 10.

```bash
python3 docs/calc/si_bridge17.py --out docs/simulations/data/channels_cross_board.csv
python3 docs/calc/lane_eye.py > docs/simulations/data/lane_eye.csv
python3 docs/calc/return_vias.py > docs/simulations/data/return_vias.csv
python3 docs/calc/lane_coupling.py > docs/simulations/data/lane_coupling.csv        # needs numpy and scipy
python3 docs/calc/lane_coupling.py --boards                                         # distances on both boards
python3 docs/calc/axlink_options.py > docs/simulations/data/axlink_options.csv      # needs scikit-rf
python3 docs/calc/sfp_options.py /tmp/toruscore --extract > docs/simulations/data/sfp_options.csv
kisi check hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb --all
```

Data: [channels_cross_board.csv](data/channels_cross_board.csv), [channel_screen.csv](data/channel_screen.csv).

---

Previous: [Airflow in the duct](airflow.md) · Next: [Power supply](power-integrity.md)
