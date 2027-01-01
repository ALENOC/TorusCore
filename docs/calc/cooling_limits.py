#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Limits of the two fan kits (D-48): bare chips and memory of the modules [MODEL][TO-VERIFY] (THM-1 open).

Each module has memory packages on both faces of its board. Those towards the heatsink meet its copper bars, through soft pads.
Those on the other face touch a backplate, through windows in the carrier board. This script calculates the heat flow along
the three layers of each side of the card: module boards, carrier board, backplate. Chip and plate temperatures come from
thermal_sim_a4.py. The stress case is an example with worse parts. It shows how much room is left, it is not a tolerance.

  python3 docs/calc/cooling_limits.py > docs/simulations/data/cooling_limits.csv
  python3 docs/calc/cooling_limits.py --check           lists what the memory temperature depends on
"""
import csv
import sys

import numpy as np

from thermal_a4 import MEMORY_W, SOC_MM, SOC_TIM_MM, SOCKET_MM, heat_split
from thermal_sim_a4 import FAN_BY_ID, HOT, QUIET, fan_power_w, fan_spl_dba, solve_operating_point

KITS = [  # kit, W into the heatsink, inlet air C, fan %: lowest speed that keeps the chips at 78 C, full speed with air of 42 C and more
    ("quiet", QUIET, [(200, 30, 75), (215, 35, 93)]),
    ("hot", HOT, [(200, 30, 57), (215, 35, 71), (233, 35, 77), (215, 42, 100), (233, 42, 100), (200, 45, 100), (215, 45, 100)]),
]
LIMIT = 80.0    # C, for chips and memory
# One side of the card, mm: x and y of the carrier board, of the backplate, and of the modules M0/M2 and M1/M3
BOARD = {"A": (0.0, 312.0, 0.0, 111.0), "B": (63.0, 308.0, 13.0, 111.0)}
PLATE = {"A": (2.0, 310.0, 13.0, 109.5), "B": (63.0, 308.0, 13.0, 111.0)}
MODULES, MODULE = ((65.0, 14.0), (151.0, 14.0)), 78.0
MEMORY = ((14.48, 20.87), (14.48, 40.82), (64.23, 20.87), (64.23, 40.82))   # centres on the module, the same on both faces
PACKAGE, CHIP_CARRIER = (12.4, 15.0), (39.3, 30.87, 35.0)                    # memory package; x, y and size of the chip package
CHIP_RISE = (1.0, 0.93)        # the chip next to the bracket is the warmest, the other one has 93% of its rise (heatsink_a4.py)
CONVERTERS = ((96.0, 96.0), (157.0, 96.0))
MEMORY_H_ABOVE, MEMORY_H_BELOW = 1.067, 1.062
BASE = dict(
    module=0.05,          # W/K along a square of the module board: 1.6 mm with 30 W/mK
    carrier=0.04,         # the same for the carrier board: eight copper layers, 0.16 mm together, 60% filled
    plate=dict(A=0.167, B=0.224),   # aluminium 1.00 mm and 1.34 mm
    pins=0.33,            # W/K of the 666 contacts of one module
    chip=4.0,             # K/W from the chip through its package into the module board
    ball=8.0,             # K/W from a memory package into the module board
    film=dict(A=0.027 / 1.45e-3 + 5.0, B=1.0 / (0.05e-3 / 0.15 + 0.01e-3 / 0.027)),  # W/m2K between carrier and backplate
    gap=0.027 / 1.013e-3 + 5.0,     # W/m2K between module and carrier, air
    still=12.0,           # W/m2K on the outer face of the backplate, still air at inlet temperature
    leak=15.0,            # W/m2K of the slow air between carrier and duct, 3 K warmer than the inlet
    converter=2.0,        # W of each converter that reach the backplate
    contact=0.50,         # K/W of the two faces of a memory pad
)
# K/W of the pads: 6 W/mK. Above: 2.0 mm pad of 12 x 14.5 mm on a copper bar as high as the chip block. Below: 1.0 mm pad of
# 11 x 14 mm on a raised block of aluminium
PAD_ABOVE = (SOC_TIM_MM + SOC_MM - MEMORY_H_ABOVE) * 1e-3 / (12.0 * 14.5e-6 * 6.0)
PAD_BELOW = {s: (SOCKET_MM - MEMORY_H_BELOW + 0.81) * 1e-3 / (11.0 * 14.0e-6 * 6.0) + h * 1e-3 / (11.0 * 14.0e-6 * 167.0) for s, h in (("A", 2.38), ("B", 0.89))}


def side(name: str, v: dict, d: float = 2.0) -> np.ndarray:
    """Rise of the 8 packages below and the 8 above the module boards: for 1 K of the chips, 1 K of the heatsink plate, full load."""
    import scipy.sparse as sp
    from scipy.sparse.linalg import splu
    x0, x1, y0, y1 = BOARD[name]
    nx, ny = round((x1 - x0) / d), round((y1 - y0) / d)
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    x, y = np.meshgrid(x0 + (np.arange(nx) + 0.5) * dx, y0 + (np.arange(ny) + 0.5) * dy, indexing="ij")
    cell, n = dx * dy * 1e-6, nx * ny
    ids = np.arange(3 * n).reshape(3, nx, ny)
    near = lambda px, py, w, h: (abs(x - px) < w / 2) & (abs(y - py) < h / 2)
    turn = lambda lx: MODULE - lx if name == "B" else lx                     # the modules of PCB-B look down
    module = sum(near(mx + MODULE / 2, my + MODULE / 2, MODULE, MODULE) for mx, my in MODULES).astype(bool)
    a, b, c, e = PLATE[name]
    plate = (x > a) & (x < b) & (y > c) & (y < e)
    places = [near(mx + turn(lx), my + ly, *PACKAGE) for mx, my in MODULES for lx, ly in MEMORY]
    window = np.logical_or.reduce(places)
    size = 3 * n + 16
    rows, cols, vals, diag, load = [], [], [], np.zeros(size), np.zeros((3, size))

    def link(i, j, g):
        i, j, g = (np.ravel(k) for k in np.broadcast_arrays(i, j, g))
        rows.extend((i, j))
        cols.extend((j, i))
        vals.extend((-g, -g))
        np.add.at(diag, i, g)
        np.add.at(diag, j, g)

    def fixed(i, g, case=None, rise=1.0):
        i, g = (np.ravel(k) for k in np.broadcast_arrays(i, g))
        np.add.at(diag, i, g)
        if case is not None:
            np.add.at(load[case], i, g * rise)

    for layer, sheet in enumerate((np.where(module, v["module"], 0.0), np.full((nx, ny), v["carrier"]), np.where(plate, v["plate"][name], 0.0))):
        for p, q, shape in ((np.s_[:-1, :], np.s_[1:, :], dy / dx), (np.s_[:, :-1], np.s_[:, 1:], dx / dy)):
            link(ids[layer][p], ids[layer][q], np.where(sheet[p] * sheet[q] > 0, v_mean(sheet[p], sheet[q]) * shape, 0.0))
    under = module & ~window
    link(ids[0], ids[1], np.where(under, v["gap"] * cell + 2 * v["pins"] / under.sum(), 0.0))
    link(ids[1], ids[2], np.where(plate & ~window, v["film"][name] * cell, 0.0))
    fixed(ids[2], np.where(plate, v["still"] * cell, 0.0))
    fixed(ids[1], np.where(~module & (y < 95.0) & (y > 12.8) & (x > 59.0), v["leak"] * cell, 0.0), 2, 3.0)
    for (mx, my), rise in zip(MODULES, CHIP_RISE):
        s = near(mx + turn(CHIP_CARRIER[0]), my + CHIP_CARRIER[1], CHIP_CARRIER[2], CHIP_CARRIER[2])
        fixed(ids[0][s], np.full(s.sum(), 1.0 / v["chip"] / s.sum()), 0, rise)
    for px, py in CONVERTERS:
        s = near(px, py, 18.0, 18.0)
        np.add.at(load[2], ids[2][s], v["converter"] / s.sum())
    for k, s in enumerate(places):
        below, above, m = 3 * n + k, 3 * n + 8 + k, s.sum()
        load[2][[below, above]] += MEMORY_W
        link(ids[0][s], np.full(m, below), np.full(m, 1.0 / v["ball"] / m))
        link(ids[0][s], np.full(m, above), np.full(m, 1.0 / v["ball"] / m))
        link(ids[2][s], np.full(m, below), np.full(m, 1.0 / (PAD_BELOW[name] + v["contact"]) / m))
        fixed(np.array([above]), np.array([1.0 / (PAD_ABOVE + v["contact"])]), 1)
    diag[diag == 0] = 1.0
    every = np.arange(size)
    matrix = sp.csc_matrix((np.concatenate([*vals, diag]), (np.concatenate([*rows, every]), np.concatenate([*cols, every]))), shape=(size, size))
    lu = splu(matrix)
    return np.array([lu.solve(f)[3 * n:] for f in load])


def v_mean(a, b):
    """Two half cells in a row."""
    return 2.0 * a * b / np.maximum(a + b, 1e-12)


def memory(rises: list, chip: float, pad: float, t_in: float, watts: float) -> tuple[float, float]:
    """Warmest package below and above the module boards, C. The plate is taken as warm as at its warmest pad (safe side)."""
    share = heat_split(watts)[1] / MEMORY_W
    t = [t_in + (chip - t_in) * r[0] + (pad - t_in) * r[1] + share * r[2] for r in rises]
    return max(x[:8].max() for x in t), max(x[8:].max() for x in t)


def at(fan: dict, duty: float, watts: float, t_in: float, rises: list, compound: float = 0.0) -> tuple:
    """compound: more resistance between chip and block, K cm2/W."""
    op = solve_operating_point(fan, duty, t_in, watts)
    chip = op["t_chip_c"] + heat_split(watts)[0] * compound / (1.28 * 1.00)
    return (op["q_tot_cfm"], chip, *memory(rises, chip, op["t_pad_c"], t_in, watts))


def main() -> None:
    rises = [side(s, BASE) for s in "AB"]
    if "--check" in sys.argv:
        print("Hot kit at full speed, 215 W, 45 C air: warmest memory below and above the modules, C")
        for text, change in (("as calculated", {}), ("cells of 3 mm", None), ("more still air behind the card, 8 W/m2K", dict(still=8.0)), ("slow air behind the card, 20 W/m2K", dict(still=20.0)),
                             ("module board with twice the copper", dict(module=0.10)), ("memory joined worse to its board, 15 K/W", dict(ball=15.0)),
                             ("memory joined better, 5 K/W", dict(ball=5.0)), ("poor contact of the pads, 0.75 K/W", dict(contact=0.75)), ("chip joined worse to its board, 8 K/W", dict(chip=8.0))):
            r = [side(s, BASE, 3.0) for s in "AB"] if change is None else [side(s, dict(BASE, **change)) for s in "AB"]
            _, _, below, above = at(FAN_BY_ID[HOT], 1.0, 215, 45, r)
            print(f"  {text:42s} {below:5.1f}  {above:5.1f}")
        return
    stress = [side(s, dict(BASE, contact=0.75)) for s in "AB"]
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["kit", "W", "inlet_C", "fan_pct", "case", "total_CFM", "chip_C", "memory_below_C", "memory_above_C", "dBA", "fan_W", "lowest_fan_pct_80C"])
    for kit, fan_id, points in KITS:
        fan = FAN_BY_ID[fan_id]
        for watts, t_in, pct in points:
            for case, pressure, r, compound in (("normal", 1.0, rises, 0.0), ("stress", 0.9, stress, 0.08)):
                this = dict(fan, dp_max_mmh2o=fan["dp_max_mmh2o"] * pressure)
                result = at(this, pct / 100, watts, t_in, r, compound)
                lowest = next((d for d in range(20, 101) if max(at(this, d / 100, watts, t_in, r, compound)[1:]) <= LIMIT), "none")
                out.writerow([kit, watts, t_in, pct, case, *(f"{x:.2f}" for x in result), f"{fan_spl_dba(fan, pct / 100):.1f}",
                              f"{fan_power_w(fan, pct / 100):.1f}", lowest])


if __name__ == "__main__":
    main()
