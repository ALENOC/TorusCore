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
\t\t(pad_to_mask_clearance 0.035)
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
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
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
        rf.SetTextSize(pcbnew.VECTOR2I(MM(1.00), MM(1.00)))
        rf.SetTextThickness(MM(0.15))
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
    """Place deduplicated POFV Type VII vias inside M0..M3/U_SW GND pads, QFN/EP pads, PoL GND bars, + J_PCIE stubs."""
    placed: list[tuple[float, float]] = []
    count = 0

    # Index ALL non-GND pads on F/B for safe via placement (prevents shorts/mask-bridges/hole_clearance!)
    non_gnd_pads: list[tuple[float, float, float, float]] = []
    for fp in board.GetFootprints():
        if fp.GetReference() in ("M0", "M1", "M2", "M3", "U_SW"):
            continue
        for p in fp.Pads():
            if p.GetNetname() == "GND" or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            ls = p.GetLayerSet()
            if not (ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu)):
                continue
            bb = p.GetBoundingBox()
            non_gnd_pads.append((TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom())))

    def via_safe_vs_pads(x: float, y: float, clr: float = 0.38) -> bool:
        for x1, y1, x2, y2 in non_gnd_pads:
            dx = max(x1 - x, 0.0, x - x2)
            dy = max(y1 - y, 0.0, y - y2)
            if math.hypot(dx, dy) < clr:
                return False
        return True

    def drop_via(net_item: pcbnew.NETINFO_ITEM, x: float, y: float, check_pads: bool = True) -> bool:
        nonlocal count
        if check_pads and not via_safe_vs_pads(x, y):
            return False
        for vx, vy in placed:
            if math.hypot(x - vx, y - vy) < 0.52:
                return False
        add_via(board, net_item, x, y, 0.45, 0.20)
        placed.append((x, y))
        count += 1
        return True

    # M0..M3 & U_SW GND POFV via-in-pad (1.00 mm pitch -> >= 0.55 mm gap!)
    for ref in (("M0", "M1", "U_SW") if is_pcb_a else ("M2", "M3")):
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            continue
        for p in fp.Pads():
            if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                pos = p.GetPosition()
                drop_via(gnd_net, TO_MM(pos.x), TO_MM(pos.y), check_pads=False)

    # Bridge U_POL_M0..M3 GND array (pads 11..18 + 2 + 6) into a solid L1 pad bank + 2+ GND vias
    for pol_ref in (("U_POL_M0", "U_POL_M1") if is_pcb_a else ("U_POL_M2", "U_POL_M3")):
        pfp = board.FindFootprintByReference(pol_ref)
        if pfp is None:
            continue
        g_pts = {}
        for p in pfp.Pads():
            if p.GetNetname() == "GND":
                pos = p.GetPosition()
                g_pts[p.GetNumber()] = (TO_MM(pos.x), TO_MM(pos.y))
        for a, b in [("11","12"),("12","13"),("13","14"),("15","16"),("16","17"),("17","18"),
                     ("11","15"),("12","16"),("13","17"),("14","18")]:
            if a in g_pts and b in g_pts:
                add_track(board, gnd_net, pcbnew.F_Cu, g_pts[a], g_pts[b], 0.35)
        for pnum in ("11","12","13","14","15","16","17","18"):
            if pnum in g_pts:
                drop_via(gnd_net, g_pts[pnum][0], g_pts[pnum][1], check_pads=False)
        for pnum in ("2","6"):
            if pnum in g_pts and "11" in g_pts:
                px, py = g_pts[pnum]
                tx, ty = g_pts["11"]
                # Escape slightly outward then drop GND via safely outside fine pins
                dx = -1.0 if px < tx else 1.0
                if via_safe_vs_pads(px + dx * 0.9, py, 0.35):
                    add_track(board, gnd_net, pcbnew.F_Cu, (px, py), (px + dx * 0.9, py), 0.14)
                    drop_via(gnd_net, px + dx * 0.9, py, check_pads=True)

    # Exposed GND SMD pads (>= 2.0 x 2.0 mm): >= 2x2 (up to 3x3) POFV thermal GND vias
    # + short orthogonal tie-in traces straight to EP center line so KiCad sees 100% net continuity!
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
            ep_vias = []
            for vx in xs:
                for vy in ys:
                    if drop_via(gnd_net, vx, vy, check_pads=False):
                        ep_vias.append((vx, vy))
            if ref.startswith("J_"):
                continue
            ep_num = ep.GetNumber()
            ecx, ecy = (ex1 + ex2) * 0.5, (ey1 + ey2) * 0.5
            for p in fp.Pads():
                if p.GetNumber() == ep_num or p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                pos = p.GetPosition()
                px, py = TO_MM(pos.x), TO_MM(pos.y)
                if math.hypot(px - ecx, py - ecy) <= max(pw, ph) * 0.5 + 1.8:
                    # Connect orthogonally to EP center-cross (hits EP copper & POFV vias!)
                    if abs(px - ecx) <= pw * 0.48:
                        add_track(board, gnd_net, ep_side, (px, py), (px, ecy), 0.14)
                    elif abs(py - ecy) <= ph * 0.48:
                        add_track(board, gnd_net, ep_side, (px, py), (ecx, py), 0.14)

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
    # Extra thermal vias around eFuses (>= 12 per eFuse) and PoL L8 thermal pads (>= 20 per PoL)
    if is_pcb_a:
        for ex, ey in [(285.0, 34.0), (296.0, 34.0)]:
            for dx in (-3.2, -1.6, 0.0, 1.6, 3.2):
                for dy in (-3.6, 3.6):
                    if abs(dx) < 3.0 and abs(dy) < 3.5:
                        continue
                    drop_via(gnd_net, ex + dx, ey + dy)
        # U_EFUSE_SLOT GND surround
        for dx in (-3.2, -1.6, 0.0, 1.6, 3.2):
            for dy in (-3.0, 3.0):
                drop_via(gnd_net, 55.5 + dx, 8.0 + dy)
        # U_POL_M0 / M1 thermal GND grid in L8 pad (outside M0/M1 B.Cu passives, >= 20 vias each)
        for px, py in [(93.5, 14.5), (154.5, 14.5)]:
            for dx in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
                for dy in (-8.5, -6.5, 2.0, 4.0):
                    drop_via(gnd_net, px + dx, py + dy)
    else:
        for px, py in [(213.5, 14.0), (165.0, 14.0)]:
            for dx in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
                for dy in (-8.5, -6.5, 2.0, 4.0):
                    drop_via(gnd_net, px + dx, py + dy)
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


