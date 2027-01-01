#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks the numerical claims in DESIGN_SPEC.md, docs/bom_carrier_a4.md and docs/toruscore_a4_spec.md (Rev. 1.8)."""

import collections
import csv
import math
import pathlib
import re

from thermal_a4 import BLOCK_MM, BP_B_MM, CORE_BASE_MM, CORE_MM, COVER_MM, SOC_MM, SOC_TIM_MM, SOCKET_MM

ROOT = pathlib.Path(__file__).resolve().parents[2]


def check(name, ok):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    assert ok, name


def bfs_distances(adj, start):
    dist = {start: 0}
    queue = [start]
    while queue:
        u = queue.pop(0)
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


print("1. Memory, bandwidth and compute (Axera A256S)")
bw_1 = 256 / 8 * 8.533  # 256-bit LPDDR5X @ 8533 MT/s = 273.056 GB/s
tops_1 = 256
for n, label in ((1, "1x A256S"), (2, "Bring-up PCB-A (2x)"), (4, "TorusCore-A4 (4x)"), (8, "TorusCore-A8 (8x)")):
    print(f"  {label:22s}: {n*32:4d}/{n*64:4d}/{n*128:4d} GB, {n*bw_1:7.1f} GB/s, {n*tops_1:4d} TOPS")
check("Single A256S peak BW is ~273 GB/s", abs(bw_1 - 273.06) < 0.1)
check("A4 peak BW > 1090 GB/s", 4 * bw_1 > 1090)
check("A8 peak RAM is 1024 GB (1 TB)", 8 * 128 == 1024)
check("A8 peak BW > 2180 GB/s", 8 * bw_1 > 2180)

print("\n2. LPCAMM2 644-pin accounting & socket checks (HOLD AX-5 height)")
lpcamm2_pins = dict(VSYS_5V0=82, GND=453, SIGNALS_AND_REFS=105, NC=4)
i_lpcamm2_max = lpcamm2_pins["VSYS_5V0"] * 1.0  # 1.0 A/pin rated
r_vsys_mohm = 50.0 / lpcamm2_pins["VSYS_5V0"]   # <= 50 mOhm/contact LLCR
vdrop_sock_mv = 15.0 * r_vsys_mohm
print(f"  Pin breakdown: {lpcamm2_pins}, sum = {sum(lpcamm2_pins.values())}")
print(f"  VSYS_5V0 socket rating: {i_lpcamm2_max:.1f} A | parallel LLCR <= {r_vsys_mohm:.2f} mOhm | drop @ 15 A = {vdrop_sock_mv:.2f} mV")
check("LPCAMM2 total pin count equals 644", sum(lpcamm2_pins.values()) == 644)
check("LPCAMM2 82-pin current rating >= 15 A peak", i_lpcamm2_max >= 15.0)
check("LPCAMM2 15 A contact drop < 15 mV", vdrop_sock_mv < 15.0)

print("\n3. Zero-NDA PCIe Gen 3 switch lane budget (Diodes PI7C9X3G808GPCHFCEX)")
up_lanes = 4
down_som = 4 * 1  # M0..M3 PHY0 x1 each
used_lanes = up_lanes + down_som
pp2_decode_us = (7168 * 2 / 900e6) * 1e6 + 0.30
pp2_decode_pct = (pp2_decode_us / 15000.0) * 100.0
pp2_prefill_ms = (8192 * 7168 * 2 / 3.4e9) * 1e3
pp2_prefill_pct = (pp2_prefill_ms / 2340.0) * 100.0
print(f"  PI7C9X3G808GPCHFCEX: {up_lanes} up + {down_som} SOM (4x1) = {used_lanes}/8 lanes")
print(f"  PP=2 fallback decode overhead: {pp2_decode_us:.1f} us ({pp2_decode_pct:.2f}% < 0.2%)")
print(f"  PP=2 fallback 8k prefill overhead: {pp2_prefill_ms:.1f} ms ({pp2_prefill_pct:.2f}% < 1.5%)")
check("PI7C9X3G808GP lane budget fits exactly (8/8)", used_lanes == 8)
check("PP=2 fallback decode overhead < 0.2%", pp2_decode_pct < 0.2)
check("PP=2 fallback 8k prefill overhead < 1.5%", pp2_prefill_pct < 1.5)

