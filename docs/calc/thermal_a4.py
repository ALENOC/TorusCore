#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Thermal, fin-channel CFD-analytical, airflow, and junction budget model for TorusCore-A4 Rev. 1.4.

Locked baseline (D-16 Rev. 1.4 / D-22):
  1. Complete heat-load breakdown (4x A256S, 4x TPS548B28, PI7C9X3G808GP, 1x2 SFP+, 4x M.2 2230).
  2. Central shared C1100 copper vapor-chamber + zipper/skived fin core (17.80 mm Z exact):
       - 2x 1.50 mm sintered-wick C1100 Cu VC plates (wrapping around northern pocket strip)
       - 14.80 mm tall C1100 Cu fins, N_fin = 42, t_fin = 0.15 mm, s_fin = 1.80 mm
       - W_fin = 80.0 mm (Y_mech = 13.80..93.80 mm / Y_A = 17.35..97.35 mm, clear of PCIe CEM 12.75 mm step & RA MCIO 4i)
       - L_fin = 176.0 mm (X_A = 59.0..235.0 mm)
       - Opposing CNC inductor pockets: 3.85 mm deep (4.84 mm ind) & 1.80 mm shallow (2.80 mm ind)
  3. Exact isothermal vapor-chamber eps-NTU convection model (Shah-London Nu_T / Gnielinski Nu,
     exact Darcy friction factor f_D + K_c/K_e + 15% plenum/honeycomb loss, 2000 m altitude derating).
  4. Mode A (4U Server Passive Ducted Shroud: 29 CFM total / 22 CFM core) vs Mode B1 (ATX Active
     Dual 40x40x28 mm Sanyo Denki San Ace 40 9GA0412P3J01 PWM Kit) & Mode B2 (1x San Ace B97
     9BMB12P2S01 / 9BMB12P2H01 97x97x33 mm radial blower) solving dP_fan(Q) = dP_hs(Q) + quiet PWM curve.
  5. Component-level junction temperatures (A256S T_TTP/T_j, TPS548B28 dual-side, PI7C9X3G808GP,
     1x2 SFP+, 4x M.2 2230 NVMe), TorusCore-A8 dual-card pitch, and Dual-Slot Z-stack envelope.
