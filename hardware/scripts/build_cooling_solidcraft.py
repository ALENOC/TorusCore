#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate parametric SolidCraft v0.47.0 3D CAD assemblies for TorusCore-A4 Rev. 1.7.

Rev. 1.7 D-35 cooling & sealed aero duct assembly:
  - Central C1100 Cu VC (2x 1.20 mm plates) + 44x 13.40 mm x 0.15 mm skived/zipper fins
    (15.80 mm total core Z = 8.34..24.14 mm, shrunk 17.5x8.6x3.60 mm deep pockets only, 0 shallow pockets)
  - Official 3106B A256S SOM Z-stack (1.013 mm socket, 1.600 mm SOM PCB, 3.967 mm SoC, 0.120 mm PTM7950 TIM)
    -> Z_PCBB = 30.84..32.48 mm, Al_Backplate_B = 32.54..33.88 mm (<= 34.79 mm CEM, +0.91 mm margin)
  - Bracket with a vent grille (holes from docs/calc/thermal_a4.py, same as the flow model)
  - Bridge PCB TorusBridge_A4 with its eight sockets, and the windows it needs in both backplates
  - Real connector envelopes & bracket cutouts:
    1x2 SFP+ cage UMAX7212401 (9.80 mm H, 29.70x10.40 bezel cut), GCT USB4105-GF-A,
    4x TE 1-2199230-6 M.2 Key-M 2230 + Wurth 9774025243R standoffs, dual J_FAN0/1 headers
  - Dual-slot PCIe CEM I/O bracket: 38.74 mm wide, 112.93 mm flat, 0.86 mm sheet,
    chassis ear 11.43 mm with two 4.42 mm screw holes, bottom tongue into the slot
  - 100% sealed aero duct per aero_duct_mechanical_spec.md:
    DualSlot_Bracket_Shroud + EPDM perimeter seals, Intake_Plenum_Shroud (dual San Ace 40
    9GA0412P3J01 40x40x28 mm fans with frame, 32 mm mounting holes, hub and 7 blades,
    3-stage bellmouth, Z_B4_KO canopy, anti-swirl splitter, convergent floor/roof guides),
    Exhaust_Nozzle_Duct (ramped roof and wider bay up to the grille + dedicated SW_HS cooling sub-duct)

Outputs in hardware/mechanical/:
  - toruscore_a4_cooling.{json,sc,step}        (cooling hardware + ref electronics envelope)
  - toruscore_a4_full_assembly.{json,sc,step}  (cooling hardware + REAL full-component KiCad PCBs)

Also runs native SolidCraft B-Rep verification:
  - inspect.interference
  - assembly.mass_properties

Coordinate convention (right-handed mm):
  +X: PCIe bracket (0.0) -> card tail (312.0)
  +Y: PCIe bottom edge (0.0) -> top edge with the bridge fingers (111.15)  [Y_mech = 111.15 - Y_kicad]
  +Z: PCB-A secondary face (0.0) -> PCB-A primary (1.64) -> Central VC HS (8.34..24.14)
      -> PCB-B (30.84..32.48) -> Backplate_PCB_B outer face (33.88 <= 34.79 CEM)
