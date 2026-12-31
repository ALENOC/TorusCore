#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Audit every AXLink via against the 0.80 mm return rule and L1 launch.
Report coordinates in board mm. The distance test uses integer nm.
"""
import csv
import sys
from collections import defaultdict
from math import sqrt
from pathlib import Path

import pcbnew as p

HW = Path(__file__).resolve().parents[2] / 'hardware'
LIMIT = 800000


def xy(point):
    return point.x, point.y


def scan(path):
    b = p.LoadBoard(str(path))
    grounds, signals = [], []
    top = defaultdict(set)
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            if t.GetNetname() == 'GND':
                grounds.append(xy(t.GetPosition()))
            elif 'AXLINK' in t.GetNetClassName():
                signals.append(t)
        elif t.GetLayer() == p.F_Cu:
            top[t.GetNetname()].update([xy(t.GetStart()), xy(t.GetEnd())])
    lands = defaultdict(list)
    for pad in b.GetPads():
        if pad.HasHole() and pad.GetNetname() == 'GND' and pad.GetAttribute() == p.PAD_ATTRIB_PTH:
            grounds.append(xy(pad.GetPosition()))
        if pad.IsOnLayer(p.F_Cu):
            lands[pad.GetNetname()].append(pad)
    rows = []
    for via in signals:
        net = via.GetNetname()
        at = via.GetPosition()
        x, y = xy(at)
        dist, gx, gy = min(((x-a)**2 + (y-c)**2, a, c) for a, c in grounds)
        launch = (x, y) in top[net] or any(pad.GetEffectiveShape(p.F_Cu).Collide(at, 0)
                                           for pad in lands[net])
        rows.append((net, x, y, gx, gy, dist, launch))
    return sorted(rows)


def main():
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['board', 'net', 'x_mm', 'y_mm', 'ground_x_mm', 'ground_y_mm',
                  'distance_mm', 'over_limit', 'L1_connected'])
    for side, expected in [('Base', 208), ('Mezz', 208)]:
        board = f'TorusCore_A4_{side}'
        rows = scan(HW / board / (board + '.kicad_pcb'))
        if len(rows) != expected or not all(row[-1] for row in rows):
            raise ValueError(f'{side}: check via count or L1 connections')
        for net, x, y, gx, gy, dist, launch in rows:
            out.writerow([side, net, *(f'{q/1e6:.6f}' for q in (x, y, gx, gy, sqrt(dist))),
                          int(dist > LIMIT**2), int(launch)])
        print(side, len(rows), 'over', sum(r[-2] > LIMIT**2 for r in rows),
              'max mm', sqrt(max(r[-2] for r in rows))/1e6, file=sys.stderr)


if __name__ == '__main__':
    main()
