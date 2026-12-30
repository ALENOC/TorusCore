#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Screen the routed SFP+ paths at 10.3125 Gb/s using kisi net and scikit-rf.
Run with --extract to create four-port files in a scratch directory.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import skrf as rf

BOARD = Path(__file__).resolve().parents[2] / 'hardware' / 'TorusCore_A4_Base'
NYQUIST = 5.15625e9
ALLOWANCE = 1.3  # dB, connector and mux together [MODEL]
LIMIT = 8.2      # project screen at Nyquist, dB


def paths():
    for port in range(2):
        host = f'M{port}_P3'
        yield f'SFP{port}_RD_P', [f'{host}_RX_P']
        yield f'SFP{port}_TD_P', [f'{host}_TX_P', f'{host}_TX_RAW_P']


def extract(directory, material, foil):
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for ext in ('.kicad_pcb', '.kicad_pro', '.kicad_dru', '.kisi.json'):
            shutil.copy(BOARD / (BOARD.name + ext), tmp)
        pcb = Path(tmp) / (BOARD.name + '.kicad_pcb')
        options = ['--roughness', 'hvlp'] if foil else []
        if material:
            config = pcb.with_suffix('.kisi.json')
            data = json.loads(config.read_text())
            for layer in data['stackup']['dielectrics']:
                layer.update(epsilon_r=material[0], loss_tangent=material[1])
            config.write_text(json.dumps(data))
        for net, host in paths():
            for name in [net, *host]:
                subprocess.run(['kisi', 'net', pcb, name, *options, '--s4p', directory / (name + '.s4p')],
                               check=True, stdout=subprocess.DEVNULL)


def loss(directory, name):
    # kisi order P near, N near, P far, N far. Interpolate magnitude
    # in dB, as phase rotates quickly on the long runs.
    n = rf.Network(str(directory / (name + '.s4p')))
    if n.nports != 4 or not np.allclose(n.z0, 50) or not n.f[0] <= NYQUIST <= n.f[-1]:
        raise ValueError(f'wrong port count, impedance or band for {name}')
    n.se2gmm(p=2)
    if not np.isfinite(n.s).all():
        raise ValueError(f'invalid S parameters for {name}')
    return -np.interp([NYQUIST, 0.625e9], n.f, n.s_db[:, 1, 0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scratch', type=Path)
    parser.add_argument('--extract', action='store_true')
    args = parser.parse_args()
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['material', 'section', 'cage_to_mux_dB', 'host_copper_dB',
                  'connector_mux_dB', 'total_dB', 'margin_dB', 'copper_at_625MHz_dB'])
    for folder, label, material in [('rf', 'NP-175F', None), ('foil', 'NP-175F-HVLP', None),
                                    ('midrf', 'M-HVLP', (3.68, .0074)), ('ll', 'L-HVLP', (3.34, .0037))]:
        directory = args.scratch / folder
        if args.extract:
            extract(directory, material, folder != 'rf')
        for net, host in paths():
            long_run = loss(directory, net)
            short_run = sum(loss(directory, name) for name in host)
            total = long_run[0] + short_run[0] + ALLOWANCE
            out.writerow([label, net[:-2], *(f'{x:.3f}' for x in
                          (long_run[0], short_run[0], ALLOWANCE, total, LIMIT - total,
                           long_run[1] + short_run[1]))])


if __name__ == '__main__':
    main()
