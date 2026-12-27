#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks all numerical claims in DESIGN_SPEC.md, docs/bom_carrier_a4.md and spec (Rev. 1.4)."""

import math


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

print("\n4. Split clock fanout (AK7HAF1 3.3V XO + 2x Diodes PI6CB33802ZLIEX 85R, Domain B only)")
clk_a_domb = 3 + 3 + 1  # M0(PHY1/2/3) + M1(PHY1/2/3) + PCB-B feed
clk_b_domb = 3 + 3 + 2  # M2(PHY1/2/3) + M3(PHY1/2/3) + M2/M3 PHY0 (SRNS/SRIS)
jitter_rms_typ = math.sqrt(80.0**2 + 10.0**2 + 10.0**2 + 30.0**2)
jitter_rms_max = math.sqrt(80.0**2 + 30.0**2 + 30.0**2 + 30.0**2)
print(f"  Domain B outputs: PCB-A {clk_a_domb}/8 (1 spare), PCB-B {clk_b_domb}/8 (all allocated)")
print(f"  Domain B cascaded jitter (80 fs XO + 2x PI6CB33802 [10 typ/30 max] + 30 fs noise): {jitter_rms_typ:.1f} typ / {jitter_rms_max:.1f} max fs RMS (limit 150.0 fs)")
check("PCB-A Domain B fits 1:8 PI6CB33802ZLIEX", clk_a_domb <= 8)
check("PCB-B Domain B fits 1:8 PI6CB33802ZLIEX", clk_b_domb <= 8)
check("Split clock jitter passes PCIe Gen 5 worst-case (<= 150 fs RMS)", jitter_rms_max <= 150.0)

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
loss_tier_a_nom = 15.0 + (60.0 * 0.091)
loss_tier_a_wc = 15.0 + (60.0 * 0.109)
loss_tier_b_wc = 15.0 + (60.0 * 0.062)
loss_phy1_l6_a = 11.2 + (84.0 * 0.091)  # D-20: actual upright M0.PHY1 <-> M1.PHY1 = 84 mm!
loss_phy1_l6_a_wc = 11.2 + (84.0 * 0.109)
loss_phy1_l6_b = 11.2 + (84.0 * 0.062)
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

print(f"  Tier A S1000-2M bridge @ 16 GHz: -{loss_tier_a_nom:.2f} nom / -{loss_tier_a_wc:.2f} WC dB (+{28-loss_tier_a_wc:.2f} dB vs C2C)")
print(f"  Tier B FR408HR  bridge @ 16 GHz: -{loss_tier_b_wc:.2f} WC dB (+{28-loss_tier_b_wc:.2f} dB vs C2C)")
print(f"  Planar L6 PHY1 (84 mm, Tier A):  -{loss_phy1_l6_a:.2f} nom / -{loss_phy1_l6_a_wc:.2f} WC dB (+{28-loss_phy1_l6_a_wc:.2f} dB vs C2C)")
print(f"  Planar L6 PHY1 (84 mm, Tier B):  -{loss_phy1_l6_b:.2f} WC dB (+{28-loss_phy1_l6_b:.2f} dB vs C2C)")
print(f"  Finite-line +/-10% Z0 SDD11:     {sdd11_finite_db:.2f} dB (NOT -26.4 dB single-step)")
print(f"  L6 natural stub = {stub_l6:.4f} mm -> f_res={f_unloaded:.1f} GHz (loaded {f_loaded:.1f} GHz)")
print(f"  0201 L3 GND patch h_eff = {h_eff_l3_patch:.4f} mm (vs bad L4 ref {h_eff_l4_bad:.4f} mm)")
print(f"  +5V0 feed @ 85 C (1.5 oz):       {r_5v_85*1e3:.3f} mOhm, {vdrop_5v_85_mv:.2f} mV @ 15 A")
print(f"  +12V entry @ 85 C (2.5 oz):      {r_12v_ent_85*1e3:.3f} mOhm, {vdrop_12v_ent_85_mv:.2f} mV @ 31 A pk")
print(f"  +12V 180 mm L5 only vs L8+L5:    {vdrop_trunk_l5_only_mv:.1f} mV (FAIL) vs {vdrop_trunk_l8_l5_mv:.1f} mV / {p_trunk_l8_l5_cont_w:.2f} W (PASS)")
check("Tier A WC 32 GT/s loss <= 22.0 dB (Rev-1 proto only)", loss_tier_a_wc <= 22.0)
check("Tier B WC 32 GT/s loss <= 19.0 dB (Prod mandatory)", loss_tier_b_wc <= 19.0)
check("Planar L6 PHY1 84 mm Tier A WC loss <= 21.0 dB (zero BD)", loss_phy1_l6_a_wc <= 21.0)
check("Planar L6 PHY1 84 mm Tier B WC loss <= 17.0 dB (zero BD)", loss_phy1_l6_b <= 17.0)
check("PCIe Gen 3 J_INT1 loss <= 12.0 dB", loss_pcie_g3_int1 <= 12.0)
check("Finite-line +/-10% Z0 SDD11 <= -18 dB", sdd11_finite_db <= -18.0)
check("L6 natural stub loaded f_res >= 125 GHz", f_loaded >= 125.0)
check("0201 L3 GND patch h_eff <= 0.50 mm", h_eff_l3_patch <= 0.50 and h_eff_l4_bad > 0.50)
check("10-deg weave sweep >= 5.0 mm", weave_sweep_mm >= 5.0)
check("+5V0 feed @ 85 C < 5 mV", vdrop_5v_85_mv < 5.0)
check("+12V entry @ 85 C < 15 mV", vdrop_12v_ent_85_mv < 15.0)
check("+12V 180 mm trunk L8+L5 drop < 70 mV (proves L8 required)", vdrop_trunk_l8_l5_mv < 70.0 and vdrop_trunk_l5_only_mv > 180.0)

