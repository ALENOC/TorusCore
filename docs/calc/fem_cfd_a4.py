#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Rev. 1.7 D-35 duct sensitivity, two *independent* 2D sections [MODEL][TO-VERIFY].

Steady incompressible Navier-Stokes with a linearized anisotropic Brinkman
core, Taylor-Hood P2/P1, Newton continuation and P1 SUPG heat transport.
Requires scikit-fem 12, NumPy, SciPy and (for plots only) Pillow.

Rev. 1.6 D-29 upgrades:
  - 44-fin x 13.40 mm C1100 Cu VC core (pocket_frac_w = 0.06, 0 shallow pockets).
  - Smooth tapered XZ intake floor/roof ramps (X = 313 -> 235 mm) and 15-deg
    exhaust roof diffuser (X = 59 -> 40 mm), replacing abrupt 90-deg steps.
  - Rev. 1.7: exhaust bay raised to 33.0 mm, bracket grille as a resistance layer (X = 0 -> 3 mm)
    and the solid rib between the two slots of the PC case (Z = 12.3 -> 18.6 mm).
  - Shortened XY anti-swirl splitter (X = 265..313 mm) leaving a 30 mm
    settling/equalization zone ahead of the core face (X = 235 mm).
  - Physical laminar viscosity NU_core = AIR["nu"] inside the laminar fin
    channels (Re_Dh < 2000) while keeping eddy diffusivity NU_T = 4e-4 m^2/s
    in the free intake/exhaust plenums, eliminating the artificial Brinkman
    wall-boundary-layer artifact on XZ core CV.

