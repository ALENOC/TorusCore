<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Status

# Status of revision 1.8

**Fabrication is on hold (`G6 FAB HOLD`).** The design is complete: schematics, routed boards with real connectors, cooling, parts list and firmware. No card has been built. Some answers from the suppliers are still missing, and they can change the boards or the heatsink.

**On this page:**

- [Boards and their checks](#boards-and-their-checks)
- [Results](#results)
- [Open points before fabrication](#open-points-before-fabrication)
- What changed in [revision 1.8](#what-changed-in-revision-18) and in [revision 1.7](#what-changed-in-revision-17)
- [Repeat the checks](#repeat-the-checks) and [rules for changes](#rules-for-changes)

## Boards and their checks

Number of errors. DRC compares the layout with the project rules, "open" counts the connections without copper, ERC checks the schematic.

| Board | DRC | Open | ERC |
| :--- | ---: | ---: | ---: |
| PCB-A | 0 | 0 | 0 |
| PCB-B | 0 | 0 | 0 |
| Bridge A4 | 0 | 0 | 0 |
| Bridge A8, proposal | 0 | 0 | 0 |

Checked with KiCad 10.0.9, all severities, zones filled again, with the project rules of every board, on 2027-01-01. PCB-A has 498 parts and places, PCB-B has 211. The `lib_footprint_mismatch` test is switched off on purpose, because the silkscreen of small parts was moved to the fabrication layer. A separate comparison shows all pads equal to the library.

These values identify the board files that were checked:

| Board file | SHA-256, start |
| :--- | :--- |
| PCB-A | `04cbfbca79d4dfa5` |
| PCB-B | `bd88d2873186c86c` |
| Bridge A4 | `c754aac0fe4e1722` |
| Bridge A8 | `6bf7d5a3f44e6e5b` |

> [!IMPORTANT]
> The results published before 2026-12-31 also said 0 errors, but **two project rules did not work** (distance of the SFP+ pairs, silkscreen). With the corrected rule the older PCB-A had three errors. The table above is made with the corrected rules on the corrected boards.

## Results

All values are calculations, `[MODEL][TO-VERIFY]`. Details and data are in [simulations](simulations/README.md).

| Check | Result | Limit |
| :--- | ---: | ---: |
| Smallest eye of the 32 lanes at 32 GT/s | 56.7&nbsp;mV<br>0.53&nbsp;UI | at least 15&nbsp;mV<br>0.30&nbsp;UI |
| Loss at 32 GT/s between the boards of one card, nominal | 26.2 dB | 28 dB |
| The same, worst-case board material | 29.0 dB, 4 of 16 lanes over | 28 dB |
| Loss at 32 GT/s on one board, worst-case material | 25.7 dB | 28 dB |
| Loss at 8 GT/s between the boards, worst-case material | 16.3 dB | 22 dB |
| Proposed ring of two cards, nominal and worst case | 29.5 dB and 33.0 dB | 28 dB |
| SFP+ paths at 10 Gb/s, largest loss from 0.05 to 5.16 GHz | 7.0 dB | 8.2 dB |
| Largest voltage drop | 2.37%, `+3V3_A` | 5% |
| Change of the 5 V supply for a step of 10 A, old capacitors, with the copper of the boards | 49.6 mV | 50 mV |
| Vias over their estimated current | 0 | 0 |
| Main chips, 215 W, air of 35 °C, quiet fan kit | 77.8 °C | 80 °C |
| Main chips, 233 W, air of 42 °C, hot fan kit | 78.2 °C | 80 °C |
| Noise while a model answers, 120 W, air of 30 °C | 44.0 dBA | 38 dBA |

- **Eye:** the room that the receiver has to tell a 1 from a 0. The limit is the one of PCIe 5.0, because Axera does not publish one. See the [eye diagrams](simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).
- **Nominal and worst case:** a typical lot of the standard board material, and a lot of the same material with 20% more loss ([exact meaning](simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

**No external review has been done.** The review of 2026-12-31 was made inside the project, with its own scripts, KiCad and the data sheets. Reviews from other engineers are welcome as issues.

**Not checked yet:** a 3D field solution of a complete 32 GT/s or SFP+ path, eyes with the real receiver of the chips, a test case for every single project rule, crosstalk inside the bridges, behaviour with a half inserted 12 V plug. There are no Gerber, drill, paste or placement files yet.

## Open points before fabrication

### Answers from suppliers

The questions are on the [supplier page](gate0_vendor_checklist.md).

1. **32 GT/s sign-off (`F-14`, `AX-4`).** In the model all 32 lanes pass with the limits of PCIe 5.0, also with 8 dB more loss than calculated. The loss target of 28 dB is met with a low-loss bridge (0.050 dB/mm) and carriers of at most 0.090 dB/mm, with a margin of 1.1 dB (`D-46`). Still needed: the loss inside the module, vendor models (IBIS-AMI), 3D models of the sockets, and a laminate that the board maker confirms with a coupon. A8 remains a proposal, pending Axera approval.
2. **Clock outputs of the PCIe switch (`F-24`).** The public data sheet does not say if they need 49.9 Ω resistors to ground. **Ask Diodes before fabrication:** if yes, resistors must be added.
3. **Height of the main chip (`F-16`, `AX-5`).** The public sources of Axera give 2.00, 2.44 and 3.97 mm. The [heatsink](heatsink.md) follows the newest 3D model, 2.44 mm. Confirm it or measure a real module before ordering the heatsink. The boards are not affected.
4. **Carrier windows (`AX-5`).** The Axera drawing asks to keep the board intact under the memory chips. This design has windows there, because the raised blocks of the backplates pass through them. Axera must confirm this.
5. **Module fixing (`AX-5`).** Torque, standoff height and support behind the connector need the confirmation of Axera and TE.
6. **Two signals inside the module (`F-27`, `AX-6`).** The voltage level of the SSD and SFP+ receive input, and a pull-up on the UART input.
7. **Bridge socket (`TE-1`, `FAB-1`).** The socket TE `2327679-1` is specified for a card edge of 1.57 mm. Board thickness, recess tolerance, the bevel inside the recess and hard gold on the contacts must be agreed with the board maker. The bridge must never be plugged or removed under power.
8. **Notch of the 12V-2x6 connector (`FAB-1`).** The connector sits in a notch of the board edge. Molex allows 0.05 to 0.08 mm of tolerance on it and asks for a board of 1.57 mm. The board maker must confirm this.
9. **Stack and impedance (`FAB-1`, `FAB-2`).** Require the loss limits of `D-46`, impedance control and a test coupon. Compare the delivered cost of qualified lots. The [supplier page](gate0_vendor_checklist.md#3-board-maker) lists the points that the board maker must confirm in writing.

### To measure on the first boards

10. **Bulk capacitors.** Five cheaper capacitors for each module replace four expensive ones (`D-62`). The [calculation](simulations/power-integrity.md#load-steps-on-the-5-v-supply) leaves a margin of only 0.4 mV with old parts. Measure the load step.
11. **5 V supply of the modules (`F-25`, `AX-6`).** A step of 10 A stays under 50 mV for the whole life of the capacitors. A step of 15 A can reach 73 mV, and the impedance is over its limit near 3 MHz. Axera must give the allowed range. See [load steps](simulations/power-integrity.md#load-steps-on-the-5-v-supply).
12. **5 V converters (`F-23`).** Their output capacitors are above the size that TI allows without a measurement. Measure the phase margin of all four with the modules fitted: at least 50 degrees.
13. **Temperature (`THM-1`).** Two fan kits (`D-48`). The quiet kit is for air up to 35 °C and 215 W. The hot kit allows 233 W at 42 °C and 200 W at 45 °C. The margins are small: in the [stress case](simulations/thermal.md#lowest-fan-speed) of the model the chips reach 82.0 °C at 233 W and 42 °C. Measure a sample of the [heatsink](heatsink.md) first: heat pipes, compound, flatness, springs.
14. **Fan curve and limits in the firmware (`D-71`).** They are set for bare chips, but only with the heat model. Compare the temperature of the modules and both sensors on PCB-A with measured values, then correct the [limits](thermal_cooling_design_a4.md#temperature-limits-in-the-firmware).
15. **SFP+ ports (`F-17`, `F-35`).** All paths are under the limit in the model. Test the lock and the error rate of port 1, an SSD on `M1` with traffic on port 1, and the noise at the supply pin of the retimer. The cage is warm: take optical modules for 85 °C and measure their temperature.
16. **Fault tests (`F-18`, `F-20`).** The cooling interlock and the 12 V surge are checked by circuit and by model only. The [firmware](../firmware/README.md) of the controller is written and passes its tests on a PC and in an emulator (`D-66`), but it has never run on a card. The I2C target mode of the module software is not verified yet (`F-32`).

### Parts to buy early

17. **PCIe switch.** One source, 40 weeks for new stock. The other parts were in stock on 2026-12-31. See the [parts page](bom_carrier_a4.md#parts-to-check-before-an-order).

### Deviations that were accepted

18. **Ground vias and bottom layer of the 32 GT/s lanes (`F-21`).** 48 of 208 lane vias on PCB-A and 42 of 208 on PCB-B are farther than 0.80 mm from a ground via, at most 1.71 mm. A [3D simulation](simulations/signal-integrity.md#ground-vias-next-to-the-lane-vias) shows less than 0.1 dB of difference (`D-50`). Some lanes run for more than 5 mm on the bottom layer, up to 14.8 mm on `AX_M1_M0_L2`.
19. **Small deviations.** Two unused I2C balls of the PCIe switch (`P3`, `P4`) stay open and its clock input goes to ground without resistors (`D-54`). Four supply pins of the clock buffer on PCB-B have their capacitor 3.2 to 4 mm away, the goal is 3 mm. The boot vias of three 5 V converters are close to a 32 GT/s lane on layer 6: 0.43 mm (`M2`), 0.47 mm (`M3`) and 0.60 mm (`M0`), the goal is 0.76 mm. The 100 MHz pair of the oscillator is not length matched.

## What changed in revision 1.8

Revision 1.8 has all changes made after 2026-12-30. Some files published after that day still say 1.7, although their boards are already different. **Only files marked 1.8 are up to date** (`D-69`). Name and revision are now printed on every board, also on PCB-A and PCB-B.

The [decision log](../DESIGN_SPEC.md#6-decision-log) has the details of every number `D-xx`.

<details>
<summary><b>Fan curve and temperature limits for bare chips (D-71, 2027-01-01)</b></summary>

The [firmware](../firmware/README.md) had limits from the older heat model. With them the simulated card runs its fans at nearly full speed and stops at 200 W in air of 35 °C, because both sensors on PCB-A stand on a warm place of the board (`F-35`).

- **Limits.** Less load at 80 °C on a main chip or memory, before 75 °C. Stop at 83 °C, before 78 °C. The [cooling page](thermal_cooling_design_a4.md#temperature-limits-in-the-firmware) has all values.
- **Fans.** 55% and 44.0 dBA while a model answers, 6 dB over the target. The main chips alone need 48%, but SSDs and PCIe switch need more air.
- **Error corrected.** At some exact values of the power, for example 140 W, the older fan curve asked for full speed.
- **Tests.** The simulated card of the firmware tests uses the new heat model. 94 cases pass.

</details>

<details>
<summary><b>New heatsink (D-70, 2027-01-01)</b></summary>

The main chips of the modules have no lid (`F-34`). The older heatsink was calculated for a contact of 35 x 35 mm, but the bare chip has only 12.8 x 10.0 mm. The new [heatsink](heatsink.md) is made for it, and a low-cost maker can build it. The boards did not change.

- **Parts.** Flat heat pipes, sheet copper and stacked aluminium fins in place of two vapour chambers and 44 very thin copper fins.
- **Raised copper** for the main chips and for the memory, milled to one height.
- **For the maker.** A drawing of two sheets and a STEP file. It is not released: the height of the chip is open (`F-16`).
- **Result.** The temperatures of older pages were too low. With correct values the chips stay below 80 °C up to 215 W with the quiet fans and up to 233 W with the hot fans. The fans are louder than the target while a model answers (`D-71`).

</details>

<details>
<summary><b>Vias of neighbouring lanes (D-68, 2027-01-01)</b></summary>

A 3D simulation showed that some vias of 32 GT/s lanes with opposite direction disturbed each other too much (`F-33`). On both carriers these vias and a few tracks beside them were moved.

- **Result.** The strongest disturbance in the calculated places fell from -23.8 to -29.7 dB. The smallest eye of the 32 lanes grew from 43.8 to 56.7 mV. With worst-case material 4 of 16 lanes are over 28 dB, before 5.
- **No part was moved, added or replaced,** so the cost of the card is the same.
- **Redrivers were considered and are not needed.** See [the reasons](simulations/signal-integrity.md#are-redrivers-needed).

</details>

<details>
<summary><b>Shorter fast lanes of M2 (D-67, 2027-01-01)</b></summary>

The eight 32 GT/s lanes between `M2` and the bridge were routed again on PCB-B.

- **Shorter way, fewer vias.** The lanes have up to 17 mm less copper. Every wire has 6 vias, counted on both boards, before 6 to 12. The loss is 0.5 to 2.3 dB lower.
- **Coupling capacitors.** The eight capacitors `C_M2_P2T0` to `C_M2_P2T3` moved from the module to the bridge contacts. No part was added or replaced.
- **Result.** With worst-case material 5 of 16 lanes were over 28 dB, before 8. With the chosen materials the margin grew from 0.76 to 1.1 dB.

</details>

<details>
<summary><b>Parts and firmware (D-62 to D-66, 2026-12-31)</b></summary>

- **All footprints were compared with the drawings of the makers.** Both 12 V connectors had wrong contacts and were replaced. The pads of the 1.8 V regulator were corrected.
- **Parts that could not be bought** have a replacement in stock: oscillator, SFP+ cage and bulk capacitors. The parts of one card now cost $396 in place of $499.
- **The firmware of the controller is written.** See the [firmware page](../firmware/README.md).

</details>

<details>
<summary><b>Second review (D-51 to D-61, 2026-12-31)</b></summary>

The retimer of SFP+ port 1 was checked first, then both carriers and both bridges were reviewed again by area: circuit, power, fast signals, clocks, manufacturing, mechanics, parts and documents. The review found no new critical error, but 12 serious ones. All 38 corrections are done.

- **Retimer (`D-51`).** The circuit was correct. The copper to the cage was not: 13 vias on each wire made a dip of 13.8 dB at 4.6 GHz. All SFP+ pairs were routed again and are now under the limit in the whole band. A 10 µF capacitor was added at its supply pin. See [the retimer page](sfp1_retimer.md).
- **Clocks (`D-52`).** The clock input on PCB-B and the PCIe clocks of `M2` and `M3` had no defined voltage level. Both are corrected.
- **Empty controller (`D-53`).** A new controller without firmware could turn on both 12 V branches. The two enable signals moved to pins that its boot loader does not use.
- **PCIe switch (`D-54`).** One setting pin was open and its 3.3 V supply could stay off with a low input voltage.
- **Footprints and edge contacts (`D-55`).** The land pattern of the `SY8388A` was wrong. The solder mask covered part of the edge contacts, and inner copper reached into their bevel.
- **Rules (`D-56`).** Two rules never worked, see above. Vias in pads are now marked as filled on all boards.
- **Fast lanes (`D-57`).** 15 runs of 32 GT/s lanes with opposite direction were too close to each other. They are now at least 0.30 mm apart.
- **Power (`D-58`, `D-59`).** Missing capacitors at the eFuses, converters, SSD sockets and clock buffers. A trip of one branch can no longer block the I2C bus.
- **Parts list (`D-60`).** The older list named wrong parts and had a too low total. The list is now made from the board files.
- **Cost (`D-61`).** The owner accepted $499.33 for one card, for the parts that correct function needs. On the same day `D-62` to `D-65` replaced the expensive parts, so one card now costs $396.37.

</details>

## What changed in revision 1.7

<details>
<summary><b>First review (D-41 to D-50, 2026-12-30)</b></summary>

This review found errors that the rule checks of KiCad cannot see. They are corrected on both boards:

- **Three TI footprints** did not match the package drawings: `TPS548B28` (RWW0021A), `TMUXHS4212` (RKS0020A) and `TPS259850` (RQP0026A). They were rebuilt from the drawings and the copper around them was routed again.
- **USB-C recovery port.** The data lines stopped at the protection chip. They now pass through it to the filter.
- **UART0 of the modules** was wired to the I2C contacts. It now uses `J24` and `N4` on all four modules.
- **I2C0 of the modules** (`K26`, `K27`) has pull-ups to `VDDIO_G3`. One `PCA9543APW` on each board connects it to the controller, one channel for each module (`D-43`).
- **Ground vias** were added at the 5 V converters. Some return vias next to fast signals moved.
- **Cooling interlock in hardware (`D-42`).** Without the fan supply, branch B stays off. The exhaust sensor turns off branch A when it is too hot. A stalled fan or a blocked grille needs the controller. See the [fault review](simulations/power-integrity.md#loss-of-cooling).
- **12 V transients (`D-44`, `D-49`).** With the new clamp the input stays at 17.3 V at most when an eFuse opens at 84 A. The converters of the branch that stays on see 15.1 V at most, their limit is 16 V.
- **Boot straps (`D-45`).** The optional resistors are removed from the specification. The modules start with their own default settings.

</details>

<details>
<summary><b>Bridges, bracket, modules and cooling (D-34 to D-40, 2026-12-30)</b></summary>

- **Bridges instead of cables (`D-34`).** The connections between the boards run through a rigid 10-layer board on the top edge. It pushes onto gold contacts in six recesses of the board edge. One version for one card. A second one, for a ring of two cards, is a proposal, pending Axera approval (`D-38`). See [bridges.md](bridges.md).
- **Ventilated bracket (`D-35`).** The bracket has a grille with 31 openings and 1,055 mm² of free area. The flow and the temperatures were computed again.
- **Fixing of the modules (`D-36`).** Five M2.5 screws and threaded standoffs for each module, support bars behind the two connectors of PCB-A.
- **12 V between the boards (`D-37`).** Both headers face the top edge, so the short harness stays out of the air duct.
- **Fast vias.** Vias between layers 6 and 8 left an open piece of 1.4 mm that disturbed the 32 GT/s signals. The lanes were routed again. Every via of these lanes now starts on layer 1.
- **Module contacts from the Axera drawing (`D-40`).** Contacts, holes and the four through slots of every module place follow the drawing `A256S_3106B_TOP_DDR_R4`. Both boards were routed again around them.
- **Pads, thermal compound and insulation (`D-39`).** Raised blocks on the backplates and on the heatsink reach every memory chip through a thermal pad. The main chips use thermal compound. A thin film insulates both backplates from the boards, and every SSD has its own small heatsink.
- **Black boards.** Solder mask black, text white.

</details>

## Repeat the checks

From the main folder. The layout check of PCB-A takes about 6 minutes.

```bash
for f in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity --format json -o /tmp/drc_$f.json hardware/$f/$f.kicad_pcb
  kicad-cli sch erc --severity-all --format json -o /tmp/erc_$f.json hardware/$f/$f.kicad_sch
done
python3 docs/calc/check_bridge17.py
python3 docs/calc/check_a4.py
python3 docs/calc/lane_coupling.py --boards
python3 docs/calc/eye_pcie5.py
python3 hardware/scripts/build_bom.py --check
python3 docs/calc/check_docs.py
```

## Rules for changes

- Fabrication stays on hold. Do not order parts or boards from these files.
- The KiCad files are the source of truth for parts and positions. Do not run `build_pcbs.py` or a router on the project files: they discard the routed layout, and the generators cannot make it again. `build_cooling_solidcraft.py` is safe to run.
- After a change of parts, run `hardware/scripts/build_bom.py`: it makes the parts list from the boards.
- After any change, run `docs/calc/check_docs.py`: it compares the numbers on the pages with the boards and with the data files.
- After a change of copper, parts or pins, give the whole project a new revision number (`D-69`), also in the text printed on the four boards. `check_docs.py` finds places that still have the old one.
- For a layout change, work on a copy, refill the zones, repeat the DRC and confirm that each `SW_*` pour is still one island.
- Every via on a 32 GT/s lane must reach layer 1. `docs/calc/check_a4.py` measures the lanes on the real boards.
- Lanes of opposite direction keep 0.30 mm. `docs/calc/lane_coupling.py --boards` tests this. Keep their vias apart too: `docs/calc/eye_pcie5.py` shows the effect on every lane.
- A new project rule needs a test case that must fail.
- The controller stays `STM32G030C8T6`.
- Fans: two channels of 25 kHz PWM, full speed when the controller resets, tachometer inputs that survive a short to 12 V, and a fan supply protection that does not trip the main eFuse. `U_EFUSE_FAN` is `TCKE812NA` and `U_TEMP_EXH` is `LM75BD`.
- A new laminate needs a price comparison first.
- The contacts of both carriers and the holes of the bridge must stay aligned. `check_bridge17.py` tests this. The five mounting holes of each module must stay within 0.1 mm of the Axera model.

## Next steps

1. Close the open points with Axera and Diodes, then with TE and the board maker (`FAB-1`, `FAB-2`).
2. The A8 bridge stays a proposal, pending Axera approval. Decide on its material only after that.
3. Buy the PCIe switch early: it has one source.
