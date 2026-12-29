#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Single source of the TorusCore-A4 power copper, SOM windows and via banks.

build_pcbs.py (placement and zones), route_astar.py (router keep-outs) and
finish_route.py (closing passes) all read the tables below, so the copper drawn
on the boards and the copper the router avoids can not diverge.

Units are mm in board coordinates (X right, Y down).
"""

from __future__ import annotations

import math

import pcbnew

from build_libraries import SOM_WINDOWS

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM

F, L3, L4, L5, L6, B = pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.In5_Cu, pcbnew.B_Cu
GRID_LAYER = {F: 0, L3: 1, L4: 2, L5: 3, L6: 4, B: 5}

SOM_ORIGIN = {"M0": (65.0, 97.15), "M1": (151.0, 97.15), "M2": (165.0, 97.0), "M3": (79.0, 97.0)}
BOARD_SOMS = {True: ("M0", "M1"), False: ("M2", "M3")}

# PoL cell: every module uses the same layout, moved by (dx, dy) from the M0 cell.
POL_SHIFT = {"M0": (0.0, 0.0), "M1": (61.0, 0.0), "M2": (106.5, -0.15), "M3": (36.0, -0.15)}
POL_RAIL = {"M0": "+12V_AUX_A", "M1": "+12V_AUX_A", "M2": "+12V_AUX_B", "M3": "+12V_AUX_B"}
POL_PARTS = {  # ref pattern: (x, y, rotation) in the M0 cell
    "F_{m}": (90.2, 5.6, 270.0),
    "L_DM_{m}": (96.1, 5.8, 0.0),
    "U_POL_{m}": (96.1, 14.5, 0.0),
    "L_POL_{m}": (107.4, 10.5, 0.0),
}
POL_PASSIVES = {
    "C_IN_{m}_0": (96.1, 10.6, 180.0),
    "C_IN_{m}_1": (102.0, 2.2, 0.0),
    "C_IN_{m}_2": (105.8, 2.2, 0.0),
    "C_IN_{m}_3": (109.6, 2.2, 0.0),
    "C_BST_{m}": (100.2, 14.5, 90.0),
    "C_VCC_{m}": (100.2, 16.55, 0.0),
}


def som_windows(is_pcb_a: bool) -> list[tuple[str, float, float, float, float]]:
    """Through windows under the bottom-side SOM parts, as board rectangles."""
    out = []
    for som in BOARD_SOMS[is_pcb_a]:
        x0, y0 = SOM_ORIGIN[som]
        for name, x1, y1, x2, y2 in SOM_WINDOWS:
            out.append((f"{som}_{name}", x0 + x1, y0 - y2, x0 + x2, y0 - y1))
    return out


def rect(x1: float, y1: float, x2: float, y2: float) -> list[tuple[float, float]]:
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def _pol_zones(som: str) -> list[dict]:
    dx, dy = POL_SHIFT[som]
    rail = POL_RAIL[som]

    def mv(pts):
        return [(x + dx, y + dy) for x, y in pts]

    comb = [
        (97.5, 0.9), (101.75, 0.9), (101.75, 3.35), (104.2, 3.35), (104.2, 0.9), (105.55, 0.9), (105.55, 3.35),
        (108.0, 3.35), (108.0, 0.9), (109.35, 0.9), (109.35, 6.0), (100.4, 6.0), (100.4, 9.5), (99.05, 9.5),
        (99.05, 13.5), (95.9, 13.5), (95.9, 12.2), (96.3, 12.0), (96.3, 9.5), (97.5, 9.5),
    ]
    sw = [
        (97.3, 13.7), (99.3, 13.7), (99.3, 10.2), (101.3, 8.1), (105.1, 8.1), (105.1, 12.9),
        (101.2, 12.9), (101.2, 14.6), (99.5, 14.6), (99.5, 15.3), (97.3, 15.3),
    ]
    fuse_out = [(88.4, 6.6), (92.0, 6.6), (92.0, 4.0), (94.7, 4.0), (94.7, 9.4), (88.4, 9.4)]
    return [
        dict(net=rail, layer=F, polys=[mv(rect(88.4, 0.7, 91.85, 4.4))], prio=4, clr=0.25, guard=True),
        dict(net=f"{rail}_{som}_FUSE", layer=F, polys=[mv(fuse_out)], prio=4, clr=0.25, guard=True),
        dict(net=f"{rail}_{som}_F", layer=F, polys=[mv(comb)], prio=4, clr=0.25, guard=True),
        dict(net=f"SW_{som}", layer=F, polys=[mv(sw)], prio=5, clr=0.18, guard=True),
    ]


def power_zones(is_pcb_a: bool) -> list[dict]:
    """Power copper: net, layer, polygons (merged per entry), priority and clearance.

    guard: the router keeps foreign tracks out of this copper.
    stitch: pads of the net above this copper get a direct via.
    """
    z: list[dict] = []
    for som in BOARD_SOMS[is_pcb_a]:
        z += _pol_zones(som)
    if is_pcb_a:
        z += [
            # ---- L1 ----
            # Main +5V0_M0/M1 horizontal 1 oz bus starts at Y=19.8 (leaves 1.3 mm L1 launch strip south of F.Cu 0201 caps!)
            # guard=True prevents foreign L1 tracks from slicing the 10 A 1 oz +5V0 highway!
            dict(net="+5V0_M0", layer=F, prio=2, clr=0.18, guard=True, polys=[
                rect(67.0, 19.8, 141.5, 25.8), rect(109.7, 8.1, 113.1, 20.2), rect(136.1, 2.4, 138.7, 20.2),
                rect(141.0, 19.8, 150.9, 23.3)]),
            dict(net="+5V0_M0", layer=F, prio=2, clr=0.18, polys=[rect(144.4, 30.0, 149.8, 33.0)], guard=True),
            dict(net="+5V0_M0", layer=F, prio=2, clr=0.18, polys=[rect(144.4, 48.8, 149.8, 51.8)], guard=True),
            dict(net="+5V0_M1", layer=F, prio=2, clr=0.18, guard=True, polys=[
                rect(153.0, 19.8, 227.0, 25.8), rect(170.7, 8.1, 176.8, 20.2), rect(174.2, 2.4, 176.8, 8.2),
                rect(206.3, 2.4, 209.0, 20.2), rect(215.6, 2.9, 218.8, 20.2)]),
            # Guarded L1 +12V_SLOT pocket uniting U_EFUSE_SLOT.3/4/5 (54.02, 8.0..9.0) with north via bank
            dict(net="+12V_SLOT", layer=F, prio=3, clr=0.16, guard=True, polys=[
                rect(49.6, 7.82, 54.42, 10.4)]),
            # Compact guarded L1 +12V_SLOT_PROT stitch islands (main spine runs cleanly on L4!)
            dict(net="+12V_SLOT_PROT", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(56.6, 7.82, 59.8, 9.7)]),
            dict(net="+12V_SLOT_PROT", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(56.0, 15.72, 59.0, 17.8)]),
            dict(net="+12V_SLOT_PROT", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(59.0, 23.95, 60.8, 25.40)]),
            # Compact guarded L1 +0V95_SW output pour uniting L_SW_0V95.2 (49.7, 23.0) with its 8-via bank!
            dict(net="+0V95_SW", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(48.0, 20.9, 51.6, 25.1)]),
            # Compact guarded L1 +3V3_SW stitch islands (main spine runs cleanly on L4!)
            dict(net="+3V3_SW", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(62.1, 13.5, 64.4, 16.5)]),
            dict(net="+3V3_SW", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(62.4, 30.8, 64.6, 32.3)]),
            # Guarded L1 +12V_AUX busbar: stops at Y=31.5 outside VIN fingers so ALL U_EFUSE_A/B control pins stay open!
            dict(net="+12V_AUX", layer=F, prio=1, clr=0.25, guard=True, polys=[
                rect(280.0, 1.5, 309.5, 31.5),
                rect(283.6, 31.4, 286.8, 33.4),
                rect(294.6, 31.4, 297.8, 33.4)]),
            dict(net="+12V_AUX_A", layer=F, prio=1, clr=0.25, guard=True, polys=[
                rect(283.2, 34.6, 286.3, 36.6),
                rect(281.0, 36.5, 290.6, 39.0), rect(285.6, 38.8, 290.4, 41.0)]),
            # U_3V3_A (256.0, 22.0, rot=270): VIN pins 2/3/4 face NORTH (Y=20.8)
            dict(net="+12V_AUX_A", layer=F, prio=4, clr=0.25, guard=True, polys=[rect(253.6, 16.6, 258.4, 21.3)]),
            dict(net="+12V_AUX_B", layer=F, prio=1, clr=0.25, guard=True, polys=[
                rect(294.2, 34.6, 297.3, 36.6),
                rect(292.0, 36.5, 300.0, 42.2)]),
            dict(net="+3V3_A", layer=F, prio=3, clr=0.25, polys=[rect(265.9, 19.9, 268.9, 26.6), rect(268.7, 22.6, 273.2, 26.6)], guard=True),
            dict(net="+12V_FAN_RAW", layer=F, prio=3, clr=0.25, guard=True, polys=[
                rect(275.0, 38.2, 283.6, 41.2)]),
            dict(net="+12V_FAN", layer=F, prio=3, clr=0.25, guard=True, polys=[
                rect(265.8, 37.2, 272.2, 47.4), rect(262.0, 45.4, 266.0, 52.0)]),
            # Compact guarded L1 +3V3_SFP0/1 pad-uniting bars at J_SFP01 A15/A16 & B15/B16 (datum A at X=3.2)
            dict(net="+3V3_SFP0", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(41.9, 11.50, 43.8, 12.85)]),
            dict(net="+3V3_SFP1", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(41.9, 25.75, 43.8, 27.10)]),
            # Compact guarded L1 +3V3_CLK_A bar uniting Y_CLK pins 1 & 6
            dict(net="+3V3_CLK_A", layer=F, prio=3, clr=0.18, guard=True, polys=[
                rect(40.1, 41.8, 41.9, 47.3)]),
            # Compact guarded L1 +3V3_A bars uniting +3V3_A pin groups (2/4, 12..18, 70..74) on TE 1-2199230-6 J_M2_0 & J_M2_1
            dict(net="+3V3_A", layer=F, prio=3, clr=0.16, guard=True, polys=[
                rect(240.85, 67.35, 241.65, 69.45), rect(243.35, 67.35, 245.15, 69.45), rect(257.85, 67.35, 259.15, 69.45)]),
            dict(net="+3V3_A", layer=F, prio=3, clr=0.16, guard=True, polys=[
                rect(273.85, 67.35, 274.65, 69.45), rect(276.35, 67.35, 278.15, 69.45), rect(290.85, 67.35, 292.15, 69.45)]),
            # ---- L4: +5V0 confined to VSYS_5V0 pad band (Y=17.5..26.2) + narrow inductor/bulk tongues -> solid L4 GND under L3! ----
            dict(net="+5V0_M0", layer=L4, prio=2, clr=0.22, stitch=True, guard=True, polys=[
                rect(67.0, 17.5, 143.0, 26.2), rect(109.5, 8.1, 113.5, 17.7), rect(135.8, 11.8, 139.0, 17.7),
                rect(142.8, 18.8, 150.6, 52.6)]),
            dict(net="+5V0_M1", layer=L4, prio=2, clr=0.22, stitch=True, guard=True, polys=[
                rect(153.0, 17.5, 228.0, 26.2), rect(170.5, 8.1, 177.0, 17.7),
                rect(206.2, 11.8, 209.2, 17.7), rect(215.4, 8.2, 219.0, 17.7)]),
            # Solid L4 +3V3_STBY polygon covering MCU/USB/mux bay (stays >=1.0 mm clear of +0V95_SW & HOST_RX/TX!)
            dict(net="+3V3_STBY", layer=L4, prio=2, clr=0.18, stitch=True, guard=True, polys=[
                rect(2.0, 35.5, 33.5, 96.5), rect(33.0, 77.2, 35.2, 92.0)]),
            # +3V3_A widened north highway filling all 5 bays between +5V0 tongues + west SFP/CLK feeder -> <1.2% IR drop!
            dict(net="+3V3_A", layer=L4, prio=2, clr=0.18, stitch=True, guard=True, polys=[
                rect(47.2, 0.8, 274.0, 7.7), rect(47.2, 7.3, 55.2, 42.4),
                rect(47.2, 35.0, 61.8, 46.6), rect(61.5, 35.0, 65.5, 50.55),
                rect(65.6, 7.3, 108.9, 16.9), rect(114.1, 7.3, 135.2, 16.9),
                rect(142.8, 7.3, 152.4, 17.1), rect(153.0, 7.3, 169.9, 16.9),
                rect(177.6, 7.3, 205.6, 16.9), rect(219.6, 7.3, 236.2, 16.9),
                rect(236.0, 0.8, 274.0, 71.0), rect(271.8, 18.0, 295.0, 71.0)]),
            # Clean L4 +12V_SLOT_PROT (covers U_EFUSE_SLOT, U_SW_3V3, U_SW_0V95 & C_SW095_IN0..2!) and +3V3_SW spines
            dict(net="+12V_SLOT_PROT", layer=L4, prio=3, clr=0.20, stitch=True, guard=True, polys=[
                rect(56.0, 7.8, 61.3, 31.0)]),
            dict(net="+3V3_SW", layer=L4, prio=3, clr=0.18, stitch=True, guard=True, polys=[
                rect(61.9, 13.5, 65.0, 34.2)]),
            dict(net="+0V95_SW", layer=L4, prio=3, clr=0.15, stitch=True, guard=True, polys=[
                rect(36.0, 20.5, 46.6, 55.5),
                rect(34.5, 55.0, 45.5, 76.0), rect(45.3, 63.0, 50.0, 73.0)]),
            dict(net="+3V3_CLK_A", layer=L4, prio=2, clr=0.18, stitch=True, guard=True, polys=[
                rect(52.0, 47.2, 61.3, 67.5), rect(61.0, 51.05, 64.5, 67.5)]),
            # ---- L5: 100% solid GND under L6 32 GT/s AXLink (Y=7.0..45.0, X=65..235)! ----
            dict(net="+12V_AUX", layer=L5, prio=3, clr=0.508, guard=True, polys=[rect(275.0, 2.0, 310.5, 33.4)]),
            dict(net="+12V_AUX_A", layer=L5, prio=2, clr=0.30, stitch=True, guard=True, polys=[
                rect(88.2, 1.1, 274.0, 6.5), rect(236.0, 6.3, 274.0, 42.4), rect(273.8, 34.5, 290.6, 42.4)]),
            dict(net="+12V_AUX_B", layer=L5, prio=2, clr=0.508, stitch=True, guard=True, polys=[
                rect(291.8, 34.6, 309.5, 42.6)]),
            dict(net="+12V_FAN", layer=L5, prio=2, clr=0.30, stitch=True, guard=True, polys=[
                rect(261.0, 43.2, 298.0, 53.5)]),
            dict(net="+1V8_SW", layer=L5, prio=3, clr=0.15, stitch=True, guard=True, polys=[
                rect(37.5, 60.5, 55.5, 75.5), rect(52.0, 60.5, 66.5, 66.0), rect(55.5, 26.5, 66.5, 61.0)]),
            dict(net="+0V95_SW", layer=L5, prio=3, clr=0.18, stitch=True, guard=True, polys=[
                rect(37.6, 20.5, 54.8, 63.0)]),
            # Continuous L5 +12V_SLOT corridor (10 mm wide west of U_SW, covers C_SLOT_IN0 & R_EN_SLOT at Y=3..4.5, 0 splits!)
            dict(net="+12V_SLOT", layer=L5, prio=3, clr=0.22, stitch=True, guard=True, polys=[
                rect(40.0, 82.0, 56.0, 100.8), rect(26.5, 82.0, 40.5, 87.0),
                rect(26.5, 6.0, 36.5, 82.5), rect(36.0, 6.0, 55.6, 10.6),
                rect(48.0, 2.0, 55.6, 6.5)]),
            # ---- L8 (1 oz): primary +12V_AUX_A and widened +12V_AUX_B busbars ----
            dict(net="+12V_AUX_A", layer=B, prio=2, clr=0.30, stitch=True, guard=True, polys=[
                rect(88.2, 1.1, 236.0, 8.2), rect(228.0, 8.0, 236.2, 26.0), rect(236.0, 9.4, 262.0, 26.0),
                rect(250.0, 25.8, 290.6, 43.0)]),
            dict(net="+12V_AUX_B", layer=B, prio=2, clr=0.508, stitch=True, guard=True, polys=[
                rect(265.0, 2.0, 286.5, 16.5), rect(285.5, 15.0, 309.5, 42.6)]),
            dict(net="GND", layer=B, prio=3, clr=0.22, polys=[rect(83.6, 9.0, 108.6, 27.0)]),
            dict(net="GND", layer=B, prio=3, clr=0.22, polys=[rect(144.6, 9.0, 169.6, 27.0)]),
        ]
    else:
        z += [
            # ---- L1 ----
            # Main +5V0_M2/M3 horizontal 1 oz bus starts at Y=19.65 (leaves 1.3 mm L1 launch strip south of F.Cu 0201 caps!)
            # guard=True prevents foreign L1 tracks from slicing the 10 A 1 oz +5V0 highway!
            dict(net="+5V0_M2", layer=F, prio=2, clr=0.18, guard=True, polys=[
                rect(166.5, 19.65, 241.0, 25.65), rect(216.2, 7.95, 219.6, 20.0), rect(156.0, 15.9, 167.0, 22.6),
                rect(156.0, 9.0, 159.2, 16.2), rect(163.1, 2.3, 165.7, 20.0)]),
            dict(net="+5V0_M2", layer=F, prio=2, clr=0.18, polys=[rect(158.3, 29.4, 163.7, 32.4)], guard=True),
            dict(net="+5V0_M3", layer=F, prio=2, clr=0.18, guard=True, polys=[
                rect(81.0, 19.65, 153.5, 25.65), rect(145.7, 7.95, 149.1, 20.0), rect(149.0, 2.9, 152.3, 8.4),
                rect(82.4, 2.3, 85.2, 20.0), rect(91.7, 2.3, 94.5, 20.0)]),
            # U_3V3_B (20.0, 59.0, rot=90): VIN pins 2/3/4 face SOUTH (Y=60.2)
            dict(net="+12V_AUX_B", layer=F, prio=3, clr=0.30, guard=True, polys=[rect(17.4, 59.8, 22.8, 64.6)]),
            dict(net="+3V3_B", layer=F, prio=3, clr=0.25, guard=True, polys=[rect(6.4, 56.2, 9.6, 61.8)]),
            # Compact guarded L1 +3V3_B bars uniting +3V3_B pin groups (2/4, 12..18, 70..74) on TE 1-2199230-6 J_M2_2 & J_M2_3 (Y=62)
            dict(net="+3V3_B", layer=F, prio=3, clr=0.16, guard=True, polys=[
                rect(49.85, 65.35, 50.65, 67.45), rect(52.35, 65.35, 54.15, 67.45), rect(66.85, 65.35, 68.15, 67.45)]),
            dict(net="+3V3_B", layer=F, prio=3, clr=0.16, guard=True, polys=[
                rect(25.85, 65.35, 26.65, 67.45), rect(28.35, 65.35, 30.15, 67.45), rect(42.85, 65.35, 44.15, 67.45)]),
            # ---- L4: +5V0 confined to VSYS_5V0 pad band (Y=17.4..26.0) + narrow inductor/bulk tongues ----
            dict(net="+5V0_M2", layer=L4, prio=2, clr=0.22, stitch=True, guard=True, polys=[
                rect(166.0, 17.4, 241.0, 26.0), rect(216.0, 8.0, 219.8, 17.6),
                rect(155.2, 13.8, 166.2, 26.0), rect(163.0, 11.8, 165.8, 17.6), rect(157.4, 25.8, 164.6, 33.4)]),
            dict(net="+5V0_M3", layer=L4, prio=2, clr=0.22, stitch=True, guard=True, polys=[
                rect(80.0, 17.4, 153.6, 26.0), rect(82.2, 11.8, 85.4, 17.6),
                rect(91.5, 11.8, 94.7, 17.6), rect(145.5, 8.0, 149.4, 17.6)]),
            # Unified L4 +3V3_B highway covering U_3V3_B, J_M2_2/3, FL_CLK_B.1, and U_POL_M2/M3.8 directly!
            dict(net="+3V3_B", layer=L4, prio=2, clr=0.18, stitch=True, guard=True, polys=[
                rect(2.0, 52.0, 69.0, 72.0), rect(34.4, 1.0, 51.4, 52.5),
                rect(34.4, 24.4, 54.8, 26.6), rect(34.4, 1.0, 215.2, 7.5),
                rect(95.4, 7.0, 144.8, 16.8), rect(166.5, 7.0, 215.2, 16.8)]),
            # L4 +3V3_CLK_B extended north to Y=18.8 covering C_CLK_B_HF0..3 & notched cleanly around FL_CLK_B.1!
            dict(net="+3V3_CLK_B", layer=L4, prio=2, clr=0.18, stitch=True, guard=True, polys=[
                rect(52.0, 18.8, 66.0, 24.0), rect(55.4, 23.8, 66.0, 32.0), rect(52.0, 27.2, 56.0, 32.0)]),
            # ---- L5: 100% solid GND under L6 32 GT/s AXLink (Y=7.0..45.0, X>=78.0)! ----
            dict(net="+12V_AUX_B", layer=L5, prio=2, clr=0.30, stitch=True, guard=True, polys=[
                rect(2.0, 52.0, 72.0, 84.0), rect(34.4, 8.4, 72.0, 52.2),
                rect(71.8, 8.4, 77.6, 15.0), rect(74.6, 1.1, 77.6, 8.6),
                rect(74.6, 1.1, 219.3, 6.5)]),
            # ---- L8 (1 oz): parallel +12V_AUX_B busbar clearing J_MGMT_INT_B THT pins ----
            dict(net="+12V_AUX_B", layer=B, prio=2, clr=0.30, stitch=True, guard=True, polys=[
                rect(2.0, 52.0, 66.0, 84.0), rect(34.4, 8.4, 66.0, 52.2),
                rect(65.8, 8.4, 77.6, 15.0), rect(74.6, 1.1, 77.6, 8.6),
                rect(74.6, 1.1, 219.3, 8.1)]),
            dict(net="GND", layer=B, prio=3, clr=0.22, polys=[rect(190.1, 9.0, 215.1, 27.0)]),
            dict(net="GND", layer=B, prio=3, clr=0.22, polys=[rect(119.6, 9.0, 144.6, 27.0)]),
        ]
    return z


def via_banks(is_pcb_a: bool) -> list[tuple[str, tuple[float, float, float, float], float, float, float, int]]:
    """(net, rectangle, pitch, pad diameter, drill, minimum count)."""
    b = []
    for som in BOARD_SOMS[is_pcb_a]:
        dx, dy = POL_SHIFT[som]
        v5 = f"+5V0_{som}"
        b += [
            (POL_RAIL[som], (88.9 + dx, 1.45 + dy, 91.5 + dx, 3.65 + dy), 0.95, 0.60, 0.30, 6),
            (v5, (110.4 + dx, 8.9 + dy, 112.6 + dx, 12.1 + dy), 0.75, 0.50, 0.25, 12),
            (v5, (110.2 + dx, 13.2 + dy, 112.7 + dx, 18.8 + dy), 0.80, 0.50, 0.25, 14),
        ]
    if is_pcb_a:
        b += [
            ("+5V0_M0", (136.5, 12.2, 138.3, 16.8), 0.80, 0.50, 0.25, 8),
            # High-current L1<->L4 +5V0_M0 banks right south of L_POL_M0 tongue & in PHY1-PHY2 gap (clear of HF caps & Row A!)
            ("+5V0_M0", (105.0, 20.9, 118.0, 21.9), 1.00, 0.50, 0.25, 12),
            ("+5V0_M0", (145.7, 20.6, 148.5, 22.4), 0.80, 0.50, 0.25, 6),
            ("+5V0_M0", (144.8, 30.4, 149.4, 32.6), 0.80, 0.50, 0.25, 6),
            ("+5V0_M0", (144.8, 49.2, 149.4, 51.4), 0.80, 0.50, 0.25, 6),
            ("+5V0_M1", (174.6, 12.0, 176.4, 16.8), 0.80, 0.50, 0.25, 8),
            # High-current L1<->L4 +5V0_M1 banks right south of L_POL_M1 tongue & in PHY1-PHY2 gap
            ("+5V0_M1", (165.0, 20.9, 176.5, 21.9), 1.00, 0.50, 0.25, 10),
            ("+5V0_M1", (190.0, 20.9, 204.0, 21.9), 1.00, 0.50, 0.25, 12),
            ("+5V0_M1", (206.8, 12.4, 208.6, 16.8), 0.80, 0.50, 0.25, 8),
            ("+5V0_M1", (216.0, 8.6, 218.4, 16.8), 0.80, 0.50, 0.25, 10),
            # Expanded +12V_AUX via banks (30+ vias across U_EFUSE_A & U_EFUSE_B north faces!)
            ("+12V_AUX", (280.8, 27.2, 289.2, 30.5), 0.95, 0.60, 0.30, 14),
            ("+12V_AUX", (291.2, 19.6, 299.6, 30.5), 1.00, 0.60, 0.30, 20),
            # Output banks for U_EFUSE_A (+12V_AUX_A) & U_EFUSE_B (+12V_AUX_B)
            ("+12V_AUX_A", (281.4, 37.2, 290.0, 38.9), 0.85, 0.60, 0.30, 14),
            ("+12V_AUX_B", (292.4, 37.4, 299.6, 41.8), 0.90, 0.60, 0.30, 24),
            # U_3V3_A north VIN feed & +3V3_A output (include POFV bank right on L_3V3_A.2 pad!)
            ("+12V_AUX_A", (254.0, 17.2, 258.0, 19.6), 0.95, 0.60, 0.30, 6),
            ("+3V3_A", (266.5, 20.8, 268.1, 23.2), 0.80, 0.50, 0.25, 4),
            ("+3V3_A", (266.3, 24.2, 272.8, 26.2), 0.80, 0.50, 0.25, 10),
            # +3V3_A west SFP+ feeder under L_SFP0/1 + direct M.2 L1<->L4 via stitches
            ("+3V3_A", (49.0, 11.4, 51.8, 15.2), 0.90, 0.50, 0.25, 4),
            ("+3V3_A", (241.3, 65.8, 244.9, 66.1), 1.15, 0.50, 0.25, 3),
            ("+3V3_A", (274.3, 65.8, 277.9, 66.1), 1.15, 0.50, 0.25, 3),
            # +0V95_SW output at L_SW_0V95.2 + L5<->L4 north, mid, & south overlap bridges (< 1.4% IR drop!)
            ("+0V95_SW", (48.4, 21.2, 51.4, 24.8), 0.85, 0.50, 0.25, 8),
            ("+0V95_SW", (41.0, 21.4, 45.8, 24.8), 0.90, 0.50, 0.25, 4),
            ("+0V95_SW", (39.0, 49.5, 45.5, 52.5), 0.90, 0.50, 0.25, 4),
            ("+0V95_SW", (41.0, 55.6, 44.8, 62.0), 0.85, 0.50, 0.25, 10),
            # +1V8_SW output bank right beside U_SW_1V8 (61.5, 29.8) pin 5
            ("+1V8_SW", (62.4, 27.0, 64.2, 29.4), 0.80, 0.50, 0.25, 4),
            # +12V_SLOT L5 corridor stitches (4 right on J_PCIE pre-routed stubs + 4 at U_EFUSE_SLOT input)
            ("+12V_SLOT", (46.65, 97.6, 47.65, 98.8), 1.00, 0.60, 0.30, 4),
            ("+12V_SLOT", (50.2, 8.2, 53.1, 10.0), 0.95, 0.60, 0.30, 4),
            # +12V_SLOT_PROT L1<->L4 stitches at U_EFUSE_SLOT.6/7/8, U_SW_3V3.5, and U_SW_0V95.2/3/4
            ("+12V_SLOT_PROT", (57.8, 8.2, 59.5, 9.4), 0.85, 0.50, 0.25, 2),
            ("+12V_SLOT_PROT", (56.8, 16.5, 58.6, 17.5), 0.85, 0.50, 0.25, 2),
            ("+12V_SLOT_PROT", (59.2, 24.65, 60.5, 25.25), 0.85, 0.50, 0.25, 1),
            # +3V3_SW L1<->L4 stitches at L_SW_3V3.2 and U_SW_1V8.4
            ("+3V3_SW", (62.6, 13.9, 64.2, 16.1), 0.85, 0.50, 0.25, 2),
            ("+3V3_SW", (63.2, 31.1, 64.3, 32.0), 0.85, 0.50, 0.25, 1),
            # +12V_FAN bank strictly clear of C_FAN_MID.2 (GND) & D_TVS_FAN.2 (GND)
            ("+12V_FAN", (266.2, 43.6, 272.0, 47.0), 0.95, 0.60, 0.30, 8),
        ]
    else:
        b += [
            ("+5V0_M2", (156.4, 14.2, 158.8, 20.2), 0.80, 0.50, 0.25, 10),
            ("+5V0_M2", (163.5, 12.2, 165.3, 16.6), 0.80, 0.50, 0.25, 8),
            ("+5V0_M2", (158.7, 29.8, 163.3, 32.0), 0.80, 0.50, 0.25, 6),
            # High-current L1<->L4 +5V0_M2 bank in PHY1-PHY2 gap & south of L_POL_M2 tongue
            ("+5V0_M2", (202.0, 20.75, 220.0, 21.75), 1.00, 0.50, 0.25, 14),
            ("+5V0_M3", (149.6, 7.7, 151.9, 8.2), 0.80, 0.50, 0.25, 0),
            ("+5V0_M3", (82.8, 12.2, 84.8, 16.8), 0.80, 0.50, 0.25, 8),
            ("+5V0_M3", (92.1, 12.2, 94.1, 16.8), 0.80, 0.50, 0.25, 8),
            # High-current L1<->L4 +5V0_M3 banks south of L_POL_M3 tongue & in PHY1-PHY2 gap
            ("+5V0_M3", (116.0, 20.75, 132.0, 21.75), 1.00, 0.50, 0.25, 12),
            ("+5V0_M3", (145.6, 20.75, 151.0, 21.75), 0.90, 0.50, 0.25, 8),
            # U_3V3_B south VIN bank (4+ 0.60/0.30 mm vias!) + +3V3_B output & M.2 banks
            ("+12V_AUX_B", (18.2, 61.2, 22.0, 64.0), 0.95, 0.60, 0.30, 4),
            ("+3V3_B", (6.8, 56.6, 9.2, 61.4), 0.80, 0.50, 0.25, 8),
            ("+3V3_B", (50.3, 61.8, 53.9, 62.1), 1.15, 0.50, 0.25, 3),
            ("+3V3_B", (26.3, 61.8, 29.9, 62.1), 1.15, 0.50, 0.25, 3),
        ]
    return b


# Foreign vias would cut the 12 V feeders here (confined to Y<=5.0 so J_INT2/J_BRIDGE Row B at Y=7.65..7.80 has full north via fanout!).
VIA_KEEPOUT = {
    True: [(114.0, 2.2, 135.4, 5.0), (185.0, 2.2, 205.6, 5.0)],
    False: [(102.4, 2.1, 123.6, 5.0), (173.0, 2.1, 194.0, 5.0)],
}


def poly_to_rects(pts: list[tuple[float, float]]) -> list[tuple[float, float, float, float]]:
    """Slab decomposition of a rectilinear polygon (sloped edges use their slab midpoint)."""
    ys = sorted({y for _, y in pts})
    out = []
    n = len(pts)
    for y1, y2 in zip(ys, ys[1:]):
        ym = 0.5 * (y1 + y2)
        xs = []
        for i in range(n):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
            if (ya <= ym < yb) or (yb <= ym < ya):
                xs.append(xa + (ym - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        out += [(a, y1, b, y2) for a, b in zip(xs[::2], xs[1::2]) if b - a > 1e-6]
    return out


def zone_rects(zone: dict) -> list[tuple[float, float, float, float]]:
    return [r for p in zone["polys"] for r in poly_to_rects(p)]


def stitch_zones(is_pcb_a: bool) -> list[tuple[str, list[tuple[float, float, float, float]]]]:
    by_net: dict[str, list] = {}
    for z in power_zones(is_pcb_a):
        if z.get("stitch"):
            by_net.setdefault(z["net"], []).extend(zone_rects(z))
    return list(by_net.items())


def add_power_zones(board: pcbnew.BOARD, net_objs: dict, is_pcb_a: bool) -> None:
    for spec in power_zones(is_pcb_a):
        net = net_objs.get(spec["net"])
        if net is None:
            raise RuntimeError(f"power zone net missing on board: {spec['net']}")
        merged = pcbnew.SHAPE_POLY_SET()
        for pts in spec["polys"]:
            one = pcbnew.SHAPE_POLY_SET()
            one.NewOutline()
            for x, y in pts:
                one.Append(MM(x), MM(y))
            merged.BooleanAdd(one)
        if merged.OutlineCount() != 1:
            raise RuntimeError(f"power zone {spec['net']} on layer {spec['layer']} is not one outline")
        z = pcbnew.ZONE(board)
        z.SetLayer(spec["layer"])
        z.SetNet(net)
        z.SetAssignedPriority(spec["prio"])
        z.SetLocalClearance(MM(spec["clr"]))
        z.SetMinThickness(MM(0.102 if spec["net"] in ("+0V95_SW", "+1V8_SW") else 0.15))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetOutline(merged)
        z.thisown = False
        merged.thisown = False
        board.Add(z)


def _pad_rects(board: pcbnew.BOARD) -> list[tuple]:
    out = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            ls = p.GetLayerSet()
            out.append((p.GetNetname(), TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom()),
                        ls.Contains(F), ls.Contains(B), p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)))
    return out


def add_via_banks(board: pcbnew.BOARD, net_objs: dict, is_pcb_a: bool) -> dict[str, int]:
    """Drop the power via banks (via in pad is POFV on this stack). Raises if a bank is too thin."""
    pads = _pad_rects(board)
    vias = [(v.GetNetname(), TO_MM(v.GetPosition().x), TO_MM(v.GetPosition().y), TO_MM(v.GetWidth(F)), TO_MM(v.GetDrill()))
            for v in board.GetTracks() if isinstance(v, pcbnew.PCB_VIA)]
    wins = som_windows(is_pcb_a)
    counts: dict[str, int] = {}
    for idx, (net, (x1, y1, x2, y2), pitch, dia, drill, need) in enumerate(via_banks(is_pcb_a)):
        nx, ny = int((x2 - x1) / pitch + 1e-6) + 1, int((y2 - y1) / pitch + 1e-6) + 1
        ox, oy = x1 + 0.5 * ((x2 - x1) - (nx - 1) * pitch), y1 + 0.5 * ((y2 - y1) - (ny - 1) * pitch)
        got = 0
        for i in range(nx):
            for j in range(ny):
                x, y = round(ox + i * pitch, 3), round(oy + j * pitch, 3)
                ok = True
                for pn, a, c, d, e, _pf, _pb, hole in pads:
                    gap = math.hypot(max(a - x, 0.0, x - d), max(c - y, 0.0, y - e))
                    if (pn != net or hole) and gap < dia / 2 + 0.16:
                        ok = False
                        break
                if ok and any(math.hypot(x - vx, y - vy) < (max(dia, vd) / 2 + vd / 2 + 0.16 if vn != net else 0.5 * (drill + vh) + 0.25)
                              for vn, vx, vy, vd, vh in vias):
                    ok = False
                if ok and any(a - 0.9 < x < c + 0.9 and b - 0.9 < y < d + 0.9 for _n, a, b, c, d in wins):
                    ok = False
                if not ok:
                    continue
                v = pcbnew.PCB_VIA(board)
                v.SetNet(net_objs[net])
                v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetLayerPair(F, B)
                v.SetWidth(MM(dia))
                v.SetDrill(MM(drill))
                v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                board.Add(v)
                vias.append((net, x, y, dia, drill))
                got += 1
        counts[f"{idx}:{net}"] = got
        if got < need:
            raise RuntimeError(f"via bank {net} {(x1, y1, x2, y2)}: only {got} vias, {need} needed")
    return counts


def stamp_windows(lib, grid, cell: float, is_pcb_a: bool) -> None:
    """Hard router obstacle on all layers: 0.508 mm copper-to-edge plus half a track or via."""
    for _n, x1, y1, x2, y2 in som_windows(is_pcb_a):
        for layer in range(6):
            lib.grid_stamp_rect(grid, layer, x1, y1, x2, y2, 0.62, cell, 0, 0, 1)
        lib.grid_stamp_rect(grid, 0, x1, y1, x2, y2, 0.78, cell, 0, 1, 1)


def stamp_power(lib, grid, cell: float, is_pcb_a: bool, board: pcbnew.BOARD, net_id_map: dict[str, int]) -> int:
    """Keep foreign tracks out of the guarded power copper.

    Inner and L8 copper is blocked for every track. L1 copper is reserved for its own
    net, except near foreign pads, which still need room for their escape.
    """
    for r in VIA_KEEPOUT[is_pcb_a]:
        lib.grid_stamp_rect(grid, 0, *r, 0.0, cell, 0, 1, 1)
    front = [(n, a, b, c, d) for n, a, b, c, d, pf, _pb, _h in _pad_rects(board) if pf]
    tiles = 0
    for z in power_zones(is_pcb_a):
        if not z.get("guard"):
            continue
        nid = net_id_map.get(z["net"])
        if z["layer"] != F:
            # L8 (B.Cu) & L4/L5: stamp with net_id so same-net aux_stitch vias & same-net traces remain legal!
            stamp_nid = nid if (nid is not None and z["layer"] in (L4, L5, B)) else 0
            for r in zone_rects(z):
                lib.grid_stamp_rect(grid, GRID_LAYER[z["layer"]], *r, 0.15, cell, stamp_nid, 0, 1)
            continue
        if nid is None:
            continue
        is_pol_pour = z["net"].startswith("SW_M") or z["net"].endswith(("_F", "_FUSE"))
        for x1, y1, x2, y2 in zone_rects(z):
            if is_pol_pour:
                # Prevent foreign vias from punching through & splitting SW_M* / *_F / *_FUSE PoL pours!
                lib.grid_stamp_rect(grid, 0, x1, y1, x2, y2, 0.15, cell, nid, 1, 1)
            near = [p for p in front if p[0] != z["net"] and p[1] < x2 + 1 and p[3] > x1 - 1 and p[2] < y2 + 1 and p[4] > y1 - 1]
            nx, ny = max(1, round((x2 - x1) / 0.5)), max(1, round((y2 - y1) / 0.5))
            sx, sy = (x2 - x1) / nx, (y2 - y1) / ny
            for i in range(nx):
                for j in range(ny):
                    a, b = x1 + i * sx, y1 + j * sy
                    if any(math.hypot(max(p[1] - a - sx, 0.0, a - p[3]), max(p[2] - b - sy, 0.0, b - p[4])) < 0.6 for p in near):
                        continue
                    lib.grid_stamp_rect(grid, 0, a, b, a + sx, b + sy, 0.0, cell, nid, 0, 1)
                    tiles += 1
    if is_pcb_a:
        # Keep foreign L8 tracks out of J_SFP01 B.Cu CHASSIS_GND shield zone (leaving SFP signal bay 33.2..43.8 open)
        cnid = net_id_map.get("CHASSIS_GND", 0)
        if cnid:
            for r in ((1.0, 3.6, 33.0, 35.2), (33.0, 3.6, 46.2, 7.2), (33.0, 31.8, 46.2, 35.2), (43.9, 7.2, 46.2, 31.8)):
                lib.grid_stamp_rect(grid, GRID_LAYER[B], *r, 0.20, cell, cnid, 0, 1)
    return tiles
