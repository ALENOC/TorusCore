#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Channel budget of the Rev. 1.8 fast lanes: both routed carriers, the routed bridge between them, and the ring lanes that stay on one board.

Copper length of the carriers comes from the pad-to-pad search of si_routed_a4.py. For the bridge the longest trace and
the longest unused via piece of each station and direction are used for all four lanes. Needs the KiCad 10 Python module (pcbnew) and numpy.

[MODEL][TO-VERIFY] The TE 2327679-1 socket uses the same launch as the earlier MCIO model (1.2 dB, 40 ps, 92 ohm per mate
at 16 GHz) until measured S-parameters are available. No crosstalk, jitter or vendor equaliser. Not a sign-off.

  python3 docs/calc/si_bridge17.py --out docs/simulations/data/channels_cross_board.csv
"""
import argparse
import collections
import csv
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import si_bridge_a4 as si  # noqa: E402
import si_routed_a4 as routed  # noqa: E402

HW = si.ROOT / "hardware"


def bridge_links(cards: str) -> dict:
    """Per station and data direction: longest trace, via depth and unused via length in mm, each the worst of its four lanes."""
    import pcbnew as p

    path = HW / f"TorusBridge_{cards}" / f"TorusBridge_{cards}.kicad_pcb"
    text = path.read_text(encoding="utf-8").split("(stackup", 1)[1].split("(copper_finish", 1)[0]
    z, depth = {}, 0.0
    for name, mm in re.findall(r'\(layer "([^"]+)"\s+\(type "[^"]+"\)\s+\(thickness ([\d.]+)\)', text):
        if name.endswith(".Cu"):
            z[name] = depth + float(mm) / 2
        if name.endswith(".Cu") or name.startswith("dielectric"):
            depth += float(mm)
    board = p.LoadBoard(str(path))
    mm, at = collections.Counter(), {}
    for t in board.GetTracks():
        if not isinstance(t, p.PCB_VIA):
            mm[t.GetNetname()] += t.GetLength() / 1e6
            at[t.GetNetname()] = z[board.GetLayerName(t.GetLayer())]
    out = {}
    for n, v in mm.items():
        m = re.search(r"X(77|125|195)(?:\.25)?_(AB|BA)_TX", n) or re.search(r"(Base|Mezz)_C[01]_TX", n)
        if m:
            old = out.get(m.group(1, 2) if m.lastindex == 2 else (m.group(1), ""), (0.0, 9.0, 0.0))
            out[m.group(1, 2) if m.lastindex == 2 else (m.group(1), "")] = (
                max(old[0], v), min(old[1], at[n]), max(old[2], depth - at[n]))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path)
    args = ap.parse_args()
    si.TIERS = routed.MATERIAL
    base, mezz = (routed.board_routes(HW / f"TorusCore_A4_{s}" / f"TorusCore_A4_{s}.kicad_pcb") for s in ("Base", "Mezz"))
    rows = []
    si.BRIDGES["none"] = (0, *routed.MATERIAL["N"])
    for routes, pairs in ((base, ((0, 1), (1, 0))), (mezz, ((2, 3), (3, 2)))):
        for a, b in pairs:
            for i in range(4):
                net = f"AX_M{a}_M{b}_L{i}"
                lane = si.Lane(f"M{a}-M{b}.{i}", 32, tuple((routes(f"{net}_RAW_{p}", f"M{a}"), routes(f"{net}_{p}", "C_")) for p in "PN"))
                rows += [{**si.analyze(lane, tier, "none")[0], "group": "Board", "bridge_mm": 0.0, "bridge_stub_mm": 0.0} for tier in routed.MATERIAL]
    for cards in ("A4", "A8"):
        links = bridge_links(cards)
        for k, (mm, depth, rest) in sorted(links.items()):
            print(f"bridge {cards} {' '.join(k):7} {mm:5.1f} mm, via {depth:.2f} mm deep, {rest:.2f} mm unused")
        for station, rate, name in (("77", 8, "INT1"), ("125", 32, "INT2"), ("195", 32, "Ring")):
            crossed = cards == "A8" and station == "195"
            for tier, material in routed.MATERIAL.items():
                key = "A8-75" if crossed else f"Bridge-{cards}"
                si.BRIDGES[key] = (0, *material)
                for lane in list(si.lanes(base, mezz, key, rate)):
                    if rate == 32 and not crossed and (lane.name[1] in "02") != (station == "125"):
                        continue
                    up = lane.name.startswith(("SW", "M0", "M1"))        # from PCB-A to PCB-B
                    link = links[("Base" if up else "Mezz", "") if crossed else (station, "AB" if up else "BA")]
                    si.BRIDGES[key] = (link[0], *material, *link[1:])
                    r = si.analyze(lane, tier, key)[0]
                    rows.append({**r, "bridge": f"Bridge-{cards}", "group": name, "bridge_mm": round(link[0], 2),
                                 "bridge_stub_mm": round(link[2], 3)})
    print("\nGT/s tier bridge     group lanes  worst lane   loss dB  budget margin dB  eye mV  eye UI")
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["rate_GT_s"], r["tier"], r["bridge"], r["group"]].append(r)
    for k, v in sorted(groups.items(), key=lambda q: (-q[0][0], q[0][1:])):
        w = min(v, key=lambda r: r["budget_margin_dB"])
        print(f"{k[0]:4} {k[1]:4} {k[2]:10} {k[3]:5} {len(v):5}  {w['lane']:12} {-w['SDD21_dB']:6.2f} {w['budget_margin_dB']:12.2f} "
              f"{min(r['eye_mV'] for r in v):13.1f} {min(r['eye_UI'] for r in v):7.2f}")
    print(f"longest carrier copper {max(r['P_planar_mm'] for r in rows if r['rate_GT_s'] == 32):.1f} mm at 32 GT/s, "
          f"largest skew {max(abs(r['skew_mm']) for r in rows):.3f} mm, errors {sum(r['errors'] for r in rows)}")
    if args.out:
        with args.out.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {args.out}")
    print("[MODEL][TO-VERIFY] G6 HOLD.")


if __name__ == "__main__":
    main()
