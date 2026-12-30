#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draw the README signature, the support button and the badges.

All text is stored as outlines (Inter Display), so it looks the same on every device.
Needs fontTools. Output: docs/assets/logo/designed-in-italy-*.svg, buy-me-a-coffee-*.svg and docs/assets/badges/*.svg
"""
import pathlib

from logo_lib import text

ROOT = pathlib.Path(__file__).resolve().parents[1]
FLAG = ("#009246", "#F4F5F0", "#CE2B37")
THEMES = {"light": ("#101C2C", "#51637A", "#C5CDD6"), "dark": ("#F2F5F9", "#9FB0C3", "#3D4C5F")}


def svg(w: float, h: float, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}" role="img" '
            f'aria-label="{title}"><title>{title}</title>{body}</svg>\n')


def ribbon(x: float, y: float, w: float, h: float, edge: str) -> str:
    """Flag as one slim rounded ribbon; the outline keeps the white part visible on a white page."""
    r = h / 2
    s = f'<clipPath id="r"><rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}"/></clipPath><g clip-path="url(#r)">'
    s += "".join(f'<rect x="{x + i * w / 3:.2f}" y="{y:g}" width="{w / 3 + .5:.2f}" height="{h:g}" fill="{c}"/>' for i, c in enumerate(FLAG))
    return s + f'</g><rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="none" stroke="{edge}" stroke-width="1.5"/>'


def signature(name: str, w: int, h: int, size: float, small: float, flag_w: float) -> None:
    for theme, (fg, sub, edge) in THEMES.items():
        a, wa = text("Designed in ", 0, 0, size, "Light", -0.01)
        _, wb = text("Italy", 0, 0, size, "Bold", -0.01)
        x = (w - wa - wb) / 2
        a, _ = text("Designed in ", x, h * .56, size, "Light", -0.01)
        b, _ = text("Italy", x + wa, h * .56, size, "Bold", -0.01)
        c, _ = text("TorusCore, open hardware by ALENOC", w / 2, h * .56 + small * 2, small, "Regular", 0.01, "middle")
        y = h * .56 - size * 1.35
        body = ribbon((w - flag_w) / 2, y, flag_w, max(8, size * .11), edge) + f'<path d="{a}{b}" fill="{fg}"/><path d="{c}" fill="{sub}"/>'
        (ROOT / "logo" / f"designed-in-italy-{name}-{theme}.svg").write_text(svg(w, h, body, "Designed in Italy"), encoding="utf-8")


def coffee() -> None:
    cup = ('<path d="M0 0h18v10a7 7 0 0 1-7 7H7a7 7 0 0 1-7-7z" fill="none" stroke="#101C2C" stroke-width="2" stroke-linejoin="round"/>'
           '<path d="M18 3h2.5a4 4 0 0 1 0 8H18M5-8c-2 2 2 3 0 5M12-8c-2 2 2 3 0 5" fill="none" stroke="#101C2C" stroke-width="2" stroke-linecap="round"/>')
    _, w = text("Buy me a coffee", 0, 0, 20, "Bold", 0)
    x = (280 - w - 38) / 2
    t, _ = text("Buy me a coffee", x + 38, 31.2, 20, "Bold", 0)
    for theme, edge in (("light", "#E0C200"), ("dark", "#C9B000")):
        body = f'<rect x=".5" y=".5" width="279" height="47" rx="10" fill="#FFDD00" stroke="{edge}"/><g transform="translate({x:.1f} 18)">{cup}</g><path d="{t}" fill="#101C2C"/>'
        (ROOT / "logo" / f"buy-me-a-coffee-{theme}.svg").write_text(svg(280, 48, body, "Buy me a coffee"), encoding="utf-8")


def badge(file: str, left: str, right: str, colour: str) -> None:
    _, wl = text(left, 0, 0, 13, "Medium", 0.01)
    _, wr = text(right, 0, 0, 13, "Bold", 0.01)
    a, b = wl + 20, wr + 20
    tl, _ = text(left, 10, 18.6, 13, "Medium", 0.01)
    tr, _ = text(right, a + 10, 18.6, 13, "Bold", 0.01)
    body = (f'<clipPath id="r"><rect width="{a + b:.1f}" height="28" rx="6"/></clipPath><g clip-path="url(#r)"><rect width="{a:.1f}" height="28" fill="#26364A"/>'
            f'<rect x="{a:.1f}" width="{b:.1f}" height="28" fill="{colour}"/></g><path d="{tl}{tr}" fill="#FFFFFF"/>')
    (ROOT / "badges" / f"{file}.svg").write_text(svg(round(a + b, 1), 28, body, f"{left}: {right}"), encoding="utf-8")


def main() -> None:
    (ROOT / "badges").mkdir(exist_ok=True)
    signature("wide", 1600, 260, 84, 30, 300)
    signature("narrow", 800, 360, 92, 36, 300)
    coffee()
    badge("status", "status", "design stage", "#B4502A")
    badge("revision", "revision", "1.7", "#0B6E6C")
    badge("hardware", "hardware", "CERN-OHL-S-2.0", "#2F5D8A")
    badge("firmware", "firmware", "MIT", "#2F5D8A")
    badge("software", "software", "Apache-2.0", "#2F5D8A")
    badge("docs", "docs", "CC BY-SA 4.0", "#2F5D8A")
    badge("kicad", "KiCad", "10", "#0B6E6C")


if __name__ == "__main__":
    main()
