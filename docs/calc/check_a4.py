#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks all numerical claims in DESIGN_SPEC.md and docs/toruscore_a4_spec.md (Rev. 1.0)."""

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

print("\n2. LPCAMM2 644-pin accounting (AXERA-TECH/a256s-docs)")
lpcamm2_pins = dict(VSYS_5V0=82, GND=453, SIGNALS_AND_REFS=105, NC=4)
print(f"  Pin breakdown: {lpcamm2_pins}, sum = {sum(lpcamm2_pins.values())}")
check("LPCAMM2 total pin count equals 644", sum(lpcamm2_pins.values()) == 644)

print("\n3. Microchip Switchtec PFX Gen 4 lane budget")
for name, total, up in (("PM40028B1-F3EI", 28, 8), ("PM40036B1-F3EI", 36, 16)):
    down_som = 4 * 4   # M0..M3 PHY0 x4 each
    down_aux = 4       # optional onboard M.2 2280 NVMe
    used = up + down_som + down_aux
    print(f"  {name}: {up} up + {down_som} SOM (4x4) + {down_aux} aux = {used}/{total} lanes")
    check(f"{name} lane budget fits exactly", used == total)

print("\n4. Split clock fanout and Gen 5 jitter budget (85 Ohm LP-HCSL)")
clk_a = 1 + 4 + 4 + 1 + 1  # Switchtec + M0(4) + M1(4) + M.2 aux + PCB-B feed
clk_b = 4 + 4              # M2(4) + M3(4)
jitter_rms = math.sqrt(80.0**2 + 25.0**2 + 25.0**2 + 30.0**2)
print(f"  PCB-A: {clk_a}/12 outputs used; PCB-B: {clk_b}/12 outputs used (BOM reuse)")
print(f"  Domain B cascaded jitter (<=80 fs XO -> U_CLK_A -> U_CLK_B): {jitter_rms:.1f} fs RMS (limit 150.0 fs)")
check("PCB-A fits 1:12 Gen 5 clock buffer", clk_a <= 12)
check("PCB-B fits 1:12 Gen 5 clock buffer with spares", clk_b <= 8 and clk_b < 12)
check("Split clock jitter passes PCIe Gen 5 (<= 150 fs RMS)", jitter_rms <= 150.0)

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

print("\n6. Megtron 6 HVLP insertion loss & via stub resonance (16 GHz / 8 GHz)")
loss_axlink_bridge = 7.0 + 3.0 + (60.0 * 0.045) + 2.4 + 1.4 + 1.2
loss_axlink_int2 = 7.0 + 3.0 + (60.0 * 0.045) + 2.4 + 1.2 + 1.2
loss_pcie_int1 = 4.5 + 2.5 + (155.0 * 0.025) + 0.8 + 0.8
c_mm_ns = 299.79
dk_m6 = 3.40
for label, stub_mm in (("L10/L8 max natural", 0.254), ("L10 PCB-A nom", 0.246)):
    f_unloaded = c_mm_ns / (4.0 * stub_mm * math.sqrt(dk_m6))
    f_loaded = f_unloaded * 0.90
    print(f"  {label:20s}: stub={stub_mm:.3f} mm, f_res={f_unloaded:.1f} GHz (loaded {f_loaded:.1f} GHz)")
    check(f"{label} loaded f_res >= 144 GHz", f_loaded >= 144.0)
print(f"  32 GT/s AXLink bridge SDD21 @ 16 GHz: -{loss_axlink_bridge:.1f} dB (margin +{28-loss_axlink_bridge:.1f} dB vs 28 dB C2C)")
print(f"  32 GT/s AXLink J_INT2 SDD21 @ 16 GHz: -{loss_axlink_int2:.1f} dB (margin +{28-loss_axlink_int2:.1f} dB vs 28 dB C2C)")
print(f"  16 GT/s PCIe G4 J_INT1 SDD21 @ 8 GHz: -{loss_pcie_int1:.1f} dB (margin +{28-loss_pcie_int1:.1f} dB vs 28 dB)")
check("Inter-card 32 GT/s loss <= 18.0 dB", loss_axlink_bridge <= 18.0)
check("Remediated J_INT2 32 GT/s loss <= 18.0 dB", loss_axlink_int2 <= 18.0)
check("Remediated J_INT1 16 GT/s loss <= 13.0 dB", loss_pcie_int1 <= 13.0)

