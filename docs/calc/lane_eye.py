#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Eye of every complete lane of one card, from module to module, after a simple reference equaliser.

channel_screen.csv looks at each piece of copper alone and without an equaliser. A receiver at 32 GT/s always has one, so
this file shows the complete lanes: both boards, bridge, coupling capacitors, 5 dB for each module end, a 12 dB CTLE and
three DFE taps. Materials are the limits of D-46: carriers 0.090 dB/mm, bridge 0.050 dB/mm at 16 GHz.
The column extra_loss_dB adds loss that is not known yet, for example inside the modules (F-14).

Needs the KiCad 10 Python module (pcbnew) and numpy. CSV on stdout. [MODEL][TO-VERIFY]: no crosstalk, jitter or noise.
"""
import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from si_bridge17 import HW, bridge_links, routed, si

CARRIER, BRIDGE = (4.25, 0.0192, 0.090), (3.34, 0.0037, 0.050)      # Dk, Df, loss in dB/mm at 16 GHz
EXTRA = (0, 1, 2, 3, 4, 5, 6)


def complete_lanes():
    base, mezz = (routed.board_routes(HW / f"TorusCore_A4_{s}" / f"TorusCore_A4_{s}.kicad_pcb") for s in ("Base", "Mezz"))
    for routes, pairs in ((base, ((0, 1), (1, 0))), (mezz, ((2, 3), (3, 2)))):
        for a, b in pairs:
            for i in range(4):
                n = f"AX_M{a}_M{b}_L{i}"
                yield "one board", None, si.Lane(f"M{a}-M{b}.{i}", 32, tuple((routes(f"{n}_RAW_{p}", f"M{a}"), routes(f"{n}_{p}", "C_")) for p in "PN"))
    links = bridge_links("A4")
    for rate in (32, 8):
        for lane in si.lanes(base, mezz, "Bridge-A4", rate):
            up = lane.name.startswith(("SW", "M0", "M1"))               # from PCB-A to PCB-B
            station = "77" if rate == 8 else "125" if lane.name[1] in "02" else "195"
            yield "through the bridge", links[station, "AB" if up else "BA"], lane
    for m in (0, 1):                                                    # PCIe Gen 3 between the switch and M0, M1
        for name, raw, rest, start in ((f"M{m}-SW", f"M{m}_P0_TX_RAW", f"M{m}_P0_TX", f"M{m}"), (f"SW-M{m}", f"SW_DN{m + 4}_TX_RAW", f"M{m}_P0_RX", "U_SW")):
            yield "one board", None, si.Lane(name, 8, tuple((base(f"{raw}_{p}", start), base(f"{rest}_{p}", "C_")) for p in "PN"))


def solve(job):
    group, link, lane, extra = job
    si.TIERS = {"P": CARRIER}
    si.BRIDGES["x"] = (0, *CARRIER) if link is None else (link[0], *BRIDGE, *link[1:])
    plain = si.channel

    def longer(leg, rate, tier, bridge):
        s11, s21 = plain(leg, rate, tier, bridge)
        return s11, s21 * np.exp(-(1 + 1j) * np.sqrt(si.F / (rate / 2)) * math.log(10) / 20 * extra)
    si.channel = longer
    try:
        r = si.analyze(lane, "P", "x")[0]
    finally:
        si.channel = plain
    return [lane.rate, group, lane.name, f"{max(r['P_planar_mm'], r['N_planar_mm']):.1f}", r["P_vias"], extra,
            f"{-r['SDD21_dB']:.2f}", f"{r['eye_mV']:.1f}", f"{r['eye_UI']:.2f}", r["errors"]]


def main():
    jobs = [(*lane, e) for lane in complete_lanes() for e in EXTRA]
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("rate_GT_s,lanes,lane,copper_mm,vias,extra_loss_dB,loss_dB,eye_mV,eye_UI,errors".split(","))
    with ProcessPoolExecutor(6) as pool:
        out.writerows(pool.map(solve, jobs, chunksize=4))


if __name__ == "__main__":
    main()
