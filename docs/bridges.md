<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Bridge boards

# Bridge boards

The two boards of a card are joined by one rigid board that is pushed on from above. There are no cables for data. This page describes the bridge as it is in the KiCad files of revision 1.7 (`D-34`).

<p align="center">
  <a href="assets/renders/bridge-a4.webp"><img src="assets/renders/bridge-a4.webp" width="400" alt="Bridge for one card with eight sockets"></a>
  <a href="assets/renders/bridge-a8.webp"><img src="assets/renders/bridge-a8.webp" width="400" alt="Proposed bridge for two cards with sixteen sockets"></a>
</p>

- **`TorusBridge_A4` is part of the card.** It joins the two boards of one card and closes the ring of four modules.
- **`TorusBridge_A8` is a proposal, pending Axera approval (`D-38`).** It would join two cards into one ring of eight modules. The public Axera documents describe only systems of two and four modules. Two cards work today as two separate rings, each with its own `TorusBridge_A4`. Do not build the A8 bridge before Axera confirms the ring of eight modules.

> [!IMPORTANT]
> Fabrication is on hold (`G6 FAB HOLD`). All electrical values are model results `[MODEL][TO-VERIFY]`. No bridge has been built.

## Data

| | A4 | A8 (proposal) |
| :--- | ---: | ---: |
| Modules in the ring | 4 | 8 |
| Size, mm | 200 x 39.64 x 1.6 | 200 x 81.28 x 1.6 |
| Sockets | 8 | 16 |
| Copper layers | 10 | 10 |
| Contacts | 448 | 896 |
| Point-to-point connections | 65 | 130 |

The A8 bridge takes the place of both A4 bridges: with it, the two cards no longer have their own rings of four. The two cards stand 40.64 mm apart. The carrier boards are the same in both cases.

## How it fits

- **Gold contacts on the carriers.** The top edge of both boards has four rows of contacts, at X = 77, 125.25, 195 and 244 mm. The contacts are recessed in the board edge between milled notches. The card does not become taller at those points and the contacts are protected. The two boards have the same positions.
- **Sockets on the bridge.** TE Connectivity `2327679-1`, 56 contacts at 0.60 mm pitch, for boards 1.57 mm thick.
- **Solder mask black, print white,** like the carriers. The outer face shows which edge belongs to which board and where the PCIe and the management ends are. The A8 bridge also carries the words "PROPOSAL, PENDING AXERA APPROVAL".
- **No parts on the bridge** except the sockets. It has no supply of its own.
- **Fit or remove it only with the PC switched off and the cables unplugged.** The contacts are not made for hot plug: `+3V3_STBY` is present whenever the PC is on.

## What each row carries

- **`J_INT1`, X = 77 mm, 8 GT/s.** PCIe from the switch to `M2` and `M3`, and three reference clocks.
- **`J_INT2`, X = 125.25 mm, 32 GT/s.** AXLink between `M0` and `M2`, four lanes in each direction.
- **`J_BRIDGE`, X = 195 mm, 32 GT/s.** AXLink of the ring, four lanes in each direction, and the presence contact.
- **`J_MGMT`, X = 244 mm, low speed.** `+3V3_STBY`, I2C, UART, USB, reset, boot mode and power good.

The full list of contacts is in `contacts.csv` in the folder of each bridge: [A4](../hardware/TorusBridge_A4/contacts.csv), [A8](../hardware/TorusBridge_A8/contacts.csv). Every differential pair has a ground contact on both sides.

- With the A4 bridge, `J_BRIDGE` of PCB-A goes to `J_BRIDGE` of PCB-B. The ring is `M0`, `M1`, `M3`, `M2`.
- With the A8 bridge, `J_BRIDGE` goes to the same board of the other card. The ring passes through all eight modules.
- Transmit always goes to receive. The crossing is made inside the bridge.

The 12 V supply of PCB-B does not pass through the bridge. It uses a short harness of about 65 mm with six 16 AWG wires (`D-37`).

## Layers

