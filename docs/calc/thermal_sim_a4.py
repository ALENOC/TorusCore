#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Fans, working points and changing load of TorusCore-A4 Rev. 1.8 [MODEL][TO-VERIFY] (THM-1 open: nothing is measured yet).

  1. Seven pairs of fans against the air resistance of the card. A fan works where both curves meet.
  2. The operating conditions of the tables and charts (SCENES), with the two fan kits of the card and the fan speed that the
     firmware sets (D-71). Its curves are read from its source.
  3. Fifteen minutes of changing load with the same curves.

Heatsink: channel formula and heat table of thermal_a4.py. The heat table is the result of the 3D calculation in heatsink_a4.py.
"""
import functools
import math
import pathlib
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thermal_a4 import BYPASS_CORE_FRAC_DEFAULT as BYPASS_CORE_FRAC  # noqa: E402
from thermal_a4 import check, chip_and_pad, duct_loss_mmh2o, eval_heatsink_ntu, exit_loss_mmh2o  # noqa: E402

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
# Operating conditions: name, W into the heatsink, air C, kit, fan speed. The speed is the one that the firmware sets, main() checks it.
SCENES = [("Idle", 45, 25, QUIET, 0.35), ("LLM decode", 120, 30, QUIET, 0.55), ("Full load", 200, 30, QUIET, 0.78),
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


def firmware_curves() -> dict:
    """Fan curves in the source of the firmware: points of temperature (C) or power (W) and percent. Also its hysteresis, K."""
    source, limits = ((pathlib.Path(__file__).resolve().parents[2] / "firmware/src" / f).read_text(encoding="utf-8") for f in ("control.c", "board.h"))
    value = dict(re.findall(r"#define (\w+) (\d+)", limits))
    curves = {"hysteresis": float(value["FAN_HYSTERESIS"]) / 10.0}
    for name, unit in (("case", 10.0), ("exhaust", 10.0), ("board", 10.0), ("power", 1.0)):
        points = re.findall(r"\{(\w+), (\d+)\}", re.search(rf"by_{name}\[\] = \{{(.*?)\}};", source)[1])
        curves[name] = [float(value.get(x, x)) / unit for x, _ in points], [float(y) for _, y in points]
    return curves


@functools.lru_cache
def board_rises() -> list:
    """side() of both boards, for the memory and the small parts at the front of PCB-A."""
    from cooling_limits import BASE, side
    return [side(s, BASE) for s in "AB"]


def input_w(watts: float) -> float:
    """Power at the 12 V input without the fans, for the power curve: modules with their converters, 14 W of SSDs and other parts."""
    return 1.075 * watts + 14.0


def fan_speed(curves: dict, lowest: float, **now: float) -> float:
    """The highest of the curves counts."""
    return max(lowest, *(float(np.interp(x, *curves[name])) / 100.0 for name, x in now.items()))


def with_firmware(fan: dict, lowest: float, t_in_c: float, watts: float) -> dict:
    """Steady state after the load has gone up."""
    from cooling_limits import front, memory
    curves, rises, lo, hi = firmware_curves(), board_rises(), lowest, 1.0
    for _ in range(30):
        duty = (lo + hi) / 2
        op = solve_operating_point(fan, duty, t_in_c, watts)
        hot = max(op["t_chip_c"], *memory(rises, op["t_chip_c"], op["t_pad_c"], t_in_c, watts))
        small = front(rises[0], op, t_in_c, watts)
        wanted = fan_speed(curves, lowest, case=hot, exhaust=small["exhaust_sensor"], board=small["board_sensor"], power=input_w(watts))
        lo, hi = (duty, hi) if wanted > duty else (lo, duty)
    return dict(op, duty=duty, hot=hot, **{k: small[k] for k in ("exhaust_sensor", "board_sensor")})


def changing_load(fan: dict, t_air_c: float, lowest: float) -> dict:
    """900 s: idle, decode, 215 W, one minute of 233 W, idle. Three masses: chips, heatsink, boards with backplates.

    Fans as in the firmware: they follow the hottest chip or memory up at once and down after a fall of 1.5 K, by at most 6% per
    second up and 2.5% down. The memory is as far above the boards as in the steady state. The two sensors on PCB-A are left out:
    in all these conditions they ask for less speed.
    """
    from cooling_limits import memory
    curves, rises, steps = firmware_curves(), board_rises(), 901

    def over_boards(op: dict, watts: float) -> float:
        boards = t_air_c + (op["t_plate_c"] - t_air_c) * R_BOARDS_AIR / (R_BOARDS + R_BOARDS_AIR)
        return max(memory(rises, op["t_chip_c"], op["t_pad_c"], t_air_c, watts)) - boards

    load = np.array([45.0 if k < 120 else 120.0 if k < 360 else 215.0 if k < 600 else 233.0 if k < 660 else 45.0 for k in range(steps)])
    duty = lowest
    for _ in range(12):                                   # start from the steady state of the first load
        op = solve_operating_point(fan, duty, t_air_c, load[0])
        duty = fan_speed(curves, lowest, case=op["t_chip_c"], power=input_w(load[0]))
    chip, plate = op["t_chip_c"], op["t_plate_c"]
    boards, peak = t_air_c + 0.9 * (plate - t_air_c), chip
    out = dict(t=np.arange(steps, dtype=float), load=load, **{k: np.zeros(steps) for k in ("chip", "hot", "duty", "noise")})
    for k in range(steps):
        hot = max(chip, boards + over_boards(op, load[k]))
        peak = max(hot, min(peak, hot + curves["hysteresis"]))
        duty += float(np.clip(fan_speed(curves, lowest, case=peak, power=input_w(load[k])) - duty, -0.025, 0.060))
        op = solve_operating_point(fan, duty, t_air_c, load[k])
        out["chip"][k], out["hot"][k], out["duty"][k], out["noise"][k] = chip, hot, duty, op["spl_dba"]
        r_chip = (op["t_chip_c"] - op["t_plate_c"]) / load[k]
        for _ in range(10):
            up, side = (chip - plate) / r_chip, (plate - boards) / R_BOARDS
            chip += 0.1 * (load[k] - up) / C_CHIP_JK
            plate += 0.1 * (up - side - (plate - t_air_c) / op["r_sa"]) / C_PLATE_JK
            boards += 0.1 * (side - (boards - t_air_c) / R_BOARDS_AIR) / C_BOARDS_JK
    return out


RUNS = [(30.0, QUIET, 0.35), (35.0, QUIET, 0.35), (42.0, HOT, 0.26)]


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

    print("\n2. Operating conditions, fan speed as the firmware sets it")
    print("  condition      |   W | air C | kit   | fans | CFM of the card | pressure mmH2O | chip C | memory C | dBA  | fan W | sensors on PCB-A C: exhaust, board")
    from cooling_limits import memory
    for name, watts, t_in, kit, duty in SCENES:
        op = solve_operating_point(FAN_BY_ID[kit], duty, t_in, watts)
        ram = max(memory(board_rises(), op["t_chip_c"], op["t_pad_c"], t_in, watts))
        settled = with_firmware(FAN_BY_ID[kit], 0.35 if kit == QUIET else 0.26, t_in, watts)
        print(f"  {name:14s} | {watts:3.0f} | {t_in:5.0f} | {KIT[kit]:5s} | {duty:4.0%} | {op['q_tot_cfm']:15.1f} | {op['dp_mmh2o']:14.1f} |"
              f" {op['t_chip_c']:6.1f} | {ram:8.1f} | {op['spl_dba']:4.1f} | {op['p_fan_w']:5.1f} | {settled['exhaust_sensor']:28.1f}, {settled['board_sensor']:.1f}")
        check("  chip and memory <= 80 C", max(op["t_chip_c"], ram) <= 80.0)
        check("  speed of the table = speed of the firmware", abs(settled["duty"] - duty) < 0.01, f"{settled['duty']:.1%}")
        if t_in < 42:
            print(f"           for the chips alone {duty_for(FAN_BY_ID[kit], 78.0, t_in, watts)}% would be enough: 78 C")

    print("\n3. Fifteen minutes: idle, decode, 215 W for 4 minutes, 233 W for 1 minute, idle")
    print("  air C | kit   | decode: chip C | dBA  | 215 W: chip C | fans | dBA  | highest chip C | chip or memory C")
    for t_air, kit, lowest in RUNS:
        s = changing_load(FAN_BY_ID[kit], t_air, lowest)
        a, b = slice(260, 355), slice(500, 595)
        print(f"  {t_air:5.0f} | {KIT[kit]:5s} | {s['chip'][a].mean():14.1f} | {s['noise'][a].mean():4.1f} | {s['chip'][b].mean():13.1f} |"
              f" {s['duty'][b].mean():4.0%} | {s['noise'][b].mean():4.1f} | {s['chip'].max():14.1f} | {s['hot'].max():.1f}")
        check("Chips and memory <= 80 C", s["hot"].max() <= 80.0)
        check("Fan speed changes by at most 6% per second", float(np.abs(np.diff(s["duty"])).max()) <= 0.0601)

    print("\nAll checks passed. THM-1 stays open: nothing is measured yet.")


if __name__ == "__main__":
    main()