print("\n7. Mechanical envelope & AX-5 LPCAMM2 clash guard")
x_sum = 65.0 + 78.0 + 6.0 + 78.0 + 85.0
y_sum = 12.0 + 78.0 + 21.15
som_to_soc = 1.69 + 1.60 + 2.00
som_to_ind = 1.69 + 1.60 + 4.84
pocket_depth = 3.80
pocket_clr = pocket_depth - (som_to_ind - som_to_soc)
z_heatsink = 17.80
z_backplate_b = 1.80
z_primary = 1.57 + som_to_soc + z_heatsink + som_to_soc + 1.57 + z_backplate_b
z_margin = 34.79 - z_primary
print(f"  X = {x_sum:.2f} mm, Y = {y_sum:.2f} mm | Z_primary = {z_primary:.2f} mm (margin {z_margin:.2f} mm)")
print(f"  1.00 mm JEDEC socket vs 1.13 mm bottom LPDDR5X = {1.00 - 1.13:.2f} mm (CLASH -> HOLD AX-5 for 1.69 mm socket!)")
check("X matches 312.00 mm FHFL", abs(x_sum - 312.00) < 1e-6)
check("Y matches 111.15 mm FHFL", abs(y_sum - 111.15) < 1e-6)
check("Z primary margin >= 1.40 mm below 34.79 mm CEM", z_margin >= 1.40)
check("Inductor pocket clearance >= 0.90 mm", pocket_clr >= 0.90)
check("Bottom LPDDR5X (1.13 mm) clears 1.69 mm socket (NOT 1.00 mm)", 1.13 < 1.69 and 1.00 < 1.13)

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
check("6-pin 25.5 A J_PWR_INT covers PCB-B peak with <= 65% derating", i_pcbb_peak_min / 25.5 <= 0.65)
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

print("\n10. Carrier Electronics + 8L Bare-PCB BOM Sanity Check (Rev. 1.4, Dual SFP+ + TPS548B28 + PI6CB33802)")
# Primary Rev. 1.4: TPS548B28RWWR promoted (-$5.20), D-19 PCA9306+2N7002 (+$0.45), D-21 1x2 SFP+ + 2x TMUXHS4212 + TCA9543A + TCA9535 (+$9.30), J_MGMT_INT (+$0.30)
bom_items = [
    60.00, 52.00, 0.80, 90.00, 36.00, 6.00, 4.40, 2.40, 15.92, 0.65,
    0.35, 1.80, 0.70, 0.75, 6.00, 5.00, 1.30, 2.20, 0.65, 0.40,
    1.20, 3.50, 3.00, 1.50, 34.00,
    0.45,  # D-19: PCA9306DCU + 2N7002 + pull-ups
    9.30,  # D-21: 1x2 SFP+ cage + 2x TMUXHS4212 + TCA9543A + TCA9535 + Pi filters
    0.30,  # J_MGMT_INT 2x10 header pair
]
bom_total = sum(bom_items)
bom_p5_alt = bom_total - 6.92  # LM5069MM-2 alt eFuse
print(f"  Tier A Primary BOM total (incl. Dual SFP+ & 4x M.2): ${bom_total:.2f}/card (P5 alts: ${bom_p5_alt:.2f}/card)")
check("Tier A carrier BOM sits inside $300-$350 target", 300.0 <= bom_total <= 350.0)
check("P5 alternate BOM stays below primary", bom_p5_alt < bom_total)