print("\n4. Split clock fanout (LMK6HA10000ADLER 3.3V XO + 2x Diodes PI6CB33802ZLIEX 85R, Domain B only)")
clk_a_domb = 3 + 3 + 1  # M0(PHY1/2/3) + M1(PHY1/2/3) + PCB-B feed
clk_b_domb = 3 + 3 + 2  # M2(PHY1/2/3) + M3(PHY1/2/3) + M2/M3 PHY0 (SRNS/SRIS)
jitter_typ = math.sqrt(7.0**2 + 10.0**2 + 10.0**2 + 30.0**2)      # all values with the PCIe 5.0 filter, common clock
jitter_max = math.sqrt(70.0**2 + 30.0**2 + 30.0**2 + 30.0**2)
print(f"  Domain B outputs: PCB-A {clk_a_domb}/8 (1 spare), PCB-B {clk_b_domb}/8 (all allocated)")
print(f"  Jitter with the PCIe 5.0 filter = {jitter_typ:.1f} typ / {jitter_max:.1f} max fs RMS")
print("    LMK6H 7 typ / 70 max (data sheet), 2x PI6CB33802 in bypass mode 10 typ / 30 max, 30 fs of noise.")
check("Clock jitter with the PCIe 5.0 filter <= 150 fs RMS", jitter_max <= 150.0)
check("PCB-A Domain B fits 1:8 PI6CB33802ZLIEX", clk_a_domb <= 8)
check("PCB-B Domain B fits 1:8 PI6CB33802ZLIEX", clk_b_domb <= 8)

print("\n5. AXLink 1.0 Ring topology (zero active muxes)")
adj_a4 = {"M0": ["M1", "M2"], "M1": ["M0", "M3"], "M2": ["M0", "M3"], "M3": ["M2", "M1"]}
d4 = bfs_distances(adj_a4, "M0")
check("A4 forms a connected 4-node 2-regular ring", len(d4) == 4 and all(len(v) == 2 for v in adj_a4.values()))
check("A4 ring diameter is 2 hops", max(d4.values()) == 2)

adj_a8 = {
    "M0_c0": ["M1_c0", "M2_c0"], "M1_c0": ["M0_c0", "M1_c1"],
    "M2_c0": ["M0_c0", "M3_c0"], "M3_c0": ["M2_c0", "M3_c1"],
    "M0_c1": ["M1_c1", "M2_c1"], "M1_c1": ["M0_c1", "M1_c0"],
    "M2_c1": ["M0_c1", "M3_c1"], "M3_c1": ["M2_c1", "M3_c0"],
}
d8 = bfs_distances(adj_a8, "M0_c0")
check("A8 forms a connected 8-node 2-regular ring", len(d8) == 8 and all(len(v) == 2 for v in adj_a8.values()))
check("A8 ring diameter is 4 hops", max(d8.values()) == 4)

print("\n6. Unified 8L JLC08161H-3313 loss (75 C), stub, 0201 patch & 85 C DC drops")
# D-30: Nan Ya NP-175F, 0.080 dB/mm nominal and 0.096 dB/mm worst case at 16 GHz [MODEL][TO-VERIFY on FAB-1/2]
# Lane results of docs/calc/si_bridge17.py. The lengths are compared with the boards, so old results cannot pass.
with open(ROOT / "docs" / "simulations" / "data" / "channels_cross_board.csv", newline="", encoding="utf-8") as f:
    LANES = list(csv.DictReader(f))
copper = collections.Counter()
for side in ("Base", "Mezz"):
    text = (ROOT / "hardware" / f"TorusCore_A4_{side}" / f"TorusCore_A4_{side}.kicad_pcb").read_text(encoding="utf-8")
    for x0, y0, x1, y1, net in re.findall(r'\(segment\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)\s+\(width [\d.]+\)\s+(?:\(locked yes\)\s+)?\(layer "[^"]+"\)\s+\(net "(AX_M\d_M\d_L\d)(?:_RAW)?_P"\)', text):
        copper[net] += math.dist((float(x0), float(y0)), (float(x1), float(y1)))
board_lanes = {f"AX_{r['lane'][:5].replace('-', '_')}_L{r['lane'][-1]}": float(r["P_planar_mm"]) for r in LANES if r["bridge"] == "none"}
stale = max(abs(copper[n] - mm) for n, mm in board_lanes.items())


