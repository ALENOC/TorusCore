#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""12 V input when one eFuse opens while the other branch stays on. [MODEL]

Question: which voltage reaches the converters of the branch that is still on?
The input peak alone does not answer it, because that branch has its own capacitors.
CSV on stdout.
"""
import csv
import itertools
import sys

SUPPLY = 12.6            # V, 12 V + 5%
R_SOURCE = 0.004         # ohm, cable and connector
FALL = 0.5e-6            # s, current fall of the opening eFuse
R_FUSE, L_BRANCH = 0.00065, 10e-9
LOAD = 5.0               # A, light load on the branch that stays on: worst case
TVS_R = (19.9 - 14.7) / 150.8


def run(l_in, amps, c_branch, esr, vbr):
    """Return input peak and branch peak in volts. Semi-implicit Euler, 1 ns steps for 60 us."""
    c_damp, dt = 440e-6 * 0.8, 1e-9
    i_in, i_br = amps + LOAD, LOAD
    v_damp = v_br = SUPPLY - R_SOURCE * i_in
    top_in = top_br = 0.0
    for n in range(60000):
        i_open = amps * max(0.0, 1 - n * dt / FALL)
        net = i_in - i_br - i_open
        v = v_damp + net * esr
        if v > vbr:      # clamp in parallel with the damped capacitors
            v = (v_damp / esr + vbr / TVS_R + net) / (1 / esr + 1 / TVS_R)
        v_damp += (v - v_damp) / esr / c_damp * dt
        i_in += (SUPPLY - R_SOURCE * i_in - v) / l_in * dt
        i_br += (v - v_br - R_FUSE * i_br) / L_BRANCH * dt
        v_br += (i_br - LOAD) / c_branch * dt
        top_in, top_br = max(top_in, v), max(top_br, v_br)
    return top_in, top_br


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["branch_on", "L_input_uH", "A_opened", "branch_uF", "damp_ESR_mohm", "TVS_VBR", "input_peak_V", "converter_peak_V"])
    # Effective ceramic capacitance at 12 V: 11 x 22 uF at 25%. Branch B adds 220 uF polymer at 80%.
    for (name, c), l_in, amps in itertools.product((("A", 60e-6), ("B", 236e-6)), (0.15e-6, 0.8e-6), (42, 84)):
        for esr, vbr in ((0.010, 13.3), (0.0175, 14.7)):
            a, b = run(l_in, amps, c, esr, vbr)
            out.writerow([name, round(l_in * 1e6, 2), amps, round(c * 1e6), esr * 1e3, vbr, f"{a:.2f}", f"{b:.2f}"])


if __name__ == "__main__":
    main()
