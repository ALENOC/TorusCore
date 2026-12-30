<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Status

# Status of revision 1.7

**Fabrication is on hold (`G6 FAB HOLD`).** All boards are routed with real connectors. Do not regenerate the placement, rebuild the boards from the generators or run a router on the project files: the generators do not reproduce this layout.

| Board | DRC | Missing connections | ERC | SHA-256 of the PCB file |
| :--- | ---: | ---: | ---: | :--- |
| `TorusCore_A4_Base` | 0 | 0 | 0 | `a3bc9f66454362b6...` |
| `TorusCore_A4_Mezz` | 0 | 0 | 0 | `e2ec817723a3760e...` |
| `TorusBridge_A4` | 0 | 0 | 0 | `5775607e08725e8f...` |
| `TorusBridge_A8` (proposal) | 0 | 0 | 0 | `38bf30ebbb64b12d...` |

KiCad 10.0.9, all severities, with the project rules of every board. The `lib_footprint_mismatch` test is switched off on purpose, because the silkscreen of small parts was moved to the fabrication layer. A separate comparison shows all pads equal to the library.

## What changed in revision 1.7

- **Bridges instead of cables (`D-34`).** The connections between the boards run through a rigid 10-layer board on the top edge. It pushes onto gold contacts in six recesses of the board edge. One version for one card. A second one, for a ring of two cards, is a proposal, pending Axera approval (`D-38`). See [bridges.md](bridges.md).
- **Ventilated bracket (`D-35`).** The bracket has a grille with 31 openings and 1,055 mm² of free area. The flow and the temperatures were computed again.
- **Fixing of the modules (`D-36`).** Five M2.5 screws and threaded standoffs for each module, support bars behind the two connectors of PCB-A.
- **12 V between the boards (`D-37`).** Both headers face the top edge, so the short harness stays out of the air duct.
- **Fast vias.** Vias between layers 6 and 8 left an open piece of 1.4 mm that disturbed the 32 GT/s signals. The lanes were routed again. Every via of these lanes now starts on layer 1.
- **Module contacts from the Axera drawing (`D-40`).** Contacts, holes and the four through slots of every module place follow the drawing `A256S_3106B_TOP_DDR_R4`. Both boards were routed again around them.
- **Pads, thermal compound and insulation (`D-39`).** Raised blocks on the backplates and on the heatsink reach every memory chip through a thermal pad. The main chips use thermal compound. A thin film insulates both backplates from the boards, and every SSD has its own small heatsink.
- **Black boards.** Solder mask black, text white.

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

The pictures of the boards were made before these corrections.

## Results

All values are `[MODEL][TO-VERIFY]`. Details and data are in [simulations](simulations/README.md).

| Check | Result | Limit |
| :--- | ---: | ---: |
| 32 GT/s between the boards of one card, nominal | 26.8 dB | 28 dB |
| The same, worst-case board material | 29.7 dB, 8 of 16 lanes over | 28 dB |
| 32 GT/s on one board, worst-case material | 25.7 dB | 28 dB |
| 8 GT/s between the boards, worst-case material | 16.3 dB | 22 dB |
| Proposed ring of two cards, nominal and worst case | 29.5 dB and 33.0 dB | 28 dB |
| Largest voltage drop | 2.08%, `+3V3_A` | 5% |
| Vias over their estimated current | 0 | 0 |

**No external review has been done.** The numbers come from the project's own scripts and from KiCad. Reviews from other engineers are welcome as issues.

## Open points before fabrication

