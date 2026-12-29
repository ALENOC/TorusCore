#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draw the block diagram of one card. Needs fontTools. Output: docs/assets/charts/blocks-{light,dark}.svg"""
import pathlib

from logo_lib import text

OUT = pathlib.Path(__file__).resolve().parents[1] / "charts"
C = {
    "light": dict(fg="#1F2937", sub="#5B6B7F", band="#F1F4F8", line="#CBD5E0", box="#FFFFFF", ring="#D9632E", pcie="#0B7F7B"),
    "dark": dict(fg="#E8EDF3", sub="#9FB0C3", band="#161D27", line="#33404F", box="#0D1117", ring="#F08A4B", pcie="#3FD0C4"),
}


def t(s, x, y, size, fill, weight="Regular", anchor="middle"):
    d, _ = text(s, x, y, size, weight, 0.0, anchor)
    return f'<path d="{d}" fill="{fill}"/>'


def box(x, y, w, h, c, stroke, sw=2.5, r=16):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'


def line(d, col, w):
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def draw(k):
    c = C[k]
    s = []
    for y, name in ((20, "Upper board, PCB-B"), (300, "Lower board, PCB-A")):
        s.append(box(20, y, 960, 230, c["band"], "none", 0, 24))
        s.append(t(name, 500, y + 41, 28, c["sub"], "Medium"))
    X, W, H = {0: 70, 1: 630}, 300, 140
    Y = {"B": 72, "A": 352}
    pos = {"M2": (X[0], Y["B"]), "M3": (X[1], Y["B"]), "M0": (X[0], Y["A"]), "M1": (X[1], Y["A"])}
    # AXLink ring
    r = c["ring"]
    s += [line(f"M{X[0] + W} {y + 70}H{X[1]}", r, 13) for y in Y.values()]
    s += [line(f"M{x + W / 2} {Y['B'] + H}V{Y['A']}", r, 13) for x in X.values()]
    s.append(t("AXLink ring", 500, 262, 30, r, "SemiBold"))
    s.append(t("32 GT/s, 4 lanes", 500, 293, 27, c["sub"]))
    for m, (x, y) in pos.items():
        s.append(box(x, y, W, H, c["box"], c["line"]))
        s.append(t(m, x + W / 2, y + 46, 36, c["fg"], "Bold"))
        s.append(t("A256S module", x + W / 2, y + 85, 30, c["fg"]))
        s.append(t("own M.2 SSD slot", x + W / 2, y + 121, 28, c["sub"]))
    # PCIe switch and outside world
    p = c["pcie"]
    s += [line(f"M{x} {Y['A'] + H}V575H{x2}V610", p, 7) for x, x2 in ((X[0] + 110, 420), (X[1] + 190, 580))]
    s.append(line("M500 700V752", p, 13))
    s.append(box(315, 606, 370, 98, c["box"], p, 3.5))
    s.append(t("PCIe 3.0 switch", 500, 649, 32, c["fg"], "SemiBold"))
    s.append(t("one lane per module", 500, 685, 28, c["sub"]))
    s.append(box(315, 752, 370, 66, c["box"], c["line"]))
    s.append(t("PC slot, PCIe 3.0 x4", 500, 795, 30, c["fg"], "Medium"))
    for x, a, b in ((20, "2x SFP+ 10G", "from M0 and M1"), (710, "USB-C", "service port")):
        s.append(box(x, 660, 270, 100, c["box"], c["line"]))
        s.append(t(a, x + 135, 703, 31, c["fg"], "SemiBold"))
        s.append(t(b, x + 135, 741, 28, c["sub"]))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 834" width="1000" height="834" role="img" aria-label="Block diagram of one TorusCore-A4 card">'
            f"<title>Block diagram of one TorusCore-A4 card</title>{''.join(s)}</svg>\n")


if __name__ == "__main__":
    for k in C:
        (OUT / f"blocks-{k}.svg").write_text(draw(k), encoding="utf-8")