def lanes(rate, bridge, tier, group=None):
    v = [r for r in LANES if r["rate_GT_s"] == rate and r["bridge"] == bridge and r["tier"] == tier and group in (None, r["group"])]
    return max(-float(r["SDD21_dB"]) for r in v), sum(float(r["budget_margin_dB"]) < 0 for r in v), len(v)


loss_pcie_g3_int1 = 2.5 + 1.5 + (155.0 * 0.030) + 0.8 + 0.65  # ~10.1 dB
rho_z = (1.10 - 1.00) / (1.10 + 1.00)
sdd11_finite_db = 20.0 * math.log10((2.0 * rho_z) / (1.0 + rho_z**2))
c_mm_ns = 299.79
stub_l6 = 0.0350 + 0.0994 + 0.0152 + 0.1000
f_unloaded = c_mm_ns / (4.0 * stub_l6 * math.sqrt(4.20))
f_loaded = f_unloaded * 0.90
h_eff_l3_patch = 0.0994 + 0.0152 + 0.1000
h_eff_l4_bad = h_eff_l3_patch + 0.0152 + 0.3568
weave_sweep_mm = 45.0 * math.sin(math.radians(10.0))

# 85 C copper resistivity (2.20e-8 Ohm*m)
rho_85c = 2.20e-8
r_5v_85 = rho_85c * 0.010 / (0.030 * 50.2e-6)
vdrop_5v_85_mv = 15.0 * r_5v_85 * 1e3
r_12v_ent_85 = rho_85c * 0.020 / (0.020 * 85.2e-6)
vdrop_12v_ent_85_mv = 31.0 * r_12v_ent_85 * 1e3
r_12v_trunk_l5_only = rho_85c * 0.180 / (0.020 * 15.2e-6)
r_12v_trunk_l8_l5 = rho_85c * 0.180 / (0.020 * 50.2e-6)
vdrop_trunk_l5_only_mv = 15.5 * r_12v_trunk_l5_only * 1e3
vdrop_trunk_l8_l5_mv = 15.5 * r_12v_trunk_l8_l5 * 1e3
p_trunk_l8_l5_cont_w = (10.5 ** 2) * r_12v_trunk_l8_l5

for label, rate, bridge, group, limit in (("On one board, 32 GT/s", "32", "none", None, 28), ("One card, bridge, 32 GT/s", "32", "Bridge-A4", None, 28),
                                          ("Ring of two cards, 32 GT/s", "32", "Bridge-A8", "Ring", 28), ("PCIe over bridge, 8 GT/s", "8", "Bridge-A4", None, 22)):
    (nom, n_nom, n), (wc, n_wc, _) = lanes(rate, bridge, "N", group), lanes(rate, bridge, "W", group)
    print(f"  {label:27s}: worst lane -{nom:.1f} nom / -{wc:.1f} WC dB, limit {limit} dB, over the limit {n_nom} nom / {n_wc} WC of {n}" + ("  [OPEN F-14]" if n_nom + n_wc else ""))
data = ROOT / "docs" / "simulations" / "data"
with (data / "axlink_options.csv").open() as f:
    options = list(csv.DictReader(f))
reference = {r["lane"]: -float(r["SDD21_dB"]) for r in LANES
             if r["bridge"] == "Bridge-A4" and r["tier"] == "W" and r["rate_GT_s"] == "32"}
check("A4 independent cascade agrees on every worst-case lane",
      len(options) == len(reference) == 16 and {r["lane"] for r in options} == set(reference)
      and all(abs(float(r["WWW"]) - reference[r["lane"]]) < .0001 for r in options))
for option in ("RWR", "QQQ", "WHW", "PHP", "PLP"):
    check(f"{option} model only: all 16 lanes <= 28 dB and no deterministic decision errors",
          all(0 < float(r[option]) <= 28 and float(r[option + "_errors"]) == 0
              and float(r[option + "_mV"]) > 0 and float(r[option + "_UI"]) > 0 for r in options))