1. **32 GT/s sign-off (`F-14`).** With a low-loss bridge (0.050 dB/mm) and standard carriers of at most 0.090 dB/mm, all 16 lanes of the A4 card are under 28 dB in the [model](simulations/signal-integrity.md#lowest-cost-qualification-path) (`D-46`). Still needed: confirmation and price from the board makers, coupons, 3D models of vias and sockets, and vendor models (IBIS-AMI). A8 remains a proposal, pending Axera approval.
2. **Bridge.** The socket TE `2327679-1` is specified for a card edge of 1.57 mm. Board thickness, recess tolerance and hard gold on the contacts must be agreed with the board maker. The bridge must never be plugged or removed under power.
3. **SFP+ ports (`F-17`).** At 10.3125 Gb/s port 0 loses up to 8.7 dB and port 1 up to 13.0 dB, against a limit of 8.2 dB. Port 0 passes with smooth copper (HVLP). Port 1 does not pass with any laminate, and a new route is not enough. Options for port 1: 1 Gb/s, a retimer, or a new position. See the [calculation](simulations/signal-integrity.md#sfp-at-103125-gbs).
4. **Carrier windows.** The Axera drawing asks to keep the board intact under the memory chips. This design has windows there, because the raised blocks pass through them. Axera must confirm this (`AX-5`).
5. **Module fixing.** Torque, standoff height and support behind the connector need the confirmation of Axera and TE (`AX-5`).
6. **Module height (`F-16`).** The Axera 3D model and the Axera drawing differ by 1.97 mm on the main chip. The heatsink follows the 3D model. Confirm before ordering the heatsink. The boards are not affected.
7. **Temperature (`THM-1`).** At 233 W and 42 °C the [bottom memory](simulations/thermal.md#check-the-memory-before-choosing-a-fan-speed) reaches 81.3 °C. Reduce load. Even 215 W at that inlet fails the reduced-pressure case. Validate the duct and memory temperatures on hardware.
8. **Footprints not yet checked against drawings:** `SY8388A`, the A256S socket and the Molex power parts.
9. **Stack and impedance (`FAB-1`, `FAB-2`).** Require the D-46 loss limits, impedance control and a test coupon. Compare delivered cost for qualified lots.
10. **Fault tests (`F-18`, `F-20`).** The cooling interlock and the 12 V surge are checked by circuit and by model only. Measure both on the first boards.
11. **Ground vias of the 32 GT/s lanes (`F-21`).** 50 of 208 lane vias on PCB-A and 68 of 248 on PCB-B are still more than 0.80 mm from a ground via. Before the correction they were 92 and 108. The largest distance is now 1.71 mm and 1.79 mm, before 2.54 mm and 3.01 mm. There is no free place for the others without a new layout of the lanes. The 3D model of `F-14` must include them. `AX_M1_M0_L2` keeps about 15 mm on the bottom layer. A move to layer 3 was tried and rejected: it leaves an open via piece of 1.38 mm and costs 2.5 dB of margin.

## Repeat the checks

From the main folder. The layout check of PCB-A takes about 4 minutes.

```bash
for f in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  kicad-cli pcb drc --severity-all --schematic-parity --format json -o /tmp/drc_$f.json hardware/$f/$f.kicad_pcb
  kicad-cli sch erc --severity-all --format json -o /tmp/erc_$f.json hardware/$f/$f.kicad_sch
done
python3 docs/calc/check_bridge17.py
python3 docs/calc/check_a4.py
```

## Rules for changes

- Fabrication stays on hold. Do not order parts or boards from these files.
- The KiCad files are the source of truth for parts and positions. Do not run `build_pcbs.py` on the project files: it discards the routed layout. `build_cooling_solidcraft.py` is safe to run.
- For a layout change, work on a copy, refill the zones, repeat the DRC and confirm that each `SW_*` pour is still one island.
- Every via on a 32 GT/s lane must reach layer 1. `docs/calc/check_a4.py` measures the lanes on the real boards.
- The controller stays `STM32G030C8T6`.
- Fans: two channels of 25 kHz PWM, full speed when the controller resets, tachometer inputs that survive a short to 12 V, and a fan supply protection that does not trip the main eFuse. `U_EFUSE_FAN` is `TCKE812NA` and `U_TEMP_EXH` is `LM75BD`.
- A new laminate needs a price comparison first.
- The contacts of both carriers and the holes of the bridge must stay aligned. `check_bridge17.py` tests this. The five mounting holes of each module must stay within 0.1 mm of the Axera model.

## Next steps

1. Close the open points with Axera (see [gate0_vendor_checklist.md](gate0_vendor_checklist.md)), then with TE and the board maker (`FAB-1`, `FAB-2`).
2. Clarify the support of a ring of eight modules (A8 proposal), then decide on the material for the A8 bridge.
3. Check the remaining footprints against manufacturer drawings.
4. Decide on the remaining lane vias of `F-21` with the 3D model.
