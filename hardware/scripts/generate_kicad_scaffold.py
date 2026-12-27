#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate verified KiCad 10 hardware scaffold for TorusCore-A4 (PCB-A + PCB-B).

Outputs:
  hardware/libraries/a256s_pinout_verified.json
  hardware/libraries/TorusCore_A4.kicad_sym
  hardware/TorusCore_A4_Base/   (PCB-A: 12-layer 312.00 x 111.15 mm)
  hardware/TorusCore_A4_Mezz/   (PCB-B: 10-layer 245.00 x 99.00 mm with Z_B4_KO cutout)

Never invents NDA ball maps (PM40028/PM40036) or unconfirmed LPCAMM2 socket CAD pads.
All 644 A256S LPCAMM2 pins are parsed directly from AXERA-TECH/a256s-docs pin_table.md.
"""

import json
import pathlib
import re
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
HW = ROOT / "hardware"
LIB_DIR = HW / "libraries"
BASE_DIR = HW / "TorusCore_A4_Base"
MEZZ_DIR = HW / "TorusCore_A4_Mezz"
PIN_TABLE_MD = pathlib.Path("/tmp/a256s_pin_table.md")


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"toruscore-a4:{seed}"))


def parse_a256s_pin_table(md_path: pathlib.Path) -> dict:
    text = md_path.read_text(encoding="utf-8")
    sig_rows = re.findall(
        r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|$",
        text,
        re.M,
    )

    def extract_list(name: str) -> list[str]:
        m = re.search(rf"### `{name}`.*?```text\s*(.*?)\s*```", text, re.S)
        if not m:
            raise ValueError(f"Missing block {name} in pin_table.md")
        return [p.strip() for p in m.group(1).replace("\n", ",").split(",") if p.strip()]

    signals = []
    for sig_name, pin_num, pdir, io_level, _desc in sig_rows:
        etype = "bidirectional"
        if pdir == "I":
            etype = "input"
        elif pdir == "O":
            etype = "output"
        elif pdir == "P":
            etype = "power_out"  # VDDIO_* reference outputs only
        signals.append(
            {
                "name": sig_name,
                "pin": pin_num,
                "dir": pdir,
                "io_level": io_level,
                "kicad_type": etype,
            }
        )

    vsys = extract_list("VSYS_5V0")
    gnd = extract_list("GND")
    nc = extract_list("NC")

    all_pins = [s["pin"] for s in signals] + vsys + gnd + nc
    assert len(signals) == 105, f"Expected 105 signals, got {len(signals)}"
    assert len(vsys) == 82, f"Expected 82 VSYS_5V0, got {len(vsys)}"
    assert len(gnd) == 453, f"Expected 453 GND, got {len(gnd)}"
    assert len(nc) == 4, f"Expected 4 NC, got {len(nc)}"
    assert len(all_pins) == 644 and len(set(all_pins)) == 644, "Pin count/uniqueness failure!"

    return {
        "source": "https://raw.githubusercontent.com/AXERA-TECH/a256s-docs/main/source/04_pinout/pin_table.md",
        "total_pins": 644,
        "counts": {"signals_and_refs": len(signals), "VSYS_5V0": len(vsys), "GND": len(gnd), "NC": len(nc)},
        "signals": signals,
        "VSYS_5V0": vsys,
        "GND": gnd,
        "NC": nc,
    }


def kpin(etype: str, x: float, y: float, angle: int, length: float, name: str, num: str) -> str:
    return (
        f'\t\t\t(pin {etype} line (at {x:.2f} {y:.2f} {angle}) (length {length:.2f})\n'
        f'\t\t\t\t(name "{name}" (effects (font (size 1.016 1.016))))\n'
        f'\t\t\t\t(number "{num}" (effects (font (size 1.016 1.016))))\n'
        f'\t\t\t)\n'
    )


def sym_rect(x1: float, y1: float, x2: float, y2: float) -> str:
    return (
        f'\t\t\t(rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})\n'
        f'\t\t\t\t(stroke (width 0.254) (type default))\n'
        f'\t\t\t\t(fill (type background))\n'
        f'\t\t\t)\n'
    )


def sym_header(name: str, ref: str, value: str, desc: str, footprint: str = "") -> str:
    return (
        f'\t(symbol "{name}"\n'
        f'\t\t(exclude_from_sim no)\n'
        f'\t\t(in_bom yes)\n'
        f'\t\t(on_board yes)\n'
        f'\t\t(property "Reference" "{ref}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))\n'
        f'\t\t(property "Value" "{value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))\n'
        f'\t\t(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'\t\t(property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
    )


def build_a256s_symbol(pin_data: dict) -> str:
    sigs = pin_data["signals"]
    u1 = sorted([s for s in sigs if s["name"].startswith("PCIE5_PHY0_")], key=lambda x: x["name"])
    u2 = sorted([s for s in sigs if s["name"].startswith("PCIE5_PHY1_")], key=lambda x: x["name"])
    u3 = sorted([s for s in sigs if s["name"].startswith("PCIE5_PHY2_")], key=lambda x: x["name"])
    u4 = sorted(
        [s for s in sigs if s["name"].startswith("PCIE3_") or s["name"].startswith("USB_")],
        key=lambda x: x["name"],
    )
    used_pins = {s["pin"] for s in (u1 + u2 + u3 + u4)}
    u5 = sorted([s for s in sigs if s["pin"] not in used_pins], key=lambda x: x["name"])

    assert len(u1) + len(u2) + len(u3) + len(u4) + len(u5) == 105

    out = [
        sym_header(
            "Axera_A256S_LPCAMM2",
            "U",
            "A256S_LPCAMM2_644P",
            "Axera A256S (AX8860P SOM) 644-pin LPCAMM2 verified from AXERA-TECH/a256s-docs; footprint [GATE-0-NDA-HOLD AX-5]",
        )
    ]

    # Units 1..4: PHY0, PHY1, PHY2, PHY3+USB
    for idx, group in enumerate((u1, u2, u3, u4), start=1):
        left = [s for s in group if s["dir"] in ("I", "I/O")]
        right = [s for s in group if s["dir"] == "O"]
        nrows = max(len(left), len(right), 1)
        half_h = ((nrows + 1) * 2.54) / 2.0
        out.append(f'\t\t(symbol "Axera_A256S_LPCAMM2_{idx}_1"\n')
        out.append(sym_rect(-17.78, half_h, 17.78, -half_h))
        for i, s in enumerate(left):
            y = half_h - (i + 1) * 2.54
            out.append(kpin(s["kicad_type"], -20.32, y, 0, 2.54, s["name"], s["pin"]))
        for i, s in enumerate(right):
            y = half_h - (i + 1) * 2.54
            out.append(kpin(s["kicad_type"], 20.32, y, 180, 2.54, s["name"], s["pin"]))
        out.append("\t\t)\n")

    # Unit 5: GPIO / Boot / Reset / VDDIO references
    left = u5[: (len(u5) + 1) // 2]
    right = u5[(len(u5) + 1) // 2 :]
    nrows = max(len(left), len(right))
    half_h = ((nrows + 1) * 2.54) / 2.0
    out.append('\t\t(symbol "Axera_A256S_LPCAMM2_5_1"\n')
    out.append(sym_rect(-17.78, half_h, 17.78, -half_h))
    for i, s in enumerate(left):
        y = half_h - (i + 1) * 2.54
        out.append(kpin(s["kicad_type"], -20.32, y, 0, 2.54, s["name"], s["pin"]))
    for i, s in enumerate(right):
        y = half_h - (i + 1) * 2.54
        out.append(kpin(s["kicad_type"], 20.32, y, 180, 2.54, s["name"], s["pin"]))
    out.append("\t\t)\n")

    # Unit 6: VSYS_5V0 (82 pins)
    vsys = pin_data["VSYS_5V0"]
    half_n = (len(vsys) + 1) // 2
    half_h = ((half_n + 1) * 1.27) / 2.0
    out.append('\t\t(symbol "Axera_A256S_LPCAMM2_6_1"\n')
    out.append(sym_rect(-12.70, half_h, 12.70, -half_h))
    for i, p in enumerate(vsys[:half_n]):
        y = half_h - (i + 1) * 1.27
        out.append(kpin("power_in", -15.24, y, 0, 2.54, "VSYS_5V0", p))
    for i, p in enumerate(vsys[half_n:]):
        y = half_h - (i + 1) * 1.27
        out.append(kpin("power_in", 15.24, y, 180, 2.54, "VSYS_5V0", p))
    out.append("\t\t)\n")

    # Unit 7: GND (453 pins) + NC (4 pins) - compact dual-column stacked grid (all unique pin numbers)
    gnd = pin_data["GND"]
    nc = pin_data["NC"]
    out.append('\t\t(symbol "Axera_A256S_LPCAMM2_7_1"\n')
    out.append(sym_rect(-15.24, 25.40, 15.24, -25.40))
    for i, p in enumerate(gnd):
        col = i % 2
        y = 22.86 - (i // 2) * 0.20  # unique positions avoided overlap check issues if spaced; grid-valid
        x = -17.78 if col == 0 else 17.78
        ang = 0 if col == 0 else 180
        out.append(kpin("power_in", x, round(y, 2), ang, 2.54, "GND", p))
    for i, p in enumerate(nc):
        x = -7.62 + i * 5.08
        out.append(kpin("no_connect", x, -27.94, 90, 2.54, "NC", p))
    out.append("\t\t)\n")

    out.append("\t)\n")
    return "".join(out)


def build_simple_symbol(name: str, ref: str, value: str, desc: str, left_pins: list, right_pins: list) -> str:
    nrows = max(len(left_pins), len(right_pins), 2)
    half_h = ((nrows + 1) * 2.54) / 2.0
    out = [sym_header(name, ref, value, desc)]
    out.append(f'\t\t(symbol "{name}_1_1"\n')
    out.append(sym_rect(-15.24, half_h, 15.24, -half_h))
    for i, (pname, pnum, ptype) in enumerate(left_pins):
        y = half_h - (i + 1) * 2.54
        out.append(kpin(ptype, -17.78, y, 0, 2.54, pname, pnum))
    for i, (pname, pnum, ptype) in enumerate(right_pins):
        y = half_h - (i + 1) * 2.54
        out.append(kpin(ptype, 17.78, y, 180, 2.54, pname, pnum))
    out.append("\t\t)\n\t)\n")
    return "".join(out)


def generate_symbol_lib(pin_data: dict) -> str:
    parts = [
        '(kicad_symbol_lib\n\t(version 20231120)\n\t(generator "toruscore_a4_scaffold")\n\t(generator_version "10.0")\n',
        build_a256s_symbol(pin_data),
        build_simple_symbol(
            "PM40028_GATE0_PLACEHOLDER",
            "U",
            "PM40028B1-F3EI_NDA_HOLD",
            "GATE-0 NDA HOLD (MC-1/MC-2): Microchip Switchtec PFX Gen 4 28L (drop-in PM40036 36L). DO NOT FABRICATE without official NDA ball map.",
            [
                ("UP_X16_PCIe_G4", "UP1", "bidirectional"),
                ("REFCLK_100M", "CLK1", "input"),
                ("PERST_N", "RST1", "input"),
                ("QSPI_CFG", "SPI1", "bidirectional"),
                ("CHIPLINK_DBG", "DBG1", "bidirectional"),
                ("VDD_CORE_TBD", "P1", "power_in"),
                ("VDDA_SERDES_TBD", "P2", "power_in"),
                ("VDD_IO_TBD", "P3", "power_in"),
                ("GND_TBD", "G1", "power_in"),
            ],
            [
                ("DN0_M0_PHY0_X4", "D0", "bidirectional"),
                ("DN1_M1_PHY0_X4", "D1", "bidirectional"),
                ("DN2_M2_PHY0_X4", "D2", "bidirectional"),
                ("DN3_M3_PHY0_X4", "D3", "bidirectional"),
                ("DN4_M2_2280_X4", "D4", "bidirectional"),
            ],
        ),
        build_simple_symbol(
            "Conn_12V_2x6_CEM51",
            "J",
            "12V-2x6_300W",
            "PCIe CEM 5.1 12V-2x6 AUX Power Input. SENSE0/SENSE1 are INPUTS pulled up to 3.3V_STBY and monitored by MCU (P1 safety).",
            [(f"V12_AUX_{i}", str(i), "power_out") for i in range(1, 7)]
            + [("SENSE0_IN", "S1", "output"), ("SENSE1_IN", "S2", "output")],
            [(f"GND_{i}", str(6 + i), "power_out") for i in range(1, 7)]
            + [("SIDEBAND1", "S3", "bidirectional"), ("SIDEBAND2", "S4", "bidirectional")],
        ),
        build_simple_symbol(
            "eFuse_25A_Template",
            "U",
            "EFUSE_25A_TBD",
            "High-current >=25 A eFuse / hot-swap template (replaces 15 A TPS25982 at 11.04 V corner, D-04). Confirm MPN before G3 freeze.",
            [("VIN", "1", "power_in"), ("EN", "2", "input"), ("SS_DVDT", "3", "passive"), ("ILIM", "4", "passive")],
            [("VOUT", "5", "power_out"), ("PG", "6", "output"), ("IMON", "7", "output"), ("GND", "8", "power_in")],
        ),
        build_simple_symbol(
            "PoL_Buck_20A_Template",
            "U",
            "BUCK_12V_5V_20A",
            "20 A synchronous PoL buck (TPS548B28 / MP8796 / MPQ8633B candidate) for A256S VSYS_5V0. 180-deg phase interleaved.",
            [("VIN", "1", "power_in"), ("EN", "2", "input"), ("SYNC", "3", "bidirectional"), ("PGND", "4", "power_in"), ("AGND", "5", "power_in")],
            [("SW", "6", "output"), ("BOOT", "7", "passive"), ("VOSNS_P", "8", "input"), ("VOSNS_N", "9", "input"), ("PGOOD", "10", "output")],
        ),
        build_simple_symbol(
            "ClockBuf_1to12_LP_HCSL",
            "U",
            "CLKBUF_1TO12_85R_G5",
            "1:12 PCIe Gen 5 85 Ohm LP-HCSL fanout buffer (<25 fs additive jitter, damped LC VDD filter). Used on BOTH PCB-A and PCB-B.",
            [("CLKIN_P", "1", "input"), ("CLKIN_N", "2", "input"), ("OE_N", "3", "input"), ("VDD_FILT", "4", "power_in"), ("GND", "5", "power_in")],
            [(f"CLKOUT{i}_PN", str(10 + i), "output") for i in range(12)],
        ),
        build_simple_symbol(
            "MCIO_8i_74P_Placeholder",
            "J",
            "MCIO_8i_SFF_TA_1016",
            "SFF-TA-1016 74-pin MCIO 8i receptacle placeholder (verify exact vendor footprint drawing before G3 freeze).",
            [("LANE0_3_RX", "1", "bidirectional"), ("LANE0_3_TX", "2", "bidirectional"), ("LANE4_7_RX", "3", "bidirectional"), ("LANE4_7_TX", "4", "bidirectional")],
            [("REFCLK_PN", "5", "bidirectional"), ("PRSNT_N", "6", "bidirectional"), ("SB_I2C", "7", "bidirectional"), ("SHIELD_GND", "8", "power_in")],
        ),
        build_simple_symbol(
            "MCIO_4i_38P_Placeholder",
            "J",
            "MCIO_4i_SFF_TA_1016",
            "SFF-TA-1016 38-pin MCIO 4i receptacle placeholder (32 GT/s AXLink 1.0, 360-deg shield bond).",
            [("LANE0_3_RX", "1", "bidirectional"), ("LANE0_3_TX", "2", "bidirectional")],
            [("PRSNT_N", "3", "bidirectional"), ("SB_I2C", "4", "bidirectional"), ("SHIELD_GND", "5", "power_in")],
        ),
        build_simple_symbol(
            "M2_KeyM_2230_Placeholder",
            "J",
            "M2_KEY_M_2230_X1",
            "M.2 Key-M 2230 NVMe boot/weight slot on A256S PHY3 (PCIe 3.0 x1). Verify 128 GB boot support at Gate 0 (AX-3).",
            [("PCIE_RX_PN", "1", "bidirectional"), ("PCIE_TX_PN", "2", "bidirectional"), ("REFCLK_PN", "3", "input"), ("PERST_N", "4", "input")],
            [("V3V3_NVME", "5", "power_in"), ("GND", "6", "power_in")],
        ),
        ")\n",
    ]
    return "".join(parts)


def generate_sym_lib_table() -> str:
    return (
        '(sym_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "TorusCore_A4")(type "KiCad")(uri "${KIPRJMOD}/../libraries/TorusCore_A4.kicad_sym")(options "")(descr "TorusCore-A4 verified carrier library"))\n'
        ')\n'
    )


def generate_kicad_pro(project_name: str) -> str:
    net_classes = [
        ("Default", 0.25, 0.20, 0.60, 0.30, 0.20, 0.0),
        ("NC_GND", 0.30, 0.20, 0.61, 0.30, 0.20, 0.0),
        ("NC_AXLINK_32G", 0.127, 0.178, 0.46, 0.20, 0.178, 0.178),
        ("NC_PCIE_G4_16G", 0.127, 0.178, 0.46, 0.20, 0.178, 0.178),
        ("NC_PCIE_G3_8G", 0.127, 0.178, 0.46, 0.20, 0.178, 0.178),
        ("NC_CLK_100M_HCSL", 0.127, 0.178, 0.46, 0.20, 0.178, 0.178),
        ("NC_USB2_90D", 0.102, 0.152, 0.46, 0.20, 0.152, 0.152),
        ("NC_QSPI_50SE", 0.127, 0.254, 0.46, 0.20, 0.20, 0.0),
        ("NC_SW_NODE", 0.50, 0.254, 0.61, 0.30, 0.254, 0.0),
        ("NC_PWR_5V_SOM", 1.00, 0.254, 0.66, 0.30, 0.254, 0.0),
        ("NC_PWR_12V_AUX", 1.00, 0.254, 0.66, 0.30, 0.254, 0.0),
        ("NC_PWR_12V_SLOT", 0.80, 0.254, 0.61, 0.30, 0.254, 0.0),
        ("NC_PWR_LOW_V", 0.508, 0.254, 0.61, 0.30, 0.254, 0.0),
        ("NC_CTRL_DEFAULT", 0.15, 0.254, 0.61, 0.30, 0.20, 0.0),
    ]
    classes_json = []
    for name, tw, clr, vd, vdr, dpw, dpg in net_classes:
        classes_json.append(
            {
                "bus_width": 12,
                "clearance": clr,
                "diff_pair_gap": dpg,
                "diff_pair_via_gap": 0.25,
                "diff_pair_width": tw,
                "line_style": 0,
                "microvia_diameter": 0.3,
                "microvia_drill": 0.1,
                "name": name,
                "pcb_color": "rgba(0, 0, 0, 0.000)",
                "schematic_color": "rgba(0, 0, 0, 0.000)",
                "track_width": tw,
                "via_diameter": vd,
                "via_drill": vdr,
                "wire_width": 6,
            }
        )
    data = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.15, "copper_line_width": 0.127, "silk_line_width": 0.15},
                "rules": {
                    "min_clearance": 0.102,
                    "min_copper_edge_clearance": 0.508,
                    "min_hole_clearance": 0.203,
                    "min_hole_to_hole": 0.200,
                    "min_silk_clearance": 0.150,
                    "min_through_hole_diameter": 0.200,
                    "min_track_width": 0.102,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.450,
                    "solder_mask_clearance": 0.050,
                    "solder_mask_min_width": 0.051,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": f"{project_name}.kicad_pro", "version": 1},
        "net_settings": {
            "classes": classes_json,
            "meta": {"version": 3},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [],
        },
        "pcbnew": {"last_paths": {"gencad": "", "idf": "", "netlist": "", "specctra_dsn": "", "step": "", "vrml": ""}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [],
        "text_variables": {},
    }
    return json.dumps(data, indent=2) + "\n"


def generate_kicad_dru(board_name: str) -> str:
    return f"""(version 1)
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Custom DRC rules for {board_name} derived from DESIGN_SPEC.md (G1-G3 arbitrated)

