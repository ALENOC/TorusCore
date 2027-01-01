#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Compares the numbers on the pages with the board files and with docs/simulations/data. Stops with an error if a page
shows an old value. The data files themselves are made again with the commands on each simulation page.

  python3 docs/calc/check_docs.py      # needs the Python module of KiCad 10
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
    return (ROOT / page).read_text(encoding="utf-8").replace("&nbsp;", " ").replace("&shy;", "").replace("**", "").replace("`", "")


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


def heat():
    page, t = SIM + "thermal.md", (DATA / "thermal_sim_a4.txt").read_text()
    for label, name in (("Idle", "Idle"), ("LLM decode", "LLM Decode"), ("Full load", "Full"), ("Sustained peak", "WC"), ("Hot room", "Hot"), ("Emergency", "Emergency")):
        m = next(x for x in re.findall(r"^\s+(\w[^|\n]*?)\s*\|\s*([\d.]+)W?\s*\|\s*([\d.]+)C?\s*\|\s*([\d.]+)%\s*\|[^|]*\|[^|]*\|[^|]*\|\s*([\d.]+)C?\s*\|\s*([\d.]+)", t, re.M) if name in x[0])
        found = [line for line in text(page).splitlines() if line.startswith("| " + label)]
        test(len(found) == 1 and [float(x) for x in numbers(found[0].split("|")[2:])] == [float(m[3]), float(m[5]), float(m[4])], f"{page}: '{label}' is {m[3]}%, {m[4]} C, {m[5]} dBA")
    d = table("cooling_limits.csv")
    for kit in ("quiet", "hot"):
        for a, b in zip(d[::2], d[1::2]):
            if a["kit"] == kit:
                found = [numbers(x.split("|")[2:]) for x in text(page).splitlines() if x.startswith(f"| {kit.title()}, {a['W']} W, {a['inlet_C']} °C |")]
                want = [a["fan_pct"], f"{float(a['dBA']) + 1e-9:.0f}", *(f"{max(float(r['module_C']), float(r['bottom_DRAM_C'])):.1f}" for r in (a, b))]
                test(len(found) == 1 and all(abs(float(x) - float(y)) < 0.051 for x, y in zip(found[0], want)), f"{page}: {kit} {a['W']} W {a['inlet_C']} C is {want}, page {found}")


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
        for i, (label, digits) in enumerate((("Air through the heatsink, CFM", 1), ("Air lost", 1), ("Pressure drop, Pa", 0), ("Module temperature, °C", 1))):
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
    for check in (revision, boards, lanes, power, heat, air, cost, same_everywhere):
        check()
    print("\n".join(errors) or f"{count} checks: the pages agree with the boards and with the data files")
    sys.exit(bool(errors))
