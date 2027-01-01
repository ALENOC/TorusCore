#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate verified KiCad 10 symbol and footprint libraries for TorusCore-A4 Rev. 1.6.

All pin mappings trace directly to verified official datasheets:
- Axera A256S (644-pin LPCAMM2): hardware/libraries/a256s_pinout_verified.json
- Diodes PI7C9X3G808GPCHFCEX (196-HFCBGA, DS43471 Rev 7-2): pi7c9x3g808gp_pinout_verified.json
- ST STM32G030C8T6 (LQFP-48, DS12991 Rev 6): stm32g030c8t6_pinout_verified.json
- Diodes PI6CB33802ZLIEX (48-TQFN, DS41289, 85 Ohm LP-HCSL) and PI6CB33401ZHEX (32-TQFN, Gen 5)
- D-28 non-TI replacements (zero performance degradation): Toshiba TCKE812NA, Silergy SY8388ARHC,
  Silergy SY8303AIC, Diodes AP7361C-18Y5-13, SGMicro SGM7227YMS10G/TR, Semtech RClamp0524P,
  NXP PCA9306DC, NXP PCA9543APW, NXP PCA9535PW, NXP LM75BD, Nexperia 74CBTLV3253PW,
  Nexperia 74LVC2G07GW, Nexperia PESD15VL2BT, onsemi BSS138.
- Retained under D-28 owner lock (3 parts): TI TPS548B28RWWR (4x 20 A PoL),
  TI TPS259850RQPR (2x 60 A 0.65 mOhm eFuse), TI TMUXHS4212RKSR (2x 16 Gbps 11 GHz mux).
- Standard specs: SFF-TA-1016 (MCIO 4i 38P), SFF-8431 (SFP+ 20P x2), PCIe CEM x16 (164P),
  M.2 Key-M 2230 (75P), CEM 5.1 12V-2x6 (16P), Micro-Fit+ 6P, TI LMK6H (3.3 V HCSL).