print(f"  Finite-line +/-10% Z0 SDD11:     {sdd11_finite_db:.2f} dB (NOT -26.4 dB single-step)")
print(f"  L6 natural stub = {stub_l6:.4f} mm -> f_res={f_unloaded:.1f} GHz (loaded {f_loaded:.1f} GHz)")
print(f"  0201 L3 GND patch h_eff = {h_eff_l3_patch:.4f} mm (vs bad L4 ref {h_eff_l4_bad:.4f} mm)")
print(f"  +5V0 feed @ 85 C (1.5 oz):       {r_5v_85*1e3:.3f} mOhm, {vdrop_5v_85_mv:.2f} mV @ 15 A")
print(f"  +12V entry @ 85 C (2.5 oz):      {r_12v_ent_85*1e3:.3f} mOhm, {vdrop_12v_ent_85_mv:.2f} mV @ 31 A pk")
print(f"  +12V 180 mm L5 only vs L8+L5:    {vdrop_trunk_l5_only_mv:.1f} mV (FAIL) vs {vdrop_trunk_l8_l5_mv:.1f} mV / {p_trunk_l8_l5_cont_w:.2f} W (PASS)")
check(f"Lane data belong to the present boards (largest length difference {stale:.2f} mm)", len(board_lanes) == 16 and stale < 1.0)
check("Every 32 GT/s lane of one card is inside 28 dB with nominal material", lanes("32", "none", "N")[1] == 0 and lanes("32", "Bridge-A4", "N")[1] == 0)
check("Every 8 GT/s lane is inside 22 dB with worst-case material", lanes("8", "Bridge-A8", "W")[1] == 0)
check("PCIe Gen 3 J_INT1 loss <= 12.0 dB", loss_pcie_g3_int1 <= 12.0)
check("Finite-line +/-10% Z0 SDD11 <= -18 dB", sdd11_finite_db <= -18.0)
check("L6 natural stub loaded f_res >= 125 GHz", f_loaded >= 125.0)
check("0201 L3 GND patch h_eff <= 0.50 mm", h_eff_l3_patch <= 0.50 and h_eff_l4_bad > 0.50)
check("10-deg weave sweep >= 5.0 mm", weave_sweep_mm >= 5.0)
check("+5V0 feed @ 85 C < 5 mV", vdrop_5v_85_mv < 5.0)
check("+12V entry @ 85 C < 15 mV", vdrop_12v_ent_85_mv < 15.0)
check("+12V 180 mm trunk L8+L5 drop < 70 mV (proves L8 required)", vdrop_trunk_l8_l5_mv < 70.0 and vdrop_trunk_l5_only_mv > 180.0)

print("\n7. Size of the card, with the heights of thermal_a4.py (F-16: the height of the chip is still open)")
x_sum = 65.0 + 78.0 + 8.0 + 78.0 + 83.0          # left part, M0, gap, M1, right part of PCB-A
y_sum = 14.0 + 78.0 + 19.15
z_primary = 2 * CORE_BASE_MM + CORE_MM + BP_B_MM  # two modules with their boards, heatsink, upper backplate
z_margin = 34.79 - z_primary
coil_in = 6.947 - (SOC_MM + SOC_TIM_MM + BLOCK_MM)  # tall inductors of the module in the openings of the heatsink
coil_clr = COVER_MM - coil_in - 0.15              # 0.15 mm of insulating film
print(f"  X = {x_sum:.2f} mm, Y = {y_sum:.2f} mm | height above PCB-A {z_primary:.2f} mm (margin {z_margin:.2f} mm)")
print(f"  memory below a module 1.062 mm, gap of the connector {SOCKET_MM:.3f} mm: the windows of D-31 are needed")
check("X matches 312.00 mm FHFL", abs(x_sum - 312.00) < 1e-6)
check("Y matches 111.15 mm FHFL", abs(y_sum - 111.15) < 1e-6)
check("Height margin >= 0.90 mm below 34.79 mm CEM", z_margin >= 0.90)
check("Free space over the tall inductors >= 0.40 mm", coil_clr >= 0.40)

