#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""3D FDTD (openEMS) of one 32 GT/s via pair, L1 to L6, against the distance of its only ground via.
Eight-layer stack of DESIGN_SPEC.md 3.2. Usage: via_pair_3d.py CASE OUTDIR, CASE = none | sym | distance in mm
"""
import sys
import numpy as np
np.float = float  # alias removed from NumPy, still used by older openEMS releases
from CSXCAD import ContinuousStructure
from openEMS import openEMS

case, out = sys.argv[1], sys.argv[2]
F0, FC = 13e9, 13e9
CU = [0, .1169, .2321, .6041, .9857, 1.3577, 1.4729, 1.5898]   # depth of L1..L8, mm
Z = [-d for d in CU]
P, W, PAD, DRILL, ANTI, X = .6, .14, .225, .1, .425, 4.0
fdtd = openEMS(NrTS=40000, EndCriteria=1e-4)
fdtd.SetGaussExcite(F0, FC)
fdtd.SetBoundaryCond(['PML_8'] * 4 + ['MUR', 'MUR'])
csx = ContinuousStructure(); fdtd.SetCSX(csx)
g = csx.GetGrid(); g.SetDeltaUnit(1e-3)
die = csx.AddMaterial('die', epsilon=4.15, kappa=2 * np.pi * 16e9 * 8.854e-12 * 4.15 * .016)
die.AddBox([-7, -5, Z[-1]], [7, 5, 0], priority=0)
cu = csx.AddMetal('cu')
holes = [(0, P / 2), (0, -P / 2)]
gnd = {'none': [], 'sym': [(0, 3 * P / 2), (0, -3 * P / 2)]}.get(case)
if gnd is None:
    gnd = [(0, P / 2 + float(case))]          # one side only: worst for mode conversion
yy = np.arange(-5, 5.0001, .05)
for k in (1, 3, 4, 6):                        # L2 L4 L5 L7, planes with round antipads
    cu.AddBox([-7, -5, Z[k]], [7, 5, Z[k]], priority=10)
    for x, y in holes:
        die.AddCylinder([x, y, Z[k] - .001], [x, y, Z[k] + .001], ANTI, priority=20)
for x, y in holes + gnd:
    cu.AddCylinder([x, y, Z[-1]], [x, y, 0], DRILL, priority=30)
for x, y in holes:
    for k in (0, 5, 7):
        cu.AddCylinder([x, y, Z[k] - .001], [x, y, Z[k] + .001], PAD, priority=30)
ports = []
for i, (s, y) in enumerate(((1, P / 2), (-1, -P / 2))):
    cu.AddBox([-X, y - W / 2, 0], [0, y + W / 2, 0], priority=25)
    cu.AddBox([0, y - W / 2, Z[5]], [X, y + W / 2, Z[5]], priority=25)
    ports.append(fdtd.AddLumpedPort(2 * i + 1, 45, [-X, y - W / 2, Z[1]], [-X, y + W / 2, 0], 'z', excite=s, priority=40))
    ports.append(fdtd.AddLumpedPort(2 * i + 2, 45, [X, y - W / 2, Z[6]], [X, y + W / 2, Z[5]], 'z', priority=40))
def lines(lo, hi, fine, step, coarse):
    a = list(np.arange(-fine, fine + 1e-9, step))
    for sgn, end in ((1, hi), (-1, -lo)):
        v, d = fine, step
        while v < end - 1e-9:
            d = min(d * 1.35, coarse); v = min(v + d, end); a.append(sgn * v)
    return a
def merge(a, need, tol):
    a = [v for v in a if min(abs(v - n) for n in need) > tol]
    return sorted(set(np.round(a + list(need), 5)))
g.AddLine('x', merge(lines(-7, 7, .5, .05, .2), [-X, X, 0], .02))
edges = [s * P / 2 + t for s in (1, -1) for t in (-W / 2, 0, W / 2)] + [y for _, y in gnd]
g.AddLine('y', merge(lines(-5, 5, .8, .05, .2) + [y + d for _, y in gnd for d in (-.1, -.05, .05, .1)], edges, .02))
z = [.1, .3, .7, 1.4, -Z[-1] * 0 + 2.4] + [Z[-1] - v for v in (.1, .3, .7, 1.4, 2.4)]
for a, b in zip(Z, Z[1:]):
    z += list(np.linspace(a, b, 5 if a - b > .2 else 4))
g.AddLine('z', sorted(set(np.round(z, 6))))
fdtd.Run(out, verbose=0, numThreads=4)
f = np.array([1, 4, 8, 12, 16, 20]) * 1e9
for p in ports: p.CalcPort(out, f, ref_impedance=45)
(p1, p2, n1, n2) = ports
inc = (p1.uf_inc - n1.uf_inc) / 2
db = lambda v: 20 * np.log10(np.maximum(abs(v), 1e-9))
rows = [db((p2.uf_ref - n2.uf_ref) / 2 / inc), db((p1.uf_ref - n1.uf_ref) / 2 / inc), db((p2.uf_ref + n2.uf_ref) / 2 / inc)]
for i, v in enumerate(f):
    print(f'{case},{v/1e9:.0f},' + ','.join(f'{r[i]:.3f}' for r in rows))
