#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Heatsink of TorusCore-A4 (D-70) as a part of its own: 3D model and drawing for a request to a maker.

All sizes come from docs/calc/heatsink_a4.py, which also calculates the temperatures. build_cooling_solidcraft.py puts the
same parts into the model of the whole card.

Outputs in hardware/mechanical/:
  - toruscore_a4_heatsink.{json,sc,step}     every part of the heatsink as one body
  - toruscore_a4_heatsink_drawing.pdf        sizes, tolerances, parts list and notes

NOT RELEASED (G6 FAB HOLD): the height of the chip must be confirmed on real modules first (AX-5).

Coordinates of the heatsink alone, mm: x along the air from the bracket side, y from the side of the PCIe contacts,
z = 0 is the outer face of the lower plate. On the card the corner stands at (59.0, 13.8, 7.740).
"""
import json
import math
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs" / "calc"))
import heatsink_a4 as hs  # noqa: E402
from thermal_a4 import BASE_MM, BLOCK_MM, CORE_MM, COVER_MM, N_FIN_DEFAULT, STACK_MM, T_FIN_DEFAULT  # noqa: E402

OUT = ROOT / "hardware" / "mechanical"
STEM = "toruscore_a4_heatsink"
GAP = 0.10                                    # room for solder around a cover
NOTCH = (173.4, 68.0, 77.6)                   # lower plate, for a capacitor on PCB-A: from x to the end, y from, y to
FIN_END = 173.6                               # fins beside this capacitor end here
AROUND_TUBE, AROUND_COVER = 3.1, 0.25         # free room in the fins
# A heat pipe is hollow: 6 mm pipe with wick and water, 14 g for 174 mm. The fins carry their folded feet.
PIPE_G = (hs.PIPE_L - 13.5) * 0.08 + 1.14
MATERIALS = [("Copper_C1100", 8.96, "#d4834b", 0.95, 0.28), ("Aluminum_1050_Fins", 2.71 * (1 + 2 * (80 - T_FIN_DEFAULT) / (N_FIN_DEFAULT - 1) / STACK_MM), "#c9cfd6", 0.90, 0.30),
             ("Heat_Pipe", 0.0, "#c9743c", 0.95, 0.24)]


def box(name, x, y, z, dx, dy, dz, op="new", targets=None) -> dict:
    p = dict(length=round(dx, 3), width=round(dy, 3), height=round(dz, 3), corner=[round(x, 3), round(y, 3), round(z, 3)], operation=op)
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.box", "params": p}


def round_(name, x, y, z, r, h, op="new", targets=None) -> dict:
    p = dict(radius=round(r, 3), height=round(h, 3), base=[round(x, 3), round(y, 3), round(z, 3)], axis="Z", operation=op)
    if op == "new":
        p["body_name"] = name
    if targets:
        p["targets"] = targets
    return {"command": "solid.cylinder", "params": p}


def pipes() -> list[tuple[float, float]]:
    """y of the two edges of each heat pipe."""
    first = (sum(hs.SLOT) - hs.PIPES * hs.PIPE_W - (hs.PIPES - 1) * hs.PIPE_GAP) / 2
    return [(first + i * (hs.PIPE_W + hs.PIPE_GAP), first + i * (hs.PIPE_W + hs.PIPE_GAP) + hs.PIPE_W) for i in range(hs.PIPES)]


def covers() -> list[tuple[str, bool, float, float]]:
    """Free room over the tall inductors: module, True for the lower plate, x and y of the corner."""
    lx, ly, ll, _ = hs.COIL_LOCAL
    y = hs.MODULE_Y + ly
    return [(f"M{i}", True, x + lx, y) for i, x in enumerate(hs.MODULE_X)] + [(f"M{i + 2}", False, x + 78.0 - lx - ll, y) for i, x in enumerate(hs.MODULE_X)]


def blocks() -> list[tuple[str, bool, float]]:
    """Chip blocks: module, True for the lower plate, x of the centre. The modules of the upper board are turned over."""
    return [(f"M{i}", True, x + hs.DIE_LOCAL[0]) for i, x in enumerate(hs.MODULE_X)] + [(f"M{i + 2}", False, x + 78.0 - hs.DIE_LOCAL[0]) for i, x in enumerate(hs.MODULE_X)]


def bars() -> list[tuple[str, bool, float]]:
    """Raised copper under the memory packages, one bar for two packages: name, True for the lower plate, x of the centre."""
    return [(f"{m}_{k + 1}", up, x + (b if up else 78.0 - b)) for m, up, x in (*((f"M{i}", True, x) for i, x in enumerate(hs.MODULE_X)),
            *((f"M{i + 2}", False, x) for i, x in enumerate(hs.MODULE_X))) for k, b in enumerate(hs.BAR_X)]


def fins() -> list[tuple[str, float, float, float, float, float]]:
    """Every piece of every fin: name, x from, x to, y, z from, z to."""
    out, pitch = [], (hs.WIDTH - T_FIN_DEFAULT) / (N_FIN_DEFAULT - 1)
    bottom, top = BASE_MM, BASE_MM + STACK_MM
    deep = COVER_MM + hs.COVER_T + 0.1        # a cover with 0.1 mm of air over it
    ll, lw = hs.COIL_LOCAL[2:]
    for i in range(N_FIN_DEFAULT):
        y0, y1 = i * pitch, i * pitch + T_FIN_DEFAULT
        end = FIN_END if y1 > NOTCH[1] and y0 < NOTCH[2] else hs.LENGTH
        free = [(x - AROUND_TUBE, x + AROUND_TUBE) for x, y in hs.POSTS if y1 > y - AROUND_TUBE and y0 < y + AROUND_TUBE]
        low = [(x, up, a) for _, up, x, a in covers() if y1 > a - hs.COVER_T - AROUND_COVER and y0 < a + lw + hs.COVER_T + AROUND_COVER]
        cut = sorted({0.0, end, *(v for a, b in free for v in (a, min(b, end))), *(v for x, _, _ in low for v in (x - hs.COVER_T - AROUND_COVER, x + ll + hs.COVER_T + AROUND_COVER))})
        part = 0
        for a, b in zip(cut, cut[1:]):
            m = (a + b) / 2
            if b - a < 0.5 or any(s < m < e for s, e in free):
                continue
            over = [up for x, up, _ in low if x - hs.COVER_T - AROUND_COVER < m < x + ll + hs.COVER_T + AROUND_COVER]
            out.append((f"Fin_{i:02d}_{part}", a, b, y0, deep if True in over else bottom, CORE_MM - deep if False in over else top))
            part += 1
    return out


def part_commands(ox: float = 0.0, oy: float = 0.0, oz: float = 0.0) -> dict[str, tuple[str, list[dict], list[str]]]:
    """Every kind of part: its material, its commands and its bodies. The corner of the heatsink is at (ox, oy, oz)."""
    parts = {}

    def part(name: str, material: str = "Copper_C1100") -> tuple[list[dict], list[str]]:
        return parts.setdefault(name, (material, [], []))[1:]

    at = lambda name, x, y, z, *rest, **kw: box(name, ox + x, oy + y, oz + z, *rest, **kw)
    ll, lw = hs.COIL_LOCAL[2:]
    wall = hs.COVER_T + GAP
    for side, z, wide in (("L", 0.0, "Wide strip, lower"), ("U", CORE_MM - BASE_MM, "Wide strip, upper")):
        cmds, names = part("Flat heat pipe", "Heat_Pipe")
        for i, (y0, y1) in enumerate(pipes()):
            names.append(f"Pipe_{side}_{i + 1}")
            cmds.append(at(names[-1], (hs.LENGTH - hs.PIPE_L) / 2, y0, z, hs.PIPE_L, y1 - y0, BASE_MM))
            edges = [[round(ox + hs.LENGTH / 2, 3), round(oy + y, 3), round(oz + h, 3)] for y in (y0, y1) for h in (z, z + BASE_MM)]
            cmds.append({"command": "solid.fillet", "params": {"edges": edges, "radius": 0.98}})
        for name, body, y, dy in (("Narrow strip", f"Strip_{side}_1", 0.0, hs.SLOT[0]), (wide, f"Strip_{side}_2", hs.SLOT[1], hs.WIDTH - hs.SLOT[1])):
            cmds, names = part(name)
            names.append(body)
            cmds.append(at(body, 0.0, y, z, hs.LENGTH, dy, BASE_MM))
            for px, py in hs.POSTS:
                if y < py < y + dy:
                    cmds.append(round_("", ox + px, oy + py, oz + z - 0.1, hs.POST_R_HOLE, BASE_MM + 0.2, op="cut", targets=[body]))
        for _, lower, x, y in covers():
            if lower == (side == "L"):
                cmds.append(at("", x - wall, y - wall, z - 0.1, ll + 2 * wall, lw + 2 * wall, BASE_MM + 0.2, op="cut", targets=[body]))
        if side == "L":
            cmds.append(at("", NOTCH[0], NOTCH[1], z - 0.1, hs.LENGTH - NOTCH[0] + 0.1, NOTCH[2] - NOTCH[1], BASE_MM + 0.2, op="cut", targets=[body]))
    cmds, names = part("Fin stack", "Aluminum_1050_Fins")
    for name, a, b, y, z0, z1 in fins():
        names.append(name)
        cmds.append(at(name, a, y, z0, b - a, T_FIN_DEFAULT, z1 - z0))
    cmds, names = part("Cover")
    for name, lower, x, y in covers():
        names.append(f"Cover_{name}")
        t, depth = hs.COVER_T, COVER_MM + hs.COVER_T
        cmds.append(at(names[-1], x - t, y - t, 0.0 if lower else CORE_MM - depth, ll + 2 * t, lw + 2 * t, depth))
        cmds.append(at("", x, y, -0.1 if lower else CORE_MM - COVER_MM, ll, lw, COVER_MM + 0.1, op="cut", targets=[names[-1]]))
    cmds, names = part("Chip block")
    for name, lower, x in blocks():
        names.append(f"Block_{name}")
        cmds.append(at(names[-1], x - hs.BLOCK / 2, hs.BLOCK_Y - hs.BLOCK / 2, -BLOCK_MM if lower else CORE_MM, hs.BLOCK, hs.BLOCK, BLOCK_MM))
    cmds, names = part("Memory bar")
    for name, lower, x in bars():
        names.append(f"Bar_{name}")
        cmds.append(at(names[-1], x - hs.BAR[0] / 2, hs.BLOCK_Y - hs.BAR[1] / 2, -BLOCK_MM if lower else CORE_MM, *hs.BAR, BLOCK_MM))
    cmds, names = part("Tube")
    outer, bore, length = hs.TUBE
    for i, (x, y) in enumerate(hs.POSTS):
        names.append(f"Tube_{i}")
        z = oz + (CORE_MM - length) / 2
        cmds.append(round_(names[-1], ox + x, oy + y, z, outer / 2, length))
        cmds.append(round_("", ox + x, oy + y, z - 0.1, bore / 2, length + 0.2, op="cut", targets=[names[-1]]))
    for material, cmds, names in parts.values():
        cmds.append({"command": "material.assign", "params": {"bodies": names, "material": material}})
    return parts


def heatsink_commands(ox: float = 0.0, oy: float = 0.0, oz: float = 0.0) -> list[dict]:
    """All bodies of the heatsink for the component that is active. The materials must exist, see material_commands."""
    return [c for _, cmds, _ in part_commands(ox, oy, oz).values() for c in cmds]


def material_commands(skip=()) -> list[dict]:
    area = hs.PIPE_W * BASE_MM - (4 - math.pi) * 0.98**2
    out = []
    for name, density, colour, metal, rough in MATERIALS:
        if name not in skip:
            g = PIPE_G / (area * hs.PIPE_L) * 1000 if name == "Heat_Pipe" else density
            out.append({"command": "material.create", "params": {"name": name, "density_g_cm3": round(g, 3), "color": colour,
                                                                 "pbr": {"metallic": metal, "roughness": rough, "dielectric_ior": 1.5}}})
    return out


# Parts list: number, description, pieces, what it is made of
PARTS = {
    "Flat heat pipe": ("HS-1", "Round 6 mm pipe pressed flat, 2.0 x 8.3 x 174", 8, "Copper, water, sintered wick"),
    "Narrow strip": ("HS-2", "2.0 x 14.1 x 176, two holes", 2, "Copper C1100"),
    "Wide strip, lower": ("HS-3", "2.0 x 31.9 x 176, two openings, notch", 1, "Copper C1100"),
    "Wide strip, upper": ("HS-4", "2.0 x 31.9 x 176, two openings", 1, "Copper C1100"),
    "Fin stack": ("HS-5", f"{N_FIN_DEFAULT} fins of {T_FIN_DEFAULT:.2f}, folded feet, 13.0 high", 1, "Aluminium 1050, nickel plated"),
    "Cover": ("HS-6", "Sheet 0.5, pressed or folded", 4, "Copper C1100"),
    "Chip block": ("HS-7", "24 x 24, finished to 1.00", 4, "Copper C1100"),
    "Memory bar": ("HS-8", "12 x 40, finished to 1.00", 8, "Copper C1100"),
    "Tube": ("HS-9", "5.6 outside, 3.2 inside, 28.92 long", 4, "Copper"),
}


def run(name: str, cmds: list[dict], *options: str) -> list[dict]:
    """Run SolidCraft commands from the root of the repository, so that no file keeps a path of this computer."""
    script, out = pathlib.Path(f"/tmp/toruscore_{name}.json"), pathlib.Path(f"/tmp/toruscore_{name}_out.json")
    script.write_text(json.dumps(cmds), encoding="utf-8")
    done = subprocess.run(["solidcraft-cli", "run", str(script), *options, "--results", "--json-out", str(out), "--quiet"], cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{name}: {done.stderr[-1500:]}")
    return json.loads(out.read_text(encoding="utf-8"))


def model(design: str) -> None:
    cmds = [{"command": "document.units", "params": {"units": "mm"}}, *material_commands()]
    for name, (_, part, _) in part_commands().items():
        number, text, pieces, made_of = PARTS[name]
        cmds += [{"command": "component.create", "params": {"name": name, "parent": 0, "activate": True, "grounded": True}},
                 {"command": "component.metadata.set", "params": {"component": name, "part_number": number, "description": text, "material": made_of,
                                                                  "bom_quantity": str(pieces)}}, *part]
    cmds.append({"command": "component.activate", "params": {"component": 0}})
    (OUT / f"{STEM}.json").write_text(json.dumps(cmds, indent=2) + "\n", encoding="utf-8")
    run("heatsink", cmds, "--param-check", "strict", "--validation", "each_feature", "--save", design, "--out", design.replace(".sc", ".step"))
    clash, mass = run("heatsink_check", [{"command": "inspect.interference", "params": {}}, {"command": "assembly.mass_properties", "params": {}}], "--in", design)
    for hit in clash["interferences"][:20]:
        print(f"  overlap: {hit['a']} and {hit['b']}, {hit['volume_mm3']:.3f} mm3")
    grams = sum(o["mass"]["mass_kg"] * 1000 for o in mass["occurrences"] if o.get("mass"))
    print(f"{clash['checked']} bodies, {clash['count']} overlaps, {grams:.1f} g without solder")
    if clash["count"] or clash.get("unchecked"):
        sys.exit("The parts of the heatsink overlap")


NOTES = [f"{i}. {text}" for i, text in enumerate((                       # one text each: the program refuses a long one
    "NOT RELEASED (G6 FAB HOLD): make no parts and no samples yet. The height of the chip is\n"
    "still to be confirmed: only the finished height of parts 7 and 8 can change.",
    f"Heat pipes: round 6 mm, copper and water, sintered wick, pressed to {hs.PIPE_W} ±0.15 x 2.0 ±0.05, straight,\n"
    "at least 30 W each. Test every pipe before soldering. Turn every second pipe end for end, so that\n"
    "the long closed ends do not lie side by side.",
    "Solder Sn42Bi58 (melts at 138 °C) or similar. Solder in a clamp that keeps both plates flat over their\n"
    "whole length: pressed pipes swell from about 110 °C if nothing holds them. Never heat them above the\n"
    "limit of their maker. Fill the gaps between pipes and strips with solder.",
    f"After soldering, mill all faces of parts 7 and 8 in one pass on each side: {hs.CONTACT:.2f} ±0.05 between\n"
    "the two sides, the six faces of one side in one plane within 0.05, each chip block flat within 0.03,\n"
    "Ra 1.6 or better. The tool must not touch the pipes.",
    "Fins with folded feet in a closed stack, nickel plated for soldering. Copper fins are also allowed.",
    "Covers: closed, no air and no solder passes. Keep the free depth of section B.",
    f"Tubes: {hs.TUBE[2]:.2f} ±0.05 long, soldered in both plates, in holes of {2 * hs.POST_R_HOLE:.1f}, centred in height within 0.1.\n"
    "Their ends stay free of solder.",
    "Each plate may also be made from one copper sheet with a slot for the four pipes.",
    "Copper bare with a coat against tarnish, or nickel plated. Faces of parts 7 and 8 always bare.\nNo flux left.",
    "Sizes without a number: see the STEP file, toruscore_a4_heatsink.step. Views are 1:1 on A3\nif no scale is given, the two pictures 1:2."), 1)]


def drawing(design: str) -> None:
    """Two sheets with views and sections of the model, sizes, parts list and notes."""
    cells = {"title": "Heatsink, TorusCore-A4", "identification_number": "TCA4-HS-1.8", "created_by": "ALENOC", "approved_by": "NOT RELEASED", "date_of_issue": "2027-01-01",
             "material": "see parts list", "finish": "see notes", "mass": f"{hs.weight()['total']:.0f} g", "legal_owner": "ALENOC, CERN-OHL-S-2.0",
             "general_tolerances": "Lengths in mm ISO 2768-m, angles ±1°"}
    step = lambda command, **params: {"command": command, "params": params}
    up, low, iso_at, side_at, end_at, a_at, b_at = (128.0, 212.0), (128.0, 78.0), (318.0, 142.0), (120.0, 252.0), (165.0, 42.0), (115.0, 183.0), (115.0, 112.0)   # centres on paper
    result = run("drawing_1", [step("drawing.create", name="Heatsink TorusCore-A4", template="iso-a3-assembly", units="mm", projection="first", first_sheet_name="Heatsink", line_group="0.35"),
                               step("drawing.sheet.set", sheet="Heatsink", title_block_overrides=cells),
                               step("drawing.sheet.add", name="Sections", title_block_overrides=cells),
                               step("drawing.view.base", sheet="Heatsink", view="top", scale="1:1", position_mm=up),
                               step("drawing.view.base", sheet="Heatsink", view="bottom", scale="1:1", position_mm=low),
                               step("drawing.view.base", sheet="Heatsink", view="iso", scale="1:2", position_mm=iso_at),
                               step("drawing.view.base", sheet="Sections", view="front", scale="1:1", position_mm=side_at),
                               step("drawing.view.base", sheet="Sections", view="left", scale="1:1", position_mm=end_at),
                               step("drawing.view.base", sheet="Sections", view={"direction": [-1.0, 1.0, 0.9], "up": [0.0, 0.0, 1.0]}, scale="1:2", position_mm=(322.0, 128.0)),
                               step("component.list", compact=True)], "--in", design, "--save", design)
    upper, lower, iso, front, end = (r["view"] for r in result[3:8])
    place = {c["name"]: c["occurrences"][0]["id"] for c in result[9]["components"] if c["occurrences"]}
    again = step("drawing.open", drawing=result[0]["id"])
    # Section planes: through two chip blocks (x = 45) and through a cover and two memory bars (x = 20)
    cuts = [step("drawing.view.section", parent=front, line={"kind": "full", "points": [[x, -10.0], [x, CORE_MM + 10.0]], "arrows": "left"}, place={"at": at})
            for x, at in ((45.0, a_at), (20.0, b_at))]
    a, b = (r["view"] for r in run("drawing_2", [again, *cuts], "--in", design, "--save", design)[1:])
    detail = run("drawing_3", [again, *(step("drawing.view.edit", view=v, set={"scale": "2:1", "line_group": "0.25", "label": {"words": "SECTION"}}) for v in (a, b)),
                               step("drawing.view.detail", parent=end, boundary_mm={"circle": {"centre": [end_at[0] - 36.0, end_at[1] - 6.0], "radius": 4.0}}, scale="5:1", place={"at": [50.0, 41.0]}),
                               step("drawing.table.add", sheet="Heatsink", kind="parts_list")], "--in", design, "--save", design)
    fins_view, table = detail[3]["view"], detail[4]

    z1, face, length, width = CORE_MM, CORE_MM + BLOCK_MM, hs.LENGTH, hs.WIDTH

    def size(view, kind, x, y, text=None, digits=1) -> dict:
        """x, y: a point on paper for the line of the size. On a section view x is its distance, positive to the left or up."""
        where = {"offset_mm": x} if view in (a, b) else {"line_through_mm": [round(x, 2), round(y, 2)]}
        return step("drawing.dimension.add", view=view, kind=kind, decimals=digits, **where, **({"override_text": text} if text else {}))

    at = lambda x, y, z: {"point": [round(x, 4), round(y, 4), round(z, 4)]}
    chain = lambda view, way, points, x, y, digits=1: size(view, {"chain": {"points": points, "direction": way}}, x, y, None, digits)
    line = lambda view, way, p, q, x, y, text=None, digits=1: size(view, {"linear": {"a": p, "b": q, "direction": way}}, x, y, text, digits)
    hole = lambda i, z: {"centre": {"point": [hs.POSTS[i][0] + hs.TUBE[0] / 2, hs.POSTS[i][1], round(z, 3)]}}
    ll, lw = hs.COIL_LOCAL[2:]
    y_bar, y_chip, half_b, half_c = hs.BLOCK_Y - hs.BAR[1] / 2, hs.BLOCK_Y - hs.BLOCK / 2, hs.BAR[0] / 2, hs.BLOCK / 2
    dims = []
    for view, lower_side, (px, py), sign, z, zf, zt in ((upper, False, up, 1, z1, face, (z1 + hs.TUBE[2]) / 2), (lower, True, low, -1, 0.0, -BLOCK_MM, (z1 - hs.TUBE[2]) / 2)):
        px, edge, far = px - 88.4, py - 40 * sign, py + 40 * sign                     # paper x of x = 0, paper y of the two long edges
        bx, cx = (sorted(x for _, is_low, x in part() if is_low == lower_side) for part in (bars, blocks))
        ox, oy = sorted(x for _, is_low, x, _ in covers() if is_low == lower_side), covers()[0][3]
        dims += [chain(view, "horizontal", [at(0, 0, z), *(at(x + d, y_bar, zf) for x in bx for d in (-half_b, half_b))], px, edge - 8 * sign),
                 chain(view, "horizontal", [at(0, 0, z), *(at(x + d, y_chip, zf) for x in cx for d in (-half_c, half_c))], px, edge - 16 * sign),
                 chain(view, "vertical", [at(0, 0, z), at(bx[0] - half_b, y_bar, zf), at(bx[0] - half_b, y_bar + hs.BAR[1], zf)], px - 8, edge),
                 chain(view, "vertical", [at(0, 0, z), at(cx[0] - half_c, y_chip, zf), at(cx[0] - half_c, y_chip + hs.BLOCK, zf)], px - 16, edge),
                 chain(view, "horizontal", [at(0, width, z), *(at(x + d, oy + lw, z) for x in ox for d in (0, ll))], px, far + 8 * sign),
                 chain(view, "vertical", [at(length, 0, z), hole(2, zt), hole(3, zt)], px + 185, edge, 2)]
        if not lower_side:
            dims += [line(view, "horizontal", at(0, 0, z), at(length, 0, z), px, edge - 24, "{value} ±0.2"), line(view, "vertical", at(0, 0, z), at(0, width, z), px - 24, edge, "{value} ±0.2"),
                     chain(view, "horizontal", [at(0, width, z), hole(1, zt), hole(3, zt)], px, far + 16, 2), line(view, "vertical", hole(0, zt), hole(1, zt), px + 94, py, None, 2),
                     chain(view, "vertical", [at(ox[1] + ll, oy, z), at(ox[1] + ll, oy + lw, z), at(length, width, z)], px + 185, py)]
        else:
            notch = step("drawing.note.add", anchor={"edge": {"view": view, "edge": at(NOTCH[0], (NOTCH[1] + NOTCH[2]) / 2, z)}}, at=[76.0, -57.0], align="right",
                         content=f"Notch {length - NOTCH[0]:.1f} x {NOTCH[2] - NOTCH[1]:.1f}, {width - NOTCH[2]:.1f} from the edge")
    sx, sy = side_at
    dims += [line(a, "vertical", at(blocks()[0][2] - half_c, y_chip, -BLOCK_MM), at(blocks()[2][2] - half_c, y_chip, face), 48, 0, "{value} ±0.05", 2),
             chain(a, "vertical", [dict(at(0, width, h), path=[place[f"Wide strip, {side}"]]) for side, h in (("lower", 0.0), ("lower", BASE_MM), ("upper", z1 - BASE_MM), ("upper", z1))], -10, 0), line(a, "vertical", at(0, width, 0), at(0, width, z1), -20, 0, "{value} ±0.1"),
             chain(a, "horizontal", [at(0, y, 0) for y in (0.0, *hs.SLOT, width)], -12, 0),
             line(b, "vertical", at(covers()[0][2], covers()[0][3] + lw, 0), at(covers()[0][2], covers()[0][3] + lw, COVER_MM), -34, 0, "{value} +0.2/0", 2),
             chain(b, "horizontal", [at(0, width, 0), at(covers()[0][2], covers()[0][3] + lw, 0), at(covers()[0][2], covers()[0][3], 0)], -12, 0),
             line(front, "vertical", hole(2, (z1 - hs.TUBE[2]) / 2), hole(2, (z1 + hs.TUBE[2]) / 2), sx + 98, sy, None, 2)]
    y0, y1 = (round(i * (width - T_FIN_DEFAULT) / (N_FIN_DEFAULT - 1), 3) for i in (50, 51))
    dims += [line(fins_view, "horizontal", at(0, y0, BASE_MM), at(0, y1, BASE_MM), 50, 64, None, 2), line(fins_view, "horizontal", at(0, y1, BASE_MM), at(0, y1 + T_FIN_DEFAULT, BASE_MM), 50, 70, None, 2)]
    sides = ((280.0, "Upper side, seen from above (to modules M2 and M3)"), (16.5, "Lower side, seen from below (M0 and M1)"))
    notes, y = [notch, *(step("drawing.note.add", anchor={"sheet": "Heatsink"}, at=[14.0, h], content=text, cap_mm=2.5) for h, text in sides)], 283.0
    for text in NOTES:                                                                  # the program centres each text on its place
        high = 4.17 * (text.count("\n") + 1)
        notes.append(step("drawing.note.add", anchor={"sheet": "Sections"}, at=[233.0, round(y - high / 2, 2)], content=text, cap_mm=2.5))
        y -= high + 2.0
    # Cutting lines of the two sections on the front view: long and short strokes, in model mm
    marks = [step("drawing.sketch.create", owner=front, name="Cutting lines")]
    for letter, x in (("A", 45.0), ("B", 20.0)):
        z = -9.0
        while z < CORE_MM + 9.0:
            marks.append(step("sketch.line", points=[[x, z], [x, min(z + 5.0, CORE_MM + 9.0)]], connect=False))
            if z + 7.0 < CORE_MM + 9.0:
                marks.append(step("sketch.line", points=[[x, z + 6.2], [x, z + 7.0]], connect=False))
            z += 8.2
        notes += [step("drawing.note.add", anchor={"view": front}, at=[x - 88.4, h], content=letter, align="centre") for h in (19.0, -22.5)]
    marks.append(step("sketch.finish"))
    parts = [("Flat heat pipe", (1.0, 26.8, z1), (-64, 30)), ("Narrow strip", (120.0, 0.0, z1), (10, -48)), ("Wide strip, upper", (60.0, width, z1), (10, 48)), ("Fin stack", (176.0, 40.5, 8.5), (76, -16)),
             ("Cover", (147.1, 63.0, z1), (62, 34)), ("Chip block", (44.7, 19.0, face), (-62, -18)), ("Memory bar", (69.5, 11.0, face), (-34, -36)), ("Tube", (174.0, 3.85 - 2.8, (z1 + hs.TUBE[2]) / 2), (60, -48))]
    balloons = [step("drawing.balloon.add", view=iso, edge={"point": list(p), "path": [place[n]]}, at=list(xy)) for n, p, xy in parts]
    balloons.append(step("drawing.balloon.add", view=lower, edge={"point": [60.0, width, 0.0], "path": [place["Wide strip, lower"]]}, at=[-20, -56]))
    columns = [c for c in table["record"]["table"]["columns"] if c["name"] not in ("mass", "ballooned")]
    lists = [step("drawing.table.edit", table=table["table"], set={"columns": columns, "cap_mm": 2.5, "row_height_mm": 5.5})]
    last = run("drawing_4", [again, *dims, *lists, *marks, *notes, *balloons, step("drawing.check"),
                             step("drawing.export", sheets=["Heatsink", "Sections"], format="pdf", path=f"hardware/mechanical/{STEM}_drawing.pdf")], "--in", design, "--save", design)
    found = [f for f in last[-2]["findings"] if f["kind"] not in ("overridden", "empty_field")]
    print(f"drawing: {len(dims)} sizes, {len(balloons)} part numbers, {len(found)} problems")
    for f in found:
        print(" ", f["kind"], f.get("sheet"), f.get("object"), f.get("item", ""), f["why"])


def main() -> None:
    design = (OUT / f"{STEM}.sc").relative_to(ROOT).as_posix()
    model(design)
    drawing(design)
    (ROOT / f"{design}.bak").unlink(missing_ok=True)                        # the program keeps the design of the step before


if __name__ == "__main__":
    main()
