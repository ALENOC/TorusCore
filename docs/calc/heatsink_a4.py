#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Heatsink of TorusCore-A4 with flat heat pipes (D-70): sizes, 3D heat calculation, forces and weight [MODEL][TO-VERIFY].

Two side plates with a stack of aluminium fins between them. A side plate is a row of four flat copper heat pipes along
the air, with a strip of copper on both sides. A copper block on the pipes enters the frame of every bare chip. Copper bars
of the same height reach the memory packages, two packages for each bar, and hold pipes and strips together.

The 3D model solves the heat flow in one side plate: block, solder, wall, wick and vapour of the pipes, strips, holes and
openings. The air between the fins comes from the channel formula of thermal_a4.py and warms up row by row along the card.
Both plates are alike, so no heat crosses the middle of the fins.

  python3 docs/calc/heatsink_a4.py > docs/simulations/data/heatsink_a4.txt

Takes about one minute on 12 cores and writes heatsink_a4.csv for the charts. Needs NumPy and SciPy. The sizes are also used
by hardware/scripts/build_cooling_solidcraft.py and build_heatsink_solidcraft.py. THM-1 stays open: wick, vapour, solder and
compound are assumptions on the safe side, nothing is measured.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # one core for each of the parallel calculations

import csv  # noqa: E402
import math  # noqa: E402
import multiprocessing  # noqa: E402
import pathlib  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thermal_a4 import (BASE_MM, BLOCK_MM, CHIP_W, CORE_BASE_MM, CORE_MM, COVER_MM, HEAT_TABLE, K_FIN, L_FIN_DEFAULT,  # noqa: E402
                        MEMORY_W, MODULE_W, N_FIN_DEFAULT, STACK_MM, T_FIN_DEFAULT, W_FIN_DEFAULT, check, chip_and_pad, eval_heatsink_ntu,
                        heat_split)
from thermal_sim_a4 import FAN_BY_ID, fan_spl_dba, solve_operating_point  # noqa: E402

DATA = pathlib.Path(__file__).resolve().parents[1] / "simulations" / "data"

# ---------------------------------------------------------------- sizes in mm
# x along the card from the bracket side, y from the side of the PCIe contacts, both from the corner of the heatsink
LENGTH, WIDTH = L_FIN_DEFAULT, W_FIN_DEFAULT                     # 176 x 80
CORNER_ON_CARD = (59.0, 13.8)                                     # x, y of this corner on the card
MODULE_X, MODULE_Y = (6.0, 92.0), 0.2                             # lower left corner of the two modules of one side
DIE = (12.8, 10.0)                                                # bare chip, 3D model of Axera of 2026-12-24
DIE_LOCAL = (39.30, 30.87)                                        # its centre on the module
FRAME_IN, FRAME_OUT, FRAME_OVER_DIE = 27.56, 34.40, 0.10          # metal frame around the chip
CHIP_X, CHIP_Y = tuple(x + DIE_LOCAL[0] for x in MODULE_X), MODULE_Y + DIE_LOCAL[1]
BLOCK = 24.0                                                      # square copper block, 1.8 mm inside the frame
PIPES, PIPE_W, PIPE_GAP, PIPE_L = 4, 8.3, 0.16, 174.0             # 6 mm pipes pressed flat to 2.0 mm
PIPE_ENDS = (11.5, 3.0)                                           # closed ends without vapour, turned alternately
SLOT = (14.1, 48.1)                                               # y range of the row of pipes: strips of 14.1 and 31.9 mm beside it
POST_R_HOLE = 2.85
POSTS = ((88.0, 3.85), (88.0, 52.35), (174.0, 3.85), (174.0, 53.35))
TUBE = (5.60, 3.20, 28.92)                                        # copper tubes around the screws: outside, inside, length
COIL_LOCAL = (5.40, 59.10, 17.50, 8.60)                           # room for the two tall inductors of a module: x, y, length, width
COVER_T = 0.50                                                    # copper sheet of the cover of this opening
MEMORY_LOCAL = ((14.48, 20.87), (14.48, 40.82), (64.23, 20.87), (64.23, 40.82))  # memory packages on the side of the heatsink
PAD = (12.0, 14.5, 2.0)                                           # very soft pad on each of them: 2.0 mm before it is pressed
BAR, BAR_X = (12.0, 40.0), (14.50, 64.20)                         # copper bar for two packages: size, centres on the module
BLOCK_Y = 31.0                                                    # y of the centre of all blocks and bars
CONTACT = CORE_MM + 2 * BLOCK_MM                                  # 19.00 mm between the faces of two opposite blocks
SOLDER = 0.10

