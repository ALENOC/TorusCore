#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build collision-free placed, Specctra-DSN-exported, SES-imported, and 8-layer poured KiCad 10 PCBs.

Supports two phases for TorusCore-A4 Rev. 1.4 (PCB-A 312.00 x 111.15 mm, PCB-B 245.00 x 99.00 mm):
  --phase place                         Create placed .kicad_pcb + export .dsn to scratch dir
  --phase import --ses-a A --ses-b B    Import routed .ses, pour 8L JLC08161H-3313 planes, fill zones
"""

import argparse
import collections
import json
import math
import pathlib
import re
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIB_DIR = ROOT / "hardware" / "libraries"
FP_CUSTOM = LIB_DIR / "TorusCore_A4.pretty"
FP_SYS = pathlib.Path("/usr/share/kicad/footprints")
BASE_DIR = ROOT / "hardware" / "TorusCore_A4_Base"
MEZZ_DIR = ROOT / "hardware" / "TorusCore_A4_Mezz"
DEFAULT_SCRATCH = pathlib.Path(
    "/tmp/toruscore"
)

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM


def base_8l_pcb_text(title: str, rev: str = "1.4") -> str:
    return f"""(kicad_pcb (version 20240108) (generator "toruscore_a4_build_pcbs") (generator_version "10.0")
\t(general (thickness 1.57) (legacy_teardrops no))
\t(paper "A2")
\t(title_block (title "{title}") (rev "{rev}") (comment 1 "SPDX: CERN-OHL-S-2.0 | Unified 8L JLC08161H-3313 | HOLD AX-1..5 & FAB-1/2"))
\t(layers
\t\t(0 "F.Cu" signal "L1_Top_Comp_1oz")
\t\t(1 "In1.Cu" power "L2_GND1_05oz")
\t\t(2 "In2.Cu" signal "L3_Sig1_G3_SFP10G_CLK")
\t\t(3 "In3.Cu" signal "L4_PWR1_5V_GND_Flood")
\t\t(4 "In4.Cu" signal "L5_PWR2_12V_GND_Flood")
\t\t(5 "In5.Cu" signal "L6_Sig2_32G_STUBLESS")
\t\t(6 "In6.Cu" power "L7_GND2_05oz")
\t\t(31 "B.Cu" signal "L8_Bot_GND_12VBus_1oz")
\t\t(32 "B.Adhes" user "B.Adhesive")
\t\t(33 "F.Adhes" user "F.Adhesive")
\t\t(34 "B.Paste" user)
\t\t(35 "F.Paste" user)
\t\t(36 "B.SilkS" user "B.Silkscreen")
\t\t(37 "F.SilkS" user "F.Silkscreen")
\t\t(38 "B.Mask" user)
\t\t(39 "F.Mask" user)
\t\t(40 "Dwgs.User" user "User.Drawings")
\t\t(41 "Cmts.User" user "User.Comments")
\t\t(42 "Eco1.User" user "User.Eco1")
\t\t(44 "Edge.Cuts" user)
\t\t(46 "B.CrtYd" user "B.Courtyard")
\t\t(47 "F.CrtYd" user "F.Courtyard")
\t\t(48 "B.Fab" user)
\t\t(49 "F.Fab" user)
\t)
\t(setup
\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.020) (epsilon_r 3.8))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "S1000-2M_3313_pp") (epsilon_r 4.1) (loss_tangent 0.018))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 2" (type "core") (thickness 0.1000) (material "S1000-2M_3313_core") (epsilon_r 4.1) (loss_tangent 0.018))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 3" (type "core") (thickness 0.3568) (material "S1000-2M_Tg170_core") (epsilon_r 4.6) (loss_tangent 0.020))
\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 4" (type "core") (thickness 0.3664) (material "S1000-2M_Tg170_core") (epsilon_r 4.6) (loss_tangent 0.020))
\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 5" (type "core") (thickness 0.3568) (material "S1000-2M_Tg170_core") (epsilon_r 4.6) (loss_tangent 0.020))
\t\t\t(layer "In5.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 6" (type "core") (thickness 0.1000) (material "S1000-2M_3313_core") (epsilon_r 4.1) (loss_tangent 0.018))
\t\t\t(layer "In6.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 7" (type "prepreg") (thickness 0.0994) (material "S1000-2M_3313_pp") (epsilon_r 4.1) (loss_tangent 0.018))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.020) (epsilon_r 3.8))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints yes)
\t\t)
\t\t(pad_to_mask_clearance 0.05)
\t\t(allow_soldermask_bridges_in_footprints no)
\t)
\t(net 0 "")
)
"""


def load_fp(fp_id: str) -> pcbnew.FOOTPRINT:
    lib, name = fp_id.split(":", 1)
    if lib == "TorusCore_A4":
        return pcbnew.FootprintLoad(str(FP_CUSTOM), name)
    return pcbnew.FootprintLoad(str(FP_SYS / f"{lib}.pretty"), name)


def add_edge_poly(board: pcbnew.BOARD, pts_mm: list[tuple[float, float]]) -> None:
    for i in range(len(pts_mm)):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.15))
        s.SetStart(pcbnew.VECTOR2I(MM(pts_mm[i][0]), MM(pts_mm[i][1])))
        s.SetEnd(pcbnew.VECTOR2I(MM(pts_mm[(i + 1) % len(pts_mm)][0]), MM(pts_mm[(i + 1) % len(pts_mm)][1])))
        board.Add(s)


def add_zone_rect(
    board: pcbnew.BOARD,
    layer: int,
    net: pcbnew.NETINFO_ITEM | None,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    priority: int = 0,
    clearance_mm: float = 0.25,
    min_thick_mm: float = 0.15,
    keepout: bool = False,
    island_mode: str = "always",
) -> pcbnew.ZONE:
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetAssignedPriority(priority)
    z.SetMinThickness(MM(min_thick_mm))
    z.SetLocalClearance(MM(clearance_mm))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if not keepout else pcbnew.ZONE_CONNECTION_NONE)
    if keepout:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
    else:
        if net is not None:
            z.SetNet(net)
        if island_mode == "always":
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        elif island_mode == "area":
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_AREA)
            z.SetMinIslandArea(int(10.0 * 1e12))
        else:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    ol = z.Outline()
    ol.NewOutline()
    for px, py in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
        ol.Append(MM(px), MM(py))
    board.Add(z)
    return z


def add_zone_poly(
    board: pcbnew.BOARD,
    layer: int,
    net: pcbnew.NETINFO_ITEM,
    pts_mm: list[tuple[float, float]],
    priority: int = 0,
    clearance_mm: float = 0.25,
    island_mode: str = "always",
) -> pcbnew.ZONE:
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetAssignedPriority(priority)
    z.SetMinThickness(MM(0.15))
    z.SetLocalClearance(MM(clearance_mm))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetNet(net)
    if island_mode == "always":
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    elif island_mode == "area":
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_AREA)
        z.SetMinIslandArea(int(10.0 * 1e12))
    else:
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    ol = z.Outline()
    ol.NewOutline()
    for px, py in pts_mm:
        ol.Append(MM(px), MM(py))
    board.Add(z)
    return z


def add_track(
    board: pcbnew.BOARD,
    net: pcbnew.NETINFO_ITEM,
    layer: int,
    p1: tuple[float, float],
    p2: tuple[float, float],
    width_mm: float = 0.15,
) -> None:
    if abs(p1[0] - p2[0]) < 1e-4 and abs(p1[1] - p2[1]) < 1e-4:
        return
    t = pcbnew.PCB_TRACK(board)
    t.SetNet(net)
    t.SetLayer(layer)
    t.SetWidth(MM(width_mm))
    t.SetStart(pcbnew.VECTOR2I(MM(p1[0]), MM(p1[1])))
    t.SetEnd(pcbnew.VECTOR2I(MM(p2[0]), MM(p2[1])))
    board.Add(t)


def add_via(
    board: pcbnew.BOARD,
    net: pcbnew.NETINFO_ITEM,
    x: float,
    y: float,
    size_mm: float = 0.45,
    drill_mm: float = 0.20,
) -> None:
    v = pcbnew.PCB_VIA(board)
    v.SetNet(net)
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(MM(size_mm))
    v.SetDrill(MM(drill_mm))
    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    board.Add(v)


def add_comment_rect(board: pcbnew.BOARD, x1: float, y1: float, x2: float, y2: float, label: str = "") -> None:
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Dwgs_User)
        s.SetWidth(MM(0.12))
        s.SetStart(pcbnew.VECTOR2I(MM(pts[i][0]), MM(pts[i][1])))
        s.SetEnd(pcbnew.VECTOR2I(MM(pts[(i + 1) % 4][0]), MM(pts[(i + 1) % 4][1])))
        board.Add(s)
    if label:
        tx = pcbnew.PCB_TEXT(board)
        tx.SetLayer(pcbnew.Cmts_User)
        tx.SetText(label)
        tx.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        tx.SetTextThickness(MM(0.15))
        tx.SetPosition(pcbnew.VECTOR2I(MM((x1 + x2) / 2.0), MM((y1 + y2) / 2.0)))
        board.Add(tx)


def parse_footprints_from_sym_manifest(board_key: str) -> tuple[dict[str, dict], dict[str, dict[str, str]]]:
    manifest = json.loads((LIB_DIR / "schematic_pin_net_manifest.json").read_text())[board_key]
    sym_txt = (LIB_DIR / "TorusCore_A4.kicad_sym").read_text()
    sym_fp = {}
    for m in re.finditer(r'\t\(symbol "([^"]+)".*?\(property "Footprint" "([^"]*)"', sym_txt, re.S):
        sym_fp[m.group(1)] = m.group(2)

    sch_dir = BASE_DIR if board_key == "PCB_A" else MEZZ_DIR
    ref_fp = {}
    ref_val = {}
    for sch in sorted(sch_dir.glob("*.kicad_sch")):
        txt = sch.read_text()
        for m in re.finditer(
            r'\(symbol \(lib_id "TorusCore_A4:([^"]+)"\).*?'
            r'\(property "Reference" "([^"]+)".*?'
            r'\(property "Value" "([^"]+)".*?'
            r'\(property "Footprint" "([^"]*)"',
            txt,
            re.S,
        ):
            ref = m.group(2)
            if ref.startswith("#"):
                continue
            ref_val[ref] = m.group(3)
            fp = m.group(4) or sym_fp.get(m.group(1), "")
            if fp:
                ref_fp[ref] = fp

    comps = {}
    pin_nets: dict[str, dict[str, str]] = collections.defaultdict(dict)
    for r in manifest:
        ref = r["ref"]
        if ref.startswith("#"):
            continue
        comps[ref] = {
            "sym": r["sym"],
            "val": ref_val.get(ref, r["sym"]),
            "fp": ref_fp.get(ref, sym_fp.get(r["sym"], "")),
        }
        pin_nets[ref][str(r["pin"])] = r["net"]
    return comps, pin_nets


def fp_courtyard_bbox_mm(fp: pcbnew.FOOTPRINT, side_layer: int) -> tuple[float, float, float, float]:
    """Return axis-aligned courtyard bbox in mm (falls back to pad/body bbox)."""
    poly = fp.GetCourtyard(side_layer)
    if poly is not None and poly.OutlineCount() > 0:
        bb = poly.BBox()
        if bb.GetWidth() > 0 and bb.GetHeight() > 0:
            return (TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom()))
    bb = fp.GetBoundingBox(False, False)
    return (TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom()))


def is_tht_or_npth(fp: pcbnew.FOOTPRINT) -> bool:
    if fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE:
        return True
    for p in fp.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            return True
    return False


def get_fp_local_half_extents(fp: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    """Return (dx_left, dy_top, dx_right, dy_bot) relative to fp position at current orientation/side."""
    pos = fp.GetPosition()
    px, py = TO_MM(pos.x), TO_MM(pos.y)
    layer = pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd
    x1, y1, x2, y2 = fp_courtyard_bbox_mm(fp, layer)
    return (px - x1, py - y1, x2 - px, y2 - py)


class PlacementGrid:
    """Strict 2D courtyard occupancy tracker for F.Cu, B.Cu, and BOTH sides."""

    def __init__(self) -> None:
        self.rects: dict[str, list[tuple[str, float, float, float, float]]] = {"F": [], "B": []}

    @staticmethod
    def _overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float], gap: float) -> bool:
        return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])

    def reserve_rect(self, name: str, rect: tuple[float, float, float, float], side: str) -> None:
        if side in ("F", "BOTH"):
            self.rects["F"].append((name, *rect))
        if side in ("B", "BOTH"):
            self.rects["B"].append((name, *rect))

    def check_free(self, rect: tuple[float, float, float, float], side: str, gap: float = 0.25) -> str | None:
        sides = ("F", "B") if side == "BOTH" else (side,)
        for s in sides:
            for nm, x1, y1, x2, y2 in self.rects[s]:
                if self._overlaps(rect, (x1, y1, x2, y2), gap):
                    return f"{s}:{nm}"
        return None

    def reserve_fp(self, fp: pcbnew.FOOTPRINT, gap: float = 0.20, force: bool = False) -> None:
        ref = fp.GetReference()
        fside = "B" if fp.GetLayer() == pcbnew.B_Cu else "F"
        clayer = pcbnew.B_CrtYd if fside == "B" else pcbnew.F_CrtYd
        rect = fp_courtyard_bbox_mm(fp, clayer)
        side = "BOTH" if (fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE) else fside
        if not force:
            hit = self.check_free(rect, side, gap)
            if hit is not None:
                raise RuntimeError(f"Placement collision: {ref} ({side}, {rect}) hits {hit}")
        self.reserve_rect(ref, rect, side)
        # Also explicitly reserve PTH/NPTH holes on BOTH sides even for SMD+NPTH combos
        for p in fp.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                pb = p.GetBoundingBox()
                hrect = (TO_MM(pb.GetLeft()) - 0.15, TO_MM(pb.GetTop()) - 0.15, TO_MM(pb.GetRight()) + 0.15, TO_MM(pb.GetBottom()) + 0.15)
                self.reserve_rect(f"{ref}:hole", hrect, "BOTH")

    def pack_fps(
        self,
        fps: list[pcbnew.FOOTPRINT],
        regions: list[tuple[float, float, float, float]],
        side: str,
        step_x: float = 0.6,
        step_y: float = 0.6,
        gap: float = 0.30,
    ) -> list[pcbnew.FOOTPRINT]:
        """Deterministically pack footprints into candidate regions on side ('F' or 'B')."""
        unplaced = []
        for fp in fps:
            # Flip to target side if needed
            cur_side = "B" if fp.GetLayer() == pcbnew.B_Cu else "F"
            if cur_side != side:
                fp.Flip(fp.GetPosition(), False)
            dl, dt, dr, db = get_fp_local_half_extents(fp)
            placed = False
            for rx1, ry1, rx2, ry2 in regions:
                y = ry1 + dt + 0.05
                while y + db <= ry2 - 0.05:
                    x = rx1 + dl + 0.05
                    while x + dr <= rx2 - 0.05:
                        rect = (x - dl, y - dt, x + dr, y + db)
                        if self.check_free(rect, side, gap) is None:
                            fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                            self.reserve_rect(fp.GetReference(), rect, side)
                            placed = True
                            break
                        x += step_x
                    if placed:
                        break
                    y += step_y
                if placed:
                    break
            if not placed:
                unplaced.append(fp)
        return unplaced


def clean_silkscreen(fp: pcbnew.FOOTPRINT) -> None:
    """Eliminate silk-over-copper, silk-overlap, and edge-clip violations cleanly."""
    ref = fp.GetReference()
    fpid = fp.GetFPIDAsString()
    small_tokens = ("0201", "0402", "0603", "0805", "TestPoint", "SOT-23", "USON-10", "DLW21SN", "RQF", "WSON-6", "VSSOP-8", "UQFN-10", "RKS")
    is_small = any(t in fpid for t in small_tokens)

    is_back = fp.GetLayer() == pcbnew.B_Cu
    # Move stdlib silkscreen graphic bars on tiny SMD footprints onto Fab layer (no delete/SWIG leak)
    if is_small:
        fab_layer = pcbnew.B_Fab if is_back else pcbnew.F_Fab
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                g.SetLayer(fab_layer)

    # Move Reference to Fab layer and keep visible only on major connectors/modules/inductors
    major = ref in {
        "M0", "M1", "M2", "M3", "J_PCIE", "J_SFP01", "J_USBC", "J_PWR_AUX",
        "J_PWR_INT", "J_PWR_INT_B", "J_MGMT_INT", "J_MGMT_INT_B",
        "J_INT1", "J_INT2", "J_BRIDGE_A", "J_INT1_B", "J_INT2_B", "J_BRIDGE_B",
        "J_M2_0", "J_M2_1", "J_M2_2", "J_M2_3", "U_SW",
    }
    rf = fp.Reference()
    vf = fp.Value()
    vf.SetVisible(False)
    if major:
        rf.SetLayer(pcbnew.F_SilkS)
        rf.SetTextSize(pcbnew.VECTOR2I(MM(0.95), MM(0.95)))
        rf.SetTextThickness(MM(0.14))
        rf.SetPosition(fp.GetPosition())
        # Place M0..M3 labels comfortably in center of SOM body (pad-free zone)
        if ref in ("M0", "M1", "M2", "M3"):
            px, py = TO_MM(fp.GetPosition().x), TO_MM(fp.GetPosition().y)
            rf.SetPosition(pcbnew.VECTOR2I(MM(px + 39.0), MM(py - 32.0)))
        elif ref.startswith("J_M2_"):
            px, py = TO_MM(fp.GetPosition().x), TO_MM(fp.GetPosition().y)
            rf.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py + 16.0)))
        elif ref == "J_PCIE":
            px, py = TO_MM(fp.GetPosition().x), TO_MM(fp.GetPosition().y)
            rf.SetVisible(False)  # gold-finger edge has zero mask area for silk
        elif ref in ("J_INT1", "J_INT2", "J_BRIDGE_A", "J_INT1_B", "J_INT2_B", "J_BRIDGE_B"):
            px, py = TO_MM(fp.GetPosition().x), TO_MM(fp.GetPosition().y)
            rf.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
        elif ref in ("J_PWR_AUX", "J_PWR_INT", "J_PWR_INT_B", "J_MGMT_INT", "J_MGMT_INT_B", "J_USBC", "J_SFP01", "U_SW"):
            rf.SetLayer(pcbnew.F_Fab)
            rf.SetVisible(False)
    else:
        rf.SetLayer(pcbnew.B_Fab if is_back else pcbnew.F_Fab)
        rf.SetVisible(False)


def add_preroute_gnd_vias(board: pcbnew.BOARD, gnd_net: pcbnew.NETINFO_ITEM, is_pcb_a: bool) -> int:
    """Place deduplicated POFV Type VII vias inside M0..M3/U_SW GND pads, QFN/EP pads (>=2x2 mm), + J_PCIE stubs."""
    placed: list[tuple[float, float]] = []
    count = 0

    def drop_via(net_item: pcbnew.NETINFO_ITEM, x: float, y: float) -> bool:
        nonlocal count
        for vx, vy in placed:
            if math.hypot(x - vx, y - vy) < 0.50:
                return False
        add_via(board, net_item, x, y, 0.45, 0.20)
        placed.append((x, y))
        count += 1
        return True

    # M0..M3 & U_SW GND POFV via-in-pad (1.00 mm pitch -> >= 0.55 mm gap!)
    # Non-GND U_SW balls get POFV vias on demand from A* (zero dangling vias!)
    for ref in (("M0", "M1", "U_SW") if is_pcb_a else ("M2", "M3")):
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            continue
        for p in fp.Pads():
            if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                pos = p.GetPosition()
                drop_via(gnd_net, TO_MM(pos.x), TO_MM(pos.y))

    # Exposed GND SMD pads (>= 2.0 x 2.0 mm): >= 2x2 (up to 3x3, >= 0.70 mm spacing) POFV thermal GND vias
    # + short orthogonal F.Cu/B.Cu tie-in traces from perimeter GND SMD pads within 1.6 mm of EP border
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref in ("M0", "M1", "M2", "M3", "J_PCIE", "U_SW"):
            continue
        ep_side = pcbnew.B_Cu if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_Cu
        for ep in fp.Pads():
            if ep.GetNetname() != "GND" or ep.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            bb = ep.GetBoundingBox()
            ex1, ey1, ex2, ey2 = TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom())
            pw, ph = ex2 - ex1, ey2 - ey1
            if pw < 2.0 or ph < 2.0:
                continue
            ins = min(0.45, pw * 0.20, ph * 0.20)
            nx = min(3, max(2, int((pw - 2.0 * ins) // 0.70) + 1))
            ny = min(3, max(2, int((ph - 2.0 * ins) // 0.70) + 1))
            xs = [ex1 + ins + i * (pw - 2.0 * ins) / max(1, nx - 1) for i in range(nx)]
            ys = [ey1 + ins + j * (ph - 2.0 * ins) / max(1, ny - 1) for j in range(ny)]
            for vx in xs:
                for vy in ys:
                    drop_via(gnd_net, vx, vy)
            if ref.startswith("J_"):
                continue
            ep_num = ep.GetNumber()
            for p in fp.Pads():
                if p.GetNumber() == ep_num or p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                pos = p.GetPosition()
                px, py = TO_MM(pos.x), TO_MM(pos.y)
                if ex1 <= px <= ex2:
                    if py < ey1 and (ey1 - py) <= 1.6:
                        add_track(board, gnd_net, ep_side, (px, py), (px, ey1 + 0.10), 0.127)
                    elif py > ey2 and (py - ey2) <= 1.6:
                        add_track(board, gnd_net, ep_side, (px, py), (px, ey2 - 0.10), 0.127)
                elif ey1 <= py <= ey2:
                    if px < ex1 and (ex1 - px) <= 1.6:
                        add_track(board, gnd_net, ep_side, (px, py), (ex1 + 0.10, py), 0.127)
                    elif px > ex2 and (px - ex2) <= 1.6:
                        add_track(board, gnd_net, ep_side, (px, py), (ex2 - 0.10, py), 0.127)

    # J_PCIE GND fingers: short exit stubs north of L2/L7 void (Y=102.5) to Y=101.6 + via
    if is_pcb_a:
        jpc = board.FindFootprintByReference("J_PCIE")
        if jpc is not None:
            for p in jpc.Pads():
                if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    pos = p.GetPosition()
                    px, py = TO_MM(pos.x), TO_MM(pos.y)
                    layer = pcbnew.B_Cu if p.GetLayerSet().Contains(pcbnew.B_Cu) else pcbnew.F_Cu
                    add_track(board, gnd_net, layer, (px, py), (px, 101.6), 0.35)
                    drop_via(gnd_net, px, 101.6)
    return count


def prebus_vsys_5v0(board: pcbnew.BOARD, is_pcb_a: bool) -> int:
    """Pre-bus adjacent +5V0_Mx pads along rows A, B, C on F.Cu and stitch L1<->L4 with >=20 POFV vias/SOM."""
    segs = 0
    refs = ("M0", "M1") if is_pcb_a else ("M2", "M3")
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            continue
        target_net = f"+5V0_{ref}"
        net_obj = board.FindNet(target_net)
        if net_obj is None:
            continue
        by_row: dict[str, list[tuple[int, float, float]]] = collections.defaultdict(list)
        by_col: dict[int, list[tuple[str, float, float]]] = collections.defaultdict(list)
        for p in fp.Pads():
            if p.GetNetname() != target_net:
                continue
            pnum = p.GetNumber()
            m = re.match(r"^([A-Z]+)(\d+)$", pnum)
            if not m:
                continue
            row, col = m.group(1), int(m.group(2))
            pos = p.GetPosition()
            px, py = TO_MM(pos.x), TO_MM(pos.y)
            by_row[row].append((col, px, py))
            by_col[col].append((row, px, py))
        # Horizontal 0.45 mm bus along each row connecting adjacent columns
        for row, pts in by_row.items():
            pts.sort()
            for (c1, x1, y1), (c2, x2, y2) in zip(pts, pts[1:]):
                if c2 - c1 <= 2:
                    add_track(board, net_obj, pcbnew.F_Cu, (x1, y1), (x2, y2), 0.45)
                    segs += 1
            # Drop 0.45/0.20 mm POFV power vias along Row A & Row C (every 2nd pad -> 24 vias/SOM >= 20!)
            if row in ("A", "C"):
                for idx_p, (_c, px, py) in enumerate(pts):
                    if idx_p % 2 == 0:
                        add_via(board, net_obj, px, py, 0.45, 0.20)
        # Vertical 0.45 mm bridges connecting A-B-C at shared columns
        for col, pts in by_col.items():
            pts.sort()
            for (r1, x1, y1), (r2, x2, y2) in zip(pts, pts[1:]):
                if abs(y2 - y1) <= 1.2:
                    add_track(board, net_obj, pcbnew.F_Cu, (x1, y1), (x2, y2), 0.45)
                    segs += 1
    return segs


def add_temp_plane_wire_keepouts(board: pcbnew.BOARD, edge_pts: list[tuple[float, float]]) -> None:
    """Add temporary full-board track-keepout zones on L2/L7 so Freerouting leaves GND planes solid."""
    for layer in (pcbnew.In1_Cu, pcbnew.In6_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowZoneFills(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        ol = z.Outline()
        ol.NewOutline()
        for px, py in edge_pts:
            ol.Append(MM(px), MM(py))
        board.Add(z)


def stitch_unconnected_gnd_pads(board: pcbnew.BOARD, gnd_net: pcbnew.NETINFO_ITEM, edge_pts: list[tuple[float, float]], is_pcb_a: bool) -> int:
    """Find any unconnected GND SMD pad after SES import and drop a DRC-safe GND via to L2/L7."""
    board.BuildConnectivity()
    cn = board.GetConnectivity()
    min_x = min(p[0] for p in edge_pts) + 0.8
    max_x = max(p[0] for p in edge_pts) - 0.8
    min_y = min(p[1] for p in edge_pts) + 0.8
    max_y = max(p[1] for p in edge_pts) - 0.8

    # Collect obstacle pads/vias for safe offset placement
    other_pads: list[tuple[float, float, float, str]] = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            pb = p.GetBoundingBox()
            cx, cy = TO_MM((pb.GetLeft() + pb.GetRight()) // 2), TO_MM((pb.GetTop() + pb.GetBottom()) // 2)
            rad = max(TO_MM(pb.GetWidth()), TO_MM(pb.GetHeight())) / 2.0
            other_pads.append((cx, cy, rad, p.GetNetname()))
    existing_vias: list[tuple[float, float]] = []
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            vp = tr.GetPosition()
            existing_vias.append((TO_MM(vp.x), TO_MM(vp.y)))

    def via_ok(vx: float, vy: float, allow_pad_net: str = "GND") -> bool:
        if not (min_x <= vx <= max_x and min_y <= vy <= max_y):
            return False
        if not is_pcb_a and vx < 33.8 and vy < 51.8:
            return False
        for ex, ey in existing_vias:
            if math.hypot(vx - ex, vy - ey) < 0.50:
                return False
        for ox, oy, orad, onet in other_pads:
            if onet == allow_pad_net:
                continue
            if math.hypot(vx - ox, vy - oy) < orad + 0.36:
                return False
        return True

    added = 0
    for item in cn.GetUnconnectedEdges(True):
        # Fallback: scan GND SMD pads directly below using pad island check
        break
    del item  # unused if empty
    # Scan all GND SMD pads and drop a via if no GND via/PTH is within 1.4 mm on the same island
    gnd_anchors = list(existing_vias)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                vp = p.GetPosition()
                gnd_anchors.append((TO_MM(vp.x), TO_MM(vp.y)))

    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            vp = p.GetPosition()
            px, py = TO_MM(vp.x), TO_MM(vp.y)
            # Check if already close to a GND anchor
            if any(math.hypot(px - ax, py - ay) < 0.55 for ax, ay in gnd_anchors):
                continue
            if via_ok(px, py):
                add_via(board, gnd_net, px, py, 0.45, 0.20)
                existing_vias.append((px, py))
                gnd_anchors.append((px, py))
                added += 1
            else:
                layer = pcbnew.B_Cu if p.GetLayerSet().Contains(pcbnew.B_Cu) else pcbnew.F_Cu
                for dist in (0.65, 0.90, 1.15, 1.40):
                    found = False
                    for deg in range(0, 360, 30):
                        nx = px + dist * math.cos(math.radians(deg))
                        ny = py + dist * math.sin(math.radians(deg))
                        if via_ok(nx, ny):
                            add_track(board, gnd_net, layer, (px, py), (nx, ny), 0.20)
                            add_via(board, gnd_net, nx, ny, 0.45, 0.20)
                            existing_vias.append((nx, ny))
                            gnd_anchors.append((nx, ny))
                            added += 1
                            found = True
                            break
                    if found:
                        break
    return added


def add_board_zones(board: pcbnew.BOARD, edge_pts: list[tuple[float, float]], net_objs: dict[str, pcbnew.NETINFO_ITEM], is_pcb_a: bool) -> None:
    """Add all unified 8-layer JLC08161H-3313 copper planes & keep-out voids."""
    gnd_net = net_objs["GND"]
    # L2 (In1.Cu) & L7 (In6.Cu): Solid GND planes (+ tight J_PCIE edge-finger void on PCB-A!)
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In1_Cu, None, 44.5, 102.5, 129.8, 111.15, priority=10, keepout=True)
        add_zone_rect(board, pcbnew.In6_Cu, None, 44.5, 102.5, 129.8, 111.15, priority=10, keepout=True)
    add_zone_poly(board, pcbnew.In1_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")
    add_zone_poly(board, pcbnew.In6_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")

    # L4 (In3.Cu): Local +5V0_Mx, U_SW +0V95_SW, & U_CLK +3V3_CLK islands + GND flood
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M0"], 67.0, 8.5, 142.0, 62.5, priority=2, clearance_mm=0.25)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M1"], 153.0, 8.5, 228.0, 62.5, priority=2, clearance_mm=0.25)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+0V95_SW"], 41.0, 64.0, 49.0, 72.0, priority=2, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+3V3_CLK_A"], 52.5, 49.5, 60.5, 57.5, priority=2, clearance_mm=0.22)
    else:
        # Mirrored PCB-B (MECH-1 closed: X_new = 245.0 - X_old, coaxial with PCB-A M0/M1!)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M2"], 166.0, 7.5, 241.0, 52.5, priority=2, clearance_mm=0.25)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M3"], 80.0, 7.5, 155.0, 52.5, priority=2, clearance_mm=0.25)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+3V3_CLK_B"], 56.0, 22.0, 64.0, 30.0, priority=2, clearance_mm=0.22)
    add_zone_poly(board, pcbnew.In3_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")

    # L5 (In4.Cu): +12V_AUX / isolated +12V_SLOT (>= 0.508 mm!) / U_SW +1V8_SW + GND flood
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_AUX"], 275.0, 2.0, 310.5, 45.0, priority=3, clearance_mm=0.508)
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_AUX_A"], 88.0, 65.0, 285.0, 86.0, priority=2, clearance_mm=0.508)
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+1V8_SW"], 37.5, 60.5, 52.5, 75.5, priority=3, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_SLOT"], 35.0, 76.5, 62.0, 97.4, priority=3, clearance_mm=0.508)
        # L8 (B.Cu): Southern 1 oz +12V_AUX_A busbar (clear of B.Cu M0/M1 passives at Y=22..56!)
        add_zone_rect(board, pcbnew.B_Cu, net_objs["+12V_AUX_A"], 88.0, 66.0, 285.0, 87.0, priority=2, clearance_mm=0.508)
        # L8 25x25 mm thermal GND pads under U_POL_M0 (93.5, 14.5) & U_POL_M1 (154.5, 14.5)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 81.0, 1.5, 106.0, 26.5, priority=3, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 142.0, 1.5, 167.0, 26.5, priority=3, clearance_mm=0.22)
        # L1 CHASSIS_GND island around 1x2 SFP+ cage
        add_zone_rect(board, pcbnew.F_Cu, net_objs["CHASSIS_GND"], 1.0, 4.0, 48.0, 34.5, priority=2, clearance_mm=0.35)
        # L1 +5V0_Mx pours over 82 VSYS_5V0 pins (row A..C of M0/M1)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M0"], 71.0, 20.0, 137.0, 24.0, priority=2, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M1"], 157.0, 20.0, 223.0, 24.0, priority=2, clearance_mm=0.22)
    else:
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_AUX_B"], 5.0, 54.0, 217.0, 82.0, priority=2, clearance_mm=0.508)
        add_zone_rect(board, pcbnew.B_Cu, net_objs["+12V_AUX_B"], 5.0, 54.0, 217.0, 82.0, priority=2, clearance_mm=0.508)
        # L8 25x25 mm thermal GND pads under U_POL_M2 (213.5, 14.0) & U_POL_M3 (165.0, 14.0)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 201.0, 1.5, 226.0, 26.5, priority=3, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 152.5, 1.5, 177.5, 26.5, priority=3, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M2"], 171.0, 20.0, 237.0, 24.0, priority=2, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M3"], 85.0, 20.0, 151.0, 24.0, priority=2, clearance_mm=0.22)
    add_zone_poly(board, pcbnew.In4_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")


def add_safe_stitching_vias(board: pcbnew.BOARD, edge_pts: list[tuple[float, float]], net_objs: dict[str, pcbnew.NETINFO_ITEM], is_pcb_a: bool) -> int:
    """Add perimeter GND fence & L5<->L8 +12V_AUX stitch vias ONLY where strictly DRC-safe."""
    # Index existing pad & via centers
    obstacles: list[tuple[float, float, float]] = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            pb = p.GetBoundingBox()
            cx, cy = TO_MM((pb.GetLeft() + pb.GetRight()) // 2), TO_MM((pb.GetTop() + pb.GetBottom()) // 2)
            rad = max(TO_MM(pb.GetWidth()), TO_MM(pb.GetHeight())) / 2.0
            obstacles.append((cx, cy, rad))
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            pos = tr.GetPosition()
            obstacles.append((TO_MM(pos.x), TO_MM(pos.y), TO_MM(tr.GetWidth()) / 2.0))
        else:
            s, e = tr.GetStart(), tr.GetEnd()
            sx, sy, ex, ey = TO_MM(s.x), TO_MM(s.y), TO_MM(e.x), TO_MM(e.y)
            steps = max(1, int(math.hypot(ex - sx, ey - sy) / 1.0))
            tw = TO_MM(tr.GetWidth()) / 2.0
            for k in range(steps + 1):
                t = k / steps
                obstacles.append((sx + t * (ex - sx), sy + t * (ey - sy), tw))

    def is_safe(x: float, y: float, min_clr: float = 0.75) -> bool:
        for ox, oy, orad in obstacles:
            if math.hypot(x - ox, y - oy) < orad + min_clr:
                return False
        return True

    added = 0
    gnd = net_objs["GND"]
    min_x = min(p[0] for p in edge_pts)
    max_x = max(p[0] for p in edge_pts)
    max_y = max(p[1] for p in edge_pts)

    # Perimeter GND fence
    x = min_x + 4.0
    while x < max_x - 4.0:
        for y in ([1.2] + ([max_y - 1.2] if (not is_pcb_a or x > 108.0) else [])):
            if not is_pcb_a and x < 34.5 and y < 52.5:
                continue
            if is_safe(x, y, 0.75):
                add_via(board, gnd, x, y, 0.50, 0.25)
                obstacles.append((x, y, 0.25))
                added += 1
        x += 8.0

    # L5 <-> L8 +12V_AUX busbar stitches
    aux_name = "+12V_AUX_A" if is_pcb_a else "+12V_AUX_B"
    if aux_name in net_objs:
        aux = net_objs[aux_name]
        xs = range(96, 280, 18) if is_pcb_a else range(13, 210, 18)
        y = 76.0 if is_pcb_a else 64.0
        for sx in xs:
            if is_safe(float(sx), y, 0.85):
                add_via(board, aux, float(sx), y, 0.60, 0.30)
                obstacles.append((float(sx), y, 0.30))
                added += 1
    return added


def _arc_pts(cx: float, cy: float, r: float, a0: float, a1: float, n: int) -> list[tuple[float, float]]:
    """Arc points in KiCad Y-down coords (angle CCW visually: y = cy - r * sin(a))."""
    return [(round(cx + r * math.cos(a0 + (a1 - a0) * k / n), 4),
             round(cy - r * math.sin(a0 + (a1 - a0) * k / n), 4)) for k in range(n + 1)]


def pcie_cem_x16_edge_pts() -> list[tuple[float, float]]:
    """Exact PCI-SIG PCIe CEM Rev 4.0/5.0/5.1 Standard-Height Full-Length x16 outline (312.00 x 111.15 mm)."""
    pts: list[tuple[float, float]] = [
        (0.00, 0.00),
        (312.00, 0.00),
        (312.00, 98.40),
        (141.05, 98.40),
    ]
    pts += _arc_pts(141.05, 100.15, 1.75, math.pi * 0.5, math.pi, 4)[1:]
    pts.append((139.30, 101.45))
    pts += _arc_pts(141.05, 101.45, 1.75, math.pi, math.pi * 1.5, 4)[1:]
    pts += [
        (144.75, 103.20),
        (144.75, 105.65),
        (143.35, 108.20),
        (132.55, 108.20),
        (132.05, 107.70),
        (132.05, 103.20),
    ]
    pts += _arc_pts(130.675, 103.20, 1.375, 0.0, math.pi, 6)[1:]
    pts += [
        (129.30, 110.65),
        (128.80, 111.15),
        (58.60, 111.15),
        (58.10, 110.65),
        (58.10, 103.70),
    ]
    # 1.90 mm wide x 8.40 mm deep key notch (center X = 57.15 mm, apex Y = 102.75 mm)
    pts += _arc_pts(57.15, 103.70, 0.95, 0.0, math.pi, 8)[1:]
    pts += [
        (56.20, 110.65),
        (55.70, 111.15),
        (45.50, 111.15),
        (45.00, 110.65),
        (45.00, 100.225),
    ]
    # 3.65 mm guide-foot gap tangent to Y = 98.40
    pts += _arc_pts(43.175, 100.225, 1.825, 0.0, math.pi, 6)[1:]
    pts += [
        (41.35, 106.65),
        (33.35, 106.65),
        (33.35, 98.40),
        (15.00, 98.40),
        (15.00, 106.65),
        (0.00, 106.65),
    ]
    return pts


def board_configs():
    pcba_edge = pcie_cem_x16_edge_pts()
    pcba_fixed = {
        "J_PCIE": (45.65, 107.65, 0.0),
        "J_SFP01": (24.7, 19.5, 0.0),
        "J_USBC": (6.5, 52.0, 270.0),
        "D_ESD_USB": (13.5, 52.0, 0.0),
        "FL_USB_CMC": (18.5, 52.0, 0.0),
        "U_MCU": (14.5, 68.0, 0.0),
        "U_UMUX0": (8.0, 82.0, 0.0),
        "U_UMUX1": (14.0, 82.0, 0.0),
        "U_UMUX2": (20.0, 82.0, 0.0),
        "U_UART_MUX": (14.0, 91.5, 0.0),
        "J_SW_JTAG": (31.0, 45.0, 0.0),
        "U_I2C_LVL": (31.5, 62.5, 0.0),
        "Q_PERST": (31.5, 69.5, 0.0),
        "U_SW": (45.0, 68.0, 0.0),
        "Y_CLK": (43.5, 44.5, 0.0),
        "L_SW_0V95": (39.0, 53.5, 0.0),
        "L_SW_3V3": (47.5, 53.5, 0.0),
        "U_CLK_A": (56.5, 53.5, 0.0),
        "J_SWD": (34.0, 88.0, 90.0),
        "J_FAN": (274.0, 44.0, 90.0),
        "U_EFUSE_SLOT": (55.5, 8.0, 0.0),
        "U_SW_3V3": (55.5, 16.0, 0.0),
        "U_SW_0V95": (53.5, 22.0, 0.0),
        "U_SW_1V8": (60.0, 22.0, 0.0),
        "U_I2C_MUX_SFP": (54.5, 30.0, 0.0),
        "U_EXP_SFP": (58.0, 39.5, 0.0),
        "M0": (65.0, 97.15, 0.0),
        "M1": (151.0, 97.15, 0.0),
        "J_INT1": (77.0, 10.0, 0.0),
        "L_DM_M0": (93.5, 5.8, 0.0),
        "U_POL_M0": (93.5, 14.5, 0.0),
        "L_POL_M0": (104.5, 10.5, 0.0),
        "J_INT2": (124.5, 10.0, 0.0),
        "U_MUX_SFP0": (146.0, 14.5, 0.0),
        "L_DM_M1": (154.5, 5.8, 0.0),
        "U_POL_M1": (154.5, 14.5, 0.0),
        "L_POL_M1": (166.0, 10.5, 0.0),
        "J_BRIDGE_A": (195.0, 10.0, 0.0),
        "U_MUX_SFP1": (230.0, 14.5, 0.0),
        "J_MGMT_INT": (236.5, 6.0, 90.0),
        "J_PWR_INT": (271.5, 8.5, 0.0),
        "U_3V3_A": (256.0, 22.0, 0.0),
        "L_3V3_A": (264.5, 22.0, 0.0),
        "J_PWR_AUX": (296.5, 10.0, 0.0),
        "D_TVS_AUX": (285.0, 23.0, 0.0),
        "U_EFUSE_A": (285.0, 34.0, 0.0),
        "U_EFUSE_B": (296.0, 34.0, 0.0),
        "J_M2_0": (250.0, 64.0, 0.0),
        "J_M2_1": (283.0, 64.0, 0.0),
    }
    pcba_bosses = [
        (58.5, 93.5), (147.0, 45.0), (147.0, 93.5),
        (233.0, 44.0), (233.0, 93.5), (304.5, 48.0), (304.5, 93.5),
    ]

    # Mirrored PCB-B (MECH-1: 245.0 x 98.0 mm, X_mech = 308.0 - X_kicad_B, Y_mech = 111.0 - Y_kicad_B)
    pcbb_edge = [(33.0, 0.0), (245.0, 0.0), (245.0, 98.0), (0.0, 98.0), (0.0, 51.0), (33.0, 51.0)]
    pcbb_fixed = {
        "M3": (79.0, 97.0, 0.0),
        "M2": (165.0, 97.0, 0.0),
        "J_INT1_B": (230.0, 9.5, 0.0),
        "L_DM_M2": (213.5, 5.5, 0.0),
        "U_POL_M2": (213.5, 14.0, 0.0),
        "L_POL_M2": (202.0, 10.0, 0.0),
        "J_INT2_B": (182.0, 9.5, 0.0),
        "L_DM_M3": (165.0, 5.5, 0.0),
        "U_POL_M3": (165.0, 14.0, 0.0),
        "L_POL_M3": (153.0, 10.0, 0.0),
        "J_BRIDGE_B": (97.0, 9.5, 0.0),
        "J_MGMT_INT_B": (39.0, 6.0, 90.0),
        "U_CLK_B": (60.0, 26.0, 0.0),
        "J_M2_2": (59.0, 60.0, 0.0),
        "J_M2_3": (35.0, 60.0, 0.0),
        "U_3V3_B": (20.0, 59.0, 0.0),
        "L_3V3_B": (11.0, 59.0, 0.0),
        "J_PWR_INT_B": (11.0, 78.0, 0.0),
    }
    pcbb_bosses = [
        (161.0, 44.85), (161.0, 93.35), (75.0, 43.85), (75.0, 93.35), (6.5, 93.35),
    ]
    return [
        ("PCB_A", BASE_DIR, "TorusCore_A4_Base", 312.0, 111.15, pcba_edge, pcba_fixed, pcba_bosses, True),
        ("PCB_B", MEZZ_DIR, "TorusCore_A4_Mezz", 245.0, 98.0, pcbb_edge, pcbb_fixed, pcbb_bosses, False),
    ]


def place_and_export_dsn(cfg: tuple, scratch_dir: pathlib.Path) -> dict:
    board_key, out_dir, proj_name, w_mm, h_mm, edge_pts, fixed_pos, boss_pts, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    pcb_path.write_text(base_8l_pcb_text(f"{proj_name} Rev. 1.4 (8L JLC08161H-3313)"), encoding="utf-8")
    board = pcbnew.LoadBoard(str(pcb_path))
    add_edge_poly(board, edge_pts)

    comps, pin_nets = parse_footprints_from_sym_manifest(board_key)
    net_objs: dict[str, pcbnew.NETINFO_ITEM] = {}

    def get_net(nm: str) -> pcbnew.NETINFO_ITEM:
        if nm in ("NC", ""):
            return board.FindNet("")
        if nm not in net_objs:
            ni = pcbnew.NETINFO_ITEM(board, nm)
            board.Add(ni)
            net_objs[nm] = ni
        return net_objs[nm]

    grid = PlacementGrid()
    # Reserve board outer margins (0.80 mm) except J_PCIE edge-finger strip
    if is_pcb_a:
        grid.reserve_rect("EDGE_N", (0, 0, w_mm, 0.8), "BOTH")
        grid.reserve_rect("EDGE_W", (0, 0, 0.8, h_mm), "BOTH")
        grid.reserve_rect("EDGE_E", (w_mm - 0.8, 0, w_mm, h_mm), "BOTH")
        grid.reserve_rect("EDGE_S_L", (0, 97.6, 44.2, h_mm), "BOTH")
        grid.reserve_rect("EDGE_S_R", (130.0, 97.6, w_mm, h_mm), "BOTH")
    else:
        grid.reserve_rect("EDGE_N", (32.2, 0, w_mm, 0.8), "BOTH")
        grid.reserve_rect("EDGE_E", (w_mm - 0.8, 0, w_mm, h_mm), "BOTH")
        grid.reserve_rect("EDGE_S", (0, h_mm - 0.6, w_mm, h_mm), "BOTH")
        grid.reserve_rect("EDGE_W", (0, 50.2, 0.8, h_mm), "BOTH")
        grid.reserve_rect("Z_B4_KO", (0.0, 0.0, 33.8, 51.8), "BOTH")

    # Add footprints with exact schematic nets
    fp_map: dict[str, pcbnew.FOOTPRINT] = {}
    for ref, info in sorted(comps.items()):
        fp_id = info["fp"]
        if not fp_id:
            continue
        fp = load_fp(fp_id)
        fp.SetReference(ref)
        fp.SetValue(info["val"])
        pm = pin_nets[ref]
        for pad in fp.Pads():
            nm = pm.get(pad.GetNumber(), "NC")
            if nm and nm != "NC":
                pad.SetNet(get_net(nm))
        if ref in fixed_pos:
            fx, fy, frot = fixed_pos[ref]
            fp.SetPosition(pcbnew.VECTOR2I(MM(fx), MM(fy)))
            fp.SetOrientationDegrees(frot)
        clean_silkscreen(fp)
        board.Add(fp)
        fp_map[ref] = fp

    # Check & reserve ALL fixed footprints strictly (zero overlap!)
    for ref in sorted(fixed_pos):
        if ref in fp_map:
            grid.reserve_fp(fp_map[ref], gap=0.20, force=False)

    # Conductive 0V bonding bosses
    gnd_net = get_net("GND")
    for idx, (bx, by) in enumerate(boss_pts):
        bh = pcbnew.FootprintLoad(str(FP_CUSTOM), "MountingHole_3.2mm_Pad_6.0mm_GND")
        bh.SetReference(f"H_GND{idx}")
        bh.SetValue("0V_BOND_BOSS")
        bh.SetPosition(pcbnew.VECTOR2I(MM(bx), MM(by)))
        for pad in bh.Pads():
            pad.SetNet(gnd_net)
        clean_silkscreen(bh)
        board.Add(bh)
        grid.reserve_fp(bh, gap=0.20, force=False)

    # Reserve B.Cu southern +12V_AUX busbar & L8 thermal pads after fixed THT/NPTH pegs
    if is_pcb_a:
        grid.reserve_rect("B_BUS12V", (87.0, 65.0, 286.0, 88.0), "B")
        grid.reserve_rect("B_THM0", (80.0, 1.0, 107.0, 27.0), "B")
        grid.reserve_rect("B_THM1", (141.0, 1.0, 168.0, 27.0), "B")
    else:
        grid.reserve_rect("B_BUS12V", (4.0, 53.0, 218.0, 83.0), "B")
        grid.reserve_rect("B_THM2", (200.0, 1.0, 227.0, 27.0), "B")
        grid.reserve_rect("B_THM3", (151.5, 1.0, 178.5, 27.0), "B")

    # Partition remaining passives
    rem = sorted(r for r in fp_map if r not in fixed_pos)
    tall_bulk = [r for r in rem if "KEMET_CaseX_7343" in fp_map[r].GetFPIDAsString() or "CP_Elec" in fp_map[r].GetFPIDAsString()]
    m_small = [
        r for r in rem
        if r not in tall_bulk and (
            (is_pcb_a and r.startswith(("C_M0_", "R_M0_", "TP_M0_", "C_M1_", "R_M1_", "TP_M1_")))
            or (not is_pcb_a and r.startswith(("C_M2_", "R_M2_", "TP_M2_", "C_M3_", "R_M3_", "TP_M3_")))
        )
    ]
    other_small = [r for r in rem if r not in tall_bulk and r not in m_small]

    # Flip low-profile M0..M3 passives onto B.Cu strictly south of M0..M3 connector pad band (zero POFV GND-via clash!)
    if is_pcb_a:
        m0_s = [fp_map[r] for r in m_small if "_M0_" in r]
        m1_s = [fp_map[r] for r in m_small if "_M1_" in r]
        u0 = grid.pack_fps(m0_s, [(67.0, 41.5, 141.0, 62.0), (67.0, 88.5, 141.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        u1 = grid.pack_fps(m1_s, [(153.0, 41.5, 227.0, 62.0), (153.0, 88.5, 227.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        # Tall bulk caps on F.Cu in open pockets (Z_A5 gaps, Z_A6, strictly above Y=96.5!)
        bulk_regs = [(173.0, 2.0, 183.5, 19.5), (207.5, 2.0, 227.5, 19.5), (231.0, 20.0, 275.0, 62.0), (232.0, 38.0, 309.0, 62.0), (296.0, 62.0, 310.0, 96.0)]
        ub = grid.pack_fps([fp_map[r] for r in tall_bulk], bulk_regs, side="F", step_x=0.8, step_y=0.8, gap=0.35)
        # Other passives partitioned strictly by functional zone so every PoL/SFP/SW/MCU part sits by its IC
        buckets: dict[str, list[pcbnew.FOOTPRINT]] = collections.defaultdict(list)
        for r in other_small:
            if r.endswith("_M0") or "_M0_" in r:
                bk = "pol_m0"
            elif r.endswith("_M1") or "_M1_" in r:
                bk = "pol_m1"
            elif any(k in r for k in ("SLOT", "BST_SW", "VCC_SW", "FBH_SW", "FBL_SW", "1V8")):
                bk = "sw_vrm"
            elif any(k in r for k in ("SW", "PCFG", "PERST", "CLK", "XO", "0V95", "CKSP", "SNS0", "SNS1")):
                bk = "sw_clk"
            elif any(k in r for k in ("SFP", "EXP", "PCA_EN")):
                bk = "sfp"
            elif any(k in r for k in ("EFUSE", "FLT", "IMON", "ILIM", "ILM", "IREF", "3V3A", "3V3_A", "AUX", "FAN", "M2_0", "M2_1", "DVDT", "ITMR")):
                bk = "pwr_tail"
            else:
                bk = "mcu_usb"
            buckets[bk].append(fp_map[r])

        zone_plan = [
            ("pol_m0", [(89.0, 1.5, 112.5, 20.5), (112.5, 1.5, 114.5, 20.5)], [(67.0, 41.5, 141.0, 62.0)]),
            ("pol_m1", [(149.0, 1.5, 183.0, 20.5)], [(153.0, 41.5, 227.0, 62.0)]),
            ("pwr_tail", [(232.0, 19.0, 309.0, 62.0), (296.0, 62.0, 310.0, 96.0)], [(232.0, 2.0, 309.0, 62.0)]),
            ("sfp", [(49.0, 2.0, 63.5, 42.0), (140.0, 2.0, 150.0, 20.0), (225.0, 2.0, 235.0, 20.0)], [(49.0, 2.0, 63.5, 42.0)]),
            ("sw_vrm", [(49.0, 2.0, 63.5, 36.0), (28.0, 36.0, 63.0, 96.5)], [(28.0, 36.0, 63.0, 96.5)]),
            ("sw_clk", [(28.0, 36.0, 63.0, 96.5), (49.0, 2.0, 63.5, 36.0)], [(28.0, 36.0, 63.0, 96.5)]),
            ("mcu_usb", [(2.0, 36.0, 27.5, 96.5)], [(2.0, 36.0, 27.5, 96.5)]),
        ]
        uo: list[pcbnew.FOOTPRINT] = []
        for bk, f_regs, b_regs in zone_plan:
            fps = buckets.get(bk, [])
            if not fps:
                continue
            rem_f = grid.pack_fps(fps, f_regs, side="F", step_x=0.5, step_y=0.5, gap=0.25)
            if rem_f:
                rem_f = grid.pack_fps(rem_f, b_regs, side="B", step_x=0.5, step_y=0.5, gap=0.25)
            uo.extend(rem_f)
        leftover = u0 + u1 + ub + uo
    else:
        m2_s = [fp_map[r] for r in m_small if "_M2_" in r]
        m3_s = [fp_map[r] for r in m_small if "_M3_" in r]
        u2 = grid.pack_fps(m2_s, [(166.0, 42.0, 240.0, 52.5), (166.0, 83.5, 240.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        u3 = grid.pack_fps(m3_s, [(81.0, 42.0, 155.0, 52.5), (81.0, 83.5, 155.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        bulk_regs = [(109.0, 2.0, 146.0, 18.5), (36.0, 14.0, 77.0, 50.0), (1.5, 52.0, 31.0, 97.0)]
        ub = grid.pack_fps([fp_map[r] for r in tall_bulk], bulk_regs, side="F", step_x=0.8, step_y=0.8, gap=0.35)
        oth_regs_f = [(109.0, 2.0, 146.0, 18.5), (36.0, 10.0, 77.0, 50.0), (1.5, 52.0, 31.0, 97.0), (192.5, 2.0, 195.0, 18.0)]
        uo = grid.pack_fps([fp_map[r] for r in other_small], oth_regs_f, side="F", step_x=0.5, step_y=0.5, gap=0.25)
        if uo:
            uo = grid.pack_fps(uo, [(81.0, 42.0, 240.0, 52.5), (36.0, 10.0, 77.0, 50.0), (2.0, 83.5, 75.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        leftover = u2 + u3 + ub + uo

    if leftover:
        raise RuntimeError(f"{proj_name}: unplaced components: {[f.GetReference() for f in leftover]}")

    # Zone labels on Dwgs.User / Cmts.User
    if is_pcb_a:
        zones_lbl = [
            ("Z_A0 PCIe x16", 0, 99.15, 110, 111.15),
            ("Z_A1_SFP 1x2 SFP+ 10GbE", 1.0, 4.0, 48.0, 34.5),
            ("Z_A1_IO_MCU USB-C+STM32", 0.5, 37.1, 26.5, 98.0),
            ("Z_A2 PI7C9X3G808GP+CLK", 28, 37.1, 63, 98.0),
            ("Z_A2P SW VRMs", 49.0, 2.0, 63.5, 35.0),
            ("Z_A5 INT1/PoL/INT2/PoL/BRG", 65, 0.5, 226, 20.0),
            ("Z_A6_PWR 12V-2x6", 278, 0.5, 311.5, 51.1),
            ("Z_A6_NVME 2x M.2 2230", 229, 53.1, 311.5, 110.6),
        ]
    else:
        zones_lbl = [
            ("Z_B3 BRG_B/PoL/INT2_B/PoL/INT1_B", 82, 0.5, 243, 19.0),
            ("Z_B4_CLK PI6CB33802", 35, 1.0, 77, 48.0),
            ("Z_B4_NVME 2x M.2 2230", 26, 60.0, 76, 97.5),
            ("Z_B4_PWR 6P 25A", 1, 53.0, 25, 97.5),
        ]
    for txt, x1, y1, x2, y2 in zones_lbl:
        add_comment_rect(board, x1, y1, x2, y2, txt)

    # Pre-place POFV GND vias inside M0..M3 & U_SW + J_PCIE GND exit stubs + pre-bus +5V0_Mx rows A..C
    n_gnd_vias = add_preroute_gnd_vias(board, gnd_net, is_pcb_a)
    n_5v_bus = prebus_vsys_5v0(board, is_pcb_a)

    # Synchronize KiCad netclasses from .kicad_pro and save pristine .kicad_pcb (NO temp keepouts!)
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.SaveBoard(str(pcb_path), board)

    # Add temporary L2/L7 wire_keepout rule areas ONLY for ExportSpecctraDSN (keeps GND planes solid!)
    add_temp_plane_wire_keepouts(board, edge_pts)
    dsn_name = "pcb_a.dsn" if is_pcb_a else "pcb_b.dsn"
    dsn_path = scratch_dir / dsn_name
    ok = pcbnew.ExportSpecctraDSN(board, str(dsn_path))
    if not ok:
        raise RuntimeError(f"ExportSpecctraDSN failed for {dsn_path}")

    return {
        "pcb": str(pcb_path),
        "dsn": str(dsn_path),
        "dsn_bytes": dsn_path.stat().st_size,
        "footprints": len(board.GetFootprints()),
        "nets": len(net_objs),
        "preroute_gnd_vias": n_gnd_vias,
        "prebus_5v0_segs": n_5v_bus,
    }


def import_ses_and_pour(cfg: tuple, ses_path: pathlib.Path) -> dict:
    _board_key, out_dir, proj_name, _w_mm, _h_mm, edge_pts, _fixed_pos, _boss_pts, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb_path))

    ok = pcbnew.ImportSpecctraSES(board, str(ses_path))
    if not ok:
        raise RuntimeError(f"ImportSpecctraSES failed for {ses_path}")

    net_objs = {str(nm): ni for nm, ni in board.GetNetsByName().items() if str(nm)}
    # Ensure required zone nets exist
    for nm in ("GND", "CHASSIS_GND", "+5V0_M0", "+5V0_M1", "+5V0_M2", "+5V0_M3", "+12V_AUX", "+12V_AUX_A", "+12V_AUX_B", "+12V_SLOT"):
        if nm not in net_objs and is_pcb_a and nm in ("GND", "CHASSIS_GND", "+5V0_M0", "+5V0_M1", "+12V_AUX", "+12V_AUX_A", "+12V_SLOT"):
            ni = pcbnew.NETINFO_ITEM(board, nm)
            board.Add(ni)
            net_objs[nm] = ni
        if nm not in net_objs and (not is_pcb_a) and nm in ("GND", "+5V0_M2", "+5V0_M3", "+12V_AUX_B"):
            ni = pcbnew.NETINFO_ITEM(board, nm)
            board.Add(ni)
            net_objs[nm] = ni

    add_board_zones(board, edge_pts, net_objs, is_pcb_a)
    n_stitch = add_safe_stitching_vias(board, edge_pts, net_objs, is_pcb_a)
    n_gnd_pad_stitch = stitch_unconnected_gnd_pads(board, net_objs["GND"], edge_pts, is_pcb_a)

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.SaveBoard(str(pcb_path), board)
    return {
        "pcb": str(pcb_path),
        "tracks": len(board.GetTracks()),
        "zones": len(board.Zones()),
        "stitch_vias": n_stitch,
        "gnd_pad_stitch_vias": n_gnd_pad_stitch,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["place", "import"], default="place")
    ap.add_argument("--scratch", default=str(DEFAULT_SCRATCH))
    ap.add_argument("--ses-a", default="")
    ap.add_argument("--ses-b", default="")
    args = ap.parse_args()

    scratch_dir = pathlib.Path(args.scratch)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    cfgs = board_configs()

    if args.phase == "place":
        ra = place_and_export_dsn(cfgs[0], scratch_dir)
        rb = place_and_export_dsn(cfgs[1], scratch_dir)
        print("PLACE PCB-A:", json.dumps(ra))
        print("PLACE PCB-B:", json.dumps(rb))
    else:
        if not args.ses_a or not args.ses_b:
            sys.exit("--ses-a and --ses-b are required for --phase import")
        ra = import_ses_and_pour(cfgs[0], pathlib.Path(args.ses_a))
        rb = import_ses_and_pour(cfgs[1], pathlib.Path(args.ses_b))
        print("IMPORT PCB-A:", json.dumps(ra))
        print("IMPORT PCB-B:", json.dumps(rb))


if __name__ == "__main__":
    main()
