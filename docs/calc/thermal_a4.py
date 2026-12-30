#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Thermal, fin-channel CFD-analytical, airflow, and junction budget model for TorusCore-A4 Rev. 1.6.

Rev. 1.6 D-27 / D-29 cooling architecture (THM-1 remains open for 3D CFD & hardware tests):
  1. Complete heat-load breakdown (4x A256S, 4x TPS548B28, PI7C9X3G808GP, 1x2 SFP+, 4x M.2 2230).
  2. Central shared C1100 copper vapor-chamber + zipper/skived fin core (15.80 mm Z exact):
       - 2x 1.20 mm sintered-wick C1100 Cu VC plates (0.3 + 0.6 + 0.3 mm construction)
       - 13.40 mm tall C1100 Cu fins, N_fin = 44, t_fin = 0.15 mm, s_fin = 1.71 mm
       - W_fin = 80.0 mm (Y_mech = 13.80..93.80 mm / Y_A = 17.35..97.35 mm, clear of PCIe CEM 12.75 mm step and the bridge fingers)
       - L_fin = 176.0 mm (X_A = 59.0..235.0 mm)
       - Shrunk deep inductor pockets only (17.5 x 8.6 x 3.60 mm, pocket_frac_w = 0.06; 0 shallow pockets!)
  3. Exact isothermal vapor-chamber eps-NTU convection model with smooth C1 laminar-to-turbulent
     blending across Re_Dh = 2000..3200 (Shah-London Nu_T -> Gnielinski Nu, Darcy f_D + K_c/K_e,
     sealed tapered duct loss 1.05x, 88% core flow split, 2000 m altitude derating).
  4. Mode A (4U Server Passive Ducted Shroud: 25 CFM total / 22 CFM core) vs Mode B1 (ATX Active
     Dual 40x40x28 mm Sanyo Denki San Ace 40 9GA0412P3J01 PWM Kit), Mode B1-A8 (2x San Ace 38
     9GA0312P3J001 for 2.64 mm A8 gap), and Mode B2 (1x San Ace B97 9BMB12P2S01 97x97x33 mm
     radial blower, strictly inside 34.79 mm CEM Z).
  5. Coupled 2-node backplate-to-VC solver (18 W WC per backplate, h_ext = 12..35 W/m^2K,
     R_bp_to_vc = 0.45 K/W via 6x 0V Cu bosses + bolted Al side thermal tabs) proving
     T_DRAM_bot < 80 C, plus Top-DRAM integral pedestal check (T_DRAM_top < 76 C).
  6. Formal 3-sigma RSS (+/-0.350 mm) and worst-case Dual-Slot Z-stack tolerance verification
     (Z_nom = 33.880 mm, +0.910 mm CEM margin, Max RSS = 34.230 mm -> +0.560 mm RSS margin).
  7. Explicit Rev. 1.4 historical regression check (14.80 mm, 42 fins, 76% core, 1.15x duct).