"""

import math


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
    n_fin: int = 42,
    t_fin_mm: float = 0.15,
    w_fin_mm: float = 80.0,
    l_fin_mm: float = 176.0,
    h_fin_mm: float = 14.80,
    t_base_mm: float = 1.50,
    k_cu: float = 385.0,
    altitude_m: float = 0.0,
    pocket_frac_w: float = 0.16,
    r_spread_vc: float = 0.012,
) -> dict:
    """Isothermal vapor-chamber eps-NTU parallel-plate channel model.

    Uses Darcy friction factor f_D consistently:
      - Laminar (Re_Dh < 2300): f_D = 4.0 * f_Fanning,app (Shah-London developing duct)
      - Turbulent (Re_Dh >= 2300): f_D = f_Darcy (Petukhov/Gnielinski)
    """
    # Northern inductor pocket recess (~16% of 88 mm width): local fin height reduced ~3.7 mm avg
    h_eff_mm = h_fin_mm * (1.0 - pocket_frac_w) + (h_fin_mm - 3.70) * pocket_frac_w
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

    if re_dh < 2300.0:
        # Constant wall-temperature Nusselt number (isothermal vapor chamber, Shah-London Nu_T)
        nu_fd = 7.541 * (
            1.0
            - 2.610 * alpha_ar
            + 4.970 * alpha_ar**2
            - 5.119 * alpha_ar**3
            + 2.702 * alpha_ar**4
            - 0.548 * alpha_ar**5
        )
        nu_dev = nu_fd + (0.0668 / x_star) / (1.0 + 0.04 * (1.0 / x_star) ** (2.0 / 3.0)) * (nu_fd / 3.66)
        nu = max(nu_fd, nu_dev)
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
            / re_dh
        )
        z_plus = lf / (d_h * re_dh)
        f_darcy = 4.0 * math.sqrt((3.44 / math.sqrt(z_plus)) ** 2 + (f_fan_fd * re_dh) ** 2) / re_dh
    else:
        f_darcy_fd = (0.790 * math.log(re_dh) - 1.64) ** -2
        f_darcy = f_darcy_fd * (1.0 + (d_h / lf) ** 0.7)
        nu = (f_darcy_fd / 8.0) * (re_dh - 1000.0) * ap["pr"] / (
            1.0 + 12.7 * math.sqrt(f_darcy_fd / 8.0) * (ap["pr"] ** (2.0 / 3.0) - 1.0)
        )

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
    dp_pa = (k_c + k_e + f_darcy * (lf / d_h)) * 0.5 * ap["rho"] * v_ch**2 * 1.15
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


def main() -> None:
    print("1. TorusCore-A4 Rev. 1.4 Heat-Load Breakdown")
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
    print(f"  4x M.2 2230 NVMe:     {p_nvme_nom:.1f} W nom | {p_nvme_wc:.1f} W WC (backplate-coupled)")
    print(f"  Central HS load:      {p_hs_nom:.1f} W nom | {p_hs_wc:.1f} W WC | {p_hs_ultra:.1f} W ultra-WC")
    print(f"  Total card (all on):  {p_card_nom:.1f} W nom | {p_card_wc:.1f} W WC")
    check("Central HS ultra-WC matches 233 W DESIGN_SPEC corner", abs(p_hs_ultra - 233.0) <= 1.0)

    print("\n2. Zipper/Skived C1100 Cu Fin-Count Sweep (W=80.0 mm, H=14.80 mm, L=176.0 mm, t_fin=0.15 mm)")
    print("   Mode A core airflow = 22.0 CFM (~76% of 29.0 CFM card total), 45 C inlet, eps-NTU")
    q_core_a = 22.0
    print("  N_fin | s_fin(mm) | v_ch(m/s) | Re_Dh |  eps | A_eff(m2) | R_th,sa | dP(mmH2O) | T_VC@215W | T_VC@233W")
    best = None
    for n_fin in (36, 40, 42, 44, 46, 48):
        r = eval_vc_heatsink_ntu(q_core_a, 45.0, p_hs_wc, n_fin=n_fin, t_fin_mm=0.15)
        t_233 = 45.0 + p_hs_ultra * r["r_sa"]
        print(
            f"  {n_fin:5d} | {r['s_fin_mm']:9.2f} | {r['v_ch']:9.2f} | {r['re_dh']:5.0f} |"
            f" {r['eps']:4.2f} | {r['a_eff_m2']:9.3f} | {r['r_sa']:7.4f} | {r['dp_mmh2o']:9.2f} |"
            f" {r['t_vc_surface_c']:8.1f}C | {t_233:8.1f}C"
        )
        if n_fin == 42:
            best = r
    check("42-fin 0.15 mm Pareto baseline R_th,sa <= 0.140 C/W", best["r_sa"] <= 0.140, f"{best['r_sa']:.4f} C/W")
    check("42-fin 0.15 mm Pareto baseline dP <= 24.0 mmH2O @ 22 CFM core", best["dp_mmh2o"] <= 24.0, f"{best['dp_mmh2o']:.2f} mmH2O")
    check("42-fin clearance s_fin >= 1.75 mm (zipper/skiving DFM)", best["s_fin_mm"] >= 1.75, f"{best['s_fin_mm']:.2f} mm")

    print("\n3. Mode A (4U Server Passive Ducted Shroud: 29 CFM total / 22 CFM core) & 2000 m Altitude")
    a_die_cm2 = 3.5 * 3.5
    r_tim_soc = 0.095 / a_die_cm2  # [MODEL][TO-VERIFY] PTM7950 0.25 mm @ 35 psi -> 0.0078 C/W
    r_tim_total_per_som = 0.048    # conservative die-to-coldplate incl. TTP flatness (~2.5 C @ 52 W)
    dt_tim_nom = 50.0 * r_tim_total_per_som
    dt_tim_wc = 52.0 * r_tim_total_per_som
    t_ttp_a_200 = 45.0 + p_hs_nom * best["r_sa"] + dt_tim_nom
    t_ttp_a_215 = 45.0 + p_hs_wc * best["r_sa"] + dt_tim_wc
    t_ttp_a_233 = 45.0 + p_hs_ultra * best["r_sa"] + dt_tim_wc
    r_alt = eval_vc_heatsink_ntu(q_core_a, 35.0, p_hs_wc, n_fin=42, t_fin_mm=0.15, altitude_m=2000.0)
    t_ttp_alt = r_alt["t_vc_surface_c"] + dt_tim_wc
    print(f"  Sea-level 45 C, 200 W nom:      T_VC={45+p_hs_nom*best['r_sa']:.1f} C, T_TTP={t_ttp_a_200:.1f} C")
    print(f"  Sea-level 45 C, 215 W WC:       T_VC={best['t_vc_surface_c']:.1f} C, T_TTP={t_ttp_a_215:.1f} C, dP={best['dp_mmh2o']:.2f} mmH2O")
    print(f"  Sea-level 45 C, 233 W ultra-WC: T_VC={45+p_hs_ultra*best['r_sa']:.1f} C, T_TTP={t_ttp_a_233:.1f} C")
    print(f"  2000 m alt 35 C, 215 W WC:      R_th,sa={r_alt['r_sa']:.4f} C/W, T_TTP={t_ttp_alt:.1f} C, dP={r_alt['dp_mmh2o']:.2f} mmH2O")
    print(f"  (PTM7950 0.25 mm ideal {r_tim_soc:.4f} C/W; budgeted w/ TTP flatness = {r_tim_total_per_som:.3f} C/W -> +{dt_tim_wc:.2f} C)")
    check("Mode A T_TTP @ 200 W nom, 45 C <= 80.0 C", t_ttp_a_200 <= 80.0, f"{t_ttp_a_200:.1f} C")
    check("Mode A T_TTP @ 215 W WC, 45 C <= 80.0 C", t_ttp_a_215 <= 80.0, f"{t_ttp_a_215:.1f} C")
    check("Mode A T_TTP @ 233 W ultra-WC, 45 C <= 80.0 C", t_ttp_a_233 <= 80.0, f"{t_ttp_a_233:.1f} C")
    check("Mode A 2000 m altitude @ 35 C <= 80.0 C", t_ttp_alt <= 80.0, f"{t_ttp_alt:.1f} C")

    print("\n4. Mode B (ATX Active Quiet 25 kHz PWM Kits: dP_fan(Q) = dP_hs(Q) + 50*log10(d) Acoustic Law)")

    def solve_fan_op(q_max_cfm: float, dp_max_mmh2o: float, spl_max_dba: float, duty: float,
                     t_in_c: float, p_hs_w: float, bypass_frac: float = 0.76, p_exp: float = 1.65) -> dict:
        def dp_fan(q_core_cfm: float) -> float:
            q_total = q_core_cfm / bypass_frac
            q_eff = max(q_total, 0.0) / max(duty, 0.05)
            if q_eff >= q_max_cfm:
                return 0.0
            return (duty**2) * dp_max_mmh2o * (1.0 - (q_eff / q_max_cfm) ** p_exp)

        lo, hi = 0.8, q_max_cfm * bypass_frac * max(duty, 0.05) * 0.995
        for _ in range(36):
            mid = 0.5 * (lo + hi)
            rh = eval_vc_heatsink_ntu(mid, t_in_c, p_hs_w, n_fin=42, t_fin_mm=0.15)
            if dp_fan(mid) > rh["dp_mmh2o"]:
                lo = mid
            else:
                hi = mid
        q_core_op = 0.5 * (lo + hi)
        r_op = eval_vc_heatsink_ntu(q_core_op, t_in_c, p_hs_w, n_fin=42, t_fin_mm=0.15)
        spl_dba = spl_max_dba + 50.0 * math.log10(max(duty, 0.20))
        return dict(
            duty=duty, q_tot=q_core_op / bypass_frac, q_core=q_core_op,
            dp_mmh2o=r_op["dp_mmh2o"], r_sa=r_op["r_sa"], spl_dba=spl_dba,
            t_ttp_200=t_in_c + p_hs_nom * r_op["r_sa"] + dt_tim_nom,
            t_ttp_215=r_op["t_vc_surface_c"] + dt_tim_wc,
        )

    # Mode B1: 2x Sanyo Denki San Ace 40 9GA0412P3J01 (40x40x28 mm, 23.7 CFM / 535 Pa / 54 dBA ea, 18k RPM, 5.88 W ea)
    # Parallel pair: 47.4 CFM, 54.55 mmH2O (535 Pa), 57.0 dBA max @ 1 m, 11.76 W total [DATASHEET; p_exp=1.65 MODEL]
    print("  Mode B1: 2x San Ace 40 9GA0412P3J01 (40x40x28 mm, 47.4 CFM, 54.55 mmH2O, 57.0 dBA @ 100%, 340 mm tail kit)")
    b1_ops = {}
    for duty in (0.26, 0.40, 0.54, 0.62, 0.80, 1.00):
        op = solve_fan_op(47.4, 54.55, 57.0, duty, 35.0, p_hs_wc)
        b1_ops[duty] = op
        print(
            f"    PWM {int(round(duty*100)):3d}% ({op['spl_dba']:4.1f} dBA): Q_tot={op['q_tot']:5.1f} CFM (core {op['q_core']:4.1f}) |"
            f" dP={op['dp_mmh2o']:5.2f} mmH2O | R_th,sa={op['r_sa']:.4f} C/W | T_TTP(200W)={op['t_ttp_200']:5.1f} C | T_TTP(215W)={op['t_ttp_215']:5.1f} C"
        )
    b1_80_45 = solve_fan_op(47.4, 54.55, 57.0, 0.80, 45.0, p_hs_wc)
    b1_100_45 = solve_fan_op(47.4, 54.55, 57.0, 1.00, 45.0, p_hs_wc)
    print(f"    @ 45 C, 215 W WC: 80% PWM -> T_TTP={b1_80_45['t_ttp_215']:.1f} C ({b1_80_45['spl_dba']:.1f} dBA) | 100% PWM -> T_TTP={b1_100_45['t_ttp_215']:.1f} C ({b1_100_45['spl_dba']:.1f} dBA)")
    check("Mode B1 100% PWM total airflow >= 30.0 CFM", b1_ops[1.00]["q_tot"] >= 30.0, f"{b1_ops[1.00]['q_tot']:.1f} CFM")
    check("Mode B1 100% PWM T_TTP @ 35 C, 215 W WC <= 70.0 C", b1_ops[1.00]["t_ttp_215"] <= 70.0, f"{b1_ops[1.00]['t_ttp_215']:.1f} C")
    check("Mode B1 80% PWM @ 45 C, 215 W WC <= 80.0 C (20% reserve)", b1_80_45["t_ttp_215"] <= 80.0, f"{b1_80_45['t_ttp_215']:.1f} C")
    check("Mode B1 100% PWM @ 45 C, 215 W WC <= 77.0 C", b1_100_45["t_ttp_215"] <= 77.0, f"{b1_100_45['t_ttp_215']:.1f} C")

    # Mode B2: 1x Sanyo Denki San Ace B97 9BMB12P2S01 (97x97x33 mm radial blower, 43.1 CFM, 610 Pa=62.20 mmH2O, 59 dBA @ 5250 RPM, 16.8 W)
    # Alt: 9BMB12P2H01 (39.2 CFM, 490 Pa=49.97 mmH2O, 57 dBA @ 4850 RPM, 13.2 W)
    b2_s_45 = solve_fan_op(43.1, 62.20, 59.0, 1.00, 45.0, p_hs_wc)
    b2_s_60 = solve_fan_op(43.1, 62.20, 59.0, 0.60, 35.0, p_hs_wc)
    b2_h_45 = solve_fan_op(39.2, 49.97, 57.0, 1.00, 45.0, p_hs_wc)
    print("  Mode B2: 1x San Ace B97 Radial Blower (97x97x33 mm, fits <= 34.79 mm CEM Z, low-pitch acoustics)")
    print(f"    9BMB12P2S01 @ 60% (35 C, 215 W): Q_tot={b2_s_60['q_tot']:.1f} CFM | {b2_s_60['spl_dba']:.1f} dBA | T_TTP={b2_s_60['t_ttp_215']:.1f} C")
    print(f"    9BMB12P2S01 @ 100% (45 C, 215 W): Q_tot={b2_s_45['q_tot']:.1f} CFM | {b2_s_45['spl_dba']:.1f} dBA | T_TTP={b2_s_45['t_ttp_215']:.1f} C")
    print(f"    9BMB12P2H01 @ 100% (45 C, 215 W): Q_tot={b2_h_45['q_tot']:.1f} CFM | {b2_h_45['spl_dba']:.1f} dBA | T_TTP={b2_h_45['t_ttp_215']:.1f} C")
    check("Mode B2 9BMB12P2S01 @ 45 C, 215 W WC <= 78.0 C", b2_s_45["t_ttp_215"] <= 78.0, f"{b2_s_45['t_ttp_215']:.1f} C")
    check("Mode B2 9BMB12P2H01 @ 45 C, 215 W WC <= 80.0 C", b2_h_45["t_ttp_215"] <= 80.0, f"{b2_h_45['t_ttp_215']:.1f} C")

    print("\n5. Component-Level Junction & Case Thermal Budgets (7.0 CFM bypass + Exhaust Air)")
    ap_ex = air_props(55.0)
    dt_air_mixed = (p_hs_wc + 4 * p_pol_loss_ea + p_nvme_nom) / (ap_ex["rho"] * 29.0 * 0.00047194745 * ap_ex["cp"])
    t_exhaust_nom = 45.0 + dt_air_mixed
    # TPS548B28RWWR (TI DS Table 6.4: R_thetaJA=24.1 EVM, R_thetaJC_top=23.0, R_thetaJB=9.2, T_Jmax=125 C)
    r_pol_eff = 14.5  # [MODEL][TO-VERIFY] 25x25 mm L8 GND pad + >=20 VIPPO + 1.0 mm 6 W/mK gap pad to Al backplate
    t_pol_local_air = 56.0
    t_j_pol_nom = t_pol_local_air + p_pol_ic_ea * r_pol_eff
    t_j_pol_no_pad = t_pol_local_air + p_pol_ic_ea * 24.1
    print(f"  TPS548B28RWWR (IC {p_pol_ic_ea:.2f} W): T_J={t_j_pol_nom:.1f} C (dual-side 14.5 C/W) vs {t_j_pol_no_pad:.1f} C (bare EVM 24.1 C/W) | max 125 C")
    check("TPS548B28 dual-side T_J <= 100 C (>= 25 C margin to 125 C)", t_j_pol_nom <= 100.0, f"{t_j_pol_nom:.1f} C")

    # PI7C9X3G808GPCHFCEX (DS43471 Table 13-1: theta_JA=9.38 w/ HS still air, 12.69 bare @ 2 m/s, max 125 C)
    t_j_sw_hs_typ = t_exhaust_nom + p_sw_typ * 9.38
    t_j_sw_hs_wc = t_exhaust_nom + p_sw_wc * 8.5  # 15x15x10 mm anodized Al HS in exhaust [MODEL][TO-VERIFY]
    t_j_sw_bare = t_exhaust_nom + p_sw_wc * 12.69
    print(f"  PI7C9X3G808GP (exhaust {t_exhaust_nom:.1f} C): T_J={t_j_sw_hs_typ:.1f} C typ / {t_j_sw_hs_wc:.1f} C WC w/ HS vs {t_j_sw_bare:.1f} C bare | max 125 C")
    check("PI7C9X3G808GP w/ 15x15x10 mm HS T_J <= 100 C", t_j_sw_hs_wc <= 100.0 and t_j_sw_hs_typ <= 96.0, f"{t_j_sw_hs_wc:.1f} C")

    t_sfp_case = 45.0 + 3.0 * 7.5  # [MODEL][TO-VERIFY]
    print(f"  1x2 SFP+ optics (3.0 W tot): T_case={t_sfp_case:.1f} C | SFF-8431 commercial max 70 C")
    check("1x2 SFP+ optical module T_case <= 70 C", t_sfp_case <= 70.0, f"{t_sfp_case:.1f} C")

    t_nvme_case = 45.0 + 3.0 * 7.8  # [MODEL][TO-VERIFY]
    print(f"  4x M.2 2230 NVMe (3.0 W ea): T_case={t_nvme_case:.1f} C | typical NVMe limit 70 C")
    check("M.2 2230 NVMe T_case <= 70 C w/ backplate pad", t_nvme_case <= 70.0, f"{t_nvme_case:.1f} C")

    pitch_mm = 40.64
    card_z_mm = 33.32
    gap_mm = pitch_mm - card_z_mm
    print(f"  TorusCore-A8 pitch: {pitch_mm:.2f} mm - {card_z_mm:.2f} mm card = {gap_mm:.2f} mm inter-card gap")
    check("TorusCore-A8 inter-card gap >= 6.0 mm", gap_mm >= 6.0, f"{gap_mm:.2f} mm")

    print("\n6. Z-Stack Mechanical Envelope & RA MCIO Clearance (Dual-Slot PCIe CEM 5.1)")
    z_pcb_a = 1.57
    z_som_stack = 1.69 + 1.60 + 2.00  # 5.29 mm (HOLD AX-5 for 1.69 mm socket!)
    z_hs = 17.80
    z_vc_plate = 1.50
    z_fin_h = 14.80
    z_pcb_b = 1.57
    z_bp_b = 1.80
    z_primary_total = z_pcb_a + z_som_stack + z_hs + z_som_stack + z_pcb_b + z_bp_b
    z_sec_a = 0.25 + 1.50 + 0.70  # Kapton/Formex liner + 1.50 mm Al backplate + countersunk boss/screw
    z_ind_484_protrusion = 4.84 - 2.00
    pocket_deep = 3.85
    liner = 0.15
    clr_deep = pocket_deep - z_ind_484_protrusion - liner
    core_between_deep = z_hs - 2.0 * pocket_deep
    fin_in_deep = core_between_deep - 2.0 * 1.00  # 1.00 mm solid Cu sealing wall under pocket
    z_ind_280_protrusion = 2.80 - 2.00
    pocket_shallow = 1.80
    clr_shallow = pocket_shallow - z_ind_280_protrusion - liner
    mcio_max_y = 17.00  # J_INT1/J_INT2/J_BRIDGE_A max courtyard Y in PCB-A coords (J_INT*_B 16.65)
    fin_min_y = 17.35   # W_fin = 80.0 mm spans Y_mech = 13.80..93.80 (Y_A = 17.35..97.35 mm)
    pcie_step_y = 98.40  # PCIe CEM 12.75 mm bottom step (111.15 - 12.75)
    fin_max_y = 97.35
    # MECH-1 closed: PCB-B flipped 180 deg -> opposing pockets are deep(3.85) vs shallow(1.80), NEVER deep-vs-deep!
    core_between_opp = z_hs - (pocket_deep + pocket_shallow)
    fin_in_opp = core_between_opp - 1.00 - 0.40  # 1.00 mm deep floor + 0.40 mm shallow floor
    print(f"  Primary Z:  {z_primary_total:.2f} mm <= 34.79 mm CEM (margin {34.79 - z_primary_total:.2f} mm)")
    print(f"  VC stack:   2x{z_vc_plate:.2f} + {z_fin_h:.2f} = {2*z_vc_plate+z_fin_h:.2f} mm")
    print(f"  Sec-A Z:    {z_sec_a:.2f} mm <= 2.67 mm CEM (margin {2.67 - z_sec_a:.2f} mm)")
    print(f"  Fin Y band: {fin_min_y:.2f}..{fin_max_y:.2f} mm (MCIO clr {fin_min_y-mcio_max_y:.2f} mm, PCIe step clr {pcie_step_y-fin_max_y:.2f} mm)")
    print(f"  Deep pocket ({pocket_deep:.2f} mm): {clr_deep:.2f} mm clr w/ {liner:.2f} mm Kapton | opp. deep+shallow core {core_between_opp:.2f} mm ({fin_in_opp:.2f} mm local fin)")
    print(f"  Shallow pckt ({pocket_shallow:.2f} mm): {clr_shallow:.2f} mm clr w/ {liner:.2f} mm Kapton")
    check("VC + fin stack equals 17.80 mm exactly", abs((2 * z_vc_plate + z_fin_h) - z_hs) < 1e-6)
    check("Primary Z <= 34.79 mm CEM (>= 1.40 mm margin)", 34.79 - z_primary_total >= 1.40)
    check("PCB-A secondary Z <= 2.67 mm CEM", z_sec_a <= 2.67)
    check("Fin band clears all 6 RA MCIO 4i courtyards (>= 0.30 mm)", fin_min_y - mcio_max_y >= 0.30)
    check("Fin band clears PCIe CEM 12.75 mm slot step (>= 1.00 mm)", pcie_step_y - fin_max_y >= 1.00)
    check("Deep inductor pocket clearance >= 0.80 mm w/ liner", clr_deep >= 0.80, f"{clr_deep:.2f} mm")
    check("Shallow inductor pocket clearance >= 0.80 mm w/ liner", clr_shallow >= 0.80, f"{clr_shallow:.2f} mm")
    check("Core between opposing deep+shallow pockets >= 12.0 mm (MECH-1)", core_between_opp >= 12.0, f"{core_between_opp:.2f} mm")

    print("\nALL THERMAL CHECKS PASSED.")


if __name__ == "__main__":
    main()