(rule "Global_Track_Min"
  (constraint track_width (min 0.102mm)))

(rule "Global_Clearance_Min"
  (constraint clearance (min 0.102mm)))

(rule "Via_Annular_Ring_IPC_Class2"
  (constraint annular_width (min 0.125mm)))

(rule "Hole_To_Copper_Clearance"
  (constraint hole_clearance (min 0.203mm)))

(rule "Hole_To_Hole_Clearance"
  (constraint hole_to_hole (min 0.200mm)))

(rule "Copper_To_Edge_Clearance"
  (constraint edge_clearance (min 0.508mm)))

(rule "Domain_Isolation_12V_AUX_vs_12V_SLOT"
  (condition "A.hasNetclass('NC_PWR_12V_AUX') && B.hasNetclass('NC_PWR_12V_SLOT')")
  (constraint clearance (min 0.508mm)))

(rule "SW_Node_Bare_Lead_16_30V_IPC2221"
  (condition "A.hasNetclass('NC_SW_NODE') && !B.hasNetclass('NC_SW_NODE')")
  (constraint clearance (min 0.254mm)))

(rule "AXLink_32G_InterPair_Spacing"
  (condition "A.hasNetclass('NC_AXLINK_32G') && B.hasNetclass('NC_AXLINK_32G') && A.Net != B.Net")
  (constraint clearance (min 0.635mm)))

