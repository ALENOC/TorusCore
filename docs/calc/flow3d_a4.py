#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""3D air flow through the duct of TorusCore-A4 Rev. 1.8 [MODEL][TO-VERIFY].

The solid parts come from the CAD command list (hardware/mechanical/toruscore_a4_cooling.json), so the
flow sees the real ducts, the real bracket with its grille and the two slot openings of the PC
case. D3Q19 lattice Boltzmann on 0.9 mm cells, constant eddy viscosity of the 2D model plus Smagorinsky.
The fins are a porous block with the pressure drop of thermal_a4.py. Fans: uniform axial flow in the open
ring, optional solid-body swirl. The result is a picture of the flow and a cross-check of the exit loss, not a validated
CFD study: THM-1 stays open.

Needs NumPy and gcc. Writes flow3d.npz (geometry, mean velocity, pressure, temperature).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import pathlib
import subprocess
import sys
import tempfile
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thermal_a4 import (FIN_HEIGHT_MM, N_FIN_DEFAULT, POCKET_FRAC_W_DEFAULT, VENT_CASE_SLOTS_MM, VENT_UNEVEN,
                        air_props, eval_heatsink_ntu, exit_loss_mmh2o, vent_areas_mm2, vent_holes)

HERE = pathlib.Path(__file__).resolve().parent
CAD = HERE.parents[1] / "hardware" / "mechanical" / "toruscore_a4_cooling.json"
DX = 0.9                                    # mm: every bar of the grille is one cell wide
LO = np.array([-32.4, 14.05 - 0.9 * 13, -5.4])
HI = np.array([315.0, 108.0, 42.0])
SHAPE = tuple(np.ceil((HI - LO) / DX).astype(int).tolist())
CFM = 4.71947e-4
Q_TOT, T_IN, P_HEAT = 25.0, 45.0, 215.0
FANS_YZ = ((33.5, 17.45), (74.5, 17.45))
R_HUB, R_BORE = 9.6, 18.0
CORE = ((59.0, 235.0), (13.8, 93.8), (9.74, 22.74))     # between the two plates of the heatsink
Z_FLOOR = 8.34                                          # floor of the plastic duct
SKIP = ("Fin_", "Tube_", "Fan_4028", "Intake_Bellmouth", "J_", "Socket", "Bridge", "Harness", "M25", "Standoff", "Spacer", "Film")
X, Y, Z = (LO[k] + DX * (np.arange(SHAPE[k]) + 0.5) for k in range(3))


def span(k: int, a: float, b: float) -> slice:
    """Cells between two planes, at least one: a 0.8 mm wall never disappears."""
    i = int(np.floor((a - LO[k]) / DX + 0.5))
    j = max(i + 1, int(np.floor((b - LO[k]) / DX + 0.5)))
    return slice(max(i, 0), max(min(j, SHAPE[k]), 0))


def inside(px, pz, poly) -> np.ndarray:
    hit = np.zeros(np.broadcast(px, pz).shape, bool)
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        if z0 != z1:
            hit ^= ((z0 > pz) != (z1 > pz)) & (px < (x1 - x0) * (pz - z0) / (z1 - z0) + x0)
    return hit


