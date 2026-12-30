#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Independent 16 GHz S-matrix cascade for A4. Shared geometry and component
assumptions with si_bridge17, different solver. CSV on stdout. [MODEL]
"""
import csv
import math
import sys
from functools import lru_cache

import numpy as np
import skrf as rf

from si_bridge17 import HW, bridge_links, routed, si

FREQ = rf.Frequency(16, 16, 1, 'ghz')
PORT = 42.5
OMEGA = 2j * math.pi * 16  # per ns
NP = math.log(10) / 20
# Effective Dk, Df and required maximum total loss (dB/mm). The last
# entry is a coupon requirement, not a supplier specification.
MATERIAL = {
    **routed.MATERIAL,
    'Q': (4.25, 0.0192, 0.085),  # screened standard stack, same Dk and Df corner as W
    'P': (4.25, 0.0192, 0.090),
    'R': (4.25, 0.0192, 0.080),
    'M': (3.68, 0.0074, 0.062),
    'L': (3.34, 0.0037, 0.050),
    'H': (3.34, 0.0037, 0.045),
}


@lru_cache(None)
def medium(key, z):
    dk, df, loss = MATERIAL[key]
    phase = OMEGA * math.sqrt(dk) / 299.792458
    skin = NP * loss - phase.imag * df / 2
    gamma = NP * loss + phase + 1j * skin
    return rf.media.DefinedGammaZ0(FREQ, z0_port=PORT, z0=z, gamma=gamma * 1000)


def launch(db, ns, z):
    theta = (1 + 1j) * NP * db + OMEGA * ns
    return rf.media.DefinedGammaZ0(FREQ, z0_port=PORT, z0=z, gamma=theta).line(1, 'm')


@lru_cache(None)
def via(key, depth, before, after):
    barrel = medium(key, 50)
    through = barrel.line(depth, 'mm')
    if before:
        through = barrel.shunt_delay_open(before / 0.9, 'mm') ** through
    if after:
        through = through ** barrel.shunt_delay_open(after / 0.9, 'mm')
    return through


@lru_cache(None)
def coupling(key):
    line = medium(key, PORT)
    patch = medium(key, 43.25).line(0.4, 'mm')
    pad = line.shunt_capacitor(35e-15)
    return (patch ** pad ** line.resistor(.040) ** line.inductor(.15e-9)
            ** line.capacitor(220e-9) ** pad ** patch)


@lru_cache(None)
def link(key, length, depth, stub):
    socket = launch(1.2, .040, 46)
    return (socket ** via(key, depth, 0, stub) ** medium(key, PORT).line(length, 'mm')
            ** via(key, depth, stub, 0) ** socket)


@lru_cache(None)
def section(key, segments):
    pieces = [via(key, s.mm, *s.stubs) if s.stubs else medium(key, PORT).line(s.mm, 'mm')
              for s in segments]
    return rf.network.cascade_list(pieces)


def solve(lane, geometry, keys):
    tx, bridge, rx = keys
    end = launch(5, .045, PORT)
    legs = []
    for raw, send, receive in lane.legs:
        net = (end ** section(tx, raw) ** coupling(tx) ** section(tx, send)
               ** link(bridge, *geometry) ** section(rx, receive) ** end)
        if not net.is_passive():
            raise ValueError(f'non-passive {lane.name}')
        legs.append(net.s[0, 1, 0])
    return -20 * math.log10(abs(sum(legs) / 2))


def eye_check(lane, geometry, keys, loss):
    # Reuse the wideband reference implementation only for symmetric
    # carrier options. The S-matrix result above must agree at Nyquist.
    key, bridge, _ = keys
    si.TIERS[key] = MATERIAL[key]
    length, depth, stub = geometry
    si.BRIDGES[bridge] = (length, *MATERIAL[bridge], depth, stub)
    row = si.analyze(lane, key, bridge)[0]
    np.testing.assert_allclose(-row['SDD21_dB'], loss, atol=1e-6)
    return row['eye_mV'], row['eye_UI'], row['errors']


def main():
    boards = [routed.board_routes(HW / f'TorusCore_A4_{s}' / f'TorusCore_A4_{s}.kicad_pcb')
              for s in ('Base', 'Mezz')]
    links = bridge_links('A4')
    cases = ['NNN', 'WWW', 'QQQ', 'QWQ', 'RWR', 'WWM', 'MWM', 'WHW', 'PHP', 'QHQ', 'PLP', 'QLQ', 'WLW', 'LWW', 'WWL', 'LLW', 'WLL', 'LWL', 'LLL']
    out = csv.writer(sys.stdout, lineterminator='\n')
    eyes = ['QQQ', 'RWR', 'WHW', 'PHP', 'PLP']
    out.writerow(['lane', *cases, *(f'{k}_{metric}' for k in eyes for metric in ('mV', 'UI', 'errors'))])
    # Key order is PCB-A, bridge, PCB-B regardless of signal direction.
    baseline = HW.parent / 'docs/simulations/data/channels_cross_board.csv'
    with baseline.open() as f:
        ref = {(r['lane'], r['tier']): -float(r['SDD21_dB']) for r in csv.DictReader(f)
               if r['bridge'] == 'Bridge-A4' and r['rate_GT_s'] == '32'}
    for lane in si.lanes(*boards, 'Bridge-A4', 32):
        up = lane.name[1] in '01'
        geometry = links['125' if lane.name[1] in '02' else '195', 'AB' if up else 'BA']
        losses = [solve(lane, geometry, k if up else k[::-1]) for k in cases]
        np.testing.assert_allclose(losses[:2], [ref[lane.name, t] for t in 'NW'], atol=1e-6)
        results = [eye_check(lane, geometry, k, losses[cases.index(k)]) for k in eyes]
        out.writerow([lane.name, *(f'{x:.4f}' for x in losses),
                      *(f'{x:.3f}' for result in results for x in result)])


if __name__ == '__main__':
    main()
