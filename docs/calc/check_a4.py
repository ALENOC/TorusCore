#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks all numerical claims in docs/toruscore_a4_spec.md (Rev. 1.0). Analytical estimates only."""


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

print("\n4. Clock fanout budget (100 MHz HCSL PCIe Gen 5)")
clk_a = 1 + 4 + 4 + 1 + 1  # Switchtec + M0(4) + M1(4) + M.2 aux + PCB-B feed
clk_b = 4 + 4              # M2(4) + M3(4)
print(f"  PCB-A: {clk_a}/12 outputs used; PCB-B: {clk_b}/8 outputs used")
check("PCB-A fits 1:12 Gen 5 clock buffer", clk_a <= 12)
check("PCB-B fits 1:8 Gen 5 clock buffer", clk_b <= 8)

print("\n5. AXLink 1.0 Ring topology (zero active muxes)")
# Single card (TorusCore-A4 + TorusLoop-A4 closing M1 <-> M3)
adj_a4 = {
    "M0": ["M1", "M2"],
    "M1": ["M0", "M3"],
    "M2": ["M0", "M3"],
    "M3": ["M2", "M1"],
}
d4 = bfs_distances(adj_a4, "M0")
check("A4 forms a connected 4-node 2-regular ring", len(d4) == 4 and all(len(v) == 2 for v in adj_a4.values()))
check("A4 ring diameter is 2 hops", max(d4.values()) == 2)

# Dual card (TorusCore-A8 + TorusBridge-A8 linking M1_c0<->M1_c1 and M3_c0<->M3_c1)
adj_a8 = {
    "M0_c0": ["M1_c0", "M2_c0"],
    "M1_c0": ["M0_c0", "M1_c1"],
    "M2_c0": ["M0_c0", "M3_c0"],
    "M3_c0": ["M2_c0", "M3_c1"],
    "M0_c1": ["M1_c1", "M2_c1"],
    "M1_c1": ["M0_c1", "M1_c0"],
    "M2_c1": ["M0_c1", "M3_c1"],
    "M3_c1": ["M2_c1", "M3_c0"],
}
d8 = bfs_distances(adj_a8, "M0_c0")
check("A8 forms a connected 8-node 2-regular ring", len(d8) == 8 and all(len(v) == 2 for v in adj_a8.values()))
check("A8 ring diameter is 4 hops", max(d8.values()) == 4)

print("\n6. 32 GT/s (16 GHz Nyquist) insertion loss budget (worst-case inter-card link)")
loss_db = {
    "pkg_tx_rx": 7.0,
    "lpcamm2_2x": 3.0,
    "pcb_50mm_ull": 4.5,
    "mcio_2_mates": 2.0,
    "twinax_70mm": 1.2,
    "ac_cap_and_via": 0.8,
}
tot_loss = sum(loss_db.values())
print(f"  Estimated end-to-end loss @ 16 GHz: {tot_loss:.1f} dB (C2C 28 dB margin: {28-tot_loss:.1f} dB, PCIe5 36 dB margin: {36-tot_loss:.1f} dB)")
check("Worst-case 32 GT/s link stays well below 28 dB C2C budget", tot_loss <= 22.0)

print("\n7. Mechanical envelope (PCIe FHFL Dual-Slot CEM)")
x_sum = 65.0 + 78.0 + 6.0 + 78.0 + 85.0
y_sum = 12.0 + 78.0 + 21.15
som_to_soc = 1.69 + 1.60 + 2.00
som_to_ind = 1.69 + 1.60 + 4.84
z_primary = 1.60 + som_to_soc + 19.00 + som_to_soc + 1.60 + 2.00
z_secondary = 2.50
print(f"  X = {x_sum:.2f} mm, Y = {y_sum:.2f} mm, Z_primary = {z_primary:.2f} mm (limit 34.79 mm), Z_sec = {z_secondary:.2f} mm (limit 2.67 mm)")
print(f"  SOM height: to SoC = {som_to_soc:.2f} mm, to VRM inductors = {som_to_ind:.2f} mm (step = {som_to_ind - som_to_soc:.2f} mm)")
check("X matches 312.00 mm FHFL", abs(x_sum - 312.00) < 1e-6)
check("Y matches 111.15 mm FHFL", abs(y_sum - 111.15) < 1e-6)
check("Z primary fits Dual-Slot CEM (<= 34.79 mm)", z_primary <= 34.79)
check("Z secondary fits CEM (<= 2.67 mm)", z_secondary <= 2.67)
check("Bottom LPDDR5X (1.13 mm) clears socket height (1.69 mm)", 1.13 < 1.69)

