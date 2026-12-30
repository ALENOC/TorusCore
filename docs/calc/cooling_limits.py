#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Own fans, full auxiliary loads. Solve fan balance at each inlet and duty.
The example pressure and contact derating is a sensitivity, not a tolerance.
"""
import csv
import sys

from thermal_a4 import bottom_dram_path, solve_coupled_backplate_vc
from thermal_sim_a4 import FAN_BY_ID, fan_power_w, fan_spl_dba, solve_operating_point

FAN = FAN_BY_ID['sanace_40_9ga_x2']
KITS = [  # D-48: quiet kit up to 35 C inlet, hot kit above. W, inlet, fan %
    ('quiet', 'sanace_40_9ga_x2', [(200, 30, 63), (215, 35, 80)]),
    ('hot', 'mechatronics_4028_24k_x2', [(200, 30, 48), (215, 35, 61), (215, 42, 85),
                                         (215, 45, 92), (233, 35, 70), (233, 42, 92)]),
]


def check(inlet, watts, duty, pressure, contact, base=FAN):
    fan = dict(base, dp_max_mmh2o=base['dp_max_mmh2o'] * pressure)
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
    out.writerow(['kit', 'W', 'inlet_C', 'fan_pct', 'pressure_fraction', 'contact_K_W',
                  'total_CFM', 'module_C', 'bottom_DRAM_C', 'margin_C', 'min_fan_pct_2C', 'dBA', 'fan_W'])
    for kit, fan_id, points in KITS:
        fan = FAN_BY_ID[fan_id]
        for watts, inlet, pct in points:
            for pressure, contact in [(1, .50), (.90, .75)]:
                def at(speed):
                    return check(inlet, watts, speed / 100, pressure, contact, fan)

                flow, module, dram = at(pct)
                minimum = next((d for d in range(20, 101) if max(at(d)[1:]) <= 78), 'none')
                out.writerow([kit, watts, inlet, pct, pressure, contact,
                              *(f'{x:.2f}' for x in (flow, module, dram, 80 - max(module, dram))), minimum,
                              f'{fan_spl_dba(fan, pct / 100):.1f}', f'{fan_power_w(fan, pct / 100):.1f}'])


if __name__ == '__main__':
    main()
