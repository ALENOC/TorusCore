<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Heatsink

# Heatsink

One copper heatsink stands between the two boards and cools all four modules, two from below and two from above. This page shows how it is built, why it is built this way, and what a maker needs to make it.

> [!WARNING]
> **Do not order it yet, not even as a sample.** Nothing has been built or measured. The height of the chips comes only from a 3D model of Axera. Axera must confirm it, or a real module must be measured (`F-16`). Everything else in the drawing is complete.

**On this page:** [how it works](#how-it-works) · [parts](#the-parts) · [heat pipes](#how-the-heat-pipes-are-held) · [contact faces](#contact-faces) · [drawing and files](#drawing-and-files) · [how to have it made](#how-to-have-it-made) · [temperatures](#temperatures) · [other designs](#other-designs) · [open points](#open-points)

## How it works

<p><img src="assets/renders/heatsink.webp" width="100%" alt="The heatsink alone: copper plates with flat heat pipes, raised copper areas for chips and memory, and fins in between"></p>

1. **Raised copper touches the modules.** A block for each main chip and a bar for every two memory chips.
2. **Flat heat pipes carry the heat along the card.** A heat pipe is a closed copper tube with a little water inside. The water boils at the warm place, the steam moves to the cooler places and becomes water again. This carries much more heat than solid copper.
3. **54 thin fins give the heat to the air** that the fans push through the duct.

Size without the raised areas: 176 x 80 x 17.0 mm. Weight: 567 g with solder.

## The parts

<p><img src="assets/renders/heatsink-parts.webp" width="100%" alt="The parts of the heatsink pulled apart: tubes, upper plate with blocks and bars, fins, lower plate"></p>

| No. | Part | Size, mm |
| ---: | :--- | :--- |
| 1 | 8 flat heat pipes, copper and water, round 6&nbsp;mm pipe pressed flat | 2.0 x 8.3 x 174 |
| 2 | 2 narrow copper strips | 2.0 x 14.1 x 176 |
| 3 | 1 wide copper strip, lower plate | 2.0 x 31.9 x 176 |
| 4 | 1 wide copper strip, upper plate | 2.0 x 31.9 x 176 |
| 5 | 54 aluminium fins, nickel plated, in one stack | 0.20 thick<br>13.0 high |
| 6 | 4 covers of copper sheet over the tall coils of the modules | 17.5 x 8.6 inside |
| 7 | 4 copper blocks for the main chips | 24 x 24 x 1.0 |
| 8 | 8 copper bars for the memory | 12 x 40 x 1.0 |
| 9 | 4 copper tubes around the screws | 5.6 x 28.92 |

Each side plate is a row of four heat pipes with a copper strip on both sides. The copper is type C1100. Everything is soldered together.

## How the heat pipes are held

The pipes stay firmly in place. Each one is soldered over its whole length and closed in on four sides:

- **inside** by the folded feet of the fins,
- **outside** by four memory bars and two chip blocks that lie across all four pipes,
- **left and right** by the copper strips or by the next pipe.

| Load on the solder, MPa | Result | Strength at 100&nbsp;°C |
| :--- | ---: | ---: |
| Shock of 50 g, on a pipe | 0.005 | 15.6 |
| Shock of 50 g, on the four tubes between the plates | 1.0 | 15.6 |
| Warm and cold, 60&nbsp;°C of change, 1,000 times, at the ends of the fins | 4.3 | 7.9 |
| Weight at rest, all the time, on the four tubes | 0.02 | 0.9 |

- **Why warm and cold is no problem.** Pipes, strips, blocks and bars are all copper and grow by the same amount. Only the aluminium fins grow more, and this loads the solder at the ends of the fins. Copper fins would remove this load too.
- **The solder** is Sn42Bi58. It melts at 138 °C. The copper stays below 80 °C. The strength values are from the [solder database of NIST](https://www.msed.nist.gov/solder/NIST_LeadfreeSolder_v4.pdf), table 1.16.
- **One rule for the maker.** A pressed pipe swells from about 110 °C if nothing holds it ([design guide of a maker](https://www.silram.co.il/wp-content/uploads/2018/07/HEAT_PIPE_DESIGN_GUIDE.pdf), page 29). So the heatsink must be soldered in a clamp that keeps both plates flat. This rule is in the drawing.

These are calculations. A sample must show that the pipes are flat and work after soldering.

## Contact faces

The main chips of the modules have **no lid**: the cooler touches the bare silicon, which is only 12.8 x 10.0 mm. A metal frame stands around it. The raised copper block is 24 x 24 mm, so it fits inside the frame and spreads the heat at once.

| Contact | Pressure | Force |
| :--- | ---: | ---: |
| Main chip: compound PTM7950, 0.05&nbsp;mm | 0.20&nbsp;MPa | 26&nbsp;N |
| Memory: soft pad, 2.0&nbsp;mm pressed to 1.42&nbsp;mm | 0.03&nbsp;MPa | 5&nbsp;N |

- **Raised copper for the memory.** Each of the eight bars reaches two memory chips. Chips and memory are not equally high: the soft pad fills the difference.
- **Memory on the other face of a module** is cooled by the backplates, through windows in the boards. See the [cooling design](thermal_cooling_design_a4.md#backplates).
- **All raised areas of one side lie in one plane.** So the maker mills them in one pass, and one number decides the height: **19.00 ±0.05 mm between the two sides**.
- **Force.** 93 N on each side. Too much force breaks a bare chip. The older plan (294 N for each chip) would have been eleven times too much.
- **Openings with covers** make room for the two tall coils of each module. 0.49 mm stay free above them, with an insulating film inside.

## Drawing and files

<p align="center">
  <a href="assets/renders/heatsink-drawing-1.webp"><img src="assets/renders/heatsink-drawing-1.webp" width="400" alt="Drawing, sheet 1: both sides with all positions, picture with part numbers, parts list"></a>
  <a href="assets/renders/heatsink-drawing-2.webp"><img src="assets/renders/heatsink-drawing-2.webp" width="400" alt="Drawing, sheet 2: front view, sections, detail of the fins, notes"></a>
</p>

Select a sheet to enlarge it.

- **Drawing for the maker, PDF:** [`toruscore_a4_heatsink_drawing.pdf`](../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf), two A3 sheets, number `TCA4-HS-1.8`
- **3D model, STEP:** [`toruscore_a4_heatsink.step`](../hardware/mechanical/toruscore_a4_heatsink.step)
- **Editable model, SolidCraft:** [`toruscore_a4_heatsink.sc`](../hardware/mechanical/toruscore_a4_heatsink.sc)
- **Sizes and calculation:** [`heatsink_a4.py`](calc/heatsink_a4.py). Model and drawing take their sizes from this file.

You may use, change and sell it under the [licence](../LICENSING.md) of the hardware.

## How to have it made

The design needs only common parts and simple steps, so that small workshops can offer it too:

- **Straight heat pipes of 6 mm,** a common size. No special vapour chamber, which needs its own tools.
- **Flat copper** of 2 mm and 1 mm, cut from sheet.
- **One kind of fin** of 0.20 mm with folded feet. Some fins also have openings for the covers and the tubes. A gap of 1.31 mm between the fins is normal for a stack.
- **One soldering step and one milling pass on each side.** Only the milled height must be exact. All other sizes have wide tolerances.

**What to send,** when the height of the chip is confirmed: the PDF and the STEP file.

**What to ask for:**

1. Price for 1, 10 and 100 pieces, with tools, test and shipping.
2. Which heat pipe is used, its power in watts when it is pressed to 2.0 mm, and its highest temperature for soldering.
3. A report with the height between the contact faces, the flatness of the chip blocks (0.03 mm) and a heat test of every pipe.
4. What would make it cheaper. Copper fins and plates made from one sheet are allowed.

**Price.** No maker has given a price yet. A similar pipe of 150 mm costs about $4 at a distributor, so the eight pipes cost about $30 to $40. The [parts list](bom_carrier_a4.md#what-is-not-in-the-total) has all costs that are not part of the electronics.

## Temperatures

Hottest main chip with the fans at full speed. The limit is 80 °C on the surface of the chip.

| Fan kit, heat, air | Chip | Speed for 80&nbsp;°C |
| :--- | ---: | ---: |
| Quiet, 200&nbsp;W, 30&nbsp;°C | 67.6&nbsp;°C | 72% |
| Quiet, 215&nbsp;W, 35&nbsp;°C | 75.5&nbsp;°C | 88% |
| Hot, 215&nbsp;W, 35&nbsp;°C | 68.9&nbsp;°C | 67% |
| Hot, 215&nbsp;W, 42&nbsp;°C | 76.3&nbsp;°C | 85% |
| Hot, 233&nbsp;W, 42&nbsp;°C | 78.3&nbsp;°C | 93% |

- **One pipe carries at most 9.0 W.** Makers list about 33 W for this size, so there is a large reserve.
- **The two modules near the bracket** get warmer air. The pipes level this out: 74.7 °C against 71.9 °C. With solid copper plates it would be 80.2 against 70.1 °C.
- **Memory, noise and other loads:** see [temperature and noise](simulations/thermal.md). In hot air the memory needs 1% more fan speed than the chips.

## Other designs

Hottest chip with the fans at full speed: quiet kit with 215 W and 35 °C air, hot kit with 215 W and 45 °C air.

| Design | Quiet kit | Hot kit |
| :--- | ---: | ---: |
| **Flat heat pipes, chosen** | **75.5&nbsp;°C** | **79.4&nbsp;°C** |
| Copper fins | 75.4&nbsp;°C | 79.3&nbsp;°C |
| Three pipes in each plate | 75.8&nbsp;°C | 79.7&nbsp;°C |
| Aluminium strips beside the pipes | 76.4&nbsp;°C | 80.3&nbsp;°C |
| Vapour chambers | 73.2&nbsp;°C | 77.1&nbsp;°C |
| Solid copper, no pipes | 81.0&nbsp;°C | 84.7&nbsp;°C |

- **Vapour chambers** would be 2.3 °C better, but they are made to order with their own tools.
- **Solid copper** is the simplest, but too hot.
- **54 fins** are the best compromise for both fan kits at full speed. With less heat the chips could be cooled with fewer fins and less noise, see the [choice of the fins](simulations/thermal.md#choice-of-the-heatsink).

## Open points

1. **Height of the chip (`F-16`, `AX-5`).** The public sources of Axera do not agree: 2.00 mm in the drawing, 3.97 mm in the first 3D model and 2.44 mm in the [newest 3D model](https://huggingface.co/AXERA-TECH/A256S-Community-Hub/tree/main/hardware) of 2026-12-24. The heatsink follows the newest one. If the real value is different, only the finished height of blocks and bars changes.
2. **Springs and screws.** The force must come from springs at the two posts between the modules: 41 and 52 N. Their type and place are not decided. The upper board bends by about 0.5 mm at 80 N, close to the usual limit for boards.
3. **Quality of pipes and compound.** With weak pipes the chip is 2.1 °C hotter. With a layer of compound that is twice as thick it is 2.8 °C hotter.
4. **First sample (`THM-1`).** Measure height, flatness, temperature of the chips and pressure loss of the air.
5. **Limits in the firmware (`D-71`).** They are set for this heatsink with the values of the model. Confirm them with the first sample.

## Repeat it

```bash
python3 docs/calc/heatsink_a4.py                            # sizes, temperatures, forces, weight: about one minute
python3 hardware/scripts/build_heatsink_solidcraft.py       # 3D model and drawing, needs SolidCraft
```

Full output: [heatsink_a4.txt](simulations/data/heatsink_a4.txt), values of the charts: [heatsink_a4.csv](simulations/data/heatsink_a4.csv).

---

Next: [Cooling design](thermal_cooling_design_a4.md)
