<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Status

# Status of revision 1.7

**Fabrication is on hold (`G6 FAB HOLD`).** All boards are routed with real connectors. Do not regenerate the placement, rebuild the boards from the generators or run a router on the project files: the generators do not reproduce this layout.

| Board | DRC | Missing connections | ERC | SHA-256 of the PCB file |
| :--- | ---: | ---: | ---: | :--- |
| `TorusCore_A4_Base` | 0 | 0 | 0 | `bd7d098b6525a017...` |
| `TorusCore_A4_Mezz` | 0 | 0 | 0 | `34b9403e5c282b59...` |
| `TorusBridge_A4` | 0 | 0 | 0 | `3e99eb7f27c61fc6...` |
| `TorusBridge_A8` (proposal) | 0 | 0 | 0 | `d4c912bb03a8840a...` |

Checked with KiCad 10.0.9, all severities, zones filled again, with the project rules of every board: PCB-B on 2027-01-01, the other boards on 2026-12-31. PCB-A has 498 parts and places, PCB-B has 211. The `lib_footprint_mismatch` test is switched off on purpose, because the silkscreen of small parts was moved to the fabrication layer. A separate comparison shows all pads equal to the library.

> [!IMPORTANT]
> The results published before 2026-12-31 also said 0 errors, but **two project rules did not work** (distance of the SFP+ pairs, silkscreen). With the corrected rule the older PCB-A had three errors. The table above is made with the corrected rules on the corrected boards.

## What changed in revision 1.7

- **Bridges instead of cables (`D-34`).** The connections between the boards run through a rigid 10-layer board on the top edge. It pushes onto gold contacts in six recesses of the board edge. One version for one card. A second one, for a ring of two cards, is a proposal, pending Axera approval (`D-38`). See [bridges.md](bridges.md).
- **Ventilated bracket (`D-35`).** The bracket has a grille with 31 openings and 1,055 mm² of free area. The flow and the temperatures were computed again.
- **Fixing of the modules (`D-36`).** Five M2.5 screws and threaded standoffs for each module, support bars behind the two connectors of PCB-A.
- **12 V between the boards (`D-37`).** Both headers face the top edge, so the short harness stays out of the air duct.
- **Fast vias.** Vias between layers 6 and 8 left an open piece of 1.4 mm that disturbed the 32 GT/s signals. The lanes were routed again. Every via of these lanes now starts on layer 1.
- **Module contacts from the Axera drawing (`D-40`).** Contacts, holes and the four through slots of every module place follow the drawing `A256S_3106B_TOP_DDR_R4`. Both boards were routed again around them.
- **Pads, thermal compound and insulation (`D-39`).** Raised blocks on the backplates and on the heatsink reach every memory chip through a thermal pad. The main chips use thermal compound. A thin film insulates both backplates from the boards, and every SSD has its own small heatsink.
- **Black boards.** Solder mask black, text white.

## Parts and firmware (`D-62` to `D-66`)

- **All footprints were compared with the drawings of the makers.** Both 12 V connectors had wrong contacts and were replaced. The pads of the 1.8 V regulator were corrected.
- **Parts that could not be bought** have a replacement in stock: oscillator, SFP+ cage and bulk capacitors. The parts of one card now cost $396 in place of $499.
- **The firmware of the controller is written.** See the [firmware page](../firmware/README.md).

## Corrections after the design review (`D-41`)

A review of revision 1.7 found errors that the rule checks of KiCad cannot see. These are corrected on both boards:

- **Three TI footprints** did not match the package drawings: `TPS548B28` (RWW0021A), `TMUXHS4212` (RKS0020A) and `TPS259850` (RQP0026A). They were rebuilt from the drawings and the copper around them was routed again.
- **USB-C recovery port.** The data lines stopped at the protection chip. They now pass through it to the filter.
- **UART0 of the modules** was wired to the I2C contacts. It now uses `J24` and `N4` on all four modules.
- **I2C0 of the modules** (`K26`, `K27`) has pull-ups to `VDDIO_G3`. It now reaches the controller, see below.
- **Ground vias** were added at the 5 V converters. Some return vias next to fast signals moved.
- **Controller specification.** The pin map, the cable limits and the cooling interlock were written again.

## Changes after the review (`D-42` to `D-45`)