# ---------------------------------------------------------------- material values in W/mK, compound in K cm2/W [MODEL][TO-VERIFY]
COPPER, SOLDER_K = 385.0, 20.0
CHOSEN = dict(plate="pipes", strip=COPPER, n=N_FIN_DEFAULT, t=T_FIN_DEFAULT, k_fin=K_FIN, pipes=PIPES, pipe_w=PIPE_W, gap=PIPE_GAP,
              ends=PIPE_ENDS, slot=SLOT, wall=0.30, wick=0.45, k_wick=20.0, k_vapour=3.0e4, block=BLOCK, compound=0.08, chip_w=CHIP_W)

# Sn42Bi58 at 100 C: shear strength, shear strength for 1000 cycles, stress for 1000 hours (NIST, Database for Solder Properties 4.0, table 1.16)
SOLDER_MPA = (15.6, 7.9, 0.9)
SWELL_C = 110.0                                                   # lowest temperature at which a flat pipe swells, design guide of a maker

QUIET, HOT = "sanace_40_9ga_x2", "mechatronics_4028_24k_x2"
POINTS = [(QUIET, 200.0, 30.0), (QUIET, 215.0, 35.0), (HOT, 200.0, 30.0), (HOT, 215.0, 35.0), (HOT, 215.0, 42.0), (HOT, 215.0, 45.0),
          (HOT, 233.0, 35.0), (HOT, 233.0, 42.0)]
NAME = {QUIET: "quiet", HOT: "hot"}


def fins(v: dict, q: float, t_in: float, watts: float) -> dict:
    return eval_heatsink_ntu(q, t_in, watts, n_fin=v["n"], t_fin_mm=v["t"], k_fin=v["k_fin"])


def cells(lines: list[float], largest: float) -> np.ndarray:
    """Edges of the cells: all given lines, with more edges between them where they are far apart."""
    p = sorted(set(round(x, 4) for x in lines))
    return np.concatenate([np.linspace(a, b, math.ceil((b - a) / largest - 1e-6) + 1)[:-1] for a, b in zip(p, p[1:])] + [p[-1:]])


def overlap(edge: np.ndarray, a: float, b: float) -> np.ndarray:
    """Length of every cell between a and b."""
    return np.clip(np.minimum(edge[1:], b) - np.maximum(edge[:-1], a), 0, None)