"""

import json
import math
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIB_DIR = ROOT / "hardware" / "libraries"
FP_DIR = LIB_DIR / "TorusCore_A4.pretty"
BASE_DIR = ROOT / "hardware" / "TorusCore_A4_Base"
MEZZ_DIR = ROOT / "hardware" / "TorusCore_A4_Mezz"

SYM_VER = "20231120"
FP_VER = "20240108"


def kpin(etype: str, x: float, y: float, angle: int, length: float, name: str, num: str, font_sz: float = 1.016) -> str:
    return (
        f'\t\t\t(pin {etype} line (at {x:.2f} {y:.2f} {angle}) (length {length:.2f})\n'
        f'\t\t\t\t(name "{name}" (effects (font (size {font_sz:.3f} {font_sz:.3f}))))\n'
        f'\t\t\t\t(number "{num}" (effects (font (size {font_sz:.3f} {font_sz:.3f}))))\n'
        f'\t\t\t)\n'
    )


def sym_rect(x1: float, y1: float, x2: float, y2: float) -> str:
    return (
        f'\t\t\t(rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})\n'
        f'\t\t\t\t(stroke (width 0.254) (type default))\n'
        f'\t\t\t\t(fill (type background))\n'
        f'\t\t\t)\n'
    )


def sym_header(name: str, ref: str, value: str, desc: str, footprint: str = "", in_bom: str = "yes", on_board: str = "yes") -> str:
    return (
        f'\t(symbol "{name}"\n'
        f'\t\t(exclude_from_sim no)\n'
        f'\t\t(in_bom {in_bom})\n'
        f'\t\t(on_board {on_board})\n'
        f'\t\t(property "Reference" "{ref}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))\n'
        f'\t\t(property "Value" "{value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))\n'
        f'\t\t(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'\t\t(property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
    )


def build_box_symbol(
    name: str,
    ref: str,
    value: str,
    desc: str,
    footprint: str,
    left_pins: list[tuple[str, str, str]],
    right_pins: list[tuple[str, str, str]],
    top_pins: list[tuple[str, str, str]] | None = None,
    bot_pins: list[tuple[str, str, str]] | None = None,
    half_w: float = 15.24,
    pitch: float = 2.54,
) -> str:
    top_pins = top_pins or []
    bot_pins = bot_pins or []
    nrows = max(len(left_pins), len(right_pins), 2)
    half_h = round(((nrows + 1) * pitch) / 2.0, 2)
    # Snap half_h to 2.54 grid
    if pitch == 2.54:
        half_h = ((nrows + 1) // 2 + 1) * 2.54
    out = [sym_header(name, ref, value, desc, footprint)]
    out.append(f'\t\t(symbol "{name}_1_1"\n')
    out.append(sym_rect(-half_w, half_h, half_w, -half_h))
    for i, (pn, num, tp) in enumerate(left_pins):
        y = half_h - (i + 1) * pitch
        out.append(kpin(tp, -(half_w + 2.54), y, 0, 2.54, pn, num))
    for i, (pn, num, tp) in enumerate(right_pins):
        y = half_h - (i + 1) * pitch
        out.append(kpin(tp, half_w + 2.54, y, 180, 2.54, pn, num))
    for i, (pn, num, tp) in enumerate(top_pins):
        x = round(-((len(top_pins) - 1) * 2.54) / 2.0 + i * 2.54, 2)
        out.append(kpin(tp, x, half_h + 2.54, 270, 2.54, pn, num))
    for i, (pn, num, tp) in enumerate(bot_pins):
        x = round(-((len(bot_pins) - 1) * 2.54) / 2.0 + i * 2.54, 2)
        out.append(kpin(tp, x, -(half_h + 2.54), 90, 2.54, pn, num))
    out.append("\t\t)\n\t)\n")
    return "".join(out)


def build_a256s_symbol(pin_data: dict) -> str:
    sigs = pin_data["signals"]
    u1 = sorted([s for s in sigs if s["name"].startswith("PCIE5_PHY0_")], key=lambda x: x["name"])
    u2 = sorted([s for s in sigs if s["name"].startswith("PCIE5_PHY1_")], key=lambda x: x["name"])
    u3 = sorted([s for s in sigs if s["name"].startswith("PCIE5_PHY2_")], key=lambda x: x["name"])
    u4 = sorted([s for s in sigs if s["name"].startswith("PCIE3_") or s["name"].startswith("USB_")], key=lambda x: x["name"])
    used = {s["pin"] for s in (u1 + u2 + u3 + u4)}
    u5 = sorted([s for s in sigs if s["pin"] not in used], key=lambda x: x["name"])

    out = [
        sym_header(
            "Axera_A256S_LPCAMM2",
            "U",
            "A256S_LPCAMM2_644P",
            "Axera A256S (AX8860P SOM) 644-pin LPCAMM2 verified from AXERA-TECH/a256s-docs; HOLD AX-5 for the socket MPN (1.00 mm body per official STEP)",
            "TorusCore_A4:Axera_A256S_LPCAMM2_644P",
        )
    ]
    for idx, group in enumerate((u1, u2, u3, u4), start=1):
        left = [s for s in group if s["dir"] in ("I", "I/O")]
        right = [s for s in group if s["dir"] == "O"]
        nrows = max(len(left), len(right), 1)
        half_h = ((nrows + 1) // 2 + 1) * 2.54
        out.append(f'\t\t(symbol "Axera_A256S_LPCAMM2_{idx}_1"\n')
        out.append(sym_rect(-17.78, half_h, 17.78, -half_h))
        for i, s in enumerate(left):
            y = half_h - (i + 1) * 2.54
            out.append(kpin(s["kicad_type"], -20.32, y, 0, 2.54, s["name"], s["pin"]))
        for i, s in enumerate(right):
            y = half_h - (i + 1) * 2.54
            out.append(kpin(s["kicad_type"], 20.32, y, 180, 2.54, s["name"], s["pin"]))
        out.append("\t\t)\n")

    # Unit 5: GPIO / Boot / Reset / VDDIO
    left = u5[: (len(u5) + 1) // 2]
    right = u5[(len(u5) + 1) // 2 :]
    nrows = max(len(left), len(right))
    half_h = ((nrows + 1) // 2 + 1) * 2.54
    out.append('\t\t(symbol "Axera_A256S_LPCAMM2_5_1"\n')
    out.append(sym_rect(-17.78, half_h, 17.78, -half_h))
    for i, s in enumerate(left):
        y = half_h - (i + 1) * 2.54
        out.append(kpin(s["kicad_type"], -20.32, y, 0, 2.54, s["name"], s["pin"]))
    for i, s in enumerate(right):
        y = half_h - (i + 1) * 2.54
        out.append(kpin(s["kicad_type"], 20.32, y, 180, 2.54, s["name"], s["pin"]))
    out.append("\t\t)\n")

    # Unit 6: VSYS_5V0 (82 pins, all power_in, stacked cleanly on grid)
    vsys = pin_data["VSYS_5V0"]
    out.append('\t\t(symbol "Axera_A256S_LPCAMM2_6_1"\n')
    out.append(sym_rect(-12.70, 5.08, 12.70, -5.08))
    out.append(kpin("power_in", -15.24, 0.0, 0, 2.54, "VSYS_5V0", vsys[0]))
    for p in vsys[1:]:
        out.append(kpin("power_in", -15.24, 0.0, 0, 2.54, "VSYS_5V0", p))
    out.append("\t\t)\n")

    # Unit 7: GND (453 pins) + NC (4 pins)
    gnd = pin_data["GND"]
    nc = pin_data["NC"]
    out.append('\t\t(symbol "Axera_A256S_LPCAMM2_7_1"\n')
    out.append(sym_rect(-12.70, 7.62, 12.70, -7.62))
    for p in gnd:
        out.append(kpin("power_in", 0.0, -10.16, 90, 2.54, "GND", p))
    for i, p in enumerate(nc):
        out.append(kpin("no_connect", -5.08 + i * 2.54, 10.16, 270, 2.54, "NC", p))
    out.append("\t\t)\n\t)\n")
    return "".join(out)


def build_pi7c9x3g808gp_symbol(pi_data: dict) -> str:
    balls = pi_data["balls"]
    by_name = {}
    for ball, nm in sorted(balls.items()):
        by_name.setdefault(nm, []).append(ball)

    def pick(names: list[str], ptype_fn) -> list[tuple[str, str, str]]:
        res = []
        for nm in names:
            for b in by_name.get(nm, []):
                res.append((nm, b, ptype_fn(nm)))
        return res

    used = set()
    def take(names: list[str], ptype_fn) -> list[tuple[str, str, str]]:
        res = pick(names, ptype_fn)
        used.update(b for _, b, _ in res)
        return res

    u1_l = take(
        ["PERP[0]","PERN[0]","PERP[1]","PERN[1]","PERP[2]","PERN[2]","PERP[3]","PERN[3]",
         "REFCLKP[0]","REFCLKN[0]","REFCLKP[1]","REFCLKN[1]","REFCLKIP","REFCLKIN","PERST_L","RESREF"],
        lambda n: "input",
    )
    u1_r = take(["PETP[0]","PETN[0]","PETP[1]","PETN[1]","PETP[2]","PETN[2]","PETP[3]","PETN[3]"], lambda n: "output")

    u2_l = take(["PERP[4]","PERN[4]","PERP[5]","PERN[5]","PERP[6]","PERN[6]","PERP[7]","PERN[7]"], lambda n: "input")
    u2_r = take(["PETP[4]","PETN[4]","PETP[5]","PETN[5]","PETP[6]","PETN[6]","PETP[7]","PETN[7]"], lambda n: "output")

    u3_l = take([f"REFCLKOP[{i}]" for i in range(8)], lambda n: "output")
    u3_r = take([f"REFCLKON[{i}]" for i in range(8)], lambda n: "output")

    ctrl_names = [
        "PORTCFG[0]","PORTCFG[1]","PORTCFG[2]","CHIPMODE[0]","CHIPMODE[1]","CKMODE","CLKBUF_INPUT_SEL",
        "SMBUS_EN_L","I2C_ADDR[0]","I2C_ADDR[1]","I2C_ADDR[2]","SCL_I2C","SDA_I2C","SHCL_I2C","SHDA_I2C",
        "SHPCINT_L","EECS_L","EECK","EEDI","EEDO","TCK","TDI","TDO","TMS","TRST_L","JTAG_SEL_L","TEST",
        "INTA_L","FATAL_ERR_L",
    ]
    u4_l = take(ctrl_names, lambda n: "output" if n in ("TDO","EECS_L","EECK","EEDI","TEST","INTA_L","FATAL_ERR_L") else ("bidirectional" if n in ("SCL_I2C","SDA_I2C","SHCL_I2C","SHDA_I2C") else "input"))

    pg_pdc_gpio = (
        [f"PORTGOOD_L[{i}]" for i in range(8)]
        + [f"PDC_L[{i}]" for i in range(8)]
        + [f"GPIO[{i}]" for i in range(32)]
    )
    u4_r = take(pg_pdc_gpio, lambda n: "output" if n.startswith("PORTGOOD") else ("input" if n == "GPIO[26]" else "bidirectional"))

    pwr_095 = take(["VDDC","VP","C_VDDC"], lambda n: "power_in")
    pwr_180 = take(["VDDR","VPH","C_VDDR"], lambda n: "power_in")
    gnd_pins = take(["VSS"], lambda n: "power_in")
    assert len(used) == 196, f"Expected 196 used balls, got {len(used)}"

    out = [
        sym_header(
            "PI7C9X3G808GPCHFCEX",
            "U",
            "PI7C9X3G808GPCHFCEX",
            "Diodes Inc. PCIe 3.1 Gen 3 8-Port/8-Lane Switch (DS43471 Rev 7-2, 196-HFCBGA 15x15 mm, 1.00 mm pitch, 1.8 V I/O ONLY!)",
            "TorusCore_A4:Diodes_HFCBGA-196_15x15mm_14x14_P1.0mm",
        )
    ]
    for idx, (lp, rp) in enumerate([(u1_l, u1_r), (u2_l, u2_r), (u3_l, u3_r)], start=1):
        nrows = max(len(lp), len(rp), 1)
        half_h = ((nrows + 1) // 2 + 1) * 2.54
        out.append(f'\t\t(symbol "PI7C9X3G808GPCHFCEX_{idx}_1"\n')
        out.append(sym_rect(-17.78, half_h, 17.78, -half_h))
        for i, (pn, num, tp) in enumerate(lp):
            out.append(kpin(tp, -20.32, half_h - (i + 1) * 2.54, 0, 2.54, pn, num))
        for i, (pn, num, tp) in enumerate(rp):
            out.append(kpin(tp, 20.32, half_h - (i + 1) * 2.54, 180, 2.54, pn, num))
        out.append("\t\t)\n")

    # Unit 4: Control / Straps / I2C / JTAG / GPIOs
    # Split u4_r evenly if long so box height stays clean
    all_u4_l = u4_l
    all_u4_r = u4_r[:len(u4_l)]
    u4_extra = u4_r[len(u4_l):]
    nrows = max(len(all_u4_l), len(all_u4_r), 1)
    half_h = ((nrows + 1) // 2 + 1) * 2.54
    out.append('\t\t(symbol "PI7C9X3G808GPCHFCEX_4_1"\n')
    out.append(sym_rect(-20.32, half_h, 20.32, -half_h))
    for i, (pn, num, tp) in enumerate(all_u4_l):
        out.append(kpin(tp, -22.86, half_h - (i + 1) * 2.54, 0, 2.54, pn, num))
    for i, (pn, num, tp) in enumerate(all_u4_r):
        out.append(kpin(tp, 22.86, half_h - (i + 1) * 2.54, 180, 2.54, pn, num))
    out.append("\t\t)\n")

    # Unit 5: Extra GPIOs (GPIO[13..31])
    hl = u4_extra[: (len(u4_extra) + 1) // 2]
    hr = u4_extra[(len(u4_extra) + 1) // 2 :]
    nrows = max(len(hl), len(hr), 1)
    half_h = ((nrows + 1) // 2 + 1) * 2.54
    out.append('\t\t(symbol "PI7C9X3G808GPCHFCEX_5_1"\n')
    out.append(sym_rect(-17.78, half_h, 17.78, -half_h))
    for i, (pn, num, tp) in enumerate(hl):
        out.append(kpin(tp, -20.32, half_h - (i + 1) * 2.54, 0, 2.54, pn, num))
    for i, (pn, num, tp) in enumerate(hr):
        out.append(kpin(tp, 20.32, half_h - (i + 1) * 2.54, 180, 2.54, pn, num))
    out.append("\t\t)\n")

    # Unit 6: Power (0.95 V & 1.80 V & 43x VSS stacked cleanly per rail name)
    out.append('\t\t(symbol "PI7C9X3G808GPCHFCEX_6_1"\n')
    out.append(sym_rect(-15.24, 10.16, 15.24, -10.16))
    for y, nm in [(5.08, "VDDC"), (0.0, "VP"), (-5.08, "C_VDDC")]:
        for pnm, b, _ in pwr_095:
            if pnm == nm:
                out.append(kpin("power_in", -17.78, y, 0, 2.54, pnm, b))
    for y, nm in [(5.08, "VDDR"), (0.0, "VPH"), (-5.08, "C_VDDR")]:
        for pnm, b, _ in pwr_180:
            if pnm == nm:
                out.append(kpin("power_in", 17.78, y, 180, 2.54, pnm, b))
    for _, b, _ in gnd_pins:
        out.append(kpin("power_in", 0.0, -12.70, 90, 2.54, "VSS", b))
    out.append("\t\t)\n\t)\n")
    return "".join(out)


def build_passive_symbols() -> str:
    # Minimal crisp IEC/ANSI passive & power symbols so schematics are self-contained & 0-ERC
    res = []
    # R
    res.append(
        sym_header("R", "R", "R", "Resistor", "Resistor_SMD:R_0402_1005Metric")
        + '\t\t(symbol "R_1_1"\n'
        + '\t\t\t(rectangle (start -1.016 2.54) (end 1.016 -2.54) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + kpin("passive", 0.0, 3.81, 270, 1.27, "~", "1")
        + kpin("passive", 0.0, -3.81, 90, 1.27, "~", "2")
        + '\t\t)\n\t)\n'
    )
    # C
    res.append(
        sym_header("C", "C", "C", "Capacitor", "Capacitor_SMD:C_0402_1005Metric")
        + '\t\t(symbol "C_1_1"\n'
        + '\t\t\t(polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.4064) (type default)) (fill (type none)))\n'
        + '\t\t\t(polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.4064) (type default)) (fill (type none)))\n'
        + kpin("passive", 0.0, 3.81, 270, 3.048, "~", "1")
        + kpin("passive", 0.0, -3.81, 90, 3.048, "~", "2")
        + '\t\t)\n\t)\n'
    )
    # L
    res.append(
        sym_header("L", "L", "L", "Inductor", "TorusCore_A4:Bourns_SRP1038A")
        + '\t\t(symbol "L_1_1"\n'
        + '\t\t\t(rectangle (start -1.016 2.54) (end 1.016 -2.54) (stroke (width 0.254) (type default)) (fill (type background)))\n'
        + kpin("passive", 0.0, 3.81, 270, 1.27, "1", "1")
        + kpin("passive", 0.0, -3.81, 90, 1.27, "2", "2")
        + '\t\t)\n\t)\n'
    )
    # D_TVS (unidirectional)
    res.append(
        sym_header("D_TVS", "D", "SMDJ14A", "Unidirectional TVS Diode", "Diode_SMD:D_SMC")
        + '\t\t(symbol "D_TVS_1_1"\n'
        + '\t\t\t(polyline (pts (xy -1.27 1.27) (xy 1.27 1.27) (xy 0 -1.27) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + '\t\t\t(polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + kpin("passive", 0.0, 3.81, 270, 2.54, "K", "1")
        + kpin("passive", 0.0, -3.81, 90, 2.54, "A", "2")
        + '\t\t)\n\t)\n'
    )
    # LED
    res.append(
        sym_header("LED", "D", "LED", "LED", "LED_SMD:LED_0603_1608Metric")
        + '\t\t(symbol "LED_1_1"\n'
        + '\t\t\t(polyline (pts (xy -1.27 1.27) (xy 1.27 1.27) (xy 0 -1.27) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + kpin("passive", 0.0, 3.81, 270, 2.54, "K", "1")
        + kpin("passive", 0.0, -3.81, 90, 2.54, "A", "2")
        + '\t\t)\n\t)\n'
    )
    # Q_NMOS (BSS138 SOT-23)
    res.append(
        sym_header("Q_NMOS", "Q", "BSS138", "N-Channel MOSFET SOT-23", "Package_TO_SOT_SMD:SOT-23")
        + '\t\t(symbol "Q_NMOS_1_1"\n'
        + '\t\t\t(rectangle (start -1.27 2.54) (end 1.27 -2.54) (stroke (width 0.254) (type default)) (fill (type background)))\n'
        + kpin("input", -3.81, 0.0, 0, 2.54, "G", "1")
        + kpin("passive", 0.0, 5.08, 270, 2.54, "D", "3")
        + kpin("passive", 0.0, -5.08, 90, 2.54, "S", "2")
        + '\t\t)\n\t)\n'
    )
    # F (one-time SMD fuse)
    res.append(
        sym_header("F", "F", "F", "SMD fuse", "Fuse:Fuse_Littelfuse-NANO2-451_453")
        + '\t\t(symbol "F_1_1"\n'
        + '\t\t\t(rectangle (start -0.762 2.54) (end 0.762 -2.54) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + '\t\t\t(polyline (pts (xy 0 2.54) (xy 0 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + kpin("passive", 0.0, 3.81, 270, 1.27, "~", "1")
        + kpin("passive", 0.0, -3.81, 90, 1.27, "~", "2")
        + '\t\t)\n\t)\n'
    )
    # Three-pin SOT-23 diode arrays: BAT54S (1 = A1, 2 = K2, 3 = K1/A2), PESD15VL2BT (1, 2 = K, 3 = common GND)
    res.append(build_box_symbol("BAT54S", "D", "BAT54S", "Dual series Schottky, SOT-23", "Package_TO_SOT_SMD:SOT-23",
                                [("A1", "1", "passive"), ("K2", "2", "passive")], [("K1A2", "3", "passive")], half_w=5.08))
    res.append(build_box_symbol("PESD15VL2BT", "D", "PESD15VL2BT", "Nexperia 15 V dual bidirectional ESD diode, SOT-23 (12V-short immune)", "Package_TO_SOT_SMD:SOT-23",
                                [("K1", "1", "passive"), ("K2", "2", "passive")], [("GND", "3", "passive")], half_w=5.08))
    # MountingHole_Pad (M3 conductive boss for PCIe bracket / CHASSIS_GND ear bond)
    res.append(
        sym_header("MountingHole_Pad", "H", "M3_CHASSIS_PAD", "3.2 mm M3 mounting hole with 6.0 mm conductive ring", "TorusCore_A4:MountingHole_3.2mm_Pad_6.0mm_GND", in_bom="no")
        + '\t\t(symbol "MountingHole_Pad_1_1"\n'
        + '\t\t\t(circle (center 0 0) (radius 1.524) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + kpin("passive", -3.81, 0.0, 0, 2.286, "1", "1")
        + '\t\t)\n\t)\n'
    )
    # TestPoint
    res.append(
        sym_header("TestPoint", "TP", "TP", "Test Point Pad 1.0 mm", "TorusCore_A4:TestPoint_Pad_1.0mm", in_bom="no")
        + '\t\t(symbol "TestPoint_1_1"\n'
        + '\t\t\t(circle (center 0 1.27) (radius 0.762) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        + kpin("passive", 0.0, 0.0, 90, 0.508, "1", "1")
        + '\t\t)\n\t)\n'
    )
    # Conn_Header_1x04 (SWD / UART / Fan)
    res.append(build_box_symbol("Conn_01x04", "J", "HDR_1x04", "4-Pin Header 2.54 mm", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                                [(f"Pin_{i}", str(i), "passive") for i in range(1, 5)], [], half_w=5.08))
    res.append(build_box_symbol("Conn_01x06", "J", "HDR_1x06", "6-Pin JTAG/Debug Header 2.54 mm", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
                                [(f"Pin_{i}", str(i), "passive") for i in range(1, 7)], [], half_w=5.08))
    res.append(build_box_symbol("Conn_02x10", "J", "HDR_2x10_MGMT", "20-Pin Inter-Board Mgmt Header 2.54 mm", "Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical",
                                [(f"Pin_{i}", str(i), "passive") for i in range(1, 11)],
                                [(f"Pin_{i}", str(i), "passive") for i in range(11, 21)], half_w=7.62))
    # PWR_FLAG
    res.append(
        '\t(symbol "PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide)\n'
        '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '\t\t(property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))\n'
        '\t\t(property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))\n'
        '\t\t(symbol "PWR_FLAG_0_1"\n'
        '\t\t\t(polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))\n'
        '\t\t)\n'
        '\t\t(symbol "PWR_FLAG_1_1"\n'
        '\t\t\t(pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))\n'
        '\t\t)\n\t)\n'
    )
    # GND / CHASSIS_GND / power rails
    for pwr_name in ("GND", "CHASSIS_GND", "+12V_AUX", "+12V_AUX_A", "+12V_AUX_B", "+12V_SLOT", "+12V_SLOT_PROT",
                     "+5V0_M0", "+5V0_M1", "+5V0_M2", "+5V0_M3", "+3V3_A", "+3V3_B", "+3V3_STBY", "+3V3_SW",
                     "+3V3_CLK_A", "+3V3_CLK_B", "+1V8_SW", "+0V95_SW", "+3V3_SFP0", "+3V3_SFP1"):
        is_gnd = pwr_name in ("GND", "CHASSIS_GND")
        ang = 270 if is_gnd else 90
        sym_draw = (
            '\t\t\t(polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))\n'
            if is_gnd
            else '\t\t\t(polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))\n'
                 '\t\t\t(polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))\n'
                 '\t\t\t(polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))\n'
        )
        res.append(
            f'\t(symbol "{pwr_name}" (power) (pin_numbers hide) (pin_names (offset 0) hide)\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'\t\t(property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Value" "{pwr_name}" (at 0 {(-3.81 if is_gnd else 3.81):.2f} 0) (effects (font (size 1.016 1.016))))\n'
            f'\t\t(symbol "{pwr_name}_0_1"\n{sym_draw}\t\t)\n'
            f'\t\t(symbol "{pwr_name}_1_1"\n'
            f'\t\t\t(pin power_in line (at 0 0 {ang}) (length 0) (name "{pwr_name}" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))\n'
            f'\t\t)\n\t)\n'
        )
    return "".join(res)


def generate_symbol_lib() -> None:
    a256 = json.loads((LIB_DIR / "a256s_pinout_verified.json").read_text())
    pi808 = json.loads((LIB_DIR / "pi7c9x3g808gp_pinout_verified.json").read_text())
    stm = json.loads((LIB_DIR / "stm32g030c8t6_pinout_verified.json").read_text())

    parts = [
        f'(kicad_symbol_lib\n\t(version {SYM_VER})\n\t(generator "toruscore_a4_build_libraries")\n\t(generator_version "10.0")\n',
        build_a256s_symbol(a256),
        build_pi7c9x3g808gp_symbol(pi808),
    ]

    # STM32G030C8T6 (48 pins verified DS12991)
    stm_l = [(f"{p['name']}", str(p["pin"]), "power_in" if p["type"] == "S" else "bidirectional") for p in stm["pins"][:24]]
    stm_r = [(f"{p['name']}", str(p["pin"]), "power_in" if p["type"] == "S" else "bidirectional") for p in stm["pins"][24:]]
    parts.append(build_box_symbol(
        "STM32G030C8T6", "U", "STM32G030C8T6",
        "ST STM32G030C8T6 LQFP-48 verified from DS12991 Rev 6 pp.30-34 (41 usable GPIOs)",
        "Package_QFP:LQFP-48_7x7mm_P0.5mm", stm_l, stm_r, half_w=17.78
    ))

    # PI6CB33802ZLIEX (48-TQFN + EPAD, 85 Ohm LP-HCSL, DS41289 Rev 6-2)
    clk_l = [
        ("SADR_TRI","1","input"),("BW_SEL_TRI","2","input"),("NC_3","3","no_connect"),("NC_4","4","no_connect"),
        ("VDD_R","5","power_in"),("IN+","6","input"),("IN-","7","input"),("GND_R","8","power_in"),
        ("GND_DIG","9","power_in"),("SCLK","10","input"),("SDATA","11","bidirectional"),("VDD_DIG","12","power_in"),
        ("VDD_20","20","power_in"),("VDD_38","38","power_in"),("VDDA","30","power_in"),("GNDA","29","power_in"),
        ("VDDO_13","13","power_in"),("VDDO_21","21","power_in"),("VDDO_31","31","power_in"),("VDDO_39","39","power_in"),
        ("VDDO_47","47","power_in"),("GND_22","22","power_in"),("GND_40","40","power_in"),("PD#","48","input"),("EPAD","49","power_in"),
    ]
    clk_r = []
    q_pins = [(14,15,16),(17,18,19),(25,23,24),(28,26,27),(34,32,33),(37,35,36),(43,41,42),(46,44,45)]
    for i, (oe, qp, qn) in enumerate(q_pins):
        clk_r.extend([(f"OE{i}#", str(oe), "input"), (f"Q{i}+", str(qp), "output"), (f"Q{i}-", str(qn), "output")])
    parts.append(build_box_symbol(
        "PI6CB33802ZLIEX", "U", "PI6CB33802ZLIEX",
        "Diodes PI6CB33802 8-output 85 Ohm LP-HCSL Gen 5 fanout buffer (DS41289 Rev 6-2, 10 fs typ / 30 fs max additive jitter)",
        "TorusCore_A4:Diodes_TQFN-48_6x6mm_P0.4mm_EP", clk_l, clk_r, half_w=17.78
    ))

    # PI6CB33401ZHEX (32-TQFN 5x5 mm + EPAD, 0.50 mm pitch, PCIe Gen 5 1:4 LP-HCSL buffer)
    clk4_l = [
        ("BW_SEL_TRI","1","input"),("NC_2","2","no_connect"),("NC_3","3","no_connect"),
        ("VDD_R","4","power_in"),("IN+","5","input"),("IN-","6","input"),
        ("NC_7","7","no_connect"),("GND_DIG","8","power_in"),("SCLK","9","input"),
        ("SDATA","10","bidirectional"),("VDD_DIG","11","power_in"),
        ("VDDO_15","15","power_in"),("NC_16","16","no_connect"),("NC_20","20","no_connect"),
        ("VDDA","21","power_in"),("VDDO_25","25","power_in"),("NC_26","26","no_connect"),
        ("NC_30","30","no_connect"),("PD#","31","input"),("SADR_TRI","32","input"),
        ("EPAD","33","power_in"),
    ]
    clk4_r = [
        ("OE0#","12","input"),("Q0+","13","output"),("Q0-","14","output"),
        ("Q1+","17","output"),("Q1-","18","output"),("OE1#","19","input"),
        ("Q2+","22","output"),("Q2-","23","output"),("OE2#","24","input"),
        ("Q3+","27","output"),("Q3-","28","output"),("OE3#","29","input"),
    ]
    parts.append(build_box_symbol(
        "PI6CB33401ZHEX", "U", "PI6CB33401ZHEX",
        "Diodes PI6CB33401 4-output PCIe Gen 5 LP-HCSL fanout buffer (TQFN-32 5x5 mm, SMBus 85/100 Ohm)",
        "Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm", clk4_l, clk4_r, half_w=17.78
    ))

    # LMK6HA10000ADLER (3.3 V 100 MHz HCSL 7x5mm 6P XO; Pin 1 OE is active-HIGH!)
    parts.append(build_box_symbol(
        "XO_100MHz_HCSL_LMK6H", "Y", "LMK6HA10000ADLER",
        "TI LMK6HA10000ADLER 3.3 V 100 MHz HCSL oscillator (70 fs RMS max with the PCIe 5.0 filter, 3.2 x 2.5 mm; pin 1 = enable, active high, to +3V3_CLK_A)",
        "TorusCore_A4:Oscillator_HCSL_3225_6P",
        [("OE","1","input"),("NC","2","no_connect"),("GND","3","power_in")],
        [("VDD_3V3","6","power_in"),("OUT+","4","output"),("OUT-","5","output")],
        half_w=10.16,
    ))

    # TPS259850RQPR (26-pin QFN, SLVSGG3A, retained under D-28 owner lock)
    ef_l = [("IN_23","23","power_in"),("IN_24","24","power_in"),("IN_25","25","power_in"),("IN_26","26","power_in"),
            ("VDD","22","power_in"),("EN/UVLO","18","input"),("MODE","17","input"),("DVDT","4","passive"),
            ("ITIMER","6","passive"),("ILIM","8","passive"),("IREF","9","passive"),("CMPP","3","input"),("CMPM","2","input")]
    ef_r = [("OUT_10","10","passive"),("OUT_11","11","passive"),("OUT_12","12","passive"),("OUT_13","13","passive"),
            ("PG","19","output"),("FLT","20","output"),("SWEN","21","bidirectional"),("IMON","7","output"),
            ("TEMP","5","output"),("CMPOUT","1","output"),("DNC_15","15","no_connect"),("DNC_16","16","no_connect"),("GND","14","power_in")]
    parts.append(build_box_symbol(
        "TPS259850RQPR", "U", "TPS259850RQPR",
        "TI TPS259850 60 A eFuse (SLVSGG3A, 26-pin VQFN-HR RQP, 0.65 mOhm, 20 V abs max, D-28 retained)",
        "TorusCore_A4:TI_VQFN-HR-26_RQP_TPS259850", ef_l, ef_r, half_w=15.24
    ))

    # TCKE812NA (Toshiba WSON10B 3x3 mm, TCKE8xx datasheet Rev. 11.0.A): 18 V 5 A auto-retry eFuse (slot 12V & fan 12V rails)
    parts.append(build_box_symbol(
        "TCKE812NA", "U", "TCKE812NA",
        "Toshiba TCKE812NA 18 V 5 A eFuse, 28 mOhm, 15.1 V clamp, auto-retry (WSON10B 3x3 mm)",
        "Package_SON:VSON-10-1EP_3x3mm_P0.5mm_EP1.65x2.4mm",
        [("VIN","3","power_in"),("VIN","4","power_in"),("VIN","5","power_in"),("EN/UVLO","2","input"),("dV/dT","1","passive")],
        [("VOUT","6","power_out"),("VOUT","7","passive"),("VOUT","8","passive"),("EFET","9","passive"),("ILIM","10","passive"),("GND","11","power_in")],
        half_w=12.70,
    ))

    # LM75BD (NXP SO8, LM75B datasheet Rev. 6.1): I2C temperature sensor, 7-bit address 1001 A2 A1 A0
    parts.append(build_box_symbol(
        "LM75BD", "U", "LM75BD",
        "NXP LM75BD I2C temperature sensor (SO8)",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        [("SDA","1","bidirectional"),("SCL","2","input"),("OS","3","passive"),("GND","4","power_in")],
        [("VCC","8","power_in"),("A0","7","input"),("A1","6","input"),("A2","5","input")],
        half_w=10.16,
    ))

    # TPS548B28RWWR (21-pin VQFN-HR RWW, SNVSBC5A - PRIMARY 20 A PoL, retained under D-28 owner waiver)
    pol_l = [("VIN_10","10","power_in"),("VIN_21","21","power_in"),("EN","8","input"),("MODE","4","input"),
             ("TRIP","3","passive"),("SS/REFIN","5","passive"),("VCC","19","power_out"),("AGND","2","power_in")]
    pol_r = [("SW","20","power_out"),("BOOT","1","passive"),("FB","7","input"),("VSNS-","6","input"),("PGOOD","9","output")] + [(f"PGND_{p}", str(p), "power_in") for p in range(11, 19)]
    parts.append(build_box_symbol(
        "TPS548B28RWWR", "U", "TPS548B28RWWR",
        "TI TPS548B28 20 A synchronous buck (SNVSBC5A, 21-pin VQFN-HR RWW, D-28 waiver; requires 25x25 mm L8 pad + >=20 thermal vias)",
        "TorusCore_A4:TI_VQFN-HR-21_RWW_TPS548B28", pol_l, pol_r, half_w=15.24
    ))

    # Silergy SY8388ARHC (QFN2.5x2.5-16 + EP, 0.45 mm pitch, 4-24 V 8 A 600 kHz FCCM, V_REF=0.6 V)
    parts.append(build_box_symbol(
        "SY8388ARHC", "U", "SY8388ARHC",
        "Silergy SY8388ARHC 4-24 V 8 A 600 kHz FCCM synchronous buck w/ PG (QFN2.5x2.5-16, V_REF=0.6 V)",
        "TorusCore_A4:Silergy_QFN-16_2.5x2.5mm_P0.45mm_SY8388A",
        [("IN_2","2","power_in"),("IN_3","3","power_in"),("IN_4","4","power_in"),
         ("EN","9","input"),("MODE","8","input"),("ILMT","10","input"),("BYP","12","passive"),
         ("VCC","13","power_out"),("GND_6","6","power_in"),("GND_14","14","power_in"),("EPAD","17","power_in")],
        [("BS","1","passive"),("LX_5","5","power_out"),("LX_15","15","passive"),("LX_16","16","passive"),
         ("FB","11","input"),("PG","7","open_collector")],
        half_w=12.70,
    ))

    # Silergy SY8303AIC (TSOT23-8, 4.5-40 V 3 A, V_REF=0.6 V)
    parts.append(build_box_symbol(
        "SY8303AIC", "U", "SY8303AIC",
        "Silergy SY8303AIC 4.5-40 V 3 A synchronous buck (TSOT-23-8, V_REF=0.6 V)",
        "Package_TO_SOT_SMD:TSOT-23-8",
        [("IN","5","power_in"),("EN","8","input"),("FS","2","passive"),("GND_3","3","power_in"),("GND_4","4","power_in")],
        [("LX","6","power_out"),("BS","7","passive"),("FB","1","input")],
        half_w=10.16,
    ))

    # Diodes AP7361C-18Y5-13 (SOT-89-5, 1.8 V 1 A +/-1%, 75 dB PSRR, thermal tab = pin 2 GND, R_thJA 150 C/W on the minimum land: 0.25 A gives 0.38 W and 56 K)
    parts.append(build_box_symbol(
        "AP7361C_18Y5", "U", "AP7361C-18Y5-13",
        "Diodes AP7361C-18Y5-13 1.8 V 1 A +/-1% 75 dB PSRR LDO (SOT-89-5 thermal tab; EN abs max VIN+0.3V)",
        "TorusCore_A4:Diodes_SOT-89-5_AP7361C",
        [("IN","4","power_in"),("EN","1","input"),("GND","2","power_in")],
        [("OUT","5","power_out"),("NC","3","no_connect")],
        half_w=10.16,
    ))

    # TI TMUXHS4212RKSR (20-pin VQFN RKS 2.5x4.5 mm, 16 Gbps 11 GHz 2:1 diff mux, retained under D-28 zero-degradation lock)
    parts.append(build_box_symbol(
        "TMUXHS4212RKS", "U", "TMUXHS4212RKSR",
        "TI TMUXHS4212RKSR 16 Gbps 11 GHz 2-ch 2:1 passive diff mux (SLASEP7A, VQFN-20 RKS, D-28 retained; RSVD1/2 tied to VCC)",
        "TorusCore_A4:TI_VQFN-20_RKS_TMUXHS4212",
        [("A0p","3","bidirectional"),("A0n","4","bidirectional"),("A1p","7","bidirectional"),("A1n","8","bidirectional"),
         ("SEL","9","input"),("OEn","2","input"),("RSVD1","1","input"),("RSVD2","10","input"),("VCC","6","power_in")],
        [("B0p","19","bidirectional"),("B0n","18","bidirectional"),("B1p","17","bidirectional"),("B1n","16","bidirectional"),
         ("C0p","15","bidirectional"),("C0n","14","bidirectional"),("C1p","13","bidirectional"),("C1n","12","bidirectional"),
         ("GND_5","5","power_in"),("GND_11","11","power_in"),("GND_20","20","power_in"),("EPAD","21","power_in")],
        half_w=12.70,
    ))

    # NXP PCA9543APW (14-pin TSSOP)
    parts.append(build_box_symbol(
        "PCA9543APW", "U", "PCA9543APW",
        "NXP PCA9543A 2-ch I2C switch for dual fixed-0x50 SFP+ EEPROMs (TSSOP-14)",
        "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
        [("VCC","14","power_in"),("SCL","12","input"),("SDA","13","bidirectional"),("RESET","3","input"),("INT","11","output"),("A0","1","input"),("A1","2","input")],
        [("SC0","6","bidirectional"),("SD0","5","bidirectional"),("INT0","4","input"),("SC1","10","bidirectional"),("SD1","9","bidirectional"),("INT1","8","input"),("GND","7","power_in")],
        half_w=12.70,
    ))

    # NXP PCA9535PW (24-pin TSSOP)
    parts.append(build_box_symbol(
        "PCA9535PW", "U", "PCA9535PW",
        "NXP PCA9535 16-bit I2C GPIO expander for SFP+ sideband & mux select (TSSOP-24)",
        "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
        [("VCC","24","power_in"),("SCL","22","input"),("SDA","23","bidirectional"),("INT","1","output"),("A0","21","input"),("A1","2","input"),("A2","3","input"),("GND","12","power_in")]
        + [(f"P0{i}", str(4+i), "bidirectional") for i in range(4)],
        [(f"P0{i}", str(4+i), "bidirectional") for i in range(4, 8)]
        + [(f"P1{i}", str(13+i), "bidirectional") for i in range(8)],
        half_w=12.70,
    ))

    # Nexperia 74LVC2G07GW (SC-88 / SOT-363-6, dual open-drain 5.5 V tolerant I_OFF buffer)
    parts.append(build_box_symbol(
        "74LVC2G07GW", "U", "74LVC2G07GW",
        "Nexperia 74LVC2G07GW dual open-drain buffer (5.5 V tolerant, I_OFF partial-power-down, SC-88 / SOT-363-6)",
        "Package_TO_SOT_SMD:SOT-363_SC-70-6",
        [("1A","1","input"),("2A","3","input"),("VCC","5","power_in"),("GND","2","power_in")],
        [("1Y","6","open_collector"),("2Y","4","open_collector")],
        half_w=10.16,
    ))

    # NXP PCA9306DC (8-pin VSSOP)
    parts.append(build_box_symbol(
        "PCA9306DC", "U", "PCA9306DC",
        "NXP PCA9306 1.8V <-> 3.3V dual bidirectional I2C translator (VSSOP-8)",
        "Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
        [("VREF1","2","power_in"),("SCL1","3","bidirectional"),("SDA1","4","bidirectional"),("GND","1","power_in")],
        [("VREF2","7","passive"),("EN","8","input"),("SCL2","6","bidirectional"),("SDA2","5","bidirectional")],
        half_w=10.16,
    ))

    # Semtech RClamp0524P (USON-10 / SLP2510P8, true flow-through ultra-low-C ESD array)
    parts.append(build_box_symbol(
        "RClamp0524P", "D", "RClamp0524P",
        "Semtech RClamp0524P 4-ch ultra-low-C (0.3 pF) true flow-through ESD array (SLP2510P8 / USON-10)",
        "Package_SON:USON-10_2.5x1.0mm_P0.5mm",
        [("IO1_IN","1","passive"),("IO2_IN","2","passive"),("IO3_IN","4","passive"),("IO4_IN","5","passive"),("GND_3","3","power_in")],
        [("IO1_OUT","10","passive"),("IO2_OUT","9","passive"),("IO3_OUT","7","passive"),("IO4_OUT","6","passive"),("GND_8","8","power_in")],
        half_w=10.16,
    ))

    # DLW21SN900SQ2L (0805 4-pin 90 Ohm CM choke)
    parts.append(build_box_symbol(
        "DLW21SN900SQ2L", "FL", "DLW21SN900SQ2L",
        "Murata 0805 90 Ohm @ 100 MHz USB 2.0 CM choke (330 mA, 350 mOhm)",
        "TorusCore_A4:Murata_DLW21SN_0805_4P",
        [("1_IN_P","1","passive"),("4_IN_N","4","passive")],
        [("2_OUT_P","2","passive"),("3_OUT_N","3","passive")],
        half_w=7.62,
    ))

    # SGMicro SGM7227YMS10G/TR (MSOP-10, 2:1 USB 2.0 HS switch, pin-compatible with onsemi FSUSB42MUX; 3x for 4:1 tree)
    parts.append(build_box_symbol(
        "SGM7227YMS10G", "U", "SGM7227YMS10G/TR",
        "SGMicro SGM7227YMS10G/TR 2:1 USB 2.0 high-speed switch (MSOP-10, pin-compatible with onsemi FSUSB42MUX)",
        "Package_SO:MSOP-10_3x3mm_P0.5mm",
        [("VCC","1","power_in"),("S","2","input"),("D+","3","bidirectional"),("D-","4","bidirectional"),("OE#","10","input")],
        [("HSD1+","7","bidirectional"),("HSD1-","6","bidirectional"),("HSD2+","9","bidirectional"),("HSD2-","8","bidirectional"),("GND","5","power_in")],
        half_w=10.16,
    ))

    # Nexperia 74CBTLV3253PW (16-pin TSSOP - Dual 4:1 UART Mux!)
    parts.append(build_box_symbol(
        "74CBTLV3253PW", "U", "74CBTLV3253PW",
        "Nexperia 74CBTLV3253PW dual 4:1 FET bus switch for 4x SOM UART0 mux (TSSOP-16)",
        "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
        [("VCC","16","power_in"),("S0","14","input"),("S1","2","input"),("1OE#","1","input"),("2OE#","15","input"),("1A","7","bidirectional"),("2A","9","bidirectional"),("GND","8","power_in")],
        [("1B1","6","bidirectional"),("1B2","5","bidirectional"),("1B3","4","bidirectional"),("1B4","3","bidirectional"),
         ("2B1","10","bidirectional"),("2B2","11","bidirectional"),("2B3","12","bidirectional"),("2B4","13","bidirectional")],
        half_w=10.16,
    ))

    # SFF-TA-1016 MCIO 4i 38P RA (Amphenol G97R21312HR)
    mcio_sig = {
        "A1":"GND","A2":"PERp0","A3":"PERn0","A4":"GND","A5":"PERp1","A6":"PERn1","A7":"GND","A8":"BP_TYPE","A9":"SDOUT","A10":"GND",
        "A11":"REFCLK_DP","A12":"REFCLK_DN","A13":"GND","A14":"PERp2","A15":"PERn2","A16":"GND","A17":"PERp3","A18":"PERn3","A19":"GND",
        "B1":"GND","B2":"PETp0","B3":"PETn0","B4":"GND","B5":"PETp1","B6":"PETn1","B7":"GND","B8":"2W_CLK","B9":"2W_DATA","B10":"GND",
        "B11":"PERST#","B12":"CBL_DET#","B13":"GND","B14":"PETp2","B15":"PETn2","B16":"GND","B17":"PETp3","B18":"PETn3","B19":"GND",
    }
    ml = [(mcio_sig[f"A{i}"], f"A{i}", "passive") for i in range(1, 20)]
    mr = [(mcio_sig[f"B{i}"], f"B{i}", "passive") for i in range(1, 20)] + [("SHIELD","SH","passive")]
    parts.append(build_box_symbol(
        "MCIO_4i_38P_G97R21312HR", "J", "G97R21312HR",
        "Amphenol SFF-TA-1016 Right-Angle MCIO 4i 38-pin (360-deg L1 shell bond)",
        "TorusCore_A4:Amphenol_MCIO_4i_RA_G97R21312HR", ml, mr, half_w=12.70
    ))

    # SFP+ 1x2 Ganged 40P (SFF-8431 standard 20P x2 + CHASSIS_GND cage)
    sfp_names = [
        ("VeeT_1","1","power_in"),("TxFault","2","output"),("TxDis","3","input"),("SDA","4","bidirectional"),
        ("SCL","5","input"),("ModAbs","6","output"),("RS0","7","input"),("RxLos","8","output"),
        ("RS1","9","input"),("VeeR_10","10","power_in"),("VeeR_11","11","power_in"),("RD-","12","output"),
        ("RD+","13","output"),("VeeR_14","14","power_in"),("VccR","15","power_in"),("VccT","16","power_in"),
        ("VeeT_17","17","power_in"),("TD+","18","input"),("TD-","19","input"),("VeeT_20","20","power_in"),
    ]
    sfp_l = [(f"P0_{n}", f"A{p}", t) for n, p, t in sfp_names] + [("CAGE_SHIELD","SH","power_in")]
    sfp_r = [(f"P1_{n}", f"B{p}", t) for n, p, t in sfp_names]
    parts.append(build_box_symbol(
        "SFP_Plus_1x2_40P_SFF8431", "J", "UMAX7212401+2x1888247-1",
        "SFF-8431 1x2 ganged SFP+ 10GbE: UMAX UMAX7212401 press-fit cage (CHASSIS_GND) + 2x TE 1888247-1 20P SMT connectors",
        "TorusCore_A4:SFP_Plus_1x2_UMAX7212401_TE_1888247-1", sfp_l, sfp_r, half_w=15.24
    ))

    # 12V-2x6 CEM 5.1 (Molex 219116-0161) - passive multi-pin power contacts; S1=CARD_PWR_STABLE, S2=CARD_CBL_PRES#, S3=SENSE0, S4=SENSE1
    parts.append(build_box_symbol(
        "Conn_12V_2x6_219116", "J", "219116-0161",
        "Molex 219116 12V-2x6 RA power connector, 9.5 A per contact (CEM 5.1: S1=CARD_PWR_STABLE, S2=CARD_CBL_PRES#, S3=SENSE0, S4=SENSE1).",
        "TorusCore_A4:Molex_12V-2x6_RA_219116",
        [(f"+12V_{i}", str(i), "passive") for i in range(1, 7)] + [("CARD_PWR_STABLE","S1","passive"),("CARD_CBL_PRES#","S2","passive")],
        [(f"GND_{i}", str(i+6), "passive") for i in range(1, 7)] + [("SENSE0","S3","output"),("SENSE1","S4","output")],
        half_w=12.70,
    ))

    # Micro-Fit+ 6P RA (Molex 212528-0600)
    parts.append(build_box_symbol(
        "Conn_MicroFitPlus_6P_212528", "J", "212528-0600",
        "Molex Micro-Fit+ 212528-0600, 2x3 RA 3.00 mm pitch (3x +12V, 3x GND, 10.6 A per contact with 16 AWG = 31.8 A)",
        "TorusCore_A4:Molex_MicroFitPlus_6P_RA_212528-0600",
        [("+12V_1","1","passive"),("+12V_2","2","passive"),("+12V_3","3","passive")],
        [("GND_4","4","passive"),("GND_5","5","passive"),("GND_6","6","passive")],
        half_w=10.16,
    ))

    # M.2 Key-M socket 3 (PCIe x1 used, every GND and 3.3 V contact bonded, MP = solder pegs + SMT standoff)
    m2_l = [("GND_1","1","power_in"),("3V3_2","2","power_in"),("GND_3","3","power_in"),("3V3_4","4","power_in"),
            ("3V3_12","12","power_in"),("3V3_14","14","power_in"),("3V3_16","16","power_in"),("3V3_18","18","power_in"),
            ("GND_9","9","power_in"),("GND_15","15","power_in"),("GND_21","21","power_in"),("GND_27","27","power_in"),("GND_33","33","power_in"),
            ("GND_39","39","power_in"),("PERn0","41","output"),("PERp0","43","output"),("GND_45","45","power_in"),
            ("PETn0","47","input"),("PETp0","49","input"),("GND_51","51","power_in")]
    m2_r = [("PERST#","50","input"),("CLKREQ#","52","passive"),("PEWAKE#","54","output"),
            ("REFCLKn","53","input"),("REFCLKp","55","input"),("GND_57","57","power_in"),
            ("3V3_70","70","power_in"),("3V3_72","72","power_in"),("3V3_74","74","power_in"),
            ("GND_71","71","power_in"),("GND_73","73","power_in"),("GND_75","75","power_in"),("PEDET","69","output"),("MOUNT","MP","power_in")]
    parts.append(build_box_symbol(
        "M2_KeyM_2230_NVMe", "J", "1-2199230-6",
        "TE 1-2199230-6 M.2 Key-M receptacle 67P H4.2 + Wurth 9774025243R M2x2.5 SMT standoff at 2230 (PCIe 3.0 x1 on A256S PHY3)",
        "TorusCore_A4:TE_1-2199230-6_M.2_KeyM_2230", m2_l, m2_r, half_w=12.70
    ))

    # PCIe CEM x16 Edge Finger (x4 host upstream + isolated +12V_SLOT + +3V3_AUX + REFCLK + PERST#)
    pcie_l = [
        ("PRSNT1#","A1","passive"),("+12V_A2","A2","passive"),("+12V_A3","A3","passive"),("GND_A4","A4","passive"),
        ("TCK","A5","no_connect"),("TDI","A6","no_connect"),("TDO","A7","no_connect"),("TMS","A8","no_connect"),
        ("+3V3_A9","A9","passive"),("+3V3_A10","A10","passive"),("PERST#","A11","output"),("GND_A12","A12","passive"),
        ("REFCLK+","A13","output"),("REFCLK-","A14","output"),("GND_A15","A15","passive"),
        ("PERp0","A16","output"),("PERn0","A17","output"),("GND_A18","A18","passive"),
        ("PERp1","A21","output"),("PERn1","A22","output"),("PERp2","A25","output"),("PERn2","A26","output"),
        ("PERp3","A29","output"),("PERn3","A30","output"),("GND_A32","A32","passive"),
    ]
    pcie_r = [
        ("+12V_B1","B1","passive"),("+12V_B2","B2","passive"),("+12V_B3","B3","passive"),("GND_B4","B4","passive"),
        ("SMCLK","B5","bidirectional"),("SMDAT","B6","bidirectional"),("GND_B7","B7","passive"),
        ("+3V3_B8","B8","passive"),("TRST#","B9","no_connect"),("+3V3_AUX","B10","passive"),("WAKE#","B11","bidirectional"),
        ("RSVD_B12","B12","no_connect"),("GND_B13","B13","passive"),
        ("PETp0","B14","bidirectional"),("PETn0","B15","bidirectional"),("GND_B16","B16","passive"),("PRSNT2#_x1","B17","passive"),
        ("PETp1","B19","bidirectional"),("PETn1","B20","bidirectional"),("PETp2","B23","bidirectional"),("PETn2","B24","bidirectional"),
        ("PETp3","B27","bidirectional"),("PETn3","B28","bidirectional"),("PRSNT2#_x4","B31","passive"),("PRSNT2#_x16","B81","passive"),
    ]
    parts.append(build_box_symbol(
        "PCIe_CEM_x16_EdgeFinger", "J", "PCIe_CEM_x16",
        "PCIe CEM 5.1 x16 edge finger (x4 active upstream lanes to PI7C9X3G808GP; isolated +12V_SLOT)",
        "TorusCore_A4:PCIe_CEM_x16_EdgeFinger", pcie_l, pcie_r, half_w=15.24
    ))

    # Unit 1: PHY0 (PCIe Gen 3 x1 EP used on lane 0; lanes 1..3 NC) - snap REFCLK
    parts.append(build_box_symbol(
        "USB_C_Debug_16P", "J", "USB4105-GF-A",
        "GCT USB4105-GF-A USB Type-C 16P debug receptacle (USB 2.0 + 5.1k CC1/CC2, shell to CHASSIS_GND)",
        "TorusCore_A4:GCT_USB4105-GF-A_16P",
        [("GND_A1","A1","power_in"),("VBUS_A4","A4","passive"),("CC1","A5","bidirectional"),("D+_A6","A6","bidirectional"),("D-_A7","A7","bidirectional"),("SBU1","A8","bidirectional"),("VBUS_A9","A9","passive"),("GND_A12","A12","power_in")],
        [("GND_B1","B1","power_in"),("VBUS_B4","B4","passive"),("CC2","B5","bidirectional"),("D+_B6","B6","bidirectional"),("D-_B7","B7","bidirectional"),("SBU2","B8","bidirectional"),("VBUS_B9","B9","passive"),("GND_B12","B12","power_in"),("SHIELD","SH","power_in")],
        half_w=10.16,
    ))

    parts.append(build_passive_symbols())
    parts.append(")\n")
    (LIB_DIR / "TorusCore_A4.kicad_sym").write_text("".join(parts), encoding="utf-8")


# ---------------- FOOTPRINT GENERATORS ----------------

def fp_hdr(name: str, descr: str, attr: str = "smd") -> str:
    return (
        f'(footprint "{name}" (version {FP_VER}) (generator "toruscore_a4_build_libraries")\n'
        f'\t(layer "F.Cu")\n'
        f'\t(descr "{descr}")\n'
        f'\t(attr {attr})\n'
        f'\t(property "Reference" "REF**" (at 0 -2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
        f'\t(property "Value" "{name}" (at 0 2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
    )


def fp_rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float = 0.05) -> str:
    return (
        f'\t(fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
        f' (stroke (width {w:.3f}) (type solid)) (fill none) (layer "{layer}"))\n'
    )


def pad_smd(num: str, x: float, y: float, w: float, h: float, layers: str = '"F.Cu" "F.Paste" "F.Mask"', shape: str = "roundrect", extra: str = "") -> str:
    rr = " (roundrect_rratio 0.15)" if shape == "roundrect" else ""
    return f'\t(pad "{num}" smd {shape} (at {x:.3f} {y:.3f}) (size {w:.3f} {h:.3f}) (layers {layers}){rr}{extra})\n'


def pad_thru(num: str, x: float, y: float, sx: float, sy: float, drill: float, shape: str = "circle") -> str:
    return f'\t(pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {sx:.3f} {sy:.3f}) (drill {drill:.3f}) (layers "*.Cu" "*.Mask"))\n'


def pad_npth(num: str, x: float, y: float, drill: float) -> str:
    return f'\t(pad "{num}" np_thru_hole circle (at {x:.3f} {y:.3f}) (size {drill:.3f} {drill:.3f}) (drill {drill:.3f}) (layers "*.Cu" "*.Mask"))\n'


def pad_epad_crosshatch(num: str, w: float, h: float, nx: int, ny: int, fill_ratio: float = 0.60) -> str:
    """Exposed pad with full F.Cu/F.Mask plus nx x ny cross-hatched F.Paste panes (~60% coverage)."""
    out = [pad_smd(num, 0.0, 0.0, w, h, '"F.Cu" "F.Mask"', "rect")]
    scale = math.sqrt(fill_ratio)
    cell_w = w / nx
    cell_h = h / ny
    pw = round(cell_w * scale, 3)
    ph = round(cell_h * scale, 3)
    for ix in range(nx):
        cx = -w / 2.0 + (ix + 0.5) * cell_w
        for iy in range(ny):
            cy = -h / 2.0 + (iy + 0.5) * cell_h
            out.append(pad_smd("", cx, cy, pw, ph, '"F.Paste"', "rect"))
    return "".join(out)


# ---------------------------------------------------------------------------
# A256S SOM geometry, measured on the official Axera model 3D_8860SOM_3106B_202612181730.step (MIT).
# Frame: SOM bottom-left corner = (0, 0), X right, Y up, mm. The five M3 holes match within 0.005 mm.
# ---------------------------------------------------------------------------
SOM_SOCKET_H = 1.00  # LPCAMM2 socket body height, carrier top to SOM bottom
SOM_PCB_H = 1.60
# Contacts, post holes, screw holes and the four slots C1 to C4 follow the Axera drawing A256S_3106B_TOP_DDR_R4 (carrier, top view).
SOM_PAD_D = 0.56
SOM_COL_X = [round(5.903 + 1.38 * i, 3) for i in range(23)] + [round(41.783 + 1.38 * i, 3) for i in range(23)]
SOM_ROW_Y = {r: round(74.027 - i, 3) for i, r in enumerate(["A", "B", "C", "D", "E", "F", "G", "_1", "_2", "H", "J", "K", "L", "M", "N", "P"]) if r[0] != "_"}
SOM_NC_CONTACTS = {
    67.027: [SOM_COL_X[i] for i in (0, 2, 10, 12, 20, 22, 23, 25, 33, 35, 43, 45)],
    66.027: [SOM_COL_X[i] for i in (0, 1, 9, 11, 21, 24, 34, 36, 44, 45)],
}
# x, y, diameter: three holes through the connector, two at the lower edge (M2.5 screw, 1.0 mm spacer instead of the SMT nut of Axera)
SOM_M3_HOLES = [(2.64, 66.50, 3.60), (39.00, 66.50, 3.60), (75.36, 66.50, 3.60), (3.50, 3.50, 3.20), (74.50, 3.50, 3.20)]
SOM_POST_HOLES = [(2.64, 59.30, 2.00), (38.50, 73.70, 2.20), (75.36, 59.30, 2.40)]
SOM_WINDOW_R = 1.0
# (tag, x1, y1, x2, y2): body outline of the bottom part plus 0.6 mm per side
SOM_WINDOWS = [
    ("DRAM_SW", 7.68, 12.77, 21.28, 28.97),
    ("DRAM_NW", 7.68, 32.72, 21.28, 48.92),
    ("DRAM_SE", 57.43, 12.77, 71.03, 28.97),
    ("DRAM_NE", 57.43, 32.72, 71.03, 48.92),
    ("SOT23_8", 38.78, 47.79, 41.58, 51.99),
    ("WSON8", 44.66, 1.97, 53.86, 9.17),
    # Slots C1 to C4 of the Axera drawing, 11.0 x 5.0 mm, 0.1 to 0.2 mm taller here because of the larger corner radius
    ("C3", 24.69, 16.50, 35.69, 21.71),
    ("C1", 24.69, 40.00, 35.69, 45.24),
    ("C4", 43.15, 16.50, 54.15, 21.71),
    ("C2", 43.15, 40.00, 54.15, 45.24),
]
# STEP frame: SOM bottom face at Z = -1.637, five M3 holes fitted by least squares
SOM_STEP_OFFSET = (18.297, 60.979, 2.650)  # Seat the STEP socket base on copper


def write_fp(name: str, body: str, model: str | None = None,
             offset: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    ox, oy, oz = offset
    model_blk = (
        f'\t(model "${{KIPRJMOD}}/../libraries/TorusCore_A4.3dshapes/{model or name}.step"\n'
        f'\t\t(offset (xyz {ox:g} {oy:g} {oz:g}))\n'
        f'\t\t(scale (xyz 1 1 1))\n'
        f'\t\t(rotate (xyz 0 0 0))\n'
        f'\t)\n'
    )
    (FP_DIR / f"{name}.kicad_mod").write_text(body + model_blk + ")\n", encoding="utf-8")


def fp_round_window(x1: float, y1: float, x2: float, y2: float, r: float) -> str:
    """Closed rounded rectangle on Edge.Cuts (KiCad Y-down coordinates)."""
    k = r * (1.0 - math.sqrt(0.5))
    st = '(stroke (width 0.05) (type solid)) (layer "Edge.Cuts")'
    out = []
    for ax, ay, bx, by in ((x1 + r, y1, x2 - r, y1), (x2, y1 + r, x2, y2 - r), (x2 - r, y2, x1 + r, y2), (x1, y2 - r, x1, y1 + r)):
        out.append(f'\t(fp_line (start {ax:.3f} {ay:.3f}) (end {bx:.3f} {by:.3f}) {st})\n')
    for (sx, sy), (mx, my), (ex, ey) in (
        ((x2 - r, y1), (x2 - k, y1 + k), (x2, y1 + r)),
        ((x2, y2 - r), (x2 - k, y2 - k), (x2 - r, y2)),
        ((x1 + r, y2), (x1 + k, y2 - k), (x1, y2 - r)),
        ((x1, y1 + r), (x1 + k, y1 + k), (x1 + r, y1)),
    ):
        out.append(f'\t(fp_arc (start {sx:.3f} {sy:.3f}) (mid {mx:.3f} {my:.3f}) (end {ex:.3f} {ey:.3f}) {st})\n')
    return "".join(out)


def generate_ti_footprints() -> None:
    """TI package drawings, component side. Dimensions in mm."""
    copper = '"F.Cu" "F.Mask"'
    paste = '"F.Paste"'
    full = '"F.Cu" "F.Paste" "F.Mask"'

    def pad(number, x, y, w, h, layers=full, extension=None):
        # The TI drawings specify R0.05. Keep four decimals for RQP offsets.
        margin = ' (solder_mask_margin 0.025)' if layers != paste else ''
        start = f'\t(pad "{number}" smd'
        pos = f'(at {x:.4f} {y:.4f})'
        if extension is None:
            shape = f'roundrect {pos} (size {w:g} {h:g}) (layers {layers}) (roundrect_rratio {0.05/min(w,h):.8f})'
        else:
            # One connected pad, with a second rounded rectangle relative to its center.
            shape = (f'custom {pos} (size 0.1 0.1) (layers {layers})'
                     ' (options (clearance outline) (anchor rect)) (primitives')
            for cx, cy, width, height in ((0, 0, w, h), extension):
                dx, dy = width/2 - 0.05, height/2 - 0.05
                shape += (f' (gr_rect (start {cx-dx:.4f} {cy-dy:.4f})'
                          f' (end {cx+dx:.4f} {cy+dy:.4f}) (width 0.1) (fill yes))')
            shape += ')'
        body.append(f'{start} {shape}{margin})\n')

    # RQP0026A, 4225325/B. Four L-shaped corner contacts and split paste on the power pins.
    name = "TI_VQFN-HR-26_RQP_TPS259850"
    body = [fp_hdr(name, "TI RQP0026A 5.0x4.5 mm, 4225325/B"),
            fp_rect(-2.95, -2.7, 2.95, 2.7, "F.CrtYd"),
            fp_rect(-2.5, -2.25, 2.5, 2.25, "F.Fab", 0.12)]
    for p, sx, sy in ((1, -1, -1), (9, -1, 1), (14, 1, 1), (22, 1, -1)):
        pad(p, sx*2.35, sy*1.7, 0.70, 0.40, copper, (-sx*0.175, sy*0.275, 0.35, 0.95))
        pad("", sx*2.35, sy*1.675, 0.70, 0.35, paste, (-sx*0.175, sy*0.3, 0.35, 0.95))
    for i in range(7):
        pad(2+i, -2.35, -1.2+i*0.4, 0.70, 0.20)
        pad(15+i, 2.35, 1.2-i*0.4, 0.70, 0.20)
    for i in range(4):
        for p, x, sy in ((10+i, -1.5825+i*0.905, 1), (23+i, 1.5825-i*0.905, -1)):
            pad(p, x, sy*1.125, 0.25, 2.65, copper)
            for y in (0.4125, 1.8375):
                pad("", x, sy*y, 0.21, 1.225, paste)
    write_fp(name, "".join(body))

    # RWW0021A, 4223950/C. PGND 11 to 18 have a common 0.35 mm wide inner spine.
    name = "TI_VQFN-HR-21_RWW_TPS548B28"
    body = [fp_hdr(name, "TI RWW0021A 3.0x4.0 mm, 4223950/C"),
            fp_rect(-1.95, -2.45, 1.95, 2.45, "F.CrtYd"),
            fp_rect(-1.5, -2, 1.5, 2, "F.Fab", 0.12)]
    for i, y in enumerate((-1.7, -1.2, -0.8, -0.4, 0, 0.4, 0.8, 1.2, 1.7)):
        h = 0.30 if i in (0, 8) else 0.20
        pad(1+i, -1.35, y, 0.70, h)
        spine = (-0.175, -1.425, 0.35, 3.15) if i == 8 else None
        pad(19-i, 1.35, y, 0.70, h, extension=spine)
    for p, x, sy in ((10, -0.3, 1), (20, 0.3, -1), (21, -0.3, -1)):
        pad(p, x, sy*1.25, 0.30, 1.90, copper)
        for y in (0.725, 1.775):
            pad("", x, sy*y, 0.30, 0.85, paste)
    write_fp(name, "".join(body))

    # RKS0020A, 4222490/B. Both ends have two pins. The center pad is grounded.
    name = "TI_VQFN-20_RKS_TMUXHS4212"
    body = [fp_hdr(name, "TI RKS0020A 2.5x4.5 mm, 4222490/B"),
            fp_rect(-1.7, -2.7, 1.7, 2.7, "F.CrtYd"),
            fp_rect(-1.25, -2.25, 1.25, 2.25, "F.Fab", 0.12)]
    for i in range(8):
        pad(2+i, -1.15, -1.75+i*0.5, 0.60, 0.24)
        pad(19-i, 1.15, -1.75+i*0.5, 0.60, 0.24)
    for p, x, y in ((1, -0.25, -2.15), (20, 0.25, -2.15), (10, -0.25, 2.15), (11, 0.25, 2.15)):
        pad(p, x, y, 0.24, 0.60)
    pad(21, 0, 0, 1.00, 3.00, copper)
    for y in (-0.76, 0.76):
        pad("", 0, y, 0.95, 1.31, paste)
    write_fp(name, "".join(body))


def generate_footprints() -> None:
    if FP_DIR.exists():
        shutil.rmtree(FP_DIR)
    FP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Axera A256S LPCAMM2 644-pin (78x78 mm), measured on the official Axera STEP (see SOM_* tables above).
    # Origin at SOM bottom-left (0, 0) in KiCad coords (Y grows DOWN -> top edge at y=-78, bottom at y=0)
    body = [fp_hdr("Axera_A256S_LPCAMM2_644P", "Axera A256S 78x78 mm 644-pin LPCAMM2 compression footprint, 1.00 mm socket, carrier windows for bottom parts (NO F.Paste!)")]
    body.append(fp_rect(0.0, -78.0, 78.0, 0.0, "F.CrtYd", 0.05))
    body.append(fp_rect(0.0, -78.0, 78.0, 0.0, "F.Fab", 0.12))
    for r, ry in SOM_ROW_Y.items():
        for c, cx in enumerate(SOM_COL_X, start=1):
            body.append(pad_smd(f"{r}{c}", cx, -ry, SOM_PAD_D, SOM_PAD_D, '"F.Cu" "F.Mask"', "circle"))
    # 22 socket contacts in the two NC rows: function undocumented, so they land on isolated unnumbered pads
    for ry, xs in SOM_NC_CONTACTS.items():
        for cx in xs:
            body.append(pad_smd("", cx, -ry, SOM_PAD_D, SOM_PAD_D, '"F.Cu" "F.Mask"', "circle"))
    for hx, hy, hd in SOM_M3_HOLES:
        body.append(pad_npth("", hx, -hy, hd))
    for hx, hy, hd in SOM_POST_HOLES:
        body.append(pad_npth("", hx, -hy, hd))
    # Through windows (Edge.Cuts) for bottom parts that do not fit under the 1.00 mm socket height
    for _tag, x1, y1, x2, y2 in SOM_WINDOWS:
        body.append(fp_round_window(x1, -y2, x2, -y1, SOM_WINDOW_R))
    write_fp(
        "Axera_A256S_LPCAMM2_644P", "".join(body),
        model="Axera_A256S_Official_3106B", offset=SOM_STEP_OFFSET,  # module with its compression connector
    )

    # 2. Diodes PI7C9X3G808GP 196-HFCBGA (15x15 mm, 14x14, 1.00 mm pitch, DS43471 Fig 14-1: 0.63 Cu / 0.48 mask!)
    rows14 = ["A","B","C","D","E","F","G","H","J","K","L","M","N","P"]
    body = [fp_hdr("Diodes_HFCBGA-196_15x15mm_14x14_P1.0mm", "Diodes 196-HFCBGA 15x15 mm 1.00 mm pitch (DS43471 Fig 14-1: 0.63 mm Cu, 0.48 mm mask SMD)")]
    body.append(fp_rect(-7.75, -7.75, 7.75, 7.75, "F.CrtYd", 0.05))
    body.append(fp_rect(-7.50, -7.50, 7.50, 7.50, "F.Fab", 0.12))
    for ri, r in enumerate(rows14):
        for ci in range(14):
            c = ci + 1
            x = -6.5 + ci * 1.0
            y = -6.5 + ri * 1.0
            # SMD opening per DS43471 Fig 14-1: 0.63 mm Cu pad, -0.075 mm mask expansion -> 0.48 mm opening
            body.append(pad_smd(f"{r}{c}", x, y, 0.63, 0.63, '"F.Cu" "F.Paste" "F.Mask"', "circle", " (solder_mask_margin -0.075)"))
    write_fp("Diodes_HFCBGA-196_15x15mm_14x14_P1.0mm", "".join(body))

    # 3. Diodes PI6CB33802 48-TQFN (6x6 mm, 0.4 mm pitch, EPAD with 3x3 cross-hatch 60% paste)
    body = [fp_hdr("Diodes_TQFN-48_6x6mm_P0.4mm_EP", "Diodes 48-TQFN 6x6 mm 0.4 mm pitch w/ 3x3 60% cross-hatch EPAD paste (DS41289)")]
    body.append(fp_rect(-3.4, -3.4, 3.4, 3.4, "F.CrtYd", 0.05))
    body.append(fp_rect(-3.0, -3.0, 3.0, 3.0, "F.Fab", 0.12))
    for i in range(12):
        off = -2.2 + i * 0.4
        body.append(pad_smd(str(1 + i), -2.95, off, 0.80, 0.22))
        body.append(pad_smd(str(13 + i), off, 2.95, 0.22, 0.80))
        body.append(pad_smd(str(25 + i), 2.95, -off, 0.80, 0.22))
        body.append(pad_smd(str(37 + i), -off, -2.95, 0.22, 0.80))
    body.append(pad_epad_crosshatch("49", 4.10, 4.10, 3, 3, 0.60))
    write_fp("Diodes_TQFN-48_6x6mm_P0.4mm_EP", "".join(body))

    # 4. Amphenol G97R21312HR Right-Angle MCIO 4i 38-pin (0.60 mm pitch, 19x2 rows + 360-deg shell bond)
    body = [fp_hdr("Amphenol_MCIO_4i_RA_G97R21312HR", "SFF-TA-1016 RA MCIO 4i 38P 0.60 mm pitch (~6.0 mm mated Z)")]
    body.append(fp_rect(-11.0, -7.0, 11.0, 7.0, "F.CrtYd", 0.05))
    body.append(fp_rect(-10.2, -6.2, 10.2, 6.2, "F.Fab", 0.12))
    for i in range(19):
        x = -5.4 + i * 0.60
        body.append(pad_smd(f"A{i+1}", x, 2.2, 0.35, 1.35))
        body.append(pad_smd(f"B{i+1}", x, -2.2, 0.35, 1.35))
    # Unmasked shell ground hold-down pads (360-deg bond to L1 GND)
    for sx in (-8.5, 8.5):
        body.append(pad_smd("SH", sx, 0.0, 2.4, 5.2, '"F.Cu" "F.Paste" "F.Mask"', "rect"))
    body.append(pad_npth("", -7.0, 4.8, 1.50))
    body.append(pad_npth("", 7.0, 4.8, 1.10))
    write_fp("Amphenol_MCIO_4i_RA_G97R21312HR", "".join(body))

    # 5. 1x2 SFP+ press-fit cage UMAX UMAX7212401 + 2x TE 1888247-1 (SFF-8083 pads). The holes also fit TE 2007263-1
    # (drawing C-2007263 rev E1), TE 2007263-3 and Molex 74754-0210.
    # Origin = drawing datum A at x = 0, middle ground column at y = 0. Bezel faces -X.
    # The guide pins are at x = 35.4. The board must end 35.4 mm before them (x = 0.0, not more than 4.5 mm in front of
    # the first holes), or the lower springs of the cage hit the board. The bezel rear face sits 38.9 +/- 0.3 mm before them.
    body = [fp_hdr("SFP_Plus_1x2_UMAX7212401_TE_1888247-1", "1x2 SFP+ press-fit cage UMAX7212401 (same holes: TE 2007263-1, Molex 74754-0210) + 2x TE 1888247-1 20P SMT connectors. Board edge at x = 0 of this footprint", "through_hole")]
    body.append(fp_rect(-7.25, -15.35, 43.25, 15.35, "F.CrtYd", 0.05))
    body.append(fp_rect(-7.0, -14.7, 42.0, 14.7, "F.Fab", 0.12))
    for port, py in (("A", -7.125), ("B", 7.125)):
        for i in range(10):
            body.append(pad_smd(f"{port}{i+1}", 31.3, py - 3.4 + i * 0.80, 2.00, 0.50))
            body.append(pad_smd(f"{port}{i+11}", 39.5, py + 3.4 - i * 0.80, 2.00, 0.50))
        for yo in (-4.8, 4.8):
            body.append(pad_npth("", 35.4, py + yo, 1.55))
            body.append(pad_thru("SH", 41.6, py + yo, 1.50, 1.50, 0.95))
        body.append(pad_thru("SH", 41.6, py, 1.50, 1.50, 0.95))
        # Belly spring landing (chassis copper, no paste)
        body.append(pad_smd("SH", 22.6, py, 2.00, 12.05, '"F.Cu" "F.Mask"', "rect"))
    for cy_, big, small in ((-14.25, (4.5, 14.5, 24.5), (27.3, 32.0, 37.0)), (0.0, (), (9.5, 19.5, 29.5, 39.5)), (14.25, (9.5, 19.5, 29.5, 39.5), (27.3,))):
        for px in big:
            body.append(pad_thru("SH", px, cy_, 2.00, 2.00, 1.05, "rect"))
        for px in small:
            body.append(pad_thru("SH", px, cy_, 1.50, 1.50, 0.95))
    # Six tails in the floor of the cage (UMAX7212401 and TE 2007263-1)
    for px, py in ((4.5, -5.675), (4.5, 8.575), (19.5, -8.575), (19.5, -3.175), (19.5, 5.675), (19.5, 11.075)):
        body.append(pad_thru("SH", px, py, 2.00, 2.00, 1.05, "rect"))
    write_fp("SFP_Plus_1x2_UMAX7212401_TE_1888247-1", "".join(body))

    # 6. PCIe CEM x16 Edge Finger (164P, 1.00 mm pitch, A on B.Cu, B on F.Cu, exact Pin A1/B1 origin)
    short_b = {17, 31, 48, 81}
    short_a = {1}
    body = [fp_hdr("PCIe_CEM_x16_EdgeFinger", "PCIe CEM 4.0/5.0/5.1 x16 edge finger (1.00 mm pitch, Pin A1/B1 origin, 1.57 mm PCB, short PRSNT)")]
    body.append(fp_rect(-1.0, -5.0, 84.0, 3.6, "F.CrtYd", 0.05))
    for i in range(82):
        pin = i + 1
        # Notch gap between pin 11 and 12 (2.00 mm wider -> x_notch = 10.55..12.45, center 11.50)
        x = i * 1.00 + (2.00 if i >= 11 else 0.0)
        by, bh = (-0.50, 3.20) if pin in short_b else (0.00, 4.20)
        ay, ah = (-0.50, 3.20) if pin in short_a else (0.00, 4.20)
        body.append(pad_smd(f"B{pin}", x, by, 0.70, bh, '"F.Cu" "F.Mask"', "rect"))
        body.append(pad_smd(f"A{pin}", x, ay, 0.70, ah, '"B.Cu" "B.Mask"', "rect"))
    write_fp("PCIe_CEM_x16_EdgeFinger", "".join(body))

    # 7. Molex 219116 12V-2x6 RA (drawing 2191161161-SD). Origin = centre of the 12 power pins, plug side at -Y.
    # Front face and board edge are at y = -10.42. The housing goes 1.51 mm below the top of the board: the board needs
    # the notch of the drawing (12.30 mm wide, corner centres at x = +/-5.35, y = -5.82, R1.50, flat side at y = -4.47).
    # The notch is drawn in Edge.Cuts of the board.
    body = [fp_hdr("Molex_12V-2x6_RA_219116", "Molex 219116-0161 (tray) or 219116-1161 (tape) 12V-2x6 RA, drawing 2191161161-SD. The board needs the edge notch of the drawing", "through_hole")]
    body.append(fp_rect(-9.93, -10.92, 9.93, 2.80, "F.CrtYd", 0.05))
    body.append(fp_rect(-9.43, -10.42, 9.43, -0.51, "F.Fab", 0.12))
    for i in range(6):
        x = -7.5 + i * 3.00
        body.append(pad_thru(str(i + 1), x, -1.5, 1.60, 1.60, 1.05))
        body.append(pad_thru(str(i + 7), x, 1.5, 1.60, 1.60, 1.05))
    for i in range(4):
        body.append(pad_thru(f"S{i+1}", -3.0 + i * 2.0, -3.17, 1.10, 1.10, 0.60))
    write_fp("Molex_12V-2x6_RA_219116", "".join(body))

    # 8. Molex 212528-0600 Micro-Fit+ 2x3 RA with one plastic peg (drawing 2125280600-SD). Plug side at -Y, front face at y = -10.40.
    body = [fp_hdr("Molex_MicroFitPlus_6P_RA_212528-0600", "Molex 212528-0600 Micro-Fit+ 2x3 RA, 3.00 mm pitch, one peg (drawing 2125280600-SD)", "through_hole")]
    body.append(fp_rect(-5.43, -10.90, 5.43, 2.80, "F.CrtYd", 0.05))
    body.append(fp_rect(-4.925, -10.40, 4.925, -0.49, "F.Fab", 0.12))
    for i in range(3):
        x = -3.0 + i * 3.00
        body.append(pad_thru(str(i + 1), x, -1.5, 2.10, 2.10, 1.10))
        body.append(pad_thru(str(i + 4), x, 1.5, 2.10, 2.10, 1.10))
    body.append(pad_npth("", 0.0, -5.80, 3.00))
    write_fp("Molex_MicroFitPlus_6P_RA_212528-0600", "".join(body))

    generate_ti_footprints()

    # 11. Silergy SY8388ARHC, land pattern of AN_SY8388A page 20: 0.45 mm pitch, lands 0.80 x 0.25 mm,
    #     3.20 mm overall, centre land 0.70 x 0.80 mm, both lands at each corner chamfered
    smm = " (solder_mask_margin 0.01)"
    name = "Silergy_QFN-16_2.5x2.5mm_P0.45mm_SY8388A"
    body = [fp_hdr(name, "Silergy QFN2.5x2.5-16 0.45 mm pitch, one 66% paste window on the centre land")]
    body.append(fp_rect(-1.75, -1.75, 1.75, 1.75, "F.CrtYd", 0.05))
    body.append(fp_rect(-1.25, -1.25, 1.25, 1.25, "F.Fab", 0.12))
    corner = {1: "top_right", 4: "bottom_right", 5: "top_left", 8: "top_right",
              9: "bottom_left", 12: "top_left", 13: "bottom_right", 16: "bottom_left"}

    def sy_pad(n: int, x: float, y: float, w: float, h: float) -> str:
        if n in corner:
            return (f'\t(pad "{n}" smd roundrect (at {x:.3f} {y:.3f}) (size {w:.3f} {h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask")'
                    f' (roundrect_rratio 0) (chamfer_ratio 0.5) (chamfer {corner[n]}){smm})\n')
        return pad_smd(str(n), x, y, w, h, extra=smm)

    for i in range(4):
        off = -0.675 + i * 0.45
        body.append(sy_pad(1 + i, -1.20, off, 0.80, 0.25))
        body.append(sy_pad(5 + i, off, 1.20, 0.25, 0.80))
        body.append(sy_pad(9 + i, 1.20, -off, 0.80, 0.25))
        body.append(sy_pad(13 + i, -off, -1.20, 0.25, 0.80))
    body.append(pad_smd("17", 0.0, 0.0, 0.70, 0.80, '"F.Cu" "F.Mask"', "rect"))
    body.append(pad_smd("", 0.0, 0.0, 0.56, 0.66, '"F.Paste"', "rect"))
    write_fp(name, "".join(body))

    # 13. Diodes AP7361C-18Y5-13 SOT-89-5, land pattern of the data sheet (DS37274 Rev. 5-2, page 20). Pad 2 = lead and thermal tab.
    body = [fp_hdr("Diodes_SOT-89-5_AP7361C", "Diodes AP7361C-18Y5-13 SOT-89-5 1 A LDO, land pattern of the data sheet, pad 2 with thermal tab (GND)")]
    body.append(fp_rect(-2.50, -2.50, 2.50, 2.50, "F.CrtYd", 0.05))
    body.append(fp_rect(-1.25, -2.25, 1.25, 2.25, "F.Fab", 0.12))
    for num, sx, sy in (("1", -1, -1), ("3", -1, 1), ("4", 1, 1), ("5", 1, -1)):
        body.append(pad_smd(num, sx * 1.65, sy * 1.50, 1.20, 0.68, shape="rect"))
    body.append(
        '\t(pad "2" smd custom (at 0.000 0.000) (size 1.800 1.800) (layers "F.Cu" "F.Mask" "F.Paste")\n'
        '\t\t(zone_connect 2) (thermal_bridge_angle 45)\n'
        '\t\t(options (clearance outline) (anchor rect))\n'
        '\t\t(primitives (gr_poly (pts (xy -2.25 -0.38) (xy -1.05 -0.38) (xy -1.05 -0.965) (xy 2 -0.965) '
        '(xy 2 0.965) (xy -1.05 0.965) (xy -1.05 0.38) (xy -2.25 0.38)) (width 0) (fill yes)))\n'
        '\t)\n'
    )
    write_fp("Diodes_SOT-89-5_AP7361C", "".join(body))

    # 14. TE 1-2199230-6 M.2 Key-M H4.2 (drawing C-2199230 rev B3 sheet 3) + Wurth 9774025243R standoff at 2230
    body = [fp_hdr("TE_1-2199230-6_M.2_KeyM_2230", "TE 1-2199230-6 M.2 Key-M 67P 0.5 mm H4.2 + Wurth 9774025243R M2x2.5 mm SMT standoff, 2230 module")]
    body.append(fp_rect(-11.25, -4.80, 11.25, 32.65, "F.CrtYd", 0.05))
    body.append(fp_rect(-10.95, -4.25, 10.95, 3.50, "F.Fab", 0.12))
    body.append(fp_rect(-11.0, -0.25, 11.0, 29.75, "F.Fab", 0.12))
    for n in range(1, 76):
        if 59 <= n <= 66:
            continue  # Key M notch
        if n % 2:
            body.append(pad_smd(str(n), -9.25 + (n - 1) * 0.25, -3.775, 0.30, 1.55, shape="rect"))
        else:
            body.append(pad_smd(str(n), -9.0 + (n - 2) * 0.25, 3.775, 0.30, 1.55, shape="rect"))
    body.append(pad_smd("MP", -10.35, -3.0, 1.20, 2.75, shape="rect"))
    body.append(pad_smd("MP", 10.35, -3.0, 1.20, 2.75, shape="rect"))
    body.append(pad_npth("", -10.0, 1.5, 1.10))
    body.append(pad_npth("", 10.0, 1.5, 1.60))
    for k in range(4):  # solder ring of the standoff (OD 5.30 mm, 0.25 mm clear of 3.0 mm NPTH)
        a0 = math.radians(45 + 90 * k)
        px, py = 2.20 * math.cos(a0), 29.75 + 2.20 * math.sin(a0)
        body.append(pad_smd("MP", px, py, 0.90, 2.10, shape="roundrect").replace(
            f"(at {px:.3f} {py:.3f})",
            f"(at {px:.3f} {py:.3f} {-(45 + 90 * k) % 180})"))
    body.append(pad_npth("", 0.0, 29.75, 3.00))
    write_fp("TE_1-2199230-6_M.2_KeyM_2230", "".join(body))

    # 15. Bourns SRP1038A / SRP7028A / Panasonic POSCAP D3L / HCSL oscillator 3225 / Murata DLW21SN / USB-C / TestPoint
    for nm, sx, sy, px, pw, ph, desc in [
        ("Bourns_SRP1038A", 10.6, 10.2, 4.1, 3.0, 4.2, "Bourns SRP1038A 1.2 uH shielded inductor (10x10x3.8 mm)"),
        ("Bourns_SRP7028A", 7.4, 6.8, 2.8, 2.2, 3.2, "Bourns SRP7028A 0.47 uH DM choke (7x7x2.8 mm)"),
        ("Panasonic_POSCAP_D3L_7343", 8.8, 5.0, 3.1, 2.0, 2.6, "Panasonic POSCAP 6TPF330M9L 330 uF 6.3 V 9 mOhm, 7.3 x 4.3 x 2.8 mm (pad 1 = plus)"),
    ]:
        b = [fp_hdr(nm, desc), fp_rect(-sx/2, -sy/2, sx/2, sy/2, "F.CrtYd", 0.05), pad_smd("1", -px, 0, pw, ph), pad_smd("2", px, 0, pw, ph)]
        write_fp(nm, "".join(b))

    # 3.2 x 2.5 mm, 6 pads: universal land pattern of TI SNAA379. Fits TI LMK6H, Abracon AX3H, SiTime SiT9375 and others.
    b = [fp_hdr("Oscillator_HCSL_3225_6P", "HCSL oscillator 3.2 x 2.5 mm, 6 pads, universal land pattern of TI SNAA379 (LMK6HA10000ADLER)"), fp_rect(-1.95, -1.60, 1.95, 1.60, "F.CrtYd", 0.05), fp_rect(-1.60, -1.25, 1.60, 1.25, "F.Fab", 0.12)]
    for i, (x, w) in enumerate(((-1.15, 1.10), (0.0, 0.70), (1.15, 1.10))):
        b.append(pad_smd(str(i + 1), x, 0.80, w, 1.10))
        b.append(pad_smd(str(6 - i), x, -0.80, w, 1.10))
    write_fp("Oscillator_HCSL_3225_6P", "".join(b))

    b = [fp_hdr("Murata_DLW21SN_0805_4P", "Murata DLW21SN900SQ2L 0805 4-pin CM choke"), fp_rect(-1.4, -1.0, 1.4, 1.0, "F.CrtYd", 0.05)]
    for p, x, y in [("1",-0.95,-0.45),("2",0.95,-0.45),("3",0.95,0.45),("4",-0.95,0.45)]:
        b.append(pad_smd(p, x, y, 0.60, 0.45))
    write_fp("Murata_DLW21SN_0805_4P", "".join(b))

    # GCT USB4105-GF-A (drawing USB4105 rev B4). Receptacle mouth at y = +3.675, contacts at y = -3.71 (-0.03 mm within +/-0.05 mm tol for >=0.205 mm NPTH clearance)
    b = [fp_hdr("GCT_USB4105-GF-A_16P", "GCT USB4105-GF-A USB-C 16P USB 2.0 top-mount receptacle", "smd"), fp_rect(-5.3, -4.6, 5.3, 4.2, "F.CrtYd", 0.05), fp_rect(-4.47, -3.675, 4.47, 3.675, "F.Fab", 0.12)]
    for ps, x, w in [(("A1", "B12"), -3.2, 0.6), (("A4", "B9"), -2.4, 0.6), (("B8",), -1.75, 0.3), (("A5",), -1.25, 0.3), (("B7",), -0.75, 0.3), (("A6",), -0.25, 0.3),
                     (("A7",), 0.25, 0.3), (("B6",), 0.75, 0.3), (("A8",), 1.25, 0.3), (("B5",), 1.75, 0.3), (("B4", "A9"), 2.4, 0.6), (("B1", "A12"), 3.2, 0.6)]:
        for p in ps:
            b.append(pad_smd(p, x, -3.71, w, 1.15, shape="rect"))
    for sx in (-4.32, 4.32):
        b.append(f'\t(pad "SH" thru_hole oval (at {sx:.3f} -3.105) (size 1.000 2.100) (drill oval 0.600 1.700) (layers "*.Cu" "*.Mask"))\n')
        b.append(f'\t(pad "SH" thru_hole oval (at {sx:.3f} 1.075) (size 1.000 1.800) (drill oval 0.600 1.400) (layers "*.Cu" "*.Mask"))\n')
        b.append(pad_npth("", math.copysign(2.89, sx), -2.605, 0.65))
    write_fp("GCT_USB4105-GF-A_16P", "".join(b))

    write_fp("TestPoint_Pad_1.0mm", fp_hdr("TestPoint_Pad_1.0mm", "1.0 mm test pad") + pad_smd("1", 0, 0, 1.0, 1.0, '"F.Cu" "F.Mask"', "circle"))
    write_fp("MountingHole_3.2mm_Pad_6.0mm_GND",
             fp_hdr("MountingHole_3.2mm_Pad_6.0mm_GND", "6.0 mm conductive 0V heatsink/backplate bonding boss", "through_hole")
             + pad_thru("1", 0, 0, 6.0, 6.0, 3.2))


def write_fp_lib_tables() -> None:
    content = (
        '(fp_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "TorusCore_A4")(type "KiCad")(uri "${KIPRJMOD}/../libraries/TorusCore_A4.pretty")(options "")(descr "TorusCore-A4 footprints, compared with the drawings of the makers"))\n'
        '  (lib (name "Capacitor_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Capacitor_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Resistor_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Resistor_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Inductor_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Inductor_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Diode_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Diode_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "LED_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/LED_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_DFN_QFN")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_DFN_QFN.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_QFP")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_QFP.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_SO")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_SO.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_SON")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_SON.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_TO_SOT_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_TO_SOT_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Fuse")(type "KiCad")(uri "/usr/share/kicad/footprints/Fuse.pretty")(options "")(descr ""))\n'
        '  (lib (name "Connector")(type "KiCad")(uri "/usr/share/kicad/footprints/Connector.pretty")(options "")(descr ""))\n'
        '  (lib (name "Connector_PinHeader_2.54mm")(type "KiCad")(uri "/usr/share/kicad/footprints/Connector_PinHeader_2.54mm.pretty")(options "")(descr ""))\n'
        ')\n'
    )
    (BASE_DIR / "fp-lib-table").write_text(content, encoding="utf-8")
    (MEZZ_DIR / "fp-lib-table").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    generate_symbol_lib()
    generate_footprints()
    write_fp_lib_tables()
    fps = sorted(FP_DIR.glob("*.kicad_mod"))
    print(f"Generated TorusCore_A4.kicad_sym and {len(fps)} custom footprints in TorusCore_A4.pretty.")