def _add_0201_voids_and_patches(board: pcbnew.BOARD, gnd_net: pcbnew.NETINFO_ITEM) -> None:
    """Emit anti-pad voids (L2 for F.Cu, L7 for B.Cu) + GND patches (L3/L6) for all 0201 TX AC caps."""
    pairs: dict[str, list[tuple[float, float, float, float, bool]]] = collections.defaultdict(list)
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if "C_0201" not in fp.GetFPIDAsString():
            continue
        if not (ref.startswith("C_SWUP") or ref.startswith("C_SWDN") or re.match(r"^C_M\d+_P\d+T", ref)):
            continue
        # Group P/M caps of same lane (strip trailing P/M)
        key = ref[:-1] if ref.endswith(("P", "M")) else ref
        is_back = fp.GetLayer() == pcbnew.B_Cu
        bb = [pad.GetBoundingBox() for pad in fp.Pads()]
        if not bb:
            continue
        x1 = min(TO_MM(b.GetLeft()) for b in bb)
        y1 = min(TO_MM(b.GetTop()) for b in bb)
        x2 = max(TO_MM(b.GetRight()) for b in bb)
        y2 = max(TO_MM(b.GetBottom()) for b in bb)
        pairs[key].append((x1, y1, x2, y2, is_back))

    for idx, (key, items) in enumerate(sorted(pairs.items())):
        x1 = min(it[0] for it in items) - 0.12
        y1 = min(it[1] for it in items) - 0.12
        x2 = max(it[2] for it in items) + 0.12
        y2 = max(it[3] for it in items) + 0.12
        is_back = items[0][4]
        if is_back:
            # B.Cu (L8) -> void L7 (In6.Cu), patch L6 (In5.Cu) GND (unique priority avoids zones_intersect!)
            add_zone_rect(board, pcbnew.In6_Cu, None, x1, y1, x2, y2, priority=500 + idx, clearance_mm=0.10, min_thick_mm=0.10, keepout=True)
            add_zone_rect(board, pcbnew.In5_Cu, gnd_net, x1 - 0.8, y1 - 0.8, x2 + 0.8, y2 + 0.8, priority=10 + idx, clearance_mm=0.22, min_thick_mm=0.15)
        else:
            # F.Cu (L1) -> void L2 (In1.Cu), patch L3 (In2.Cu) GND
            add_zone_rect(board, pcbnew.In1_Cu, None, x1, y1, x2, y2, priority=500 + idx, clearance_mm=0.10, min_thick_mm=0.10, keepout=True)
            add_zone_rect(board, pcbnew.In2_Cu, gnd_net, x1 - 0.8, y1 - 0.8, x2 + 0.8, y2 + 0.8, priority=10 + idx, clearance_mm=0.20, min_thick_mm=0.15)