def solids() -> np.ndarray:
    """Replay the CAD commands on the grid."""
    bodies: dict[str, np.ndarray] = {}
    sketch: dict = {}
    active = ""
    for cmd in json.loads(CAD.read_text(encoding="utf-8")):
        c, p = cmd["command"], cmd["params"]
        if c == "sketch.create":
            active = p["name"]
            sketch[active] = {"plane": p["plane"]}
        elif c == "sketch.line":
            sketch[active]["poly"] = [tuple(q) for q in p["points"]]
        elif c not in ("solid.box", "solid.cylinder", "solid.extrude"):
            continue
        else:
            if p["operation"] == "join" and p["targets"][0].startswith("SSD_Heatsink") and p.get("width", 9.0) < 1.0:
                continue                          # fins 2.7 mm apart: only three cells, their drag is in thermal_a4.py (SSD_FIN_PA)
            m = np.zeros(SHAPE, bool)
            if c == "solid.box":
                o, d = p["corner"], (p["length"], p["width"], p["height"])
                m[tuple(span(k, o[k], o[k] + d[k]) for k in range(3))] = True
            elif c == "solid.cylinder":
                ax = "XYZ".index(p["axis"])
                a, b = [k for k in range(3) if k != ax]
                g = (X, Y, Z)
                disc = (g[a][:, None] - p["base"][a]) ** 2 + (g[b][None] - p["base"][b]) ** 2 < p["radius"] ** 2
                s = [slice(None)] * 3
                s[ax] = span(ax, p["base"][ax], p["base"][ax] + p["height"])
                m[tuple(s)] = np.expand_dims(disc, ax)
            elif "poly" in sketch[p["sketch"]]:
                sk = sketch[p["sketch"]]
                y1 = sk["plane"]["origin"][1]
                area = np.zeros((SHAPE[0], SHAPE[2]), bool)
                for dz in (-0.35, 0.0, 0.35):    # thin sloped walls stay closed
                    area |= inside(X[:, None], Z[None] + dz, sk["poly"])
                m[:, span(1, y1 - p["distance"], y1), :] = area[:, None, :]
            else:
                continue                          # fan blades and the grille, see below
            if p["operation"] in ("new", "join"):
                name = p.get("body_name") or p["targets"][0]
                if not name.startswith(SKIP):
                    bodies[name] = bodies.get(name, np.zeros(SHAPE, bool)) | m
            else:
                for t in p["targets"]:
                    if t in bodies:
                        bodies[t] &= ~m
    out = np.zeros(SHAPE, bool)
    for y0, y1, z0, z1 in vent_holes():
        bodies["PCIe_DualSlot_Bracket"][:, span(1, y0, y1), span(2, z0, z1)] = False
    for name, m in bodies.items():
        out |= m
        # Sealed duct: what lies under its floor or over its roof is not part of the main stream
        if name.startswith(("Plenum_Floor", "Exh_Floor", "Exh_SW_Floor")):
            out |= np.flip(np.maximum.accumulate(np.flip(m, 2), 2), 2)
        elif name.startswith(("Plenum_Roof", "Plenum_KO_Canopy", "Plenum_Tail_TopCap", "Exh_Roof")):
            out |= np.maximum.accumulate(m, 2)
    # Rear panel of the PC case, 1 mm, open only at the two slots
    panel = np.ones((SHAPE[1], SHAPE[2]), bool)
    for a, b in VENT_CASE_SLOTS_MM:
        panel[span(1, 10.2, 100.1), span(2, a, b)] = False
    out[span(0, -2.5, -1.5)] |= panel
    return out


def build():
    solid = solids()
    flow = ~solid
    inside_card = X > -1.5
    # Only the duct counts inside the card; what lies around it is closed
    keep = np.zeros(SHAPE, bool)
    keep[span(0, -1.6, 340), span(1, 13.6, 99.8), span(2, 1.7, 34.0)] = True
    flow &= keep | ~inside_card[:, None, None]
    fins = np.zeros(SHAPE, bool)
    fins[:, span(1, *CORE[1]), span(2, *CORE[2])] = True
    flow &= fins | ~((X > CORE[0][0]) & (X < 236.0))[:, None, None]
    flow[X > 312.95] = False
    # Joints between the printed parts are 0.05 to 0.4 mm wide and closed by foam: no flow through them
    side = Y[None, :, None]
    x3, z3 = X[:, None, None], Z[None, None]
    flow &= ~((x3 > 48.3) & ((side > 93.85) | (side < 13.75)))
    flow &= ~((x3 > 235.0) & (x3 < 311.0) & (z3 < Z_FLOOR))
    for lo, hi, ref in ((-0.9, 2.0, 3.0), (57.6, 59.4, 57.0)):
        flow[span(0, lo, hi)] &= flow[span(0, ref, ref + DX)]
    # Air reached from the fans
    ring = np.zeros((SHAPE[1], SHAPE[2]), bool)
    for yc, zc in FANS_YZ:
        r2 = (Y[:, None] - yc) ** 2 + (Z[None] - zc) ** 2
        ring |= (r2 < R_BORE**2) & (r2 > R_HUB**2)
    i_in = int(np.flatnonzero(X > 312.95)[0])
    seed = np.zeros(SHAPE, bool)
    seed[i_in - 1] = ring & flow[i_in - 1]
    reach = seed.copy()
    for _ in range(4000):
        n = reach.copy()
        for ax in range(3):
            n[tuple(slice(1, None) if k == ax else slice(None) for k in range(3))] |= reach[tuple(slice(None, -1) if k == ax else slice(None) for k in range(3))]
            n[tuple(slice(None, -1) if k == ax else slice(None) for k in range(3))] |= reach[tuple(slice(1, None) if k == ax else slice(None) for k in range(3))]
        n &= flow
        if (n == reach).all():
            break
        reach = n
    if not reach[X < -4.0].any():
        raise SystemExit("the grille is closed: no air reaches the outside")
    i_br = int(np.flatnonzero(X > -1.8)[0])
    print(f"grille on the grid: {reach[i_br][:, Z > 18.0].sum() * DX**2:.0f} mm2 open in the main window, {sum((b - a) * (d - c) for a, b, c, d in vent_holes() if c > 18):.0f} mm2 nominal")
    core = np.zeros(SHAPE, bool)
    core[tuple(span(k, *CORE[k]) for k in range(3))] = True
    return solid, reach, core & reach, ring & reach[i_in - 1], i_in


