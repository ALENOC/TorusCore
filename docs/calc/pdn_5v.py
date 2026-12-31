#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""5 V supply of one A256S module: impedance and load step with the parts that are fitted (F-25).

Compares five bulk capacitors of 9 mOhm (Panasonic 6TPF330M9L, fitted, D-62) with four of the same type
and with four of 6 mOhm (KEMET T530X337M010ATE006, the choice before), new and at the end of life.
End of life: 2.0 times the ESR limit and 20 % less capacitance. KEMET allows this after the endurance
test. Panasonic allows 20 % less capacitance and 1.5 times the loss factor, and gives no ESR value.
CSV on stdout. All values are [MODEL][TO-VERIFY].

Network: converter -> bulk capacitors -> plane -> ceramic capacitors at the socket -> contacts -> module.
The converter is an averaged model: a controlled current with the crossover frequency given below, a delay
of half a switching period and the real slope limits of the 1.2 uH inductor. Capacitors inside the module
are not known and not included. Needs numpy.

    python3 docs/calc/pdn_5v.py              # load steps
    python3 docs/calc/pdn_5v.py --impedance  # impedance at the socket without the converter
"""
import csv
import sys

import numpy as np

VIN, VOUT, L_OUT, F_SW = 11.4, 5.0, 1.2e-6, 600e3
T_OFF_MIN = 220e-9                                   # TPS548B28: largest minimum off time
DELAY = 0.5 / F_SW + T_OFF_MIN
POLE = 2 * np.pi * F_SW / 3                          # speed of the inductor current control
V_LOW, V_HIGH = 4.827, 5.162                         # DC range of the converter with 1 % resistors
R_CONTACT = 50e-3 / 82 + 50e-3 / 453                 # 82 supply and 453 ground contacts, 50 mOhm each at most
LIMIT = 50e-3                                        # project target for one load step
R_PLANE, L_PLANE = 0.114e-3, 0.06e-9
BULK_C, BULK_L = 330e-6, 2.5e-9                      # one capacitor: body and connection to the planes
MID = (4, 47e-6 * 0.25, 3e-3, 1.1e-9)                # 47 uF 0805 X5R at 5 V, on the other side of the board
HF = (16, 2.2e-6 * 0.40, 8e-3, 0.58e-9)              # 2.2 uF 0402 X5R at 5 V
CASES = [(f"{n} x {esr} mOhm", age, n, esr * 1e-3 * k, cap)
         for n, esr in ((5, 9), (4, 9), (4, 6)) for age, k, cap in (("new", 1.0, 1.0), ("end of life", 2.0, 0.8))]
CROSSOVERS = (30e3, 50e3, 80e3)
STEPS = (10.0, 15.0)
EDGES = (1e-6, 5e-6)


def branch(n, c, r, l):
    return c * n, r / n, l / n


def impedance(f, bulk, mid=MID, hf=HF):
    """(converter current -> socket voltage, load current -> socket voltage), without the converter."""
    s = 2j * np.pi * f

    def z(b):
        return b[1] + s * b[2] + 1 / (s * b[0])
    zb, zc = z(bulk), 1 / (1 / z(branch(*mid)) + 1 / z(branch(*hf)))
    zp = R_PLANE + s * L_PLANE
    return zb * zc / (zb + zp + zc), 1 / (1 / zc + 1 / (zb + zp))


def controller(fc, bulk):
    """Gain and integrator of the converter for the crossover fc, and the phase margin in degrees."""
    wi, s = 2 * np.pi * fc / 6, 2j * np.pi * fc
    loop = (1 + wi / s) * np.exp(-s * DELAY) / (1 + s / POLE) * impedance(fc, bulk)[0]
    return 1 / abs(loop), wi, 180 + np.degrees(np.angle(loop))


def step(jobs, sign, limits=True, record=None):
    """Largest voltage change at the module. jobs: list of (bulk, gain, wi, load step, edge time)."""
    n = len(jobs)
    cb, rb, lb = np.array([j[0] for j in jobs]).T
    g, wi, amp, edge = (np.array([j[i] for j in jobs]) for i in (1, 2, 3, 4))
    (cm, rm, lm), (ch, rh, lh) = branch(*MID), branch(*HF)
    dt, t_end = 2e-9, 80e-6
    up, down = ((1 - T_OFF_MIN * F_SW) * VIN - VOUT) / L_OUT, -VOUT / L_OUT
    lag = int(round(DELAY / dt))
    ring = np.zeros((lag, n))
    x = np.zeros((5, n))                             # i_plane, i_mid, v_bulk, v_mid, v_hf (changes only)
    il, integ, worst = np.zeros(n), np.zeros(n), np.zeros(n)
    a11, a12, a22 = L_PLANE + lb + lh, -lh, lm + lh
    det = a11 * a22 - a12 * a12

    def slope(x, il, dil, io, dio):
        ip, im, vb, vm, vh = x
        r1 = lb * dil + rb * (il - ip) + vb + lh * dio - rh * (ip - im - io) - vh - R_PLANE * ip
        r2 = -lh * dio + rh * (ip - im - io) + vh - rm * im - vm
        dip, dim = (r1 * a22 - a12 * r2) / det, (a11 * r2 - a12 * r1) / det
        vs = lh * (dip - dim - dio) + rh * (ip - im - io) + vh
        return np.array([dip, dim, (il - ip) / cb, im / cm, (ip - im - io) / ch]), vs

    for k in range(int(t_end / dt)):
        t = k * dt
        io, dio = sign * amp * np.minimum(t / edge, 1.0), np.where(t < edge, sign * amp / edge, 0.0)
        dil = (ring[k % lag] - il) * POLE
        if limits:
            dil = np.clip(dil, down, up)
        k1, vs = slope(x, il, dil, io, dio)
        k2, _ = slope(x + 0.5 * dt * k1, il + 0.5 * dt * dil, dil, io + 0.5 * dt * dio, dio)
        x, il, integ = x + dt * k2, il + dt * dil, integ - vs * dt
        ring[k % lag] = g * (-vs + wi * integ)
        vmod = vs - R_CONTACT * io
        worst = np.maximum(worst, -sign * vmod)
        if record is not None:
            record.append(vs.copy())
    return worst


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    if "--impedance" in sys.argv:
        freq = [1e5, 2e5, 5e5, 8e5, 1e6, 2e6, 5e6, 1e7, 2e7]
        out.writerow(["bulk", "age", "ceramics"] + [f"{f/1e6:g}_MHz_mOhm" for f in freq] + ["largest_0.1_to_20_MHz_mOhm", "at_MHz"])
        dense = np.logspace(5, np.log10(2e7), 4000)
        for part, age, n_bulk, esr, cap in CASES:
            bulk = branch(n_bulk, BULK_C * cap, esr, BULK_L)
            for name, nm, nh in (("fitted: 4 x 47 uF, 16 x 2.2 uF", 4, 16), ("first plan: 10 x 47 uF, 24 x 2.2 uF", 10, 24)):
                z = [abs(impedance(f, bulk, (nm,) + MID[1:], (nh,) + HF[1:])[1]) for f in np.r_[freq, dense]]
                i = int(np.argmax(z[len(freq):]))
                out.writerow([part, age, name] + [f"{v*1e3:.2f}" for v in z[:len(freq)]] + [f"{z[len(freq)+i]*1e3:.2f}", f"{dense[i]/1e6:.2f}"])
        return 0
    rows, jobs = [], []
    for part, age, n_bulk, esr, cap in CASES:
        bulk = branch(n_bulk, BULK_C * cap, esr, BULK_L)
        for fc in CROSSOVERS:
            g, wi, pm = controller(fc, bulk)
            for edge in EDGES:
                for amp in STEPS:
                    rows.append([part, age, fc, pm, edge, amp])
                    jobs.append((bulk, g, wi, amp, edge))
    drop, rise = step(jobs, +1), step(jobs, -1)
    out.writerow(["bulk", "age", "loop_crossover_kHz", "phase_margin_deg", "load_edge_us", "load_step_A",
                  "largest_drop_mV", "largest_rise_mV", "lowest_module_V", "highest_module_V", "inside_50_mV"])
    for (part, age, fc, pm, edge, amp), d, r in zip(rows, drop, rise):
        out.writerow([part, age, f"{fc/1e3:.0f}", f"{pm:.0f}", f"{edge*1e6:.0f}", f"{amp:.0f}", f"{d*1e3:.1f}", f"{r*1e3:.1f}",
                      f"{V_LOW - d:.3f}", f"{V_HIGH + r:.3f}", "yes" if max(d, r) <= LIMIT else "no"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
