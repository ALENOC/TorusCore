#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draw the charts of docs/simulations from the calculation scripts and the CSV files in docs/simulations/data.

Every chart is written four times, for light and dark pages and for wide and narrow screens:
docs/assets/charts/<name>-{light,dark}.svg and docs/assets/charts/<name>-narrow-{light,dark}.svg
Needs numpy, Pillow and matplotlib.
"""
import csv
import pathlib
import re
import statistics
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from contourpy import contour_generator
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "calc"))
sys.dont_write_bytecode = True
import thermal_sim_a4 as sim  # noqa: E402
from thermal_a4 import N_FIN_DEFAULT  # noqa: E402

DATA = ROOT / "docs" / "simulations" / "data"
OUT = ROOT / "docs" / "assets" / "charts"
THEMES = {
    "light": dict(fg="#1F2937", sub="#5B6B7F", grid="#D8DEE6", a="#C8561F", b="#0B7F7B", c="#5661C9", mute="#9AA7B6", bad="#C62839", warn="#D99A00", good="#1E8E5A", on="#FFFFFF"),
    "dark": dict(fg="#E8EDF3", sub="#9FB0C3", grid="#2C3642", a="#F08A4B", b="#3FD0C4", c="#98A2FF", mute="#66758A", bad="#FF6B78", warn="#F2C14E", good="#4CCB8D", on="#10161E"),
}
# eye pictures: from a place where the signal passes rarely to one where it passes often, for lanes on one board and through the bridge
EYE = {"light": (("#DFF1F0", "#8CCBC8", "#2C9A96", "#0B6F6C", "#053F3D"), ("#FBE7DA", "#F2B78F", "#DE7A40", "#B34A17", "#6A2808")),
       "dark": (("#14302F", "#1D5552", "#2A8680", "#3FD0C4", "#B9F5EE"), ("#33201A", "#6B3820", "#B5602F", "#F08A4B", "#FFD9BE"))}
GROUPS = (("one board", "on one board", "b"), ("through the bridge", "through the bridge", "a"))
T: dict = {}
NARROW = False


def two(wide, narrow, **grid):
    """Two panels: side by side on wide screens, one above the other on phones."""
    if NARROW:
        return plt.subplots(2, 1, figsize=narrow, gridspec_kw=dict(hspace=0.34))
    return plt.subplots(1, 2, figsize=wide, gridspec_kw=grid)


def rows(name: str) -> list[dict]:
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def style(ax, xlabel="", ylabel="", grid="y"):
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid, color=T["grid"], lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def limit(ax, y, label, axis="y", pos=0.0, va="bottom"):
    if axis == "y":
        ax.axhline(y, color=T["bad"], lw=1.6, ls=(0, (5, 3)))
        ax.text(pos, y, label, color=T["bad"], transform=ax.get_yaxis_transform(), va=va, ha="left", fontsize=12.5)
    else:
        ax.axvline(y, color=T["bad"], lw=1.6, ls=(0, (5, 3)))


# ---------------------------------------------------------------- thermal
def operating_points():
    ops = [sim.solve_operating_point(sim.FAN_BY_ID[fan], d, t, p) for _, p, t, fan, d in sim.SCENES]
    fig, (a, b) = two((9, 4.9), (4.7, 8.6), wspace=0.08)
    y = np.arange(len(ops))[::-1]
    for ax, key, col, unit, top in ((a, "t_chip_c", T["a"], "Hottest chip (°C)", 95), (b, "spl_dba", T["b"], "Fan noise (dBA)", 75)):
        v = [o[key] for o in ops]
        ax.barh(y, v, height=0.62, color=col)
        for yy, x in zip(y, v):
            ax.text(x - top * 0.015, yy, f"{x:.0f}", va="center", ha="right", fontsize=13.5, color=T["on"])
        style(ax, unit, grid="x")
        ax.set_xlim(0, top)
    a.axvline(80, color=T["bad"], lw=1.6, ls=(0, (5, 3)))
    a.text(80.8, 5.52, "limit 80", color=T["bad"], fontsize=12.5, va="bottom", ha="center")
    names = [f"{n}{', hot kit' if fan == sim.HOT else ''}\n{p} W, {t} °C air" for n, p, t, fan, _ in sim.SCENES]
    a.set_yticks(y, names)
    b.set_yticks(y, names if NARROW else [""] * len(y))
    return fig


def fin_sweep():
    chosen = N_FIN_DEFAULT
    temp = {int(r["name"].split()[0]): (float(r["value"]), float(r["value2"])) for r in rows("heatsink_a4.csv") if r["kind"] == "design" and r["name"].endswith(" fins") and r["name"][0].isdigit()}
    temp[chosen] = next((float(r["value"]), float(r["value2"])) for r in rows("heatsink_a4.csv") if r["kind"] == "design" and r["name"] == "chosen")
    drop = {}
    for line in (DATA / "thermal_a4.txt").read_text(encoding="utf-8").splitlines():
        c = [k.strip() for k in line.split("|")]
        if len(c) == 8 and c[0].isdigit() and int(c[0]) in temp:
            drop[int(c[0])] = float(c[7])
    n = sorted(temp)
    fig, (a, b) = two((9, 4.2), (4.9, 7.4), wspace=0.28)
    for k, col, name in ((1, T["a"], "hot kit, 45 °C air"), (0, T["c"], "quiet kit, 35 °C air")):
        v = [temp[x][k] for x in n]
        a.plot(n, v, color=col, lw=2.6, marker="o", ms=6)
        a.plot([chosen], [temp[chosen][k]], marker="o", ms=13, mfc="none", mec=T["fg"], mew=2)
        a.text(60, v[-1] + (1.25 if k else 0.35), name, color=col, fontsize=13, ha="right", va="bottom")
        a.annotate(f"{temp[chosen][k]:.1f}", (chosen, temp[chosen][k]), xytext=(0, -12), textcoords="offset points", ha="center", va="top", fontsize=13)
    a.axhline(80, color=T["bad"], lw=1.6, ls=(0, (5, 3)))
    a.text(44, 79.9, "limit 80", color=T["bad"], fontsize=12.5, va="top", ha="left")
    a.set_ylim(74.0, 83.0)
    v = [drop[x] for x in n]
    b.plot(n, v, color=T["b"], lw=2.6, marker="o", ms=6)
    b.plot([chosen], [drop[chosen]], marker="o", ms=13, mfc="none", mec=T["fg"], mew=2)
    b.annotate(f"{chosen} fins: {drop[chosen]:.1f}", (chosen, drop[chosen]), xytext=(12, -14), textcoords="offset points", ha="left", va="top", fontsize=13)
    b.margins(y=0.14)
    for ax, lab in ((a, "Hottest chip at 215 W (°C)"), (b, "Pressure loss of the fins (mmH₂O)")):
        style(ax, "Number of fins", lab)
        ax.set_xticks(n[::2])
    return fig


def fan_curves():
    fig, ax = plt.subplots(figsize=(5.0, 4.8) if NARROW else (9, 5.4))
    q = np.linspace(0.01, 66, 330)
    show = [(sim.QUIET, T["a"], "2x San Ace 40 (quiet kit)", 3.2), (sim.HOT, T["bad"], "2x Mechatronics MR4028 (hot kit)", 3.2), ("sanace_b97_s01", T["b"], "1x San Ace B97 blower", 2.0),
            ("sanace_38_9ga_x2", T["c"], "2x San Ace 38", 2.0), ("arctic_s4028_15k_x2", T["mute"], "2x Arctic S4028-15K", 2.0),
            ("arctic_s4028_6k_x2", T["sub"], "2x Arctic S4028-6K", 1.5), ("noctua_4020_x2", T["warn"], "2x Noctua NF-A4x20", 1.5)]
    for fid, col, lab, lw in show:
        f = sim.FAN_BY_ID[fid]
        p = np.array([sim.fan_dp_mmh2o(f, x, 1.0) if x <= f["q_max_cfm"] else np.nan for x in q])
        ax.plot(q, p, color=col, lw=lw, label=lab, ls="-" if lw > 1.5 else (0, (2, 1.5)))
        op = sim.solve_operating_point(f, 1.0, 45.0, 215.0)
        ax.plot(op["q_tot_cfm"], op["dp_mmh2o"], "o", ms=9 if lw > 2 else 6, color=col, mec=T["fg"], mew=1.2, zorder=5)
    x = np.linspace(1.5, 28.5, 60)
    card = [sim.hs_eval(v * sim.BYPASS_CORE_FRAC, 45.0, 215.0)["dp_mmh2o"] + sim.duct_loss_mmh2o(v) for v in x]
    ax.plot(x, card, color=T["fg"], lw=2.4, ls=(0, (6, 3)))
    ax.text(28.9, card[-1] + 1, "card", color=T["fg"], fontsize=13, ha="left")
    style(ax, "Total airflow (CFM)", "Static pressure (mmH₂O)", grid="both")
    ax.set_xlim(0, 66)
    ax.set_ylim(0, 97)
    if NARROW:
        ax.legend(frameon=False, fontsize=12.5, loc="upper left", bbox_to_anchor=(-0.1, -0.17), handlelength=1.6)
    else:
        ax.legend(frameon=False, fontsize=12.5, loc="upper center", bbox_to_anchor=(0.5, -0.14), handlelength=1.6, ncol=3, columnspacing=1.4)
    return fig


def axial():
    """Plate, chips and air along the card: the heatsink with pipes against one with solid copper plates."""
    table = rows("heatsink_a4.csv")
    line = lambda kind, name: np.array([[float(r["x_mm"]), float(r["value"]), float(r["value2"] or "nan")] for r in table if (r["kind"], r["name"]) == (kind, name)])
    pipes, solid = line("along", "heat pipes"), line("along", "solid copper")
    fig, ax = plt.subplots(figsize=(5.0, 4.8) if NARROW else (9, 4.8))
    ax.axvspan(59, 235, color=T["grid"], alpha=0.35, lw=0)
    air = np.vstack([[0, 0, pipes[0, 2]], pipes, [312, 0, 35.0]])
    ax.plot(air[:, 0], air[:, 2], color=T["b"], lw=2.8)
    for v, chips, ls, lw, mark in ((pipes, line("chip", "heat pipes"), "-", 3.0, "o"), (solid, line("chip", "solid copper"), (0, (5, 3)), 2.2, "D")):
        ax.plot(v[:, 0], v[:, 1], color=T["a"], lw=lw, ls=ls)
        ax.plot(chips[:, 0], chips[:, 1], ls="none", marker=mark, ms=9, color=T["c"], mec=T["fg"], mew=1.0, zorder=5)
        for px, py in chips[:, :2]:
            ax.text(px + 5, py, f"{py:.1f}", color=T["fg"], fontsize=12.5, ha="left", va="bottom" if py > 80 or 71 < py < 73 else "top" if py < 71 else "center")
    limit(ax, 80, "limit of the chips 80 °C" if not NARROW else "limit 80 °C", pos=0.01)
    both = [Line2D([], [], color=T["a"], lw=lw, ls=ls, marker=mark, ms=9, mfc=T["c"], mec=T["fg"], label=name) for name, ls, lw, mark in
            (("heat pipes: plate and chips", "-", 3.0, "o"), ("solid copper: plate and chips", (0, (5, 3)), 2.2, "D"))]
    ax.legend(handles=[*both, Line2D([], [], color=T["b"], lw=2.8, label="air")], frameon=False, fontsize=12.5, handlelength=2.6,
              loc="upper left" if NARROW else "lower left", bbox_to_anchor=(-0.1, -0.17) if NARROW else (0.0, 0.07))
    for px, name, side in ((147, "heatsink", "center"), (306, "fans", "right"), (6, "bracket", "left")):
        ax.text(px, 30.8, name, color=T["sub"], ha=side, fontsize=12.5)
    style(ax, "Position along the card (mm)" if NARROW else "Position along the card (mm), air flows from right to left", "Temperature (°C)")
    ax.set_xlim(0, 312)
    ax.set_ylim(29.5, 84.5)
    return fig


def transient():
    fig, axs = plt.subplots(3, 1, figsize=(5.0, 7.6) if NARROW else (9, 7.6), sharex=True, gridspec_kw=dict(hspace=0.16, height_ratios=(1, 1.7, 1.5)))
    for (air, fan, lowest), col in zip(reversed(sim.RUNS), (T["a"], T["c"], T["b"])):
        s = sim.changing_load(sim.FAN_BY_ID[fan], air, lowest)
        axs[1].plot(s["t"], s["chip"], color=col, lw=2.4, label=f"{air:.0f} °C{' air' if not NARROW else ''}, {sim.KIT[fan]}{' kit' if not NARROW else ''}")
        axs[2].plot(s["t"], s["noise"], color=col, lw=2.4)
    axs[0].fill_between(s["t"], s["load"], color=T["mute"], alpha=0.45, lw=0, step="post")
    limit(axs[1], 80, "limit 80 °C", pos=0.01)
    axs[1].set_ylim(20, 88)
    axs[1].legend(frameon=False, ncol=3, loc="lower right", fontsize=11.5 if NARROW else 12.5, handlelength=0.9 if NARROW else 1.4, columnspacing=1.0, borderaxespad=0.2)
    for ax, lab in zip(axs, ("Load (W)", "Chips (°C)", "Noise (dBA)")):
        style(ax, "", lab)
    axs[2].set_xlabel("Time (s)")
    axs[2].set_xlim(0, 900)
    axs[2].set_xticks(range(0, 901, 300 if NARROW else 100))
    fig.align_ylabels(axs)
    return fig


# ---------------------------------------------------------------- electrical
def channel_loss():
    d = rows("channels_cross_board.csv")
    fig, axs = two((9, 5.4), (4.9, 9.4), wspace=0.24, width_ratios=(2.6, 1))
    for ax, rate, lim, kinds in ((axs[0], "32", 28, (("none", None, "on one\nboard"), ("Bridge-A4", None, "one card,\nbridge"), ("Bridge-A8", "Ring", "two-card ring\n(proposal)"))),
                                 (axs[1], "8", 22, (("Bridge-A4", None, "one card,\nbridge"),))):
        for i, (k, group, _) in enumerate(kinds):
            for tier, col, off in (("N", T["b"], -0.18), ("W", T["a"], 0.18)):
                v = np.array([-float(r["SDD21_dB"]) for r in d if r["rate_GT_s"] == rate and r["bridge"] == k and r["tier"] == tier and group in (None, r["group"])])
                ax.plot(i + off + np.linspace(-0.11, 0.11, len(v)), np.sort(v), "o", ms=5.5, color=col, alpha=0.9, mew=0)
                ax.text(i + off, v.max() + 0.35, f"{v.max():.1f}", ha="center", fontsize=11.5, color=T["fg"])
        ax.axhline(lim, color=T["bad"], lw=1.6, ls=(0, (5, 3)))
        ax.text(-0.47, lim + 0.2, f"limit {lim} dB", color=T["bad"], fontsize=12.5, va="bottom")
        ax.set_xticks(range(len(kinds)), [n for _, _, n in kinds])
        ax.set_xlim(-0.5, len(kinds) - 0.5)
        ax.set_ylim(*((19, 35.5) if rate == "32" else (8, 24.5)))
        ax.set_title(f"{rate} GT/s", fontsize=14, color=T["fg"], loc="left", pad=10)
        style(ax, "", "Channel loss (dB)" if rate == "32" or NARROW else "")
    h = [plt.Line2D([], [], marker="o", ls="", ms=7, color=c) for c in (T["b"], T["a"])]
    fig.legend(h, ["nominal material", "worst-case material"], frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 0.0 if NARROW else -0.06), fontsize=13)
    return fig


def thin(points, size, tolerance=0.12):
    """Leave out the points of a line that are closer than tolerance (in points of the drawing) to a straight one."""
    p, keep, todo = np.asarray(points) * size, {0, len(points) - 1}, [(0, len(points) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        q, r = p[i + 1:j] - p[i], p[j] - p[i]
        n = np.hypot(*r)
        d = abs(q[:, 0] * r[1] - q[:, 1] * r[0]) / n if n > 1e-9 else np.hypot(*q.T)
        if d.max() > tolerance:
            k = i + 1 + int(d.argmax())
            keep.add(k)
            todo += [(i, k), (k, j)]
    return np.asarray(points)[sorted(keep)]


def ramp(group, n):
    """n colours for the eye pictures of one group of lanes."""
    return LinearSegmentedColormap.from_list("eye", EYE["light" if T["on"] == "#FFFFFF" else "dark"][group])(np.linspace(0, 1, n))


def one_eye(ax, name, levels, colors, axis_mV, line=1.8):
    """Eye diagram of one lane: how often the signal passes through every point, and where it passes once in 10^12."""
    z = np.load(DATA / "eye_pcie5_diagrams.npz")
    k = list(z["lane"]).index(name)
    x, y, d, low = z["phase_UI"], z["voltage_mV"], z["density_tenth_log10"][k].T / 10.0, z["one_in_1e12_mV"][k]
    use = abs(y) <= axis_mV + 3
    lines, box = contour_generator(x, y[use], d[use]), ax.get_window_extent()
    size = np.array([1.0, 0.5 / axis_mV]) * (box.width, box.height) * 72 / ax.figure.dpi
    for v, c in zip(levels, colors):                                # every level covers the one before: no white lines between them
        points, codes = [], []
        for ring, offsets in zip(*lines.filled(v, 1)):
            for i, j in zip(offsets, offsets[1:]):
                p = thin(ring[i:j], size)
                if len(p) > 3:
                    points.append(p)
                    codes += [1] + [2] * (len(p) - 2) + [79]
        if points:
            ax.add_patch(PathPatch(MplPath(np.vstack(points), codes), fc=c, lw=0))
    ins = low > 0
    for sign in (1, -1):
        ax.plot(x[ins], sign * low[ins], color=T["fg"], lw=line, solid_capstyle="round")
    ax.plot([-0.15, 0, 0.15, 0, -0.15], [0, 7.5, 0, -7.5, 0], color=T["bad"], lw=line, solid_joinstyle="miter")
    ax.set_xlim(-0.5, 0.5)
    ax.set_ylim(-axis_mV, axis_mV)


def eye_rows(extra="0", neighbours="yes", materials="chosen"):
    return [r for r in rows("eye_pcie5.csv") if r["materials"] == materials and r["extra_loss_dB"] == extra and r["neighbours"] == neighbours]


def eye_diagram():
    d, levels = eye_rows(), (-12, -10, -8, -6, -4.5, -3, -2, -1.3, -0.8, -0.4)
    fig, axs = two((9, 5.0), (4.9, 11.4), wspace=0.2)
    if NARROW:
        axs[0].get_gridspec().update(hspace=0.56)
    for g, ax in enumerate(axs):
        r = min((r for r in d if r["lanes"] == GROUPS[g][0]), key=lambda r: min(float(r["eye_mV"]) / 15, float(r["eye_UI"]) / 0.3))
        one_eye(ax, r["lane"], levels, ramp(g, len(levels)), 90)
        ax.set_title(f"{r['lane']}, weakest lane {GROUPS[g][1]}", fontsize=13.5, color=T["fg"], loc="left", pad=26)
        ax.text(0, 1.022, f"{float(r['eye_mV']):.0f} mV high, {float(r['eye_UI']):.2f} UI wide", transform=ax.transAxes, fontsize=12.5, color=T["sub"])
        style(ax, "Time (UI, 1 UI is one bit)", "Voltage (mV)" if NARROW or not g else "", grid="both")
        ax.set_xticks([-0.5, -0.25, 0, 0.25, 0.5], ["-0.5", "-0.25", "0", "0.25", "0.5"])
        ax.set_yticks([-80, -40, 0, 40, 80])
        bar = ax.inset_axes((0.3, -0.245, 0.4, 0.03))
        for i, c in enumerate(ramp(g, len(levels))):
            bar.add_patch(plt.Rectangle((i, 0), 1.02, 1, color=c, lw=0))
        bar.set(xlim=(0, len(levels)), ylim=(0, 1))
        bar.axis("off")
        bar.text(-0.3, 0.4, "rare", ha="right", va="center", fontsize=12.5, color=T["sub"])
        bar.text(len(levels) + 0.3, 0.4, "frequent", ha="left", va="center", fontsize=12.5, color=T["sub"])
    h = [plt.Line2D([], [], color=T["fg"], lw=2), plt.Line2D([], [], marker="D", ls="", ms=9, mfc="none", mec=T["bad"], mew=1.8)]
    fig.legend(h, ["crossed once in 10¹² bits", "test eye of PCIe 5.0, 15 mV and 0.3 UI"], frameon=False, ncol=1 if NARROW else 2, loc="upper left",
               bbox_to_anchor=(0.08, 0.035) if NARROW else (0.11, -0.075), fontsize=12.5)
    return fig


def eye_lanes():
    d, n, levels = eye_rows(), 4 if NARROW else 8, (-12, -8, -4, -1.6, -0.7)
    fig, axs = plt.subplots(len(d) // n, n, figsize=(5.0, 11.4) if NARROW else (9, 5.8), gridspec_kw=dict(hspace=0.56, wspace=0.12))
    for ax, r in zip(axs.flat, d):
        g = [k for k, _, _ in GROUPS].index(r["lanes"])
        one_eye(ax, r["lane"], levels, ramp(g, len(levels)), 90, 1.0)
        ax.set(xticks=[], yticks=[])
        for v in ax.spines.values():
            v.set_color(T["grid"])
        ax.set_title(r["lane"], fontsize=11, color=T["fg"], pad=3)
        ax.set_xlabel(f"{float(r['eye_mV']):.0f} mV, {float(r['eye_UI']):.2f}", fontsize=10.5, color=T["sub"], labelpad=3)
    h = [plt.Rectangle((0, 0), 1, 1, color=T[c]) for _, _, c in GROUPS]
    fig.legend(h, [n for _, n, _ in GROUPS], frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(0.11, 0.085 if NARROW else 0.06), fontsize=12.5, handlelength=1.1)
    return fig


def eye_margin():
    """Every lane, and how the smallest eye shrinks when more loss is added."""
    extra, off = ("0", "2", "4", "6", "8"), (-0.17, 0.17)
    fig, axs = two((9, 4.6), (4.9, 9.0), wspace=0.24)
    for ax, key, lim, top, label in ((axs[0], "eye_mV", 15, 105, "Eye height (mV)"), (axs[1], "eye_UI", 0.3, 0.75, "Eye width (UI)")):
        for (g, _, col), o in zip(GROUPS, off):
            v = [sorted(float(r[key]) for r in eye_rows(e) if r["lanes"] == g) for e in extra]
            for e, w in zip(extra, v):
                ax.plot(int(e) + o + np.linspace(-0.1, 0.1, len(w)), w, "o", ms=3.4, color=T[col], alpha=0.45, mew=0)
            ax.plot([int(e) + o for e in extra], [w[0] for w in v], "-o", lw=2.2, ms=6.5, color=T[col])
            ax.annotate(f"{v[-1][0]:.0f} mV" if key == "eye_mV" else f"{v[-1][0]:.2f} UI", (int(extra[-1]) + o, v[-1][0]), xytext=(9 if col == "a" else 17, 0),
                        textcoords="offset points", ha="left", va="center", fontsize=12, color=T["fg"])
        limit(ax, lim, "PCIe 5.0 test eye, 15 mV" if key == "eye_mV" else "PCIe 5.0 test eye, 0.3 UI", pos=0.02, va="top")
        ax.set(ylim=(0, top), xlim=(-0.6, 10.1), xticks=[int(e) for e in extra])
        style(ax, "Extra loss that is not in the model (dB)", label)
    h = [plt.Line2D([], [], marker="o", lw=2.2, ms=7, color=T[c]) for _, _, c in GROUPS]
    axs[0].legend(h, [n for _, n, _ in GROUPS], frameon=False, fontsize=12.5, loc="upper right", bbox_to_anchor=(1.03, 1.05))
    return fig


def channel_screen():
    d = rows("channel_screen.csv")
    cls = [("NC_AXLINK_32G", "AXLink 32 GT/s"), ("NC_PCIE", "PCIe Gen 3"), ("NC_SFP", "SFP+ 10G"), ("NC_CLK", "Clocks"), ("NC_USB2", "USB 2.0")]
    fig, ax = plt.subplots(figsize=(4.2, 4.2) if NARROW else (9, 4.4))
    for i, (k, lab) in enumerate(cls):
        x = 0
        for s, col, tc in (("green", T["good"], T["on"]), ("yellow", T["warn"], "#1F2937"), ("red", T["c"], T["on"])):
            n = sum(r["status"] == s and r["net_class"].startswith(k) for r in d)
            if n:
                ax.barh(i, n, left=x, color=col, height=0.62, edgecolor="none")
                if n > (6 if NARROW else 3):
                    ax.text(x + n / 2, i, str(n), ha="center", va="center", fontsize=12.5, color=tc)
            x += n
    ax.set_yticks(range(len(cls)), [c[1] for c in cls])
    ax.invert_yaxis()
    style(ax, "Pieces of copper on both boards", grid="x")
    h = [plt.Rectangle((0, 0), 1, 1, color=T[k]) for k in ("good", "warn", "c")]
    ax.legend(h, ["all criteria met", "one or more outside target", "eye under 40% before the equaliser"], frameon=False, fontsize=12.5,
              **(dict(loc="upper left", bbox_to_anchor=(-0.45, -0.19)) if NARROW else dict(loc="lower right")))
    return fig


def impedance():
    d = rows("channel_screen.csv")
    cls = [("NC_AXLINK_32G", "AXLink", 85, 0.10), ("NC_PCIE", "PCIe", 85, 0.10), ("NC_CLK", "Clocks", 85, 0.10), ("NC_USB2", "USB", 90, 0.10), ("NC_SFP", "SFP+", 100, 0.10)]
    fig, ax = plt.subplots(figsize=(5.0, 5.4) if NARROW else (9, 5.0))
    rng = np.random.default_rng(4)
    for i, (k, lab, z0, tol) in enumerate(cls):
        ax.fill_between([i - 0.36, i + 0.36], z0 * (1 - tol), z0 * (1 + tol), color=T["good"], alpha=0.2, lw=0)
        ax.plot([i - 0.36, i + 0.36], [z0, z0], color=T["good"], lw=1.6)
        for b, col, off in (("PCB-A", T["a"], -0.15), ("PCB-B", T["b"], 0.15)):
            z = [float(r["z_mean_ohm"]) for r in d if r["net_class"].startswith(k) and r["board"] == b and r["z_mean_ohm"]]
            if not z:
                continue
            ax.plot(i + off + rng.uniform(-0.09, 0.09, len(z)), z, "o", ms=5.5, color=col, alpha=0.8, mew=0)
            m = statistics.median(z)
            ax.plot([i + off - 0.13, i + off + 0.13], [m, m], color=T["fg"], lw=2.4)
    ax.set_xticks(range(len(cls)), [c[1] for c in cls])
    style(ax, "", "Differential impedance (Ω)")
    ax.set_ylim(68, 120)
    h = [plt.Line2D([], [], marker="o", ls="", ms=7, color=T["a"]), plt.Line2D([], [], marker="o", ls="", ms=7, color=T["b"]),
         plt.Line2D([], [], color=T["fg"], lw=2.4), plt.Rectangle((0, 0), 1, 1, color=T["good"], alpha=0.3)]
    ax.legend(h, ["PCB-A", "PCB-B", "median", "target ±10%"], frameon=False, ncol=2 if NARROW else 4, loc="upper left", fontsize=12.5, handlelength=1.3, columnspacing=1.4)
    return fig


def dc_drop():
    d = [r for r in rows("dc_drop.csv") if r["drop_percent"]]
    d = sorted(d, key=lambda r: -float(r["drop_percent"]))[:10][::-1]
    fig, ax = plt.subplots(figsize=(4.0, 5.2) if NARROW else (9, 5.2))
    for i, r in enumerate(d):
        v = float(r["drop_percent"])
        ax.barh(i, v, height=0.62, color=T["a"] if r["board"] == "PCB-A" else T["b"])
        ax.text(v + 0.05, i, f"{v:.2f}%" + ("" if NARROW else f"  ({float(r['max_drop_mv']):.0f} mV at {float(r['load_a']):.1f} A)"), va="center", fontsize=12.5)
    ax.set_yticks(range(len(d)), [f"{r['rail']}  {r['board'][-1]}" for r in d])
    ax.axvline(5, color=T["bad"], lw=1.6, ls=(0, (5, 3)))
    ax.text(4.95, 0.0, "project limit 5%", color=T["bad"], ha="right", va="center", fontsize=13)
    ax.set_xlim(0, 5.3)
    style(ax, "Voltage drop (% of the rail)" if NARROW else "Voltage drop from source to load (% of the rail)", grid="x")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=T[c]) for c in "ab"], ["PCB-A", "PCB-B"], frameon=False, fontsize=12.5, loc="center right", bbox_to_anchor=(0.93, 0.42))
    return fig


CHARTS = [operating_points, fin_sweep, fan_curves, axial, transient, channel_loss, eye_diagram, eye_lanes, eye_margin, channel_screen, impedance, dc_drop]


def main() -> None:
    global NARROW
    OUT.mkdir(parents=True, exist_ok=True)
    want = sys.argv[1:]
    for theme, colors in THEMES.items():
        T.clear()
        T.update(colors)
        plt.rcParams.update({"font.family": "Inter", "font.size": 13, "text.color": T["fg"], "axes.labelcolor": T["sub"], "axes.edgecolor": T["mute"],
                             "xtick.color": T["fg"], "ytick.color": T["fg"], "axes.facecolor": "none", "figure.facecolor": "none", "savefig.facecolor": "none",
                             "svg.fonttype": "path", "svg.hashsalt": "toruscore", "axes.linewidth": 0.9})
        for f in CHARTS:
            name = f.__name__.replace("_", "-")
            if want and name not in want:
                continue
            for NARROW in (False, True):
                fig, file = f(), OUT / f"{name}{'-narrow' if NARROW else ''}-{theme}.svg"
                fig.savefig(file, bbox_inches="tight", pad_inches=0.08, metadata={"Date": None, "Creator": None})
                plt.close(fig)
                if name.startswith("eye"):                          # two decimals are enough, the files are much smaller
                    short = re.sub(r' d="[^"]*"', lambda m: re.sub(r"-?\d+\.\d{3,}", lambda v: f"{float(v[0]):.2f}".rstrip("0").rstrip("."), m[0]), file.read_text(encoding="utf-8"))
                    file.write_text(short, encoding="utf-8")


if __name__ == "__main__":
    main()