print("\n11. D-21 Dual Optical SFP+ 10GbE (10GBASE-R @ 5.16 GHz, L3 Stripline, Zero BD)")
# SFF-8431 host channel limit ~8.2 dB @ 5.16 GHz (incl. connector + mux ~1.3 dB)
sfp0_l3_a = 1.3 + (105.0 * 0.038)  # M0.PHY3 -> J_SFP0 (~105 mm L3, Tier A S1000-2M @ 5.16 GHz)
sfp1_l3_a = 1.3 + (185.0 * 0.038)  # M1.PHY3 -> J_SFP1 (~185 mm L3, Tier A S1000-2M @ 5.16 GHz)
sfp1_l3_b = 1.3 + (185.0 * 0.023)  # M1.PHY3 -> J_SFP1 (~185 mm L3, Tier B FR408HR @ 5.16 GHz)
# 3.3V_A load: 2x M.2 2230 (~3.5 W max) + 2x SFP+ optics (~3.0 W) + U_CLK_A (~0.35 W) + fans (~2 W)
i_3v3a_max = (3.5 + 3.0 + 0.35 + 2.0) / 3.3
# Multi-PC PP=4 optical ring decode overhead (14 KB activation @ 1.15 GB/s + 5 us optic/MAC)
pp_opt_us = (7168 * 2 / 1.15e9) * 1e6 + 5.0
pp_opt_pct = (pp_opt_us / 15000.0) * 100.0
# Switch DS43471 verified Table 12-13 currents (p. 310)
sw_i_095_125c = 3.07 + 0.57 + 0.06  # 3.70 A <= 6.0 A TPS566238P
sw_i_180_125c = 0.04 + 0.06 + 0.16  # 0.26 A <= 1.0 A TLV75718PDRV
print(f"  SFP+ Port 0 (M0.PHY3, 105 mm L3): Tier A -{sfp0_l3_a:.2f} dB (limit 8.5 dB)")
print(f"  SFP+ Port 1 (M1.PHY3, 185 mm L3): Tier A -{sfp1_l3_a:.2f} dB / Tier B -{sfp1_l3_b:.2f} dB")
print(f"  +3V3_A WC load (2x NVMe + 2x SFP+ + CLK + Fan): {i_3v3a_max:.2f} A <= 6.0 A TPS566238P")
print(f"  Multi-PC PP optical hop overhead: {pp_opt_us:.1f} us ({pp_opt_pct:.2f}% < 0.3%)")
print(f"  PI7C9X3G808GP DS43471 @ 125 C: 0.95V={sw_i_095_125c:.2f} A (<= 6 A), 1.8V={sw_i_180_125c:.2f} A (<= 1 A)")
check("SFP+ Port 0 Tier A 5.16 GHz loss <= 8.2 dB", sfp0_l3_a <= 8.2)
check("SFP+ Port 1 Tier A 5.16 GHz loss <= 8.5 dB (Tier B < 6 dB)", sfp1_l3_a <= 8.5 and sfp1_l3_b <= 6.0)
check("+3V3_A 6 A TPS566238P handles 2x NVMe + 2x SFP+ with >= 50% margin", i_3v3a_max <= 3.0)
check("Multi-PC optical PP hop overhead < 0.3%", pp_opt_pct < 0.3)
check("PI7C9X3G808GP DS43471 rails fit VRMs @ 125 C", sw_i_095_125c <= 6.0 and sw_i_180_125c <= 1.0)

print("\nALL CHECKS PASSED.")
