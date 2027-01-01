#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Compares the numbers on the pages with the board files and with docs/simulations/data. Stops with an error if a page
shows an old value. The data files themselves are made again with the commands on each simulation page.

  python3 docs/calc/check_docs.py                  # needs the Python module of KiCad 10
  python3 docs/calc/check_docs.py heat limits      # only these parts
"""
import collections
import csv
import hashlib
import json
import pathlib
import re
import statistics
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
SIM, DATA = "docs/simulations/", ROOT / "docs/simulations/data"
BOARDS = {"A": "TorusCore_A4_Base", "B": "TorusCore_A4_Mezz", "bridge A4": "TorusBridge_A4", "bridge A8": "TorusBridge_A8"}
README = ["README.md", *sorted(f"docs/i18n/{f.name}" for f in (ROOT / "docs/i18n").glob("README.*.md"))]
errors, count = [], 0


def text(page):
    return (ROOT / page).read_text(encoding="utf-8").replace("&nbsp;", " ").replace("&shy;", "").replace("**", "").replace("`", "").replace('<span dir="ltr">', "").replace("</span>", "")


def table(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test(ok, message):
    global count
    count += 1
    if not ok:
        errors.append(message)


def numbers(cells):
    return [n.replace(",", "") for n in re.findall(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?", " | ".join(cells))]


def row(page, label, *want):
    """One table row of the page starts with this label and has exactly these numbers after it."""
    found = [numbers(line.split("|")[2:]) for line in text(page).replace("<br>", " ").splitlines() if line.startswith("| " + label)]
    test([str(w) for w in want] in found, f"{page}: row '{label}' has {found}, expected {[str(w) for w in want]}")


def says(page, *want):
    t = text(page)
    for w in want:
        test(w in t, f"{page}: '{w}' is missing")


def revision():
    """Boards, schematics, the text printed on the four boards, parts list, badge and pages name the same revision."""
    files = [f for name in BOARDS.values() for f in sorted((ROOT / "hardware" / name).iterdir()) if f.suffix in (".kicad_pcb", ".kicad_sch")]
    rev = re.search(r'\(rev "([\d.]+)"\)', (ROOT / f"hardware/{BOARDS['A']}/{BOARDS['A']}.kicad_pcb").read_text(encoding="utf-8"))[1]
    for f in files:
        t = f.read_text(encoding="utf-8")
        shown = {n for mark in (r'\(rev "', "REV ", "Rev ", r"Rev\. ") for n in re.findall(mark + r"(\d+\.\d+)", t)}
        test(shown == {rev}, f"{f.name}: revision {sorted(shown)}, PCB-A has {rev}")
    for name in ("TorusBridge_A4", "TorusBridge_A8"):
        says(f"hardware/{name}/{name}.kicad_pcb", f'(gr_text "REV {rev} ')
    for k in "AB":
        t = text(f"hardware/{BOARDS[k]}/{BOARDS[k]}.kicad_pcb")
        sides = re.findall(rf'\(gr_text "[^"]*PCB-{k}   \|   REV {re.escape(rev)}"\s+\(at [^)]+\)\s+\(layer "([FB])\.SilkS"\)', t)
        test(sorted(sides) == ["B", "F"] and t.count('(gr_text "TORUSCORE A4') == 2, f"PCB-{k}: name and revision {rev} must be printed on both sides, found on {sides}")
    test((ROOT / f"hardware/bom_toruscore_a4_rev{rev.replace('.', '_')}.csv").exists(), f"no parts list of revision {rev}")
    says("docs/assets/badges/revision.svg", f"<title>revision: {rev}</title>")
    says("DESIGN_SPEC.md", f"# Design specification, revision {rev}\n")
    says("docs/status.md", f"# Status of revision {rev}\n", f"## What changed in revision {rev}\n")
    for page, *places in (("hardware/README.md", "all for", "STEP file of"), ("firmware/README.md", "boards of"), ("docs/bom_carrier_a4.md", "PCB-B of"),
                          ("docs/bridges.md", "files of"), (SIM + "README.md", "card,")):
        says(page, *(f"{x} revision {rev}" for x in places))
    for page in README:
        shown = [re.findall(r"(?<![\d.])1\.\d(?!\d|\.\d)", x) for x in text(page).splitlines() if "revision.svg" in x or x.startswith("> ")]
        test([x for x in shown if x] == [[rev], [rev]], f"{page}: revision {shown}, expected {rev} on the badge and in the warning")


def boards():
    parts, nets, places, boot = {}, {}, {}, {}
    for k, name in BOARDS.items():
        path = ROOT / "hardware" / name / f"{name}.kicad_pcb"
        sha = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        label = k.replace("bridge", "Bridge") if "bridge" in k else "PCB-" + k
        says("docs/status.md", f"| {label} | {sha} |", f"| {label}{', proposal' if k == 'bridge A8' else ''} | 0 | 0 | 0 |")
        board = pcbnew.LoadBoard(str(path))
        fp = board.GetFootprints()
        other = re.compile(r"TestPoint_|MountingHole_|PCIe_CEM_|Edge_")
        parts[k] = sum(not other.match(str(f.GetFPID().GetLibItemName())) and not f.IsDNP() for f in fp)
        places[k] = len(fp)
        nets[k] = len({p.GetNetname() for p in board.GetPads()} - {"", "GND"} - {p.GetNetname() for p in board.GetPads() if p.GetNetname().startswith("unconnected-")})
        if k == "A":
            pins = {p.GetNumber(): p.GetNetname() for p in board.FindFootprintByReference("U_MCU").Pads()}
            shown = dict(m for x in text("docs/mcu_pinout_a4.md").splitlines() for m in re.findall(r"\| (\d+), [^|]+ \| ([^| ]+) (?=\|)", x))
            test({n: shown.get(n) for n in pins} == pins, f"docs/mcu_pinout_a4.md: the pin table is not the one of U_MCU: {[n for n in pins if shown.get(n) != pins[n]]}")
        lane = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetClassName() == "NC_AXLINK_32G"]
        for v in board.GetTracks():
            if v.GetClass() == "PCB_VIA" and v.GetNetname().startswith("BST_M"):
                near = min(v.GetEffectiveShape(t.GetLayer()).GetClearance(t.GetEffectiveShape(t.GetLayer())) for t in lane) / 1e6
                boot[v.GetNetname()[4:]] = min(near, boot.get(v.GetNetname()[4:], 9))
    for page in README:
        for side in "AB":
            size = {"A": "312 x 111 mm", "B": "245 x 98 mm"}[side]
            line = [x for x in text(page).splitlines() if x.startswith(f"PCB-{side}") and size in x]
            test(len(line) == 1 and str(parts[side]) in re.findall(r"\d+", line[0]), f"{page}: PCB-{side} has {parts[side]} parts")
    says("docs/status.md", f"PCB-A has {places['A']} parts and places, PCB-B has {places['B']}")
    row(SIM + "board-checks.md", "Parts equal to the library", places["A"], places["A"], places["B"], places["B"])
    says(SIM + "board-checks.md", f"{nets['A']} nets of PCB-A and {nets['B']} nets of PCB-B")
    says("docs/status.md", *(f"{mm:.2f} mm ({m})" for m, mm in boot.items() if mm < 0.76))
    for f in DATA.glob("*rc.json"):
        d = json.loads(f.read_text())
        bad = [*d.get("violations", []), *d.get("unconnected_items", []), *d.get("schematic_parity", []), *(v for s in d.get("sheets", []) for v in s["violations"])]
        test(not bad, f"{f.name}: {len(bad)} errors in the KiCad report")


def eyes(page):
    """Smallest eye of each group of lanes, and the coupling of the vias that were moved."""
    d = table("eye_pcie5.csv")

    def least(lane, materials="chosen", extra="0", neighbours="yes"):
        v = [r for r in d if (r["lanes"], r["materials"], r["extra_loss_dB"], r["neighbours"]) == (lane, materials, extra, neighbours)]
        test(len(v) == 16, f"eye_pcie5.csv: {len(v)} lanes for {lane}, {materials}, {extra} dB")
        return f"{min(float(r['eye_mV']) for r in v):.1f}", f"{min(float(r['eye_UI']) for r in v):.2f}"
    board, bridge = least("one board"), least("through the bridge")
    row(page, "16 on one board", *board)
    row(page, "16 through the bridge", *bridge)
    says(page, f"The smallest eye is {bridge[0]} mV high and {bridge[1]} UI wide".replace("eye", "[eye](#eye-diagrams-of-the-32-lanes)"),
         f"{least('one board', neighbours='no')[0]} mV and {least('through the bridge', neighbours='no')[0]} mV high")
    for name in ("Chosen", "Nominal", "Worst case"):
        for extra in ("0", "4", "8"):
            if extra != "8" or name == "Chosen":
                row(page, f"{name}, {'nothing added' if extra == '0' else extra + ' dB'} |", *(x for lane in ("one board", "through the bridge") for x in least(lane, name.lower(), extra)))
    test(all(float(r["eye_mV"]) > 15 and float(r["eye_UI"]) > 0.3 for r in d), "eye_pcie5.csv: a lane is under 15 mV or 0.30 UI")
    row("docs/status.md", "Smallest eye of the 32 lanes", *bridge, 15, "0.30")
    says(SIM + "README.md", f"Smallest eye {bridge[0]} mV and {bridge[1]} UI")
    for p in ("docs/bridges.md", "DESIGN_SPEC.md"):
        says(p, f"at least {bridge[0]} mV and {bridge[1]} UI")
    for f in README:
        test(re.search(rf"\| {bridge[0]} mV<br>{bridge[1]} UI \|".replace(".", "[.,]"), text(f)), f"{f}: smallest eye {bridge[0]} mV, {bridge[1]} UI")
    v = {}
    for r in table("via_neighbours_3d.csv"):
        if r["GHz"] == "16":
            v.setdefault(f"{r['victim']}, {r['aggressor']}", {})[r["layout"]] = f"{float(r['coupling_dB']):.1f}"
    for pair, x in v.items():
        row(page, pair, *(x[k] for k in ("D-67", "D-68") if k in x))


def lanes():
    d = table("channels_cross_board.csv")

    def worst(rate, bridge, tier, group=None):
        return f"{max(-float(r['SDD21_dB']) for r in d if (r['rate_GT_s'], r['bridge'], r['tier']) == (rate, bridge, tier) and group in (None, r['group'])):.1f}"
    one, board, slow, ring = ([worst(*k, t, *g) for t in "NW"] for k, g in ((("32", "Bridge-A4"), ()), (("32", "none"), ()), (("8", "Bridge-A4"), ()), (("32", "Bridge-A8"), ("Ring",))))
    over = sum(-float(r["SDD21_dB"]) > 28 for r in d if (r["rate_GT_s"], r["bridge"], r["tier"]) == ("32", "Bridge-A4", "W"))
    page = SIM + "signal-integrity.md"
    row(page, "32 GT/s, 16 lanes through", *one)
    row(page, "32 GT/s, 16 lanes that stay", *board)
    row(page, "8 GT/s, 4 lanes", *slow)
    row(page, "32 GT/s, ring of two", *ring)
    row("docs/bridges.md", "One card, 16 lanes", *one)
    row("docs/bridges.md", "One card, 4 lanes", *slow)
    row("docs/bridges.md", "Ring of two cards", *ring)
    for p in (page, "docs/bridges.md", "DESIGN_SPEC.md"):
        says(p, "is 28 dB at 32 GT/s and 22 dB at 8 GT/s")
    says("docs/bridges.md", f"{over} of 16 are over it")
    says(page, f"{over} of the 16 lanes through the bridge are over")
    says("docs/status.md", f"one card, nominal | {one[0]} dB", f"{one[1]} dB, {over} of 16 lanes over", f"{board[1]} dB", f"{slow[1]} dB", f"{ring[0]} dB and {ring[1]} dB")
    says(SIM + "README.md", f"{one[0]} dB nominal, {one[1]} dB worst case")
    row("DESIGN_SPEC.md", "32 GT/s through the bridge", *one)
    row("DESIGN_SPEC.md", "32 GT/s on one board", *board)
    row("DESIGN_SPEC.md", "8 GT/s through the bridge", *slow)
    says("DESIGN_SPEC.md", f"{over} of 16 lanes through the bridge are over 28 dB", f"missed by {over} of 16 lanes")
    e = table("lane_eye.csv")
    for label, rate, kinds in (("32 GT/s, one board |", "32", ("one board",)), ("32 GT/s, bridge |", "32", ("through the bridge",)), ("8 GT/s, all 8 lanes |", "8", ("one board", "through the bridge"))):
        v = [r for r in e if r["rate_GT_s"] == rate and r["lanes"] in kinds and r["extra_loss_dB"] == "0"]
        row(page, label, f"{max(float(r['loss_dB']) for r in v):.1f}", f"{min(float(r['eye_mV']) for r in v):.1f}", f"{min(float(r['eye_UI']) for r in v):.2f}")
        test(not sum(int(r["errors"]) for r in v), f"lane_eye.csv: bit errors in '{label}'")
    eyes(page)
    o = table("axlink_options.csv")
    for line in text(page).splitlines():
        if m := re.match(r"\| [^|]*\(([A-Z]{3})\)[^|]*\| [\d.]+ \| ([\d.]+) dB \|$", line):
            test(m[2] == f"{max(float(r[m[1]]) for r in o):.2f}", f"{page}: worst lane of {m[1]} is {max(float(r[m[1]]) for r in o):.2f} dB")
            test(m[1] == "WWW" or not sum(float(r[m[1]]) > 28 for r in o), f"{page}: {m[1]} has lanes over 28 dB")
    chosen = max(float(r["PLP"]) for r in o)
    says(page, f"The worst lane has {chosen:.2f} dB, a margin of {28 - chosen:.2f} dB")
    says("docs/bridges.md", f"the worst lane has {chosen:.1f} dB")
    says("DESIGN_SPEC.md", f"the worst lane has {chosen:.2f} dB", f"(margin {28 - chosen:.1f} dB)")
    says("docs/status.md", f"with a margin of {28 - chosen:.1f} dB")
    mm = {}
    for r in d:
        if r["rate_GT_s"] == "32" and r["tier"] == "N" and r["bridge"] in ("none", "Bridge-A4"):
            mm.setdefault(tuple(sorted(re.findall(r"M\d", r["lane"]))), []).extend((float(r["P_planar_mm"]), float(r["N_planar_mm"])))
    for a, b in (("M0", "M1"), ("M1", "M3"), ("M3", "M2"), ("M2", "M0")):
        v = mm[tuple(sorted((a, b)))]
        row("docs/toruscore_a4_spec.md", f"{a} and {b}", f"{min(v):.0f}", f"{max(v):.0f}")
    far, near = (max(max(mm[k]) for k in ks) for ks in ((("M0", "M2"), ("M1", "M3")), (("M0", "M1"), ("M2", "M3"))))
    says(page, f"has {far:.0f} mm of copper on the two boards", f"up to {near:.0f} mm long")
    says("DESIGN_SPEC.md", f"{far:.0f} mm of carrier copper through the bridge, {near:.0f} mm on one board")
    c = table("channel_screen.csv")
    kinds = (("AXLink 32 GT/s", "NC_AXLINK", 85), ("PCIe Gen 3", "NC_PCIE", 85), ("SFP+ 10G", "NC_SFP", 100), ("Clocks", "NC_CLK", 85), ("USB 2.0", "NC_USB2", 90))
    for label, start, _ in kinds:
        n = collections.Counter(r["status"] for r in c if r["net_class"].startswith(start))
        row(page, label + " |", *(n[s] for s in ("green", "yellow", "red")))
    for label, cls, target in (("AXLink 32 GT/s", "NC_AXLINK_32G", 85), ("PCIe Gen 3, modules", "NC_PCIE_G3_8G", 85), ("PCIe Gen 3, PC slot", "NC_PCIE_G3_8G_HOST", 85), ("Clocks", "NC_CLK_100M_HCSL", 85), ("USB 2.0", "NC_USB2_90D", 90), ("SFP+", "NC_SFP_10G_100D", 100)):
        z = [[float(r["z_mean_ohm"]) for r in c if r["net_class"] == cls and r["board"] == b] for b in ("PCB-A", "PCB-B")]
        row(page, f"{label}, {target} Ω |", *(f"{statistics.median(v):.1f}" for v in z if v))
    out = sum(abs(float(r["z_mean_ohm"]) / t - 1) > 0.1 for r in c for _, s, t in kinds if r["net_class"].startswith(s))
    says(page, f"{out} sections are more than 10% away")
    v = table("return_vias.csv")
    near = [(sum(int(r["over_limit"]) for r in v if r["board"] == b), sum(r["board"] == b for r in v)) for b in ("Base", "Mezz")]
    for p in (page, "docs/status.md", "DESIGN_SPEC.md"):
        says(p, f"{near[0][0]} of {near[0][1]}", f"{near[1][0]} of {near[1][1]}")
    s = {(r["material"], r["section"]): float(r["largest_total_dB"]) + 1e-9 for r in table("sfp_options.csv")}
    for label, sec, short in (("Port 0, receive", "SFP0_RD", None), ("Port 0, transmit", "SFP0_TD", None), ("Port 1, receive, cage", "SFP1_RD_cage", "Receive, cage"), ("Port 1, receive, retimer", "SFP1_RD_module", "Receive, retimer"),
                              ("Port 1, transmit, module", "SFP1_TD_module", "Transmit, module"), ("Port 1, transmit, retimer", "SFP1_TD_cage", "Transmit, retimer")):
        old = {"Port 0, receive": "7.44", "Port 0, transmit": "8.57", "Port 1, receive, cage": "8.38", "Port 1, receive, retimer": "5.11", "Port 1, transmit, module": "4.02", "Port 1, transmit, retimer": "6.75"}[label]
        row(page, label, old, f"{s['NP-175F', sec]:.2f}")
        if short:
            row("docs/sfp1_retimer.md", short, old, f"{s['NP-175F', sec]:.2f}")
            says("docs/sfp1_retimer.md", "The limit is 8.2 dB")
    says("docs/status.md", f"| {max(x for (m, _), x in s.items() if m == 'NP-175F'):.1f} dB | 8.2 dB |")


def power():
    d = [r for r in table("dc_drop.csv") if r["drop_percent"]]
    page = SIM + "power-integrity.md"
    for line in text(page).splitlines():
        m = re.match(r"\| (\+\w+), ([AB]) \| ([\d.]+) A \| ([\d.]+) mV \|", line)
        if m:
            r = next(r for r in d if r["rail"] == m[1] and r["board"][-1] == m[2])
            test(abs(float(r["load_a"]) - float(m[3])) < 0.051 and abs(float(r["max_drop_mv"]) - float(m[4])) < 0.051, f"{page}: {m[1]} on {m[2]} is {r['load_a']} A, {r['max_drop_mv']} mV")
    most = max(d, key=lambda r: float(r["drop_percent"]))
    says(page, f"The largest drop is {float(most['drop_percent']):.2f}%")
    says("docs/status.md", f"| {float(most['drop_percent']):.2f}%, {most['rail']} | 5% |")
    says(SIM + "README.md", f"{float(most['drop_percent']):.2f}% largest drop")
    for f in README:
        test(re.search(rf"\| {float(most['drop_percent']):.1f}% \| 5% \|".replace(r".", "[.,]"), text(f)), f"{f}: largest voltage drop {float(most['drop_percent']):.1f}%")
    p = table("pdn_5v.csv")
    for label, bulk, age in (("Five of 9 mΩ, new", "5 x 9 mOhm", "new"), ("Five of 9 mΩ, old", "5 x 9 mOhm", "end of life"), ("Four of 9 mΩ, old", "4 x 9 mOhm", "end of life"), ("Four of 6 mΩ, old", "4 x 6 mOhm", "end of life")):
        v = [r for r in p if (r["bulk"], r["age"]) == (bulk, age)]
        big = [max(float(r["largest_drop_mV"]) for r in v if r["load_step_A"] == a) for a in ("10", "15")]
        row(page, label, *(f"{x:.0f}" for x in big), f"{min(float(r['lowest_module_V']) for r in v):.2f}", f"{max(float(r['highest_module_V']) for r in v):.2f}")


def cells(out, title):
    """The tables of one numbered part of a saved output, as lists of cells."""
    part = re.search(rf"^{title}.*?(?=^\d+\. |\Z)", (DATA / out).read_text(), re.M | re.S)[0]
    return [[c.strip() for c in x.split("|")] for x in part.splitlines() if "|" in x]


def heat():
    """Chips, memory, fan speed and noise against thermal_sim_a4.txt and cooling_limits.csv."""
    page, sim, d = SIM + "thermal.md", "thermal_sim_a4.txt", table("cooling_limits.csv")
    points = {c[0]: c for c in cells(sim, "2")[1:]}
    for name, c in points.items():
        row(page, f"{name}, {c[1]} W, {c[2]} °C", c[4].rstrip("%"), c[9], c[7])
    test(len(points) == 6, f"{sim}: {len(points)} operating conditions")
    says(page, f"{points['Hot room'][8]} and {points['Emergency'][8]} °C", f"The fans need {points['LLM decode'][9]} dBA")
    for a, b in zip(d[2::2], d[3::2]):          # without idle
        row(page, f"{a['kit'].title()}, {a['W']} W, {a['inlet_C']} °C", *(x["lowest_fan_pct_80C"] if x["lowest_fan_pct_80C"] != "none" else
            f"{max(float(x[k]) for k in ('chip_C', 'memory_below_C', 'memory_above_C')):.1f}" for x in (a, b)))
    for c in cells(sim, "3")[1:]:
        row(page, f"{c[0]} °C, {c[1]}", c[7], c[6])
    for c in cells(sim, "1")[1:]:
        if "over" not in c[3]:
            row(page, c[0].split(" (")[0].replace(" MR4028W12B1+6-RSR", ", hot kit"), c[3], c[4])
    fins = cells("heatsink_a4.txt", "6")[-3:]
    for c in fins:
        row(page, c[0] + " |", c[2], c[3])
    chip, noise = points["Sustained peak"][7], points["LLM decode"][9]
    alone = re.search(r"LLM decode.*?for the chips alone (\d+)% would", (DATA / sim).read_text(), re.S)[1]
    less = next(c[2] for c in fins if c[0] == "54")
    says(page, f"For the main chips alone {alone}% and {less} dBA would be enough", f"The card itself stays at {noise} dBA")
    row("docs/status.md", "Main chips, 215 W, air of 35 °C", chip, 80)
    row("docs/status.md", "Noise while a model answers", noise, 38)
    row("docs/thermal_cooling_design_a4.md", "Main chip, quiet kit, 215 W, 35 °C air", chip, 80)
    row("docs/thermal_cooling_design_a4.md", "Main chip, hot kit, 233 W, 42 °C air", points["Emergency"][7], 80)
    says(SIM + "README.md", f"Chips at {chip} °C with 215 W")
    says("DESIGN_SPEC.md", f"Not met: {float(noise):.0f} dBA in the model", f"For the main chips alone {float(less):.0f} dBA would be enough",
         f"{noise} dBA while a model answers, target 38 dBA. Main chips at {points['LLM decode'][7]} °C there, {points['Full load'][7]} °C at 200 W")
    says("docs/status.md", f"{points['LLM decode'][4]} and {noise} dBA while a model answers, {float(noise) - 38:.0f} dB over the target. The main chips alone need {alone}%")
    small_parts(page, points, d, alone)
    for f in README:
        for want in (rf"\| {chip} °C \| 80 °C \|", rf"\| {float(noise):.0f} dBA \| 38 dBA \|"):
            test(re.search(want.replace(".", "[.,]"), text(f)), f"{f}: no row with {want}")


def small_parts(page, points, d, alone):
    """SSDs, PCIe switch, SFP+ modules and the two sensors against thermal_a4.txt, memory against cooling_limits.csv."""
    t, design = (DATA / "thermal_a4.txt").read_text(), "docs/thermal_cooling_design_a4.md"
    front = {(int(w), int(air)): v for w, air, *v in re.findall(r"kit +at +\d+% +\| +(\d+) \| +(\d+) \| +([\d.]+) \| +([\d.]+) \| ([\d.]+)", t)}
    for k, label in enumerate(("PCIe switch, chip", "Optical modules, 1.5 W each", "Optical modules, 1.0 W each")):
        row(page, label, f"{max(float(front[w, 30][k]) for w in (120, 200)):.1f}", front[200, 45][k])
    decode, full, room = (points[n][11].split(", ") for n in ("LLM decode", "Full load", "Hot room"))
    for k, label in enumerate(("Exhaust sensor", "Board sensor")):
        row(page, label, f"{max(float(decode[k]), float(full[k])):.1f}", room[k])
    says(page, f"120 W with the fans at {points['LLM decode'][4]} and 200 W at {points['Full load'][4]}")
    says(design, "show up to {:.0f} and {:.0f} °C in allowed conditions".format(*(max(float(v[11].split(", ")[k]) for v in points.values()) for k in (0, 1))))
    ssd = {(air, pct or "100"): c for pct, air, c in re.findall(r"kit at +(\d+)%, +[\d.]+ CFM, (\d+) C air: .*?([\d.]+) C(?: \||$)", t, re.M)}
    row(page, "SSD at 3 W, quiet kit at 93%, 35 °C air", ssd["35", "93"], 70)
    row(page, "SSD at 3 W, quiet kit at 55%, 30 °C air", ssd["30", "55"], 70)
    row(page, "SSD at 3 W, hot kit, 45 °C air", ssd["45", "100"], 70)
    row(design, "SSD, 45 °C air", ssd["45", "100"], 70)
    hottest = f"{max(float(v[0]) for v in front.values()):.1f}"
    row(page, "PCIe switch chip, quiet kit at 55%, 30 °C air", hottest, 125)
    row(design, "PCIe switch, chip", hottest, 125)
    row(design, "SFP+ modules, 1.5 W each, 45 °C air", front[200, 45][1], 85)
    stage = re.search(r"TPS548B28 .*?: ([\d.]+) C with the pad", t)[1]
    row(page, "Power stage chip", stage, 125)
    row(design, "5 V converter, chip", stage, 125)
    says("DESIGN_SPEC.md", f"reach {front[120, 30][1]} °C while a model answers and {front[200, 45][1]} °C in air of 45 °C")
    slow = re.search(r"With only (\d+)% .*?SSD ([\d.]+) C, PCIe switch ([\d.]+) C", t).groups()
    says(page, f"At {slow[0]}%, enough for the main chips, a drive that writes at its full 3 W would reach {slow[1]} °C, and the switch {slow[2]} °C")
    test(slow[0] == alone, f"thermal_a4.txt: {slow[0]}% in place of {alone}%")
    hot = {(x["W"], x["inlet_C"]): x for x in d if x["kit"] == "hot" and x["case"] == "normal"}
    for where, w, air, key in (("backplates", "233", "42", "memory_below_C"), ("backplates", "200", "45", "memory_below_C"), ("heatsink", "233", "42", "memory_above_C")):
        row(page, f"Memory on the {where}, hot kit, {w} W, {air} °C air", f"{float(hot[w, air][key]):.1f}", 80)
    row(design, "Memory on the backplates, hot kit", f"{max(float(hot[k]['memory_below_C']) for k in (('233', '42'), ('200', '45'))):.1f}", 80)
    row(design, "Memory on the heatsink, hot kit", f"{max(float(hot[k]['memory_above_C']) for k in (('233', '42'), ('200', '45'))):.1f}", 80)


def limits():
    """Temperature limits and fan curves on the pages against the source of the firmware."""
    code, design = (ROOT / "firmware/src/control.c").read_text(), "docs/thermal_cooling_design_a4.md"
    v = {k: int(x) for k, x in re.findall(r"#define (\w+) (\d+)", (ROOT / "firmware/src/board.h").read_text())}
    full, less, stop, now = (f"{v['CASE_' + k] / 10:g}" for k in ("FULL_FAN", "THROTTLE", "TRIP", "TRIP_NOW"))
    out_less, out_stop, board_stop = (f"{v[k] / 10:g}" for k in ("EXHAUST_THROTTLE", "EXHAUST_TRIP", "BOARD_TRIP"))
    hard, again = str(v["EXHAUST_HARD_C"]), str(v["EXHAUST_AGAIN_C"])
    for name, label, unit in (("case", "Hottest main chip or memory", 10), ("exhaust", "Exhaust sensor", 10), ("board", "Board sensor", 10), ("power", "Power of the card, without the fans", 1)):
        points = [(v.get(x) or int(x), p) for x, p in re.findall(r"\{(\w+), (\d+)\}", re.search(rf"by_{name}\[\] = \{{(.*?)\}};", code)[1])]
        row(design, label, *(n for x, p in points[:-1] for n in (p, f"{x / unit:g}")), f"{points[-1][0] / unit:g}")
    row(design, "Hottest main chip or memory", less, stop, now)
    row(design, "Exhaust sensor", out_less, out_stop, hard)
    row(design, "Board sensor", board_stop)
    says(design, f"{v['FAN_MIN_QUIET']}% with the quiet kit, {v['FAN_MIN_HOT']}% with the hot kit", f"Why {less} and {stop} °C")
    says("docs/mcu_pinout_a4.md", f"Exhaust sensor at {hard} °C", f"allows branch A again at {again} °C", f"at least {v['FAN_MIN_QUIET']}% with the quiet kit and {v['FAN_MIN_HOT']}% with the hot kit",
         f"Full speed at {full} °C on a main chip. At {less} °C the modules are asked to do less, at {stop} °C the card stops")
    says(SIM + "power-integrity.md", f"The exhaust sensor turns A off at {hard} °C in hardware")
    says(SIM + "thermal.md", f"asks for less load at {less} °C")
    says("firmware/README.md", f"At {less} °C on a main chip or memory the card asks for less load, at {stop} °C it stops")
    says("docs/status.md", f"Less load at {less} °C on a main chip or memory, before 75 °C. Stop at {stop} °C, before 78 °C")
    says("DESIGN_SPEC.md", f"less load at {less} °C (before 75), stop at {stop} °C (78), stop at once at {now} °C (82), full fan speed at {full} °C (70)",
         f"less load at {out_less} °C (before 65), stop at {out_stop} °C (70), stop by hardware at {hard} °C (80). Board sensor: stop at {board_stop} °C (85)", f"turns branch A off at {hard} °C")
    cases = {p: re.findall(r"(\d+) cases", text(p)) for p in ("firmware/README.md", "DESIGN_SPEC.md", "docs/status.md")}
    test(len({n for x in cases.values() for n in x}) == 1 and all(cases.values()), f"number of firmware tests: {cases}")


def heatsink():
    """Sizes, temperatures, loads and weight of the heatsink against heatsink_a4.txt, on its own page and on the first pages."""
    page, out = "docs/heatsink.md", "heatsink_a4.txt"
    t = (DATA / out).read_text()
    size, gap = re.search(r"outside ([\d.]+ x [\d.]+ x [\d.]+), .*?, ([\d.]+) between two opposite contact faces", t).groups()
    pipes, pipe, narrow, wide = re.search(r"(\d+) heat pipes ([\d.x ]+), strips ([\d.]+) and ([\d.]+) wide", t).groups()
    blocks, block, bars, bar = re.search(r"(\d+) chip blocks ([\d.x ]+), (\d+) memory bars ([\d.x ]+),", t).groups()
    fins, thick, apart = re.search(r"(\d+) aluminium fins of ([\d.]+), ([\d.]+) apart", t).groups()
    grams = re.search(r"^  total +([\d.]+)$", t, re.M)[1]
    block, bar, thin = (re.sub(r"0$", "", x) for x in (block, bar, thick))
    says(page, f"| 1 | {pipes} flat heat pipes", f"| {pipe} |", f"| 2.0 x {narrow} x 176 |", f"| 2.0 x {wide} x 176 |", f"{fins} aluminium fins", f"| {thick} thick<br>",
         f"| 7 | {blocks} copper blocks for the main chips | {block} |", f"| 8 | {bars} copper bars for the memory | {bar} |",
         f"Size without the raised areas: {size} mm. Weight: {float(grams):.0f} g with solder", f"{gap} ±0.05 mm between the two sides", f"A gap of {apart} mm between the fins")
    row("docs/thermal_cooling_design_a4.md", "Heatsink with solder", grams)
    whole = f"{size.rsplit(' x ', 1)[0]} x {float(gap):.0f}"
    for f in README:
        for want in (rf"\| {pipes} \| {pipe} \|", rf"\| {blocks} \| {block} \|", rf"\| {bars} \| {bar} \|", rf"\| {fins} \| [^|]*{thin}[^|]*\|", rf"{float(grams):.0f} g \| 1 \| {whole} \|"):
            test(re.search(want.replace(".", "[.,]"), text(f)), f"{f}: heatsink table, no row with {want}")
    shown = [c for c in cells(out, "3")[1:] if f"\n| {c[0].title()}, {c[1]} W, {c[2]} °C |" in text(page)]
    test(len(shown) == 5, f"{page}: {len(shown)} of 5 temperatures")
    for c in shown:
        row(page, f"{c[0].title()}, {c[1]} W, {c[2]} °C", c[4], c[6].rstrip("%"))
    design = {c[0]: c[1:] for c in (*cells(out, "5")[1:], *cells(out, "4")[1:])}
    for label, name in (("Flat heat pipes, chosen", "chosen"), ("Copper fins", "copper fins"), ("Three pipes", "3 pipes in each plate"), ("Aluminium strips", "aluminium strips"),
                        ("Vapour chambers", "vapour chambers"), ("Solid copper", "solid copper plates")):
        row(page, label, *design[name])
    worse = [float(design[x][0]) - float(design["chosen"][0]) for x in ("weak heat pipes", "compound twice as thick")]
    says(page, f"With weak pipes the chip is {worse[0]:.1f} °C hotter", f"twice as thick it is {worse[1]:.1f} °C hotter")
    force, press, pad, soft, side = re.search(r"(\d+) N on each bare chip \(([\d.]+) MPa\), (\d+) N on each of eight soft pads \(([\d.]+) MPa\), together (\d+) N", t).groups()
    row(page, "Main chip: compound", press, force)
    row(page, "Memory: soft pad", soft, pad)
    says(page, f"{side} N on each side")
    says("docs/thermal_cooling_design_a4.md", f"Each main chip gets {force} N ({press} MPa), each side {side} N")
    near, tubes, rest = re.search(r"shock of 50 g: ([\d.]+) MPa on the solder of a pipe, ([\d.]+) MPa on the solder of the four tubes \(([\d.]+) MPa at rest\)", t).groups()
    ends = re.search(r"([\d.]+) MPa at the ends of the aluminium fins", t)[1]
    short, cycles, long = re.search(r"at 100 C: ([\d.]+) MPa for a short time, ([\d.]+) MPa for 1000 cycles, ([\d.]+) MPa for 1000 hours", t).groups()
    row(page, "Shock of 50 g, on a pipe", near, short)
    row(page, "Shock of 50 g, on the four tubes", tubes, short)
    row(page, "Warm and cold", ends, cycles)
    row(page, "Weight at rest", f"{float(rest):.2f}", long)
    for f in README:
        load = [re.findall(r"\d+[.,]\d+(?= MPa)", x) for x in text(f).splitlines() if "50 g" in x]
        test([[x.replace(",", ".") for x in v] for v in load] == [[tubes, short]], f"{f}: shock of 50 g, {tubes} and {short} MPa, the page has {load}")


def air():
    page = SIM + "airflow.md"
    t = (DATA / "flow3d_a4.txt").read_text()
    fans, before, after, exit_ = map(float, re.search(r"fans (\d+)  before fins (\d+)  after fins (\d+)  before grille (\d+)", t).groups())
    row(page, "Intake, from the fans", f"{fans - before:.0f}")
    row(page, "Heatsink |", f"{before - after:.0f}")
    row(page, "Exhaust duct", f"{after - exit_:.0f}")
    row(page, "Grille and exit", f"{exit_:.0f}")
    flow = re.search(r"x=305: ([\d.]+)", t)[1], re.search(r"x=5: ([\d.]+)", t)[1]
    row(page, "Air in against air out", *flow)
    row(page, "Air temperature after the heatsink", *re.search(r"after the fins ([\d.]+) C, energy balance ([\d.]+) C", t).groups())
    spread = float(re.search(r"middle of the fins: ([\d.]+)%", t)[1])
    grid, real = map(float, re.search(r"(\d+) mm2 open in the main window, (\d+) mm2 nominal", t).groups())
    swirl = [re.search(r"even flow \d+ Pa, ratio ([\d.]+)", x)[1] for x in ((DATA / "flow3d_swirl_a4.txt").read_text(), t)]
    says(page, f"{float(flow[0]):.1f} CFM through the heatsink", f"varies by {spread:.0f}%", f"{100 - 100 * grid / real:.1f}% too small", f"{swirl[0]} times the even-flow value, against {swirl[1]} without swirl")
    flat = re.sub(r"\n  ", " ", (DATA / "fem_cfd_a4.txt").read_text())
    for part, view in zip(text(page).split("| Seen from ")[1:], ("XY", "XZ")):
        v = [re.search(rf"{view}_{k}:.*?core ([\d.]+) CFM, vent ([\d.]+)%.*?dP ([\d.]+) Pa.*?estimate ([\d.]+) C", flat).groups() for k in ("open", "sealed")]
        for i, (label, digits) in enumerate((("Air through the heatsink, CFM", 1), ("Air lost", 1), ("Pressure drop, Pa", 0), ("Chip temperature, °C", 1))):
            have = [numbers(x.split("|")[2:]) for x in part.splitlines() if x.startswith("| " + label)][0]
            test([float(x) for x in have] == [round(float(w[i]), digits) for w in v], f"{page}: '{label}' ({view}) is {[w[i] for w in v]}, page {have}")


def cost():
    """The cost of one card is the sum of the parts list, without the bridge."""
    with open(ROOT / "hardware/bom_toruscore_a4_rev1_8.csv", newline="", encoding="utf-8") as f:
        total = f"{sum(float(r['total_usd']) for r in csv.DictReader(f) if r['section'] != 'Bridge'):.2f}"
    for page in (*README, "DESIGN_SPEC.md", "hardware/README.md", *(f"docs/{x}.md" for x in ("bom_carrier_a4", "decisions_a4", "status"))):
        shown = [x.replace(",", ".") for x in re.findall(r"\$(39\d(?:[.,]\d\d)?)(?!\d)", text(page))]
        test(shown and all(x in (total, f"{float(total):.0f}") for x in shown), f"{page}: one card costs {total} USD, the page has {shown}")


def same_everywhere():
    """The translations have the same numbers as the English page. The bodies and the total mass agree on every page."""
    def digits(page):
        t = re.sub(r"https?://\S+|\]\([^)]*\)|<[^>]+>", "", text(page))
        return collections.Counter(re.findall(r"\d", t))
    for f in README[1:]:
        test(digits(f) == digits(README[0]), f"{f}: other numbers than in README.md")
    pages = (SIM + "board-checks.md", "docs/thermal_cooling_design_a4.md", "hardware/README.md")
    clash = [numbers(x.split("|")[2:])[0] for x in text(pages[0]).splitlines() if x.startswith(("| Cooling parts, pads", "| The same parts with both"))]
    for p in pages[1:]:
        says(p, *(f"{n} bodies" for n in clash))
    grams = float(re.search(r"\| Total \| ([\d.]+) \|", text(pages[1]))[1])
    row(pages[0], "Total", f"{grams:.0f}")


if __name__ == "__main__":
    for check in (revision, boards, lanes, power, heat, limits, heatsink, air, cost, same_everywhere):
        if not sys.argv[1:] or check.__name__ in sys.argv[1:]:
            check()
    print("\n".join(errors) or f"{count} checks: the pages agree with the boards and with the data files")
    sys.exit(bool(errors))
