#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate parametric SolidCraft v0.47.0 3D CAD assemblies for TorusCore-A4 Rev. 1.4.

Outputs in hardware/mechanical/:
  - toruscore_a4_cooling.{json,sc,step}        (cooling hardware + ref electronics envelope)
  - toruscore_a4_full_assembly.{json,sc,step}  (cooling hardware + REAL full-component KiCad PCBs)

Also runs native SolidCraft B-Rep verification:
  - inspect.interference
  - assembly.mass_properties

Coordinate convention (right-handed mm):
  +X: PCIe bracket (0.0) -> card tail (312.0)
  +Y: PCIe bottom edge (0.0) -> top MCIO edge (111.15)  [Y_mech = 111.15 - Y_kicad]
  +Z: PCB-A secondary face (0.0) -> PCB-A primary (1.57) -> Central VC HS (6.86..24.66)
      -> PCB-B (29.95..31.52) -> Backplate_PCB_B outer face (33.32 <= 34.79 CEM)
"""

import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MECH_DIR = ROOT / "hardware" / "mechanical"
PCBA_STEP = ROOT / "hardware" / "TorusCore_A4_Base" / "TorusCore_A4_Base.step"
PCBB_STEP = ROOT / "hardware" / "TorusCore_A4_Mezz" / "TorusCore_A4_Mezz.step"
SCRATCH_RENDER = pathlib.Path(
    "/tmp/toruscore/cooling_renders"
)

# Locked Rev. 1.4 dimensions (PCIe CEM 4.0/5.0/5.1 x16, DESIGN_SPEC.md, thermal_a4.py, build_pcbs.py)
PCB_A_L = 312.00
PCB_A_W = 111.15
PCB_A_T = 1.57

PCB_B_X0 = 63.00
PCB_B_Y0 = 13.00
PCB_B_L = 245.00
PCB_B_W = 98.00
PCB_B_T = 1.57
# Z_B4_KO cutout clearing J_PWR_AUX (12V-2x6)
PCB_B_KO_X0 = PCB_B_X0 + 212.00  # 275.00
PCB_B_KO_Y0 = 60.00              # 111.00 - 51.00

SOM_SIZE = 78.00
SOM_SOCK_H = 1.69  # HOLD AX-5: tall-profile LPCAMM2 socket (clears 1.13 mm bottom LPDDR5X)
SOM_PCB_T = 1.60
SOC_H = 2.00
SOC_W = 35.00
IND_484_H = 4.84
IND_280_H = 2.80

# Z-stack exact planes (1.57 mm dielectric + 0.065 mm outer Cu/mask in KiCad STEP exports)
Z_CU_STEP_OFF = 0.070
Z_BP_A_BOT = -2.55
Z_LINER_A_BOT = -1.55
Z_PCBA_BOT = 0.00
Z_PCBA_TOP = PCB_A_T                                        # 1.57 (STEP F.Cu = 1.64)
Z_SOM_A_BOT = Z_PCBA_TOP + SOM_SOCK_H                       # 3.26
Z_SOM_A_TOP = Z_SOM_A_BOT + SOM_PCB_T                       # 4.86
Z_HS_BOT = Z_SOM_A_TOP + SOC_H + Z_CU_STEP_OFF              # 6.93 (clears STEP SoC top 6.925!)
Z_HS_H = 17.80
Z_VC_T = 1.50
Z_FIN_H = Z_HS_H - 2.0 * Z_VC_T                             # 14.80
Z_HS_TOP = Z_HS_BOT + Z_HS_H                                # 24.73
Z_SOM_B_BOT = Z_HS_TOP + SOC_H + Z_CU_STEP_OFF              # 26.80 (clears STEP SoC bot 24.735!)
Z_SOM_B_TOP = Z_SOM_B_BOT + SOM_PCB_T                       # 28.40
Z_PCBB_BOT = Z_SOM_B_TOP + SOM_SOCK_H                       # 30.09
Z_PCBB_TOP = Z_PCBB_BOT + PCB_B_T                           # 31.66
Z_BP_B_T = 1.80
Z_BP_B_TOP = Z_PCBB_TOP + Z_BP_B_T                          # 33.46 (<= 34.79 CEM, 1.33 mm margin!)

# Central vapor-chamber + zipper/skived C1100 Cu fin core (D-16 Rev. 1.4 / D-22, PCIe CEM compliant)
HS_X0 = 59.00
HS_L = 176.00
HS_Y0 = 13.80   # Clears PCIe CEM 12.75 mm bottom step (Y_kicad = 98.40) by 1.05 mm
HS_W = 80.00    # Y_mech = 13.80..93.80 / Y_kicad = 17.35..97.35 (clears ALL 6 RA MCIO 4i courtyards!)
FIN_N = 42
FIN_T = 0.15
FIN_PITCH = (HS_W - FIN_N * FIN_T) / (FIN_N - 1) + FIN_T    # 1.948 mm pitch (1.798 mm gap, Pareto quiet core)
POCKET_DEEP = 3.85
POCKET_SHALLOW = 1.80

# Exact coaxial SOM positions (X0, Y0 in mechanical coords, matching build_pcbs.py to 0.000 mm!)
SOM_A = [("M0", 65.00, 14.00), ("M1", 151.00, 14.00)]
SOM_B = [("M2", 65.00, 14.00), ("M3", 151.00, 14.00)]

# SOM internal local coords from a256s_mechanical_drawing.png (origin = SOM bottom-left)
SOC_LX, SOC_LY = 21.5, 13.5
IND484_L = [(7.0, 62.5, 4.6, 4.6), (17.0, 62.5, 4.6, 4.6)]
IND280_L = [(42.5, 60.5, 6.8, 7.3), (53.5, 60.5, 6.8, 7.3)]
P_DEEP_LOCAL = (5.0, 56.0, 23.0, 17.5)
P_SHALLOW_LOCAL = (40.5, 58.0, 22.0, 12.5)
# Mirrored X for PCB-B SOMs (MECH-1: flipped 180 deg face-down -> deep sits opposite shallow! 12.15 mm core!)
P_DEEP_LOCAL_B = (SOM_SIZE - P_DEEP_LOCAL[0] - P_DEEP_LOCAL[2], P_DEEP_LOCAL[1], P_DEEP_LOCAL[2], P_DEEP_LOCAL[3])
P_SHALLOW_LOCAL_B = (SOM_SIZE - P_SHALLOW_LOCAL[0] - P_SHALLOW_LOCAL[2], P_SHALLOW_LOCAL[1], P_SHALLOW_LOCAL[2], P_SHALLOW_LOCAL[3])

# Coaxial conductive 0V bosses inside Central_VC_Heatsink (matching pcba_bosses & pcbb_bosses in build_pcbs.py)
BOSS_0V_COORDS = [(147.0, 17.65), (147.0, 66.15), (233.0, 17.65), (233.0, 67.15)]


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


def build_commands(include_full_pcbs: bool = False) -> list[dict]:
    cmds: list[dict] = [
        {"command": "document.units", "params": {"units": "mm"}},
        {"command": "parameters.add", "params": {"name": "HS_L", "expression": f"{HS_L} mm", "comment": "Central VC fin core length"}},
        {"command": "parameters.add", "params": {"name": "HS_W", "expression": f"{HS_W} mm", "comment": "PCIe-CEM-clear width (MCIO + 12.75 mm step)"}},
        {"command": "parameters.add", "params": {"name": "HS_H", "expression": f"{Z_HS_H} mm", "comment": "Total central VC+fin height"}},
        {"command": "parameters.add", "params": {"name": "VC_T", "expression": f"{Z_VC_T} mm", "comment": "Cu vapor chamber plate thickness"}},
        {"command": "parameters.add", "params": {"name": "FIN_H", "expression": f"{Z_FIN_H} mm", "comment": "Skived/zipper fin height"}},
        {"command": "parameters.add", "params": {"name": "FIN_T", "expression": f"{FIN_T} mm", "comment": "C1100 Cu fin thickness"}},
        {"command": "parameters.add", "params": {"name": "POCKET_DEEP", "expression": f"{POCKET_DEEP} mm", "comment": "CNC pocket for 4.84 mm ind"}},
        {"command": "parameters.add", "params": {"name": "POCKET_SHALLOW", "expression": f"{POCKET_SHALLOW} mm", "comment": "CNC pocket for 2.80 mm ind"}},
        {"command": "parameters.add", "params": {"name": "Z_TOTAL", "expression": f"{Z_BP_B_TOP} mm", "comment": "Dual-Slot primary Z (<= 34.79 CEM)"}},
        {"command": "material.create", "params": {"name": "Copper_C1100", "density_g_cm3": 8.96, "color": "#d4834b", "pbr": {"metallic": 0.95, "roughness": 0.28, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Aluminum_6061_T6", "density_g_cm3": 2.70, "color": "#aeb6bf", "pbr": {"metallic": 0.90, "roughness": 0.34, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Anodized_Al_Black", "density_g_cm3": 2.70, "color": "#2f3640", "pbr": {"metallic": 0.55, "roughness": 0.42, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "FR4_PCB", "density_g_cm3": 1.85, "color": "#1e6f4c", "pbr": {"metallic": 0.05, "roughness": 0.55, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Kapton_Liner", "density_g_cm3": 1.42, "color": "#c98b1e", "pbr": {"metallic": 0.02, "roughness": 0.45, "dielectric_ior": 1.6}}},
        {"command": "material.create", "params": {"name": "Silicon_IC", "density_g_cm3": 2.33, "color": "#3d4043", "pbr": {"metallic": 0.20, "roughness": 0.35, "dielectric_ior": 1.5}}},
        {"command": "material.create", "params": {"name": "Plastic_Conn", "density_g_cm3": 1.35, "color": "#22252a", "pbr": {"metallic": 0.02, "roughness": 0.60, "dielectric_ior": 1.5}}},
    ]

    # 1. Central_VC_Heatsink (17.80 mm Z, 80.0 mm W, 176.0 mm L, 44 fins, opposing pockets)
    cmds.append({"command": "component.create", "params": {"name": "Central_VC_Heatsink", "activate": True, "grounded": True}})
    vc_bodies = ["VC_Bot_Plate", "VC_Top_Plate"]
    cmds.append(box_cmd("VC_Bot_Plate", HS_X0, HS_Y0, Z_HS_BOT, HS_L, HS_W, Z_VC_T))
    cmds.append(box_cmd("VC_Top_Plate", HS_X0, HS_Y0, Z_HS_TOP - Z_VC_T, HS_L, HS_W, Z_VC_T))

    pocket_boss_bodies: list[str] = []
    for idx, (_, sx, sy) in enumerate(SOM_A):
        px, py, pdx, pdy = sx + P_DEEP_LOCAL[0], sy + P_DEEP_LOCAL[1], P_DEEP_LOCAL[2], P_DEEP_LOCAL[3]
        bname = f"VC_PocketWall_A_{idx}"
        cmds.append(box_cmd(bname, px - 1.0, py - 1.0, Z_HS_BOT + POCKET_DEEP, pdx + 2.0, pdy + 2.0, 1.00))
        pocket_boss_bodies.append(bname)
    for idx, (_, sx, sy) in enumerate(SOM_B):
        px, py, pdx, pdy = sx + P_DEEP_LOCAL_B[0], sy + P_DEEP_LOCAL_B[1], P_DEEP_LOCAL_B[2], P_DEEP_LOCAL_B[3]
        bname = f"VC_PocketWall_B_{idx}"
        cmds.append(box_cmd(bname, px - 1.0, py - 1.0, Z_HS_TOP - POCKET_DEEP - 1.00, pdx + 2.0, pdy + 2.0, 1.00))
        pocket_boss_bodies.append(bname)
    for idx, (_, sx, sy) in enumerate(SOM_A):
        px, py, pdx, pdy = sx + P_SHALLOW_LOCAL[0], sy + P_SHALLOW_LOCAL[1], P_SHALLOW_LOCAL[2], P_SHALLOW_LOCAL[3]
        bname = f"VC_ShalFloor_A_{idx}"
        cmds.append(box_cmd(bname, px - 0.5, py - 0.5, Z_HS_BOT + POCKET_SHALLOW, pdx + 1.0, pdy + 1.0, 0.40))
        pocket_boss_bodies.append(bname)
    for idx, (_, sx, sy) in enumerate(SOM_B):
        px, py, pdx, pdy = sx + P_SHALLOW_LOCAL_B[0], sy + P_SHALLOW_LOCAL_B[1], P_SHALLOW_LOCAL_B[2], P_SHALLOW_LOCAL_B[3]
        bname = f"VC_ShalFloor_B_{idx}"
        cmds.append(box_cmd(bname, px - 0.5, py - 0.5, Z_HS_TOP - POCKET_SHALLOW - 0.40, pdx + 1.0, pdy + 1.0, 0.40))
        pocket_boss_bodies.append(bname)

    deep_rects_a = [(sx + P_DEEP_LOCAL[0] - 1.0, sy + P_DEEP_LOCAL[1] - 1.0,
                     sx + P_DEEP_LOCAL[0] + P_DEEP_LOCAL[2] + 1.0, sy + P_DEEP_LOCAL[1] + P_DEEP_LOCAL[3] + 1.0)
                    for _, sx, sy in SOM_A]
    deep_rects_b = [(sx + P_DEEP_LOCAL_B[0] - 1.0, sy + P_DEEP_LOCAL_B[1] - 1.0,
                     sx + P_DEEP_LOCAL_B[0] + P_DEEP_LOCAL_B[2] + 1.0, sy + P_DEEP_LOCAL_B[1] + P_DEEP_LOCAL_B[3] + 1.0)
                    for _, sx, sy in SOM_B]
    shal_rects_a = [(sx + P_SHALLOW_LOCAL[0] - 0.5, sy + P_SHALLOW_LOCAL[1] - 0.5,
                     sx + P_SHALLOW_LOCAL[0] + P_SHALLOW_LOCAL[2] + 0.5, sy + P_SHALLOW_LOCAL[1] + P_SHALLOW_LOCAL[3] + 0.5)
                    for _, sx, sy in SOM_A]
    shal_rects_b = [(sx + P_SHALLOW_LOCAL_B[0] - 0.5, sy + P_SHALLOW_LOCAL_B[1] - 0.5,
                     sx + P_SHALLOW_LOCAL_B[0] + P_SHALLOW_LOCAL_B[2] + 0.5, sy + P_SHALLOW_LOCAL_B[1] + P_SHALLOW_LOCAL_B[3] + 0.5)
                    for _, sx, sy in SOM_B]

    def fin_segments_in_x(fy0: float, fy1: float) -> list[tuple[float, float, float, float]]:
        xs = {HS_X0, HS_X0 + HS_L}
        for rlist in (deep_rects_a, deep_rects_b, shal_rects_a, shal_rects_b):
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
                    z0 = max(z0, Z_HS_BOT + POCKET_DEEP + 1.00)
            for rx0, ry0, rx1, ry1 in shal_rects_a:
                if fy1 > ry0 and fy0 < ry1 and rx0 <= mid <= rx1:
                    z0 = max(z0, Z_HS_BOT + POCKET_SHALLOW + 0.40)
            for rx0, ry0, rx1, ry1 in deep_rects_b:
                if fy1 > ry0 and fy0 < ry1 and rx0 <= mid <= rx1:
                    z1 = min(z1, Z_HS_TOP - POCKET_DEEP - 1.00)
            for rx0, ry0, rx1, ry1 in shal_rects_b:
                if fy1 > ry0 and fy0 < ry1 and rx0 <= mid <= rx1:
                    z1 = min(z1, Z_HS_TOP - POCKET_SHALLOW - 0.40)
            if z1 - z0 >= 0.5:
                segs.append((a, b, z0, z1))
        return segs

    cu_bodies = list(vc_bodies) + pocket_boss_bodies
    for rx0, ry0, rx1, ry1 in deep_rects_a + shal_rects_a:
        cmds.append(box_cmd("cut_bot", rx0, ry0, Z_HS_BOT - 0.05, rx1 - rx0, ry1 - ry0, Z_VC_T + 0.10,
                            op="cut", targets=["VC_Bot_Plate"]))
    for rx0, ry0, rx1, ry1 in deep_rects_b + shal_rects_b:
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

    # Coaxial conductive 0V bosses (clear of KiCad outer copper + 0.04 mm visual MountingHole gold ring)
    for i, (gx, gy) in enumerate(BOSS_0V_COORDS):
        cmds.append(cyl_cmd(f"Hole_0V_Bot_{i}", gx, gy, Z_HS_BOT - 0.1, 2.85, Z_VC_T + 0.2,
                            op="cut", targets=["VC_Bot_Plate"]))
        cmds.append(cyl_cmd(f"Hole_0V_Top_{i}", gx, gy, Z_HS_TOP - Z_VC_T - 0.1, 2.85, Z_VC_T + 0.2,
                            op="cut", targets=["VC_Top_Plate"]))
        bn = f"Boss_0V_{i}"
        cmds.append(cyl_cmd(bn, gx, gy, Z_PCBA_TOP + 0.14, 2.8, (Z_PCBB_BOT - Z_PCBA_TOP) - 0.28))
        cu_bodies.append(bn)

    cmds.append({"command": "material.assign", "params": {"bodies": cu_bodies, "material": "Copper_C1100"}})

    # 2. Backplate_PCB_A (1.00 mm Al + 0.10 mm Kapton @ Z=-2.40..-1.30, <= 2.67 mm CEM, clears B.Cu SMDs + THT pins)
    cmds.append({"command": "component.create", "params": {"name": "Backplate_PCB_A", "parent": 0, "activate": True}})
    cmds.append(box_cmd("Kapton_Liner_A", 2.0, 13.0, Z_LINER_A_BOT, PCB_A_L - 4.0, 96.5, 0.10))
    cmds.append(box_cmd("Al_Backplate_A", 2.0, 13.0, Z_BP_A_BOT, PCB_A_L - 4.0, 96.5, 1.00))
    # Rear service access window for J_SWD (PinHeader_1x04 vertical at X=34, Y_mech=23.15)
    cmds.append(box_cmd("Cut_SWD_K", 30.0, 16.0, Z_LINER_A_BOT - 0.05, 8.0, 14.5, 0.20,
                        op="cut", targets=["Kapton_Liner_A"]))
    cmds.append(box_cmd("Cut_SWD_A", 30.0, 16.0, Z_BP_A_BOT - 0.05, 8.0, 14.5, 1.10,
                        op="cut", targets=["Al_Backplate_A"]))
    cmds.append({"command": "material.assign", "params": {"bodies": ["Kapton_Liner_A"], "material": "Kapton_Liner"}})
    cmds.append({"command": "material.assign", "params": {"bodies": ["Al_Backplate_A"], "material": "Aluminum_6061_T6"}})

    # 3. Backplate_PCB_B (1.80 mm 6061-T6 outer plate w/ Z_B4_KO cutout + inner 1.35 mm CNC SMD relief pocket)
    cmds.append({"command": "component.create", "params": {"name": "Backplate_PCB_B", "parent": 0, "activate": True}})
    cmds.append(box_cmd("Al_Backplate_B", PCB_B_X0, PCB_B_Y0, Z_PCBB_TOP + 0.06, PCB_B_L, PCB_B_W, Z_BP_B_T - 0.06))
    cmds.append(box_cmd("BP_B_KO_Cut", PCB_B_KO_X0, PCB_B_KO_Y0, Z_PCBB_TOP - 0.1, 34.0, 52.0, Z_BP_B_T + 0.2,
                        op="cut", targets=["Al_Backplate_B"]))
    # Inner CNC SMD relief pocket clearing PCB-B B.Cu 0201/0402/0805 passive row (X=66..231, Y=64..72, leaves 0.45 mm Al skin)
    cmds.append(box_cmd("BP_B_SMD_Pocket", 66.0, 64.0, Z_PCBB_TOP - 0.02, 165.0, 8.5, 1.35,
                        op="cut", targets=["Al_Backplate_B"]))
    # Second shallow CNC relief pocket clearing 8x C_0201_0603Metric TX AC-coupling caps at Y_mech=80.7, X_mech=76.5..203.7 (leaves 0.95 mm skin)
    cmds.append(box_cmd("BP_B_SMD_Pocket_2", 72.0, 78.5, Z_PCBB_TOP - 0.02, 136.0, 4.5, 0.85,
                        op="cut", targets=["Al_Backplate_B"]))
    # Through-hole access window clearing J_MGMT_INT_B (2x10 header tails) + shallow pocket for J_PWR_INT_B (Micro-Fit+ tails)
    cmds.append(box_cmd("BP_B_MGMT_Cut", 244.5, 103.5, Z_PCBB_TOP - 0.1, 26.3, 5.8, Z_BP_B_T + 0.2,
                        op="cut", targets=["Al_Backplate_B"]))
    cmds.append(box_cmd("BP_B_PWR_Cut", 292.0, 29.5, Z_PCBB_TOP - 0.02, 10.0, 7.0, 0.85,
                        op="cut", targets=["Al_Backplate_B"]))
    cmds.append({"command": "material.assign", "params": {"bodies": ["Al_Backplate_B"], "material": "Aluminum_6061_T6"}})

    # 4. Switch_Heatsink_U_SW (15 x 15 x 10 mm anodized Al finned heatsink over PI7C9X3G808GP)
    sw_cx, sw_cy = 45.0, PCB_A_W - 68.0
    cmds.append({"command": "component.create", "params": {"name": "Switch_Heatsink_U_SW", "parent": 0, "activate": True}})
    sw_bodies = ["SW_HS_Base"]
    cmds.append(box_cmd("SW_HS_Base", sw_cx - 7.5, sw_cy - 7.5, Z_PCBA_TOP + 1.87, 15.0, 15.0, 2.0))
    for k in range(7):
        fn = f"SW_HS_Fin_{k}"
        cmds.append(box_cmd(fn, sw_cx - 7.5, sw_cy - 7.5 + k * 2.33, Z_PCBA_TOP + 3.87, 15.0, 1.0, 8.0))
        sw_bodies.append(fn)
    cmds.append({"command": "material.assign", "params": {"bodies": sw_bodies, "material": "Anodized_Al_Black"}})

    # 5. DualSlot_Bracket_Shroud (PCIe faceplate w/ Slot 1 SFP+/USBC cutouts + Slot 2 open exhaust + Dual-4028 tail kit)
    cmds.append({"command": "component.create", "params": {"name": "DualSlot_Bracket_Shroud", "parent": 0, "activate": True}})
    cmds.append(box_cmd("PCIe_DualSlot_Bracket", -1.5, -2.0, Z_BP_A_BOT - 0.5, 1.2, 118.0, 36.2))
    cmds.append(box_cmd("Cut_SFP01", -2.0, 76.0, 1.6, 2.5, 31.2, 12.6, op="cut", targets=["PCIe_DualSlot_Bracket"]))
    cmds.append(box_cmd("Cut_USBC", -2.0, 54.0, 1.6, 2.5, 10.5, 4.4, op="cut", targets=["PCIe_DualSlot_Bracket"]))
    cmds.append(box_cmd("Cut_Exhaust", -2.0, 13.5, 7.5, 2.5, 80.5, 17.0, op="cut", targets=["PCIe_DualSlot_Bracket"]))
    cmds.append(box_cmd("Shroud_Bot_Strip", HS_X0, 12.80, Z_HS_BOT + Z_VC_T, HS_L, 0.8, Z_FIN_H))
    cmds.append(box_cmd("Shroud_Top_Strip", HS_X0, 94.00, Z_HS_BOT + Z_VC_T, HS_L, 0.8, Z_FIN_H))
    # Optional Mode B1 ATX Workstation removable tail fan kit: 2x Sanyo Denki San Ace 40 9GA0412P3J01 (40x40x28 mm)
    # 40.0 mm Z fits 40.64 mm Dual-Slot pitch with 0.64 mm inter-slot clearance; bare card remains 33.32 <= 34.79 mm CEM.
    cmds.append(box_cmd("Fan_4028_Bot", 313.0, 13.5, -2.0, 28.0, 40.0, 40.0))
    cmds.append(box_cmd("Fan_4028_Top", 313.0, 54.5, -2.0, 28.0, 40.0, 40.0))
    cmds.append(cyl_cmd("Fan_Hole_Bot", 312.5, 33.5, 18.0, 18.0, 29.0, axis="X", op="cut", targets=["Fan_4028_Bot"]))
    cmds.append(cyl_cmd("Fan_Hole_Top", 312.5, 74.5, 18.0, 18.0, 29.0, axis="X", op="cut", targets=["Fan_4028_Top"]))
    cmds.append({"command": "material.assign", "params": {"bodies": ["PCIe_DualSlot_Bracket", "Shroud_Bot_Strip", "Shroud_Top_Strip"], "material": "Aluminum_6061_T6"}})
    cmds.append({"command": "material.assign", "params": {"bodies": ["Fan_4028_Bot", "Fan_4028_Top"], "material": "Anodized_Al_Black"}})

    if include_full_pcbs:
        # Insert real full-component KiCad STEP exports aligned to exact mechanical datums!
        cmds.append({"command": "component.activate", "params": {"component": 0}})
        cmds.append({
            "command": "file.insert_step",
            "params": {
                "path": str(PCBA_STEP),
                "name": "PCB_A_Full",
                "matrix": [1.0, 0.0, 0.0, 0.0,
                           0.0, 1.0, 0.0, 111.15,
                           0.0, 0.0, 1.0, 0.0],
            },
        })
        cmds.append({
            "command": "file.insert_step",
            "params": {
                "path": str(PCBB_STEP),
                "name": "PCB_B_Full",
                "matrix": [-1.0, 0.0, 0.0, 308.0,
                           0.0, 1.0, 0.0, 111.0,
                           0.0, 0.0, -1.0, Z_PCBB_TOP],
            },
        })
        return cmds

    # 6. Reference_Electronics (lightweight envelope for cooling-only CAD)
    cmds.append({"command": "component.create", "params": {"name": "Reference_Electronics", "parent": 0, "activate": True}})
    pcb_bodies = ["PCB_A", "PCB_B"]
    cmds.append(box_cmd("PCB_A", 0.0, 12.75, Z_PCBA_BOT, PCB_A_L, PCB_A_W - 12.75, PCB_A_T))
    cmds.append(box_cmd("PCB_A_Finger", 45.0, 0.0, Z_PCBA_BOT, 84.3, 12.75, PCB_A_T))
    pcb_bodies.append("PCB_A_Finger")
    cmds.append(box_cmd("PCB_B", PCB_B_X0, PCB_B_Y0, Z_PCBB_BOT, PCB_B_L, PCB_B_W, PCB_B_T))
    cmds.append(box_cmd("PCB_B_KO", PCB_B_KO_X0, PCB_B_KO_Y0, Z_PCBB_BOT - 0.1, 34.0, 52.0, PCB_B_T + 0.2,
                        op="cut", targets=["PCB_B"]))
    for _, sx, sy in SOM_A:
        pcb_bodies.append(f"SOM_PCB_{sx:.0f}")
        cmds.append(box_cmd(f"SOM_PCB_{sx:.0f}", sx, sy, Z_SOM_A_BOT, SOM_SIZE, SOM_SIZE, SOM_PCB_T))
    for _, sx, sy in SOM_B:
        pcb_bodies.append(f"SOM_PCB_B_{sx:.0f}")
        cmds.append(box_cmd(f"SOM_PCB_B_{sx:.0f}", sx, sy, Z_SOM_B_BOT, SOM_SIZE, SOM_SIZE, SOM_PCB_T))
    cmds.append({"command": "material.assign", "params": {"bodies": pcb_bodies, "material": "FR4_PCB"}})

    ic_bodies = ["U_SW_Pkg"]
    cmds.append(box_cmd("U_SW_Pkg", sw_cx - 7.5, sw_cy - 7.5, Z_PCBA_TOP, 15.0, 15.0, 1.75))
    for slabel, sx, sy in SOM_A:
        dn = f"SoC_{slabel}"
        cmds.append(box_cmd(dn, sx + SOC_LX, sy + SOC_LY, Z_SOM_A_TOP, SOC_W, SOC_W, SOC_H - 0.02))
        ic_bodies.append(dn)
        for k, (lx, ly, lw, lh) in enumerate(IND484_L):
            bn = f"Ind484_{slabel}_{k}"
            cmds.append(box_cmd(bn, sx + lx, sy + ly, Z_SOM_A_TOP, lw, lh, IND_484_H))
            ic_bodies.append(bn)
        for k, (lx, ly, lw, lh) in enumerate(IND280_L):
            bn = f"Ind280_{slabel}_{k}"
            cmds.append(box_cmd(bn, sx + lx, sy + ly, Z_SOM_A_TOP, lw, lh, IND_280_H))
            ic_bodies.append(bn)
    for slabel, sx, sy in SOM_B:
        dn = f"SoC_{slabel}"
        cmds.append(box_cmd(dn, sx + (SOM_SIZE - SOC_LX - SOC_W), sy + SOC_LY, Z_SOM_B_BOT - SOC_H + 0.02, SOC_W, SOC_W, SOC_H - 0.02))
        ic_bodies.append(dn)
        for k, (lx, ly, lw, lh) in enumerate(IND484_L):
            bn = f"Ind484_{slabel}_{k}"
            cmds.append(box_cmd(bn, sx + (SOM_SIZE - lx - lw), sy + ly, Z_SOM_B_BOT - IND_484_H, lw, lh, IND_484_H))
            ic_bodies.append(bn)
        for k, (lx, ly, lw, lh) in enumerate(IND280_L):
            bn = f"Ind280_{slabel}_{k}"
            cmds.append(box_cmd(bn, sx + (SOM_SIZE - lx - lw), sy + ly, Z_SOM_B_BOT - IND_280_H, lw, lh, IND_280_H))
            ic_bodies.append(bn)
    cmds.append({"command": "material.assign", "params": {"bodies": ic_bodies, "material": "Silicon_IC"}})

    conn_bodies = []
    conns = [
        ("J_SFP01", 1.2, PCB_A_W - 34.5, Z_PCBA_TOP, 47.0, 30.0, 12.2),
        ("J_USBC", 2.8, PCB_A_W - 56.5, Z_PCBA_TOP, 7.35, 8.94, 3.26),
        ("J_INT1", 66.0, PCB_A_W - 17.0, Z_PCBA_TOP, 22.0, 14.0, 6.0),
        ("J_INT2", 113.5, PCB_A_W - 17.0, Z_PCBA_TOP, 22.0, 14.0, 6.0),
        ("J_BRIDGE_A", 184.0, PCB_A_W - 17.0, Z_PCBA_TOP, 22.0, 14.0, 6.0),
        ("J_INT1_B", PCB_B_X0 + 4.0, 111.0 - 16.5, Z_PCBB_BOT - 6.0, 22.0, 14.0, 6.0),
        ("J_INT2_B", PCB_B_X0 + 52.0, 111.0 - 16.5, Z_PCBB_BOT - 6.0, 22.0, 14.0, 6.0),
        ("J_BRIDGE_B", PCB_B_X0 + 137.0, 111.0 - 16.5, Z_PCBB_BOT - 6.0, 22.0, 14.0, 6.0),
        ("J_PWR_AUX", 284.0, PCB_A_W - 17.5, Z_PCBA_TOP, 25.0, 15.0, 14.0),
        ("J_M2_0", 239.0, PCB_A_W - 95.5, Z_PCBA_TOP, 22.0, 34.0, 4.4),
        ("J_M2_1", 272.0, PCB_A_W - 95.5, Z_PCBA_TOP, 22.0, 34.0, 4.4),
        ("J_M2_2", 238.0, 111.0 - 91.5, Z_PCBB_BOT - 4.4, 22.0, 34.0, 4.4),
        ("J_M2_3", 262.0, 111.0 - 91.5, Z_PCBB_BOT - 4.4, 22.0, 34.0, 4.4),
    ]
    for cname, cx, cy, cz, cdx, cdy, cdz in conns:
        cmds.append(box_cmd(cname, cx, cy, cz, cdx, cdy, cdz))
        conn_bodies.append(cname)
    cmds.append({"command": "material.assign", "params": {"bodies": conn_bodies, "material": "Plastic_Conn"}})

    cmds.append({"command": "component.activate", "params": {"component": 0}})
    return cmds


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
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        print("STDOUT:", res.stdout[-2500:])
        print("STDERR:", res.stderr[-2500:])
        sys.exit(res.returncode)
    print(f"[{stem}] Saved {sc_path} ({sc_path.stat().st_size} bytes)")
    print(f"[{stem}] Saved {step_path} ({step_path.stat().st_size} bytes)")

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

    if args.mode in ("cooling", "both"):
        run_build("toruscore_a4_cooling", include_full_pcbs=False)
    if args.mode in ("full", "both"):
        if not PCBA_STEP.exists() or not PCBB_STEP.exists():
            sys.exit(f"Missing KiCad STEP exports: {PCBA_STEP} / {PCBB_STEP}")
        run_build("toruscore_a4_full_assembly", include_full_pcbs=True)


if __name__ == "__main__":
    main()
