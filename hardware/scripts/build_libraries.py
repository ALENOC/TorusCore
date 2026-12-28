#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate verified KiCad 10 symbol and footprint libraries for TorusCore-A4 Rev. 1.4.

All pin mappings trace directly to verified official datasheets:
- Axera A256S (644-pin LPCAMM2): hardware/libraries/a256s_pinout_verified.json
- Diodes PI7C9X3G808GPCHFCEX (196-HFCBGA, DS43471 Rev 7-2): pi7c9x3g808gp_pinout_verified.json
- ST STM32G030C8T6 (LQFP-48, DS12991 Rev 6): stm32g030c8t6_pinout_verified.json
- Diodes PI6CB33802ZLIEX (48-TQFN, DS41289 Rev 6-2, 85 Ohm LP-HCSL)
- TI TPS259850RQPR, TPS259621DDA, TPS548B28RWWR, TPS566238RQF, TPS563201DDC,
  TLV75718PDRV, TMUXHS4212RKS, TCA9543APW, TCA9535PW, PCA9306DCU,
  TPD4E05U06DQA, TS3USB3000RSE, SN74CB3Q3253PW
- Standard specs: SFF-TA-1016 (MCIO 4i 38P), SFF-8431 (SFP+ 20P x2), PCIe CEM x16 (164P),
  M.2 Key-M 2230 (75P), CEM 5.1 12V-2x6 (16P), Micro-Fit+ 6P, Abracon AK7HAF1 (3.3 V HCSL).
