#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Channel budget of the cross-board lanes with the real copper length of the routed boards.

si_bridge_a4.py --layout can take a shorter way through a pad than the signal does. This script follows
the shared end points of tracks and vias and takes the shortest copper path from pad to pad, then runs
the same channel model. Needs the KiCad 10 Python module (pcbnew) and numpy.

  python3 docs/calc/si_routed_a4.py --out-dir /tmp/si_routed      writes channels.csv and the summary
"""
import argparse
import collections
import heapq
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import si_bridge_a4 as si  # noqa: E402

# NP-175F: Dk, Df, loss in dB/mm at 16 GHz. N is nominal, W is the worst case of DESIGN_SPEC.md Section 3.1.
MATERIAL = {"N": (4.10, 0.016, 0.080), "W": (4.25, 0.0192, 0.096)}


def board_routes(path):
    import pcbnew as p

    board, z = p.LoadBoard(str(path)), si.stack(path)
    copper = [p.F_Cu, *(getattr(p, f"In{i}_Cu") for i in range(1, 7)), p.B_Cu]
    pads = collections.defaultdict(dict)
    tracks, vias = collections.defaultdict(list), collections.defaultdict(list)
    for f in board.GetFootprints():
        for d in f.Pads():
            pads[d.GetNetname()][f.GetReference()] = d
    for t in board.GetTracks():
        (vias if isinstance(t, p.PCB_VIA) else tracks)[t.GetNetname()].append(t)

    def key(q, layer):
        return round(q.x / 1000), round(q.y / 1000), layer

    def graph(net, ends):
        g = collections.defaultdict(list)
        for t in tracks[net]:
            a, b, mm = key(t.GetStart(), t.GetLayer()), key(t.GetEnd(), t.GetLayer()), t.GetLength() / 1e6
            g[a].append((b, mm, None))
            g[b].append((a, mm, None))
        for v in vias[net]:
            at = v.GetPosition()
            on = [x for x in copper if key(at, x) in g
                  or any(d.IsOnLayer(x) and d.GetEffectiveShape(x).Collide(at, 0) for d in ends.values())]
            for i in on:
                for j in on:
                    if i != j:
                        g[key(at, i)].append((key(at, j), 1e-6, (copper.index(i), copper.index(j))))
        for ref, d in ends.items():
            c = d.GetPosition()
            for k in list(g):
                if isinstance(k, tuple) and d.IsOnLayer(k[2]) and d.GetEffectiveShape(k[2]).Collide(p.VECTOR2I(k[0] * 1000, k[1] * 1000), 2000):
                    mm = math.dist((k[0] / 1e3, k[1] / 1e3), (c.x / 1e6, c.y / 1e6))
                    g[ref].append((k, mm, None))
                    g[k].append((ref, mm, None))
        return g

    def trace(net, source):
        ends = pads[net]
        assert len(ends) == 2, net
        first, last = sorted(ends, key=lambda r: not r.startswith(source))
        assert first.startswith(source), net
        g, dist, back, queue, n = graph(net, ends), {first: 0}, {}, [(0, 0, first)], 0
        while queue:
            d0, _, u = heapq.heappop(queue)
            if u == last:
                break
            if d0 > dist[u]:
                continue
            for v, mm, hop in g[u]:
                if d0 + mm < dist.get(v, 1e9):
                    dist[v], back[v], n = d0 + mm, (u, mm, hop), n + 1
                    heapq.heappush(queue, (d0 + mm, n, v))
        assert last in back, f"{net} is not connected"
        path_, u = [], last
        while u != first:
            u, mm, hop = back[u]
            path_.append((mm, hop))
        out = []
        for mm, hop in reversed(path_):
            if hop:
                lo, hi = min(hop), max(hop)
                stubs = (z[lo], z[-1] - z[hi])
                out.append(si.Segment(z[hi] - z[lo], stubs if hop[0] < hop[1] else stubs[::-1]))
            elif out and out[-1].stubs is None:
                out[-1] = si.Segment(out[-1].mm + mm)
            else:
                out.append(si.Segment(mm))
        return tuple(out)

    return trace


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    si.board_routes, si.TIERS = board_routes, MATERIAL
    sys.argv = ["si_bridge_a4.py", "--layout", "--no-plots", "--out-dir", args.out_dir]
    si.main()
