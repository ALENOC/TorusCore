<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Cooling design

# Cooling design

How the card moves 234 W of heat out of the PC: the parts, their heights, their materials and the order of assembly. Calculated temperatures and noise are on the page [temperature and noise](simulations/thermal.md), the air on the page [airflow](simulations/airflow.md).

> [!WARNING]
> **Do not order the heatsink yet.** Nothing has been built or measured, and the height of the module is not certain: 3.97 mm in the 3D model of Axera, 2.00 mm in its drawing (`F-16`). The heatsink follows the 3D model.

**On this page:** [how it works](#how-it-works) · [heat](#how-much-heat) · [way of the heat](#way-of-the-heat) · [heights](#heights) · [parts](#the-parts) · [fans](#fans-and-their-control) · [assembly](#assembly) · [weight and checks](#weight-and-checks) · [open points](#open-points) · [older versions](#older-versions)

## How it works

<p><img src="assets/renders/card-exploded.webp" width="100%" alt="Exploded view of the card: backplate, PCB-B, heatsink with duct and fans, PCB-A, backplate"></p>

1. **Two fans** at the end of the card push cool air into a closed duct.
2. **The fresh air first cools the four SSDs,** which have their own small heatsinks in the duct.
3. **One copper heatsink** between the two boards touches all four modules, two from below and two from above.
4. **The warm air** passes the PCIe switch and leaves the PC through the grille of the bracket.

One shared heatsink uses the whole air for all modules. Two flat copper chambers with a little water inside (vapour chambers) spread the heat, so the modules that get the warmer air are only 1.3 °C hotter than the others.

## How much heat

| Part | Nominal | Highest |
| :--- | ---: | ---: |
| Four modules | 200.0&nbsp;W | 208.0&nbsp;W |
| Four 5 V converters | 15.1&nbsp;W | 15.7&nbsp;W |
| Four SSDs | 10.0&nbsp;W | 12.0&nbsp;W |
| PCIe switch | 2.9&nbsp;W | 3.8&nbsp;W |
| Two optical SFP+ modules | 3.0&nbsp;W | 3.0&nbsp;W |
| Clocks, controller, 3.3 V | 3.0&nbsp;W | 3.0&nbsp;W |
| **Card** | **234.0&nbsp;W** | **245.5&nbsp;W** |

- **Nominal:** 50 W for each module, its highest continuous power in the Axera data sheet.
- **Highest:** 52 W for each module, a small margin above the data sheet, and higher losses in the other parts.
- **The fans are not in the table.** They take up to 12 W more, so the card needs about 247 W from the cable.
- **215 W and 233 W** are the two hard tests of the heatsink on the other pages. 215 W is the highest module power with 7 W of reserve. 233 W means that almost all the heat of the card goes into the heatsink.

## Way of the heat

| Part | Hottest | Limit |
| :--- | ---: | ---: |
| Module top, 215 W, 45 °C air | 79.4&nbsp;°C | 80&nbsp;°C |
| Memory below the modules, hot fan kit | 78.9&nbsp;°C | 80&nbsp;°C |
| Memory above the modules | 75.5&nbsp;°C | 76&nbsp;°C |
| SSD, 42 °C air | 65.9&nbsp;°C | 70&nbsp;°C |
| SFP+ case | 67.5&nbsp;°C | 70&nbsp;°C |
| 5 V converter, chip | 92.3&nbsp;°C | 125&nbsp;°C |
| PCIe switch, chip | 96.1&nbsp;°C | 125&nbsp;°C |

- **Main chips.** Thermal compound of 0.12 mm (PTM7950) between each of the four chips and the heatsink. The model uses 0.048 °C/W for each contact, which also covers a surface that is not perfectly flat.
- **Memory (`D-39`).** Each module has four memory chips on each side, 32 in total. Raised copper blocks on the heatsink reach the inner ones. Raised aluminium blocks on the backplates pass through the windows of the boards and reach the outer ones. Every chip has its own thermal pad.
- **5 V converters.** The heat goes through filled vias into a copper area on the back of the board, and through a thermal pad into the backplate. The calculation needs this pad. It is not in the 3D model yet.
- **PCIe switch.** Own heatsink of 15 x 15 x 10 mm in a separate channel of the exhaust.
- **SSDs.** One heatsink for each drive, base 20 x 25 mm, seven fins of 5.5 mm. They pass through the wall of the intake duct.
- **SFP+.** The cage stands in the first slot, next to the warm exhaust duct. Its margin is only 2.5 °C.
- **Retimer of SFP+ port 1 (`D-47`).** 0.56 W, no heatsink. Nine vias bring its heat to the ground copper, and its case is about 20 °C above the air around it.

All values are model results `[MODEL][TO-VERIFY]`. The full list with all conditions is on the page [temperature and noise](simulations/thermal.md#other-parts).

## Heights

Heights are counted from the lower face of PCB-A, in mm.

| Layer | From | To |
| :--- | ---: | ---: |
| Lower backplate and film | -2.55 | -1.45 |
| PCB-A | 0.00 | 1.64 |
| Connector, `M0` and `M1` | 1.64 | 8.22 |
| Heatsink | 8.34 | 24.14 |
| `M2` and `M3`, connector | 24.26 | 30.84 |
| PCB-B | 30.84 | 32.48 |
| Upper backplate | 32.54 | 33.88 |

- **Above PCB-A the limit for two slots is 34.79 mm.** The margin is 0.91 mm, or 0.56 mm with normal tolerances. If every tolerance adds up in the worst direction, the card is 0.21 mm too high.
- **Below PCB-A the limit is 2.67 mm.** The margin is 0.12 mm.
- **One module** has 1.01 mm of connector, 1.60 mm of board and 3.97 mm of main chip, from the Axera 3D model `3106B`.
- **The gaps of 0.12 mm** at the heatsink are the thermal compound.
- **Two cards** stand 40.64 mm apart. Between the fans of the two cards 0.64 mm remain free.

## The parts

### Heatsink

<p><img src="assets/renders/heatsink-fins.webp" width="100%" alt="Fins of the heatsink with the upper plate hidden"></p>

- **Size.** 176 x 80 x 15.8 mm, copper C1100, nickel plated.
- **Plates.** Two vapour chambers of 1.20 mm.
- **Fins.** 44 fins, 0.15 mm thick and 13.4 mm high, with gaps of 1.71 mm. Fewer fins cool less, more fins slow the air too much. See the [choice of the heatsink](simulations/thermal.md#choice-of-the-heatsink).
- **Result of the model.** 0.134 °C/W and a pressure drop of 24.8 mmH₂O with 22 CFM through the fins.
- **Pockets.** 17.5 x 8.6 mm and 3.6 mm deep, one for each module, for its two tall inductors (6.95 mm in the 3D model). 0.59 mm stay free, with an insulating film of 0.15 mm inside.
- **Ground.** Four copper posts join the heatsink to the ground of both boards, so that it does not work as an antenna.

### Backplates

- **Lower plate.** Aluminium 6061-T6, 1.00 mm, with a polyimide film of 0.10 mm.
- **Upper plate.** Aluminium 6061-T6, 1.34 mm, with a film of 0.05 mm in the gap to the board. One corner is cut out for the 12 V plug.
- **Windows.** Both plates are open around the pins of the through-hole connectors, at least 1.5 mm from the pin centres, and below the sockets of the bridge. The upper plate also has windows and pockets over the taller capacitors. Cover all windows with polyimide film.
- **No film between module and board.** Both have a solder mask and stand about 1 mm apart.

### Duct

- **Intake.** From the two fans to the heatsink, with a rounded inlet and a wall in the middle against swirl. Plastic PA12 with glass fibre.
- **Seals.** EPDM foam along the heatsink and behind it. Small cut-outs leave room for parts of PCB-B. The model assumes that 12% of the air passes outside the fins.
- **Exhaust.** The roof rises to the full height of the second slot. A separate channel leads air over the heatsink of the PCIe switch. A foam frame closes the gap to the bracket, so that no warm air returns into the PC.

### Bracket

- **Face.** Two slots wide, 38.74 mm, steel of 0.86 mm, with two screw holes of 4.42 mm in the upper edge.
- **Grille (`D-35`).** 31 openings of 5.3 x 6.6 mm, 1,055 mm² of free area.
- **Other openings.** 29.9 x 10.4 mm for the SFP+ cage and 10.3 x 4.4 mm for USB-C.

## Fans and their control

Two fans of 40 x 40 x 28 mm stand behind the end of PCB-A. With them the card is about 344 mm long, measured from the bracket. **Check the free length of the PC case first.**

There are two kits with the same size and the same connector (`D-48`):

- **Quiet kit, the standard one:** two San Ace 40 `9GA0412P3J01`, for air up to 35 °C and up to 215 W.
- **Hot kit:** two Mechatronics `MR4028W12B1+6-RSR`, for 215 W at 45 °C or 233 W at 42 °C. It is louder.

In a server the fans of the case can push the air, at least 25 CFM. The firmware of today needs the signals of its own fans, so this use needs a change of the firmware.

**Fan speed in the firmware.** The controller calculates four values and uses the highest one. Between two points the speed rises in a straight line.

| Measured value | Slow | Full speed |
| :--- | :--- | :--- |
| Top of the hottest module | 26% at 45&nbsp;°C<br>50% at 60&nbsp;°C | 70&nbsp;°C |
| Exhaust air | 26% at 48&nbsp;°C | 58&nbsp;°C |
| Board | 26% at 60&nbsp;°C | 70&nbsp;°C |
| Power of the card | 45% at 140&nbsp;W<br>65% at 235&nbsp;W | 270&nbsp;W |

- **Lowest speed:** 35% with the quiet kit, 26% with the hot kit.
- **Change of speed:** 6% per second up and 2.5% down, so the noise has no jumps.
- **Too hot:** at 75 °C the modules are asked to do less, at 78 °C the card stops, at 82 °C it stops at once.
- **A fan stops:** both 12 V branches go off. See the [protection](mcu_pinout_a4.md#cooling-protection).

## Assembly

<p><img src="assets/renders/module-mounting.webp" width="100%" alt="Two modules above PCB-A with their press-on connector, standoffs and screws"></p>

Each module is held by five M2.5 x 6 screws in threaded standoffs that sit in the backplates (`D-36`). The connector is pressed, not soldered. Behind the connectors of PCB-A there are two aluminium bars that keep the board flat.

1. **Put the insulating films and the backplates** behind the boards. Check that no metal touches a pin.
2. **Put the thermal pads** on the raised blocks of the backplates.
3. **Screw the modules first:** 0.18 ±0.015 N·m, crosswise, with a calibrated torque driver. This value must be confirmed by Axera and TE (`AX-5`).
4. **Put pads and thermal compound** on the heatsink.
5. **Close the heatsink between the two boards** with screws on springs. The pressure on the main chips, about 0.24 MPa, must not load the connectors of the modules.
6. **Join heatsink and backplates to ground** at the gold rings of the boards, through the openings in the films.
7. **Add duct, fans, bracket, the 12 V harness and the bridge.**

The card weighs about 1.2 kg. Support its free end in a PC that stands upright.

Costs are in the [parts list](bom_carrier_a4.md#what-is-not-in-the-total): heatsink, backplates and ducts $125 to $240, pads, compound and films $24 to $46, all estimates.

## Weight and checks

| Part | Mass (g) |
| :--- | ---: |
| Heatsink with memory blocks | 509.1 |
| Lower backplate with memory blocks | 87.8 |
| Upper backplate with memory blocks | 76.5 |
| Fans and intake duct | 75.0 |
| Bracket and seals | 37.4 |
| Bridge with sockets | 36.0 |
| SSD heatsinks | 26.7 |
| Module screws and standoffs | 24.1 |
| Thermal pads and compound | 15.3 |
| Exhaust duct | 14.7 |
| 12 V harness between the boards | 5.7 |
| PCIe switch heatsink | 3.5 |
| Bare boards, modules, other parts | 331.8 |
| **Total** | **1243.6** |

**Clash check in SolidCraft 0.47.0:** 0 clashes inside the cooling assembly (402 bodies) and 0 between cooling parts, both boards and the bridge (2320 bodies). In revision 1.6 the detailed Axera model of each module was also checked against the card, with 0 clashes. This last check was not repeated.

**Connector of the module against the board:** the three pegs fit their holes with 0.06 to 0.12 mm of space. The model shows the spring contacts without pressure, so they reach 0.28 mm below the board surface. No copper lies within 0.25 mm of the 22 contacts that the module does not use.

**Files:**

- Cooling parts alone: [`toruscore_a4_cooling.sc`](../hardware/mechanical/toruscore_a4_cooling.sc), also as `.step` and `.json`
- Complete card with both boards: [`toruscore_a4_full_assembly.sc`](../hardware/mechanical/toruscore_a4_full_assembly.sc), also as `.step.gz` and `.json`
- Script that makes them: [`build_cooling_solidcraft.py`](../hardware/scripts/build_cooling_solidcraft.py)

```bash
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py --no-plots
python3 hardware/scripts/build_cooling_solidcraft.py --mode both
```

The last command needs SolidCraft and a STEP export of both boards (`kicad-cli pcb export step --subst-models`). Export one board at a time: the exports share one temporary file.

## Open points

1. **Height of the module (`AX-5`, `F-16`).** Axera must confirm the main chip (3.97 or 2.00 mm) and the inductors (6.95 or 4.84 mm) before the heatsink is made.
2. **Temperatures (`THM-1`).** A full 3D simulation of air and heat, or a measurement on the first card, before the tools are paid. Most important: memory, SSD and SFP+, which have the smallest margins.
3. **Flatness and torque.** Flatness of the main chips, torque of the module screws and real thickness of the pressed pads.
4. **Pads of the 5 V converters.** Add them to the 3D model.
5. **Support of the card.** Check how the PC case holds 1.2 kg.

## Older versions

| Revision | Heatsink | Result |
| :--- | :--- | :--- |
| 1.4, first (`D-22`) | 88 mm wide, 48 fins of 0.20 mm | 0.125&nbsp;°C/W<br>23.7&nbsp;mmH₂O |
| 1.4 (`D-24`) | 80 mm wide, 42 fins of 0.15 mm | 0.135&nbsp;°C/W<br>22.8&nbsp;mmH₂O |
| Now (`D-29`) | 80 mm wide, 44 fins of 0.15 mm, lower | 0.134&nbsp;°C/W<br>24.8&nbsp;mmH₂O |

The first versions were 17.8 mm high. The official 3D model of the module left only 15.8 mm. Older pages also showed lower temperatures, because the first model left out the loss of the grille, of the intake and of the SSD heatsinks.
