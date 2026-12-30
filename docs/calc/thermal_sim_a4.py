#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Coupled thermodynamic, 1D axial airflow, acoustic, and quiet PWM transient simulation
for TorusCore-A4 Rev. 1.7 D-35 (sealed tapered duct estimates, THM-1 open).

Models (all empirical/estimated inputs tagged [MODEL][TO-VERIFY]):
  1. Coupled Fan PQ vs 44-fin 13.40 mm C1100 Cu VC heatsink impedance solver for 6 verified PWM fans
     (Noctua NF-A4x20, Arctic S4028-6K, Arctic S4028-15K, Mode B1 2x San Ace 40 9GA0412P3J01,
     Mode B2 1x San Ace B97 9BMB12P2S01, and Mode B1-A8 2x San Ace 38 9GA0312P3J001).
  2. 50-control-volume 1D axial streamwise thermodynamic-fluid solver (X = 312 -> 0 mm)
     capturing rear M.2/bypass entry, upstream M1/M3 vs downstream M0/M2 heating, finite VC
     axial spreading (2x 1.20 mm Cu VC) vs solid C1100 Cu, and front exhaust mixing over
     PI7C9X3G808GP & 1x2 SFP+.
  3. Retuned closed-loop STM32G030C8T6 25 kHz quiet PWM fan controller (asymmetric 3 C hysteresis,
     +6%/s / -2.5%/s slew limit, fail-safe 100% pull-up, tach-fault escalation) over a 900 s
     multi-phase AI workload transient (Idle -> LLM Decode -> Sustained 215 W -> 233 W Burst -> Cooldown).
  4. High-DPI diagnostic PNG charts rendered via numpy + Pillow (2x supersampling, zero matplotlib).