def unit_loads(v: dict, q: float, t_in: float = 40.0, watts: float = 215.0, dx: float = 2.0, dy: float = 0.7) -> dict:
    """Temperature rise over the inlet air for three loads: 1 W in each of the two chips, 1 W at each of the eight
    memory pads, 1 W spread evenly over the plate. The flow of the air is fixed, so any other load is a sum of them."""
    import scipy.sparse as sp
    from scipy.sparse.linalg import splu
    if v["plate"] == "pipes":
        first = (sum(v["slot"]) - v["pipes"] * v["pipe_w"] - (v["pipes"] - 1) * v["gap"]) / 2
        edges = [(first + i * (v["pipe_w"] + v["gap"]), first + i * (v["pipe_w"] + v["gap"]) + v["pipe_w"]) for i in range(v["pipes"])]
        x0, x1 = (LENGTH - PIPE_L) / 2, (LENGTH + PIPE_L) / 2
    else:                                                # one wide chamber of the same make, or solid copper
        edges, x0, x1 = ([(1.0, WIDTH - 1.0)] if v["plate"] == "chamber" else []), 1.0, LENGTH - 1.0
    xe = np.linspace(0.0, LENGTH, round(LENGTH / dx) + 1)
    side = [c + s * d / 2 for s in (-1, 1) for c, d in ((CHIP_Y, DIE[1]), (BLOCK_Y, v["block"]), (BLOCK_Y, BAR[1]))]
    ye = cells([0.0, WIDTH, *side, *(z for a, b in edges for z in (a, a + 0.3, b - 0.3, b))], dy)
    x, y, hy = (xe[1:] + xe[:-1]) / 2, (ye[1:] + ye[:-1]) / 2, np.diff(ye)
    nx, ny = len(x), len(y)
    wall, wick, vapour = (np.full((nx, ny), v["strip"]) for _ in range(3))
    row = np.full(ny, -1)
    for i, (a, b) in enumerate(edges):
        row[(y > a) & (y < b)] = i
        head, tail = v["ends"] if i % 2 else v["ends"][::-1]
        tube = np.outer((x > x0) & (x < x1), (y > a) & (y < b))
        active = np.outer((x > x0 + head) & (x < x1 - tail), (y > a + 0.3) & (y < b - 0.3))
        for layer in (wall, wick, vapour):
            layer[tube] = COPPER
        wick[active], vapour[active] = v["k_wick"], v["k_vapour"]
    for px, py in POSTS:
        hole = (x[:, None] - px) ** 2 + (y[None, :] - py) ** 2 < POST_R_HOLE**2
        for layer in (wall, wick, vapour):
            layer[hole] = 0.03
    lx, ly, ll, lw = COIL_LOCAL
    for mx in MODULE_X:                                  # the cover carries only a quarter of the metal of the plate
        window = np.outer(abs(x - mx - lx - ll / 2) < ll / 2 + COVER_T, abs(y - MODULE_Y - ly - lw / 2) < lw / 2 + COVER_T)
        for layer in (wall, wick, vapour):
            layer[window] = v["strip"] * COVER_T / BASE_MM
    block = sum(np.outer(abs(x - cx) < v["block"] / 2, abs(y - BLOCK_Y) < v["block"] / 2) for cx in CHIP_X).astype(float)
    block += sum(np.outer(abs(x - mx - bx) < BAR[0] / 2, abs(y - BLOCK_Y) < BAR[1] / 2) for mx in MODULE_X for bx in BAR_X)
    layers = [(BLOCK_MM / 2, block * COPPER)] * 2 + [(SOLDER, block * SOLDER_K), (v["wall"], wall), (v["wick"], wick),
              (BASE_MM - 2 * v["wall"] - 2 * v["wick"], vapour), (v["wick"], wick), (v["wall"], wall)]
    dz, k = np.array([a for a, _ in layers]), np.stack([b for _, b in layers], 2)
    nz, plate = len(layers), len(layers) - 5
    inside = k > 0
    ids = np.full(k.shape, -1)
    n = int(inside.sum())
    ids[inside] = np.arange(n)
    air = n + np.arange(nx * ny).reshape(nx, ny)
    size = n + nx * ny

    r = fins(v, q, t_in, watts)
    flow = r["c_air_w_k"]                                                 # heat capacity of the whole stream
    cell = dx * hy * 1e-6                                                 # m2, one value for every line of cells
    line = flow / 2 * hy / WIDTH                                          # half a stream: the other half belongs to the other plate
    joint_air = (SOLDER / SOLDER_K + 0.2 / v["k_fin"]) * 1e-3 / (dx * 1e-3) / (WIDTH * 1e-3) * flow / 2   # solder and foot of the fins
    part = 1.0 - math.exp(-1.0 / (nx / -math.log(1.0 - r["eps"]) + joint_air))

    rows, cols, vals = [], [], []

    def link(a, b, g):
        rows.extend((a, a, b, b))
        cols.extend((a, b, b, a))
        vals.extend((g, -g, g, -g))

    half = lambda m, d: d / 2 / np.where(m > 0, m, 1.0)
    wide = hy[None, :, None]
    a, b, ia, ib = k[:-1], k[1:], ids[:-1], ids[1:]
    m = (ia >= 0) & (ib >= 0)
    link(ia[m], ib[m], (wide * dz[None, None, :] * 1e-3 / (half(a, dx) + half(b, dx)))[m])
    a, b, ia, ib = k[:, :-1], k[:, 1:], ids[:, :-1], ids[:, 1:]
    m = (ia >= 0) & (ib >= 0)
    joint = np.where(row[:-1] != row[1:], 0.25 / SOLDER_K, 0.0)[None, :, None] * (np.arange(nz) >= plate)[None, None, :]
    link(ia[m], ib[m], (dx * dz[None, None, :] * 1e-3 / (half(a, wide[:, :-1]) + half(b, wide[:, 1:]) + joint))[m])   # solder between the round edges
    a, b, ia, ib = k[:, :, :-1], k[:, :, 1:], ids[:, :, :-1], ids[:, :, 1:]
    m = (ia >= 0) & (ib >= 0)
    down = cell[None, :, None] * 1e3 / (half(a, dz[None, None, :-1]) + half(b, dz[None, None, 1:]))
    link(ia[m], ib[m], down[m])
    top, al, each = ids[:, :, -1].ravel(), air.ravel(), np.tile(line * part, nx)
    rows += [top, top, al]
    cols += [top, al, al]
    vals += [each, -each, np.ones(nx * ny)]
    here, before, metal = air[:-1].ravel(), air[1:].ravel(), ids[1:, :, -1].ravel()   # the air flows from high to low x
    rows += [here, here]
    cols += [before, metal]
    vals += [np.full(len(here), part - 1.0), np.full(len(here), -part)]
    lu = splu(sp.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(size, size)), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01, options=dict(SymmetricMode=True))

    chips, pads, load = [], [], np.zeros((3, size))
    for cx in CHIP_X:
        w = np.outer(overlap(xe, cx - DIE[0] / 2, cx + DIE[0] / 2), overlap(ye, CHIP_Y - DIE[1] / 2, CHIP_Y + DIE[1] / 2))
        w /= w.sum()
        i, j = np.nonzero(w)
        np.add.at(load[0], ids[i, j, 0], w[i, j])
        chips.append((ids[i, j, 0], w[i, j]))
    for mx in MODULE_X:
        for lx, ly in MEMORY_LOCAL:
            cx, cy = mx + lx, MODULE_Y + ly
            w = np.outer(overlap(xe, cx - PAD[0] / 2, cx + PAD[0] / 2), overlap(ye, cy - PAD[1] / 2, cy + PAD[1] / 2)) * (block > 0)
            w /= w.sum()
            i, j = np.nonzero(w)
            np.add.at(load[1], ids[i, j, 0], w[i, j])
            pads.append((ids[i, j, 0], w[i, j]))
    np.add.at(load[2], ids[:, :, plate].ravel(), np.tile(hy, nx) / (nx * WIDTH))
    field = np.array([lu.solve(b) for b in load])
    contact = 1.0 / (DIE[0] * DIE[1] * 1e-6) * (dz[0] * 1e-3 / 2 / COPPER + v["compound"] * 1e-4)   # half a cell of copper, compound
    small = np.array([[*((f[i] * w).sum() + (contact if u == 0 else 0.0) for i, w in chips),
                       *(f[i].max() + (contact if u == 0 else 0.0) for i, _ in chips),
                       max((f[i] * w).sum() for i, w in pads), (f[top] * np.tile(hy, nx)).sum() / (nx * WIDTH)] for u, f in enumerate(field)])
    return dict(small=small, field=field, ids=ids, air=air, x=x, hy=hy, row=row, k=k, dz=dz, plate=plate, down=down, cell=cell, dx=dx, line=line, part=part, flow=flow)


