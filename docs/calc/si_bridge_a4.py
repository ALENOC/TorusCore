#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""TorusCore-A4 MCIO channel screening, 10 MHz to 25 GHz.

Run with --layout for routed KiCad lengths, via positions along each path and
open barrels. Without it, exercise the Section 3 budget with target routing.
A8 connects two identical copies of the SAME carrier. Its PCIe row is a
cable substitution experiment only. The rigid bridge replaced the cables (D-34).

[MODEL][TO-VERIFY] All electrical inputs are scenarios, including the losses
in the design budget. Two independent 42.5 ohm legs approximate odd-mode
propagation. SCD21 captures imbalance only. No crosstalk, measured S4P, EM
extraction, receiver noise, CDR, jitter or IBIS-AMI. The deterministic eye is
a comparison at the slicer, not a standards mask, BER estimate or sign-off.
"""

import argparse
import csv
import math
import re
import tempfile
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
F = np.arange(1, 2501) * 0.01  # GHz
W = 2j * np.pi * F  # rad/ns, imaginary
Z = 42.5  # ohm per leg, 85 differential and 21.25 common-mode
C = 299.792458  # mm/ns
# DESIGN_SPEC Sec. 3, retuned to 85 ohm. A = S1000-2M nominal, B = FR408HR class upper loss.
# N = Nan Ya NP-175F, the selected low-cost laminate: Dk/Df from the supplier table
# (3.6..4.3 and 0.015..0.016 at 10 GHz), conductor part 0.033 dB/mm (Tier A value scaled to the narrower tracks).
# Each tuple gives effective Dk, Df and combined loss in dB/mm at 16 GHz.
TIERS = {"N": (4.10, 0.016, 0.080), "A": (4.25, 0.020, 0.091), "B": (3.68, 0.0095, 0.062)}
# Rigid low-loss stripline sensitivity case (Megtron 6 or TU-872SLK).
# Twinax 30 AWG: about 17 dB/m at 16 GHz, from the first loss budget. Dk and Df assumed.
BRIDGES = {"Rigid28": (28, 3.6, 0.005, 0.045),
           "Twinax55": (55, 2.1, 0.001, 0.017),
           "A8-75": (75, 2.1, 0.001, 0.017)}
SPS = 64
N_BITS = 2048
# Balanced, periodic NRZ sequence, 800 mV differential peak-to-peak into match.
BITS = np.random.default_rng(16).permutation(np.tile([-1, 1], N_BITS // 2))


@dataclass(frozen=True)
class Segment:
    mm: float
    # A via has an incoming and outgoing open stub, each possibly zero.
    # Its mm field is the traversed barrel. A planar track has no stubs.
    stubs: tuple[float, float] | None = None


@dataclass(frozen=True)
class Lane:
    name: str
    rate: int
    # Each leg has three sections, split at TX AC cap and MCIO jumper.
    legs: tuple


def budget_lane(rate):
    # Sections 2 and 3.3. Target skew placed in the receive leg. No backdrill.
    length, stub, skew = (60, 0.250, 0.10) if rate == 32 else (155, 1.309, 0.15)
    down = Segment(1.574 - stub, (0., stub))
    up = Segment(1.574 - stub, (stub, 0.))
    legs = tuple(((Segment(4),), (down, Segment(length / 2 - 4), up),
                  (down, Segment(length / 2 - delta), up)) for delta in [0, skew])
    return Lane("Budget", rate, legs)


def stack(path):
    """Copper midplanes from the filed KiCad stack. Use outer surfaces for pads."""
    text = path.read_text().split("(stackup", 1)[1].split("(copper_finish", 1)[0]
    layers = re.findall(r'\(layer "([^"]+)"\s+\(type "[^"]+"\)\s+\(thickness ([\d.]+)\)', text)
    depth, z = 0.0, []
    for name, mm in layers:
        if name.endswith(".Cu"):
            z.append(depth + float(mm)/2)
        if name.endswith(".Cu") or name.startswith("dielectric"):
            depth += float(mm)
    if len(z) != 8 or len(layers) < 15:
        raise ValueError(f"{path}: expected an explicit 8-layer stack")
    z[0], z[-1] = 0.0, depth
    return z


def board_routes(path):
    """Follow actual connected pad, trace and via objects in signal order."""
    import pcbnew

    board = pcbnew.LoadBoard(str(path.resolve()))
    z = stack(path)
    cu = [pcbnew.F_Cu, *(getattr(pcbnew, f"In{i}_Cu") for i in range(1, 7)), pcbnew.B_Cu]
    print(f"{path.name}: stack {z[-1]:.4f} mm, general "
          f"{pcbnew.ToMM(board.GetDesignSettings().GetBoardThickness()):.4f} mm")
    pads = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net.startswith(("BA_M1_", "BB_M3_", "J2_M", "J1_M", "SW_DN6_", "SW_DN7_")):
                pads.setdefault(net, {})[fp.GetReference()] = pad

    def trace(net, source):
        cn = board.GetConnectivity()
        pair = pads[net]
        if len(pair) != 2:
            raise ValueError(f"{net}: expected exactly two pads")
        start, end = sorted(pair, key=lambda ref: not ref.startswith(source))
        if not start.startswith(source):
            raise ValueError(f"{net}: missing source {source}")
        # A net may be partially routed. Never substitute its air-line length.
        todo = deque([(pair[start], ())])
        seen = set()
        while todo:
            item, chain = todo.popleft()
            uid = item.m_Uuid.AsString()
            if uid in seen or item.GetNetname() != net:
                continue
            seen.add(uid)
            if uid == pair[end].m_Uuid.AsString():
                break
            for neighbor in (*cn.GetConnectedTracks(item), *cn.GetConnectedPads(item)):
                todo.append((neighbor, chain + (item,)))
        else:
            raise ValueError(f"{path.name}: {net} disconnected")
        result = []
        for previous, obj in zip(chain, chain[1:]):
            if obj.GetClass() == "PCB_VIA":
                exits = [z[i] for i, layer in enumerate(cu) if cn.IsConnectedOnLayer(obj, layer)]
                if len(exits) != 2:
                    raise ValueError(f"{net}: ambiguous through via {exits}")
                layer = (previous.GetParentFootprint().GetLayer() if previous.GetClass() == "PAD"
                         else previous.GetLayer())
                stubs = (exits[0], z[-1] - exits[1])
                if z[cu.index(layer)] == exits[1]:
                    stubs = stubs[::-1]
                elif z[cu.index(layer)] != exits[0]:
                    raise ValueError(f"{net}: inconsistent via entry")
                result.append(Segment(exits[1] - exits[0], stubs))
            else:
                mm = pcbnew.ToMM(obj.GetLength())
                if result and result[-1].stubs is None:
                    mm += result.pop().mm
                result.append(Segment(mm))
        return tuple(result)

    return trace


def lanes(a, b, bridge, rate):
    """J_INT1 and PHY2 both connect local TX to remote RX. See lid_map.py."""
    if rate == 8:
        for i in (2, 3):
            prefix = f"J1_M{i}"
            yield Lane(f"SW-M{i}", 8, tuple((
                a(f"SW_DN{i+4}_TX_RAW_{p}", "U_SW"), a(f"{prefix}_TX_{p}", "C_"),
                b(f"{prefix}_RX_{p}", "J_INT1")) for p in "PN"))
            yield Lane(f"M{i}-SW", 8, tuple((
                b(f"{prefix}_TX_RAW_{p}", f"M{i}"), b(f"{prefix}_TX_{p}", "C_"),
                a(f"{prefix}_RX_{p}", "J_INT1")) for p in "PN"))
        return
    endpoints = [(a, "J2_M0"), (a, "BA_M1"), (b, "J2_M2"), (b, "BB_M3")]
    pairs = [(1, 1), (3, 3)] if bridge == "A8-75" else [(0, 2), (2, 0), (1, 3), (3, 1)]
    for src, dst in pairs:
        tx, start = endpoints[src]
        rx, end = endpoints[dst]
        for i in range(4):
            yield Lane(f"M{src}-M{dst}.{i}", 32, tuple((
                tx(f"{start}_TX{i}_RAW_{p}", f"M{src}"), tx(f"{start}_TX{i}_{p}", "C_"),
                rx(f"{end}_RX{i}_{p}", "J_")) for p in "PN"))


def propagation(dk, df, loss16):
    """Finite-band loss model, in Np/mm and rad/mm. Lower loss follows sqrt(f).

    Split the 16 GHz anchor into dielectric loss and residual conductor loss
    (including roughness). Add first-order dielectric dispersion and skin phase.
    """
    beta = W * math.sqrt(dk) / C
    diel = beta.imag * df / 2
    skin16 = math.log(10)/20 * loss16 - math.pi * 16 * math.sqrt(dk) / C * df
    if skin16 < 0:
        raise ValueError("dielectric loss exceeds the 16 GHz anchor")
    return (beta * (1 - df / np.pi * np.log(F / 16)) + diel
            + (1 + 1j) * skin16 * np.sqrt(F / 16))


def cascade(x, y):
    """ABCD with B normalized by Z and C multiplied by Z."""
    a, b, c, d = x
    e, f, g, h = y
    return a*e + b*g, a*f + b*h, c*e + d*g, c*f + d*h


def line(theta, ohm=Z):
    x, y = np.cosh(theta), np.sinh(theta)
    return x, y * ohm / Z, y * Z / ohm, x


def shunt(admittance):
    return 1, 0, admittance * Z, 1


def s_params(abcd):
    a, b, c, d = abcd
    den = a + b + c + d
    s11 = (a + b - c - d) / den
    s21 = 2 / den
    s22 = (-a + b - c + d) / den
    # Positive semidefinite I - S^H S for both excitation directions.
    da = 1 - abs(s11)**2 - abs(s21)**2
    db = 1 - abs(s22)**2 - abs(s21)**2
    cross = s11.conj() * s21 + s21.conj() * s22
    if (not np.isfinite(den).all() or min(da.min(), db.min()) < -1e-8
            or (da*db - abs(cross)**2).min() < -1e-8):
        raise ArithmeticError("non-passive or invalid channel")
    return s11, s21


def channel(leg, rate, tier, bridge):
    """One leg. Numerical discontinuities below are [MODEL][TO-VERIFY].

    Electrical lengths, Z and load splits are sensitivity inputs. Replace
    connectors and end blocks with verified Touchstone data before release.
    """
    material = TIERS[tier]
    gamma = propagation(*material)
    length, dk, df, alpha, *hop = BRIDGES[bridge]
    inner = propagation(dk, df, alpha)
    link = line(length * inner)
    if hop:                                         # bridge PCB: one via at each socket, (depth, unused rest) in mm
        depth, rest = hop
        barrel = cascade(line(inner * depth, 50), shunt(np.tanh(inner * rest / 0.9) / 50))
        link = cascade(cascade(barrel, link), (barrel[3], barrel[1], barrel[2], barrel[0]))

    # Matched package + socket attenuation per end at Nyquist. For 32 GT/s
    # use (7+3)/2 dB from the first loss budget. For 8 GT/s use 2.5+1.5 dB total from
    # check_a4.py, distributed evenly between switch and SOM for screening.
    nyq = rate / 2
    fade = (1 + 1j) * np.sqrt(F/nyq) * (math.log(10)/20)
    end = line((5 if rate == 32 else 2) * fade + W * 0.045)
    # Two mated G97R21312HR launches, each 40 ps, 92 ohm differential.
    mate = line((1.2 if rate == 32 else 0.4) * fade + W * 0.040, 46)
    middle = cascade(cascade(mate, link), mate)
    # 220 nF 0201. ESR 40 mohm, ESL 0.15 nH, 35 fF per pad, 0.8 mm local 86.5 ohm
    # reference patch (L3 for F.Cu, mirrored L6 for B.Cu). Stitching assumed.
    pad = shunt(W * 35e-6)
    patch = line(gamma * 0.40, 43.25)
    series = (1, (0.040 + W*0.15 + 1/(W*220)) / Z, 0, 1)
    cap = cascade(cascade(cascade(patch, pad), series), cascade(pad, patch))
    abcd = end
    for section, block in zip(leg, (cap, middle, end) if len(leg) == 3 else (cap, end)):  # two sections: lane on one board
        for seg in section:
            if seg.stubs is None:
                abcd = cascade(abcd, line(gamma * seg.mm))
            else:
                # Quasi-TEM through via, 50 ohm. 0.9 loading factor for
                # open ends per DESIGN_SPEC Sec. 3.3, stub lumped at tap.
                before, after = seg.stubs
                if before:
                    abcd = cascade(abcd, shunt(np.tanh(gamma * before / 0.9) / 50))
                abcd = cascade(abcd, line(gamma * seg.mm, 50))
                if after:
                    abcd = cascade(abcd, shunt(np.tanh(gamma * after / 0.9) / 50))
        abcd = cascade(abcd, block)
    return s_params(abcd)


def eye(s21, rate):
    """Fold one periodic sequence after CTLE and running decision feedback.

    Sample at the peak of the isolated unit pulse. Train three postcursor
    taps on this pulse, then drive feedback from actual symbol decisions.
    Height uses the worst observed NRZ rails. Width measures the contiguous
    zero-threshold aperture around phase 0, with 1/64 UI resolution.
    """
    n = N_BITS * SPS
    f = np.fft.rfftfreq(n, 1 / (SPS * rate))
    # AC coupling blocks DC. Roll off the last 3 GHz smoothly to avoid a
    # brick-wall edge. All eyes are limited to the simulated 25 GHz band.
    h = np.interp(f, F, s21, left=0, right=0)
    h *= np.cos(0.5 * np.pi * np.clip((f - 22)/3, 0, 1))**2
    h *= np.exp(-((2*np.pi*f) * 0.276 * (0.25 / rate))**2)  # 0.25 UI edge
    # CTLE high shelf 12/6 dB above DC. Unity asymptotic shelf, no AGC.
    boost = 10**((12 if rate == 32 else 6)/20)
    pole = rate * 0.35
    h *= (1/boost + 1j*f/pole) / ((1 + 1j*f/pole) * (1 + 1j*f/rate))
    pulse = np.fft.irfft(h * np.fft.rfft(np.ones(SPS), n), n)
    peak = pulse.argmax()
    taps = pulse[(peak + SPS * np.arange(1, 4)) % n]
    samples = np.fft.irfft(h * np.fft.rfft(np.repeat(BITS, SPS)), n)
    points = np.roll(samples, SPS//2 - peak).reshape(N_BITS, SPS)
    history = list(BITS[-3:][::-1])
    errors = 0
    for j, row in enumerate(points):
        row -= np.dot(history, taps)
        decision = 1 if row[SPS//2] >= 0 else -1
        errors += decision != BITS[j]
        history = [decision, *history[:2]]
    points *= 400  # mV
    high, low = points[BITS > 0].min(axis=0), points[BITS < 0].max(axis=0)
    k = SPS//2
    height = max(0., high[k] - low[k])
    valid = (high > 0) & (low < 0)
    lo = hi = k
    if valid[k]:
        while lo and valid[lo-1]:
            lo -= 1
        while hi < SPS and valid[hi]:
            hi += 1
    return height, (hi-lo) / SPS, errors, points[:256]


def db(x):
    return 20 * np.log10(np.maximum(abs(x), 1e-12))


def analyze(lane, tier, bridge):
    legs = [[s for section in leg for s in section] for leg in lane.legs]
    xy = [sum(s.mm for s in leg if s.stubs is None) for leg in legs]
    total = [sum(s.mm for s in leg) for leg in legs]
    vias = [sum(s.stubs is not None for s in leg) for leg in legs]
    source_mm = [sum(s.mm for section in leg[:2] for s in section) for leg in lane.legs]
    recv_mm = [sum(s.mm for section in leg[2:] for s in section) for leg in lane.legs]
    longest = max((x for leg in legs for s in leg for x in (s.stubs or ())), default=0.)
    velocity = C / math.sqrt(TIERS[tier][0])
    resonance = 0.9 * velocity / (4 * longest) if longest else math.inf
    (rp, tp), (rn, tn) = [channel(leg, lane.rate, tier, bridge) for leg in lane.legs]
    s21, s11, scd = (tp + tn)/2, (rp + rn)/2, (tp - tn)/2
    height, width, errors, points = eye(s21, lane.rate)
    nyq = lane.rate / 2
    k = int(nyq * 100) - 1
    curves = db(np.array([s21, s11, scd]))
    il, rl, cm = curves[:, k]
    row = dict(rate_GT_s=lane.rate, tier=tier, bridge=bridge, lane=lane.name,
               P_planar_mm=xy[0], N_planar_mm=xy[1], P_mm=total[0], N_mm=total[1],
               P_vias=vias[0], N_vias=vias[1], TX_skew_mm=abs(source_mm[0]-source_mm[1]),
               RX_skew_mm=abs(recv_mm[0]-recv_mm[1]),
               skew_mm=abs(total[0] - total[1]), skew_ps=abs(total[0] - total[1])*1000/velocity,
               longest_stub_mm=longest, loaded_stub_GHz=resonance, stub_margin_GHz=resonance-nyq,
               SDD21_dB=il, SDD11_dB=rl, SCD21_dB=cm,
               budget_margin_dB=(28 if lane.rate == 32 else 22) + il,
               eye_mV=height, eye_UI=width, errors=errors)
    return row, curves, points


def plot(out, selected, title):
    """Show the same lane for both the frequency response and decision eye."""
    from PIL import Image, ImageDraw, ImageFont

    def font(n, bold=False):
        try:
            return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", n)
        except OSError:
            return ImageFont.load_default(size=n)

    navy, gray = "#142e43", "#526776"
    colors = ("#006b79", "#ba4d13", "#6252a3")
    im = Image.new("RGB", (1920, 1440), "#f2f6f7")
    d = ImageDraw.Draw(im)
    d.text((54, 35), "TorusCore-A4   /   MCIO channel screening", fill=navy, font=font(36, True))
    d.text((54, 94), title + "   |   Worst SDD21 at Nyquist per group   |   Assumed electrical inputs",
           fill=gray, font=font(23))
    for k, label in enumerate(["SDD21", "SDD11", "SCD21"]):
        x = 1325 + k*183
        d.line((x, 59, x+48, 59), fill=colors[k], width=6)
        d.text((x+58, 45), label, fill=navy, font=font(22, True))

    for i, (row, curves, points) in enumerate(selected):
        x = 45 + (i % 3)*615
        y = 150 + (i // 3)*305
        rate = row['rate_GT_s']
        d.rounded_rectangle((x, y, x+598, y+292), 14, fill="white")
        label = f"{rate} GT/s    Tier {row['tier']}    {row['bridge']}    {row['lane']}"
        d.text((x+18, y+15), label, fill=navy, font=font(21, True))
        top, bottom = y+66, y+208
        for left, right in ((x+58, x+295), (x+351, x+572)):
            for ytick in np.linspace(top, bottom, 5):
                d.line((left, ytick, right, ytick), fill="#d2e0e6", width=2)
            d.line((left, top, left, bottom, right, bottom), fill=gray, width=2)
        for k, label in enumerate(("0", "-30", "-60")):
            d.text((x+50, top + 71*k), label, fill=gray, font=font(15), anchor="rm")
        for idx, curve in enumerate(curves):
            yy = top - np.clip(curve, -60, 0) * (bottom-top)/60
            d.line(list(zip(x+58 + F*237/25, yy)), fill=colors[idx], width=2)
        marker = x + 58 + rate/2*237/25
        for j in range(top, bottom, 9):
            d.line((marker, j, marker, j+4), fill=navy, width=2)
        d.text((x+176, y+226), "dB   /   0 to 25 GHz", fill=gray, font=font(16), anchor="mm")
        scale = 200 if rate == 32 else 400
        phase = np.linspace(x+351, x+572, SPS, endpoint=False)
        for signal in points:
            yy = top + (bottom-top)/2 * (1 - np.clip(signal/scale, -1, 1))
            d.line(list(zip(phase, yy)), fill=colors[0], width=1)
        d.text((x+462, y+226), f"+/-{scale} mV   /   1 UI", fill=gray, font=font(16), anchor="mm")
        value = f"{row['SDD21_dB']:.2f} dB at {rate//2} GHz"
        d.text((x+176, y+263), value, fill=navy, font=font(18, True), anchor="mm")
        value = f"{row['eye_mV']:.1f} mV    {row['eye_UI']:.2f} UI"
        d.text((x+462, y+263), value, fill=navy, font=font(18, True), anchor="mm")
    d.text((54, 1385), "CTLE + 3-tap DFE    /    800 mVpp differential    /    25 GHz bandwidth"
           "    /    Noise and jitter excluded    /    A8 at 8 GT/s is hypothetical",
           fill=gray, font=font(21))
    im.save(out / "bridge.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", action="store_true", help="read both routed boards via KiCad 10 pcbnew")
    parser.add_argument("--out-dir", type=Path, help="directory for per-lane CSV and plot")
    parser.add_argument("--no-plots", action="store_true", help="skip Pillow and plot generation")
    args = parser.parse_args()
    title = "Routed lengths" if args.layout else "Section 3 budget lengths"
    print(f"[MODEL][TO-VERIFY] {title}. S in dB at Nyquist. G6 HOLD.")
    if args.layout:
        routes = [board_routes(ROOT / "hardware" / f"TorusCore_A4_{s}" / f"TorusCore_A4_{s}.kicad_pcb")
                  for s in ("Base", "Mezz")]
    rows, selected = [], []
    print("Worst SDD21 per group. Eye aperture uses CTLE + 3-tap DFE, no jitter or noise.")
    print("GT/s Tier Link       Lane      SDD21   SDD11   SCD21   Stub GHz  Eye mV  UI   Errors")
    for rate in (32, 8):
        for tier in TIERS:
            for bridge in BRIDGES:
                paths = lanes(*routes, bridge, rate) if args.layout else [budget_lane(rate)]
                results = [analyze(lane, tier, bridge) for lane in paths]
                rows.extend(x[0] for x in results)
                worst = min(results, key=lambda x: x[0]['SDD21_dB'])
                selected.append(worst)
                print(("{rate_GT_s:4}  {tier}   {bridge:<10} {lane:<8} {SDD21_dB:7.2f} "
                       "{SDD11_dB:7.2f} {SCD21_dB:7.2f} {loaded_stub_GHz:9.2f} "
                       "{eye_mV:7.2f} {eye_UI:5.2f} {errors:5}").format(**worst[0]))
    for rate, limit, tolerance in ((32, 60, 0.10), (8, 155, 0.15)):
        group = [r for r in rows if r["rate_GT_s"] == rate]
        copper = max(group, key=lambda r: max(r["P_planar_mm"], r["N_planar_mm"]))
        skew = max(group, key=lambda r: r["skew_mm"])
        max_xy = max(copper["P_planar_mm"], copper["N_planar_mm"])
        board_skew = max(max(r["TX_skew_mm"], r["RX_skew_mm"]) for r in group)
        print(f"{rate} GT/s, {len(group)} scenarios: max carrier XY {max_xy:.2f} mm "
              f"({copper['lane']}, budget {limit} mm), worst end-to-end skew "
              f"{skew['skew_mm']:.3f} mm ({skew['skew_ps']:.2f} ps, {skew['lane']}, "
              f"single-board max {board_skew:.3f} mm vs {tolerance:.2f} mm), min stub margin above Nyquist "
              f"{min(r['stub_margin_GHz'] for r in group):.2f} GHz, "
              f"{sum(r['budget_margin_dB'] < 0 for r in group)} over loss budget, "
              f"{sum(r['eye_UI'] == 0 for r in group)} closed eyes.")
    if args.out_dir or not args.no_plots:
        out = args.out_dir or Path(tempfile.gettempdir()) / "tca4" / "si_bridge"
        out.mkdir(parents=True, exist_ok=True)
        with (out / "channels.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        if not args.no_plots:
            plot(out, selected, title)
        print(f"Output: {out}")


if __name__ == "__main__":
    main()
