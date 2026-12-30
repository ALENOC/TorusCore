#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draw the TorusCore logo files.

Four woven bands stand for the four modules linked in a ring, the square for the core they form.
Text is stored as outlines (Inter Display, SIL OFL 1.1), so the files need no installed font.
Needs fontTools. Output: docs/assets/logo/*.svg
"""
import math
import pathlib

from logo_lib import text

OUT = pathlib.Path(__file__).resolve().parents[1] / "logo"
N, HALF, R_IN, R_OUT, W, GAP = 4, 66.0, 51.0, 73.0, 25.0, 5.0


def band() -> str:
    """One band: it starts on the inside of the ring and ends on the outside."""
    pts = []
    for i in range(41):
        t = i / 40
        a = math.radians(-HALF + 2 * HALF * t - 90)
        r = R_IN + (R_OUT - R_IN) * (3 * t * t - 2 * t**3)
        pts.append((r * math.cos(a), r * math.sin(a)))
    d = f"M{pts[0][0]:.2f} {pts[0][1]:.2f}"
    for i in range(len(pts) - 1):  # Catmull-Rom to Bezier
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.2f} {c1[1]:.2f} {c2[0]:.2f} {c2[1]:.2f} {p2[0]:.2f} {p2[1]:.2f}"
    return d


def defs(mono: str | None = None) -> str:
    b = band()
    c = [("0", "#8E2F17"), (".32", "#CF5A2B"), (".7", "#F08A4B"), ("1", "#FFC98F")]
    stops = "".join(f'<stop offset="{o}" stop-color="{mono or k}"/>' for o, k in c)
    core = ("#5BE7D6", "#0C8F8C") if not mono else (mono, mono)
    return (
        f'<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="-62" y1="0" x2="72" y2="0">{stops}</linearGradient>'
        f'<linearGradient id="c" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{core[0]}"/><stop offset="1" stop-color="{core[1]}"/></linearGradient>'
        f'<mask id="m" maskUnits="userSpaceOnUse" x="-100" y="-100" width="200" height="200"><rect x="-100" y="-100" width="200" height="200" fill="#fff"/>'
        f'<path d="{b}" transform="rotate(-90)" fill="none" stroke="#000" stroke-width="{W + 2 * GAP}" stroke-linecap="round"/></mask>'
        f'<g id="k"><g mask="url(#m)"><path d="{b}" fill="none" stroke="url(#b)" stroke-width="{W}" stroke-linecap="round"/></g></g>'
    )


def mark() -> str:
    s = "".join(f'<use href="#k" transform="rotate({k * 90})"/>' for k in range(N))
    return s + '<rect x="-21" y="-21" width="42" height="42" rx="11" fill="url(#c)"/>'


def svg(w: float, h: float, body: str, title: str, mono: str | None = None) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}" role="img" aria-label="{title}">'
            f"<title>{title}</title><defs>{defs(mono)}</defs>{body}</svg>\n")


def wordmark(x: float, y: float, size: float, fg: str, anchor: str = "start") -> tuple[str, float]:
    _, w1 = text("Torus", 0, 0, size, "Bold", -0.012)
    _, w2 = text("Core", 0, 0, size, "Light", -0.012)
    w = w1 + w2 + size * 0.012
    x0 = x - (w / 2 if anchor == "middle" else 0)
    a, _ = text("Torus", x0, y, size, "Bold", -0.012)
    b, _ = text("Core", x0 + w1 + size * 0.012, y, size, "Light", -0.012)
    return f'<path d="{a}{b}" fill="{fg}"/>', w


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "toruscore-mark.svg").write_text(svg(200, 200, f'<g transform="translate(100 100) scale(1.08)">{mark()}</g>', "TorusCore"), encoding="utf-8")
    line1, line2 = "Four AI modules, 512 GB of", "LPDDR5X memory, one PCIe card."
    for name, fg, sub in (("light", "#101C2C", "#51637A"), ("dark", "#F2F5F9", "#9FB0C3")):
        wm, w = wordmark(232, 131, 104, fg)
        (OUT / f"toruscore-logo-{name}.svg").write_text(
            svg(round(232 + w + 14), 200, f'<g transform="translate(100 100) scale(1.08)">{mark()}</g>{wm}', "TorusCore"), encoding="utf-8")
        # wide banner
        wm, w = wordmark(0, 0, 150, fg)
        t, tw = text(line1 + " " + line2, 0, 0, 40, "Regular", 0.004)
        total = 300 + w
        x = (1600 - total) / 2
        body = (f'<g transform="translate({x + 118:.1f} 170) scale(1.4)">{mark()}</g><g transform="translate({x + 300:.1f} 222)">{wm}</g>'
                f'<g transform="translate({(1600 - tw) / 2:.1f} 372)"><path d="{t}" fill="{sub}"/></g>')
        (OUT / f"banner-wide-{name}.svg").write_text(svg(1600, 420, body, "TorusCore. " + line1 + " " + line2), encoding="utf-8")
        # narrow banner for phones
        wm, _ = wordmark(400, 470, 138, fg, "middle")
        t1, _ = text(line1, 400, 560, 42, "Regular", 0.004, "middle")
        t2, _ = text(line2, 400, 616, 42, "Regular", 0.004, "middle")
        body = f'<g transform="translate(400 180) scale(1.72)">{mark()}</g>{wm}<path d="{t1}{t2}" fill="{sub}"/>'
        (OUT / f"banner-narrow-{name}.svg").write_text(svg(800, 660, body, "TorusCore. " + line1 + " " + line2), encoding="utf-8")


if __name__ == "__main__":
    main()
