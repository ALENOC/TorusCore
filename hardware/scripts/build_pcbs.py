#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build collision-free placed, Specctra-DSN-exported, SES-imported, and 8-layer poured KiCad 10 PCBs.

Supports two phases for TorusCore-A4 Rev. 1.6 (PCB-A 312.00 x 111.15 mm, PCB-B 245.00 x 98.00 mm):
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
import tempfile

import pcbnew

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import board_geometry as geom  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIB_DIR = ROOT / "hardware" / "libraries"
FP_CUSTOM = LIB_DIR / "TorusCore_A4.pretty"
FP_SYS = pathlib.Path("/usr/share/kicad/footprints")
BASE_DIR = ROOT / "hardware" / "TorusCore_A4_Base"
MEZZ_DIR = ROOT / "hardware" / "TorusCore_A4_Mezz"
DEFAULT_SCRATCH = pathlib.Path(tempfile.gettempdir()) / "tca4"

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM


def base_8l_pcb_text(title: str, rev: str = "1.6") -> str:
    return f"""(kicad_pcb (version 20240108) (generator "toruscore_a4_build_pcbs") (generator_version "10.0")
\t(general (thickness 1.64) (legacy_teardrops no))
\t(paper "A2")
\t(title_block (title "{title}") (rev "{rev}") (comment 1 "SPDX: CERN-OHL-S-2.0 | Unified 8L JLC08161H-3313 Nan Ya NP-175F | G6 FAB HOLD"))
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
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "NP175F_3313_pp") (epsilon_r 4.1) (loss_tangent 0.016))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 2" (type "core") (thickness 0.1000) (material "NP175F_3313_core") (epsilon_r 4.1) (loss_tangent 0.016))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 3" (type "core") (thickness 0.3568) (material "NP175F_core") (epsilon_r 4.3) (loss_tangent 0.015))
\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 4" (type "core") (thickness 0.3664) (material "NP175F_core") (epsilon_r 4.3) (loss_tangent 0.015))
\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 5" (type "core") (thickness 0.3568) (material "NP175F_core") (epsilon_r 4.3) (loss_tangent 0.015))
\t\t\t(layer "In5.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 6" (type "core") (thickness 0.1000) (material "NP175F_3313_core") (epsilon_r 4.1) (loss_tangent 0.016))
\t\t\t(layer "In6.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 7" (type "prepreg") (thickness 0.0994) (material "NP175F_3313_pp") (epsilon_r 4.1) (loss_tangent 0.016))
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
    small_tokens = (
        "0201", "0402", "0603", "0805", "TestPoint", "SOT-23", "TSOT-23", "SOT-363",
        "SOT-89", "MSOP-10", "USON-10", "VSON-10", "DLW21SN", "RQF", "WSON-6",
        "VSSOP-8", "UQFN-10", "RKS", "SY8388A", "FNR3015S", "QFN-32",
    )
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

    # Index ALL non-GND pads on F/B (INCLUDING M0..M3 & U_SW <no net> pads!) for safe via placement
    non_gnd_pads: list[tuple[float, float, float, float]] = []
    for fp in board.GetFootprints():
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

    def drop_via(net_item: pcbnew.NETINFO_ITEM, x: float, y: float, check_pads: bool = True,
                 size_mm: float = 0.45, drill_mm: float = 0.20) -> bool:
        nonlocal count
        clr = size_mm * 0.5 + 0.16
        if check_pads and not via_safe_vs_pads(x, y, clr):
            return False
        min_cc = max(0.52, size_mm + 0.08)
        for vx, vy in placed:
            if math.hypot(x - vx, y - vy) < min_cc:
                return False
        add_via(board, net_item, x, y, size_mm, drill_mm)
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

    # Bridge U_POL_M0..M3 GND array (pads 11..18 + inward/east ties from pads 2 & 6 so WEST pins TRIP/MODE/SS stay clear!)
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
        # Tie Pad 6 inward/east straight into Pad 11 GND bank (never west blocking TRIP/MODE/SS!)
        if "6" in g_pts and "11" in g_pts:
            p6x, p6y = g_pts["6"]
            p11x, p11y = g_pts["11"]
            add_track(board, gnd_net, pcbnew.F_Cu, (p6x, p6y), (p11x, p6y), 0.16)
            add_track(board, gnd_net, pcbnew.F_Cu, (p11x, p6y), (p11x, p11y), 0.16)
        # Tie Pad 2 inward/east into IC core & drop GND via clear of all pads (never west!)
        if "2" in g_pts and "11" in g_pts:
            p2x, p2y = g_pts["2"]
            p11x, p11y = g_pts["11"]
            ix = p11x
            iy = p2y
            if via_safe_vs_pads(ix, iy, 0.36):
                add_track(board, gnd_net, pcbnew.F_Cu, (p2x, p2y), (ix, iy), 0.16)
                drop_via(gnd_net, ix, iy, check_pads=True)
            else:
                add_track(board, gnd_net, pcbnew.F_Cu, (p2x, p2y), (p11x, p2y), 0.15)
                add_track(board, gnd_net, pcbnew.F_Cu, (p11x, p2y), (p11x, p11y), 0.15)

    # Dedicated L1 PGND island + 2x diagonal 0.50/0.25 mm EPAD POFV vias (2.74 A) + >= 4x cap PGND vias for all 3 SY8388ARHC bucks!
    sy_bucks = [("U_3V3_A", "3V3A"), ("U_SW_0V95", "SW095")] if is_pcb_a else [("U_3V3_B", "3V3B")]
    for sy_ref, tag in sy_bucks:
        sfp = board.FindFootprintByReference(sy_ref)
        if sfp is None:
            continue
        ep_pad = next((p for p in sfp.Pads() if p.GetNumber() == "17"), None)
        if ep_pad is None:
            continue
        ecx, ecy = TO_MM(ep_pad.GetPosition().x), TO_MM(ep_pad.GetPosition().y)
        # 2x diagonal 0.55/0.30 mm POFV vias strictly inside 1.20x1.20 mm EPAD (0.79 mm c-c, 3.06 A total capacity!)
        drop_via(gnd_net, ecx - 0.28, ecy - 0.28, check_pads=False, size_mm=0.55, drill_mm=0.30)
        drop_via(gnd_net, ecx + 0.28, ecy + 0.28, check_pads=False, size_mm=0.55, drill_mm=0.30)
        add_track(board, gnd_net, pcbnew.F_Cu, (ecx - 0.28, ecy - 0.28), (ecx + 0.28, ecy + 0.28), 0.30)
        for p in sfp.Pads():
            if p.GetNumber() in ("6", "10", "14", "12") and p.GetNetname() == "GND":
                px, py = TO_MM(p.GetPosition().x), TO_MM(p.GetPosition().y)
                # Route ORTHOGONALLY straight into EPAD so corner Pad 12 never diagonally clips neighbor Pad 11 (FB)!
                if abs(px - ecx) >= abs(py - ecy):
                    ty = max(ecy - 0.50, min(ecy + 0.50, py))
                    add_track(board, gnd_net, pcbnew.F_Cu, (px, py), (ecx, ty), 0.16)
                else:
                    tx = max(ecx - 0.50, min(ecx + 0.50, px))
                    add_track(board, gnd_net, pcbnew.F_Cu, (px, py), (tx, ecy), 0.16)
        # Drop >= 4x 0.50/0.25 mm PGND vias on adjacent C_*_IN* and C_*_OUT* GND pads
        pgnd_v = 0
        for cname in (f"C_{tag}_IN0", f"C_{tag}_IN1", f"C_{tag}_IN2", f"C_{tag}_OUT0", f"C_{tag}_OUT1"):
            cfp = board.FindFootprintByReference(cname)
            if cfp is None:
                continue
            for cp in cfp.Pads():
                if cp.GetNetname() == "GND":
                    gx, gy = TO_MM(cp.GetPosition().x), TO_MM(cp.GetPosition().y)
                    if drop_via(gnd_net, gx, gy, check_pads=True, size_mm=0.50, drill_mm=0.25):
                        pgnd_v += 1
                    for dx, dy in ((0.65, 0.0), (-0.65, 0.0), (0.0, 0.65), (0.0, -0.65)):
                        if pgnd_v >= 6:
                            break
                        if drop_via(gnd_net, gx + dx, gy + dy, check_pads=True, size_mm=0.50, drill_mm=0.25):
                            add_track(board, gnd_net, pcbnew.F_Cu, (gx, gy), (gx + dx, gy + dy), 0.30)
                            pgnd_v += 1

    # Exposed GND SMD pads (>= 2.0 x 2.0 mm): >= 2x2 (up to 3x3) POFV thermal GND vias
    # + short orthogonal tie-in traces straight to EP center line so KiCad sees 100% net continuity!
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref in ("M0", "M1", "M2", "M3", "J_PCIE", "U_SW", "U_3V3_A", "U_3V3_B", "U_SW_0V95"):
            continue
        ep_side = pcbnew.B_Cu if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_Cu
        for ep in fp.Pads():
            if ep.GetNetname() != "GND" or ep.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            bb = ep.GetBoundingBox()
            ex1, ey1, ex2, ey2 = TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom())
            pw, ph = ex2 - ex1, ey2 - ey1
            if ref in ("U_EFUSE_FAN", "U_EFUSE_SLOT") and ep.GetNumber() == "11" and min(pw, ph) > 1.4:
                for dx in (-0.35, 0.35):
                    for dy in (-0.60, 0.60):
                        drop_via(gnd_net, (ex1 + ex2) / 2 + dx, (ey1 + ey2) / 2 + dy, check_pads=False)
                continue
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

    # Pre-stitch 4 perimeter GND vias (<= 0.80 mm) inside every 0201 TX AC-cap L3/L6 GND reference patch BEFORE A*!
    cap_pairs: dict[str, list[tuple[float, float, float, float]]] = collections.defaultdict(list)
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if "C_0201" not in fp.GetFPIDAsString():
            continue
        if not (ref.startswith("C_SWUP") or ref.startswith("C_SWDN") or re.match(r"^C_M\d+_P\d+T", ref)):
            continue
        key = ref[:-1] if ref.endswith(("P", "M")) else ref
        bb = [pad.GetBoundingBox() for pad in fp.Pads()]
        if not bb:
            continue
        cap_pairs[key].append((
            min(TO_MM(b.GetLeft()) for b in bb),
            min(TO_MM(b.GetTop()) for b in bb),
            max(TO_MM(b.GetRight()) for b in bb),
            max(TO_MM(b.GetBottom()) for b in bb),
        ))
    for _key, items in sorted(cap_pairs.items()):
        x1 = min(it[0] for it in items) - 0.12
        y1 = min(it[1] for it in items) - 0.12
        x2 = max(it[2] for it in items) + 0.12
        y2 = max(it[3] for it in items) + 0.12
        ym = 0.5 * (y1 + y2)
        # 4 patch sites strictly on LEFT/RIGHT FLANKS (keeps N/S diff-pair exits 100% unobstructed!)
        for vx, vy in ((x1 - 0.60, ym - 0.28), (x1 - 0.60, ym + 0.28), (x2 + 0.60, ym - 0.28), (x2 + 0.60, ym + 0.28)):
            drop_via(gnd_net, vx, vy, check_pads=True)

    # J_PCIE GND fingers & +12V_SLOT fingers: clean straight exit stubs north of L2/L7 void (Y=105.2)
    if is_pcb_a:
        jpc = board.FindFootprintByReference("J_PCIE")
        if jpc is not None:
            for p in jpc.Pads():
                if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    pos = p.GetPosition()
                    px, py = TO_MM(pos.x), TO_MM(pos.y)
                    layer = pcbnew.B_Cu if p.GetLayerSet().Contains(pcbnew.B_Cu) else pcbnew.F_Cu
                    add_track(board, gnd_net, layer, (px, py), (px, 104.2), 0.35)
                    drop_via(gnd_net, px, 104.2)
            slot_net = board.FindNet("+12V_SLOT")
            if slot_net is not None:
                # F.Cu: B1 (45.65) jogs at Y=104.6 into B2 (46.65); B2 & B3 (47.65) run straight to south via bank (Y=97.7..98.7)!
                add_track(board, slot_net, pcbnew.F_Cu, (45.65, 107.65), (45.65, 104.60), 0.45)
                add_track(board, slot_net, pcbnew.F_Cu, (45.65, 104.60), (46.65, 104.60), 0.45)
                add_track(board, slot_net, pcbnew.F_Cu, (46.65, 107.65), (46.65, 97.70), 0.45)
                add_track(board, slot_net, pcbnew.F_Cu, (47.65, 107.65), (47.65, 97.70), 0.45)
                add_track(board, slot_net, pcbnew.F_Cu, (46.65, 98.70), (47.65, 98.70), 0.45)
                add_track(board, slot_net, pcbnew.F_Cu, (46.65, 97.70), (47.65, 97.70), 0.45)
                # B.Cu: A2 (46.65) & A3 (47.65) run straight north to the exact same south via bank!
                add_track(board, slot_net, pcbnew.B_Cu, (46.65, 107.65), (46.65, 97.70), 0.45)
                add_track(board, slot_net, pcbnew.B_Cu, (47.65, 107.65), (47.65, 97.70), 0.45)
                add_track(board, slot_net, pcbnew.B_Cu, (46.65, 98.70), (47.65, 98.70), 0.45)
                add_track(board, slot_net, pcbnew.B_Cu, (46.65, 97.70), (47.65, 97.70), 0.45)
    # Extra thermal vias around eFuses (dx=+/-4.8 clears control pins!) and PoL L8 thermal pads (>= 20 per PoL)
    if is_pcb_a:
        for ex, ey in [(285.0, 34.0), (296.0, 34.0)]:
            for dy in (-2.6, -1.3, 0.0, 1.3, 2.6):
                for dx in (-4.8, 4.8):
                    drop_via(gnd_net, ex + dx, ey + dy)
        # U_EFUSE_SLOT GND surround
        for dx in (-3.2, -1.6, 0.0, 1.6, 3.2):
            for dy in (-3.0, 3.0):
                drop_via(gnd_net, 55.5 + dx, 8.0 + dy)
    # PoL thermal GND grid over the L8 pad + solid 0.35 mm L1 SW_M* bridge uniting U_POL.20, C_BST.2, L_POL.1
    for som in geom.BOARD_SOMS[is_pcb_a]:
        dx, dy = geom.POL_SHIFT[som]
        sw_net = board.FindNet(f"SW_{som}")
        if sw_net is not None:
            add_track(board, sw_net, pcbnew.F_Cu, (97.90 + dx, 14.15 + dy), (102.20 + dx, 14.15 + dy), 0.35)
        px, py = 96.1 + dx, 14.5 + dy
        for dx_g in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
            for dy_g in (2.0, 4.0):
                drop_via(gnd_net, px + dx_g, py + dy_g)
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
            # Drop 0.45/0.20 mm POFV power vias on EVERY Row A & Row C +5V0 pad (1.00 mm pitch -> ~54 POFV vias/SOM!)
            if row in ("A", "C"):
                for _c, px, py in pts:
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
    # L2 (In1.Cu) & L7 (In6.Cu): Solid GND planes (+ tight J_PCIE edge-finger void Y=105.2..111.15!)
    if is_pcb_a:
        add_zone_rect(board, pcbnew.In1_Cu, None, 44.5, 105.2, 129.8, 111.15, priority=10, keepout=True)
        add_zone_rect(board, pcbnew.In6_Cu, None, 44.5, 105.2, 129.8, 111.15, priority=10, keepout=True)
    # 0201 TX AC-cap anti-pad voids (L2/L7) + reference GND patches (L3/L6)
    _add_0201_voids_and_patches(board, gnd_net)
    add_zone_poly(board, pcbnew.In1_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")
    add_zone_poly(board, pcbnew.In6_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")

    # Power copper comes from the shared table; GND floods fill the rest of L4, L5 and L8
    geom.add_power_zones(board, net_objs, is_pcb_a)
    if is_pcb_a:
        # L1 CHASSIS_GND around UMAX7212401 SFP+, GCT USB4105, H_BRACKET0/1, R_CHASSIS_0..3 (rear x>43.2 open on L1; rear SH pins united on B.Cu)
        add_zone_rect(board, pcbnew.F_Cu, None, 30.0, 7.0, 43.4, 18.0, priority=600, clearance_mm=0.20, min_thick_mm=0.18, keepout=True)
        add_zone_rect(board, pcbnew.F_Cu, None, 30.0, 21.0, 43.4, 32.0, priority=601, clearance_mm=0.20, min_thick_mm=0.18, keepout=True)
        chassis_pts = [
            (1.0, 3.6), (43.2, 3.6), (43.2, 35.2), (11.5, 35.2),
            (11.5, 57.5), (8.0, 57.5), (8.0, 65.5), (1.0, 65.5),
        ]
        zc = add_zone_poly(board, pcbnew.F_Cu, net_objs["CHASSIS_GND"], chassis_pts, priority=2, clearance_mm=0.22)
        zc.SetMinThickness(MM(0.20))
        # Matching B.Cu CHASSIS_GND shield plane uniting ALL SFP+ cage press-fit shield pins (open over signal bay + L8 +3V3_SFP0/1 exit notches!)
        add_zone_rect(board, pcbnew.B_Cu, None, 33.2, 7.2, 43.8, 18.2, priority=602, clearance_mm=0.20, min_thick_mm=0.18, keepout=True)
        add_zone_rect(board, pcbnew.B_Cu, None, 33.2, 20.8, 43.8, 31.8, priority=603, clearance_mm=0.20, min_thick_mm=0.18, keepout=True)
        add_zone_rect(board, pcbnew.B_Cu, None, 43.6, 9.4, 46.4, 10.9, priority=604, clearance_mm=0.20, min_thick_mm=0.18, keepout=True)
        add_zone_rect(board, pcbnew.B_Cu, None, 43.6, 28.3, 46.4, 29.8, priority=605, clearance_mm=0.20, min_thick_mm=0.18, keepout=True)
        zcb = add_zone_rect(board, pcbnew.B_Cu, net_objs["CHASSIS_GND"], 1.0, 3.6, 46.2, 35.2, priority=2, clearance_mm=0.22, min_thick_mm=0.20)
        zcb.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    add_zone_poly(board, pcbnew.In3_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")
    add_zone_poly(board, pcbnew.In4_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.22, island_mode="always")
    add_zone_poly(board, pcbnew.B_Cu, gnd_net, edge_pts, priority=0, clearance_mm=0.50, island_mode="always")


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


def pol_fixed(som: str) -> dict[str, tuple[float, float, float]]:
    """Fixed parts of one PoL cell (fuse, filter choke, converter, inductor)."""
    dx, dy = geom.POL_SHIFT[som]
    return {ref.format(m=som): (x + dx, y + dy, rot) for ref, (x, y, rot) in geom.POL_PARTS.items()}


def board_configs():
    pcba_edge = pcie_cem_x16_edge_pts()
    pcba_fixed = {
        "J_PCIE": (45.65, 107.65, 0.0),
        "J_SFP01": (3.2, 19.5, 0.0),
        "H_BRACKET0": (4.1, 40.5, 0.0),
        "H_BRACKET1": (4.1, 61.5, 0.0),
        "J_USBC": (2.875, 52.0, 270.0),
        "D_ESD_USB": (12.25, 53.0, 0.0),
        "FL_USB_CMC": (15.45, 52.5, 0.0),
        "U_MCU": (14.5, 68.0, 0.0),
        "U_UMUX0": (8.0, 82.0, 0.0),
        "U_UMUX1": (14.8, 82.0, 0.0),
        "U_UMUX2": (21.6, 82.0, 0.0),
        "U_UART_MUX": (14.0, 91.5, 0.0),
        "J_SW_JTAG": (31.0, 45.0, 0.0),
        "U_I2C_LVL": (31.5, 62.5, 0.0),
        "U_SOM_RST_BUF0": (24.5, 62.5, 0.0),
        "U_PERST": (26.0, 70.0, 0.0),
        "Q_LED_BRG": (22.5, 75.5, 0.0),
        "U_SW": (45.0, 68.0, 180.0),
        "Y_CLK": (43.5, 44.5, 0.0),
        "U_CLK_A": (56.5, 53.5, 0.0),
        "U_CLK_M2": (59.0, 63.5, 0.0),
        "J_SWD": (34.0, 88.0, 90.0),
        # Slot-12V VRM & SFP+ cluster (aligned +12V_SLOT_PROT spine X=56.5..60.8!)
        "L_SFP0": (50.4, 5.2, 0.0),
        "L_SFP1": (50.4, 29.5, 0.0),
        "U_EFUSE_SLOT": (55.5, 8.0, 0.0),
        "U_SLOT_MON": (50.6, 13.8, 0.0),
        "U_SW_3V3": (55.5, 15.0, 0.0),
        "L_SW_3V3": (61.5, 15.0, 0.0),
        "L_SW_0V95": (52.5, 23.0, 180.0),
        "U_SW_0V95": (59.4, 23.0, 90.0),
        "U_SW_1V8": (61.5, 29.8, 0.0),
        "U_I2C_MUX_SFP": (43.5, 38.0, 0.0),
        "U_EXP_SFP": (59.5, 42.5, 0.0),
        "M0": (65.0, 97.15, 0.0),
        "M1": (151.0, 97.15, 0.0),
        "J_INT1": (77.0, 10.0, 0.0),
        "J_INT2": (124.5, 10.0, 0.0),
        "U_MUX_SFP0": (146.0, 14.5, 0.0),
        "J_BRIDGE_A": (195.0, 10.0, 0.0),
        "U_MUX_SFP1": (230.0, 14.5, 0.0),
        "J_MGMT_INT": (236.5, 6.0, 90.0),
        "J_PWR_INT": (271.5, 8.5, 0.0),
        "U_3V3_A": (256.0, 22.0, 270.0),
        "L_3V3_A": (264.5, 22.0, 0.0),
        "J_PWR_AUX": (296.5, 10.0, 0.0),
        "D_TVS_AUX": (285.0, 23.0, 0.0),
        "U_EFUSE_A": (285.0, 34.0, 0.0),
        "U_EFUSE_B": (296.0, 34.0, 0.0),
        "J_M2_0": (250.0, 64.0, 0.0),
        "U_M2_RST_A": (266.0, 64.0, 0.0),
        "J_M2_1": (283.0, 64.0, 0.0),
        # Bulk capacitors and surge clamps next to the module they serve
        "C_M0_BLK0": (140.5, 3.75, 0.0),
        "C_M0_BLK1": (140.5, 9.1, 0.0),
        "D_OVP_M0": (147.1, 24.9, 270.0),
        "C_M0_BLK2": (147.1, 34.6, 270.0),
        "C_M0_BLK3": (147.1, 53.4, 270.0),
        "C_M1_BLK0": (178.6, 4.1, 0.0),
        "C_M1_BLK1": (178.6, 9.4, 0.0),
        "C_M1_BLK2": (210.8, 4.1, 0.0),
        "C_M1_BLK3": (210.8, 9.4, 0.0),
        "D_OVP_M1": (220.6, 5.0, 0.0),
        "D_OVP_3V3_A": (273.9, 24.6, 0.0),
        # Dual fan block: eFuse, Pi filter and BOTH headers strictly NORTH of Plenum_Splitter (Y_kicad <= 53.15)!
        "U_EFUSE_FAN": (284.5, 40.5, 180.0),
        "L_FAN": (273.6, 39.2, 180.0),
        "C_FAN_BLK": (264.3, 39.5, 180.0),
        "D_FAN_FLY": (261.2, 47.0, 180.0),
        "D_TVS_FAN": (269.0, 49.0, 270.0),
        "J_FAN1": (274.8, 48.0, 0.0),
        "J_FAN0": (288.2, 48.0, 0.0),
        "U_TEMP_EXH": (31.5, 77.5, 0.0),
    }
    pcba_fixed.update(pol_fixed("M0") | pol_fixed("M1"))
    pcba_bosses = [
        (58.5, 93.5), (147.0, 45.0), (147.0, 93.5),
        (233.0, 44.0), (233.0, 93.5), (304.5, 48.0), (301.5, 93.5),
    ]

    # Mirrored PCB-B (MECH-1: 245.0 x 98.0 mm, X_mech = 308.0 - X_kicad_B, Y_mech = 111.0 - Y_kicad_B)
    pcbb_edge = [(33.0, 0.0), (245.0, 0.0), (245.0, 98.0), (0.0, 98.0), (0.0, 51.0), (33.0, 51.0)]
    pcbb_fixed = {
        "M3": (79.0, 97.0, 0.0),
        "M2": (165.0, 97.0, 0.0),
        "J_INT1_B": (231.0, 9.85, 0.0),
        "J_INT2_B": (183.5, 9.85, 0.0),
        "J_BRIDGE_B": (113.0, 9.85, 0.0),
        # Rotated 270 deg at (71.50, 3.31) so body & Pin 1 align coaxially (dX=0.000, dY=0.000) with J_MGMT_INT!
        "J_MGMT_INT_B": (71.50, 3.31, 270.0),
        "U_SOM_RST_BUF1": (52.0, 11.5, 0.0),
        "U_CLK_B": (60.0, 26.0, 0.0),
        "J_M2_2": (59.0, 62.0, 0.0),
        "U_M2_RST_B": (47.0, 54.5, 0.0),
        "J_M2_3": (35.0, 62.0, 0.0),
        "U_3V3_B": (20.0, 59.0, 90.0),
        "L_3V3_B": (11.0, 59.0, 180.0),
        "J_PWR_INT_B": (11.0, 78.0, 0.0),
        "C_M3_BLK0": (86.9, 3.95, 0.0),
        "C_M3_BLK1": (86.9, 9.25, 0.0),
        "C_M3_BLK2": (96.2, 3.95, 0.0),
        "C_M3_BLK3": (96.2, 9.25, 0.0),
        "D_OVP_M3": (154.2, 4.9, 0.0),
        "D_OVP_M2": (154.2, 12.2, 180.0),
        "C_M2_BLK0": (167.5, 3.95, 0.0),
        "C_M2_BLK1": (167.5, 9.25, 0.0),
        "C_M2_BLK2": (161.0, 24.6, 270.0),
        "C_M2_BLK3": (161.0, 34.0, 270.0),
        "D_OVP_3V3_B": (18.6, 68.5, 0.0),
    }
    pcbb_fixed.update(pol_fixed("M2") | pol_fixed("M3"))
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
    pcb_path.write_text(base_8l_pcb_text(f"{proj_name} Rev. 1.6 (8L JLC08161H-3313)"), encoding="utf-8")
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
    # Reserve board outer margins (0.80 mm) AND infinite exterior half-planes so near_pin NEVER places off-board!
    if is_pcb_a:
        grid.reserve_rect("EDGE_N", (-100, -100, w_mm + 100, 0.8), "BOTH")
        grid.reserve_rect("EDGE_W", (-100, -100, 0.8, h_mm + 100), "BOTH")
        grid.reserve_rect("EDGE_E", (w_mm - 0.8, -100, w_mm + 100, h_mm + 100), "BOTH")
        grid.reserve_rect("EDGE_S_L", (-100, 97.6, 44.2, h_mm + 100), "BOTH")
        grid.reserve_rect("EDGE_S_R", (130.0, 97.6, w_mm + 100, h_mm + 100), "BOTH")
        grid.reserve_rect("EDGE_S_BOT", (-100, h_mm + 0.5, w_mm + 100, h_mm + 100), "BOTH")
    else:
        grid.reserve_rect("EDGE_N", (-100, -100, w_mm + 100, 0.8), "BOTH")
        grid.reserve_rect("EDGE_E", (w_mm - 0.8, -100, w_mm + 100, h_mm + 100), "BOTH")
        grid.reserve_rect("EDGE_S", (-100, h_mm - 0.6, w_mm + 100, h_mm + 100), "BOTH")
        grid.reserve_rect("EDGE_W", (-100, -100, 0.8, h_mm + 100), "BOTH")
        grid.reserve_rect("Z_B4_KO", (-100, -100, 33.8, 51.8), "BOTH")
    # SOM windows: no part on the bottom side (the module already covers the top side)
    for wname, wx1, wy1, wx2, wy2 in geom.som_windows(is_pcb_a):
        grid.reserve_rect(wname, (wx1 - 0.6, wy1 - 0.6, wx2 + 0.6, wy2 + 0.6), "B")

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

    # Set ZONE_CONNECTION_THERMAL on power THT connectors (FULL on J_PWR_AUX, J_FAN0/1, and +12V_* pins)
    for tref in ("J_PWR_AUX", "J_PWR_INT", "J_PWR_INT_B", "J_FAN0", "J_FAN1"):
        tfp = fp_map.get(tref)
        if tfp is None:
            continue
        for tp in tfp.Pads():
            if tp.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                is_heavy_full = tref in ("J_PWR_AUX", "J_FAN0", "J_FAN1") or tp.GetNetname().startswith("+12V_")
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
        bh.SetAttributes(bh.GetAttributes() | pcbnew.FP_BOARD_ONLY)
        bh.SetReference(f"H_GND{idx}")
        bh.SetValue("0V_BOND_BOSS")
        bh.SetPosition(pcbnew.VECTOR2I(MM(bx), MM(by)))
        for pad in bh.Pads():
            pad.SetNet(gnd_net)
        clean_silkscreen(bh)
        board.Add(bh)
        grid.reserve_fp(bh, gap=0.20, force=False)

    # Keep bottom-side parts off the L8 power copper and thermal pads
    for spec in geom.power_zones(is_pcb_a):
        if spec["layer"] == pcbnew.B_Cu:
            for r in geom.zone_rects(spec):
                grid.reserve_rect(f"L8_{spec['net']}", r, "B")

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

    # Atomic paired 0201 TX AC-cap placement:
    # - 32 GT/s AXLink (PHY1/PHY2): F.Cu (L1) on NORTH/EXIT side of M0..M3 (0.2572 mm L1->L6 stub, 130.9 GHz, 0 U-turn!)
    # - PCIe Gen 3 / SFP+ (PHY0/PHY3): B.Cu (L8) directly south of Row E/F (0.2572 mm L8->L3 stub!)
    def pin_som_tx_caps(som_ref: str, y_ax_north: float, y_phy03_bot: float) -> list[tuple[float, float]]:
        sfp = fp_map[som_ref]
        pad_xy: dict[str, tuple[float, float]] = {}
        for p in sfp.Pads():
            nn = p.GetNetname()
            if "_RAW_" in nn and "CLK" not in nn:
                pad_xy[nn] = (TO_MM(p.GetPosition().x), TO_MM(p.GetPosition().y))
        if som_ref == "M0":
            ax_groups = [(f"P1T{i}", f"AX_M0_M1_L{i}_RAW", False, 0.0) for i in range(4)]
            ax_groups += [(f"P2T{i}", f"J2_M0_TX{i}_RAW", False, 0.0) for i in range(4)]
            g3_groups = [("P0TX", "M0_P0_TX_RAW"), ("P3TX", "M0_P3_TX_RAW")]
        elif som_ref == "M1":
            # Shift PHY1 +3.2 mm east (100% clear of L_POL_M1 tongue 170.7..176.8!); shift PHY2 west toward J_BRIDGE_A
            ax_groups = [(f"P1T{i}", f"AX_M1_M0_L{i}_RAW", True, 3.2) for i in range(4)]
            ax_groups += [(f"P2T{i}", f"BA_M1_TX{i}_RAW", False, -2.5) for i in range(4)]
            g3_groups = [("P0TX", "M1_P0_TX_RAW"), ("P3TX", "M1_P3_TX_RAW")]
        elif som_ref == "M2":
            ax_groups = [(f"P1T{i}", f"AX_M2_M3_L{i}_RAW", True, 0.0) for i in range(4)]
            ax_groups += [(f"P2T{i}", f"J2_M2_TX{i}_RAW", False, 0.0) for i in range(4)]
            g3_groups = [("P0TX", "J1_M2_TX_RAW"), ("P3TX", "M2_P3_TX_RAW")]
        else:
            # Shift PHY2 -4.3 mm west (100% clear of L_POL_M3 tongue 145.7..149.1 -> 0 over-cap vias!)
            ax_groups = [(f"P1T{i}", f"AX_M3_M2_L{i}_RAW", False, 0.0) for i in range(4)]
            ax_groups += [(f"P2T{i}", f"BB_M3_TX{i}_RAW", False, -4.3) for i in range(4)]
            g3_groups = [("P0TX", "J1_M3_TX_RAW"), ("P3TX", "M3_P3_TX_RAW")]

        # D-67: the capacitor pairs of the bridge lanes of M2 stand behind their bridge contacts, not beside the module
        at_contacts = {"P2T0": (186.565, 12.2), "P2T1": (184.16, 12.2), "P2T2": (179.365, 11.5), "P2T3": (176.965, 11.5)} if som_ref == "M2" else {}
        used_x_spans: list[tuple[float, float]] = []
        for ctag, base, swap_pn, x_shift in ax_groups:
            pp = pad_xy.get(base + "_P")
            pn = pad_xy.get(base + "_N")
            if pp is None:
                continue
            cx = pp[0] + x_shift
            if ctag in at_contacts:
                xc, yc = at_contacts[ctag]
                pin_part(f"C_{som_ref}_{ctag}P", xc + 0.52, yc, 90.0, side="F")
                pin_part(f"C_{som_ref}_{ctag}M", xc - 0.52, yc, 90.0, side="F")
                used_x_spans.append((cx - 1.05, cx + 1.05))
                continue
            # Slight Y offset (<= 0.15 mm) partially absorbs vertical Row M/N 1 mm delta while staying in 17.5..18.7 strip
            dy_p = 0.10 if (pn is not None and pp[1] > pn[1]) else -0.10
            dy_n = -dy_p
            xp, xm = (cx + 0.52, cx - 0.52) if swap_pn else (cx - 0.52, cx + 0.52)
            # rot=90 on F.Cu: Pad 1 (RAW) = SOUTH facing SOM, Pad 2 (post-cap) = NORTH exiting to MCIO/trunk!
            pin_part(f"C_{som_ref}_{ctag}P", xp, y_ax_north + dy_p, 90.0, side="F")
            pin_part(f"C_{som_ref}_{ctag}M", xm, y_ax_north + dy_n, 90.0, side="F")
            used_x_spans.append((cx - 1.05, cx + 1.05))

        for ctag, base in g3_groups:
            pp = pad_xy.get(base + "_P")
            if pp is None:
                continue
            cx = pp[0]
            # rot=270 on B.Cu: Pad 1 (RAW) = NORTH facing Row E/F, Pad 2 = SOUTH exiting on L3!
            pin_part(f"C_{som_ref}_{ctag}P", cx - 0.55, y_phy03_bot, 270.0, side="B")
            pin_part(f"C_{som_ref}_{ctag}M", cx + 0.55, y_phy03_bot, 270.0, side="B")
        return used_x_spans

    def pin_som_hf_caps(som_ref: str, x_start: float, x_end: float, y_hf: float, avoid_spans: list[tuple[float, float]]) -> None:
        """Place ALL 16x 0402 VSYS_5V0 HF caps strictly on F.Cu along y_hf (north of SOM crtyd, clearing 0201 caps)."""
        # Scan at 0.25 mm steps and greedily pick all legally free F.Cu sites, then select 16 evenly spaced!
        valid_xs: list[float] = []
        fp0 = fp_map[f"C_{som_ref}_HF0"]
        fp0.SetOrientationDegrees(0.0)
        fp0.SetPosition(pcbnew.VECTOR2I(0, 0))
        dl, dt, dr, db = get_fp_local_half_extents(fp0)
        x = x_start
        while x <= x_end + 1e-6:
            if not any(a - 1.15 <= x <= b + 1.15 for a, b in avoid_spans):
                rect = (x - dl, y_hf - dt, x + dr, y_hf + db)
                if grid.check_free(rect, "F", 0.14) is None:
                    if not valid_xs or x - valid_xs[-1] >= (dl + dr + 0.18):
                        valid_xs.append(round(x, 2))
            x += 0.25
        if len(valid_xs) < 16:
            raise RuntimeError(f"{proj_name}: only {len(valid_xs)}/16 F.Cu sites for C_{som_ref}_HF* at Y={y_hf}")
        # Spread 16 caps evenly across the available valid_xs slots
        step = (len(valid_xs) - 1) / 15.0
        idxs = sorted({int(round(k * step)) for k in range(16)})
        while len(idxs) < 16:
            for cand_i in range(len(valid_xs)):
                if cand_i not in idxs:
                    idxs.append(cand_i)
                    break
            idxs.sort()
        for i in range(16):
            pin_part(f"C_{som_ref}_HF{i}", valid_xs[idxs[i]], y_hf, 0.0, side="F", strict=True)

    if is_pcb_a:
        sp_m0 = pin_som_tx_caps("M0", 18.02, 30.67)
        sp_m1 = pin_som_tx_caps("M1", 18.02, 30.67)
        # U_SW PCIe Gen 3 L3 TX caps on B.Cu (L8->L3 = 0.2572 mm stub, zero crossover!)
        for ln, cx in [(0, 41.4), (1, 43.7), (2, 46.0), (3, 48.3)]:
            pin_part(f"C_SWUP{ln}P", cx - 0.52, 77.0, 270.0, side="B")
            pin_part(f"C_SWUP{ln}M", cx + 0.52, 77.0, 270.0, side="B")
        for ln, cx in [(7, 41.4), (6, 43.7), (5, 46.0), (4, 48.3)]:
            pin_part(f"C_SWDN{ln}P", cx - 0.52, 59.0, 90.0, side="B")
            pin_part(f"C_SWDN{ln}M", cx + 0.52, 59.0, 90.0, side="B")
        # 100 MHz clock AC-coupling caps right beside U_SW.D1/E1/F1/F2 (51.5, 69.5..71.5) on F.Cu
        pin_part("C_AC_M2CLKP", 56.0, 71.2, 90.0, side="F")
        pin_part("C_AC_M2CLKM", 57.5, 71.2, 90.0, side="F")
        pin_part("C_AC_M3CLKP", 56.0, 68.5, 90.0, side="F")
        pin_part("C_AC_M3CLKM", 57.5, 68.5, 90.0, side="F")
        # 16x 2.2 uF 0402 HF caps strictly on F.Cu at Y=18.02 (clearing 0201 caps, L_POL via banks & SOM crtyd!)
        pin_som_hf_caps("M0", 68.0, 140.5, 18.02, sp_m0 + [(109.2, 113.6), (135.6, 139.2)])
        pin_som_hf_caps("M1", 154.0, 226.0, 18.02, sp_m1 + [(170.2, 177.2), (205.8, 209.5), (215.1, 219.3)])
        # U_SW decoupling on B.Cu immediately flanking U_SW ball field (zero POFV via clash!)
        for i in range(4):
            pin_part(f"C_SW095_{i}", 35.9, 62.5 + i * 2.2, 90.0, side="B")
            pin_part(f"C_SW180_{i}", 54.1, 62.5 + i * 2.2, 90.0, side="B")
        for i in range(2):
            pin_part(f"C_SW095_MID{i}", 35.9, 71.8 + i * 2.5, 90.0, side="B")
            pin_part(f"C_SW180_MID{i}", 54.1, 71.8 + i * 2.5, 90.0, side="B")
        # 4x parallel 0603 CHASSIS_GND <-> GND bond resistors INSIDE CHASSIS_GND beside J_SFP01 & J_USBC!
        for i in range(4):
            pin_part(f"R_CHASSIS_{i}", 9.5, 36.2 + i * 2.0, 0.0, side="F")
        # USB-C VBUS HF caps right beside J_USBC VBUS pins
        pin_part("C_VBUS_HF0", 12.2, 48.2, 0.0, side="F")
        pin_part("C_VBUS_HF1", 12.2, 49.7, 0.0, side="F")
        # +3V3_STBY input bulk/HF caps right north of J_PCIE +3V3_STBY pins (X=52.65..54.65, clear of H_GND0 @ 58.5,93.5)
        pin_part("C_3V3STBY_IN0", 52.0, 96.2, 0.0, side="F")
        pin_part("C_3V3STBY_IN1", 52.0, 94.0, 0.0, side="F")
        # Clock filtering & HF decoupling <= 5 mm from U_CLK_A (56.5, 53.5) / Y_CLK (43.5, 44.5)
        # Keep >= 2.0 mm north & east fanout corridors clear around U_CLK_A fine-pitch pins!
        pin_part("FL_CLK_A", 63.1, 50.8, 270.0, side="F")
        pin_part("C_CLK_A_LC", 63.1, 54.8, 90.0, side="F")
        pin_part("C_YCLK_HF", 43.5, 48.6, 0.0, side="F")
        for i in range(4):
            pin_part(f"C_CLK_A_HF{i}", 52.6 + i * 2.1, 47.65, 0.0, side="F")
        # Bulk damping electrolytics right beside J_PWR_AUX (296.5, 10.0)
        pin_part("C_DAMP_A0", 305.0, 24.5, 90.0, side="F")
        pin_part("C_DAMP_A1", 305.0, 38.0, 90.0, side="F")
        # Fan block passives: rail side (all clear of Plenum_Splitter Y=56.75..57.55!)
        pin_part("C_FAN_VIN", 289.2, 40.5, 270.0, side="F")
        pin_part("R_FAN_EN_H", 288.2, 43.4, 0.0, side="F")
        pin_part("R_FAN_EN_L", 290.8, 43.4, 0.0, side="F")
        pin_part("C_FAN_DVDT", 285.8, 43.8, 0.0, side="F")
        pin_part("R_FAN_ILIM", 282.5, 43.8, 0.0, side="F")
        pin_part("C_FAN_PRE", 280.6, 40.4, 270.0, side="F")
        pin_part("C_FAN_PRE_HF", 278.8, 40.4, 270.0, side="F")
        pin_part("C_FAN_MID", 263.2, 51.2, 0.0, side="F")
        # Fan ESD diodes & HF caps strictly north of Plenum_Splitter (Y <= 55.6 < 56.75), right beside J_FAN0/1 pins!
        pin_part("D_ESD_FAN0", 294.5, 53.8, 0.0, side="F")
        pin_part("D_ESD_FAN1", 281.1, 53.8, 0.0, side="F")
        pin_part("C_FAN_HF0", 290.0, 53.4, 0.0, side="F")
        pin_part("C_FAN_HF1", 276.6, 53.4, 0.0, side="F")
        # Per-channel PWM drive & TACH buffer strictly south of Plenum_Splitter (Y >= 59.5) east of J_M2_1!
        for i in (0, 1):
            fy = 60.5 + 8.5 * i
            pin_part(f"Q_TACH{i}", 298.8, fy, 0.0, side="F")
            pin_part(f"Q_FAN{i}_PWM", 304.2, fy, 0.0, side="F")
            pin_part(f"R_TACH{i}_SER", 298.2, fy + 2.8, 0.0, side="F")
            pin_part(f"C_TACH{i}", 301.2, fy + 2.8, 0.0, side="F")
            pin_part(f"R_TACH{i}_PU", 304.2, fy + 2.8, 0.0, side="F")
            pin_part(f"R_PWM{i}_D", 298.2, fy + 4.4, 0.0, side="F")
            pin_part(f"R_PWM{i}_G", 301.2, fy + 4.4, 0.0, side="F")
            pin_part(f"R_PWM{i}_PD", 304.2, fy + 4.4, 0.0, side="F")
        pin_part("C_TEMP_EXH", 31.5, 74.0, 0.0, side="F")
        pin_part("D_LED_BRG", 22.5, 79.0, 0.0, side="F")
    else:
        sp_m2 = pin_som_tx_caps("M2", 17.88, 30.52)
        sp_m3 = pin_som_tx_caps("M3", 17.88, 30.52)
        # 16x 2.2 uF 0402 HF caps strictly on F.Cu at Y=17.88 (clearing 0201 caps, L_POL via banks & SOM crtyd!)
        pin_som_hf_caps("M2", 167.5, 240.0, 17.88, sp_m2 + [(215.7, 220.1), (162.6, 166.2)])
        pin_som_hf_caps("M3", 82.0, 152.5, 17.88, sp_m3 + [(145.2, 149.6)])
        # Clock filtering & HF decoupling <= 5 mm from U_CLK_B (60.0, 26.0)
        pin_part("FL_CLK_B", 54.0, 24.2, 90.0, side="F")
        pin_part("C_CLK_B_LC", 53.6, 28.2, 90.0, side="F")
        for i in range(4):
            pin_part(f"C_CLK_B_HF{i}", 56.6 + i * 2.3, 19.6, 0.0, side="F")
        # Mezz I2C debug testpoints right beside J_MGMT_INT_B (46.8..73.3, 1.5..7.7)
        pin_part("TP_MEZZ_SCL", 66.0, 10.5, 0.0, side="F")
        pin_part("TP_MEZZ_SDA", 69.0, 10.5, 0.0, side="F")

    # PoL hot-loop input, bootstrap, VCC caps + rot=180 control passives (Pad 1 facing IC!), plus B.Cu 47 uF caps
    for som in geom.BOARD_SOMS[is_pcb_a]:
        dx, dy = geom.POL_SHIFT[som]
        for pat, (x, y, rot) in geom.POL_PASSIVES.items():
            pin_part(pat.format(m=som), x + dx, y + dy, rot, side="F")
        # Orient R_TRIP, R_MODE, C_SS at rot=180 (Pad 1 faces EAST directly into U_POL pins 3, 4, 5!)
        pin_part(f"R_TRIP_{som}", 91.5 + dx, 12.5 + dy, 180.0, side="F")
        pin_part(f"R_MODE_{som}", 91.5 + dx, 14.0 + dy, 180.0, side="F")
        pin_part(f"C_SS_{som}", 91.5 + dx, 15.5 + dy, 180.0, side="F")
        # clear of the L8 thermal pad of the converter
        mid_x = {"M0": 112.5, "M1": 198.5, "M2": 218.5, "M3": 102.0}[som]
        for i in range(4):
            pin_part(f"C_{som}_MID{i}", mid_x + i * 5.0, geom.SOM_ORIGIN[som][1] - 76.25, 0.0, side="B")

    # Leave room for the power via banks and the guarded L1 pours
    for net, r, *_ in geom.via_banks(is_pcb_a):
        grid.reserve_rect(f"BANK_{net}", r, "BOTH")
    for spec in geom.power_zones(is_pcb_a):
        if spec["layer"] == pcbnew.F_Cu and spec.get("guard"):
            for r in geom.zone_rects(spec):
                grid.reserve_rect(f"L1_{spec['net']}", r, "F")

    # Put ceramic banks and eFuse/buck control parts close to the pads they serve.
    def near_pin(ref: str, device: str, number: str) -> None:
        if ref not in fp_map or ref in pinned or device not in fp_map:
            return
        fp = fp_map[ref]
        pad = next(p for p in fp_map[device].Pads() if p.GetNumber() == number)
        cx, cy = TO_MM(pad.GetPosition().x), TO_MM(pad.GetPosition().y)
        # Search increasing radii, scoring the position of pad 1, not the body centre.
        best = None
        for rot in (0, 90, 180, 270):
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            left, top, right, bottom = fp_courtyard_bbox_mm(fp, pcbnew.F_CrtYd)
            p1 = next(p for p in fp.Pads() if p.GetNumber() == "1").GetPosition()
            px, py = TO_MM(p1.x), TO_MM(p1.y)
            for dx, dy in offsets:
                if best and dx*dx + dy*dy >= best[0]:
                    break
                x, y = round(cx + dx - px, 3), round(cy + dy - py, 3)
                rect = (left + x, top + y, right + x, bottom + y)
                if grid.check_free(rect, "F", 0.18) is None:
                    best = (dx*dx + dy*dy, x, y, rot)
                    break
        if not best:
            raise RuntimeError(f"No free site for {ref} near {device}.{number}")
        pin_part(ref, *best[1:])

    offsets = sorted(((i / 2, j / 2) for i in range(-32, 33) for j in range(-32, 33)),
                     key=lambda q: q[0]**2 + q[1]**2)
    if is_pcb_a:
        near_pin("C_PERST", "U_PERST", "5")
        near_pin("R_PERST_PU", "U_PERST", "6")
        near_pin("R_MPERST_PU", "U_PERST", "3")
        near_pin("C_SOM_RST_BUF0", "U_SOM_RST_BUF0", "5")
        near_pin("C_M2_RST_A", "U_M2_RST_A", "5")
        near_pin("C_SLOT_MON", "U_SLOT_MON", "5")
        near_pin("C_SLOT_SNS", "U_SLOT_MON", "1")
        near_pin("R_SLOT_SNS_H", "U_SLOT_MON", "1")
        near_pin("R_SLOT_SNS_L", "U_SLOT_MON", "1")
        near_pin("C_SLOT_IN0", "U_EFUSE_SLOT", "3")
        near_pin("C_SLOT_IN1", "U_EFUSE_SLOT", "4")
        near_pin("C_SFP0_B", "L_SFP0", "2")
        near_pin("C_SFP0_H", "L_SFP0", "2")
        near_pin("C_SFP1_B", "L_SFP1", "2")
        near_pin("C_SFP1_H", "L_SFP1", "2")
        near_pin("C_DVDT_SLOT", "U_EFUSE_SLOT", "1")
        near_pin("R_EN_SLOT", "U_EFUSE_SLOT", "2")
        near_pin("R_ILM_SLOT", "U_EFUSE_SLOT", "10")
        near_pin("R_EN_SW_H", "U_SW_3V3", "8")
        near_pin("R_EN_SW_L", "U_SW_3V3", "8")
        near_pin("R_EN_1V8_SW", "U_SW_1V8", "1")
        near_pin("C_IN_1V8", "U_SW_1V8", "4")
        near_pin("C_OUT_1V8", "U_SW_1V8", "5")
        near_pin("C_CLKM2_0", "U_CLK_M2", "4")
        near_pin("C_CLKM2_1", "U_CLK_M2", "15")
        near_pin("R_CLKM2_SCLK_PU", "U_CLK_M2", "22")
        near_pin("R_CLKM2_SDATA_PU", "U_CLK_M2", "23")
        near_pin("R_SWSCL_PU", "U_I2C_LVL", "3")
        near_pin("R_SWSDA_PU", "U_I2C_LVL", "4")
        near_pin("R_FBL_M0", "U_POL_M0", "7")
        near_pin("R_FBH_M0", "U_POL_M0", "7")
        near_pin("R_FBL_M1", "U_POL_M1", "7")
        near_pin("R_FBH_M1", "U_POL_M1", "7")
        near_pin("C_MUX_SFP0", "U_MUX_SFP0", "1")
        near_pin("C_MUX_SFP1", "U_MUX_SFP1", "1")
        near_pin("C_I2C_MUX_SFP", "U_I2C_MUX_SFP", "14")
        near_pin("C_EXP_SFP", "U_EXP_SFP", "24")
        near_pin("C_UART_MUX", "U_UART_MUX", "16")
        near_pin("C_UMUX0", "U_UMUX0", "10")
        near_pin("C_UMUX1", "U_UMUX1", "10")
        near_pin("C_UMUX2", "U_UMUX2", "10")
        for name, pad in (("VDD", "6"), ("VREF", "5"), ("BULK", "6")):
            near_pin("C_MCU_" + name, "U_MCU", pad)
        for tag in ("A", "B"):
            for name, pad in (("R_EFUSE_VDD", "22"), ("C_EFUSE_VDD", "22"), ("R_IREF", "9"),
                              ("R_ILIM", "8"), ("R_IMON", "7"), ("C_EFUSE_IREF", "9"),
                              ("C_ITMR", "6"), ("C_DVDT", "4"), ("R_EFUSE_EN", "18"),
                              ("R_EFUSE_SWEN", "21"), ("R_EFUSE_PG", "19")):
                near_pin(f"{name}_{tag}", "U_EFUSE_" + tag, pad)
    else:
        near_pin("C_SOM_RST_BUF1", "U_SOM_RST_BUF1", "5")
        near_pin("C_M2_RST_B", "U_M2_RST_B", "5")
        near_pin("R_CLKB_SCLK_PU", "U_CLK_B", "22")
        near_pin("R_CLKB_SDATA_PU", "U_CLK_B", "23")
        near_pin("R_M2_2_RST_PU", "U_M2_RST_B", "6")
        near_pin("R_M2_3_RST_PU", "U_M2_RST_B", "4")
        near_pin("R_FBL_M2", "U_POL_M2", "7")
        near_pin("R_FBH_M2", "U_POL_M2", "7")
        near_pin("R_FBL_M3", "U_POL_M3", "7")
        near_pin("R_FBH_M3", "U_POL_M3", "7")

    # Updated pin numbers for Rev. 1.6 non-TI bucks (SY8388ARHC: IN=3, BST=1, VCC=8, FB=11, OUT=12; TSOT-23-8: IN=5, BST=7, FB=1, FS=2)
    bucks = [("3V3A", "3V3_A"), ("SW095", "SW_0V95"), ("SW33", "SW_3V3")] if is_pcb_a else [("3V3B", "3V3_B")]
    for tag, dev in bucks:
        if tag == "SW33":
            near_pin("C_BST_SW33", "U_SW_3V3", "7")
            near_pin("R_FS_SW33", "U_SW_3V3", "2")
            near_pin("R_FBH_SW33", "U_SW_3V3", "1")
            near_pin("R_FBL_SW33", "U_SW_3V3", "1")
            for idx in range(2):
                near_pin(f"C_{tag}_IN{idx}", "U_" + dev, "5")
        else:
            near_pin("C_VCC_" + tag, "U_" + dev, "8")
            near_pin("C_BST_" + tag, "U_" + dev, "1")
            near_pin("R_FBH_" + tag, "U_" + dev, "11")
            near_pin("R_FBL_" + tag, "U_" + dev, "11")
            near_pin("C_BYP_" + tag, "U_" + dev, "12")
            for idx in range(3):
                near_pin(f"C_{tag}_IN{idx}", "U_" + dev, "3")
        for idx in range(2):
            near_pin(f"C_{tag}_OUT{idx}", "L_" + dev, "2")

    # Partition remaining passives
    rem = sorted(r for r in fp_map if r not in fixed_pos and r not in pinned)
    tall_bulk = [r for r in rem if "Panasonic_POSCAP_D3L_7343" in fp_map[r].GetFPIDAsString() or "CP_Elec" in fp_map[r].GetFPIDAsString()]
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
            elif "EFUSE" in r:
                bk = "pwr_tail"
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
            ("pol_m0", [(88.1, 9.5, 93.6, 17.3), (99.4, 1.0, 113.4, 17.3)], [(67.0, 44.0, 141.0, 62.0)]),
            ("pol_m1", [(149.1, 9.5, 154.6, 17.3), (160.4, 1.0, 174.4, 17.3)], [(153.0, 44.0, 227.0, 62.0)]),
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
            ("pol_m2", [(194.6, 9.35, 200.1, 17.1), (205.9, 1.0, 219.9, 17.1)], [(193.0, 44.0, 240.0, 52.5)]),
            ("pol_m3", [(124.1, 9.35, 129.6, 17.1), (135.4, 1.0, 149.4, 17.1)], [(140.0, 44.0, 165.0, 52.5)]),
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
    banks = geom.add_via_banks(board, net_objs, is_pcb_a)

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
        "power_via_banks": banks,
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
    ap.add_argument("--only", choices=["a", "b", "both"], default="both")
    ap.add_argument("--scratch", default=str(DEFAULT_SCRATCH))
    ap.add_argument("--ses-a", default="")
    ap.add_argument("--ses-b", default="")
    args = ap.parse_args()

    scratch_dir = pathlib.Path(args.scratch)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    cfgs = board_configs()

    if args.phase == "place":
        for key, cfg in zip(("a", "b"), cfgs):
            if args.only in (key, "both"):
                print(f"PLACE PCB-{key.upper()}:", json.dumps(place_and_export_dsn(cfg, scratch_dir)))
    else:
        if not args.ses_a or not args.ses_b:
            sys.exit("--ses-a and --ses-b are required for --phase import")
        ra = import_ses_and_pour(cfgs[0], pathlib.Path(args.ses_a))
        rb = import_ses_and_pour(cfgs[1], pathlib.Path(args.ses_b))
        print("IMPORT PCB-A:", json.dumps(ra))
        print("IMPORT PCB-B:", json.dumps(rb))


if __name__ == "__main__":
    main()