"""

import argparse
import math
import pathlib
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Allow running directly from repo root or docs/calc/
THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from thermal_a4 import (  # noqa: E402
    BYPASS_CORE_FRAC_DEFAULT,
    DUCT_LOSS_MULT_DEFAULT,
    FIN_HEIGHT_MM,
    L_FIN_DEFAULT,
    N_FIN_DEFAULT,
    POCKET_FRAC_W_DEFAULT,
    T_FIN_DEFAULT,
    VC_MM,
    W_FIN_DEFAULT,
    air_props,
    check,
    eval_vc_heatsink_ntu,
    duct_loss_mmh2o,
    exit_loss_mmh2o,
    vent_areas_mm2,
)

DEFAULT_PLOTS_DIR = pathlib.Path(tempfile.gettempdir()) / "tca4" / "thermal_sim"

# Rev. 1.6 D-29 quiet laminar fin core (1.20 mm VC plates + 44x 13.40 mm fins, 0 shallow pockets)
N_FIN = N_FIN_DEFAULT
T_FIN_MM = T_FIN_DEFAULT
W_FIN_MM = W_FIN_DEFAULT
L_FIN_MM = L_FIN_DEFAULT
H_FIN_MM = FIN_HEIGHT_MM
POCKET_FRAC_W = POCKET_FRAC_W_DEFAULT
# [MODEL][TO-VERIFY] Sealed tapered-duct budget. Confirm flow split and losses on assembled card.
BYPASS_CORE_FRAC = BYPASS_CORE_FRAC_DEFAULT  # remaining 12% serves VRMs, M.2, backplates & exhaust
DUCT_LOSS_MULT = DUCT_LOSS_MULT_DEFAULT      # bellmouth + smooth tapered XZ ramps + 15-deg diffuser
AXIAL_TOTAL_CFM = 25.0
C_VC_JK = 165.0  # [MODEL][TO-VERIFY] ~428 g C1100 Cu (2x 1.20 mm VC + 44x 13.40 mm fins); re-sync w/ SolidCraft
R_TIM_TOTAL_SOM = 0.048  # C/W conservative die-to-coldplate per SOM (PTM7950 + TTP flatness)
P_HS_WC = 215.0
P_HS_NOM = 200.0
P_HS_ULTRA = 233.0
P_SW_WC = 3.8
P_SFP_WC = 3.0
P_NVME_WC = 12.0
P_POL_LOSS_WC = 4 * 50.0 * (1.0 / 0.93 - 1.0)  # 15.05 W

# Verified PWM fan catalog (datasheet ratings at 100% PWM, 12 VDC, 25 kHz)
# Parallel pair: Q doubles, dP unchanged, SPL adds +3.0 dB.
# [MODEL] PQ exponent p = 1.65; acoustic fan law SPL(f) = SPL_max + 50*log10(f) for f >= 0.20.
FANS = [
    {
        "id": "noctua_4020_x2",
        "label": "2x Noctua NF-A4x20 (40x20)",
        "short": "2x NF-A4x20",
        "q_max_cfm": 11.06,
        "dp_max_mmh2o": 2.26,
        "spl_max_dba": 17.9,
        "p_max_w": 1.20,
        "rpm_max": 5000,
        "p_exp": 1.65,
        "color": (160, 110, 60),
    },
    {
        "id": "arctic_s4028_6k_x2",
        "label": "2x Arctic S4028-6K (40x28)",
        "short": "2x S4028-6K",
        "q_max_cfm": 14.20,
        "dp_max_mmh2o": 4.20,
        "spl_max_dba": 28.0,  # [MODEL][TO-VERIFY] dual-fan est.
        "p_max_w": 2.40,
        "rpm_max": 6000,
        "p_exp": 1.65,
        "color": (130, 130, 195),
    },
    {
        "id": "arctic_s4028_15k_x2",
        "label": "2x Arctic S4028-15K (40x28)",
        "short": "2x S4028-15K",
        "q_max_cfm": 38.46,
        "dp_max_mmh2o": 26.50,
        "spl_max_dba": 50.0,  # [MODEL][TO-VERIFY] dual-fan est.
        "p_max_w": 12.00,
        "rpm_max": 15000,
        "p_exp": 1.65,
        "color": (220, 140, 30),
    },
    {
        "id": "sanace_40_9ga_x2",
        "label": "2x San Ace 40 9GA0412P3J01 (40x28) [B1]",
        "short": "2x 9GA0412P3J01 [B1]",
        "q_max_cfm": 47.40,
        "dp_max_mmh2o": 54.55,  # 535 Pa
        "spl_max_dba": 57.0,    # 54 dBA ea + 3 dB pair
        "p_max_w": 11.76,       # 5.88 W ea
        "rpm_max": 18000,
        "p_exp": 1.65,
        "color": (20, 125, 185),
    },
    {
        "id": "sanace_b97_s01",
        "label": "1x San Ace B97 9BMB12P2S01 (97x33) [B2]",
        "short": "1x 9BMB12P2S01 [B2]",
        "q_max_cfm": 43.10,
        "dp_max_mmh2o": 62.20,  # 610 Pa
        "spl_max_dba": 59.0,
        "p_max_w": 16.80,
        "rpm_max": 5250,
        "p_exp": 1.65,
        "color": (20, 150, 85),
    },
    {
        "id": "sanace_38_9ga_x2",
        "label": "2x San Ace 38 9GA0312P3J001 (38x28) [B1-A8]",
        "short": "2x 9GA0312P3J001 [B1-A8]",
        "q_max_cfm": 40.20,
        "dp_max_mmh2o": 73.42,  # 720 Pa
        "spl_max_dba": 60.5,    # 57.5 dBA ea + 3 dB pair
        "p_max_w": 12.40,       # 6.2 W ea
        "rpm_max": 23500,
        "p_exp": 1.65,
        "color": (165, 55, 155),
    },
    {
        "id": "mechatronics_4028_24k_x2",
        "label": "2x Mechatronics MR4028W12B1+6-RSR (40x28) [hot kit, D-48]",
        "short": "2x MR4028W12B1+6-RSR",
        "q_max_cfm": 65.20,      # 32.6 CFM ea
        "dp_max_mmh2o": 92.71,  # 3.65 inH2O, 909 Pa
        "spl_max_dba": 68.0,    # 65 dBA ea + 3 dB pair
        "p_max_w": 38.40,       # 19.2 W ea, listed value
        "rpm_max": 24000,
        "p_exp": 1.65,
        "color": (190, 70, 60),
    },
]
FAN_BY_ID = {f["id"]: f for f in FANS}


def fan_dp_mmh2o(fan: dict, q_total_cfm: float, duty: float) -> float:
    d = max(duty, 0.08)
    q_eff = max(q_total_cfm, 0.0) / d
    if q_eff >= fan["q_max_cfm"]:
        return 0.0
    return (d**2) * fan["dp_max_mmh2o"] * (1.0 - (q_eff / fan["q_max_cfm"]) ** fan["p_exp"])


def fan_spl_dba(fan: dict, duty: float) -> float:
    d = max(duty, 0.20)
    return fan["spl_max_dba"] + 50.0 * math.log10(d)


def fan_power_w(fan: dict, duty: float) -> float:
    d = max(duty, 0.0)
    return fan["p_max_w"] * (0.08 + 0.92 * d**3)


def hs_eval(q_core_cfm: float, t_in_c: float, p_hs_w: float) -> dict:
    return eval_vc_heatsink_ntu(
        q_core_cfm,
        t_in_c,
        p_hs_w,
        n_fin=N_FIN,
        t_fin_mm=T_FIN_MM,
        w_fin_mm=W_FIN_MM,
        l_fin_mm=L_FIN_MM,
        h_fin_mm=H_FIN_MM,
        t_base_mm=VC_MM,
        pocket_frac_w=POCKET_FRAC_W,
        duct_loss_mult=DUCT_LOSS_MULT,
    )


def solve_operating_point(fan: dict, duty: float, t_in_c: float, p_hs_w: float) -> dict:
    lo = 0.25
    hi = fan["q_max_cfm"] * BYPASS_CORE_FRAC * max(duty, 0.08) * 0.996
    for _ in range(44):
        mid = 0.5 * (lo + hi)
        q_tot = mid / BYPASS_CORE_FRAC
        rh = hs_eval(mid, t_in_c, p_hs_w)
        if fan_dp_mmh2o(fan, q_tot, duty) > rh["dp_mmh2o"] + duct_loss_mmh2o(q_tot):
            lo = mid
        else:
            hi = mid
    q_core = 0.5 * (lo + hi)
    q_tot = q_core / BYPASS_CORE_FRAC
    rh = hs_eval(q_core, t_in_c, p_hs_w)
    dt_tim = (p_hs_w / 4.0) * R_TIM_TOTAL_SOM
    t_ttp = rh["t_vc_surface_c"] + dt_tim
    return {
        "fan_id": fan["id"],
        "duty": duty,
        "q_tot_cfm": q_tot,
        "q_core_cfm": q_core,
        "dp_mmh2o": rh["dp_mmh2o"] + duct_loss_mmh2o(q_tot),
        "dp_exit_mmh2o": exit_loss_mmh2o(q_tot),
        "r_sa": rh["r_sa"],
        "v_ch": rh["v_ch"],
        "re_dh": rh["re_dh"],
        "h_conv": rh["h_conv"],
        "eta_f": rh["eta_f"],
        "eps": rh["eps"],
        "t_out_core_c": rh["t_out_c"],
        "t_vc_c": rh["t_vc_surface_c"],
        "t_ttp_c": t_ttp,
        "spl_dba": fan_spl_dba(fan, duty),
        "p_fan_w": fan_power_w(fan, duty),
    }


def solve_1d_axial(
    q_tot_cfm: float,
    t_in_c: float,
    p_hs_w: float,
    k_eff_vc: float = 9000.0,
) -> dict:
    """50-CV 1D axial streamwise solver from card tail (X=312 mm) to bracket (X=0 mm).

    Zones:
      - Rear M.2/bypass entry: X = 312 -> 235 mm (10 CVs)
      - 42-fin Cu VC core:     X = 235 ->  59 mm (30 CVs, M1/M3 upstream + M0/M2 downstream)
      - Front exhaust plenum:  X =  59 ->   0 mm (10 CVs, mixing + PI7C9X3G808GP + 1x2 SFP+)
    """
    n_rear, n_core, n_front = 10, 30, 10
    n_tot = n_rear + n_core + n_front
    x_rear = np.linspace(312.0, 235.0, n_rear + 1)
    x_core = np.linspace(235.0, 59.0, n_core + 1)
    x_front = np.linspace(59.0, 0.0, n_front + 1)
    x_edges = np.concatenate([x_rear[:-1], x_core[:-1], x_front])
    x_mid = 0.5 * (x_edges[:-1] + x_edges[1:])
    dx_mm = np.abs(np.diff(x_edges))

    q_core_cfm = q_tot_cfm * BYPASS_CORE_FRAC
    q_byp_cfm = q_tot_cfm * (1.0 - BYPASS_CORE_FRAC)

    # Consistent bulk air properties + core heat-transfer / pressure-drop parameters
    r_bulk = hs_eval(q_core_cfm, t_in_c, p_hs_w)
    ap_in = air_props(t_in_c)
    ap_m = air_props(t_in_c + 0.5 * (r_bulk["t_out_c"] - t_in_c))
    q_core_m3s = q_core_cfm * 0.00047194745
    q_byp_m3s = q_byp_cfm * 0.00047194745
    m_core = ap_m["rho"] * q_core_m3s
    m_byp = ap_m["rho"] * q_byp_m3s
    c_core = m_core * ap_m["cp"]
    c_byp = m_byp * ap_m["cp"]
    c_tot = c_core + c_byp

    # Core channel geometry
    s_fin_m = r_bulk["s_fin_mm"] * 1e-3
    h_eff_m = r_bulk["h_eff_mm"] * 1e-3
    n_ch = N_FIN - 1
    d_h = 2.0 * s_fin_m * h_eff_m / (s_fin_m + h_eff_m)
    a_flow = n_ch * s_fin_m * h_eff_m
    dx_core_m = (L_FIN_MM * 1e-3) / n_core

    # Match total core UA cleanly to eps-NTU model (includes northern pocket & fin efficiency)
    ntu_tot = -math.log(max(1.0 - r_bulk["eps"], 1e-6))
    ua_cv = (ntu_tot * c_core) / n_core
    eps_cv = 1.0 - math.exp(-ua_cv / c_core)
    g_conv_cv = eps_cv * c_core  # exact per-CV NTU transfer coefficient

    # Heat distribution on core CVs: M1/M3 upstream (X = 229..151 mm), M0/M2 downstream (X = 143..65 mm)
    x_c_mid = x_mid[n_rear : n_rear + n_core]
    w_m13 = np.where((x_c_mid >= 151.0) & (x_c_mid <= 229.0), 1.0, 0.0)
    w_m02 = np.where((x_c_mid >= 65.0) & (x_c_mid <= 143.0), 1.0, 0.0)
    q_src_core = (0.5 * p_hs_w) * (w_m13 / w_m13.sum()) + (0.5 * p_hs_w) * (w_m02 / w_m02.sum())

    # Exact coupled linear system for T_vc[0..n_core-1] and T_air_core[0..n_core]
    # T_air[i+1] = T_air[i] + eps_cv * (T_vc[i] - T_air[i]) = (1 - eps_cv)*T_air[i] + eps_cv*T_vc[i]
    # Express T_air_in[i] as linear function of T_vc: T_air_in[i] = t_in_c + sum_{j<i} alpha^(i-1-j) * eps_cv * (T_vc[j] - t_in_c)
    alpha = 1.0 - eps_cv
    a_vc_x = 2.0 * (VC_MM * 1e-3) * (W_FIN_MM * 1e-3)  # two 1.20 mm sintered-wick C1100 VC plates
    g_ax = k_eff_vc * a_vc_x / dx_core_m

    mat = np.zeros((n_core, n_core))
    rhs = np.copy(q_src_core)
    for i in range(n_core):
        # Conduction along VC plates
        if i > 0:
            mat[i, i] += g_ax
            mat[i, i - 1] -= g_ax
        if i < n_core - 1:
            mat[i, i] += g_ax
            mat[i, i + 1] -= g_ax
        # Convection to local air CV inlet (exact NTU)
        mat[i, i] += g_conv_cv
        # Coupling back from upstream VC nodes heating T_air[i]
        rhs[i] += g_conv_cv * t_in_c
        for j in range(i):
            w_ij = (alpha ** (i - 1 - j)) * eps_cv
            mat[i, j] -= g_conv_cv * w_ij
            rhs[i] -= g_conv_cv * w_ij * t_in_c

    t_vc = np.linalg.solve(mat, rhs)

    # Forward march air temperature, density, velocity, Re, h, and static pressure
    t_air = np.zeros(n_tot)
    t_byp = np.zeros(n_tot)
    t_vc_full = np.full(n_tot, np.nan)
    rho_arr = np.zeros(n_tot)
    v_arr = np.zeros(n_tot)
    re_arr = np.zeros(n_tot)
    h_arr = np.zeros(n_tot)
    p_cum = np.zeros(n_tot)

    # Rear M.2/POL zone: bypass picks up P_nvme + P_pol_loss gradually before entering front plenum
    q_rear_byp = P_NVME_WC + P_POL_LOSS_WC
    t_cur_byp = t_in_c
    p_acc = 0.0
    for i in range(n_rear):
        dq_byp = q_rear_byp * (dx_mm[i] / 77.0)
        t_cur_byp += dq_byp / c_byp
        t_byp[i] = t_cur_byp
        t_air[i] = t_in_c
        ap = air_props(t_air[i])
        rho_arr[i] = ap["rho"]
        v_arr[i] = q_core_m3s / (W_FIN_MM * 1e-3 * H_FIN_MM * 1e-3)
        re_arr[i] = ap["rho"] * v_arr[i] * d_h / ap["mu"]
        h_arr[i] = 0.0
        p_cum[i] = 0.0

    # Core zone
    t_cur_core = t_in_c
    dp_core_total = r_bulk["dp_mmh2o"]
    dp_entry = 0.14 * dp_core_total  # K_c + plenum entry fraction
    dp_exit = 0.06 * dp_core_total   # K_e fraction
    dp_fric_cv = (dp_core_total - dp_entry - dp_exit) / n_core
    p_acc = dp_entry
    q_conv_sum = 0.0
    for k in range(n_core):
        idx = n_rear + k
        dq = g_conv_cv * (t_vc[k] - t_cur_core)
        q_conv_sum += dq
        t_mid = t_cur_core + 0.5 * (dq / c_core)
        t_cur_core += dq / c_core
        t_air[idx] = t_mid
        t_byp[idx] = t_cur_byp
        t_vc_full[idx] = t_vc[k]
        ap = air_props(t_mid)
        rho_arr[idx] = ap["rho"]
        m_local_v = (m_core / ap["rho"]) / a_flow
        v_arr[idx] = m_local_v
        re_arr[idx] = ap["rho"] * m_local_v * d_h / ap["mu"]
        h_arr[idx] = r_bulk["h_conv"] * (ap["k"] / ap_m["k"])
        p_acc += dp_fric_cv
        p_cum[idx] = p_acc

    # Front exhaust plenum: mix core + bypass, then pick up U_SW (X=45 mm) & SFP+ (X=24 mm)
    p_acc += dp_exit
    t_mix = (c_core * t_cur_core + c_byp * t_cur_byp) / c_tot
    t_cur_ex = t_mix
    for k in range(n_front):
        idx = n_rear + n_core + k
        xm = x_mid[idx]
        dq = 0.0
        if 37.0 <= xm <= 53.0:
            dq += P_SW_WC / max(1, int(np.sum((x_mid[n_rear + n_core :] >= 37.0) & (x_mid[n_rear + n_core :] <= 53.0))))
        if 12.0 <= xm <= 36.0:
            dq += P_SFP_WC / max(1, int(np.sum((x_mid[n_rear + n_core :] >= 12.0) & (x_mid[n_rear + n_core :] <= 36.0))))
        t_cur_ex += dq / c_tot
        t_air[idx] = t_cur_ex
        t_byp[idx] = t_cur_ex
        ap = air_props(t_cur_ex)
        rho_arr[idx] = ap["rho"]
        v_arr[idx] = (q_core_m3s + q_byp_m3s) / (vent_areas_mm2()[0] * 1e-6)  # bracket grille, gross area
        re_arr[idx] = ap["rho"] * v_arr[idx] * d_h / ap["mu"]
        h_arr[idx] = r_bulk["h_conv"] * 0.45
        p_cum[idx] = p_acc + exit_loss_mmh2o((q_core_m3s + q_byp_m3s) / 4.71947e-4) * (k + 1) / n_front  # grille and exit velocity

    # Exact energy conservation residuals
    q_total_in = p_hs_w + q_rear_byp + P_SW_WC + P_SFP_WC
    q_core_enth = c_core * (t_cur_core - t_in_c)
    q_total_enth = c_tot * (t_cur_ex - t_in_c)
    res_core = abs(p_hs_w - q_core_enth) / p_hs_w
    res_total = abs(q_total_in - q_total_enth) / q_total_in

    # Upstream M1/M3 vs downstream M0/M2 mean VC & TTP temperatures
    t_vc_m13 = float(np.mean(t_vc[w_m13 > 0]))
    t_vc_m02 = float(np.mean(t_vc[w_m02 > 0]))
    dt_tim_som = (p_hs_w / 4.0) * R_TIM_TOTAL_SOM
    return {
        "n_cv": n_tot,
        "x_mid_mm": x_mid,
        "t_air_c": t_air,
        "t_byp_c": t_byp,
        "t_vc_c": t_vc_full,
        "rho": rho_arr,
        "v_ms": v_arr,
        "re_dh": re_arr,
        "h_conv": h_arr,
        "p_cum_mmh2o": p_cum,
        "t_vc_m13_c": t_vc_m13,
        "t_vc_m02_c": t_vc_m02,
        "t_ttp_m13_c": t_vc_m13 + dt_tim_som,
        "t_ttp_m02_c": t_vc_m02 + dt_tim_som,
        "dt_som_c": t_vc_m02 - t_vc_m13,
        "t_core_out_c": t_cur_core,
        "t_mix_c": t_mix,
        "t_exhaust_c": t_cur_ex,
        "q_total_in_w": q_total_in,
        "q_total_enth_w": q_total_enth,
        "res_core": res_core,
        "res_total": res_total,
        "dp_total_mmh2o": float(p_cum[-1]),
    }


def quiet_pwm_target(t_max_c: float) -> float:
    """Retuned STM32G030C8T6 quiet 25 kHz PWM piecewise-linear curve (Rev. 1.7 D-35 Mode B1)."""
    pts_t = [45.0, 60.0, 70.0, 76.0, 80.0]
    pts_d = [0.24, 0.36, 0.54, 0.80, 1.00]
    return float(np.interp(t_max_c, pts_t, pts_d))


def simulate_transient_900s(fan: dict, t_amb_c: float = 30.0) -> dict:
    """900 s coupled 3-node thermal RC ODE + quiet hysteresis PWM controller simulation.

    Nodes:
      - T_die (4x A256S TTP lump, C_die = 42 J/K, R_tim_eff = R_TIM_TOTAL_SOM / 4 = 0.012 C/W)
      - T_vc  (C1100 Cu VC + zipper fins, C_vc = 165 J/K [MODEL], 1.20 mm VC + 44x 13.40 mm fins)
      - T_sec (SOM PCB + Al backplates/shroud thermal mass, C_sec = 478 J/K, R_vc_sec = 0.14 C/W)
    """
    dt = 1.0
    n_steps = 901
    t = np.arange(n_steps, dtype=float)
    p_load = np.zeros(n_steps)
    for k, tk in enumerate(t):
        if tk < 120.0:
            p_load[k] = 45.0       # Idle
        elif tk < 360.0:
            p_load[k] = 120.0      # Interactive LLM decode
        elif tk < 600.0:
            p_load[k] = 215.0      # Sustained 4x A256S prefill/training (WC)
        elif tk < 660.0:
            p_load[k] = 233.0      # Peak burst
        else:
            p_load[k] = 45.0       # Cooldown

    c_die = 42.0
    c_vc = C_VC_JK  # [MODEL][TO-VERIFY] Re-sync from SolidCraft B-Rep mass once Step 1 runs
    c_sec = 478.0   # SOM PCBs + Al backplates + shroud thermal mass [MODEL]
    r_die_vc = R_TIM_TOTAL_SOM / 4.0  # 0.012 C/W (4 parallel SOMs)
    r_vc_sec = 0.14
    r_sec_amb = 1.60  # natural/bypass convection from backplates & PCB

    t_die = np.zeros(n_steps)
    t_vc = np.zeros(n_steps)
    t_sec = np.zeros(n_steps)
    t_ex = np.zeros(n_steps)
    duty_arr = np.zeros(n_steps)
    spl_arr = np.zeros(n_steps)
    q_cfm_arr = np.zeros(n_steps)

    # Start from true self-consistent closed-loop steady Idle (45 W)
    duty = 0.24
    for _ in range(12):
        op0 = solve_operating_point(fan, duty, t_amb_c, 45.0)
        duty = quiet_pwm_target(op0["t_ttp_c"])
    op0 = solve_operating_point(fan, duty, t_amb_c, 45.0)
    td = op0["t_ttp_c"]
    tv = op0["t_vc_c"]
    ts = t_amb_c + 0.12 * (tv - t_amb_c)
    t_ctrl_peak = td  # tracks latched peak for 3.0 C ramp-down hysteresis

    for k in range(n_steps):
        p_now = p_load[k]
        # Asymmetric hysteresis: rise tracks immediately, fall lags by 3.0 C deadband
        if td >= t_ctrl_peak:
            t_ctrl_peak = td
        elif td < t_ctrl_peak - 3.0:
            t_ctrl_peak = td + 3.0
        d_target = quiet_pwm_target(t_ctrl_peak)

        # Asymmetric slew rate limiter (+6%/s up, -2.5%/s down) prevents annoying pitch hunting
        max_up = 0.060 * dt
        max_dn = 0.025 * dt
        if d_target > duty:
            duty = min(d_target, duty + max_up)
        else:
            duty = max(d_target, duty - max_dn)
        duty = float(np.clip(duty, 0.24, 1.00))

        op = solve_operating_point(fan, duty, t_amb_c, max(p_now, 10.0))
        r_sa = op["r_sa"]

        # Record state before forward integration (physical exhaust air driven by instantaneous T_vc)
        t_die[k] = td
        t_vc[k] = tv
        t_sec[k] = ts
        t_ex[k] = t_amb_c + op["eps"] * max(tv - t_amb_c, 0.0)
        duty_arr[k] = duty
        spl_arr[k] = op["spl_dba"]
        q_cfm_arr[k] = op["q_tot_cfm"]

        # Sub-step Euler (10 x 0.1 s) for stiff C_die stability
        sub = 10
        h = dt / sub
        for _ in range(sub):
            q_dv = (td - tv) / r_die_vc
            q_va = (tv - t_amb_c) / r_sa
            q_vs = (tv - ts) / r_vc_sec
            q_sa = (ts - t_amb_c) / r_sec_amb
            td += h * (p_now - q_dv) / c_die
            tv += h * (q_dv - q_va - q_vs) / c_vc
            ts += h * (q_vs - q_sa) / c_sec

    max_slew = float(np.max(np.abs(np.diff(duty_arr))) / dt)
    return {
        "t": t,
        "p_load": p_load,
        "t_die": t_die,
        "t_vc": t_vc,
        "t_sec": t_sec,
        "t_ex": t_ex,
        "duty": duty_arr,
        "spl": spl_arr,
        "q_cfm": q_cfm_arr,
        "max_slew": max_slew,
        "t_amb_c": t_amb_c,
    }


# ---------- Minimalist high-DPI Pillow chart engine (2x supersampled) ----------
def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for path in candidates:
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _dashed_line(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], fill, width: int = 3, dash: int = 12, gap: int = 8):
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        dist = math.hypot(x1 - x0, y1 - y0)
        if dist < 1e-6:
            continue
        pos = 0.0
        while pos < dist:
            end = min(pos + dash, dist)
            xa = x0 + (x1 - x0) * (pos / dist)
            ya = y0 + (y1 - y0) * (pos / dist)
            xb = x0 + (x1 - x0) * (end / dist)
            yb = y0 + (y1 - y0) * (end / dist)
            draw.line([(xa, ya), (xb, yb)], fill=fill, width=width)
            pos += dash + gap


def _draw_axes(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    xmin: float, xmax: float, ymin: float, ymax: float,
    xticks: list[float], yticks: list[float],
    xlabel: str, ylabel: str, title: str,
    xfmt: str = "{:.0f}", yfmt: str = "{:.0f}",
    right_axis: dict | None = None,
):
    x0, y0, x1, y1 = box
    f_title = _load_font(28, bold=True)
    f_label = _load_font(22, bold=True)
    f_tick = _load_font(19)

    draw.rectangle([x0, y0, x1, y1], fill=(252, 253, 255), outline=(70, 80, 95), width=2)
    for xt in xticks:
        px = x0 + (xt - xmin) / (xmax - xmin) * (x1 - x0)
        draw.line([(px, y0), (px, y1)], fill=(224, 229, 236), width=2)
        draw.line([(px, y1), (px, y1 + 8)], fill=(70, 80, 95), width=2)
        txt = xfmt.format(xt)
        bb = draw.textbbox((0, 0), txt, font=f_tick)
        draw.text((px - (bb[2] - bb[0]) / 2, y1 + 12), txt, fill=(40, 48, 58), font=f_tick)
    for yt in yticks:
        py = y1 - (yt - ymin) / (ymax - ymin) * (y1 - y0)
        draw.line([(x0, py), (x1, py)], fill=(224, 229, 236), width=2)
        draw.line([(x0 - 8, py), (x0, py)], fill=(70, 80, 95), width=2)
        txt = yfmt.format(yt)
        bb = draw.textbbox((0, 0), txt, font=f_tick)
        draw.text((x0 - 14 - (bb[2] - bb[0]), py - (bb[3] - bb[1]) / 2 - 2), txt, fill=(40, 48, 58), font=f_tick)

    if right_axis:
        rmin, rmax = right_axis["min"], right_axis["max"]
        rc = right_axis.get("color", (190, 60, 40))
        for rt in right_axis["ticks"]:
            py = y1 - (rt - rmin) / (rmax - rmin) * (y1 - y0)
            draw.line([(x1, py), (x1 + 8, py)], fill=rc, width=2)
            txt = right_axis.get("fmt", "{:.0f}").format(rt)
            bb = draw.textbbox((0, 0), txt, font=f_tick)
            draw.text((x1 + 13, py - (bb[3] - bb[1]) / 2 - 2), txt, fill=rc, font=f_tick)
        rtitle = Image.new("RGBA", (600, 40), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rtitle)
        rb = rd.textbbox((0, 0), right_axis["label"], font=f_label)
        rd.text((300 - (rb[2] - rb[0]) / 2, 4), right_axis["label"], fill=rc, font=f_label)
        rrot = rtitle.rotate(-90, expand=True)
        draw._image.paste(rrot, (x1 + 66, int((y0 + y1) / 2 - rrot.height / 2)), rrot)

    # Labels & title
    tb = draw.textbbox((0, 0), title, font=f_title)
    draw.text(((x0 + x1) / 2 - (tb[2] - tb[0]) / 2, y0 - 46), title, fill=(22, 30, 42), font=f_title)
    xb = draw.textbbox((0, 0), xlabel, font=f_label)
    draw.text(((x0 + x1) / 2 - (xb[2] - xb[0]) / 2, y1 + 48), xlabel, fill=(30, 38, 50), font=f_label)

    # Rotated Y label
    yimg = Image.new("RGBA", (600, 40), (0, 0, 0, 0))
    yd = ImageDraw.Draw(yimg)
    yb = yd.textbbox((0, 0), ylabel, font=f_label)
    yd.text((300 - (yb[2] - yb[0]) / 2, 4), ylabel, fill=(30, 38, 50), font=f_label)
    yrot = yimg.rotate(90, expand=True)
    draw._image.paste(yrot, (x0 - 118, int((y0 + y1) / 2 - yrot.height / 2)), yrot)


def _map_xy(box, x, y, xmin, xmax, ymin, ymax):
    x0, y0, x1, y1 = box
    px = x0 + (x - xmin) / (xmax - xmin) * (x1 - x0)
    py = y1 - (y - ymin) / (ymax - ymin) * (y1 - y0)
    return (px, py)


def _save_supersampled(img: Image.Image, path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = img.resize((img.width // 2, img.height // 2), Image.Resampling.LANCZOS)
    out.save(path, "PNG")


def plot_pq_and_acoustics(out_path: pathlib.Path) -> None:
    w, h = 2800, 1280
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    f_leg = _load_font(18)

    # Left panel: Fan PQ vs Heatsink Impedance
    box_l = (160, 130, 1300, 1090)
    _draw_axes(
        draw, box_l, 0, 50, 0, 75,
        [0, 10, 20, 30, 40, 50], [0, 15, 30, 45, 60, 75],
        "Total Card Airflow Q_tot [CFM]  (88% fin core / 12% bypass)",
        "Static Pressure dP [mmH2O]",
        f"Fan PQ Curves vs {N_FIN}-Fin Cu VC Core (80x176x{H_FIN_MM:.1f} mm)",
    )
    # Heatsink impedance curve
    qs = np.linspace(3.0, 44.0, 80)
    dps_hs = [hs_eval(q * BYPASS_CORE_FRAC, 35.0, P_HS_WC)["dp_mmh2o"] + exit_loss_mmh2o(q) for q in qs]
    pts_hs = [_map_xy(box_l, q, min(dp, 75.0), 0, 50, 0, 75) for q, dp in zip(qs, dps_hs) if dp <= 75.0]
    draw.line(pts_hs, fill=(25, 25, 30), width=6)

    # 100% PQ curves for all 6 fans + 30/50/70% for Mode B1
    for fan in FANS:
        qf = np.linspace(0.0, fan["q_max_cfm"], 80)
        pf = [fan_dp_mmh2o(fan, q, 1.0) for q in qf]
        pts = [_map_xy(box_l, q, min(p, 75.0), 0, 50, 0, 75) for q, p in zip(qf, pf)]
        draw.line(pts, fill=fan["color"], width=5)
        op = solve_operating_point(fan, 1.0, 45.0, P_HS_WC)
        ox, oy = _map_xy(box_l, op["q_tot_cfm"], op["dp_mmh2o"], 0, 50, 0, 75)
        draw.ellipse([ox - 9, oy - 9, ox + 9, oy + 9], fill=fan["color"], outline=(255, 255, 255), width=2)

    b1 = FAN_BY_ID["sanace_40_9ga_x2"]
    for d in (0.30, 0.50, 0.70):
        qf = np.linspace(0.0, b1["q_max_cfm"] * d, 40)
        pf = [fan_dp_mmh2o(b1, q, d) for q in qf]
        pts = [_map_xy(box_l, q, p, 0, 50, 0, 75) for q, p in zip(qf, pf)]
        _dashed_line(draw, pts, fill=(75, 165, 220), width=3)
        if pts:
            lx, ly = pts[4]
            draw.text((lx + 4, ly - 22), f"B1 {int(d*100)}%", fill=(20, 105, 165), font=_load_font(16, bold=True))

    # Legend left (top-right inside plot)
    lx0, ly0 = 730, 152
    draw.rectangle([lx0, ly0, 1285, ly0 + 236], fill=(255, 255, 255), outline=(170, 180, 195), width=2)
    draw.line([(lx0 + 16, ly0 + 24), (lx0 + 58, ly0 + 24)], fill=(25, 25, 30), width=6)
    draw.text((lx0 + 70, ly0 + 12), f"{N_FIN}-fin Cu VC core impedance", fill=(20, 25, 35), font=f_leg)
    for idx, fan in enumerate(FANS):
        yy = ly0 + 54 + idx * 29
        draw.line([(lx0 + 16, yy), (lx0 + 58, yy)], fill=fan["color"], width=5)
        draw.text((lx0 + 70, yy - 11), fan["short"], fill=(30, 35, 45), font=f_leg)

    # Right panel: SPL & T_TTP vs PWM Duty for Mode B1 & B2
    box_r = (1500, 130, 2610, 1090)
    _draw_axes(
        draw, box_r, 20, 100, 45, 95,
        [20, 30, 40, 50, 60, 70, 80, 90, 100], [45, 55, 65, 75, 85, 95],
        "PWM Duty Cycle [%]",
        "A256S T_TTP [C]  (T_amb = 35 C)",
        "Acoustic SPL & T_TTP vs Quiet 25 kHz PWM Duty",
        right_axis={"min": 20, "max": 65, "ticks": [20, 30, 40, 50, 60], "label": "Sound Pressure Level [dBA @ 1 m]", "color": (190, 55, 40)},
    )
    # 80 C thermal limit
    p80a = _map_xy(box_r, 20, 80, 20, 100, 45, 95)
    p80b = _map_xy(box_r, 100, 80, 20, 100, 45, 95)
    _dashed_line(draw, [p80a, p80b], fill=(200, 40, 40), width=4)
    draw.text((box_r[0] + 18, p80a[1] - 28), "80 C A256S T_TTP limit", fill=(185, 30, 30), font=_load_font(18, bold=True))

    duties = np.linspace(0.24, 1.00, 30)
    b2 = FAN_BY_ID["sanace_b97_s01"]
    curves = [
        (b1, 215.0, (20, 125, 185), False, "B1 T_TTP (215 W)"),
        (b1, 120.0, (70, 175, 225), False, "B1 T_TTP (120 W)"),
        (b2, 215.0, (20, 150, 85), False, "B2 T_TTP (215 W)"),
    ]
    for fan, pw, col, _, _ in curves:
        pts = []
        for d in duties:
            tt = min(95.0, solve_operating_point(fan, float(d), 35.0, pw)["t_ttp_c"])
            pts.append(_map_xy(box_r, d * 100.0, tt, 20, 100, 45, 95))
        draw.line(pts, fill=col, width=5)

    # SPL dashed curves mapped onto right axis [20..65]
    pts_spl_b1 = [_map_xy(box_r, d * 100.0, fan_spl_dba(b1, float(d)), 20, 100, 20, 65) for d in duties]
    pts_spl_b2 = [_map_xy(box_r, d * 100.0, fan_spl_dba(b2, float(d)), 20, 100, 20, 65) for d in duties]
    _dashed_line(draw, pts_spl_b1, fill=(195, 55, 40), width=5)
    _dashed_line(draw, pts_spl_b2, fill=(230, 130, 40), width=4)

    # Legend right
    rx0, ry0 = 2110, 152
    draw.rectangle([rx0, ry0, 2595, ry0 + 184], fill=(255, 255, 255), outline=(170, 180, 195), width=2)
    items_r = [
        ((20, 125, 185), False, "B1 T_TTP @ 215 W, 35 C"),
        ((70, 175, 225), False, "B1 T_TTP @ 120 W, 35 C"),
        ((20, 150, 85), False, "B2 T_TTP @ 215 W, 35 C"),
        ((195, 55, 40), True, "B1 SPL [dBA] (right axis)"),
        ((230, 130, 40), True, "B2 SPL [dBA] (right axis)"),
    ]
    for idx, (col, dashed, txt) in enumerate(items_r):
        yy = ry0 + 28 + idx * 32
        if dashed:
            _dashed_line(draw, [(rx0 + 16, yy), (rx0 + 62, yy)], fill=col, width=5, dash=10, gap=6)
        else:
            draw.line([(rx0 + 16, yy), (rx0 + 62, yy)], fill=col, width=5)
        draw.text((rx0 + 74, yy - 11), txt, fill=(30, 35, 45), font=f_leg)

    draw.text((160, 1190), "Note: [MODEL] PQ exponent p=1.65; acoustic scaling SPL(d)=SPL_max+50*log10(d). Verified Mode B1/B2 datasheets (Sanyo Denki 25 kHz PWM). Ambient 35 C.",
              fill=(85, 95, 110), font=_load_font(17))
    _save_supersampled(img, out_path)


def plot_axial_profile_1d(res_vc: dict, res_cu: dict, out_path: pathlib.Path) -> None:
    w, h = 2400, 1260
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    box = (170, 140, 2190, 1060)

    # Shaded hardware zones behind axes
    draw.rectangle([box[0], box[1], box[2], box[3]], fill=(252, 253, 255))
    zones = [
        (312.0, 235.0, (240, 244, 250), "Rear / M.2\n(312..235 mm)"),
        (229.0, 151.0, (232, 246, 238), "M1 / M3 Upstream\n107.5 W"),
        (143.0, 65.0, (255, 241, 228), "M0 / M2 Downstream\n107.5 W"),
        (59.0, 0.0, (243, 236, 249), "Exhaust Plenum\nU_SW + SFP+"),
    ]
    for xa, xb, col, lbl in zones:
        pxa = box[0] + (312.0 - xa) / 312.0 * (box[2] - box[0])
        pxb = box[0] + (312.0 - xb) / 312.0 * (box[2] - box[0])
        draw.rectangle([pxa, box[1], pxb, box[3]], fill=col)
        draw.text(((pxa + pxb) / 2 - 75, box[1] + 18), lbl, fill=(75, 85, 98), font=_load_font(17, bold=True))

    _draw_axes(
        draw, box, 0, 312, 35, 95,
        [0, 77, 161, 253, 312], [35, 45, 55, 65, 75, 85, 95],
        "Streamwise Distance From Tail Inlet  s = 312 - X  [mm]  (0 = Tail, 312 = Bracket)",
        "Temperature [C]",
        "1D Axial 50-CV Profile @ 45 C Inlet, 215 W WC, 22.0 CFM Core (25 CFM total)",
        xfmt="{:.0f}",
        right_axis={"min": 0, "max": 30, "ticks": [0, 6, 12, 18, 24, 30], "label": "Cumulative dP [mmH2O]", "color": (125, 55, 165)},
    )
    # Re-paint zone labels lightly so grid sits behind curves nicely
    for xa, xb, _, lbl in zones:
        pxa = box[0] + (312.0 - xa) / 312.0 * (box[2] - box[0])
        pxb = box[0] + (312.0 - xb) / 312.0 * (box[2] - box[0])
        draw.text(((pxa + pxb) / 2 - 75, box[1] + 18), lbl, fill=(65, 75, 90), font=_load_font(17, bold=True))

    def s_to_px(x_mm, y, ymin, ymax):
        return _map_xy(box, 312.0 - x_mm, y, 0, 312, ymin, ymax)

    # 80 C limit
    _dashed_line(draw, [s_to_px(312.0, 80.0, 35, 95), s_to_px(0.0, 80.0, 35, 95)], fill=(200, 40, 40), width=4)

    x = res_vc["x_mid_mm"]
    # T_air (core + exhaust)
    pts_air = [s_to_px(xi, ti, 35, 95) for xi, ti in zip(x, res_vc["t_air_c"])]
    draw.line(pts_air, fill=(25, 125, 195), width=6)

    # T_VC (vapor chamber)
    pts_vc = [s_to_px(xi, ti, 35, 95) for xi, ti in zip(x, res_vc["t_vc_c"]) if not np.isnan(ti)]
    draw.line(pts_vc, fill=(210, 95, 25), width=6)

    # T_VC (solid C1100 copper reference k=385 W/mK)
    pts_cu = [s_to_px(xi, ti, 35, 95) for xi, ti in zip(x, res_cu["t_vc_c"]) if not np.isnan(ti)]
    _dashed_line(draw, pts_cu, fill=(140, 75, 45), width=4)

    # Cumulative static pressure (right axis 0..30 mmH2O)
    pts_p = [s_to_px(xi, pi, 0, 30) for xi, pi in zip(x, res_vc["p_cum_mmh2o"])]
    _dashed_line(draw, pts_p, fill=(125, 55, 165), width=5)

    # T_TTP markers for M1/M3 and M0/M2
    for x_c, t_ttp, tag in [(190.0, res_vc["t_ttp_m13_c"], f"M1/M3 T_TTP={res_vc['t_ttp_m13_c']:.1f} C"),
                            (104.0, res_vc["t_ttp_m02_c"], f"M0/M2 T_TTP={res_vc['t_ttp_m02_c']:.1f} C")]:
        px, py = s_to_px(x_c, t_ttp, 35, 95)
        draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(190, 40, 40), outline=(255, 255, 255), width=2)
        draw.text((px - 88, py - 34), tag, fill=(145, 20, 20), font=_load_font(18, bold=True))

    # Legend positioned cleanly in lower-right below exhaust/pressure curves
    lx0, ly0 = 1440, 825
    draw.rectangle([lx0, ly0, 2170, 1035], fill=(255, 255, 255), outline=(170, 180, 195), width=2)
    f_leg = _load_font(18)
    leg_items = [
        ((25, 125, 195), False, "Air bulk temperature T_air(x) [core -> mix -> exhaust]"),
        ((210, 95, 25), False, f"Sintered-wick Cu VC plate T_VC(x) (dT_SOM = {res_vc['dt_som_c']:.2f} C)"),
        ((140, 75, 45), True, f"Solid C1100 Cu plate ref. (dT_SOM = {res_cu['dt_som_c']:.2f} C)"),
        ((190, 40, 40), False, "A256S T_TTP (+2.5 C TIM/flatness over T_VC)"),
        ((125, 55, 165), True, f"Cumulative dP(x) -> {res_vc['dp_total_mmh2o']:.2f} mmH2O (right axis)"),
    ]
    for idx, (col, dashed, txt) in enumerate(leg_items):
        yy = ly0 + 28 + idx * 37
        if dashed:
            _dashed_line(draw, [(lx0 + 16, yy), (rx := lx0 + 62, yy)], fill=col, width=5, dash=10, gap=6)
        else:
            draw.line([(lx0 + 16, yy), (lx0 + 62, yy)], fill=col, width=6)
        draw.text((lx0 + 74, yy - 11), txt, fill=(30, 35, 45), font=f_leg)

    draw.text((170, 1170),
              f"Energy conservation residual: core = {res_vc['res_core']*100:.4f}%, total card ({res_vc['q_total_in_w']:.1f} W) = {res_vc['res_total']*100:.4f}%. "
              f"T_exhaust = {res_vc['t_exhaust_c']:.1f} C.",
              fill=(85, 95, 110), font=_load_font(18))
    _save_supersampled(img, out_path)


def plot_transient_900s(sim30: dict, sim35: dict, out_path: pathlib.Path) -> None:
    w, h = 2400, 1620
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    f_leg = _load_font(18)

    t = sim30["t"]
    # Panel 1: Workload Power
    b1 = (170, 100, 2190, 410)
    _draw_axes(draw, b1, 0, 900, 0, 260, [0, 120, 240, 360, 480, 600, 660, 780, 900], [0, 65, 130, 195, 260],
               "", "Power [W]", "900 s AI Workload & Closed-Loop Quiet 25 kHz PWM Transient (Mode B1: 2x San Ace 40 9GA0412P3J01)")
    pts_p = [_map_xy(b1, ti, pi, 0, 900, 0, 260) for ti, pi in zip(t, sim30["p_load"])]
    draw.line(pts_p, fill=(45, 55, 72), width=6)
    for txt, xc, yc in [("Idle\n45 W", 60, 130), ("LLM Decode\n120 W", 240, 215), ("Full AI WC\n215 W", 480, 125), ("Burst\n233 W", 630, 125), ("Cooldown\n45 W", 780, 130)]:
        px, py = _map_xy(b1, xc, yc, 0, 900, 0, 260)
        draw.text((px - 42, py - 14), txt, fill=(65, 76, 92), font=_load_font(17, bold=True))

    # Panel 2: Temperatures
    b2 = (170, 520, 2190, 970)
    _draw_axes(draw, b2, 0, 900, 30, 90, [0, 120, 240, 360, 480, 600, 660, 780, 900], [30, 45, 60, 75, 90],
               "", "Temp [C]", "Component & Exhaust Temperatures (T_amb = 30 C nom / 35 C WC)")
    _dashed_line(draw, [_map_xy(b2, 0, 80, 0, 900, 30, 90), _map_xy(b2, 900, 80, 0, 900, 30, 90)], fill=(200, 40, 40), width=4)
    draw.text((b2[0] + 18, _map_xy(b2, 0, 80, 0, 900, 30, 90)[1] - 28), "80 C A256S T_TTP limit", fill=(185, 30, 30), font=_load_font(17, bold=True))

    draw.line([_map_xy(b2, ti, y, 0, 900, 30, 90) for ti, y in zip(t, sim35["t_die"])], fill=(210, 60, 35), width=6)
    draw.line([_map_xy(b2, ti, y, 0, 900, 30, 90) for ti, y in zip(t, sim30["t_die"])], fill=(20, 125, 185), width=6)
    draw.line([_map_xy(b2, ti, y, 0, 900, 30, 90) for ti, y in zip(t, sim30["t_vc"])], fill=(225, 145, 35), width=4)
    draw.line([_map_xy(b2, ti, y, 0, 900, 30, 90) for ti, y in zip(t, sim30["t_ex"])], fill=(50, 155, 90), width=4)

    lx0, ly0 = 1690, 540
    draw.rectangle([lx0, ly0, 2170, ly0 + 144], fill=(255, 255, 255), outline=(170, 180, 195), width=2)
    for idx, (col, txt) in enumerate([
        ((210, 60, 35), "T_TTP @ 35 C ambient (WC)"),
        ((20, 125, 185), "T_TTP @ 30 C ambient (typ)"),
        ((225, 145, 35), "T_VC copper plate (30 C)"),
        ((50, 155, 90), "T_air core exhaust (30 C)"),
    ]):
        yy = ly0 + 24 + idx * 30
        draw.line([(lx0 + 14, yy), (lx0 + 54, yy)], fill=col, width=5)
        draw.text((lx0 + 66, yy - 10), txt, fill=(30, 35, 45), font=f_leg)

    # Panel 3: Quiet PWM Duty & Acoustic SPL
    b3 = (170, 1080, 2190, 1470)
    _draw_axes(
        draw, b3, 0, 900, 20, 100,
        [0, 120, 240, 360, 480, 600, 660, 780, 900], [20, 40, 60, 80, 100],
        "Time [s]", "PWM Duty [%]", "Quiet STM32G030C8T6 PWM Curve (3 C hysteresis, +6%/-2.5%/s slew) & SPL",
        right_axis={"min": 20, "max": 60, "ticks": [20, 30, 40, 50, 60], "label": "Noise [dBA @ 1 m]", "color": (165, 55, 155)},
    )
    draw.line([_map_xy(b3, ti, d * 100.0, 0, 900, 20, 100) for ti, d in zip(t, sim35["duty"])], fill=(210, 60, 35), width=5)
    draw.line([_map_xy(b3, ti, d * 100.0, 0, 900, 20, 100) for ti, d in zip(t, sim30["duty"])], fill=(20, 125, 185), width=5)
    _dashed_line(draw, [_map_xy(b3, ti, s, 0, 900, 20, 60) for ti, s in zip(t, sim30["spl"])], fill=(165, 55, 155), width=5)

    lx1, ly1 = 1670, 1098
    draw.rectangle([lx1, ly1, 2170, ly1 + 112], fill=(255, 255, 255), outline=(170, 180, 195), width=2)
    for idx, (col, dashed, txt) in enumerate([
        ((210, 60, 35), False, "PWM duty @ 35 C ambient"),
        ((20, 125, 185), False, "PWM duty @ 30 C ambient"),
        ((165, 55, 155), True, "SPL [dBA] @ 30 C (right axis)"),
    ]):
        yy = ly1 + 24 + idx * 31
        if dashed:
            _dashed_line(draw, [(lx1 + 14, yy), (lx1 + 54, yy)], fill=col, width=5, dash=10, gap=6)
        else:
            draw.line([(lx1 + 14, yy), (lx1 + 54, yy)], fill=col, width=5)
        draw.text((lx1 + 66, yy - 10), txt, fill=(30, 35, 45), font=f_leg)

    draw.text((170, 1555),
              f"30 C transient peaks: T_TTP={sim30['t_die'].max():.1f} C, PWM={sim30['duty'].max()*100:.1f}%, SPL={sim30['spl'].max():.1f} dBA | "
              f"35 C WC peaks: T_TTP={sim35['t_die'].max():.1f} C, PWM={sim35['duty'].max()*100:.1f}%, SPL={sim35['spl'].max():.1f} dBA.",
              fill=(85, 95, 110), font=_load_font(18))
    _save_supersampled(img, out_path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plots-dir", type=pathlib.Path, default=DEFAULT_PLOTS_DIR)
    ap.add_argument("--no-plots", action="store_true")
    args = ap.parse_args()

    print(f"1. Coupled Fan PQ vs {N_FIN}-Fin {T_FIN_MM:.2f} mm x {H_FIN_MM:.2f} mm Cu VC Heatsink "
          f"(45 C ambient, 215 W WC, 100% PWM, pk={POCKET_FRAC_W:.2f}, duct={DUCT_LOSS_MULT:.2f}x)")
    print("  Fan Option                                  | Q_tot(CFM) | dP(mmH2O) | R_th,sa | T_TTP(45C) | SPL(dBA) | Status")
    fan_results = {}
    for fan in FANS:
        op = solve_operating_point(fan, 1.0, 45.0, P_HS_WC)
        fan_results[fan["id"]] = op
        status = "PASS" if op["t_ttp_c"] <= 80.0 else "FAIL"
        print(
            f"  {fan['label']:43s} | {op['q_tot_cfm']:10.1f} | {op['dp_mmh2o']:9.2f} |"
            f" {op['r_sa']:7.4f} | {op['t_ttp_c']:9.1f}C | {op['spl_dba']:8.1f} | {status}"
        )
    check("Noctua NF-A4x20 pair stalls/overheats (> 150 C)", fan_results["noctua_4020_x2"]["t_ttp_c"] > 150.0)
    check("Arctic S4028-6K pair overheats (> 110 C)", fan_results["arctic_s4028_6k_x2"]["t_ttp_c"] > 110.0)
    check("Arctic S4028-15K pair fails 45 C / 215 W (> 80 C)", fan_results["arctic_s4028_15k_x2"]["t_ttp_c"] > 80.0)
    check("Mode B1 2x 9GA0412P3J01 passes 45 C / 215 W (<= 80 C)", fan_results["sanace_40_9ga_x2"]["t_ttp_c"] <= 80.0)
    check("Mode B1-A8 2x 9GA0312P3J001 passes 45 C / 215 W (<= 80 C)", fan_results["sanace_38_9ga_x2"]["t_ttp_c"] <= 80.0)
    check("Mode B2 1x 9BMB12P2S01 passes 45 C / 215 W (<= 80 C)", fan_results["sanace_b97_s01"]["t_ttp_c"] <= 80.0)

    print("\n2. Quiet PWM Operating Matrix (Rev. 1.7 D-35 Mode B1: 2x San Ace 40 9GA0412P3J01, T_TTP <= 80 C)")
    b1 = FAN_BY_ID["sanace_40_9ga_x2"]
    b1_a8 = FAN_BY_ID["sanace_38_9ga_x2"]
    b2 = FAN_BY_ID["sanace_b97_s01"]
    scenarios = [
        ("Idle",          45.0,  25.0, 0.26),
        ("LLM Decode", 120.0, 30.0, 0.41),
        ("Full AI (30C)", 200.0, 30.0, 0.60),
        ("WC Sust (35C)", 215.0, 35.0, 0.72),
        ("Hot Amb (45C)", 215.0, 45.0, 1.00),
        ("Emergency",     233.0, 42.0, 1.00),
    ]
    print("  Scenario       | Load(W) | T_amb | PWM  | Q_tot(CFM) | dP(mmH2O) | Re_Dh | T_TTP(C) | SPL(dBA) | P_fan(W)")
    scen_map = {}
    for name, pw, tamb, d in scenarios:
        op = solve_operating_point(b1, d, tamb, pw)
        scen_map[name] = op
        print(
            f"  {name:14s} | {pw:7.1f} | {tamb:4.1f}C | {int(d*100):3d}% | {op['q_tot_cfm']:10.1f} |"
            f" {op['dp_mmh2o']:9.2f} | {op['re_dh']:5.0f} | {op['t_ttp_c']:8.1f} | {op['spl_dba']:8.1f} | {op['p_fan_w']:8.2f}"
        )
    check("Quiet Idle <= 30 dBA & T_TTP <= 55 C", scen_map["Idle"]["spl_dba"] <= 30.0 and scen_map["Idle"]["t_ttp_c"] <= 55.0)
    check("Quiet LLM Decode <= 38 dBA & T_TTP <= 72.5 C", scen_map["LLM Decode"]["spl_dba"] <= 38.0 and scen_map["LLM Decode"]["t_ttp_c"] <= 72.5)
    check("Quiet Full AI (200 W, 30 C) <= 46 dBA & T_TTP <= 77 C", scen_map["Full AI (30C)"]["spl_dba"] <= 46.0 and scen_map["Full AI (30C)"]["t_ttp_c"] <= 77.0)
    check("WC Sustained (215 W, 35 C) <= 50 dBA & T_TTP <= 78.5 C", scen_map["WC Sust (35C)"]["spl_dba"] <= 50.0 and scen_map["WC Sust (35C)"]["t_ttp_c"] <= 78.5)
    check("Hot Ambient (215 W, 45 C @ 100% PWM) <= 80.0 C", scen_map["Hot Amb (45C)"]["t_ttp_c"] <= 80.0)
    check("Emergency (233 W, 42 C @ 100% PWM) <= 80.0 C", scen_map["Emergency"]["t_ttp_c"] <= 80.0)

    print("\n  Mode B1 vs Mode B1-A8 vs Mode B2 Acoustic & Envelope Comparison (matched iso-T targets):")
    def min_duty_for_t(fan: dict, tamb: float, pw: float, target_t: float) -> dict:
        lo, hi = 0.20, 1.00
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if solve_operating_point(fan, mid, tamb, pw)["t_ttp_c"] <= target_t:
                hi = mid
            else:
                lo = mid
        return solve_operating_point(fan, hi, tamb, pw)

    print("  Active Kit (Z / A8 gap / Max RPM)              | Decode 65C   | 215W/35C 75C  | 215W/45C 77C  | 233W/45C 100%")
    for lbl, fobj in [
        ("B1    2x 9GA0412P3J01  (40mm / 0.64mm / 18k)", b1),
        ("B1-A8 2x 9GA0312P3J001 (38mm / 2.64mm / 23.5k)", b1_a8),
        ("B2    1x 9BMB12P2S01   (33mm / 7.64mm / 5.25k)", b2),
    ]:
        rd = min_duty_for_t(fobj, 30.0, 120.0, 65.0)
        r35 = min_duty_for_t(fobj, 35.0, 215.0, 75.0)
        r45 = min_duty_for_t(fobj, 45.0, 215.0, 77.0)
        rem = solve_operating_point(fobj, 1.00, 45.0, 233.0)
        print(
            f"  {lbl:46s} | {rd['spl_dba']:4.1f}dBA({rd['duty']*100:2.0f}%) |"
            f" {r35['spl_dba']:4.1f}dBA({r35['duty']*100:2.0f}%)  |"
            f" {r45['spl_dba']:4.1f}dBA({r45['duty']*100:2.0f}%)  |"
            f" {rem['t_ttp_c']:5.2f}C ({rem['spl_dba']:4.1f}dBA)"
        )

    print(f"\n3. 1D Axial Streamwise 50-CV Thermodynamic-Fluid Solver (X = 312 -> 0 mm, {AXIAL_TOTAL_CFM:.0f} CFM total / {AXIAL_TOTAL_CFM*BYPASS_CORE_FRAC:.0f} CFM core)")
    res_vc = solve_1d_axial(AXIAL_TOTAL_CFM, 45.0, P_HS_WC, k_eff_vc=9000.0)
    res_cu = solve_1d_axial(AXIAL_TOTAL_CFM, 45.0, P_HS_WC, k_eff_vc=385.0)
    print(f"  Sintered Cu VC (k_eff=9000): M1/M3 T_VC={res_vc['t_vc_m13_c']:.1f} C / T_TTP={res_vc['t_ttp_m13_c']:.1f} C | "
          f"M0/M2 T_VC={res_vc['t_vc_m02_c']:.1f} C / T_TTP={res_vc['t_ttp_m02_c']:.1f} C | dT_SOM={res_vc['dt_som_c']:.2f} C")
    print(f"  Solid C1100 Cu (k=385 ref):  M1/M3 T_VC={res_cu['t_vc_m13_c']:.1f} C | M0/M2 T_VC={res_cu['t_vc_m02_c']:.1f} C | dT_SOM={res_cu['dt_som_c']:.2f} C")
    print(f"  Core air out={res_vc['t_core_out_c']:.1f} C | Mix={res_vc['t_mix_c']:.1f} C | Exhaust (post U_SW+SFP+)={res_vc['t_exhaust_c']:.1f} C | dP={res_vc['dp_total_mmh2o']:.2f} mmH2O")
    print(f"  Energy residuals: core={res_vc['res_core']*100:.5f}% | total card ({res_vc['q_total_in_w']:.1f} W)={res_vc['res_total']*100:.5f}%")
    check("1D core energy balance residual < 0.1%", res_vc["res_core"] < 1e-3)
    check("1D total card energy balance residual < 0.1%", res_vc["res_total"] < 1e-3)
    check("VC keeps upstream/downstream dT_SOM <= 4.0 C (beats solid Cu)", res_vc["dt_som_c"] <= 4.0 and res_vc["dt_som_c"] < res_cu["dt_som_c"])
    check("Downstream M0/M2 T_TTP @ 45 C, 215 W <= 80.0 C", res_vc["t_ttp_m02_c"] <= 80.0, f"{res_vc['t_ttp_m02_c']:.1f} C")

    print("\n4. Retuned Closed-Loop STM32G030C8T6 Quiet PWM Controller & 900 s Transient Simulation")
    sim30 = simulate_transient_900s(b1, t_amb_c=30.0)
    sim35 = simulate_transient_900s(b1, t_amb_c=35.0)
    sim45 = simulate_transient_900s(b1, t_amb_c=45.0)
    idx_dec = slice(260, 355)
    idx_ai = slice(500, 595)
    for lbl, sim in [("30 C nom", sim30), ("35 C WC ", sim35), ("45 C hot", sim45)]:
        print(
            f"  {lbl}: decode T_TTP={sim['t_die'][idx_dec].mean():.1f} C / SPL={sim['spl'][idx_dec].mean():.1f} dBA | "
            f"215 W T_TTP={sim['t_die'][idx_ai].mean():.1f} C / PWM={sim['duty'][idx_ai].mean()*100:.0f}% / SPL={sim['spl'][idx_ai].mean():.1f} dBA | "
            f"peak T_TTP={sim['t_die'].max():.1f} C | max slew={sim['max_slew']*100:.2f}%/s"
        )
    check("30 C transient peak T_TTP <= 75.0 C", sim30["t_die"].max() <= 75.0, f"{sim30['t_die'].max():.1f} C")
    check("35 C WC transient peak T_TTP <= 76.0 C", sim35["t_die"].max() <= 76.0, f"{sim35['t_die'].max():.1f} C")
    check("45 C hot transient peak T_TTP <= 80.0 C", sim45["t_die"].max() <= 80.0, f"{sim45['t_die'].max():.1f} C")
    check("45 C sustained 215 W keeps >= 9% PWM reserve (duty <= 91%)",
          sim45["duty"][idx_ai].mean() <= 0.91, f"{sim45['duty'][idx_ai].mean()*100:.1f}%")
    check("PWM slew <= 6.0%/s (no acoustic hunting)",
          sim30["max_slew"] <= 0.0601 and sim35["max_slew"] <= 0.0601 and sim45["max_slew"] <= 0.0601)
    check("30 C LLM decode SPL <= 38.0 dBA", sim30["spl"][idx_dec].mean() <= 38.0)
    check("30 C sustained 215 W SPL <= 47.0 dBA", sim30["spl"][idx_ai].mean() <= 47.0)
    check("35 C sustained 215 W SPL <= 49.5 dBA", sim35["spl"][idx_ai].mean() <= 49.5)

    if not args.no_plots:
        args.plots_dir.mkdir(parents=True, exist_ok=True)
        p1 = args.plots_dir / "pq_and_acoustics.png"
        p2 = args.plots_dir / "axial_profile_1d.png"
        p3 = args.plots_dir / "pwm_transient_900s.png"
        plot_pq_and_acoustics(p1)
        plot_axial_profile_1d(res_vc, res_cu, p2)
        plot_transient_900s(sim30, sim35, p3)
        print(f"\n5. Diagnostic plots saved in {args.plots_dir}")
        for p in (p1, p2, p3):
            print(f"  {p.name}: {p.stat().st_size} bytes")

    print("\nModel regressions passed. THM-1 remains open for measured flow and thermal validation.")


if __name__ == "__main__":
    main()
