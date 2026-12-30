#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Own fans, full auxiliary loads. Solve fan balance at each inlet and duty.
The example pressure and contact derating is a sensitivity, not a tolerance.
"""
import csv
import sys

from thermal_a4 import bottom_dram_path, solve_coupled_backplate_vc
from thermal_sim_a4 import FAN_BY_ID, solve_operating_point

FAN = FAN_BY_ID['sanace_40_9ga_x2']


def check(inlet, watts, duty, pressure, contact):
    fan = dict(FAN, dp_max_mmh2o=FAN['dp_max_mmh2o'] * pressure)
    op = solve_operating_point(fan, duty, inlet, watts)
    nodes = solve_coupled_backplate_vc(inlet, op['r_sa'], 12, p_som_hs_w=watts)
    if nodes['energy_res_pct'] > 1e-8:
        raise ArithmeticError('heat balance')
    dram = bottom_dram_path(1.062, plate_c=nodes['t_bp_c'], contact_kw=contact)
    # Use the hotter of the standalone and coupled module estimates.
    module = op['t_ttp_c'] + max(0, nodes['t_vc_c'] - op['t_vc_c'])
    return op['q_tot_cfm'], module, dram['case_c']


def main():
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['W', 'inlet_C', 'fan_pct', 'pressure_fraction', 'contact_K_W',
                  'total_CFM', 'module_C', 'bottom_DRAM_C', 'margin_C', 'min_fan_pct_2C'])
    for watts, inlet, pct in [(200, 30, 60), (215, 35, 72), (215, 42, 100),
                              (215, 45, 100), (233, 42, 100), (233, 35, 100)]:
        for pressure, contact in [(1, .50), (.90, .75)]:
            def at(speed):
                return check(inlet, watts, speed / 100, pressure, contact)

            flow, module, dram = at(pct)
            minimum = next((d for d in range(35, 101) if max(at(d)[1:]) <= 78), 'none')
            out.writerow([watts, inlet, pct, pressure, contact,
                          *(f'{x:.2f}' for x in (flow, module, dram, 80 - max(module, dram))), minimum])


if __name__ == '__main__':
    main()
