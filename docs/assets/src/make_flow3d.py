#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draw the cuts through the 3D flow: docs/assets/charts/flow3d-cut-{light,dark}.svg from the output of docs/calc/flow3d_a4.py.

Usage: make_flow3d.py flow3d.npz      Needs numpy and matplotlib.
"""
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = pathlib.Path(__file__).resolve().parents[1] / "charts"
THEMES = {"light": ("#1F2937", "#5B6B7F", "#D8DEE6", "#E9EDF2", "#C8561F", "#0B7F7B"), "dark": ("#E8EDF3", "#9FB0C3", "#2C3642", "#1B232D", "#F08A4B", "#3FD0C4")}


def main() -> None:
    d = np.load(sys.argv[1])
    lo, dx, air, core, vel, pa = d["lo"], float(d["dx"]), d["air"], d["core"], d["vel"], d["pa"]
    x, y, z = (lo[k] + dx * (np.arange(air.shape[k]) + 0.5) for k in range(3))
    speed = np.where(air, np.sqrt((vel**2).sum(-1)), np.nan)
    kz, ky = int(np.argmin(abs(z - 20.0))), int(np.argmin(abs(y - 35.0)))
    flux = np.where(air, -vel[..., 0], 0.0)
    total = np.where(air, pa + 0.5 * 1.076 * (vel**2).sum(-1), 0.0)
    line = np.array([(total[i] * flux[i]).sum() / max(flux[i].sum(), 1e-9) for i in range(len(x))])
    for theme, (fg, sub, grid, wall, a, b) in THEMES.items():
        plt.rcParams.update({"font.family": "Inter", "font.size": 13, "text.color": fg, "axes.labelcolor": sub, "axes.edgecolor": sub, "xtick.color": fg, "ytick.color": fg,
                             "axes.facecolor": "none", "figure.facecolor": "none", "savefig.facecolor": "none", "svg.fonttype": "path", "svg.hashsalt": "toruscore"})
        fig, axs = plt.subplots(3, 1, figsize=(9, 8.2), gridspec_kw=dict(height_ratios=(2.55, 1.05, 1.7), hspace=0.42), sharex=True)
        ext = lambda v: (x[0] - dx / 2, x[-1] + dx / 2, v[0] - dx / 2, v[-1] + dx / 2)
        for ax, img, v, lab, title in ((axs[0], speed[:, :, kz], y, "y (mm)", "Air speed from above, 20 mm over the Base board"), (axs[1], speed[:, ky], z, "z (mm)", "Air speed from the side, through the lower fan")):
            ax.set_facecolor(wall)
            im = ax.imshow(img.T, origin="lower", extent=ext(v), cmap="turbo", vmin=0, vmax=25, aspect="equal", interpolation="nearest")
            ax.set_ylabel(lab)
            ax.set_title(title, loc="left", fontsize=13.5, color=fg)
        bar = fig.colorbar(im, ax=axs[:2], orientation="vertical", fraction=0.02, pad=0.015)
        bar.set_label("m/s", color=sub)
        bar.outline.set_visible(False)
        ax = axs[2]
        s = (x > -1) & (x < 311)
        ax.axvspan(59, 235, color=grid, alpha=0.5, lw=0)
        ax.plot(x[s], line[s], color=a, lw=2.8)
        for px, name in ((147, "heatsink"), (285, "intake"), (28, "exhaust")):
            ax.text(px, 40, name, ha="center", color=sub, fontsize=12.5)
        ax.set_title("Pressure left in the air (total pressure)", loc="left", fontsize=13.5, color=fg)
        ax.set_ylabel("Pa")
        ax.set_xlabel("Position along the card (mm). Bracket on the left, fans on the right")
        ax.set_ylim(0, 920)
        ax.set_xlim(-28, 313)
        ax.grid(axis="y", color=grid, lw=0.9)
        for k in ("top", "right"):
            ax.spines[k].set_visible(False)
        fig.canvas.draw()
        p, q = ax.get_position(), axs[0].get_position()
        ax.set_position([q.x0, p.y0, q.width, p.height])
        fig.savefig(OUT / f"flow3d-cut-{theme}.svg", bbox_inches="tight", pad_inches=0.08, metadata={"Date": None, "Creator": None}, dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    main()