def loads(v: dict, watts: float) -> np.ndarray:
    """W for the three unit loads."""
    chip, pad, rest = heat_split(watts)
    less = chip * (1.0 - v["chip_w"] / CHIP_W)            # designs with a smaller chip load have this heat spread over the plate
    return np.array([chip - less, pad, rest + 2 * less])


FLOWS = (4.5, 7.0, 10.0, 14.0, 19.0, 25.0)                         # CFM between the fins


def table_row(job) -> tuple:
    """One row of HEAT_TABLE. The heat capacity of the air is the one at 40 C inlet and 215 W."""
    f = unit_loads(*job)
    warmest, s = int(f["small"][0][:2].argmax()), f["small"]
    return (f["flow"], *s[:, warmest], *s[:, 4])


def point(fan: str, duty: float, watts: float, t_in: float, table, pressure: float = 1.0, n: int = N_FIN_DEFAULT) -> dict:
    """Working point with two fans of a kit, for the chosen design or for the heat table of another number of fins."""
    f = dict(FAN_BY_ID[fan], dp_max_mmh2o=FAN_BY_ID[fan]["dp_max_mmh2o"] * pressure)
    op = solve_operating_point(f, duty, t_in, watts, n_fin=n)
    op["t_chip_c"], op["t_pad_c"] = chip_and_pad(op["q_core_cfm"], t_in, watts, table=table, n_fin=n)
    return op


def duty_for(limit: float, fan: str, watts: float, t_in: float, table, n: int = N_FIN_DEFAULT) -> int | None:
    """Lowest whole percent of fan speed that keeps the chip at the limit."""
    lo, hi = 20, 101
    while lo < hi:
        mid = (lo + hi) // 2
        if mid <= 100 and point(fan, mid / 100, watts, t_in, table, n=n)["t_chip_c"] > limit:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo <= 100 else None


def at_full_speed(v: dict, fan: str, t_in: float) -> tuple:
    """Job for chips_at: this design with the fans at full speed and 215 W."""
    q = solve_operating_point(FAN_BY_ID[fan], 1.0, t_in, 215.0, n_fin=v["n"], t_fin_mm=v["t"], k_fin=v["k_fin"])["q_core_cfm"]
    return v, q, t_in, 215.0


