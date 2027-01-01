#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Fans, working points and changing load of TorusCore-A4 Rev. 1.8 [MODEL][TO-VERIFY] (THM-1 open: nothing is measured yet).

  1. Seven pairs of fans against the air resistance of the card. A fan works where both curves meet.
  2. The operating conditions of the tables and charts (SCENES), with the two fan kits of the card.
  3. Fifteen minutes of changing load with a fan controller.
  4. What the fans do with the fan curves of the firmware as it is today (F-34). The curves are read from its source.

Heatsink: channel formula and heat table of thermal_a4.py. The heat table is the result of the 3D calculation in heatsink_a4.py.
"""
import math
import pathlib
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thermal_a4 import BYPASS_CORE_FRAC_DEFAULT as BYPASS_CORE_FRAC  # noqa: E402
from thermal_a4 import air_props, check, chip_and_pad, duct_loss_mmh2o, eval_heatsink_ntu, exit_loss_mmh2o  # noqa: E402

C_PLATE_JK = 250.0  # [MODEL] 0.46 kg of copper and 0.08 kg of aluminium, from the weights of heatsink_a4.py
C_CHIP_JK = 16.0    # [MODEL] four bare chips with their copper blocks and the pipe walls below them
C_BOARDS_JK, R_BOARDS, R_BOARDS_AIR = 478.0, 0.14, 1.60  # [MODEL] modules, boards, backplates: J/K, K/W to the heatsink and to the air

# Data sheet values at full speed and 12 V. Two fans side by side: twice the air, same pressure, 3 dB more noise.
# [MODEL] Shape of the curve: exponent 1.65. Noise at other speeds: + 50 log10(speed).
FANS = [
    {
        "id": "noctua_4020_x2",
        "label": "2x Noctua NF-A4x20 (40x20)",
        "q_max_cfm": 11.06,
        "dp_max_mmh2o": 2.26,
        "spl_max_dba": 17.9,
        "p_max_w": 1.20,
        "rpm_max": 5000,
        "p_exp": 1.65,
    },
    {
        "id": "arctic_s4028_6k_x2",
        "label": "2x Arctic S4028-6K (40x28)",
        "q_max_cfm": 14.20,
        "dp_max_mmh2o": 4.20,
        "spl_max_dba": 28.0,  # [MODEL][TO-VERIFY] dual-fan est.
        "p_max_w": 2.40,
        "rpm_max": 6000,
        "p_exp": 1.65,
    },
    {
        "id": "arctic_s4028_15k_x2",
        "label": "2x Arctic S4028-15K (40x28)",
        "q_max_cfm": 38.46,
        "dp_max_mmh2o": 26.50,
        "spl_max_dba": 50.0,  # [MODEL][TO-VERIFY] dual-fan est.
        "p_max_w": 12.00,
        "rpm_max": 15000,
        "p_exp": 1.65,
    },
    {
        "id": "sanace_40_9ga_x2",
        "label": "2x San Ace 40 9GA0412P3J01 (40x28)",
        "q_max_cfm": 47.40,
        "dp_max_mmh2o": 54.55,  # 535 Pa
        "spl_max_dba": 57.0,    # 54 dBA ea + 3 dB pair
        "p_max_w": 11.76,       # 5.88 W ea
        "rpm_max": 18000,
        "p_exp": 1.65,
    },
    {
        "id": "sanace_b97_s01",
        "label": "1x San Ace B97 9BMB12P2S01 (97x33)",
        "q_max_cfm": 43.10,
        "dp_max_mmh2o": 62.20,  # 610 Pa
        "spl_max_dba": 59.0,
        "p_max_w": 16.80,
        "rpm_max": 5250,
        "p_exp": 1.65,
    },
    {
        "id": "sanace_38_9ga_x2",
        "label": "2x San Ace 38 9GA0312P3J001 (38x28)",
        "q_max_cfm": 40.20,
        "dp_max_mmh2o": 73.42,  # 720 Pa
        "spl_max_dba": 60.5,    # 57.5 dBA ea + 3 dB pair
        "p_max_w": 12.40,       # 6.2 W ea
        "rpm_max": 23500,
        "p_exp": 1.65,
    },
    {
        "id": "mechatronics_4028_24k_x2",
        "label": "2x Mechatronics MR4028W12B1+6-RSR (40x28)",
        "q_max_cfm": 65.20,      # 32.6 CFM ea
        "dp_max_mmh2o": 92.71,  # 3.65 inH2O, 909 Pa
        "spl_max_dba": 68.0,    # 65 dBA ea + 3 dB pair
        "p_max_w": 38.40,       # 19.2 W ea, listed value
        "rpm_max": 24000,
        "p_exp": 1.65,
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


QUIET, HOT = "sanace_40_9ga_x2", "mechatronics_4028_24k_x2"
KIT = {QUIET: "quiet", HOT: "hot"}
# Operating conditions: name, W into the heatsink, air C, kit, fan speed. The speed is the lowest one that keeps the chips at 78 C,
# never below the lowest speed of the firmware (35% and 26%), and full speed with air of 42 C and more, because of the memory.
SCENES = [("Idle", 45, 25, QUIET, 0.35), ("LLM decode", 120, 30, QUIET, 0.48), ("Full load", 200, 30, QUIET, 0.75),
          ("Sustained peak", 215, 35, QUIET, 0.93), ("Hot room", 200, 45, HOT, 1.00), ("Emergency", 233, 42, HOT, 1.00)]


def hs_eval(q_core_cfm: float, t_in_c: float, p_hs_w: float, **fins) -> dict:
    return eval_heatsink_ntu(q_core_cfm, t_in_c, p_hs_w, **fins)


def solve_operating_point(fan: dict, duty: float, t_in_c: float, p_hs_w: float, **fins) -> dict:
    """Airflow where the fans meet the resistance of the card. fins: other fins than the chosen ones, for comparisons."""
    lo = 0.25
    hi = fan["q_max_cfm"] * BYPASS_CORE_FRAC * max(duty, 0.08) * 0.996
    for _ in range(44):
        mid = 0.5 * (lo + hi)
        q_tot = mid / BYPASS_CORE_FRAC
        rh = hs_eval(mid, t_in_c, p_hs_w, **fins)
        if fan_dp_mmh2o(fan, q_tot, duty) > rh["dp_mmh2o"] + duct_loss_mmh2o(q_tot):
            lo = mid
        else:
            hi = mid
    q_core = 0.5 * (lo + hi)
    q_tot = q_core / BYPASS_CORE_FRAC
    rh = hs_eval(q_core, t_in_c, p_hs_w, **fins)
    t_chip, t_pad = chip_and_pad(q_core, t_in_c, p_hs_w, **fins)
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
        "t_plate_c": rh["t_plate_c"],
        "c_air_w_k": rh["c_air_w_k"],
        "t_chip_c": t_chip,
        "t_pad_c": t_pad,
        "spl_dba": fan_spl_dba(fan, duty),
        "p_fan_w": fan_power_w(fan, duty),
    }


def duty_for(fan: dict, limit_c: float, t_in_c: float, p_hs_w: float) -> int | None:
    """Lowest whole percent of fan speed that keeps the warmest chip at the limit."""
    lo, hi = 20, 101
    while lo < hi:
        mid = (lo + hi) // 2
        if mid <= 100 and solve_operating_point(fan, mid / 100, t_in_c, p_hs_w)["t_chip_c"] > limit_c:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo <= 100 else None


def fan_speed(t_chip_c: float, lowest: float) -> float:
    """Fan curve for this heatsink, proposal: full speed at 78 C. The firmware of today reaches it at 70 C already."""
    return float(np.interp(t_chip_c, [45.0, 60.0, 70.0, 78.0], [lowest, 0.45, 0.65, 1.00]))


def changing_load(fan: dict, t_air_c: float, lowest: float) -> dict:
    """900 s: idle, decode, 215 W, one minute of 233 W, idle. Three masses: chips, heatsink, boards with backplates.

    The fan speed follows the chip up at once and down after a fall of 3 K, by at most 6% per second up and 2.5% down.
    """
    steps = 901
    load = np.array([45.0 if k < 120 else 120.0 if k < 360 else 215.0 if k < 600 else 233.0 if k < 660 else 45.0 for k in range(steps)])
    duty = lowest
    for _ in range(12):                                   # start from the steady state of the first load
        op = solve_operating_point(fan, duty, t_air_c, load[0])
        duty = fan_speed(op["t_chip_c"], lowest)
    chip, plate = op["t_chip_c"], op["t_plate_c"]
    boards, peak = t_air_c + 0.9 * (plate - t_air_c), chip
    out = dict(t=np.arange(steps, dtype=float), load=load, chip=np.zeros(steps), duty=np.zeros(steps), noise=np.zeros(steps))
    for k in range(steps):
        peak = max(chip, min(peak, chip + 3.0))
        duty += float(np.clip(fan_speed(peak, lowest) - duty, -0.025, 0.060))
        op = solve_operating_point(fan, duty, t_air_c, load[k])
        out["chip"][k], out["duty"][k], out["noise"][k] = chip, duty, op["spl_dba"]
        r_chip = (op["t_chip_c"] - op["t_plate_c"]) / load[k]
        for _ in range(10):
            up, side = (chip - plate) / r_chip, (plate - boards) / R_BOARDS
            chip += 0.1 * (load[k] - up) / C_CHIP_JK
            plate += 0.1 * (up - side - (plate - t_air_c) / op["r_sa"]) / C_PLATE_JK
            boards += 0.1 * (side - (boards - t_air_c) / R_BOARDS_AIR) / C_BOARDS_JK
    return out


RUNS = [(30.0, QUIET, 0.35), (35.0, QUIET, 0.35), (42.0, HOT, 0.26)]


def firmware_curves() -> dict:
    """Fan curves in the source of the firmware: points of temperature (C) or power (W) and percent."""
    source, limits = ((pathlib.Path(__file__).resolve().parents[2] / "firmware/src" / f).read_text(encoding="utf-8") for f in ("control.c", "board.h"))
    value = dict(re.findall(r"#define (\w+) (\d+)", limits))
    curves = {}
    for name, unit in (("case", 10.0), ("exhaust", 10.0), ("power", 1.0)):
        points = re.findall(r"\{(\w+), (\d+)\}", re.search(rf"by_{name}\[\] = \{{(.*?)\}};", source)[1])
        curves[name] = [float(value.get(x, x)) / unit for x, _ in points], [float(y) for _, y in points]
    return curves


def with_firmware(fan: dict, lowest: float, t_in_c: float, watts: float) -> dict:
    """Steady state when the firmware of today sets the fans. Heat in the air: modules and 10 W of the SSDs. Power of the card:
    235 W with 200 W of heat and 253 W with 215 W, as in the firmware."""
    curves, lo, hi = firmware_curves(), lowest, 1.0
    for _ in range(30):
        duty = (lo + hi) / 2
        op = solve_operating_point(fan, duty, t_in_c, watts)
        air = air_props(t_in_c)
        exhaust = t_in_c + (watts + 10.0) / (op["q_tot_cfm"] * 4.719474e-4 * air["rho"] * air["cp"])
        wanted = max(float(np.interp(x, *curves[name])) for name, x in (("case", op["t_chip_c"]), ("exhaust", exhaust), ("power", 235.0 + 1.2 * (watts - 200.0))))
        lo, hi = (duty, hi) if wanted / 100 > duty else (lo, duty)
    return dict(op, duty=duty)


def main() -> None:
    print("1. Fans at full speed, 215 W. Limit 80 C on the surface of the chips")
    print("  fans                                       | CFM of the card | pressure mmH2O | chip C at 35 C air | at 45 C air | 80 C reached with air of | dBA")
    hottest = {}
    for fan in FANS:
        op, hot = (solve_operating_point(fan, 1.0, t, 215.0) for t in (35.0, 45.0))
        hottest[fan["id"]] = op["t_chip_c"], hot["t_chip_c"]
        lo, hi = -40.0, 60.0
        for _ in range(20):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if solve_operating_point(fan, 1.0, mid, 215.0)["t_chip_c"] <= 80.0 else (lo, mid)
        cells = [f"{x['t_chip_c']:.1f}" if x["t_chip_c"] < 150 else "over 150" for x in (op, hot)]
        print(f"  {fan['label']:42s} | {op['q_tot_cfm']:15.1f} | {op['dp_mmh2o']:14.1f} | {cells[0]:>18s} | {cells[1]:>11s} | {f'{lo:.1f} C' if lo > 0 else 'below 0 C':>24s} | {op['spl_dba']:.1f}")
    check("Quiet kit at 35 C and hot kit at 45 C: chip <= 80 C", max(hottest[QUIET][0], hottest[HOT][1]) <= 80.0, f"{hottest[QUIET][0]:.1f} C, {hottest[HOT][1]:.1f} C")

    print("\n2. Operating conditions")
    print("  condition      |   W | air C | kit   | fans | CFM of the card | pressure mmH2O | chip C | memory C | dBA  | fan W")
    from cooling_limits import BASE, memory, side
    rises = [side(s, BASE) for s in "AB"]
    for name, watts, t_in, kit, duty in SCENES:
        op = solve_operating_point(FAN_BY_ID[kit], duty, t_in, watts)
        ram = max(memory(rises, op["t_chip_c"], op["t_pad_c"], t_in, watts))
        print(f"  {name:14s} | {watts:3.0f} | {t_in:5.0f} | {KIT[kit]:5s} | {duty:4.0%} | {op['q_tot_cfm']:15.1f} | {op['dp_mmh2o']:14.1f} |"
              f" {op['t_chip_c']:6.1f} | {ram:8.1f} | {op['spl_dba']:4.1f} | {op['p_fan_w']:.1f}")
        least = duty_for(FAN_BY_ID[kit], 78.0, t_in, watts) or 100
        check("  chip and memory <= 80 C", max(op["t_chip_c"], ram) <= 80.0)
        if t_in < 42:
            check("  lowest speed for a chip at 78 C", round(duty * 100) == max(least, 35), f"{least}%")

    print("\n3. Fifteen minutes: idle, decode, 215 W for 4 minutes, 233 W for 1 minute, idle")
    print("  air C | kit   | decode: chip C | dBA  | 215 W: chip C | fans | dBA  | highest chip C")
    for t_air, kit, lowest in RUNS:
        s = changing_load(FAN_BY_ID[kit], t_air, lowest)
        a, b = slice(260, 355), slice(500, 595)
        print(f"  {t_air:5.0f} | {KIT[kit]:5s} | {s['chip'][a].mean():14.1f} | {s['noise'][a].mean():4.1f} | {s['chip'][b].mean():13.1f} |"
              f" {s['duty'][b].mean():4.0%} | {s['noise'][b].mean():4.1f} | {s['chip'].max():.1f}")
        check("Highest chip temperature <= 80 C", s["chip"].max() <= 80.0)
        check("Fan speed changes by at most 6% per second", float(np.abs(np.diff(s["duty"])).max()) <= 0.0601)

    print("\n4. Steady state with the fan curves of the firmware as it is today (F-34), quiet kit")
    print("  condition      |   W | air C | fans | chip C | dBA")
    for name, watts, t_in, kit, _ in SCENES:
        if kit == QUIET:
            op = with_firmware(FAN_BY_ID[kit], 0.35, t_in, watts)
            print(f"  {name:14s} | {watts:3.0f} | {t_in:5.0f} | {op['duty']:4.0%} | {op['t_chip_c']:6.1f} | {op['spl_dba']:.1f}")
    print("  The firmware asks for less load from 75 C. These curves are older than the heat model with bare chips.")
    print("\nAll checks passed. THM-1 stays open: nothing is measured yet.")


if __name__ == "__main__":
    main()
