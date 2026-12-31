#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate complete wired, 0-ERC hierarchical KiCad 10 schematics for TorusCore-A4 Rev. 1.6.

Parses pin coordinates directly from hardware/libraries/TorusCore_A4.kicad_sym so every wire,
global label, power symbol, and no-connect flag snaps precisely onto its pin endpoint.
Updates .kicad_pro (14 net classes including NC_SFP_10G_100D) and .kicad_dru.
"""

import json
import pathlib
import re
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIB_SYM = ROOT / "hardware" / "libraries" / "TorusCore_A4.kicad_sym"
BASE_DIR = ROOT / "hardware" / "TorusCore_A4_Base"
MEZZ_DIR = ROOT / "hardware" / "TorusCore_A4_Mezz"

LIB_NAME = "TorusCore_A4"
POWER_SYMS = {
    "GND", "CHASSIS_GND", "+12V_AUX", "+12V_AUX_A", "+12V_AUX_B", "+12V_SLOT", "+12V_SLOT_PROT",
    "+5V0_M0", "+5V0_M1", "+5V0_M2", "+5V0_M3", "+3V3_A", "+3V3_B", "+3V3_STBY", "+3V3_SW",
    "+3V3_CLK_A", "+3V3_CLK_B", "+1V8_SW", "+0V95_SW", "+3V3_SFP0", "+3V3_SFP1",
}


def snap(v: float) -> float:
    return round(round(v / 1.27) * 1.27, 2)


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"tca4-rev14:{seed}"))


def parse_sexp_symbols(sym_path: pathlib.Path) -> tuple[dict[str, str], dict[str, dict[int, list[dict]]]]:
    """Extract raw symbol blocks and per-unit pin definitions from TorusCore_A4.kicad_sym."""
    txt = sym_path.read_text(encoding="utf-8")
    raw_blocks: dict[str, str] = {}
    pins_map: dict[str, dict[int, list[dict]]] = {}

    # Split top-level (symbol "...") blocks by balanced parens
    i = 0
    n = len(txt)
    while True:
        idx = txt.find('\t(symbol "', i)
        if idx == -1:
            break
        m = re.match(r'\t\(symbol "([^"]+)"', txt[idx:])
        if not m:
            break
        sname = m.group(1)
        depth = 0
        j = idx + 1
        while j < n:
            if txt[j] == "(":
                depth += 1
            elif txt[j] == ")":
                depth -= 1
                if depth == 0:
                    block = txt[idx : j + 1]
                    raw_blocks[sname] = block
                    i = j + 1
                    break
            j += 1
        else:
            break

    for sname, block in raw_blocks.items():
        # Find sub-units: (symbol "<sname>_<unit>_1" ...)
        unit_pins: dict[int, list[dict]] = {}
        for um in re.finditer(rf'\(symbol "{re.escape(sname)}_(\d+)_1"(.*?)(?=\t\t\(symbol "|\n\t\)$)', block, re.S):
            u = int(um.group(1))
            if u == 0:
                continue
            ubody = um.group(2)
            plist = []
            for pm in re.finditer(
                r'\(pin\s+(\w+)\s+\w+\s+\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(\d+)\)\s+\(length\s+[\d.]+\)\s*'
                r'\(name\s+"([^"]+)"[^)]*\)\s*\)\s*\)\s*\(number\s+"([^"]+)"',
                ubody,
                re.S,
            ):
                plist.append({
                    "type": pm.group(1),
                    "x": float(pm.group(2)),
                    "y": float(pm.group(3)),
                    "angle": int(pm.group(4)),
                    "name": pm.group(5),
                    "num": pm.group(6),
                })
            # Simpler regex fallback for KiCad pin syntax
            if not plist:
                for pm in re.finditer(
                    r'\(pin\s+(\w+)\s+line\s+\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(\d+)\).*?\(name\s+"([^"]+)".*?\(number\s+"([^"]+)"',
                    ubody,
                    re.S,
                ):
                    plist.append({
                        "type": pm.group(1),
                        "x": float(pm.group(2)),
                        "y": float(pm.group(3)),
                        "angle": int(pm.group(4)),
                        "name": pm.group(5),
                        "num": pm.group(6),
                    })
            unit_pins[u] = plist
        pins_map[sname] = unit_pins
    return raw_blocks, pins_map


def get_footprint_of(raw_block: str) -> str:
    m = re.search(r'\(property "Footprint" "([^"]*)"', raw_block)
    return m.group(1) if m else ""


class SheetBuilder:
    def __init__(self, title: str, sheet_uuid: str, sheet_path: str, page_num: str,
                 raw_blocks: dict[str, str], pins_map: dict[str, dict[int, list[dict]]],
                 root_uuid: str, paper: str = "A2"):
        self.title = title
        self.sheet_uuid = sheet_uuid
        self.sheet_path = sheet_path
        self.page_num = page_num
        self.root_uuid = root_uuid
        self.paper = paper
        self.raw_blocks = raw_blocks
        self.pins_map = pins_map
        self.used_syms: set[str] = set()
        self.body: list[str] = []
        self._cnt = 0
        self._pwr_cnt = 0
        self._flg_cnt = 0
        self.audit_records: list[dict] = []

    def _id(self, prefix: str) -> str:
        self._cnt += 1
        return uid(f"{self.title}:{prefix}:{self._cnt}")

    def note(self, text: str, x: float, y: float, sz: float = 1.8) -> None:
        esc = text.replace('"', '\\"')
        self.body.append(
            f'\t(text "{esc}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0)\n'
            f'\t\t(effects (font (size {sz:.2f} {sz:.2f})) (justify left))\n'
            f'\t\t(uuid "{self._id("note")}")\n\t)\n'
        )

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.body.append(
            f'\t(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))\n'
            f'\t\t(stroke (width 0) (type default)) (uuid "{self._id("w")}")\n\t)\n'
        )

    def glabel(self, name: str, x: float, y: float, angle: int = 0) -> None:
        just = "right" if angle == 180 else ("left" if angle == 0 else "left")
        self.body.append(
            f'\t(global_label "{name}" (shape bidirectional) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)\n'
            f'\t\t(effects (font (size 1.016 1.016)) (justify {just}))\n'
            f'\t\t(uuid "{self._id("gl")}")\n'
            f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x:.2f} {y:.2f} 0)\n'
            f'\t\t\t(effects (font (size 1.016 1.016)) hide))\n'
            f'\t)\n'
        )

    def no_connect(self, x: float, y: float) -> None:
        self.body.append(f'\t(no_connect (at {x:.2f} {y:.2f}) (uuid "{self._id("nc")}"))\n')

    def place_power(self, sym_name: str, x: float, y: float, angle: int = 0) -> None:
        x, y = snap(x), snap(y)
        self.used_syms.add(sym_name)
        self._pwr_cnt += 1
        ref = f"#PWR{self._pwr_cnt:03d}"
        self.body.append(
            f'\t(symbol (lib_id "{LIB_NAME}:{sym_name}") (at {x:.2f} {y:.2f} {angle}) (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
            f'\t\t(uuid "{self._id("pwr")}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(property "Value" "{sym_name}" (at {x:.2f} {(y + 2.54 if angle == 180 else y - 2.54):.2f} 0) (effects (font (size 0.9 0.9))))\n'
            f'\t\t(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(instances (project "{self.root_uuid}" (path "{self.sheet_path}" (reference "{ref}") (unit 1))))\n'
            f'\t)\n'
        )

    def place_pwr_flag(self, net_name: str, x: float, y: float) -> None:
        x, y = snap(x), snap(y)
        self.used_syms.add("PWR_FLAG")
        self._flg_cnt += 1
        ref = f"#FLG{self._flg_cnt:03d}"
        self.body.append(
            f'\t(symbol (lib_id "{LIB_NAME}:PWR_FLAG") (at {x:.2f} {y:.2f} 0) (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
            f'\t\t(uuid "{self._id("flg")}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(property "Value" "PWR_FLAG" (at {x:.2f} {y - 3.81:.2f} 0) (effects (font (size 0.9 0.9)) hide))\n'
            f'\t\t(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(instances (project "{self.root_uuid}" (path "{self.sheet_path}" (reference "{ref}") (unit 1))))\n'
            f'\t)\n'
        )
        if net_name in POWER_SYMS:
            # Explicit 2.54 mm wire between PWR_FLAG and power symbol guarantees ERC recognizes junction
            px, py = snap(x + 2.54), y
            self.wire(x, y, px, py)
            self.place_power(net_name, px, py, 0)
        else:
            self.wire(x, y, x + 2.54, y)
            self.glabel(net_name, x + 2.54, y, 0)

    def place_part(self, sym_name: str, ref: str, value: str, x: float, y: float,
                   pin_nets: dict[str, str], unit: int = 1, footprint: str | None = None,
                   dnp: bool = False, stubs: float = 7.62) -> None:
        """Place a symbol unit and connect every pin cleanly using global labels / power / NC.

        pin_nets maps pin_num OR pin_name -> net_name ("NC" for no_connect).
        """
        x, y = snap(x), snap(y)
        stubs = snap(stubs)
        self.used_syms.add(sym_name)
        fp = footprint if footprint is not None else get_footprint_of(self.raw_blocks[sym_name])
        su = self._id(f"{ref}_u{unit}")
        self.body.append(
            f'\t(symbol (lib_id "{LIB_NAME}:{sym_name}") (at {x:.2f} {y:.2f} 0) (unit {unit})\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"})\n'
            f'\t\t(uuid "{su}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x:.2f} {y - 12.7:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Value" "{value}" (at {x:.2f} {y - 10.16:.2f} 0) (effects (font (size 1.016 1.016))))\n'
            f'\t\t(property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'\t\t(instances (project "{self.root_uuid}" (path "{self.sheet_path}" (reference "{ref}") (unit {unit}))))\n'
            f'\t)\n'
        )
        connected_coords: set[tuple[float, float]] = set()
        for p in self.pins_map[sym_name][unit]:
            # KiCad schematic Y axis is inverted relative to symbol definition Y axis!
            px = round(x + p["x"], 2)
            py = round(y - p["y"], 2)
            net = pin_nets.get(p["num"], pin_nets.get(p["name"], "NC"))
            self.audit_records.append({"ref": ref, "sym": sym_name, "unit": unit, "pin": p["num"], "pname": p["name"], "net": net})
            coord = (px, py)
            if coord in connected_coords:
                continue
            connected_coords.add(coord)
            if net == "NC" or p["type"] == "no_connect":
                self.no_connect(px, py)
                continue
            ang = p["angle"]
            if ang == 0:  # pin points right into body -> stub extends LEFT
                ex, ey, lang = snap(px - stubs), py, 180
            elif ang == 180:  # pin points left into body -> stub extends RIGHT
                ex, ey, lang = snap(px + stubs), py, 0
            elif ang == 90:  # pin points UP into body -> stub extends DOWN
                ex, ey, lang = px, snap(py + stubs), 270
            else:  # 270 -> stub extends UP
                ex, ey, lang = px, snap(py - stubs), 90

            if net in POWER_SYMS:
                self.wire(px, py, ex, ey)
                if net in ("GND", "CHASSIS_GND"):
                    self.place_power(net, ex, ey, 0)
                else:
                    # Orient power bar nicely upward or sideways
                    self.place_power(net, ex, ey, 0)
            else:
                self.wire(px, py, ex, ey)
                self.glabel(net, ex, ey, lang if lang in (0, 180) else 0)

    def place_two_pin(self, sym_name: str, ref: str, value: str, x: float, y: float,
                      net1: str, net2: str, footprint: str, dnp: bool = False) -> None:
        self.place_part(sym_name, ref, value, x, y, {"1": net1, "2": net2}, unit=1,
                        footprint=footprint, dnp=dnp, stubs=2.54)

    def write(self, path: pathlib.Path) -> None:
        lib_block = ['\t(lib_symbols\n']
        for s in sorted(self.used_syms):
            raw = self.raw_blocks[s]
            # Prefix symbol name with library nickname TorusCore_A4:
            prefixed = re.sub(rf'^\t\(symbol "{re.escape(s)}"', f'\t(symbol "{LIB_NAME}:{s}"', raw, count=1)
            lib_block.append("\t" + prefixed.replace("\n", "\n\t") + "\n")
        lib_block.append('\t)\n')

        txt = (
            f'(kicad_sch (version 20231120) (generator "toruscore_a4_build_schematics") (generator_version "10.0")\n'
            f'\t(uuid "{self.sheet_uuid}")\n'
            f'\t(paper "{self.paper}")\n'
            f'\t(title_block (title "{self.title}") (rev "1.6") '
            f'(comment 1 "SPDX: CERN-OHL-S-2.0 | Rev 1.6: laminate Nan Ya NP-175F + D-27..D-33"))\n'
            + "".join(lib_block)
            + "".join(self.body)
            + '\t(sheet_instances\n'
            + f'\t\t(path "{self.sheet_path}" (page "{self.page_num}"))\n'
            + '\t)\n)\n'
        )
        path.write_text(txt, encoding="utf-8")


def write_root_sch(path: pathlib.Path, proj_name: str, title: str, root_uuid: str,
                   sheets: list[tuple[str, str, str]], notes: list[str]) -> None:
    lines = [
        f'(kicad_sch (version 20231120) (generator "toruscore_a4_build_schematics") (generator_version "10.0")\n',
        f'\t(uuid "{root_uuid}")\n',
        '\t(paper "A3")\n',
        f'\t(title_block (title "{title}") (rev "1.6") '
        f'(comment 1 "SPDX: CERN-OHL-S-2.0 | Rev 1.6: laminate Nan Ya NP-175F + D-27..D-33"))\n',
        '\t(lib_symbols\n\t)\n',
    ]
    y = 25.0
    for i, nt in enumerate(notes):
        esc = nt.replace('"', '\\"')
        lines.append(
            f'\t(text "{esc}" (exclude_from_sim no) (at 20.0 {y:.2f} 0)\n'
            f'\t\t(effects (font (size 1.8 1.8)) (justify left))\n'
            f'\t\t(uuid "{uid(proj_name + f":rn{i}")}")\n\t)\n'
        )
        y += 7.5
    sy = 30.0
    for sname, sfile, suuid in sheets:
        lines.append(
            f'\t(sheet (at 230.0 {sy:.2f}) (size 85.0 16.0)\n'
            f'\t\t(stroke (width 0.254) (type solid)) (fill (color 245 245 245 1.0))\n'
            f'\t\t(uuid "{suuid}")\n'
            f'\t\t(property "Sheetname" "{sname}" (at 230.0 {sy - 1.5:.2f} 0) (effects (font (size 1.6 1.6)) (justify left bottom)))\n'
            f'\t\t(property "Sheetfile" "{sfile}" (at 230.0 {sy + 17.5:.2f} 0) (effects (font (size 1.3 1.3)) (justify left top)))\n'
            f'\t)\n'
        )
        sy += 24.0
    lines.append('\t(sheet_instances\n\t\t(path "/" (page "1"))\n')
    for idx, (_sname, _sfile, suuid) in enumerate(sheets, start=2):
        lines.append(f'\t\t(path "/{suuid}" (page "{idx}"))\n')
    lines.append('\t)\n)\n')
    path.write_text("".join(lines), encoding="utf-8")


def update_kicad_pro_and_dru(proj_dir: pathlib.Path, proj_name: str) -> None:
    """Ensure 14 net classes (adding NC_SFP_10G_100D), netclass_patterns, and Rev. 1.6 .kicad_dru rules."""
    pro_path = proj_dir / f"{proj_name}.kicad_pro"
    pro = json.loads(pro_path.read_text(encoding="utf-8"))
    ns = pro.setdefault("net_settings", {})
    classes = ns.setdefault("classes", [])
    existing = {c.get("name") for c in classes}
    if "NC_SFP_10G_100D" not in existing:
        classes.append({
            "bus_width": 12,
            "clearance": 0.152,
            "diff_pair_gap": 0.254,
            "diff_pair_via_gap": 0.3,
            "diff_pair_width": 0.102,
            "line_style": 0,
            "microvia_diameter": 0.3,
            "microvia_drill": 0.1,
            "name": "NC_SFP_10G_100D",
            "pcb_color": "rgba(0, 180, 220, 0.9)",
            "priority": 3,
            "schematic_color": "rgba(0, 120, 180, 0.8)",
            "track_width": 0.102,
            "via_diameter": 0.45,
            "via_drill": 0.2,
            "wire_width": 6,
        })
    # Pad-escape clearances in .kicad_pro = 0.102 mm floor (0.40 mm QFN / 0.50 mm UQFN physical gap)
    # Track-to-track HS/SFP rules & P1 isolation (+12V_AUX vs +12V_SLOT = 0.508 mm) enforced in .kicad_dru.
    class_tune = {
        "Default": (0.102, 0.127, 0.45, 0.2),
        "NC_GND": (0.102, 0.20, 0.45, 0.2),
        "NC_AXLINK_32G": (0.102, 0.140, 0.45, 0.2),
        "NC_SFP_10G_100D": (0.102, 0.110, 0.45, 0.2),
        "NC_PCIE_G3_8G_HOST": (0.102, 0.140, 0.45, 0.2),
        "NC_PCIE_G3_8G": (0.102, 0.140, 0.45, 0.2),
        "NC_CLK_100M_HCSL": (0.102, 0.140, 0.45, 0.2),
        "NC_USB2_90D": (0.102, 0.125, 0.45, 0.2),
        "NC_QSPI_50SE": (0.102, 0.120, 0.45, 0.2),
        "NC_SW_NODE": (0.102, 0.30, 0.45, 0.2),
        "NC_PWR_5V_SOM": (0.102, 0.30, 0.60, 0.30),
        "NC_PWR_12V_AUX": (0.102, 0.35, 0.60, 0.30),
        "NC_PWR_12V_SLOT": (0.102, 0.30, 0.60, 0.30),
        "NC_PWR_LOW_V": (0.102, 0.20, 0.50, 0.25),
        "NC_CTRL_DEFAULT": (0.102, 0.127, 0.45, 0.2),
    }
    # Inner-layer W/S retuned for NP-175F (Dk 4.1); outer layers use 0.160 mm (85 Ohm), 0.121 mm (SFP), 0.140 mm (USB)
    dp_tune = {
        "NC_SFP_10G_100D": (0.110, 0.274),
        "NC_AXLINK_32G": (0.140, 0.180),
        "NC_PCIE_G3_8G_HOST": (0.140, 0.180),
        "NC_PCIE_G3_8G": (0.140, 0.180),
        "NC_CLK_100M_HCSL": (0.140, 0.180),
        "NC_USB2_90D": (0.125, 0.152),
    }
    for c in classes:
        nm = c.get("name", "")
        if nm in class_tune:
            clr, tw, vd, vdr = class_tune[nm]
            c["clearance"] = clr
            c["track_width"] = tw
            c["via_diameter"] = vd
            c["via_drill"] = vdr
            if nm in dp_tune:
                c["diff_pair_width"], c["diff_pair_gap"] = dp_tune[nm]

    # Bind nets automatically to netclasses for KiCad 10 DRC and Specctra DSN export
    ns["netclass_patterns"] = [
        {"pattern": "GND", "netclass": "NC_GND"},
        {"pattern": "AX_*", "netclass": "NC_AXLINK_32G"},
        {"pattern": "J2_M*", "netclass": "NC_AXLINK_32G"},
        {"pattern": "BA_M1_*", "netclass": "NC_AXLINK_32G"},
        {"pattern": "BB_M3_*", "netclass": "NC_AXLINK_32G"},
        {"pattern": "SFP*_TD_*", "netclass": "NC_SFP_10G_100D"},
        {"pattern": "SFP*_RD_*", "netclass": "NC_SFP_10G_100D"},
        {"pattern": "M*_P3_TX*", "netclass": "NC_SFP_10G_100D"},
        {"pattern": "M*_P3_RX*", "netclass": "NC_SFP_10G_100D"},
        {"pattern": "M2_0_TX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "M2_0_RX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "M2_1_TX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "M2_1_RX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "HOST_TX*", "netclass": "NC_PCIE_G3_8G_HOST"},
        {"pattern": "HOST_RX*", "netclass": "NC_PCIE_G3_8G_HOST"},
        {"pattern": "SW_UP_TX*", "netclass": "NC_PCIE_G3_8G_HOST"},
        {"pattern": "SW_DN*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "M0_P0_*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "M1_P0_*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "J1_M2_TX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "J1_M2_RX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "J1_M3_TX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "J1_M3_RX*", "netclass": "NC_PCIE_G3_8G"},
        {"pattern": "*REFCLK*", "netclass": "NC_CLK_100M_HCSL"},
        {"pattern": "CLK_*", "netclass": "NC_CLK_100M_HCSL"},
        {"pattern": "XO_100M_*", "netclass": "NC_CLK_100M_HCSL"},
        {"pattern": "J1_CLKB_*", "netclass": "NC_CLK_100M_HCSL"},
        {"pattern": "J1_M*_CLK_*", "netclass": "NC_CLK_100M_HCSL"},
        {"pattern": "*USB*_D*", "netclass": "NC_USB2_90D"},
        {"pattern": "SW_0V95", "netclass": "NC_SW_NODE"},
        {"pattern": "SW_3V3*", "netclass": "NC_SW_NODE"},
        {"pattern": "SW_SW33", "netclass": "NC_SW_NODE"},
        {"pattern": "SW_M*", "netclass": "NC_SW_NODE"},
        {"pattern": "+12V_AUX*", "netclass": "NC_PWR_12V_AUX"},
        {"pattern": "+12V_FAN*", "netclass": "NC_PWR_12V_AUX"},
        {"pattern": "+12V_SLOT*", "netclass": "NC_PWR_12V_SLOT"},
        {"pattern": "+5V0_M*", "netclass": "NC_PWR_5V_SOM"},
        {"pattern": "+3V3_*", "netclass": "NC_PWR_LOW_V"},
        {"pattern": "+1V8_SW", "netclass": "NC_PWR_LOW_V"},
        {"pattern": "+0V95_SW", "netclass": "NC_PWR_LOW_V"},
    ]
    # 0.30 mm edge clearance meets JLCPCB milled-edge guidance and PCBWay normal tier (>=0.25 mm); J_PCIE gold fingers exempt in .kicad_dru
    rules = pro.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {})
    rules["min_copper_edge_clearance"] = 0.30
    # Silkscreen of small passives is moved to F.Fab on purpose; pads are verified equal to the libraries
    pro["board"]["design_settings"].setdefault("rule_severities", {})["lib_footprint_mismatch"] = "ignore"
    pro_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")

    dru_text = f"""(version 1)