print("\n8. Power and thermal budget (TorusCore-A4)")
p_som_cont = 4 * 50.0
buck_eff = 0.93
p_buck_loss = p_som_cont * (1.0 / buck_eff - 1.0)
p_nvme_fan = 12.0
p_aux_cont = p_som_cont + p_buck_loss + p_nvme_fan
p_slot_cont = 20.0  # PM40028 + clocks + MCU + optional M.2 aux
p_total_cont = p_aux_cont + p_slot_cont
i_5v_cont = 50.0 / 5.0
i_5v_req = 15.0
i_12v_pcbb_cont = (2 * 50.0 / buck_eff) / 12.0
i_12v_pcbb_peak = (2 * 75.0 / buck_eff) / 12.0
rth_45 = (80.0 - 45.0) / 235.0
rth_35 = (80.0 - 35.0) / 235.0
print(f"  AUX continuous = {p_aux_cont:.1f} W (limit 300 W), Slot = {p_slot_cont:.1f} W (limit 66 W), Total = {p_total_cont:.1f} W")
print(f"  Per-SOM 5 V: {i_5v_cont:.1f} A cont, {i_5v_req:.1f} A req (20 A buck); PCB-B 12 V feed: {i_12v_pcbb_cont:.1f} A cont, {i_12v_pcbb_peak:.1f} A peak")
print(f"  Thermal target R_th,sa (235 W, T_TTP <= 80 C): <= {rth_45:.3f} C/W @ 45 C, <= {rth_35:.3f} C/W @ 35 C")
check("20 A PoL buck covers 15 A Axera requirement with margin", 20.0 >= i_5v_req * 1.25)
check("AUX continuous load <= 80% of 300 W 12V-2x6", p_aux_cont <= 0.80 * 300.0)
check("Slot load well under 66 W PCIe x16 12 V limit", p_slot_cont <= 35.0)
check("PCB-B 12 V internal cable rated 20 A covers peak load", i_12v_pcbb_peak <= 16.0)

print("\n9. Analytical LLM decode estimates (75-80% mem eff, AXLink 13 GB/s payload, 1.5 us/hop)")
axlink_eff = 13.0  # GB/s payload per x4 link
hop_us = 1.5


def decode_tps(n_nodes, read_gb, hidden_dim, n_layers, eff_mem=0.78, pp2_fallback=False):
    t_mem = (read_gb / (n_nodes * bw_1 * eff_mem)) * 1000.0
    V = hidden_dim * 2
    if pp2_fallback:
        # 2 cards x TP=4 AXLink ring + 2 PCIe pipeline transfers (~25 us each)
        t_one_us = 2 * (4 - 1) * (hop_us + (V / 4) / (axlink_eff * 1e3))
        t_comm = (t_one_us * n_layers * 2) / 1000.0 + 0.05
    else:
        t_one_us = 2 * (n_nodes - 1) * (hop_us + (V / n_nodes) / (axlink_eff * 1e3))
        t_comm = (t_one_us * n_layers * 2) / 1000.0
    return 1000.0 / (t_mem + t_comm), t_mem, t_comm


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
    a8_ring, _, _ = decode_tps(8, read_gb, h, L)
    a8_pp2, _, _ = decode_tps(8, read_gb, h, L, pp2_fallback=True)
    if fits_a4:
        a4_tps, _, _ = decode_tps(4, read_gb, h, L)
        print(f"  {label:24s}: A4={a4_tps:5.1f} tok/s | A8(ring)={a8_ring:5.1f} tok/s | A8(2xTP4+PP2)={a8_pp2:5.1f} tok/s")
    else:
        print(f"  {label:24s}: A4=  N/A       | A8(ring)={a8_ring:5.1f} tok/s | A8(2xTP4+PP2)={a8_pp2:5.1f} tok/s")

print("\nALL CHECKS PASSED.")