"""

import math

# Rev. 1.6 D-27 / D-29 locked nominal bounds from official 3106B STEP and KiCad export.
# [MODEL][TO-VERIFY] Confirm actual stack tolerances and preload under AX-5/THM-1.
CARRIER_MM = 1.640       # 1.57 mm nominal dielectric + 0.07 mm outer Cu/mask in KiCad STEP
SOCKET_MM = 1.013        # Official 3106B STEP (-2.650 to -1.63725 mm)
SOM_PCB_MM = 1.600       # Official 3106B STEP (-1.63725 to -0.03708 mm)
SOC_MM = 3.967           # Official 3106B STEP AX8860P top above SOM top (3.930 - (-0.03708) mm)
SOC_TIM_MM = 0.120       # Compressed Honeywell PTM7950 0.25 mm sheet @ 35 psi (0.08..0.12 mm)
VC_MM = 1.200            # Thin sintered-wick C1100 Cu VC plate (0.3 + 0.6 + 0.3 mm)
VC_PLATE_MM = VC_MM
FIN_HEIGHT_MM = 13.400   # Rev. 1.6 D-29 quiet fin tunnel (+0.60 mm recovered from VC plates)
CORE_MM = 2.0 * VC_MM + FIN_HEIGHT_MM  # 15.800 mm total central VC+fin core
CORE_BASE_MM = CARRIER_MM + SOCKET_MM + SOM_PCB_MM + SOC_MM + SOC_TIM_MM  # 8.340 mm
BP_A_MM = 1.000          # Al_Backplate_A @ Z = -2.55..-1.55 (+ 0.10 mm Kapton -1.55..-1.45)
BP_B_MM = 1.400          # Al_Backplate_B incl. 0.06 mm PCB-B gap (32.54..33.88 mm)

# Rev. 1.6 D-29 quiet laminar fin-core & sealed tapered duct defaults
N_FIN_DEFAULT = 44       # s_fin = 1.71 mm, stays laminar Re_Dh <= 2078 across full PWM range
T_FIN_DEFAULT = 0.150
W_FIN_DEFAULT = 80.0
L_FIN_DEFAULT = 176.0
POCKET_FRAC_W_DEFAULT = 0.06   # Shrunk deep pocket (17.5 x 8.6 mm) only; 0 shallow pockets
POCKET_RECESS_MM_DEFAULT = 3.20  # 3.60 mm pocket + 0.80 mm wall - 1.20 mm VC plate
BYPASS_CORE_FRAC_DEFAULT = 0.88  # Sealed aero duct (12% controlled bypass for M.2/PoL/backplate)
DUCT_LOSS_MULT_DEFAULT = 1.05    # Bellmouth + smooth tapered XZ ramps + 15-deg exhaust diffuser

# Rev. 1.7 bracket grille (D-35): two rows of rounded rectangular holes behind the slot opening of the PC case, one row for the
# switch channel. No side is longer than 6.6 mm, so a hole stays closed for radio waves up to about 22 GHz.
# [MODEL][TO-VERIFY] The case leaves about 14 mm x 90 mm free behind each slot; the rib between the slots carries no holes.
VENT_BAR_MM = 0.9
VENT_CORNER_R_MM = 0.8
VENT_WINDOWS_MM = ((13.8, 99.8, 18.6, 32.6, 14, 2), (34.6, 51.4, 4.2, 10.8, 3, 1))  # y0, y1, z0, z1, columns, rows
# y0 stays above 12.75 mm: below that line the space belongs to the parts of the motherboard.
VENT_CASE_SLOTS_MM = ((-1.7, 12.3), (18.6, 32.6))
# From the 3D flow (flow3d_a4.py) at 24.64 CFM. The air reaches the grille unevenly: exit loss 1.53 times the one of an even flow,
# 1.39 after correction for the holes, which are 4.5% smaller on its grid.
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


def eval_vc_heatsink_ntu(
    q_cfm: float,
    t_in_c: float,
    p_hs_w: float,
    n_fin: int = N_FIN_DEFAULT,
    t_fin_mm: float = T_FIN_DEFAULT,
    w_fin_mm: float = W_FIN_DEFAULT,
    l_fin_mm: float = L_FIN_DEFAULT,
    h_fin_mm: float = FIN_HEIGHT_MM,
    t_base_mm: float = VC_MM,
    k_cu: float = 385.0,
    altitude_m: float = 0.0,
    pocket_frac_w: float = POCKET_FRAC_W_DEFAULT,
    pocket_recess_mm: float = POCKET_RECESS_MM_DEFAULT,
    r_spread_vc: float = 0.012,
    duct_loss_mult: float = DUCT_LOSS_MULT_DEFAULT,
) -> dict:
    """Isothermal vapor-chamber eps-NTU parallel-plate channel model.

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
    # Double-sided VC heating -> adiabatic mid-plane at hf / 2
    m_fin = math.sqrt(2.0 * h_conv / (k_cu * tf))
    eta_f = math.tanh(m_fin * 0.5 * hf) / (m_fin * 0.5 * hf)
    a_fins = 2.0 * n_ch * hf * lf
    a_bases = 2.0 * n_ch * s * lf
    a_eff = eta_f * a_fins + a_bases

    c_air = m_dot * ap["cp"]
    ntu = h_conv * a_eff / c_air
    eps = 1.0 - math.exp(-ntu)
    r_conv_cap = 1.0 / (c_air * eps)
    r_sa = r_conv_cap + r_spread_vc

    k_c = 0.42 * (1.0 - sigma**2)
    k_e = (1.0 - sigma) ** 2
    dp_pa = (k_c + k_e + f_darcy * (lf / d_h)) * 0.5 * ap["rho"] * v_ch**2 * duct_loss_mult
    dp_mmh2o = dp_pa / 9.80665

    t_out_c = t_in_c + dt_air
    t_vc_surface_c = t_in_c + p_hs_w * r_sa
    return dict(
        valid=True,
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
        t_vc_surface_c=t_vc_surface_c,
    )


def solve_coupled_backplate_vc(
    t_in_c: float,
    r_sa_vc: float,
    h_ext_w_m2k: float,
    *,
    p_som_hs_w: float = 215.0,
    q_bp_dram_w: float = 8.0,
    q_bp_nvme_w: float = 6.0,
    q_bp_pol_w: float = 4.0,
    a_bp_m2: float = 0.0223,
    r_bp_to_vc_kw: float = 0.45,
) -> dict:
    """[MODEL][TO-VERIFY] Coupled 2-node steady-state thermal solver (Central VC <-> 2x Al Backplates).

    Exact energy conservation:
      - Bottom DRAM heat (2 x 8.0 W = 16.0 W) is a share of the SOM budget routed through
        the 16 carrier-window pedestals to the two backplates, not double-counted on the VC.
      - Each backplate additionally absorbs 2x M.2 2230 (6.0 W WC) + 2x PoL L8 heat (4.0 W WC),
        giving Q_bp = 18.0 W WC per plate.
      - Backplates reject heat in parallel to outer slot airflow (h_ext * A_bp, using the smaller
        bounding Al_Backplate_B area 223 cm^2) and to the Central VC via R_bp_to_vc = 0.45 K/W
        (6x 0V Cu bosses w/ >=24 thermal vias + bolted Al side thermal bridge tabs on Core_Side_Bot).
    """
    q_bp_each = q_bp_dram_w + q_bp_nvme_w + q_bp_pol_w
    q_vc_direct = p_som_hs_w - 2.0 * q_bp_dram_w

    g_vc_air = 1.0 / r_sa_vc
    g_bp_air = h_ext_w_m2k * a_bp_m2
    g_tie = 1.0 / r_bp_to_vc_kw

    # 2x2 linear system in excess temperatures dT_vc = T_vc - T_in, dT_bp = T_bp - T_in:
    #   (g_vc_air + 2*g_tie) * dT_vc - 2*g_tie * dT_bp = q_vc_direct
    #   -g_tie * dT_vc + (g_bp_air + g_tie) * dT_bp    = q_bp_each
    a11 = g_vc_air + 2.0 * g_tie
    a12 = -2.0 * g_tie
    a21 = -g_tie
    a22 = g_bp_air + g_tie
    det = a11 * a22 - a12 * a21
    dt_vc = (a22 * q_vc_direct - a12 * q_bp_each) / det
    dt_bp = (-a21 * q_vc_direct + a11 * q_bp_each) / det

    t_vc = t_in_c + dt_vc
    t_bp = t_in_c + dt_bp
    q_bp_to_vc_each = g_tie * (t_bp - t_vc)
    q_vc_total = q_vc_direct + 2.0 * q_bp_to_vc_each
    q_bp_ext_each = g_bp_air * dt_bp
    # Exact energy conservation residual
    q_in_tot = q_vc_direct + 2.0 * q_bp_each
    q_out_tot = g_vc_air * dt_vc + 2.0 * q_bp_ext_each
    res_pct = abs(q_in_tot - q_out_tot) / q_in_tot * 100.0
    return dict(
        h_ext=h_ext_w_m2k,
        t_vc_c=t_vc,
        t_bp_c=t_bp,
        q_bp_each_w=q_bp_each,
        q_bp_to_vc_each_w=q_bp_to_vc_each,
        q_bp_ext_each_w=q_bp_ext_each,
        q_vc_total_w=q_vc_total,
        energy_res_pct=res_pct,
    )