The 25 CFM budget reserves 3 CFM for the separate board cooling circuit.
Both sections receive the same 22 CFM at 45 C. Zero leakage with closed walls
is a boundary condition. Neither section predicts 3D case recirculation, fan
swirl, turbulence intensity, sealing quality, or a fan operating point.
Keep THM-1 open for external 3D conjugate CFD and instrumented hardware tests.
"""
from __future__ import annotations

import argparse
import pathlib
import tempfile

import numpy as np
from scipy.optimize import brentq
from scipy.sparse import bmat
from scipy.sparse.linalg import spsolve
from skfem import (Basis, BilinearForm, ElementTriP1, ElementTriP2, ElementVector,
                   FacetBasis, LinearForm, MeshTri, asm)
from skfem.helpers import ddot, dot, grad, mul
from skfem.models.general import divergence

from thermal_a4 import (
    CORE_BASE_MM,
    FIN_HEIGHT_MM,
    N_FIN_DEFAULT,
    POCKET_FRAC_W_DEFAULT,
    VC_MM,
    air_props,
    eval_vc_heatsink_ntu,
    exit_loss_mmh2o,
    vent_areas_mm2,
)

BOTTOM = CORE_BASE_MM + VC_MM
TOP = BOTTOM + FIN_HEIGHT_MM
TIN, LOAD = 45.0, 215.0
CFM = 0.00047194745
AIR_EXIT_RHO = air_props(62.0)["rho"]
GROSS_MM2 = vent_areas_mm2()[0]
FLOW = 22.0 * CFM
GRILLE_L = 3e-3  # numerical thickness of the grille layer
# Pressure lost in the holes (the exit velocity itself leaves through the open boundary)
GRILLE_PA = exit_loss_mmh2o(22.0) * 9.80665 - 0.5 * AIR_EXIT_RHO * (22.0 * CFM / (GROSS_MM2 * 1e-6)) ** 2
AIR = air_props(TIN + 10.0)
RHO, CP = AIR["rho"], AIR["cp"]
# Free-plenum eddy diffusivity closure [MODEL]: 0.4 mm mixing length at 1 m/s
# fluctuation velocity, Pr_t = 0.9. Inside the 1.71 mm laminar fin channels
# (Re_Dh ~ 1767 < 2000), use physical laminar air viscosity & thermal diffusivity.
NU_T = 4e-4
NU_AIR = AIR["nu"]
ALPHA_AIR = AIR["k"] / (RHO * CP)
VEC = ElementVector(ElementTriP2())
SCALAR = ElementTriP1()
ORDER = 5


def segments(edges, step):
    """Structured triangles aligned to all material interfaces, lengths in m."""
    xs = [np.linspace(a, b, max(1, int(np.ceil((b - a) / step))), endpoint=False)
          for a, b in zip(edges, edges[1:])]
    return np.concatenate([*xs, [edges[-1]]]) * 1e-3


def duct(section, variant, step, leak):
    """2D XY splitter section and XZ centerline through the switch sub-duct.

    variant in {"open", "stepped", "sealed"}:
      - "open":    unsealed flat-plenum reference with upstream vent slits
      - "stepped": prior abrupt 90-deg intake/exhaust steps + full X=236..313 splitter
      - "sealed":  Rev. 1.6 D-29 smooth tapered XZ ramps + 15-deg exhaust diffuser +
                   shortened X=265..313 XY splitter (30 mm settling zone)
    """
    xy = section == "XY"
    if not xy:
        leak *= FIN_HEIGHT_MM / 80.0
    if variant == "open":
        xedges = [0, 37, 49, 59, 147, 235, 236, 280, 280 + leak / 2, 308, 313, 341]
    elif variant == "stepped":
        xedges = [0, 37, 49, 59, 147, 235, 236, 280, 308, 313, 341]
    else:
        # Extra axial knots in exhaust diffuser (40..59) and tapered plenum (235..313)
        xedges = [0, 3, 37, 40, 49, 59, 147, 235, 250, 265, 280, 296, 313, 341]

    if xy:
        yedges = [12.8, 13.8, 33.5, 53.6, 54.4, 74.5, 93.8, 94.8]
        depth = FIN_HEIGHT_MM * 1e-3
    else:
        # Include boundary-layer Z-knots (0.8 mm from VC plates) to resolve physical laminar core BL
        yedges = [-2.55, 1.7, 4.2, 6.5, BOTTOM, BOTTOM + 0.8, 10.8, 11.4, 12.3, 17.45, 18.6, TOP - 0.8, TOP, 25.5, 28.0, 29.95, 33.0, 37.45]
        depth = 80e-3

    mesh = MeshTri.init_tensor(segments(xedges, step), segments(yedges, step * 0.6))
    x, y = mesh.p[:, mesh.t].mean(axis=1) * 1e3
    if xy:
        remove = (y < 13.8) | (y > 93.8)
        if variant == "stepped":
            remove |= (x > 236.0) & (x < 313.0) & (y > 53.6) & (y < 54.4)
        elif variant == "sealed":
            # Shortened anti-swirl splitter (X=265..313) gives 30 mm settling/mixing zone
            remove |= (x > 265.0) & (x < 313.0) & (y > 53.6) & (y < 54.4)
    else:
        if variant == "open":
            floor = np.select([x < 59, x < 235, x < 313], [4.2, BOTTOM, 1.7], -2.55)
            roof = np.select([x < 49, x < 235, x < 313], [28.0, TOP, 29.95], 37.45)
        elif variant == "stepped":
            floor = np.select([x < 59, x < 235, x < 308, x < 313], [4.2, BOTTOM, BOTTOM, 1.7], -2.55)
            roof = np.select([x < 49, x < 235, x < 280, x < 313], [28.0, TOP, TOP, 29.95], 37.45)
        else:
            # Smooth tapered XZ intake floor ramp (clears J_M2_0/1 <= 6.06 mm at X<=294)
            floor_plenum = np.where(
                x > 296.0,
                1.7 + (313.0 - x) / (313.0 - 296.0) * (6.5 - 1.7),
                6.5 + (296.0 - x) / (296.0 - 235.0) * (BOTTOM - 6.5),
            )
            # Smooth linear XZ intake roof ramp (5.1 deg slope, X=313->235)
            roof_plenum = TOP + (x - 235.0) / (313.0 - 235.0) * (29.95 - TOP)
            # Exhaust roof (X=59->40) up to the grille of the second slot
            roof_exh = np.where(
                x > 40.0,
                TOP + (59.0 - x) / (59.0 - 40.0) * (33.0 - TOP),
                33.0,
            )
            floor = np.select([x < 59, x < 235, x < 313], [4.2, BOTTOM, floor_plenum], -2.55)
            roof = np.select([x < 59, x < 235, x < 313], [roof_exh, TOP, roof_plenum], 37.45)

        remove = (y < floor) | (y > roof)
        if variant in ("stepped", "sealed"):
            remove |= (x < 37.0) & (y > 10.8) & (y < 11.4)
        if variant == "sealed":
            remove |= (x < 3.0) & (y > 12.3) & (y < 18.6)  # closed bracket in front of the rib of the case

    mesh = mesh.remove_elements(np.flatnonzero(remove))
    boundary = mesh.boundary_facets()
    xc = mesh.p[0, mesh.facets[:, boundary]].mean(axis=0) * 1e3
    inlet = boundary[np.isclose(xc, 341.0)]
    exit_ = boundary[np.isclose(xc, 0.0)]
    vents = boundary[(xc > 280.0 + 1e-6) & (xc < 280.0 + leak / 2.0 - 1e-6)] if variant == "open" else boundary[:0]
    walls = np.setdiff1d(boundary, np.r_[inlet, exit_, vents])
    return mesh, depth, inlet, exit_, vents, walls


def surface(mesh, facets, element=VEC):
    return FacetBasis(mesh, element, facets=facets, intorder=ORDER)


def flux(mesh, facets, u):
    if not len(facets):
        return 0.0
    fb = surface(mesh, facets)
    return float((dot(fb.interpolate(u), fb.normals) * fb.dx).sum())


def core(x):
    return (x[0] > 0.059) & (x[0] < 0.235)


def core_lam_weight(x):
    """Smooth 15 mm (~5 Dh) relaminarization ramp from plenum NU_T to laminar NU_AIR."""
    d_in = np.minimum(x[0] - 0.059, 0.235 - x[0])
    s = np.clip(d_in / 0.015, 0.0, 1.0)
    return s * s * (3.0 - 2.0 * s)


@BilinearForm
def stokes_brinkman(u, v, w):
    in_core = core(w.x)
    # Physical laminar cross-stream viscosity NU_AIR inside the 1.71 mm fin channels
    # (with smooth 15 mm ~5 Dh hydrodynamic relaminarization at core entry/exit);
    # streamwise viscosity keeps Galerkin cell-Re stable along the channel axis.
    nu_perp = NU_AIR + NU_T * (1.0 - core_lam_weight(w.x))
    nu_para = NU_AIR + NU_T
    gu, gv = grad(u), grad(v)
    visc = (
        nu_para * (gu[0, 0] * gv[0, 0] + gu[1, 0] * gv[1, 0])
        + nu_perp * (gu[0, 1] * gv[0, 1] + gu[1, 1] * gv[1, 1])
    )
    drag = w.drag * in_core * (u[0] * v[0] + w.anisotropy * u[1] * v[1])
    drag = drag + w.grille * (w.x[0] < GRILLE_L) * (u[0] * v[0] + u[1] * v[1])
    return visc + drag


@BilinearForm
def convection(u, v, w):
    return dot(mul(grad(u), w.wind), v)


@BilinearForm
def newton_term(u, v, w):
    return dot(mul(w.wind.grad, u), v)


def solve_flow(mesh, depth, inlet, exit_, vents, walls, section, grille=False):
    vel = Basis(mesh, VEC, intorder=ORDER)
    pre = Basis(mesh, SCALAR, intorder=ORDER)
    # Compute effective core resistance at 22 CFM from the 44-fin model.
    # No extra plenum multiplier here; inlet, ramps, and expansions are modeled explicitly.
    reference = eval_vc_heatsink_ntu(
        22.0,
        TIN,
        LOAD,
        n_fin=N_FIN_DEFAULT,
        h_fin_mm=FIN_HEIGHT_MM,
        pocket_frac_w=POCKET_FRAC_W_DEFAULT,
        duct_loss_mult=1.0,
    )
    speed = FLOW / (0.080 * (FIN_HEIGHT_MM * 1e-3))
    # Match depth-averaged straight-core pressure gradient using physical core NU_AIR
    # so wall shear on the top/bottom VC plates is never double-counted.
    resistance = reference["dp_pa"] / (RHO * 0.176 * speed)
    width = 0.080 if section == "XY" else FIN_HEIGHT_MM * 1e-3

    def mismatch(drag):
        arg = 0.5 * width * np.sqrt(drag / NU_AIR)
        return drag / (1.0 - np.tanh(arg) / arg) - resistance

    drag = brentq(mismatch, 1e-5, resistance)
    edge = mesh.p[1, mesh.facets[:, exit_]]
    face = float(np.abs(edge[0] - edge[1]).sum()) * depth
    layer = GRILLE_PA / (RHO * GRILLE_L * FLOW / face) if grille else 0.0
    a = asm(stokes_brinkman, vel, drag=drag, grille=layer, anisotropy=100.0 if section == "XY" else 1.0)
    b = asm(divergence, vel, pre)
    fixed = vel.get_dofs(np.r_[walls, inlet]).all()
    free = np.setdiff1d(np.arange(vel.N + pre.N), fixed)
    solution = np.zeros(vel.N + pre.N)
    ui = vel.get_dofs(inlet).all("u^1")
    y = vel.doflocs[1, ui] * 1e3
    centres = [33.5, 74.5] if section == "XY" else [17.45]
    solution[ui] = -sum(np.maximum(0.0, 1.0 - ((y - c) / 18.0) ** 2) for c in centres)
    u = solution[:vel.N]
    u *= FLOW / (-depth * flux(mesh, inlet, u))

    # Inertia continuation from Stokes-Brinkman to full Navier-Stokes
    steps = 0
    for scale in (0.0, 0.1, 0.25, 0.5, 0.75, 0.875, 1.0):
        for _ in range(24):
            wind = vel.interpolate(u)
            adv = scale * asm(convection, vel, wind=wind)
            residual = np.r_[(a + adv) @ u - b.T @ solution[vel.N:], b @ u][free]
            relative = np.linalg.norm(residual) / np.linalg.norm(a @ u)
            if relative < 1e-8:
                break
            jac = a + adv + scale * asm(newton_term, vel, wind=wind)
            mat = bmat([[jac, -b.T], [b, None]], format="csr")
            delta = spsolve(mat[free][:, free], residual)
            initial = solution[free]
            for damping in (1.0, 0.5, 0.25, 0.125, 0.0625):
                solution[free] = initial - damping * delta
                trial = scale * asm(convection, vel, wind=vel.interpolate(u))
                err = np.r_[(a + trial) @ u - b.T @ solution[vel.N:], b @ u][free]
                if np.linalg.norm(err) < np.linalg.norm(residual):
                    break
            steps += 1
        else:
            raise RuntimeError(f"Nonlinear solve failed at inertia {scale:g}, residual {relative:.3g}")
    q_exit = depth * flux(mesh, exit_, u)
    q_leak = depth * flux(mesh, vents, u)
    if abs(q_exit + q_leak - FLOW) > 1e-6 * FLOW or q_exit <= 0:
        raise RuntimeError("Discharge failed flow balance")
    return vel, pre, u, solution[vel.N:] * RHO, q_exit, q_leak, steps, relative


def alpha_field(x):
    return ALPHA_AIR + (NU_T / 0.9) * (1.0 - core_lam_weight(x))


def tau(w):
    # SUPG advection-diffusion-reaction timescale using local thermal diffusivity
    alpha = alpha_field(w.x)
    return (4.0 * dot(w.wind, w.wind) / w.h**2 + (4.0 * alpha / w.h**2) ** 2
            + (w.rate * core(w.x)) ** 2) ** -0.5


@BilinearForm
def energy(t, v, w):
    alpha = alpha_field(w.x)
    test = v + tau(w) * dot(w.wind, grad(v))
    return (alpha * dot(grad(t), grad(v)) - t * dot(w.wind, grad(v))
            + dot(w.wind, grad(t)) * (test - v) + w.rate * core(w.x) * t * test)


@LinearForm
def heating(v, w):
    return w.rate * core(w.x) * (v + tau(w) * dot(w.wind, grad(v)))


@BilinearForm
def discharge(t, v, w):
    return np.maximum(0.0, dot(w.wind, w.n)) * t * v


def solve_heat(mesh, depth, vel, pre, u, q_exit):
    """Solve unit wall rise, then scale it to the specified integrated power."""
    ref = eval_vc_heatsink_ntu(
        q_exit / CFM,
        TIN,
        LOAD,
        n_fin=N_FIN_DEFAULT,
        h_fin_mm=FIN_HEIGHT_MM,
        pocket_frac_w=POCKET_FRAC_W_DEFAULT,
    )
    ua = ref["h_conv"] * ref["a_eff_m2"]
    mask = core(pre.global_coordinates())
    rate = ua / (RHO * CP * depth * (pre.dx * mask).sum())
    args = dict(wind=vel.interpolate(u), rate=rate)
    bd = mesh.boundary_facets()
    fb = surface(mesh, bd, SCALAR)
    wind = surface(mesh, bd).interpolate(u)
    out = asm(discharge, fb, wind=wind)
    matrix = asm(energy, pre, **args) + out
    theta = spsolve(matrix, asm(heating, pre, **args))
    heat = RHO * CP * depth * rate * (mask * (1.0 - pre.interpolate(theta)) * pre.dx).sum()
    wall_rise = LOAD / heat
    excess = theta * wall_rise
    residual = abs(RHO * CP * depth * (out @ excess).sum() / LOAD - 1.0)
    if not (heat > 0 and residual < 1e-6 and np.isfinite(theta).all()):
        raise RuntimeError("Thermal balance failed")
    # Same spreading and interface resistances as thermal_a4 and thermal_sim_a4.
    ttp = TIN + wall_rise + LOAD * (0.012 + 0.048 / 4.0)
    return TIN + excess, ttp, residual


def run(section, variant, step, leak, plots):
    mesh, depth, inlet, exit_, vents, walls = duct(section, variant, step, leak)
    vel, pre, u, p, q_exit, q_leak, steps, residual = solve_flow(
        mesh, depth, inlet, exit_, vents, walls, section, grille=variant == "sealed")
    t, ttp, heat_err = solve_heat(mesh, depth, vel, pre, u, q_exit)

    def mean_pressure(facets):
        fb = surface(mesh, facets, SCALAR)
        return (fb.interpolate(p) * fb.dx).sum() / fb.dx.sum()

    fan_area = 2.0 * np.pi * 0.018**2
    entry_pa = (0.15 if variant != "open" else 0.50) * 0.5 * RHO * (FLOW / fan_area) ** 2
    dp = mean_pressure(inlet) - mean_pressure(exit_) + entry_pa
    wind = vel.interpolate(u)
    omega = wind.grad[1, 0] - wind.grad[0, 1]
    region = (vel.global_coordinates()[0] > 0.235) & (vel.global_coordinates()[0] < 0.313)
    rms = np.sqrt((omega**2 * region * vel.dx).sum() / (region * vel.dx).sum())

    # Spatial samples of the homogenized core at the 43 nominal channel centers
    n_ch = N_FIN_DEFAULT - 1
    ymin, ymax = (13.8, 93.8) if section == "XY" else (BOTTOM, TOP)
    span = ymin + (ymax - ymin) * (np.arange(n_ch) + 0.5) / n_ch
    prof_in = -vel.interpolator(u)(np.array([np.full_like(span, 232.0), span]) * 1e-3)[0]
    prof_mid = -vel.interpolator(u)(np.array([np.full_like(span, 147.0), span]) * 1e-3)[0]
    cv_in = prof_in.std() / prof_in.mean()
    cv_mid = prof_mid.std() / prof_mid.mean()

    exit_nodes = pre.get_dofs(exit_).all()
    name = f"{section}_{variant}"
    print(f"{name}: {mesh.nelements} triangles, {steps} Newton steps, residual {residual:.2e}, "
          f"energy error {heat_err:.2e}\n"
          f"  core {q_exit/CFM:.2f} CFM, vent {q_leak/FLOW:.2%} of modeled inlet, "
          f"CV_in {cv_in:.2%}, CV_mid {cv_mid:.2%}, plenum vorticity RMS {rms:.0f} 1/s, dP {dp:.1f} Pa\n"
          f"  isothermal TTP estimate {ttp:.2f} C, peak exhaust {t[exit_nodes].max():.2f} C",
          flush=True)
    if variant != "open":
        available = 535.0 * (1.0 - (25.0 / 47.4) ** 1.65)
        print(f"  Mode B1 estimated fan margin at 25 CFM, full duty: {available - dp:+.1f} Pa")
    if plots and variant in ("open", "sealed"):
        vortex = pre.project(omega)
        render(plots / f"{name}.png", mesh, vel, u, p, t, vortex, name)
    return dict(rms=rms, dp=dp, cv_in=cv_in, cv_mid=cv_mid, ttp=ttp, residual=residual, heat_err=heat_err)


def render(path, mesh, vel, u, p, t, vortex, name):
    """Pillow field plots using corner samples on the structured FE grid."""
    from PIL import Image, ImageDraw, ImageFont
    from scipy.interpolate import RegularGridInterpolator

    ux, uy = u[vel.nodal_dofs]
    x, ix = np.unique(mesh.p[0] * 1e3, return_inverse=True)
    y, iy = np.unique(mesh.p[1] * 1e3, return_inverse=True)
    cells = np.zeros((len(y) - 1, len(x) - 1), dtype=bool)
    cells[iy[mesh.t].min(axis=0), ix[mesh.t].min(axis=0)] = True
    width, height = 2046, round(2046 * np.ptp(y) / np.ptp(x))
    gridx = np.linspace(x.min(), x.max(), width)
    gridy = np.linspace(y.max(), y.min(), height)
    rx, ry = np.meshgrid(gridx, gridy)
    good = cells[np.maximum(0, y.searchsorted(ry) - 1), np.maximum(0, x.searchsorted(rx) - 1)]

    def raster(field):
        values = np.zeros((len(y), len(x)))
        values[iy, ix] = field
        return RegularGridInterpolator((y, x), values)((ry, rx))

    def font(n):
        try:
            return ImageFont.truetype("DejaVuSans.ttf", n)
        except OSError:
            return ImageFont.load_default(size=n)

    vx, vy = raster(ux), raster(uy)
    speed = np.hypot(vx, vy)
    gap = height + 96
    sheet = Image.new("RGB", (width + 164, 4 * gap + 130), "#f8fafc")
    draw = ImageDraw.Draw(sheet)
    draw.text((76, 22), f"{name.replace('_', ' ')}    |    air travels right to left"
              f"    |    22 CFM, 45 C, 215 W, {N_FIN_DEFAULT}x{FIN_HEIGHT_MM:g} mm    |    2D model",
              font=font(32), fill="#112d46")
    colors = np.array([[19, 38, 74], [36, 90, 150], [24, 164, 161], [242, 207, 97], [207, 67, 41]])
    diverging = np.array([[18, 54, 126], [61, 144, 192], [245, 246, 245], [232, 123, 80], [152, 25, 50]])
    for i, (title, field, palette) in enumerate((
        ("Velocity magnitude and streamlines (m/s)", speed, colors),
        ("Static pressure (Pa)", raster(p), colors),
        ("Signed vorticity (1/s)", raster(vortex), diverging),
        ("Air temperature (C)", raster(t), colors),
    )):
        low, high = field[good].min(), field[good].max()
        if i == 2:
            high = np.percentile(np.abs(field[good]), 99)
            low = -high
        lo, top = 76, 128 + i * gap
        draw.text((lo, top - 42), title, font=font(24), fill="#17344c")
        scale = np.linspace(low, high, len(palette))

        def mapped(values):
            return np.stack([np.interp(values, scale, c) for c in palette.T], axis=-1).astype(np.uint8)

        pixels = mapped(field)
        pixels[~good] = (205, 215, 224)
        sheet.paste(Image.fromarray(pixels), (lo, top))
        legend = mapped(np.linspace(low, high, 380).reshape(1, -1))
        sheet.paste(Image.fromarray(legend).resize((380, 19)), (lo + width - 494, top - 32))
        draw.text((lo + width - 502, top - 36), f"{low:.1f}", anchor="rt", font=font(20), fill="#17344c")
        draw.text((lo + width - 104, top - 36), f"{high:.1f}", font=font(20), fill="#17344c")
        if i == 0:
            for start in np.linspace(3, height - 4, 17):
                xx, yy = float(width - 2), start
                line = []
                for _ in range(2 * width):
                    a, b = round(yy), round(xx)
                    if not (0 <= a < height and 0 <= b < width and good[a, b] and speed[a, b] > 0.02):
                        break
                    line.append((lo + xx, top + yy))
                    xx += vx[a, b] / speed[a, b]
                    yy -= vy[a, b] / speed[a, b]
                if len(line) > 2:
                    draw.line(line, fill="#ffffff", width=2)
        for ax in (0, 59, 147, 235, 313, 341):
            draw.text((lo + ax * 6, top + height + 5), f"{ax}", font=font(20), fill="#17344c", anchor="mt")
        for ay in (y.min(), y.max()):
            draw.text((lo - 8, top + height * (y.max() - ay) / np.ptp(y)), f"{ay:g}",
                      font=font(20), fill="#17344c", anchor="rm")
    draw.text((76, sheet.height - 46), "Axes in mm. Field scales local to panel. Vorticity clipped at P99. "
              "Gray denotes solids. THM-1 remains open.", font=font(21), fill="#334e63")
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-plots", action="store_true")
    parser.add_argument("--plots-dir", type=pathlib.Path,
                        default=pathlib.Path(tempfile.gettempdir()) / "tca4" / "fem_cfd")
    parser.add_argument("--step-mm", type=float, default=5.0, help="maximum axial mesh spacing")
    parser.add_argument("--leak-mm", type=float, default=6.0, help="two open-case slits, combined width in XY")
    parser.add_argument("--skip-stepped", action="store_true", help="skip stepped 90-deg reference comparison")
    args = parser.parse_args()
    if not (0 < args.leak_mm < 50 and args.step_mm > 0):
        parser.error("Use positive mesh spacing and leak width below 50 mm")
    plots = None if args.no_plots else args.plots_dir
    if plots:
        plots.mkdir(parents=True, exist_ok=True)
    print(f"[MODEL] Rev. 1.7 D-35: 22 CFM duct + 3 CFM bypass, 45 C, 215 W, "
          f"{N_FIN_DEFAULT} fins x {FIN_HEIGHT_MM:g} mm, pk={POCKET_FRAC_W_DEFAULT:g}, "
          f"laminar NU_core={NU_AIR:.2e} / plenum NU_T={NU_T:.1e}")
    print(f"Open reference: {args.leak_mm:g} mm total XY vent width ({args.leak_mm * FIN_HEIGHT_MM:g} mm2). "
          "Closed walls impose zero leakage.")
    variants = ("open", "sealed") if args.skip_stepped else ("open", "stepped", "sealed")
    for section in ("XY", "XZ"):
        res = {v: run(section, v, args.step_mm, args.leak_mm, plots) for v in variants}
        op, sd = res["open"], res["sealed"]
        print(f"{section} D-29 sealed vs open: vorticity {sd['rms']/op['rms'] - 1:+.1%}, "
              f"CV_mid {sd['cv_mid'] - op['cv_mid']:+.2%}, dP {sd['dp'] - op['dp']:+.1f} Pa, "
              f"TTP {sd['ttp'] - op['ttp']:+.2f} C")
        if "stepped" in res:
            st = res["stepped"]
            print(f"{section} D-29 tapered vs 90-deg stepped: vorticity {sd['rms']/st['rms'] - 1:+.1%}, "
                  f"CV_in {sd['cv_in'] - st['cv_in']:+.2%}, CV_mid {sd['cv_mid'] - st['cv_mid']:+.2%}, "
                  f"dP {sd['dp'] - st['dp']:+.1f} Pa, TTP {sd['ttp'] - st['ttp']:+.2f} C")
    print("THM-1 open. No 3D turbulence or case recirculation qualification.")


if __name__ == "__main__":
    main()
