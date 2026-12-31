#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Generate multi-material B-Rep 3D STEP models for all 24 custom TorusCore-A4 parts.

Outputs .step files into hardware/libraries/TorusCore_A4.3dshapes/ using SolidCraft v0.47.0.
Coordinate convention (verified empirically against KiCad 10 stdlib STEP exports):
  X_3d = X_fp
  Y_3d = -Y_fp
  Z_3d = 0.0 at F.Cu seating plane (+Z upward, -Z THT pins extending below PCB)
"""

import concurrent.futures
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "hardware" / "libraries" / "TorusCore_A4.3dshapes"

MATERIALS = [
    {"command": "material.create", "params": {"name": "Black_Pkg", "density_g_cm3": 1.90, "color": "#24272c", "pbr": {"metallic": 0.05, "roughness": 0.58, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Dark_Conn", "density_g_cm3": 1.40, "color": "#1c1f24", "pbr": {"metallic": 0.02, "roughness": 0.62, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Stainless_Steel", "density_g_cm3": 7.90, "color": "#b8c0c8", "pbr": {"metallic": 0.92, "roughness": 0.28, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Gold_Plating", "density_g_cm3": 19.30, "color": "#d4af37", "pbr": {"metallic": 0.98, "roughness": 0.20, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Brass_Metal", "density_g_cm3": 8.50, "color": "#c9a24b", "pbr": {"metallic": 0.92, "roughness": 0.26, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "FR4_Green", "density_g_cm3": 1.85, "color": "#1e6f4c", "pbr": {"metallic": 0.05, "roughness": 0.52, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Ferrite_Gray", "density_g_cm3": 4.80, "color": "#454a52", "pbr": {"metallic": 0.15, "roughness": 0.65, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Ceramic_Tan", "density_g_cm3": 3.90, "color": "#b09671", "pbr": {"metallic": 0.05, "roughness": 0.50, "dielectric_ior": 1.6}}},
    {"command": "material.create", "params": {"name": "Silicon_Die", "density_g_cm3": 2.33, "color": "#40454d", "pbr": {"metallic": 0.25, "roughness": 0.30, "dielectric_ior": 1.5}}},
    {"command": "material.create", "params": {"name": "Solder_Silver", "density_g_cm3": 7.40, "color": "#cfd4da", "pbr": {"metallic": 0.90, "roughness": 0.32, "dielectric_ior": 1.5}}},
]


def bx(name: str, x: float, y: float, z: float, dx: float, dy: float, dz: float,
       op: str = "new", targets: list[str] | None = None) -> dict:
    p: dict = {
        "length": round(dx, 4),
        "width": round(dy, 4),
        "height": round(dz, 4),
        "corner": [round(x, 4), round(y, 4), round(z, 4)],
        "operation": op,
    }
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.box", "params": p}


def cy(name: str, x: float, y: float, z: float, r: float, h: float,
       axis: str = "Z", op: str = "new", targets: list[str] | None = None) -> dict:
    p: dict = {
        "radius": round(r, 4),
        "height": round(h, 4),
        "base": [round(x, 4), round(y, 4), round(z, 4)],
        "axis": axis,
        "operation": op,
    }
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.cylinder", "params": p}


def mat(bodies: list[str], name: str) -> dict:
    return {"command": "material.assign", "params": {"bodies": bodies, "material": name}}


def build_specs() -> dict[str, list[dict]]:
    specs: dict[str, list[dict]] = {}

    # 1. Oscillator_HCSL_3225_6P (TI LMK6H, package DLE: 3.2 x 2.5 x 1.00 mm)
    specs["Oscillator_HCSL_3225_6P"] = [
        bx("Body", -1.60, -1.25, 0.03, 3.20, 2.50, 0.95),
        cy("Pin1", -1.15, -0.80, 0.98, 0.16, 0.02),
        mat(["Body"], "Black_Pkg"),
        mat(["Pin1"], "Ceramic_Tan"),
    ]
    osc_pads = []
    for i, px in enumerate((-1.15, 0.0, 1.15)):
        for row, py in (("S", -0.80), ("N", 0.80)):
            pn = f"Pad_{row}_{i}"
            specs["Oscillator_HCSL_3225_6P"].append(bx(pn, px - 0.30, py - 0.30, 0.0, 0.60, 0.60, 0.03))
            osc_pads.append(pn)
    specs["Oscillator_HCSL_3225_6P"].append(mat(osc_pads, "Solder_Silver"))

    # 2. Amphenol_MCIO_4i_RA_G97R21312HR (20.4 x 12.4 x 6.0 mm, mouth facing +Y_3d)
    mcio_pins = []
    cmds = [
        bx("Housing", -9.6, -6.0, 0.15, 19.2, 12.0, 5.45),
        bx("Mouth_Cut", -6.4, 0.2, 1.05, 12.8, 6.0, 3.65, op="cut", targets=["Housing"]),
        bx("Shield_Top", -10.2, -6.2, 5.60, 20.4, 12.4, 0.40),
        bx("Shield_L", -10.2, -6.2, 0.0, 0.60, 12.4, 5.60),
        bx("Shield_R", 9.6, -6.2, 0.0, 0.60, 12.4, 5.60),
        bx("Tongue", -5.8, -1.0, 2.55, 11.6, 5.6, 0.65),
        mat(["Housing", "Tongue"], "Dark_Conn"),
        mat(["Shield_Top", "Shield_L", "Shield_R"], "Stainless_Steel"),
    ]
    for i in range(19):
        px = -5.4 + i * 0.60
        pn = f"PinA_{i}"
        cmds.append(bx(pn, px - 0.12, -2.8, 0.0, 0.24, 1.1, 0.25))
        mcio_pins.append(pn)
    cmds.append(mat(mcio_pins, "Gold_Plating"))
    specs["Amphenol_MCIO_4i_RA_G97R21312HR"] = cmds

    # 3. Axera_A256S_LPCAMM2_644P (78x78 mm full SOM stack, Y_3d = 0..78.0)
    som = [
        bx("LPCAMM2_Socket", 4.0, 58.0, 0.0, 70.0, 19.0, 1.69),
        bx("SOM_PCB", 0.0, 0.0, 1.69, 78.0, 78.0, 1.60),
        bx("AX8860_SoC", 21.5, 13.5, 3.29, 35.0, 35.0, 1.98),
        bx("Ind484_0", 7.0, 62.5, 3.29, 4.6, 4.6, 4.84),
        bx("Ind484_1", 17.0, 62.5, 3.29, 4.6, 4.6, 4.84),
        bx("Ind280_0", 42.5, 60.5, 3.29, 6.8, 7.3, 2.80),
        bx("Ind280_1", 53.5, 60.5, 3.29, 6.8, 7.3, 2.80),
        # 4x bottom LPDDR5X packages (Z = 0.56..1.69 -> 0.56 mm clear of carrier!)
        bx("DDR_0", 8.5, 19.0, 0.56, 12.0, 14.5, 1.13),
        bx("DDR_1", 8.5, 36.0, 0.56, 12.0, 14.5, 1.13),
        bx("DDR_2", 57.5, 19.0, 0.56, 12.0, 14.5, 1.13),
        bx("DDR_3", 57.5, 36.0, 0.56, 12.0, 14.5, 1.13),
    ]
    for hi, (hx, hy) in enumerate([(2.64, 66.48), (39.00, 66.48), (75.36, 66.48), (3.50, 3.50), (74.50, 3.50)]):
        som.append(cy(f"M3_Hole_{hi}", hx, hy, 1.55, 1.60, 1.90, op="cut", targets=["SOM_PCB"]))
        if hi < 3:
            som.append(cy(f"M3_Sock_{hi}", hx, hy, -0.1, 1.60, 1.90, op="cut", targets=["LPCAMM2_Socket"]))
    som += [
        mat(["LPCAMM2_Socket"], "Dark_Conn"),
        mat(["SOM_PCB"], "FR4_Green"),
        mat(["AX8860_SoC", "DDR_0", "DDR_1", "DDR_2", "DDR_3"], "Silicon_Die"),
        mat(["Ind484_0", "Ind484_1", "Ind280_0", "Ind280_1"], "Ferrite_Gray"),
    ]
    specs["Axera_A256S_LPCAMM2_644P"] = som

    # 4. Bourns_SRP1038A (10.0 x 10.0 x 3.80 mm)
    specs["Bourns_SRP1038A"] = [
        bx("Body", -5.0, -5.0, 0.05, 10.0, 10.0, 3.75),
        bx("Lead_L", -5.15, -2.0, 0.0, 1.4, 4.0, 0.55),
        bx("Lead_R", 3.75, -2.0, 0.0, 1.4, 4.0, 0.55),
        mat(["Body"], "Ferrite_Gray"),
        mat(["Lead_L", "Lead_R"], "Solder_Silver"),
    ]

    # 5. Bourns_SRP7028A (7.0 x 6.6 x 2.80 mm)
    specs["Bourns_SRP7028A"] = [
        bx("Body", -3.5, -3.3, 0.05, 7.0, 6.6, 2.75),
        bx("Lead_L", -3.65, -1.5, 0.0, 1.0, 3.0, 0.45),
        bx("Lead_R", 2.65, -1.5, 0.0, 1.0, 3.0, 0.45),
        mat(["Body"], "Ferrite_Gray"),
        mat(["Lead_L", "Lead_R"], "Solder_Silver"),
    ]

    # 6. Diodes_HFCBGA-196_15x15mm_14x14_P1.0mm (15.0 x 15.0 x 1.75 mm)
    specs["Diodes_HFCBGA-196_15x15mm_14x14_P1.0mm"] = [
        bx("Standoff", -6.8, -6.8, 0.0, 13.6, 13.6, 0.35),
        bx("Substrate", -7.5, -7.5, 0.35, 15.0, 15.0, 0.55),
        bx("Lid", -7.0, -7.0, 0.90, 14.0, 14.0, 0.85),
        mat(["Standoff"], "Solder_Silver"),
        mat(["Substrate"], "FR4_Green"),
        mat(["Lid"], "Silicon_Die"),
    ]

    # 7. Diodes_TQFN-48_6x6mm_P0.4mm_EP (6.0 x 6.0 x 0.85 mm)
    specs["Diodes_TQFN-48_6x6mm_P0.4mm_EP"] = [
        bx("Body", -3.0, -3.0, 0.0, 6.0, 6.0, 0.85),
        cy("Pin1", -2.2, 2.2, 0.85, 0.30, 0.02),
        mat(["Body"], "Black_Pkg"),
        mat(["Pin1"], "Ceramic_Tan"),
    ]

    # 8. Panasonic_POSCAP_D3L_7343 (7.3 x 4.3 x 2.80 mm, plus mark at pad 1)
    specs["Panasonic_POSCAP_D3L_7343"] = [
        bx("Body", -3.65, -2.15, 0.10, 7.30, 4.30, 2.68),
        bx("Term_L", -3.65, -1.20, 0.0, 1.30, 2.40, 0.10),
        bx("Term_R", 2.35, -1.20, 0.0, 1.30, 2.40, 0.10),
        bx("Stripe", -3.65, -2.15, 2.78, 1.10, 4.30, 0.02),
        mat(["Body"], "Black_Pkg"),
        mat(["Term_L", "Term_R"], "Solder_Silver"),
        mat(["Stripe"], "Ceramic_Tan"),
    ]

    # 9. TE_1-2199230-6_M.2_KeyM_2230 (TE 1-2199230-6 H4.2 socket + Wurth 9774025243R M2x2.5 standoff at Y_3d=-29.75 + 2230 SSD)
    specs["TE_1-2199230-6_M.2_KeyM_2230"] = [
        bx("Socket", -10.95, -3.50, 0.0, 21.90, 7.75, 4.20),
        bx("Slot_Cut", -10.08, -3.60, 2.30, 20.16, 4.20, 1.10, op="cut", targets=["Socket"]),
        cy("Standoff", 0.0, -29.75, 0.0, 2.175, 2.50),
        bx("SSD_PCB", -11.0, -29.75, 2.50, 22.0, 30.0, 0.80),
        cy("SSD_Notch", 0.0, -29.75, 2.45, 1.75, 0.90, op="cut", targets=["SSD_PCB"]),
        bx("SSD_Ctrl", -5.5, -12.0, 3.30, 11.0, 9.0, 0.95),
        bx("SSD_NAND", -7.5, -26.5, 3.30, 15.0, 12.5, 1.00),
        cy("M2_Screw", 0.0, -29.75, 3.30, 2.3, 0.65),
        mat(["Socket"], "Dark_Conn"),
        mat(["Standoff"], "Brass_Metal"),
        mat(["SSD_PCB"], "FR4_Green"),
        mat(["SSD_Ctrl", "SSD_NAND"], "Black_Pkg"),
        mat(["M2_Screw"], "Stainless_Steel"),
    ]

    # 10. Molex_12V-2x6_RA_219116 (sales drawing 2191161161-SD: 18.85 x 9.91 x 7.40 mm, latch 1.40 mm,
    # 1.51 mm below the board top inside the notch of the board, tails 3.18 mm, mouth facing +Y_3d)
    p12 = [
        bx("Body", -9.425, 0.51, 0.0, 18.85, 9.91, 7.40),
        bx("Mouth_Cut", -8.45, 2.60, 0.90, 16.90, 8.00, 5.60, op="cut", targets=["Body"]),
        bx("Latch", -2.20, 3.20, 7.40, 4.40, 7.22, 1.40),
        bx("Keel", -5.95, 7.40, -1.51, 11.90, 3.02, 1.51),
        cy("Peg_L", -5.35, 5.82, -3.24, 1.40, 3.24),
        cy("Peg_R", 5.35, 5.82, -3.24, 1.40, 3.24),
        mat(["Body", "Latch", "Keel", "Peg_L", "Peg_R"], "Dark_Conn"),
    ]
    pins12 = []
    for i in range(6):
        px = -7.5 + i * 3.0
        p12.append(cy(f"Pin_N_{i}", px, 1.5, -3.18, 0.45, 3.18))
        p12.append(cy(f"Pin_S_{i}", px, -1.5, -3.18, 0.45, 8.08))
        p12.append(bx(f"Arm_{i}", px - 0.40, -1.90, 4.90, 0.80, 2.41, 0.80))
        pins12 += [f"Pin_N_{i}", f"Pin_S_{i}", f"Arm_{i}"]
    for i in range(4):
        p12.append(cy(f"Sense_{i}", -3.0 + i * 2.0, 3.17, -3.18, 0.22, 3.18))
        pins12.append(f"Sense_{i}")
    p12.append(mat(pins12, "Brass_Metal"))
    specs["Molex_12V-2x6_RA_219116"] = p12

    # 11. Molex_MicroFitPlus_6P_RA_212528-0600 (sales drawing 2125280600-SD: 9.85 x 9.91 x 7.40 mm,
    # latch 1.40 mm, tails 3.18 mm, plastic peg 3.25 mm, mouth facing +Y_3d)
    mf = [
        bx("Body", -4.925, 0.49, 0.0, 9.85, 9.91, 7.40),
        bx("Mouth_Cut", -3.95, 2.60, 0.90, 7.90, 8.00, 5.60, op="cut", targets=["Body"]),
        bx("Latch", -1.70, 3.20, 7.40, 3.40, 7.20, 1.40),
        cy("Peg", 0.0, 5.80, -3.25, 1.45, 3.25),
        mat(["Body", "Latch", "Peg"], "Dark_Conn"),
    ]
    mfpins = []
    for i in range(3):
        px = -3.0 + i * 3.0
        mf.append(cy(f"Pin_N_{i}", px, 1.5, -3.18, 0.45, 3.18))
        mf.append(cy(f"Pin_S_{i}", px, -1.5, -3.18, 0.45, 8.08))
        mf.append(bx(f"Arm_{i}", px - 0.40, -1.90, 4.90, 0.80, 2.39, 0.80))
        mfpins += [f"Pin_N_{i}", f"Pin_S_{i}", f"Arm_{i}"]
    mf.append(mat(mfpins, "Brass_Metal"))
    specs["Molex_MicroFitPlus_6P_RA_212528-0600"] = mf

    # 12. MountingHole_3.2mm_Pad_6.0mm_GND (thin annular gold ring, zero PCB clash)
    specs["MountingHole_3.2mm_Pad_6.0mm_GND"] = [
        cy("Ring", 0.0, 0.0, 0.01, 3.00, 0.04),
        cy("Hole", 0.0, 0.0, 0.0, 1.62, 0.06, op="cut", targets=["Ring"]),
        mat(["Ring"], "Gold_Plating"),
    ]

    # 13. Murata_DLW21SN_0805_4P (2.0 x 1.2 x 1.20 mm)
    specs["Murata_DLW21SN_0805_4P"] = [
        bx("Core", -0.85, -0.60, 0.05, 1.70, 1.20, 1.15),
        bx("P1", -1.0, 0.25, 0.0, 0.55, 0.35, 0.25),
        bx("P2", 0.45, 0.25, 0.0, 0.55, 0.35, 0.25),
        bx("P3", 0.45, -0.60, 0.0, 0.55, 0.35, 0.25),
        bx("P4", -1.0, -0.60, 0.0, 0.55, 0.35, 0.25),
        mat(["Core"], "Ferrite_Gray"),
        mat(["P1", "P2", "P3", "P4"], "Solder_Silver"),
    ]

    # 14. PCIe_CEM_x16_EdgeFinger (exact PCIe CEM Rev 4.0/5.0/5.1 visual gold fingers on 1.57 mm PCB)
    # Origin at Pin A1/B1 center (0, 0). Short hot-plug PRSNT pads: A1, B17, B31, B48, B81 (3.20 mm at Y_3d=+0.50)
    short_b = {17, 31, 48, 81}
    short_a = {1}
    fingers = []
    fnames = []
    for i in range(82):
        pin = i + 1
        px = i * 1.00 + (2.00 if i >= 11 else 0.0)
        bh = 3.20 if pin in short_b else 4.20
        by = (0.50 - bh * 0.5) if pin in short_b else (-bh * 0.5)
        bn = f"B{pin}"
        fingers.append(bx(bn, px - 0.35, by, 0.01, 0.70, bh, 0.03))
        fnames.append(bn)
        ah = 3.20 if pin in short_a else 4.20
        ay = (0.50 - ah * 0.5) if pin in short_a else (-ah * 0.5)
        an = f"A{pin}"
        fingers.append(bx(an, px - 0.35, ay, -1.61, 0.70, ah, 0.03))
        fnames.append(an)
    fingers.append(mat(fnames, "Gold_Plating"))
    specs["PCIe_CEM_x16_EdgeFinger"] = fingers

    # 15. SFP_Plus_1x2_UMAX7212401_TE_1888247-1 (cage drawing C-UMAX7D01117: 48.73 x 28.95 x 9.80 mm, tails 2.05 mm,
    # origin = datum A, front x = -6.73, rear x = +42.0; the spring fingers at the front, 30.51 mm wide when free, are not drawn)
    sfp = [
        bx("Cage", -6.73, -14.475, 0.0, 48.73, 28.95, 9.80),
        bx("Bay_0", -6.93, -14.125, 0.60, 36.0, 14.0, 8.95, op="cut", targets=["Cage"]),
        bx("Bay_1", -6.93, 0.125, 0.60, 36.0, 14.0, 8.95, op="cut", targets=["Cage"]),
        bx("Conn_0", 30.5, -12.0, 0.15, 9.8, 9.8, 6.2),
        bx("Conn_1", 30.5, 2.2, 0.15, 9.8, 9.8, 6.2),
        mat(["Cage"], "Stainless_Steel"),
        mat(["Conn_0", "Conn_1"], "Dark_Conn"),
    ]
    shpins = []
    for cy_, xs in ((-14.25, (4.5, 14.5, 24.5, 27.3, 32.0, 37.0)), (0.0, (9.5, 19.5, 29.5, 39.5)), (14.25, (9.5, 19.5, 27.3, 29.5, 39.5)),
                    (-5.675, (4.5,)), (8.575, (4.5,)), (-8.575, (19.5,)), (-3.175, (19.5,)), (5.675, (19.5,)), (11.075, (19.5,)),
                    *((py, (41.6,)) for py in (-11.925, -7.125, -2.325, 2.325, 7.125, 11.925))):
        for px in xs:
            pn = f"SH_{len(shpins)}"
            sfp.append(cy(pn, px, -cy_, -2.05, 0.42, 2.10))
            shpins.append(pn)
    sfp.append(mat(shpins, "Solder_Silver"))
    specs["SFP_Plus_1x2_UMAX7212401_TE_1888247-1"] = sfp

    # 16..19. QFN packages (TI retained + Silergy SY8388ARHC)
    for nm, w, l, h in [
        ("Silergy_QFN-16_2.5x2.5mm_P0.45mm_SY8388A", 2.5, 2.5, 0.75),
        # TI RKS0020A, RWW0021A, RQP0026A. Nominal XY and maximum Z including the 0.02 mm mark.
        ("TI_VQFN-20_RKS_TMUXHS4212", 2.5, 4.5, 0.98),
        ("TI_VQFN-HR-21_RWW_TPS548B28", 3.0, 4.0, 0.98),
        ("TI_VQFN-HR-26_RQP_TPS259850", 5.0, 4.5, 0.98),
    ]:
        specs[nm] = [
            bx("Body", -w * 0.5, -l * 0.5, 0.0, w, l, h),
            cy("Pin1", -w * 0.30, l * 0.30, h, 0.16, 0.02),
            mat(["Body"], "Black_Pkg"),
            mat(["Pin1"], "Ceramic_Tan"),
        ]

    # 20. Diodes_SOT-89-5_AP7361C (2.5 x 4.5 x 1.50 mm body + 5 leads + thermal tab)
    specs["Diodes_SOT-89-5_AP7361C"] = [
        bx("Body", -1.25, -2.25, 0.05, 2.50, 4.50, 1.45),
        bx("Lead1", -2.25, 1.25, 0.0, 1.10, 0.50, 0.42),
        bx("Lead3", -2.25, -1.75, 0.0, 1.10, 0.50, 0.42),
        bx("Lead4", 1.15, -1.75, 0.0, 1.10, 0.50, 0.42),
        bx("Lead5", 1.15, 1.25, 0.0, 1.10, 0.50, 0.42),
        bx("Tab2", -2.30, -0.45, 0.0, 4.60, 0.90, 0.42),
        mat(["Body"], "Black_Pkg"),
        mat(["Lead1", "Lead3", "Lead4", "Lead5", "Tab2"], "Solder_Silver"),
    ]

    # 21. TestPoint_Pad_1.0mm
    specs["TestPoint_Pad_1.0mm"] = [
        cy("Pad", 0.0, 0.0, 0.01, 0.50, 0.04),
        mat(["Pad"], "Gold_Plating"),
    ]

    # 22. GCT_USB4105-GF-A_16P (8.94 x 7.35 x 3.31 mm, port mouth at Y_3d=-3.675 -> -X at rot=270 deg)
    usbc = [
        bx("Shell", -4.47, -3.675, 0.0, 8.94, 7.35, 3.31),
        bx("Mouth_Cut", -4.17, -3.85, 0.38, 8.34, 5.4, 2.56, op="cut", targets=["Shell"]),
        bx("Tongue", -3.35, -3.0, 1.41, 6.70, 4.5, 0.50),
        mat(["Shell"], "Stainless_Steel"),
        mat(["Tongue"], "Dark_Conn"),
    ]
    legs = []
    for k, (lx, ly) in enumerate([(-4.32, 3.105), (4.32, 3.105), (-4.32, -1.075), (4.32, -1.075)]):
        pn = f"Leg_{k}"
        usbc.append(cy(pn, lx, ly, -1.20, 0.28, 1.30))
        legs.append(pn)
    usbc.append(mat(legs, "Solder_Silver"))
    specs["GCT_USB4105-GF-A_16P"] = usbc

    # 23, 24. Envelopes of standard parts without a model in the KiCad library (size from the data sheets)
    for nm, w, l, h in [("ECS_2520MV_envelope", 2.60, 2.10, 0.90), ("Littelfuse_0453010_envelope", 6.30, 2.94, 2.94)]:
        specs[nm] = [bx("Body", -w * 0.5, -l * 0.5, 0.0, w, l, h), mat(["Body"], "Black_Pkg")]

    return specs


def build_one(item: tuple[str, list[dict]]) -> tuple[str, int]:
    name, body_cmds = item
    cmds = [{"command": "document.units", "params": {"units": "mm"}}] + MATERIALS + body_cmds
    step_path = OUT_DIR / f"{name}.step"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(cmds, tf)
        jpath = pathlib.Path(tf.name)
    try:
        res = subprocess.run(
            ["solidcraft-cli", "run", str(jpath), "--param-check", "strict",
             "--validation", "each_feature", "--out", str(step_path), "--quiet"],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"{name} failed:\n{res.stderr}\n{res.stdout}")
        # Keep STEP headers independent of working directories and exporter identity.
        data = step_path.read_text()
        start = data.index("FILE_NAME(")
        end = data.index("FILE_SCHEMA(", start)
        header = f"FILE_NAME('{step_path.name}','',(''),(''),'SolidCraft','SolidCraft','');\n"
        step_path.write_text(data[:start] + header + data[end:])
    finally:
        jpath.unlink(missing_ok=True)
    return name, step_path.stat().st_size


def main() -> None:
    """All the models, or only the names given on the command line."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = build_specs()
    assert len(specs) == 24, f"Expected 24 models, got {len(specs)}"
    if sys.argv[1:]:
        specs = {name: specs[name] for name in sys.argv[1:]}
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for nm, sz in ex.map(build_one, sorted(specs.items())):
            results.append((nm, sz))
            print(f"  STEP {nm:44s} {sz:8d} bytes")
    print(f"Generated {len(results)} custom 3D STEP models -> {OUT_DIR}")


if __name__ == "__main__":
    main()