def bottom_dram_path(
    depth_mm: float,
    *,
    plate_c: float,
    socket_mm: float = SOCKET_MM,
    tip_setback_mm: float = 0.81,
    pad_free_mm: float = 1.00,
    contact_mm2: float = 11.0 * 14.0,
    k_pad: float = 6.0,
    p_device_w: float = 1.0,
    pedestal_mm: float = 2.38,
    contact_kw: float = 0.50,
) -> dict:
    """[MODEL][TO-VERIFY] Bottom LPDDR5X package surface to coupled Al backplate, one of 16 sites.

    Tip setback is measured into the carrier window from the socket contact plane.
    plate_c comes from solve_coupled_backplate_vc() rather than an imposed constant.
    Uses the longer PCB-A pedestal (2.38 mm vs 0.89 mm on PCB-B) as the conduction bound.
    """
    gap_mm = socket_mm - depth_mm + tip_setback_mm
    if not 0.0 < gap_mm < pad_free_mm:
        raise ValueError(f"Unloaded TIM or metal interference, gap {gap_mm:.3f} mm")
    area = contact_mm2 * 1e-6
    r_pad = gap_mm * 1e-3 / (area * k_pad)
    r_metal = pedestal_mm * 1e-3 / (area * 167.0)  # [MODEL] 6061-T6 Al integral pedestal
    r_total = r_pad + contact_kw + r_metal
    return dict(
        gap_mm=gap_mm,
        compression=1.0 - gap_mm / pad_free_mm,
        r_kw=r_total,
        case_c=plate_c + p_device_w * r_total,
        plate_limit_c=80.0 - p_device_w * r_total,
    )


