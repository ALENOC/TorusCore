#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Coupling between neighbouring 32 GT/s pairs on layer 6, and the distances on the real boards.

  python3 docs/calc/lane_coupling.py > docs/simulations/data/lane_coupling.csv   # model, needs numpy and scipy
  python3 docs/calc/lane_coupling.py --boards                                    # distances, needs the Python module of KiCad 10

Model: a 2D field solution gives the capacitance of four wires between the planes L7 and L5, with and
without the dielectric. A line section of eight ports then gives the near-end and the far-end coupling.
Copper and dielectric losses are left out, so the real values are lower. [MODEL][TO-VERIFY]
"""
import math
import pathlib
import re
import sys

GAPS = (0.121, 0.155, 0.23, 0.30, 0.508)      # mm, edge to edge between the two pairs
LENGTHS = (6, 16, 24)                         # mm, length of the parallel run
WIDTH, PAIR_GAP = 0.14, 0.16                  # mm, as routed
BELOW, COPPER, ABOVE = 0.100, 0.0152, 0.3568  # mm, L7 to L6, copper, L6 to L5
ER = (4.1, 4.1, 4.3)
LIMIT, RUN = 0.30, 1.8                        # mm, D-57: smallest gap for lanes of opposite direction on longer runs


def capacitance(gap, er, step=0.005, span=4.0):
    import numpy as np
    import scipy.sparse as sp
    import scipy.sparse.linalg as sl
    height = BELOW + COPPER + ABOVE
    nx = int(span / step) + 1
    ys = np.concatenate([np.linspace(0, BELOW, int(BELOW / step) + 1), np.linspace(BELOW, BELOW + COPPER, 4)[1:],
                         np.linspace(BELOW + COPPER, height, int(ABOVE / step) + 1)[1:]])
    ny, xs = len(ys), np.arange(nx) * step - span / 2
    wire = -np.ones((ny, nx), int)
    inside = (ys >= BELOW - 1e-9) & (ys <= BELOW + COPPER + 1e-9)
    for c, x in enumerate((-gap / 2 - 2 * WIDTH - PAIR_GAP, -gap / 2 - WIDTH, gap / 2, gap / 2 + WIDTH + PAIR_GAP)):
        wire[np.ix_(inside, (xs >= x - 1e-9) & (xs <= x + WIDTH + 1e-9))] = c
    mid, dy = (ys[1:] + ys[:-1]) / 2, np.diff(ys)
    e = np.where(mid < BELOW, er[0], np.where(mid < BELOW + COPPER, er[1], er[2]))
    idx = np.arange(nx * ny).reshape(ny, nx)
    rows, cols, vals = [], [], []

    def link(a, b, g):
        for i, j, v in ((a, a, g), (b, b, g), (a, b, -g), (b, a, -g)):
            rows.append(i), cols.append(j), vals.append(v)

    for j in range(ny):
        g = (e[j - 1] * dy[j - 1] / 2 if j else 0) + (e[j] * dy[j] / 2 if j < ny - 1 else 0)
        link(idx[j, :-1], idx[j, 1:], np.full(nx - 1, g / step))
        if j < ny - 1:
            g = np.full(nx, e[j] * step / dy[j])
            g[[0, -1]] /= 2
            link(idx[j], idx[j + 1], g)
    a = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nx * ny,) * 2)
    fixed = wire >= 0
    fixed[[0, -1], :] = fixed[:, [0, -1]] = True
    free, held = np.where(~fixed.ravel())[0], np.where(fixed.ravel())[0]
    lu, c = sl.splu(a[free][:, free].tocsc()), np.zeros((4, 4))
    for k in range(4):
        v = np.zeros(nx * ny)
        v[idx[wire == k]] = 1
        v[free] = lu.solve(-(a[free][:, held] @ v[held]))
        q = a @ v
        c[:, k] = [8.8541878128e-12 * q[idx[wire == m]].sum() for m in range(4)]
    return (c + c.T) / 2


def coupling(c, l, length, freq, r=42.5):
    """Differential near-end and far-end coupling of a parallel run, every wire ends in 42.5 Ohm."""
    import numpy as np
    from scipy.linalg import expm, inv
    w, z = 2 * math.pi * freq, np.zeros((4, 4))
    m = expm(np.block([[z, 1j * w * l], [1j * w * c, z]]) * length)
    a, b, cc, d = m[:4, :4], m[:4, 4:], m[4:, :4], m[4:, 4:]
    t = inv(a + b / r + r * cc + d)
    s11, s21, dm = (a + b / r - r * cc - d) @ t, 2 * t, np.array([1, -1]) / math.sqrt(2)
    return tuple(abs(dm @ s[2:4, 0:2] @ dm) for s in (s11, s21))


def model():
    import numpy as np
    db = lambda x: 20 * math.log10(max(x, 1e-9))
    print("gap_mm,length_mm,zdiff_ohm,largest_near_end_dB_1_to_16_GHz,largest_far_end_dB_1_to_16_GHz")
    for gap in GAPS:
        c = capacitance(gap, ER)
        l = np.linalg.inv(capacitance(gap, (1, 1, 1))) / 299792458.0 ** 2
        zdiff = 2 * math.sqrt((l[0, 0] + l[1, 1] - 2 * l[0, 1]) / (c[0, 0] + c[1, 1] - 2 * c[0, 1]))
        for length in LENGTHS:
            v = [coupling(c, l, length * 1e-3, f) for f in np.arange(1e9, 16.01e9, 0.25e9)]
            print(f"{gap},{length},{zdiff:.1f},{db(max(x[0] for x in v)):.1f},{db(max(x[1] for x in v)):.1f}", flush=True)


def boards():
    """Runs where two lanes of opposite direction are closer than LIMIT for RUN mm or more."""
    import pcbnew
    root, bad = pathlib.Path(__file__).resolve().parents[2] / "hardware", 0

    def direction(net):
        """True for a signal that leaves M0 or M2, or that enters M1 or M3. Lanes side by side always lie near the same
        module, so two links have the same direction when both leave it or both enter it."""
        sender = re.match(r"AX_(M\d)_M\d_", net)
        if sender:
            return sender[1] in ("M0", "M2")
        end = re.match(r"(?:BA|BB|J2)_(M\d)_(TX|RX)", net)
        return (end[1] in ("M0", "M2")) == (end[2] == "TX")

    pair = lambda net: re.sub(r"_?[PN]$", "", net).replace("_RAW", "")
    for name in ("TorusCore_A4_Base", "TorusCore_A4_Mezz"):
        board, layers, runs, smallest = pcbnew.LoadBoard(str(root / name / f"{name}.kicad_pcb")), {}, {}, 9.0
        for t in board.GetTracks():
            if t.GetClass() == "PCB_TRACK" and re.match(r"(AX_|BA_|BB_|J2_)", t.GetNetname()):
                s, e = t.GetStart(), t.GetEnd()
                layers.setdefault(t.GetLayer(), []).append((t.GetNetname(), s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6, t.GetWidth() / 1e6))
        for layer, tracks in layers.items():
            for net, ax, ay, bx, by, w in tracks:
                length = math.dist((ax, ay), (bx, by))
                near = [o for o in tracks if pair(o[0]) != pair(net)
                        and min(o[1], o[3]) < max(ax, bx) + 1 and max(o[1], o[3]) > min(ax, bx) - 1
                        and min(o[2], o[4]) < max(ay, by) + 1 and max(o[2], o[4]) > min(ay, by) - 1]
                n = max(1, int(length / 0.05))
                for i in range(n):
                    x, y, close = ax + (bx - ax) * (i + 0.5) / n, ay + (by - ay) * (i + 0.5) / n, set()
                    for o, cx, cy, ex, ey, w2 in near:
                        dx, dy = ex - cx, ey - cy
                        q = dx * dx + dy * dy
                        u = 0 if q == 0 else max(0, min(1, ((x - cx) * dx + (y - cy) * dy) / q))
                        gap = math.hypot(x - cx - u * dx, y - cy - u * dy) - (w + w2) / 2
                        if direction(o) == direction(net):
                            smallest = min(smallest, gap)
                        elif gap < LIMIT:
                            close.add(o)
                    for o in close:
                        runs[layer, net, o] = runs.get((layer, net, o), 0) + length / n
        long = {k: v for k, v in runs.items() if v >= RUN and k[1] < k[2]}
        for (layer, net, o), v in long.items():
            print(f"  TOO CLOSE {name} {board.GetLayerName(layer)} {net} {o}: {v:.1f} mm under {LIMIT} mm")
        print(f"{name}: {len(long)} runs of {RUN} mm or more with opposite direction under {LIMIT} mm, "
              f"smallest distance between lanes of the same direction {smallest:.3f} mm")
        bad += len(long)
    return bad


if __name__ == "__main__":
    if "--boards" in sys.argv:
        sys.exit(1 if boards() else 0)
    model()
