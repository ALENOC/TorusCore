#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Heat, air and height budget of TorusCore-A4 Rev. 1.8 [MODEL][TO-VERIFY] (THM-1 open: nothing is measured yet).

  1. Heat of every part of the card.
  2. Fins of the heatsink (D-70): one channel formula for heat and pressure drop, used by all the other scripts.
     Laminar flow below Re 2000, turbulent above 3200, smooth in between (Shah-London, Gnielinski, Darcy).
  3. Chip temperature with the air of a server, 25 CFM.
  4. Other parts: converters, PCIe switch, SFP+, SSDs.
  5. Heights and tolerances against the limit for two slots.
  6. Check of the formula against the numbers published for Rev. 1.4.

The heatsink has two side plates with flat heat pipes and a stack of aluminium fins between them. The temperature of the bare
chips comes from the 3D heat calculation in heatsink_a4.py: its result is HEAT_TABLE. The fans of the card are in
thermal_sim_a4.py, the memory of the modules in cooling_limits.py.
"""

import math

# Heights. Carrier, connector and module board from the KiCad export and from the 3D model 3106B of Axera (2026-12-18), which has
# the connector. Main chip from the newer 3D model of Axera (2026-12-24): bare chip without lid, its frame stands 0.1 mm higher.
# [MODEL][TO-VERIFY] AX-5: Axera must confirm the height of the chip before the heatsink is made.
CARRIER_MM = 1.640       # 1.57 mm board + 0.07 mm outer copper and mask in the KiCad STEP
SOCKET_MM = 1.013        # press-on connector
SOM_PCB_MM = 1.600       # board of the module
SOC_MM = 2.437           # bare chip over the module board
SOC_TIM_MM = 0.050       # phase change compound PTM7950 after the first heat cycle
BLOCK_MM = 1.000         # copper block that enters the frame of the chip: the only size that follows the real chip height
BASE_MM = 2.000          # side plate of the heatsink: flat heat pipes with copper strips beside them
STACK_MM = 13.000        # space between the two side plates, filled by the stack of fins
FIN_HEIGHT_MM = 12.400   # free height for the air: without the folded feet of the fins (0.2 mm) and the solder (0.1 mm)
CORE_MM = 2.0 * BASE_MM + STACK_MM  # 17.000 mm heatsink without the blocks
CORE_BASE_MM = CARRIER_MM + SOCKET_MM + SOM_PCB_MM + SOC_MM + SOC_TIM_MM + BLOCK_MM  # 7.740 mm
COVER_MM = 4.100         # free depth over the two tall inductors of a module, from the outer face of the plate
BP_B_MM = 1.400          # upper backplate with its 0.06 mm gap to PCB-B (32.54 to 33.88 mm)

# Fins (D-70): aluminium 1050, nickel plated, folded feet, soldered
N_FIN_DEFAULT = 54
T_FIN_DEFAULT = 0.200
K_FIN = 220.0
W_FIN_DEFAULT = 80.0
L_FIN_DEFAULT = 176.0
POCKET_FRAC_W_DEFAULT = 0.06     # share of the plates above the four covers of the tall inductors
POCKET_RECESS_MM_DEFAULT = 2.30  # the covers reach this far into the air

# Heat of one module at full load, W: the chip with its supply circuits and eight memory packages, four on each side
MODULE_W, CHIP_W, MEMORY_W = 52.0, 44.0, 1.0
# Result of heatsink_a4.py, which checks that this table is up to date. Each row: heat capacity of the air between the fins in W/K,
# then the rise over the inlet air in K for the warmest chip and for the copper under the warmest memory pad,
# each for 1 W in every chip, 1 W at every memory pad of the heatsink and 1 W spread over each plate.
HEAT_TABLE = (
    (2.0723, 2.1378, 7.7088, 0.9367, 1.9615, 7.9258, 0.9516),
    (3.4084, 1.4064, 4.7877, 0.5728, 1.2279, 4.9961, 0.5848),
    (5.0144, 1.0616, 3.4113, 0.4018, 0.8801, 3.6076, 0.4114),
    (7.1567, 0.8545, 2.5850, 0.2996, 0.6697, 2.7681, 0.3070),
    (9.8350, 0.7277, 2.0796, 0.2374, 0.5401, 2.2510, 0.2432),
    (13.0491, 0.6454, 1.7517, 0.1972, 0.4555, 1.9135, 0.2018),
)
BYPASS_CORE_FRAC_DEFAULT = 0.88  # 12% of the air passes outside the fins
DUCT_LOSS_MULT_DEFAULT = 1.05    # uneven flow through the fins

# Rev. 1.7 bracket grille (D-35): two rows of rounded rectangular holes behind the slot opening of the PC case, one row for the
# switch channel. No side is longer than 6.6 mm, so a hole stays closed for radio waves up to about 22 GHz.
# [MODEL][TO-VERIFY] The case leaves about 14 mm x 90 mm free behind each slot; the rib between the slots carries no holes.
VENT_BAR_MM = 0.9
VENT_CORNER_R_MM = 0.8
VENT_WINDOWS_MM = ((13.8, 99.8, 18.6, 32.6, 14, 2), (34.6, 51.4, 4.2, 10.8, 3, 1))  # y0, y1, z0, z1, columns, rows
# y0 stays above 12.75 mm: below that line the space belongs to the parts of the motherboard.
VENT_CASE_SLOTS_MM = ((-1.7, 12.3), (18.6, 32.6))
# From the 3D flow (flow3d_a4.py) at 24.64 CFM. The air reaches the grille unevenly: exit loss 1.53 times the one of an even flow,
# 1.39 after correction for the holes, which are 4.4% smaller on its grid.
VENT_UNEVEN = 1.40
# Intake plenum, uneven entry into the fins and exhaust ramps: loss of the 3D flow beyond the fin core and the grille.
# 80 Pa without the SSD heatsinks, 12 Pa more with their bases in the duct
DUCT_EXTRA_PA, DUCT_EXTRA_CFM = 92.0, 24.64
# Fins of the four SSD heatsinks (D-39), drag at 24.64 CFM: 28 fins of 20 x 5.5 x 0.5 mm at 14.4 m/s (3D flow of the free duct at the same places),
# turbulent skin friction 0.02 on both sides and blunt front edge 1.2, over 957 mm2 of duct. The grid of flow3d_a4.py is too coarse for them.
SSD_FIN_PA = 28 * (2 * 20.0 * 5.5 * 0.02 + 0.5 * 5.5 * 1.2) * 0.5 * 1.10 * 14.4**2 / 957.0


def vent_holes() -> list[tuple[float, float, float, float]]:
    """Grille holes as (y0, y1, z0, z1), with 0.9 mm bars between them."""
    out = []
    for y0, y1, z0, z1, ny, nz in VENT_WINDOWS_MM:
        w, h = (y1 - y0 - (ny - 1) * VENT_BAR_MM) / ny, (z1 - z0 - (nz - 1) * VENT_BAR_MM) / nz
        for r in range(nz):
            for c in range(ny):
                y, z = y0 + c * (w + VENT_BAR_MM), z0 + r * (h + VENT_BAR_MM)
                out.append((y, y + w, z, z + h))
    return out


def vent_areas_mm2() -> tuple[float, float]:
    """Gross area open towards the case and free area of the holes."""
    gross = 0.0
    for y0, y1, z0, z1, *_ in VENT_WINDOWS_MM:
        gross += (y1 - y0) * sum(max(0.0, min(z1, b) - max(z0, a)) for a, b in VENT_CASE_SLOTS_MM)
    corners = (4.0 - math.pi) * VENT_CORNER_R_MM**2
    return gross, sum((y1 - y0) * (z1 - z0) - corners for y0, y1, z0, z1 in vent_holes())


def exit_loss_mmh2o(q_total_cfm: float, t_air_c: float = 62.0) -> float:
    """Grille with sharp edges that blows into open space: the energy of the jets is lost, nothing comes back as pressure.
    zeta on the gross area, Idelchik, discharge through a grid (section 11)."""
    gross, free = vent_areas_mm2()
    f = free / gross
    zeta = (1.0 + 0.707 * math.sqrt(1.0 - f)) ** 2 / f**2
    v = q_total_cfm * 4.71947e-4 / (gross * 1e-6)
    return VENT_UNEVEN * zeta * 0.5 * air_props(t_air_c)["rho"] * v**2 / 9.80665


def duct_loss_mmh2o(q_total_cfm: float, t_air_c: float = 62.0) -> float:
    """Everything the fans must overcome besides the fin core."""
    return exit_loss_mmh2o(q_total_cfm, t_air_c) + (DUCT_EXTRA_PA + SSD_FIN_PA) * (q_total_cfm / DUCT_EXTRA_CFM) ** 2 / 9.80665


def heat_split(p_hs_w: float) -> tuple[float, float, float]:
    """W in one chip, W at one memory pad and W spread over one plate. The plates get the heat of all parts of the modules."""
    share = min(1.0, p_hs_w / 4.0 / MODULE_W)
    return share * CHIP_W, share * MEMORY_W, p_hs_w / 2.0 - 2.0 * share * (CHIP_W + 4.0 * MEMORY_W)


def heat_rise(c_air_w_k: float, table=HEAT_TABLE) -> list[float]:
    """Row of the table for this heat capacity of the air: a parabola over its inverse through the three nearest rows."""
    near = sorted(table, key=lambda row: abs(math.log(row[0] / c_air_w_k)))[:3]
    weights = [math.prod((1 / c_air_w_k - 1 / b[0]) / (1 / a[0] - 1 / b[0]) for b in near if b is not a) for a in near]
    return [sum(w * row[i] for w, row in zip(weights, near)) for i in range(1, len(table[0]))]


def chip_and_pad(q_cfm: float, t_in_c: float, p_hs_w: float, altitude_m: float = 0.0, table=HEAT_TABLE, **fins) -> tuple[float, float]:
    """Temperature of the warmest bare chip and of the copper under the warmest memory pad, for q_cfm between the fins."""
    rise = heat_rise(eval_heatsink_ntu(q_cfm, t_in_c, p_hs_w, altitude_m=altitude_m, **fins)["c_air_w_k"], table)
    split = heat_split(p_hs_w)
    return tuple(t_in_c + sum(w * k for w, k in zip(split, rise[i:i + 3])) for i in (0, 3))


def check(name: str, ok: bool, detail: str = "") -> None:
    suffix = f" ({detail})" if detail else ""
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}{suffix}")
    assert ok, f"{name}{suffix}"


def air_props(temp_c: float, altitude_m: float = 0.0) -> dict:
    """Dry air thermophysical properties using ISA pressure and Sutherland viscosity."""
    t_k = temp_c + 273.15
    p_pa = 101325.0 * (1.0 - 2.25577e-5 * altitude_m) ** 5.25588
    r_air = 287.058
    rho = p_pa / (r_air * t_k)
    mu = 1.716e-5 * (t_k / 273.15) ** 1.5 * (273.15 + 110.4) / (t_k + 110.4)
    k_air = 0.02414 * (t_k / 273.15) ** 0.85
    cp = 1007.0
    pr = mu * cp / k_air
    return dict(p_pa=p_pa, rho=rho, mu=mu, k=k_air, cp=cp, pr=pr, nu=mu / rho)


def eval_heatsink_ntu(
    q_cfm: float,
    t_in_c: float,
    p_hs_w: float,
    n_fin: int = N_FIN_DEFAULT,
    t_fin_mm: float = T_FIN_DEFAULT,
    w_fin_mm: float = W_FIN_DEFAULT,
    l_fin_mm: float = L_FIN_DEFAULT,
    h_fin_mm: float = FIN_HEIGHT_MM,
    k_fin: float = K_FIN,
    altitude_m: float = 0.0,
    pocket_frac_w: float = POCKET_FRAC_W_DEFAULT,
    pocket_recess_mm: float = POCKET_RECESS_MM_DEFAULT,
    r_spread: float = 0.0,
    duct_loss_mult: float = DUCT_LOSS_MULT_DEFAULT,
) -> dict:
    """Air between parallel fins with two plates of even temperature (effectiveness-NTU).

    Uses Darcy friction factor f_D consistently with smooth C1 cubic-Hermite blending
    across the laminar-to-turbulent transition Re_Dh = 2000..3200:
      - Laminar (Re_Dh <= 2000): Shah-London developing duct Nu_T & f_D = 4 * f_Fanning,app
      - Transition (2000 < Re_Dh < 3200): smoothstep cubic blend (eliminates Re=2300 step jump)
      - Turbulent (Re_Dh >= 3200): Petukhov/Gnielinski Nu & f_Darcy with entrance multiplier
    """
    h_eff_mm = h_fin_mm * (1.0 - pocket_frac_w) + (h_fin_mm - pocket_recess_mm) * pocket_frac_w
    s_fin_mm = (w_fin_mm - n_fin * t_fin_mm) / (n_fin - 1)
    if s_fin_mm <= 0.30:
        return dict(valid=False)

    s = s_fin_mm * 1e-3
    tf = t_fin_mm * 1e-3
    hf = h_eff_mm * 1e-3
    lf = l_fin_mm * 1e-3
    w = w_fin_mm * 1e-3

    n_ch = n_fin - 1
    d_h = 2.0 * s * hf / (s + hf)
    alpha_ar = min(s / hf, hf / s)
    a_flow = n_ch * s * hf
    sigma = a_flow / (w * hf)

    q_m3s = q_cfm * 0.00047194745
    t_mean = t_in_c + 9.0
    for _ in range(3):
        ap = air_props(t_mean, altitude_m)
        m_dot = ap["rho"] * q_m3s
        dt_air = p_hs_w / (m_dot * ap["cp"])
        t_mean = t_in_c + 0.5 * dt_air

    v_ch = q_m3s / a_flow
    re_dh = ap["rho"] * v_ch * d_h / ap["mu"]
    x_star = lf / (d_h * re_dh * ap["pr"]) if re_dh > 0 else 1.0

    def laminar_nu_fd(re_val: float) -> tuple[float, float]:
        nu_fd = 7.541 * (
            1.0
            - 2.610 * alpha_ar
            + 4.970 * alpha_ar**2
            - 5.119 * alpha_ar**3
            + 2.702 * alpha_ar**4
            - 0.548 * alpha_ar**5
        )
        nu_dev = nu_fd + (0.0668 / x_star) / (1.0 + 0.04 * (1.0 / x_star) ** (2.0 / 3.0)) * (nu_fd / 3.66)
        nu_l = max(nu_fd, nu_dev)
        f_fan_fd = (
            24.0
            * (
                1.0
                - 1.3553 * alpha_ar
                + 1.9467 * alpha_ar**2
                - 1.7012 * alpha_ar**3
                + 0.9564 * alpha_ar**4
                - 0.2537 * alpha_ar**5
            )
            / re_val
        )
        z_plus = lf / (d_h * re_val)
        f_d_l = 4.0 * math.sqrt((3.44 / math.sqrt(z_plus)) ** 2 + (f_fan_fd * re_val) ** 2) / re_val
        return nu_l, f_d_l

    def turbulent_nu_fd(re_val: float) -> tuple[float, float]:
        f_darcy_fd = (0.790 * math.log(re_val) - 1.64) ** -2
        f_d_t = f_darcy_fd * (1.0 + (d_h / lf) ** 0.7)
        nu_t = (f_darcy_fd / 8.0) * (re_val - 1000.0) * ap["pr"] / (
            1.0 + 12.7 * math.sqrt(f_darcy_fd / 8.0) * (ap["pr"] ** (2.0 / 3.0) - 1.0)
        )
        return nu_t, f_d_t

    re_lo, re_hi = 2000.0, 3200.0
    if re_dh <= re_lo:
        nu, f_darcy = laminar_nu_fd(re_dh)
    elif re_dh >= re_hi:
        nu, f_darcy = turbulent_nu_fd(re_dh)
    else:
        xi = (re_dh - re_lo) / (re_hi - re_lo)
        gamma = xi * xi * (3.0 - 2.0 * xi)  # C1-continuous smoothstep
        nu_l, fd_l = laminar_nu_fd(re_dh)
        nu_t, fd_t = turbulent_nu_fd(re_dh)
        nu = (1.0 - gamma) * nu_l + gamma * nu_t
        f_darcy = (1.0 - gamma) * fd_l + gamma * fd_t

    h_conv = nu * ap["k"] / d_h
    # Heated from both ends: no heat crosses the middle of a fin
    m_fin = math.sqrt(2.0 * h_conv / (k_fin * tf))
    eta_f = math.tanh(m_fin * 0.5 * hf) / (m_fin * 0.5 * hf)
    a_fins = 2.0 * n_ch * hf * lf
    a_bases = 2.0 * n_ch * s * lf
    a_eff = eta_f * a_fins + a_bases

    c_air = m_dot * ap["cp"]
    ntu = h_conv * a_eff / c_air
    eps = 1.0 - math.exp(-ntu)
    r_conv_cap = 1.0 / (c_air * eps)
    r_sa = r_conv_cap + r_spread

    k_c = 0.42 * (1.0 - sigma**2)
    k_e = (1.0 - sigma) ** 2
    dp_pa = (k_c + k_e + f_darcy * (lf / d_h)) * 0.5 * ap["rho"] * v_ch**2 * duct_loss_mult
    dp_mmh2o = dp_pa / 9.80665

    t_out_c = t_in_c + dt_air
    t_plate_c = t_in_c + p_hs_w * r_sa
    return dict(
        valid=True,
        c_air_w_k=c_air,
        n_fin=n_fin,
        s_fin_mm=s_fin_mm,
        h_eff_mm=h_eff_mm,
        v_ch=v_ch,
        re_dh=re_dh,
        h_conv=h_conv,
        eta_f=eta_f,
        a_eff_m2=a_eff,
        ntu=ntu,
        eps=eps,
        r_conv_cap=r_conv_cap,
        r_sa=r_sa,
        dp_pa=dp_pa,
        dp_mmh2o=dp_mmh2o,
        dt_air=dt_air,
        t_out_c=t_out_c,
        t_plate_c=t_plate_c,
    )


def ssd_heatsink(t_in_c: float, q_total_cfm: float, p_w: float = 3.0) -> dict:
    """[MODEL][TO-VERIFY] Case temperature of one M.2 2230 drive with its own heatsink behind the fans.

    Aluminium base 20 x 25 mm, 7 fins of 20 x 5.5 x 0.5 mm along the air, 1.25 mm pad of 6 W/mK over the drive.
    The pad touches the chips on 60% of its 18 x 24 mm. The air between the fins has 70% of the mean duct speed.
    Heat into the carrier board is left out (safe side).
    """
    ap = air_props(t_in_c)
    v = 0.7 * q_total_cfm * 4.71947e-4 / (2 * 39.4 * 13.4 * 1e-6)
    re = v * 0.020 / ap["nu"]
    h = 0.664 * re**0.5 * ap["pr"] ** (1 / 3) * ap["k"] / 0.020
    area = (7 * 2 * 20.0 * 5.5 + 20.0 * (25.0 - 7 * 0.5)) * 1e-6
    r_air, r_pad = 1 / (h * area), 1.25e-3 / (6.0 * 0.6 * 18e-3 * 24e-3)
    return dict(v=v, h=h, r=r_air + r_pad, t_case=t_in_c + p_w * (r_air + r_pad))


def main() -> None:
    from cooling_limits import BASE, front, side
    from thermal_sim_a4 import FAN_BY_ID, HOT, QUIET, solve_operating_point

    print("1. Heat of the card")
    p_pol_loss_ea = 50.0 * (1.0 / 0.93 - 1.0)
    p_ind_dcr_ea = (10.0**2) * (0.0038 + 0.0042) + 0.46  # SRP1038A + SRP7028A [MODEL]
    p_pol_ic_ea = p_pol_loss_ea - p_ind_dcr_ea
    p_sw_typ, p_sw_max = 2.9, 3.8  # DS43471 Rev 7-2
    p_sfp, p_ssd_typ, p_ssd, p_misc = 3.0, 10.0, 12.0, 3.0
    p_200, p_215, p_233 = 4 * 50.0, 4 * MODULE_W + 7.0, 233.0
    print("  part                       | normal full load W | highest value W")
    print(f"  4 modules                  | {4 * 50.0:18.1f} | {4 * MODULE_W:15.1f}")
    print(f"  4 converters for 12 V      | {4 * p_pol_loss_ea:18.1f} | {4 * p_pol_loss_ea * 1.04:15.1f}")
    print(f"  PCIe switch                | {p_sw_typ:18.1f} | {p_sw_max:15.1f}")
    print(f"  2 SFP+ modules             | {p_sfp:18.1f} | {p_sfp:15.1f}")
    print(f"  4 SSDs                     | {p_ssd_typ:18.1f} | {p_ssd:15.1f}")
    print(f"  other parts                | {p_misc:18.1f} | {p_misc:15.1f}")
    print(f"  card without fans          | {p_200 + 4 * p_pol_loss_ea + p_sw_typ + p_sfp + p_ssd_typ + p_misc:18.1f} |"
          f" {4 * MODULE_W + 4 * p_pol_loss_ea * 1.04 + p_sw_max + p_sfp + p_ssd + p_misc:15.1f}")
    print(f"  Cases for the heatsink: {p_200:.0f} W, {p_215:.0f} W (modules at their highest value and 7 W more) and {p_233:.0f} W (nearly all heat of the card)")

    q = 22.0
    print(f"\n2. Fins: aluminium, {T_FIN_DEFAULT:.2f} mm, {FIN_HEIGHT_MM:.1f} mm of free height, {W_FIN_DEFAULT:.0f} x {L_FIN_DEFAULT:.0f} mm, {q:.0f} CFM between them, 45 C air, 215 W")
    print("  fins | gap mm | m/s | Reynolds | fin efficiency | area m2 | C/W from plate to air | pressure mmH2O")
    for n in (44, 46, 48, 50, 52, 54, 56, 58, 60):
        r = eval_heatsink_ntu(q, 45.0, p_215, n_fin=n)
        print(f"  {n:4d} | {r['s_fin_mm']:6.2f} | {r['v_ch']:4.1f} | {r['re_dh']:7.0f} | {r['eta_f']:14.2f} | {r['a_eff_m2']:7.3f} | {r['r_sa']:21.4f} | {r['dp_mmh2o']:14.1f}")
    best = eval_heatsink_ntu(q, 45.0, p_215)
    check("Gap between the fins >= 1.20 mm (stacked fins can be made)", best["s_fin_mm"] >= 1.20, f"{best['s_fin_mm']:.2f} mm")
    check("Laminar flow (Reynolds < 2000)", best["re_dh"] < 2000.0, f"{best['re_dh']:.0f}")
    dps = [eval_heatsink_ntu(22.0 + 0.25 * i, 45.0, p_215, n_fin=42)["dp_mmh2o"] for i in range(61)]
    check("No step between laminar and turbulent flow", max(abs(b - a) for a, b in zip(dps, dps[1:])) <= 0.9
          and max(abs(c - 2 * b + a) for a, b, c in zip(dps, dps[1:], dps[2:])) <= 0.07)

    print("\n3. Air of a server: 25 CFM through the card, 22 CFM between the fins")
    print("  W into the heatsink | air C | chip C | pressure of the whole card mmH2O")
    need = best["dp_mmh2o"] + duct_loss_mmh2o(25.0)
    for w, t_in, limit in ((p_200, 45.0, 80.0), (p_215, 45.0, 80.0), (p_233, 42.0, 80.0)):
        chip = chip_and_pad(q, t_in, w)[0]
        print(f"  {w:19.0f} | {t_in:5.0f} | {chip:6.1f} | {need:6.1f}")
        check(f"{w:.0f} W, {t_in:.0f} C air: chip <= {limit:.0f} C", chip <= limit, f"{chip:.1f} C")
    chip = chip_and_pad(q, 35.0, p_215, altitude_m=2000.0)[0]
    print(f"  {p_215:19.0f} |    35 | {chip:6.1f} | at 2000 m altitude, same air volume")
    check("2000 m, 35 C air, 215 W: chip <= 80 C", chip <= 80.0, f"{chip:.1f} C")

    print("\n4. Other parts")
    t_pol = 56.0 + p_pol_ic_ea * 14.5  # [MODEL][TO-VERIFY] ground pad, 20 filled vias and 1.0 mm pad of 6 W/mK to the backplate
    print(f"  TPS548B28 ({p_pol_ic_ea:.2f} W): {t_pol:.1f} C with the pad to the backplate, {56.0 + p_pol_ic_ea * 24.1:.1f} C without | limit 125 C")
    check("TPS548B28 <= 100 C", t_pol <= 100.0, f"{t_pol:.1f} C")
    quiet, hot, rises, level_1 = FAN_BY_ID[QUIET], FAN_BY_ID[HOT], side("A", BASE), side("A", dict(BASE, sfp_w=2.0))
    print("  Front of PCB-A below the exhaust duct, two optical SFP+ modules [MODEL][TO-VERIFY]:")
    print(f"    fans               |   W | air C | PCIe switch, chip C | SFP+ case C with {p_sfp / 2:.1f} W each | with 1.0 W each")
    for name, fan, duty, w, t_in in (("quiet kit", quiet, 0.55, 120.0, 30.0), ("quiet kit", quiet, 0.78, p_200, 30.0), ("quiet kit", quiet, 0.93, p_215, 35.0), ("hot kit", hot, 1.0, p_200, 45.0)):
        op = solve_operating_point(fan, duty, t_in, w)
        x, less = front(rises, op, t_in, w), front(level_1, op, t_in, w)
        print(f"    {name:9s} at {duty:4.0%}  | {w:3.0f} | {t_in:5.0f} | {x['switch']:20.1f} | {x['sfp']:27.1f} | {less['sfp']:.1f}")
        check("PCIe switch <= 110 C (limit 125 C)", x["switch"] <= 110.0, f"{x['switch']:.1f} C")
        check("SFP+ modules <= 85 C, the limit of modules for the wide range", x["sfp"] <= 85.0, f"{x['sfp']:.1f} C")
    print("  Standard optical modules have a limit of 70 C: enough only with 1.0 W each and air of 30 C. Otherwise take modules for 85 C (F-35).")
    print("  SSD with its own heatsink in the intake duct, 3.0 W [MODEL][TO-VERIFY]:")
    for t_in, duty in ((35.0, 0.93), (30.0, 0.78), (30.0, 0.55)):
        cfm = solve_operating_point(quiet, duty, t_in, p_215)["q_tot_cfm"]
        d = ssd_heatsink(t_in, cfm)
        print(f"    quiet kit at {duty:4.0%}, {cfm:4.1f} CFM, {t_in:.0f} C air: {d['v']:.1f} m/s, {d['r']:.1f} K/W, {d['t_case']:.1f} C | limit 70 C")
        check(f"SSD <= 70 C ({duty:.0%}, {t_in:.0f} C air)", d["t_case"] <= 70.0, f"{d['t_case']:.1f} C")
    cfm, slow = solve_operating_point(hot, 1.0, 45.0, p_215)["q_tot_cfm"], solve_operating_point(quiet, 0.48, 30.0, 120.0)
    print(f"    hot kit at 100%, {cfm:4.1f} CFM, 45 C air: {ssd_heatsink(45.0, cfm)['t_case']:.1f} C")
    print(f"  With only 48% of the quiet kit, enough for the main chips at 120 W and 30 C air: SSD {ssd_heatsink(30.0, slow['q_tot_cfm'])['t_case']:.1f} C, "
          f"PCIe switch {front(rises, slow, 30.0, 120.0)['switch']:.1f} C")

    print("\n5. Heights and tolerances, mm")
    z_layers = [
        ("PCB-A (1.57 nominal)", CARRIER_MM, 0.130), ("connector", SOCKET_MM, 0.050), ("module board", SOM_PCB_MM, 0.130), ("bare chip", SOC_MM, 0.100),
        ("compound", SOC_TIM_MM, 0.025), ("heatsink between its contact faces", CORE_MM + 2 * BLOCK_MM, 0.050), ("compound", SOC_TIM_MM, 0.025),
        ("bare chip", SOC_MM, 0.100), ("module board", SOM_PCB_MM, 0.130), ("connector", SOCKET_MM, 0.050), ("PCB-B (1.57 nominal)", CARRIER_MM, 0.130),
        ("upper backplate with 0.06 gap", BP_B_MM, 0.050),
    ]
    for name, size, tol in z_layers:
        print(f"  {name:36s} {size:7.3f} +/-{tol:.3f}")
    z = sum(x[1] for x in z_layers)
    rss, worst = math.sqrt(sum(x[2] ** 2 for x in z_layers)), sum(x[2] for x in z_layers)
    print(f"  above PCB-A: {z:.3f}, limit 34.790, free {34.790 - z:.3f}; with normal tolerances {34.790 - z - rss:.3f}, with all in the worst direction {34.790 - z - worst:.3f}")
    print("  below PCB-A: 2.550, limit 2.670")
    print(f"  two cards side by side (40.640 apart): {40.640 - z - 2.550:.3f} between them, 0.64 between their fans")
    print(f"  heatsink from {CORE_BASE_MM:.3f} to {CORE_BASE_MM + CORE_MM:.3f}, contact faces at {CORE_BASE_MM - BLOCK_MM:.3f} and {CORE_BASE_MM + CORE_MM + BLOCK_MM:.3f}")
    coil = CARRIER_MM + SOCKET_MM + SOM_PCB_MM + 6.947 - CORE_BASE_MM
    print(f"  tall inductors of the module reach {coil:.3f} into the heatsink; the covers leave {COVER_MM:.3f}, a film takes 0.150: {COVER_MM - coil - 0.150:.3f} free")
    check("Height above PCB-A is 33.880 mm", abs(z - 33.880) < 0.002, f"{z:.3f} mm")
    check("With normal tolerances <= 34.790 mm", z + rss <= 34.790, f"{z + rss:.3f} mm")
    check("Free space over the tall inductors >= 0.40 mm", COVER_MM - coil - 0.150 >= 0.40, f"{COVER_MM - coil - 0.150:.3f} mm")

    print("\n6. Check of the formula against Rev. 1.4 (42 copper fins of 0.15 x 14.80 mm)")
    r_14 = eval_heatsink_ntu(22.0, 45.0, 215.0, n_fin=42, t_fin_mm=0.15, h_fin_mm=14.80, k_fin=385.0, pocket_frac_w=0.16, pocket_recess_mm=3.70,
                             r_spread=0.012, duct_loss_mult=1.15)
    print(f"  {r_14['r_sa']:.4f} C/W and {r_14['dp_mmh2o']:.2f} mmH2O at 22 CFM")
    check("0.1351 C/W", abs(r_14["r_sa"] - 0.1351) <= 0.001, f"{r_14['r_sa']:.4f}")
    check("22.77 mmH2O", abs(r_14["dp_mmh2o"] - 22.77) <= 0.10, f"{r_14['dp_mmh2o']:.2f}")
    print("\nAll checks passed. Still open: height of the chip (AX-5), measurements (THM-1), fabrication (G6 FAB HOLD).")


if __name__ == "__main__":
    main()