The laminate is a low-loss type with Dk about 3.6 and Df about 0.005 (`D-46`). Pairs are 0.19 mm wide, USB 0.18 mm, with short necks of 0.10 mm between the contacts. This gives 84.7 Ω on `In6` and `In8` in the field solver.

Ground planes are on layers 2, 4, 6, 8 and 10. Layer 1 also has ground copper around the sockets, so that both faces have a similar amount of copper and the board stays flat. The fast pairs are on the deep layers, because a trace close to the sockets leaves most of the via unused, and that unused part (the stub) reflects the signal.

| Link and layer | Trace | Stub |
| :--- | ---: | ---: |
| PCB-A to PCB-B, `In6` | 26.5&nbsp;mm | 0.53&nbsp;mm |
| PCB-B to PCB-A, `In8` | 35.7&nbsp;mm | 0.19&nbsp;mm |
| A8, B to B, `In8` | 36.3&nbsp;mm | 0.19&nbsp;mm |
| A8, B to B, `In6` | 45.5&nbsp;mm | 0.53&nbsp;mm |
| A8, A to A, `In8` | 36.3&nbsp;mm | 0.19&nbsp;mm |
| A8, A to A, `In4` | 45.5&nbsp;mm | 0.90&nbsp;mm |

## Signal loss

Both carriers, the sockets and the bridge together, from module to module. Each value is the worst lane of its group. The limit is 28 dB at 32 GT/s and 22 dB at 8 GT/s. Nominal is a typical lot of the standard laminate, worst case a lot of the same laminate with 20% more loss ([exact meaning](simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

| Link | Nominal | Worst case |
| :--- | ---: | ---: |
| One card, 16 lanes at 32 GT/s | 26.2&nbsp;dB | 29.0&nbsp;dB |
| One card, 4 lanes at 8 GT/s | 14.5&nbsp;dB | 16.3&nbsp;dB |
| Ring of two cards at 32 GT/s (proposal) | 29.5&nbsp;dB | 33.0&nbsp;dB |

- **One card.** With nominal material every lane is inside the limit, and with worst-case material 4 of 16 are over it. These rows use the standard laminate for the bridge too. With the limits of `D-46` (low-loss bridge at 0.050 dB/mm, carriers at 0.090 dB/mm) the worst lane has 26.9 dB and all 16 are inside the limit. See [the choice of the material](simulations/signal-integrity.md#lowest-cost-qualification-path).
- **Eyes.** All 16 lanes through the A4 bridge have an open eye, at least 56.7 mV and 0.53 UI. A receiver of PCIe 5.0 must work with 15 mV and 0.30 UI. See the [eye diagrams](simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).
- **Two cards.** With the A8 bridge one lane is over the limit also with nominal material.

## Cost

| Part | A4 | A8 (proposal) |
| :--- | ---: | ---: |
| Sockets, TE `2327679-1` | $38.64 | $77.28 |
| Bridge board | no quote yet | no quote yet |

One socket costs $4.83 (DigiKey, 10 pieces). The A4 bridge replaces six MCIO connectors ($36.00), three twinax cables ($45 to $75) and one ribbon cable of revision 1.6.

## Repeat the checks

From the repository root, with the Python of KiCad 10:

```bash
python3 docs/calc/check_bridge17.py     # contacts, orientation, continuity of the ring
python3 docs/calc/si_bridge17.py        # loss of every lane through carriers and bridge
for a in A4 A8; do
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity hardware/TorusBridge_$a/TorusBridge_$a.kicad_pcb
done
```

## Still to check

1. Drawing of the socket: finger length, bevel, plating thickness and insertion force. The finished board is 1.64 mm over copper and the socket is specified for 1.57 mm.
2. Hard gold on the fingers, if the bridge is to be removed often.
3. Tolerance of four sockets on one edge, and of two cards in a real case.
4. Quote for the 10-layer board in low-loss laminate with 0.15 mm drills, at most 0.050 dB/mm at 16 GHz, 85 Ω ±10%.
5. Vendor models of the module, of its connector and of the socket for the 32 GT/s sign-off (`F-14`).