def solve(steps: int, avg: int, u_lat: float = 0.045, *, total_cfm=Q_TOT, swirl=0.0):
    solid, air, core, ring, i_in = build()
    idx = -np.ones(SHAPE, np.int64)
    # Sorted along x so that the heat sweeps follow the flow
    idx[air] = np.arange(air.sum())
    n = int(air.sum())
    u_fan = total_cfm * CFM / (ring.sum() * (DX * 1e-3) ** 2)
    dt = u_lat * DX * 1e-3 / 8.0                    # 8 m/s is u_lat
    to_lat = dt / (DX * 1e-3)
    cset = np.array([[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 1, 0], [-1, -1, 0], [1, -1, 0], [-1, 1, 0],
                     [1, 0, 1], [-1, 0, -1], [1, 0, -1], [-1, 0, 1], [0, 1, 1], [0, -1, -1], [0, 1, -1], [0, -1, 1]])
    cells = np.argwhere(air)
    nb = np.empty((n, 19), np.int32)
    for i, c in enumerate(cset):
        q = cells - c
        out = ((q < 0) | (q >= SHAPE)).any(1)
        qc = np.clip(q, 0, np.array(SHAPE) - 1)
        v = idx[tuple(qc.T)].astype(np.int32)       # -1 is a wall
        fan = (q[:, 0] == i_in) & ring[qc[:, 1], qc[:, 2]]
        v[fan] = -2
        v[out & (X[cells[:, 0]] < -2.5)] = -3
        # In the fin core the drag comes from the channel formula of thermal_a4.py, plates included: these walls only mirror the flow
        hit = (v == -1) & core[air]
        wall = lambda k: ~air[tuple(np.clip(cells - c * (np.arange(3) == k), 0, np.array(SHAPE) - 1).T)] if c[k] else np.zeros(n, bool)
        wz, wy = wall(2), wall(1)
        v[hit & wz & ~wy], v[hit & wy & ~wz], v[hit & wy & wz] = -4, -5, -6
        nb[:, i] = v
    # A mirrored direction needs its partner mirrored in the same way, otherwise air would appear or vanish: plain wall there
    find = lambda c: int(np.flatnonzero((cset == c).all(1))[0])
    old = nb.copy()
    for i, c in enumerate(cset):
        for code, keep in ((-4, (-1, -1, 1)), (-5, (-1, 1, -1)), (-6, (-1, 1, 1))):
            nb[(old[:, i] == code) & (old[:, find(c * keep)] != code), i] = -1
    kind = core[air].astype(np.uint8)
    # Outside the case the eddies of the jets are damped before they reach the open edge of the grid
    outside = X[cells[:, 0]] < -2.5
    edge = np.minimum(cells, np.array(SHAPE) - 1 - cells)
    edge[:, 0] = cells[:, 0]                        # the card side is not an open edge
    kind[outside & (edge.min(1) < 13)] = 2
    ref = eval_heatsink_ntu(0.88 * total_cfm, T_IN, P_HEAT, n_fin=N_FIN_DEFAULT, h_fin_mm=FIN_HEIGHT_MM,
                               pocket_frac_w=POCKET_FRAC_W_DEFAULT, duct_loss_mult=1.0)
    air45 = air_props(T_IN + 10.0)
    q_core = total_cfm * CFM                            # the whole budget passes here; drag scaled to the reference point
    area = sum(core[int(np.flatnonzero(X > 147)[0])].ravel()) * (DX * 1e-3) ** 2
    u_core = q_core / area
    kx = ref["dp_pa"] / (air45["rho"] * 0.176 * u_core)
    k_lat = np.array([kx, kx * 100, kx * 100], np.float32) * dt
    k_lat[2] = k_lat[0]
    lib = HERE / "flow3d_a4.c"
    so = pathlib.Path(tempfile.mkdtemp()) / "flow3d.so"
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fno-finite-math-only", "-fopenmp", "-shared", "-fPIC", "-o", str(so), str(lib), "-lm"], check=True)
    L = ctypes.CDLL(str(so))
    P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    F, I = ctypes.c_float, ctypes.c_long
    uin = np.zeros((n, 3), np.float32)
    uin[:, 0] = -u_fan * to_lat
    # The inlet stencil also touches cells just outside the annulus.
    # Rotate about the nearest fan axis, keeping the axial speed fixed.
    face_cells = cells[:, 0] == i_in - 1
    y, z = Y[cells[face_cells, 1]], Z[cells[face_cells, 2]]
    axes = np.array(FANS_YZ)
    nearest = np.argmin(abs(y[:, None] - axes[:, 0]), axis=1)
    scale = u_fan * to_lat * swirl / R_BORE
    uin[face_cells, 1] = -scale * (z - axes[nearest, 1])
    uin[face_cells, 2] = scale * (y - axes[nearest, 0])
    u = np.zeros((n, 3), np.float32)
    rho = np.zeros(n, np.float32)
    um = np.zeros((n, 3))
    pm = np.zeros(n)
    nu_lat = 4e-4 * dt / (DX * 1e-3) ** 2
    print(f"grid {SHAPE}, {n} air cells, {(kind == 1).sum()} in the fins, fan ring {ring.sum()*DX**2:.0f} mm2, {u_fan:.2f} m/s, "
          f"dt {dt*1e6:.2f} us, {steps*dt*1e3:.0f} ms", flush=True)
    t0 = time.time()
    L.run.restype = ctypes.c_double
    f0, f1 = np.zeros((n, 19), np.float32), np.zeros((n, 19), np.float32)
    done = 0
    while done < steps:
        k = min(1000, steps - done, steps - avg - done if done < steps - avg else steps)
        top = L.run(I(n), P(f0), P(f1), P(nb), P(kind), P(uin), F(nu_lat), F(0.01), F(0.17**2), P(k_lat), I(done), I(k), I(4000),
                    ctypes.c_int(done >= steps - avg), P(u), P(rho), P(um), P(pm)) / to_lat
        done += k
        if not top < 200.0:
            bad = ~((u**2).sum(1) < 0.1)
            raise SystemExit(f"the solution diverged before step {done}: {bad.sum()} cells, from "
                             + " to ".join(str([round(float(a[k]), 1) for a, k in zip((X, Y, Z), q)]) for q in (cells[bad].min(0), cells[bad].max(0))))
        face = lambda x: -u[cells[:, 0] == int(np.flatnonzero(X > x)[0]), 0].sum() / to_lat * (DX * 1e-3) ** 2 / CFM
        w = int((u**2).sum(1).argmax())
        print("   fastest cell at x, y, z =", *(round(float(a[k]), 1) for a, k in zip((X, Y, Z), cells[w])), "mm", end="")
        print(f"  step {done}: top speed {top:.1f} m/s, inlet {face(305):.2f} CFM, outlet {face(5):.2f} CFM, {time.time()-t0:.0f} s", flush=True)
    um /= avg
    pm /= avg
    print(f"solved in {time.time()-t0:.0f} s", flush=True)
    vel = um / to_lat
    pa = pm * air45["rho"] / to_lat**2
    tw = ref["t_plate_c"]
    dt_air = P_HEAT / (air45["rho"] * air45["cp"] * total_cfm * CFM)
    ntu = -np.log(1.0 - dt_air / (tw - T_IN))
    temp = np.full(n, T_IN, np.float32)
    L.heat.restype = ctypes.c_double
    err = L.heat(I(n), P(nb), P(kind), P(um.astype(np.float32)), F(4e-4 / 0.9 * dt / (DX * 1e-3) ** 2), F(1e-4), F(ntu * DX / 176.0), F(T_IN), F(tw), P(temp), 400)
    # Reports
    xi = cells[:, 0]
    def plane(x, what):
        s = xi == int(np.flatnonzero(X > x)[0])
        w = -vel[s, 0]
        return (what[s] * w).sum() / w.sum()
    def flux(x):
        s = xi == int(np.flatnonzero(X > x)[0])
        return -(vel[s, 0] * (1.0 + 3.0 * pm[s])).sum() * (DX * 1e-3) ** 2 / CFM   # mass flow: the model air is slightly compressible
    tot = pa + 0.5 * air45["rho"] * (vel**2).sum(1)
    print("flow [CFM]  " + "  ".join(f"x={x}: {flux(x):.2f}" for x in (305, 270, 200, 100, 30, 5)))
    print(f"total pressure [Pa]  fans {plane(310, tot):.0f}  before fins {plane(237, tot):.0f}  after fins {plane(57, tot):.0f}  before grille {plane(1.5, tot):.0f}")
    if abs(flux(5) / flux(305) - 1.0) > 0.03:
        print("WARNING: inlet and outlet flow differ by more than 3%: not steady yet")
    g = plane(1.5, tot)
    even = exit_loss_mmh2o(total_cfm) * 9.80665 / VENT_UNEVEN
    print(f"exit loss: 3D {g:.0f} Pa, formula with even flow {even:.0f} Pa, ratio {g/even:.2f} (VENT_UNEVEN in thermal_a4.py: {VENT_UNEVEN})")
    mid = xi == int(np.flatnonzero(X > 147)[0])
    print(f"velocity spread in the middle of the fins: {(-vel[mid,0]).std()/(-vel[mid,0]).mean():.1%}")
    print(f"air after the fins {plane(57, temp):.1f} C, energy balance {T_IN+dt_air:.1f} C, heat residual {err:.1e} K")
    grid = lambda a, fill: (lambda o: (o.__setitem__(air, a), o)[1])(np.full(SHAPE + a.shape[1:], fill, np.float32))
    return dict(lo=LO, dx=DX, solid=solid, air=air, core=core, vel=grid(vel.astype(np.float32), 0), temp=grid(temp, T_IN), pa=grid(pa.astype(np.float32), 0))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=26000)
    ap.add_argument("--average", type=int, default=10000)
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path(tempfile.gettempdir()) / "flow3d.npz")
    ap.add_argument("--cfm", type=float, default=Q_TOT, help="imposed total inlet flow")
    ap.add_argument("--swirl", type=float, default=0.0, help="tangential / axial speed at the fan rim")
    a = ap.parse_args()
    if not (0 < a.average <= a.steps and a.cfm > 0 and abs(a.swirl) <= 1):
        ap.error("need 0 < average <= steps, positive flow and |swirl| <= 1")
    print(f"requested {a.cfm} CFM, swirl ratio {a.swirl}")
    np.savez_compressed(a.out, **solve(a.steps, a.average, total_cfm=a.cfm, swirl=a.swirl))
    print(f"wrote {a.out}")
    print("[MODEL] THM-1 stays open: actual fan profile, leaks and the air of the PC case are not included.")


if __name__ == "__main__":
    main()
