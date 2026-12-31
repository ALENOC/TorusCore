#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draw the charts of docs/simulations from the calculation scripts and the CSV files in docs/simulations/data.

Every chart is written four times, for light and dark pages and for wide and narrow screens:
docs/assets/charts/<name>-{light,dark}.svg and docs/assets/charts/<name>-narrow-{light,dark}.svg
Needs numpy, Pillow and matplotlib.
"""
import csv
import pathlib
import statistics
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "calc"))
sys.dont_write_bytecode = True
import thermal_sim_a4 as sim  # noqa: E402

DATA = ROOT / "docs" / "simulations" / "data"
OUT = ROOT / "docs" / "assets" / "charts"
THEMES = {
    "light": dict(fg="#1F2937", sub="#5B6B7F", grid="#D8DEE6", a="#C8561F", b="#0B7F7B", c="#5661C9", mute="#9AA7B6", bad="#C62839", warn="#D99A00", good="#1E8E5A", on="#FFFFFF"),
    "dark": dict(fg="#E8EDF3", sub="#9FB0C3", grid="#2C3642", a="#F08A4B", b="#3FD0C4", c="#98A2FF", mute="#66758A", bad="#FF6B78", warn="#F2C14E", good="#4CCB8D", on="#10161E"),
}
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
SCENES = [("Idle", 45, 25, 0.26), ("LLM decode", 120, 30, 0.41), ("Full load", 200, 30, 0.60),
          ("Sustained peak", 215, 35, 0.72), ("Hot room", 215, 45, 1.00), ("Emergency", 233, 42, 1.00)]


def operating_points():
    fan = sim.FAN_BY_ID["sanace_40_9ga_x2"]
    ops = [sim.solve_operating_point(fan, d, t, p) for _, p, t, d in SCENES]
    fig, (a, b) = two((9, 4.9), (4.7, 8.6), wspace=0.08)
    y = np.arange(len(SCENES))[::-1]
    for ax, key, col, unit, top in ((a, "t_ttp_c", T["a"], "Module temperature (°C)", 95), (b, "spl_dba", T["b"], "Fan noise (dBA)", 70)):
        v = [o[key] for o in ops]
        ax.barh(y, v, height=0.62, color=col)
        for yy, x in zip(y, v):
            ax.text(x - top * 0.015, yy, f"{x:.0f}", va="center", ha="right", fontsize=13.5, color=T["on"])
        style(ax, unit, grid="x")
        ax.set_xlim(0, top)
    a.axvline(80, color=T["bad"], lw=1.6, ls=(0, (5, 3)))
    a.text(80.8, 5.52, "limit 80", color=T["bad"], fontsize=12.5, va="bottom", ha="center")
    names = [f"{n}\n{p} W, {t} °C air" for n, p, t, _ in SCENES]
    a.set_yticks(y, names)
    b.set_yticks(y, names if NARROW else [""] * len(y))
    return fig


def fin_sweep():
    import thermal_a4 as th  # noqa: F401  (same model, printed table)
    n = [38, 40, 42, 44, 46, 48]
    log = (DATA / "thermal_a4.txt").read_text(encoding="utf-8")
    tab = {}
    for line in log.splitlines():
        c = [k.strip() for k in line.split("|")]
        if len(c) == 10 and c[0].isdigit():
            tab[int(c[0])] = c
    r = [float(tab[k][6]) for k in n]
    dp = [float(tab[k][7]) for k in n]
    fig, (a, b) = two((9, 4.0), (4.9, 7.2), wspace=0.28)
    for ax, v, col, lab, f in ((a, r, T["a"], "Thermal resistance (°C/W)", "{:.3f}"), (b, dp, T["b"], "Pressure drop (mmH₂O)", "{:.1f}")):
        ax.plot(n, v, color=col, lw=2.6, marker="o", ms=6)
        ax.plot([44], [v[3]], marker="o", ms=13, mfc="none", mec=T["fg"], mew=2)
        ax.annotate(f"44 fins: {f.format(v[3])}", (44, v[3]), xytext=(12, 12 if ax is a else -26), textcoords="offset points", ha="left", fontsize=13)
        style(ax, "Number of fins", lab)
        ax.set_xticks(n)
        ax.margins(y=0.18)
    return fig


def fan_curves():
    fig, ax = plt.subplots(figsize=(5.0, 4.6) if NARROW else (9, 5.2))
    q = np.linspace(0.01, 48, 240)
    show = [("sanace_40_9ga_x2", T["a"], "2x San Ace 40 (chosen)", 3.2), ("sanace_b97_s01", T["b"], "1x San Ace B97 blower", 2.2),
            ("sanace_38_9ga_x2", T["c"], "2x San Ace 38 (A8 proposal)", 2.2), ("arctic_s4028_15k_x2", T["mute"], "2x Arctic S4028-15K", 2.0),
            ("arctic_s4028_6k_x2", T["sub"], "2x Arctic S4028-6K", 1.5), ("noctua_4020_x2", T["warn"], "2x Noctua NF-A4x20", 1.5)]
    for fid, col, lab, lw in show:
        f = sim.FAN_BY_ID[fid]
        p = np.array([sim.fan_dp_mmh2o(f, x, 1.0) if x <= f["q_max_cfm"] else np.nan for x in q])
        ax.plot(q, p, color=col, lw=lw, label=lab, ls="-" if lw > 1.5 else (0, (2, 1.5)))
        op = sim.solve_operating_point(f, 1.0, 45.0, 215.0)
        ax.plot(op["q_tot_cfm"], op["dp_mmh2o"], "o", ms=9 if lw > 2 else 6, color=col, mec=T["fg"], mew=1.2, zorder=5)
    card = []
    for x in np.linspace(1.5, 27, 60):
        card.append((x, sim.hs_eval(x * sim.BYPASS_CORE_FRAC, 45.0, 215.0)["dp_mmh2o"] + sim.duct_loss_mmh2o(x)))
    c = np.array(card)
    ax.plot(c[:, 0], c[:, 1], color=T["fg"], lw=2.4, ls=(0, (6, 3)))
    ax.text(26.2, c[-1, 1], "card", color=T["fg"], fontsize=13, ha="right")
    style(ax, "Total airflow (CFM)", "Static pressure (mmH₂O)", grid="both")
    ax.set_xlim(0, 48)
    ax.set_ylim(0, 78)
    if NARROW:
        ax.legend(frameon=False, fontsize=12.5, loc="upper left", bbox_to_anchor=(-0.1, -0.17), handlelength=1.6)
    else:
        ax.legend(frameon=False, fontsize=12.5, loc="upper right", bbox_to_anchor=(1.0, 1.02), handlelength=1.6)
    return fig


def axial():
    vc = sim.solve_1d_axial(25.0, 45.0, 215.0, k_eff_vc=9000.0)
    cu = sim.solve_1d_axial(25.0, 45.0, 215.0, k_eff_vc=385.0)
    fig, ax = plt.subplots(figsize=(5.0, 4.8) if NARROW else (9, 4.8))
    x = np.asarray(vc["x_mid_mm"])
    order = np.argsort(x)
    core = (x > 59) & (x < 235)
    ax.axvspan(59, 235, color=T["grid"], alpha=0.35, lw=0)
    ax.plot(x[order], np.asarray(vc["t_air_c"])[order], color=T["b"], lw=2.8)
    for res, ls, lw in ((vc, "-", 3.0), (cu, (0, (5, 3)), 2.2)):
        v = np.where(core, np.asarray(res["t_vc_c"], float), np.nan)
        ax.plot(x[order], v[order], color=T["a"], lw=lw, ls=ls)
    ax.text(228 if NARROW else 196, 72.4 if NARROW else 71.4, "vapor chamber", color=T["a"], ha="right" if NARROW else "center", fontsize=13)
    ax.text(222, 60.4, "solid copper", color=T["a"], ha="right", fontsize=13, va="top")
    ax.text(150, 52.5, "air", color=T["b"], ha="left", fontsize=13)
    ax.text(147, 40.6, "heatsink", color=T["sub"], ha="center", fontsize=12.5)
    ax.text(306, 40.6, "fans", color=T["sub"], ha="right", fontsize=12.5)
    ax.text(6, 40.6, "bracket", color=T["sub"], ha="left", fontsize=12.5)
    style(ax, "Position along the card (mm)" if NARROW else "Position along the card (mm), air flows from right to left", "Temperature (°C)")
    ax.set_xlim(0, 312)
    ax.set_ylim(39.5, 80)
    return fig


def transient():
    fan = sim.FAN_BY_ID["sanace_40_9ga_x2"]
    fig, axs = plt.subplots(3, 1, figsize=(5.0, 7.6) if NARROW else (9, 7.6), sharex=True, gridspec_kw=dict(hspace=0.16, height_ratios=(1, 1.7, 1.5)))
    for amb, col in ((45.0, T["a"]), (35.0, T["c"]), (30.0, T["b"])):
        s = sim.simulate_transient_900s(fan, t_amb_c=amb)
        axs[1].plot(s["t"], s["t_die"], color=col, lw=2.4, label=f"{amb:.0f} °C air")
        axs[2].plot(s["t"], s["spl"], color=col, lw=2.4)
    axs[0].fill_between(s["t"], s["p_load"], color=T["mute"], alpha=0.45, lw=0, step="post")
    limit(axs[1], 80, "limit 80 °C", pos=0.01)
    axs[1].set_ylim(20, 88)
    axs[1].legend(frameon=False, ncol=3, loc="lower right", fontsize=11.5 if NARROW else 12.5, handlelength=0.9 if NARROW else 1.4, columnspacing=1.0, borderaxespad=0.2)
    for ax, lab in zip(axs, ("Load (W)", "Module (°C)", "Noise (dBA)")):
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


def lane_eye():
    d = [r for r in rows("lane_eye.csv") if r["rate_GT_s"] == "32"]
    kinds = [("one board", "on one\nboard", T["b"]), ("through the bridge", "through\nthe bridge", T["a"])]
    fig, (ax, bx) = two((9, 4.8), (4.9, 9.4), wspace=0.3, width_ratios=(1, 1.35))
    for i, (k, _, col) in enumerate(kinds):
        v = np.sort([float(r["eye_mV"]) for r in d if r["lanes"] == k and r["extra_loss_dB"] == "0"])
        ax.plot(i + np.linspace(-0.2, 0.2, len(v)), v, "o", ms=6, color=col, alpha=0.9, mew=0)
        ax.text(i - 0.2, v.min() - 1.4, f"{v.min():.1f}", ha="center", va="top", fontsize=12, color=T["fg"])
        extra = sorted({int(r["extra_loss_dB"]) for r in d})
        low = [min(float(r["eye_mV"]) for r in d if r["lanes"] == k and int(r["extra_loss_dB"]) == e) for e in extra]
        bad = [sum(int(r["errors"]) for r in d if r["lanes"] == k and int(r["extra_loss_dB"]) == e) for e in extra]
        bx.plot(extra, low, "-", lw=2.2, color=col)
        bx.plot([e for e, b in zip(extra, bad) if not b], [y for y, b in zip(low, bad) if not b], "o", ms=7, color=col)
        bx.plot([e for e, b in zip(extra, bad) if b], [y for y, b in zip(low, bad) if b], "X", ms=9.5, color=T["bad"], mew=0)
    ax.set_xticks(range(len(kinds)), [n for _, n, _ in kinds])
    ax.set_xlim(-0.5, 1.5)
    for x in (ax, bx):
        x.set_ylim(-1.5, 55)
    bx.set_xticks(extra)
    limit(ax, 15, "PCIe 5.0 test eye, 15 mV", pos=0.02, va="top")
    ax.set_title("Every lane", fontsize=14, color=T["fg"], loc="left", pad=10)
    style(ax, "", "Eye height (mV)")
    limit(bx, 15, "", pos=0.02)
    bx.set_title("Worst lane with more loss", fontsize=14, color=T["fg"], loc="left", pad=10)
    style(bx, "Extra loss that is not in the model (dB)", "Eye height (mV)" if NARROW else "")
    h = [plt.Line2D([], [], marker="o", lw=2.2, ms=7, color=c) for _, _, c in kinds] + [plt.Line2D([], [], marker="X", ls="", ms=9.5, color=T["bad"], mew=0)]
    bx.legend(h, ["on one board", "through the bridge", "bit errors"], frameon=False, fontsize=12.5, loc="upper right")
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


CHARTS = [operating_points, fin_sweep, fan_curves, axial, transient, channel_loss, lane_eye, channel_screen, impedance, dc_drop]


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
                fig = f()
                fig.savefig(OUT / f"{name}{'-narrow' if NARROW else ''}-{theme}.svg", bbox_inches="tight", pad_inches=0.08, metadata={"Date": None, "Creator": None})
                plt.close(fig)


if __name__ == "__main__":
    main()
