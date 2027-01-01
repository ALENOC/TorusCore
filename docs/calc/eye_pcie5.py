#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Eye diagrams of the 32 complete lanes at 32 GT/s with the reference receiver of PCIe 5.0, neighbours and jitter.

Axera does not publish limits for AXLink. PCIe 5.0 has the same speed, and its receiver test asks for an eye of at least
15 mV and 0.3 UI with one wrong bit in 10^12. This script puts every lane of the card through that receiver.

1. Copper: both routed boards are read with KiCad. Each wire is followed from pad to pad, with its layers and vias.
2. Loss: the lane model of si_bridge_a4.py, the same one that lane_eye.py uses.
3. Neighbours: every other lane adds its part in three places. Traces side by side use the 2D field solution of
   lane_coupling.py. For the closest via pairs the result of the 3D solver is used (via_neighbours_3d.csv). All other via
   pairs are parallel wires with the ground vias around them, and near ones count at least VIA_FLOOR, because the 3D solver
   finds that much even where this simple model gives zero. Contacts of the module connectors are parallel wires too.
4. Receiver: presets P0 to P9 in the transmitter, 800 mV, an equaliser from -5 to -15 dB, three feedback taps of 80, 20
   and 20 mV, 0.5 ps rms of random jitter and 3.125 ps (0.1 UI) of periodic jitter. The best setting is searched for.

The eye is calculated with probabilities and not with a bit sequence, so it contains the rare cases too.

  python3 docs/calc/eye_pcie5.py                 # writes eye_pcie5.csv and eye_pcie5_diagrams.npz, about one minute
  python3 docs/calc/eye_pcie5.py --check         # the receiver alone, on a smooth line of known loss