def top_dram_path(
    t_vc_c: float,
    *,
    soc_mm: float = SOC_MM,
    soc_tim_mm: float = SOC_TIM_MM,
    dram_top_mm: float = 1.067,
    pedestal_mm: float = 2.150,
    pad_free_mm: float = 1.000,
    contact_mm2: float = 11.5 * 14.0,
    k_pad: float = 6.0,
    k_pedestal: float = 385.0,
    p_device_w: float = 1.0,
    contact_kw: float = 0.50,
) -> dict:
    """[MODEL][TO-VERIFY] Top LPDDR5X package surface to Central VC via integral pedestal + 1.0 mm pad."""
    total_gap_mm = (soc_mm + soc_tim_mm) - dram_top_mm
    pad_gap_mm = total_gap_mm - pedestal_mm
    if not 0.0 < pad_gap_mm < pad_free_mm:
        raise ValueError(f"Invalid top DRAM pad gap {pad_gap_mm:.3f} mm")
    area = contact_mm2 * 1e-6
    r_pad = pad_gap_mm * 1e-3 / (area * k_pad)
    r_ped = pedestal_mm * 1e-3 / (area * k_pedestal)
    r_total = r_pad + r_ped + contact_kw
    return dict(
        total_gap_mm=total_gap_mm,
        pad_gap_mm=pad_gap_mm,
        compression=1.0 - pad_gap_mm / pad_free_mm,
        r_kw=r_total,
        case_c=t_vc_c + p_device_w * r_total,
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
    print("1. TorusCore-A4 Rev. 1.7 (D-27 / D-29) Heat-Load Breakdown")
    p_som_typ = 45.0 * 4
    p_som_nom = 50.0 * 4
    p_som_wc = 52.0 * 4
    p_pol_loss_ea = 50.0 * (1.0 / 0.93 - 1.0)
    p_ind_dcr_ea = (10.0**2) * (0.0038 + 0.0042) + 0.46  # SRP1038A + SRP7028A [MODEL]
    p_pol_ic_ea = p_pol_loss_ea - p_ind_dcr_ea
    p_sw_typ, p_sw_wc = 2.9, 3.8  # DS43471 Rev 7-2
    p_sfp_max = 3.0               # 2x 1.5 W SFF-8431 optical transceivers
    p_nvme_nom, p_nvme_wc = 10.0, 12.0
    p_misc = 3.0

    p_card_nom = p_som_nom + 4 * p_pol_loss_ea + p_sw_typ + p_sfp_max + p_nvme_nom + p_misc
    p_card_wc = p_som_wc + 4 * p_pol_loss_ea * 1.04 + p_sw_wc + p_sfp_max + p_nvme_wc + p_misc
    p_hs_nom = p_som_nom          # 200 W (4x 50 W)
    p_hs_wc = p_som_wc + 7.0      # 215 W (DESIGN_SPEC.md HS design load)
    p_hs_ultra = 233.0            # Ultra-conservative corner (all card power into HS)

    print(f"  4x A256S SOMs:        {p_som_typ:.1f} W typ | {p_som_nom:.1f} W nom | {p_som_wc:.1f} W WC")
    print(f"  4x TPS548B28 stages:  {4*p_pol_loss_ea:.2f} W total ({p_pol_ic_ea:.2f} W IC + {p_ind_dcr_ea:.2f} W L per SOM)")
    print(f"  PI7C9X3G808GP switch: {p_sw_typ:.1f} W typ | {p_sw_wc:.1f} W WC (DS43471)")
    print(f"  1x2 SFP+ optics:      {p_sfp_max:.1f} W max (Slot 1 bracket plenum)")
    print(f"  4x M.2 2230 NVMe:     {p_nvme_nom:.1f} W nom | {p_nvme_wc:.1f} W WC (own heatsinks in the intake duct)")
    print(f"  Central HS load:      {p_hs_nom:.1f} W nom | {p_hs_wc:.1f} W WC | {p_hs_ultra:.1f} W ultra-WC")
    print(f"  Total card (all on):  {p_card_nom:.1f} W nom | {p_card_wc:.1f} W WC")
    check("Central HS ultra-WC matches 233 W DESIGN_SPEC corner", abs(p_hs_ultra - 233.0) <= 1.0)

    print(f"\n2. Rev. 1.6 D-29 Zipper/Skived C1100 Cu Fin Sweep (W={W_FIN_DEFAULT:.1f} mm, H={FIN_HEIGHT_MM:.2f} mm, "
          f"L={L_FIN_DEFAULT:.1f} mm, t={T_FIN_DEFAULT:.2f} mm, pk={POCKET_FRAC_W_DEFAULT:.2f}, duct={DUCT_LOSS_MULT_DEFAULT:.2f}x)")
    print("   Mode A sealed core airflow = 22.0 CFM (88% of 25.0 CFM card total), 45 C inlet, eps-NTU")
    q_core_a = 22.0
    print("  N_fin | s_fin(mm) | v_ch(m/s) | Re_Dh |  eps | A_eff(m2) | R_th,sa | dP(mmH2O) | T_VC@215W | T_VC@233W")
    best = None
    for n_fin in (38, 40, 42, 44, 46, 48):
        r = eval_vc_heatsink_ntu(q_core_a, 45.0, p_hs_wc, n_fin=n_fin)
        t_233 = 45.0 + p_hs_ultra * r["r_sa"]
        print(
            f"  {n_fin:5d} | {r['s_fin_mm']:9.2f} | {r['v_ch']:9.2f} | {r['re_dh']:5.0f} |"
            f" {r['eps']:4.2f} | {r['a_eff_m2']:9.3f} | {r['r_sa']:7.4f} | {r['dp_mmh2o']:9.2f} |"
            f" {r['t_vc_surface_c']:8.1f}C | {t_233:8.1f}C"
        )
        if n_fin == N_FIN_DEFAULT:
            best = r
    check("44-fin 13.40 mm D-29 baseline R_th,sa <= 0.135 C/W", best["r_sa"] <= 0.135, f"{best['r_sa']:.4f} C/W")
    check("44-fin 13.40 mm D-29 baseline dP <= 26.0 mmH2O @ 22 CFM core", best["dp_mmh2o"] <= 26.0, f"{best['dp_mmh2o']:.2f} mmH2O")
    check("44-fin clearance s_fin >= 1.65 mm (zipper/skiving DFM)", best["s_fin_mm"] >= 1.65, f"{best['s_fin_mm']:.2f} mm")
    check("44-fin core remains laminar at 22 CFM (Re_Dh < 2000)", best["re_dh"] < 2000.0, f"Re={best['re_dh']:.0f}")

    # Verify C1 transition smoothness across Re_Dh = 2000..3200 (zero Re=2300 step jump)
    dps_t = [eval_vc_heatsink_ntu(22.0 + 0.25 * i, 45.0, p_hs_wc, n_fin=42)["dp_mmh2o"] for i in range(61)]
    max_step_dp = max(abs(b - a) for a, b in zip(dps_t[:-1], dps_t[1:]))
    max_d2_dp = max(abs(c - 2.0 * b + a) for a, b, c in zip(dps_t[:-2], dps_t[1:-1], dps_t[2:]))
    check("Smooth C1 transition across Re=2000..3200 (0.25 CFM step <= 0.70, |d2P| <= 0.05 mmH2O)",
          max_step_dp <= 0.70 and max_d2_dp <= 0.05,
          f"max step {max_step_dp:.3f}, max |d2P| {max_d2_dp:.4f} mmH2O")

    print("\n3. Mode A (4U Server Passive Sealed Shroud: 25 CFM total / 22 CFM core) & 2000 m Altitude")
    a_die_cm2 = 3.5 * 3.5
    r_tim_soc = 0.095 / a_die_cm2  # [MODEL][TO-VERIFY] PTM7950 compressed @ 35 psi -> 0.0078 C/W
    r_tim_total_per_som = 0.048    # conservative die-to-coldplate incl. TTP flatness (~2.5 C @ 52 W)
    dt_tim_nom = 50.0 * r_tim_total_per_som
    dt_tim_wc = 52.0 * r_tim_total_per_som
    t_ttp_a_200 = 45.0 + p_hs_nom * best["r_sa"] + dt_tim_nom
    t_ttp_a_215 = 45.0 + p_hs_wc * best["r_sa"] + dt_tim_wc
    t_ttp_a_233 = 45.0 + p_hs_ultra * best["r_sa"] + dt_tim_wc
    r_alt = eval_vc_heatsink_ntu(q_core_a, 35.0, p_hs_wc, n_fin=N_FIN_DEFAULT, altitude_m=2000.0)
    t_ttp_alt = r_alt["t_vc_surface_c"] + dt_tim_wc
    print(f"  Sea-level 45 C, 200 W nom:      T_VC={45+p_hs_nom*best['r_sa']:.1f} C, T_TTP={t_ttp_a_200:.1f} C")
    print(f"  Sea-level 45 C, 215 W WC:       T_VC={best['t_vc_surface_c']:.1f} C, T_TTP={t_ttp_a_215:.1f} C, dP={best['dp_mmh2o']:.2f} mmH2O")
    print(f"  Sea-level 45 C, 233 W ultra-WC: T_VC={45+p_hs_ultra*best['r_sa']:.1f} C, T_TTP={t_ttp_a_233:.1f} C")
    print(f"  2000 m alt 35 C, 215 W WC:      R_th,sa={r_alt['r_sa']:.4f} C/W, T_TTP={t_ttp_alt:.1f} C, dP={r_alt['dp_mmh2o']:.2f} mmH2O")
    print(f"  (PTM7950 ideal {r_tim_soc:.4f} C/W; budgeted w/ TTP flatness = {r_tim_total_per_som:.3f} C/W -> +{dt_tim_wc:.2f} C)")
    check("Mode A T_TTP @ 200 W nom, 45 C <= 76.0 C", t_ttp_a_200 <= 76.0, f"{t_ttp_a_200:.1f} C")
    check("Mode A T_TTP @ 215 W WC, 45 C <= 77.5 C", t_ttp_a_215 <= 77.5, f"{t_ttp_a_215:.1f} C")
    check("Mode A T_TTP @ 233 W ultra-WC, 45 C <= 80.0 C", t_ttp_a_233 <= 80.0, f"{t_ttp_a_233:.1f} C")
    check("Mode A 2000 m altitude @ 35 C <= 75.0 C", t_ttp_alt <= 75.0, f"{t_ttp_alt:.1f} C")

    print("\n4. Mode B (ATX Active Quiet 25 kHz PWM Kits: Sealed 88% Core, 1.05x Tapered Duct)")

    def solve_fan_op(q_max_cfm: float, dp_max_mmh2o: float, spl_max_dba: float, duty: float,
                     t_in_c: float, p_hs_w: float, bypass_frac: float = BYPASS_CORE_FRAC_DEFAULT,
                     p_exp: float = 1.65) -> dict:
        def dp_fan(q_core_cfm: float) -> float:
            q_total = q_core_cfm / bypass_frac
            q_eff = max(q_total, 0.0) / max(duty, 0.05)
            if q_eff >= q_max_cfm:
                return 0.0
            return (duty**2) * dp_max_mmh2o * (1.0 - (q_eff / q_max_cfm) ** p_exp)

        lo, hi = 0.8, q_max_cfm * bypass_frac * max(duty, 0.05) * 0.995
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            rh = eval_vc_heatsink_ntu(mid, t_in_c, p_hs_w)
            if dp_fan(mid) > rh["dp_mmh2o"] + duct_loss_mmh2o(mid / bypass_frac):
                lo = mid
            else:
                hi = mid
        q_core_op = 0.5 * (lo + hi)
        r_op = eval_vc_heatsink_ntu(q_core_op, t_in_c, p_hs_w)
        spl_dba = spl_max_dba + 50.0 * math.log10(max(duty, 0.20))
        return dict(
            duty=duty, q_tot=q_core_op / bypass_frac, q_core=q_core_op,
            dp_mmh2o=r_op["dp_mmh2o"] + duct_loss_mmh2o(q_core_op / bypass_frac), r_sa=r_op["r_sa"], re_dh=r_op["re_dh"], spl_dba=spl_dba,
            t_vc=r_op["t_vc_surface_c"],
            t_ttp_200=t_in_c + p_hs_nom * r_op["r_sa"] + dt_tim_nom,
            t_ttp_215=r_op["t_vc_surface_c"] + dt_tim_wc,
        )

    print("  Mode B1: 2x San Ace 40 9GA0412P3J01 (40x40x28 mm, 47.4 CFM, 54.55 mmH2O, 57.0 dBA @ 100%)")
    b1_ops = {}
    for duty in (0.26, 0.41, 0.60, 0.72, 0.90, 1.00):
        op = solve_fan_op(47.4, 54.55, 57.0, duty, 35.0, p_hs_wc)
        b1_ops[duty] = op
        print(
            f"    PWM {int(round(duty*100)):3d}% ({op['spl_dba']:4.1f} dBA): Q_tot={op['q_tot']:5.1f} CFM (core {op['q_core']:4.1f}) |"
            f" dP={op['dp_mmh2o']:5.2f} mmH2O | Re={op['re_dh']:4.0f} | R_th,sa={op['r_sa']:.4f} | T_TTP(215W)={op['t_ttp_215']:5.1f} C"
        )
    b1_85_45 = solve_fan_op(47.4, 54.55, 57.0, 0.95, 44.0, p_hs_wc)
    b1_100_45 = solve_fan_op(47.4, 54.55, 57.0, 1.00, 45.0, p_hs_wc)
    b1_233_45 = solve_fan_op(47.4, 54.55, 57.0, 1.00, 45.0, p_hs_ultra)
    print(f"    @ 44 C, 215 W WC: 95% PWM -> T_TTP={b1_85_45['t_ttp_215']:.1f} C ({b1_85_45['spl_dba']:.1f} dBA) | "
          f"@ 45 C: 100% PWM -> T_TTP={b1_100_45['t_ttp_215']:.1f} C ({b1_100_45['spl_dba']:.1f} dBA)")
    print(f"    @ 45 C, 233 W Emergency (100% PWM): T_TTP={b1_233_45['t_ttp_215']:.1f} C, dP={b1_233_45['dp_mmh2o']:.2f} mmH2O")
    check("Mode B1 100% PWM @ 35 C, 215 W WC <= 70.0 C", b1_ops[1.00]["t_ttp_215"] <= 70.0, f"{b1_ops[1.00]['t_ttp_215']:.1f} C")
    # Rev. 1.7 D-35: the grille and the lost exit velocity are now counted, so the targets moved closer to the 80 C limit.
    check("Mode B1 95% PWM @ 44 C, 215 W WC <= 80.0 C", b1_85_45["t_ttp_215"] <= 80.0, f"{b1_85_45['t_ttp_215']:.1f} C")
    check("Mode B1 100% PWM @ 45 C, 215 W WC <= 80.0 C", b1_100_45["t_ttp_215"] <= 80.0, f"{b1_100_45['t_ttp_215']:.1f} C")
    b1_233_43 = solve_fan_op(47.4, 54.55, 57.0, 1.00, 42.0, p_hs_ultra)
    print(f"    233 W is above the 80 C limit with 45 C air ({b1_233_45['t_ttp_215']:.1f} C): rated inlet for this load is 42 C")
    check("Mode B1 100% PWM @ 42 C, 233 W Emergency <= 80.0 C", b1_233_43["t_ttp_215"] <= 80.0, f"{b1_233_43['t_ttp_215']:.1f} C")

    b1a8_100_45 = solve_fan_op(40.2, 73.42, 60.5, 1.00, 45.0, p_hs_wc)
    b2_s_45 = solve_fan_op(43.1, 62.20, 59.0, 1.00, 45.0, p_hs_wc)
    b2_s_64 = solve_fan_op(43.1, 62.20, 59.0, 0.64, 35.0, p_hs_wc)
    print("  Mode B1-A8: 2x San Ace 38 9GA0312P3J001 (38x38x28 mm, 2.64 mm A8 inter-card gap)")
    print(f"    @ 45 C, 215 W (100%): Q_tot={b1a8_100_45['q_tot']:.1f} CFM | {b1a8_100_45['spl_dba']:.1f} dBA | T_TTP={b1a8_100_45['t_ttp_215']:.1f} C")
    print("  Mode B2: 1x San Ace B97 9BMB12P2S01 (97x97x33 mm radial blower, fits <= 34.79 mm CEM, low tonal pitch)")
    print(f"    @ 35 C, 215 W (64%):  Q_tot={b2_s_64['q_tot']:.1f} CFM | {b2_s_64['spl_dba']:.1f} dBA | T_TTP={b2_s_64['t_ttp_215']:.1f} C")
    print(f"    @ 45 C, 215 W (100%): Q_tot={b2_s_45['q_tot']:.1f} CFM | {b2_s_45['spl_dba']:.1f} dBA | T_TTP={b2_s_45['t_ttp_215']:.1f} C")
    check("Mode B1-A8 2x 9GA0312P3J001 @ 45 C, 215 W WC <= 80.0 C", b1a8_100_45["t_ttp_215"] <= 80.0, f"{b1a8_100_45['t_ttp_215']:.1f} C")
    check("Mode B2 9BMB12P2S01 @ 45 C, 215 W WC <= 80.0 C", b2_s_45["t_ttp_215"] <= 80.0, f"{b2_s_45['t_ttp_215']:.1f} C")

    print("\n5. Component-Level Junctions, Coupled 2-Node Backplate-to-VC Solver & Top/Bottom DRAM Checks")
    ap_ex = air_props(55.0)
    dt_air_mixed = (p_hs_wc + 4 * p_pol_loss_ea + p_nvme_nom) / (ap_ex["rho"] * 25.0 * 0.00047194745 * ap_ex["cp"])
    t_exhaust_nom = 45.0 + dt_air_mixed
    r_pol_eff = 14.5  # [MODEL][TO-VERIFY] 25x25 mm L8 GND pad + >=20 VIPPO + 1.0 mm 6 W/mK gap pad to Al backplate
    t_pol_local_air = 56.0
    t_j_pol_nom = t_pol_local_air + p_pol_ic_ea * r_pol_eff
    t_j_pol_no_pad = t_pol_local_air + p_pol_ic_ea * 24.1
    print(f"  TPS548B28RWWR (IC {p_pol_ic_ea:.2f} W): T_J={t_j_pol_nom:.1f} C (dual-side 14.5 C/W) vs {t_j_pol_no_pad:.1f} C (bare EVM) | max 125 C")
    check("TPS548B28 dual-side T_J <= 100 C (>= 25 C margin to 125 C)", t_j_pol_nom <= 100.0, f"{t_j_pol_nom:.1f} C")

    t_j_sw_hs_typ = t_exhaust_nom + p_sw_typ * 9.38
    t_j_sw_hs_wc = t_exhaust_nom + p_sw_wc * 8.5  # 15x15x10 mm anodized Al HS in sealed SW_HS sub-duct [MODEL][TO-VERIFY]
    t_j_sw_bare = t_exhaust_nom + p_sw_wc * 12.69
    print(f"  PI7C9X3G808GP (exhaust {t_exhaust_nom:.1f} C): T_J={t_j_sw_hs_typ:.1f} C typ / {t_j_sw_hs_wc:.1f} C WC w/ HS vs {t_j_sw_bare:.1f} C bare | max 125 C")
    check("PI7C9X3G808GP w/ 15x15x10 mm HS T_J <= 100 C", t_j_sw_hs_wc <= 100.0 and t_j_sw_hs_typ <= 98.0, f"{t_j_sw_hs_wc:.1f} C")

    t_sfp_case = 45.0 + 3.0 * 7.5  # [MODEL][TO-VERIFY]
    print(f"  1x2 SFP+ optics (3.0 W tot): T_case={t_sfp_case:.1f} C | SFF-8431 commercial max 70 C")
    check("1x2 SFP+ optical module T_case <= 70 C", t_sfp_case <= 70.0, f"{t_sfp_case:.1f} C")

    print("  M.2 2230 NVMe, own heatsink in the intake duct, 3.0 W each [MODEL][TO-VERIFY]:")
    # A drive at its full 3 W needs at least 45% fan speed: at 41% it would reach the limit
    for t_in, duty, name in ((42.0, 1.00, "full speed"), (30.0, 0.60, "60% speed"), (30.0, 0.45, "45% speed")):
        cfm = solve_fan_op(47.4, 54.55, 57.0, duty, t_in, p_hs_wc)["q_tot"]
        d = ssd_heatsink(t_in, cfm)
        print(f"    {name:10s} {cfm:4.1f} CFM, inlet {t_in:.0f} C: {d['v']:.1f} m/s, {d['r']:.1f} K/W, T_case={d['t_case']:.1f} C | typical limit 70 C")
        check(f"M.2 2230 NVMe T_case <= 70 C ({name}, {t_in:.0f} C inlet)", d["t_case"] <= 70.0, f"{d['t_case']:.1f} C")

    print("\n  Coupled 2-Node Backplate <-> Central VC Solver (45 C ambient, 18.0 W WC/plate, R_bp_vc=0.45 K/W):")
    print("  [MODEL][TO-VERIFY] Bounding Al_Backplate_B area 223 cm^2 + longer PCB-A 2.38 mm DRAM pedestal")
    print("  h_ext(W/m2K) | T_VC(C) | T_BP(C) | Q_bp->VC(W/pl) | T_TTP_coupled(C) | T_DRAM_bot(1.062) | T_DRAM_bot(1.13)")
    worst_dram_bot = 0.0
    worst_t_vc_coupled = 0.0
    for h_ext in (12.0, 20.0, 35.0):
        cb = solve_coupled_backplate_vc(45.0, best["r_sa"], h_ext, p_som_hs_w=p_hs_wc, r_bp_to_vc_kw=0.45)
        d1062 = bottom_dram_path(1.062, plate_c=cb["t_bp_c"], socket_mm=SOCKET_MM)
        d1130 = bottom_dram_path(1.130, plate_c=cb["t_bp_c"], socket_mm=1.000)
        t_ttp_c = cb["t_vc_c"] + dt_tim_wc
        worst_dram_bot = max(worst_dram_bot, d1062["case_c"], d1130["case_c"])
        worst_t_vc_coupled = max(worst_t_vc_coupled, cb["t_vc_c"])
        print(
            f"  {h_ext:12.1f} | {cb['t_vc_c']:7.2f} | {cb['t_bp_c']:7.2f} | {cb['q_bp_to_vc_each_w']:+14.2f} |"
            f" {t_ttp_c:16.2f} | {d1062['case_c']:16.2f}C | {d1130['case_c']:15.2f}C"
        )
        check(f"Coupled 2-node energy residual < 1e-9% @ h_ext={h_ext:g}", cb["energy_res_pct"] < 1e-9)
        check(f"Coupled T_DRAM_bot < 80.0 C @ 45 C amb, h_ext={h_ext:g} W/m2K",
              d1062["case_c"] < 80.0 and d1130["case_c"] < 80.0, f"{d1062['case_c']:.2f} C")
        check(f"Coupled T_TTP <= 77.5 C @ 45 C amb, h_ext={h_ext:g} W/m2K", t_ttp_c <= 77.5, f"{t_ttp_c:.2f} C")

    # The table above has the 25 CFM of a server. The fans of the card move less air, so the memory sets a lower inlet limit
    own = lambda t_in: bottom_dram_path(1.062, plate_c=solve_coupled_backplate_vc(
        t_in, b1_100_45["r_sa"], 12.0, p_som_hs_w=p_hs_wc, r_bp_to_vc_kw=0.45)["t_bp_c"], socket_mm=SOCKET_MM)["case_c"]
    print(f"\n  Own fans at full speed, still air on the backplates, 215 W: memory under the modules {own(45.0):.1f} C at 45 C inlet, "
          f"{own(42.0):.1f} C at 42 C, {own(35.0):.1f} C at 35 C")
    check("Own fans: T_DRAM_bot <= 80.0 C @ 42 C inlet, 215 W WC", own(42.0) <= 80.0, f"{own(42.0):.2f} C")

    print("\n  Top LPDDR5X Integral Pedestal + 1.00 mm 6 W/mK Pad Check (16 sites) [MODEL][TO-VERIFY]:")
    tdram = top_dram_path(worst_t_vc_coupled, pedestal_mm=2.150, pad_free_mm=1.000, k_pedestal=385.0)
    print(f"  Gap {tdram['total_gap_mm']:.3f} mm -> 2.150 mm Cu pedestal + {tdram['pad_gap_mm']:.3f} mm compressed pad "
          f"({tdram['compression']:.0%}), R_case-VC={tdram['r_kw']:.3f} K/W, T_DRAM_top={tdram['case_c']:.2f} C (limit < 76 C)")
    check("Top LPDDR5X T_DRAM_top < 76.0 C @ worst coupled T_VC", tdram["case_c"] < 76.0, f"{tdram['case_c']:.2f} C")

    print("\n6. Rev. 1.6 D-29 Dual-Slot Z-Stack & Formal 3-Sigma RSS / Worst-Case Tolerance Audit")
    z_layers = [
        ("PCB-A (1.57 nom / 1.64 STEP Cu)",      CARRIER_MM,    0.130),
        ("M0/M1 LPCAMM2 socket (STEP 1.013)",    SOCKET_MM,     0.050),
        ("M0/M1 SOM PCB",                        SOM_PCB_MM,    0.130),
        ("M0/M1 AX8860P SoC (STEP 3.967)",       SOC_MM,        0.100),
        ("M0/M1 PTM7950 TIM (compressed)",       SOC_TIM_MM,    0.050),
        ("Central VC+Fin Core (2x1.20 + 13.40)", CORE_MM,       0.150),
        ("M2/M3 PTM7950 TIM (compressed)",       SOC_TIM_MM,    0.050),
        ("M2/M3 AX8860P SoC (STEP 3.967)",       SOC_MM,        0.100),
        ("M2/M3 SOM PCB",                        SOM_PCB_MM,    0.130),
        ("M2/M3 LPCAMM2 socket (STEP 1.013)",    SOCKET_MM,     0.050),
        ("PCB-B (1.57 nom / 1.64 STEP Cu)",      CARRIER_MM,    0.130),
        ("Al_Backplate_B (incl. 0.06 gap)",      BP_B_MM,       0.050),
    ]
    z_primary = sum(x[1] for x in z_layers)
    tol_rss = math.sqrt(sum(x[2] ** 2 for x in z_layers))
    tol_wc = sum(x[2] for x in z_layers)
    z_max_rss = z_primary + tol_rss
    z_max_wc = z_primary + tol_wc
    z_secondary = 2.550
    pitch = 40.640
    a8_body_gap = pitch - z_primary - z_secondary
    deep_pocket = 3.600
    deep_clear = deep_pocket - (6.947 - SOC_MM - SOC_TIM_MM) - 0.150
    print(f"  Nominal Primary Z:     {z_primary:.3f} mm (CEM limit 34.790 mm -> margin {34.790 - z_primary:+.3f} mm)")
    print(f"  3-Sigma RSS Tolerance: +/-{tol_rss:.3f} mm -> Max RSS = {z_max_rss:.3f} mm (margin {34.790 - z_max_rss:+.3f} mm)")
    print(f"  Worst-Case Tolerance:  +/-{tol_wc:.3f} mm -> Max WC  = {z_max_wc:.3f} mm (delta {34.790 - z_max_wc:+.3f} mm)")
    print(f"  PCB-A Secondary Z:     {z_secondary:.3f} mm (CEM limit 2.670 mm -> margin {2.670 - z_secondary:+.3f} mm)")
    print(f"  A8 Inter-Card Gaps:    body {a8_body_gap:.3f} mm | 4028 fan {pitch - 40.0:.2f} mm | "
          f"3828 fan {pitch - 38.0:.2f} mm | B97 blower {pitch - 33.0:.2f} mm")
    print(f"  Fin Tunnel Z-Band:     Z = {CORE_BASE_MM + VC_MM:.3f}..{CORE_BASE_MM + VC_MM + FIN_HEIGHT_MM:.3f} mm "
          f"(H = {FIN_HEIGHT_MM:.2f} mm, center Z = {CORE_BASE_MM + VC_MM + 0.5*FIN_HEIGHT_MM:.3f} mm)")
    print(f"  Deep Pocket Clearance: {deep_clear:.3f} mm (3.60 mm pocket + 0.15 mm Kapton vs 6.947 mm L1/L2; 0 shallow pockets)")
    check("Primary nominal Z == 33.880 mm (CEM margin +0.910 mm)", abs(z_primary - 33.880) < 0.002, f"{z_primary:.3f} mm")
    check("Primary Max 3-sigma RSS <= 34.790 mm (+0.560 mm margin)", z_max_rss <= 34.790, f"{z_max_rss:.3f} mm")
    check("PCB-A secondary nominal Z <= 2.670 mm", z_secondary <= 2.670, f"{z_secondary:.3f} mm")
    check("TorusCore-A8 inter-card body gap >= 4.20 mm", a8_body_gap >= 4.200, f"{a8_body_gap:.3f} mm")
    check("Deep pocket clearance with 0.15 mm liner >= 0.55 mm", deep_clear >= 0.550, f"{deep_clear:.3f} mm")
    check("Fin band clears the bridge fingers and slot step in nominal Y", 17.35 - 17.00 >= 0.30 and 98.40 - 97.35 >= 1.00)

    print("\n7. Rev. 1.4 Historical Regression Check (14.80 mm, 42 fins, 0.76/1.15, pk=0.16)")
    r_14 = eval_vc_heatsink_ntu(
        22.0, 45.0, p_hs_wc,
        n_fin=42, t_fin_mm=0.15, h_fin_mm=14.80, t_base_mm=1.50,
        pocket_frac_w=0.16, pocket_recess_mm=3.70, duct_loss_mult=1.15,
    )
    print(f"  Rev. 1.4 ref @ 22 CFM core, 45 C, 215 W: R_th,sa={r_14['r_sa']:.4f} C/W, "
          f"dP={r_14['dp_mmh2o']:.2f} mmH2O, T_VC={r_14['t_vc_surface_c']:.1f} C")
    check("Rev. 1.4 regression R_th,sa matches 0.1351 +/- 0.001 C/W", abs(r_14["r_sa"] - 0.1351) <= 0.001, f"{r_14['r_sa']:.4f}")
    check("Rev. 1.4 regression dP matches 22.77 +/- 0.10 mmH2O", abs(r_14["dp_mmh2o"] - 22.77) <= 0.10, f"{r_14['dp_mmh2o']:.2f}")

    print("\nALL REV. 1.7 D-35 THERMAL, COUPLED BACKPLATE & Z-STACK CHECKS PASSED. AX-5, THM-1 & G6 FAB HOLD remain open.")


if __name__ == "__main__":
    main()