def add_board_zones(board: pcbnew.BOARD, edge_pts: list[tuple[float, float]], net_objs: dict[str, pcbnew.NETINFO_ITEM], is_pcb_a: bool) -> None:
    """Add all unified 8-layer JLC08161H-3313 copper planes, power pours, & keep-out voids."""
    gnd_net = net_objs["GND"]
    # L2 (In1.Cu) & L7 (In6.Cu): Solid GND planes (+ tight J_PCIE edge-finger void on PCB-A!)
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In1_Cu, None, 44.5, 102.5, 129.8, 111.15, priority=10, keepout=True)
        add_zone_rect(board, pcbnew.In6_Cu, None, 44.5, 102.5, 129.8, 111.15, priority=10, keepout=True)
    # 0201 TX AC-cap anti-pad voids (L2/L7) + reference GND patches (L3/L6)
    _add_0201_voids_and_patches(board, gnd_net)
    add_zone_poly(board, pcbnew.In1_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")
    add_zone_poly(board, pcbnew.In6_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")

    # L4 (In3.Cu): Local +5V0_Mx shrunk to Y = 8.0..25.5 mm (eliminates L3 split crossings!)
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M0"], 67.0, 8.0, 142.0, 25.5, priority=2, clearance_mm=0.22, min_thick_mm=0.15)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M1"], 153.0, 8.0, 228.0, 25.5, priority=2, clearance_mm=0.22, min_thick_mm=0.15)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+0V95_SW"], 40.0, 63.0, 50.0, 73.0, priority=3, clearance_mm=0.15, min_thick_mm=0.102)
        if "+3V3_CLK_A" in net_objs:
            add_zone_rect(board, pcbnew.In3_Cu, net_objs["+3V3_CLK_A"], 52.0, 48.0, 63.5, 58.0, priority=2, clearance_mm=0.18, min_thick_mm=0.12)
    else:
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M2"], 166.0, 8.0, 241.0, 25.5, priority=2, clearance_mm=0.22, min_thick_mm=0.15)
        add_zone_rect(board, pcbnew.In3_Cu, net_objs["+5V0_M3"], 80.0, 8.0, 155.0, 25.5, priority=2, clearance_mm=0.22, min_thick_mm=0.15)
        if "+3V3_CLK_B" in net_objs:
            add_zone_rect(board, pcbnew.In3_Cu, net_objs["+3V3_CLK_B"], 52.5, 20.5, 64.5, 30.5, priority=2, clearance_mm=0.18, min_thick_mm=0.12)
    add_zone_poly(board, pcbnew.In3_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")

    # L5 (In4.Cu): +12V_AUX / isolated +12V_SLOT (>= 0.508 mm!) / U_SW +1V8_SW + GND flood
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_AUX"], 275.0, 2.0, 310.5, 33.4, priority=3, clearance_mm=0.508)
        # Single continuous polygon joining U_EFUSE_A (280..290, 34.5) via gap between J_M2_0/J_M2_1 (263..290, 46..67) into +12V_AUX_A busbar!
        aux_a_l5 = [
            (280.0, 34.5), (290.0, 34.5), (290.0, 86.0), (88.0, 86.0),
            (88.0, 65.0), (263.0, 65.0), (263.0, 46.0), (280.0, 46.0),
        ]
        add_zone_poly(board, pcbnew.In4_Cu, net_objs["+12V_AUX_A"], aux_a_l5, priority=2, clearance_mm=0.508)
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+1V8_SW"], 37.5, 60.5, 52.5, 75.5, priority=3, clearance_mm=0.15, min_thick_mm=0.102)
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_SLOT"], 40.0, 79.5, 56.0, 95.5, priority=3, clearance_mm=0.508, min_thick_mm=0.40)
        # L8 (B.Cu): Continuous 1 oz +12V_AUX_A feeder south of J_MGMT_INT (Y<=7.8) & bypassing J_M2_1 via X=263..290
        aux_a_l8 = [
            (88.0, 1.5), (236.0, 1.5), (236.0, 9.0), (262.0, 9.0),
            (262.0, 26.0), (290.0, 26.0), (290.0, 87.0), (88.0, 87.0),
            (88.0, 66.0), (263.0, 66.0), (263.0, 46.0), (250.0, 46.0),
            (250.0, 26.0), (228.0, 26.0), (228.0, 8.2), (88.0, 8.2),
        ]
        add_zone_poly(board, pcbnew.B_Cu, net_objs["+12V_AUX_A"], aux_a_l8, priority=2, clearance_mm=0.508)
        # L8 (B.Cu): 1 oz +12V_AUX_B feeder (21 A: U_EFUSE_B -> J_PWR_INT, >= 1.5 mm gap from +12V_AUX_A)
        aux_b_l8 = [(265.0, 2.0), (302.0, 2.0), (302.0, 42.0), (291.5, 42.0), (291.5, 16.0), (265.0, 16.0)]
        add_zone_poly(board, pcbnew.B_Cu, net_objs["+12V_AUX_B"], aux_b_l8, priority=2, clearance_mm=0.508)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 81.0, 9.0, 106.0, 27.0, priority=3, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 142.0, 9.0, 167.0, 27.0, priority=3, clearance_mm=0.22)
        # L1 CHASSIS_GND single L-shaped poly around SFP+ extending down to J_USBC.SH w/ dual SMD-bay cutouts (keeps Y=19.5 SH row solid!)
        add_zone_rect(board, pcbnew.F_Cu, None, 37.5, 8.0, 44.5, 18.2, priority=600, clearance_mm=0.25, min_thick_mm=0.25, keepout=True)
        add_zone_rect(board, pcbnew.F_Cu, None, 37.5, 20.8, 44.5, 31.0, priority=601, clearance_mm=0.25, min_thick_mm=0.25, keepout=True)
        chassis_pts = [(1.0, 4.0), (48.0, 4.0), (48.0, 34.5), (11.5, 34.5), (11.5, 57.5), (1.0, 57.5)]
        zc = add_zone_poly(board, pcbnew.F_Cu, net_objs["CHASSIS_GND"], chassis_pts, priority=2, clearance_mm=0.35)
        zc.SetMinThickness(MM(0.25))
        # L1 +5V0_Mx pours spanning C_M*_HF0..15 (Y=18.0) through VSYS_5V0 rows A..C (Y=21.15..23.15)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M0"], 67.0, 17.5, 141.0, 24.2, priority=2, clearance_mm=0.18, min_thick_mm=0.12)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M1"], 153.0, 17.5, 227.0, 24.2, priority=2, clearance_mm=0.18, min_thick_mm=0.12)
        # L1 tight SW_M0 / SW_M1 pours (<= 30 mm^2 each, zero vias!) + +12V_AUX / +12V_AUX_A / +12V_AUX_B feeders
        if "SW_M0" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["SW_M0"], 94.8, 9.2, 100.8, 14.8, priority=3, clearance_mm=0.254, min_thick_mm=0.15)
        if "SW_M1" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["SW_M1"], 155.8, 9.2, 162.3, 14.8, priority=3, clearance_mm=0.254, min_thick_mm=0.15)
        if "+12V_AUX" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["+12V_AUX"], 280.0, 1.5, 309.5, 33.4, priority=1, clearance_mm=0.508, min_thick_mm=0.35)
        if "+12V_AUX_A" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["+12V_AUX_A"], 281.0, 34.6, 289.0, 42.0, priority=1, clearance_mm=0.508, min_thick_mm=0.35)
        if "+12V_AUX_B" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["+12V_AUX_B"], 292.0, 34.6, 300.0, 42.0, priority=1, clearance_mm=0.508, min_thick_mm=0.35)
    else:
        add_zone_rect(board, pcbnew.In4_Cu, net_objs["+12V_AUX_B"], 2.0, 52.0, 217.0, 82.0, priority=2, clearance_mm=0.508)
        # Continuous 1 oz L8 +12V_AUX_B feeder joining southern busbar up eastern riser (east of M2 B.Cu caps <= 233.2) to northern L_DM rail
        aux_b_mezz_l8 = [
            (158.0, 1.5), (243.5, 1.5), (243.5, 82.0), (2.0, 82.0),
            (2.0, 52.0), (234.5, 52.0), (234.5, 8.2), (158.0, 8.2),
        ]
        add_zone_poly(board, pcbnew.B_Cu, net_objs["+12V_AUX_B"], aux_b_mezz_l8, priority=2, clearance_mm=0.508)
        # L8 thermal GND pads under U_POL_M2 (213.5, 14.0) & U_POL_M3 (165.0, 14.0), clear of northern rail Y=1.5..7.5
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 201.0, 9.0, 226.0, 27.0, priority=3, clearance_mm=0.22)
        add_zone_rect(board, pcbnew.B_Cu, gnd_net, 152.5, 9.0, 177.5, 27.0, priority=3, clearance_mm=0.22)
        # L1 +5V0_Mx pours spanning C_M*_HF0..15 (Y=17.8) through rows A..C
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M2"], 167.0, 17.3, 241.0, 24.0, priority=2, clearance_mm=0.18, min_thick_mm=0.12)
        add_zone_rect(board, pcbnew.F_Cu, net_objs["+5V0_M3"], 81.0, 17.3, 155.0, 24.0, priority=2, clearance_mm=0.18, min_thick_mm=0.12)
        # L1 tight SW_M2 / SW_M3 pours (U_POL_M2/M3 & L_POL_M2/M3 rotated 180 -> <= 30 mm^2!)
        if "SW_M2" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["SW_M2"], 205.5, 9.2, 212.2, 14.6, priority=3, clearance_mm=0.254, min_thick_mm=0.15)
        if "SW_M3" in net_objs:
            add_zone_rect(board, pcbnew.F_Cu, net_objs["SW_M3"], 156.5, 9.2, 163.7, 14.6, priority=3, clearance_mm=0.254, min_thick_mm=0.15)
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
        "D_ESD_USB": (12.25, 52.0, 0.0),
        "FL_USB_CMC": (15.45, 52.0, 0.0),
        "U_MCU": (14.5, 68.0, 0.0),
        "U_UMUX0": (8.0, 82.0, 0.0),
        "U_UMUX1": (14.0, 82.0, 0.0),
        "U_UMUX2": (20.0, 82.0, 0.0),
        "U_UART_MUX": (14.0, 91.5, 0.0),
        "J_SW_JTAG": (31.0, 45.0, 0.0),
        "U_I2C_LVL": (31.5, 62.5, 0.0),
        "Q_PERST": (31.5, 69.5, 0.0),
        "U_SW": (45.0, 68.0, 180.0),
        "Y_CLK": (43.5, 44.5, 0.0),
        "L_SW_0V95": (52.5, 24.5, 180.0),
        "L_SW_3V3": (59.5, 15.5, 0.0),
        "U_CLK_A": (56.5, 53.5, 0.0),
        "J_SWD": (34.0, 88.0, 90.0),
        "J_FAN": (274.0, 44.0, 90.0),
        "U_EFUSE_SLOT": (55.5, 8.0, 0.0),
        "U_SW_3V3": (54.0, 15.5, 0.0),
        "U_SW_0V95": (58.2, 24.5, 180.0),
        "U_SW_1V8": (62.0, 24.5, 0.0),
        "U_I2C_MUX_SFP": (54.5, 32.5, 0.0),
        "U_EXP_SFP": (58.0, 41.0, 0.0),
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
        "U_POL_M2": (213.5, 14.0, 180.0),
        "L_POL_M2": (202.0, 10.0, 180.0),
        "J_INT2_B": (182.0, 9.5, 0.0),
        "L_DM_M3": (165.0, 5.5, 0.0),
        "U_POL_M3": (165.0, 14.0, 180.0),
        "L_POL_M3": (153.0, 10.0, 180.0),
        "J_BRIDGE_B": (97.0, 9.5, 0.0),
        "J_MGMT_INT_B": (39.0, 6.0, 90.0),
        "U_CLK_B": (60.0, 26.0, 0.0),
        "J_M2_2": (59.0, 60.0, 0.0),
        "J_M2_3": (35.0, 60.0, 0.0),
        "U_3V3_B": (20.0, 59.0, 180.0),
        "L_3V3_B": (11.0, 59.0, 180.0),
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

    # Set ZONE_CONNECTION_THERMAL on power THT connectors (FULL on high-current J_PWR_AUX / J_FAN +12V_AUX_A pin 2 to prevent starved_thermal slivers!)
    for tref in ("J_PWR_AUX", "J_PWR_INT", "J_PWR_INT_B", "J_FAN"):
        tfp = fp_map.get(tref)
        if tfp is None:
            continue
        for tp in tfp.Pads():
            if tp.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                is_heavy_full = (tref == "J_PWR_AUX") or (tref == "J_FAN" and tp.GetNetname() == "+12V_AUX_A")
                if hasattr(tp, "SetLocalZoneConnection"):
                    tp.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL if is_heavy_full else pcbnew.ZONE_CONNECTION_THERMAL)
                if not is_heavy_full:
                    if hasattr(tp, "SetLocalThermalBridgeWidth"):
                        tp.SetLocalThermalBridgeWidth(MM(0.40))
                    if hasattr(tp, "SetLocalThermalGap"):
                        tp.SetLocalThermalGap(MM(0.25))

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
        grid.reserve_rect("B_BUS12V", (87.0, 65.0, 291.0, 88.0), "B")
        grid.reserve_rect("B_THM0", (80.0, 1.0, 107.0, 27.0), "B")
        grid.reserve_rect("B_THM1", (141.0, 1.0, 168.0, 27.0), "B")
    else:
        grid.reserve_rect("B_BUS12V", (4.0, 53.0, 218.0, 83.0), "B")
        grid.reserve_rect("B_THM2", (200.0, 1.0, 227.0, 27.0), "B")
        grid.reserve_rect("B_THM3", (151.5, 1.0, 178.5, 27.0), "B")

    # Helper to pin critical passives atomically (flip side, rotate, strict non-overlap check)
    pinned: set[str] = set()

    def pin_part(ref: str, x: float, y: float, rot: float = 0.0, side: str = "F", strict: bool = True) -> None:
        if ref not in fp_map or ref in pinned:
            return
        fp = fp_map[ref]
        cur_side = "B" if fp.GetLayer() == pcbnew.B_Cu else "F"
        if cur_side != side:
            fp.Flip(fp.GetPosition(), False)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        clean_silkscreen(fp)
        clayer = pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd
        rect = fp_courtyard_bbox_mm(fp, clayer)
        if strict and grid.check_free(rect, side, 0.12) is not None:
            hit = grid.check_free(rect, side, 0.12)
            raise RuntimeError(f"{proj_name}: atomic pin {ref} ({side}, {x:.2f},{y:.2f}) hits {hit}")
        grid.reserve_rect(ref, rect, side)
        pinned.add(ref)

    # Atomic paired 0201 TX AC-cap placement (1.10 mm coupled pair pitch, inline along TX vector!)
    def pin_som_tx_caps(som_ref: str, y_phy12: float, y_phy03: float) -> None:
        sfp = fp_map[som_ref]
        pad_xy: dict[str, float] = {}
        for p in sfp.Pads():
            nn = p.GetNetname()
            if "_RAW_P" in nn and "CLK" not in nn:
                pad_xy[nn] = TO_MM(p.GetPosition().x)
        # Map cap base ref -> net RAW_P lookup
        if som_ref == "M0":
            groups = [("P0TX", "M0_P0_TX_RAW_P", y_phy03), ("P3TX", "M0_P3_TX_RAW_P", y_phy03)]
            groups += [(f"P1T{i}", f"AX_M0_M1_L{i}_RAW_P", y_phy12) for i in range(4)]
            groups += [(f"P2T{i}", f"J2_M0_TX{i}_RAW_P", y_phy12) for i in range(4)]
        elif som_ref == "M1":
            groups = [("P0TX", "M1_P0_TX_RAW_P", y_phy03), ("P3TX", "M1_P3_TX_RAW_P", y_phy03)]
            groups += [(f"P1T{i}", f"AX_M1_M0_L{i}_RAW_P", y_phy12) for i in range(4)]
            groups += [(f"P2T{i}", f"BA_M1_TX{i}_RAW_P", y_phy12) for i in range(4)]
        elif som_ref == "M2":
            groups = [("P0TX", "J1_M2_TX_RAW_P", y_phy03), ("P3TX", "M2_P3_TX_RAW_P", y_phy03)]
            groups += [(f"P1T{i}", f"AX_M2_M3_L{i}_RAW_P", y_phy12) for i in range(4)]
            groups += [(f"P2T{i}", f"J2_M2_TX{i}_RAW_P", y_phy12) for i in range(4)]
        else:
            groups = [("P0TX", "J1_M3_TX_RAW_P", y_phy03), ("P3TX", "M3_P3_TX_RAW_P", y_phy03)]
            groups += [(f"P1T{i}", f"AX_M3_M2_L{i}_RAW_P", y_phy12) for i in range(4)]
            groups += [(f"P2T{i}", f"BB_M3_TX{i}_RAW_P", y_phy12) for i in range(4)]
        for ctag, rnet, yy in groups:
            cx = pad_xy.get(rnet)
            if cx is None:
                continue
            pin_part(f"C_{som_ref}_{ctag}P", cx - 0.55, yy, 270.0, side="B")
            pin_part(f"C_{som_ref}_{ctag}M", cx + 0.55, yy, 270.0, side="B")

    if is_pcb_a:
        pin_som_tx_caps("M0", 42.3, 30.5)
        pin_som_tx_caps("M1", 42.3, 30.5)
        # U_SW rotated 180 deg: SW_UP0..3 face SOUTH (Y=77.0), SW_DN4..7 face NORTH (Y=59.0)
        for ln, cx in [(0, 41.92), (1, 44.38), (2, 46.82), (3, 49.28)]:
            pin_part(f"C_SWUP{ln}P", cx - 0.52, 77.0, 270.0, side="F")
            pin_part(f"C_SWUP{ln}M", cx + 0.52, 77.0, 270.0, side="F")
        for ln, cx in [(7, 41.92), (6, 44.38), (5, 46.82), (4, 49.28)]:
            pin_part(f"C_SWDN{ln}P", cx - 0.52, 59.0, 90.0, side="F")
            pin_part(f"C_SWDN{ln}M", cx + 0.52, 59.0, 90.0, side="F")
        # 16x 2.2 uF 0402 HF caps on L1 bordering VSYS_5V0 rows A..C (Y=18.0!)
        for i in range(16):
            pin_part(f"C_M0_HF{i}", 69.0 + i * 4.5, 18.1, 0.0, side="F")
            pin_part(f"C_M1_HF{i}", 155.0 + i * 4.5, 18.1, 0.0, side="F")
        # U_SW decoupling on B.Cu immediately flanking U_SW ball field (zero POFV via clash!)
        for i in range(4):
            pin_part(f"C_SW095_{i}", 35.9, 62.5 + i * 2.2, 90.0, side="B")
            pin_part(f"C_SW180_{i}", 54.1, 62.5 + i * 2.2, 90.0, side="B")
        for i in range(2):
            pin_part(f"C_SW095_MID{i}", 35.9, 71.8 + i * 2.5, 90.0, side="B")
            pin_part(f"C_SW180_MID{i}", 54.1, 71.8 + i * 2.5, 90.0, side="B")
        # Clock filtering & HF decoupling <= 5 mm from U_CLK_A (56.5, 53.5) / Y_CLK (43.5, 44.5)
        pin_part("FL_CLK_A", 61.9, 51.2, 90.0, side="F")
        pin_part("C_CLK_A_LC", 61.9, 55.2, 90.0, side="F")
        pin_part("C_YCLK_HF", 43.5, 48.6, 0.0, side="F")
        for i in range(4):
            pin_part(f"C_CLK_A_HF{i}", 53.2 + i * 2.3, 48.8, 0.0, side="F")
        # Bulk damping electrolytics right beside J_PWR_AUX (296.5, 10.0)
        pin_part("C_DAMP_A0", 305.0, 24.5, 90.0, side="F")
        pin_part("C_DAMP_A1", 305.0, 38.0, 90.0, side="F")
        # Tight PoL hot-loop input & bootstrap caps (<= 4 mm from U_POL_M0/M1!)
        pin_part("C_BST_M0", 97.6, 14.5, 90.0, side="F")
        pin_part("C_IN_M0_0", 93.5, 10.6, 0.0, side="F")
        pin_part("C_BST_M1", 158.6, 14.5, 90.0, side="F")
        pin_part("C_IN_M1_0", 154.5, 10.6, 0.0, side="F")
        # Tight 3V3_A local bootstrap & feedback passives (<= 5 mm from U_3V3_A at 256.0, 22.0!)
        pin_part("C_BST_3V3A", 256.0, 18.0, 0.0, side="F")
        pin_part("R_FBH_3V3A", 252.5, 21.0, 0.0, side="F")
        pin_part("R_FBL_3V3A", 252.5, 23.0, 0.0, side="F")
    else:
        pin_som_tx_caps("M2", 42.15, 30.35)
        pin_som_tx_caps("M3", 42.15, 30.35)
        # 16x 2.2 uF 0402 HF caps on L1 bordering VSYS_5V0 rows A..C (Y=17.8!)
        for i in range(16):
            pin_part(f"C_M2_HF{i}", 169.0 + i * 4.4, 17.8, 0.0, side="F")
            pin_part(f"C_M3_HF{i}", 83.0 + i * 4.4, 17.8, 0.0, side="F")
        # Clock filtering & HF decoupling <= 5 mm from U_CLK_B (60.0, 26.0)
        pin_part("FL_CLK_B", 54.0, 24.2, 90.0, side="F")
        pin_part("C_CLK_B_LC", 53.6, 28.2, 90.0, side="F")
        for i in range(4):
            pin_part(f"C_CLK_B_HF{i}", 56.6 + i * 2.3, 21.3, 0.0, side="F")
        # Tight PoL hot-loop input & bootstrap caps (<= 4 mm from U_POL_M2/M3!)
        pin_part("C_BST_M2", 209.4, 14.0, 90.0, side="F")
        pin_part("C_IN_M2_0", 213.5, 10.2, 0.0, side="F")
        pin_part("C_BST_M3", 160.9, 14.0, 90.0, side="F")
        pin_part("C_IN_M3_0", 165.0, 10.2, 0.0, side="F")
        # Tight 3V3_B local bootstrap & feedback passives (<= 5 mm from U_3V3_B at 20.0, 59.0!)
        pin_part("C_BST_3V3B", 20.0, 55.0, 0.0, side="F")
        pin_part("R_FBH_3V3B", 18.5, 62.6, 0.0, side="F")
        pin_part("R_FBL_3V3B", 21.2, 62.6, 0.0, side="F")

    # Partition remaining passives
    rem = sorted(r for r in fp_map if r not in fixed_pos and r not in pinned)
    tall_bulk = [r for r in rem if "KEMET_CaseX_7343" in fp_map[r].GetFPIDAsString() or "CP_Elec" in fp_map[r].GetFPIDAsString()]
    m_small = [
        r for r in rem
        if r not in tall_bulk and (
            (is_pcb_a and r.startswith(("C_M0_", "R_M0_", "TP_M0_", "C_M1_", "R_M1_", "TP_M1_")))
            or (not is_pcb_a and r.startswith(("C_M2_", "R_M2_", "TP_M2_", "C_M3_", "R_M3_", "TP_M3_")))
        )
    ]
    other_small = [r for r in rem if r not in tall_bulk and r not in m_small]

    # Flip low-profile M0..M3 passives onto B.Cu strictly south of M0..M3 connector pad band
    if is_pcb_a:
        m0_s = [fp_map[r] for r in m_small if "_M0_" in r]
        m1_s = [fp_map[r] for r in m_small if "_M1_" in r]
        u0 = grid.pack_fps(m0_s, [(67.0, 44.0, 141.0, 62.0), (67.0, 88.5, 141.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        u1 = grid.pack_fps(m1_s, [(153.0, 44.0, 227.0, 62.0), (153.0, 88.5, 227.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        # Tall bulk caps placed per SOM as close as mechanically clear of SOM/MCIO
        m0_blk = [fp_map[r] for r in tall_bulk if "_M0_" in r]
        m1_blk = [fp_map[r] for r in tall_bulk if "_M1_" in r]
        oth_blk = [fp_map[r] for r in tall_bulk if "_M0_" not in r and "_M1_" not in r]
        ub = []
        ub += grid.pack_fps(m0_blk, [(136.0, 1.5, 151.5, 16.5), (172.5, 1.5, 183.5, 16.5), (207.0, 1.5, 228.0, 16.5)], side="F", step_x=0.5, step_y=0.5, gap=0.25)
        ub += grid.pack_fps(m1_blk, [(172.5, 1.5, 183.5, 16.5), (207.0, 1.5, 228.0, 16.5), (232.0, 20.0, 275.0, 60.0)], side="F", step_x=0.5, step_y=0.5, gap=0.25)
        ub += grid.pack_fps(oth_blk, [(232.0, 20.0, 298.0, 60.0)], side="F", step_x=0.6, step_y=0.6, gap=0.30)
        # Other passives partitioned strictly by functional zone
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
            ("pol_m0", [(89.0, 1.5, 113.0, 16.8), (113.0, 1.5, 136.0, 16.8)], [(67.0, 44.0, 141.0, 62.0)]),
            ("pol_m1", [(149.0, 1.5, 183.0, 16.8)], [(153.0, 44.0, 227.0, 62.0)]),
            ("pwr_tail", [(232.0, 19.0, 299.0, 60.0), (296.0, 62.0, 310.0, 96.0)], [(232.0, 2.0, 309.0, 62.0)]),
            ("sfp", [(49.0, 2.0, 64.0, 46.0), (139.0, 2.0, 151.0, 16.8), (225.0, 2.0, 235.0, 16.8)], [(49.0, 2.0, 64.0, 46.0)]),
            ("sw_vrm", [(49.0, 2.0, 64.0, 36.0), (28.0, 36.0, 63.0, 96.5)], [(28.0, 36.0, 63.0, 96.5)]),
            ("sw_clk", [(28.0, 36.0, 63.0, 96.5), (49.0, 2.0, 64.0, 36.0)], [(28.0, 36.0, 63.0, 96.5)]),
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
        u2 = grid.pack_fps(m2_s, [(166.0, 44.0, 240.0, 52.5), (166.0, 83.5, 240.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        u3 = grid.pack_fps(m3_s, [(81.0, 44.0, 155.0, 52.5), (81.0, 83.5, 155.0, 96.0)], side="B", step_x=0.5, step_y=0.5, gap=0.25)
        m3_blk = [fp_map[r] for r in tall_bulk if "_M3_" in r]
        m2_blk = [fp_map[r] for r in tall_bulk if "_M2_" in r]
        oth_blk = [fp_map[r] for r in tall_bulk if "_M2_" not in r and "_M3_" not in r]
        ub = []
        ub += grid.pack_fps(m3_blk, [(109.0, 1.5, 146.5, 16.5), (36.0, 14.0, 77.0, 50.0)], side="F", step_x=0.6, step_y=0.6, gap=0.30)
        ub += grid.pack_fps(m2_blk, [(109.0, 1.5, 146.5, 16.5), (36.0, 14.0, 77.0, 50.0), (1.5, 52.0, 31.0, 97.0)], side="F", step_x=0.6, step_y=0.6, gap=0.30)
        ub += grid.pack_fps(oth_blk, [(1.5, 52.0, 31.0, 97.0), (109.0, 1.5, 146.5, 16.5)], side="F", step_x=0.6, step_y=0.6, gap=0.30)
        # Mirror PCB-A functional bucketing on PCB-B (fixes 72-127 mm C_IN_M3 / C_BST_M2 scatter!)
        buckets_b: dict[str, list[pcbnew.FOOTPRINT]] = collections.defaultdict(list)
        for r in other_small:
            if r.endswith("_M2") or "_M2_" in r:
                bk = "pol_m2"
            elif r.endswith("_M3") or "_M3_" in r:
                bk = "pol_m3"
            elif "3V3" in r or "3V3B" in r:
                bk = "pwr_3v3b"
            elif "CLK" in r:
                bk = "clk_b"
            else:
                bk = "nvme_b"
            buckets_b[bk].append(fp_map[r])
        zone_plan_b = [
            ("pol_m2", [(193.2, 1.5, 218.5, 16.6), (166.0, 1.5, 170.8, 16.6)], [(193.0, 44.0, 240.0, 52.5)]),
            ("pol_m3", [(147.0, 1.5, 170.8, 16.6), (109.0, 1.5, 147.0, 16.6)], [(140.0, 44.0, 165.0, 52.5)]),
            ("pwr_3v3b", [(1.5, 52.0, 25.0, 97.0)], [(1.5, 52.0, 25.0, 97.0)]),
            ("clk_b", [(36.0, 10.0, 77.0, 50.0)], [(36.0, 10.0, 77.0, 50.0)]),
            ("nvme_b", [(25.0, 52.0, 77.0, 97.0), (109.0, 1.5, 146.5, 16.6)], [(36.0, 10.0, 77.0, 50.0), (2.0, 83.5, 75.0, 96.0)]),
        ]
        uo = []
        for bk, f_regs, b_regs in zone_plan_b:
            fps = buckets_b.get(bk, [])
            if not fps:
                continue
            rem_f = grid.pack_fps(fps, f_regs, side="F", step_x=0.5, step_y=0.5, gap=0.25)
            if rem_f:
                rem_f = grid.pack_fps(rem_f, b_regs, side="B", step_x=0.5, step_y=0.5, gap=0.25)
            uo.extend(rem_f)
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