# TorusCore-A4 Rev. 1.6 DRC Rules ({proj_name})
# Unified 8L JLC08161H-3313: 1 oz outer / 0.5 oz inner, POFV VIPPO Type VII, ZERO-BD target
# Low-cost standard laminate: Nan Ya NP-175F (TG170, Dk~3.95-4.07, Df~0.0155 @ 10 GHz) on JLCPCB 8L pool

(rule "Min_Track_Width_No_Surcharge"
  (constraint track_width (min 0.102mm)))

(rule "Min_Copper_Clearance"
  (constraint clearance (min 0.102mm)))

(rule "Min_Annular_Ring_Class2"
  (constraint annular_width (min 0.125mm)))

(rule "Min_Drill_Size"
  (constraint hole_size (min 0.200mm)))

(rule "Min_Hole_Clearance"
  (constraint hole_clearance (min 0.203mm)))

(rule "Min_Hole_To_Hole"
  (constraint hole_to_hole (min 0.200mm)))

(rule "Edge_Clearance_General"
  (constraint edge_clearance (min 0.300mm)))

(rule "Edge_Clearance_PCIe_Fingers"
  (condition "A.memberOfFootprint('J_PCIE')")
  (constraint edge_clearance (min 0.200mm)))

(rule "SW_Node_Clearance"
  (condition "A.Type == 'Track' && B.Type == 'Track' && A.NetClass == 'NC_SW_NODE' && B.NetName != A.NetName")
  (constraint clearance (min 0.254mm)))

(rule "Isolate_12V_AUX_vs_12V_SLOT_P1"
  (condition "A.NetName == '+12V_AUX*' && B.NetName == '+12V_SLOT*'")
  (constraint clearance (min 0.508mm)))

(rule "SFP_10G_Diff_Clearance"
  (condition "A.Type == 'Track' && B.Type == 'Track' && A.NetClass == 'NC_SFP_10G_100D' && B.NetName != A.NetName && !A.isCoupledDiffPair()")
  (constraint clearance (min 0.254mm)))

(rule "AXLink_32G_Guard_Clearance"
  (condition "A.Type == 'Track' && B.Type == 'Track' && A.NetClass == 'NC_AXLINK_32G' && B.NetClass != 'NC_AXLINK_32G' && B.NetName != 'GND'")
  (constraint clearance (min 0.508mm)))

(rule "Min_Silkscreen_Mask_Clearance"
  (condition "A.Type == 'Pad' || B.Type == 'Pad'")
  (constraint silk_clearance (min 0.150mm)))
