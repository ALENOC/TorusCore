<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Cooling design

# Cooling design

How the card moves 234 W of heat out of the PC: the parts, their heights, their materials and the order of assembly. The heatsink has [its own page](heatsink.md) with the drawing for the maker. Calculated temperatures and noise are on the page [temperature and noise](simulations/thermal.md), the air on the page [airflow](simulations/airflow.md).

> [!WARNING]
> **Nothing has been built or measured yet.** Also the height of the main chip is not certain: the public sources of Axera give 2.00, 2.44 and 3.97 mm (`F-16`). The heatsink follows the newest 3D model, 2.44 mm.

**On this page:** [how it works](#how-it-works) · [heat](#how-much-heat) · [way of the heat](#way-of-the-heat) · [heights](#heights) · [parts](#the-parts) · [fans](#fans-and-their-control) · [assembly](#assembly) · [weight and checks](#weight-and-checks) · [open points](#open-points) · [older versions](#older-versions)

## How it works

<p><img src="assets/renders/card-exploded.webp" width="100%" alt="Exploded view of the card: backplate, PCB-B, heatsink with duct and fans, PCB-A, backplate"></p>

1. **Two fans** at the end of the card push cool air into a closed duct.
2. **The fresh air first cools the four SSDs,** which have their own small heatsinks in the duct.
3. **One copper [heatsink](heatsink.md)** between the two boards touches all four modules, two from below and two from above.
4. **The warm air** passes the PCIe switch and leaves the PC through the grille of the bracket.

One shared heatsink uses the whole air for all modules. Flat heat pipes, closed copper tubes with a little water inside, spread the heat along the card. So the modules that get the warmer air are only 2.8 °C hotter than the others.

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
| Main chip, quiet kit, 215 W, 35 °C air | 77.8&nbsp;°C | 80&nbsp;°C |
| Main chip, hot kit, 233 W, 42 °C air | 78.2&nbsp;°C | 80&nbsp;°C |
| Memory on the backplates, hot kit | 78.8&nbsp;°C | 80&nbsp;°C |
| Memory on the heatsink, hot kit | 72.9&nbsp;°C | 80&nbsp;°C |
| SSD, 45 °C air | 67.1&nbsp;°C | 70&nbsp;°C |
| SFP+ modules, 1.5 W each, 45 °C air | 82.4&nbsp;°C | 85&nbsp;°C |
| 5 V converter, chip | 92.3&nbsp;°C | 125&nbsp;°C |
| PCIe switch, chip | 96.9&nbsp;°C | 125&nbsp;°C |

- **Main chips.** They have no lid: the cooler touches the bare silicon, 12.8 x 10.0 mm. A thin layer of compound (PTM7950, 0.05 mm) and a raised copper block of 24 x 24 mm take the heat to the heat pipes.
- **Memory (`D-39`, `D-70`).** Each module has four memory chips on each face, 32 in total. Raised copper bars on the heatsink reach the inner ones. Raised aluminium blocks on the backplates pass through the windows of the boards and reach the outer ones. Every chip has its own thermal pad. Copper in place of aluminium on the backplates would change less than 0.1 °C.
- **5 V converters.** The heat goes through filled vias into a copper area on the back of the board, and through a thermal pad into the backplate. The calculation needs this pad. It is not in the 3D model yet.
- **PCIe switch.** Own heatsink of 15 x 15 x 10 mm in a separate channel of the exhaust.
- **SSDs.** One heatsink for each drive, base 20 x 25 mm, seven fins of 5.5 mm. They pass through the wall of the intake duct.
- **SFP+ (`F-35`).** The cage stands next to the warm exhaust duct, and hardly any air moves there. **Use optical modules for 85 °C** until their temperature is measured. In the model the usual ones for 70 °C are enough only with at most 1.0 W each and room air of 30 °C.
- **Retimer of SFP+ port 1 (`D-47`).** 0.56 W, no heatsink. Nine vias bring its heat to the ground copper, and its case is about 20 °C above the air around it.

All values are model results `[MODEL][TO-VERIFY]`. The full list with all conditions is on the page [temperature and noise](simulations/thermal.md#other-parts).

## Heights

Heights are counted from the lower face of PCB-A, in mm.

| Layer | From | To |
| :--- | ---: | ---: |
| Lower backplate and film | -2.55 | -1.45 |
| PCB-A | 0.00 | 1.64 |
| Connector, `M0` and `M1` | 1.64 | 6.69 |
| Heatsink, raised areas | 6.74 | 7.74 |
| Heatsink, plates and fins | 7.74 | 24.74 |
| Heatsink, raised areas | 24.74 | 25.74 |
| `M2` and `M3`, connector | 25.79 | 30.84 |
| PCB-B | 30.84 | 32.48 |
| Upper backplate | 32.54 | 33.88 |

- **Above PCB-A the limit for two slots is 34.79 mm.** The margin is 0.91 mm, or 0.60 mm with normal tolerances. If every tolerance adds up in the worst direction, the card is 0.06 mm too high.
- **Below PCB-A the limit is 2.67 mm.** The margin is 0.12 mm.
- **One module** has 1.01 mm of connector, 1.60 mm of board and 2.44 mm of main chip. The chip height is from the [newest 3D model](https://huggingface.co/AXERA-TECH/A256S-Community-Hub/tree/main/hardware) of Axera (2026-12-24).
- **The gaps of 0.05 mm** at the heatsink are the thermal compound.
- **Two cards** stand 40.64 mm apart. Between the fans of the two cards 0.64 mm remain free.

## The parts

### Heatsink

<p><img src="assets/renders/heatsink-fins.webp" width="100%" alt="Fins of the heatsink with the upper plate hidden"></p>

The [heatsink page](heatsink.md) has all parts, the drawing and the instructions for the maker. In short:

- **Size.** 176 x 80 x 17.0 mm, and 19.00 mm between the raised areas of both sides.
- **Plates.** Each one has four flat heat pipes with a copper strip on both sides, 2.0 mm thick.
- **Raised copper.** Four blocks for the main chips, eight bars for the memory.
- **Fins.** 54 aluminium fins, 0.20 mm thick, with gaps of 1.31 mm. See the [choice of the heatsink](simulations/thermal.md#choice-of-the-heatsink).
- **Result of the model.** 0.106 °C/W from the plates to the air and a pressure drop of 44.1 mmH₂O with 22 CFM through the fins.
- **Openings with covers.** One for each module, 4.1 mm deep, for its two tall inductors (6.95 mm in the 3D model). 0.49 mm stay free, with an insulating film of 0.15 mm inside.
- **Ground.** Four copper tubes join the heatsink to the ground of both boards, so that it does not work as an antenna.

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
- **Hot kit:** two Mechatronics `MR4028W12B1+6-RSR`, for 233 W at 42 °C or 200 W at 45 °C. It is louder.

In a server the fans of the case can push the air, at least 25 CFM. The firmware of today needs the signals of its own fans, so this use needs a change of the firmware.

### Fan speed in the firmware

The controller calculates four speeds and uses the highest one (`D-71`). Between two points the speed rises in a straight line.

| Value | Slower | Full speed |
| :--- | :--- | :--- |
| Hottest main chip or mem&shy;ory | 26%&nbsp;at&nbsp;60&nbsp;°C<br>45%&nbsp;at&nbsp;72&nbsp;°C | 78.5&nbsp;°C |
| Ex&shy;haust sensor | 26%&nbsp;at&nbsp;70&nbsp;°C | 80&nbsp;°C |
| Board sensor | 26%&nbsp;at&nbsp;72&nbsp;°C | 82&nbsp;°C |
| Power of the card, without the fans | 26%&nbsp;at&nbsp;60&nbsp;W<br>55%&nbsp;at&nbsp;140&nbsp;W<br>65%&nbsp;at&nbsp;230&nbsp;W<br>82%&nbsp;at&nbsp;246&nbsp;W | 260&nbsp;W |

- **Lowest speed:** 35% with the quiet kit, 26% with the hot kit.
- **Change of speed:** 6% per second up and 2.5% down, so the noise has no jumps.
- **While a model answers** the card takes about 145 W and the fans run at 55%, 44.0 dBA. The main chips alone need less, but SSDs and PCIe switch need this air ([values](simulations/thermal.md#other-parts)).

### Temperature limits in the firmware

| Value | Less load | Card stops |
| :--- | :--- | :--- |
| Hottest main chip or memory | 80&nbsp;°C | 83&nbsp;°C<br>86&nbsp;°C: at once |
| Exhaust sensor | 84&nbsp;°C | 87&nbsp;°C<br>90&nbsp;°C: by hardware |
| Board sensor | none | 90&nbsp;°C |

- **Less load:** the controller asks the software on the modules to work less. It does not switch anything off.
- **The card stops:** both 12 V branches go off and stay off. The cause is stored. The same happens when a fan stops, see the [protection](mcu_pinout_a4.md#cooling-protection).
- **Why 80 and 83 °C.** 80 °C on the chip is the limit of this project for continuous load. At 83 °C on the chip the copper block has about 80 °C, the limit in the Axera specification.
- **Why the sensors have higher limits.** Both stand on the warm board under the exhaust duct. In the model they show up to 77 and 79 °C in allowed conditions, although the exhaust air has only about 60 °C.

> [!NOTE]
> **All these values come from the heat model.** Compare the sensors with measured temperatures on the first boards, then correct the values in [board.h](../firmware/src/board.h).

## Assembly

<p><img src="assets/renders/module-mounting.webp" width="100%" alt="Two modules above PCB-A with their press-on connector, standoffs and screws"></p>

Each module is held by five M2.5 x 6 screws in threaded standoffs that sit in the backplates (`D-36`). The connector is pressed, not soldered. Behind the connectors of PCB-A there are two aluminium bars that keep the board flat.

1. **Put the insulating films and the backplates** behind the boards. Check that no metal touches a pin.
2. **Put the thermal pads** on the raised blocks of the backplates.
3. **Screw the modules first:** 0.18 ±0.015 N·m, crosswise, with a calibrated torque driver. This value must be confirmed by Axera and TE (`AX-5`).
4. **Put the soft pads on the copper bars** of the heatsink and the compound on its four chip blocks.
5. **Close the heatsink between the two boards** with screws on springs. Each main chip gets 26 N (0.20 MPa), each side 93 N in total. Close it slowly and evenly: a bare chip can break. The force must not load the connectors of the modules.
6. **Join heatsink and backplates to ground** at the gold rings of the boards, through the openings in the films.
7. **Add duct, fans, bracket, the 12 V harness and the bridge.**

The card weighs about 1.3 kg. Support its free end in a PC that stands upright.

Costs are in the [parts list](bom_carrier_a4.md#what-is-not-in-the-total). The heatsink has no price yet.

## Weight and checks

| Part | Mass (g) |
| :--- | ---: |
| Heatsink with solder | 567.0 |
| Lower backplate with memory blocks | 87.8 |
| Upper backplate with memory blocks | 76.5 |
| Fans and intake duct | 75.0 |
| Bracket and seals | 38.3 |
| Bridge with sockets | 36.0 |
| SSD heatsinks | 26.7 |
| Module screws and standoffs | 24.1 |
| Thermal pads and compound | 18.7 |
| Exhaust duct | 14.7 |
| 12 V harness between the boards | 5.7 |
| PCIe switch heatsink | 3.5 |
| Bare boards, modules, other parts | 312.9 |
| **Total** | **1286.9** |

**Clash check in SolidCraft 0.47.0:** 0 clashes inside the cooling assembly (476 bodies) and 0 between cooling parts, both boards and the bridge (2382 bodies). The modules are simple bodies in this check. So all 1,151 parts of the newest Axera model were also compared with the heatsink, each one as a simple box: apart from the main chip and its frame, none is closer than 0.64 mm.

**Connector of the module against the board:** the three pegs fit their holes with 0.06 to 0.12 mm of space. The model shows the spring contacts without pressure, so they reach 0.28 mm below the board surface. No copper lies within 0.25 mm of the 22 contacts that the module does not use.

**Files:**

- Heatsink alone: [drawing](../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf), [`toruscore_a4_heatsink.step`](../hardware/mechanical/toruscore_a4_heatsink.step), also as `.sc` and `.json`
- Cooling parts alone: [`toruscore_a4_cooling.sc`](../hardware/mechanical/toruscore_a4_cooling.sc), also as `.step` and `.json`
- Complete card with both boards: [`toruscore_a4_full_assembly.sc`](../hardware/mechanical/toruscore_a4_full_assembly.sc), also as `.step.gz` and `.json`
- Scripts that make them: [`build_heatsink_solidcraft.py`](../hardware/scripts/build_heatsink_solidcraft.py) and [`build_cooling_solidcraft.py`](../hardware/scripts/build_cooling_solidcraft.py)

```bash
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py
python3 docs/calc/heatsink_a4.py
python3 hardware/scripts/build_heatsink_solidcraft.py
python3 hardware/scripts/build_cooling_solidcraft.py --mode both
```

The last two commands need SolidCraft, the last one also a STEP export of both boards (`kicad-cli pcb export step --subst-models`). Export one board at a time: the exports share one temporary file.

## Open points

1. **Height of the module (`AX-5`, `F-16`).** Axera must confirm the main chip (2.44, 2.00 or 3.97 mm) and the inductors (6.95 or 4.84 mm), or a real module must be measured, before the heatsink gets its last milling.
2. **Temperatures (`THM-1`).** A full 3D simulation of air and heat, or a measurement on the first card. Most important: main chips, memory and SSD, which have the smallest margins, and the warm front of PCB-A with SFP+ and PCIe switch (`F-35`).
3. **Springs, flatness and torque.** Type and place of the springs of the heatsink, flatness of the main chips, torque of the module screws and real thickness of the pressed pads.
4. **Pads of the 5 V converters.** Add them to the 3D model.
5. **Support of the card.** Check how the PC case holds 1.3 kg.
6. **Limits in the firmware (`D-71`).** They come from the model. Compare them with measured temperatures.

## Older versions

- **First heatsink of revision 1.4 (`D-22`).** 88 mm wide, 48 fins of 0.20 mm: 0.125 °C/W and 23.7 mmH₂O.
- **Second one of revision 1.4 (`D-24`).** 80 mm wide, 42 fins of 0.15 mm: 0.135 °C/W and 22.8 mmH₂O.
- **Third one (`D-29`).** 80 mm wide, 44 copper fins of 0.15 mm between two vapour chambers: 0.134 °C/W and 24.8 mmH₂O.
- **Now (`D-70`).** Flat heat pipes, raised copper for chips and memory, 54 aluminium fins: 0.106 °C/W and 44.1 mmH₂O.

**Why older pages show lower temperatures.** The first model left out the loss of the grille, of the intake and of the SSD heatsinks. And all versions before `D-70` counted with a chip surface of 35 x 35 mm. That is the size of the package. The bare chip itself has only 12.8 x 10.0 mm, so its heat is much more concentrated.