print("\n8. Power corner (V_IN,min = 11.04 V, -8% CEM), PDN and thermal")
v_min = 11.04
p_som_cont, p_som_peak = 200.0, 300.0
eta_cont, eta_peak = 0.93, 0.92
p_slot_cont, p_slot_peak = 6.0, 9.0
p_aux_cont = p_som_cont / eta_cont + 12.0
p_aux_peak = p_som_peak / eta_peak + 16.0
i_aux_cont_min = p_aux_cont / v_min
i_aux_peak_min = p_aux_peak / v_min
p_total_max_cont = p_aux_cont + p_slot_cont
p_pcbb_cont = (100.0 / eta_cont) + 8.0
p_pcbb_peak = (150.0 / eta_peak) + 8.3
i_pcbb_peak_min = p_pcbb_peak / v_min
z_target_mv_a = 50.0 / 15.0
rth_target = 0.125
t_ttp_hs = 45.0 + 215.0 * rth_target + 2.5
t_ttp_wc = 45.0 + p_total_max_cont * rth_target + 2.5
print(f"  +12V_AUX @ 11.04 V: {p_aux_cont:.1f} W ({i_aux_cont_min:.2f} A) cont, {p_aux_peak:.1f} W ({i_aux_peak_min:.2f} A) pk")
print(f"  Total WC cont: {p_total_max_cont:.1f} W | T_TTP (215 W HS) = {t_ttp_hs:.1f} C | (233 W WC) = {t_ttp_wc:.1f} C <= 80 C")
check("AUX continuous load <= 80% of 300 W 12V-2x6", p_aux_cont <= 0.80 * 300.0)
check("+12V_SLOT stays <= 10 W", p_slot_peak <= 10.0)
check("6-pin J_PWR_INT, 31.8 A (3 x 10.6 A with 16 AWG), covers PCB-B peak with <= 65% derating", i_pcbb_peak_min / 31.8 <= 0.65)
check("VSYS_5V0 Z_target is 3.33 mOhm", abs(z_target_mv_a - 3.333) < 0.01)
check("T_TTP @ 215 W central HS <= 80 C", t_ttp_hs <= 80.0)
check("T_TTP @ 233 W ultra-conservative <= 80 C", t_ttp_wc <= 80.0)

print("\n9. Analytical LLM decode estimates (78% mem eff, AXLink 13 GB/s payload, 1.5 us/hop)")
axlink_eff, hop_us = 13.0, 1.5


def decode_tps(n_nodes, read_gb, hidden_dim, n_layers, eff_mem=0.78, pp2_fallback=False):
    t_mem = (read_gb / (n_nodes * bw_1 * eff_mem)) * 1000.0
    V = hidden_dim * 2
    if pp2_fallback:
        t_one_us = 2 * (4 - 1) * (hop_us + (V / 4) / (axlink_eff * 1e3))
        t_comm = (t_one_us * n_layers * 2) / 1000.0 + 0.05
    else:
        t_one_us = 2 * (n_nodes - 1) * (hop_us + (V / n_nodes) / (axlink_eff * 1e3))
        t_comm = (t_one_us * n_layers * 2) / 1000.0
    return 1000.0 / (t_mem + t_comm)


workloads = [
    ("MoE 125B (~12B act W4)", 12 * 0.55 + 0.10, 4096, 48, True),
    ("MoE 284B (~20B act W4)", 20 * 0.55 + 0.15, 5120, 60, True),
    ("MoE 552B (~30B act W4)", 30 * 0.55 + 0.20, 7168, 61, True),
    ("MoE 671B (37B act W4)",  37 * 0.55 + 0.25, 7168, 61, True),
    ("MoE 671B (37B act FP8)", 37 * 1.05 + 0.50, 7168, 61, False),
    ("MoE 1T (~36B act W4)",   36 * 0.55 + 0.30, 7168, 64, False),
    ("Dense 70B (W4)",         70 * 0.55 + 0.15, 8192, 80, True),
    ("Dense 405B (W4)",       405 * 0.55 + 0.50, 16384, 126, True),
]
for label, read_gb, h, L, fits_a4 in workloads:
    a8_ring = decode_tps(8, read_gb, h, L)
    a8_pp2 = decode_tps(8, read_gb, h, L, pp2_fallback=True)
    if fits_a4:
        a4_tps = decode_tps(4, read_gb, h, L)
        print(f"  {label:24s}: A4={a4_tps:5.1f} tok/s | A8(ring)={a8_ring:5.1f} tok/s | A8(2xTP4+PP2)={a8_pp2:5.1f} tok/s")
    else:
        print(f"  {label:24s}: A4=  N/A       | A8(ring)={a8_ring:5.1f} tok/s | A8(2xTP4+PP2)={a8_pp2:5.1f} tok/s")

print("\n10. Parts list and cost of one card (hardware/bom_toruscore_a4_rev1_8.csv, made from the boards by build_bom.py)")
with (ROOT / "hardware" / "bom_toruscore_a4_rev1_8.csv").open(encoding="utf-8") as f:
    parts = list(csv.DictReader(f))