print("\n7. Mechanical envelope (PCIe FHFL Dual-Slot CEM, remediated)")
x_sum = 65.0 + 78.0 + 6.0 + 78.0 + 85.0
y_sum = 12.0 + 78.0 + 21.15
som_to_soc = 1.69 + 1.60 + 2.00
som_to_ind = 1.69 + 1.60 + 4.84
pocket_depth = 3.80
pocket_clr = pocket_depth - (som_to_ind - som_to_soc)
z_heatsink = 17.80
z_backplate_b = 1.80
z_primary = 1.60 + som_to_soc + z_heatsink + som_to_soc + 1.60 + z_backplate_b
z_margin = 34.79 - z_primary
z_secondary = 2.50
print(f"  X = {x_sum:.2f} mm, Y = {y_sum:.2f} mm")
print(f"  Z_primary = {z_primary:.2f} mm (limit 34.79 mm, margin {z_margin:.2f} mm), Z_sec = {z_secondary:.2f} mm")
print(f"  Inductor pocket = {pocket_depth:.2f} mm over {som_to_ind-som_to_soc:.2f} mm step (clearance {pocket_clr:.2f} mm)")
print(f"  Inner channel between opposing pockets = {z_heatsink - 2*pocket_depth:.2f} mm")
check("X matches 312.00 mm FHFL", abs(x_sum - 312.00) < 1e-6)
check("Y matches 111.15 mm FHFL", abs(y_sum - 111.15) < 1e-6)
check("Z primary margin >= 1.40 mm below 34.79 mm CEM", z_margin >= 1.40)
check("Z secondary fits CEM (<= 2.67 mm)", z_secondary <= 2.67)
check("Inductor pocket clearance >= 0.90 mm", pocket_clr >= 0.90)
check("Bottom LPDDR5X (1.13 mm) clears socket height (1.69 mm)", 1.13 < 1.69)

print("\n8. Power corner (V_IN,min = 11.04 V, -8% CEM), PDN and thermal")
v_min = 11.04
p_som_cont, p_som_peak = 200.0, 300.0
eta_cont, eta_peak = 0.93, 0.92
p_aux_cont = p_som_cont / eta_cont + 12.0
p_aux_peak = p_som_peak / eta_peak + 16.0
i_aux_cont_min = p_aux_cont / v_min
i_aux_peak_min = p_aux_peak / v_min
p_pcbb_cont = (100.0 / eta_cont) + 8.0
p_pcbb_peak = (150.0 / eta_peak) + 8.3
i_pcbb_cont_min = p_pcbb_cont / v_min
i_pcbb_peak_min = p_pcbb_peak / v_min
z_target_mv_a = 50.0 / 15.0  # mOhm
rth_target = 0.115  # C/W with vapor chamber + 96 mm skived fins
t_ttp_est = 45.0 + 235.0 * rth_target  # simplified check
print(f"  AUX @ 11.04 V: {p_aux_cont:.1f} W ({i_aux_cont_min:.2f} A) cont, {p_aux_peak:.1f} W ({i_aux_peak_min:.2f} A) brief peak")
print(f"  PCB-B @ 11.04 V: {p_pcbb_cont:.1f} W ({i_pcbb_cont_min:.2f} A) cont, {p_pcbb_peak:.1f} W ({i_pcbb_peak_min:.2f} A) peak")
print(f"  VSYS_5V0 PDN Z_target (50 mV / 15 A) = {z_target_mv_a:.2f} mOhm")
print(f"  Thermal target R_th,sa <= {rth_target:.3f} C/W (base T_TTP ~ {t_ttp_est:.1f} C @ 45 C inlet, <= 80 C)")
check("AUX continuous load <= 80% of 300 W 12V-2x6", p_aux_cont <= 0.80 * 300.0)
check("PCB-B peak exceeds 15 A single TPS25982 (confirms >= 25 A eFuse upgrade)", i_pcbb_peak_min > 15.0)
check("6-pin 25.5 A J_PWR_INT covers PCB-B peak with <= 65% derating", i_pcbb_peak_min / 25.5 <= 0.65)
check("20 A PoL buck covers 15 A Axera requirement with margin", 20.0 >= 15.0 * 1.25)
check("VSYS_5V0 Z_target is 3.33 mOhm", abs(z_target_mv_a - 3.333) < 0.01)
check("Vapor chamber heatsink keeps T_TTP <= 75 C nominal @ 45 C", t_ttp_est <= 75.0)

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

print("\nALL CHECKS PASSED.")
