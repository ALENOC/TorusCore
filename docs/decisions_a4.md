<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Design choices

# Design choices

Why the card looks the way it does, and what was rejected. The numbers in brackets, for example `D-02`, are those of the [decision log](../DESIGN_SPEC.md#6-decision-log), which lists all decisions with their values.

**The goals, in this order:**

1. As much memory as possible on one normal PCIe card.
2. High memory bandwidth and computing power.
3. Works in old and in new PCs.
4. The lowest price, with parts that one can really buy.

**On this page:** [modules](#ready-modules-in-place-of-own-chips) · [shape](#two-boards-with-one-heatsink) · [PC](#a-pcie-switch-on-the-card) · [ring](#a-ring-without-active-chips) · [bridge](#a-rigid-bridge-in-place-of-cables) · [boards](#low-cost-boards) · [power](#power-next-to-each-module) · [cooling](#one-shared-heatsink-and-two-fan-kits) · [protection](#protection-in-hardware-and-in-software) · [parts](#parts-that-are-in-stock) · [rejected](#rejected-ideas) · [revisions](#revisions)

## Ready modules in place of own chips

The first plan used 16 programmable chips (FPGA) with their own memory. It was given up, and its documents were removed on 2026-12-29.

| | FPGA plan | TorusCore-A4 |
| :--- | ---: | ---: |
| Memory, GB, up to | 512 | 512 |
| Bandwidth, GB/s | 341 | 1,092 |
| TOPS (FP4) | - | 1,024 |
| Supplies for each module | 10 | 1 |

The Axera A256S is a finished module with processor, memory and supplies. So the project needs no own module board, no own chip design and no own driver. The FPGA card could also only write the answer: a graphics card in the PC had to read the question first.

## Two boards with one heatsink

- **Why two boards.** A module measures 78 x 78 mm. Four of them in a row need 312 mm, the whole length of a card, and nothing else would fit. On the back of a card only 2.67 mm are allowed. So two boards face each other with two modules each.
- **Why one heatsink between them.** It touches all four modules and uses the whole air. The heat is spread over four chips, about 44 W on each. That is little for a heatsink with heat pipes, so air can cool it.
- **Why two slots.** Two cards then fit in a normal ATX PC, at the normal distance of 40.64 mm.

## A PCIe switch on the card

- **Why a switch (`D-02`).** Without it the PC would have to divide its slot into four parts. Many older PCs cannot do this and would see only one module.
- **Why this one (`D-12`).** The Diodes `PI7C9X3G808GP` has a public data sheet, needs 2.9 W and costs about $50. The first choice, a Microchip switch, needed a secrecy agreement, 15 W and $243.
- **What it costs in speed.** Almost nothing. The heavy data between the modules goes over the ring. Only the loading of a model is limited, to about 3.5 GB/s, and the SSDs of the modules avoid even this.

## A ring without active chips

- **Why a ring.** Each module has three fast ports. One goes to the PC switch, two are left for the neighbours. With two neighbours for each module, a ring is the natural shape.
- **Why no chip in the path.** Switches for 32 GT/s are expensive and add loss. Here the ring is closed by the bridge itself.
- **Why `PHY0` goes to the PC.** With this the card still works if AXLink allows fewer modules than expected: every module can also be reached over PCIe.
- **No redrivers (`D-68`).** In the model all lanes have enough reserve. See [the reasons](simulations/signal-integrity.md#are-redrivers-needed).

## A rigid bridge in place of cables

Until revision 1.6 three short cables and six connectors joined the two boards. Since revision 1.7 one rigid board is pushed on from above (`D-34`):

- one part in place of nine, and no cable for 32 GT/s;
- the same carrier boards work alone and in pairs;
- it is fitted and removed with the PC switched off.

The contacts are recessed in the board edge, so the card does not become taller. The tall bridge for two cards is a **proposal, pending Axera approval** (`D-38`): the public Axera documents describe only systems of two and four modules.

## Low-cost boards

- **One stack for both boards (`D-14`).** Eight layers, made by a large low-cost maker. The first plan had 10 and 12 layers in a low-loss laminate, for $1,800 to $3,200 for five sets. Now five sets cost $382.28.
- **Normal laminate (`D-30`).** `NP-175F` for both carriers. Only the small bridge uses a low-loss laminate (`D-46`), because every lane through the bridge needs it and the bridge is small.
- **32 GT/s lanes on a deep layer (`D-06`).** Almost no unused piece of via remains, so no expensive back-drilling is needed.
- **Windows under the modules (`D-31`).** The memory chips on the lower face of a module are higher than the gap to the board. Openings in the board solve this, and through them the backplates cool the memory. Axera must still confirm them (`AX-5`).

## Power next to each module

- **12 V travels, 5 V is made on the spot.** Four modules can take 60 A at 5 V. Over the length of the board this would waste much power, so each module has its own converter close by.
- **Two 12 V branches (`D-04`).** One for each board, each with an electronic fuse. A fault on one board does not overload the other.
- **Cable and slot stay separate.** The slot feeds only the PCIe switch and the controller. So the controller can check the cable before it starts the modules (`D-03`).

## One shared heatsink and two fan kits

- **Flat heat pipes and raised copper (`D-70`).** The chips of the modules have no lid and are small, 12.8 x 10.0 mm, so the heat must be spread at once. A copper block on each chip, copper bars on the memory and eight flat heat pipes do this. The [heatsink](heatsink.md) uses only common parts, so that also a low-cost maker can build it. The plan before it had two vapour chambers, which are made to order.
- **Closed duct and grille (`D-35`).** All the air passes the fins and leaves the PC. A first grille with 50 small holes lost too much pressure, the present one has 31 larger holes.
- **Two kits of the same size (`D-48`).** A quiet one for rooms up to 35 °C, a stronger one for warm rooms. Normal PC fans do not have enough pressure for this heatsink.

See [cooling design](thermal_cooling_design_a4.md).

## Protection in hardware and in software

The modules must never run without cooling. So the rule exists twice: as a circuit that works without the controller (`D-42`) and in the [firmware](../firmware/README.md) (`D-66`). A new controller without firmware cannot switch the modules on (`D-53`).

## Parts that are in stock

Every part must be available from a normal shop, if possible from more than one maker. Parts may change when prices or stock change. Examples from 2026-12-31 (`D-62` to `D-65`):

- five common capacitors for each module in place of four special ones: $37.72 in place of $133.44 for one card;
- an oscillator with known quality and three makers in place of one without stock;
- an SFP+ cage that is still made.

The parts of one card cost $396.37, before these changes $499.33. See the [parts list](bom_carrier_a4.md).

## Rejected ideas

- **Three links for each module (cube of eight modules).** More bandwidth between the modules, but then the PC would depend on the slow port `PHY3`. If AXLink or the software did not support it, the card would not work at all.
- **A smaller card with two modules.** Simpler to build, but 1 TB would need four cards and eight slots. PCB-A alone works almost like this card and is the first step of the [tests](toruscore_a4_spec.md#order-of-the-tests).
- **No switch, slot divided by the PC.** Works only in some PCs.
- **Low-loss laminate for all boards.** Too expensive for the small gain.
- **Redrivers.** More cost, more heat and two more transitions in every lane, without need.
- **Round capacitors with wires.** About $35 less for one card, but 8 mm high, and only 6.1 mm are free under the heatsink.

## Revisions

- **1.0 to 1.3.** First plan with Axera modules, PCIe switch, 8-layer boards, parts list.
- **1.4.** Two SFP+ ports, controller and power chips chosen, first complete cooling design in 3D.
- **1.5.** First complete routing of both boards, much less loss in the supply copper.
- **1.6, 2026-12-29.** Official 3D model of the module, windows under the modules, `NP-175F`, real connectors, closed air duct.
- **1.7, 2026-12-30.** Bridge in place of cables, grille, modules held by screws, one pad for each memory chip. First review: cooling protection in hardware, two fan kits, retimer.
- **1.8, 2027-01-01.** Second review with 38 corrections, firmware, cheaper parts, new footprints for the 12 V connectors. Shorter lanes between `M2` and the bridge (`D-67`), vias of neighbouring lanes moved apart (`D-68`). New heatsink with flat heat pipes and raised copper for bare chips (`D-70`), with fan curve and temperature limits for them (`D-71`). Name and revision printed on all boards. Older files with a part of these changes still say 1.7: do not use them (`D-69`).