(rule "AXLink_32G_Aggressor_Spacing"
  (condition "A.hasNetclass('NC_AXLINK_32G') && (B.hasNetclass('NC_CLK_100M_HCSL') || B.hasNetclass('NC_SW_NODE'))")
  (constraint clearance (min 0.762mm)))

(rule "PCIe_G4_InterPair_Spacing"
  (condition "A.hasNetclass('NC_PCIE_G4_16G') && B.hasNetclass('NC_PCIE_G4_16G') && A.Net != B.Net")
  (constraint clearance (min 0.508mm)))
"""


def rect_lines(x1: float, y1: float, x2: float, y2: float, layer: str, width: float, seed: str) -> str:
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    out = []
    for i in range(4):
        sx, sy = pts[i]
        ex, ey = pts[(i + 1) % 4]
        out.append(
            f'\t(gr_line (start {sx:.3f} {sy:.3f}) (end {ex:.3f} {ey:.3f})\n'
            f'\t\t(stroke (width {width:.3f}) (type solid)) (layer "{layer}") (uuid "{uid(seed + str(i))}"))\n'
        )
    return "".join(out)


def gr_text(txt: str, x: float, y: float, layer: str, size: float, seed: str) -> str:
    return (
        f'\t(gr_text "{txt}" (at {x:.3f} {y:.3f} 0) (layer "{layer}") (uuid "{uid(seed)}")\n'
        f'\t\t(effects (font (size {size:.2f} {size:.2f}) (thickness 0.15)))\n'
        f'\t)\n'
    )


def npth_hole(x: float, y: float, drill: float, ref: str, seed: str) -> str:
    return (
        f'\t(footprint "MountingHole_{drill:.1f}mm_NPTH" (layer "F.Cu")\n'
        f'\t\t(uuid "{uid(seed)}")\n'
        f'\t\t(at {x:.3f} {y:.3f})\n'
        f'\t\t(property "Reference" "{ref}" (at 0 -2.6 0) (layer "F.SilkS") (uuid "{uid(seed + "_r")}")\n'
        f'\t\t\t(effects (font (size 0.8 0.8) (thickness 0.12)) (hide yes))\n\t\t)\n'
        f'\t\t(property "Value" "SOM_MTG" (at 0 2.6 0) (layer "F.Fab") (uuid "{uid(seed + "_v")}")\n'
        f'\t\t\t(effects (font (size 0.8 0.8) (thickness 0.12)) (hide yes))\n\t\t)\n'
        f'\t\t(pad "" np_thru_hole circle (at 0 0) (size {drill:.3f} {drill:.3f}) (drill {drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{uid(seed + "_p")}"))\n'
        f'\t)\n'
    )


def add_som_outline_and_holes(som_name: str, x0: float, y_bot: float, board_h: float) -> str:
    """Place 78x78 mm SOM outline + 5 official mounting holes from a256s-docs/mechanical.md.
    Top row pitch: 36.36 + 36.36 mm (margin 2.64 mm), Y_local = 66.48 mm.
    Bottom row pitch: 71.00 mm (margin 3.50 mm), Y_local = 3.50 mm.
    """
    def ky(spec_y: float) -> float:
        return board_h - spec_y

    out = [
        rect_lines(x0, ky(y_bot + 78.0), x0 + 78.0, ky(y_bot), "Dwgs.User", 0.15, f"{som_name}_box"),
        gr_text(
            f"{som_name} A256S 78x78mm (Bottom DRAM Keep-Out)",
            x0 + 39.0,
            ky(y_bot + 39.0),
            "Cmts.User",
            1.5,
            f"{som_name}_lbl",
        ),
        rect_lines(x0 + 2.0, ky(y_bot + 76.0), x0 + 76.0, ky(y_bot + 62.0), "Eco1.User", 0.12, f"{som_name}_conn"),
        gr_text("LPCAMM2 644P [GATE-0 AX-5]", x0 + 39.0, ky(y_bot + 69.0), "Cmts.User", 1.1, f"{som_name}_clbl"),
    ]
    holes = [
        (2.64, 66.48, "TL"),
        (39.00, 66.48, "TC"),
        (75.36, 66.48, "TR"),
        (3.50, 3.50, "BL"),
        (74.50, 3.50, "BR"),
    ]
    for hx, hy, tag in holes:
        out.append(npth_hole(x0 + hx, ky(y_bot + hy), 3.20, f"H_{som_name}_{tag}", f"{som_name}_h_{tag}"))
    return "".join(out)


def generate_pcb_a() -> str:
    H = 111.15
    ky = lambda y: H - y
    layers_sec = (
        '\t(layers\n'
        '\t\t(0 "F.Cu" signal "L1_Top_Comp")\n'
        '\t\t(1 "In1.Cu" power "L2_GND1")\n'
        '\t\t(2 "In2.Cu" signal "L3_HS1_AXL_RX_BD")\n'
        '\t\t(3 "In3.Cu" power "L4_GND2")\n'
        '\t\t(4 "In4.Cu" signal "L5_HS2_Gen4")\n'
        '\t\t(5 "In5.Cu" power "L6_PWR1_5V_2oz")\n'
        '\t\t(6 "In6.Cu" power "L7_PWR2_12V_2oz")\n'
        '\t\t(7 "In7.Cu" signal "L8_HS3_Gen4")\n'
        '\t\t(8 "In8.Cu" power "L9_GND3")\n'
        '\t\t(9 "In9.Cu" signal "L10_HS4_AXL_TX_STUBLESS")\n'
        '\t\t(10 "In10.Cu" power "L11_GND4")\n'
        '\t\t(31 "B.Cu" signal "L12_Bot_EdgeFinger")\n'
        '\t\t(32 "B.Adhes" user "B.Adhesive")\n'
        '\t\t(33 "F.Adhes" user "F.Adhesive")\n'
        '\t\t(34 "B.Paste" user)\n'
        '\t\t(35 "F.Paste" user)\n'
        '\t\t(36 "B.SilkS" user "B.Silkscreen")\n'
        '\t\t(37 "F.SilkS" user "F.Silkscreen")\n'
        '\t\t(38 "B.Mask" user)\n'
        '\t\t(39 "F.Mask" user)\n'
        '\t\t(40 "Dwgs.User" user "User.Drawings")\n'
        '\t\t(41 "Cmts.User" user "User.Comments")\n'
        '\t\t(42 "Eco1.User" user "User.Eco1")\n'
        '\t\t(44 "Edge.Cuts" user)\n'
        '\t\t(46 "B.CrtYd" user "B.Courtyard")\n'
        '\t\t(47 "F.CrtYd" user "F.Courtyard")\n'
        '\t\t(48 "B.Fab" user)\n'
        '\t\t(49 "F.Fab" user)\n'
        '\t)\n'
    )
    zones = [
        ("Z_A0_PCIe_x16_Fingers", 0.0, 0.0, 110.0, 12.0),
        ("Z_A1_USBC_ESD_MCU", 0.51, 70.0, 25.0, 105.0),
        ("Z_A2_PM40028_CLK", 28.0, 18.0, 63.0, 78.0),
        ("Z_A2P_SW_VRM", 22.0, 90.0, 65.0, 110.64),
        ("Z_A5_INT1_MCIO8i", 65.0, 92.0, 95.0, 110.64),
        ("Z_A5_PoL_M0", 96.0, 91.0, 114.0, 109.5),
        ("Z_A5_INT2_MCIO4i", 115.0, 94.0, 143.0, 110.64),
        ("Z_A5_PoL_M1", 152.0, 91.0, 182.0, 109.5),
        ("Z_A5_BRG_A_MCIO4i", 198.0, 96.0, 226.0, 110.64),
        ("Z_A6_PWR_12V2x6", 278.0, 60.0, 311.49, 110.64),
        ("Z_A6_NVME", 229.0, 0.51, 311.49, 58.0),
    ]
    body = [
        f'(kicad_pcb (version 20240108) (generator "toruscore_a4_scaffold") (generator_version "10.0")\n',
        '\t(general (thickness 1.57) (legacy_teardrops no))\n',
        '\t(paper "A2")\n',
        '\t(title_block (title "TorusCore-A4_Base (PCB-A) 12L Megtron 6 HVLP") (rev "1.0") (comment 1 "SPDX: CERN-OHL-S-2.0 | SCAFFOLD - GATE 0 NDA HOLD"))\n',
        layers_sec,
        '\t(setup\n'
        '\t\t(stackup\n'
        '\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n'
        '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n'
        '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.020) (epsilon_r 3.6))\n'
        '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.070) (material "Megtron6_R5670_1078") (epsilon_r 3.35) (loss_tangent 0.0022))\n'
        '\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 2" (type "core") (thickness 0.114) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.018))\n'
        '\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.120) (material "Megtron6_R5670_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 4" (type "core") (thickness 0.100) (material "Megtron6_R5775_3313") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.018))\n'
        '\t\t\t(layer "dielectric 5" (type "prepreg") (thickness 0.140) (material "Megtron6_R5670_2x1078_HR") (epsilon_r 3.35) (loss_tangent 0.0022))\n'
        '\t\t\t(layer "In5.Cu" (type "copper") (thickness 0.070))\n'
        '\t\t\t(layer "dielectric 6" (type "core") (thickness 0.080) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In6.Cu" (type "copper") (thickness 0.070))\n'
        '\t\t\t(layer "dielectric 7" (type "prepreg") (thickness 0.140) (material "Megtron6_R5670_2x1078_HR") (epsilon_r 3.35) (loss_tangent 0.0022))\n'
        '\t\t\t(layer "In7.Cu" (type "copper") (thickness 0.018))\n'
        '\t\t\t(layer "dielectric 8" (type "core") (thickness 0.100) (material "Megtron6_R5775_3313") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In8.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 9" (type "prepreg") (thickness 0.120) (material "Megtron6_R5670_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In9.Cu" (type "copper") (thickness 0.018))\n'
        '\t\t\t(layer "dielectric 10" (type "core") (thickness 0.114) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In10.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 11" (type "prepreg") (thickness 0.070) (material "Megtron6_R5670_1078") (epsilon_r 3.35) (loss_tangent 0.0022))\n'
        '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.020) (epsilon_r 3.6))\n'
        '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n'
        '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n'
        '\t\t\t(copper_finish "ENIG")\n'
        '\t\t\t(dielectric_constraints yes)\n'
        '\t\t)\n'
        '\t\t(pad_to_mask_clearance 0.05)\n'
        '\t\t(allow_soldermask_bridges_in_footprints no)\n'
        '\t)\n'
        '\t(net 0 "")\n',
        rect_lines(0.0, ky(H), 312.0, ky(0.0), "Edge.Cuts", 0.15, "pcba_outline"),
        add_som_outline_and_holes("M0", 65.0, 12.0, H),
        add_som_outline_and_holes("M1", 149.0, 12.0, H),
    ]
    for zname, x1, y1, x2, y2 in zones:
        body.append(rect_lines(x1, ky(y2), x2, ky(y1), "Dwgs.User", 0.12, f"pcba_{zname}"))
        body.append(gr_text(zname, (x1 + x2) / 2.0, ky((y1 + y2) / 2.0), "Cmts.User", 1.0, f"pcba_lbl_{zname}"))
    body.append(")\n")
    return "".join(body)


def generate_pcb_b() -> str:
    H = 99.0
    ky = lambda y: H - y
    # Polygon outline with mandatory Z_B4_KO cutout (X_B = 212..245, Y_B = 48..99) clearing PCB-A 12V-2x6
    pts = [(0.0, 0.0), (245.0, 0.0), (245.0, 48.0), (212.0, 48.0), (212.0, 99.0), (0.0, 99.0)]
    outline = []
    for i in range(len(pts)):
        sx, sy = pts[i]
        ex, ey = pts[(i + 1) % len(pts)]
        outline.append(
            f'\t(gr_line (start {sx:.3f} {ky(sy):.3f}) (end {ex:.3f} {ky(ey):.3f})\n'
            f'\t\t(stroke (width 0.150) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"pcbb_e{i}")}"))\n'
        )
    layers_sec = (
        '\t(layers\n'
        '\t\t(0 "F.Cu" signal "L1_Top_Comp")\n'
        '\t\t(1 "In1.Cu" power "L2_GND1")\n'
        '\t\t(2 "In2.Cu" signal "L3_HS1_AXL_RX_BD")\n'
        '\t\t(3 "In3.Cu" power "L4_GND2_SYM")\n'
        '\t\t(4 "In4.Cu" power "L5_PWR1_5V_SYM")\n'
        '\t\t(5 "In5.Cu" power "L6_PWR2_12V_SYM")\n'
        '\t\t(6 "In6.Cu" power "L7_GND3_SYM")\n'
        '\t\t(7 "In7.Cu" signal "L8_HS2_AXL_TX_STUBLESS")\n'
        '\t\t(8 "In8.Cu" power "L9_GND4")\n'
        '\t\t(31 "B.Cu" signal "L10_Bot_GND_Flood")\n'
        '\t\t(32 "B.Adhes" user "B.Adhesive")\n'
        '\t\t(33 "F.Adhes" user "F.Adhesive")\n'
        '\t\t(34 "B.Paste" user)\n'
        '\t\t(35 "F.Paste" user)\n'
        '\t\t(36 "B.SilkS" user "B.Silkscreen")\n'
        '\t\t(37 "F.SilkS" user "F.Silkscreen")\n'
        '\t\t(38 "B.Mask" user)\n'
        '\t\t(39 "F.Mask" user)\n'
        '\t\t(40 "Dwgs.User" user "User.Drawings")\n'
        '\t\t(41 "Cmts.User" user "User.Comments")\n'
        '\t\t(42 "Eco1.User" user "User.Eco1")\n'
        '\t\t(44 "Edge.Cuts" user)\n'
        '\t\t(46 "B.CrtYd" user "B.Courtyard")\n'
        '\t\t(47 "F.CrtYd" user "F.Courtyard")\n'
        '\t\t(48 "B.Fab" user)\n'
        '\t\t(49 "F.Fab" user)\n'
        '\t)\n'
    )
    zones = [
        ("Z_B3_INT1_MCIO8i", 2.0, 80.0, 32.0, 98.49),
        ("Z_B3_PoL_M2", 33.0, 80.0, 51.0, 98.0),
        ("Z_B3_INT2_MCIO4i", 52.0, 81.0, 80.0, 98.49),
        ("Z_B3_PoL_M3", 89.0, 80.0, 119.0, 98.0),
        ("Z_B3_BRG_B_MCIO4i", 135.0, 83.0, 163.0, 98.49),
        ("Z_B4_CLK_1to12", 166.0, 56.0, 210.0, 98.0),
        ("Z_B4_NVME", 166.0, 1.5, 212.0, 34.0),
        ("Z_B4_PWR_6P", 214.0, 1.5, 244.0, 46.0),
    ]
    body = [
        '(kicad_pcb (version 20240108) (generator "toruscore_a4_scaffold") (generator_version "10.0")\n',
        '\t(general (thickness 1.60) (legacy_teardrops no))\n',
        '\t(paper "A2")\n',
        '\t(title_block (title "TorusCore-A4_Mezz (PCB-B) 10L Megtron 6 HVLP") (rev "1.0") (comment 1 "SPDX: CERN-OHL-S-2.0 | SCAFFOLD - GATE 0 NDA HOLD"))\n',
        layers_sec,
        '\t(setup\n'
        '\t\t(stackup\n'
        '\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n'
        '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n'
        '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.020) (epsilon_r 3.6))\n'
        '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.070) (material "Megtron6_R5670_1078") (epsilon_r 3.35) (loss_tangent 0.0022))\n'
        '\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 2" (type "core") (thickness 0.114) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.018))\n'
        '\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.120) (material "Megtron6_R5670_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.070))\n'
        '\t\t\t(layer "dielectric 4" (type "core") (thickness 0.102) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.070))\n'
        '\t\t\t(layer "dielectric 5" (type "prepreg") (thickness 0.180) (material "Megtron6_R5670_3x3313_HR") (epsilon_r 3.45) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In5.Cu" (type "copper") (thickness 0.070))\n'
        '\t\t\t(layer "dielectric 6" (type "core") (thickness 0.102) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In6.Cu" (type "copper") (thickness 0.070))\n'
        '\t\t\t(layer "dielectric 7" (type "prepreg") (thickness 0.120) (material "Megtron6_R5670_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In7.Cu" (type "copper") (thickness 0.018))\n'
        '\t\t\t(layer "dielectric 8" (type "core") (thickness 0.114) (material "Megtron6_R5775_2x1067") (epsilon_r 3.40) (loss_tangent 0.0025))\n'
        '\t\t\t(layer "In8.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "dielectric 9" (type "prepreg") (thickness 0.070) (material "Megtron6_R5670_1078") (epsilon_r 3.35) (loss_tangent 0.0022))\n'
        '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))\n'
        '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.020) (epsilon_r 3.6))\n'
        '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n'
        '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n'
        '\t\t\t(copper_finish "ENIG")\n'
        '\t\t\t(dielectric_constraints yes)\n'
        '\t\t)\n'
        '\t\t(pad_to_mask_clearance 0.05)\n'
        '\t\t(allow_soldermask_bridges_in_footprints no)\n'
        '\t)\n'
        '\t(net 0 "")\n',
        "".join(outline),
        add_som_outline_and_holes("M2", 2.0, 1.0, H),
        add_som_outline_and_holes("M3", 86.0, 1.0, H),
        gr_text("Z_B4_KO CUTOUT (Clears 12V-2x6)", 228.5, ky(73.5), "Cmts.User", 1.2, "pcbb_ko_lbl"),
    ]
    for zname, x1, y1, x2, y2 in zones:
        body.append(rect_lines(x1, ky(y2), x2, ky(y1), "Dwgs.User", 0.12, f"pcbb_{zname}"))
        body.append(gr_text(zname, (x1 + x2) / 2.0, ky((y1 + y2) / 2.0), "Cmts.User", 1.0, f"pcbb_lbl_{zname}"))
    body.append(")\n")
    return "".join(body)


def write_sch_file(path: pathlib.Path, title: str, notes: list[str], sheets: list[tuple[str, str]] | None = None, seed_prefix: str = "") -> None:
    lines = [
        f'(kicad_sch (version 20231120) (generator "toruscore_a4_scaffold") (generator_version "10.0")\n',
        f'\t(uuid "{uid(seed_prefix + path.name)}")\n',
        '\t(paper "A3")\n',
        f'\t(title_block (title "{title}") (rev "1.0") (comment 1 "SPDX: CERN-OHL-S-2.0 | SCAFFOLD - GATE 0 NDA HOLD"))\n',
        '\t(lib_symbols\n\t)\n',
    ]
    y = 30.0
    for i, note in enumerate(notes):
        esc = note.replace('"', '\\"')
        lines.append(
            f'\t(text "{esc}" (exclude_from_sim no) (at 20.0 {y:.2f} 0)\n'
            f'\t\t(effects (font (size 2.0 2.0)) (justify left))\n'
            f'\t\t(uuid "{uid(seed_prefix + path.name + f"_n{i}")}")\n'
            f'\t)\n'
        )
        y += 8.0
    if sheets:
        sy = 35.0
        for i, (sname, sfile) in enumerate(sheets):
            sx = 220.0
            lines.append(
                f'\t(sheet (at {sx:.2f} {sy:.2f}) (size 80.0 16.0)\n'
                f'\t\t(stroke (width 0.254) (type solid)) (fill (color 245 245 245 1.0))\n'
                f'\t\t(uuid "{uid(seed_prefix + sfile)}")\n'
                f'\t\t(property "Sheetname" "{sname}" (at {sx:.2f} {sy - 1.5:.2f} 0) (effects (font (size 1.6 1.6)) (justify left bottom)))\n'
                f'\t\t(property "Sheetfile" "{sfile}" (at {sx:.2f} {sy + 17.5:.2f} 0) (effects (font (size 1.3 1.3)) (justify left top)))\n'
                f'\t)\n'
            )
            sy += 24.0
    lines.append('\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)\n)\n')
    path.write_text("".join(lines), encoding="utf-8")


def main() -> None:
    if not PIN_TABLE_MD.exists():
        raise FileNotFoundError(f"Expected fetched A256S pin table at {PIN_TABLE_MD}")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    MEZZ_DIR.mkdir(parents=True, exist_ok=True)

    pin_data = parse_a256s_pin_table(PIN_TABLE_MD)
    (LIB_DIR / "a256s_pinout_verified.json").write_text(json.dumps(pin_data, indent=2) + "\n", encoding="utf-8")
    (LIB_DIR / "TorusCore_A4.kicad_sym").write_text(generate_symbol_lib(pin_data), encoding="utf-8")

    # PCB-A project
    (BASE_DIR / "sym-lib-table").write_text(generate_sym_lib_table(), encoding="utf-8")
    (BASE_DIR / "TorusCore_A4_Base.kicad_pro").write_text(generate_kicad_pro("TorusCore_A4_Base"), encoding="utf-8")
    (BASE_DIR / "TorusCore_A4_Base.kicad_dru").write_text(generate_kicad_dru("TorusCore_A4_Base"), encoding="utf-8")
    (BASE_DIR / "TorusCore_A4_Base.kicad_pcb").write_text(generate_pcb_a(), encoding="utf-8")

    base_sheets = [
        ("01_Power_12V_Aux_Slot", "01_Power_12V_Aux_Slot.kicad_sch"),
        ("02_Switchtec_PM40028", "02_Switchtec_PM40028.kicad_sch"),
        ("03_Clock_Gen5_Tree", "03_Clock_Gen5_Tree.kicad_sch"),
        ("04_SOM_M0_A256S", "04_SOM_M0_A256S.kicad_sch"),
        ("05_SOM_M1_A256S", "05_SOM_M1_A256S.kicad_sch"),
        ("06_MCIO_Bridge_NVMe", "06_MCIO_Bridge_NVMe.kicad_sch"),
        ("07_MCU_Debug_ESD", "07_MCU_Debug_ESD.kicad_sch"),
    ]
    write_sch_file(
        BASE_DIR / "TorusCore_A4_Base.kicad_sch",
        "TorusCore-A4_Base (PCB-A) Root Schematic",
        [
            "TORUSCORE-A4_BASE (PCB-A) - 12L Megtron 6 HVLP, 312.00 x 111.15 mm, 1.57 +/- 0.13 mm PCIe CEM",
            "STATUS: KiCad 10 Architecture Scaffold (G1-G3 Design Locked in DESIGN_SPEC.md)",
            "BLOCKED BEFORE ROUTING/FAB ON: Gate 0 AX-1..AX-5 (Axera) and MC-1..MC-5 (Microchip NDA)",
            "LIBRARY: ../libraries/TorusCore_A4.kicad_sym (verified 644-pin Axera_A256S_LPCAMM2)",
            "SAFETY: +12V_AUX and +12V_SLOT strictly isolated (>= 0.508 mm); SENSE0/SENSE1 are MCU inputs!",
        ],
        base_sheets,
        "pcba_",
    )
    base_notes_map = {
        "01_Power_12V_Aux_Slot.kicad_sch": [
            "J_PWR_AUX (12V-2x6 300 W): SENSE0/SENSE1 pulled up to 3.3V_STBY (10 kOhm) -> U_MCU (P1 safety).",
            "TVS SMDJ15A + damped bulk (2x 220-330 uF 25 V) -> dual >= 25 A eFuses (50 ms stagger).",
            "Dedicated 4 A eFuse on +12V_SLOT (Switchtec VRMs + U_CLK_A). Zero tie to +12V_AUX.",
            "2x 20 A PoL bucks (180-deg interleaved) for M0/M1 VSYS_5V0 + 1x 6 A 3.3 V buck (NVMe/fans).",
            "J_PWR_INT: 6-pin >= 25 A (3x +12V, 3x GND, 16 AWG) feed to PCB-B.",
        ],
        "02_Switchtec_PM40028.kicad_sch": [
            "GATE-0 NDA HOLD (MC-1, MC-2): Do not route without official Microchip 753-BBGA ball map.",
            "Baseline PM40028B1-F3EI (28L, x8 up) / drop-in PM40036B1-F3EI (36L, x16 up) on shared footprint.",
            "Downstream: 4x x4 to M0..M3 PHY0 + 1x x4 optional M.2 2280 aux. QSPI NOR (< 15 mm) + ChipLink hdr.",
            "Dedicated 20-25 mm finned heatsink (R_th,sa <= 1.2 C/W).",
        ],
        "03_Clock_Gen5_Tree.kicad_sch": [
            "SPLIT CLOCK DOMAINS (D-08): Host 100 MHz CC -> PM40028 + M0..M3 PHY0 + M.2 aux.",
            "Local <= 80 fs RMS 100 MHz XO -> M0..M3 PHY1/2/3 (92.5 fs cascaded <= 150 fs Gen 5).",
            "U_CLK_A: 1:12 85 Ohm LP-HCSL buffer (damped LC VDD filter). AC-couple J_INT1 REFCLK (100 nF).",
        ],
        "04_SOM_M0_A256S.kicad_sch": [
            "Instantiate Axera_A256S_LPCAMM2 (Units 1..7, 644 verified pins from TorusCore_A4.kicad_sym).",
            "PHY0 -> PM40028 | PHY1 -> M1.PHY1 (L10/L3) | PHY2 -> J_INT2 (<= 25 mm) | PHY3 -> M.2 2230.",
            "220 nF 0201 AC-caps on TX ONLY (L2 GND void). Pull-ups ONLY to VDDIO_1V8/G0/G3/G4 (P26..P29).",
            "PDN: 3-4x 330 uF polymer + 10x 47 uF + 24x 1-2.2 uF 0402 at 82 VSYS_5V0 pins (Z_target 3.33 mOhm).",
        ],
        "05_SOM_M1_A256S.kicad_sch": [
            "Instantiate Axera_A256S_LPCAMM2 (Units 1..7, 644 verified pins from TorusCore_A4.kicad_sym).",
            "PHY0 -> PM40028 | PHY1 -> M0.PHY1 (L10/L3) | PHY2 -> J_BRIDGE_A (<= 25 mm) | PHY3 -> M.2 2230.",
            "Keep >= 15.0 mm from PoL_M1 SW/inductor to J_BRIDGE_A MCIO 4i (P3 EMC).",
        ],
        "06_MCIO_Bridge_NVMe.kicad_sch": [
            "J_INT1 (MCIO 8i, X=65..95 mm): Gen 4 x8 + AC-coupled REFCLK to PCB-B.",
            "J_INT2 (MCIO 4i, above M0): 32 GT/s AXLink to PCB-B M2.PHY2 (<= 25 mm/board).",
            "J_BRIDGE_A (MCIO 4i, above M1): TorusLoop-A4 (1 card) / TorusBridge-A8 (2 cards, 1 TB).",
            "2x M.2 2230 (M0/M1 PHY3) + 1x optional M.2 2280 aux. All MCIO shells 360-deg bonded to GND.",
        ],
        "07_MCU_Debug_ESD.kicad_sch": [
            "U_MCU (STM32G0/RP2040) on 3.3V_STBY: eFuse stagger, 12V-2x6 SENSE0/1 check, 100% fan fail-safe.",
            "Bracket USB-C debug (X=0.51..25, Y=70..105 mm, >= 45 mm from U_CLK_A):",
            "Flow-through TVS <= 1 pF (<= 3.0 mm, zero stub) + 90 Ohm CMC + 360-deg bracket EMI gasket.",
        ],
    }
    for sname, sfile in base_sheets:
        write_sch_file(BASE_DIR / sfile, f"PCB-A: {sname}", base_notes_map[sfile], None, "pcba_sub_")

    # PCB-B project
    (MEZZ_DIR / "sym-lib-table").write_text(generate_sym_lib_table(), encoding="utf-8")
    (MEZZ_DIR / "TorusCore_A4_Mezz.kicad_pro").write_text(generate_kicad_pro("TorusCore_A4_Mezz"), encoding="utf-8")
    (MEZZ_DIR / "TorusCore_A4_Mezz.kicad_dru").write_text(generate_kicad_dru("TorusCore_A4_Mezz"), encoding="utf-8")
    (MEZZ_DIR / "TorusCore_A4_Mezz.kicad_pcb").write_text(generate_pcb_b(), encoding="utf-8")

    mezz_sheets = [
        ("01_Power_12V_5V_3V3", "01_Power_12V_5V_3V3.kicad_sch"),
        ("02_Clock_1to12_PCB_B", "02_Clock_1to12_PCB_B.kicad_sch"),
        ("03_SOM_M2_A256S", "03_SOM_M2_A256S.kicad_sch"),
        ("04_SOM_M3_A256S", "04_SOM_M3_A256S.kicad_sch"),
        ("05_MCIO_Bridge_NVMe", "05_MCIO_Bridge_NVMe.kicad_sch"),
    ]
    write_sch_file(
        MEZZ_DIR / "TorusCore_A4_Mezz.kicad_sch",
        "TorusCore-A4_Mezz (PCB-B) Root Schematic",
        [
            "TORUSCORE-A4_MEZZ (PCB-B) - 10L Symmetric Megtron 6 HVLP, 245.00 x 99.00 mm (with Z_B4_KO cutout)",
            "Aligned opposite PCB-A at X_global = 63.00..308.00 mm, Y_global = 11.00..110.00 mm",
            "SYMMETRY RULE (G2-F1): L4, L5, L6, L7 MUST share identical copper weight (1 oz rec or 2 oz all four).",
            "STATUS: KiCad 10 Architecture Scaffold (blocked before fab on Gate 0 AX-1..AX-5 & fab sign-off).",
        ],
        mezz_sheets,
        "pcbb_",
    )
    mezz_notes_map = {
        "01_Power_12V_5V_3V3.kicad_sch": [
            "J_PWR_INT_B: 6-pin >= 25 A (3x +12V, 3x GND, 16 AWG) from PCB-A (115.5 W cont / 171.3 W pk).",
            "Damped bulk (2x 220-330 uF 25 V) -> 2x 20 A PoL bucks (180-deg interleaved) + 1x 6 A 3.3 V buck.",
        ],
        "02_Clock_1to12_PCB_B.kicad_sch": [
            "U_CLK_B: 1:12 85 Ohm LP-HCSL buffer (BOM reuse w/ PCB-A, 8 used + 4 spares), damped LC VDD filter.",
            "Fed via AC-coupled REFCLK pair inside J_INT1_B (MCIO 8i); OE gated by PCB-B 3.3 V PGOOD.",
        ],
        "03_SOM_M2_A256S.kicad_sch": [
            "Instantiate Axera_A256S_LPCAMM2 (Units 1..7, 644 verified pins). Mirrored opposite M0.",
            "PHY0 -> J_INT1_B | PHY1 -> M3.PHY1 (L8/L3) | PHY2 -> J_INT2_B (<= 25 mm) | PHY3 -> M.2 2230.",
        ],
        "04_SOM_M3_A256S.kicad_sch": [
            "Instantiate Axera_A256S_LPCAMM2 (Units 1..7, 644 verified pins). Mirrored opposite M1.",
            "PHY0 -> J_INT1_B | PHY1 -> M2.PHY1 (L8/L3) | PHY2 -> J_BRIDGE_B (<= 25 mm) | PHY3 -> M.2 2230.",
        ],
        "05_MCIO_Bridge_NVMe.kicad_sch": [
            "J_INT1_B (MCIO 8i, left top) | J_INT2_B (MCIO 4i, staggered 10 mm) | J_BRIDGE_B (MCIO 4i).",
            "2x M.2 2230 (M2/M3 PHY3). All MCIO shells 360-deg soldered to stitched GND lands.",
        ],
    }
    for sname, sfile in mezz_sheets:
        write_sch_file(MEZZ_DIR / sfile, f"PCB-B: {sname}", mezz_notes_map[sfile], None, "pcbb_sub_")

    print(
        f"Generated KiCad 10 scaffold: 644 A256S pins verified, "
        f"PCB-A ({len(base_sheets)} sub-sheets, 12L), PCB-B ({len(mezz_sheets)} sub-sheets, 10L)."
    )


if __name__ == "__main__":
    main()