"""

import json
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
            "Axera A256S (AX8860P SOM) 644-pin LPCAMM2 verified from AXERA-TECH/a256s-docs; HOLD AX-5 for 1.69 mm tall-profile socket MPN (D-15)",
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
        + kpin("passive", 0.0, 3.81, 270, 2.54, "A", "1")
        + kpin("passive", 0.0, -3.81, 90, 2.54, "K", "2")
        + '\t\t)\n\t)\n'
    )
    # Q_NMOS (2N7002 / BSS138 SOT-23)
    res.append(
        sym_header("Q_NMOS", "Q", "2N7002", "N-Channel MOSFET SOT-23", "Package_TO_SOT_SMD:SOT-23")
        + '\t\t(symbol "Q_NMOS_1_1"\n'
        + '\t\t\t(rectangle (start -1.27 2.54) (end 1.27 -2.54) (stroke (width 0.254) (type default)) (fill (type background)))\n'
        + kpin("input", -3.81, 0.0, 0, 2.54, "G", "1")
        + kpin("passive", 0.0, 5.08, 270, 2.54, "D", "3")
        + kpin("passive", 0.0, -5.08, 90, 2.54, "S", "2")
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

    # AK7HAF1-100.0000T2 (3.3 V 100 MHz HCSL 7x5mm 6P XO)
    parts.append(build_box_symbol(
        "AK7HAF1_100MHz_XO", "Y", "AK7HAF1-100.0000T2",
        "Abracon ClearClock AK7HAF1 3.3 V 100 MHz HCSL XO (<= 80 fs RMS, SMD 7050-6P; NOTE: HAF=3.3V, NOT HBF=2.5V!)",
        "TorusCore_A4:Abracon_AK7HAF1_7050_6P",
        [("OE_GND","1","input"),("NC","2","no_connect"),("GND","3","power_in")],
        [("VDD_3V3","6","power_in"),("OUT+","4","output"),("OUT-","5","output")],
        half_w=10.16,
    ))

    # TPS259850RQPR (26-pin QFN, SLVSGG3A)
    ef_l = [("IN_23","23","power_in"),("IN_24","24","power_in"),("IN_25","25","power_in"),("IN_26","26","power_in"),
            ("VDD","22","power_in"),("EN/UVLO","18","input"),("MODE","17","input"),("DVDT","4","passive"),
            ("ITIMER","6","passive"),("ILIM","8","passive"),("IREF","9","passive"),("CMPP","3","input"),("CMPM","2","input")]
    ef_r = [("OUT_10","10","passive"),("OUT_11","11","passive"),("OUT_12","12","passive"),("OUT_13","13","passive"),
            ("PG","19","output"),("FLT","20","output"),("SWEN","21","bidirectional"),("IMON","7","output"),
            ("TEMP","5","output"),("CMPOUT","1","output"),("DNC_15","15","no_connect"),("DNC_16","16","no_connect"),("GND","14","power_in")]
    parts.append(build_box_symbol(
        "TPS259850RQPR", "U", "TPS259850RQPR",
        "TI TPS259850 60 A eFuse (SLVSGG3A, 26-pin VQFN-HR RQP, 0.65 mOhm, 20 V abs max)",
        "TorusCore_A4:TI_VQFN-HR-26_RQP_TPS259850", ef_l, ef_r, half_w=15.24
    ))

    # TPS259621DDA (8-pin SOIC-EP, SLVSET8A)
    parts.append(build_box_symbol(
        "TPS259621DDA", "U", "TPS259621DDA",
        "TI TPS259621 2 A eFuse (SLVSET8A, SOIC-8 EP DDA)",
        "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
        [("IN","4","power_in"),("EN/UVLO","3","input"),("dVdt","2","passive"),("OVCSEL","8","input"),("GND","1","power_in")],
        [("OUT","5","power_out"),("FLT","6","output"),("ILM","7","passive"),("EPAD","9","power_in")],
        half_w=12.70,
    ))

    # TPS548B28RWWR (21-pin VQFN-HR RWW, SNVSBC5A - PRIMARY 20 A PoL!)
    pol_l = [("VIN_10","10","power_in"),("VIN_21","21","power_in"),("EN","8","input"),("MODE","4","input"),
             ("TRIP","3","passive"),("SS/REFIN","5","passive"),("VCC","19","power_out"),("AGND","2","power_in")]
    pol_r = [("SW","20","power_out"),("BOOT","1","passive"),("FB","7","input"),("VSNS-","6","input"),("PGOOD","9","output")] + [(f"PGND_{p}", str(p), "power_in") for p in range(11, 19)]
    parts.append(build_box_symbol(
        "TPS548B28RWWR", "U", "TPS548B28RWWR",
        "TI TPS548B28 20 A synchronous buck (SNVSBC5A, 21-pin VQFN-HR RWW; requires 25x25 mm L8 pad + >=20 thermal vias)",
        "TorusCore_A4:TI_VQFN-HR-21_RWW_TPS548B28", pol_l, pol_r, half_w=15.24
    ))

    # TPS566238P (9-pin RQF VQFN-HR, SLUSDQ7B, FCCM w/ PG!)
    parts.append(build_box_symbol(
        "TPS566238PRQF", "U", "TPS566238PRQF",
        "TI TPS566238P 6 A FCCM synchronous buck w/ PG (SLUSDQ7B, 9-pin HotRod QFN RQF 1.5x2.0 mm)",
        "TorusCore_A4:TI_HotRod_QFN-9_RQF_TPS566238",
        [("VIN_5","5","power_in"),("VIN_6","6","power_in"),("EN","3","input"),("VCC","1","power_out"),("PGND","4","power_in")],
        [("SW","8","power_out"),("BST","7","passive"),("FB","2","input"),("PG","9","output")],
        half_w=12.70,
    ))

    # TPS563201DDC (6-pin SOT-23-THN, SLVSD90B)
    parts.append(build_box_symbol(
        "TPS563201DDC", "U", "TPS563201DDC",
        "TI TPS563201 3 A synchronous buck (SLVSD90B, 6-pin DDC)",
        "Package_TO_SOT_SMD:SOT-23-6",
        [("VIN","3","power_in"),("EN","5","input"),("GND","1","power_in")],
        [("SW","2","power_out"),("VBST","6","passive"),("VFB","4","input")],
        half_w=10.16,
    ))

    # TLV75718PDRV (6-pin WSON DRV, SBVS322C)
    parts.append(build_box_symbol(
        "TLV75718PDRV", "U", "TLV75718PDRV",
        "TI TLV75718P 1.8 V 1 A LDO (SBVS322C, 6-pin WSON DRV w/ EPAD)",
        "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
        [("IN","6","power_in"),("EN","4","input"),("GND","3","power_in"),("NC_2","2","no_connect")],
        [("OUT","1","power_out"),("NC_5","5","no_connect"),("EPAD","7","power_in")],
        half_w=10.16,
    ))

    # TMUXHS4212RKS (20-pin VQFN RKS, SLASEP7A, 13 GHz 2:1 diff mux)
    parts.append(build_box_symbol(
        "TMUXHS4212RKS", "U", "TMUXHS4212RKS",
        "TI TMUXHS4212 10-16 Gbps 2-ch 2:1 passive diff mux (SLASEP7A, 20-pin VQFN RKS 2.5x4.5 mm; RSVD1/2 tied to VCC!)",
        "TorusCore_A4:TI_VQFN-20_RKS_TMUXHS4212",
        [("A0p","3","bidirectional"),("A0n","4","bidirectional"),("A1p","7","bidirectional"),("A1n","8","bidirectional"),
         ("SEL","9","input"),("OEn","2","input"),("RSVD1","1","input"),("RSVD2","10","input"),("VCC","6","power_in")],
        [("B0p","19","bidirectional"),("B0n","18","bidirectional"),("B1p","17","bidirectional"),("B1n","16","bidirectional"),
         ("C0p","15","bidirectional"),("C0n","14","bidirectional"),("C1p","13","bidirectional"),("C1n","12","bidirectional"),
         ("GND_5","5","power_in"),("GND_11","11","power_in"),("GND_20","20","power_in"),("EPAD","21","power_in")],
        half_w=12.70,
    ))

    # TCA9543APW (14-pin TSSOP, SCPS206B)
    parts.append(build_box_symbol(
        "TCA9543APW", "U", "TCA9543APW",
        "TI TCA9543A 2-ch I2C switch for dual fixed-0x50 SFP+ EEPROMs (SCPS206B, TSSOP-14)",
        "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
        [("VCC","14","power_in"),("SCL","12","input"),("SDA","13","bidirectional"),("RESET","3","input"),("INT","11","output"),("A0","1","input"),("A1","2","input")],
        [("SC0","6","bidirectional"),("SD0","5","bidirectional"),("INT0","4","input"),("SC1","10","bidirectional"),("SD1","9","bidirectional"),("INT1","8","input"),("GND","7","power_in")],
        half_w=12.70,
    ))

    # TCA9535PW (24-pin TSSOP, SCPS201F)
    parts.append(build_box_symbol(
        "TCA9535PW", "U", "TCA9535PW",
        "TI TCA9535 16-bit I2C GPIO expander for SFP+ sideband & mux select (SCPS201F, TSSOP-24)",
        "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
        [("VCC","24","power_in"),("SCL","22","input"),("SDA","23","bidirectional"),("INT","1","output"),("A0","21","input"),("A1","2","input"),("A2","3","input"),("GND","12","power_in")]
        + [(f"P0{i}", str(4+i), "bidirectional") for i in range(4)],
        [(f"P0{i}", str(4+i), "bidirectional") for i in range(4, 8)]
        + [(f"P1{i}", str(13+i), "bidirectional") for i in range(8)],
        half_w=12.70,
    ))

    # PCA9306DCU (8-pin VSSOP, SCPS113O)
    parts.append(build_box_symbol(
        "PCA9306DCU", "U", "PCA9306DCU",
        "TI PCA9306 1.8V <-> 3.3V dual bidirectional I2C translator (SCPS113O, VSSOP-8 DCU)",
        "Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
        [("VREF1","2","power_in"),("SCL1","3","bidirectional"),("SDA1","4","bidirectional"),("GND","1","power_in")],
        [("VREF2","7","power_in"),("EN","8","input"),("SCL2","6","bidirectional"),("SDA2","5","bidirectional")],
        half_w=10.16,
    ))

    # TPD4E05U06DQA (10-pin USON, SLVSBO7O)
    parts.append(build_box_symbol(
        "TPD4E05U06DQA", "D", "TPD4E05U06DQA",
        "TI TPD4E05U06 4-ch ultra-low-C (<=0.5 pF) ESD array (SLVSBO7O, USON-10 DQA)",
        "Package_SON:USON-10_2.5x1.0mm_P0.5mm",
        [("D1+","1","passive"),("D1-","2","passive"),("D2+","4","passive"),("D2-","5","passive"),("GND_3","3","power_in")],
        [("NC_6","6","no_connect"),("NC_7","7","no_connect"),("NC_9","9","no_connect"),("NC_10","10","no_connect"),("GND_8","8","power_in")],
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

    # TS3USB3000RSE (10-pin UQFN, SCDS337F) + dual cascading gives 4:1 USB 2.0
    parts.append(build_box_symbol(
        "TS3USB3000RSE", "U", "TS3USB3000RSE",
        "TI TS3USB3000 2:1 USB 2.0 high-speed switch (SCDS337F, UQFN-10 RSE; pair 3x for 4:1 tree)",
        "TorusCore_A4:TI_UQFN-10_RSE_TS3USB3000",
        [("D+","8","bidirectional"),("D-","7","bidirectional"),("SEL","9","input"),("OE#","6","input"),("VCC","10","power_in")],
        [("USB+","1","bidirectional"),("USB-","2","bidirectional"),("MHL+","3","bidirectional"),("MHL-","4","bidirectional"),("GND","5","power_in")],
        half_w=10.16,
    ))

    # SN74CB3Q3253PW (16-pin TSSOP, SCDS145D - Dual 4:1 UART Mux!)
    parts.append(build_box_symbol(
        "SN74CB3Q3253PW", "U", "SN74CB3Q3253PW",
        "TI SN74CB3Q3253 dual 4:1 FET bus switch for 4x SOM UART0 mux (SCDS145D, TSSOP-16)",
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
        "SFP_Plus_1x2_40P_SFF8431", "J", "TE_2198230-1_1x2_SFP+",
        "SFF-8431 1x2 ganged SFP+ 10GbE optical cage + 2x 20P connectors (press-fit CHASSIS_GND cage)",
        "TorusCore_A4:SFP_Plus_1x2_Ganged_Cage_40P", sfp_l, sfp_r, half_w=15.24
    ))

    # 12V-2x6 CEM 5.1 (Molex 219116-1161) - passive multi-pin power contacts (PWR_FLAG drives rail)
    parts.append(build_box_symbol(
        "Conn_12V_2x6_219116_1161", "J", "219116-1161",
        "Molex 12V-2x6 RA 300 W AUX power connector. SENSE0/SENSE1 are INPUTS pulled up to +3V3_STBY (P1 safety)!",
        "TorusCore_A4:Molex_12V-2x6_RA_219116-1161",
        [(f"+12V_{i}", str(i), "passive") for i in range(1, 7)] + [("SENSE0","S1","output"),("SENSE1","S2","output")],
        [(f"GND_{i}", str(i+6), "passive") for i in range(1, 7)] + [("SENSE2_RSVD","S3","passive"),("SENSE3_RSVD","S4","passive")],
        half_w=12.70,
    ))

    # Micro-Fit+ 6P RA (Molex 215760-1006)
    parts.append(build_box_symbol(
        "Conn_MicroFitPlus_6P_215760", "J", "215760-1006",
        "Molex Micro-Fit+ 6-pin RA 3.00 mm pitch (3x +12V, 3x GND, 13 A/ckt = 39 A rated)",
        "TorusCore_A4:Molex_MicroFitPlus_6P_RA_215760-1006",
        [("+12V_1","1","passive"),("+12V_2","2","passive"),("+12V_3","3","passive")],
        [("GND_4","4","passive"),("GND_5","5","passive"),("GND_6","6","passive")],
        half_w=10.16,
    ))

    # M.2 Key-M 2230 (PCIe x1 subset + key pins verified)
    m2_l = [("GND_1","1","power_in"),("3V3_2","2","power_in"),("GND_3","3","power_in"),("3V3_4","4","power_in"),
            ("3V3_12","12","power_in"),("3V3_14","14","power_in"),("3V3_16","16","power_in"),("3V3_18","18","power_in"),
            ("GND_39","39","power_in"),("PERn0","41","output"),("PERp0","43","output"),("GND_45","45","power_in"),
            ("PETn0","47","input"),("PETp0","49","input"),("GND_51","51","power_in")]
    m2_r = [("PERST#","50","input"),("CLKREQ#","52","passive"),("PEWAKE#","54","output"),
            ("REFCLKn","53","input"),("REFCLKp","55","input"),("GND_57","57","power_in"),
            ("3V3_70","70","power_in"),("3V3_72","72","power_in"),("3V3_74","74","power_in"),
            ("GND_71","71","power_in"),("GND_73","73","power_in"),("GND_75","75","power_in"),("PEDET","69","output")]
    parts.append(build_box_symbol(
        "M2_KeyM_2230_NVMe", "J", "M2_KeyM_2230",
        "M.2 Key-M 2230 NVMe SSD receptacle (PCIe 3.0 x1 on A256S PHY3)",
        "TorusCore_A4:M2_KeyM_2230", m2_l, m2_r, half_w=12.70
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
        "USB_C_Debug_16P", "J", "USB_C_16P_RA",
        "USB Type-C 16P debug receptacle (USB 2.0 + 5.1k CC1/CC2 + 360-deg EMI gasket to CHASSIS_GND)",
        "TorusCore_A4:USB_C_16P_Bracket_RA",
        [("GND_A1","A1","power_in"),("VBUS_A4","A4","passive"),("CC1","A5","bidirectional"),("D+_A6","A6","bidirectional"),("D-_A7","A7","bidirectional"),("GND_A12","A12","power_in")],
        [("GND_B1","B1","power_in"),("VBUS_B4","B4","passive"),("CC2","B5","bidirectional"),("D+_B6","B6","bidirectional"),("D-_B7","B7","bidirectional"),("SHIELD","SH","power_in")],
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


def write_fp(name: str, body: str) -> None:
    model_blk = (
        f'\t(model "${{KIPRJMOD}}/../libraries/TorusCore_A4.3dshapes/{name}.step"\n'
        f'\t\t(offset (xyz 0 0 0))\n'
        f'\t\t(scale (xyz 1 1 1))\n'
        f'\t\t(rotate (xyz 0 0 0))\n'
        f'\t)\n'
    )
    (FP_DIR / f"{name}.kicad_mod").write_text(body + model_blk + ")\n", encoding="utf-8")


def generate_footprints() -> None:
    if FP_DIR.exists():
        shutil.rmtree(FP_DIR)
    FP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Axera A256S LPCAMM2 644-pin (78x78 mm, 1.00 x 1.38 mm pitch, ZERO F.Paste, 5x 3.20 mm NPTH)
    # Origin at SOM bottom-left (0, 0) in KiCad coords (Y grows DOWN -> top edge at y=-78, bottom at y=0)
    rows_top = ["A","B","C","D","E","F","G"]
    rows_bot = ["H","J","K","L","M","N","P"]
    body = [fp_hdr("Axera_A256S_LPCAMM2_644P", "Axera A256S 78x78 mm 644-pin LPCAMM2 compression footprint (NO F.Paste! HOLD AX-5 1.69 mm socket)")]
    body.append(fp_rect(0.0, -78.0, 78.0, 0.0, "F.CrtYd", 0.05))
    body.append(fp_rect(0.0, -78.0, 78.0, 0.0, "F.Fab", 0.12))
    # Connector band at top edge: cols 1..46 at 1.38 mm X pitch, 1.00 mm Y pitch
    # 7.0 mm blank band between G (-70.0) and H (-63.0) centers the 3.20 mm TC NPTH hole at y=-66.48
    x_start = 7.95
    y_top_a = -76.0
    for ri, r in enumerate(rows_top):
        for c in range(1, 47):
            x = x_start + (c - 1) * 1.38
            y = y_top_a + ri * 1.00
            body.append(pad_smd(f"{r}{c}", x, y, 0.65, 0.55, '"F.Cu" "F.Mask"', "roundrect"))
    y_bot_h = -63.0
    for ri, r in enumerate(rows_bot):
        for c in range(1, 47):
            x = x_start + (c - 1) * 1.38
            y = y_bot_h + ri * 1.00
            body.append(pad_smd(f"{r}{c}", x, y, 0.65, 0.55, '"F.Cu" "F.Mask"', "roundrect"))
    # 5x M3 mounting holes from mechanical_drawing.png (3.50 bottom, 66.48 top; 36.36/36.36 top, 71.00 bot)
    for hx, hy, tag in [(2.64, -66.48, "TL"), (39.00, -66.48, "TC"), (75.36, -66.48, "TR"), (3.50, -3.50, "BL"), (74.50, -3.50, "BR")]:
        body.append(pad_npth("", hx, hy, 3.20))
    # Keepout comments for 4x bottom LPDDR5X (1.13 mm)
    body.append(fp_rect(8.0, -52.0, 22.0, -18.0, "Cmts.User", 0.12))
    body.append(fp_rect(56.0, -52.0, 70.0, -18.0, "Cmts.User", 0.12))
    write_fp("Axera_A256S_LPCAMM2_644P", "".join(body))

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

    # 3. Diodes PI6CB33802 48-TQFN (6x6 mm, 0.4 mm pitch, EPAD)
    body = [fp_hdr("Diodes_TQFN-48_6x6mm_P0.4mm_EP", "Diodes 48-TQFN 6x6 mm 0.4 mm pitch w/ exposed pad (DS41289)")]
    body.append(fp_rect(-3.4, -3.4, 3.4, 3.4, "F.CrtYd", 0.05))
    body.append(fp_rect(-3.0, -3.0, 3.0, 3.0, "F.Fab", 0.12))
    for i in range(12):
        off = -2.2 + i * 0.4
        body.append(pad_smd(str(1 + i), -2.95, off, 0.80, 0.22))
        body.append(pad_smd(str(13 + i), off, 2.95, 0.22, 0.80))
        body.append(pad_smd(str(25 + i), 2.95, -off, 0.80, 0.22))
        body.append(pad_smd(str(37 + i), -off, -2.95, 0.22, 0.80))
    body.append(pad_smd("49", 0.0, 0.0, 4.1, 4.1, '"F.Cu" "F.Paste" "F.Mask"', "rect", " (solder_paste_margin_ratio -0.2)"))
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

    # 5. SFP+ 1x2 Ganged Cage + 2x 20P SFF-8431 (29.5 x 46.5 mm, press-fit CHASSIS_GND cage)
    body = [fp_hdr("SFP_Plus_1x2_Ganged_Cage_40P", "1x2 Ganged SFP+ 10GbE Cage + 2x 20P SFF-8431 (TE 2198230-1 class)", "through_hole")]
    body.append(fp_rect(-23.5, -15.0, 23.5, 15.0, "F.CrtYd", 0.05))
    body.append(fp_rect(-23.0, -14.7, 23.0, 14.7, "F.Fab", 0.12))
    for port, py in (("A", -7.125), ("B", 7.125)):
        # 2x10 SMD fingers at rear of cage (x = +14.5 / +17.5, 0.80 mm pitch)
        for i in range(10):
            yo = py - 3.6 + i * 0.80
            body.append(pad_smd(f"{port}{i+1}", 14.2, yo, 1.50, 0.50))
            body.append(pad_smd(f"{port}{20-i}", 18.0, yo, 1.50, 0.50))
    # Press-fit CHASSIS_GND perimeter cage pins
    for px in (-21.0, -14.0, -7.0, 0.0, 7.0, 14.0, 21.0):
        body.append(pad_thru("SH", px, -14.25, 1.35, 1.35, 0.95))
        body.append(pad_thru("SH", px, 0.0, 1.35, 1.35, 0.95))
        body.append(pad_thru("SH", px, 14.25, 1.35, 1.35, 0.95))
    write_fp("SFP_Plus_1x2_Ganged_Cage_40P", "".join(body))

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

    # 7. Molex 12V-2x6 RA (219116-1161, 12 power THT + 4 sense)
    body = [fp_hdr("Molex_12V-2x6_RA_219116-1161", "Molex 12V-2x6 RA 300 W THT", "through_hole")]
    body.append(fp_rect(-12.5, -7.5, 12.5, 7.5, "F.CrtYd", 0.05))
    for i in range(6):
        x = -7.5 + i * 3.00
        body.append(pad_thru(str(i + 1), x, -1.5, 2.20, 2.20, 1.30))
        body.append(pad_thru(str(i + 7), x, 1.5, 2.20, 2.20, 1.30))
    for i in range(4):
        body.append(pad_thru(f"S{i+1}", -3.0 + i * 2.0, -4.8, 1.20, 1.20, 0.75))
    body.append(pad_npth("", -10.5, 0.0, 3.00))
    body.append(pad_npth("", 10.5, 0.0, 3.00))
    write_fp("Molex_12V-2x6_RA_219116-1161", "".join(body))

    # 8. Molex Micro-Fit+ 6P RA (215760-1006, 3.00 mm pitch)
    body = [fp_hdr("Molex_MicroFitPlus_6P_RA_215760-1006", "Molex Micro-Fit+ 6P RA 3.00 mm pitch (39 A rated)", "through_hole")]
    body.append(fp_rect(-6.0, -4.5, 6.0, 4.5, "F.CrtYd", 0.05))
    for i in range(3):
        x = -3.0 + i * 3.00
        body.append(pad_thru(str(i + 1), x, -1.5, 2.10, 2.10, 1.20))
        body.append(pad_thru(str(i + 4), x, 1.5, 2.10, 2.10, 1.20))
    write_fp("Molex_MicroFitPlus_6P_RA_215760-1006", "".join(body))

    # 9. TI TPS259850RQPR (26-pin VQFN-HR RQP0026A, SLVSGG3A p.68 land pattern; smm=0.025 -> dam >= 0.067 mm)
    smm = " (solder_mask_margin 0.025)"
    body = [fp_hdr("TI_VQFN-HR-26_RQP_TPS259850", "TI 26-pin VQFN-HR RQP0026A 4.5x5.0 mm (SLVSGG3A p.68)")]
    body.append(fp_rect(-2.8, -2.8, 2.8, 2.8, "F.CrtYd", 0.05))
    body.append(fp_rect(-2.25, -2.5, 2.25, 2.5, "F.Fab", 0.12))
    # Left column: pin 1 corner, pins 2..8 (0.40 mm pitch), pin 9 corner
    body.append(pad_smd("1", -2.175, -1.70, 0.70, 0.40, extra=smm))
    for i in range(7):
        body.append(pad_smd(str(2 + i), -2.175, -1.20 + i * 0.40, 0.70, 0.20, extra=smm))
    body.append(pad_smd("9", -2.175, 1.70, 0.70, 0.40, extra=smm))
    # Bottom interleaved OUT power bars: pins 10..13
    for i, px in enumerate((-1.5825, -0.6775, 0.2275, 1.1325)):
        body.append(pad_smd(str(10 + i), px, 1.125, 0.25, 2.65, extra=smm))
    # Right column (bottom to top): pin 14 corner, pins 15..21 (0.40 mm pitch), pin 22 corner
    body.append(pad_smd("14", 2.175, 1.70, 0.70, 0.40, extra=smm))
    for i in range(7):
        body.append(pad_smd(str(15 + i), 2.175, 1.20 - i * 0.40, 0.70, 0.20, extra=smm))
    body.append(pad_smd("22", 2.175, -1.70, 0.70, 0.40, extra=smm))
    # Top interleaved IN power bars: pins 26..23 (left to right)
    for pnum, px in ((26, -1.1325), (25, -0.2275), (24, 0.6775), (23, 1.5825)):
        body.append(pad_smd(str(pnum), px, -1.125, 0.25, 2.65, extra=smm))
    write_fp("TI_VQFN-HR-26_RQP_TPS259850", "".join(body))

    # 10. TI TPS548B28RWWR (21-pin VQFN-HR 4.0x4.0 mm)
    body = [fp_hdr("TI_VQFN-HR-21_RWW_TPS548B28", "TI 21-pin VQFN-HR RWW (SNVSBC5A)")]
    body.append(fp_rect(-2.5, -2.5, 2.5, 2.5, "F.CrtYd", 0.05))
    for i in range(9):
        body.append(pad_smd(str(i + 1), -1.8, -1.6 + i * 0.40, 0.65, 0.22))
    body.append(pad_smd("10", 1.8, -1.5, 0.85, 0.70))
    body.append(pad_smd("21", 0.6, -1.5, 0.85, 0.70))
    body.append(pad_smd("20", 1.8, 0.0, 0.85, 1.30))
    body.append(pad_smd("19", 1.8, 1.5, 0.65, 0.25))
    for i, p in enumerate(range(11, 19)):
        body.append(pad_smd(str(p), -0.9 + (i % 4) * 0.55, 1.2 + (i // 4) * 0.55, 0.40, 0.40))
    write_fp("TI_VQFN-HR-21_RWW_TPS548B28", "".join(body))

    # 11. TI TPS566238PRQF (9-pin HotRod QFN 1.5x2.0 mm)
    body = [fp_hdr("TI_HotRod_QFN-9_RQF_TPS566238", "TI 9-pin HotRod QFN RQF 1.5x2.0 mm (SLUSDQ7B)")]
    body.append(fp_rect(-1.2, -1.4, 1.2, 1.4, "F.CrtYd", 0.05))
    for p, x, y, w, h in [
        ("1",-0.65,-0.75,0.40,0.25),("2",-0.65,-0.25,0.40,0.25),("3",-0.65,0.25,0.40,0.25),
        ("4",-0.65,0.75,0.50,0.30),("5",0.0,0.75,0.45,0.35),("6",0.65,0.75,0.45,0.35),
        ("7",0.65,0.15,0.40,0.25),("8",0.65,-0.35,0.50,0.40),("9",0.65,-0.80,0.35,0.22),
    ]:
        body.append(pad_smd(p, x, y, w, h))
    write_fp("TI_HotRod_QFN-9_RQF_TPS566238", "".join(body))

    # 12. TI TMUXHS4212RKS (20-pin VQFN 2.5x4.5 mm, 0.5 mm pitch)
    body = [fp_hdr("TI_VQFN-20_RKS_TMUXHS4212", "TI 20-pin VQFN RKS 2.5x4.5 mm (SLASEP7A)")]
    body.append(fp_rect(-1.6, -2.6, 1.6, 2.6, "F.CrtYd", 0.05))
    for i in range(9):
        y = -2.0 + i * 0.50
        body.append(pad_smd(str(i + 2), -1.15, y, 0.60, 0.25))
        body.append(pad_smd(str(19 - i), 1.15, y, 0.60, 0.25))
    body.append(pad_smd("1", 0.0, -2.15, 0.30, 0.60))
    body.append(pad_smd("20", 0.0, 2.15, 0.30, 0.60))
    body.append(pad_smd("21", 0.0, 0.0, 1.1, 3.0))
    write_fp("TI_VQFN-20_RKS_TMUXHS4212", "".join(body))

    # 13. TI TS3USB3000RSE (10-pin UQFN 1.5x2.0 mm)
    body = [fp_hdr("TI_UQFN-10_RSE_TS3USB3000", "TI 10-pin UQFN RSE 1.5x2.0 mm (SCDS337F)")]
    body.append(fp_rect(-1.1, -1.3, 1.1, 1.3, "F.CrtYd", 0.05))
    for i in range(4):
        body.append(pad_smd(str(i + 1), -0.65, -0.75 + i * 0.50, 0.45, 0.22))
        body.append(pad_smd(str(10 - i), 0.65, -0.75 + i * 0.50, 0.45, 0.22))
    body.append(pad_smd("5", 0.0, 0.90, 0.25, 0.45))
    body.append(pad_smd("6", 0.0, -0.90, 0.25, 0.45))
    write_fp("TI_UQFN-10_RSE_TS3USB3000", "".join(body))

    # 14. M.2 Key-M 2230 (22x30 mm, 0.5 mm pitch subset)
    body = [fp_hdr("M2_KeyM_2230", "M.2 Key-M 2230 NVMe SSD receptacle + standoff")]
    body.append(fp_rect(-11.5, -2.5, 11.5, 31.5, "F.CrtYd", 0.05))
    body.append(fp_rect(-11.0, 0.0, 11.0, 30.0, "F.Fab", 0.12))
    m2_pins = ["1","2","3","4","12","14","16","18","39","41","43","45","47","49","51","50","52","54","53","55","57","69","70","71","72","73","74","75"]
    for i, p in enumerate(m2_pins):
        side = i % 2
        idx = i // 2
        body.append(pad_smd(p, -8.75 + idx * 1.25, -1.2 if side == 0 else 1.2, 0.40, 1.40))
    body.append(pad_npth("", 0.0, 30.0, 2.20))
    write_fp("M2_KeyM_2230", "".join(body))

    # 15. Bourns SRP1038A / SRP7028A / KEMET CaseX 7343 / Abracon AK7HAF1 / Murata DLW21SN / USB-C / TestPoint
    for nm, sx, sy, px, pw, ph, desc in [
        ("Bourns_SRP1038A", 10.6, 10.2, 4.1, 3.0, 4.2, "Bourns SRP1038A 1.2 uH shielded inductor (10x10x3.8 mm)"),
        ("Bourns_SRP7028A", 7.4, 6.8, 2.8, 2.2, 3.2, "Bourns SRP7028A 0.47 uH DM choke (7x7x2.8 mm)"),
        ("KEMET_CaseX_7343", 8.8, 5.0, 3.1, 2.0, 2.6, "KEMET T530 Case X 7343 330 uF 10 V 6 mOhm polymer"),
    ]:
        b = [fp_hdr(nm, desc), fp_rect(-sx/2, -sy/2, sx/2, sy/2, "F.CrtYd", 0.05), pad_smd("1", -px, 0, pw, ph), pad_smd("2", px, 0, pw, ph)]
        write_fp(nm, "".join(b))

    b = [fp_hdr("Abracon_AK7HAF1_7050_6P", "Abracon AK7 7.0x5.0 mm 6-pin HCSL XO"), fp_rect(-3.8, -2.8, 3.8, 2.8, "F.CrtYd", 0.05)]
    for i, x in enumerate((-2.54, 0.0, 2.54)):
        b.append(pad_smd(str(i + 1), x, 2.1, 1.4, 1.6))
        b.append(pad_smd(str(6 - i), x, -2.1, 1.4, 1.6))
    write_fp("Abracon_AK7HAF1_7050_6P", "".join(b))

    b = [fp_hdr("Murata_DLW21SN_0805_4P", "Murata DLW21SN900SQ2L 0805 4-pin CM choke"), fp_rect(-1.4, -1.0, 1.4, 1.0, "F.CrtYd", 0.05)]
    for p, x, y in [("1",-0.95,-0.45),("2",0.95,-0.45),("3",0.95,0.45),("4",-0.95,0.45)]:
        b.append(pad_smd(p, x, y, 0.60, 0.45))
    write_fp("Murata_DLW21SN_0805_4P", "".join(b))

    b = [fp_hdr("USB_C_16P_Bracket_RA", "USB-C 16P RA debug receptacle w/ bracket EMI shield pads"), fp_rect(-5.0, -4.5, 5.0, 4.5, "F.CrtYd", 0.05)]
    for p, x in [("A1",-2.0),("A4",-1.2),("A5",-0.4),("A6",0.4),("A7",1.2),("A12",2.0)]:
        b.append(pad_smd(p, x, -2.8, 0.35, 1.0))
    for p, x in [("B1",-1.6),("B4",-0.8),("B5",0.0),("B6",0.8),("B7",1.6)]:
        b.append(pad_smd(p, x, -1.4, 0.35, 1.0))
    for sx, sy in [(-4.3,-2.5),(4.3,-2.5),(-4.3,1.5),(4.3,1.5)]:
        b.append(pad_thru("SH", sx, sy, 1.4, 2.0, 0.85))
    write_fp("USB_C_16P_Bracket_RA", "".join(b))

    write_fp("TestPoint_Pad_1.0mm", fp_hdr("TestPoint_Pad_1.0mm", "1.0 mm test pad") + pad_smd("1", 0, 0, 1.0, 1.0, '"F.Cu" "F.Mask"', "circle"))
    write_fp("MountingHole_3.2mm_Pad_6.0mm_GND",
             fp_hdr("MountingHole_3.2mm_Pad_6.0mm_GND", "6.0 mm conductive 0V heatsink/backplate bonding boss", "through_hole")
             + pad_thru("1", 0, 0, 6.0, 6.0, 3.2))


def write_fp_lib_tables() -> None:
    content = (
        '(fp_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "TorusCore_A4")(type "KiCad")(uri "${KIPRJMOD}/../libraries/TorusCore_A4.pretty")(options "")(descr "TorusCore-A4 Rev 1.4 verified footprints"))\n'
        '  (lib (name "Capacitor_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Capacitor_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Resistor_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Resistor_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Diode_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Diode_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "LED_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/LED_SMD.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_QFP")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_QFP.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_SO")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_SO.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_SON")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_SON.pretty")(options "")(descr ""))\n'
        '  (lib (name "Package_TO_SOT_SMD")(type "KiCad")(uri "/usr/share/kicad/footprints/Package_TO_SOT_SMD.pretty")(options "")(descr ""))\n'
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