"""

import argparse
import gzip
import json
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs" / "calc"))

from thermal_a4 import VENT_CORNER_R_MM, vent_holes  # noqa: E402

MECH_DIR = ROOT / "hardware" / "mechanical"
PCBA_STEP = ROOT / "hardware" / "TorusCore_A4_Base" / "TorusCore_A4_Base.step"
PCBB_STEP = ROOT / "hardware" / "TorusCore_A4_Mezz" / "TorusCore_A4_Mezz.step"
SOM_STEP = ROOT / "hardware" / "libraries" / "TorusCore_A4.3dshapes" / "Axera_A256S_Official_3106B.step"
SOM_STEP_X, SOM_STEP_Y, SOM_STEP_Z = 18.297, 60.979, 2.650  # origin of the Axera model from the lower left module corner and the board
BRIDGE_STEP = ROOT / "hardware" / "TorusBridge_A4" / "TorusBridge_A4.step"
SCRATCH_RENDER = pathlib.Path(tempfile.gettempdir()) / "tca4" / "cooling_renders"

# Locked dimensions (PCIe CEM 4.0/5.0/5.1 x16, thermal_a4.py, official 3106B STEP)
PCB_A_L = 312.00
PCB_A_W = 111.15
PCB_A_T = 1.640  # 1.57 mm nominal dielectric + 0.07 mm outer Cu/mask in KiCad STEP

PCB_B_X0 = 63.00
PCB_B_Y0 = 13.00
PCB_B_L = 245.00
PCB_B_W = 98.00
PCB_B_T = 1.640
# Z_B4_KO cutout clearing J_PWR_AUX (12V-2x6)
PCB_B_KO_X0 = PCB_B_X0 + 212.00  # 275.00
PCB_B_KO_Y0 = 60.00              # 111.00 - 51.00

SOM_SIZE = 78.00
SOM_SOCK_H = 1.013   # Official 3106B STEP socket height (owner-approved carrier windows clear bottom DRAM)
SOM_PCB_T = 1.600
SOC_H = 3.967        # Official 3106B STEP AX8860P top above SOM top
SOC_TIM = 0.120      # Compressed PTM7950 TIM
SOC_W = 35.00
IND_695_H = 6.950    # Official 3106B STEP DRMOS riser inductors L1/L2 (only tall parts > SoC!)

# Z-stack exact planes (synced 1:1 with docs/calc/thermal_a4.py Rev. 1.6 D-29)
Z_BP_A_BOT = -2.550
Z_LINER_A_BOT = -1.550
Z_PCBA_BOT = 0.000
Z_PCBA_TOP = PCB_A_T                                        # 1.640
Z_SOM_A_BOT = Z_PCBA_TOP + SOM_SOCK_H                       # 2.653
Z_SOM_A_TOP = Z_SOM_A_BOT + SOM_PCB_T                       # 4.253
Z_HS_BOT = Z_SOM_A_TOP + SOC_H + SOC_TIM                    # 8.340
Z_VC_T = 1.200
Z_FIN_H = 13.400
Z_HS_H = 2.0 * Z_VC_T + Z_FIN_H                             # 15.800
Z_HS_TOP = Z_HS_BOT + Z_HS_H                                # 24.140
Z_SOM_B_BOT = Z_HS_TOP + SOC_TIM + SOC_H                    # 28.227
Z_SOM_B_TOP = Z_SOM_B_BOT + SOM_PCB_T                       # 29.827
Z_PCBB_BOT = Z_SOM_B_TOP + SOM_SOCK_H                       # 30.840
Z_PCBB_TOP = Z_PCBB_BOT + PCB_B_T                           # 32.480
Z_BP_B_GAP = 0.060
Z_BP_B_T = 1.340                                            # 1.400 incl. 0.060 gap -> 33.880 mm
Z_BP_B_TOP = Z_PCBB_TOP + Z_BP_B_GAP + Z_BP_B_T             # 33.880 (<= 34.79 CEM, +0.910 mm margin!)

# Central vapor-chamber + zipper/skived C1100 Cu fin core (Rev. 1.6 D-29: 44x 0.15 mm x 13.40 mm)
HS_X0 = 59.00
HS_L = 176.00
HS_Y0 = 13.80   # Clears PCIe CEM 12.75 mm bottom step (Y_kicad = 98.40) by 1.05 mm
HS_W = 80.00    # Y_mech = 13.80..93.80 / Y_kicad = 17.35..97.35 (clears the bridge fingers and sockets)
FIN_N = 44
FIN_T = 0.150
FIN_PITCH = (HS_W - FIN_N * FIN_T) / (FIN_N - 1) + FIN_T    # 1.857 mm pitch (1.707 mm gap, laminar quiet core)
POCKET_DEEP = 3.600
POCKET_WALL = 0.800

# Exact coaxial SOM positions (X0, Y0 in mechanical coords, matching build_pcbs.py to 0.000 mm!)
SOM_A = [("M0", 65.00, 14.00), ("M1", 151.00, 14.00)]
SOM_B = [("M2", 65.00, 14.00), ("M3", 151.00, 14.00)]

# SOM internal local coords from official 3106B STEP audit (origin = SOM bottom-left)
SOC_LX, SOC_LY = 21.86, 13.34
IND695_L = [(6.94, 60.67, 5.30, 5.50), (16.08, 60.67, 5.30, 5.50)]
# Shrunk deep pocket ONLY (17.5 x 8.6 mm clearing 6.94..21.38 x 60.67..66.17 by >=1.5 mm; 0 shallow pockets!)
P_DEEP_LOCAL = (5.40, 59.10, 17.50, 8.60)
# Mirrored X for PCB-B SOMs (MECH-1: flipped 180 deg face-down -> opposing pockets do not overlap!)
P_DEEP_LOCAL_B = (SOM_SIZE - P_DEEP_LOCAL[0] - P_DEEP_LOCAL[2], P_DEEP_LOCAL[1], P_DEEP_LOCAL[2], P_DEEP_LOCAL[3])

# Coaxial conductive 0V bosses inside Central_VC_Heatsink (matching pcba_bosses & pcbb_bosses in build_pcbs.py)
BOSS_0V_COORDS = [(147.0, 17.65), (147.0, 66.15), (233.0, 17.65), (233.0, 67.15)]

# Through-hole pin rows on PCB-A in mechanical coordinates: name, X min, X max, Y min, Y max (from the routed board)
THT_TAILS_A = [
    ("J_FAN1", 274.80, 282.42, 63.15, 63.15),
    ("J_FAN0", 288.20, 295.82, 63.15, 63.15),
    ("J_PWR_INT", 268.50, 274.50, 101.15, 108.45),   # with the peg, open to the top edge
    ("J_PWR_AUX", 289.00, 304.00, 99.23, 108.00),    # with the two pegs at Y = 106.55, open to the top edge
    ("J_SW_JTAG", 31.00, 31.00, 53.45, 66.15),
]
# Bridge PCB (Rev. 1.7): four stations on the top edge of each board, one TE 2327679-1 socket per station and board
BRIDGE_X = (77.0, 125.25, 195.0, 244.0)
BRIDGE_Y0 = PCB_A_W + 0.47          # lower face of the bridge: SFF seating plane 3.17 mm above the finger tips
BRIDGE_BOX = (60.0, -3.58, 200.0, 39.64, 1.60)  # x0, z0, length, width, thickness: 1.0 mm narrower than the slot pitch, so two cards fit side by side
BRIDGE_Z_ORIGIN = 36.56              # card z of the KiCad origin of the bridge (y runs towards PCB-A)
SOCKET_L, SOCKET_W, SOCKET_H = 24.03, 6.15, 9.25
# Through windows of the PCB-B backplate: name, X, Y, length, width
BP_B_WINDOWS = [
    ("PWR", 262.30, 98.80, 12.90, 12.40),   # pin tails of J_PWR_INT_B, open to the top edge
    ("CAP_L", 72.70, 89.00, 18.60, 2.40),
    ("CAP_R", 189.20, 89.00, 18.60, 2.40),
]
# Official 3106B STEP socket alignment post tips on PCB-B (mech coords: X=308-Xk, Y=111-Yk)
PCBB_SOM_POSTS = [
    (226.36, 73.28), (190.50, 87.68), (153.64, 73.28),
    (140.36, 73.28), (104.50, 87.68), (67.64, 73.28),
]


def box_cmd(name: str, x: float, y: float, z: float, dx: float, dy: float, dz: float,
            op: str = "new", targets: list[str] | None = None) -> dict:
    p: dict = {
        "length": round(dx, 3),
        "width": round(dy, 3),
        "height": round(dz, 3),
        "corner": [round(x, 3), round(y, 3), round(z, 3)],
        "operation": op,
    }
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.box", "params": p}


def cyl_cmd(name: str, x: float, y: float, z: float, r: float, h: float,
            axis: str = "Z", op: str = "new", targets: list[str] | None = None) -> dict:
    p: dict = {
        "radius": round(r, 3),
        "height": round(h, 3),
        "base": [round(x, 3), round(y, 3), round(z, 3)],
        "axis": axis,
        "operation": op,
    }
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.cylinder", "params": p}


def prism_cmds(name: str, y0: float, y1: float, pts: list[tuple[float, float]]) -> list[dict]:
    """Body with an (x, z) outline, from y0 to y1."""
    return [
        {"command": "sketch.create", "params": {"plane": {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, "name": f"{name}_Sk"}},
        {"command": "sketch.line", "params": {"points": [[round(x, 3), round(z, 3)] for x, z in pts], "closed": True}},
        {"command": "sketch.finish", "params": {}},
        {"command": "solid.extrude", "params": {"sketch": f"{name}_Sk", "distance": round(y1 - y0, 3), "operation": "new", "body_name": name, "name": name}},
    ]


# Dual-slot PCIe CEM I/O bracket (PCI-SIG CEM Fig. 73): sheet 0.86 mm, width 38.74 mm,
# flat height 112.93 mm, chassis ear 11.43 mm, two 4.42 mm screw holes.
BRK_T = 0.86
BRK_W = 38.74
BRK_H = 112.93
# Face top sits just above the 111.15 mm card, so the chassis ear clears PCB-A.
BRK_Y0 = 111.30 - BRK_H  # -1.63
BRK_Z0 = -3.955
BRK_X0 = -1.50
BRK_EAR = 11.43

# San Ace 40 9GA0412P3J01: 40 x 40 x 28 mm, mounting holes 32 mm, 4 x 3.5 mm.
FAN_X0 = 313.00
FAN_T = 28.00
FAN_S = 40.00
FAN_HOLE_PITCH = 32.00
FAN_HOLE_R = 1.75
FAN_BORE_R = 18.00
FAN_HUB_R = 9.60


def bracket_commands() -> list[dict]:
    """Face plate, chassis ear with screw holes, and bottom tongue, as one body."""
    cmds: list[dict] = []
    cmds.append(box_cmd("PCIe_DualSlot_Bracket", BRK_X0, BRK_Y0, BRK_Z0, BRK_T, BRK_H, BRK_W))
    # The ear points away from the card, over the screw shelf on the outer side of the case
    cmds.append(box_cmd("Bracket_Ear", BRK_X0 + BRK_T - BRK_EAR, BRK_Y0 + BRK_H, BRK_Z0, BRK_EAR, BRK_T, BRK_W,
                        op="join", targets=["PCIe_DualSlot_Bracket"]))
    cmds.append(box_cmd("Bracket_Tongue", BRK_X0, BRK_Y0 - 3.18, BRK_Z0 + BRK_W / 2.0 - 6.0,
                        BRK_T, 3.18, 12.0, op="join", targets=["PCIe_DualSlot_Bracket"]))
    # Chassis screws through the ear (axis Y).
    y_hole = BRK_Y0 + BRK_H - 0.20
    for i, zc in enumerate((BRK_Z0 + BRK_W * 0.28, BRK_Z0 + BRK_W * 0.72)):
        cmds.append(cyl_cmd(f"Bracket_Screw_{i}", BRK_X0 + BRK_T - BRK_EAR * 0.55, y_hole, zc,
                            2.21, BRK_T + 0.40, axis="Y", op="cut",
                            targets=["PCIe_DualSlot_Bracket"]))
    return cmds


# Fixing of each A256S module (Rev. 1.7): the socket is a compression connector, so five M2.5 screws hold the stack together.
# Holes of the module (local x, y from its lower left corner): three through the socket, two on the opposite side.
SOM_HOLES = [(2.64, 66.50), (39.00, 66.50), (75.36, 66.50), (3.50, 3.50), (74.50, 3.50)]
SOM_POSTS = [(2.64, 59.30), (38.50, 73.70), (75.36, 59.30)]     # guide posts of the socket
SOM_BACK_CAPS = [(22.0, 64.9), (66.4, 64.9)]                           # 0402 pairs behind the socket, 3.4 x 3.4 mm relief
SOCKET_BOX = (0.0, 57.98, 78.0, 17.0, 1.0)                             # TE 2513069-1 housing: local x, y, size, height
SCREW_L, SCREW_HEAD_D, SCREW_HEAD_H = 6.0, 5.0, 2.1                    # ISO 7045 M2.5 x 6


def som_fixings() -> list[tuple[str, str, float, float, bool]]:
    """All screw positions: side, name, x, y, and True where the socket does not fill the gap."""
    out = []
    for side, soms in (("A", SOM_A), ("B", SOM_B)):
        for label, sx, sy in soms:
            for k, (hx, hy) in enumerate(SOM_HOLES):
                out.append((side, f"{label}_{k}", sx + (hx if side == "A" else SOM_SIZE - hx), sy + hy, k > 2))
    return out


def fixing_commands() -> list[dict]:
    """Screws, threaded standoffs, spacers, and the support bars behind the two sockets of PCB-A."""
    cmds: list[dict] = [{"command": "component.create", "params": {"name": "Module_Fixings", "parent": 0, "activate": True}}]
    steel, film = [], []
    for side, nm, x, y, spacer in som_fixings():
        up = side == "A"
        z_head = Z_SOM_A_TOP if up else Z_SOM_B_BOT
        names = {k: f"{k}_{nm}" for k in ("M25_Head", "M25_Shank", "Standoff", "Spacer", "Film")}
        cmds.append(cyl_cmd(names["M25_Head"], x, y, z_head if up else z_head - SCREW_HEAD_H, SCREW_HEAD_D / 2, SCREW_HEAD_H))
        cmds.append(cyl_cmd(f"M25_Drive_{nm}", x, y, z_head + 1.0 if up else z_head - SCREW_HEAD_H - 0.1, 0.75, 1.2,
                            op="cut", targets=[names["M25_Head"]]))
        cmds.append(cyl_cmd(names["M25_Shank"], x, y, z_head - SCREW_L if up else z_head, 1.25, SCREW_L))
        z0, z1 = (Z_BP_A_BOT, Z_PCBA_BOT - 0.12) if up else (Z_PCBB_TOP + Z_BP_B_GAP, Z_BP_B_TOP)
        cmds.append(cyl_cmd(names["Standoff"], x, y, z0, 2.45, z1 - z0))
        cmds.append(cyl_cmd(f"Standoff_Bore_{nm}", x, y, z0 - 0.1, 1.27, z1 - z0 + 0.2, op="cut", targets=[names["Standoff"]]))
        steel += [names["M25_Head"], names["M25_Shank"], names["Standoff"]]
        if up:
            cmds.append(cyl_cmd(names["Film"], x, y, -0.11, 2.45, 0.10))
            cmds.append(cyl_cmd(f"Film_Bore_{nm}", x, y, -0.2, 1.35, 0.3, op="cut", targets=[names["Film"]]))
            film.append(names["Film"])
        if spacer:
            zs = Z_PCBA_TOP if up else Z_SOM_B_TOP
            cmds.append(cyl_cmd(names["Spacer"], x, y, zs + 0.005, 2.45, 1.0))
            cmds.append(cyl_cmd(f"Spacer_Bore_{nm}", x, y, zs - 0.1, 1.35, 1.2, op="cut", targets=[names["Spacer"]]))
            steel.append(names["Spacer"])
    bars = []
    for label, sx, sy in SOM_A:
        nm = f"Socket_Support_{label}"
        bars.append(nm)
        cmds.append(box_cmd(nm, sx + 0.5, sy + 58.5, Z_LINER_A_BOT + 0.11, 77.0, 16.0, Z_PCBA_BOT - 0.12 - (Z_LINER_A_BOT + 0.11)))
        cmds.append(box_cmd(f"{nm}_Film", sx + 0.5, sy + 58.5, -0.11, 77.0, 16.0, 0.10))
        film.append(f"{nm}_Film")
        for body in (nm, f"{nm}_Film"):
            for k, (hx, hy) in enumerate(SOM_HOLES[:3]):
                cmds.append(cyl_cmd(f"{body}_H{k}", sx + hx, sy + hy, -2.0, 2.60, 2.5, op="cut", targets=[body]))
            for k, (hx, hy) in enumerate(SOM_POSTS):
                cmds.append(cyl_cmd(f"{body}_P{k}", sx + hx, sy + hy, -2.0, 1.60, 2.5, op="cut", targets=[body]))
            for k, (hx, hy) in enumerate(SOM_BACK_CAPS):
                cmds.append(box_cmd(f"{body}_C{k}", sx + hx, sy + hy, -2.0, 3.40, 3.40, 2.5, op="cut", targets=[body]))
    cmds.append({"command": "material.assign", "params": {"bodies": steel, "material": "Steel_Zinc"}})
    cmds.append({"command": "material.assign", "params": {"bodies": bars, "material": "Aluminum_6061_T6"}})
    cmds.append({"command": "material.assign", "params": {"bodies": film, "material": "Kapton_Liner"}})
    return cmds


# Memory of each module: four LPDDR5X packages (12.4 x 15.0 mm) on each side of the module, at the same places. Local centres:
RAM_XY = [(14.48, 20.87), (14.48, 40.82), (64.23, 20.87), (64.23, 40.82)]
RAM_L, RAM_W = 12.40, 15.00
RAM_TOP_H, RAM_BOT_H = 1.067, 1.062          # height over the two faces of the module
PED_VC_H, PED_A_H, PED_B_H = 2.150, 2.380, 0.890   # raised metal: heatsink, backplate A, backplate B (docs/calc/thermal_a4.py)
# Openings of the carriers under each module (local x0, y0, x1, y1), as routed on PCB-A. PCB-B is the mirror image.
WINDOWS = [(7.68, 12.77, 21.28, 28.97), (7.68, 32.72, 21.28, 48.92), (57.43, 12.77, 71.03, 28.97), (57.43, 32.72, 71.03, 48.92),
           (24.69, 16.50, 35.69, 21.71), (24.69, 40.00, 35.69, 45.24), (43.15, 16.50, 54.15, 21.71), (43.15, 40.00, 54.15, 45.24),
           (38.78, 47.79, 41.58, 51.99), (44.66, 1.97, 53.86, 9.17)]


def modules() -> list[tuple[str, float, float, bool]]:
    return [(n, x, y, True) for n, x, y in SOM_A] + [(n, x, y, False) for n, x, y in SOM_B]


def local_x(x: float, dx: float, up: bool) -> float:
    """Lower x of a box of length dx whose local lower corner is x. Modules of PCB-B are mirrored."""
    return x if up else SOM_SIZE - x - dx


def pedestals(where: str) -> list[dict]:
    """Raised areas that reach the memory packages: on the heatsink ("vc") or through the carrier windows on a backplate ("A", "B")."""
    cmds = []
    for label, sx, sy, up in modules():
        for k, (cx, cy) in enumerate(RAM_XY):
            if where == "vc":
                dx, dy, h = 11.5, 14.0, PED_VC_H
                z, body = (Z_HS_BOT - h, "VC_Bot_Plate") if up else (Z_HS_TOP, "VC_Top_Plate")
            elif (where == "A") == up:
                dx, dy, h = 11.0, 14.0, PED_A_H if up else PED_B_H
                z, body = (Z_BP_A_BOT + 1.0, "Al_Backplate_A") if up else (Z_PCBB_TOP + Z_BP_B_GAP - h, "Al_Backplate_B")
            else:
                continue
            cmds.append(box_cmd(f"RAM_Pedestal_{where}_{label}_{k}", sx + local_x(cx - dx / 2, dx, up), sy + cy - dy / 2, z, dx, dy, h, op="join", targets=[body]))
    return cmds


def interface_commands() -> list[dict]:
    """Thermal pads on all 32 memory packages, thermal compound on the four processors."""
    cmds: list[dict] = [{"command": "component.create", "params": {"name": "Thermal_Interfaces", "parent": 0, "activate": True}}]
    pads, paste = [], []
    for label, sx, sy, up in modules():
        for k, (cx, cy) in enumerate(RAM_XY):
            x, y = sx + local_x(cx - 6.0, 12.0, up), sy + cy - 7.25
            z_ram, z_ped = (Z_SOM_A_TOP + RAM_TOP_H, Z_HS_BOT - PED_VC_H) if up else (Z_HS_TOP + PED_VC_H, Z_SOM_B_BOT - RAM_TOP_H)
            pads.append(f"Pad_RAM_{label}_{k}_In")
            cmds.append(box_cmd(pads[-1], x, y, z_ram + 0.005, 12.0, 14.5, z_ped - z_ram - 0.01))
            z0, z1 = (Z_BP_A_BOT + 1.0 + PED_A_H, Z_SOM_A_BOT - RAM_BOT_H) if up else (Z_SOM_B_TOP + RAM_BOT_H, Z_PCBB_TOP + Z_BP_B_GAP - PED_B_H)
            pads.append(f"Pad_RAM_{label}_{k}_Out")
            cmds.append(box_cmd(pads[-1], x, y, z0 + 0.005, 12.0, 14.5, z1 - z0 - 0.01))
        paste.append(f"TIM_SoC_{label}")
        cmds.append(box_cmd(paste[-1], sx + local_x(SOC_LX + 0.5, SOC_W - 1.0, up), sy + SOC_LY + 0.5, (Z_SOM_A_TOP + SOC_H if up else Z_HS_TOP) + 0.005, SOC_W - 1.0, SOC_W - 1.0, SOC_TIM - 0.01))
    cmds.append({"command": "material.assign", "params": {"bodies": pads, "material": "Thermal_Pad"}})
    cmds.append({"command": "material.assign", "params": {"bodies": paste, "material": "Thermal_Compound"}})
    return cmds


# Small heatsinks on the four M.2 2230 drives: the base passes through the duct wall, the fins stand in the fresh air behind the fans.
# Name, centre x, lower y of the base, True on PCB-A
SSD_HS = [("0", 250.0, 18.40, True), ("1", 283.0, 18.40, True), ("2", 249.0, 20.25, False), ("3", 273.0, 20.25, False)]
SSD_BASE_X, SSD_BASE_Y, SSD_FINS, SSD_FIN_H, SSD_FIN_T = 20.0, 25.0, 7, 5.5, 0.5
SSD_CHIP_H = 4.30                            # drive over the carrier, from the model of connector and drive


def ssd_box(name: str, x: float, y: float, z: float, dx: float, dy: float, dz: float, up: bool, **kw) -> dict:
    """Box given for PCB-A. On PCB-B it is mirrored about the middle plane between the two boards."""
    return box_cmd(name, x, y, z if up else Z_PCBA_TOP + Z_PCBB_BOT - z - dz, dx, dy, dz, **kw)


def ssd_heatsink_commands() -> list[dict]:
    cmds: list[dict] = [{"command": "component.create", "params": {"name": "SSD_Heatsinks", "parent": 0, "activate": True}}]
    metal, pads = [], []
    z_floor, z_top, z_chip = Z_HS_BOT, Z_HS_BOT + Z_VC_T, Z_PCBA_TOP + SSD_CHIP_H
    z_base = z_chip + 1.25                   # 1.5 mm soft pad pressed to 1.25 mm on a 1.0 mm tall chip, 0.75 mm on a 1.5 mm chip
    for n, cx, y, up in SSD_HS:
        nm, wall = f"SSD_Heatsink_{n}", "Plenum_Floor_BotCh" if up else "Plenum_Roof_BotCh"
        x = cx - SSD_BASE_X / 2
        cmds.append(ssd_box(f"Cut_{nm}", x - 0.2, y - 0.2, z_floor - 0.1, SSD_BASE_X + 0.4, SSD_BASE_Y + 0.4, Z_VC_T + 0.2, up, op="cut", targets=[wall]))
        cmds.append(ssd_box(nm, x, y, z_base, SSD_BASE_X, SSD_BASE_Y, z_top + 0.01 - z_base, up))
        cmds.append(ssd_box(f"{nm}_Flange", x - 1.0, y - 1.0, z_top + 0.01, SSD_BASE_X + 2.0, SSD_BASE_Y + 2.0, 0.5, up, op="join", targets=[nm]))
        pitch = (SSD_BASE_Y - SSD_FIN_T) / (SSD_FINS - 1)
        for k in range(SSD_FINS):
            cmds.append(ssd_box(f"{nm}_Fin{k}", x, y + k * pitch, z_top + 0.51, SSD_BASE_X, SSD_FIN_T, SSD_FIN_H, up, op="join", targets=[nm]))
        cmds.append(ssd_box(f"Pad_SSD_{n}", x + 1.0, y + 0.5, z_chip + 0.015, SSD_BASE_X - 2.0, SSD_BASE_Y - 1.0, z_base - z_chip - 0.02, up))
        metal.append(nm)
        pads.append(f"Pad_SSD_{n}")
    cmds.append({"command": "material.assign", "params": {"bodies": metal, "material": "Aluminum_6061_T6"}})
    cmds.append({"command": "material.assign", "params": {"bodies": pads, "material": "Thermal_Pad"}})
    return cmds


# 12 V harness between the boards (Rev. 1.7): both 6-pin headers face the top edge, so the harness stays out of the air duct.
# Plugs Molex 206461-0600: 9.65 mm outside the header (mated length 19.56 mm, sales drawing 2125280600-SD). Six 16 AWG wires, about 65 mm.
HARNESS_PLUGS = [("Harness_Plug_A", 266.575, 113.07, 1.64, 9.85, 9.65, 7.50), ("Harness_Plug_B", 262.575, 112.92, 23.34, 9.85, 9.65, 7.50)]
HARNESS_WIRES = [(268.5 + 3.0 * i, 264.5 + 3.0 * i, za, zb) for i in range(3) for za, zb in ((3.84, 28.64), (6.84, 25.64))]


def harness_commands() -> list[dict]:
    cmds: list[dict] = [{"command": "component.create", "params": {"name": "Power_Harness", "parent": 0, "activate": True}}]
    cmds += [box_cmd(*part) for part in HARNESS_PLUGS]
    cmds.append({"command": "material.assign", "params": {"bodies": [part[0] for part in HARNESS_PLUGS], "material": "Plastic_Conn"}})
    names = []
    for i, (xa, xb, za, zb) in enumerate(HARNESS_WIRES):          # half circle from one plug to the other
        d = math.hypot(xb - xa, zb - za)
        ux, uz = (xb - xa) / d, (zb - za) / d                      # from plug A to plug B; the axis stands at right angles to it and to Y
        names.append(f"Harness_Wire_{i}")
        cmds += [
            {"command": "sketch.create", "params": {"plane": {"origin": [xa, 122.75, za], "x_dir": [round(ux, 9), 0, round(uz, 9)], "y_dir": [round(uz, 9), 0, round(-ux, 9)]}, "name": f"{names[-1]}_Sk"}},
            {"command": "sketch.circle.center", "params": {"center": [0, 0], "radius": 1.2}},
            {"command": "sketch.finish", "params": {}},
            {"command": "solid.revolve", "params": {"sketch": f"{names[-1]}_Sk", "axis": {"origin": [round((xa + xb) / 2, 4), 122.75, round((za + zb) / 2, 4)], "dir": [round(uz, 9), 0, round(-ux, 9)]},
                                                    "angle": "180 deg", "operation": "new", "body_name": names[-1]}},
        ]
    cmds.append({"command": "material.assign", "params": {"bodies": names, "material": "Wire_16AWG"}})
    return cmds


def bridge_commands(with_board: bool) -> list[dict]:
    """Bridge PCB (optional) and the eight sockets that take the board edges."""
    cmds: list[dict] = [{"command": "component.create", "params": {"name": "Bridge_A4", "parent": 0, "activate": True}}]
    if with_board:
        x0, z0, dx, dz, t = BRIDGE_BOX
        cmds.append(box_cmd("Bridge_PCB", x0, BRIDGE_Y0, z0, dx, t, dz))
        cmds.append({"command": "material.assign", "params": {"bodies": ["Bridge_PCB"], "material": "FR4_PCB"}})
    names = []
    for side, zc in (("A", (Z_PCBA_BOT + Z_PCBA_TOP) / 2.0), ("B", (Z_PCBB_BOT + Z_PCBB_TOP) / 2.0)):
        for i, xc in enumerate(BRIDGE_X):
            nm = f"Socket_{side}{i}"
            names.append(nm)
            cmds.append(box_cmd(nm, xc - SOCKET_L / 2, BRIDGE_Y0 - SOCKET_H - 0.02, zc - SOCKET_W / 2, SOCKET_L, SOCKET_H, SOCKET_W))
            cmds.append(box_cmd(f"{nm}_Slot", xc - 9.31, BRIDGE_Y0 - SOCKET_H - 0.1, zc - 0.92, 18.62, 6.18, 1.84, op="cut", targets=[nm]))
    cmds.append({"command": "material.assign", "params": {"bodies": names, "material": "Plastic_Conn"}})
    return cmds


def fan_commands(name: str, y0: float, z0: float) -> tuple[list[dict], list[str]]:
    """One San Ace 40 frame with hub and seven blades. Returns commands and body names."""
    cy = y0 + FAN_S / 2.0
    cz = z0 + FAN_S / 2.0
    cmds: list[dict] = []
    cmds.append(box_cmd(name, FAN_X0, y0, z0, FAN_T, FAN_S, FAN_S))
    cmds.append(cyl_cmd(f"{name}_Bore", FAN_X0 - 0.50, cy, cz, FAN_BORE_R, FAN_T + 1.0,
                        axis="X", op="cut", targets=[name]))
    inset = (FAN_S - FAN_HOLE_PITCH) / 2.0
    for i, (yy, zz) in enumerate((
        (y0 + inset, z0 + inset),
        (y0 + inset, z0 + FAN_S - inset),
        (y0 + FAN_S - inset, z0 + inset),
        (y0 + FAN_S - inset, z0 + FAN_S - inset),
    )):
        cmds.append(cyl_cmd(f"{name}_Hole_{i}", FAN_X0 - 0.50, yy, zz, FAN_HOLE_R, FAN_T + 1.0,
                            axis="X", op="cut", targets=[name]))
    hub = f"{name}_Hub"
    cmds.append(cyl_cmd(hub, FAN_X0 + 7.0, cy, cz, FAN_HUB_R, 14.0, axis="X"))
    blade = f"{name}_Blade"
    sketch = f"{name}_BladeSk"
    # YZ sketch: sketch x = world Y, sketch y = world Z. Blade sits just outside the hub.
    cmds.append({"command": "sketch.create", "params": {
        "plane": "YZ", "offset": FAN_X0 + 5.0, "name": sketch}})
    cmds.append({"command": "sketch.rectangle.two_point", "params": {
        "p0": [round(cy + FAN_HUB_R + 0.15, 3), round(cz - 0.90, 3)],
        "p1": [round(cy + FAN_BORE_R - 0.70, 3), round(cz + 0.90, 3)]}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append({"command": "solid.extrude", "params": {
        "sketch": sketch, "distance": 12.0, "operation": "new",
        "body_name": blade, "name": blade}})
    cmds.append({"command": "solid.pattern.circular", "params": {
        "bodies": [blade],
        "axis": {"origin": [FAN_X0 + 14.0, cy, cz], "dir": [1, 0, 0]},
        "count": 7,
        "name": f"{name}_Blades"}})
    bodies = [name, hub, blade] + [f"{blade} ({k})" for k in range(2, 8)]
    return cmds, bodies


def build_commands(include_full_pcbs: bool = False) -> list[dict]:
    cmds: list[dict] = [
        {"command": "document.units", "params": {"units": "mm"}},
        {"command": "parameters.add", "params": {"name": "HS_L", "expression": f"{HS_L} mm", "comment": "Central VC fin core length"}},
        {"command": "parameters.add", "params": {"name": "HS_W", "expression": f"{HS_W} mm", "comment": "PCIe-CEM-clear width (bridge fingers + 12.75 mm step)"}},
        {"command": "parameters.add", "params": {"name": "HS_H", "expression": f"{Z_HS_H} mm", "comment": "Total central VC+fin height (Rev 1.6 D-29)"}},
        {"command": "parameters.add", "params": {"name": "VC_T", "expression": f"{Z_VC_T} mm", "comment": "Thin sintered-wick Cu VC plate thickness"}},
        {"command": "parameters.add", "params": {"name": "FIN_H", "expression": f"{Z_FIN_H} mm", "comment": "Skived/zipper fin height"}},
        {"command": "parameters.add", "params": {"name": "FIN_T", "expression": f"{FIN_T} mm", "comment": "C1100 Cu fin thickness"}},
        {"command": "parameters.add", "params": {"name": "POCKET_DEEP", "expression": f"{POCKET_DEEP} mm", "comment": "Shrunk CNC pocket for 6.95 mm DRMOS ind"}},
        {"command": "parameters.add", "params": {"name": "Z_TOTAL", "expression": f"{Z_BP_B_TOP} mm", "comment": "Dual-Slot primary Z (<= 34.79 CEM)"}},
        {"command": "material.create", "params": {"name": "Copper_C1100", "density_g_cm3": 8.96, "color": "#d4834b", "pbr": {"metallic": 0.95, "roughness": 0.28, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Aluminum_6061_T6", "density_g_cm3": 2.70, "color": "#aeb6bf", "pbr": {"metallic": 0.90, "roughness": 0.34, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Anodized_Al_Black", "density_g_cm3": 2.70, "color": "#2f3640", "pbr": {"metallic": 0.55, "roughness": 0.42, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "PA12_GF_Shroud", "density_g_cm3": 1.22, "color": "#2a2f38", "pbr": {"metallic": 0.05, "roughness": 0.62, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "EPDM_Seal_Foam", "density_g_cm3": 0.25, "color": "#1a1d22", "pbr": {"metallic": 0.02, "roughness": 0.85, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "FR4_PCB", "density_g_cm3": 1.85, "color": "#141517", "pbr": {"metallic": 0.05, "roughness": 0.55, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Kapton_Liner", "density_g_cm3": 1.42, "color": "#c98b1e", "pbr": {"metallic": 0.02, "roughness": 0.45, "dielectric_ior": 1.6}}},
        {"command": "material.create", "params": {"name": "Silicon_IC", "density_g_cm3": 2.33, "color": "#3d4043", "pbr": {"metallic": 0.20, "roughness": 0.35, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Plastic_Conn", "density_g_cm3": 1.35, "color": "#22252a", "pbr": {"metallic": 0.02, "roughness": 0.60, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Wire_16AWG", "density_g_cm3": 4.00, "color": "#1b1c1e", "pbr": {"metallic": 0.02, "roughness": 0.55, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Steel_Zinc", "density_g_cm3": 7.85, "color": "#c5c8cc", "pbr": {"metallic": 0.85, "roughness": 0.32, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Thermal_Pad", "density_g_cm3": 3.10, "color": "#8fa7bd", "pbr": {"metallic": 0.0, "roughness": 0.8, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Thermal_Compound", "density_g_cm3": 2.80, "color": "#8b8f94", "pbr": {"metallic": 0.1, "roughness": 0.7, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Plastic_Fan", "density_g_cm3": 1.20, "color": "#1a1d22", "pbr": {"metallic": 0.04, "roughness": 0.45, "dielectric_ior": 1.5}}},
    ]

    # 1. Central_VC_Heatsink (15.80 mm Z, 80.0 mm W, 176.0 mm L, 44x 0.15 mm fins, shrunk deep pockets only)
    cmds.append({"command": "component.create", "params": {"name": "Central_VC_Heatsink", "activate": True, "grounded": True}})
    vc_bodies = ["VC_Bot_Plate", "VC_Top_Plate"]
    cmds.append(box_cmd("VC_Bot_Plate", HS_X0, HS_Y0, Z_HS_BOT, HS_L, HS_W, Z_VC_T))
    cmds.append(box_cmd("VC_Top_Plate", HS_X0, HS_Y0, Z_HS_TOP - Z_VC_T, HS_L, HS_W, Z_VC_T))
    cmds.extend(pedestals("vc"))

    pocket_boss_bodies: list[str] = []
    for idx, (_, sx, sy) in enumerate(SOM_A):
        px, py, pdx, pdy = sx + P_DEEP_LOCAL[0], sy + P_DEEP_LOCAL[1], P_DEEP_LOCAL[2], P_DEEP_LOCAL[3]
        bname = f"VC_PocketWall_A_{idx}"
        cmds.append(box_cmd(bname, px - 0.8, py - 0.8, Z_HS_BOT + POCKET_DEEP, pdx + 1.6, pdy + 1.6, POCKET_WALL))
        pocket_boss_bodies.append(bname)
    for idx, (_, sx, sy) in enumerate(SOM_B):
        px, py, pdx, pdy = sx + P_DEEP_LOCAL_B[0], sy + P_DEEP_LOCAL_B[1], P_DEEP_LOCAL_B[2], P_DEEP_LOCAL_B[3]
        bname = f"VC_PocketWall_B_{idx}"
        cmds.append(box_cmd(bname, px - 0.8, py - 0.8, Z_HS_TOP - POCKET_DEEP - POCKET_WALL, pdx + 1.6, pdy + 1.6, POCKET_WALL))
        pocket_boss_bodies.append(bname)

    deep_rects_a = [(sx + P_DEEP_LOCAL[0] - 0.8, sy + P_DEEP_LOCAL[1] - 0.8,
                     sx + P_DEEP_LOCAL[0] + P_DEEP_LOCAL[2] + 0.8, sy + P_DEEP_LOCAL[1] + P_DEEP_LOCAL[3] + 0.8)
                    for _, sx, sy in SOM_A]
    deep_rects_b = [(sx + P_DEEP_LOCAL_B[0] - 0.8, sy + P_DEEP_LOCAL_B[1] - 0.8,
                     sx + P_DEEP_LOCAL_B[0] + P_DEEP_LOCAL_B[2] + 0.8, sy + P_DEEP_LOCAL_B[1] + P_DEEP_LOCAL_B[3] + 0.8)
                    for _, sx, sy in SOM_B]

    def fin_segments_in_x(fy0: float, fy1: float) -> list[tuple[float, float, float, float]]:
        xs = {HS_X0, HS_X0 + HS_L}
        for rlist in (deep_rects_a, deep_rects_b):
            for rx0, ry0, rx1, ry1 in rlist:
                if fy1 > ry0 and fy0 < ry1:
                    xs.add(max(HS_X0, rx0))
                    xs.add(min(HS_X0 + HS_L, rx1))
        x_pts = sorted(xs)
        segs = []
        for a, b in zip(x_pts, x_pts[1:]):
            if b - a < 0.2:
                continue
            mid = 0.5 * (a + b)
            z0 = Z_HS_BOT + Z_VC_T
            z1 = Z_HS_TOP - Z_VC_T
            for rx0, ry0, rx1, ry1 in deep_rects_a:
                if fy1 > ry0 and fy0 < ry1 and rx0 <= mid <= rx1:
                    z0 = max(z0, Z_HS_BOT + POCKET_DEEP + POCKET_WALL)
            for rx0, ry0, rx1, ry1 in deep_rects_b:
                if fy1 > ry0 and fy0 < ry1 and rx0 <= mid <= rx1:
                    z1 = min(z1, Z_HS_TOP - POCKET_DEEP - POCKET_WALL)
            if z1 - z0 >= 0.5:
                segs.append((a, b, z0, z1))
        return segs

    cu_bodies = list(vc_bodies) + pocket_boss_bodies
    for rx0, ry0, rx1, ry1 in deep_rects_a:
        cmds.append(box_cmd("cut_bot", rx0, ry0, Z_HS_BOT - 0.05, rx1 - rx0, ry1 - ry0, Z_VC_T + 0.10,
                            op="cut", targets=["VC_Bot_Plate"]))
    for rx0, ry0, rx1, ry1 in deep_rects_b:
        cmds.append(box_cmd("cut_top", rx0, ry0, Z_HS_TOP - Z_VC_T - 0.05, rx1 - rx0, ry1 - ry0, Z_VC_T + 0.10,
                            op="cut", targets=["VC_Top_Plate"]))

    for fi in range(FIN_N):
        fy0 = HS_Y0 + fi * FIN_PITCH
        fy1 = fy0 + FIN_T
        for si, (xa, xb, za, zb) in enumerate(fin_segments_in_x(fy0, fy1)):
            spans = [(xa, xb)]
            for gx, gy in BOSS_0V_COORDS:
                if fy1 > gy - 3.1 and fy0 < gy + 3.1:
                    new_spans = []
                    for s0, s1 in spans:
                        if s0 < gx + 3.1 and s1 > gx - 3.1:
                            if gx - 3.1 - s0 > 0.5:
                                new_spans.append((s0, gx - 3.1))
                            if s1 - (gx + 3.1) > 0.5:
                                new_spans.append((gx + 3.1, s1))
                        else:
                            new_spans.append((s0, s1))
                    spans = new_spans
            for pi, (s0, s1) in enumerate(spans):
                # Trim north-tail fin ends clearing C_DAMP_A1 (X=237.25, Y_mech=86.56, r=4.0 mm)
                if fy1 > 81.8 and fy0 < 91.4 and s1 > 232.6:
                    s1 = min(s1, 232.6)
                if s1 - s0 < 0.5:
                    continue
                bn = f"Fin_{fi:02d}_{si}_{pi}"
                cmds.append(box_cmd(bn, s0, fy0, za, s1 - s0, FIN_T, zb - za))
                cu_bodies.append(bn)

    # Corner notch in VC_Bot_Plate clearing C_DAMP_A1 (CP_Elec_8x10.5 at X=237.25, Y_mech=86.56)
    cmds.append(box_cmd("Cut_CDAMP_A1", 232.4, 81.8, Z_HS_BOT - 0.1, 3.5, 9.6, Z_VC_T + 0.2,
                        op="cut", targets=["VC_Bot_Plate"]))

    # Coaxial conductive 0V bosses (clear of KiCad outer copper + MountingHole gold ring)
    for i, (gx, gy) in enumerate(BOSS_0V_COORDS):
        cmds.append(cyl_cmd(f"Hole_0V_Bot_{i}", gx, gy, Z_HS_BOT - 0.1, 2.85, Z_VC_T + 0.2,
                            op="cut", targets=["VC_Bot_Plate"]))
        cmds.append(cyl_cmd(f"Hole_0V_Top_{i}", gx, gy, Z_HS_TOP - Z_VC_T - 0.1, 2.85, Z_VC_T + 0.2,
                            op="cut", targets=["VC_Top_Plate"]))
        bn = f"Boss_0V_{i}"
        cmds.append(cyl_cmd(bn, gx, gy, Z_PCBA_TOP + 0.14, 2.8, (Z_PCBB_BOT - Z_PCBA_TOP) - 0.28))
        cu_bodies.append(bn)

    cmds.append({"command": "material.assign", "params": {"bodies": cu_bodies, "material": "Copper_C1100"}})

    # 2. Backplate_PCB_A (1.00 mm Al + 0.10 mm Kapton @ Z=-2.55..-1.45, <= 2.67 mm CEM, clears B.Cu SMDs + SFP+ press-fit legs)
    cmds.append({"command": "component.create", "params": {"name": "Backplate_PCB_A", "parent": 0, "activate": True}})
    cmds.append(box_cmd("Kapton_Liner_A", 2.0, 13.0, Z_LINER_A_BOT, PCB_A_L - 4.0, 96.5, 0.10))
    cmds.append(box_cmd("Al_Backplate_A", 2.0, 13.0, Z_BP_A_BOT, PCB_A_L - 4.0, 96.5, 1.00))
    # Rear service access window for J_SWD (PinHeader_1x04 vertical at X=34, Y_mech=23.15)
    cmds.append(box_cmd("Cut_SWD_K", 30.0, 16.0, Z_LINER_A_BOT - 0.05, 8.0, 14.5, 0.20,
                        op="cut", targets=["Kapton_Liner_A"]))
    cmds.append(box_cmd("Cut_SWD_A", 30.0, 16.0, Z_BP_A_BOT - 0.05, 8.0, 14.5, 1.10,
                        op="cut", targets=["Al_Backplate_A"]))
    # Through windows around every through-hole pin row on PCB-A (>= 1.5 mm from pin centre to metal, 12 V tails included)
    for nm, x0, x1, y0, y1 in THT_TAILS_A:
        for body, z, dz in (("Kapton_Liner_A", Z_LINER_A_BOT, 0.10), ("Al_Backplate_A", Z_BP_A_BOT, 1.00)):
            cmds.append(box_cmd(f"Cut_{nm}_{body[:2]}", x0 - 1.8, y0 - 1.8, z - 0.05, x1 - x0 + 3.6, y1 - y0 + 3.6, dz + 0.10,
                                op="cut", targets=[body]))
    # Seats of the threaded standoffs that hold the modules
    for side, nm, x, y, _ in som_fixings():
        if side == "A":
            for body, z, dz in (("Kapton_Liner_A", Z_LINER_A_BOT, 0.10), ("Al_Backplate_A", Z_BP_A_BOT, 1.00)):
                cmds.append(cyl_cmd(f"Seat_{nm}_{body[:2]}", x, y, z - 0.05, 2.47, dz + 0.10, op="cut", targets=[body]))
    # The sockets of the bridge reach 3.1 mm below and above the boards: open windows at the top edge, 0.5 mm clearance
    for i, xc in enumerate(BRIDGE_X):
        for body, z, dz in (("Kapton_Liner_A", Z_LINER_A_BOT, 0.10), ("Al_Backplate_A", Z_BP_A_BOT, 1.00)):
            cmds.append(box_cmd(f"Cut_Bridge_{i}_{body[:2]}", xc - 12.52, 101.87, z - 0.05, 25.04, 10.0, dz + 0.10,
                                op="cut", targets=[body]))
    # Raised areas for the lower memory of M0 and M1, with openings in the film
    for label, sx, sy in SOM_A:
        for k, (cx, cy) in enumerate(RAM_XY):
            cmds.append(box_cmd(f"Cut_RAM_{label}_{k}", sx + cx - 5.7, sy + cy - 7.2, Z_LINER_A_BOT - 0.05, 11.4, 14.4, 0.20, op="cut", targets=["Kapton_Liner_A"]))
    cmds.extend(pedestals("A"))
    cmds.append({"command": "material.assign", "params": {"bodies": ["Kapton_Liner_A"], "material": "Kapton_Liner"}})
    cmds.append({"command": "material.assign", "params": {"bodies": ["Al_Backplate_A"], "material": "Aluminum_6061_T6"}})

    # 3. Backplate_PCB_B (1.34 mm 6061-T6 outer plate @ Z=32.54..33.88 w/ Z_B4_KO, SMD pockets & SOM post reliefs)
    cmds.append({"command": "component.create", "params": {"name": "Backplate_PCB_B", "parent": 0, "activate": True}})
    cmds.append(box_cmd("Al_Backplate_B", PCB_B_X0, PCB_B_Y0, Z_PCBB_TOP + Z_BP_B_GAP, PCB_B_L, PCB_B_W, Z_BP_B_T))
    # Polyimide film on the whole inner face, in the 0.06 mm gap to the board
    cmds.append(box_cmd("Kapton_Liner_B", PCB_B_X0, PCB_B_Y0, Z_PCBB_TOP + 0.005, PCB_B_L, PCB_B_W, 0.05))
    cmds.append(box_cmd("BP_B_KO_Cut", PCB_B_KO_X0, PCB_B_KO_Y0, Z_PCBB_TOP - 0.1, 34.0, 52.0, Z_BP_B_T + 0.3,
                        op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    # Inner CNC SMD relief pockets clearing PCB-B B.Cu passives (leaving >= 0.44 mm Al skin)
    cmds.append(box_cmd("BP_B_SMD_Pocket", 66.0, 64.0, Z_PCBB_TOP, 165.0, 8.5, 0.96,
                        op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    # Small reliefs only over the 0402 pairs: the plate must support the back of the two sockets
    for label, sx, sy in SOM_B:
        for k, (hx, hy) in enumerate(SOM_BACK_CAPS):
            cmds.append(box_cmd(f"BP_B_Cap_{label}_{k}", sx + SOM_SIZE - hx - 3.4, sy + hy, Z_PCBB_TOP, 3.40, 3.40, 0.85,
                                op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    # Input capacitors of the two 5 V converters on B.Cu (C_IN_M2_5, C_IN_M3_5)
    for nm, x, y in (("M2", 104.75, 95.00), ("M3", 175.95, 95.05)):
        cmds.append(box_cmd(f"BP_B_CapIn_{nm}", x - 1.70, y - 1.70, Z_PCBB_TOP, 3.40, 3.40, 0.85,
                            op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    for side, nm, x, y, _ in som_fixings():
        if side == "B":
            cmds.append(cyl_cmd(f"BP_B_Seat_{nm}", x, y, Z_PCBB_TOP + Z_BP_B_GAP - 0.002, 2.47, Z_BP_B_T + 0.2, op="cut", targets=["Al_Backplate_B"]))
            cmds.append(cyl_cmd(f"Liner_B_Screw_{nm}", x, y, Z_PCBB_TOP, 1.35, 0.058, op="cut", targets=["Kapton_Liner_B"]))
    for i, xc in enumerate(BRIDGE_X):
        cmds.append(box_cmd(f"BP_B_Bridge_{i}_Cut", xc - 12.52, 101.87, Z_PCBB_TOP - 0.1, 25.04, 10.0, Z_BP_B_T + 0.3,
                            op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    # Through windows: J_PWR_INT_B pin tails, two rows of 0805 capacitors on B.Cu (1.29 mm tall, 1.34 mm plate)
    for nm, x0, y0, dx, dy in BP_B_WINDOWS:
        cmds.append(box_cmd(f"BP_B_{nm}_Cut", x0, y0, Z_PCBB_TOP - 0.1, dx, dy, Z_BP_B_T + 0.3,
                            op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    # 6x tiny 0.45 mm relief dimples clearing official 3106B STEP socket alignment post tips (Z=32.64 mm)
    for pi, (px, py) in enumerate(PCBB_SOM_POSTS):
        cmds.append(cyl_cmd(f"BP_B_Post_{pi}", px, py, Z_PCBB_TOP, 1.80, 0.50, op="cut", targets=["Al_Backplate_B", "Kapton_Liner_B"]))
    for label, sx, sy in SOM_B:
        for k, (cx, cy) in enumerate(RAM_XY):
            cmds.append(box_cmd(f"Cut_RAM_{label}_{k}", sx + local_x(cx - 5.7, 11.4, False), sy + cy - 7.2, Z_PCBB_TOP, 11.4, 14.4, 0.058, op="cut", targets=["Kapton_Liner_B"]))
    cmds.extend(pedestals("B"))
    cmds.append({"command": "material.assign", "params": {"bodies": ["Kapton_Liner_B"], "material": "Kapton_Liner"}})
    cmds.append({"command": "material.assign", "params": {"bodies": ["Al_Backplate_B"], "material": "Aluminum_6061_T6"}})

    # 4. Switch_Heatsink_U_SW (15 x 15 x 10 mm anodized Al finned heatsink over PI7C9X3G808GP)
    sw_cx, sw_cy = 45.0, PCB_A_W - 68.0
    cmds.append({"command": "component.create", "params": {"name": "Switch_Heatsink_U_SW", "parent": 0, "activate": True}})
    sw_bodies = ["SW_HS_Base"]
    cmds.append(box_cmd("SW_HS_Base", sw_cx - 7.5, sw_cy - 7.5, Z_PCBA_TOP + 1.80, 15.0, 15.0, 2.0))
    for k in range(7):
        fn = f"SW_HS_Fin_{k}"
        cmds.append(box_cmd(fn, sw_cx - 7.5, sw_cy - 7.5 + k * 2.33, Z_PCBA_TOP + 3.80, 15.0, 1.0, 8.0))
        sw_bodies.append(fn)
    cmds.append({"command": "material.assign", "params": {"bodies": sw_bodies, "material": "Anodized_Al_Black"}})

    # 5. DualSlot_Bracket_Shroud (PCIe faceplate w/ real SFP+ cage & GCT USB4105 cuts + core side walls + EPDM seals)
    cmds.append({"command": "component.create", "params": {"name": "DualSlot_Bracket_Shroud", "parent": 0, "activate": True}})
    cmds.extend(bracket_commands())
    # SFP+ cage bezel opening (UMAX and TE drawings): 29.70 x 10.40 mm (+0.10/side B-Rep clearance), bottom 0.16 mm below PCB top
    cmds.append(box_cmd("Cut_SFP01", -2.0, 76.70, 1.48, 2.5, 29.90, 10.40, op="cut", targets=["PCIe_DualSlot_Bracket"]))
    # GCT USB4105-GF-A bezel opening: clears 8.94 x 3.31 mm shell at Y=54.68..63.62, Z=1.64..4.95
    cmds.append(box_cmd("Cut_USBC", -2.0, 54.00, 1.50, 2.5, 10.30, 4.40, op="cut", targets=["PCIe_DualSlot_Bracket"]))
    # Vent grille: rounded rectangular holes in front of the exhaust bay and of the switch heatsink channel, one cut
    cmds.append({"command": "sketch.create", "params": {"plane": "YZ", "offset": -2.0, "name": "Grille_Sk"}})
    for y0, y1, z0, z1 in vent_holes():
        cmds.append({"command": "sketch.rectangle.rounded", "params": {
            "p0": [round(y0, 3), round(z0, 3)], "p1": [round(y1, 3), round(z1, 3)], "radius": VENT_CORNER_R_MM}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append({"command": "solid.extrude", "params": {
        "sketch": "Grille_Sk", "distance": 2.5, "operation": "cut", "targets": ["PCIe_DualSlot_Bracket"], "name": "Vent_Grille"}})
    # Fin-core side closures (Al 6061-T6)
    cmds.append(box_cmd("Core_Side_Bot", HS_X0, 12.80, Z_HS_BOT, HS_L, 0.95, Z_HS_H))
    cmds.append(box_cmd("Core_Side_Top", HS_X0, 93.85, Z_HS_BOT + 0.50, HS_L, 0.80, Z_HS_H - 1.00))
    # Perimeter EPDM seals closing bypass leaks between core, PCB-A and PCB-B
    epdm_bodies = [
        "Seal_Core_Bot_A", "Seal_Core_Bot_B",
        "Seal_Core_Top_A", "Seal_Core_Top_B",
        "Seal_Rear_Z_A_Lo", "Seal_Rear_Z_A_Hi", "Seal_Rear_Z_B",
    ]
    cmds.append(box_cmd("Seal_Core_Bot_A", HS_X0, 12.80, Z_PCBA_TOP + 0.10, HS_L, 0.95, Z_HS_BOT - Z_PCBA_TOP - 0.15))
    cmds.append(box_cmd("Seal_Core_Bot_B", PCB_B_X0, 12.80, Z_HS_TOP + 0.05, HS_L - 4.0, 0.95, Z_PCBB_BOT - Z_HS_TOP - 0.15))
    cmds.append(box_cmd("Seal_Core_Top_A", HS_X0, 92.55, Z_PCBA_TOP + 0.70, 173.20, 1.20, Z_HS_BOT - Z_PCBA_TOP - 0.75))
    cmds.append(box_cmd("Seal_Core_Top_B", PCB_B_X0, 92.20, Z_HS_TOP + 0.05, 172.00, 1.55, Z_PCBB_BOT - Z_HS_TOP - 0.70))  # clears the 0402/0201 row
    # Relief over the I2C switch U_I2C_MUX_SOM_B on PCB-B
    cmds.append(box_cmd("Cut_Seal_B_MUX", 230.30, 92.20, 29.55, 5.70, 1.00, 0.65, op="cut", targets=["Seal_Core_Top_B"]))
    cmds.append(box_cmd("Seal_Rear_Z_A_Lo", 236.00, 13.80, Z_PCBA_TOP + 0.18, 1.40, 71.70, Z_HS_BOT - Z_PCBA_TOP - 0.25))
    cmds.append(box_cmd("Seal_Rear_Z_A_Hi", 236.00, 91.20, Z_PCBA_TOP + 0.60, 1.40, 2.55, Z_HS_BOT - Z_PCBA_TOP - 0.67))
    cmds.append(box_cmd("Seal_Rear_Z_B", 236.00, 13.80, Z_HS_TOP + 0.05, 1.40, 79.95, Z_PCBB_BOT - Z_HS_TOP - 0.15))
    cmds.append(box_cmd("Cut_Seal_Rear_B_MUX", 235.95, 88.30, 30.60, 0.40, 4.60, 0.20, op="cut", targets=["Seal_Rear_Z_B"]))
    # Notch over the capacitor C_SSDB_B2 on PCB-B (0603, 0.8 mm high)
    cmds.append(box_cmd("Cut_Seal_Rear_B_CSSD", 235.95, 42.50, 29.80, 1.50, 2.20, 1.00, op="cut", targets=["Seal_Rear_Z_B"]))
    cmds.append({"command": "material.assign", "params": {"bodies": ["PCIe_DualSlot_Bracket"], "material": "Steel_Zinc"}})
    cmds.append({"command": "material.assign", "params": {"bodies": ["Core_Side_Bot", "Core_Side_Top"], "material": "Aluminum_6061_T6"}})
    cmds.append({"command": "material.assign", "params": {"bodies": epdm_bodies, "material": "EPDM_Seal_Foam"}})

    # 6. Intake_Plenum_Shroud (Dual San Ace 40 40x28 fans + 3-stage bellmouth + sealed plenum + splitter + Z_B4_KO canopy)
    cmds.append({"command": "component.create", "params": {"name": "Intake_Plenum_Shroud", "parent": 0, "activate": True}})
    fan_bodies: list[str] = []
    for fan_name, fan_y in (("Fan_4028_Bot", 13.50), ("Fan_4028_Top", 54.50)):
        fan_cmds, fan_names = fan_commands(fan_name, fan_y, -2.55)
        cmds.extend(fan_cmds)
        fan_bodies.extend(fan_names)

    pa12_in = [
        "Fan_Bridge_Mid", "Intake_Bellmouth",
        "Plenum_Collar_BotZ", "Plenum_Collar_TopZ", "Plenum_Collar_BotSide",
        "Plenum_Wall_Bot", "Plenum_Wall_Bot_Hi",
        "Plenum_Wall_Top_F", "Plenum_Wall_Top_Step", "Plenum_Wall_Top_R",
        "Plenum_KO_Canopy", "Plenum_KO_FrontLip", "Plenum_Tail_TopCap",
        "Plenum_Splitter",
        "Plenum_Floor_BotCh", "Plenum_Floor_TopCh_F", "Plenum_Floor_TopCh_S", "Plenum_Floor_TopCh_R",
        "Plenum_Roof_BotCh", "Plenum_Roof_TopCh_F", "Plenum_Roof_TopCh_S1", "Plenum_Roof_TopCh_M",
        "Plenum_Roof_TopCh_S2", "Plenum_Roof_TopCh_R",
    ]
    cmds.append(box_cmd("Fan_Bridge_Mid", 313.00, 53.55, -2.55, 28.00, 0.90, 40.00))
    cmds.append(box_cmd("Intake_Bellmouth", 341.05, 13.50, -2.55, 3.00, 81.00, 40.00))
    for fy_idx, fy in enumerate((33.50, 74.50)):
        cmds.append(cyl_cmd(f"Bell_S0_{fy_idx}", 340.90, fy, 17.45, 18.0, 3.3, axis="X", op="cut", targets=["Intake_Bellmouth"]))
        cmds.append(cyl_cmd(f"Bell_S1_{fy_idx}", 342.00, fy, 17.45, 18.7, 2.2, axis="X", op="cut", targets=["Intake_Bellmouth"]))
        cmds.append(cyl_cmd(f"Bell_S2_{fy_idx}", 343.00, fy, 17.45, 19.4, 1.2, axis="X", op="cut", targets=["Intake_Bellmouth"]))

    # Perimeter collars & walls
    cmds.append(box_cmd("Plenum_Collar_BotZ", 312.10, 12.80, -2.55, 0.85, 81.70, 4.20))
    cmds.append(box_cmd("Plenum_Collar_TopZ", 308.10, 12.80, Z_BP_B_TOP + 0.05, 4.85, 81.70, 37.45 - Z_BP_B_TOP - 0.05))
    cmds.append(box_cmd("Plenum_Collar_BotSide", 312.10, 12.80, 1.70, 0.85, 0.95, Z_BP_B_TOP - 1.70))
    cmds.append(box_cmd("Plenum_Wall_Bot", 235.05, 12.80, Z_PCBA_TOP + 0.12, 77.00, 0.95, Z_PCBB_BOT - Z_PCBA_TOP - 0.22))
    cmds.append(box_cmd("Plenum_Wall_Bot_Hi", 308.10, 12.80, Z_PCBB_BOT, 3.95, 0.95, Z_BP_B_TOP - Z_PCBB_BOT))
    cmds.append(box_cmd("Plenum_Wall_Top_F", 235.05, 93.85, 2.30, 47.60, 0.80, 23.20))
    # Notches over three 0805 capacitors on PCB-A
    for i, xc in enumerate((252.3, 260.8, 267.3)):
        cmds.append(box_cmd(f"Cut_Wall_Top_F_{i}", xc - 1.6, 93.75, 2.20, 3.2, 1.00, 1.00, op="cut", targets=["Plenum_Wall_Top_F"]))
    cmds.append(box_cmd("Plenum_Wall_Top_Step", 282.70, 92.65, 2.30, 0.80, 2.00, 23.20))
    cmds.append(box_cmd("Plenum_Wall_Top_R", 283.55, 92.65, 2.30, 29.40, 0.80, Z_BP_B_TOP - 2.35))
    # Z_B4_KO canopy flush with Al_Backplate_B top (33.88 mm), keeping 12V-2x6 (Y>=93.65) fully accessible
    cmds.append(box_cmd("Plenum_KO_Canopy", 275.10, 60.10, Z_BP_B_TOP - 1.00, 37.85, 32.50, 1.00))
    cmds.append(box_cmd("Plenum_KO_FrontLip", 275.10, 60.10, Z_PCBB_BOT + 0.05, 0.85, 32.50, Z_BP_B_TOP - Z_PCBB_BOT - 1.10))
    cmds.append(box_cmd("Plenum_Tail_TopCap", 308.10, 13.80, Z_BP_B_TOP - 1.00, 4.85, 46.25, 1.00))
    # Anti-swirl splitter & stepped guides aligned to the core (8.34..24.14 mm); steps clear the 6.3 mm and 8 mm electrolytics
    cmds.append(box_cmd("Plenum_Splitter", 236.00, 53.60, Z_HS_BOT + Z_VC_T + 0.05, 76.95, 0.80, Z_FIN_H - 0.10))
    cmds.append(box_cmd("Plenum_Floor_BotCh", 236.00, 13.80, Z_HS_BOT, 72.00, 39.75, Z_VC_T))
    cmds.append(box_cmd("Plenum_Floor_TopCh_F", 236.00, 54.45, Z_HS_BOT, 22.55, 39.35, Z_VC_T))
    cmds.append(box_cmd("Plenum_Floor_TopCh_S", 258.60, 54.45, Z_HS_BOT, 0.85, 39.35, 13.50 - Z_HS_BOT))
    cmds.append(box_cmd("Plenum_Floor_TopCh_R", 259.50, 54.45, 12.60, 53.45, 38.15, 0.90))
    # Dual J_FAN0/J_FAN1 header plug cutout (X=274.8 & 288.2, Y_mech=63.15)
    cmds.append(box_cmd("Cut_J_FAN01", 271.50, 60.50, 12.40, 22.50, 6.00, 1.30, op="cut", targets=["Plenum_Floor_TopCh_R"]))
    cmds.append(box_cmd("Plenum_Roof_BotCh", 236.00, 13.80, Z_HS_TOP - Z_VC_T, 50.60, 39.75, Z_VC_T))
    cmds.append(box_cmd("Plenum_Roof_TopCh_F", 236.00, 54.45, Z_HS_TOP - Z_VC_T, 24.00, 39.35, Z_VC_T))
    cmds.append(box_cmd("Plenum_Roof_TopCh_S1", 260.05, 54.45, Z_HS_TOP - Z_VC_T, 0.85, 38.15, 25.50 - (Z_HS_TOP - Z_VC_T)))
    cmds.append(box_cmd("Plenum_Roof_TopCh_M", 260.95, 54.45, 24.60, 22.55, 38.15, 0.90))
    cmds.append(box_cmd("Plenum_Roof_TopCh_S2", 283.55, 54.45, 24.60, 0.85, 38.15, 2.30))
    cmds.append(box_cmd("Plenum_Roof_TopCh_R", 284.45, 54.45, 26.00, 28.50, 38.15, 0.90))
    cmds.append({"command": "material.assign", "params": {"bodies": fan_bodies, "material": "Plastic_Fan"}})
    cmds.append({"command": "material.assign", "params": {"bodies": pa12_in, "material": "PA12_GF_Shroud"}})

    cmds.extend(ssd_heatsink_commands())
    cmds.extend(interface_commands())

    # 7. Exhaust_Nozzle_Duct (Sealed front exhaust expanding over the 9.80 mm SFP+ cage + SW_HS sub-duct)
    cmds.append({"command": "component.create", "params": {"name": "Exhaust_Nozzle_Duct", "parent": 0, "activate": True}})
    pa12_ex = [
        "Exh_Roof", "Exh_Wall_Bot", "Exh_Wall_Top_Rear", "Exh_Wall_Top_Front", "Exh_Wall_Top_Step",
        "Exh_Floor_SFP", "Exh_Floor_SFP_Ext", "Exh_Floor_SFP_Step", "Exh_Floor_SFP_Rear", "Exh_Floor_SFP_YWall",
        "Exh_Floor_Lo_Bot", "Exh_Floor_Mid_BotS", "Exh_Floor_Mid_Bot",
        "Exh_Floor_Lo_Top", "Exh_Floor_Mid_TopS", "Exh_Floor_Mid_Top",
        "Exh_SW_Skirt_Bot", "Exh_SW_Skirt_Top", "Exh_SW_Floor_Front", "Exh_SW_Floor_Rear",
    ]
    z_roof_rear = Z_HS_TOP - Z_VC_T  # 22.94
    # Rev. 1.7: ramped roof (X = 59 -> 40 mm) up to the full height of the second slot, bay 6 mm wider above the SFP+ cage
    z_bay = 33.00
    slope = (z_bay - z_roof_rear) / (58.95 - 40.0)
    under = lambda x: round(min(z_bay, z_roof_rear + (58.95 - x) * slope) - 0.05, 3)  # top of the walls, 0.05 mm below the roof
    cmds.extend(prism_cmds("Exh_Roof", 12.80, 100.65, [
        (58.95, z_roof_rear), (58.95, Z_HS_TOP), (40.0, Z_BP_B_TOP), (-0.25, Z_BP_B_TOP), (-0.25, z_bay), (40.0, z_bay)]))
    cmds.extend(prism_cmds("Exh_Wall_Bot", 12.80, 13.75, [
        (58.95, Z_HS_BOT), (58.95, under(58.95)), (40.0, under(40.0)), (-0.25, under(0.0)), (-0.25, 10.50), (43.55, 10.50), (43.55, Z_HS_BOT)]))
    cmds.extend(prism_cmds("Exh_Wall_Top_Rear", 93.85, 94.65, [
        (58.95, Z_HS_BOT + 0.50), (58.95, under(58.95)), (48.30, under(48.30)), (48.30, Z_HS_BOT + 0.50)]))
    cmds.extend(prism_cmds("Exh_Wall_Top_Front", 99.85, 100.65, [
        (48.25, 12.60), (48.25, under(48.25)), (40.0, under(40.0)), (-0.25, under(0.0)), (-0.25, 12.60)]))
    cmds.extend(prism_cmds("Exh_Wall_Top_Step", 93.85, 99.80, [
        (48.25, 12.60), (48.25, under(48.25)), (47.45, under(47.45)), (47.45, 12.60)]))
    cmds.append(box_cmd("Exh_Floor_SFP_Ext", -0.25, 93.85, 12.60, 47.65, 5.95, 0.90))
    # Foam frame between the duct and the bracket: no hot air back into the case
    gasket = [("Roof", 12.80, 32.95, 87.85, 0.90), ("Bot", 12.80, 10.50, 0.95, 22.40), ("Top", 99.75, 12.60, 0.90, 20.30),
              ("SFP", 74.50, 12.60, 25.20, 0.90), ("LoB", 13.80, 10.50, 20.15, 0.90), ("LoT", 52.05, 10.50, 22.40, 0.90)]
    for nm, y0, z0, dy, dz in gasket:
        cmds.append(box_cmd(f"EPDM_Exh_{nm}", -0.62, y0, z0, 0.35, dy, dz))
    cmds.append({"command": "material.assign", "params": {"bodies": [f"EPDM_Exh_{g[0]}" for g in gasket], "material": "EPDM_Seal_Foam"}})
    # Stepped SFP+ floor at Z=12.60 (clears the cage top at Z=11.44 by 1.16 mm)
    cmds.append(box_cmd("Exh_Floor_SFP", -0.25, 74.50, 12.60, 49.75, 19.30, 0.90))
    cmds.append(box_cmd("Exh_Floor_SFP_Step", 49.55, 74.50, Z_HS_BOT, 0.85, 19.30, 13.50 - Z_HS_BOT))
    cmds.append(box_cmd("Exh_Floor_SFP_Rear", 50.45, 74.50, Z_HS_BOT, 8.50, 19.30, 0.90))
    cmds.append(box_cmd("Exh_Floor_SFP_YWall", -0.25, 74.50, 10.50, 49.75, 0.85, 2.05))
    # Main lower floor at Z=10.50 (clears J_SW_JTAG & J_SWD Z<=10.19)
    cmds.append(box_cmd("Exh_Floor_Lo_Bot", -0.25, 13.80, 10.50, 43.75, 20.15, 0.90))
    cmds.append(box_cmd("Exh_Floor_Mid_BotS", 43.55, 13.80, Z_HS_BOT, 0.85, 20.15, 11.40 - Z_HS_BOT))
    cmds.append(box_cmd("Exh_Floor_Mid_Bot", 44.45, 13.80, Z_HS_BOT, 14.50, 20.15, 0.90))
    cmds.append(box_cmd("Exh_Floor_Lo_Top", -0.25, 52.05, 10.50, 36.75, 22.40, 0.90))
    cmds.append(box_cmd("Exh_Floor_Mid_TopS", 36.55, 52.05, Z_HS_BOT, 0.85, 22.40, 11.40 - Z_HS_BOT))
    cmds.append(box_cmd("Exh_Floor_Mid_Top", 37.45, 52.05, Z_HS_BOT, 21.50, 22.40, 0.90))
    # Sealed SW_HS cooling sub-duct
    cmds.append(box_cmd("Exh_SW_Skirt_Bot", -0.25, 33.95, 3.70, 59.20, 0.80, 6.75))
    cmds.append(box_cmd("Exh_SW_Skirt_Top", -0.25, 51.20, 3.40, 59.20, 0.80, 7.05))
    cmds.append(box_cmd("Exh_SW_Floor_Front", -0.25, 34.80, 3.70, 37.20, 16.35, 0.80))
    cmds.append(box_cmd("Exh_SW_Floor_Rear", 53.00, 34.80, 3.40, 5.95, 16.35, 0.80))
    cmds.append({"command": "material.assign", "params": {"bodies": pa12_ex, "material": "PA12_GF_Shroud"}})

    cmds.extend(fixing_commands())
    cmds.extend(harness_commands())

    if include_full_pcbs:
        # Insert real full-component KiCad STEP exports aligned to exact mechanical datums!
        cmds.append({"command": "component.activate", "params": {"component": 0}})
        cmds.append({
            "command": "file.insert_step",
            "params": {
                "path": PCBA_STEP.relative_to(ROOT).as_posix(),
                "name": "PCB_A_Full",
                "matrix": [1.0, 0.0, 0.0, 0.0,
                           0.0, 1.0, 0.0, 111.15,
                           0.0, 0.0, 1.0, 0.0],
            },
        })
        cmds.append({
            "command": "file.insert_step",
            "params": {
                "path": PCBB_STEP.relative_to(ROOT).as_posix(),
                "name": "PCB_B_Full",
                "matrix": [-1.0, 0.0, 0.0, 308.0,
                           0.0, 1.0, 0.0, 111.0,
                           0.0, 0.0, -1.0, Z_PCBB_TOP],
            },
        })
        # The board files hold the carrier boards alone. Each module comes with its compression connector as one model.
        for side, soms in (("A", SOM_A), ("B", SOM_B)):
            for label, sx, sy in soms:
                up = side == "A"
                cmds.append({
                    "command": "file.insert_step",
                    "params": {
                        "path": SOM_STEP.relative_to(ROOT).as_posix(),
                        "name": f"A256S_{label}",
                        "matrix": [1.0 if up else -1.0, 0.0, 0.0, sx + SOM_STEP_X if up else sx + SOM_SIZE - SOM_STEP_X,
                                   0.0, 1.0, 0.0, sy + SOM_STEP_Y,
                                   0.0, 0.0, 1.0 if up else -1.0, Z_PCBA_TOP + SOM_STEP_Z if up else Z_PCBB_BOT - SOM_STEP_Z],
                    },
                })
        # the STEP export of the bridge brings the real socket models, so no envelopes here
        cmds.append({"command": "component.activate", "params": {"component": 0}})
        cmds.append({
            "command": "file.insert_step",
            "params": {
                "path": BRIDGE_STEP.relative_to(ROOT).as_posix(),
                "name": "Bridge_Board",
                "matrix": [1.0, 0.0, 0.0, BRIDGE_BOX[0],
                           0.0, 0.0, -1.0, BRIDGE_Y0 + BRIDGE_BOX[4],  # socket side faces the card
                           0.0, 1.0, 0.0, BRIDGE_Z_ORIGIN],
            },
        })
        return cmds

    # 8. Reference_Electronics (lightweight envelope for cooling-only CAD)
    cmds.append({"command": "component.create", "params": {"name": "Reference_Electronics", "parent": 0, "activate": True}})
    pcb_bodies = ["PCB_A", "PCB_B"]
    cmds.append(box_cmd("PCB_A", 0.0, 12.75, Z_PCBA_BOT, PCB_A_L, PCB_A_W - 12.75, PCB_A_T))
    cmds.append(box_cmd("PCB_A_Finger", 45.0, 0.0, Z_PCBA_BOT, 84.3, 12.75, PCB_A_T))
    pcb_bodies.append("PCB_A_Finger")
    cmds.append(box_cmd("PCB_B", PCB_B_X0, PCB_B_Y0, Z_PCBB_BOT, PCB_B_L, PCB_B_W, PCB_B_T))
    cmds.append(box_cmd("PCB_B_KO", PCB_B_KO_X0, PCB_B_KO_Y0, Z_PCBB_BOT - 0.1, 34.0, 52.0, PCB_B_T + 0.2,
                        op="cut", targets=["PCB_B"]))
    # Board edge under the SFP+ cage and notch of the 12V-2x6 connector
    for nm, x, y, dx, dy in (("SFP", -0.1, 75.65, 3.30, 32.00), ("AUX", 290.35, PCB_A_W - 5.95, 12.30, 6.05)):
        cmds.append(box_cmd(f"PCB_A_Notch_{nm}", x, y, Z_PCBA_BOT - 0.1, dx, dy, PCB_A_T + 0.2, op="cut", targets=["PCB_A"]))
    # Recessed finger stations: a notch with a tongue in the middle, tip 2.7 mm below the edge
    for body, y_edge, z in (("PCB_A", PCB_A_W, Z_PCBA_BOT), ("PCB_B", PCB_B_Y0 + PCB_B_W, Z_PCBB_BOT)):
        for i, xc in enumerate(BRIDGE_X):
            for k, (x0, dx, depth) in enumerate(((xc - 12.28, 3.04, 9.10), (xc + 9.24, 3.04, 9.10), (xc - 9.24, 18.48, 2.70))):
                cmds.append(box_cmd(f"{body}_Notch_{i}{k}", x0, y_edge - depth, z - 0.1, dx, depth + 0.1, PCB_A_T + 0.2,
                                    op="cut", targets=[body]))
    for _, sx, sy in SOM_A:
        pcb_bodies.append(f"SOM_PCB_{sx:.0f}")
        cmds.append(box_cmd(f"SOM_PCB_{sx:.0f}", sx, sy, Z_SOM_A_BOT, SOM_SIZE, SOM_SIZE, SOM_PCB_T))
    for _, sx, sy in SOM_B:
        pcb_bodies.append(f"SOM_PCB_B_{sx:.0f}")
        cmds.append(box_cmd(f"SOM_PCB_B_{sx:.0f}", sx, sy, Z_SOM_B_BOT, SOM_SIZE, SOM_SIZE, SOM_PCB_T))
    # Memory packages of the modules and the openings of the carriers under them
    ram = []
    for label, sx, sy, up in modules():
        for k, (cx, cy) in enumerate(RAM_XY):
            x, y = sx + local_x(cx - RAM_L / 2, RAM_L, up), sy + cy - RAM_W / 2
            for nm, h, z in (("In", RAM_TOP_H, Z_SOM_A_TOP if up else Z_SOM_B_BOT - RAM_TOP_H), ("Out", RAM_BOT_H, Z_SOM_A_BOT - RAM_BOT_H if up else Z_SOM_B_TOP)):
                ram.append(f"RAM_{label}_{k}_{nm}")
                cmds.append(box_cmd(ram[-1], x, y, z, RAM_L, RAM_W, h))
        for k, (x0, y0, x1, y1) in enumerate(WINDOWS):
            cmds.append(box_cmd(f"Window_{label}_{k}", sx + local_x(x0, x1 - x0, up), sy + y0, (Z_PCBA_BOT if up else Z_PCBB_BOT) - 0.1,
                                x1 - x0, y1 - y0, PCB_A_T + 0.2, op="cut", targets=["PCB_A" if up else "PCB_B"]))
    cmds.append({"command": "material.assign", "params": {"bodies": ram, "material": "Silicon_IC"}})
    for side, nm, x, y, spacer in som_fixings():
        som = f"SOM_PCB_{'' if side == 'A' else 'B_'}{65 if x < 146 else 151}"
        z = Z_PCBA_BOT if side == "A" else Z_SOM_B_BOT
        cmds.append(cyl_cmd(f"Hole_{nm}", x, y, z - 0.1, 1.60, 4.6, op="cut", targets=[f"PCB_{side}", som]))
    lga = []
    for side, soms, z in (("A", SOM_A, Z_PCBA_TOP + 0.006), ("B", SOM_B, Z_SOM_B_TOP + 0.006)):
        for label, sx, sy in soms:
            x0, y0, dx, dy, dz = SOCKET_BOX
            lga.append(f"LGA666_{label}")
            cmds.append(box_cmd(lga[-1], sx + x0, sy + y0, z, dx, dy, dz))
            for k, (hx, hy) in enumerate(SOM_HOLES[:3]):
                cmds.append(cyl_cmd(f"{lga[-1]}_H{k}", sx + (hx if side == "A" else SOM_SIZE - hx), sy + hy, z - 0.1, 1.80, dz + 0.2,
                                    op="cut", targets=[lga[-1]]))
    cmds.append({"command": "material.assign", "params": {"bodies": pcb_bodies, "material": "FR4_PCB"}})
    cmds.append({"command": "material.assign", "params": {"bodies": lga, "material": "Plastic_Conn"}})

    ic_bodies = ["U_SW_Pkg"]
    cmds.append(box_cmd("U_SW_Pkg", sw_cx - 7.5, sw_cy - 7.5, Z_PCBA_TOP, 15.0, 15.0, 1.75))
    for slabel, sx, sy in SOM_A:
        dn = f"SoC_{slabel}"
        cmds.append(box_cmd(dn, sx + SOC_LX, sy + SOC_LY, Z_SOM_A_TOP, SOC_W, SOC_W, SOC_H))
        ic_bodies.append(dn)
        for k, (lx, ly, lw, lh) in enumerate(IND695_L):
            bn = f"Ind695_{slabel}_{k}"
            cmds.append(box_cmd(bn, sx + lx, sy + ly, Z_SOM_A_TOP, lw, lh, IND_695_H))
            ic_bodies.append(bn)
    for slabel, sx, sy in SOM_B:
        dn = f"SoC_{slabel}"
        cmds.append(box_cmd(dn, sx + (SOM_SIZE - SOC_LX - SOC_W), sy + SOC_LY, Z_SOM_B_BOT - SOC_H, SOC_W, SOC_W, SOC_H))
        ic_bodies.append(dn)
        for k, (lx, ly, lw, lh) in enumerate(IND695_L):
            bn = f"Ind695_{slabel}_{k}"
            cmds.append(box_cmd(bn, sx + (SOM_SIZE - lx - lw), sy + ly, Z_SOM_B_BOT - IND_695_H, lw, lh, IND_695_H))
            ic_bodies.append(bn)
    cmds.append({"command": "material.assign", "params": {"bodies": ic_bodies, "material": "Silicon_IC"}})

    conn_bodies = []
    conns = [
        # 1x2 SFP+ cage UMAX7212401 (48.73 x 28.95 x 9.80 mm, X=-3.53..45.2, Y=77.175..106.125)
        ("J_SFP01", -3.53, 77.175, Z_PCBA_TOP, 48.73, 28.95, 9.80),
        # Real GCT USB4105-GF-A (7.35 x 8.94 x 3.31 mm, X=-0.80..6.55, Y=54.68..63.62)
        ("J_USBC", -0.80, 54.68, Z_PCBA_TOP, 7.35, 8.94, 3.31),
        # Molex 212528-0600 and 219116-0161 with latch and bent contacts, sales drawings 2125280600-SD and 2191161161-SD
        ("J_PWR_INT", 266.575, 100.83, Z_PCBA_TOP, 9.85, 12.22, 8.80),
        ("J_PWR_INT_B", 262.575, 100.68, Z_PCBB_BOT - 8.80, 9.85, 12.22, 8.80),
        ("J_PWR_AUX", 287.075, 98.91, Z_PCBA_TOP, 18.85, 12.24, 8.80),
        # Fifth bulk capacitor of each module (7.3 x 4.3 x 2.8 mm)
        ("C_M0_BLK4", 126.55, 95.40, Z_PCBA_TOP, 7.30, 4.30, 2.80),
        ("C_M1_BLK4", 197.85, 94.70, Z_PCBA_TOP, 7.30, 4.30, 2.80),
        ("C_M2_BLK4", 131.20, 93.95, Z_PCBB_BOT - 2.80, 7.30, 4.30, 2.80),
        ("C_M3_BLK4", 219.65, 94.55, Z_PCBB_BOT - 2.80, 7.30, 4.30, 2.80),
        # Real TE 1-2199230-6 M.2 Key-M 2230 + SSD envelopes (H 4.30 mm)
        ("J_M2_0", 239.0, 17.40, Z_PCBA_TOP, 22.0, 34.0, 4.30),
        ("J_M2_1", 272.0, 17.40, Z_PCBA_TOP, 22.0, 34.0, 4.30),
        ("J_M2_2", 238.0, 19.25, Z_PCBB_BOT - 4.30, 22.0, 34.0, 4.30),
        ("J_M2_3", 262.0, 19.25, Z_PCBB_BOT - 4.30, 22.0, 34.0, 4.30),
    ]
    for cname, cx, cy, cz, cdx, cdy, cdz in conns:
        cmds.append(box_cmd(cname, cx, cy, cz, cdx, cdy, cdz))
        conn_bodies.append(cname)
    cmds.append({"command": "material.assign", "params": {"bodies": conn_bodies, "material": "Plastic_Conn"}})

    cmds.extend(bridge_commands(with_board=True))
    cmds.append({"command": "component.activate", "params": {"component": 0}})
    return cmds


def check_full_assembly() -> tuple[int, int]:
    """Clash check of the cooling parts and fixings against both routed boards and the bridge.

    The four A256S models are left out: each has thousands of bodies, which exceeds the pair limit of one
    interference call. The SOM heights are covered by the envelopes of the cooling-only assembly.
    """
    cmds = [c for c in build_commands(include_full_pcbs=True) if not c["params"].get("name", "").startswith("A256S_")]
    own = [["PCB_A_Full", "PCB_A_Full"], ["PCB_B_Full", "PCB_B_Full"], ["Bridge_Board", "Bridge_Board"]]  # part-to-pad contacts inside a board
    cmds.append({"command": "inspect.interference", "params": {"exclude_pairs": own}})
    cmd_json, out_json = SCRATCH_RENDER / "sc_clash.json", SCRATCH_RENDER / "sc_clash_out.json"
    cmd_json.write_text(json.dumps(cmds), encoding="utf-8")
    subprocess.run(["solidcraft-cli", "run", str(cmd_json), "--validation", "off", "--results",
                    "--json-out", str(out_json), "--quiet"], check=True, capture_output=True, cwd=ROOT)
    res = json.loads(out_json.read_text(encoding="utf-8"))[-1]
    for h in res["interferences"][:30]:
        print(f"  CLASH: {h['a'][:70]} <-> {h['b'][:70]} vol={h['volume_mm3']:.3f} mm3")
    print(f"  checked {res['checked']} bodies")
    return res["count"], len(res["unchecked"]) + res["skipped_pairs"]


def run_build(stem: str, include_full_pcbs: bool) -> dict:
    json_path = MECH_DIR / f"{stem}.json"
    sc_path = MECH_DIR / f"{stem}.sc"
    step_path = MECH_DIR / f"{stem}.step"

    cmds = build_commands(include_full_pcbs=include_full_pcbs)
    json_path.write_text(json.dumps(cmds, indent=2) + "\n", encoding="utf-8")
    print(f"[{stem}] Wrote {len(cmds)} SolidCraft commands -> {json_path}")

    res = subprocess.run(
        [
            "solidcraft-cli", "run", str(json_path),
            "--param-check", "strict",
            "--validation", "each_feature",
            "--save", str(sc_path),
            "--out", str(step_path),
            "--quiet",
        ],
        capture_output=True, text=True, cwd=ROOT,  # STEP paths in the JSON are relative to the repository
    )
    if res.returncode != 0:
        print("STDOUT:", res.stdout[-2500:])
        print("STDERR:", res.stderr[-2500:])
        sys.exit(res.returncode)
    print(f"[{stem}] Saved {sc_path} ({sc_path.stat().st_size} bytes)")
    print(f"[{stem}] Saved {step_path} ({step_path.stat().st_size} bytes)")

    if include_full_pcbs:
        n_hits, n_open = check_full_assembly()
        print(f"[{stem}] clashes against both boards: {n_hits}, pairs not checked: {n_open}")
        with step_path.open("rb") as src, gzip.open(f"{step_path}.gz", "wb", 6) as dst:
            shutil.copyfileobj(src, dst)  # the plain STEP is above the 100 MB limit of common git hosts
        step_path.unlink()
        return {"interf": n_hits, "unchecked": n_open}

    check_json = SCRATCH_RENDER / f"sc_checks_{stem}.json"
    check_out = SCRATCH_RENDER / f"sc_checks_out_{stem}.json"
    check_json.write_text(json.dumps([
        {"command": "inspect.interference", "params": {}},
        {"command": "assembly.mass_properties", "params": {}},
    ], indent=2), encoding="utf-8")
    rc = subprocess.run(
        ["solidcraft-cli", "run", str(check_json), "--in", str(sc_path),
         "--results", "--json-out", str(check_out), "--quiet"],
        capture_output=True, text=True,
    )
    if rc.returncode != 0:
        print("CHECK STDERR:", rc.stderr[-2500:])
        sys.exit(rc.returncode)
    data = json.loads(check_out.read_text(encoding="utf-8"))
    interf = data[0]
    mass = data[1]
    print(f"[{stem}] B-Rep interference: checked={interf['checked']} count={interf['count']} unchecked={len(interf.get('unchecked', []))}")
    if interf["count"] > 0:
        for hit in interf["interferences"][:30]:
            print(f"  CLASH: {hit['a']} <-> {hit['b']} vol={hit['volume_mm3']:.3f} mm3")
    for occ in mass.get("occurrences", []):
        if occ.get("mass"):
            print(f"  Component {occ['name']:24s}: mass={occ['mass']['mass_kg']*1000:7.1f} g ({len(occ['bodies'])} bodies)")
    total_g = sum((o["mass"]["mass_kg"] * 1000.0) for o in mass.get("occurrences", []) if o.get("mass"))
    print(f"  TOTAL ASSEMBLY: {total_g:.1f} g")
    return {"interf": interf["count"], "checked": interf["checked"], "total_g": round(total_g, 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cooling", "full", "both"], default="both")
    args = ap.parse_args()
    MECH_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_RENDER.mkdir(parents=True, exist_ok=True)

    results = []
    if args.mode in ("cooling", "both"):
        results.append(run_build("toruscore_a4_cooling", include_full_pcbs=False))
    if args.mode in ("full", "both"):
        missing = [str(p) for p in (PCBA_STEP, PCBB_STEP, BRIDGE_STEP) if not p.exists()]
        if missing:
            sys.exit("Missing KiCad STEP exports: " + ", ".join(missing))
        results.append(run_build("toruscore_a4_full_assembly", include_full_pcbs=True))
    if any(r["interf"] or r.get("unchecked") for r in results):
        sys.exit("Parts overlap or were not checked, see the list above")


if __name__ == "__main__":
    main()
