#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build the 3D model of the bridge socket (TE 2327679-1) and attach it to the footprint and to both bridge boards.

The outline follows the size of the TE drawing: 24.03 x 6.15 x 9.25 mm, slot for a 1.57 mm card edge. Contacts, board locks and
posts are simplified and follow the pads of the footprint. This is an envelope, not a manufacturer model. Needs solidcraft-cli.
"""
import json
import pathlib
import re
import subprocess
import tempfile

HW = pathlib.Path(__file__).resolve().parents[1]
NAME = "TE_2327679-1.step"
L, W, H = 24.03, 6.15, 9.25
SLOT_L, SLOT_W, SLOT_D = 18.62, 1.84, 6.18
PATH = "${KIPRJMOD}/../libraries/TorusCore_A4.3dshapes/" + NAME
MODEL = f'(model "{PATH}"\n\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t)\n'


def box(name, x0, y0, z0, dx, dy, dz, op="new", targets=None):
    p = {"length": round(dx, 3), "width": round(dy, 3), "height": round(dz, 3), "corner": [round(x0, 3), round(y0, 3), round(z0, 3)], "operation": op}
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.box", "params": p}


def commands():
    c = [box("Housing", -L / 2, -W / 2, 0.15, L, W, H - 0.15),
         box("", -SLOT_L / 2, -SLOT_W / 2, H - SLOT_D, SLOT_L, SLOT_W, SLOT_D + 1, "cut", ["Housing"]),
         box("", -SLOT_L / 2 - 0.4, -SLOT_W / 2 - 0.4, H - 0.4, SLOT_L + 0.8, SLOT_W + 0.8, 1, "cut", ["Housing"])]
    gold = []
    for side in (-1, 1):
        for k in range(28):
            x, n = -8.015 + 0.6 * k, f"Contact_{'A' if side > 0 else 'B'}{k + 1}"
            gold += [n, n + "_Foot"]
            c.append(box("", x - 0.15, side * SLOT_W / 2 - (0.0 if side > 0 else 0.55), 0.1, 0.30, 0.55, H - 1.2, "cut", ["Housing"]))
            c.append(box(n, x - 0.11, side * (SLOT_W / 2 + 0.2) - 0.1, 0.1, 0.22, 0.2, H - 1.6))
            c.append(box(n + "_Foot", x - 0.11, 3.08 if side > 0 else -3.43, 0.0, 0.22, 0.35, 0.12))
    locks = []
    for i, x in enumerate((-11.385, 11.345)):
        locks.append(f"Lock_{i}")
        c.append(box(f"Lock_{i}", x - 0.35, -1.0, -1.5, 0.7, 2.0, 1.65))
    c += [{"command": "material.create", "params": {"name": "Black_LCP", "density_g_cm3": 1.65, "color": "#1b1c1f", "pbr": {"metallic": 0.0, "roughness": 0.55, "dielectric_ior": 1.5}}},
          {"command": "material.create", "params": {"name": "Gold_Contact", "density_g_cm3": 8.8, "color": "#d9b04a", "pbr": {"metallic": 0.95, "roughness": 0.3, "dielectric_ior": 1.5}}},
          {"command": "material.create", "params": {"name": "Tin_Lock", "density_g_cm3": 7.3, "color": "#b9bdc2", "pbr": {"metallic": 0.9, "roughness": 0.35, "dielectric_ior": 1.5}}},
          {"command": "material.assign", "params": {"bodies": ["Housing"], "material": "Black_LCP"}},
          {"command": "material.assign", "params": {"bodies": gold, "material": "Gold_Contact"}},
          {"command": "material.assign", "params": {"bodies": locks, "material": "Tin_Lock"}}]
    return c


def attach(path: pathlib.Path) -> int:
    """Add the model line to every TE_2327679_1 footprint of a file that has none."""
    text, n, out, pos = path.read_text(encoding="utf-8"), 0, [], 0
    for m in re.finditer(r'\(footprint "(?:TorusCore_A4:)?TE_2327679_1"', text):
        depth, i, quoted = 0, m.start(), False
        while True:
            ch = text[i]
            if ch == '"' and text[i - 1] != "\\":
                quoted = not quoted
            if not quoted:
                depth += (ch == "(") - (ch == ")")
            if depth == 0:
                break
            i += 1
        if "(model " not in text[m.start():i]:
            indent = text[text.rfind("\n", 0, i) + 1:i]
            out.append(text[pos:i] + "\t" + MODEL.replace("\n\t", "\n\t" + indent) + indent)
            pos, n = i, n + 1
    path.write_text("".join(out) + text[pos:], encoding="utf-8")
    return n


def main():
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "socket.json"
        src.write_text(json.dumps(commands()), encoding="utf-8")
        subprocess.run(["solidcraft-cli", "run", str(src), "--param-check", "strict", "--out", str(HW / "libraries" / "TorusCore_A4.3dshapes" / NAME), "--quiet"], check=True, stdout=subprocess.DEVNULL)
    for f in (HW / "libraries" / "TorusCore_A4.pretty" / "TE_2327679_1.kicad_mod", *(HW / b / f"{b}.kicad_pcb" for b in ("TorusBridge_A4", "TorusBridge_A8"))):
        print(f.name, "models added:", attach(f))


if __name__ == "__main__":
    main()