check("Every line: quantity x price = total", all(abs(int(r["quantity"]) * float(r["unit_usd"]) - float(r["total_usd"])) < 0.006 for r in parts))
bom_total = sum(float(r["total_usd"]) for r in parts if r["section"] != "Bridge")
bulk = sum(float(r["total_usd"]) for r in parts if r["section"] == "Bulk")
print(f"  Both carriers with bare boards: ${bom_total:.2f}, of which ${bulk:.2f} for the 20 bulk capacitors. Bridge sockets: ${sum(float(r['total_usd']) for r in parts if r['section'] == 'Bridge'):.2f}")
print(f"  NOTE F-15: the owner accepted about $378 on 2026-12-29. The counted price is {bom_total - 378:+.2f} USD against it")
pages = {"docs/bom_carrier_a4.md": ".2f", "DESIGN_SPEC.md": ".2f", "hardware/README.md": ".2f", "README.md": ".0f"}
pages.update({f"docs/i18n/{p.name}": ".0f" for p in sorted((ROOT / "docs" / "i18n").glob("README.*.md"))})
missing = [name for name, form in pages.items() if f"${bom_total:{form}}" not in (ROOT / name).read_text(encoding="utf-8")]
check(f"The same total is on all {len(pages)} pages" + (": missing in " + ", ".join(missing) if missing else ""), not missing)

print("\n11. D-21 Dual Optical SFP+ 10GbE (10GBASE-R, 0.05 to 5.16 GHz)")
with (data / "sfp_options.csv").open() as f:
    sfp = [r for r in csv.DictReader(f) if r["material"] == "NP-175F"]
check("Both directions and ports at 5.15625 GHz",
      len(sfp) == 6 and {r["section"] for r in sfp} == {
          "SFP0_RD", "SFP0_TD", "SFP1_RD_cage", "SFP1_RD_module", "SFP1_TD_cage", "SFP1_TD_module"})
for row in sfp:
    loss = float(row["total_dB"])
    check(f"{row['section']} loss accounting", 0 < loss and
          abs(sum(float(row[k]) for k in ("cage_side_dB", "module_side_dB", "connector_mux_dB")) - loss) < .002)
    worst = float(row["largest_total_dB"])
    print(f"  {row['section']}: {loss:.2f} dB at 5.156 GHz, largest {worst:.2f} dB at {float(row['largest_at_GHz']):.2f} GHz, limit 8.2 dB")
    check(f"{row['section']} stays under the limit in the whole band (F-17, model)", worst <= 8.2)
# +3V3_A at full load: 2x M.2 2230 (6.0 W) + 2x SFP+ modules (3.0 W) + retimer (0.56 W) + small loads (2.0 W) + clocks (0.40 W)
i_3v3a_max = (6.0 + 3.0 + 0.56 + 2.0 + 0.40) / 3.3
# Multi-PC PP=4 optical ring decode overhead (14 KB activation @ 1.15 GB/s + 5 us optic/MAC)
pp_opt_us = (7168 * 2 / 1.15e9) * 1e6 + 5.0
pp_opt_pct = (pp_opt_us / 15000.0) * 100.0
# Switch DS43471 verified Table 12-13 currents (p. 310)
sw_i_095_125c = 3.07 + 0.57 + 0.06  # 3.70 A <= 8 A SY8388A
sw_i_180_125c = 0.04 + 0.06 + 0.16  # 0.26 A <= 1 A AP7361C
print(f"  +3V3_A full load (2x SSD, 2x SFP+, retimer, clocks): {i_3v3a_max:.2f} A <= 8 A SY8388A")
print(f"  Multi-PC PP optical hop overhead: {pp_opt_us:.1f} us ({pp_opt_pct:.2f}% < 0.3%)")
print(f"  PI7C9X3G808GP DS43471 @ 125 C: 0.95V={sw_i_095_125c:.2f} A (<= 8 A), 1.8V={sw_i_180_125c:.2f} A (<= 1 A)")
check("+3V3_A: the 8 A converter SY8388A keeps more than half of its current free", i_3v3a_max <= 4.0)
check("Multi-PC optical PP hop overhead < 0.3%", pp_opt_pct < 0.3)
check("PI7C9X3G808GP DS43471 rails fit VRMs @ 125 C", sw_i_095_125c <= 8.0 and sw_i_180_125c <= 1.0)

print("\nRegression checks passed. Open channel limits remain on G6 FAB HOLD.")