def chips_at(job) -> tuple[float, float]:
    """Direct solution: chip at the bracket side and chip at the fan side."""
    v, _, t_in, watts, *_ = job
    f = unit_loads(*job)
    return tuple(float(x) for x in t_in + loads(v, watts) @ f["small"][:, :2])


def details(v: dict, q: float, watts: float, t_in: float) -> dict:
    """Whole temperature field at one point, with the heat in the pipes."""
    f = unit_loads(v, q, t_in, watts)
    t = t_in + loads(v, watts) @ f["field"]
    ids, plate = f["ids"], f["plate"]
    flux = f["down"][:, :, plate] * (t[ids[:, :, plate]] - t[ids[:, :, plate + 1]]) / f["cell"][None, :] / 1e4
    wick = f["k"][:, :, plate + 1] == v["k_wick"]
    vapour = t[ids[:, :, plate + 2]]
    flat = f["k"][:, :, plate + 2] == v["k_vapour"]
    along = (flat[:-1] & flat[1:]) * (vapour[:-1] - vapour[1:]) * v["k_vapour"] * f["hy"][None, :] * f["dz"][plate + 2] * 1e-3 / f["dx"]
    pipe = [float(abs((along * (f["row"] == i)).sum(1)).max()) for i in range(f["row"].max() + 1)]
    top, air = t[ids[:, :, -1]], t[f["air"]]
    metal = f["hy"] * (f["k"][:, :, -1] > 1.0)                    # the holes of the posts are not part of the plate
    out = (f["line"] * (air[0] * (1 - f["part"]) + f["part"] * top[0] - t_in)).sum() * 2
    return dict(x=f["x"], plate=(top * metal).sum(1) / metal.sum(1), air=air @ f["hy"] / WIDTH, flux=float(np.where(wick, flux, 0).max()), pipe=pipe, heat=float(out))


def forces() -> dict:
    """Springs at the two posts between the modules. The force on the two chips and on the eight pads of one side must balance."""
    die, pad = DIE[0] * DIE[1], PAD[0] * PAD[1]
    y_pads = MODULE_Y + sum(ly for _, ly in MEMORY_LOCAL) / 4
    chip, soft = 0.20 * die, 0.03 * pad                           # N at 0.20 MPa on a chip and 0.03 MPa on a pad
    total = 2 * chip + 8 * soft
    y = (2 * chip * CHIP_Y + 8 * soft * y_pads) / total
    lower = (POSTS[1][1] - y) / (POSTS[1][1] - POSTS[0][1])
    return dict(chip=chip, pad=soft, total=total, lower=total * lower, upper=total * (1 - lower), old=0.24 * 35**2, old_mpa=0.24 * 35**2 / die)


def joints() -> dict:
    """What holds a pipe, and the load on the solder, in N, mm and MPa [MODEL].

    Pipes, strips, blocks and bars are all copper and grow alike. Only the aluminium fins grow more than the plates: the force this
    needs enters at the two ends of every fin, over the length where foot and fin give way (shear lag of two bars).
    """
    pitch = (WIDTH - T_FIN_DEFAULT) / (N_FIN_DEFAULT - 1)
    foot, flat = pitch - T_FIN_DEFAULT, PIPE_W - BASE_MM          # width of a folded foot, flat width of a pressed pipe
    inside, outside = flat * PIPE_L * foot / pitch, 4 * BAR[0] * flat      # solder of one pipe to the fins and to the four bars
    ring = 2 * len(POSTS) * math.pi * TUBE[0] * BASE_MM           # solder of the four tubes in both plates
    grams, pipe = weight()["total"], weight()["8 flat heat pipes"] / 8
    shock = 50 * 9.81e-3                                          # N per gram at 50 g
    half = (STACK_MM - 2 * SOLDER) / 2
    fin, plate = 69e3 * T_FIN_DEFAULT * (half + foot), 117e3 * BASE_MM * pitch          # stiffness of half a fin and of its share of a plate, N
    give = foot * 12e3 / SOLDER, 3 * 26e3 * T_FIN_DEFAULT / half  # solder layer and web of the fin in shear, N/mm2
    k, both = 1 / (1 / give[0] + 1 / give[1]), 1 / fin + 1 / plate
    force = (23.6e-6 - 16.9e-6) * 60.0 / both                     # for a change of 60 C
    return dict(inside=inside, outside=outside, pipe=pipe * shock / (inside + outside), ring=ring, tubes=grams * shock / ring, rest=grams * 9.81e-3 / ring,
                fin=force / (foot / math.sqrt(k * both)))