- **Cooling interlock in hardware (`F-18`).** Fan rail loss inhibits B. The exhaust sensor can turn off A at 80 °C. A stalled fan or blocked grille can leave the rail present and the exhaust probe cool. See the [fault review](simulations/power-integrity.md#loss-of-cooling) and the missing hardware tests.
- **Module telemetry (`F-19`).** One `PCA9543APW` on each board connects I2C0 of every module to the controller, one channel for each module. The software on the module must answer on this bus.
- **12 V transients (`F-20`).** The SMDJ12A model gives 17.3 V at 84 A, below the eFuse absolute limit. The converter operating maximum is 16 V. Verify the downstream waveform and shutdown timing before release.
- **Boot straps (`F-22`).** The optional resistors are removed from the specification. The modules start with their own default settings.

## Second review of 2026-12-31 (`D-51` to `D-61`)

The retimer of SFP+ port 1 was checked first, then both carriers and both bridges were reviewed again by area: circuit, power, fast signals, clocks, manufacturing, mechanics, parts and documents. The review found no new critical error, but 12 serious ones. All 38 corrections are done.

- **Retimer (`D-51`).** The circuit was correct. The copper to the cage was not: 13 vias on each wire made a dip of 13.8 dB at 4.6 GHz. All SFP+ pairs were routed again and are now under the limit in the whole band. A 10 µF capacitor was added at its supply pin. See [the retimer page](sfp1_retimer.md).
- **Clocks (`D-52`).** The clock input on PCB-B and the PCIe clocks of `M2` and `M3` had no defined voltage level. Both are corrected.
- **Empty controller (`D-53`).** A new controller without firmware could turn on both 12 V branches. The two enable signals moved to pins that its boot loader does not use.
- **PCIe switch (`D-54`).** One setting pin was open and its 3.3 V supply could stay off with a low input voltage.
- **Footprints and edge contacts (`D-55`).** The land pattern of the `SY8388A` was wrong. The solder mask covered part of the edge contacts, and inner copper reached into their bevel.
- **Rules (`D-56`).** Two rules that never worked, see above. Vias in pads are now marked as filled on all boards.
- **Fast lanes (`D-57`).** 15 runs of 32 GT/s lanes with opposite direction were too close to each other. They are now at least 0.30 mm apart.
- **Power (`D-58`, `D-59`).** Missing capacitors at the eFuses, converters, SSD sockets and clock buffers. A trip of one branch can no longer block the I2C bus.
- **Parts list (`D-60`).** The older list named wrong parts and had a too low total. The list is now made from the board files.
- **Cost (`D-61`).** The owner accepts $499.33 for one card, for the parts that correct function needs. On the same day `D-62` to `D-65` replaced the expensive parts, so one card now costs $396.37.

This review changed the loss of the 32 GT/s lanes by less than 0.1 dB.

## Shorter fast lanes (`D-67`)

On 2027-01-01 the eight 32 GT/s lanes between `M2` and the bridge were routed again on PCB-B. The other boards did not change.

- **Shorter way, fewer vias.** The lanes have up to 17 mm less copper. Every wire has 6 vias, counted on both boards, before 6 to 12. The loss is 0.5 to 2.3 dB lower.
- **Coupling capacitors.** The eight capacitors `C_M2_P2T0` to `C_M2_P2T3` moved from the module to the bridge contacts. No part was added or replaced, so the cost of the card is the same.
- **Result.** With worst-case material 5 of 16 lanes are over 28 dB, before 8. With the chosen materials the margin grew from 0.76 to 1.1 dB, and the smallest eye from 20.7 to 24.1 mV.
- **Boot via of a 5 V converter.** It is now 0.43 mm from the nearest lane, before 0.37 mm.

## Results

All values are `[MODEL][TO-VERIFY]`. Details and data are in [simulations](simulations/README.md).

| Check | Result | Limit |
| :--- | ---: | ---: |
| 32 GT/s between the boards of one card, nominal | 26.2 dB | 28 dB |
| The same, worst-case board material | 29.0 dB, 5 of 16 lanes over | 28 dB |
| 32 GT/s on one board, worst-case material | 25.7 dB | 28 dB |
| 8 GT/s between the boards, worst-case material | 16.3 dB | 22 dB |
| Proposed ring of two cards, nominal and worst case | 29.5 dB and 33.0 dB | 28 dB |
| SFP+ paths at 10 Gb/s, largest loss from 0.05 to 5.16 GHz | 7.0 dB | 8.2 dB |
| Largest voltage drop | 2.37%, `+3V3_A` | 5% |
| Change of the 5 V supply for a step of 10 A, old capacitors, with the copper of the boards | 49.6 mV | 50 mV |
| Vias over their estimated current | 0 | 0 |

**No external review has been done.** The review of 2026-12-31 was made inside the project, with its own scripts, KiCad and the data sheets. The numbers come from the project's own scripts and from KiCad. Reviews from other engineers are welcome as issues.

## Open points before fabrication

1. **32 GT/s sign-off (`F-14`).** With a low-loss bridge (0.050 dB/mm) and standard carriers of at most 0.090 dB/mm, all 16 lanes of the A4 card are under 28 dB in the [model](simulations/signal-integrity.md#lowest-cost-qualification-path) (`D-46`). The margin is only 1.1 dB, and the model does not include the traces inside the modules nor the crosstalk. After a simple equaliser [all complete lanes](simulations/signal-integrity.md#eye-of-the-complete-lanes) have an open eye, at least 24.1 mV, but 4 dB more loss would close it. Still needed: the loss inside the module (`AX-4`), confirmation and price from the board makers, coupons, 3D models of vias and sockets, and vendor models (IBIS-AMI). A8 remains a proposal, pending Axera approval.
2. **Clock outputs of the PCIe switch (`F-24`).** The public data sheet does not say if they need 49.9 Ohm resistors to ground. **Ask Diodes before fabrication:** if yes, resistors must be added.
3. **Bridge.** The socket TE `2327679-1` is specified for a card edge of 1.57 mm. Board thickness, recess tolerance, the bevel inside the recess and hard gold on the contacts must be agreed with the board maker. The bridge must never be plugged or removed under power.
4. **Bulk capacitors.** Five cheaper capacitors for each module replace four expensive ones (`D-62`). The [calculation](simulations/power-integrity.md#load-steps-on-the-5-v-supply) leaves a margin of only 0.4 mV with old parts. Measure the load step on the first boards.
5. **Parts that are hard to buy.** Only the PCIe switch: one source, 40 weeks for new stock. The oscillator, the SFP+ cage and the capacitors now have parts in stock (`D-62` to `D-64`). See the [parts page](bom_carrier_a4.md#parts-to-check-before-an-order).
6. **SFP+ ports (`F-17`).** All paths are under the limit in the model. On the first board test the lock and the error rate of port 1, an SSD on `M1` with traffic on port 1, and the noise at the supply pin of the retimer.
7. **Carrier windows.** The Axera drawing asks to keep the board intact under the memory chips. This design has windows there, because the raised blocks pass through them. Axera must confirm this (`AX-5`).
8. **Module fixing.** Torque, standoff height and support behind the connector need the confirmation of Axera and TE (`AX-5`).
9. **Module height (`F-16`).** The Axera 3D model and the Axera drawing differ by 1.97 mm on the main chip. The heatsink follows the 3D model. Confirm before ordering the heatsink. The boards are not affected.
10. **Temperature (`THM-1`).** Two fan kits (`D-48`). The quiet kit is for air up to 35 °C. The hot kit allows 215 W at 45 °C and 233 W at 42 °C, with the [memory](simulations/thermal.md#check-the-memory-before-choosing-a-fan-speed) under 80 °C also in the stress case of the model. The margin at 215 W and 45 °C is only 0.2 °C in that case. Measure on hardware.
11. **5 V converters (`F-23`).** Their output capacitors are above the size that TI allows without a measurement. Measure the phase margin of all four with the modules fitted: at least 50 degrees.
12. **5 V supply of the modules (`F-25`).** It was calculated again with the parts that are fitted. A step of 10 A stays under 50 mV for the whole life of the capacitors. A step of 15 A can reach 73 mV, and the impedance is over its limit near 3 MHz. Axera must give the allowed range (`AX-6`). Measure on the first boards. See [load steps](simulations/power-integrity.md#load-steps-on-the-5-v-supply).
13. **Two signals inside the module (`F-27`, `AX-6`).** The voltage level of the SSD and SFP+ receive input, and a pull-up on the UART input.
14. **Notch of the 12V-2x6 connector (`FAB-1`).** All footprints were compared with the drawings of the makers. The connector sits in a notch of the board edge: Molex allows 0.05 to 0.08 mm of tolerance on it and asks for a board of 1.57 mm. The board maker must confirm this.
15. **Stack and impedance (`FAB-1`, `FAB-2`).** Require the D-46 loss limits, impedance control and a test coupon. Compare delivered cost for qualified lots. The [supplier page](gate0_vendor_checklist.md#3-board-maker) lists the points that the board maker must confirm in writing.
16. **Fault tests (`F-18`, `F-20`).** The cooling interlock and the 12 V surge are checked by circuit and by model only. Measure both on the first boards. The [firmware](../firmware/README.md) of the controller is written and passes its tests on a PC and in an emulator (`D-66`), but it has never run on a card. The I2C target mode of the module software is not verified yet (`F-32`).
17. **Ground vias and bottom layer of the 32 GT/s lanes (`F-21`).** 50 of 208 lane vias on PCB-A and 41 of 208 on PCB-B are farther than 0.80 mm from a ground via, at most 1.71 mm. A [3D simulation](simulations/signal-integrity.md#ground-vias-next-to-the-lane-vias) shows less than 0.1 dB of difference, so they are accepted (`D-50`). Some lanes run for more than 5 mm on the bottom layer, up to 14.8 mm on `AX_M1_M0_L2`: the list is in `F-21` of the [specification](../DESIGN_SPEC.md).
18. **Known deviations.** Two unused I2C balls of the PCIe switch (`P3`, `P4`) stay open and its clock input goes to ground without resistors (`D-54`). Four supply pins of the clock buffer on PCB-B have their capacitor 3.2 to 4 mm away, the goal is 3 mm. The boot vias of three 5 V converters are close to a 32 GT/s lane on layer 6: 0.43 mm (`M2`), 0.47 mm (`M3`) and 0.60 mm (`M0`). The goal is 0.76 mm. The 100 MHz pair of the oscillator is not length matched.

**Not checked in this review:** a 3D field solution of a complete 32 GT/s or SFP+ path, eyes with the real equaliser of the chips, a test case for every single project rule, crosstalk inside the bridges, behaviour with a half inserted 12 V plug. There are no Gerber, drill, paste or placement files yet.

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
python3 hardware/scripts/build_bom.py --check
python3 docs/calc/check_docs.py
```

## Rules for changes

- Fabrication stays on hold. Do not order parts or boards from these files.
- The KiCad files are the source of truth for parts and positions. Do not run `build_pcbs.py` on the project files: it discards the routed layout. `build_cooling_solidcraft.py` is safe to run.
- After a change of parts, run `hardware/scripts/build_bom.py`: it makes the parts list from the boards.
- After any change, run `docs/calc/check_docs.py`: it compares the numbers on the pages with the boards and with the data files.
- For a layout change, work on a copy, refill the zones, repeat the DRC and confirm that each `SW_*` pour is still one island.
- Every via on a 32 GT/s lane must reach layer 1. `docs/calc/check_a4.py` measures the lanes on the real boards.
- Lanes of opposite direction keep 0.30 mm. `docs/calc/lane_coupling.py --boards` tests this.
- A new project rule needs a test case that must fail.
- The controller stays `STM32G030C8T6`.
- Fans: two channels of 25 kHz PWM, full speed when the controller resets, tachometer inputs that survive a short to 12 V, and a fan supply protection that does not trip the main eFuse. `U_EFUSE_FAN` is `TCKE812NA` and `U_TEMP_EXH` is `LM75BD`.
- A new laminate needs a price comparison first.
- The contacts of both carriers and the holes of the bridge must stay aligned. `check_bridge17.py` tests this. The five mounting holes of each module must stay within 0.1 mm of the Axera model.

## Next steps

1. Close the open points with Axera and Diodes (see [the questions for the suppliers](gate0_vendor_checklist.md)), then with TE and the board maker (`FAB-1`, `FAB-2`).
2. The A8 bridge stays a proposal, pending Axera approval. Decide on its material only after that.
3. Buy the PCIe switch early: it has one source.