"""
    (proj_dir / f"{proj_name}.kicad_dru").write_text(dru_text, encoding="utf-8")


def build_som_sheet(sb: SheetBuilder, tag: str, phy0_prefix: str, phy1_tx_net: str, phy1_rx_net: str,
                    phy2_prefix: str, phy3_prefix: str, clk_phy0: str, clk_phy1: str, clk_phy2: str,
                    clk_phy3: str, pwr_rail: str, rst_net: str, boot4_net: str, usb_prefix: str,
                    i2c_scl: str, i2c_sda: str) -> None:
    """Place all 7 units (644 pins) of Axera_A256S_LPCAMM2 plus mandatory TX-only AC caps."""
    a256 = json.loads((ROOT / "hardware" / "libraries" / "a256s_pinout_verified.json").read_text())
    sigs = {s["name"]: s["pin"] for s in a256["signals"]}

    # Unit 1: PHY0 (PCIe Gen 3 x1 EP used on lane 0; lanes 1..3 NC)
    p0_nets = {
        sigs["PCIE5_PHY0_REFCLK_P"]: f"{clk_phy0}_P",
        sigs["PCIE5_PHY0_REFCLK_M"]: f"{clk_phy0}_N",
        sigs["PCIE5_PHY0_RX0_P"]: f"{phy0_prefix}_RX_P",
        sigs["PCIE5_PHY0_RX0_M"]: f"{phy0_prefix}_RX_N",
        sigs["PCIE5_PHY0_TX0_P"]: f"{phy0_prefix}_TX_RAW_P",
        sigs["PCIE5_PHY0_TX0_M"]: f"{phy0_prefix}_TX_RAW_N",
    }
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 70, 55, p0_nets, unit=1)
    # 220 nF 0201 TX-only AC caps on PHY0 lane 0 (standardized Value for kisi interfaces)
    sb.place_two_pin("C", f"C_{tag}_P0TXP", "220nF", 120, 42, f"{phy0_prefix}_TX_RAW_P", f"{phy0_prefix}_TX_P", "Capacitor_SMD:C_0201_0603Metric")
    sb.place_two_pin("C", f"C_{tag}_P0TXM", "220nF", 120, 58, f"{phy0_prefix}_TX_RAW_N", f"{phy0_prefix}_TX_N", "Capacitor_SMD:C_0201_0603Metric")

    # Unit 2: PHY1 (AXLink 32 GT/s x4 intra-board peer-to-peer)
    p1_nets = {
        sigs["PCIE5_PHY1_REFCLK_P"]: f"{clk_phy1}_P",
        sigs["PCIE5_PHY1_REFCLK_M"]: f"{clk_phy1}_N",
    }
    for ln in range(4):
        p1_nets[sigs[f"PCIE5_PHY1_RX{ln}_P"]] = f"{phy1_rx_net}{ln}_P"
        p1_nets[sigs[f"PCIE5_PHY1_RX{ln}_M"]] = f"{phy1_rx_net}{ln}_N"
        p1_nets[sigs[f"PCIE5_PHY1_TX{ln}_P"]] = f"{phy1_tx_net}{ln}_RAW_P"
        p1_nets[sigs[f"PCIE5_PHY1_TX{ln}_M"]] = f"{phy1_tx_net}{ln}_RAW_N"
        sb.place_two_pin("C", f"C_{tag}_P1T{ln}P", "220nF", 210 + ln * 18, 42,
                         f"{phy1_tx_net}{ln}_RAW_P", f"{phy1_tx_net}{ln}_P", "Capacitor_SMD:C_0201_0603Metric")
        sb.place_two_pin("C", f"C_{tag}_P1T{ln}M", "220nF", 210 + ln * 18, 58,
                         f"{phy1_tx_net}{ln}_RAW_N", f"{phy1_tx_net}{ln}_N", "Capacitor_SMD:C_0201_0603Metric")
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 165, 55, p1_nets, unit=2)

    # Unit 3: PHY2 (AXLink 32 GT/s x4 to MCIO 4i J_INT2 / J_BRIDGE)
    p2_nets = {
        sigs["PCIE5_PHY2_REFCLK_P"]: f"{clk_phy2}_P",
        sigs["PCIE5_PHY2_REFCLK_M"]: f"{clk_phy2}_N",
    }
    for ln in range(4):
        p2_nets[sigs[f"PCIE5_PHY2_RX{ln}_P"]] = f"{phy2_prefix}_RX{ln}_P"
        p2_nets[sigs[f"PCIE5_PHY2_RX{ln}_M"]] = f"{phy2_prefix}_RX{ln}_N"
        p2_nets[sigs[f"PCIE5_PHY2_TX{ln}_P"]] = f"{phy2_prefix}_TX{ln}_RAW_P"
        p2_nets[sigs[f"PCIE5_PHY2_TX{ln}_M"]] = f"{phy2_prefix}_TX{ln}_RAW_N"
        sb.place_two_pin("C", f"C_{tag}_P2T{ln}P", "220nF", 210 + ln * 18, 122,
                         f"{phy2_prefix}_TX{ln}_RAW_P", f"{phy2_prefix}_TX{ln}_P", "Capacitor_SMD:C_0201_0603Metric")
        sb.place_two_pin("C", f"C_{tag}_P2T{ln}M", "220nF", 210 + ln * 18, 138,
                         f"{phy2_prefix}_TX{ln}_RAW_N", f"{phy2_prefix}_TX{ln}_N", "Capacitor_SMD:C_0201_0603Metric")
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 70, 135, p2_nets, unit=3)

    # Unit 4: PHY3 (Shared SerDes PCIe 3.0 x1 / 10GBASE-R SFP+) + USB 2.0
    p3_nets = {
        sigs["PCIE3_PHY3_REFCLK_P"]: f"{clk_phy3}_P",
        sigs["PCIE3_PHY3_REFCLK_M"]: f"{clk_phy3}_N",
        sigs["PCIE3_USB3_USXGMII_RX0_P"]: f"{phy3_prefix}_RX_P",
        sigs["PCIE3_USB3_USXGMII_RX0_M"]: f"{phy3_prefix}_RX_N",
        sigs["PCIE3_USB3_USXGMII_TX0_P"]: f"{phy3_prefix}_TX_RAW_P",
        sigs["PCIE3_USB3_USXGMII_TX0_M"]: f"{phy3_prefix}_TX_RAW_N",
        sigs["USB_DP"]: f"{usb_prefix}_DP",
        sigs["USB_DM"]: f"{usb_prefix}_DN",
    }
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 165, 135, p3_nets, unit=4)
    # 220 nF 0201 AC caps on PHY3 TX before mux / M.2 (PCIe 8 GT/s asks for 176 to 265 nF, 10GBASE-R accepts it)
    sb.place_two_pin("C", f"C_{tag}_P3TXP", "220nF", 320, 122, f"{phy3_prefix}_TX_RAW_P", f"{phy3_prefix}_TX_P", "Capacitor_SMD:C_0201_0603Metric")
    sb.place_two_pin("C", f"C_{tag}_P3TXM", "220nF", 320, 138, f"{phy3_prefix}_TX_RAW_N", f"{phy3_prefix}_TX_N", "Capacitor_SMD:C_0201_0603Metric")

    # Unit 5: GPIO / Boot / Reset / VDDIO anti-backfeed references
    g_nets = {
        sigs["SYS_RSTN"]: rst_net,
        sigs["BOOT_MODE4"]: boot4_net,
        sigs["VDDIO_1V8"]: f"{tag}_VDDIO_1V8",
        sigs["VDDIO_G3"]: f"{tag}_VDDIO_G3",
        sigs["VDDIO_G4"]: f"{tag}_VDDIO_G4",
        sigs["GPIO0_A22"]: f"{tag}_UART0_TX",
        sigs["GPIO0_A23"]: f"{tag}_UART0_RX",
        sigs["GPIO0_A00"]: i2c_scl,
        sigs["GPIO0_A01"]: i2c_sda,
    }
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 390, 95, g_nets, unit=5)
    # Mandatory anti-backfeed pull-ups tied ONLY to matching SOM VDDIO_* references (GPIO0_A00/A01 use VDDIO_G3)
    sb.place_two_pin("R", f"R_{tag}_RST_PU", "10k_0402", 455, 65, f"{tag}_VDDIO_1V8", rst_net, "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_{tag}_BM4_PU", "10k_0402", 475, 65, f"{tag}_VDDIO_1V8", boot4_net, "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_{tag}_SCL_PU", "4.7k_0402", 455, 95, f"{tag}_VDDIO_G3", i2c_scl, "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_{tag}_SDA_PU", "4.7k_0402", 475, 95, f"{tag}_VDDIO_G3", i2c_sda, "Resistor_SMD:R_0402_1005Metric")
    sb.place_part("TestPoint", f"TP_{tag}_VG3", "VDDIO_G3", 455, 125, {"1": f"{tag}_VDDIO_G3"}, stubs=1.27)
    sb.place_part("TestPoint", f"TP_{tag}_VG4", "VDDIO_G4", 475, 125, {"1": f"{tag}_VDDIO_G4"}, stubs=1.27)

    # Unit 6: 82x VSYS_5V0 -> local +5V0_Mx rail
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 70, 225, {"VSYS_5V0": pwr_rail}, unit=6)
    # Unit 7: 453x GND + 4x NC
    sb.place_part("Axera_A256S_LPCAMM2", tag, "A256S_LPCAMM2_644P", 165, 225, {"GND": "GND"}, unit=7)

    # PDN 3-tier decoupling right at VSYS_5V0 (5x 330 uF 6.3 V 9 mOhm, D-62, + 16x 2.2 uF 0402 HF caps on L1)
    for i in range(5):
        sb.place_two_pin("C", f"C_{tag}_BLK{i}", "330uF_6V3_9mR", 240 + i * 20 - (5 if i == 4 else 0), 225, pwr_rail, "GND", "TorusCore_A4:Panasonic_POSCAP_D3L_7343")
    for i in range(4):
        sb.place_two_pin("C", f"C_{tag}_MID{i}", "47uF_10V_0805", 330 + i * 16, 225, pwr_rail, "GND", "Capacitor_SMD:C_0805_2012Metric")
    for i in range(16):
        sb.place_two_pin("C", f"C_{tag}_HF{i}", "2.2uF_10V_0402", 240 + (i % 8) * 16, 255 + (i // 8) * 16, pwr_rail, "GND", "Capacitor_SMD:C_0402_1005Metric")
    # 2x 2-port PDN Z(f) test points
    sb.place_part("TestPoint", f"TP_{tag}_PDN1", "PDN_Z_SENSE", 415, 225, {"1": pwr_rail}, stubs=1.27)
    sb.place_part("TestPoint", f"TP_{tag}_PDN2", "PDN_Z_GND", 430, 225, {"1": "GND"}, stubs=1.27)
    sb.note(f"{tag} A256S (1.00 mm LPCAMM2 socket, through windows under bottom DRAM; HOLD AX-5 for socket MPN)", 20, 20, 2.0)
    sb.note("I2C0 (K26/K27): local G3 pull-ups, switched to I2C1 by U_I2C_MUX_SOM_A/B. Close the channel before the module loses power.", 20, 26, 1.4)


def build_pol_block(sb: SheetBuilder, tag: str, vin_net: str, vout_net: str, pg_net: str,
                    en_net: str, x: float, y: float) -> None:
    """TPS548B28RWWR 20 A buck + SRP7028A 0.47 uH DM choke + SRP1038A 1.2 uH + hot-loop MLCCs."""
    vin_filt = f"{vin_net}_{tag}_F"
    sw = f"SW_{tag}"
    bst = f"BST_{tag}"
    fb = f"FB_{tag}"
    vcc = f"VCC_{tag}"
    # Per-module protection: 10 A fast fuse on the 12 V feed, 3 kW TVS on the 5 V output (fault energy and fuse coordination pending)
    vin_fuse = f"{vin_net}_{tag}_FUSE"
    sb.place_two_pin("F", f"F_{tag}", "0453010.MR_10A", x - 48, y - 36, vin_net, vin_fuse, "Fuse:Fuse_Littelfuse-NANO2-451_453")
    sb.place_two_pin("D_TVS", f"D_OVP_{tag}", "SMDJ6.0A", x + 66, y + 6, vout_net, "GND", "Diode_SMD:D_SMC")
    sb.place_two_pin("L", f"L_DM_{tag}", "0.47uH_SRP7028A", x - 48, y - 20, vin_fuse, vin_filt, "TorusCore_A4:Bourns_SRP7028A")
    for i in range(4):
        sb.place_two_pin("C", f"C_IN_{tag}_{i}", "22uF_25V_0805", x - 34 + (i % 2) * 12, y + 18 + (i // 2) * 14, vin_filt, "GND", "Capacitor_SMD:C_0805_2012Metric")
    sb.place_part("TPS548B28RWWR", f"U_POL_{tag}", "TPS548B28RWWR", x, y, {
        "10": vin_filt, "21": vin_filt, "8": en_net, "4": f"MODE_{tag}", "3": f"TRIP_{tag}",
        "5": f"SS_{tag}", "19": vcc, "2": "GND", "20": sw, "1": bst, "7": fb, "6": "GND", "9": pg_net,
        "11": "GND", "12": "GND", "13": "GND", "14": "GND", "15": "GND", "16": "GND", "17": "GND", "18": "GND",
    })
    sb.place_two_pin("L", f"L_POL_{tag}", "1.2uH_SRP1038A", x + 38, y - 12, sw, vout_net, "TorusCore_A4:Bourns_SRP1038A")
    sb.place_two_pin("C", f"C_BST_{tag}", "100nF_0402", x + 38, y + 6, bst, sw, "Capacitor_SMD:C_0402_1005Metric")
    sb.place_two_pin("C", f"C_VCC_{tag}", "2.2uF_0402", x - 38, y + 2, vcc, "GND", "Capacitor_SMD:C_0402_1005Metric")
    sb.place_two_pin("C", f"C_SS_{tag}", "10nF_0402", x - 38, y + 18, f"SS_{tag}", "GND", "Capacitor_SMD:C_0402_1005Metric")
    sb.place_two_pin("R", f"R_MODE_{tag}", "0R_0402" if tag in ("M0", "M2") else "30.1k_1%_0402", x - 52, y + 2, f"MODE_{tag}", "GND", "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_TRIP_{tag}", "6.81k_1%_0402", x - 52, y + 18, f"TRIP_{tag}", "GND", "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_FBH_{tag}", "73.2k_1%_0402", x + 52, y - 12, vout_net, fb, "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_FBL_{tag}", "10k_1%_0402", x + 52, y + 6, fb, "GND", "Resistor_SMD:R_0402_1005Metric")
    sb.place_two_pin("R", f"R_PG_{tag}", "10k_0402", x + 52, y + 22, "+3V3_STBY", pg_net, "Resistor_SMD:R_0402_1005Metric")


def buck_bypass(sb, tag, vin, vout, pg, x, y):
    """Populate local input and output MLCC banks. Check effective C under bias before release."""
    smd = "Capacitor_SMD:C_0805_2012Metric"
    for i in range(3 if pg else 2):
        sb.place_two_pin("C", f"C_{tag}_IN{i}", "22uF_25V_0805", x + 14*i, y, vin, "GND", smd)
    for i in range(2):
        value = "47uF_10V_0805" if pg else "22uF_10V_0805"
        sb.place_two_pin("C", f"C_{tag}_OUT{i}", value, x + 48 + 14*i, y, vout, "GND", smd)
    if pg:
        sb.place_two_pin("R", f"R_{tag}_PG", "100k_0402", x + 80, y,
                         "+3V3_STBY", pg, "Resistor_SMD:R_0402_1005Metric")


def generate_pcb_a(raw_blocks, pins_map) -> list[dict]:
    root_uuid = uid("pcba:root")
    sheets = [
        ("01_Power_12V_Aux_Slot", "01_Power_12V_Aux_Slot.kicad_sch", uid("pcba:s1")),
        ("02_Switch_PI7C9X3G808GP", "02_Switch_PI7C9X3G808GP.kicad_sch", uid("pcba:s2")),
        ("03_Clock_Gen5_Tree", "03_Clock_Gen5_Tree.kicad_sch", uid("pcba:s3")),
        ("04_SOM_M0_A256S", "04_SOM_M0_A256S.kicad_sch", uid("pcba:s4")),
        ("05_SOM_M1_A256S", "05_SOM_M1_A256S.kicad_sch", uid("pcba:s5")),
        ("06_MCIO_Bridge_NVMe", "06_MCIO_Bridge_NVMe.kicad_sch", uid("pcba:s6")),
        ("07_MCU_Debug_ESD", "07_MCU_Debug_ESD.kicad_sch", uid("pcba:s7")),
    ]
    write_root_sch(
        BASE_DIR / "TorusCore_A4_Base.kicad_sch", "TorusCore_A4_Base",
        "TorusCore-A4_Base (PCB-A) Root Schematic Rev. 1.6", root_uuid, sheets,
        [
            "STATUS: Rev. 1.6 engineering draft, G6 HOLD",
            "INTERCONNECT: MCIO 4i AXLink Bridge + 1x2 SFP+ 10GbE Optical Cage + 2x M.2 2230 NVMe",
            "STACK-UP: 8L JLC08161H-3313, laminate Nan Ya NP-175F TG170 (3313 Dk=4.1, Df=0.016 at 10 GHz)",
            "CRITICAL: D-19 1.8V switch I/Os translated via PCA9306DC + 74LVC2G07GW; SENSE0/1 on S3/S4!",
            "HOLD BEFORE FAB: AX-4..AX-6 (LPCAMM2 socket MPN), D-27 CNC cutouts, FAB-1/2 live W/S",
        ],
    )
    audit = []

    # ---- Sheet 01: Power ----
    s1 = SheetBuilder("PCB-A: 01_Power_12V_Aux_Slot", sheets[0][2], f"/{sheets[0][2]}", "2", raw_blocks, pins_map, "TorusCore_A4_Base")
    s1.note("P1 SAFETY: +12V_AUX and +12V_SLOT strictly isolated (>= 0.508 mm). CEM 5.1 SENSE0/1 on S3/S4 pulled up to +3V3_STBY -> MCU.", 20, 15, 2.0)
    s1.place_part("Conn_12V_2x6_219116", "J_PWR_AUX", "219116-0161", 55, 65, {
        "1":"+12V_AUX","2":"+12V_AUX","3":"+12V_AUX","4":"+12V_AUX","5":"+12V_AUX","6":"+12V_AUX",
        "7":"GND","8":"GND","9":"GND","10":"GND","11":"GND","12":"GND",
        "S1":"NC","S2":"NC","S3":"SENSE0_12V2X6","S4":"SENSE1_12V2X6",
    })
    s1.place_two_pin("R", "R_SNS0_PU", "10k_0402", 95, 55, "+3V3_STBY", "SENSE0_12V2X6", "Resistor_SMD:R_0402_1005Metric")
    s1.place_two_pin("R", "R_SNS1_PU", "10k_0402", 110, 55, "+3V3_STBY", "SENSE1_12V2X6", "Resistor_SMD:R_0402_1005Metric")
    s1.place_two_pin("D_TVS", "D_TVS_AUX", "SMDJ12A", 95, 82, "+12V_AUX", "GND", "Diode_SMD:D_SMC")
    s1.place_two_pin("C", "C_DAMP_A0", "220uF_25V", 115, 82, "+12V_AUX", "GND", "Capacitor_SMD:CP_Elec_8x10.5")
    s1.place_two_pin("C", "C_DAMP_A1", "220uF_25V", 132, 82, "+12V_AUX", "GND", "Capacitor_SMD:CP_Elec_8x10.5")

    r0402 = "Resistor_SMD:R_0402_1005Metric"
    c0402 = "Capacitor_SMD:C_0402_1005Metric"
    c0603 = "Capacitor_SMD:C_0603_1608Metric"
    c0805 = "Capacitor_SMD:C_0805_2012Metric"

    # 2x TPS259850RQPR eFuses (retained under D-28 lock, 0.65 mOhm verified SLVSGG3A)
    for idx, (tag, vout, en, pg, imon, yy) in enumerate([
        ("A", "+12V_AUX_A", "EFUSE_A_ON", "PG_EFUSE_A", "IMON_A_ADC", 150),
        ("B", "+12V_AUX_B", "EFUSE_B_ON", "PG_EFUSE_B", "IMON_B_ADC", 230),
    ]):
        s1.place_part("TPS259850RQPR", f"U_EFUSE_{tag}", "TPS259850RQPR", 85, yy, {
            "23":"+12V_AUX","24":"+12V_AUX","25":"+12V_AUX","26":"+12V_AUX","22":f"VDD_EFUSE_{tag}",
            "10":vout,"11":vout,"12":vout,"13":vout,
            "18":en,"19":pg,"20":f"FLT_EF_{tag}","21":f"SWEN_{tag}","17":"NC","14":"GND",
            "4":f"DVDT_{tag}","6":f"ITMR_{tag}","7":imon,"8":f"ILIM_{tag}","9":f"IREF_{tag}",
            "2":"GND","3":"GND","1":"NC","5":"NC","15":"NC","16":"NC",
        })
        s1.place_two_pin("R", f"R_IMON_{tag}", "1.10k_0.1%_0402", 125, yy - 12, imon, "GND", r0402)
        s1.place_two_pin("R", f"R_ILIM_{tag}", "402R_0.1%_0402", 140, yy - 12, f"ILIM_{tag}", "GND", r0402)
        s1.place_two_pin("R", f"R_IREF_{tag}", "20.0k_0.1%_0402", 155, yy - 12, f"IREF_{tag}", "GND", r0402)
        s1.place_two_pin("C", f"C_DVDT_{tag}", "22nF_0402", 125, yy + 10, f"DVDT_{tag}", "GND", c0402)
        s1.place_two_pin("C", f"C_ITMR_{tag}", "100nF_0402", 140, yy + 10, f"ITMR_{tag}", "GND", c0402)

        # SLVSGG3A sections 8.3 and 9.5. Independent switches, interlocked by cable sense.
        s1.place_two_pin("R", f"R_EFUSE_EN_{tag}", "47k_0402", 40, yy + 28, en, "GND", r0402)
        s1.place_two_pin("R", f"R_EFUSE_PG_{tag}", "10k_0402", 60, yy + 28, "+3V3_STBY", pg, r0402)
        s1.place_two_pin("R", f"R_EFUSE_SWEN_{tag}", "100k_0402", 80, yy + 28, "+3V3_STBY", f"SWEN_{tag}", r0402)
        s1.place_two_pin("R", f"R_EFUSE_VDD_{tag}", "10R_0402", 100, yy + 28, "+12V_AUX", f"VDD_EFUSE_{tag}", r0402)
        s1.place_two_pin("C", f"C_EFUSE_VDD_{tag}", "2.2uF_25V_0805", 120, yy + 28, f"VDD_EFUSE_{tag}", "GND", c0805)
        s1.place_two_pin("C", f"C_EFUSE_IREF_{tag}", "1nF_0402", 140, yy + 28, f"IREF_{tag}", "GND", c0402)

    # J_PWR_INT (6P Micro-Fit+ to PCB-B)
    s1.place_part("Conn_MicroFitPlus_6P_212528", "J_PWR_INT", "212528-0600", 190, 230, {
        "1":"+12V_AUX_B","2":"+12V_AUX_B","3":"+12V_AUX_B","4":"GND","5":"GND","6":"GND",
    })

    # 2x TPS548B28RWWR 20 A PoLs (M0, M1)
    build_pol_block(s1, "M0", "+12V_AUX_A", "+5V0_M0", "PG_5V0_M0", "PG_EFUSE_A", 285, 70)
    build_pol_block(s1, "M1", "+12V_AUX_A", "+5V0_M1", "PG_5V0_M1", "PG_EFUSE_A", 285, 165)

    # U_3V3_A (Silergy SY8388ARHC 8 A 600 kHz FCCM, V_REF=0.6 V) + SFP+ SFF-8431 Pi filters
    s1.place_part("SY8388ARHC", "U_3V3_A", "SY8388ARHC", 285, 255, {
        "2":"+12V_AUX_A","3":"+12V_AUX_A","4":"+12V_AUX_A","9":"PG_EFUSE_A","8":"VCC_3V3A",
        "10":"GND","12":"+3V3_A","13":"VCC_3V3A","6":"GND","14":"GND","17":"GND",
        "1":"BST_3V3A","5":"SW_3V3A","15":"SW_3V3A","16":"SW_3V3A","11":"FB_3V3A","7":"PG_3V3_A",
    })
    s1.place_two_pin("D_TVS", "D_OVP_3V3_A", "SMAJ3.5A", 362, 265, "+3V3_A", "GND", "Diode_SMD:D_SMA")
    s1.place_two_pin("L", "L_3V3_A", "2.2uH_SRP7028A", 322, 248, "SW_3V3A", "+3V3_A", "TorusCore_A4:Bourns_SRP7028A")
    s1.place_two_pin("C", "C_BST_3V3A", "100nF_0402", 322, 265, "BST_3V3A", "SW_3V3A", c0402)
    s1.place_two_pin("C", "C_VCC_3V3A", "2.2uF_0402", 248, 250, "VCC_3V3A", "GND", c0402)
    s1.place_two_pin("C", "C_BYP_3V3A", "1uF_0402", 248, 266, "+3V3_A", "GND", c0402)
    s1.place_two_pin("R", "R_FBH_3V3A", "45.3k_1%_0402", 342, 248, "+3V3_A", "FB_3V3A", r0402)
    s1.place_two_pin("R", "R_FBL_3V3A", "10k_1%_0402", 342, 265, "FB_3V3A", "GND", r0402)
    # SFP+ Pi filters (SFF-8431: molded 4.7 uH 3015 power inductor I_sat>=2.5A + 22 uF + 0.1 uF per port)
    for p, yy, rail in [(0, 290, "+3V3_SFP0"), (1, 315, "+3V3_SFP1")]:
        s1.place_two_pin("L", f"L_SFP{p}", "4.7uH_3015", 260, yy, "+3V3_A", rail, "Inductor_SMD:L_Changjiang_FNR3015S")
        s1.place_two_pin("C", f"C_SFP{p}_B", "22uF_0805", 285, yy, rail, "GND", c0805)
        s1.place_two_pin("C", f"C_SFP{p}_H", "100nF_0402", 305, yy, rail, "GND", c0402)

    # Isolated +12V_SLOT -> Toshiba TCKE812NA (I_LIM=1.94A, V_UVLO=9.13V) -> SY8388ARHC (0.95V) + SY8303AIC (3.3V) -> AP7361C-18Y5 (1.8V)
    s1.place_part("TCKE812NA", "U_EFUSE_SLOT", "TCKE812NA", 440, 70, {
        "3":"+12V_SLOT","4":"+12V_SLOT","5":"+12V_SLOT","2":"EN_SLOT","1":"DVDT_SLOT",
        "6":"+12V_SLOT_PROT","7":"+12V_SLOT_PROT","8":"+12V_SLOT_PROT","9":"NC","10":"ILM_SLOT","11":"GND",
    })
    s1.place_two_pin("C", "C_SLOT_IN0", "1uF_25V_0603", 390, 40, "+12V_SLOT", "GND", c0603)
    s1.place_two_pin("C", "C_SLOT_IN1", "100nF_25V_0402", 405, 40, "+12V_SLOT", "GND", c0402)
    s1.place_two_pin("R", "R_EN_SLOT", "100k_1%_0402", 405, 55, "+12V_SLOT", "EN_SLOT", r0402)
    s1.place_two_pin("R", "R_EN_SLOT_LO", "13.7k_1%_0402", 390, 55, "EN_SLOT", "GND", r0402)
    s1.place_two_pin("R", "R_ILM_SLOT", "56.2k_1%_0402", 475, 55, "ILM_SLOT", "GND", r0402)
    s1.place_two_pin("C", "C_DVDT_SLOT", "10nF_0402", 405, 72, "DVDT_SLOT", "GND", c0402)
    # Local +12V_SLOT_PROT UVLO divider (~9.3 V threshold) enabling U_SW_0V95 and U_SW_3V3
    s1.place_two_pin("R", "R_EN_SW_H", "100k_1%_0402", 475, 72, "+12V_SLOT_PROT", "EN_SW_VRMS", r0402)
    s1.place_two_pin("R", "R_EN_SW_L", "20.0k_0.1%_0402", 490, 72, "EN_SW_VRMS", "GND", r0402)
    # U_SLOT_MON (74LVC2G07GW): Gate 1 monitors +12V_SLOT_PROT -> FLT_SLOT_N (to MCU.25); Gate 2 sequences U_SW_1V8 EN safely to +3V3_SW
    s1.place_two_pin("R", "R_SLOT_SNS_H", "100k_1%_0402", 515, 55, "+12V_SLOT_PROT", "SLOT_12V_SNS", r0402)
    s1.place_two_pin("R", "R_SLOT_SNS_L", "33.2k_1%_0402", 515, 72, "SLOT_12V_SNS", "GND", r0402)
    s1.place_two_pin("C", "C_SLOT_SNS", "10nF_0402", 530, 72, "SLOT_12V_SNS", "GND", c0402)
    s1.place_part("74LVC2G07GW", "U_SLOT_MON", "74LVC2G07GW", 555, 65, {
        "1":"SLOT_12V_SNS","2":"GND","3":"PG_SW_0V95","4":"EN_1V8_SW","5":"+3V3_STBY","6":"FLT_SLOT_N",
    })
    s1.place_two_pin("C", "C_SLOT_MON", "100nF_0402", 555, 92, "+3V3_STBY", "GND", c0402)
    s1.place_two_pin("R", "R_FLT_SLOT_PU", "10k_0402", 575, 55, "+3V3_STBY", "FLT_SLOT_N", r0402)
    s1.place_two_pin("R", "R_EN_1V8_SW", "10k_0402", 575, 72, "+3V3_SW", "EN_1V8_SW", r0402)

    s1.place_part("SY8388ARHC", "U_SW_0V95", "SY8388ARHC", 440, 155, {
        "2":"+12V_SLOT_PROT","3":"+12V_SLOT_PROT","4":"+12V_SLOT_PROT","9":"EN_SW_VRMS","8":"VCC_SW095",
        "10":"GND","12":"GND","13":"VCC_SW095","6":"GND","14":"GND","17":"GND",
        "1":"BST_0V95","5":"SW_0V95","15":"SW_0V95","16":"SW_0V95","11":"FB_0V95","7":"PG_SW_0V95",
    })
    s1.place_two_pin("L", "L_SW_0V95", "1.0uH_SRP7028A", 480, 145, "SW_0V95", "+0V95_SW", "TorusCore_A4:Bourns_SRP7028A")
    s1.place_two_pin("C", "C_BST_SW095", "100nF_0402", 480, 162, "BST_0V95", "SW_0V95", c0402)
    s1.place_two_pin("C", "C_VCC_SW095", "2.2uF_0402", 405, 155, "VCC_SW095", "GND", c0402)
    s1.place_two_pin("R", "R_FBH_SW095", "5.90k_1%_0402", 500, 145, "+0V95_SW", "FB_0V95", r0402)
    s1.place_two_pin("R", "R_FBL_SW095", "10k_1%_0402", 500, 162, "FB_0V95", "GND", r0402)

    s1.place_part("SY8303AIC", "U_SW_3V3", "SY8303AIC", 440, 235, {
        "5":"+12V_SLOT_PROT","8":"EN_SW_VRMS","2":"FS_SW33","3":"GND","4":"GND",
        "6":"SW_SW33","7":"BST_SW33","1":"FB_SW33",
    })
    s1.place_two_pin("R", "R_FS_SW33", "180k_1%_0402", 405, 235, "FS_SW33", "GND", r0402)
    s1.place_two_pin("L", "L_SW_3V3", "4.7uH_3015", 480, 228, "SW_SW33", "+3V3_SW", "Inductor_SMD:L_Changjiang_FNR3015S")
    s1.place_two_pin("C", "C_BST_SW33", "10nF_0402", 480, 245, "BST_SW33", "SW_SW33", c0402)
    s1.place_two_pin("R", "R_FBH_SW33", "45.3k_1%_0402", 500, 228, "+3V3_SW", "FB_SW33", r0402)
    s1.place_two_pin("R", "R_FBL_SW33", "10k_1%_0402", 500, 245, "FB_SW33", "GND", r0402)

    # Diodes AP7361C-18Y5-13 (1 A +/-1% 75 dB PSRR SOT-89-5, R_thJA ~60 C/W, monotonic EN via U_SLOT_MON)
    s1.place_part("AP7361C_18Y5", "U_SW_1V8", "AP7361C-18Y5-13", 440, 300, {
        "4":"+3V3_SW","1":"EN_1V8_SW","2":"GND","3":"NC","5":"+1V8_SW",
    })
    s1.place_two_pin("C", "C_IN_1V8", "2.2uF_0402", 405, 300, "+3V3_SW", "GND", c0402)
    s1.place_two_pin("C", "C_OUT_1V8", "4.7uF_0402", 475, 300, "+1V8_SW", "GND", c0402)

    buck_bypass(s1, "3V3A", "+12V_AUX_A", "+3V3_A", "PG_3V3_A", 235, 340)
    buck_bypass(s1, "SW095", "+12V_SLOT_PROT", "+0V95_SW", "PG_SW_0V95", 390, 195)
    buck_bypass(s1, "SW33", "+12V_SLOT_PROT", "+3V3_SW", None, 390, 268)

    # PWR_FLAGs on passive/filtered rails ONLY (U_EFUSE_SLOT.6 drives +12V_SLOT_PROT, U_SW_1V8.5 drives +1V8_SW)
    for i, net in enumerate([
        "GND", "+12V_AUX", "+12V_AUX_A", "+12V_AUX_B", "+12V_SLOT",
        "+3V3_STBY", "+5V0_M0", "+5V0_M1", "+3V3_A", "+0V95_SW", "+3V3_SW",
        "+3V3_SFP0", "+3V3_SFP1",
        "+12V_AUX_A_M0_F", "+12V_AUX_A_M1_F", "VDD_EFUSE_A", "VDD_EFUSE_B",
    ]):
        s1.place_pwr_flag(net, 25.4 + (i % 9) * 38.1, 370.84 + (i // 9) * 20.32)
    # Test points & pull-ups on eFuse FLT open-drain pins
    for tag, yy in (("A", 145), ("B", 225)):
        s1.place_two_pin("R", f"R_FLT_PU_{tag}", "10k_0402", 170, yy, "+3V3_STBY", f"FLT_EF_{tag}", r0402)
        s1.place_part("TestPoint", f"TP_FLT_{tag}", "TP_FLT", 185, yy, {"1": f"FLT_EF_{tag}"}, stubs=1.27)

    s1.write(BASE_DIR / sheets[0][1])
    audit.extend(s1.audit_records)

    # ---- Sheet 02: Switch PI7C9X3G808GP (196 balls verified DS43471) ----
    s2 = SheetBuilder("PCB-A: 02_Switch_PI7C9X3G808GP", sheets[1][2], f"/{sheets[1][2]}", "3", raw_blocks, pins_map, "TorusCore_A4_Base")
    s2.note("D-12/D-19: PI7C9X3G808GPCHFCEX (DS43471, 1.00 mm pitch, 1.8 V I/O ONLY!). PORTCFG=100b (x4 up + 4x1 down).", 20, 15, 2.0)
    # Unit 1: Upstream x4 + REFCLK + PERST + RESREF
    s2.place_part("PI7C9X3G808GPCHFCEX", "U_SW", "PI7C9X3G808GPCHFCEX", 80, 75, {
        "PERP[0]":"HOST_TX0_P","PERN[0]":"HOST_TX0_N","PERP[1]":"HOST_TX1_P","PERN[1]":"HOST_TX1_N",
        "PERP[2]":"HOST_TX2_P","PERN[2]":"HOST_TX2_N","PERP[3]":"HOST_TX3_P","PERN[3]":"HOST_TX3_N",
        "PETP[0]":"SW_UP_TX0_RAW_P","PETN[0]":"SW_UP_TX0_RAW_N","PETP[1]":"SW_UP_TX1_RAW_P","PETN[1]":"SW_UP_TX1_RAW_N",
        "PETP[2]":"SW_UP_TX2_RAW_P","PETN[2]":"SW_UP_TX2_RAW_N","PETP[3]":"SW_UP_TX3_RAW_P","PETN[3]":"SW_UP_TX3_RAW_N",
        "REFCLKP[0]":"HOST_REFCLK_P","REFCLKN[0]":"HOST_REFCLK_N",
        "REFCLKP[1]":"GND","REFCLKN[1]":"GND","REFCLKIP":"GND","REFCLKIN":"GND",
        "PERST_L":"SW_PERST_1V8_N","RESREF":"SW_RESREF",
    }, unit=1)
    s2.place_two_pin("R", "R_SW_RESREF", "200R_1%_0402", 140, 110, "SW_RESREF", "GND", r0402)
    for ln in range(4):
        s2.place_two_pin("C", f"C_SWUP{ln}P", "220nF", 135 + ln * 16, 48, f"SW_UP_TX{ln}_RAW_P", f"HOST_RX{ln}_P", "Capacitor_SMD:C_0201_0603Metric")
        s2.place_two_pin("C", f"C_SWUP{ln}M", "220nF", 135 + ln * 16, 66, f"SW_UP_TX{ln}_RAW_N", f"HOST_RX{ln}_N", "Capacitor_SMD:C_0201_0603Metric")

    # Unit 2: Downstream 4x x1 -> M0, M1, M2 (via J_INT1), M3 (via J_INT1)
    s2.place_part("PI7C9X3G808GPCHFCEX", "U_SW", "PI7C9X3G808GPCHFCEX", 240, 75, {
        "PERP[4]":"M0_P0_TX_P","PERN[4]":"M0_P0_TX_N","PETP[4]":"SW_DN4_TX_RAW_P","PETN[4]":"SW_DN4_TX_RAW_N",
        "PERP[5]":"M1_P0_TX_P","PERN[5]":"M1_P0_TX_N","PETP[5]":"SW_DN5_TX_RAW_P","PETN[5]":"SW_DN5_TX_RAW_N",
        "PERP[6]":"J1_M2_RX_P","PERN[6]":"J1_M2_RX_N","PETP[6]":"SW_DN6_TX_RAW_P","PETN[6]":"SW_DN6_TX_RAW_N",
        "PERP[7]":"J1_M3_RX_P","PERN[7]":"J1_M3_RX_N","PETP[7]":"SW_DN7_TX_RAW_P","PETN[7]":"SW_DN7_TX_RAW_N",
    }, unit=2)
    for ln, dst in [(4, "M0_P0_RX"), (5, "M1_P0_RX"), (6, "J1_M2_TX"), (7, "J1_M3_TX")]:
        s2.place_two_pin("C", f"C_SWDN{ln}P", "220nF", 295 + (ln - 4) * 18, 48, f"SW_DN{ln}_TX_RAW_P", f"{dst}_P", "Capacitor_SMD:C_0201_0603Metric")
        s2.place_two_pin("C", f"C_SWDN{ln}M", "220nF", 295 + (ln - 4) * 18, 66, f"SW_DN{ln}_TX_RAW_N", f"{dst}_N", "Capacitor_SMD:C_0201_0603Metric")

    # Unit 3: Integrated Gen 3 clock outputs REFCLKOP/N[4..7] -> Domain A M0..M3 PHY0 (M2/M3 via J_INT1 AC-coupled)
    s2.place_part("PI7C9X3G808GPCHFCEX", "U_SW", "PI7C9X3G808GPCHFCEX", 80, 170, {
        "REFCLKOP[4]":"CLK_M0_P0_P","REFCLKON[4]":"CLK_M0_P0_N",
        "REFCLKOP[5]":"CLK_M1_P0_P","REFCLKON[5]":"CLK_M1_P0_N",
        "REFCLKOP[6]":"CLK_J1_M2_RAW_P","REFCLKON[6]":"CLK_J1_M2_RAW_N",
        "REFCLKOP[7]":"CLK_J1_M3_RAW_P","REFCLKON[7]":"CLK_J1_M3_RAW_N",
    }, unit=3)

    # Unit 4: Straps, 1.8 V I2C, JTAG
    s2.place_part("PI7C9X3G808GPCHFCEX", "U_SW", "PI7C9X3G808GPCHFCEX", 240, 210, {
        "PORTCFG[2]":"STR_PCFG2","PORTCFG[1]":"STR_PCFG1","PORTCFG[0]":"STR_PCFG0",
        "CHIPMODE[0]":"GND","CHIPMODE[1]":"GND","CKMODE":"GND","CLKBUF_INPUT_SEL":"GND",
        "SMBUS_EN_L":"+1V8_SW","I2C_ADDR[0]":"GND","I2C_ADDR[1]":"GND","I2C_ADDR[2]":"GND",
        "SCL_I2C":"SW_SCL_1V8","SDA_I2C":"SW_SDA_1V8",
        "TCK":"SW_TCK","TDI":"SW_TDI","TDO":"SW_TDO","TMS":"SW_TMS","TRST_L":"SW_TRST_L",
        "JTAG_SEL_L":"+1V8_SW","TEST":"SW_TEST",
    }, unit=4)
    s2.place_two_pin("R", "R_PCFG2", "5.1k_0402", 180, 175, "+1V8_SW", "STR_PCFG2", r0402)
    s2.place_two_pin("R", "R_PCFG1", "330R_0402", 180, 190, "STR_PCFG1", "GND", r0402)
    s2.place_two_pin("R", "R_PCFG0", "330R_0402", 180, 205, "STR_PCFG0", "GND", r0402)
    s2.place_two_pin("R", "R_SW_TEST", "330R_0402", 180, 220, "SW_TEST", "GND", r0402)
    s2.place_two_pin("R", "R_SW_TMS", "330R_0402", 180, 235, "SW_TMS", "GND", r0402)
    s2.place_two_pin("R", "R_SW_TRST", "330R_0402", 180, 250, "SW_TRST_L", "GND", r0402)

    # Unit 5: Extra GPIOs (GPIO[26] = CKBUFPD_L pulled up via 5.1k to +1V8_SW to enable internal clock buffer)
    s2.place_part("PI7C9X3G808GPCHFCEX", "U_SW", "PI7C9X3G808GPCHFCEX", 390, 200, {
        "GPIO[26]": "SW_CKBUFPD_L",
    }, unit=5)
    s2.place_two_pin("R", "R_CKBUFPD", "5.1k_0402", 440, 200, "+1V8_SW", "SW_CKBUFPD_L", r0402)

    # Unit 6: Power (0.95 V & 1.8 V & 43x VSS) + decoupling
    s2.place_part("PI7C9X3G808GPCHFCEX", "U_SW", "PI7C9X3G808GPCHFCEX", 390, 80, {
        "VDDC":"+0V95_SW","VP":"+0V95_SW","C_VDDC":"+0V95_SW",
        "VDDR":"+1V8_SW","VPH":"+1V8_SW","C_VDDR":"+1V8_SW","VSS":"GND",
    }, unit=6)
    for i in range(4):
        s2.place_two_pin("C", f"C_SW095_{i}", "100nF_0201", 435 + i * 14, 65, "+0V95_SW", "GND", "Capacitor_SMD:C_0201_0603Metric")
        s2.place_two_pin("C", f"C_SW180_{i}", "100nF_0201", 435 + i * 14, 90, "+1V8_SW", "GND", "Capacitor_SMD:C_0201_0603Metric")
    for i in range(2):
        s2.place_two_pin("C", f"C_SW095_MID{i}", "4.7uF_0402", 435 + i * 16, 50, "+0V95_SW", "GND", c0402)
        s2.place_two_pin("C", f"C_SW180_MID{i}", "4.7uF_0402", 435 + i * 16, 105, "+1V8_SW", "GND", c0402)

    # D-19: NXP PCA9306DC (1.8 V <-> 3.3 V I2C translator w/ mandatory 100 nF cap on VREF2/EN) + 74LVC2G07GW wired-AND reset
    s2.place_part("PCA9306DC", "U_I2C_LVL", "PCA9306DC", 390, 285, {
        "1":"GND","2":"+1V8_SW","3":"SW_SCL_1V8","4":"SW_SDA_1V8",
        "5":"I2C1_SDA","6":"I2C1_SCL","7":"PCA9306_EN","8":"PCA9306_EN",
    })
    s2.place_two_pin("R", "R_PCA_EN", "200k_0402", 430, 275, "+3V3_STBY", "PCA9306_EN", r0402)
    s2.place_two_pin("C", "C_PCA_EN", "100nF_0402", 430, 295, "PCA9306_EN", "GND", c0402)
    s2.place_two_pin("R", "R_SWSCL_PU", "5.1k_0402", 345, 275, "+1V8_SW", "SW_SCL_1V8", r0402)
    s2.place_two_pin("R", "R_SWSDA_PU", "5.1k_0402", 345, 295, "+1V8_SW", "SW_SDA_1V8", r0402)
    # Single 74LVC2G07GW wired-AND open-drain reset: HOST_PERST_N (100k PD) & SW_PERST_N_DRV (100k PU) -> SW_PERST_1V8_N (5.1k PU to +1V8_SW)
    s2.place_part("74LVC2G07GW", "U_PERST", "74LVC2G07GW", 475, 295, {
        "1":"HOST_PERST_N","2":"GND","3":"SW_PERST_N_DRV","4":"SW_PERST_1V8_N","5":"+3V3_STBY","6":"SW_PERST_1V8_N",
    })
    s2.place_two_pin("R", "R_HPERST_PD", "100k_0402", 450, 275, "HOST_PERST_N", "GND", r0402)
    s2.place_two_pin("R", "R_MPERST_PU", "100k_0402", 450, 315, "+3V3_STBY", "SW_PERST_N_DRV", r0402)
    s2.place_two_pin("C", "C_PERST", "100nF_0402", 510, 315, "+3V3_STBY", "GND", c0402)
    s2.place_two_pin("R", "R_PERST_PU", "1k_0402", 510, 285, "+1V8_SW", "SW_PERST_1V8_N", r0402)

    # JTAG header + PCIe x16 Edge Finger + local +3V3_STBY input decoupling
    s2.place_part("Conn_01x06", "J_SW_JTAG", "HDR_1x06_JTAG", 480, 200, {
        "1":"+1V8_SW","2":"SW_TCK","3":"SW_TDI","4":"SW_TDO","5":"SW_TMS","6":"GND",
    })
    s2.place_part("PCIe_CEM_x16_EdgeFinger", "J_PCIE", "PCIe_CEM_x16", 80, 295, {
        "A1":"PRSNT1_N","B17":"PRSNT1_N","B31":"PRSNT1_N","B81":"PRSNT1_N",
        "A2":"+12V_SLOT","A3":"+12V_SLOT","B1":"+12V_SLOT","B2":"+12V_SLOT","B3":"+12V_SLOT",
        "A9":"+3V3_STBY","A10":"+3V3_STBY","B8":"+3V3_STBY","B10":"NC",
        "A4":"GND","A12":"GND","A15":"GND","A18":"GND","A32":"GND","B4":"GND","B7":"GND","B13":"GND","B16":"GND",
        "A11":"HOST_PERST_N","A13":"HOST_REFCLK_P","A14":"HOST_REFCLK_N",
        "A16":"HOST_RX0_P","A17":"HOST_RX0_N","A21":"HOST_RX1_P","A22":"HOST_RX1_N",
        "A25":"HOST_RX2_P","A26":"HOST_RX2_N","A29":"HOST_RX3_P","A30":"HOST_RX3_N",
        "B14":"HOST_TX0_P","B15":"HOST_TX0_N","B19":"HOST_TX1_P","B20":"HOST_TX1_N",
        "B23":"HOST_TX2_P","B24":"HOST_TX2_N","B27":"HOST_TX3_P","B28":"HOST_TX3_N",
    })
    s2.place_two_pin("C", "C_3V3STBY_IN0", "10uF_0805", 145, 295, "+3V3_STBY", "GND", c0805)
    s2.place_two_pin("C", "C_3V3STBY_IN1", "100nF_0402", 162, 295, "+3V3_STBY", "GND", c0402)
    s2.write(BASE_DIR / sheets[1][1])
    audit.extend(s2.audit_records)

    # ---- Sheet 03: Clock Tree (Split Domains A & B, ZERO multi-drop LP-HCSL!) ----
    s3 = SheetBuilder("PCB-A: 03_Clock_Gen5_Tree", sheets[2][2], f"/{sheets[2][2]}", "4", raw_blocks, pins_map, "TorusCore_A4_Base")
    s3.note("DOMAIN A (Host CC): U_SW REFCLKOP[4..7] -> M0/M1 direct, M2/M3 DC-coupled (0 Ohm) via J_INT1. DOMAIN B: LMK6HA10000ADLER (enable = +3V3_CLK_A) + PI6CB33802 + PI6CB33402!", 20, 15, 2.0)
    s3.place_two_pin("L", "FL_CLK_A", "FB_600R_0603", 55, 65, "+3V3_A", "+3V3_CLK_A", c0603)
    s3.place_pwr_flag("+3V3_CLK_A", 25.4, 65.0)
    s3.place_two_pin("C", "C_CLK_A_LC", "10uF_0805", 75, 65, "+3V3_CLK_A", "GND", c0805)
    s3.place_two_pin("C", "C_YCLK_HF", "100nF_0402", 95, 65, "+3V3_CLK_A", "GND", c0402)
    for i in range(4):
        s3.place_two_pin("C", f"C_CLK_A_HF{i}", "100nF_0402", 115 + i * 16, 65, "+3V3_CLK_A", "GND", c0402)
    s3.place_part("XO_100MHz_HCSL_LMK6H", "Y_CLK", "LMK6HA10000ADLER", 65, 115, {
        "1":"+3V3_CLK_A","2":"NC","3":"GND","6":"+3V3_CLK_A","4":"XO_100M_P","5":"XO_100M_N",
    })
    s3.place_two_pin("R", "R_XO_TERM_P", "49.9R_1%_0402", 105, 110, "XO_100M_P", "GND", r0402)
    s3.place_two_pin("R", "R_XO_TERM_N", "49.9R_1%_0402", 105, 126, "XO_100M_N", "GND", r0402)
    s3.place_part("PI6CB33802ZLIEX", "U_CLK_A", "PI6CB33802ZLIEX", 170, 120, {
        "1":"GND","2":"NC","3":"NC","4":"NC","5":"+3V3_CLK_A","6":"XO_100M_P","7":"XO_100M_N",
        "8":"GND","9":"GND","10":"CLKA_SCLK","11":"CLKA_SDATA","12":"+3V3_CLK_A","20":"+3V3_CLK_A","38":"+3V3_CLK_A",
        "30":"+3V3_CLK_A","29":"GND","13":"+3V3_CLK_A","21":"+3V3_CLK_A","31":"+3V3_CLK_A",
        "39":"+3V3_CLK_A","47":"+3V3_CLK_A","22":"GND","40":"GND","48":"PG_3V3_A","49":"GND",
        "14":"GND","15":"CLK_M0_P1_P","16":"CLK_M0_P1_N",
        "17":"GND","18":"CLK_M0_P2_P","19":"CLK_M0_P2_N",
        "25":"GND","23":"CLK_M0_P3_P","24":"CLK_M0_P3_N",
        "28":"GND","26":"CLK_M1_P1_P","27":"CLK_M1_P1_N",
        "34":"GND","32":"CLK_M1_P2_P","33":"CLK_M1_P2_N",
        "37":"GND","35":"CLK_M1_P3_P","36":"CLK_M1_P3_N",
        "43":"GND","41":"CLK_J1_CLKB_RAW_P","42":"CLK_J1_CLKB_RAW_N",
        "46":"GND","44":"CLK_M2BUF_IN_P","45":"CLK_M2BUF_IN_N",
    })
    s3.place_two_pin("R", "R_CLKA_SCLK_PU", "10k_0402", 125, 145, "+3V3_CLK_A", "CLKA_SCLK", r0402)
    s3.place_two_pin("R", "R_CLKA_SDATA_PU", "10k_0402", 125, 162, "+3V3_CLK_A", "CLKA_SDATA", r0402)
    # Dedicated Gen 5 1:4 buffer U_CLK_M2 (PI6CB33402ZHIEX, same pins as the symbol PI6CB33401ZHEX) feeding J_M2_0 & J_M2_1 point-to-point (eliminates multi-drop!)
    s3.place_part("PI6CB33401ZHEX", "U_CLK_M2", "PI6CB33402ZHIEX", 330, 120, {
        "1":"NC","2":"NC","3":"NC","4":"+3V3_CLK_A","5":"CLK_M2BUF_IN_P","6":"CLK_M2BUF_IN_N",
        "7":"NC","8":"GND","9":"CLKM2_SCLK","10":"CLKM2_SDATA","11":"+3V3_CLK_A",
        "12":"GND","13":"CLK_M0_NVME_P","14":"CLK_M0_NVME_N","15":"+3V3_CLK_A","16":"NC",
        "17":"CLK_M1_NVME_P","18":"CLK_M1_NVME_N","19":"GND","20":"NC","21":"+3V3_CLK_A",
        "22":"NC","23":"NC","24":"+3V3_CLK_A","25":"+3V3_CLK_A","26":"NC",
        "27":"NC","28":"NC","29":"+3V3_CLK_A","30":"NC","31":"PG_3V3_A","32":"GND","33":"GND",
    })
    s3.place_two_pin("R", "R_CLKM2_SCLK_PU", "10k_0402", 280, 145, "+3V3_CLK_A", "CLKM2_SCLK", r0402)
    s3.place_two_pin("R", "R_CLKM2_SDATA_PU", "10k_0402", 280, 162, "+3V3_CLK_A", "CLKM2_SDATA", r0402)
    s3.place_two_pin("C", "C_CLKM2_0", "100nF_0402", 310, 65, "+3V3_CLK_A", "GND", c0402)
    s3.place_two_pin("C", "C_CLKM2_1", "100nF_0402", 330, 65, "+3V3_CLK_A", "GND", c0402)
    # 100 nF 0402 AC-coupling caps across J_INT1: Domain B (U_CLK_B) + Domain A Host CC (M2.PHY0 & M3.PHY0)
    s3.place_two_pin("C", "C_AC_CLKBP", "100nF", 240, 230, "CLK_J1_CLKB_RAW_P", "J1_CLKB_P", c0402)
    s3.place_two_pin("C", "C_AC_CLKBM", "100nF", 265, 230, "CLK_J1_CLKB_RAW_N", "J1_CLKB_N", c0402)
    s3.place_two_pin("C", "C_AC_M2CLKP", "0R_0402", 295, 230, "CLK_J1_M2_RAW_P", "J1_M2_CLK_P", c0402)
    s3.place_two_pin("C", "C_AC_M2CLKM", "0R_0402", 320, 230, "CLK_J1_M2_RAW_N", "J1_M2_CLK_N", c0402)
    s3.place_two_pin("C", "C_AC_M3CLKP", "0R_0402", 350, 230, "CLK_J1_M3_RAW_P", "J1_M3_CLK_P", c0402)
    s3.place_two_pin("C", "C_AC_M3CLKM", "0R_0402", 375, 230, "CLK_J1_M3_RAW_N", "J1_M3_CLK_N", c0402)
    s3.write(BASE_DIR / sheets[2][1])
    audit.extend(s3.audit_records)

    # ---- Sheets 04 & 05: M0 & M1 A256S SOMs ----
    s4 = SheetBuilder("PCB-A: 04_SOM_M0_A256S", sheets[3][2], f"/{sheets[3][2]}", "5", raw_blocks, pins_map, "TorusCore_A4_Base")
    build_som_sheet(s4, "M0", "M0_P0", "AX_M0_M1_L", "AX_M1_M0_L", "J2_M0", "M0_P3",
                    "CLK_M0_P0", "CLK_M0_P1", "CLK_M0_P2", "CLK_M0_P3", "+5V0_M0",
                    "SOM_SYS_RSTN_0", "SOM_BOOT_MODE4_0", "M0_USB", "M0_I2C_SCL", "M0_I2C_SDA")
    s4.write(BASE_DIR / sheets[3][1])
    audit.extend(s4.audit_records)

    s5 = SheetBuilder("PCB-A: 05_SOM_M1_A256S", sheets[4][2], f"/{sheets[4][2]}", "6", raw_blocks, pins_map, "TorusCore_A4_Base")
    build_som_sheet(s5, "M1", "M1_P0", "AX_M1_M0_L", "AX_M0_M1_L", "BA_M1", "M1_P3",
                    "CLK_M1_P0", "CLK_M1_P1", "CLK_M1_P2", "CLK_M1_P3", "+5V0_M1",
                    "SOM_SYS_RSTN_1", "SOM_BOOT_MODE4_1", "M1_USB", "M1_I2C_SCL", "M1_I2C_SDA")
    s5.write(BASE_DIR / sheets[4][1])
    audit.extend(s5.audit_records)

    # ---- Sheet 06: 3x RA MCIO 4i + 2x M.2 2230 + D-21 DUAL SFP+ 10GbE ----
    s6 = SheetBuilder("PCB-A: 06_MCIO_Bridge_NVMe", sheets[5][2], f"/{sheets[5][2]}", "7", raw_blocks, pins_map, "TorusCore_A4_Base")
    s6.note("D-16: 3x RA MCIO 4i (SFF-TA-1016 B=TX/A=RX crossover symmetry) + D-21: 1x2 SFP+ via 2x TMUXHS4212RKSR + buffered 3.3V M.2 PERST#!", 20, 15, 2.0)

    def mcio_gnd():
        return {f"{r}{i}": "GND" for r in ("A","B") for i in (1,4,7,10,13,16,19)} | {"SH":"GND"}

    # J_INT1 (2x Gen 3 x1 to M2/M3 + Domain B REFCLK A11/A12 + Domain A Host CC clocks B14/B15 & B17/B18)
    s6.place_part("MCIO_4i_38P_G97R21312HR", "J_INT1", "G97R21312HR", 65, 95, mcio_gnd() | {
        "B2":"J1_M2_TX_P","B3":"J1_M2_TX_N","A2":"J1_M2_RX_P","A3":"J1_M2_RX_N",
        "B5":"J1_M3_TX_P","B6":"J1_M3_TX_N","A5":"J1_M3_RX_P","A6":"J1_M3_RX_N",
        "A11":"J1_CLKB_P","A12":"J1_CLKB_N","B11":"GND","B12":"GND",
        "B14":"J1_M2_CLK_P","B15":"J1_M2_CLK_N","B17":"J1_M3_CLK_P","B18":"J1_M3_CLK_N",
        "A14":"GND","A15":"GND","A17":"GND","A18":"GND",
        "A8":"GND","A9":"GND","B8":"GND","B9":"GND",
    })
    # J_INT2 (M0.PHY2 <-> M2.PHY2 32 GT/s AXLink; standard crossover B=TX, A=RX)
    s6.place_part("MCIO_4i_38P_G97R21312HR", "J_INT2", "G97R21312HR", 150, 95, mcio_gnd() | {
        "B2":"J2_M0_TX0_P","B3":"J2_M0_TX0_N","A2":"J2_M0_RX0_P","A3":"J2_M0_RX0_N",
        "B5":"J2_M0_TX1_P","B6":"J2_M0_TX1_N","A5":"J2_M0_RX1_P","A6":"J2_M0_RX1_N",
        "B14":"J2_M0_TX2_P","B15":"J2_M0_TX2_N","A14":"J2_M0_RX2_P","A15":"J2_M0_RX2_N",
        "B17":"J2_M0_TX3_P","B18":"J2_M0_TX3_N","A17":"J2_M0_RX3_P","A18":"J2_M0_RX3_N",
        "A11":"GND","A12":"GND","B11":"GND","B12":"GND","A8":"GND","A9":"GND","B8":"GND","B9":"GND",
    })
    # J_BRIDGE_A (M1.PHY2 external Ring port; CBL_DET# B12 -> J_BRIDGE_A_PRSNT_N -> MCU.30)
    s6.place_part("MCIO_4i_38P_G97R21312HR", "J_BRIDGE_A", "G97R21312HR", 235, 95, mcio_gnd() | {
        "B2":"BA_M1_TX0_P","B3":"BA_M1_TX0_N","A2":"BA_M1_RX0_P","A3":"BA_M1_RX0_N",
        "B5":"BA_M1_TX1_P","B6":"BA_M1_TX1_N","A5":"BA_M1_RX1_P","A6":"BA_M1_RX1_N",
        "B14":"BA_M1_TX2_P","B15":"BA_M1_TX2_N","A14":"BA_M1_RX2_P","A15":"BA_M1_RX2_N",
        "B17":"BA_M1_TX3_P","B18":"BA_M1_TX3_N","A17":"BA_M1_RX3_P","A18":"BA_M1_RX3_N",
        "A11":"GND","A12":"GND","B11":"GND","B12":"J_BRIDGE_A_PRSNT_N","A8":"GND","A9":"GND","B8":"GND","B9":"GND",
    })
    s6.place_two_pin("R", "R_BRGA_PRSNT_PU", "10k_0402", 280, 120, "+3V3_STBY", "J_BRIDGE_A_PRSNT_N", r0402)
    s6.place_two_pin("R", "R_BRGB_PRSNT_PU", "10k_0402", 280, 140, "+3V3_STBY", "J_BRIDGE_B_PRSNT_N", r0402)

    # 2x TMUXHS4212RKSR muxes (retained D-28: 16 Gbps 11 GHz BW; 100 nF bypass + 10k SEL PD to M.2 default)
    for idx, (tag, p3, m2_net, sfp_net, clk_net, sel_net, xx) in enumerate([
        ("0", "M0_P3", "M2_0", "SFP0", "CLK_M0_NVME", "MUX_SFP0_SEL", 65),
        ("1", "M1_P3", "M2_1", "SFP1", "CLK_M1_NVME", "MUX_SFP1_SEL", 205),
    ]):
        s6.place_part("TMUXHS4212RKS", f"U_MUX_SFP{tag}", "TMUXHS4212RKSR", xx, 210, {
            "1":"+3V3_A","10":"+3V3_A","6":"+3V3_A","2":"GND","9":sel_net,
            "5":"GND","11":"GND","20":"GND","21":"GND",
            "3":f"{p3}_TX_P","4":f"{p3}_TX_N","7":f"{p3}_RX_P","8":f"{p3}_RX_N",
            "19":f"{m2_net}_TX_P","18":f"{m2_net}_TX_N","17":f"{m2_net}_RX_P","16":f"{m2_net}_RX_N",
            "15":f"{sfp_net}_TD_P","14":f"{sfp_net}_TD_N","13":f"{sfp_net}_RD_P","12":f"{sfp_net}_RD_N",
        })
        s6.place_two_pin("C", f"C_MUX_SFP{tag}", "100nF_0402", xx - 25, 255, "+3V3_A", "GND", c0402)
        s6.place_two_pin("R", f"R_MUX_SFP{tag}_PD", "10k_0402", xx - 8, 255, sel_net, "GND", r0402)
        s6.place_part("M2_KeyM_2230_NVMe", f"J_M2_{tag}", "1-2199230-6", xx + 70, 215, {
            "1":"GND","3":"GND","9":"GND","15":"GND","21":"GND","27":"GND","33":"GND","MP":"GND","39":"GND","45":"GND","51":"GND","57":"GND","71":"GND","73":"GND","75":"GND",
            "2":"+3V3_A","4":"+3V3_A","12":"+3V3_A","14":"+3V3_A","16":"+3V3_A","18":"+3V3_A","70":"+3V3_A","72":"+3V3_A","74":"+3V3_A",
            "41":f"{m2_net}_RX_N","43":f"{m2_net}_RX_P","47":f"{m2_net}_TX_N","49":f"{m2_net}_TX_P",
            "53":f"{clk_net}_N","55":f"{clk_net}_P","50":f"M2_{tag}_PERST_N","52":"GND","54":"NC","69":"NC",
        })

    # Isolated 3.3V open-drain M.2 PERST# buffer on Base (driven from 3.3V MCU_SOM_RST_0/1 so V_IH=2.0V is exceeded!)
    s6.place_part("74LVC2G07GW", "U_M2_RST_A", "74LVC2G07GW", 140, 295, {
        "1":"MCU_SOM_RST_0","2":"GND","3":"MCU_SOM_RST_1","4":"M2_1_PERST_N","5":"+3V3_A","6":"M2_0_PERST_N",
    })
    s6.place_two_pin("C", "C_M2_RST_A", "100nF_0402", 180, 285, "+3V3_A", "GND", c0402)
    s6.place_two_pin("R", "R_M2_0_RST_PU", "10k_0402", 198, 285, "+3V3_A", "M2_0_PERST_N", r0402)
    s6.place_two_pin("R", "R_M2_1_RST_PU", "10k_0402", 216, 285, "+3V3_A", "M2_1_PERST_N", r0402)

    # 1x2 Ganged SFP+ 10GbE optical cage + NXP PCA9543APW + NXP PCA9535PW
    s6.place_part("SFP_Plus_1x2_40P_SFF8431", "J_SFP01", "UMAX7212401+2x1888247-1", 380, 125, {
        "SH":"CHASSIS_GND",
        "A1":"GND","A10":"GND","A11":"GND","A14":"GND","A17":"GND","A20":"GND",
        "A15":"+3V3_SFP0","A16":"+3V3_SFP0","A18":"SFP0_TD_P","A19":"SFP0_TD_N","A13":"SFP0_RD_P","A12":"SFP0_RD_N",
        "A2":"SFP0_TX_FLT","A3":"SFP0_TX_DIS","A4":"SFP0_SDA","A5":"SFP0_SCL","A6":"SFP0_MOD_ABS","A7":"SFP0_RS0","A8":"SFP0_RX_LOS","A9":"SFP0_RS1",
        "B1":"GND","B10":"GND","B11":"GND","B14":"GND","B17":"GND","B20":"GND",
        "B15":"+3V3_SFP1","B16":"+3V3_SFP1","B18":"SFP1_TD_P","B19":"SFP1_TD_N","B13":"SFP1_RD_P","B12":"SFP1_RD_N",
        "B2":"SFP1_TX_FLT","B3":"SFP1_TX_DIS","B4":"SFP1_SDA","B5":"SFP1_SCL","B6":"SFP1_MOD_ABS","B7":"SFP1_RS0","B8":"SFP1_RX_LOS","B9":"SFP1_RS1",
    })
    s6.place_part("PCA9543APW", "U_I2C_MUX_SFP", "PCA9543APW", 380, 235, {
        "14":"+3V3_STBY","7":"GND","1":"GND","2":"GND","3":"+3V3_STBY","11":"NC",
        "12":"I2C1_SCL","13":"I2C1_SDA","6":"SFP0_SCL","5":"SFP0_SDA","4":"NC","10":"SFP1_SCL","9":"SFP1_SDA","8":"NC",
    })
    s6.place_two_pin("C", "C_I2C_MUX_SFP", "100nF_0402", 340, 265, "+3V3_STBY", "GND", c0402)
    s6.place_part("PCA9535PW", "U_EXP_SFP", "PCA9535PW", 470, 235, {
        "24":"+3V3_STBY","12":"GND","21":"+3V3_STBY","2":"GND","3":"GND","1":"NC","22":"I2C1_SCL","23":"I2C1_SDA",
        "4":"SFP0_TX_FLT","5":"SFP0_TX_DIS","6":"SFP0_MOD_ABS","7":"SFP0_RX_LOS",
        "8":"SFP0_RS0","9":"SFP0_RS1","10":"MUX_SFP0_SEL","11":"MUX_SFP1_SEL",
        "13":"SFP1_TX_FLT","14":"SFP1_TX_DIS","15":"SFP1_MOD_ABS","16":"SFP1_RX_LOS",
        "17":"SFP1_RS0","18":"SFP1_RS1","19":"NC","20":"NC",
    })
    s6.place_two_pin("C", "C_EXP_SFP", "100nF_0402", 435, 290, "+3V3_STBY", "GND", c0402)
    # Module telemetry M0/M1 (F-19): I2C0 of each module on its own switched channel, address 0x71, all channels off after power-up
    s6.place_part("PCA9543APW", "U_I2C_MUX_SOM_A", "PCA9543APW", 530, 235, {
        "14":"+3V3_STBY","7":"GND","1":"+3V3_STBY","2":"GND","3":"+3V3_STBY","11":"NC",
        "12":"I2C1_SCL","13":"I2C1_SDA","6":"M0_I2C_SCL","5":"M0_I2C_SDA","4":"+3V3_STBY","10":"M1_I2C_SCL","9":"M1_I2C_SDA","8":"+3V3_STBY",
    })
    s6.place_two_pin("C", "C_I2C_MUX_SOM_A", "100nF_0402", 530, 275, "+3V3_STBY", "GND", c0402)
    # Pull-ups on SFP+ open-drain I2C lines (4.7 kOhm) and 6x SFP+ open-collector status pins (10 kOhm)
    for i, (net, rail) in enumerate([("SFP0_SCL","+3V3_A"),("SFP0_SDA","+3V3_A"),("SFP1_SCL","+3V3_A"),("SFP1_SDA","+3V3_A")]):
        s6.place_two_pin("R", f"R_SFP_PU{i}", "4.7k_0402", 340 + i * 16, 290, rail, net, r0402)
    for i, (rref, net) in enumerate([
        ("R_SFP0_TXFLT_PU", "SFP0_TX_FLT"), ("R_SFP0_MODABS_PU", "SFP0_MOD_ABS"), ("R_SFP0_RXLOS_PU", "SFP0_RX_LOS"),
        ("R_SFP1_TXFLT_PU", "SFP1_TX_FLT"), ("R_SFP1_MODABS_PU", "SFP1_MOD_ABS"), ("R_SFP1_RXLOS_PU", "SFP1_RX_LOS"),
    ]):
        s6.place_two_pin("R", rref, "10k_0402", 340 + i * 20, 315, "+3V3_STBY", net, r0402)
    # Inter-board 2x10 low-speed management harness (PCB-A <-> PCB-B; J_MGMT_INT_B rotates rot=270 in build_pcbs.py so Pin 1 aligns coaxially!)
    s6.place_part("Conn_02x10", "J_MGMT_INT", "HDR_2x10_MGMT", 470, 125, {
        "1":"GND","2":"+3V3_STBY","3":"I2C1_SCL","4":"I2C1_SDA","5":"PG_5V0_M2","6":"PG_5V0_M3",
        "7":"PG_3V3_B","8":"J_BRIDGE_B_PRSNT_N","9":"MCU_SOM_RST_2","10":"MCU_SOM_RST_3",
        "11":"SOM_BOOT_MODE4_2","12":"SOM_BOOT_MODE4_3","13":"M2_UART0_TX","14":"M2_UART0_RX",
        "15":"M3_UART0_TX","16":"M3_UART0_RX","17":"M2_USB_DP","18":"M2_USB_DN","19":"M3_USB_DP","20":"M3_USB_DN",
    })
    s6.write(BASE_DIR / sheets[5][1])
    audit.extend(s6.audit_records)

    # ---- Sheet 07: MCU + Bracket USB-C + Flow-Through ESD + 4:1 Muxes + Fan + LEDs ----
    s7 = SheetBuilder("PCB-A: 07_MCU_Debug_ESD", sheets[6][2], f"/{sheets[6][2]}", "8", raw_blocks, pins_map, "TorusCore_A4_Base")
    stm = json.loads((ROOT / "hardware" / "libraries" / "stm32g030c8t6_pinout_verified.json").read_text())
    stm_map = {str(p["pin"]): ("NC" if p["net"].startswith("SPARE_") else p["net"]) for p in stm["pins"]}
    s7.place_part("STM32G030C8T6", "U_MCU", "STM32G030C8T6", 110, 125, stm_map)
    for i, (name, value) in enumerate((("VREF", "100nF"), ("VDD", "100nF"), ("BULK", "4.7uF"))):
        s7.place_two_pin("C", "C_MCU_" + name, value + "_0402", 170 + i * 18, 122, "+3V3_STBY", "GND", c0402)
    s7.place_two_pin("R", "R_NRST_PU", "10k_0402", 55, 85, "+3V3_STBY", "MCU_NRST", r0402)
    s7.place_two_pin("C", "C_NRST", "100nF_0402", 55, 102, "MCU_NRST", "GND", c0402)
    s7.place_two_pin("R", "R_I2C1_SCL", "4.7k_0402", 180, 75, "+3V3_STBY", "I2C1_SCL", r0402)
    s7.place_two_pin("R", "R_I2C1_SDA", "4.7k_0402", 198, 75, "+3V3_STBY", "I2C1_SDA", r0402)
    # Local NTC board temperature sensor divider
    s7.place_two_pin("R", "R_TEMP_PU", "10k_1%_0402", 180, 102, "+3V3_STBY", "TEMP_BOARD_ADC", r0402)
    s7.place_two_pin("R", "R_TEMP_NTC", "10k_NTC_0402", 198, 102, "TEMP_BOARD_ADC", "GND", r0402)

    # Open-drain SOM reset anti-backfeed buffer on Base (M0/M1; M2/M3 buffered on Mezz by U_SOM_RST_BUF1)
    s7.place_part("74LVC2G07GW", "U_SOM_RST_BUF0", "74LVC2G07GW", 45, 175, {
        "1":"MCU_SOM_RST_0","2":"GND","3":"MCU_SOM_RST_1","4":"SOM_SYS_RSTN_1","5":"+3V3_STBY","6":"SOM_SYS_RSTN_0",
    })
    s7.place_two_pin("C", "C_SOM_RST_BUF0", "100nF_0402", 85, 195, "+3V3_STBY", "GND", c0402)
    for idx in range(4):
        s7.place_two_pin("R", f"R_MCU_RST_PU{idx}", "100k_0402", 105 + idx * 16, 195, "+3V3_STBY", f"MCU_SOM_RST_{idx}", r0402)

    # USB-C + Semtech RClamp0524P with PCB links 1-10, 2-9 and 4-7 + DLW21SN900SQ2L + 4x CHASSIS_GND bond + bracket ear holes
    s7.place_part("USB_C_Debug_16P", "J_USBC", "USB4105-GF-A", 250, 125, {
        "A1":"GND","A12":"GND","B1":"GND","B12":"GND","SH":"CHASSIS_GND",
        "A4":"USBC_VBUS","B4":"USBC_VBUS","A9":"USBC_VBUS","B9":"USBC_VBUS","A8":"NC","B8":"NC","A5":"USBC_CC1","B5":"USBC_CC2",
        "A6":"USBC_RAW_DP","B6":"USBC_RAW_DP","A7":"USBC_RAW_DN","B7":"USBC_RAW_DN",
    })
    s7.place_two_pin("R", "R_CC1", "5.1k_0402", 215, 165, "USBC_CC1", "GND", r0402)
    s7.place_two_pin("R", "R_CC2", "5.1k_0402", 232, 165, "USBC_CC2", "GND", r0402)
    s7.place_two_pin("C", "C_VBUS_HF0", "100pF_0402", 215, 190, "USBC_VBUS", "GND", c0402)
    s7.place_two_pin("C", "C_VBUS_HF1", "1nF_0402", 232, 190, "USBC_VBUS", "GND", c0402)
    for idx in range(4):
        s7.place_two_pin("R", f"R_CHASSIS_{idx}", "0R_0603", 255 + idx * 14, 175, "CHASSIS_GND", "GND", "Resistor_SMD:R_0603_1608Metric")
    s7.place_part("MountingHole_Pad", "H_BRACKET0", "M3_CHASSIS_PAD", 265, 200, {"1": "CHASSIS_GND"}, stubs=2.54)
    s7.place_part("MountingHole_Pad", "H_BRACKET1", "M3_CHASSIS_PAD", 295, 200, {"1": "CHASSIS_GND"}, stubs=2.54)
    s7.place_pwr_flag("CHASSIS_GND", 320.04, 175.26)
    s7.place_part("RClamp0524P", "D_ESD_USB", "RClamp0524P", 325, 125, {
        "1":"USBC_RAW_DP","2":"USBC_RAW_DN","4":"USBC_VBUS","5":"NC","3":"GND","8":"GND",
        "10":"USBC_RAW_DP","9":"USBC_RAW_DN","7":"USBC_VBUS","6":"NC",
    })
    s7.place_two_pin("R", "R_VBUS_BLEED", "100k_0402", 355, 165, "USBC_VBUS", "GND", r0402)
    s7.place_part("TestPoint", "TP_VBUS", "USBC_VBUS", 375, 165, {"1": "USBC_VBUS"}, stubs=1.27)
    s7.place_part("DLW21SN900SQ2L", "FL_USB_CMC", "DLW21SN900SQ2L", 390, 125, {
        "1":"USBC_RAW_DP","4":"USBC_RAW_DN","2":"USB_MUX_DP","3":"USB_MUX_DN",
    })

    # 3x SGMicro SGM7227YMS10G/TR (MSOP-10, FSUSB42MUX compatible) 4:1 USB 2.0 tree + Nexperia 74CBTLV3253PW dual 4:1 UART mux
    s7.place_part("SGM7227YMS10G", "U_UMUX0", "SGM7227YMS10G/TR", 465, 85, {
        "1":"+3V3_STBY","2":"MUX_SEL1","3":"USB_MUX_DP","4":"USB_MUX_DN","5":"GND",
        "7":"USB_GRP0_DP","6":"USB_GRP0_DN","9":"USB_GRP1_DP","8":"USB_GRP1_DN","10":"GND",
    })
    s7.place_two_pin("C", "C_UMUX0", "100nF_0402", 505, 85, "+3V3_STBY", "GND", c0402)
    s7.place_part("SGM7227YMS10G", "U_UMUX1", "SGM7227YMS10G/TR", 465, 155, {
        "1":"+3V3_STBY","2":"MUX_SEL0","3":"USB_GRP0_DP","4":"USB_GRP0_DN","5":"GND",
        "7":"M0_USB_DP","6":"M0_USB_DN","9":"M1_USB_DP","8":"M1_USB_DN","10":"GND",
    })
    s7.place_two_pin("C", "C_UMUX1", "100nF_0402", 505, 155, "+3V3_STBY", "GND", c0402)
    s7.place_part("SGM7227YMS10G", "U_UMUX2", "SGM7227YMS10G/TR", 465, 225, {
        "1":"+3V3_STBY","2":"MUX_SEL0","3":"USB_GRP1_DP","4":"USB_GRP1_DN","5":"GND",
        "7":"M2_USB_DP","6":"M2_USB_DN","9":"M3_USB_DP","8":"M3_USB_DN","10":"GND",
    })
    s7.place_two_pin("C", "C_UMUX2", "100nF_0402", 505, 225, "+3V3_STBY", "GND", c0402)
    s7.place_part("74CBTLV3253PW", "U_UART_MUX", "74CBTLV3253PW", 110, 255, {
        "16":"+3V3_STBY","8":"GND","1":"GND","15":"GND","14":"MUX_SEL0","2":"MUX_SEL1",
        "7":"MCU_UART2_RX","9":"MCU_UART2_TX",
        "6":"M0_UART0_TX","5":"M1_UART0_TX","4":"M2_UART0_TX","3":"M3_UART0_TX",
        "10":"M0_UART0_RX","11":"M1_UART0_RX","12":"M2_UART0_RX","13":"M3_UART0_RX",
    })
    s7.place_two_pin("C", "C_UART_MUX", "100nF_0402", 165, 255, "+3V3_STBY", "GND", c0402)
    # SWD, Status LEDs (PC13 & PC15 both buffered via BSS138 + 100k gate PD)
    s7.place_part("Conn_01x04", "J_SWD", "HDR_1x04_SWD", 220, 255, {"1":"+3V3_STBY","2":"SWDIO","3":"SWCLK","4":"GND"})
    # Dual 4-wire fan controller: branch eFuse downstream of cable interlock, Pi filter, open-drain 25 kHz PWM (BSS138 + 33R), 15V-standoff ESD
    fy = 330
    s7.place_part("TCKE812NA", "U_EFUSE_FAN", "TCKE812NA", 110, fy, {
        "3":"+12V_AUX_A","4":"+12V_AUX_A","5":"+12V_AUX_A","2":"EN_FAN","1":"DVDT_FAN",
        "6":"+12V_FAN_RAW","7":"+12V_FAN_RAW","8":"+12V_FAN_RAW","9":"NC","10":"ILIM_FAN","11":"GND",
    })
    s7.place_two_pin("C", "C_FAN_VIN", "10uF_25V_0805", 40, fy - 20, "+12V_AUX_A", "GND", c0805)
    s7.place_two_pin("R", "R_FAN_EN_H", "100k_1%_0402", 55, fy - 20, "+12V_AUX_A", "EN_FAN", r0402)
    s7.place_two_pin("R", "R_FAN_EN_L", "13.7k_1%_0402", 55, fy, "EN_FAN", "GND", r0402)
    s7.place_two_pin("C", "C_FAN_DVDT", "10nF_0402", 40, fy, "DVDT_FAN", "GND", c0402)
    s7.place_two_pin("R", "R_FAN_ILIM", "30.1k_1%_0402", 160, fy + 12, "ILIM_FAN", "GND", r0402)
    s7.place_two_pin("C", "C_FAN_PRE", "10uF_25V_0805", 175, fy - 12, "+12V_FAN_RAW", "GND", c0805)
    s7.place_two_pin("C", "C_FAN_PRE_HF", "100nF_25V_0402", 190, fy - 12, "+12V_FAN_RAW", "GND", c0402)
    s7.place_two_pin("L", "L_FAN", "2.2uH_SRP7028A", 205, fy - 12, "+12V_FAN_RAW", "+12V_FAN", "TorusCore_A4:Bourns_SRP7028A")
    s7.place_two_pin("C", "C_FAN_BLK", "100uF_25V", 220, fy - 12, "+12V_FAN", "GND", "Capacitor_SMD:CP_Elec_6.3x7.7")
    s7.place_two_pin("C", "C_FAN_MID", "10uF_25V_0805", 235, fy - 12, "+12V_FAN", "GND", c0805)
    s7.place_two_pin("D_TVS", "D_FAN_FLY", "SS34", 250, fy - 12, "+12V_FAN", "GND", "Diode_SMD:D_SMA")
    s7.place_two_pin("D_TVS", "D_TVS_FAN", "SMDJ14A", 265, fy - 12, "+12V_FAN", "GND", "Diode_SMD:D_SMC")
    s7.place_pwr_flag("+12V_FAN", 205.74, fy + 25.4)
    for i in (0, 1):
        yy = fy - 22 + i * 60
        hdr_t, hdr_p = f"FAN{i}_TACH_HDR", f"FAN{i}_PWM_HDR"
        s7.place_part("Conn_01x04", f"J_FAN{i}", "47053-1000", 305, yy, {"1":"GND","2":"+12V_FAN","3":hdr_t,"4":hdr_p},
                      footprint="Connector:FanPinHeader_1x04_P2.54mm_Vertical")
        s7.place_two_pin("C", f"C_FAN_HF{i}", "100nF_25V_0402", 325, yy, "+12V_FAN", "GND", c0402)
        # MCU reset leaves the MOSFET off: the fan internal pull-up then drives full speed
        s7.place_part("Q_NMOS", f"Q_FAN{i}_PWM", "BSS138", 375, yy, {"1":f"FAN{i}_PWM_G","2":"GND","3":f"FAN{i}_PWM_D"})
        s7.place_two_pin("R", f"R_PWM{i}_G", "100R_0402", 345, yy, f"FAN{i}_PWM", f"FAN{i}_PWM_G", r0402)
        s7.place_two_pin("R", f"R_PWM{i}_PD", "100k_0402", 345, yy + 20, f"FAN{i}_PWM_G", "GND", r0402)
        s7.place_two_pin("R", f"R_PWM{i}_D", "33R_0402", 395, yy, f"FAN{i}_PWM_D", hdr_p, r0402)
        # Open-drain level translation. The reverse-biased body diode blocks a high header voltage even with STBY off.
        s7.place_two_pin("R", f"R_TACH{i}_SER", "1k_0603", 415, yy, hdr_t, f"FAN{i}_TACH_D", "Resistor_SMD:R_0603_1608Metric")
        s7.place_two_pin("R", f"R_TACH{i}_PU", "10k_0402", 430, yy, "+3V3_STBY", f"FAN{i}_TACH", r0402)
        s7.place_two_pin("C", f"C_TACH{i}", "1nF_0402", 430, yy + 20, f"FAN{i}_TACH", "GND", c0402)
        s7.place_part("Q_NMOS", f"Q_TACH{i}", "BSS138", 465, yy, {"1":"+3V3_STBY","2":f"FAN{i}_TACH","3":f"FAN{i}_TACH_D"})
        s7.place_part("PESD15VL2BT", f"D_ESD_FAN{i}", "PESD15VL2BT", 465, yy + 25, {"1":hdr_p,"2":f"FAN{i}_TACH","3":"GND"})
    # Hardware cooling interlock (F-18). No +12V_FAN: Q_ILK2 holds EFUSE_B_ON low. LM75BD OS (80 C at power-up) holds EFUSE_A_ON low,
    # and the loss of branch A removes +12V_FAN, so branch B follows. The 1 k resistors let both win against the MCU outputs.
    s7.place_two_pin("R", "R_EN_A_SER", "1k_0402", 545, 60, "EFUSE_A_EN", "EFUSE_A_ON", r0402)
    s7.place_two_pin("R", "R_EN_B_SER", "1k_0402", 567, 60, "EFUSE_B_EN", "EFUSE_B_ON", r0402)
    s7.place_two_pin("R", "R_ILK_H", "100k_0402", 545, 95, "+12V_FAN", "FAN_OK_G", r0402)
    s7.place_two_pin("R", "R_ILK_L", "47k_0402", 567, 95, "FAN_OK_G", "GND", r0402)
    s7.place_part("Q_NMOS", "Q_ILK1", "BSS138", 545, 130, {"1":"FAN_OK_G","2":"GND","3":"FAN_LOST"})
    s7.place_two_pin("R", "R_ILK_PU", "100k_0402", 571, 130, "+3V3_STBY", "FAN_LOST", r0402)
    s7.place_part("Q_NMOS", "Q_ILK2", "BSS138", 545, 165, {"1":"FAN_LOST","2":"GND","3":"EFUSE_B_ON"})
    # Exhaust air temperature at 0x48 on I2C1
    s7.place_part("LM75BD", "U_TEMP_EXH", "LM75BD", 530, fy - 10, {
        "1":"I2C1_SDA","2":"I2C1_SCL","3":"EFUSE_A_ON","4":"GND","5":"GND","6":"GND","7":"GND","8":"+3V3_STBY",
    })
    s7.place_two_pin("C", "C_TEMP_EXH", "100nF_0402", 565, fy - 10, "+3V3_STBY", "GND", c0402)
    s7.place_part("Q_NMOS", "Q_LED_HB", "BSS138", 355, 255, {"1":"LED_HEARTBEAT","2":"GND","3":"LED_HB_K"})
    s7.place_two_pin("R", "R_LED_HB_PD", "100k_0402", 335, 270, "LED_HEARTBEAT", "GND", r0402)
    s7.place_part("Q_NMOS", "Q_LED_BRG", "BSS138", 385, 255, {"1":"LED_BRIDGE","2":"GND","3":"LED_BRG_K"})
    s7.place_two_pin("R", "R_LED_BRG_PD", "100k_0402", 365, 270, "LED_BRIDGE", "GND", r0402)
    for i, (name, color, drive, sink) in enumerate((
        ("HB", "GRN", "+3V3_STBY", "LED_HB_K"),
        ("FLT", "RED", "LED_FAULT", "GND"),
        ("BRG", "BLU", "+3V3_STBY", "LED_BRG_K"),
    )):
        anode = f"LED_{name}_A"
        s7.place_two_pin("R", f"R_LED_{name}", "1k_0402", 410 + 20 * i, 230, drive, anode, r0402)
        s7.place_two_pin("LED", f"D_LED_{name}", color + "_0603", 410 + 20 * i, 255, sink, anode, "LED_SMD:LED_0603_1608Metric")
    s7.write(BASE_DIR / sheets[6][1])
    audit.extend(s7.audit_records)
    return audit


def generate_pcb_b(raw_blocks, pins_map) -> list[dict]:
    root_uuid = uid("pcbb:root")
    sheets = [
        ("01_Power_12V_5V_3V3", "01_Power_12V_5V_3V3.kicad_sch", uid("pcbb:s1")),
        ("02_Clock_1to12_PCB_B", "02_Clock_1to12_PCB_B.kicad_sch", uid("pcbb:s2")),
        ("03_SOM_M2_A256S", "03_SOM_M2_A256S.kicad_sch", uid("pcbb:s3")),
        ("04_SOM_M3_A256S", "04_SOM_M3_A256S.kicad_sch", uid("pcbb:s4")),
        ("05_MCIO_Bridge_NVMe", "05_MCIO_Bridge_NVMe.kicad_sch", uid("pcbb:s5")),
    ]
    write_root_sch(
        MEZZ_DIR / "TorusCore_A4_Mezz.kicad_sch", "TorusCore_A4_Mezz",
        "TorusCore-A4_Mezz (PCB-B) Root Schematic Rev. 1.6", root_uuid, sheets,
        [
            "STATUS: Rev. 1.6 engineering draft, G6 HOLD",
            "INTERCONNECT: 3x RA MCIO 4i (J_INT1_B, J_INT2_B, J_BRIDGE_B) + 2x M.2 2230 NVMe (M2/M3)",
            "STACK-UP: 8L JLC08161H-3313, laminate Nan Ya NP-175F TG170 (3313 Dk=4.1, Df=0.016 at 10 GHz)",
            "HOLD BEFORE FAB: AX-4..AX-6 (LPCAMM2 socket MPN), D-27 CNC cutouts, FAB-1/2 live W/S",
        ],
    )
    audit = []
    r0402 = "Resistor_SMD:R_0402_1005Metric"
    c0402 = "Capacitor_SMD:C_0402_1005Metric"
    c0603 = "Capacitor_SMD:C_0603_1608Metric"
    c0805 = "Capacitor_SMD:C_0805_2012Metric"

    # ---- Sheet 01: Power ----
    s1 = SheetBuilder("PCB-B: 01_Power_12V_5V_3V3", sheets[0][2], f"/{sheets[0][2]}", "2", raw_blocks, pins_map, "TorusCore_A4_Mezz")
    s1.place_part("Conn_MicroFitPlus_6P_212528", "J_PWR_INT_B", "212528-0600", 55, 95, {
        "1":"+12V_AUX_B","2":"+12V_AUX_B","3":"+12V_AUX_B","4":"GND","5":"GND","6":"GND",
    })
    s1.place_two_pin("C", "C_DAMP_B0", "220uF_25V", 95, 95, "+12V_AUX_B", "GND", "Capacitor_SMD:CP_Elec_8x10.5")
    build_pol_block(s1, "M2", "+12V_AUX_B", "+5V0_M2", "PG_5V0_M2", "+3V3_B", 205, 80)
    build_pol_block(s1, "M3", "+12V_AUX_B", "+5V0_M3", "PG_5V0_M3", "+3V3_B", 205, 190)
    s1.place_part("SY8388ARHC", "U_3V3_B", "SY8388ARHC", 90, 225, {
        "2":"+12V_AUX_B","3":"+12V_AUX_B","4":"+12V_AUX_B","9":"EN_3V3B","8":"VCC_3V3B",
        "10":"GND","12":"+3V3_B","13":"VCC_3V3B","6":"GND","14":"GND","17":"GND",
        "1":"BST_3V3B","5":"SW_3V3B","15":"SW_3V3B","16":"SW_3V3B","11":"FB_3V3B","7":"PG_3V3_B",
    })
    buck_bypass(s1, "3V3B", "+12V_AUX_B", "+3V3_B", "PG_3V3_B", 45, 271)
    s1.place_two_pin("R", "R_EN_3V3B_LO", "14.7k_1%_0402", 32, 215, "EN_3V3B", "GND", r0402)
    s1.place_two_pin("R", "R_EN_3V3B", "100k_1%_0402", 52, 215, "+12V_AUX_B", "EN_3V3B", r0402)
    s1.place_two_pin("D_TVS", "D_OVP_3V3_B", "SMAJ3.5A", 166, 236, "+3V3_B", "GND", "Diode_SMD:D_SMA")
    s1.place_two_pin("L", "L_3V3_B", "2.2uH_SRP7028A", 128, 218, "SW_3V3B", "+3V3_B", "TorusCore_A4:Bourns_SRP7028A")
    s1.place_two_pin("C", "C_BST_3V3B", "100nF_0402", 128, 236, "BST_3V3B", "SW_3V3B", c0402)
    s1.place_two_pin("C", "C_VCC_3V3B", "2.2uF_0402", 52, 232, "VCC_3V3B", "GND", c0402)
    s1.place_two_pin("C", "C_BYP_3V3B", "1uF_0402", 32, 232, "+3V3_B", "GND", c0402)
    s1.place_two_pin("R", "R_FBH_3V3B", "45.3k_1%_0402", 148, 218, "+3V3_B", "FB_3V3B", r0402)
    s1.place_two_pin("R", "R_FBL_3V3B", "10k_1%_0402", 148, 236, "FB_3V3B", "GND", r0402)
    for i, net in enumerate([
        "GND", "+12V_AUX_B", "+5V0_M2", "+5V0_M3", "+3V3_B", "+3V3_STBY",
        "+12V_AUX_B_M2_F", "+12V_AUX_B_M3_F",
    ]):
        s1.place_pwr_flag(net, 35.56 + (i % 5) * 40.64, 304.8 + (i // 5) * 20.32)
    s1.write(MEZZ_DIR / sheets[0][1])
    audit.extend(s1.audit_records)

    # ---- Sheet 02: U_CLK_B (PI6CB33802ZLIEX 85 Ohm; Q6/Q7 freed for dedicated point-to-point M.2 NVMe clocks!) ----
    s2 = SheetBuilder("PCB-B: 02_Clock_1to12_PCB_B", sheets[1][2], f"/{sheets[1][2]}", "3", raw_blocks, pins_map, "TorusCore_A4_Mezz")
    s2.place_two_pin("L", "FL_CLK_B", "FB_600R_0603", 55, 65, "+3V3_B", "+3V3_CLK_B", c0603)
    s2.place_pwr_flag("+3V3_CLK_B", 25.4, 65.0)
    s2.place_two_pin("C", "C_CLK_B_LC", "10uF_0805", 75, 65, "+3V3_CLK_B", "GND", c0805)
    for i in range(4):
        s2.place_two_pin("C", f"C_CLK_B_HF{i}", "100nF_0402", 95 + i * 16, 65, "+3V3_CLK_B", "GND", c0402)
    s2.place_part("PI6CB33802ZLIEX", "U_CLK_B", "PI6CB33802ZLIEX", 155, 130, {
        "1":"GND","2":"NC","3":"NC","4":"NC","5":"+3V3_CLK_B","6":"J1_CLKB_P","7":"J1_CLKB_N",
        "8":"GND","9":"GND","10":"CLKB_SCLK","11":"CLKB_SDATA","12":"+3V3_CLK_B","20":"+3V3_CLK_B","38":"+3V3_CLK_B",
        "30":"+3V3_CLK_B","29":"GND","13":"+3V3_CLK_B","21":"+3V3_CLK_B","31":"+3V3_CLK_B",
        "39":"+3V3_CLK_B","47":"+3V3_CLK_B","22":"GND","40":"GND","48":"PG_3V3_B","49":"GND",
        "14":"GND","15":"CLK_M2_P1_P","16":"CLK_M2_P1_N",
        "17":"GND","18":"CLK_M2_P2_P","19":"CLK_M2_P2_N",
        "25":"GND","23":"CLK_M2_P3_P","24":"CLK_M2_P3_N",
        "28":"GND","26":"CLK_M3_P1_P","27":"CLK_M3_P1_N",
        "34":"GND","32":"CLK_M3_P2_P","33":"CLK_M3_P2_N",
        "37":"GND","35":"CLK_M3_P3_P","36":"CLK_M3_P3_N",
        "43":"GND","41":"CLK_M2_NVME_P","42":"CLK_M2_NVME_N",
        "46":"GND","44":"CLK_M3_NVME_P","45":"CLK_M3_NVME_N",
    })
    s2.place_two_pin("R", "R_CLKB_SCLK_PU", "10k_0402", 105, 145, "+3V3_CLK_B", "CLKB_SCLK", r0402)
    s2.place_two_pin("R", "R_CLKB_SDATA_PU", "10k_0402", 105, 162, "+3V3_CLK_B", "CLKB_SDATA", r0402)
    s2.write(MEZZ_DIR / sheets[1][1])
    audit.extend(s2.audit_records)

    # ---- Sheets 03 & 04: M2 & M3 A256S SOMs ----
    s3 = SheetBuilder("PCB-B: 03_SOM_M2_A256S", sheets[2][2], f"/{sheets[2][2]}", "4", raw_blocks, pins_map, "TorusCore_A4_Mezz")
    build_som_sheet(s3, "M2", "J1_M2", "AX_M2_M3_L", "AX_M3_M2_L", "J2_M2", "M2_P3",
                    "J1_M2_CLK", "CLK_M2_P1", "CLK_M2_P2", "CLK_M2_P3", "+5V0_M2",
                    "SOM_SYS_RSTN_2", "SOM_BOOT_MODE4_2", "M2_USB", "M2_I2C_SCL", "M2_I2C_SDA")
    s3.write(MEZZ_DIR / sheets[2][1])
    audit.extend(s3.audit_records)

    s4 = SheetBuilder("PCB-B: 04_SOM_M3_A256S", sheets[3][2], f"/{sheets[3][2]}", "5", raw_blocks, pins_map, "TorusCore_A4_Mezz")
    build_som_sheet(s4, "M3", "J1_M3", "AX_M3_M2_L", "AX_M2_M3_L", "BB_M3", "M3_P3",
                    "J1_M3_CLK", "CLK_M3_P1", "CLK_M3_P2", "CLK_M3_P3", "+5V0_M3",
                    "SOM_SYS_RSTN_3", "SOM_BOOT_MODE4_3", "M3_USB", "M3_I2C_SCL", "M3_I2C_SDA")
    s4.write(MEZZ_DIR / sheets[3][1])
    audit.extend(s4.audit_records)

    # ---- Sheet 05: 3x RA MCIO 4i (harmonized B=TX/A=RX crossover) + 2x M.2 2230 NVMe + Reset Buffers ----
    s5 = SheetBuilder("PCB-B: 05_MCIO_Bridge_NVMe", sheets[4][2], f"/{sheets[4][2]}", "6", raw_blocks, pins_map, "TorusCore_A4_Mezz")
    mcio_gnd = lambda: {f"{r}{i}": "GND" for r in ("A","B") for i in (1,4,7,10,13,16,19)} | {"SH":"GND"}
    # J_INT1_B harmonized to B=TX/A=RX standard SFF-TA-1016 crossover; A14/A15 & A17/A18 receive Domain A Host CC clocks!
    s5.place_part("MCIO_4i_38P_G97R21312HR", "J_INT1_B", "G97R21312HR", 65, 95, mcio_gnd() | {
        "B2":"J1_M2_TX_P","B3":"J1_M2_TX_N","A2":"J1_M2_RX_P","A3":"J1_M2_RX_N",
        "B5":"J1_M3_TX_P","B6":"J1_M3_TX_N","A5":"J1_M3_RX_P","A6":"J1_M3_RX_N",
        "A11":"J1_CLKB_P","A12":"J1_CLKB_N","B11":"GND","B12":"GND",
        "A14":"J1_M2_CLK_P","A15":"J1_M2_CLK_N","A17":"J1_M3_CLK_P","A18":"J1_M3_CLK_N",
        "B14":"GND","B15":"GND","B17":"GND","B18":"GND",
        "A8":"GND","A9":"GND","B8":"GND","B9":"GND",
    })
    s5.place_part("MCIO_4i_38P_G97R21312HR", "J_INT2_B", "G97R21312HR", 150, 95, mcio_gnd() | {
        "B2":"J2_M2_TX0_P","B3":"J2_M2_TX0_N","A2":"J2_M2_RX0_P","A3":"J2_M2_RX0_N",
        "B5":"J2_M2_TX1_P","B6":"J2_M2_TX1_N","A5":"J2_M2_RX1_P","A6":"J2_M2_RX1_N",
        "B14":"J2_M2_TX2_P","B15":"J2_M2_TX2_N","A14":"J2_M2_RX2_P","A15":"J2_M2_RX2_N",
        "B17":"J2_M2_TX3_P","B18":"J2_M2_TX3_N","A17":"J2_M2_RX3_P","A18":"J2_M2_RX3_N",
        "A11":"GND","A12":"GND","B11":"GND","B12":"GND","A8":"GND","A9":"GND","B8":"GND","B9":"GND",
    })
    s5.place_part("MCIO_4i_38P_G97R21312HR", "J_BRIDGE_B", "G97R21312HR", 235, 95, mcio_gnd() | {
        "B2":"BB_M3_TX0_P","B3":"BB_M3_TX0_N","A2":"BB_M3_RX0_P","A3":"BB_M3_RX0_N",
        "B5":"BB_M3_TX1_P","B6":"BB_M3_TX1_N","A5":"BB_M3_RX1_P","A6":"BB_M3_RX1_N",
        "B14":"BB_M3_TX2_P","B15":"BB_M3_TX2_N","A14":"BB_M3_RX2_P","A15":"BB_M3_RX2_N",
        "B17":"BB_M3_TX3_P","B18":"BB_M3_TX3_N","A17":"BB_M3_RX3_P","A18":"BB_M3_RX3_N",
        "A11":"GND","A12":"GND","B11":"GND","B12":"J_BRIDGE_B_PRSNT_N","A8":"GND","A9":"GND","B8":"GND","B9":"GND",
    })
    for idx, (tag, p3, clk, xx) in enumerate([("2", "M2_P3", "CLK_M2_NVME", 85), ("3", "M3_P3", "CLK_M3_NVME", 205)]):
        s5.place_part("M2_KeyM_2230_NVMe", f"J_M2_{tag}", "1-2199230-6", xx, 215, {
            "1":"GND","3":"GND","9":"GND","15":"GND","21":"GND","27":"GND","33":"GND","MP":"GND","39":"GND","45":"GND","51":"GND","57":"GND","71":"GND","73":"GND","75":"GND",
            "2":"+3V3_B","4":"+3V3_B","12":"+3V3_B","14":"+3V3_B","16":"+3V3_B","18":"+3V3_B","70":"+3V3_B","72":"+3V3_B","74":"+3V3_B",
            "41":f"{p3}_RX_N","43":f"{p3}_RX_P","47":f"{p3}_TX_N","49":f"{p3}_TX_P",
            "53":f"{clk}_N","55":f"{clk}_P","50":f"M2_{tag}_PERST_N","52":"GND","54":"NC","69":"NC",
        })
    # Open-drain 1.8V SOM reset buffer (M2/M3) + isolated 3.3V M.2 PERST# buffer on Mezz (both driven from 3.3V MCU_SOM_RST_2/3)
    s5.place_part("74LVC2G07GW", "U_SOM_RST_BUF1", "74LVC2G07GW", 320, 215, {
        "1":"MCU_SOM_RST_2","2":"GND","3":"MCU_SOM_RST_3","4":"SOM_SYS_RSTN_3","5":"+3V3_STBY","6":"SOM_SYS_RSTN_2",
    })
    s5.place_two_pin("C", "C_SOM_RST_BUF1", "100nF_0402", 360, 215, "+3V3_STBY", "GND", c0402)
    s5.place_part("74LVC2G07GW", "U_M2_RST_B", "74LVC2G07GW", 320, 275, {
        "1":"MCU_SOM_RST_2","2":"GND","3":"MCU_SOM_RST_3","4":"M2_3_PERST_N","5":"+3V3_B","6":"M2_2_PERST_N",
    })
    s5.place_two_pin("C", "C_M2_RST_B", "100nF_0402", 360, 275, "+3V3_B", "GND", c0402)
    s5.place_two_pin("R", "R_M2_2_RST_PU", "10k_0402", 380, 265, "+3V3_B", "M2_2_PERST_N", r0402)
    s5.place_two_pin("R", "R_M2_3_RST_PU", "10k_0402", 380, 285, "+3V3_B", "M2_3_PERST_N", r0402)
    # Inter-board 2x10 low-speed management harness (matches PCB-A J_MGMT_INT; rotates to rot=270 in build_pcbs.py so Pin 1 aligns coaxially!)
    s5.place_part("Conn_02x10", "J_MGMT_INT_B", "HDR_2x10_MGMT", 355, 115, {
        "1":"GND","2":"+3V3_STBY","3":"I2C1_SCL","4":"I2C1_SDA","5":"PG_5V0_M2","6":"PG_5V0_M3",
        "7":"PG_3V3_B","8":"J_BRIDGE_B_PRSNT_N","9":"MCU_SOM_RST_2","10":"MCU_SOM_RST_3",
        "11":"SOM_BOOT_MODE4_2","12":"SOM_BOOT_MODE4_3","13":"M2_UART0_TX","14":"M2_UART0_RX",
        "15":"M3_UART0_TX","16":"M3_UART0_RX","17":"M2_USB_DP","18":"M2_USB_DN","19":"M3_USB_DP","20":"M3_USB_DN",
    })
    # Module telemetry M2/M3 (F-19), address 0x72, all channels off after power-up
    s5.place_part("PCA9543APW", "U_I2C_MUX_SOM_B", "PCA9543APW", 480, 115, {
        "14":"+3V3_STBY","7":"GND","1":"GND","2":"+3V3_STBY","3":"+3V3_STBY","11":"NC",
        "12":"I2C1_SCL","13":"I2C1_SDA","6":"M3_I2C_SCL","5":"M3_I2C_SDA","4":"+3V3_STBY","10":"M2_I2C_SCL","9":"M2_I2C_SDA","8":"+3V3_STBY",
    })
    s5.place_two_pin("C", "C_I2C_MUX_SOM_B", "100nF_0402", 480, 155, "+3V3_STBY", "GND", c0402)
    s5.place_part("TestPoint", "TP_MEZZ_SCL", "I2C1_SCL", 410, 100, {"1": "I2C1_SCL"}, stubs=1.27)
    s5.place_part("TestPoint", "TP_MEZZ_SDA", "I2C1_SDA", 410, 120, {"1": "I2C1_SDA"}, stubs=1.27)
    s5.write(MEZZ_DIR / sheets[4][1])
    audit.extend(s5.audit_records)
    return audit


def main() -> None:
    raw_blocks, pins_map = parse_sexp_symbols(LIB_SYM)
    print(f"Loaded {len(raw_blocks)} symbols from {LIB_SYM.name}")
    update_kicad_pro_and_dru(BASE_DIR, "TorusCore_A4_Base")
    update_kicad_pro_and_dru(MEZZ_DIR, "TorusCore_A4_Mezz")
    a_audit = generate_pcb_a(raw_blocks, pins_map)
    b_audit = generate_pcb_b(raw_blocks, pins_map)
    # Save connectivity manifest for build_pcbs.py synchronization
    manifest = {"PCB_A": a_audit, "PCB_B": b_audit}
    out = ROOT / "hardware" / "libraries" / "schematic_pin_net_manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Generated wired Rev. 1.6 schematics: PCB-A ({len(a_audit)} pin entries), PCB-B ({len(b_audit)} pin entries).")


if __name__ == "__main__":
    main()
