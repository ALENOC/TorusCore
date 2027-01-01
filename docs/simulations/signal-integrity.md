<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Fast signals

# Fast signals

The four modules exchange data over 32 fast lanes. A lane is a pair of wires that carries 32 billion bits per second (32 GT/s) in one direction. At this speed copper and board material weaken the signal, and lanes that are close together disturb each other. This page shows how much of the signal reaches the receiver.

**Results for one card, with the materials that the project wants to order:**

- **All 32 lanes pass in the model.** The smallest [eye](#eye-diagrams-of-the-32-lanes) is 56.7 mV high and 0.53 UI wide. A receiver of PCIe 5.0, the public standard with the same speed, must work with 15 mV and 0.30 UI.
- **There is room for what is not known yet.** All lanes still pass with 8 dB more loss.
- **These lanes need no amplifier chips** ([why](#are-redrivers-needed)).
- **The loss is close to the target of 28 dB.** The worst lane has 26.2 dB with typical board material. With a poor lot of the material it has 29.0 dB, and 4 of the 16 lanes through the bridge are over the target ([what these words mean](#what-nominal-and-worst-case-mean)).

> [!IMPORTANT]
> This is **not a sign-off**. No card has been built or measured. Axera does not publish limits for AXLink, its link between the modules, so PCIe 5.0 is used for comparison. The traces inside the modules are not known: the model assumes 5 dB at each end. The final answer needs the electrical models of Axera (`F-14`) and a test coupon from the board maker.

**On this page:**

- [Eye diagrams of the 32 lanes](#eye-diagrams-of-the-32-lanes)
- [What nominal and worst case mean](#what-nominal-and-worst-case-mean)
- [Loss between the boards](#loss-between-the-boards) and the [choice of the material](#lowest-cost-qualification-path)
- [Lanes that disturb each other](#lanes-that-disturb-each-other)
- [Bridge, ground vias and wire length](#bridge-ground-vias-and-wire-length)
- [SFP+ at 10.3125 Gb/s](#sfp-at-103125-gbs)
- [Impedance](#impedance) and [screen of every section](#screen-of-every-section)
- [Repeat it](#repeat-it)

## Eye diagrams of the 32 lanes

An eye diagram draws millions of bits on top of each other. The empty area in the middle is the **eye**. There the receiver can tell a 1 from a 0.

- **Height** is the room in voltage, in millivolts (mV).
- **Width** is the room in time, in UI. One UI is the time of one bit, 31.25 ps.
- A closed eye means wrong bits.

### The two weakest lanes

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Eye diagrams of the weakest lane on one board, 72 mV and 0.55 UI, and of the weakest lane through the bridge, 57 mV and 0.53 UI. The test eye of PCIe 5.0 fits inside both.">
</picture>
</p>

How to read the two pictures:

- **The colour** shows how often the signal passes through a point.
- **The line around the eye** is the border that the signal crosses only once in 10¹² bits. Height and width are measured on this line.
- **The red diamond** is the smallest eye with which a receiver of PCIe 5.0 must still work: 15 mV and 0.3 UI ([Tektronix](https://www.tek.com.cn/-/media/china-marketing-documents/pcie/pci-express-gen-5-solving-32-gts-receiver-compliance-and-validation-challenges.pdf)). It fits inside both eyes with room on every side.
- "Weakest" means the lane with the least room compared with the red diamond.

### All 32 lanes

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-lanes-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-lanes-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-lanes-dark.svg">
  <img src="../assets/charts/eye-lanes-light.svg" width="100%" alt="Small eye diagrams of all 32 lanes with height and width. Every eye is open and contains the test eye of PCIe 5.0.">
</picture>
</p>

The name gives the direction: `M0-M1.2` is lane 2 from module `M0` to module `M1`. Height and width are below each picture. [Values of every lane](data/eye_pcie5.csv).

| Lanes at 32 GT/s | Smallest height | Smallest width |
| :--- | ---: | ---: |
| 16 on one board | 68.3&nbsp;mV | 0.55&nbsp;UI |
| 16 through the bridge | 56.7&nbsp;mV | 0.53&nbsp;UI |
| Needed by PCIe 5.0 | 15&nbsp;mV | 0.30&nbsp;UI |

Without any disturbance from the other lanes the smallest eyes would be 75.0 mV and 62.8 mV high.

### How much room is left

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-margin-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-margin-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-margin-dark.svg">
  <img src="../assets/charts/eye-margin-light.svg" width="100%" alt="Eye height and eye width of every lane when 0 to 8 dB of loss are added. The smallest values stay over the limits of PCIe 5.0.">
</picture>
</p>

Some losses are not known yet, for example inside the modules. This chart adds them step by step to every lane. Each dot is one lane, and the lines join the smallest values.

| Material and added loss | One board | Bridge |
| :--- | ---: | ---: |
| Chosen, nothing added | 68.3&nbsp;mV 0.55&nbsp;UI | 56.7&nbsp;mV 0.53&nbsp;UI |
| Chosen, 4&nbsp;dB | 46.2&nbsp;mV 0.55&nbsp;UI | 38.7&nbsp;mV 0.52&nbsp;UI |
| Chosen, 8&nbsp;dB | 26.2&nbsp;mV 0.53&nbsp;UI | 19.2&nbsp;mV 0.47&nbsp;UI |
| Nominal, nothing added | 76.7&nbsp;mV 0.55&nbsp;UI | 57.4&nbsp;mV 0.53&nbsp;UI |
| Nominal, 4&nbsp;dB | 54.1&nbsp;mV 0.56&nbsp;UI | 39.1&nbsp;mV 0.52&nbsp;UI |
| Worst case, nothing added | 60.9&nbsp;mV 0.53&nbsp;UI | 45.7&nbsp;mV 0.53&nbsp;UI |
| Worst case, 4&nbsp;dB | 40.8&nbsp;mV 0.52&nbsp;UI | 25.1&nbsp;mV 0.48&nbsp;UI |

Every value in this table is over 15 mV and 0.30 UI.

### What is in the model

- **The lane:** both routed boards wire by wire, vias, coupling capacitors, the bridge, and 5 dB at each end for the module and its connector.
- **The other 31 lanes:** traces side by side, vias that are close together and the contacts of the module connectors. See [lanes that disturb each other](#lanes-that-disturb-each-other).
- **The reference receiver of PCIe 5.0:** a transmitter of 800 mV with ten settings (P0 to P9), an equaliser of 5 to 15 dB and three feedback taps. A real link looks for the best setting when it starts, and the model does the same.
- **Jitter,** the small errors in time: 0.5 ps random (rms) and 3.125 ps periodic.

**What an equaliser is.** Copper weakens the fast parts of a signal more than the slow ones, so a signal of 32 GT/s arrives blurred. The equaliser is a circuit inside the receiving chip that lifts the fast parts again. Every receiver at this speed has one. It is not a part on these boards and costs nothing. Without added loss the lanes use 9 to 11 of its 15 dB.

**What is not in the model:** the real receiver of the modules, the traces inside the modules, coupling inside the bridge and its sockets, noise of the supplies and the spread of production.

### Are redrivers needed?

No, not in this model. A redriver is an amplifier chip in the middle of a lane. A retimer reads the bits and sends them again. Both cost money, make heat and add two more transitions to every lane, and a redriver also amplifies the noise. All 32 lanes pass without them, also with 8 dB more loss. Only port 1 of the SFP+ cage has a [retimer](../sfp1_retimer.md).

If the models of Axera show a loss inside the module that is much higher than 5 dB, this choice must be checked again.

### Check with a simple receiver

A second script uses a plainer receiver: a fixed equaliser of 12 dB, three taps and a sequence of 2,048 bits, without jitter and without the other lanes. It does not look for the best setting, so its eyes are lower. It also covers the 8 GT/s lanes between the PCIe switch and the modules.

| Lanes | Loss | Height | Width |
| :--- | ---: | ---: | ---: |
| 32 GT/s, one board | 24.7&nbsp;dB | 36.1&nbsp;mV | 0.66&nbsp;UI |
| 32 GT/s, bridge | 26.9&nbsp;dB | 24.3&nbsp;mV | 0.58&nbsp;UI |
| 8 GT/s, all 8 lanes | 14.9&nbsp;dB | 120.0&nbsp;mV | 0.81&nbsp;UI |

These are the worst loss and the smallest eye of each group. There are no wrong bits. With this receiver the first wrong bits appear with 4 dB more loss through the bridge and with 6 dB more on one board. [Values](data/lane_eye.csv).

## What nominal and worst case mean

Both words describe **how much signal the board material loses**. The layout is the same in both cases, and so is the laminate: Nan Ya `NP-175F`, the standard one of the carriers.

| Word | Loss at 16&nbsp;GHz |
| :--- | ---: |
| **Nominal** | 0.080 dB/mm |
| **Worst case** | 0.096 dB/mm |
| **Chosen**, carriers | 0.090 dB/mm |
| **Chosen**, bridge | 0.050 dB/mm |

- **Nominal is a typical lot of the laminate.** This is the material we expect to receive.
- **Worst case is a poor lot of the same laminate, with 20% more loss.** The 20% is an assumption of this project. It leaves room for differences between lots, rough copper, heat and moisture. The supplier does not guarantee this limit and nobody has measured it yet. The coupon on the first boards will give the real value.
- **Chosen is what the project wants to order (`D-46`).** A carrier lot is accepted only up to this loss, and the small bridge uses a low-loss laminate.
- **In the first two cases the bridge counts as `NP-175F` too.** With the low-loss bridge of `D-46` the loss is lower, see the [choice of the material](#lowest-cost-qualification-path).
- **"Worst lane" is not "worst case".** The worst lane is the one with the highest loss of its group, and there is one for each material. For example, 26.2 dB is the worst of 16 lanes with nominal material.
- **The limit of 28 dB is a target of this project.** For comparison, PCIe 5.0 allows 36 dB from chip to chip at the same speed ([Astera Labs](https://www.asteralabs.com/insights/pci-express-5-0-architecture-channel-insertion-loss-budget/)).
- **Values in the model.** Nominal uses a Dk of 4.10 and a Df of 0.016, from the supplier table for 10 GHz. Worst case uses 4.25 and 0.0192. Dk says how much the material slows the signal, Df how much of it the material absorbs. The loss in the table also includes the copper.

## Loss between the boards

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/channel-loss-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/channel-loss-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/channel-loss-dark.svg">
  <img src="../assets/charts/channel-loss-light.svg" width="100%" alt="Loss of every lane between the two boards for three kinds of link">
</picture>
</p>

Each dot is one lane, from module to module, with both boards and the link between them. The table shows the worst lane of each group.

| Link | Nominal | Worst case | Limit |
| :--- | ---: | ---: | ---: |
| 32 GT/s, one card, 16 lanes through the bridge | 26.2&nbsp;dB | 29.0&nbsp;dB | 28&nbsp;dB |
| 32 GT/s, 16 lanes that stay on one board | 23.1&nbsp;dB | 25.7&nbsp;dB | 28&nbsp;dB |
| 8 GT/s, 4 lanes through the bridge | 14.5&nbsp;dB | 16.3&nbsp;dB | 22&nbsp;dB |
| 32 GT/s, ring of two cards (proposal) | 29.5&nbsp;dB | 33.0&nbsp;dB | 28&nbsp;dB |

With worst-case material 4 of the 16 lanes through the bridge are over 28 dB: `M2-M0.2`, `M2-M0.3`, `M1-M3.3` and `M3-M1.3`. Their [eyes](#how-much-room-is-left) are still open.

The longest 32 GT/s lane of one card has 121 mm of copper on the two boards, plus the bridge. Lanes that stay on one board are up to 148 mm long.

### Lowest-cost qualification path

**Choice (`D-46`): a low-loss laminate for the small bridge only, and the standard laminate for both carriers.** The bridge needs at most 0.050 dB/mm at 16 GHz. The carriers need at most 0.090 dB/mm, between the nominal 0.080 and the worst case 0.096. All 16 lanes of the A4 card are then under 28 dB in the model. The worst lane has 26.89 dB, a margin of 1.11 dB.

The table shows the worst lane for other choices. The loss is in dB/mm at 16 GHz. The last column is the name in the [data file](data/axlink_options.csv).

| Carriers | Bridge | Worst lane | Name |
| :--- | ---: | ---: | :--- |
| 0.096, worst case | 0.096 | 28.98&nbsp;dB | `WWW` |
| 0.085 | 0.096 | 27.55&nbsp;dB | `QWQ` |
| 0.085 | 0.085 | 27.13&nbsp;dB | `QQQ` |
| 0.080 | 0.096 | 26.90&nbsp;dB | `RWR` |
| 0.096 | 0.050 | 27.67&nbsp;dB | `WLW` |
| 0.096 | 0.045 | 27.54&nbsp;dB | `WHW` |
| **0.090, chosen** | **0.050** | **26.89&nbsp;dB** | `PLP` |
| 0.090 | 0.045 | 26.76&nbsp;dB | `PHP` |
| 0.062 on PCB-B only | 0.096 | 26.17&nbsp;dB | `WWM` |
| 0.062 on both | 0.096 | 24.73&nbsp;dB | `MWM` |

- **Only the first row has lanes over 28 dB,** 4 of 16.
- **One measure alone is also enough,** a better bridge (`WLW`, `WHW`) or carriers of at most 0.085 dB/mm (`QWQ`). The margin is then only 0.3 to 0.5 dB, so the choice stays. If the carrier lot is good, 0.080 dB/mm at most, a standard bridge has a margin of 1.1 dB (`RWR`).
- **The expensive material stays on the small part.** The bridge has 79 cm² of board, the two carriers have about 486 cm².
- **No supplier has confirmed these limits yet,** and no price for the low-loss bridge is known. The price of the carriers in [the design specification](../../DESIGN_SPEC.md#31-low-cost-laminate-lock-d-14-d-30) does not include coupons or a guaranteed loss.

<details>
<summary><b>How to qualify a lot of the laminate</b></summary>

Use short and long 85 ohm differential coupons on the actual signal layers, with the same foil, weave, plating and reference planes. Subtract the fixture losses by Delta-L and divide the loss difference by the extra length. Include measurement uncertainty and operating temperature in the upper bound. Check with TDR that the impedance is within 85 ohm ±10%. Calculate the track geometry again after any change of the stack, and repeat the channel calculation with the measured material and socket data. Reject a lot that misses the agreed bound.

**Values of the other materials.** P, Q and R keep the dielectric values of the worst case (4.25, 0.0192) and limit the total loss to 0.090, 0.085 and 0.080 dB/mm. M uses 3.68, 0.0074 and 0.062 dB/mm. L and H use 3.34, 0.0037 and the two bridge limits above. The Dk and Df of M and of L/H are based on Panasonic [R-5725](https://industrial.panasonic.com/content/data/EM/PDF/DataS_MEGTRON4_R-5725_jp_202410.pdf) and [R-5775(N)](https://industrial.panasonic.com/content/data/EM/PDF/CDS_MEGTRON6_R-5775%28N%29_220401.pdf) at 13 GHz. The total loss includes copper and is a requirement for the coupon, not a catalogue value.

**Cross-check.** A separate calculation (scikit-rf, S-matrix cascade) agrees with the lane model within 0.000001 dB on every nominal and worst-case lane at 16 GHz. Both use the same copper, the same estimates for the vias, 1.2 dB for each bridge contact and 5 dB for each end. This checks the calculation, not the real socket.

</details>

## Lanes that disturb each other

Two lanes that are close together disturb each other (crosstalk). It is worst when they work in opposite directions, because the strong signal of a transmitter passes beside a weak received one. The values are in dB: -20 dB is one tenth of the voltage, -40 dB one hundredth.

### Traces side by side

The review of 2026-12-31 found 15 runs of up to 23 mm where lanes of opposite direction were closer than 0.30 mm, some only 0.12 mm. The lanes were moved (`D-57`): every run of 1.8 mm or more now has at least 0.30 mm.

| Distance | Opposite direction | Same direction |
| ---: | ---: | ---: |
| 0.12&nbsp;mm | -25.1&nbsp;dB | -44.7&nbsp;dB |
| 0.16&nbsp;mm | -27.4&nbsp;dB | -45.6&nbsp;dB |
| 0.23&nbsp;mm | -32.4&nbsp;dB | -47.2&nbsp;dB |
| **0.30&nbsp;mm** | **-37.0&nbsp;dB** | -49.9&nbsp;dB |
| 0.51&nbsp;mm | -49.7&nbsp;dB | -59.4&nbsp;dB |

These are the largest values between 1 and 16 GHz, from a 2D field solution of two pairs on layer 6. For the same direction the two pairs run together for 24 mm. Lanes of the same direction are still as close as 0.11 mm in a few places. Their coupling is about 20 dB weaker, so they stay. [Data](data/lane_coupling.csv), script `docs/calc/lane_coupling.py`. `[MODEL][TO-VERIFY]`

### Vias of neighbouring lanes

A via is the small metal tube that takes a signal from one layer to another. It crosses the whole board, so two vias side by side couple over 1.6 mm of height. The rule of 0.30 mm is for traces and does not cover them.

A 3D simulation of the real copper showed that some vias of lanes with opposite direction disturbed each other as much as the traces did before `D-57` (`F-33`). They were moved on 2027-01-01 (`D-68`), together with a few tracks beside them. No part was moved, added or replaced.

| Receiving lane, beside the transmitting lane | Before | Now |
| :--- | ---: | ---: |
| `M2-M0.2`, `M0-M2.3` | -23.8&nbsp;dB | -34.9&nbsp;dB |
| `M2-M0.3`, `M0-M2.3` | -24.9&nbsp;dB | -46.0&nbsp;dB |
| `M1-M0.3`, `M0-M1.1` | -25.7&nbsp;dB | -35.0&nbsp;dB |
| `M3-M2.3`, `M2-M3.3` | -28.4&nbsp;dB | -45.3&nbsp;dB |
| `M1-M0.3`, `M0-M1.2` | -30.5&nbsp;dB | -32.3&nbsp;dB |
| `M2-M3.3`, `M3-M2.3` | - | -29.7&nbsp;dB |
| `M0-M1.3`, `M1-M0.3` | - | -32.9&nbsp;dB |
| `M3-M2.3`, `M2-M3.2` | - | -37.0&nbsp;dB |

The values are at 16 GHz. A dash means that the place was not calculated for the older layout.

- **Result.** With the chosen materials the smallest eye through the bridge grew from 43.8 mV and 0.44 UI to 56.7 mV and 0.53 UI. On one board it grew from 59.3 mV and 0.45 UI to 68.3 mV and 0.55 UI. The loss of each lane changed by at most 0.21 dB.
- **Other places.** All other via pairs are in the eye diagrams with a simpler calculation: parallel wires with the real ground vias around them. Pairs closer than 1.2 mm count with at least -32 dB.

[Data from 1 to 20 GHz](data/via_neighbours_3d.csv), script `docs/calc/via_neighbours_3d.py` (openEMS). `[MODEL][TO-VERIFY]`

## Bridge, ground vias and wire length

### Impedance of the bridge

The first bridge layout had traces of 0.10 mm. With the layers in the board file they give about 116 Ω, not 85 Ω. The loss tables did not show this, because the lane model assumes a line with the correct impedance. The traces are now 0.19 mm wide (USB 0.18 mm), with short necks of 0.10 mm between the contacts. The field solver gives 84.7 Ω on layers `In6` and `In8` and 90.1 Ω on `In4`, which only the A8 proposal uses. The board file also named a standard laminate next to the values of a low-loss one (Dk 3.6, Df 0.005). The name is now correct.

### Ground vias next to the lane vias

[Every lane via](data/return_vias.csv) is listed with its nearest ground via. Farther than 0.80 mm are 48 of 208 on PCB-A and 42 of 208 on PCB-B, at most 1.71 mm and 1.58 mm.

A 3D simulation (openEMS, FDTD) shows that these vias can be accepted (`D-50`). It models one via pair from layer 1 to layer 6 with 4 mm of trace on each side. Results at 16 GHz:

| Ground via | Loss | Change to common mode |
| :--- | ---: | ---: |
| None | 0.84&nbsp;dB | -69&nbsp;dB |
| Two, one on each side at 0.60&nbsp;mm | 0.81&nbsp;dB | -66&nbsp;dB |
| Only one, at 0.80&nbsp;mm | 0.83&nbsp;dB | -28&nbsp;dB |
| Only one, at 1.80&nbsp;mm | 0.77&nbsp;dB | -35&nbsp;dB |

The loss changes by less than 0.1 dB, because the two wires of a pair carry the return current of each other. A single ground via on one side makes some common-mode noise, and a near one makes more than a far one. New layouts should therefore place ground vias in pairs, one on each side. The simple section model below gave up to 4 dB for these vias and is too pessimistic here. [Data](data/via_pair_3d.csv), script `docs/calc/via_pair_3d.py`.

### Length match inside the pairs

The two wires of a pair must have the same length. The target is 0.10 mm. At 32 GT/s 30 of the 32 lanes meet it from end to end. `M0-M2.1` has 0.175 mm and `M2-M0.3` has 0.109 mm. This is 1.2 ps and 0.7 ps, at most 4% of one bit. At 8 GT/s the largest difference is 0.147 mm.

In some lanes the two wires differ before the coupling capacitors and match again after them. The largest difference in one section is about 2.2 mm (`M1-M3.3`), about 15 ps. The mismatch still turns part of the signal into common-mode noise, so these lanes should be checked with the vendor models.

## SFP+ at 10.3125 Gb/s

Port 0 is copper from the cage to the switch chip and from there to the module, plus 1.3 dB for the connector and the switch chip. The [retimer](../sfp1_retimer.md) divides each direction of port 1 into two paths. Each of those paths has 0.65 dB for the connector or for the switch chip.

The project limit is 8.2 dB from 0.05 to 5.156 GHz. The table shows the largest loss in this band.

| Path | First layout | Now |
| :--- | ---: | ---: |
| Port 0, receive | 7.44&nbsp;dB | **6.76&nbsp;dB** |
| Port 0, transmit | 8.57&nbsp;dB | **7.01&nbsp;dB** |
| Port 1, receive, cage to retimer | 8.38&nbsp;dB | **6.09&nbsp;dB** |
| Port 1, receive, retimer to module | 5.11&nbsp;dB | **3.98&nbsp;dB** |
| Port 1, transmit, module to retimer | 4.02&nbsp;dB | **3.78&nbsp;dB** |
| Port 1, transmit, retimer to cage | 6.75&nbsp;dB | **5.81&nbsp;dB** |

- **All paths are under the limit with the standard laminate.** The smallest margin is 1.2 dB. Smooth copper would lower the loss by 0.3 to 0.7 dB, a low-loss laminate with smooth copper by 1.5 to 3.1 dB. Neither is needed. [All values](data/sfp_options.csv).
- **The old check used one frequency and missed an error.** The values of the first layout are at 5.156 GHz only. Its receive path of port 1 had 13 vias on each wire. They made a dip of 13.8 dB at 4.6 GHz, but only 7.7 dB at 5.156 GHz (copper alone, without the connector). All SFP+ pairs were routed again (`D-51`) with 2 to 4 vias on each wire. The loss is now flat, and the script judges the whole band.
- The largest computed near-end crosstalk between SFP+ pairs is -33 dB, on one piece of 4 mm. On the long runs to the cages it is below -45 dB.

## Impedance

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/impedance-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/impedance-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/impedance-dark.svg">
  <img src="../assets/charts/impedance-light.svg" width="100%" alt="Impedance of all fast pairs by class with the target band">
</picture>
</p>

Impedance is the resistance that a fast signal sees along the line. A sudden change sends part of the signal back. Each value in the table is the median of its class.

| Class | Target | PCB-A | PCB-B |
| :--- | ---: | ---: | ---: |
| AXLink 32 GT/s | 85&nbsp;Ω | 88.3&nbsp;Ω | 88.4&nbsp;Ω |
| PCIe Gen 3, modules | 85&nbsp;Ω | 87.8&nbsp;Ω | 88.1&nbsp;Ω |
| PCIe Gen 3, PC slot | 85&nbsp;Ω | 89.7&nbsp;Ω | - |
| Clocks | 85&nbsp;Ω | 87.2&nbsp;Ω | 85.7&nbsp;Ω |
| USB 2.0 | 90&nbsp;Ω | 91.4&nbsp;Ω | 92.5&nbsp;Ω |
| SFP+ | 100&nbsp;Ω | 97.0&nbsp;Ω | 94.4&nbsp;Ω |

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

**This chart compares pieces of copper. It does not say if a lane works.** A lane is cut into pieces at the coupling capacitors and at the bridge, and each piece is judged alone, without an equaliser. At 32 GT/s almost every piece longer than a few centimetres then has an eye under 40% of the signal. The result of the complete lanes is in the [eye diagrams](#eye-diagrams-of-the-32-lanes).

| Class | All met | Outside target | Eye under 40% |
| :--- | ---: | ---: | ---: |
| AXLink 32 GT/s | 0 | 22 | 58 |
| PCIe Gen 3 | 7 | 27 | 2 |
| SFP+ 10G | 5 | 15 | 0 |
| Clocks | 6 | 25 | 0 |
| USB 2.0 | 9 | 1 | 0 |

The table and the charts show the boards of 2027-01-01. The chart is useful to find the pieces to improve first.

How to read it:

- **Eye under 40%** (`red` in the data file) is a value of a linear model, before the equaliser. Some short pieces have it only because the two wires differ inside that piece and match again after the capacitor.
- **The two pieces of PCIe Gen 3** are long: `J1_M3_RX` has 155 mm, `M1_P0_TX` 194 mm. Their complete lanes have an eye of at least 120 mV after the equaliser.
- The SFP+ profile uses 6.25 Gb/s, so its values are at 3.125 GHz. Use the [10G calculation](#sfp-at-103125-gbs) instead.
- All clock sections are compared with a 100 Ω profile, but this project uses 85 Ω on purpose.
- The screen looks at each copper section alone, without the devices at its ends. Its skew is a phase value that includes reflections, so it is larger than the copper mismatch above.

## Repeat it

The commands need the Python module of KiCad 10, numpy and scipy. `axlink_options.py` also needs scikit-rf, and `via_neighbours_3d.py solve` needs openEMS.

```bash
# loss and eyes of the complete lanes
python3 docs/calc/si_bridge17.py --out docs/simulations/data/channels_cross_board.csv
python3 docs/calc/eye_pcie5.py            # eye diagrams of the 32 lanes, about a minute
python3 docs/calc/lane_eye.py > docs/simulations/data/lane_eye.csv
python3 docs/calc/axlink_options.py > docs/simulations/data/axlink_options.csv

# lanes that disturb each other
python3 docs/calc/lane_coupling.py > docs/simulations/data/lane_coupling.csv
python3 docs/calc/lane_coupling.py --boards            # distances on both boards
python3 docs/calc/via_neighbours_3d.py cut /tmp/toruscore_vias   # one file for each of eight places
python3 docs/calc/via_neighbours_3d.py solve /tmp/toruscore_vias/1.json

# ground vias, SFP+ and the screen
python3 docs/calc/return_vias.py > docs/simulations/data/return_vias.csv
python3 docs/calc/sfp_options.py /tmp/toruscore --extract > docs/simulations/data/sfp_options.csv
kisi check hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb --all
```

Data: [channels_cross_board.csv](data/channels_cross_board.csv), [eye_pcie5.csv](data/eye_pcie5.csv), [eye_pcie5_diagrams.npz](data/eye_pcie5_diagrams.npz) (the pictures), [channel_screen.csv](data/channel_screen.csv).

---

Previous: [Airflow in the duct](airflow.md) · Next: [Power supply](power-integrity.md)