def weight() -> dict:
    """Grams of the parts of one heatsink."""
    holes = 2 * len(POSTS) * math.pi * POST_R_HOLE**2 * BASE_MM
    openings = 4 * (COIL_LOCAL[2] + 2 * COVER_T) * (COIL_LOCAL[3] + 2 * COVER_T) * BASE_MM
    strips = 2 * (WIDTH - SLOT[1] + SLOT[0]) * LENGTH * BASE_MM - holes - openings
    pipe = (PIPE_L - 13.5) * 0.08 + 1.14                          # 6 mm pipe with wick and water, design guide of a maker
    pitch = (WIDTH - T_FIN_DEFAULT) / (N_FIN_DEFAULT - 1)
    fin = (STACK_MM - 2 * SOLDER + 2 * (pitch - T_FIN_DEFAULT)) * T_FIN_DEFAULT * LENGTH
    long, wide = COIL_LOCAL[2] + 2 * COVER_T, COIL_LOCAL[3] + 2 * COVER_T
    cover = (long * wide + 2 * (long + wide) * (COVER_MM - BASE_MM)) * COVER_T
    g = {"8 flat heat pipes": 8 * pipe, "4 copper strips": strips * 8.96e-3, f"{N_FIN_DEFAULT} aluminium fins": N_FIN_DEFAULT * fin * 2.71e-3,
         "4 chip blocks": 4 * BLOCK**2 * BLOCK_MM * 8.96e-3, "8 memory bars": 8 * BAR[0] * BAR[1] * BLOCK_MM * 8.96e-3, "4 covers": 4 * cover * 8.96e-3,
         "4 copper tubes": 4 * math.pi / 4 * (TUBE[0] ** 2 - TUBE[1] ** 2) * TUBE[2] * 8.96e-3, "solder": 2 * LENGTH * WIDTH * SOLDER * 8.7e-3}
    return dict(g, total=sum(g.values()))


