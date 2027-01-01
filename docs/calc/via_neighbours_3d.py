#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""How much two lanes disturb each other where their vias stand close together: 3D field solution of the real copper.

Step 1, with the Python module of KiCad 10: cut a window of 10 x 10 mm out of the routed board around each place.
Step 2, with openEMS: send a pulse into the lane that transmits and read what arrives in the lane that receives.

  python3 docs/calc/via_neighbours_3d.py cut /tmp/toruscore_vias                    # one JSON file for each place in PLACES
  python3 docs/calc/via_neighbours_3d.py solve /tmp/toruscore_vias/1.json           # about one minute, prints CSV lines

The results are in docs/simulations/data/via_neighbours_3d.csv. eye_pcie5.py reads them. The ground planes, the ground vias
and the four vias of the two lanes are the real ones, with 1.6 mm of trace on each side. Other signal copper is left out.
Places beside coupling capacitors are not in the list: the capacitors are not in this model. [MODEL][TO-VERIFY]
"""
import json
import math
import pathlib
import sys

import numpy as np

# lane that receives, lane that disturbs it, board, a point near the vias
PLACES = {1: ("M2-M0.3", "M0-M2.3", "Base", (136.3, 30.2)), 2: ("M1-M0.3", "M0-M1.1", "Base", (93.0, 36.5)),
          3: ("M1-M0.3", "M0-M1.2", "Base", (93.0, 36.5)), 4: ("M2-M0.2", "M0-M2.3", "Base", (129.5, 12.4)),
          5: ("M3-M2.3", "M2-M3.3", "Mezz", (190.1, 35.3)), 6: ("M2-M3.3", "M3-M2.3", "Mezz", (102.9, 35.4)),
          7: ("M3-M2.3", "M2-M3.2", "Mezz", (190.0, 35.3)), 8: ("M0-M1.3", "M1-M0.3", "Base", (174.1, 34.5))}
HALF, LEG, TRACE = 5.0, 1.6, 0.14                                   # mm
DEPTH = (0, 0.1169, 0.2321, 0.6041, 0.9857, 1.3577, 1.4729, 1.5898)  # mm, top of L1 to L8
GHZ = (1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20)


def cut(folder):
    import pcbnew as p
    from eye_pcie5 import HW, read_lanes, via_pairs
    lanes = {lane["name"]: lane for lane in read_lanes()[0]}
    copper = [p.F_Cu, *(getattr(p, f"In{i}_Cu") for i in range(1, 7)), p.B_Cu]
    boards = {s: p.LoadBoard(str(HW / f"TorusCore_A4_{s}" / f"TorusCore_A4_{s}.kicad_pcb")) for s in ("Base", "Mezz")}

    def leg(wire, via, back):
        """Trace on one side of a via, from the via outwards, until the layer changes or LEG mm are done."""
        rows = [r for r in wire["track"] if (r[6] < via[5] - 1e-6) == back]
        out, way, layer = [via[1:3]], 0.0, via[3] if back else via[4]
        for r in reversed(rows) if back else rows:
            if r[1] != layer or way >= LEG:
                break
            a, b = out[-1], tuple(r[2:4]) if back else tuple(r[4:6])
            d = math.dist(a, b)
            t = min(1.0, (LEG - way) / d) if d > 1e-4 else 0.0
            if t:
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
                way += t * d
        return dict(layer=int(layer), points=out)

    for k, (receiver, sender, board, at) in PLACES.items():
        middle = lambda pair: np.mean([v[1:3] for v in pair], 0)
        v = min((s for s in via_pairs(lanes[receiver]) if s[0][0] == board), key=lambda s: math.dist(middle(s), at))
        w = min((s for s in via_pairs(lanes[sender]) if s[0][0] == board), key=lambda s: math.dist(middle(s), middle(v)))
        c, b = (middle(v) + middle(w)) / 2, boards[board]
        wires = {}
        for name, lane, pair in (("v", receiver, v), ("a", sender, w)):
            for q, via in zip("PN", pair):
                wires[name + q] = dict(via=list(via[1:3]), sides=[leg(lanes[lane]["wires"][q], via, True), leg(lanes[lane]["wires"][q], via, False)])
        window = p.SHAPE_POLY_SET()
        window.NewOutline()
        for dx, dy in ((-HALF, -HALF), (HALF, -HALF), (HALF, HALF), (-HALF, HALF)):
            window.Append(p.VECTOR2I(int((c[0] + dx) * 1e6), int((c[1] + dy) * 1e6)))
        planes = []
        for zone in b.Zones():
            for n, layer in enumerate(copper):
                if zone.GetIsRuleArea() or not zone.IsOnLayer(layer):
                    continue
                shape = p.SHAPE_POLY_SET(zone.GetFilledPolysList(layer))
                shape.BooleanIntersection(window)
                shape.Fracture()
                for o in range(shape.OutlineCount()):
                    line = shape.Outline(o)
                    planes.append((n, [[line.CPoint(j).x / 1e6, line.CPoint(j).y / 1e6] for j in range(line.PointCount())]))
        vias = [(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6, t.GetDrillValue() / 2e6, t.GetWidth(p.F_Cu) / 2e6, t.GetNetname() == "GND",
                 [n for n, layer in enumerate(copper) if t.FlashLayer(layer)]) for t in b.GetTracks() if isinstance(t, p.PCB_VIA)]
        vias = [x for x in vias if max(abs(x[0] - c[0]), abs(x[1] - c[1])) < HALF - 0.1]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{k}.json").write_text(json.dumps(dict(receiver=receiver, sender=sender, board=board, centre=list(c), planes=planes, vias=vias, wires=wires)))
        print(f"{k}: {receiver} beside {sender} on {board} at ({c[0]:.2f}, {c[1]:.2f})")


def solve(file, threads=6, steps=14000):
    np.float = float                                                # alias removed from NumPy, still used by older openEMS releases
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    d, z = json.loads(file.read_text()), [-v for v in DEPTH]
    cx, cy = d["centre"]
    move = lambda p: (p[0] - cx, p[1] - cy)
    fdtd = openEMS(NrTS=steps, EndCriteria=3e-5)
    fdtd.SetGaussExcite(12e9, 14e9)
    fdtd.SetBoundaryCond(["PML_8"] * 4 + ["MUR", "MUR"])
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    grid = csx.GetGrid()
    grid.SetDeltaUnit(1e-3)
    board = csx.AddMaterial("board", epsilon=4.15, kappa=2 * np.pi * 16e9 * 8.854e-12 * 4.15 * 0.016)
    board.AddBox([-HALF, -HALF, z[-1]], [HALF, HALF, 0], priority=0)
    copper, wires = csx.AddMetal("copper"), d["wires"]
    for w in wires.values():
        w["via"] = move(w["via"])
        for side in w["sides"]:
            side["points"] = [move(q) for q in side["points"]]
    for layer, points in d["planes"]:
        if len(points) > 2:
            copper.AddPolygon(np.array([move(q) for q in points]).T, "z", z[layer], priority=10)

    def disc(x, y, layer, r):
        copper.AddCylinder([x, y, z[layer] - 0.001], [x, y, z[layer] + 0.001], r, priority=30)

    own = [w["via"] for w in wires.values()]
    for x, y, drill, pad, ground, layers in d["vias"]:
        x, y = move((x, y))
        mine = any(math.dist((x, y), v) < 0.02 for v in own)
        if ground or mine:
            copper.AddCylinder([x, y, z[-1]], [x, y, 0], max(drill, 0.1), priority=30)
            for layer in layers if ground else [n for n in layers if n in (0, 5, 7)]:
                disc(x, y, layer, pad)

    def free_way(name, side):
        """A via that sits in its pad has no trace there: 0.75 mm in the emptiest direction."""
        v, layer = wires[name]["via"], wires[name]["sides"][side]["layer"]
        rest = [q for m, w in wires.items() for n, s in enumerate(w["sides"]) if s["layer"] == layer and (m, n) != (name, side) for q in s["points"]]
        rest = [q for q in rest + own + [move(x[:2]) for x in d["vias"]] if math.dist(q, v) > 0.05]
        room = lambda a: min(math.dist((v[0] + t * math.cos(a), v[1] + t * math.sin(a)), q) for t in (0.35, 0.55, 0.75) for q in rest)
        best = max(np.arange(0, 2 * np.pi, np.pi / 12), key=lambda a: (room(a), a))
        return [v, (v[0] + 0.75 * math.cos(best), v[1] + 0.75 * math.sin(best))]

    def ribbon(metal, a, b, width, layer, priority, longer=0.0):
        length = math.dist(a, b)
        if length > 1e-6:
            ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            b = (b[0] + ux * longer, b[1] + uy * longer)
            px, py = -uy * width / 2, ux * width / 2
            metal.AddPolygon(np.array([(a[0] + px, a[1] + py), (b[0] + px, b[1] + py), (b[0] - px, b[1] - py), (a[0] - px, a[1] - py)]).T, "z", z[layer], priority=priority)

    ports, ends = {}, []
    for name, w in wires.items():
        for n, side in enumerate(w["sides"]):
            points, layer = side["points"], side["layer"]
            if sum(math.dist(a, b) for a, b in zip(points, points[1:])) < 0.55:
                points = side["points"] = free_way(name, n)          # the next wires keep away from this one
                ribbon(board, *points, 0.4, layer, 20, 0.2)
            for a, b in zip(points, points[1:]):
                ribbon(copper, a, b, TRACE, layer, 25)
                for q in (a, b):
                    copper.AddCylinder([*q, z[layer] - 0.001], [*q, z[layer] + 0.001], TRACE / 2, priority=25)
            ends += points
            x, y = points[-1]
            drive = {"aP": 1, "aN": -1}.get(name, 0) if n == 0 else 0
            ports[name, n] = fdtd.AddLumpedPort(len(ports) + 1, 42.5, [x - 0.05, y - 0.05, z[{0: 1, 5: 6, 7: 6}[layer]]], [x + 0.05, y + 0.05, z[layer]], "z", excite=drive, priority=40)

    def axis(k):
        low, high = max(min(q[k] for q in ends) - 0.25, -3.3), min(max(q[k] for q in ends) + 0.25, 3.3)
        a = list(np.arange(low, high + 0.02, 0.05))
        for sign in (1, -1):
            v, s = (a[-1] if sign > 0 else a[0]), 0.05
            while abs(v) < HALF - 1e-6 or v * sign < 0:
                s = min(s * 1.3, 0.2)
                v += sign * s
                if v * sign > HALF - 0.12:
                    v = sign * HALF
                a.append(v)
        return sorted(set(np.round(a, 5)))

    grid.AddLine("x", axis(0))
    grid.AddLine("y", axis(1))
    lines = [0.05, 0.12, 0.25, 0.5, 1.0, 1.8]
    lines += [z[-1] - v for v in lines] + [v for a, b in zip(z, z[1:]) for v in np.linspace(a, b, 6 if a - b > 0.2 else 4)]
    grid.AddLine("z", sorted(set(np.round(lines, 6))))
    out = str(file.with_suffix(""))
    fdtd.Run(out, verbose=0, numThreads=threads)
    for port in ports.values():
        port.CalcPort(out, np.array(GHZ) * 1e9, ref_impedance=42.5)
    wave = lambda lane, n, kind: (getattr(ports[lane + "P", n], kind) - getattr(ports[lane + "N", n], kind)) / 2
    sent, db = wave("a", 0, "uf_inc"), lambda v: 20 * np.log10(np.maximum(abs(v), 1e-9))
    through, coupled = db(wave("a", 1, "uf_ref") / sent), db(wave("v", 1, "uf_ref") / sent)
    assert through[GHZ.index(16)] > -1.5, f"the transmitting lane is not complete: {through.round(1)}"
    for f, v in zip(GHZ, coupled):
        print(f"{d['receiver']},{d['sender']},{ {'Base': 'PCB-A', 'Mezz': 'PCB-B'}[d['board']]},D-68,{f},{v:.1f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["cut"] and len(sys.argv) == 3:
        cut(pathlib.Path(sys.argv[2]))
    elif sys.argv[1:2] == ["solve"] and len(sys.argv) == 3:
        solve(pathlib.Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
