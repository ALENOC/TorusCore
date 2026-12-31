<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Bridge boards of TorusCore-A4 and TorusCore-A8 (Rev. 1.7)

The two boards of a card, and the two cards of a TorusCore-A8, are joined by one rigid board that is pushed on from above. There are no cables for data. This page describes the parts as they are in the KiCad files (`D-34`).

> **TorusBridge_A8 is a proposal, pending Axera approval (`D-38`).** The public Axera documents describe only systems of two and four modules. Two cards work today as two separate rings, each with its own `TorusBridge_A4`. Do not build the A8 bridge before Axera confirms the ring of eight modules.

> **G6 FAB HOLD.** All electrical values are model results `[MODEL][TO-VERIFY]`. No bridge has been built.

| | `TorusBridge_A4` | `TorusBridge_A8` |
|---|---|---|
| Status | Part of the card | Proposal, pending Axera approval |
| Joins | The two boards of one card | Two complete cards, `40.64 mm` apart |
| AXLink ring | 4 modules | 8 modules |
| Size | `200 x 39.64 x 1.6 mm` | `200 x 81.28 x 1.6 mm` |
| Sockets | 8 | 16 |
| Copper layers | 10 | 10 |
| Contacts | 448 | 896 |
| Point-to-point connections | 65 | 130 |

The A8 bridge takes the place of both A4 bridges: with it, the two cards no longer have their own rings of four. The carrier boards are the same in both cases.

## How it fits

- **Fingers on the carriers.** The top edge of both boards has four rows of contacts, at `X = 77`, `125.25`, `195` and `244 mm`. The contacts are recessed in the board edge between milled notches, so the card does not become taller at those points and the fingers are protected. The two boards have the same positions.
- **Sockets on the bridge.** TE Connectivity `2327679-1`, 56 contacts at `0.60 mm` pitch, for boards `1.57 mm` thick.
- **Solder mask black, print white**, like the carriers. The outer face shows which edge belongs to which board and where the PCIe and the management ends are. The A8 bridge also carries the words "PROPOSAL, PENDING AXERA APPROVAL".
- **No parts on the bridge** except the sockets. It has no supply of its own.
- **Fit or remove it only with the PC switched off and the cables unplugged.** The contacts are not made for hot plug: `+3V3_STBY` is present as soon as the power supply is connected.

## What each row carries

| Row | X (mm) | Signals | Speed |
|---|---:|---|---|
| `J_INT1` | 77.00 | PCIe from the switch to `M2` and `M3`, three reference clocks | 8 GT/s |
| `J_INT2` | 125.25 | AXLink between `M0` and `M2`, 4 lanes per direction | 32 GT/s |
| `J_BRIDGE` | 195.00 | AXLink ring, 4 lanes per direction, and the presence contact | 32 GT/s |
| `J_MGMT` | 244.00 | `+3V3_STBY`, I2C, UART, USB, reset, boot mode, power good | Low speed |

The full list of contacts is in `contacts.csv` in the folder of each bridge. Every differential pair has a ground contact on both sides.

- With the A4 bridge, `J_BRIDGE` of the Base board goes to `J_BRIDGE` of the Mezz board. The ring is `M0`, `M1`, `M3`, `M2`.
- With the A8 bridge, `J_BRIDGE` goes to the same board of the other card. The ring passes through all eight modules.
- Transmit always goes to receive. The crossing is made inside the bridge.

The 12 V supply of the Mezz board does not pass through the bridge. It uses a short harness of about `65 mm` with six 16 AWG wires (`D-37`).

## Layers

The laminate is a low-loss type with Dk about 3.6 and Df about 0.005 (`D-46`). Pairs are 0.19 mm wide, USB 0.18 mm, with short necks of 0.10 mm between the contacts. This gives 84.7 Ω on `In6` and `In8` in the field solver.

Ground planes are on layers 2, 4, 6, 8 and 10. Layer 1 also has ground copper around the sockets, so that both faces have a similar amount of copper and the board stays flat. The fast pairs are on the deep layers, because a trace close to the sockets leaves most of the via barrel unused, and that unused part acts as a stub.

| Link | Layer | Trace (mm) | Unused via length (mm) |
|---|---|---:|---:|
| Base to Mezz of one card | `In6` | 26.5 | 0.53 |
| Mezz to Base of one card | `In8` | 35.7 | 0.19 |
| A8 ring, Mezz to Mezz | `In8`, `In6` | 36.3 and 45.5 | 0.19 and 0.53 |
| A8 ring, Base to Base | `In8`, `In4` | 36.3 and 45.5 | 0.19 and 0.90 |

## Signal loss

Both carriers, the sockets and the bridge together, from module to module. All values are `[MODEL][TO-VERIFY]`.

| Link | Speed | Nominal | Worst-case material | Limit |
|---|---|---:|---:|---:|
| One card, A4 bridge, 16 lanes | 32 GT/s | 26.8 dB | 29.7 dB | 28 dB |
| One card, modules M2 and M3 to the PCIe switch | 8 GT/s | 14.5 dB | 16.3 dB | 22 dB |
| Ring of two cards, A8 bridge (proposal) | 32 GT/s | 29.5 dB | 33.0 dB | 28 dB |

With the A4 bridge every lane is inside the limit with nominal material, and 8 of 16 are over it with worst-case material. These rows use the standard laminate for the bridge too. With the limits of `D-46` (low-loss bridge at 0.050 dB/mm, carriers at 0.090 dB/mm) the worst lane has 27.2 dB and all 16 are inside the limit. See [fast signals](simulations/signal-integrity.md#lowest-cost-qualification-path). With the A8 bridge one lane is over the limit also with nominal material.

## Cost

| Part | A4 bridge | A8 bridge (proposal) |
|---|---:|---:|
| Sockets, TE `2327679-1` at `$4.83` (DigiKey, 10 pieces) | `$38.64` | `$77.28` |
| Bridge board | No quote yet | No quote yet |

The A4 bridge replaces six MCIO connectors (`$36.00`), three twinax cables (`$45` to `$75`) and one ribbon cable of Rev. 1.6.

## Repeat the checks

From the repository root, with the Python of KiCad 10:

```bash
python docs/calc/check_bridge17.py     # contacts, orientation, continuity of the ring
python docs/calc/si_bridge17.py        # loss of every lane through carriers and bridge
for a in A4 A8; do
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity hardware/TorusBridge_$a/TorusBridge_$a.kicad_pcb
done
```

## Still to check

1. Drawing of the socket: finger length, bevel, plating thickness and insertion force. The finished board is `1.64 mm` over copper and the socket is specified for `1.57 mm`.
2. Hard gold on the fingers, if the bridge is to be removed often.
3. Tolerance of four sockets on one edge, and of two cards in a real case.
4. Quote for the 10-layer board in low-loss laminate with `0.15 mm` drills, at most 0.050 dB/mm at 16 GHz, 85 Ω ±10%.
5. Vendor models of the module, of its connector and of the socket for the 32 GT/s sign-off (`F-14`).