def main() -> None:
    print("1. Sizes of the heatsink, mm")
    print(f"  outside {LENGTH:.0f} x {WIDTH:.0f} x {CORE_MM:.1f}, lower face {CORE_BASE_MM:.3f} over the back of PCB-A, {CONTACT:.2f} between two opposite contact faces")
    print(f"  {2 * PIPES} heat pipes {BASE_MM:.1f} x {PIPE_W} x {PIPE_L:.0f}, strips {SLOT[0]:.1f} and {WIDTH - SLOT[1]:.1f} wide")
    print(f"  4 chip blocks {BLOCK:.0f} x {BLOCK:.0f} x {BLOCK_MM:.2f}, 8 memory bars {BAR[0]:.0f} x {BAR[1]:.0f} x {BLOCK_MM:.2f}, all faces of one side in one plane")
    gap = (WIDTH - N_FIN_DEFAULT * T_FIN_DEFAULT) / (N_FIN_DEFAULT - 1)
    print(f"  {N_FIN_DEFAULT} aluminium fins of {T_FIN_DEFAULT:.2f}, {gap:.2f} apart, in a stack of {STACK_MM:.1f}")

    build = {"copper fins": dict(k_fin=385.0), "3 pipes in each plate": dict(pipes=3), "aluminium strips": dict(strip=200.0),
             "vapour chambers": dict(plate="chamber", ends=(1.0, 1.0)), "solid copper plates": dict(plate="solid")}
    doubt = {"weak heat pipes": dict(k_wick=15.0, k_vapour=1.0e4), "good heat pipes": dict(k_wick=40.0, k_vapour=1.0e5),
             "compound twice as thick": dict(compound=0.16), "chip 38 W of 52 W": dict(chip_w=38.0)}
    count = {f"{n} fins": dict(n=n) for n in range(44, 61, 2) if n != N_FIN_DEFAULT}
    names = {"chosen": {}, **build, **doubt, **count}
    jobs = [(CHOSEN, 16.3, 35.0, 215.0, 1.0, 0.5), (CHOSEN, 16.3, 35.0, 215.0), (dict(CHOSEN, plate="solid"), 16.3, 35.0, 215.0)]
    jobs += [at_full_speed(dict(CHOSEN, **change), *kit) for change in names.values() for kit in ((QUIET, 35.0), (HOT, 45.0))]
    fewer = (44, 48)                                                # fins: quieter with little heat, compared in section 6
    with multiprocessing.Pool(min(12, os.cpu_count() or 1)) as pool:
        direct = pool.map_async(chips_at, jobs, 1)
        rows = pool.map(table_row, [(dict(CHOSEN, n=n), q) for n in (N_FIN_DEFAULT, *fewer) for q in FLOWS], 1)
        direct = direct.get()
    heat_table, *others = [rows[i:i + len(FLOWS)] for i in range(0, len(rows), len(FLOWS))]
    fine, direct = [direct[i] for i in (1, 0, 2)], [max(c) for c in direct[3:]]
    table = [["kind", "name", "x_mm", "value", "value2"]]

    print("\n2. Heat table of the other scripts (HEAT_TABLE in thermal_a4.py)")
    print("  W/K of the air | chip: K for 1 W in each chip, at each pad, spread | copper under the warmest pad: the same")
    for row in heat_table:
        print("    (" + ", ".join(f"{v:.4f}" for v in row) + "),")
    check("HEAT_TABLE in thermal_a4.py is up to date", len(HEAT_TABLE) == len(heat_table)
          and all(abs(a - b) <= 2e-4 for x, y in zip(HEAT_TABLE, heat_table) for a, b in zip(x, y)))
    table_chip = chip_and_pad(16.3, 35.0, 215.0)[0]
    print(f"  16.3 CFM, 215 W, 35 C air: chip {max(fine[0]):.2f} C directly, {max(fine[1]):.2f} C with smaller cells, {table_chip:.2f} C from the table")
    check("Table and cell size change the result by less than 0.3 K", max(abs(max(f) - table_chip) for f in fine[:2]) <= 0.3)

    print("\n3. Hottest chip with the fans of the card, limit 80 C on the surface of the chip")
    print("  kit   |   W | air C | full speed: CFM | chip C | copper at the memory C | fan for 80 C | dBA | fan for 78 C | dBA")
    for fan, watts, t_in in POINTS:
        p = point(fan, 1.0, watts, t_in, heat_table)
        speed = [duty_for(x, fan, watts, t_in, heat_table) for x in (80.0, 78.0)]
        cells_ = [(f"{d}%", f"{fan_spl_dba(FAN_BY_ID[fan], d / 100):.1f}") if d else ("no", "-") for d in speed]
        print(f"  {NAME[fan]:5s} | {watts:3.0f} | {t_in:5.0f} | {p['q_tot_cfm']:15.1f} | {p['t_chip_c']:6.1f} | {p['t_pad_c']:22.1f} |"
              f" {cells_[0][0]:>12s} | {cells_[0][1]:>4s} | {cells_[1][0]:>12s} | {cells_[1][1]:>4s}")
        check(f"{NAME[fan]} kit, {watts:.0f} W, {t_in:.0f} C air: chip <= 80 C at full speed", p["t_chip_c"] <= 80.0, f"{p['t_chip_c']:.1f} C")

    full = [point(QUIET, 1.0, 215.0, 35.0, heat_table)["t_chip_c"], point(HOT, 1.0, 215.0, 45.0, heat_table)["t_chip_c"]]

    def line(name: str) -> None:                          # difference of two direct solutions, added to the value from the table
        i = 2 * list(names).index(name)
        a, b = (full[k] + direct[i + k] - direct[k] for k in (0, 1))
        print(f"  {name:24s} | {a:22.1f} | {b:20.1f}")
        table.append(["design", name, "", f"{a:.2f}", f"{b:.2f}"])

    for title, group in (("4. Other ways to build it", build), ("5. What is not known yet", doubt), ("6. Number of fins", count)):
        print(f"\n{title}: hottest chip at full fan speed, C")
        print("  design                   | quiet kit, 215 W, 35 C | hot kit, 215 W, 45 C")
        order = ["chosen", *group] if group is not count else sorted([*group, "chosen"], key=lambda s: N_FIN_DEFAULT if s == "chosen" else int(s.split()[0]))
        for name in order:
            line(name)
    weak = [point(f, 1.0, 215.0, t, heat_table, pressure=0.9)["t_chip_c"] for f, t in ((QUIET, 35.0), (HOT, 45.0))]
    print(f"  chosen, with 10% less pressure from the fans: {weak[0]:.1f} C and {weak[1]:.1f} C")
    print("  fins | 120 W, 30 C air, quiet kit: fan for a chip at 78 C | dBA | 233 W, 42 C air, hot kit at full speed: chip C")
    for n, rows in zip((*fewer, N_FIN_DEFAULT), (*others, heat_table)):
        duty = duty_for(78.0, QUIET, 120.0, 30.0, rows, n)
        print(f"  {n:4d} | {f'{duty}%':>49s} | {fan_spl_dba(FAN_BY_ID[QUIET], duty / 100):.1f} | {point(HOT, 1.0, 233.0, 42.0, rows, n=n)['t_chip_c']:.1f}")

    print("\n7. Along the card: 16.3 CFM between the fins, 215 W, 35 C air")
    for name, v, chips in (("heat pipes", CHOSEN, fine[0]), ("solid copper", dict(CHOSEN, plate="solid"), fine[2])):
        d = details(v, 16.3, 215.0, 35.0)
        print(f"  {name}: chips {chips[1]:.1f} C (fan side) and {chips[0]:.1f} C (bracket side), heat in the air {d['heat']:.1f} W")
        for x, a, b in zip(d["x"], d["plate"], d["air"]):
            table.append(["along", name, f"{x + CORNER_ON_CARD[0]:.0f}", f"{a:.2f}", f"{b:.2f}"])
        for x, c in zip(CHIP_X, chips):
            table.append(["chip", name, f"{x + CORNER_ON_CARD[0]:.1f}", f"{c:.4f}", ""])
        check("The air takes the heat of the modules", abs(d["heat"] - 215.0) < 0.1)
        if name == "heat pipes":
            print(f"  one pipe carries at most {max(d['pipe']):.1f} W along its length (a maker lists 33 W for this size), highest heat flow into a wick {d['flux']:.1f} W/cm2")
            check("Heat of one pipe <= 75% of 33 W", max(d["pipe"]) <= 0.75 * 33.0)
            check("Heat flow into a wick <= 25 W/cm2", d["flux"] <= 25.0)

    f = forces()
    print("\n8. Forces on one side of the heatsink, N")
    print(f"  {f['chip']:.0f} N on each bare chip (0.20 MPa), {f['pad']:.0f} N on each of eight soft pads (0.03 MPa), together {f['total']:.0f} N")
    print(f"  springs only at the two posts between the modules (x = {POSTS[0][0] + CORNER_ON_CARD[0]:.0f} mm on the card): {f['lower']:.0f} N at the PCIe side, {f['upper']:.0f} N at the other")
    print(f"  the pressure planned before (0.24 MPa on 35 x 35 mm, {f['old']:.0f} N) would be {f['old_mpa']:.1f} MPa on a bare chip")

    j = joints()
    print("\n9. How the pipes are held: solder Sn42Bi58, melts at 138 C")
    print(f"  one pipe: {j['inside']:.0f} mm2 of solder to the feet of the fins, {j['outside']:.0f} mm2 to the four memory bars, strips or pipes on both sides")
    print(f"  shock of 50 g: {j['pipe']:.3f} MPa on the solder of a pipe, {j['tubes']:.1f} MPa on the solder of the four tubes ({j['rest']:.3f} MPa at rest)")
    print(f"  60 C warmer or colder: {j['fin']:.1f} MPa at the ends of the aluminium fins, nothing between the copper parts")
    print(f"  strength of this solder at 100 C: {SOLDER_MPA[0]} MPa for a short time, {SOLDER_MPA[1]} MPa for 1000 cycles, {SOLDER_MPA[2]} MPa for 1000 hours")
    check("A shock of 50 g loads the solder with <= 1/5 of its strength at 100 C", max(j["pipe"], j["tubes"]) <= SOLDER_MPA[0] / 5, f"{max(j['pipe'], j['tubes']):.1f} MPa")
    check("Warm and cold 1000 times: solder of the fins <= its strength for 1000 cycles at 100 C", j["fin"] <= SOLDER_MPA[1], f"{j['fin']:.1f} MPa")
    check("Weight at rest <= 1/5 of the strength for 1000 hours at 100 C", j["rest"] <= SOLDER_MPA[2] / 5, f"{j['rest']:.3f} MPa")
    check(f"Flat pipes swell from {SWELL_C:.0f} C if nothing holds them: copper at least 25 C cooler at the limit of the chips", 80.0 <= SWELL_C - 25, "80 C")

    print("\n10. Weight, g")
    for name, g in weight().items():
        print(f"  {name:22s} {g:6.1f}")
    with open(DATA / "heatsink_a4.csv", "w", newline="", encoding="utf-8") as out:
        csv.writer(out, lineterminator="\n").writerows(table)
    print("\n[MODEL] THM-1 stays open: nothing is measured yet.")


if __name__ == "__main__":
    main()