Needs the KiCad 10 Python module (pcbnew), numpy and scipy. [MODEL][TO-VERIFY]: not a measurement, and the traces inside
the modules are only an assumption of 5 dB for each end (F-14). The column extra_loss_dB adds more.
"""
import argparse
import collections
import csv
import heapq
import math
import multiprocessing
import pathlib
import re
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import lane_coupling
from lane_eye import BRIDGE, CARRIER, complete_lanes
from si_bridge17 import HW, routed, si

DATA = pathlib.Path(__file__).resolve().parents[1] / "simulations" / "data"
NOMINAL, WORST = routed.MATERIAL["N"], routed.MATERIAL["W"]
MATERIALS = {"chosen": (CARRIER, BRIDGE), "nominal": (NOMINAL, NOMINAL), "worst case": (WORST, WORST)}     # carriers, bridge
RUNS = [("chosen", e, True) for e in (0, 2, 4, 6, 8)] + [("chosen", 0, False)] + [(m, e, True) for m in ("nominal", "worst case") for e in (0, 4)]
LIMIT_MV, LIMIT_UI, BER = 15.0, 0.30, 1e-12
DEPTH = (0.0175, 0.142, 0.257, 0.629, 1.010, 1.382, 1.497, 1.622)   # mm, middle of the copper layers L1 to L8
VIA_FLOOR, VIA_NEAR = 10 ** (-32 / 20), 1.2                         # coupling at 16 GHz of via pairs closer than 1.2 mm, at least
WIDTH, STEP, REACH = 0.14, 0.1, 0.95                                # mm: trace on L6, sample step, largest gap that counts
GAPS = (0.10, 0.125, 0.16, 0.20, 0.25, 0.30, 0.36, 0.43, 0.51, 0.62, 0.76, 0.95)

# ---------------------------------------------------------------- 1. copper


def follow(board):
    """Function that gives the points (x, y, layer) of a net, in order from its first pad to its last pad."""
    import pcbnew as p
    layers = [p.F_Cu, *(getattr(p, f"In{i}_Cu") for i in range(1, 7)), p.B_Cu]
    pads, tracks, vias = collections.defaultdict(dict), collections.defaultdict(list), collections.defaultdict(list)
    for f in board.GetFootprints():
        for d in f.Pads():
            pads[d.GetNetname()][f.GetReference()] = d
    for t in board.GetTracks():
        (vias if isinstance(t, p.PCB_VIA) else tracks)[t.GetNetname()].append(t)

    def key(q, layer):
        return round(q.x / 1000), round(q.y / 1000), layer

    def path(net, source):
        ends, graph = pads[net], collections.defaultdict(list)

        def join(a, b, mm):
            graph[a].append((b, mm))
            graph[b].append((a, mm))
        for t in tracks[net]:
            join(key(t.GetStart(), t.GetLayer()), key(t.GetEnd(), t.GetLayer()), t.GetLength() / 1e6)
        for v in vias[net]:
            at = v.GetPosition()
            on = [x for x in layers if key(at, x) in graph or any(d.IsOnLayer(x) and d.GetEffectiveShape(x).Collide(at, 0) for d in ends.values())]
            for i, a in enumerate(on):
                for b in on[i + 1:]:
                    join(key(at, a), key(at, b), 1e-6)
        for ref, d in ends.items():
            c = d.GetPosition()
            for k in list(graph):
                if isinstance(k, tuple) and d.IsOnLayer(k[2]) and d.GetEffectiveShape(k[2]).Collide(p.VECTOR2I(k[0] * 1000, k[1] * 1000), 2000):
                    join(ref, k, math.dist((k[0] / 1e3, k[1] / 1e3), (c.x / 1e6, c.y / 1e6)))
        first = next(r for r in ends if r.startswith(source))
        last = next(r for r in ends if r != first)
        dist, back, queue, n = {first: 0}, {}, [(0, 0, first)], 0
        while queue:
            d0, _, u = heapq.heappop(queue)
            if u == last:
                break
            for v, mm in graph[u] if d0 <= dist[u] else ():
                if d0 + mm < dist.get(v, 1e9):
                    dist[v], back[v], n = d0 + mm, u, n + 1
                    heapq.heappush(queue, (d0 + mm, n, v))
        chain = [last]
        while chain[-1] != first:
            chain.append(back[chain[-1]])
        centre = lambda r: (ends[r].GetPosition().x / 1e6, ends[r].GetPosition().y / 1e6, None)
        return [centre(u) if isinstance(u, str) else (u[0] / 1e3, u[1] / 1e3, layers.index(u[2])) for u in reversed(chain)]
    return path


def read_lanes():
    """The 32 lanes of the card at 32 GT/s, the vias of both boards and the contacts of the four modules."""
    import pcbnew as p
    boards = {s: p.LoadBoard(str(HW / f"TorusCore_A4_{s}" / f"TorusCore_A4_{s}.kicad_pcb")) for s in ("Base", "Mezz")}
    path, lanes = {s: follow(b) for s, b in boards.items()}, []
    ends = {0: ("Base", "J2_M0"), 1: ("Base", "BA_M1"), 2: ("Mezz", "J2_M2"), 3: ("Mezz", "BB_M3")}
    for group, link, lane in complete_lanes():
        if lane.rate != 32:
            continue
        a, b, i = int(lane.name[1]), int(lane.name[4]), int(lane.name[6])
        if link is None:
            s, n = "Base" if a < 2 else "Mezz", f"AX_M{a}_M{b}_L{i}"
            parts = ((s, f"{n}_RAW_", f"M{a}"), (s, f"{n}_", "C_"))
        else:
            (s, x), (t, y) = ends[a], ends[b]
            parts = ((s, f"{x}_TX{i}_RAW_", f"M{a}"), (s, f"{x}_TX{i}_", "C_"), (t, f"{y}_RX{i}_", "J_"))
        wires = {}
        for q in "PN":
            s0, track, via = 0.0, [], []                            # s0: way from the start of the lane, mm
            for k, (board, net, source) in enumerate(parts):
                points = path[board](net + q, source)
                layer = [v[2] for v in points]
                layer[0], layer[-1] = layer[1], layer[-2]
                for (u, la), (v, lb) in zip(zip(points, layer), zip(points[1:], layer[1:])):
                    d = math.dist(u[:2], v[:2])
                    if la != lb:
                        via.append((board, u[0], u[1], la, lb, s0, k))
                        s0 += abs(DEPTH[la] - DEPTH[lb])
                    elif d > 1e-6:
                        track.append((board == "Mezz", la, *u[:2], *v[:2], s0, k))
                        s0 += d
            wires[q] = dict(track=np.array(track, float), via=via, length=s0, start=(parts[0][0], *points0(path, parts[0], q)), end=(parts[-1][0], *points[-1][:2]))
        lanes.append(dict(name=lane.name, group=group, link=link, lane=lane, wires=wires, length=(wires["P"]["length"] + wires["N"]["length"]) / 2))
    ground = {s: np.array([(v.GetPosition().x / 1e6, v.GetPosition().y / 1e6) for v in b.GetTracks() if isinstance(v, p.PCB_VIA) and v.GetNetname() == "GND"]) for s, b in boards.items()}
    contacts = {s: np.array([(d.GetPosition().x / 1e6, d.GetPosition().y / 1e6) for f in b.GetFootprints() if re.fullmatch(r"M\d", f.GetReference())
                             for d in f.Pads() if d.GetNetname() == "GND"]) for s, b in boards.items()}
    return lanes, ground, contacts


def solved_vias():
    """Coupling of the closest via pairs from the 3D solver: GHz and dB for (lane, neighbour, board)."""
    out = {}
    with open(DATA / "via_neighbours_3d.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["layout"] == "D-68":
                out.setdefault((r["victim"], r["aggressor"], {"PCB-A": "Base", "PCB-B": "Mezz"}[r["board"]]), ([], []))
                for v, k in zip(out[r["victim"], r["aggressor"], {"PCB-A": "Base", "PCB-B": "Mezz"}[r["board"]]], ("GHz", "coupling_dB")):
                    v.append(float(r[k]))
    return out


def points0(path, part, q):
    return path[part[0]](part[1] + q, part[2])[0][:2]


def loss(lane, carrier, bridge):
    """Transfer function of a lane from chip to chip."""
    si.TIERS = {"P": carrier}
    si.BRIDGES["x"] = (0, *carrier) if lane["link"] is None else (lane["link"][0], *bridge, *lane["link"][1:])
    return np.mean([si.channel(leg, 32, "P", "x")[1] for leg in lane["lane"].legs], axis=0)


# ---------------------------------------------------------------- 2. neighbours
FX = np.arange(1, 501) * 0.05                                       # GHz
WX = 2j * np.pi * FX
FADE = (1 + 1j) * np.sqrt(FX / 16) * math.log(10) / 20


def gamma(dk, df, db_mm):
    """Propagation in 1/mm: dielectric loss from dk and df, the rest of the loss at 16 GHz is copper."""
    beta = WX * math.sqrt(dk) / 299.792458
    copper = math.log(10) / 20 * db_mm - math.pi * 16 * math.sqrt(dk) / 299.792458 * df
    return beta * (1 - df / np.pi * np.log(FX / 16)) + beta.imag * df / 2 + (1 + 1j) * copper * np.sqrt(FX / 16)


def piece(db, ns):
    """A connector or a module trace: loss at 16 GHz and delay."""
    return np.exp(-(db * FADE + WX * ns))


def side_by_side(gap):
    """Backward and forward coupling per length of two pairs on layer 6, from the 2D field solution."""
    c, l = lane_coupling.capacitance(gap, lane_coupling.ER), np.linalg.inv(lane_coupling.capacitance(gap, (1, 1, 1))) / 299792458.0 ** 2
    cs, cm = (c[0, 0] + c[1, 1] - 2 * c[0, 1]) / 4, -(c[0, 2] + c[1, 3] - c[0, 3] - c[1, 2]) / 4
    ls, lm = l[0, 0] + l[1, 1] - 2 * l[0, 1], l[0, 2] + l[1, 3] - l[0, 3] - l[1, 2]
    return abs(lm / ls + cm / cs) / 4, abs(0.5 * math.sqrt(ls * cs) * (cm / cs - lm / ls))


def wires(pair_a, pair_b, ground, radius):
    """Backward coupling of two pairs of parallel round wires among ground wires."""
    xy = np.array([*pair_a, *pair_b, *ground])
    n, d = len(xy), np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1))
    d[np.diag_indices(n)] = radius
    a = np.zeros((n + 1, n + 1))
    a[:n, :n], a[:n, n], a[n, :n] = -np.log(d), 1, 1
    c = np.linalg.solve(a, np.vstack([np.eye(n)[:, :4], np.zeros(4)]))[:4, :4]
    own = ((c[0, 0] + c[1, 1] - 2 * c[0, 1]) * (c[2, 2] + c[3, 3] - 2 * c[2, 3])) ** 0.5
    return -(c[0, 2] + c[1, 3] - c[0, 3] - c[1, 2]) / own / 2


def samples(track):
    """Short steps along a wire: board, layer, x, y, way from the start, part of the lane, direction x and y, length."""
    out = []
    for board, layer, x1, y1, x2, y2, s, k in track:
        d = math.dist((x1, y1), (x2, y2))
        n = max(1, round(d / STEP))
        u = (np.arange(n) + 0.5) / n
        out.append(np.c_[np.full(n, board), np.full(n, layer), x1 + u * (x2 - x1), y1 + u * (y2 - y1), s + u * d, np.full(n, k),
                         np.full(n, (x2 - x1) / d), np.full(n, (y2 - y1) / d), np.full(n, d / n)])
    return np.vstack(out)


def nearest(steps, lane):
    """Nearest wire of another lane on the same layer, for every step: gap, wire (0 P, 1 N), way from its start, part, direction."""
    best = np.full((len(steps), 5), np.nan)
    best[:, 0] = 9.0
    for c, q in enumerate("PN"):
        t = lane["wires"][q]["track"]
        dx, dy = t[:, 4] - t[:, 2], t[:, 5] - t[:, 3]
        length = np.hypot(dx, dy)
        for j in range(0, len(steps), 2000):
            s = steps[j:j + 2000]
            u = np.clip(((s[:, 2:3] - t[:, 2]) * dx + (s[:, 3:4] - t[:, 3]) * dy) / length ** 2, 0, 1)
            d = np.hypot(s[:, 2:3] - t[:, 2] - u * dx, s[:, 3:4] - t[:, 3] - u * dy) - WIDTH
            d[(s[:, 0:1] != t[:, 0]) | (s[:, 1:2] != t[:, 1])] = 9
            m = d.argmin(1)
            r = np.arange(len(s))
            o = d[r, m] < best[j + r, 0]
            if o.any():
                k = m[o]
                best[j + r[o]] = np.c_[d[r, m][o], np.full(o.sum(), c), t[k, 6] + u[r[o], k] * length[k], t[k, 7], (s[o, 6] * dx[k] + s[o, 7] * dy[k]) / length[k]]
    return best


def via_pairs(lane):
    """The via of the P wire with the nearest one of the N wire, for every change of layer."""
    out = []
    for v in lane["wires"]["P"]["via"]:
        w = [u for u in lane["wires"]["N"]["via"] if u[0] == v[0] and u[6] == v[6] and math.dist(u[1:3], v[1:3]) < 2.5]
        if w:
            out.append((v, min(w, key=lambda u: math.dist(u[1:3], v[1:3]))))
    return out


def neighbours(job):
    """Transfer functions from every other transmitter to the receiver of lane i, chip to chip."""
    from scipy.spatial import cKDTree
    i, carrier, bridge = job
    lanes, ground, contacts, table = WORLD["lanes"], WORLD["ground"], WORLD["contacts"], WORLD["table"]
    me, ga, gb = lanes[i], gamma(*carrier), gamma(*bridge)
    gaps, back, ahead = np.array(GAPS), np.log([t[0] for t in table]), np.log([t[1] for t in table])
    cross = lambda lane: 1.0 if lane["link"] is None else piece(2.4, 0.080) * np.exp(-gb * (lane["link"][0] + 2 * lane["link"][1]))
    after = lambda lane, k: cross(lane) if k == 2 else 1.0           # the bridge is before this part of the lane
    before = lambda lane, k: cross(lane) if k < 2 else 1.0           # the bridge is still to come
    steps = [samples(me["wires"][q]["track"]) for q in "PN"]
    flat = [np.c_[s[:, 0] * 1e4 + s[:, 1] * 1e3 + s[:, 2], s[:, 3]] for s in steps]
    other = [cKDTree(flat[1]).query(flat[0])[1], cKDTree(flat[0]).query(flat[1])[1]]
    ends, result = piece(5, 0.045) ** 2, {}
    for a, lane in enumerate(lanes):
        if a == i:
            continue
        near = [nearest(s, lane) for s in steps]
        h = np.zeros(len(FX), complex)
        # traces side by side: the wire of this lane that is closer to the neighbour
        for c in (0, 1):
            mine, its = near[c], near[1 - c][other[c]]
            use = (mine[:, 0] < REACH) & ((mine[:, 0] <= its[:, 0]) if c == 0 else (mine[:, 0] < its[:, 0])) & (abs(mine[:, 4]) > 0.5)
            s, b = steps[c][use], mine[use]
            g, sign = np.clip(b[:, 0], gaps[0], None), np.where(b[:, 1] == c, 1.0, -1.0)
            kb, kf = np.exp(np.interp(g, gaps, back)) * sign, -np.exp(np.interp(g, gaps, ahead)) * sign
            for k, m_, same in {(*v[:2], v[2] > 0) for v in zip(s[:, 5], b[:, 3], b[:, 4])}:
                m = (s[:, 5] == k) & (b[:, 3] == m_) & ((b[:, 4] > 0) == same)
                e = np.exp(-np.outer(ga, b[m, 2] + me["length"] - s[m, 4]))
                part = WX * 1e9 * (e @ (kf[m] * s[m, 8] * 1e-3)) if same else 2 * ga * (e @ (kb[m] * s[m, 8]))
                h += part * after(lane, m_) * before(me, k)
        # via pairs closer than 4 mm with currents in opposite directions
        places = []
        for v, w in via_pairs(me):
            for x, y in via_pairs(lane):
                cv, ca = np.mean([v[1:3], w[1:3]], 0), np.mean([x[1:3], y[1:3]], 0)
                top = max(min(DEPTH[v[3]], DEPTH[v[4]]), min(DEPTH[x[3]], DEPTH[x[4]]))
                end = min(max(DEPTH[v[3]], DEPTH[v[4]]), max(DEPTH[x[3]], DEPTH[x[4]]))
                if v[0] == x[0] and math.dist(cv, ca) < 4 and (v[4] > v[3]) != (x[4] > x[3]) and end > top:
                    places.append((min(math.dist(p[1:3], q[1:3]) for p in (v, w) for q in (x, y)), v, w, x, y, cv, ca, end - top))
        for n, (gap, v, w, x, y, cv, ca, deep) in enumerate(sorted(places, key=lambda p: p[0])):
            solved = WORLD["solved"].get((me["name"], lane["name"], v[0])) if n == 0 else None
            if solved:
                part = 1j * 10 ** (np.interp(FX, *solved) / 20)
            else:
                gnd = ground[v[0]]
                gnd = gnd[np.minimum(np.hypot(*(gnd - cv).T), np.hypot(*(gnd - ca).T)) < 3]
                kb = wires((v[1:3], w[1:3]), (x[1:3], y[1:3]), gnd, 0.11)
                if gap < VIA_NEAR:
                    kb = math.copysign(max(abs(kb), VIA_FLOOR / (2 * abs(np.interp(16, FX, abs(ga))) * deep)), kb)
                part = 2 * ga * kb * deep
            h = h + part * np.exp(-ga * (x[5] + me["length"] - v[5])) * after(lane, x[6]) * before(me, v[6])
        # contacts of the module connector, when the neighbour leaves the module where this lane arrives
        if me["name"][4] == lane["name"][1]:
            e, f = ([lane_["wires"][q][side][1:3] for q in "PN"] for lane_, side in ((me, "end"), (lane, "start")))
            if math.dist(np.mean(e, 0), np.mean(f, 0)) < 12:
                gnd = contacts[me["wires"]["P"]["end"][0]]
                gnd = gnd[np.minimum(np.hypot(*(gnd - e[0]).T), np.hypot(*(gnd - f[0]).T)) < 5]
                h = h + 2 * WX * math.sqrt(3.2) / 299.792458 * wires(e, f, gnd, 0.15) * 1.7 / piece(1.5, 0.010) ** 2
        if np.abs(h * ends).max() > 1e-3:
            result[lane["name"]] = h * ends
    return result


# ---------------------------------------------------------------- 3. receiver
PER_UI, N_UI = 64, 640
SIZE, UI_PS = PER_UI * N_UI, 1000 / 32
FR = np.fft.rfftfreq(SIZE, 1 / (PER_UI * 32.0))                     # GHz
PRESETS = {0: (0, -.25), 1: (0, -.166), 2: (0, -.2), 3: (0, -.125), 4: (0, 0), 5: (-.1, 0), 6: (-.125, 0), 7: (-.1, -.2), 8: (-.125, -.125), 9: (-.166, 0)}
TAPS, SWING, RANDOM_PS, PERIODIC_PS = (80.0, 20.0, 20.0), 800.0, 0.5, 3.125
EDGE = np.sinc(FR / 32) * np.exp(-((2 * np.pi * FR) * 0.276 * (0.25 / 32)) ** 2)      # one bit, edges of 0.25 UI


def equaliser(db):
    """Equaliser of the PCIe 5.0 reference receiver: db at low frequency, full strength near 16 GHz."""
    s, w = 2j * np.pi * FR, 2 * np.pi
    zero, p1, p2, p3 = 0.45 * w, 1.65 * 0.45 * w, 9.5 * w, 28 * w
    return p1 * p3 * p3 / zero * (s + zero) * (s + p2 * 10 ** (db / 20)) / ((s + p1) * (s + p2) * (s + p3) ** 2)


def onto(f, h):
    """Transfer function on the frequencies of the receiver. Above the data the slope goes on."""
    m, p, k = np.log(np.maximum(abs(h), 1e-12)), np.unwrap(np.angle(h)), f > f[-1] - 3
    sm, sp = np.polyfit(f[k], m[k], 1)[0], np.polyfit(f[k], p[k], 1)[0]
    mag = np.where(FR <= f[-1], np.interp(FR, f, m), m[-1] + min(sm, 0) * (FR - f[-1]))
    pha = np.where(FR <= f[-1], np.interp(FR, f, p), p[-1] + sp * (FR - f[-1]))
    return np.exp(mag + 1j * np.where(FR < f[0], p[0] - sp * (f[0] - FR), pha))


def more_loss(db):
    return np.exp(-(1 + 1j) * np.sqrt(FR / 16) * math.log(10) / 20 * db)


def preset(pulse, c):
    return c[0] * np.roll(pulse, -PER_UI) + (1 - abs(c[0]) - abs(c[1])) * pulse + c[1] * np.roll(pulse, PER_UI)


def bits(pulse, t, before=8, after=180):
    """What one bit leaves at phase t of the bits around it."""
    return pulse[(t + PER_UI * np.arange(-before, after + 1)) % SIZE]


def quick(pulse, others):
    """Best sampling phase and a figure of merit: the bit against what is left of its neighbours in time and space."""
    peak, best, jitter = pulse.argmax(), (-9, 0), math.hypot(RANDOM_PS, PERIODIC_PS / 2) / (UI_PS / PER_UI)
    for t in range(peak - 24, peak + 20, 2):
        c = bits(pulse, t)
        if c[8] > 0:
            r = c.copy()
            r[8] = 0
            r[9:12] -= np.clip(r[9:12], -np.array(TAPS), TAPS)
            slope = (bits(pulse, t + 2) - bits(pulse, t - 2)) / 4
            best = max(best, (c[8] / math.sqrt((r ** 2).sum() + others ** 2 + jitter ** 2 * (slope ** 2).sum()), t))
    return best


def eye(pulse, others, t0, span=44):
    """Height in mV, width in UI, and the probability of every voltage at every phase for a transmitted 1."""
    top = max(120.0, 2.2 * np.abs(pulse).max())
    nv = 2048 if top < 250 else 4096
    dv = 2 * top / nv
    w, phase = 2 * np.pi * np.fft.rfftfreq(nv, dv), np.arange(-span, span + 1)
    c = np.array([bits(pulse, t0 + q) for q in phase])
    main = c[:, 8].copy()
    c[:, 8] = 0
    c[:, 9:12] -= np.clip(bits(pulse, t0)[9:12], -np.array(TAPS), TAPS)
    phi = np.ones((len(phase), len(w)))
    for col in c[:, np.abs(c).max(0) > 0.01].T:
        phi *= np.cos(np.outer(col, w))
    for x in others:                                                # a neighbour can have any phase
        k = np.abs(x).argmax()
        x = np.array([bits(x, k + q, 40, 120) for q in range(0, PER_UI, 8)])
        f = np.ones((len(x), len(w)))
        for col in x[:, np.abs(x).max(0) > 0.004].T:
            f *= np.cos(np.outer(col, w))
        phi *= f.mean(0)
    pdf = np.fft.fftshift(np.fft.irfft(phi * np.exp(-1j * np.outer(main, w)), nv), axes=1)
    q, step = np.arange(-20, 21), UI_PS / PER_UI
    g = sum(np.exp(-((q * step - s) / RANDOM_PS) ** 2 / 2) for s in (-PERIODIC_PS / 2, PERIODIC_PS / 2))
    g /= g.sum()
    pdf = np.maximum(sum(g[j] * pdf[np.clip(np.arange(len(phase)) + q[j], 0, len(phase) - 1)] for j in range(len(q))), 0)
    volt = (np.arange(nv) - nv // 2) * dv
    low = np.array([volt[np.searchsorted(r, BER)] for r in np.cumsum(pdf, 1)])      # a 1 stays above this, except once in 10^12
    a = b = low.argmax()
    if low[a] <= 0:
        return 2 * low[a], 0.0, phase, volt, pdf, low
    while a > 0 and low[a - 1] > 0:
        a -= 1
    while b < len(phase) - 1 and low[b + 1] > 0:
        b += 1
    return 2 * low.max(), (b - a + 1) / PER_UI, np.arange(len(phase)) - (a + b) / 2, volt, pdf, low


def receive(h, others=(), levels=range(-15, -4), presets=PRESETS):
    """Best setting of transmitter and receiver for a lane. Returns height, width, preset, equaliser and what eye() needs."""
    best = (-1e9,)
    for db in levels:
        e = EDGE * equaliser(db) * PER_UI * SWING / 2
        p, xs = np.fft.irfft(h * e, SIZE), [np.fft.irfft(x * e, SIZE) for x in others]
        for n in presets:
            c = PRESETS[n]
            q, ys = preset(p, c), [preset(x, c) for x in xs]
            merit, t = quick(q, math.sqrt(sum((y ** 2).sum() / PER_UI for y in ys)))
            if merit > best[0]:
                best = (merit, n, db, q, ys, t)
    _, n, db, q, ys, t = best
    height, width, *_ = eye(q, ys, t)
    return height, width, n, db, (q, ys, t)


# ---------------------------------------------------------------- 4. all lanes
WORLD: dict = {}


def solve(job):
    i, material, extra, with_neighbours = job
    h = onto(si.F, WORLD["loss"][material][i]) * more_loss(extra)
    near = WORLD["near"][material][i] if with_neighbours else {}
    return receive(h, [onto(FX, v) * more_loss(extra) for v in near.values()], range(-14, -7), (4, 5, 6, 7, 8))


def picture(job):
    """Density of the eye of one lane on a small grid: 65 phases of one bit, 121 voltages. In tenths of log10."""
    (q, ys, t), top = job
    _, _, phase, volt, pdf, low = eye(q, ys, t, 56)
    both = pdf + np.roll(pdf[:, ::-1], 1, axis=1)                  # a 1 and a 0
    edges = np.linspace(-top, top, 122)
    where = np.digitize(volt, edges) - 1
    grid = np.array([np.bincount(where[(where >= 0) & (where < 121)], row[(where >= 0) & (where < 121)], 121) for row in both])
    want = np.linspace(-0.5, 0.5, 65) * PER_UI
    grid = np.array([np.interp(want, phase, col) for col in grid.T]).T
    return np.round(10 * np.log10(np.maximum(grid / grid.max(), 1e-12))).astype(np.int16), np.interp(want, phase, np.maximum(low, 0))


def check():
    print("the receiver alone, on a smooth line without neighbours. PCIe 5.0 asks for 15 mV and 0.3 UI at 36 dB")
    for db in (24, 28, 32, 34, 36, 38):
        copper = math.log(10) / 20 * db * 0.45 * np.sqrt(FR / 16)
        h = np.exp(-copper - math.log(10) / 20 * db * 0.55 * FR / 16 - 1j * (2 * np.pi * FR * 1.5 + copper))
        height, width, n, level, _ = receive(h)
        print(f"  {db} dB: {height:5.1f} mV  {width:.2f} UI  preset P{n}  equaliser {level} dB")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=DATA)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        return check()
    fork = multiprocessing.get_context("fork")                      # the workers see WORLD without a copy
    with ProcessPoolExecutor(args.jobs, fork) as pool:
        WORLD["table"] = list(pool.map(side_by_side, GAPS))
    WORLD["lanes"], WORLD["ground"], WORLD["contacts"] = read_lanes()
    WORLD["solved"] = solved_vias()
    lanes, every = WORLD["lanes"], range(len(WORLD["lanes"]))
    WORLD["loss"] = {m: [loss(lane, *v) for lane in lanes] for m, v in MATERIALS.items()}
    with ProcessPoolExecutor(args.jobs, fork) as pool:
        near = list(pool.map(neighbours, [(i, *v) for v in MATERIALS.values() for i in every]))
    WORLD["near"] = {m: near[k * len(lanes):(k + 1) * len(lanes)] for k, m in enumerate(MATERIALS)}
    jobs = [(i, *r) for r in RUNS for i in every]
    with ProcessPoolExecutor(args.jobs, fork) as pool:
        eyes = list(pool.map(solve, jobs, chunksize=4))
        pictures = list(pool.map(picture, [(e[4], 120.0) for e in eyes[:len(lanes)]]))
    at = np.abs(si.F - 16).argmin()
    with open(args.out / "eye_pcie5.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("lane,lanes,materials,extra_loss_dB,neighbours,loss_dB,eye_mV,eye_UI,preset,equaliser_dB,strongest_neighbour,its_level_dB".split(","))
        for (i, m, extra, n), e in zip(jobs, eyes):
            level = {k: 20 * math.log10(np.abs(v)[FX <= 16].max()) for k, v in WORLD["near"][m][i].items()}
            first = max(level, key=level.get) if level and n else ""
            w.writerow([lanes[i]["name"], lanes[i]["group"], m, extra, "yes" if n else "no", f"{extra - 20 * math.log10(abs(WORLD['loss'][m][i][at])):.2f}",
                        f"{e[0]:.1f}", f"{e[1]:.2f}", f"P{e[2]}", e[3], first, f"{level[first]:.1f}" if first else ""])
    np.savez_compressed(args.out / "eye_pcie5_diagrams.npz", lane=np.array([x["name"] for x in lanes]), phase_UI=np.linspace(-0.5, 0.5, 65),
                        voltage_mV=np.linspace(-120, 120, 243)[1::2], density_tenth_log10=np.array([p[0] for p in pictures]), one_in_1e12_mV=np.array([p[1] for p in pictures]).round(2))
    for r in RUNS:
        for g in ("one board", "through the bridge"):
            s = [(e, lanes[j[0]]["name"]) for j, e in zip(jobs, eyes) if j[1:] == r and lanes[j[0]]["group"] == g]
            e, n = min(s, key=lambda v: min(v[0][0] / LIMIT_MV, v[0][1] / LIMIT_UI))
            bad = sum(v[0][0] < LIMIT_MV or v[0][1] < LIMIT_UI for v in s)
            print(f"{r[0]:10} +{r[1]} dB  neighbours {'yes' if r[2] else 'no ':3}  {g:18}  smallest {min(v[0][0] for v in s):5.1f} mV, {min(v[0][1] for v in s):.2f} UI  weakest {n} {e[0]:.1f} mV {e[1]:.2f} UI  under the limit {bad}/16")


if __name__ == "__main__":
    main()
