#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Loss of the routed SFP+ paths at 10.3125 Gb/s, with kisi net and scikit-rf.
Run with --extract to create four-port files in a scratch directory.

The margin uses the largest loss between 0.05 and 5.156 GHz. A value at 5.156 GHz alone can hide a dip:
the first layout of the receive path of port 1 lost 7.7 dB there, but 13.8 dB at 4.6 GHz.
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
BAND = np.linspace(0.05e9, NYQUIST, 2043)
ALLOWANCE = 0.65  # dB each for the connector and for the switch chip [MODEL]
LIMIT = 8.2      # project limit up to Nyquist, dB


def paths():
    """Section, copper on the cage side, copper on the module side, allowance in dB.

    Port 0 is one path. The retimer divides each direction of port 1 into two (D-47).
    """
    host = 'M{}_P3_{}_P'.format
    yield 'SFP0_RD', ['SFP0_RD_P'], [host(0, 'RX')], 2 * ALLOWANCE
    yield 'SFP0_TD', ['SFP0_TD_P'], [host(0, 'TX'), host(0, 'TX_RAW')], 2 * ALLOWANCE
    yield 'SFP1_RD_cage', ['SFP1_RD_P'], [], ALLOWANCE
    yield 'SFP1_RD_module', [], ['SFP1_RD_MUX_P', host(1, 'RX')], ALLOWANCE
    yield 'SFP1_TD_cage', ['SFP1_TD_P'], [], ALLOWANCE
    yield 'SFP1_TD_module', [], ['SFP1_TD_MUX_P', host(1, 'TX'), host(1, 'TX_RAW')], ALLOWANCE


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
        for _, cage, module, _ in paths():
            for name in cage + module:
                subprocess.run(['kisi', 'net', pcb, name, *options, '--s4p', directory / (name + '.s4p')],
                               check=True, stdout=subprocess.DEVNULL)


def loss(directory, name):
    """Differential loss in dB at every frequency of BAND."""
    # kisi order P near, N near, P far, N far. Interpolate magnitude
    # in dB, as phase rotates quickly on the long runs.
    n = rf.Network(str(directory / (name + '.s4p')))
    if n.nports != 4 or not np.allclose(n.z0, 50) or not n.f[0] <= BAND[0] or not NYQUIST <= n.f[-1]:
        raise ValueError(f'wrong port count, impedance or band for {name}')
    n.se2gmm(p=2)
    if not np.isfinite(n.s).all():
        raise ValueError(f'invalid S parameters for {name}')
    return -np.interp(BAND, n.f, n.s_db[:, 1, 0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scratch', type=Path)
    parser.add_argument('--extract', action='store_true')
    args = parser.parse_args()
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['material', 'section', 'cage_side_dB', 'module_side_dB',
                  'connector_mux_dB', 'total_dB', 'largest_total_dB', 'largest_at_GHz', 'margin_dB', 'copper_at_625MHz_dB'])
    for folder, label, material in [('rf', 'NP-175F', None), ('foil', 'NP-175F-HVLP', None),
                                    ('midrf', 'M-HVLP', (3.68, .0074)), ('ll', 'L-HVLP', (3.34, .0037))]:
        directory = args.scratch / folder
        if args.extract:
            extract(directory, material, folder != 'rf')
        for section, cage, module, allowance in paths():
            side = [sum((loss(directory, name) for name in names), np.zeros(len(BAND))) for names in (cage, module)]
            path = side[0] + side[1] + allowance
            worst = int(path.argmax())
            low = np.interp(0.625e9, BAND, side[0] + side[1])
            out.writerow([label, section, *(f'{x:.3f}' for x in
                          (side[0][-1], side[1][-1], allowance, path[-1], path[worst], BAND[worst] / 1e9,
                           LIMIT - path[worst], low))])


if __name__ == '__main__':
    main()
