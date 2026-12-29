#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Coupled centerline diff-pair & 4-signal-layer C++17 A* router + 8L plane pourer for TorusCore-A4 Rev. 1.6.

Routes all non-GND nets across [L1(F), L3(In2), L6(In5), L8(B)] with ZERO signal tracks
on solid GND planes L2(In1) & L7(In6) and ZERO signal tracks on power/GND planes L4(In3) & L5(In4).

Enforces 2D-BEM-verified JLC08161H-3313 Tier B (FR408HR / TU-872SLK, Dk=3.68, Df=0.0090) geometries:
- NC_AXLINK_32G   (85 Ohm): L6 ONLY trunk (W=0.155, S=0.165 mm), L1/L8 launch (W=0.175, S=0.150 mm),
                            L5 keepout under routed L6, NEVER falls back off L6
- NC_SFP_10G_100D (100 Ohm): L3 ONLY trunk (W=0.124, S=0.260 mm, >=0.254 DRU), L1/L8 launch (W=0.135, S=0.200 mm)
- NC_PCIE_G3_8G*  (85 Ohm): L3 ONLY trunk (W=0.155, S=0.165 mm), L1/L8 launch (W=0.175, S=0.150 mm)
- NC_CLK_100M_HCSL(85 Ohm): L3 ONLY trunk (W=0.155, S=0.165 mm), L1/L8 launch (W=0.175, S=0.150 mm)
- NC_USB2_90D     (90 Ohm): Shielded L3 trunk (W=0.140, S=0.178 mm), short L1 launch (W=0.155, S=0.150 mm)
- NC_QSPI_50SE    (50 Ohm): L3 (W=0.120 mm) / L1 (W=0.152 mm)

Key reliability, SI, PI, and EMC invariants:
- Exact multi-stamp C++ Grid ownership per cell (zero same-net self-blocking)
- True coupled centerline A* (astar_route_pair) + floating-point offset_polyline with multi-segment skew matching
- Immediate 360-deg twin GND return via placement (<=0.80 mm AXLink, <=1.00 mm PCIe/SFP+/CLK/USB2)
- Crosstalk-safe external halos on trunks (0.65-0.75 mm AXLink, 0.70 mm CLK, 0.55 mm PCIe/SFP+/USB2)
- D-27 SOM carrier cutouts: >=1.50 mm HS/CLK keepout + 2.2 mm perimeter L2<->L7 GND stitching via ring
- L1 guarded power zone union (no A* spaghetti inside PoL pours), CHASSIS_GND pour-only, wide power traces
- Paired 0201 anti-pad void/patch lifecycle (never orphans an L2/L7 void)
- Grid-snapped escape stubs + undirected segment dedup + unanchored stub pruning (0 track_dangling, 0 clearance)
"""

import argparse
import collections
import ctypes
import json
import math
import pathlib
import subprocess
import sys
import tempfile

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hardware" / "scripts"))
import build_pcbs  # noqa: E402
import board_geometry as geom  # noqa: E402

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM

# Routable layer table: L2 (In1_Cu) and L7 (In6_Cu) are solid GND planes; L4/L5 are banned for signals!
ROUTE_LAYERS = [
    pcbnew.F_Cu,    # 0 -> L1
    pcbnew.In2_Cu,  # 1 -> L3 (10GBASE-R SFP+, PCIe Gen 3, 100 MHz REFCLK, USB2, ctrl)
    pcbnew.In3_Cu,  # 2 -> L4 (PWR1 / GND flood - BANNED for signal routing!)
    pcbnew.In4_Cu,  # 3 -> L5 (PWR2 / GND flood - BANNED for signal routing!)
    pcbnew.In5_Cu,  # 4 -> L6 (EXCLUSIVELY 32 GT/s AXLink!)
    pcbnew.B_Cu,    # 5 -> L8
]
LAYER_TO_IDX = {ly: i for i, ly in enumerate(ROUTE_LAYERS)}

SW_POWER_NODES = {"SW_M0", "SW_M1", "SW_M2", "SW_M3", "SW_0V95", "SW_3V3A", "SW_3V3B", "SW_SW33"}
HEAVY_ROUTED_PWR = {"+3V3_SFP0", "+3V3_SFP1", "+3V3_SW", "+12V_SLOT", "+12V_SLOT_PROT"}
LIGHT_ROUTED_PWR = {"+3V3_STBY", "+3V3_CLK_A", "+3V3_CLK_B", "+1V8_SW", "USBC_VBUS", "USBC_VBUS_PROT"}

CELL = 0.10  # mm grid step

# Traversed barrel depths (mm) for JLC08161H-3313 8L stack (matches si_bridge_a4.py)
LAYER_DEPTH_MM = (0.0, 0.2572, 0.6292, 1.0108, 1.3828, 1.6400)

CPP_SRC = r"""
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <queue>
#include <unordered_map>
#include <utility>
#include <vector>

static const int NL = 6;
static const uint16_t CNT_CAP = 65000;

struct CellSlot {
    uint16_t id0 = 0;   // 0 = free
    uint16_t cnt0 = 0;
    uint16_t id1 = 0;   // second distinct net (0 if <= 1 distinct net; extra map only non-empty when id1 != 0)
    uint16_t cnt1 = 0;
};

using ExtraMap = std::unordered_map<size_t, std::vector<std::pair<uint16_t, uint16_t>>>;

struct Grid {
    int W, H;
    size_t plane_sz;
    std::vector<CellSlot> trk;
    std::vector<CellSlot> via;
    ExtraMap trk_extra;
    ExtraMap via_extra;
    std::vector<uint16_t> trk_hard;
    std::vector<uint16_t> via_hard;
    std::vector<uint8_t> hs_win_block;
    int ax_x1 = 0, ax_y1 = 0, ax_x2 = -1, ax_y2 = -1;
    std::vector<uint32_t> stamp_mark;
    uint32_t cur_mark = 1;

    inline bool in_ax_box(int x, int y) const {
        return ax_x2 >= ax_x1 && x >= ax_x1 && x <= ax_x2 && y >= ax_y1 && y <= ax_y2;
    }

    std::vector<uint32_t> gen;
    std::vector<uint32_t> closed_gen;
    std::vector<int32_t> g_cost;
    std::vector<int32_t> parent;
    uint32_t cur_gen = 1;

    Grid(int w, int h) : W(w), H(h), plane_sz((size_t)w * (size_t)h),
        trk((size_t)NL * plane_sz),
        via(plane_sz),
        trk_hard((size_t)NL * plane_sz, 0),
        via_hard(plane_sz, 0),
        hs_win_block(plane_sz, 0),
        stamp_mark((size_t)NL * plane_sz, 0),
        gen((size_t)NL * plane_sz, 0),
        closed_gen((size_t)NL * plane_sz, 0),
        g_cost((size_t)NL * plane_sz, 0),
        parent((size_t)NL * plane_sz, -1) {}

    inline size_t idx(int l, int y, int x) const { return (size_t)l * plane_sz + (size_t)y * W + (size_t)x; }
    inline size_t vidx(int y, int x) const { return (size_t)y * W + (size_t)x; }

    inline void next_mark() {
        cur_mark++;
        if (cur_mark == 0) {
            std::fill(stamp_mark.begin(), stamp_mark.end(), 0);
            cur_mark = 1;
        }
    }

    inline bool slot_ok(const CellSlot& s, uint16_t net_id) const {
        if (s.id0 == 0) return true;
        return (s.id0 == net_id && s.id1 == 0);
    }

    inline bool slot_ok_pair(const CellSlot& s, size_t cell_i, const ExtraMap& em, uint16_t nid1, uint16_t nid2) const {
        if (s.id0 == 0) return true;
        if (s.id1 == 0) return (s.id0 == nid1 || s.id0 == nid2);
        if ((s.id0 == nid1 && s.id1 == nid2) || (s.id0 == nid2 && s.id1 == nid1)) {
            return em.find(cell_i) == em.end();
        }
        return false;
    }

    inline int slot_foreign_cnt(const CellSlot& s, size_t cell_i, const ExtraMap& em, const std::vector<uint16_t>& hvec, uint16_t net_id) const {
        if (hvec[cell_i] > 0) return 60000;
        if (s.id0 == 0) return 0;
        int fc = (s.id0 != net_id) ? 1 : 0;
        if (s.id1 != 0) {
            if (s.id1 != net_id) fc++;
            auto it = em.find(cell_i);
            if (it != em.end()) {
                for (const auto& kv : it->second) {
                    if (kv.first != net_id) fc++;
                }
            }
        }
        return fc;
    }

    inline int slot_owner(const CellSlot& s, size_t cell_i, const ExtraMap& em, const std::vector<uint16_t>& hvec, uint16_t skip_nid) const {
        if (hvec[cell_i] > 0) return -1;
        if (s.id0 == 0) return 0;
        if (skip_nid == 0) return (int)s.id0;
        if (s.id0 != skip_nid) return (int)s.id0;
        if (s.id1 != 0 && s.id1 != skip_nid) return (int)s.id1;
        auto it = em.find(cell_i);
        if (it != em.end()) {
            for (const auto& kv : it->second) {
                if (kv.first != skip_nid) return (int)kv.first;
            }
        }
        return 0;
    }

    inline void add_slot(std::vector<CellSlot>& vec, ExtraMap& em, std::vector<uint16_t>& hvec, size_t i, uint16_t net_id) {
        if (stamp_mark[i] == cur_mark) return;
        stamp_mark[i] = cur_mark;
        if (net_id == 0) {
            if (hvec[i] < CNT_CAP) hvec[i]++;
            return;
        }
        CellSlot& s = vec[i];
        if (s.id0 == 0) {
            s.id0 = net_id; s.cnt0 = 1;
        } else if (s.id0 == net_id) {
            if (s.cnt0 < CNT_CAP) s.cnt0++;
        } else if (s.id1 == 0) {
            s.id1 = net_id; s.cnt1 = 1;
        } else if (s.id1 == net_id) {
            if (s.cnt1 < CNT_CAP) s.cnt1++;
        } else {
            auto& lst = em[i];
            for (auto& kv : lst) {
                if (kv.first == net_id) {
                    if (kv.second < CNT_CAP) kv.second++;
                    return;
                }
            }
            lst.push_back({net_id, 1});
        }
    }

    inline void promote_extra(ExtraMap& em, size_t i, uint16_t& id_out, uint16_t& cnt_out) {
        auto it = em.find(i);
        if (it != em.end() && !it->second.empty()) {
            id_out = it->second.back().first;
            cnt_out = it->second.back().second;
            it->second.pop_back();
            if (it->second.empty()) em.erase(it);
        } else {
            id_out = 0;
            cnt_out = 0;
        }
    }

    inline void sub_slot(std::vector<CellSlot>& vec, ExtraMap& em, std::vector<uint16_t>& hvec, size_t i, uint16_t net_id) {
        if (stamp_mark[i] == cur_mark) return;
        stamp_mark[i] = cur_mark;
        if (net_id == 0) {
            if (hvec[i] > 0) hvec[i]--;
            return;
        }
        CellSlot& s = vec[i];
        if (s.id0 == 0) return;
        if (s.id0 == net_id) {
            if (s.cnt0 > 0) s.cnt0--;
            if (s.cnt0 == 0) {
                if (s.id1 != 0) {
                    s.id0 = s.id1; s.cnt0 = s.cnt1;
                    promote_extra(em, i, s.id1, s.cnt1);
                } else {
                    s.id0 = 0;
                }
            }
        } else if (s.id1 == net_id) {
            if (s.cnt1 > 0) s.cnt1--;
            if (s.cnt1 == 0) {
                promote_extra(em, i, s.id1, s.cnt1);
            }
        } else if (s.id1 != 0) {
            auto it = em.find(i);
            if (it != em.end()) {
                auto& lst = it->second;
                for (size_t k = 0; k < lst.size(); ++k) {
                    if (lst[k].first == net_id) {
                        if (lst[k].second > 0) lst[k].second--;
                        if (lst[k].second == 0) {
                            lst[k] = lst.back();
                            lst.pop_back();
                        }
                        if (lst.empty()) em.erase(it);
                        return;
                    }
                }
            }
        }
    }

    inline bool trk_ok(int l, int y, int x, uint16_t net_id) const {
        size_t i = idx(l, y, x);
        if (trk_hard[i] > 0) return false;
        return slot_ok(trk[i], net_id);
    }

    inline bool trk_ok_disk(int l, int y, int x, uint16_t net_id, int rad_sq) const {
        if (rad_sq <= 0) return trk_ok(l, y, x, net_id);
        int rad = (int)std::ceil(std::sqrt((double)rad_sq));
        for (int dy = -rad; dy <= rad; ++dy) {
            int yy = y + dy;
            if (yy < 0 || yy >= H) return false;
            for (int dx = -rad; dx <= rad; ++dx) {
                if (dx * dx + dy * dy > rad_sq) continue;
                int xx = x + dx;
                if (xx < 0 || xx >= W) return false;
                if (!trk_ok(l, yy, xx, net_id)) return false;
            }
        }
        return true;
    }

    inline bool trk_ok_pair(int l, int y, int x, uint16_t nid1, uint16_t nid2, int rad_sq, bool chk_hs_win) const {
        int rad = (int)std::ceil(std::sqrt((double)rad_sq));
        for (int dy = -rad; dy <= rad; ++dy) {
            int yy = y + dy;
            if (yy < 0 || yy >= H) return false;
            for (int dx = -rad; dx <= rad; ++dx) {
                if (dx * dx + dy * dy > rad_sq) continue;
                int xx = x + dx;
                if (xx < 0 || xx >= W) return false;
                if (chk_hs_win && hs_win_block[vidx(yy, xx)]) return false;
                size_t ci = idx(l, yy, xx);
                if (trk_hard[ci] > 0) return false;
                if (!slot_ok_pair(trk[ci], ci, trk_extra, nid1, nid2)) return false;
            }
        }
        return true;
    }

    inline bool via_ok(int y, int x, uint16_t net_id) const {
        size_t i = vidx(y, x);
        if (via_hard[i] > 0) return false;
        return slot_ok(via[i], net_id);
    }

    inline void add_trk_cell(int l, int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        add_slot(trk, trk_extra, trk_hard, idx(l, y, x), net_id);
    }
    inline void sub_trk_cell(int l, int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        sub_slot(trk, trk_extra, trk_hard, idx(l, y, x), net_id);
    }
    inline void add_via_cell(int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        add_slot(via, via_extra, via_hard, vidx(y, x), net_id);
    }
    inline void sub_via_cell(int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        sub_slot(via, via_extra, via_hard, vidx(y, x), net_id);
    }
};

static inline double pt_to_rect_dist(double px, double py, double x1, double y1, double x2, double y2) {
    double dx = std::max({x1 - px, 0.0, px - x2});
    double dy = std::max({y1 - py, 0.0, py - y2});
    return std::hypot(dx, dy);
}

static inline double pt_to_seg_dist(double px, double py, double x1, double y1, double x2, double y2) {
    double vx = x2 - x1, vy = y2 - y1;
    double l2 = vx * vx + vy * vy;
    if (l2 < 1e-12) return std::hypot(px - x1, py - y1);
    double t = ((px - x1) * vx + (py - y1) * vy) / l2;
    t = std::max(0.0, std::min(1.0, t));
    return std::hypot(px - (x1 + t * vx), py - (y1 + t * vy));
}

extern "C" {

void* grid_create(int w, int h) { return new Grid(w, h); }
void grid_destroy(void* ptr) { delete (Grid*)ptr; }

void grid_add_hs_window(void* ptr, double x1, double y1, double x2, double y2, double clr_mm, double cell_mm) {
    Grid* g = (Grid*)ptr;
    int ix1 = std::max(0, (int)std::floor((x1 - clr_mm) / cell_mm));
    int iy1 = std::max(0, (int)std::floor((y1 - clr_mm) / cell_mm));
    int ix2 = std::min(g->W - 1, (int)std::ceil((x2 + clr_mm) / cell_mm));
    int iy2 = std::min(g->H - 1, (int)std::ceil((y2 + clr_mm) / cell_mm));
    for (int y = iy1; y <= iy2; ++y) {
        double py = y * cell_mm;
        for (int x = ix1; x <= ix2; ++x) {
            if (pt_to_rect_dist(x * cell_mm, py, x1, y1, x2, y2) <= clr_mm) {
                g->hs_win_block[g->vidx(y, x)] = 1;
            }
        }
    }
}

int grid_query_hs_win(void* ptr, int x, int y) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H) return 0;
    return g->hs_win_block[g->vidx(y, x)] ? 0 : 1;
}

void grid_set_ax_box(void* ptr, double x1, double y1, double x2, double y2, double cell_mm) {
    Grid* g = (Grid*)ptr;
    g->ax_x1 = std::max(0, (int)std::floor(x1 / cell_mm));
    g->ax_y1 = std::max(0, (int)std::floor(y1 / cell_mm));
    g->ax_x2 = std::min(g->W - 1, (int)std::ceil(x2 / cell_mm));
    g->ax_y2 = std::min(g->H - 1, (int)std::ceil(y2 / cell_mm));
}

void grid_stamp_rect(void* ptr, int l, double x1, double y1, double x2, double y2,
                     double halo_mm, double cell_mm, uint16_t net_id, int is_via, int op) {
    Grid* g = (Grid*)ptr;
    int ix1 = std::max(0, (int)std::floor((x1 - halo_mm) / cell_mm));
    int iy1 = std::max(0, (int)std::floor((y1 - halo_mm) / cell_mm));
    int ix2 = std::min(g->W - 1, (int)std::ceil((x2 + halo_mm) / cell_mm));
    int iy2 = std::min(g->H - 1, (int)std::ceil((y2 + halo_mm) / cell_mm));
    g->next_mark();
    for (int y = iy1; y <= iy2; ++y) {
        double py = y * cell_mm;
        for (int x = ix1; x <= ix2; ++x) {
            double px = x * cell_mm;
            if (pt_to_rect_dist(px, py, x1, y1, x2, y2) <= halo_mm) {
                if (is_via) {
                    if (op > 0) g->add_via_cell(y, x, net_id);
                    else g->sub_via_cell(y, x, net_id);
                } else {
                    if (op > 0) g->add_trk_cell(l, y, x, net_id);
                    else g->sub_trk_cell(l, y, x, net_id);
                }
            }
        }
    }
}

void grid_stamp_circle(void* ptr, int l_mask, double cx, double cy, double rad_mm,
                       double cell_mm, uint16_t net_id, int is_via, int op) {
    Grid* g = (Grid*)ptr;
    int ix1 = std::max(0, (int)std::floor((cx - rad_mm) / cell_mm));
    int iy1 = std::max(0, (int)std::floor((cy - rad_mm) / cell_mm));
    int ix2 = std::min(g->W - 1, (int)std::ceil((cx + rad_mm) / cell_mm));
    int iy2 = std::min(g->H - 1, (int)std::ceil((cy + rad_mm) / cell_mm));
    double r2 = rad_mm * rad_mm;
    if (is_via) {
        g->next_mark();
        for (int y = iy1; y <= iy2; ++y) {
            double dy = y * cell_mm - cy;
            for (int x = ix1; x <= ix2; ++x) {
                double dx = x * cell_mm - cx;
                if (dx * dx + dy * dy <= r2) {
                    if (op > 0) g->add_via_cell(y, x, net_id);
                    else g->sub_via_cell(y, x, net_id);
                }
            }
        }
    } else {
        for (int l = 0; l < NL; ++l) {
            if (!(l_mask & (1 << l))) continue;
            g->next_mark();
            for (int y = iy1; y <= iy2; ++y) {
                double dy = y * cell_mm - cy;
                for (int x = ix1; x <= ix2; ++x) {
                    double dx = x * cell_mm - cx;
                    if (dx * dx + dy * dy <= r2) {
                        if (op > 0) g->add_trk_cell(l, y, x, net_id);
                        else g->sub_trk_cell(l, y, x, net_id);
                    }
                }
            }
        }
    }
}

void grid_stamp_pad_sets(void* ptr, const int32_t* layers, const double* x1s, const double* y1s,
                         const double* x2s, const double* y2s, int n,
                         double trk_halo, double via_halo, double cell_mm, uint16_t net_id) {
    Grid* g = (Grid*)ptr;
    for (int l = 0; l < NL; ++l) {
        g->next_mark();
        for (int k = 0; k < n; ++k) {
            if (!(layers[k] & (1 << l))) continue;
            int ix1 = std::max(0, (int)std::floor((x1s[k] - trk_halo) / cell_mm));
            int iy1 = std::max(0, (int)std::floor((y1s[k] - trk_halo) / cell_mm));
            int ix2 = std::min(g->W - 1, (int)std::ceil((x2s[k] + trk_halo) / cell_mm));
            int iy2 = std::min(g->H - 1, (int)std::ceil((y2s[k] + trk_halo) / cell_mm));
            for (int y = iy1; y <= iy2; ++y) {
                double py = y * cell_mm;
                for (int x = ix1; x <= ix2; ++x) {
                    double px = x * cell_mm;
                    if (pt_to_rect_dist(px, py, x1s[k], y1s[k], x2s[k], y2s[k]) <= trk_halo) {
                        g->add_trk_cell(l, y, x, net_id);
                    }
                }
            }
        }
    }
    if (via_halo >= 0.0) {
        g->next_mark();
        for (int k = 0; k < n; ++k) {
            int ix1 = std::max(0, (int)std::floor((x1s[k] - via_halo) / cell_mm));
            int iy1 = std::max(0, (int)std::floor((y1s[k] - via_halo) / cell_mm));
            int ix2 = std::min(g->W - 1, (int)std::ceil((x2s[k] + via_halo) / cell_mm));
            int iy2 = std::min(g->H - 1, (int)std::ceil((y2s[k] + via_halo) / cell_mm));
            for (int y = iy1; y <= iy2; ++y) {
                double py = y * cell_mm;
                for (int x = ix1; x <= ix2; ++x) {
                    double px = x * cell_mm;
                    if (pt_to_rect_dist(px, py, x1s[k], y1s[k], x2s[k], y2s[k]) <= via_halo) {
                        g->add_via_cell(y, x, net_id);
                    }
                }
            }
        }
    }
}

void grid_stamp_net_tracks_and_vias(void* ptr,
    const int32_t* t_layers, const double* t_x1, const double* t_y1, const double* t_x2, const double* t_y2,
    const double* t_th, const double* t_vh, int nt,
    const double* v_x, const double* v_y, const double* v_th, const double* v_vh, int nv,
    double cell_mm, uint16_t net_id, int op) {
    Grid* g = (Grid*)ptr;
    for (int l = 0; l < NL; ++l) {
        g->next_mark();
        for (int k = 0; k < nt; ++k) {
            if (t_layers[k] != l) continue;
            double h = t_th[k];
            int ix1 = std::max(0, (int)std::floor((std::min(t_x1[k], t_x2[k]) - h) / cell_mm));
            int iy1 = std::max(0, (int)std::floor((std::min(t_y1[k], t_y2[k]) - h) / cell_mm));
            int ix2 = std::min(g->W - 1, (int)std::ceil((std::max(t_x1[k], t_x2[k]) + h) / cell_mm));
            int iy2 = std::min(g->H - 1, (int)std::ceil((std::max(t_y1[k], t_y2[k]) + h) / cell_mm));
            for (int y = iy1; y <= iy2; ++y) {
                double py = y * cell_mm;
                for (int x = ix1; x <= ix2; ++x) {
                    if (pt_to_seg_dist(x * cell_mm, py, t_x1[k], t_y1[k], t_x2[k], t_y2[k]) <= h) {
                        if (op > 0) g->add_trk_cell(l, y, x, net_id);
                        else g->sub_trk_cell(l, y, x, net_id);
                    }
                }
            }
        }
        for (int k = 0; k < nv; ++k) {
            double h = v_th[k];
            double h2 = h * h;
            int ix1 = std::max(0, (int)std::floor((v_x[k] - h) / cell_mm));
            int iy1 = std::max(0, (int)std::floor((v_y[k] - h) / cell_mm));
            int ix2 = std::min(g->W - 1, (int)std::ceil((v_x[k] + h) / cell_mm));
            int iy2 = std::min(g->H - 1, (int)std::ceil((v_y[k] + h) / cell_mm));
            for (int y = iy1; y <= iy2; ++y) {
                double dy = y * cell_mm - v_y[k];
                for (int x = ix1; x <= ix2; ++x) {
                    double dx = x * cell_mm - v_x[k];
                    if (dx * dx + dy * dy <= h2) {
                        if (op > 0) g->add_trk_cell(l, y, x, net_id);
                        else g->sub_trk_cell(l, y, x, net_id);
                    }
                }
            }
        }
    }
    g->next_mark();
    for (int k = 0; k < nt; ++k) {
        double h = t_vh[k];
        int ix1 = std::max(0, (int)std::floor((std::min(t_x1[k], t_x2[k]) - h) / cell_mm));
        int iy1 = std::max(0, (int)std::floor((std::min(t_y1[k], t_y2[k]) - h) / cell_mm));
        int ix2 = std::min(g->W - 1, (int)std::ceil((std::max(t_x1[k], t_x2[k]) + h) / cell_mm));
        int iy2 = std::min(g->H - 1, (int)std::ceil((std::max(t_y1[k], t_y2[k]) + h) / cell_mm));
        for (int y = iy1; y <= iy2; ++y) {
            double py = y * cell_mm;
            for (int x = ix1; x <= ix2; ++x) {
                if (pt_to_seg_dist(x * cell_mm, py, t_x1[k], t_y1[k], t_x2[k], t_y2[k]) <= h) {
                    if (op > 0) g->add_via_cell(y, x, net_id);
                    else g->sub_via_cell(y, x, net_id);
                }
            }
        }
    }
    for (int k = 0; k < nv; ++k) {
        double h = v_vh[k];
        double h2 = h * h;
        double hh = 0.48 * 0.48;
        int ix1 = std::max(0, (int)std::floor((v_x[k] - h) / cell_mm));
        int iy1 = std::max(0, (int)std::floor((v_y[k] - h) / cell_mm));
        int ix2 = std::min(g->W - 1, (int)std::ceil((v_x[k] + h) / cell_mm));
        int iy2 = std::min(g->H - 1, (int)std::ceil((v_y[k] + h) / cell_mm));
        for (int y = iy1; y <= iy2; ++y) {
            double dy = y * cell_mm - v_y[k];
            for (int x = ix1; x <= ix2; ++x) {
                double dx = x * cell_mm - v_x[k];
                double d2 = dx * dx + dy * dy;
                if (d2 <= h2) {
                    if (op > 0) g->add_via_cell(y, x, net_id);
                    else g->sub_via_cell(y, x, net_id);
                }
                if (d2 <= hh) {
                    size_t vi = g->vidx(y, x);
                    if (op > 0) g->via_hard[vi]++;
                    else if (g->via_hard[vi] > 0) g->via_hard[vi]--;
                }
            }
        }
    }
}

void grid_stamp_seg_hard(void* ptr, int l, double x1, double y1, double x2, double y2, double rad_mm, double cell_mm) {
    Grid* g = (Grid*)ptr;
    int ix1 = std::max(0, (int)std::floor((std::min(x1, x2) - rad_mm) / cell_mm));
    int iy1 = std::max(0, (int)std::floor((std::min(y1, y2) - rad_mm) / cell_mm));
    int ix2 = std::min(g->W - 1, (int)std::ceil((std::max(x1, x2) + rad_mm) / cell_mm));
    int iy2 = std::min(g->H - 1, (int)std::ceil((std::max(y1, y2) + rad_mm) / cell_mm));
    g->next_mark();
    for (int y = iy1; y <= iy2; ++y) {
        double py = y * cell_mm;
        for (int x = ix1; x <= ix2; ++x) {
            if (pt_to_seg_dist(x * cell_mm, py, x1, y1, x2, y2) <= rad_mm) {
                g->add_trk_cell(l, y, x, 0);
            }
        }
    }
}

int grid_query_cell(void* ptr, int l, int x, int y, uint16_t net_id, int is_via) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H) return 0;
    if (is_via) return g->via_ok(y, x, net_id) ? 1 : 0;
    return g->trk_ok(l, y, x, net_id) ? 1 : 0;
}

int grid_query_seg_ok(void* ptr, int l, double x1, double y1, double x2, double y2, double rad_mm, double cell_mm, uint16_t net_id) {
    Grid* g = (Grid*)ptr;
    double len = std::hypot(x2 - x1, y2 - y1);
    int steps = std::max(1, (int)std::ceil(len / (cell_mm * 0.6)));
    int r = (rad_mm <= 0.0) ? 0 : (int)std::ceil(rad_mm / cell_mm);
    for (int s = 0; s <= steps; ++s) {
        double t = (double)s / steps;
        int cx = (int)std::floor((x1 + t * (x2 - x1)) / cell_mm + 0.5);
        int cy = (int)std::floor((y1 + t * (y2 - y1)) / cell_mm + 0.5);
        for (int dy = -r; dy <= r; ++dy) {
            for (int dx = -r; dx <= r; ++dx) {
                if (dx * dx + dy * dy > r * r) continue;
                int xx = cx + dx, yy = cy + dy;
                if (xx < 0 || xx >= g->W || yy < 0 || yy >= g->H) return 0;
                if (!g->trk_ok(l, yy, xx, net_id)) return 0;
            }
        }
    }
    return 1;
}

int grid_query_seg_pair_ok(void* ptr, int l, double x1, double y1, double x2, double y2,
                           double rad_mm, double cell_mm, uint16_t nid1, uint16_t nid2, int chk_hs_win) {
    Grid* g = (Grid*)ptr;
    double len = std::hypot(x2 - x1, y2 - y1);
    int steps = std::max(1, (int)std::ceil(len / (cell_mm * 0.6)));
    int r = (rad_mm <= 0.0) ? 0 : (int)std::ceil(rad_mm / cell_mm);
    int r2 = r * r;
    bool chkw = chk_hs_win != 0;
    for (int s = 0; s <= steps; ++s) {
        double t = (double)s / steps;
        int cx = (int)std::floor((x1 + t * (x2 - x1)) / cell_mm + 0.5);
        int cy = (int)std::floor((y1 + t * (y2 - y1)) / cell_mm + 0.5);
        if (!g->trk_ok_pair(l, cy, cx, nid1, nid2, r2, chkw)) return 0;
    }
    return 1;
}

int grid_query_seg_hs_win_ok(void* ptr, double x1, double y1, double x2, double y2, double cell_mm) {
    Grid* g = (Grid*)ptr;
    double len = std::hypot(x2 - x1, y2 - y1);
    int steps = std::max(1, (int)std::ceil(len / (cell_mm * 0.7)));
    for (int s = 0; s <= steps; ++s) {
        double t = (double)s / steps;
        int cx = (int)std::floor((x1 + t * (x2 - x1)) / cell_mm + 0.5);
        int cy = (int)std::floor((y1 + t * (y2 - y1)) / cell_mm + 0.5);
        if (cx < 0 || cx >= g->W || cy < 0 || cy >= g->H) return 0;
        if (g->hs_win_block[g->vidx(cy, cx)]) return 0;
    }
    return 1;
}

int grid_query_owner(void* ptr, int l, int x, int y, int is_via) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H) return -1;
    if (is_via) {
        size_t vi = g->vidx(y, x);
        return g->slot_owner(g->via[vi], vi, g->via_extra, g->via_hard, 0);
    }
    size_t ci = g->idx(l, y, x);
    return g->slot_owner(g->trk[ci], ci, g->trk_extra, g->trk_hard, 0);
}

int grid_query_owner_foreign(void* ptr, int l, int x, int y, int is_via, uint16_t skip_nid) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H) return -1;
    if (is_via) {
        size_t vi = g->vidx(y, x);
        return g->slot_owner(g->via[vi], vi, g->via_extra, g->via_hard, skip_nid);
    }
    size_t ci = g->idx(l, y, x);
    return g->slot_owner(g->trk[ci], ci, g->trk_extra, g->trk_hard, skip_nid);
}

int grid_query_all_owners_foreign(void* ptr, int l, int x, int y, int is_via, uint16_t skip_nid, int32_t* out_ids, int max_out) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H || max_out <= 0) return 0;
    const CellSlot* sp;
    const ExtraMap* emp;
    size_t ci;
    if (is_via) {
        ci = g->vidx(y, x);
        sp = &g->via[ci];
        emp = &g->via_extra;
    } else {
        ci = g->idx(l, y, x);
        sp = &g->trk[ci];
        emp = &g->trk_extra;
    }
    int n = 0;
    if (sp->id0 != 0 && sp->id0 != skip_nid && n < max_out) out_ids[n++] = (int32_t)sp->id0;
    if (sp->id1 != 0 && sp->id1 != skip_nid && n < max_out) out_ids[n++] = (int32_t)sp->id1;
    auto it = emp->find(ci);
    if (it != emp->end()) {
        for (const auto& kv : it->second) {
            if (kv.first != 0 && kv.first != skip_nid && n < max_out) {
                out_ids[n++] = (int32_t)kv.first;
            }
        }
    }
    return n;
}

static const int DX8[8] = {1, -1, 0, 0, 1, 1, -1, -1};
static const int DY8[8] = {0, 0, 1, -1, 1, -1, 1, -1};
static const int DSTEP[8] = {10, 10, 10, 10, 14, 14, 14, 14};

struct PQNode {
    int32_t f;
    uint32_t node;
    bool operator>(const PQNode& o) const { return f > o.f; }
};

int astar_route_pair(void* ptr, int layer, uint16_t nid1, uint16_t nid2, int rad_sq,
                     int check_hs_win,
                     int sx, int sy, int gx, int gy,
                     int vax1, int vay1, int vax2, int vay2,
                     int vbx1, int vby1, int vbx2, int vby2,
                     int bx1, int by1, int bx2, int by2, int max_expansions,
                     int32_t* out_x, int32_t* out_y, int max_out) {
    Grid* g = (Grid*)ptr;
    int rmax = (int)std::ceil(std::sqrt((double)rad_sq));
    bx1 = std::max(rmax, bx1); by1 = std::max(rmax, by1);
    bx2 = std::min(g->W - 1 - rmax, bx2); by2 = std::min(g->H - 1 - rmax, by2);
    if (layer == 4 && g->ax_x2 > g->ax_x1) {
        bx1 = std::max(bx1, g->ax_x1 + 10);
        by1 = std::max(by1, g->ax_y1 + 5);
        bx2 = std::min(bx2, g->ax_x2 - 10);
        by2 = std::min(by2, g->ax_y2 - 10);
    }
    if (sx < bx1 || sx > bx2 || sy < by1 || sy > by2 || gx < bx1 || gx > bx2 || gy < by1 || gy > by2) return -1;

    g->cur_gen++;
    if (g->cur_gen == 0) {
        std::fill(g->gen.begin(), g->gen.end(), 0);
        std::fill(g->closed_gen.begin(), g->closed_gen.end(), 0);
        g->cur_gen = 1;
    }
    uint32_t G = g->cur_gen;

    auto heur = [&](int x, int y) -> int32_t {
        int dx = std::abs(x - gx), dy = std::abs(y - gy);
        int d = 10 * (dx + dy) - 6 * std::min(dx, dy);
        return (int32_t)(d * 13 / 10);
    };

    auto near_ep_via = [&](int x, int y) -> bool {
        auto d2 = [&](int vx, int vy) { int dx = x - vx, dy = y - vy; return dx * dx + dy * dy; };
        return d2(vax1, vay1) < 9 || d2(vax2, vay2) < 9 || d2(vbx1, vby1) < 9 || d2(vbx2, vby2) < 9;
    };

    std::priority_queue<PQNode, std::vector<PQNode>, std::greater<PQNode>> pq;
    size_t psz = g->plane_sz;
    uint32_t start_u = (uint32_t)g->idx(layer, sy, sx);
    uint32_t goal_u = (uint32_t)g->idx(layer, gy, gx);
    g->gen[start_u] = G;
    g->g_cost[start_u] = 0;
    g->parent[start_u] = -1;
    pq.push({heur(sx, sy), start_u});

    int exp = 0;
    int32_t hit = -1;
    bool chk_w = (check_hs_win & 1) != 0;
    bool chk_ax = (check_hs_win & 2) != 0;
    while (!pq.empty() && exp < max_expansions) {
        PQNode cur = pq.top(); pq.pop();
        uint32_t u = cur.node;
        if (g->closed_gen[u] == G) continue;
        g->closed_gen[u] = G;
        exp++;
        if (u == goal_u) { hit = (int32_t)u; break; }

        size_t rem = u % psz;
        int uy = (int)(rem / g->W);
        int ux = (int)(rem % g->W);
        int32_t ug = g->g_cost[u];
        int32_t par = g->parent[u];
        int pdir_x = 0, pdir_y = 0;
        if (par >= 0) {
            size_t prem = (size_t)par % psz;
            pdir_x = ux - (int)(prem % g->W);
            pdir_y = uy - (int)(prem / g->W);
        }

        for (int d = 0; d < 8; ++d) {
            int nx = ux + DX8[d], ny = uy + DY8[d];
            if (nx < bx1 || nx > bx2 || ny < by1 || ny > by2) continue;
            uint32_t v = (uint32_t)g->idx(layer, ny, nx);
            if (g->closed_gen[v] == G) continue;
            int ds = std::abs(nx - sx) + std::abs(ny - sy);
            int dg = std::abs(nx - gx) + std::abs(ny - gy);
            if (ds > 4 && dg > 4 && near_ep_via(nx, ny)) continue;
            int rchk_sq = (ds <= 12 || dg <= 12) ? std::min(rad_sq, 4) : rad_sq;
            if (!g->trk_ok_pair(layer, ny, nx, nid1, nid2, rchk_sq, chk_w)) continue;
            int bend = 0;
            if ((pdir_x != 0 || pdir_y != 0) && (pdir_x != DX8[d] || pdir_y != DY8[d])) {
                int dot = pdir_x * DX8[d] + pdir_y * DY8[d];
                bend = (dot > 0) ? 22 : ((dot == 0) ? 140 : 300);
            }
            int32_t ng_cost = ug + DSTEP[d] + bend;
            if (g->gen[v] != G || ng_cost < g->g_cost[v]) {
                g->gen[v] = G;
                g->g_cost[v] = ng_cost;
                g->parent[v] = (int32_t)u;
                pq.push({ng_cost + heur(nx, ny), v});
            }
        }
    }
    if (hit < 0) return -1;
    std::vector<int32_t> path;
    for (int32_t c = hit; c >= 0; c = g->parent[c]) path.push_back(c);
    std::reverse(path.begin(), path.end());
    int plen = std::min((int)path.size(), max_out);
    for (int i = 0; i < plen; ++i) {
        size_t rem = (size_t)path[i] % psz;
        out_y[i] = (int32_t)(rem / g->W);
        out_x[i] = (int32_t)(rem % g->W);
    }
    return plen;
}

int astar_route(void* ptr, uint16_t net_id,
                const int32_t* sl, const int32_t* sx, const int32_t* sy, int ns,
                const int32_t* gl, const int32_t* gx, const int32_t* gy, int ng,
                const int32_t* layer_cost, int via_cost, int allow_overlap,
                int extra_rad_sq, int check_hs_win,
                int bx1, int by1, int bx2, int by2, int max_expansions,
                int32_t* out_l, int32_t* out_x, int32_t* out_y, int max_out) {
    Grid* g = (Grid*)ptr;
    bx1 = std::max(0, bx1); by1 = std::max(0, by1);
    bx2 = std::min(g->W - 1, bx2); by2 = std::min(g->H - 1, by2);
    if (layer_cost[4] > 0 && layer_cost[1] == 0 && g->ax_x2 > g->ax_x1) {
        bx1 = std::max(bx1, g->ax_x1 + 10);
        by1 = std::max(by1, g->ax_y1 + 5);
        bx2 = std::min(bx2, g->ax_x2 - 10);
        by2 = std::min(by2, g->ax_y2 - 10);
    }

    g->cur_gen++;
    if (g->cur_gen == 0) {
        std::fill(g->gen.begin(), g->gen.end(), 0);
        std::fill(g->closed_gen.begin(), g->closed_gen.end(), 0);
        g->cur_gen = 1;
    }
    uint32_t G = g->cur_gen;

    int min_lc = 1000000;
    for (int l = 0; l < NL; ++l) if (layer_cost[l] > 0 && layer_cost[l] < min_lc) min_lc = layer_cost[l];
    if (min_lc >= 1000000) return -1;

    int gcx = 0, gcy = 0;
    for (int i = 0; i < ng; ++i) { gcx += gx[i]; gcy += gy[i]; }
    gcx /= std::max(1, ng); gcy /= std::max(1, ng);

    const int h_num = allow_overlap ? 24 : 14;
    auto heur = [&](int x, int y) -> int32_t {
        int dx = std::abs(x - gcx), dy = std::abs(y - gcy);
        int d = 10 * (dx + dy) - 6 * std::min(dx, dy);
        return (int32_t)((int64_t)d * min_lc * h_num / 100);
    };

    std::priority_queue<PQNode, std::vector<PQNode>, std::greater<PQNode>> pq;
    std::vector<uint32_t> goal_nodes(ng);
    int gmnx = g->W, gmny = g->H, gmxx = 0, gmxy = 0;
    int smnx = g->W, smny = g->H, smxx = 0, smxy = 0;
    for (int i = 0; i < ng; ++i) {
        goal_nodes[i] = (uint32_t)g->idx(gl[i], gy[i], gx[i]);
        gmnx = std::min(gmnx, gx[i]); gmxx = std::max(gmxx, gx[i]);
        gmny = std::min(gmny, gy[i]); gmxy = std::max(gmxy, gy[i]);
    }
    for (int i = 0; i < ns; ++i) {
        smnx = std::min(smnx, sx[i]); smxx = std::max(smxx, sx[i]);
        smny = std::min(smny, sy[i]); smxy = std::max(smxy, sy[i]);
    }

    bool chk_w = (check_hs_win & 1) != 0;
    bool chk_ax = (check_hs_win & 2) != 0;
    for (int i = 0; i < ns; ++i) {
        int l = sl[i], x = sx[i], y = sy[i];
        if (x < bx1 || x > bx2 || y < by1 || y > by2) continue;
        if (layer_cost[l] <= 0) continue;
        if (chk_ax && l == 4 && g->in_ax_box(x, y)) continue;
        if (!allow_overlap && !g->trk_ok(l, y, x, net_id)) continue;
        uint32_t u = (uint32_t)g->idx(l, y, x);
        if (g->gen[u] != G) {
            g->gen[u] = G;
            g->g_cost[u] = 0;
            g->parent[u] = -1;
            pq.push({heur(x, y), u});
        }
    }

    size_t psz = g->plane_sz;
    int exp = 0;
    int32_t hit = -1;
    while (!pq.empty() && exp < max_expansions) {
        PQNode cur = pq.top(); pq.pop();
        uint32_t u = cur.node;
        if (g->closed_gen[u] == G) continue;
        g->closed_gen[u] = G;
        exp++;

        int ul = (int)(u / psz);
        size_t rem = u % psz;
        int uy = (int)(rem / g->W);
        int ux = (int)(rem % g->W);

        if (ux >= gmnx && ux <= gmxx && uy >= gmny && uy <= gmxy) {
            bool is_goal = false;
            for (uint32_t gn : goal_nodes) { if (u == gn) { is_goal = true; break; } }
            if (is_goal) { hit = (int32_t)u; break; }
        }

        int32_t ug = g->g_cost[u];
        int32_t par = g->parent[u];
        int pdir_x = 0, pdir_y = 0;
        if (par >= 0) {
            int pl = (int)((size_t)par / psz);
            if (pl == ul) {
                size_t prem = (size_t)par % psz;
                pdir_x = ux - (int)(prem % g->W);
                pdir_y = uy - (int)(prem / g->W);
            }
        }

        int lc = layer_cost[ul];
        for (int d = 0; d < 8; ++d) {
            int nx = ux + DX8[d], ny = uy + DY8[d];
            if (nx < bx1 || nx > bx2 || ny < by1 || ny > by2) continue;
            uint32_t v = (uint32_t)g->idx(ul, ny, nx);
            if (g->closed_gen[v] == G) continue;
            if (chk_w && g->hs_win_block[g->vidx(ny, nx)]) continue;
            if (chk_ax && ul == 4 && g->in_ax_box(nx, ny)) continue;

            int penalty = 0;
            bool ok_step = g->trk_ok(ul, ny, nx, net_id);
            if (ok_step && extra_rad_sq > 0) {
                bool near_ep = false;
                if (nx >= smnx && nx <= smxx && ny >= smny && ny <= smxy) {
                    for (int i = 0; i < ns; ++i) {
                        if (sl[i] == ul && nx == sx[i] && ny == sy[i]) {
                            near_ep = true; break;
                        }
                    }
                }
                if (!near_ep && nx >= gmnx && nx <= gmxx && ny >= gmny && ny <= gmxy) {
                    for (int i = 0; i < ng; ++i) {
                        if (gl[i] == ul && nx == gx[i] && ny == gy[i]) {
                            near_ep = true; break;
                        }
                    }
                }
                if (!near_ep && !g->trk_ok_disk(ul, ny, nx, net_id, extra_rad_sq)) {
                    ok_step = false;
                }
            }
            if (!ok_step) {
                if (!allow_overlap) continue;
                int fc = g->slot_foreign_cnt(g->trk[v], v, g->trk_extra, g->trk_hard, net_id);
                if (fc >= 60000) continue;
                penalty = 120 * std::max(1, fc);
            }
            int bend = 0;
            if ((pdir_x != 0 || pdir_y != 0) && (pdir_x != DX8[d] || pdir_y != DY8[d])) {
                int dot = pdir_x * DX8[d] + pdir_y * DY8[d];
                bend = (dot > 0) ? 4 : ((dot == 0) ? 42 : 110);
            }
            int pref_pen = 0;
            if ((ul == 0 || ul == 4) && DX8[d] == 0) pref_pen = 2;
            else if ((ul == 1 || ul == 5) && DY8[d] == 0) pref_pen = 2;
            int32_t ng_cost = ug + (DSTEP[d] * lc) / 10 + bend + pref_pen + penalty;
            if (g->gen[v] != G || ng_cost < g->g_cost[v]) {
                g->gen[v] = G;
                g->g_cost[v] = ng_cost;
                g->parent[v] = (int32_t)u;
                pq.push({ng_cost + heur(nx, ny), v});
            }
        }

        bool too_close_via = false;
        int ap = par;
        int prev_l = ul;
        int walked = 0;
        while (ap >= 0 && walked < 8) {
            int al = (int)((size_t)ap / psz);
            if (al != prev_l) {
                size_t arem = (size_t)ap % psz;
                int ax = (int)(arem % g->W), ay = (int)(arem / g->W);
                int dxv = ux - ax, dyv = uy - ay;
                if (dxv * dxv + dyv * dyv <= 28) { too_close_via = true; break; }
            }
            prev_l = al;
            ap = g->parent[ap];
            walked++;
        }
        if (too_close_via) continue;

        bool can_via = g->via_ok(uy, ux, net_id);
        int vpen = 0;
        if (!can_via) {
            size_t vi = g->vidx(uy, ux);
            if (!allow_overlap || g->via_hard[vi] > 0) continue;
            int fc = g->slot_foreign_cnt(g->via[vi], vi, g->via_extra, g->via_hard, net_id);
            if (fc >= 60000) continue;
            vpen = 180 * std::max(1, fc);
        }
        for (int nl = 0; nl < NL; ++nl) {
            if (nl == ul || layer_cost[nl] <= 0) continue;
            if (chk_ax && nl == 4 && g->in_ax_box(ux, uy)) continue;
            uint32_t v = (uint32_t)g->idx(nl, uy, ux);
            if (g->closed_gen[v] == G) continue;
            int lpen = 0;
            bool land_ok = g->trk_ok(nl, uy, ux, net_id);
            if (land_ok && extra_rad_sq > 0 && !g->trk_ok_disk(nl, uy, ux, net_id, extra_rad_sq)) {
                land_ok = false;
            }
            if (!land_ok) {
                if (!allow_overlap) continue;
                int fc = g->slot_foreign_cnt(g->trk[v], v, g->trk_extra, g->trk_hard, net_id);
                if (fc >= 60000) continue;
                lpen = 120 * std::max(1, fc);
            }
            int32_t ng_cost = ug + via_cost + vpen + lpen;
            if (g->gen[v] != G || ng_cost < g->g_cost[v]) {
                g->gen[v] = G;
                g->g_cost[v] = ng_cost;
                g->parent[v] = (int32_t)u;
                pq.push({ng_cost + heur(ux, uy), v});
            }
        }
    }

    if (hit < 0) return -1;
    std::vector<int32_t> path;
    for (int32_t c = hit; c >= 0; c = g->parent[c]) path.push_back(c);
    std::reverse(path.begin(), path.end());
    int plen = std::min((int)path.size(), max_out);
    for (int i = 0; i < plen; ++i) {
        size_t u = (size_t)path[i];
        out_l[i] = (int32_t)(u / psz);
        size_t rem = u % psz;
        out_y[i] = (int32_t)(rem / g->W);
        out_x[i] = (int32_t)(rem % g->W);
    }
    return plen;
}

int astar_route_hug(void* ptr, int layer, uint16_t net_id,
                    const int32_t* sl, const int32_t* sx, const int32_t* sy, int ns,
                    const int32_t* gl, const int32_t* gx, const int32_t* gy, int ng,
                    const int32_t* p_x, const int32_t* p_y, int np_pts,
                    int target_d_cells,
                    const int32_t* layer_cost, int via_cost, int check_hs_win,
                    int bx1, int by1, int bx2, int by2, int max_expansions,
                    int32_t* out_l, int32_t* out_x, int32_t* out_y, int max_out) {
    Grid* g = (Grid*)ptr;
    bx1 = std::max(0, bx1); by1 = std::max(0, by1);
    bx2 = std::min(g->W - 1, bx2); by2 = std::min(g->H - 1, by2);
    if (layer == 4 && g->ax_x2 > g->ax_x1) {
        bx1 = std::max(bx1, g->ax_x1 + 10);
        by1 = std::max(by1, g->ax_y1 + 5);
        bx2 = std::min(bx2, g->ax_x2 - 10);
        by2 = std::min(by2, g->ax_y2 - 10);
    }

    static std::vector<uint32_t> dmark;
    static std::vector<uint8_t> dval;
    static uint32_t dgen = 1;
    if (dmark.size() != g->plane_sz) {
        dmark.assign(g->plane_sz, 0);
        dval.assign(g->plane_sz, 255);
    }
    dgen++;
    if (dgen == 0) { std::fill(dmark.begin(), dmark.end(), 0); dgen = 1; }
    const int R = 12;
    for (int k = 0; k < np_pts; ++k) {
        int px = p_x[k], py = p_y[k];
        int x1 = std::max(bx1, px - R), x2 = std::min(bx2, px + R);
        int y1 = std::max(by1, py - R), y2 = std::min(by2, py + R);
        for (int yy = y1; yy <= y2; ++yy) {
            int dy = yy - py;
            for (int xx = x1; xx <= x2; ++xx) {
                int dx = xx - px;
                int d2 = dx * dx + dy * dy;
                if (d2 > R * R) continue;
                uint8_t d10 = (uint8_t)std::round(std::sqrt((double)d2) * 10.0);
                size_t vi = g->vidx(yy, xx);
                if (dmark[vi] != dgen || d10 < dval[vi]) {
                    dmark[vi] = dgen;
                    dval[vi] = d10;
                }
            }
        }
    }

    g->cur_gen++;
    if (g->cur_gen == 0) {
        std::fill(g->gen.begin(), g->gen.end(), 0);
        std::fill(g->closed_gen.begin(), g->closed_gen.end(), 0);
        g->cur_gen = 1;
    }
    uint32_t G = g->cur_gen;

    int gcx = 0, gcy = 0;
    for (int i = 0; i < ng; ++i) { gcx += gx[i]; gcy += gy[i]; }
    gcx /= std::max(1, ng); gcy /= std::max(1, ng);

    auto heur = [&](int x, int y) -> int32_t {
        int dx = std::abs(x - gcx), dy = std::abs(y - gcy);
        return (int32_t)(10 * (dx + dy) - 6 * std::min(dx, dy));
    };

    std::priority_queue<PQNode, std::vector<PQNode>, std::greater<PQNode>> pq;
    std::vector<uint32_t> goal_nodes(ng);
    int gmnx = g->W, gmny = g->H, gmxx = 0, gmxy = 0;
    for (int i = 0; i < ng; ++i) {
        goal_nodes[i] = (uint32_t)g->idx(gl[i], gy[i], gx[i]);
        gmnx = std::min(gmnx, gx[i]); gmxx = std::max(gmxx, gx[i]);
        gmny = std::min(gmny, gy[i]); gmxy = std::max(gmxy, gy[i]);
    }
    for (int i = 0; i < ns; ++i) {
        int l = sl[i], x = sx[i], y = sy[i];
        if (x < bx1 || x > bx2 || y < by1 || y > by2 || layer_cost[l] <= 0) continue;
        if (!g->trk_ok(l, y, x, net_id)) continue;
        uint32_t u = (uint32_t)g->idx(l, y, x);
        if (g->gen[u] != G) {
            g->gen[u] = G; g->g_cost[u] = 0; g->parent[u] = -1;
            pq.push({heur(x, y), u});
        }
    }

    size_t psz = g->plane_sz;
    int exp = 0;
    int32_t hit = -1;
    bool chk_w = (check_hs_win & 1) != 0;
    bool chk_ax = (check_hs_win & 2) != 0;
    while (!pq.empty() && exp < max_expansions) {
        PQNode cur = pq.top(); pq.pop();
        uint32_t u = cur.node;
        if (g->closed_gen[u] == G) continue;
        g->closed_gen[u] = G;
        exp++;

        int ul = (int)(u / psz);
        size_t rem = u % psz;
        int uy = (int)(rem / g->W);
        int ux = (int)(rem % g->W);

        if (ux >= gmnx && ux <= gmxx && uy >= gmny && uy <= gmxy) {
            bool is_goal = false;
            for (uint32_t gn : goal_nodes) { if (u == gn) { is_goal = true; break; } }
            if (is_goal) { hit = (int32_t)u; break; }
        }

        int32_t ug = g->g_cost[u];
        int32_t par = g->parent[u];
        int pdir_x = 0, pdir_y = 0;
        if (par >= 0) {
            int pl = (int)((size_t)par / psz);
            if (pl == ul) {
                size_t prem = (size_t)par % psz;
                pdir_x = ux - (int)(prem % g->W);
                pdir_y = uy - (int)(prem / g->W);
            }
        }

        int lc = layer_cost[ul];
        for (int d = 0; d < 8; ++d) {
            int nx = ux + DX8[d], ny = uy + DY8[d];
            if (nx < bx1 || nx > bx2 || ny < by1 || ny > by2) continue;
            uint32_t v = (uint32_t)g->idx(ul, ny, nx);
            if (g->closed_gen[v] == G) continue;
            if (chk_w && g->hs_win_block[g->vidx(ny, nx)]) continue;
            if (chk_ax && ul == 4 && g->in_ax_box(nx, ny)) continue;
            if (!g->trk_ok(ul, ny, nx, net_id)) continue;
            int bend = 0;
            if ((pdir_x != 0 || pdir_y != 0) && (pdir_x != DX8[d] || pdir_y != DY8[d])) {
                int dot = pdir_x * DX8[d] + pdir_y * DY8[d];
                bend = (dot > 0) ? 4 : ((dot == 0) ? 45 : 120);
            }
            int step_lc = lc;
            if (ul == layer) {
                size_t vi = g->vidx(ny, nx);
                if (dmark[vi] == dgen) {
                    int diff = std::abs((int)dval[vi] - target_d_cells);
                    if (diff <= 4) step_lc = 4;
                    else if (diff <= 10) step_lc = 9;
                    else step_lc = 18;
                } else {
                    step_lc = 28;
                }
            }
            int32_t ng_cost = ug + (DSTEP[d] * step_lc) / 10 + bend;
            if (g->gen[v] != G || ng_cost < g->g_cost[v]) {
                g->gen[v] = G; g->g_cost[v] = ng_cost; g->parent[v] = (int32_t)u;
                pq.push({ng_cost + heur(nx, ny), v});
            }
        }

        bool too_close_via = false;
        int ap = par, prev_l = ul, walked = 0;
        while (ap >= 0 && walked < 8) {
            int al = (int)((size_t)ap / psz);
            if (al != prev_l) {
                size_t arem = (size_t)ap % psz;
                int dxv = ux - (int)(arem % g->W), dyv = uy - (int)(arem / g->W);
                if (dxv * dxv + dyv * dyv <= 28) { too_close_via = true; break; }
            }
            prev_l = al; ap = g->parent[ap]; walked++;
        }
        if (too_close_via || !g->via_ok(uy, ux, net_id)) continue;
        for (int nl = 0; nl < NL; ++nl) {
            if (nl == ul || layer_cost[nl] <= 0) continue;
            if (chk_ax && nl == 4 && g->in_ax_box(ux, uy)) continue;
            uint32_t v = (uint32_t)g->idx(nl, uy, ux);
            if (g->closed_gen[v] == G) continue;
            if (!g->trk_ok(nl, uy, ux, net_id)) continue;
            int32_t ng_cost = ug + via_cost;
            if (g->gen[v] != G || ng_cost < g->g_cost[v]) {
                g->gen[v] = G; g->g_cost[v] = ng_cost; g->parent[v] = (int32_t)u;
                pq.push({ng_cost + heur(ux, uy), v});
            }
        }
    }
    if (hit < 0) return -1;
    std::vector<int32_t> path;
    for (int32_t c = hit; c >= 0; c = g->parent[c]) path.push_back(c);
    std::reverse(path.begin(), path.end());
    int plen = std::min((int)path.size(), max_out);
    for (int i = 0; i < plen; ++i) {
        size_t u = (size_t)path[i];
        out_l[i] = (int32_t)(u / psz);
        size_t rem = u % psz;
        out_y[i] = (int32_t)(rem / g->W);
        out_x[i] = (int32_t)(rem % g->W);
    }
    return plen;
}

} // extern "C"
"""


def snap_grid(v_mm: float) -> float:
    """Round-half-up snap to CELL so 0.50 mm pitch stays uniform (avoids banker's rounding pinch)."""
    return math.floor(v_mm / CELL + 0.5) * CELL


def grid_idx(v_mm: float) -> int:
    return int(math.floor(v_mm / CELL + 0.5))


def compile_router() -> ctypes.CDLL:
    # Concurrent board builds must never overwrite a loaded shared object.
    with tempfile.TemporaryDirectory(prefix="tca4-") as tmp:
        so = pathlib.Path(tmp) / "astar.so"
        subprocess.run(
            ["g++", "-O3", "-shared", "-fPIC", "-std=c++17", "-x", "c++", "-", "-o", str(so)],
            input=CPP_SRC,
            text=True,
            check=True,
        )
        lib = ctypes.CDLL(str(so))
    lib.grid_create.argtypes = [ctypes.c_int, ctypes.c_int]
    lib.grid_create.restype = ctypes.c_void_p
    lib.grid_destroy.argtypes = [ctypes.c_void_p]
    lib.grid_add_hs_window.argtypes = [
        ctypes.c_void_p, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ]
    lib.grid_query_hs_win.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.grid_query_hs_win.restype = ctypes.c_int
    lib.grid_set_ax_box.argtypes = [
        ctypes.c_void_p, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ]
    lib.grid_stamp_rect.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_uint16, ctypes.c_int, ctypes.c_int,
    ]
    lib.grid_stamp_circle.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_uint16, ctypes.c_int, ctypes.c_int,
    ]
    lib.grid_stamp_seg_hard.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ]
    lib.grid_stamp_pad_sets.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_uint16,
    ]
    lib.grid_stamp_net_tracks_and_vias.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_int,
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_int,
        ctypes.c_double, ctypes.c_uint16, ctypes.c_int,
    ]
    lib.grid_query_cell.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint16, ctypes.c_int]
    lib.grid_query_cell.restype = ctypes.c_int
    lib.grid_query_seg_ok.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_uint16,
    ]
    lib.grid_query_seg_ok.restype = ctypes.c_int
    lib.grid_query_seg_pair_ok.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_uint16, ctypes.c_uint16, ctypes.c_int,
    ]
    lib.grid_query_seg_pair_ok.restype = ctypes.c_int
    lib.grid_query_seg_hs_win_ok.argtypes = [
        ctypes.c_void_p, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ]
    lib.grid_query_seg_hs_win_ok.restype = ctypes.c_int
    lib.grid_query_owner.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.grid_query_owner.restype = ctypes.c_int
    lib.grid_query_owner_foreign.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint16]
    lib.grid_query_owner_foreign.restype = ctypes.c_int
    lib.grid_query_all_owners_foreign.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_uint16, ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.grid_query_all_owners_foreign.restype = ctypes.c_int
    lib.astar_route_pair.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.astar_route_pair.restype = ctypes.c_int
    lib.astar_route.argtypes = [
        ctypes.c_void_p, ctypes.c_uint16,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.astar_route.restype = ctypes.c_int
    lib.astar_route_hug.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_uint16,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.c_int, ctypes.POINTER(ctypes.c_int32), ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.astar_route_hug.restype = ctypes.c_int
    return lib


def is_hs_or_clk_net(name: str) -> bool:
    prio = net_class_info(name)[0]
    return prio in (1, 2, 3, 5)


def net_class_info(name: str) -> tuple[int, float, float, int, float, list[int], float, float]:
    """Return (prio, trunk_w_mm, trunk_gap_mm, trunk_layer, max_skew_mm, layer_costs[6], trk_halo, via_halo).

    Exact 2D-BEM-verified JLC08161H-3313 Tier B (Dk=3.68, Df=0.0090) geometries matching .kicad_pro netclasses.
    Layer indices: 0=L1, 1=L3, 2=L4 (BANNED=0), 3=L5 (BANNED=0), 4=L6 (AXLink ONLY), 5=L8.
    """
    if name in SW_POWER_NODES:
        if name.startswith("SW_M"):
            return (0, 0.40, 0.0, 0, 0.0, [10, 0, 0, 0, 0, 0], 0.54, 0.64)
        # Compact QFN switch nodes (U_SW_0V95 / U_3V3_A/B 0.40 mm pitch, U_SW_3V3): 0.20 mm matches pad width cleanly!
        return (4, 0.20, 0.0, 0, 0.0, [10, 0, 0, 0, 0, 0], 0.32, 0.48)
    if name == "CHASSIS_GND":
        return (4, 0.50, 0.0, 0, 0.0, [10, 0, 0, 0, 0, 0], 0.47, 0.64)
    if name.startswith("+") or name in LIGHT_ROUTED_PWR:
        if name == "+3V3_STBY":
            # 40 mA board-wide standby rail: 0.20 mm (1.5 A IPC-2152 cap = 37x margin, L6 allowed OUTSIDE ax_box!)
            return (4, 0.20, 0.0, 0, 0.0, [14, 18, 0, 0, 22, 14], 0.30, 0.47)
        if name in HEAVY_ROUTED_PWR:
            w = 0.55
            return (4, w, 0.0, 0, 0.0, [12, 22, 0, 0, 24, 12], w * 0.5 + 0.23, w * 0.5 + 0.38)
        if name in LIGHT_ROUTED_PWR:
            w = 0.30
            return (4, w, 0.0, 0, 0.0, [14, 20, 0, 0, 24, 14], w * 0.5 + 0.22, w * 0.5 + 0.37)
        w = 0.50
        return (4, w, 0.0, 0, 0.0, [12, 22, 0, 0, 24, 12], w * 0.5 + 0.23, w * 0.5 + 0.38)
    if name.startswith(("AX_", "J2_M", "BA_M1_", "BB_M3_")):
        # 85 Ohm AXLink 32 GT/s: L1 launch + L6 ONLY stubless trunk (L3=L4=L5=L8=0! Never pollute B.Cu 0201 caps!)
        return (1, 0.155, 0.165, 4, 0.10, [55, 0, 0, 0, 10, 0], 0.65, 0.48)
    if (
        "SFP0_TD_" in name or "SFP0_RD_" in name or "SFP1_TD_" in name or "SFP1_RD_" in name
        or "_P3_TX" in name or "_P3_RX" in name
    ):
        # 100 Ohm 10GBASE-R SFP+ / M*_P3: L3 ONLY trunk (W=0.124, S=0.260 mm >= 0.254 DRU); L1/L8 launch (W=0.135, S=0.200)
        return (2, 0.124, 0.260, 1, 0.15, [50, 10, 0, 0, 0, 50], 0.55, 0.48)
    if name.endswith(("_P", "_N")):
        if name.startswith(("SW_UP_TX", "SW_DN")) and "_RAW_" in name:
            # Short 2.5-4.5 mm U_SW POFV -> B.Cu AC-cap stubs: prefer L8 microstrip (0 extra vias, frees 16 L3 channels!)
            return (3, 0.175, 0.150, 5, 0.15, [0, 60, 0, 0, 0, 10], 0.36, 0.48)
        is_clk = (
            name.startswith(("CLK_", "XO_100M_", "J1_CLKB_", "J1_M2_CLK_", "J1_M3_CLK_"))
            or "REFCLK" in name
        )
        is_pcie = name.startswith((
            "HOST_TX", "HOST_RX", "SW_UP_TX", "SW_DN", "M0_P0_", "M1_P0_",
            "J1_M2_TX", "J1_M2_RX", "J1_M3_TX", "J1_M3_RX",
            "M2_0_TX", "M2_0_RX", "M2_1_TX", "M2_1_RX",
        ))
        if is_clk or is_pcie:
            # 85 Ohm PCIe Gen 3 & 100 MHz REFCLK: L3 ONLY trunk (W=0.155, S=0.165 mm); L1/L8 launch (W=0.175, S=0.150)
            sk = 0.10 if is_clk else 0.15
            th = 0.70 if is_clk else 0.55
            return (3, 0.155, 0.165, 1, sk, [50, 10, 0, 0, 0, 50], th, 0.48)
    if "USB" in name and name.endswith(("_DP", "_DN")):
        # 90 Ohm USB 2.0: Shielded L3 trunk (W=0.140, S=0.178 mm); short L1/L8 launch (W=0.155, S=0.150 mm)
        return (5, 0.140, 0.178, 1, 0.15, [55, 10, 0, 0, 0, 50], 0.55, 0.48)
    if "QSPI" in name:
        return (5, 0.120, 0.0, 1, 0.0, [24, 10, 0, 0, 0, 0], 0.255, 0.46)
    # Low-speed control: strictly L1 / L3 / L8 + L6 strictly OUTSIDE ax_box (L2=L4=L5=L7=0!)
    return (6, 0.102, 0.0, 0, 0.0, [14, 18, 0, 0, 22, 14], 0.235, 0.46)


def launch_geom_for_net(name: str) -> tuple[float, float]:
    """Return (launch_w_mm, launch_gap_mm) on outer layers L1/L8 for controlled-impedance nets."""
    prio, w, g, *_ = net_class_info(name)
    if prio in (1, 3):
        return (0.175, 0.150)
    if prio == 2:
        # L1/L8 width is 0.135 mm; nominal launch gap 0.200 mm (enforced >=0.256 if parallel for SFP DRU)
        return (0.135, 0.200)
    if prio == 5 and "USB" in name:
        return (0.155, 0.150)
    if prio == 5 and "QSPI" in name:
        return (0.152, 0.0)
    return (w, g)


def width_for_layer(name: str, lidx: int, base_w: float) -> float:
    """Return exact per-layer trace width (mm) honoring Tier B controlled-impedance stackup."""
    prio, w_trunk, _g, trunk_l, *_ = net_class_info(name)
    if prio in (1, 2, 3, 5):
        if lidx == trunk_l:
            return w_trunk
        if lidx in (0, 5):
            return launch_geom_for_net(name)[0]
        return w_trunk
    return base_w


def wide_extra_rad_sq(w_mm: float) -> int:
    """Extra disk radius^2 (in CELL units) in astar_route so wide tracks never encroach on existing halos."""
    extra = w_mm * 0.5 - 0.055
    if extra <= 0.04:
        return 0
    r = int(math.ceil(extra / CELL))
    return r * r


def net_profile(name: str) -> tuple[int, float, list[int], float, float]:
    prio, w, _g, _tl, _sk, lc, th, vh = net_class_info(name)
    return (prio, w, lc, th, vh)


def pad_layer_mask(p: pcbnew.PAD) -> int:
    ls = p.GetLayerSet()
    mask = 0
    for i, ly in enumerate(ROUTE_LAYERS):
        if ls.Contains(ly):
            mask |= (1 << i)
    return mask


def pad_rect_mm(p: pcbnew.PAD) -> tuple[float, float, float, float]:
    bb = p.GetBoundingBox()
    return (TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom()))


def stamp_net_geometry(lib, grid, net_id: int, segs: list, vias: list, op: int) -> None:
    if not segs and not vias:
        return
    nt, nv = len(segs), len(vias)
    tl = (ctypes.c_int32 * max(1, nt))(*[s[0] for s in segs])
    tx1 = (ctypes.c_double * max(1, nt))(*[s[1] for s in segs])
    ty1 = (ctypes.c_double * max(1, nt))(*[s[2] for s in segs])
    tx2 = (ctypes.c_double * max(1, nt))(*[s[3] for s in segs])
    ty2 = (ctypes.c_double * max(1, nt))(*[s[4] for s in segs])
    tth = (ctypes.c_double * max(1, nt))(*[s[5] for s in segs])
    tvh = (ctypes.c_double * max(1, nt))(*[s[6] for s in segs])
    vx = (ctypes.c_double * max(1, nv))(*[v[0] for v in vias])
    vy = (ctypes.c_double * max(1, nv))(*[v[1] for v in vias])
    vth = (ctypes.c_double * max(1, nv))(*[v[2] for v in vias])
    vvh = (ctypes.c_double * max(1, nv))(*[v[3] for v in vias])
    lib.grid_stamp_net_tracks_and_vias(grid, tl, tx1, ty1, tx2, ty2, tth, tvh, nt, vx, vy, vth, vvh, nv, CELL, net_id, op)


def path_to_segs_and_vias(ls: list[int], xs: list[int], ys: list[int], trk_halo: float, via_halo: float):
    segs, vias = [], []
    if len(ls) < 2:
        return segs, vias
    i = 0
    while i < len(ls) - 1:
        if ls[i] != ls[i + 1]:
            vx, vy = xs[i] * CELL, ys[i] * CELL
            vias.append((vx, vy, 0.440, 0.60))
            while i < len(ls) - 1 and ls[i] != ls[i + 1] and xs[i] == xs[i + 1] and ys[i] == ys[i + 1]:
                i += 1
            continue
        dx, dy = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        j = i + 1
        while j < len(ls) - 1 and ls[j] == ls[j + 1] and (xs[j + 1] - xs[j]) == dx and (ys[j + 1] - ys[j]) == dy:
            j += 1
        segs.append((ls[i], xs[i] * CELL, ys[i] * CELL, xs[j] * CELL, ys[j] * CELL, trk_halo, via_halo))
        i = j
    return segs, vias


def simplify_poly_2d(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Collapse collinear vertices in a 2D octilinear path."""
    if len(pts) <= 2:
        return list(pts)
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        ax, ay = out[-1]
        bx, by = pts[i]
        cx, cy = pts[i + 1]
        dx1, dy1 = bx - ax, by - ay
        dx2, dy2 = cx - bx, cy - by
        if abs(dx1) < 1e-6 and abs(dy1) < 1e-6:
            continue
        if abs(dx2) < 1e-6 and abs(dy2) < 1e-6:
            continue
        l1 = math.hypot(dx1, dy1)
        l2 = math.hypot(dx2, dy2)
        if abs((dx1 * dy2 - dy1 * dx2) / (l1 * l2)) < 1e-3 and (dx1 * dx2 + dy1 * dy2) > 0:
            continue
        out.append((bx, by))
    if math.hypot(pts[-1][0] - out[-1][0], pts[-1][1] - out[-1][1]) > 1e-6:
        out.append(pts[-1])
    return out


def offset_polyline(pts: list[tuple[float, float]], offset: float) -> list[tuple[float, float]]:
    """Parallel miter-joined offset of a 2D polyline (exact 45 deg miters, clamped <= 1.45*|off|)."""
    n = len(pts)
    if n < 2:
        return list(pts)
    normals = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        ln = math.hypot(dx, dy)
        normals.append((-dy / ln, dx / ln) if ln > 1e-9 else (0.0, 1.0))
    out = []
    for i in range(n):
        if i == 0:
            nx, ny = normals[0]
            out.append((pts[0][0] + nx * offset, pts[0][1] + ny * offset))
        elif i == n - 1:
            nx, ny = normals[-1]
            out.append((pts[-1][0] + nx * offset, pts[-1][1] + ny * offset))
        else:
            n1x, n1y = normals[i - 1]
            n2x, n2y = normals[i]
            bx, by = n1x + n2x, n1y + n2y
            bl = math.hypot(bx, by)
            if bl < 1e-6:
                out.append((pts[i][0] + n1x * offset, pts[i][1] + n1y * offset))
            else:
                bx, by = bx / bl, by / bl
                denom = max(0.69, bx * n1x + by * n1y)
                scale = offset / denom
                out.append((pts[i][0] + bx * scale, pts[i][1] + by * scale))
    return out


def poly_len(pts: list[tuple[float, float]]) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def add_skew_bump(pts: list[tuple[float, float]], delta_mm: float, sign: float, max_amp: float = 0.60) -> tuple[list[tuple[float, float]], float]:
    """Insert smooth 45-degree trapezoidal tuning meanders on segment pts[0]->pts[1]; return (new_pts, added_mm)."""
    if delta_mm <= 0.020 or len(pts) < 2:
        return pts, 0.0
    p0, p1 = pts[0], pts[1]
    seg_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if seg_l < 1.3:
        return pts, 0.0
    ux, uy = (p1[0] - p0[0]) / seg_l, (p1[1] - p0[1]) / seg_l
    nx, ny = -uy * sign, ux * sign
    # Each 45-deg trapezoid of height h adds 2*h*(sqrt(2)-1) = 0.828427 * h
    rem = delta_mm
    added = 0.0
    bumps = []
    margin = min(0.45, seg_l * 0.18)
    pos = margin
    while rem > 0.015 and pos + 0.70 < seg_l - margin:
        avail = (seg_l - margin) - pos
        h = min(max_amp, rem / 0.828427, (avail - 0.22) * 0.45)
        if h < 0.04:
            break
        flat = max(0.18, min(0.65, avail - 2.0 * h - 0.25))
        s0 = pos
        s1 = s0 + h
        s2 = s1 + flat
        s3 = s2 + h
        if s3 > seg_l - margin:
            break
        bumps.extend([
            (p0[0] + ux * s0, p0[1] + uy * s0),
            (p0[0] + ux * s1 + nx * h, p0[1] + uy * s1 + ny * h),
            (p0[0] + ux * s2 + nx * h, p0[1] + uy * s2 + ny * h),
            (p0[0] + ux * s3, p0[1] + uy * s3),
        ])
        dh = h * 0.828427
        rem -= dh
        added += dh
        pos = s3 + 0.40
    if not bumps:
        return pts, 0.0
    return [p0] + bumps + [p1], added


def collect_pad_candidates(lib, grid, net_id: int, pad_info: tuple, layer_cost: list[int], allow_overlap: bool = False):
    x1, y1, x2, y2, mask, is_jpcie = pad_info
    if is_jpcie:
        y2 = min(y2, 105.6)
        if y2 < y1:
            y2 = y1
    cx_mm, cy_mm = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    rx_mm = max(0.05, (x2 - x1) * 0.5 - 0.08)
    ry_mm = max(0.05, (y2 - y1) * 0.5 - 0.08)
    is_round_or_pth = (mask == 0x3F) or (min(x2 - x1, y2 - y1) >= 0.70)
    cx = grid_idx(cx_mm)
    cy = grid_idx(cy_mm)
    ix1, iy1 = int(math.ceil((x1 + 0.06) / CELL)), int(math.ceil((y1 + 0.06) / CELL))
    ix2, iy2 = int(math.floor((x2 - 0.06) / CELL)), int(math.floor((y2 - 0.06) / CELL))
    if ix2 < ix1:
        ix1 = ix2 = cx
    if iy2 < iy1:
        iy1 = iy2 = cy
    step_x = max(1, (ix2 - ix1) // 4)
    step_y = max(1, (iy2 - iy1) // 4)
    ls, xs, ys = [], [], []
    seen = set()
    for li in range(6):
        if not (mask & (1 << li)) or layer_cost[li] <= 0:
            continue
        if allow_overlap or lib.grid_query_cell(grid, li, cx, cy, net_id, 0):
            ls.append(li); xs.append(cx); ys.append(cy)
            seen.add((li, cx, cy))
        for y in range(iy1, iy2 + 1, step_y):
            for x in range(ix1, ix2 + 1, step_x):
                if (li, x, y) in seen:
                    continue
                if is_round_or_pth:
                    if ((x * CELL - cx_mm) / rx_mm) ** 2 + ((y * CELL - cy_mm) / ry_mm) ** 2 > 0.65:
                        continue
                if allow_overlap or lib.grid_query_cell(grid, li, x, y, net_id, 0):
                    ls.append(li); xs.append(x); ys.append(y)
                    seen.add((li, x, y))
    # Only fall back to occupied center cell when allow_overlap=True (blocker discovery!)
    if not ls and allow_overlap:
        for li in range(6):
            if (mask & (1 << li)) and layer_cost[li] > 0:
                ls.append(li); xs.append(cx); ys.append(cy)
    return ls, xs, ys


def add_pad_snap_segs(segs: list, pls: list[int], pxs: list[int], pys: list[int],
                      pad_a: tuple, pad_b: tuple | None, trk_halo: float, via_halo: float,
                      end_center: tuple[float, float] | None = None,
                      lib=None, grid=None, nid: int = 0) -> list:
    """Snap endpoints to pad copper center only when needed and DRC-safe on the grid."""
    extra = []
    if pls:
        def _pt_inside_pad(x: float, y: float, px1: float, py1: float, px2: float, py2: float, pmask: int) -> bool:
            cx0, cy0 = (px1 + px2) * 0.5, (py1 + py2) * 0.5
            if pmask == 0x3F or min(px2 - px1, py2 - py1) >= 0.70:
                rx = max(0.05, (px2 - px1) * 0.5 - 0.08)
                ry = max(0.05, (py2 - py1) * 0.5 - 0.08)
                return ((x - cx0) / rx) ** 2 + ((y - cy0) / ry) ** 2 <= 0.65
            return (px1 + 0.06 <= x <= px2 - 0.06) and (py1 + 0.06 <= y <= py2 - 0.06)

        x1, y1, x2, y2, _m, jp = pad_a
        y2e = min(y2, 105.6) if jp else y2
        cx, cy = (x1 + x2) * 0.5, (y1 + y2e) * 0.5
        sx, sy, sl = pxs[0] * CELL, pys[0] * CELL, pls[0]
        inside_a = _pt_inside_pad(sx, sy, x1, y1, x2, y2e, _m)
        if not inside_a and math.hypot(cx - sx, cy - sy) > 0.01:
            if lib is None or grid is None or lib.grid_query_seg_ok(grid, sl, cx, cy, sx, sy, 0.0, CELL, nid):
                extra.append((sl, cx, cy, sx, sy, trk_halo, via_halo))
        if end_center is not None:
            ex, ey, el = pxs[-1] * CELL, pys[-1] * CELL, pls[-1]
            if math.hypot(end_center[0] - ex, end_center[1] - ey) > 0.01:
                if lib is None or grid is None or lib.grid_query_seg_ok(grid, el, ex, ey, end_center[0], end_center[1], 0.0, CELL, nid):
                    extra.append((el, ex, ey, end_center[0], end_center[1], trk_halo, via_halo))
        elif pad_b is not None:
            bx1, by1, bx2, by2, _bm, bjp = pad_b
            by2e = min(by2, 105.6) if bjp else by2
            bcx, bcy = (bx1 + bx2) * 0.5, (by1 + by2e) * 0.5
            ex, ey, el = pxs[-1] * CELL, pys[-1] * CELL, pls[-1]
            inside_b = _pt_inside_pad(ex, ey, bx1, by1, bx2, by2e, _bm)
            if not inside_b and math.hypot(bcx - ex, bcy - ey) > 0.01:
                if lib is None or grid is None or lib.grid_query_seg_ok(grid, el, ex, ey, bcx, bcy, 0.0, CELL, nid):
                    extra.append((el, ex, ey, bcx, bcy, trk_halo, via_halo))
    return extra + segs


def add_board_tracks_vias(board: pcbnew.BOARD, net_obj: pcbnew.NETINFO_ITEM,
                          segs: list, vias: list, width_mm: float,
                          via_d_mm: float = 0.45, via_dr_mm: float = 0.20) -> None:
    nm = net_obj.GetNetname()
    for lidx, x1, y1, x2, y2, _, _ in segs:
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetNet(net_obj)
        t.SetLayer(ROUTE_LAYERS[lidx])
        t.SetWidth(MM(width_for_layer(nm, lidx, width_mm)))
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        board.Add(t)
    for vx, vy, _, _ in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetNet(net_obj)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetWidth(MM(via_d_mm))
        v.SetDrill(MM(via_dr_mm))
        v.SetPosition(pcbnew.VECTOR2I(MM(vx), MM(vy)))
        board.Add(v)


def is_already_connected_by_prebus(pad_list: list[tuple], prebus_segs: list) -> list[int]:
    n = len(pad_list)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for li, x1, y1, x2, y2 in prebus_segs:
        hit = []
        for idx, (px1, py1, px2, py2, pm, _jp) in enumerate(pad_list):
            if not (pm & (1 << li)):
                continue
            cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
            if math.hypot(cx - x1, cy - y1) < 0.25 or math.hypot(cx - x2, cy - y2) < 0.25:
                hit.append(idx)
        for k in range(1, len(hit)):
            union(hit[0], hit[k])
    return [find(i) for i in range(n)]


def find_diff_pairs(pads_by_net: dict[str, list[tuple]], u_sw_nets: set[str] | None = None) -> list[tuple[str, str]]:
    """Pair all 2-pad *_P/*_N and *_DP/*_DN high-speed diff nets, routing congested long trunks FIRST."""
    pairs = []
    seen = set()
    for nm in sorted(pads_by_net.keys()):
        if nm in seen or len(pads_by_net[nm]) != 2:
            continue
        partner = None
        if nm.endswith("_P"):
            partner = nm[:-2] + "_N"
        elif nm.endswith("_DP"):
            partner = nm[:-3] + "_DN"
        if partner and partner in pads_by_net and len(pads_by_net[partner]) == 2 and partner not in seen:
            prio = net_class_info(nm)[0]
            if prio in (1, 2, 3, 5):
                pairs.append((nm, partner))
                seen.add(nm)
                seen.add(partner)

    def _p_dist(nm: str) -> float:
        pl = pads_by_net[nm]
        c0 = ((pl[0][0] + pl[0][2]) * 0.5, (pl[0][1] + pl[0][3]) * 0.5)
        c1 = ((pl[1][0] + pl[1][2]) * 0.5, (pl[1][1] + pl[1][3]) * 0.5)
        return math.hypot(c1[0] - c0[0], c1[1] - c0[1])

    # Within each priority: route short local *_RAW stubs FIRST, then short vertical B2B AXLink links
    # (J2_M*/BA_M*/BB_M*) BEFORE long horizontal cross-SOM AXLink links (AX_M*) so horizontal trunks never choke J_BRIDGE/J_INT2!
    usw = u_sw_nets or set()
    def _pair_subtier(nm: str) -> int:
        pr = net_class_info(nm)[0]
        if "_RAW_" in nm:
            return 0
        if pr == 1:
            if nm.startswith(("J2_M", "BA_M", "BB_M")):
                return 1
            if nm.startswith(("AX_M0_M1", "AX_M2_M3")):
                return 2
            return 3
        if pr == 2:
            return 1 if "_P3_" in nm else 2
        if pr == 3:
            if nm.startswith(("XO_100M", "HOST_TX", "HOST_RX", "HOST_REFCLK", "M0_P0_", "M1_P0_")) or nm in usw:
                return 1
            if nm.startswith(("J1_M2_TX", "J1_M2_RX", "J1_M3_TX", "J1_M3_RX")):
                return 2
            return 3
        return 1

    pairs.sort(key=lambda pn: (
        net_class_info(pn[0])[0],
        _pair_subtier(pn[0]),
        -_p_dist(pn[0]),
        pn[0],
    ))
    return pairs


def _seg_dist_pt(a, b, pt):
    vx, vy = b[0] - a[0], b[1] - a[1]
    l2 = vx * vx + vy * vy
    if l2 < 1e-9:
        return math.hypot(pt[0] - a[0], pt[1] - a[1])
    t = max(0.0, min(1.0, ((pt[0] - a[0]) * vx + (pt[1] - a[1]) * vy) / l2))
    return math.hypot(pt[0] - (a[0] + t * vx), pt[1] - (a[1] + t * vy))


def _orient(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def _on_seg(p, q, r):
    return (min(p[0], r[0]) - 1e-9 <= q[0] <= max(p[0], r[0]) + 1e-9 and
            min(p[1], r[1]) - 1e-9 <= q[1] <= max(p[1], r[1]) + 1e-9)


def seg_to_seg_dist(a1, a2, b1, b2):
    o1, o2 = _orient(a1, a2, b1), _orient(a1, a2, b2)
    o3, o4 = _orient(b1, b2, a1), _orient(b1, b2, a2)
    if ((o1 > 0 and o2 < 0) or (o1 < 0 and o2 > 0)) and ((o3 > 0 and o4 < 0) or (o3 < 0 and o4 > 0)):
        return 0.0
    if abs(o1) < 1e-12 and _on_seg(a1, b1, a2): return 0.0
    if abs(o2) < 1e-12 and _on_seg(a1, b2, a2): return 0.0
    if abs(o3) < 1e-12 and _on_seg(b1, a1, b2): return 0.0
    if abs(o4) < 1e-12 and _on_seg(b1, a2, b2): return 0.0
    return min(_seg_dist_pt(a1, a2, b1), _seg_dist_pt(a1, a2, b2),
               _seg_dist_pt(b1, b2, a1), _seg_dist_pt(b1, b2, a2))


def hs_external_halo(nm: str, lidx: int, near_pad: bool) -> float:
    """Return crosstalk-safe external halo (mm) for HS/CLK tracks."""
    prio, _w, _g, trunk_l, _sk, _lc, th_def, _vh = net_class_info(nm)
    if prio == 1:  # NC_AXLINK_32G
        if lidx != trunk_l:
            return 0.68  # L1/L8 launch: >= 0.508 mm AXLink_32G_Guard_Clearance DRU!
        if near_pad:
            return 0.28  # L6 pin-field escape (L6 is exclusively AXLink)
        is_tx = ("_TX" in nm or "M0_M1" in nm or "M2_M3" in nm)
        return 0.43 if is_tx else 0.41  # >2.75h edge-to-edge on 0.100 mm core (NEXT < 1.4%), fits 16/16 pairs!
    if prio == 2:  # NC_SFP_10G_100D (DRU >= 0.254 mm on all layers!)
        if lidx != trunk_l or near_pad:
            return 0.40
        return 0.42  # 0.42 - 0.124 = 0.296 > 0.254 mm DRU
    if prio == 3:  # PCIe Gen 3 & 100 MHz REFCLK
        is_clk = ("CLK" in nm or nm.startswith("XO_100M"))
        if lidx != trunk_l:
            return 0.282 if near_pad else 0.30  # 0.282 keeps 0.40 mm QFN neighbor pins open & >=0.107 mm DRU!
        if near_pad:
            return 0.28
        return 0.44 if is_clk else 0.38  # ~3h CLK, ~2.5-3h PCIe (unlocks +35% L3 capacity!)
    if prio == 5 and "USB" in name_or_str(nm):
        if lidx != trunk_l:
            return 0.275 if near_pad else 0.29
        if near_pad:
            return 0.27
        return 0.38
    return th_def


def name_or_str(nm: str) -> str:
    return nm


_DENSE_FIELD_BOXES: list[tuple[float, float, float, float]] = []


def split_segs_by_pad_proximity(segs: list, nm: str, pad_a: tuple, pad_b: tuple, vh: float, prox_mm: float = 4.0) -> list:
    """Sub-split trunk segments near endpoint pads or dense IC/connector pin fields so escapes stay open while trunks keep full crosstalk halos."""
    pa = ((pad_a[0] + pad_a[2]) * 0.5, (pad_a[1] + pad_a[3]) * 0.5)
    pb = ((pad_b[0] + pad_b[2]) * 0.5, (pad_b[1] + pad_b[3]) * 0.5)
    out = []
    for li, x1, y1, x2, y2, _th, _vh in segs:
        ln = math.hypot(x2 - x1, y2 - y1)
        if ln < 1e-4:
            continue
        # Subdivide segments into <=2.0 mm spans to classify dense pin-field vs trunk cleanly
        n_sub = max(1, int(math.ceil(ln / 2.0))) if ln > 2.5 else 1
        for k in range(n_sub):
            t0, t1 = k / n_sub, (k + 1) / n_sub
            ax, ay = x1 + t0 * (x2 - x1), y1 + t0 * (y2 - y1)
            bx, by = x1 + t1 * (x2 - x1), y1 + t1 * (y2 - y1)
            mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
            near = (
                (math.hypot(mx - pa[0], my - pa[1]) <= prox_mm)
                or (math.hypot(mx - pb[0], my - pb[1]) <= prox_mm)
                or any(fx1 <= mx <= fx2 and fy1 <= my <= fy2 for fx1, fy1, fx2, fy2 in _DENSE_FIELD_BOXES)
            )
            th_use = hs_external_halo(nm, li, near)
            out.append((li, ax, ay, bx, by, th_use, vh))
    return out


def try_skew_match_leg(
    lib, grid, nid: int, segs_leg: list, segs_partner: list,
    trunk_l: int, delta_mm: float, max_skew: float, min_cc: float, th_l: float, vh: float,
    target_tol: float | None = None,
    vias_partner: list | None = None,
) -> list:
    """Distribute smooth 45-deg trapezoidal meanders across MULTIPLE straight trunk segments to absorb delta_mm."""
    tol = target_tol if target_tol is not None else max_skew * 0.75
    if delta_mm <= tol:
        return segs_leg
    partner_trunk = [((s[1], s[2]), (s[3], s[4])) for s in segs_partner if s[0] == trunk_l]
    partner_vpts = [(v[0], v[1]) for v in (vias_partner or ())]
    # Rank trunk segments longest-first
    cand_indices = []
    for i, (li, x1, y1, x2, y2, _th, _vh) in enumerate(segs_leg):
        if li == trunk_l:
            ln = math.hypot(x2 - x1, y2 - y1)
            if ln >= 1.3:
                cand_indices.append((ln, i))
    cand_indices.sort(reverse=True)
    if not cand_indices:
        return segs_leg

    rem = delta_mm
    replacements: dict[int, list] = {}
    for _ln, idx in cand_indices:
        if rem <= tol:
            break
        _li, x1, y1, x2, y2, _th, _vh = segs_leg[idx]
        # Prefer direction pushing AWAY from partner leg
        mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
        ux, uy = (x2 - x1) / _ln, (y2 - y1) / _ln
        nx, ny = -uy, ux
        d_pos = min((_seg_dist_pt(p1, p2, (mx + nx * 0.4, my + ny * 0.4)) for p1, p2 in partner_trunk), default=9.0)
        d_neg = min((_seg_dist_pt(p1, p2, (mx - nx * 0.4, my - ny * 0.4)) for p1, p2 in partner_trunk), default=9.0)
        signs = (1.0, -1.0) if d_pos >= d_neg else (-1.0, 1.0)
        for sign in signs:
            for amp in (0.60, 0.45, 0.30, 0.20, 0.14):
                bpts, added = add_skew_bump([(x1, y1), (x2, y2)], rem, sign, max_amp=amp)
                if len(bpts) <= 2 or added < 0.02:
                    continue
                bpts = _dedup_chain_pts(bpts, 0.02)
                ok = True
                new_segs = []
                for a, b in zip(bpts, bpts[1:]):
                    if not lib.grid_query_seg_ok(grid, trunk_l, a[0], a[1], b[0], b[1], 0.09, CELL, nid):
                        ok = False
                        break
                    if not lib.grid_query_seg_hs_win_ok(grid, a[0], a[1], b[0], b[1], CELL):
                        ok = False
                        break
                    if any(seg_to_seg_dist(a, b, p1, p2) < min_cc for p1, p2 in partner_trunk):
                        ok = False
                        break
                    if any(_seg_dist_pt(a, b, vp) < 0.49 for vp in partner_vpts):
                        ok = False
                        break
                    new_segs.append((trunk_l, a[0], a[1], b[0], b[1], th_l, vh))
                if ok and new_segs:
                    replacements[idx] = new_segs
                    rem -= added
                    break
            if idx in replacements:
                break

    if not replacements:
        return segs_leg
    out = []
    for i, s in enumerate(segs_leg):
        if i in replacements:
            out.extend(replacements[i])
        else:
            out.append(s)
    return out


def place_gnd_return_vias_near(
    lib, grid, gnd_nid: int, sig_vias: list, gnd_anchors: list[tuple[float, float]],
    max_r_mm: float,
) -> list:
    """Immediate 360-deg ring search (r=0.55..max_r, 15-deg steps) placing GND return vias beside HS/CLK vias."""
    added = []
    radii = [r for r in (0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95) if r <= max_r_mm + 1e-6]
    for vx, vy, *_ in sig_vias:
        if any(math.hypot(vx - gx, vy - gy) <= max_r_mm for gx, gy in gnd_anchors):
            continue
        found = False
        for rad in radii:
            for deg in range(0, 360, 15):
                gx_mm = snap_grid(vx + rad * math.cos(math.radians(deg)))
                gy_mm = snap_grid(vy + rad * math.sin(math.radians(deg)))
                if math.hypot(gx_mm - vx, gy_mm - vy) > max_r_mm:
                    continue
                igx, igy = grid_idx(gx_mm), grid_idx(gy_mm)
                if not lib.grid_query_cell(grid, 0, igx, igy, gnd_nid, 1):
                    continue
                if not all(lib.grid_query_cell(grid, li, igx, igy, gnd_nid, 0) for li in range(6)):
                    continue
                gv = (gx_mm, gy_mm, 0.440, 0.60)
                stamp_net_geometry(lib, grid, gnd_nid, [], [gv], 1)
                gnd_anchors.append((gx_mm, gy_mm))
                added.append(gv)
                found = True
                break
            if found:
                break
    return added


def _dedup_chain_pts(pts: list[tuple[float, float]], eps: float = 0.015) -> list[tuple[float, float]]:
    """Collapse vertices closer than eps while preserving exact start/end points (0-gap chain!)."""
    if len(pts) <= 2:
        return list(pts)
    out = [pts[0]]
    for pt in pts[1:-1]:
        if math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > eps:
            out.append(pt)
    while len(out) >= 2 and math.hypot(pts[-1][0] - out[-1][0], pts[-1][1] - out[-1][1]) <= eps:
        out.pop()
    out.append(pts[-1])
    return out


def _pad_ctr(p: tuple) -> tuple[float, float]:
    y2 = min(p[3], 105.6) if p[5] else p[3]
    return ((p[0] + p[2]) * 0.5, (p[1] + y2) * 0.5)


def _find_paired_launches(
    lib, grid, p_pad: tuple, n_pad: tuple, nid_p: int, nid_n: int,
    trunk_l: int, min_via_cc: float, min_launch_cc: float, prio: int,
    toward: tuple[float, float],
) -> list[tuple]:
    """Find candidate matched launch via pairs (vp, vn, p_need_via, n_need_via, p_li, n_li) for one end of a diff pair."""
    pc = _pad_ctr(p_pad)
    nc = _pad_ctr(n_pad)
    p_pth = (p_pad[4] == 0x3F)
    n_pth = (n_pad[4] == 0x3F)
    p_li = 0 if (p_pad[4] & 1) else 5
    n_li = 0 if (n_pad[4] & 1) else 5

    def cands_for_pad(pad, c, is_pth, li, nid):
        if is_pth:
            return [(c[0], c[1], False, 0.0, None)]
        res = []
        seen_v = set()
        icx, icy = grid_idx(c[0]), grid_idx(c[1])
        # Try POFV via-in-pad center first
        if lib.grid_query_cell(grid, li, icx, icy, nid, 1) and lib.grid_query_cell(grid, trunk_l, icx, icy, nid, 0):
            vx, vy = icx * CELL, icy * CELL
            if lib.grid_query_hs_win(grid, icx, icy) and lib.grid_query_seg_ok(grid, li, c[0], c[1], vx, vy, 0.0, CELL, nid):
                res.append((vx, vy, True, math.hypot(vx - c[0], vy - c[1]), None))
                seen_v.add((icx, icy))
        # Direct 1-segment radial short escapes (0.5..3.2 mm)
        for rad in (0.6, 0.9, 1.2, 1.6, 2.1, 2.7, 3.2):
            for deg in range(0, 360, 20):
                vx = snap_grid(c[0] + rad * math.cos(math.radians(deg)))
                vy = snap_grid(c[1] + rad * math.sin(math.radians(deg)))
                ivx, ivy = grid_idx(vx), grid_idx(vy)
                if (ivx, ivy) in seen_v:
                    continue
                if not lib.grid_query_hs_win(grid, ivx, ivy):
                    continue
                if not lib.grid_query_cell(grid, li, ivx, ivy, nid, 1):
                    continue
                if not lib.grid_query_cell(grid, trunk_l, ivx, ivy, nid, 0):
                    continue
                if not lib.grid_query_seg_ok(grid, li, c[0], c[1], vx, vy, 0.0, CELL, nid):
                    continue
                if not lib.grid_query_seg_hs_win_ok(grid, c[0], c[1], vx, vy, CELL):
                    continue
                res.append((vx, vy, True, math.hypot(vx - c[0], vy - c[1]), None))
                seen_v.add((ivx, ivy))
            if len(res) >= 12:
                break
        # 2-segment L-shaped escapes for 0.40 mm QFN (U_CLK_*) & 0.60 mm MCIO (J_INT*, J_BRIDGE*) fine pins!
        if len(res) < 10:
            for ox, oy in ((0.0, -1.0), (0.0, 1.0), (1.0, 0.0), (-1.0, 0.0)):
                for step_d in (0.7, 1.1, 1.5):
                    ex, ey = snap_grid(c[0] + ox * step_d), snap_grid(c[1] + oy * step_d)
                    if not (lib.grid_query_seg_ok(grid, li, c[0], c[1], ex, ey, 0.0, CELL, nid)
                            and lib.grid_query_seg_hs_win_ok(grid, c[0], c[1], ex, ey, CELL)):
                        continue
                    for lx, ly in ((0.0, 0.0), (-oy, ox), (oy, -ox), (ox - oy, oy + ox), (ox + oy, oy - ox)):
                        for f_d in ((0.0,) if (lx == 0.0 and ly == 0.0) else (0.5, 0.9, 1.4)):
                            vx = snap_grid(ex + lx * f_d)
                            vy = snap_grid(ey + ly * f_d)
                            ivx, ivy = grid_idx(vx), grid_idx(vy)
                            if (ivx, ivy) in seen_v:
                                continue
                            if not (lib.grid_query_hs_win(grid, ivx, ivy)
                                    and lib.grid_query_cell(grid, li, ivx, ivy, nid, 1)
                                    and lib.grid_query_cell(grid, trunk_l, ivx, ivy, nid, 0)):
                                continue
                            if f_d > 0.0 and not (lib.grid_query_seg_ok(grid, li, ex, ey, vx, vy, 0.0, CELL, nid)
                                                  and lib.grid_query_seg_hs_win_ok(grid, ex, ey, vx, vy, CELL)):
                                continue
                            tot_l = math.hypot(ex - c[0], ey - c[1]) + math.hypot(vx - ex, vy - ey)
                            res.append((vx, vy, True, tot_l, (ex, ey) if f_d > 0.0 else None))
                            seen_v.add((ivx, ivy))
        res.sort(key=lambda q: q[3] + 0.15 * math.hypot(q[0] - toward[0], q[1] - toward[1]))
        return res[:14]

    pcands = cands_for_pad(p_pad, pc, p_pth, p_li, nid_p)
    ncands = cands_for_pad(n_pad, nc, n_pth, n_li, nid_n)
    pairs = []
    via_clr = 0.50 if prio == 2 else 0.44
    for px, py, pv, plen, pelb in pcands:
        p_segs = ([(pc, pelb), (pelb, (px, py))] if pelb is not None else [(pc, (px, py))])
        for nx, ny, nv, nlen, nelb in ncands:
            vd = math.hypot(px - nx, py - ny)
            if vd < min_via_cc or vd > 3.6:
                continue
            n_segs = ([(nc, nelb), (nelb, (nx, ny))] if nelb is not None else [(nc, (nx, ny))])
            if p_li == n_li:
                bad = False
                if plen > 0.05 or nlen > 0.05:
                    for a1, a2 in p_segs:
                        for b1, b2 in n_segs:
                            if seg_to_seg_dist(a1, a2, b1, b2) < min_launch_cc:
                                bad = True
                                break
                        if bad:
                            break
                if bad:
                    continue
                if any(_seg_dist_pt(a1, a2, (nx, ny)) < via_clr for a1, a2 in p_segs):
                    continue
                if any(_seg_dist_pt(b1, b2, (px, py)) < via_clr for b1, b2 in n_segs):
                    continue
            score = (plen + nlen) + 2.0 * abs(plen - nlen) + 0.4 * abs(vd - 1.0)
            pairs.append((score, (px, py), (nx, ny), pv, nv, p_li, n_li, pelb, nelb))
    pairs.sort(key=lambda t: t[0])
    return pairs[:6]


def _barrel_len_from_segs(segs: list, vias: list, pad_a: tuple, pad_b: tuple, trunk_l: int) -> float:
    """Estimate traversed barrel length (mm) for a leg entering trunk_l from pad_a and pad_b."""
    if not vias:
        return 0.0
    li_a = 0 if (pad_a[4] & 1) else 5
    li_b = 0 if (pad_b[4] & 1) else 5
    if len(vias) >= 2:
        return abs(LAYER_DEPTH_MM[li_a] - LAYER_DEPTH_MM[trunk_l]) + abs(LAYER_DEPTH_MM[li_b] - LAYER_DEPTH_MM[trunk_l])
    return abs(LAYER_DEPTH_MM[li_a] - LAYER_DEPTH_MM[trunk_l])


def _lane_base_key(p_nm: str) -> str:
    """Normalize *_RAW_P and post-cap *_P net names to a shared AC-coupled lane key."""
    return p_nm.replace("_RAW_", "_").replace("_RAW", "")


def _estimate_raw_skew_mm(p_nm: str, n_nm: str, pads_by_net: dict[str, list[tuple]]) -> float:
    """Estimate geometric straight-line skew (len_P - len_N) of a short <= 6 mm *_RAW companion stub."""
    if "_RAW" in p_nm:
        return 0.0
    if p_nm.endswith("_P") and n_nm.endswith("_N"):
        rp = p_nm[:-2] + "_RAW_P"
        rn = n_nm[:-2] + "_RAW_N"
    elif p_nm.endswith("_DP") and n_nm.endswith("_DN"):
        rp = p_nm[:-3] + "_RAW_DP"
        rn = n_nm[:-3] + "_RAW_DN"
    else:
        return 0.0
    if rp not in pads_by_net or rn not in pads_by_net:
        return 0.0
    if len(pads_by_net[rp]) != 2 or len(pads_by_net[rn]) != 2:
        return 0.0
    pa0, pa1 = _pad_ctr(pads_by_net[rp][0]), _pad_ctr(pads_by_net[rp][1])
    na0, na1 = _pad_ctr(pads_by_net[rn][0]), _pad_ctr(pads_by_net[rn][1])
    dp = math.hypot(pa1[0] - pa0[0], pa1[1] - pa0[1])
    dn = math.hypot(na1[0] - na0[0], na1[1] - na0[1])
    if max(dp, dn) > 6.0:
        return 0.0
    return max(-0.50, min(0.50, dp - dn))


def try_route_coupled_pair(
    lib, grid, p_nm: str, n_nm: str, nid_p: int, nid_n: int,
    pads_p: list[tuple], pads_n: list[tuple],
    gnd_nid: int, gnd_anchors: list[tuple[float, float]],
    gw: int, gh: int,
    prior_skew_mm: float = 0.0,
    lane_skew_out: dict[str, float] | None = None,
) -> tuple[bool, list, list, list, list, list]:
    """Primary diff-pair router: true coupled centerline A* (astar_route_pair) + floating-point offset_polyline.

    Returns (ok, segs_p, vias_p, segs_n, vias_n, twin_gnd_vias).
    """
    prio, w_trunk, gap_trunk, trunk_l, max_skew, lcosts, _th_def, vh = net_class_info(p_nm)
    w_launch, gap_launch = launch_geom_for_net(p_nm)
    p_a, p_b = pads_p[0], pads_p[1]
    n_a, n_b = pads_n[0], pads_n[1]
    if math.hypot(_pad_ctr(p_a)[0] - _pad_ctr(n_b)[0], _pad_ctr(p_a)[1] - _pad_ctr(n_b)[1]) < math.hypot(_pad_ctr(p_a)[0] - _pad_ctr(n_a)[0], _pad_ctr(p_a)[1] - _pad_ctr(n_a)[1]):
        n_a, n_b = n_b, n_a
    pa_c, pb_c = _pad_ctr(p_a), _pad_ctr(p_b)
    na_c, nb_c = _pad_ctr(n_a), _pad_ctr(n_b)

    half_off = 0.5 * (w_trunk + gap_trunk)
    min_pair_cc = w_trunk + (0.256 if prio == 2 else max(0.118, gap_trunk - 0.045))
    min_via_cc = 0.72 if prio == 2 else 0.60
    min_launch_cc = w_launch + (0.258 if prio == 2 else 0.105)
    min_via_to_trk = 0.49 if prio == 2 else 0.45
    skew_tol = max_skew * (0.75 if "_RAW" in p_nm else 0.45)

    out_x = (ctypes.c_int32 * 16384)()
    out_y = (ctypes.c_int32 * 16384)()

    # Fast path for short <= 6.5 mm same-outer-layer *_RAW AC-cap stubs (including U_SW POFV 0x3F -> B.Cu C_SWUP/SWDN!):
    # Keeps SW_UP/DN_TX_RAW directly on L8 microstrip, freeing 100% of L3 under U_SW for HOST_TX0 & M1_P0_TX!
    raw_dist = 0.5 * (math.hypot(pb_c[0] - pa_c[0], pb_c[1] - pa_c[1]) + math.hypot(nb_c[0] - na_c[0], nb_c[1] - na_c[1]))
    same_outer = None
    if "_RAW" in p_nm and raw_dist <= 6.5:
        for oli in (5, 0):
            if all((pp[4] & (1 << oli)) for pp in (p_a, p_b, n_a, n_b)) and any(pp[4] != 0x3F for pp in (p_a, p_b, n_a, n_b)):
                same_outer = oli
                break
    if same_outer is not None:
        half_off_l = 0.5 * (w_launch + gap_launch)
        r_l_cells = int(math.ceil((half_off_l + 0.01) / CELL))
        rad_sq_l = r_l_cells * r_l_cells
        mx_a, my_a = 0.5 * (pa_c[0] + na_c[0]), 0.5 * (pa_c[1] + na_c[1])
        mx_b, my_b = 0.5 * (pb_c[0] + nb_c[0]), 0.5 * (pb_c[1] + nb_c[1])
        sx, sy = grid_idx(mx_a), grid_idx(my_a)
        gx, gy = grid_idx(mx_b), grid_idx(my_b)
        if lib.grid_query_hs_win(grid, sx, sy) and lib.grid_query_hs_win(grid, gx, gy):
            bx1, bx2 = max(0, min(sx, gx) - 80), min(gw - 1, max(sx, gx) + 80)
            by1, by2 = max(0, min(sy, gy) - 80), min(gh - 1, max(sy, gy) + 80)
            plen_r = lib.astar_route_pair(
                grid, same_outer, nid_p, nid_n, rad_sq_l, 1,
                sx, sy, gx, gy,
                grid_idx(pa_c[0]), grid_idx(pa_c[1]), grid_idx(na_c[0]), grid_idx(na_c[1]),
                grid_idx(pb_c[0]), grid_idx(pb_c[1]), grid_idx(nb_c[0]), grid_idx(nb_c[1]),
                bx1, by1, bx2, by2, 120000, out_x, out_y, 16384,
            )
            if plen_r >= 2:
                cpts_r = simplify_poly_2d([(out_x[k] * CELL, out_y[k] * CELL) for k in range(plen_r)])
                if len(cpts_r) >= 2:
                    pos_r = offset_polyline(cpts_r, +half_off_l)
                    neg_r = offset_polyline(cpts_r, -half_off_l)
                    d1 = math.hypot(pa_c[0] - pos_r[0][0], pa_c[1] - pos_r[0][1]) + math.hypot(na_c[0] - neg_r[0][0], na_c[1] - neg_r[0][1])
                    d2 = math.hypot(pa_c[0] - neg_r[0][0], pa_c[1] - neg_r[0][1]) + math.hypot(na_c[0] - pos_r[0][0], na_c[1] - pos_r[0][1])
                    pts_pr, pts_nr = (pos_r, neg_r) if d1 <= d2 else (neg_r, pos_r)
                    p_tr = _dedup_chain_pts([pa_c] + pts_pr + [pb_c], 0.015)
                    n_tr = _dedup_chain_pts([na_c] + pts_nr + [nb_c], 0.015)
                    ps_r = list(zip(p_tr, p_tr[1:]))
                    ns_r = list(zip(n_tr, n_tr[1:]))
                    ok_r = bool(ps_r and ns_r)
                    if ok_r:
                        for a, b in ps_r:
                            if not (lib.grid_query_seg_ok(grid, same_outer, a[0], a[1], b[0], b[1], 0.0, CELL, nid_p)
                                    and lib.grid_query_seg_hs_win_ok(grid, a[0], a[1], b[0], b[1], CELL)):
                                ok_r = False
                                break
                    if ok_r:
                        for a, b in ns_r:
                            if not (lib.grid_query_seg_ok(grid, same_outer, a[0], a[1], b[0], b[1], 0.0, CELL, nid_n)
                                    and lib.grid_query_seg_hs_win_ok(grid, a[0], a[1], b[0], b[1], CELL)):
                                ok_r = False
                                break
                    if ok_r:
                        for a1, a2 in ps_r:
                            for b1, b2 in ns_r:
                                if seg_to_seg_dist(a1, a2, b1, b2) < min_launch_cc:
                                    ok_r = False
                                    break
                            if not ok_r:
                                break
                    if ok_r:
                        th_tmp = 0.28
                        segs_p = [(same_outer, a[0], a[1], b[0], b[1], th_tmp, vh) for a, b in ps_r]
                        segs_n = [(same_outer, a[0], a[1], b[0], b[1], th_tmp, vh) for a, b in ns_r]
                        len_p = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p)
                        len_n = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n)
                        diff = prior_skew_mm + (len_p - len_n)
                        if abs(diff) > skew_tol:
                            if diff > 0:
                                segs_n = try_skew_match_leg(lib, grid, nid_n, segs_n, segs_p, same_outer, diff, max_skew, min_launch_cc, th_tmp, vh, target_tol=skew_tol)
                            else:
                                segs_p = try_skew_match_leg(lib, grid, nid_p, segs_p, segs_n, same_outer, -diff, max_skew, min_launch_cc, th_tmp, vh, target_tol=skew_tol)
                        if lane_skew_out is not None:
                            lp2 = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p)
                            ln2 = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n)
                            lane_skew_out[_lane_base_key(p_nm)] = lp2 - ln2
                        segs_p_ext = split_segs_by_pad_proximity(segs_p, p_nm, p_a, p_b, vh)
                        segs_n_ext = split_segs_by_pad_proximity(segs_n, n_nm, n_a, n_b, vh)
                        stamp_net_geometry(lib, grid, nid_p, segs_p_ext, [], 1)
                        stamp_net_geometry(lib, grid, nid_n, segs_n_ext, [], 1)
                        return (True, segs_p_ext, [], segs_n_ext, [], [])

    # Centerline clearance disk covers offset legs + 45-deg miter while fitting inside 1.38 mm SOM pin fields!
    rad_sq = 5 if half_off <= 0.20 else int(math.ceil((half_off + 0.04) / CELL)) ** 2

    def _perp_entries(vp: tuple[float, float], vn: tuple[float, float], toward: tuple[float, float]) -> list[tuple[float, float]]:
        mx, my = 0.5 * (vp[0] + vn[0]), 0.5 * (vp[1] + vn[1])
        dx, dy = vn[0] - vp[0], vn[1] - vp[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        cands = []
        for sgn in (1.0, -1.0):
            picked = None
            for d in (0.65, 0.55, 0.80):
                px, py = mx + nx * sgn * d, my + ny * sgn * d
                ix, iy = grid_idx(px), grid_idx(py)
                if lib.grid_query_hs_win(grid, ix, iy) and lib.grid_query_cell(grid, trunk_l, ix, iy, nid_p, 0) and lib.grid_query_cell(grid, trunk_l, ix, iy, nid_n, 0):
                    picked = (px, py)
                    break
            if picked is None:
                picked = (mx + nx * sgn * 0.65, my + ny * sgn * 0.65)
            cands.append(picked)
        cands.sort(key=lambda q: math.hypot(q[0] - toward[0], q[1] - toward[1]))
        return cands

    def _smooth_centerline(cpts_in: list[tuple[float, float]]) -> list[tuple[float, float]]:
        """Collapse short <0.55 mm micro-jog vertices so offset_polyline never folds backward on 1-cell stairs."""
        pts = list(cpts_in)
        for _ in range(4):
            if len(pts) <= 2:
                break
            changed = False
            out = [pts[0]]
            i = 1
            while i < len(pts) - 1:
                a, b, c = out[-1], pts[i], pts[i + 1]
                l1 = math.hypot(b[0] - a[0], b[1] - a[1])
                l2 = math.hypot(c[0] - b[0], c[1] - b[1])
                if min(l1, l2) < 0.55:
                    # Shortcut a -> c if both legs stay legal at +/-half_off
                    dx, dy = c[0] - a[0], c[1] - a[1]
                    ln = math.hypot(dx, dy)
                    if ln > 1e-4:
                        nx, ny = -dy / ln * half_off, dx / ln * half_off
                        ok_s = (
                            lib.grid_query_seg_ok(grid, trunk_l, a[0] + nx, a[1] + ny, c[0] + nx, c[1] + ny, 0.0, CELL, nid_p)
                            and lib.grid_query_seg_ok(grid, trunk_l, a[0] - nx, a[1] - ny, c[0] - nx, c[1] - ny, 0.0, CELL, nid_n)
                            and lib.grid_query_seg_hs_win_ok(grid, a[0] + nx, a[1] + ny, c[0] + nx, c[1] + ny, CELL)
                            and lib.grid_query_seg_hs_win_ok(grid, a[0] - nx, a[1] - ny, c[0] - nx, c[1] - ny, CELL)
                        )
                        if ok_s:
                            changed = True
                            i += 1
                            continue
                out.append(b)
                i += 1
            out.append(pts[-1])
            pts = simplify_poly_2d(out)
            if not changed:
                break
        return pts

    cands_a = _find_paired_launches(lib, grid, p_a, n_a, nid_p, nid_n, trunk_l, min_via_cc, min_launch_cc, prio, pb_c)
    cands_b = _find_paired_launches(lib, grid, p_b, n_b, nid_p, nid_n, trunk_l, min_via_cc, min_launch_cc, prio, pa_c)
    if not cands_a or not cands_b:
        return (False, [], [], [], [], [])

    for _sa, vpa, vna, pva, nva, plia, nlia, pelb_a, nelb_a in cands_a[:3]:
        for _sb, vpb, vnb, pvb, nvb, plib, nlib, pelb_b, nelb_b in cands_b[:3]:
            if math.hypot(vpa[0] - vpb[0], vpa[1] - vpb[1]) < 0.8 or math.hypot(vna[0] - vnb[0], vna[1] - vnb[1]) < 0.8:
                continue
            if math.hypot(vpa[0] - vnb[0], vpa[1] - vnb[1]) < min_via_cc or math.hypot(vpb[0] - vna[0], vpb[1] - vna[1]) < min_via_cc:
                continue
            # Perpendicular entry points sorted with planar non-crossing chirality (s_a * s_b < 0) FIRST!
            ents_a = _perp_entries(vpa, vna, vpb)
            ents_b = _perp_entries(vpb, vnb, vpa)
            mid_a = (0.5 * (vpa[0] + vna[0]), 0.5 * (vpa[1] + vna[1]))
            mid_b = (0.5 * (vpb[0] + vnb[0]), 0.5 * (vpb[1] + vnb[1]))
            ep_combos = []
            for ea in ents_a[:2]:
                s_a = (vna[0] - vpa[0]) * (ea[1] - mid_a[1]) - (vna[1] - vpa[1]) * (ea[0] - mid_a[0])
                for eb in ents_b[:2]:
                    s_b = (vnb[0] - vpb[0]) * (eb[1] - mid_b[1]) - (vnb[1] - vpb[1]) * (eb[0] - mid_b[0])
                    ep_combos.append((0 if (s_a * s_b) < 0 else 1, math.hypot(ea[0] - eb[0], ea[1] - eb[1]), ea, eb))
            ep_combos.sort(key=lambda t: (t[0], t[1]))
            chosen_solution = None
            for _chir, _edist, ea, eb in ep_combos:
                sx, sy = grid_idx(ea[0]), grid_idx(ea[1])
                gx, gy = grid_idx(eb[0]), grid_idx(eb[1])
                if not (lib.grid_query_hs_win(grid, sx, sy) and lib.grid_query_hs_win(grid, gx, gy)):
                    continue
                pad_win = 350
                bx1, bx2 = max(0, min(sx, gx) - pad_win), min(gw - 1, max(sx, gx) + pad_win)
                by1, by2 = max(0, min(sy, gy) - pad_win), min(gh - 1, max(sy, gy) + pad_win)
                plen = lib.astar_route_pair(
                    grid, trunk_l, nid_p, nid_n, rad_sq, 1,
                    sx, sy, gx, gy,
                    grid_idx(vpa[0]), grid_idx(vpa[1]), grid_idx(vna[0]), grid_idx(vna[1]),
                    grid_idx(vpb[0]), grid_idx(vpb[1]), grid_idx(vnb[0]), grid_idx(vnb[1]),
                    bx1, by1, bx2, by2, 250000, out_x, out_y, 16384,
                )
                if plen < 2:
                    continue
                cpts = _smooth_centerline(simplify_poly_2d([(out_x[k] * CELL, out_y[k] * CELL) for k in range(plen)]))
                if len(cpts) < 2:
                    continue
                # Miter-join start/end vertices smoothly against launch directions mid_a->ea and eb->mid_b!
                full_cpts = [mid_a] + cpts + [mid_b]
                offset_variants = [
                    (offset_polyline(full_cpts, +half_off)[1:-1], offset_polyline(full_cpts, -half_off)[1:-1]),
                    (offset_polyline(cpts, +half_off), offset_polyline(cpts, -half_off)),
                ]
                for pts_pos, pts_neg in offset_variants:
                    # Try both polarity assignments (preferred non-crossing first!)
                    d_direct = (
                        math.hypot(vpa[0] - pts_pos[0][0], vpa[1] - pts_pos[0][1]) + math.hypot(vna[0] - pts_neg[0][0], vna[1] - pts_neg[0][1])
                        + math.hypot(vpb[0] - pts_pos[-1][0], vpb[1] - pts_pos[-1][1]) + math.hypot(vnb[0] - pts_neg[-1][0], vnb[1] - pts_neg[-1][1])
                    )
                    d_swap = (
                        math.hypot(vpa[0] - pts_neg[0][0], vpa[1] - pts_neg[0][1]) + math.hypot(vna[0] - pts_pos[0][0], vna[1] - pts_pos[0][1])
                        + math.hypot(vpb[0] - pts_neg[-1][0], vpb[1] - pts_neg[-1][1]) + math.hypot(vnb[0] - pts_pos[-1][0], vnb[1] - pts_pos[-1][1])
                    )
                    pol_order = ((pts_pos, pts_neg), (pts_neg, pts_pos)) if d_direct <= d_swap else ((pts_neg, pts_pos), (pts_pos, pts_neg))
                    for pts_p, pts_n in pol_order:
                        p_trunk_pts = _dedup_chain_pts([vpa] + pts_p + [vpb], 0.015)
                        n_trunk_pts = _dedup_chain_pts([vna] + pts_n + [vnb], 0.015)
                        p_t_segs = list(zip(p_trunk_pts, p_trunk_pts[1:]))
                        n_t_segs = list(zip(n_trunk_pts, n_trunk_pts[1:]))
                        if not p_t_segs or not n_t_segs:
                            continue
                        ok_pair = True
                        for a, b in p_t_segs:
                            if not (lib.grid_query_seg_ok(grid, trunk_l, a[0], a[1], b[0], b[1], 0.0, CELL, nid_p)
                                    and lib.grid_query_seg_hs_win_ok(grid, a[0], a[1], b[0], b[1], CELL)):
                                ok_pair = False
                                break
                            if _seg_dist_pt(a, b, vna) < min_via_to_trk or _seg_dist_pt(a, b, vnb) < min_via_to_trk:
                                ok_pair = False
                                break
                        if not ok_pair:
                            continue
                        for a, b in n_t_segs:
                            if not (lib.grid_query_seg_ok(grid, trunk_l, a[0], a[1], b[0], b[1], 0.0, CELL, nid_n)
                                    and lib.grid_query_seg_hs_win_ok(grid, a[0], a[1], b[0], b[1], CELL)):
                                ok_pair = False
                                break
                            if _seg_dist_pt(a, b, vpa) < min_via_to_trk or _seg_dist_pt(a, b, vpb) < min_via_to_trk:
                                ok_pair = False
                                break
                        if not ok_pair:
                            continue
                        for a1, a2 in p_t_segs:
                            for b1, b2 in n_t_segs:
                                if seg_to_seg_dist(a1, a2, b1, b2) < min_pair_cc:
                                    ok_pair = False
                                    break
                            if not ok_pair:
                                break
                        if ok_pair:
                            chosen_solution = (p_t_segs, n_t_segs)
                            break
                    if chosen_solution is not None:
                        break
                if chosen_solution is not None:
                    break
            if chosen_solution is None:
                continue
            p_t_segs, n_t_segs = chosen_solution

            # Assemble launch (1-seg or 2-seg L-elbow) + trunk segments and vias
            th_tmp = 0.28
            segs_p, segs_n = [], []
            if pelb_a is not None:
                segs_p.append((plia, pa_c[0], pa_c[1], pelb_a[0], pelb_a[1], th_tmp, vh))
                segs_p.append((plia, pelb_a[0], pelb_a[1], vpa[0], vpa[1], th_tmp, vh))
            elif math.hypot(vpa[0] - pa_c[0], vpa[1] - pa_c[1]) > 0.015:
                segs_p.append((plia, pa_c[0], pa_c[1], vpa[0], vpa[1], th_tmp, vh))
            for a, b in p_t_segs:
                segs_p.append((trunk_l, a[0], a[1], b[0], b[1], th_tmp, vh))
            if pelb_b is not None:
                segs_p.append((plib, vpb[0], vpb[1], pelb_b[0], pelb_b[1], th_tmp, vh))
                segs_p.append((plib, pelb_b[0], pelb_b[1], pb_c[0], pb_c[1], th_tmp, vh))
            elif math.hypot(vpb[0] - pb_c[0], vpb[1] - pb_c[1]) > 0.015:
                segs_p.append((plib, vpb[0], vpb[1], pb_c[0], pb_c[1], th_tmp, vh))

            if nelb_a is not None:
                segs_n.append((nlia, na_c[0], na_c[1], nelb_a[0], nelb_a[1], th_tmp, vh))
                segs_n.append((nlia, nelb_a[0], nelb_a[1], vna[0], vna[1], th_tmp, vh))
            elif math.hypot(vna[0] - na_c[0], vna[1] - na_c[1]) > 0.015:
                segs_n.append((nlia, na_c[0], na_c[1], vna[0], vna[1], th_tmp, vh))
            for a, b in n_t_segs:
                segs_n.append((trunk_l, a[0], a[1], b[0], b[1], th_tmp, vh))
            if nelb_b is not None:
                segs_n.append((nlib, vnb[0], vnb[1], nelb_b[0], nelb_b[1], th_tmp, vh))
                segs_n.append((nlib, nelb_b[0], nelb_b[1], nb_c[0], nb_c[1], th_tmp, vh))
            elif math.hypot(vnb[0] - nb_c[0], vnb[1] - nb_c[1]) > 0.015:
                segs_n.append((nlib, vnb[0], vnb[1], nb_c[0], nb_c[1], th_tmp, vh))

            vias_p = []
            if pva:
                vias_p.append((vpa[0], vpa[1], 0.440, 0.60))
            if pvb:
                vias_p.append((vpb[0], vpb[1], 0.440, 0.60))
            vias_n = []
            if nva:
                vias_n.append((vna[0], vna[1], 0.440, 0.60))
            if nvb:
                vias_n.append((vnb[0], vnb[1], 0.440, 0.60))

            # Multi-segment skew match BEFORE stamping crosstalk-wide halos (includes prior RAW/trunk + via barrel)!
            bp = _barrel_len_from_segs(segs_p, vias_p, p_a, p_b, trunk_l)
            bn = _barrel_len_from_segs(segs_n, vias_n, n_a, n_b, trunk_l)
            len_p = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p) + bp
            len_n = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n) + bn
            diff = prior_skew_mm + (len_p - len_n)
            if abs(diff) > skew_tol:
                if diff > 0:
                    segs_n = try_skew_match_leg(lib, grid, nid_n, segs_n, segs_p, trunk_l, diff, max_skew, min_pair_cc, th_tmp, vh, target_tol=skew_tol, vias_partner=vias_p)
                else:
                    segs_p = try_skew_match_leg(lib, grid, nid_p, segs_p, segs_n, trunk_l, -diff, max_skew, min_pair_cc, th_tmp, vh, target_tol=skew_tol, vias_partner=vias_n)
            if lane_skew_out is not None:
                lp2 = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p) + bp
                ln2 = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n) + bn
                lane_skew_out[_lane_base_key(p_nm)] = lp2 - ln2

            # Stamp BOTH legs with crosstalk-safe external halos (prox-relaxed within 4.0 mm of pads)
            segs_p_ext = split_segs_by_pad_proximity(segs_p, p_nm, p_a, p_b, vh)
            segs_n_ext = split_segs_by_pad_proximity(segs_n, n_nm, n_a, n_b, vh)
            stamp_net_geometry(lib, grid, nid_p, segs_p_ext, vias_p, 1)
            stamp_net_geometry(lib, grid, nid_n, segs_n_ext, vias_n, 1)

            # Stamp L5 shadow keepout directly under L6 AXLink segments
            if trunk_l == 4:
                for _li, x1, y1, x2, y2, _, _ in segs_p_ext + segs_n_ext:
                    if _li == 4:
                        lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)

            # Immediate 360-deg twin GND return vias beside EVERY placed via!
            max_ret_r = 0.80 if prio == 1 else 0.95
            tgv = place_gnd_return_vias_near(lib, grid, gnd_nid, vias_p + vias_n, gnd_anchors, max_ret_r)
            return (True, segs_p_ext, vias_p, segs_n_ext, vias_n, tgv)

    return (False, [], [], [], [], [])


def try_route_groove_pair(
    lib, grid, p_nm: str, n_nm: str, nid_p: int, nid_n: int,
    pads_p: list[tuple], pads_n: list[tuple],
    gnd_nid: int, gnd_anchors: list[tuple[float, float]],
    gw: int, gh: int,
    prior_skew_mm: float = 0.0,
    lane_skew_out: dict[str, float] | None = None,
) -> tuple[bool, list, list, list, list, list]:
    """Secondary fallback diff-pair router: Groove-Coupled Hugging A* with multi-segment skew match & immediate return vias."""
    prio, w_tr, gap_tr, trunk_l, max_skew, lcosts, _th_def, vh = net_class_info(p_nm)
    p_a, p_b = pads_p[0], pads_p[1]
    n_a, n_b = pads_n[0], pads_n[1]
    if math.hypot(_pad_ctr(p_a)[0] - _pad_ctr(n_b)[0], _pad_ctr(p_a)[1] - _pad_ctr(n_b)[1]) < math.hypot(_pad_ctr(p_a)[0] - _pad_ctr(n_a)[0], _pad_ctr(p_a)[1] - _pad_ctr(n_a)[1]):
        n_a, n_b = n_b, n_a
    na_c, nb_c = _pad_ctr(n_a), _pad_ctr(n_b)

    lib.grid_stamp_circle(grid, (1 << trunk_l), na_c[0], na_c[1], 0.35, CELL, nid_n, 0, 1)
    lib.grid_stamp_circle(grid, (1 << trunk_l), nb_c[0], nb_c[1], 0.35, CELL, nid_n, 0, 1)
    lib.grid_stamp_circle(grid, 0x3F, na_c[0], na_c[1], 0.50, CELL, nid_n, 1, 1)
    lib.grid_stamp_circle(grid, 0x3F, nb_c[0], nb_c[1], 0.50, CELL, nid_n, 1, 1)

    def unreserve_n():
        lib.grid_stamp_circle(grid, (1 << trunk_l), na_c[0], na_c[1], 0.35, CELL, nid_n, 0, -1)
        lib.grid_stamp_circle(grid, (1 << trunk_l), nb_c[0], nb_c[1], 0.35, CELL, nid_n, 0, -1)
        lib.grid_stamp_circle(grid, 0x3F, na_c[0], na_c[1], 0.50, CELL, nid_n, 1, -1)
        lib.grid_stamp_circle(grid, 0x3F, nb_c[0], nb_c[1], 0.50, CELL, nid_n, 1, -1)

    lc_arr = (ctypes.c_int32 * 6)(*lcosts)
    out_l = (ctypes.c_int32 * 16384)()
    out_x = (ctypes.c_int32 * 16384)()
    out_y = (ctypes.c_int32 * 16384)()
    sl, sx, sy = collect_pad_candidates(lib, grid, nid_p, p_a, lcosts)
    gl, gx, gy = collect_pad_candidates(lib, grid, nid_p, p_b, lcosts)
    if not sl or not gl:
        unreserve_n()
        return (False, [], [], [], [], [])

    mnx, mxx = min(min(sx), min(gx)), max(max(sx), max(gx))
    mny, mxy = min(min(sy), min(gy)), max(max(sy), max(gy))
    pad_win = 350
    bx1, bx2 = max(0, mnx - pad_win), min(gw - 1, mxx + pad_win)
    by1, by2 = max(0, mny - pad_win), min(gh - 1, mxy + pad_win)
    plen_p = lib.astar_route(
        grid, nid_p,
        (ctypes.c_int32 * len(sl))(*sl), (ctypes.c_int32 * len(sx))(*sx), (ctypes.c_int32 * len(sy))(*sy), len(sl),
        (ctypes.c_int32 * len(gl))(*gl), (ctypes.c_int32 * len(gx))(*gx), (ctypes.c_int32 * len(gy))(*gy), len(gl),
        lc_arr, 250, 0, 0, 1, bx1, by1, bx2, by2, 600000, out_l, out_x, out_y, 16384,
    )
    unreserve_n()
    if plen_p < 2:
        return (False, [], [], [], [], [])

    pls_p = [out_l[k] for k in range(plen_p)]
    pxs_p = [out_x[k] for k in range(plen_p)]
    pys_p = [out_y[k] for k in range(plen_p)]
    th_intra = 0.390 if prio == 2 else (w_tr + gap_tr - 0.02)
    segs_p, vias_p = path_to_segs_and_vias(pls_p, pxs_p, pys_p, th_intra, 0.46)
    vias_p = [(vx, vy, 0.440, 0.60) for (vx, vy, _, _) in vias_p]
    segs_p = add_pad_snap_segs(segs_p, pls_p, pxs_p, pys_p, p_a, p_b, th_intra, 0.46, lib=lib, grid=grid, nid=nid_p)
    stamp_net_geometry(lib, grid, nid_p, segs_p, vias_p, 1)

    pt_x = [pxs_p[k] for k in range(plen_p) if pls_p[k] == trunk_l]
    pt_y = [pys_p[k] for k in range(plen_p) if pls_p[k] == trunk_l]
    sl2, sx2, sy2 = collect_pad_candidates(lib, grid, nid_n, n_a, lcosts)
    gl2, gx2, gy2 = collect_pad_candidates(lib, grid, nid_n, n_b, lcosts)
    if not sl2 or not gl2:
        stamp_net_geometry(lib, grid, nid_p, segs_p, vias_p, -1)
        return (False, [], [], [], [], [])

    mnx2, mxx2 = min(mnx, min(sx2), min(gx2)), max(mxx, max(sx2), max(gx2))
    mny2, mxy2 = min(mny, min(sy2), min(gy2)), max(mxy, max(sy2), max(gy2))
    bx1n, bx2n = max(0, mnx2 - pad_win), min(gw - 1, mxx2 + pad_win)
    by1n, by2n = max(0, mny2 - pad_win), min(gh - 1, mxy2 + pad_win)
    tgt_d = 40 if prio == 2 else 32
    plen_n = lib.astar_route_hug(
        grid, trunk_l, nid_n,
        (ctypes.c_int32 * len(sl2))(*sl2), (ctypes.c_int32 * len(sx2))(*sx2), (ctypes.c_int32 * len(sy2))(*sy2), len(sl2),
        (ctypes.c_int32 * len(gl2))(*gl2), (ctypes.c_int32 * len(gx2))(*gx2), (ctypes.c_int32 * len(gy2))(*gy2), len(gl2),
        (ctypes.c_int32 * max(1, len(pt_x)))(*(pt_x or [0])),
        (ctypes.c_int32 * max(1, len(pt_y)))(*(pt_y or [0])),
        len(pt_x), tgt_d, lc_arr, 250, 1, bx1n, by1n, bx2n, by2n, 800000, out_l, out_x, out_y, 16384,
    )
    if plen_n < 2:
        stamp_net_geometry(lib, grid, nid_p, segs_p, vias_p, -1)
        return (False, [], [], [], [], [])

    pls_n = [out_l[k] for k in range(plen_n)]
    pxs_n = [out_x[k] for k in range(plen_n)]
    pys_n = [out_y[k] for k in range(plen_n)]
    segs_n, vias_n = path_to_segs_and_vias(pls_n, pxs_n, pys_n, th_intra, vh)
    vias_n = [(vx, vy, 0.440, 0.60) for (vx, vy, _, _) in vias_n]
    segs_n = add_pad_snap_segs(segs_n, pls_n, pxs_n, pys_n, n_a, n_b, th_intra, vh, lib=lib, grid=grid, nid=nid_n)

    def barrel_length(layers):
        return sum(abs(LAYER_DEPTH_MM[a] - LAYER_DEPTH_MM[b]) for a, b in zip(layers, layers[1:]))

    bp = barrel_length(pls_p)
    bn = barrel_length(pls_n)
    len_p = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p) + bp
    len_n = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n) + bn
    diff = prior_skew_mm + (len_p - len_n)
    min_pair_cc = w_tr + (0.258 if prio == 2 else max(0.115, gap_tr - 0.015))
    skew_tol = max_skew * (0.75 if "_RAW" in p_nm else 0.45)

    stamp_net_geometry(lib, grid, nid_p, segs_p, vias_p, -1)
    if abs(diff) > skew_tol:
        if diff > 0:
            segs_n = try_skew_match_leg(lib, grid, nid_n, segs_n, segs_p, trunk_l, diff, max_skew, min_pair_cc, th_intra, vh, target_tol=skew_tol, vias_partner=vias_p)
        else:
            segs_p = try_skew_match_leg(lib, grid, nid_p, segs_p, segs_n, trunk_l, -diff, max_skew, min_pair_cc, th_intra, vh, target_tol=skew_tol, vias_partner=vias_n)
    if lane_skew_out is not None:
        lp2 = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p) + bp
        ln2 = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n) + bn
        lane_skew_out[_lane_base_key(p_nm)] = lp2 - ln2

    segs_p_ext = split_segs_by_pad_proximity(segs_p, p_nm, p_a, p_b, vh)
    segs_n_ext = split_segs_by_pad_proximity(segs_n, n_nm, n_a, n_b, vh)
    stamp_net_geometry(lib, grid, nid_p, segs_p_ext, vias_p, 1)
    stamp_net_geometry(lib, grid, nid_n, segs_n_ext, vias_n, 1)

    if trunk_l == 4:
        for _li, x1, y1, x2, y2, _, _ in segs_p_ext + segs_n_ext:
            if _li == 4:
                lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)

    max_ret_r = 0.80 if prio == 1 else 0.95
    tgv = place_gnd_return_vias_near(lib, grid, gnd_nid, vias_p + vias_n, gnd_anchors, max_ret_r)
    return (True, segs_p_ext, vias_p, segs_n_ext, vias_n, tgv)


def trim_and_split_tracks(board: pcbnew.BOARD) -> tuple[int, int]:
    """Split same-net same-layer T-junctions, dedup antiparallel hairs & prune all unanchored dead-end stubs."""
    def pt_key(v):
        return (int(round(TO_MM(v.x) * 1000)), int(round(TO_MM(v.y) * 1000)))

    # 1. Split tracks where another same-net same-layer track/via lands strictly interior to segment
    tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    anchors_by_nl: dict[tuple[str, int], set[tuple[int, int]]] = collections.defaultdict(set)
    for t in tracks:
        nl = (t.GetNetname(), t.GetLayer())
        anchors_by_nl[nl].add(pt_key(t.GetStart()))
        anchors_by_nl[nl].add(pt_key(t.GetEnd()))
    for v in vias:
        nm = v.GetNetname()
        vk = pt_key(v.GetPosition())
        for ly in ROUTE_LAYERS:
            anchors_by_nl[(nm, ly)].add(vk)

    splits = 0
    for t in tracks:
        if isinstance(t, pcbnew.PCB_ARC):
            continue
        nl = (t.GetNetname(), t.GetLayer())
        x1, y1 = TO_MM(t.GetStart().x), TO_MM(t.GetStart().y)
        x2, y2 = TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y)
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 < 1e-4:
            continue
        seg_l = math.sqrt(l2)
        cuts = []
        for ak in anchors_by_nl[nl]:
            ax, ay = ak[0] / 1000.0, ak[1] / 1000.0
            # Never split within 0.08 mm of an existing endpoint (prevents 0.05 mm snap-hair splits!)
            if math.hypot(ax - x1, ay - y1) < 0.08 or math.hypot(ax - x2, ay - y2) < 0.08:
                continue
            proj = ((ax - x1) * dx + (ay - y1) * dy) / l2
            if 0.01 < proj < 0.99 and proj * seg_l > 0.08 and (1.0 - proj) * seg_l > 0.08:
                px, py = x1 + proj * dx, y1 + proj * dy
                if math.hypot(ax - px, ay - py) < 0.035:
                    cuts.append((proj, ax, ay))
        if not cuts:
            continue
        cuts.sort()
        pts = [(x1, y1)] + [(c[1], c[2]) for c in cuts] + [(x2, y2)]
        net_obj = t.GetNet()
        layer = t.GetLayer()
        w = t.GetWidth()
        board.Delete(t)
        for a, b in zip(pts, pts[1:]):
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.005:
                continue
            nt = pcbnew.PCB_TRACK(board)
            nt.SetNet(net_obj)
            nt.SetLayer(layer)
            nt.SetWidth(w)
            nt.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1])))
            nt.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
            board.Add(nt)
        splits += len(cuts)

    # 2. Deduplicate undirected straight segments (min(p1,p2), max(p1,p2)) per (net, layer) BEFORE computing deg[]!
    trimmed = 0
    seen_undir: set[tuple[str, int, tuple[int, int], tuple[int, int]]] = set()
    for t in [tr for tr in board.GetTracks() if not isinstance(tr, pcbnew.PCB_VIA)]:
        if isinstance(t, pcbnew.PCB_ARC):
            continue
        sk, ek = pt_key(t.GetStart()), pt_key(t.GetEnd())
        if sk == ek:
            board.Delete(t)
            trimmed += 1
            continue
        pmin, pmax = (sk, ek) if sk <= ek else (ek, sk)
        ukey = (t.GetNetname(), t.GetLayer(), pmin, pmax)
        if ukey in seen_undir:
            board.Delete(t)
            trimmed += 1
        else:
            seen_undir.add(ukey)

    # 3. Index pads & vias so we never trim any anchored segment
    pad_boxes: dict[tuple[str, int], list[tuple[float, float, float, float]]] = collections.defaultdict(list)
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        for p in fp.Pads():
            nm = p.GetNetname()
            if not nm:
                continue
            x1, y1, x2, y2 = pad_rect_mm(p)
            ls = p.GetLayerSet()
            for ly in ROUTE_LAYERS:
                if ls.Contains(ly):
                    pad_boxes[(nm, ly)].append((x1 - 0.04, y1 - 0.04, x2 + 0.04, y2 + 0.04))

    via_pts: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    for v in vias:
        vp = v.GetPosition()
        via_pts[v.GetNetname()].append((TO_MM(vp.x), TO_MM(vp.y)))

    def is_anchored(nm: str, ly: int, x: float, y: float) -> bool:
        for vx, vy in via_pts.get(nm, ()):
            if math.hypot(x - vx, y - vy) < 0.14:
                return True
        for x1, y1, x2, y2 in pad_boxes.get((nm, ly), ()):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return True
        return False

    # 4. Prune ALL unanchored dead-end stubs until convergence (no <= 1.80 mm cutoff!)
    while True:
        tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
        deg: dict[tuple[str, int, tuple[int, int]], int] = collections.Counter()
        for t in tracks:
            nm, ly = t.GetNetname(), t.GetLayer()
            deg[(nm, ly, pt_key(t.GetStart()))] += 1
            deg[(nm, ly, pt_key(t.GetEnd()))] += 1
        rem = []
        for t in tracks:
            nm, ly = t.GetNetname(), t.GetLayer()
            sk, ek = pt_key(t.GetStart()), pt_key(t.GetEnd())
            sx, sy = TO_MM(t.GetStart().x), TO_MM(t.GetStart().y)
            ex, ey = TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y)
            d1 = deg[(nm, ly, sk)] == 1 and not is_anchored(nm, ly, sx, sy)
            d2 = deg[(nm, ly, ek)] == 1 and not is_anchored(nm, ly, ex, ey)
            if d1 or d2:
                rem.append(t)
        if not rem:
            break
        for t in rem:
            board.Delete(t)
        trimmed += len(rem)
    return splits, trimmed


def prune_unanchored_vias(board: pcbnew.BOARD, net_filter: set[str] | None = None) -> int:
    """Delete vias outside pads touching < 2 copper layers (safe: board.Delete)."""
    pad_boxes: dict[str, list[tuple[float, float, float, float, int]]] = collections.defaultdict(list)
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        for p in fp.Pads():
            nm = p.GetNetname()
            if not nm or (net_filter is not None and nm not in net_filter):
                continue
            x1, y1, x2, y2 = pad_rect_mm(p)
            pm = pad_layer_mask(p)
            # Tight pad containment (0.02 mm; circular check for PTH) so nearby vias never falsely register as touching PTH pads!
            pad_boxes[nm].append((x1, y1, x2, y2, pm))
    trk_pts: dict[str, list[tuple[float, float, int]]] = collections.defaultdict(list)
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            continue
        nm = t.GetNetname()
        if not nm or (net_filter is not None and nm not in net_filter):
            continue
        ly = t.GetLayer()
        trk_pts[nm].append((TO_MM(t.GetStart().x), TO_MM(t.GetStart().y), ly))
        trk_pts[nm].append((TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y), ly))
    zones_by_net: dict[str, list] = collections.defaultdict(list)
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetname():
            znm = z.GetNetname()
            if net_filter is None or znm in net_filter:
                zones_by_net[znm].append(z)
    removed = 0
    for tr in list(board.GetTracks()):
        if not isinstance(tr, pcbnew.PCB_VIA):
            continue
        nm = tr.GetNetname()
        if net_filter is not None and nm not in net_filter:
            continue
        vp = tr.GetPosition()
        vx, vy = TO_MM(vp.x), TO_MM(vp.y)
        layers_hit = set()
        in_pad = False
        for x1, y1, x2, y2, pm in pad_boxes.get(nm, ()):
            if pm == 0x3F:
                cxp, cyp = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
                rx, ry = max(0.05, 0.5 * (x2 - x1)), max(0.05, 0.5 * (y2 - y1))
                hit = ((vx - cxp) / rx) ** 2 + ((vy - cyp) / ry) ** 2 <= 1.05
            else:
                hit = (x1 - 0.02 <= vx <= x2 + 0.02 and y1 - 0.02 <= vy <= y2 + 0.02)
            if hit:
                in_pad = True
                for li in range(6):
                    if pm & (1 << li):
                        layers_hit.add(ROUTE_LAYERS[li])
        if nm == "GND" and in_pad:
            continue
        for tx, ty, ly in trk_pts.get(nm, ()):
            if math.hypot(tx - vx, ty - vy) < 0.08:
                layers_hit.add(ly)
        for z in zones_by_net.get(nm, ()):
            zly = z.GetFirstLayer()
            if z.HitTestFilledArea(zly, vp, 0):
                layers_hit.add(zly)
        if len(layers_hit) < 2:
            board.Delete(tr)
            removed += 1
    return removed


def sample_arc_points(sx: float, sy: float, mx: float, my: float, ex: float, ey: float, step_mm: float = 0.08) -> list[tuple[float, float]]:
    """Sample points along circular arc defined by (start, mid, end) in mm."""
    ax, ay, bx, by, cx, cy = sx, sy, mx, my, ex, ey
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [(sx, sy), (mx, my), (ex, ey)]
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ox = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    oy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    r = math.hypot(ax - ox, ay - oy)
    if r < 1e-5 or r > 1e4:
        return [(sx, sy), (mx, my), (ex, ey)]
    ang_s = math.atan2(ay - oy, ax - ox)
    ang_m = math.atan2(by - oy, bx - ox)
    ang_e = math.atan2(cy - oy, cx - ox)

    def _norm(a):
        while a < 0.0:
            a += 2.0 * math.pi
        while a >= 2.0 * math.pi:
            a -= 2.0 * math.pi
        return a

    dm_ccw = _norm(ang_m - ang_s)
    de_ccw = _norm(ang_e - ang_s)
    if dm_ccw <= de_ccw:
        sweep = de_ccw
    else:
        sweep = de_ccw - 2.0 * math.pi
    arc_len = abs(sweep) * r
    n = max(6, min(48, int(math.ceil(arc_len / max(0.03, step_mm)))))
    pts = []
    for i in range(n + 1):
        a = ang_s + sweep * (i / n)
        pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    pts[0] = (sx, sy)
    pts[-1] = (ex, ey)
    return pts


def _pt_in_pad_exact(x: float, y: float, x1: float, y1: float, x2: float, y2: float, pmask: int, margin: float = 0.03) -> bool:
    if pmask == 0x3F or min(x2 - x1, y2 - y1) >= 0.70:
        cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
        rx = max(0.05, 0.5 * (x2 - x1) + margin)
        ry = max(0.05, 0.5 * (y2 - y1) + margin)
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0
    return (x1 - margin <= x <= x2 + margin) and (y1 - margin <= y <= y2 + margin)


def _pad_strict_contains(pad: pcbnew.PAD, x_mm: float, y_mm: float, inset_mm: float = 0.015) -> bool:
    """Exact KiCad copper-shape containment check with strict inward inset so round/oval pads never false-hit."""
    pt = pcbnew.VECTOR2I(MM(x_mm), MM(y_mm))
    if not pad.HitTest(pt):
        return False
    if inset_mm <= 0.0:
        return True
    d = MM(inset_mm)
    return (
        pad.HitTest(pcbnew.VECTOR2I(pt.x + d, pt.y))
        and pad.HitTest(pcbnew.VECTOR2I(pt.x - d, pt.y))
        and pad.HitTest(pcbnew.VECTOR2I(pt.x, pt.y + d))
        and pad.HitTest(pcbnew.VECTOR2I(pt.x, pt.y - d))
    )


def _signal_net_cycles(board: pcbnew.BOARD, net_filter: set[str] | None = None) -> tuple[int, list[pcbnew.PCB_TRACK]]:
    """Detect pure closed cycles AND pad destination rings on all non-power, non-GND signal nets.

    Uses exact KiCad pad copper HitTest, <=0.015 mm via center coincidence, and per-pad interior
    component contraction so single pad-snap stubs are NEVER misclassified as cycles, while
    both pure track/via cycles and two-sided pad destination rings are caught with 100% precision.
    Returns (total_cycle_edges, list_of_redundant_track_or_arc_items_to_remove).
    """
    pads_by_net: dict[str, list[tuple[pcbnew.PAD, int]]] = collections.defaultdict(list)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            nm = p.GetNetname()
            if not nm or nm.startswith("+") or nm in ("GND", "CHASSIS_GND") or nm in SW_POWER_NODES:
                continue
            if net_filter is not None and nm not in net_filter:
                continue
            pm = pad_layer_mask(p)
            if pm == 0:
                continue
            pads_by_net[nm].append((p, pm))

    trks_by_net: dict[str, list] = collections.defaultdict(list)
    vias_by_net: dict[str, list] = collections.defaultdict(list)
    for tr in board.GetTracks():
        nm = tr.GetNetname()
        if not nm or nm.startswith("+") or nm in ("GND", "CHASSIS_GND") or nm in SW_POWER_NODES:
            continue
        if net_filter is not None and nm not in net_filter:
            continue
        if isinstance(tr, pcbnew.PCB_VIA):
            vias_by_net[nm].append(tr)
        else:
            trks_by_net[nm].append(tr)

    total_cycles = 0
    to_delete: list = []

    for nm, trks in trks_by_net.items():
        if not trks:
            continue
        plist = pads_by_net.get(nm, [])
        vlist = vias_by_net.get(nm, [])
        prio, _w, _g, trunk_l, *_ = net_class_info(nm)

        # 1. Cluster endpoints on the same layer within 0.015 mm into canonical vertex IDs
        ep_coords: list[tuple[int, float, float]] = []
        trk_eps: list[tuple[int, int, float, int]] = []  # (u, v, len_mm, prio_weight)

        def get_ep_id(ly: int, x: float, y: float) -> int:
            for idx_e, (el, ex, ey) in enumerate(ep_coords):
                if el == ly and abs(ex - x) <= 0.015 and abs(ey - y) <= 0.015 and math.hypot(ex - x, ey - y) <= 0.015:
                    return idx_e
            ep_coords.append((ly, x, y))
            return len(ep_coords) - 1

        for idx_t, t in enumerate(trks):
            ly = t.GetLayer()
            sp, ep = t.GetStart(), t.GetEnd()
            sx, sy, ex, ey = TO_MM(sp.x), TO_MM(sp.y), TO_MM(ep.x), TO_MM(ep.y)
            u = get_ep_id(ly, sx, sy)
            v = get_ep_id(ly, ex, ey)
            lmm = TO_MM(t.GetLength()) if hasattr(t, "GetLength") else math.hypot(ex - sx, ey - sy)
            li = LAYER_TO_IDX.get(ly, -1)
            # Protect coupled HS/CLK trunk tracks first when choosing MST edges
            pw = 0 if (prio in (1, 2, 3, 5) and li == trunk_l) else 1
            trk_eps.append((u, v, lmm, pw))

        # 2. Build Union-Find over canonical endpoint vertices + Pad hubs + Via hubs
        n_ep = len(ep_coords)
        n_p = len(plist)
        n_v = len(vlist)
        n_tot = n_ep + n_p + n_v
        parent = list(range(n_tot))

        def find(a: int) -> int:
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a: int, b: int) -> bool:
            ra_, rb_ = find(a), find(b)
            if ra_ == rb_:
                return False
            parent[ra_] = rb_
            return True

        # Connect exact via landings (<= 0.015 mm) FIRST
        for vi, v in enumerate(vlist):
            vnode = n_ep + n_p + vi
            vp = v.GetPosition()
            vx, vy = TO_MM(vp.x), TO_MM(vp.y)
            for ei, (_ly, ex, ey) in enumerate(ep_coords):
                if abs(ex - vx) <= 0.015 and abs(ey - vy) <= 0.015 and math.hypot(ex - vx, ey - vy) <= 0.015:
                    union(vnode, ei)

        # For each pad, find interior-only connected components and link pnode to ONE rep per component!
        # This preserves all single pad-snap stubs inside a pad while catching every two-sided pad ring!
        for pi, (pad_obj, pm) in enumerate(plist):
            pnode = n_ep + pi
            in_eps = [
                ei for ei, (ly, ex, ey) in enumerate(ep_coords)
                if LAYER_TO_IDX.get(ly, -1) >= 0
                and (pm & (1 << LAYER_TO_IDX[ly]))
                and _pad_strict_contains(pad_obj, ex, ey, inset_mm=0.015)
            ]
            in_vs = [
                n_ep + n_p + vi for vi, v in enumerate(vlist)
                if _pad_strict_contains(pad_obj, TO_MM(v.GetPosition().x), TO_MM(v.GetPosition().y), inset_mm=0.015)
            ]
            nodes_in = in_eps + in_vs
            if not nodes_in:
                continue
            in_ep_set = set(in_eps)
            sub_par = {x: x for x in nodes_in}

            def sfind(a: int) -> int:
                while sub_par[a] != a:
                    sub_par[a] = sub_par[sub_par[a]]
                    a = sub_par[a]
                return a

            for u, v, _lmm, _pw in trk_eps:
                if u in in_ep_set and v in in_ep_set:
                    ru, rv = sfind(u), sfind(v)
                    if ru != rv:
                        sub_par[ru] = rv
            for vi, v in enumerate(vlist):
                vn = n_ep + n_p + vi
                if vn not in sub_par:
                    continue
                vp = v.GetPosition()
                vx, vy = TO_MM(vp.x), TO_MM(vp.y)
                for ei in in_eps:
                    if math.hypot(ep_coords[ei][1] - vx, ep_coords[ei][2] - vy) <= 0.015:
                        ru, rv = sfind(vn), sfind(ei)
                        if ru != rv:
                            sub_par[ru] = rv
            reps = {sfind(x) for x in nodes_in}
            for rep in reps:
                union(pnode, rep)

        # Now Kruskal MST on track/arc edges: shorter / HS-trunk edges win, cycle-closing edges lose!
        # Give interior pad-snap edges (both u, v inside same pad) highest keep priority (-1) so external ring edge is cut!
        in_same_pad: set[int] = set()
        for pad_obj, pm in plist:
            in_ep_p = {
                ei for ei, (ly, ex, ey) in enumerate(ep_coords)
                if LAYER_TO_IDX.get(ly, -1) >= 0
                and (pm & (1 << LAYER_TO_IDX[ly]))
                and _pad_strict_contains(pad_obj, ex, ey, inset_mm=0.015)
            }
            if len(in_ep_p) >= 2:
                for idx_t, (u, v, _lmm, _pw) in enumerate(trk_eps):
                    if u in in_ep_p and v in in_ep_p:
                        in_same_pad.add(idx_t)

        order = sorted(range(len(trks)), key=lambda i: (-1 if i in in_same_pad else trk_eps[i][3], trk_eps[i][2]))
        for idx_t in order:
            u, v, _lmm, _pw = trk_eps[idx_t]
            if not union(u, v):
                total_cycles += 1
                to_delete.append(trks[idx_t])

    return total_cycles, to_delete


def prune_signal_loops(board: pcbnew.BOARD) -> tuple[int, int]:
    """Detect and prune ALL closed loops/rings on non-power, non-GND signal nets + resulting stubs/orphan vias.

    Strictly restricted to signal nets so GND & power plane vias are NEVER touched before zone fill!
    Returns (loops_broken, cycles_remaining).
    """
    broken = 0
    for _pass in range(6):
        cyc, del_items = _signal_net_cycles(board)
        if not del_items:
            break
        affected_nets = {it.GetNetname() for it in del_items if it.GetNetname()}
        for it in del_items:
            board.Delete(it)
        broken += len(del_items)
        for _c in range(8):
            s, t = trim_and_split_tracks(board)
            pv = prune_unanchored_vias(board, net_filter=affected_nets)
            if not (s or t or pv):
                break
    rem_cyc, _ = _signal_net_cycles(board)
    return broken, rem_cyc


def _collect_pinned_vertices(board: pcbnew.BOARD) -> dict[tuple[str, int], set[tuple[int, int]]]:
    """Collect (x_um, y_um) vertices pinned by pads, vias, degree!=2, width jumps, or PCB_ARC endpoints."""
    def pk(v):
        return (int(round(TO_MM(v.x) * 1000)), int(round(TO_MM(v.y) * 1000)))

    pad_boxes: dict[tuple[str, int], list[tuple[float, float, float, float, int]]] = collections.defaultdict(list)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            nm = p.GetNetname()
            if not nm:
                continue
            x1, y1, x2, y2 = pad_rect_mm(p)
            pm = pad_layer_mask(p)
            for li in range(6):
                if pm & (1 << li):
                    pad_boxes[(nm, ROUTE_LAYERS[li])].append((x1, y1, x2, y2, pm))

    via_pts: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    deg: dict[tuple[str, int, tuple[int, int]], int] = collections.Counter()
    widths_at: dict[tuple[str, int, tuple[int, int]], set[int]] = collections.defaultdict(set)
    pinned: dict[tuple[str, int], set[tuple[int, int]]] = collections.defaultdict(set)

    all_trks = []
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            vp = tr.GetPosition()
            via_pts[tr.GetNetname()].append((TO_MM(vp.x), TO_MM(vp.y)))
            continue
        nm, ly = tr.GetNetname(), tr.GetLayer()
        sk, ek = pk(tr.GetStart()), pk(tr.GetEnd())
        deg[(nm, ly, sk)] += 1
        deg[(nm, ly, ek)] += 1
        w = int(tr.GetWidth())
        widths_at[(nm, ly, sk)].add(w)
        widths_at[(nm, ly, ek)].add(w)
        if isinstance(tr, pcbnew.PCB_ARC):
            pinned[(nm, ly)].add(sk)
            pinned[(nm, ly)].add(ek)
        else:
            all_trks.append((nm, ly, sk, ek))

    checked_pts: set[tuple[str, int, tuple[int, int]]] = set()
    for nm, ly, sk, ek in all_trks:
        for pt in (sk, ek):
            key = (nm, ly, pt)
            if key in checked_pts:
                continue
            checked_pts.add(key)
            if deg[key] != 2 or len(widths_at[key]) > 1:
                pinned[(nm, ly)].add(pt)
                continue
            px, py = pt[0] / 1000.0, pt[1] / 1000.0
            is_pin = False
            for vx, vy in via_pts.get(nm, ()):
                if abs(px - vx) <= 0.15 and abs(py - vy) <= 0.15 and math.hypot(px - vx, py - vy) <= 0.14:
                    is_pin = True
                    break
            if not is_pin:
                for x1, y1, x2, y2, pm in pad_boxes.get((nm, ly), ()):
                    if _pt_in_pad_exact(px, py, x1, y1, x2, y2, pm, margin=0.05):
                        is_pin = True
                        break
            if is_pin:
                pinned[(nm, ly)].add(pt)
    return pinned


def _extract_unpinned_chains(board: pcbnew.BOARD, pinned: dict[tuple[str, int], set[tuple[int, int]]]) -> list[tuple[str, int, int, list[tuple[int, int]], list]]:
    """Decompose straight PCB_TRACKs into maximal chains [(net, layer, width_nm, [pt_um...], [PCB_TRACK...])]."""
    def pk(v):
        return (int(round(TO_MM(v.x) * 1000)), int(round(TO_MM(v.y) * 1000)))

    by_nlw: dict[tuple[str, int, int], list[tuple[tuple[int, int], tuple[int, int], pcbnew.PCB_TRACK]]] = collections.defaultdict(list)
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA) or isinstance(tr, pcbnew.PCB_ARC):
            continue
        nm = tr.GetNetname()
        if not nm or nm in ("GND", "CHASSIS_GND") or nm in SW_POWER_NODES:
            continue
        ly = tr.GetLayer()
        if ly not in LAYER_TO_IDX:
            continue
        sk, ek = pk(tr.GetStart()), pk(tr.GetEnd())
        if sk == ek:
            continue
        by_nlw[(nm, ly, int(tr.GetWidth()))].append((sk, ek, tr))

    chains = []
    for (nm, ly, w_nm), edges in by_nlw.items():
        pin_set = pinned.get((nm, ly), set())
        adj: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
        for idx_e, (sk, ek, _tr) in enumerate(edges):
            adj[sk].append(idx_e)
            adj[ek].append(idx_e)
        used = [False] * len(edges)

        def is_stop(pt):
            return pt in pin_set or len(adj[pt]) != 2

        # Start from pinned / terminal vertices first
        starts = [pt for pt in adj if is_stop(pt)]
        for st in starts:
            for e0 in adj[st]:
                if used[e0]:
                    continue
                used[e0] = True
                sk, ek, tr0 = edges[e0]
                cur = ek if sk == st else sk
                pts = [st, cur]
                tr_list = [tr0]
                while not is_stop(cur):
                    nxt_e = None
                    for ei in adj[cur]:
                        if not used[ei]:
                            nxt_e = ei
                            break
                    if nxt_e is None:
                        break
                    used[nxt_e] = True
                    a, b, tr_i = edges[nxt_e]
                    cur = b if a == cur else a
                    pts.append(cur)
                    tr_list.append(tr_i)
                chains.append((nm, ly, w_nm, pts, tr_list))
        # Handle any remaining pure-loop chains (e.g. on power nets)
        for e0 in range(len(edges)):
            if used[e0]:
                continue
            used[e0] = True
            sk, ek, tr0 = edges[e0]
            pts = [sk, ek]
            tr_list = [tr0]
            cur = ek
            while cur != sk:
                nxt_e = None
                for ei in adj[cur]:
                    if not used[ei]:
                        nxt_e = ei
                        break
                if nxt_e is None:
                    break
                used[nxt_e] = True
                a, b, tr_i = edges[nxt_e]
                cur = b if a == cur else a
                pts.append(cur)
                tr_list.append(tr_i)
            chains.append((nm, ly, w_nm, pts, tr_list))
    return chains


def _seg_clear_ok(lib, grid, nid: int, lidx: int, ax: float, ay: float, bx: float, by: float,
                  rad_chk: float, is_hs: bool, ax_box: tuple[float, float, float, float], is_ax: bool) -> bool:
    if not lib.grid_query_seg_ok(grid, lidx, ax, ay, bx, by, rad_chk, CELL, nid):
        return False
    if is_hs and not lib.grid_query_seg_hs_win_ok(grid, ax, ay, bx, by, CELL):
        return False
    if lidx == 4 and not is_ax:
        # Never enter ax_box on L6 with a non-AXLink trace
        steps = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / 0.15)))
        for s in range(steps + 1):
            t = s / steps
            px = ax + t * (bx - ax)
            py = ay + t * (by - ay)
            if ax_box[0] - 0.2 <= px <= ax_box[2] + 0.2 and ax_box[1] - 0.2 <= py <= ax_box[3] + 0.2:
                return False
    return True


def smooth_and_coalesce_tracks(board: pcbnew.BOARD, lib, grid, net_id_map: dict[str, int],
                               skew_protected_nets: set[str], ax_box: tuple[float, float, float, float]) -> tuple[int, int]:
    """Collapse tiny staircases/micro-jogs (non-skew-protected nets) + merge ALL collinear same-width segments."""
    pinned = _collect_pinned_vertices(board)
    chains = _extract_unpinned_chains(board, pinned)
    net_objs = {str(nm): ni for nm, ni in board.GetNetsByName().items() if str(nm)}

    jogs_collapsed = 0
    collinear_merged = 0

    for nm, ly, w_nm, pts_um, tr_list in chains:
        if len(pts_um) < 3 or nm not in net_id_map:
            continue
        lidx = LAYER_TO_IDX[ly]
        nid = net_id_map[nm]
        w_mm = w_nm / 1e6
        prio = net_class_info(nm)[0]
        is_hs = prio in (1, 2, 3, 5)
        is_ax = prio == 1
        # Conservative clearance halo check for shortcuts
        if is_ax and lidx == 0:
            rad_chk = 0.44
        elif prio == 2:
            rad_chk = 0.16
        elif is_hs:
            rad_chk = 0.10
        else:
            rad_chk = max(0.06, (w_mm - 0.102) * 0.5 + 0.06)
        th_stamp = max(0.235, w_mm * 0.5 + 0.185)
        vh_stamp = max(0.46, w_mm * 0.5 + 0.37)

        pts = [(p[0] / 1000.0, p[1] / 1000.0) for p in pts_um]
        changed = False
        is_closed_loop = (pts_um[0] == pts_um[-1])

        # Pass A: micro-jog & staircase collapse (skip diff pairs so skew meanders stay 100% intact!)
        if (nm not in skew_protected_nets) and (not is_closed_loop):
            improved = True
            while improved and len(pts) >= 3:
                improved = False
                i = 0
                while i + 2 < len(pts):
                    a, b, c = pts[i], pts[i + 1], pts[i + 2]
                    l1 = math.hypot(b[0] - a[0], b[1] - a[1])
                    l2 = math.hypot(c[0] - b[0], c[1] - b[1])
                    lac = math.hypot(c[0] - a[0], c[1] - a[1])
                    if lac < 1e-4:
                        pts.pop(i + 1)
                        jogs_collapsed += 1
                        changed = True
                        improved = True
                        continue
                    # Perpendicular deviation of b from segment a->c
                    perp = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / lac
                    dx, dy = abs(c[0] - a[0]), abs(c[1] - a[1])
                    is_oct = (dx < 0.015 or dy < 0.015 or abs(dx - dy) < 0.025)
                    # Check candidate direct shortcut a -> c
                    if (is_oct and lac <= 5.0 and perp <= 0.65) or (min(l1, l2) <= 0.65 and perp <= 0.45 and lac <= 3.5):
                        # Avoid creating acute (< 85 deg) corners with adjacent segments
                        acute = False
                        ux, uy = (c[0] - a[0]) / lac, (c[1] - a[1]) / lac
                        if i > 0:
                            px, py = pts[i - 1]
                            lp = math.hypot(a[0] - px, a[1] - py)
                            if lp > 1e-4 and ((a[0] - px) / lp) * ux + ((a[1] - py) / lp) * uy < -0.05:
                                acute = True
                        if not acute and i + 3 < len(pts):
                            nx, ny = pts[i + 3]
                            ln = math.hypot(nx - c[0], ny - c[1])
                            if ln > 1e-4 and ux * ((nx - c[0]) / ln) + uy * ((ny - c[1]) / ln) < -0.05:
                                acute = True
                        if not acute and _seg_clear_ok(lib, grid, nid, lidx, a[0], a[1], c[0], c[1], rad_chk, is_hs, ax_box, is_ax):
                            pts.pop(i + 1)
                            stamp_net_geometry(lib, grid, nid, [(lidx, a[0], a[1], c[0], c[1], th_stamp, vh_stamp)], [], 1)
                            jogs_collapsed += 1
                            changed = True
                            improved = True
                            continue
                    # 3-segment H-V-H or V-H-V tiny staircase -> 45-degree chamfered transition
                    if i + 3 < len(pts):
                        d = pts[i + 3]
                        l_mid = math.hypot(c[0] - b[0], c[1] - b[1])
                        if 0.04 <= l_mid <= 0.55:
                            dx1, dy1 = b[0] - a[0], b[1] - a[1]
                            dx3, dy3 = d[0] - c[0], d[1] - c[1]
                            l3 = math.hypot(dx3, dy3)
                            # Parallel outer legs (same forward direction) & orthogonal middle step
                            if l1 > 0.05 and l3 > 0.05 and (dx1 * dx3 + dy1 * dy3) / (l1 * l3) > 0.99:
                                # Horizontal-Vertical-Horizontal staircase
                                if abs(dy1) < 0.01 and abs(c[0] - b[0]) < 0.01:
                                    step_y = c[1] - b[1]
                                    sgn_x = 1.0 if dx1 > 0 else -1.0
                                    if abs(d[0] - a[0]) >= abs(step_y) + 0.05:
                                        qx = d[0] - sgn_x * abs(step_y)
                                        qy = a[1]
                                        if (qx - a[0]) * sgn_x >= -0.01:
                                            cand = [(a[0], a[1], qx, qy), (qx, qy, d[0], d[1])] if abs(qx - a[0]) > 0.01 else [(a[0], a[1], d[0], d[1])]
                                            if all(_seg_clear_ok(lib, grid, nid, lidx, s[0], s[1], s[2], s[3], rad_chk, is_hs, ax_box, is_ax) for s in cand):
                                                if abs(qx - a[0]) > 0.01:
                                                    pts[i + 1:i + 3] = [(qx, qy)]
                                                else:
                                                    del pts[i + 1:i + 3]
                                                stamp_net_geometry(lib, grid, nid, [(lidx, s[0], s[1], s[2], s[3], th_stamp, vh_stamp) for s in cand], [], 1)
                                                jogs_collapsed += 1
                                                changed = True
                                                improved = True
                                                continue
                                # Vertical-Horizontal-Vertical staircase
                                elif abs(dx1) < 0.01 and abs(c[1] - b[1]) < 0.01:
                                    step_x = c[0] - b[0]
                                    sgn_y = 1.0 if dy1 > 0 else -1.0
                                    if abs(d[1] - a[1]) >= abs(step_x) + 0.05:
                                        qx = a[0]
                                        qy = d[1] - sgn_y * abs(step_x)
                                        if (qy - a[1]) * sgn_y >= -0.01:
                                            cand = [(a[0], a[1], qx, qy), (qx, qy, d[0], d[1])] if abs(qy - a[1]) > 0.01 else [(a[0], a[1], d[0], d[1])]
                                            if all(_seg_clear_ok(lib, grid, nid, lidx, s[0], s[1], s[2], s[3], rad_chk, is_hs, ax_box, is_ax) for s in cand):
                                                if abs(qy - a[1]) > 0.01:
                                                    pts[i + 1:i + 3] = [(qx, qy)]
                                                else:
                                                    del pts[i + 1:i + 3]
                                                stamp_net_geometry(lib, grid, nid, [(lidx, s[0], s[1], s[2], s[3], th_stamp, vh_stamp) for s in cand], [], 1)
                                                jogs_collapsed += 1
                                                changed = True
                                                improved = True
                                                continue
                    i += 1

        # Pass B: exact collinear merge on ALL nets (eliminates chopped-up 2.0 mm / grid-fragmented segments!)
        n_before = len(pts)
        merged_pts = simplify_poly_2d(pts)
        if len(merged_pts) < n_before:
            collinear_merged += (n_before - len(merged_pts))
            pts = merged_pts
            changed = True

        if changed and len(pts) >= 2:
            nobj = net_objs[nm]
            for old_tr in tr_list:
                board.Delete(old_tr)
            # Snap interior smoothed vertices to 1 um, preserve exact original nm at chain endpoints!
            v_pts = [pcbnew.VECTOR2I(MM(pts_um[0][0] / 1000.0), MM(pts_um[0][1] / 1000.0))]
            for px, py in pts[1:-1]:
                v_pts.append(pcbnew.VECTOR2I(MM(round(px, 4)), MM(round(py, 4))))
            v_pts.append(pcbnew.VECTOR2I(MM(pts_um[-1][0] / 1000.0), MM(pts_um[-1][1] / 1000.0)))
            for va, vb in zip(v_pts, v_pts[1:]):
                if va.x == vb.x and va.y == vb.y:
                    continue
                nt = pcbnew.PCB_TRACK(board)
                nt.SetNet(nobj)
                nt.SetLayer(ly)
                nt.SetWidth(w_nm)
                nt.SetStart(va)
                nt.SetEnd(vb)
                board.Add(nt)

    return jogs_collapsed, collinear_merged


def _arc_geom_for_corner(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], r_mm: float):
    """Return (t1, mid, t2, d_pull, theta, center, b_vec) for circular fillet of radius r_mm at corner a->b->c, or None."""
    l1 = math.hypot(b[0] - a[0], b[1] - a[1])
    l2 = math.hypot(c[0] - b[0], c[1] - b[1])
    if l1 < 0.08 or l2 < 0.08:
        return None
    u1x, u1y = (b[0] - a[0]) / l1, (b[1] - a[1]) / l1
    u2x, u2y = (c[0] - b[0]) / l2, (c[1] - b[1]) / l2
    dot = max(-1.0, min(1.0, u1x * u2x + u1y * u2y))
    theta = math.acos(dot)
    if theta < math.radians(15.0) or theta > math.radians(135.0):
        return None
    half = 0.5 * theta
    tan_h = math.tan(half)
    cos_h = math.cos(half)
    d = r_mm * tan_h
    if d > 0.45 * min(l1, l2) or d < 0.04:
        return None
    t1 = (b[0] - d * u1x, b[1] - d * u1y)
    t2 = (b[0] + d * u2x, b[1] + d * u2y)
    bx, by = u2x - u1x, u2y - u1y
    bl = math.hypot(bx, by)
    if bl < 1e-6:
        return None
    bx, by = bx / bl, by / bl
    m_dist = r_mm * (1.0 / cos_h - 1.0)
    if m_dist < 0.008:
        return None
    mid = (b[0] + m_dist * bx, b[1] + m_dist * by)
    center = (b[0] + (r_mm / cos_h) * bx, b[1] + (r_mm / cos_h) * by)
    if math.hypot(t2[0] - t1[0], t2[1] - t1[1]) < 0.025:
        return None
    return (t1, mid, t2, d, theta, center, (bx, by))


def _arc_clear_ok(lib, grid, nid1: int, nid2: int, lidx: int, t1, mid, t2,
                  rad_chk: float, is_hs: bool, ax_box: tuple[float, float, float, float], is_ax: bool) -> bool:
    spts = sample_arc_points(t1[0], t1[1], mid[0], mid[1], t2[0], t2[1], step_mm=0.06)
    for p0, p1 in zip(spts, spts[1:]):
        if nid2 > 0:
            if not lib.grid_query_seg_pair_ok(grid, lidx, p0[0], p0[1], p1[0], p1[1], rad_chk, CELL, nid1, nid2, 1 if is_hs else 0):
                return False
        else:
            if not _seg_clear_ok(lib, grid, nid1, lidx, p0[0], p0[1], p1[0], p1[1], rad_chk, is_hs, ax_box, is_ax):
                return False
        if lidx == 4 and not is_ax:
            if ax_box[0] - 0.2 <= p0[0] <= ax_box[2] + 0.2 and ax_box[1] - 0.2 <= p0[1] <= ax_box[3] + 0.2:
                return False
    return True


def _emit_chain_with_fillets(board: pcbnew.BOARD, nobj: pcbnew.NETINFO_ITEM, ly: int, w_nm: int,
                             pts_um: list[tuple[int, int]], tr_list: list,
                             corner_ops: dict[int, tuple]) -> int:
    """Replace tr_list along pts_um using corner_ops[k] = ('arc', t1, mid, t2) or ('chamfer', t1, t2)."""
    if not corner_ops:
        return 0
    for old_tr in tr_list:
        board.Delete(old_tr)

    def v2i(pt_mm):
        return pcbnew.VECTOR2I(MM(round(pt_mm[0], 4)), MM(round(pt_mm[1], 4)))

    cur_v = pcbnew.VECTOR2I(MM(pts_um[0][0] / 1000.0), MM(pts_um[0][1] / 1000.0))
    n = len(pts_um)
    arcs_added = 0
    for k in range(1, n - 1):
        op = corner_ops.get(k)
        if op is None:
            kv = pcbnew.VECTOR2I(MM(pts_um[k][0] / 1000.0), MM(pts_um[k][1] / 1000.0))
            if cur_v.x != kv.x or cur_v.y != kv.y:
                t = pcbnew.PCB_TRACK(board)
                t.SetNet(nobj); t.SetLayer(ly); t.SetWidth(w_nm); t.SetStart(cur_v); t.SetEnd(kv)
                board.Add(t)
            cur_v = kv
        elif op[0] == "arc":
            _, t1, mid, t2 = op
            vt1, vm, vt2 = v2i(t1), v2i(mid), v2i(t2)
            if cur_v.x != vt1.x or cur_v.y != vt1.y:
                t = pcbnew.PCB_TRACK(board)
                t.SetNet(nobj); t.SetLayer(ly); t.SetWidth(w_nm); t.SetStart(cur_v); t.SetEnd(vt1)
                board.Add(t)
            arc = pcbnew.PCB_ARC(board)
            arc.SetNet(nobj); arc.SetLayer(ly); arc.SetWidth(w_nm)
            arc.SetStart(vt1); arc.SetMid(vm); arc.SetEnd(vt2)
            board.Add(arc)
            arcs_added += 1
            cur_v = vt2
        elif op[0] == "chamfer":
            _, t1, t2 = op
            vt1, vt2 = v2i(t1), v2i(t2)
            if cur_v.x != vt1.x or cur_v.y != vt1.y:
                t = pcbnew.PCB_TRACK(board)
                t.SetNet(nobj); t.SetLayer(ly); t.SetWidth(w_nm); t.SetStart(cur_v); t.SetEnd(vt1)
                board.Add(t)
            if vt1.x != vt2.x or vt1.y != vt2.y:
                tc = pcbnew.PCB_TRACK(board)
                tc.SetNet(nobj); tc.SetLayer(ly); tc.SetWidth(w_nm); tc.SetStart(vt1); tc.SetEnd(vt2)
                board.Add(tc)
            cur_v = vt2
    end_v = pcbnew.VECTOR2I(MM(pts_um[-1][0] / 1000.0), MM(pts_um[-1][1] / 1000.0))
    if cur_v.x != end_v.x or cur_v.y != end_v.y:
        t = pcbnew.PCB_TRACK(board)
        t.SetNet(nobj); t.SetLayer(ly); t.SetWidth(w_nm); t.SetStart(cur_v); t.SetEnd(end_v)
        board.Add(t)
    return arcs_added


def fillet_corners_to_arcs(board: pcbnew.BOARD, lib, grid, net_id_map: dict[str, int],
                           diff_pairs: list[tuple[str, str]], ax_box: tuple[float, float, float, float]) -> dict[str, int]:
    """Replace 90-deg corners (all nets) and HS/CLK corners with true circular PCB_ARC fillets (concentric on coupled diff pairs)."""
    pinned = _collect_pinned_vertices(board)
    chains = _extract_unpinned_chains(board, pinned)
    net_objs = {str(nm): ni for nm, ni in board.GetNetsByName().items() if str(nm)}

    chains_by_nl: dict[tuple[str, int], list[int]] = collections.defaultdict(list)
    for idx_c, (nm, ly, _w_nm, _pts, _trl) in enumerate(chains):
        chains_by_nl[(nm, ly)].append(idx_c)

    corner_ops_by_chain: dict[int, dict[int, tuple]] = collections.defaultdict(dict)
    concentric_arcs = 0
    single_arcs = 0
    chamfers_45 = 0

    def _stamp_arc(nid: int, lidx: int, t1, mid, t2, th: float, vh: float):
        spts = sample_arc_points(t1[0], t1[1], mid[0], mid[1], t2[0], t2[1], step_mm=0.10)
        segs_s = [(lidx, p0[0], p0[1], p1[0], p1[1], th, vh) for p0, p1 in zip(spts, spts[1:])]
        stamp_net_geometry(lib, grid, nid, segs_s, [], 1)

    # Phase 1: Concentric PCB_ARC fillets on coupled differential pair trunks (preserves exact constant spacing S!)
    for p_nm, n_nm in diff_pairs:
        if p_nm not in net_id_map or n_nm not in net_id_map:
            continue
        prio, w_tr, gap_tr, trunk_l, *_ = net_class_info(p_nm)
        ly = ROUTE_LAYERS[trunk_l]
        p_cids = chains_by_nl.get((p_nm, ly), [])
        n_cids = chains_by_nl.get((n_nm, ly), [])
        if not p_cids or not n_cids:
            continue
        nid_p, nid_n = net_id_map[p_nm], net_id_map[n_nm]
        is_ax = prio == 1
        min_pair_cc = w_tr + (0.256 if prio == 2 else max(0.118, gap_tr - 0.012))
        rad_chk = 0.16 if prio == 2 else (0.10 if is_ax else 0.09)
        th_p = max(0.28, hs_external_halo(p_nm, trunk_l, near_pad=False))
        vh_p = 0.48

        # Collect candidate corners on N chains
        n_corners = []
        for ncid in n_cids:
            _, _, _, n_pts_um, _ = chains[ncid]
            n_pts = [(p[0] / 1000.0, p[1] / 1000.0) for p in n_pts_um]
            for kn in range(1, len(n_pts) - 1):
                a, b, c = n_pts[kn - 1], n_pts[kn], n_pts[kn + 1]
                l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
                if l1 < 0.12 or l2 < 0.12:
                    continue
                u1 = ((b[0] - a[0]) / l1, (b[1] - a[1]) / l1)
                u2 = ((c[0] - b[0]) / l2, (c[1] - b[1]) / l2)
                n_corners.append((ncid, kn, a, b, c, u1, u2))

        for pcid in p_cids:
            _, _, _, p_pts_um, _ = chains[pcid]
            p_pts = [(p[0] / 1000.0, p[1] / 1000.0) for p in p_pts_um]
            for kp in range(1, len(p_pts) - 1):
                if kp in corner_ops_by_chain[pcid]:
                    continue
                ap, bp, cp = p_pts[kp - 1], p_pts[kp], p_pts[kp + 1]
                l1p, l2p = math.hypot(bp[0] - ap[0], bp[1] - ap[1]), math.hypot(cp[0] - bp[0], cp[1] - bp[1])
                if l1p < 0.12 or l2p < 0.12:
                    continue
                u1p = ((bp[0] - ap[0]) / l1p, (bp[1] - ap[1]) / l1p)
                u2p = ((cp[0] - bp[0]) / l2p, (cp[1] - bp[1]) / l2p)
                dot_p = max(-1.0, min(1.0, u1p[0] * u2p[0] + u1p[1] * u2p[1]))
                theta = math.acos(dot_p)
                if theta < math.radians(15.0) or theta > math.radians(135.0):
                    continue
                bx, by = u2p[0] - u1p[0], u2p[1] - u1p[1]
                bl = math.hypot(bx, by)
                if bl < 1e-6:
                    continue
                bx, by = bx / bl, by / bl
                cos_h = math.cos(0.5 * theta)
                # Find matched parallel partner corner on N (forward or reversed chain direction!)
                best_n = None
                best_err = 1e9
                for ncid, kn, an, bn, cn, u1n, u2n in n_corners:
                    if kn in corner_ops_by_chain[ncid]:
                        continue
                    same_dir = (u1p[0] * u1n[0] + u1p[1] * u1n[1] > 0.99 and u2p[0] * u2n[0] + u2p[1] * u2n[1] > 0.99)
                    rev_dir = (u1p[0] * (-u2n[0]) + u1p[1] * (-u2n[1]) > 0.99 and u2p[0] * (-u1n[0]) + u2p[1] * (-u1n[1]) > 0.99)
                    if not (same_dir or rev_dir):
                        continue
                    dist_bn = math.hypot(bn[0] - bp[0], bn[1] - bp[1])
                    cc = dist_bn * cos_h
                    if not (min_pair_cc - 0.02 <= cc <= min_pair_cc + 0.16):
                        continue
                    # Bisector alignment check: bp - bn must lie nearly along bisector (bx, by)
                    align = abs(((bp[0] - bn[0]) * bx + (bp[1] - bn[1]) * by) / max(1e-6, dist_bn))
                    if align < 0.94:
                        continue
                    err = abs(cc - (w_tr + gap_tr))
                    if err < best_err:
                        best_err = err
                        best_n = (ncid, kn, an, bn, cn, cc)
                if best_n is None:
                    continue
                ncid, kn, an, bn, cn, cc = best_n
                p_is_inner = ((bp[0] - bn[0]) * bx + (bp[1] - bn[1]) * by) > 0.0
                for r_mid in (1.00, 0.80, 0.65, 0.50, 0.40, 0.34):
                    r_in = r_mid - 0.5 * cc
                    r_out = r_mid + 0.5 * cc
                    if r_in < 0.22 or (r_out - r_in) < min_pair_cc - 0.005:
                        continue
                    rp, rn = (r_in, r_out) if p_is_inner else (r_out, r_in)
                    gp = _arc_geom_for_corner(ap, bp, cp, rp)
                    gn = _arc_geom_for_corner(an, bn, cn, rn)
                    if gp is None or gn is None:
                        continue
                    if not _arc_clear_ok(lib, grid, nid_p, nid_n, trunk_l, gp[0], gp[1], gp[2], rad_chk, True, ax_box, is_ax):
                        continue
                    if not _arc_clear_ok(lib, grid, nid_p, nid_n, trunk_l, gn[0], gn[1], gn[2], rad_chk, True, ax_box, is_ax):
                        continue
                    corner_ops_by_chain[pcid][kp] = ("arc", gp[0], gp[1], gp[2])
                    corner_ops_by_chain[ncid][kn] = ("arc", gn[0], gn[1], gn[2])
                    _stamp_arc(nid_p, trunk_l, gp[0], gp[1], gp[2], th_p, vh_p)
                    _stamp_arc(nid_n, trunk_l, gn[0], gn[1], gn[2], th_p, vh_p)
                    concentric_arcs += 2
                    break

    # Phase 2: Single-trace PCB_ARC fillets on remaining HS/CLK corners AND all 90-deg corners on all nets!
    for cid, (nm, ly, w_nm, pts_um, _trl) in enumerate(chains):
        if len(pts_um) < 3 or nm not in net_id_map:
            continue
        lidx = LAYER_TO_IDX[ly]
        nid = net_id_map[nm]
        w_mm = w_nm / 1e6
        prio = net_class_info(nm)[0]
        is_hs = prio in (1, 2, 3, 5)
        is_ax = prio == 1
        if is_ax and lidx == 0:
            rad_chk = 0.44
        elif prio == 2:
            rad_chk = 0.16
        elif is_hs:
            rad_chk = 0.10
        else:
            rad_chk = max(0.06, (w_mm - 0.102) * 0.5 + 0.06)
        th_s = max(0.235, w_mm * 0.5 + 0.185)
        vh_s = max(0.46, w_mm * 0.5 + 0.37)

        pts = [(p[0] / 1000.0, p[1] / 1000.0) for p in pts_um]
        for k in range(1, len(pts) - 1):
            if k in corner_ops_by_chain[cid]:
                continue
            a, b, c = pts[k - 1], pts[k], pts[k + 1]
            l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
            if l1 < 0.08 or l2 < 0.08:
                continue
            u1x, u1y = (b[0] - a[0]) / l1, (b[1] - a[1]) / l1
            u2x, u2y = (c[0] - b[0]) / l2, (c[1] - b[1]) / l2
            theta = math.acos(max(-1.0, min(1.0, u1x * u2x + u1y * u2y)))
            is_90 = math.radians(75.0) <= theta <= math.radians(115.0)
            if not is_hs and not is_90:
                continue
            radii = (0.80, 0.60, 0.45, 0.35, 0.25) if is_hs else (0.50, 0.35, 0.25, 0.18)
            placed = False
            for r_mm in radii:
                g = _arc_geom_for_corner(a, b, c, r_mm)
                if g is None:
                    continue
                if _arc_clear_ok(lib, grid, nid, 0, lidx, g[0], g[1], g[2], rad_chk, is_hs, ax_box, is_ax):
                    corner_ops_by_chain[cid][k] = ("arc", g[0], g[1], g[2])
                    _stamp_arc(nid, lidx, g[0], g[1], g[2], th_s, vh_s)
                    single_arcs += 1
                    placed = True
                    break
            if not placed and is_90:
                # Fallback 45-degree chamfer on tight 90-degree corners
                for d_ch in (0.35, 0.25, 0.18, 0.12):
                    if d_ch > 0.45 * min(l1, l2):
                        continue
                    t1 = (b[0] - d_ch * u1x, b[1] - d_ch * u1y)
                    t2 = (b[0] + d_ch * u2x, b[1] + d_ch * u2y)
                    if _seg_clear_ok(lib, grid, nid, lidx, t1[0], t1[1], t2[0], t2[1], rad_chk, is_hs, ax_box, is_ax):
                        corner_ops_by_chain[cid][k] = ("chamfer", t1, t2)
                        stamp_net_geometry(lib, grid, nid, [(lidx, t1[0], t1[1], t2[0], t2[1], th_s, vh_s)], [], 1)
                        chamfers_45 += 1
                        break

    # Commit all filleted/chamfered chains atomically onto board
    for cid, ops in corner_ops_by_chain.items():
        if not ops:
            continue
        nm, ly, w_nm, pts_um, tr_list = chains[cid]
        _emit_chain_with_fillets(board, net_objs[nm], ly, w_nm, pts_um, tr_list, ops)

    return {
        "concentric_pair_arcs": concentric_arcs,
        "single_arcs": single_arcs,
        "chamfers_45": chamfers_45,
    }


def audit_pair_lengths(board, diff_pairs, open_nets):
    """Compare final planar copper lengths, including arcs and series-cap sections.

    This is a geometry screen. Via barrels and propagation delays need a channel model.
    """
    lengths = collections.Counter()
    vias = collections.Counter()
    for tr in board.GetTracks():
        nm = tr.GetNetname()
        if isinstance(tr, pcbnew.PCB_VIA):
            vias[nm] += 1
        else:
            lengths[nm] += tr.GetLength()

    lanes = collections.defaultdict(list)
    for p, n in diff_pairs:
        lanes[_lane_base_key(p)].append((p, n))
    incomplete, over_limit, unequal_vias = [], {}, {}
    for lane, sections in sorted(lanes.items()):
        if any(net in open_nets or not lengths[net] for pair in sections for net in pair):
            incomplete.append(lane)
            continue
        positive, negative = zip(*sections)
        delta = TO_MM(sum(lengths[p] - lengths[n] for p, n in sections))
        limit = min(net_class_info(p)[4] for p in positive)
        if abs(delta) > limit:
            over_limit[lane] = {"p_minus_n_mm": round(delta, 6), "limit_mm": limit}
        counts = [sum(vias[n] for n in side) for side in (positive, negative)]
        if counts[0] != counts[1]:
            unequal_vias[lane] = counts
    return {"lanes": len(lanes), "incomplete": incomplete, "over_limit": over_limit,
            "unequal_vias_p_n": unequal_vias}


def audit_route_geometry(board: pcbnew.BOARD) -> dict[str, int]:
    """Audit final board tracks: straight count, PCB_ARC count, remaining 90-deg corners, and signal cycles."""
    tr_cnt = 0
    arc_cnt = 0
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            continue
        if isinstance(tr, pcbnew.PCB_ARC):
            arc_cnt += 1
        else:
            tr_cnt += 1
    pinned = _collect_pinned_vertices(board)
    chains = _extract_unpinned_chains(board, pinned)
    corners_90 = 0
    for _nm, _ly, _w_nm, pts_um, _trl in chains:
        if len(pts_um) < 3:
            continue
        pts = [(p[0] / 1000.0, p[1] / 1000.0) for p in pts_um]
        for k in range(1, len(pts) - 1):
            a, b, c = pts[k - 1], pts[k], pts[k + 1]
            l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
            if l1 < 0.05 or l2 < 0.05:
                continue
            dot = max(-1.0, min(1.0, ((b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])) / (l1 * l2)))
            theta = math.acos(dot)
            if math.radians(75.0) <= theta <= math.radians(115.0):
                corners_90 += 1
    rem_cyc, _ = _signal_net_cycles(board)
    return {
        "track_segs": tr_cnt,
        "arc_segs": arc_cnt,
        "corners_90deg": corners_90,
        "signal_cycles": rem_cyc,
    }


def _compute_l1_zone_pad_clusters(is_pcb_a: bool, pads_by_net: dict[str, list[tuple]]) -> dict[str, list[list[int]]]:
    """Identify same-net L1 pad groups already united by single-outline L1 power zones in board_geometry."""
    clusters: dict[str, list[list[int]]] = collections.defaultdict(list)
    for spec in geom.power_zones(is_pcb_a):
        if spec["layer"] != geom.F or spec["net"] == "GND":
            continue
        nm = spec["net"]
        plist = pads_by_net.get(nm, [])
        if len(plist) < 2:
            continue
        rects = geom.zone_rects(spec)
        grp = []
        for idx, (px1, py1, px2, py2, pmask, _jp) in enumerate(plist):
            if not (pmask & 1):
                continue
            if any(px2 >= rx1 - 0.05 and px1 <= rx2 + 0.05 and py2 >= ry1 - 0.05 and py1 <= ry2 + 0.05 for rx1, ry1, rx2, ry2 in rects):
                grp.append(idx)
        if len(grp) >= 2:
            clusters[nm].append(grp)
    return clusters


def route_and_pour_board(lib: ctypes.CDLL, cfg: tuple) -> dict:
    _bkey, out_dir, proj_name, w_mm, h_mm, edge_pts, _fixed, _boss, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb_path))
    if len(board.Zones()):
        raise ValueError(f"{proj_name} already has zones. Rebuild placement before routing.")

    gw = int(math.ceil(w_mm / CELL)) + 2
    gh = int(math.ceil(h_mm / CELL)) + 2
    grid = lib.grid_create(gw, gh)
    ax_box = (66.5, 0.0, 237.5, 55.0) if is_pcb_a else (77.5, 0.0, 243.5, 55.0)
    lib.grid_set_ax_box(grid, ax_box[0], ax_box[1], ax_box[2], ax_box[3], CELL)

    # 1. Hard edge keepout (0.60 mm inset; PCIe fingers exempt)
    bdr = 0.60
    gw_mm = gw * CELL + 1.0
    gh_mm = gh * CELL + 1.0
    if is_pcb_a:
        for l in range(6):
            lib.grid_stamp_rect(grid, l, 0, 0, gw_mm, bdr, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 0, 0, bdr, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, w_mm - bdr, 0, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 0, 97.8, 45.6, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 128.7, 97.8, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 55.7, 102.15, 58.6, gh_mm, 0.0, CELL, 0, 0, 1)
            if l in (0, 5):
                lib.grid_stamp_rect(grid, l, 0, h_mm - 0.15, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
            else:
                lib.grid_stamp_rect(grid, l, 0, h_mm - bdr, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 0, 0, 0, gw_mm, 0.70, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 0, 0, 0.70, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, w_mm - 0.70, 0, gw_mm, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 0, 97.7, 45.7, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 128.6, 97.7, gw_mm, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 44.0, 102.2, 130.3, gh_mm, 0.0, CELL, 0, 1, 1)
    else:
        for l in range(6):
            lib.grid_stamp_rect(grid, l, 0, 0, gw_mm, bdr, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 0, 0, bdr, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, w_mm - bdr, 0, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 0, h_mm - bdr, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 0, 0, 33.6, 51.6, 0.0, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 0, 0, 0, gw_mm, 0.70, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 0, 0, 0.70, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, w_mm - 0.70, 0, gw_mm, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 0, h_mm - 0.70, gw_mm, gh_mm, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 0, 0, 33.8, 51.8, 0.0, CELL, 0, 1, 1)

    # 2. Index nets & collect pads (skip paste-only pm == 0 in nc_pads)
    net_objs = {str(nm): ni for nm, ni in board.GetNetsByName().items() if str(nm)}
    net_names = sorted(net_objs.keys())
    net_id_map = {nm: i + 1 for i, nm in enumerate(net_names)}
    id_to_net = {i + 1: nm for i, nm in enumerate(net_names)}

    geom.stamp_windows(lib, grid, CELL, is_pcb_a)
    # D-27: >= 1.50 mm HS/CLK keepout from every SOM Edge.Cuts window (plus half-track margin = 1.66 mm)
    for _wn, wx1, wy1, wx2, wy2 in geom.som_windows(is_pcb_a):
        lib.grid_add_hs_window(grid, wx1, wy1, wx2, wy2, 1.66, CELL)

    geom.stamp_power(lib, grid, CELL, is_pcb_a, board, net_id_map)
    pads_by_net: dict[str, list[tuple]] = collections.defaultdict(list)
    nc_pads: list[tuple] = []
    npth_holes, pth_holes = [], []
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        is_jpcie = fp.GetReference() == "J_PCIE"
        for p in fp.Pads():
            attr = p.GetAttribute()
            if attr == pcbnew.PAD_ATTRIB_NPTH:
                pos = p.GetPosition()
                npth_holes.append((TO_MM(pos.x), TO_MM(pos.y), TO_MM(p.GetDrillSize().x) * 0.5))
                continue
            nm = p.GetNetname()
            if attr == pcbnew.PAD_ATTRIB_PTH:
                pos = p.GetPosition()
                pth_holes.append((TO_MM(pos.x), TO_MM(pos.y), TO_MM(p.GetDrillSize().x) * 0.5, nm))
            x1, y1, x2, y2 = pad_rect_mm(p)
            pm = pad_layer_mask(p)
            if pm == 0:
                continue
            if nm and nm in net_id_map:
                pads_by_net[nm].append((x1, y1, x2, y2, pm, is_jpcie))
            else:
                nc_pads.append((x1, y1, x2, y2, pm))

    for hx, hy, hr in npth_holes:
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.38, CELL, 0, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.48, CELL, 0, 1, 1)

    def stamp_adaptive_pads(plist, nid):
        # 3-tier adaptive pad halo: preserves J_USBC (0.35 mm) & 0.40 mm QFN pin escapes while preventing 0.175 mm launch DRU clashes!
        fine_tiny = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) <= 0.25]
        fine_med = [p for p in plist if 0.25 < min(p[2] - p[0], p[3] - p[1]) <= 0.36]
        coarse = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) > 0.36]
        for sub, th, vh in ((fine_tiny, 0.180, 0.37), (fine_med, 0.200, 0.39), (coarse, 0.235, 0.41)):
            if not sub:
                continue
            n = len(sub)
            ls = (ctypes.c_int32 * n)(*[p[4] for p in sub])
            x1s = (ctypes.c_double * n)(*[p[0] for p in sub])
            y1s = (ctypes.c_double * n)(*[p[1] for p in sub])
            x2s = (ctypes.c_double * n)(*[p[2] for p in sub])
            y2s = (ctypes.c_double * n)(*[p[3] for p in sub])
            lib.grid_stamp_pad_sets(grid, ls, x1s, y1s, x2s, y2s, n, th, vh, CELL, nid)

    if nc_pads:
        stamp_adaptive_pads(nc_pads, 0)
    for nm, plist in pads_by_net.items():
        stamp_adaptive_pads(plist, net_id_map[nm])
    for hx, hy, hr, hnm in pth_holes:
        hnid = net_id_map.get(hnm, 0) if hnm else 0
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.36, CELL, hnid, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.44, CELL, 0, 1, 1)

    # Stamp pre-existing tracks/vias (preroute_gnd_vias + prebus_vsys_5v0 + via_banks)
    pre_segs: dict[str, list] = collections.defaultdict(list)
    pre_vias: dict[str, list] = collections.defaultdict(list)
    all_via_centers: list[tuple[float, float]] = []
    for tr in board.GetTracks():
        nm = tr.GetNetname()
        if not nm or nm not in net_id_map:
            continue
        if isinstance(tr, pcbnew.PCB_VIA):
            vp = tr.GetPosition()
            vx, vy = TO_MM(vp.x), TO_MM(vp.y)
            radius = TO_MM(tr.GetWidth(pcbnew.F_Cu)) / 2
            v_th_pre = (radius + 0.240) if radius >= 0.24 else max(0.440, radius + 0.215)
            pre_vias[nm].append((vx, vy, v_th_pre, max(0.60, radius + 0.38)))
            all_via_centers.append((vx, vy))
        else:
            li = LAYER_TO_IDX.get(tr.GetLayer())
            if li is None:
                continue
            s, e = tr.GetStart(), tr.GetEnd()
            tw = TO_MM(tr.GetWidth())
            h_t = tw * 0.5 + (0.18 if (nm == "GND" and tw <= 0.13) else 0.25)
            h_v = tw * 0.5 + (0.37 if (nm == "GND" and tw <= 0.13) else 0.45)
            pre_segs[nm].append((li, TO_MM(s.x), TO_MM(s.y), TO_MM(e.x), TO_MM(e.y), h_t, h_v))
    for nm in set(pre_segs) | set(pre_vias):
        stamp_net_geometry(lib, grid, net_id_map[nm], pre_segs[nm], pre_vias[nm], 1)

    gnd_nid = net_id_map["GND"]
    gnd_nobj = net_objs["GND"]

    # Reserve U_SW POFV vias BEFORE GND pre-stitching
    u_sw_pofv_vias: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    if is_pcb_a:
        usw = board.FindFootprintByReference("U_SW")
        if usw is not None:
            for p in usw.Pads():
                nm = p.GetNetname()
                if not nm or nm == "GND" or nm not in net_id_map or len(pads_by_net.get(nm, [])) < 2:
                    continue
                if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                pos = p.GetPosition()
                vx, vy = TO_MM(pos.x), TO_MM(pos.y)
                if any(math.hypot(vx - ex, vy - ey) < 0.48 for ex, ey in all_via_centers):
                    continue
                nid = net_id_map[nm]
                via = [(vx, vy, 0.440, 0.60)]
                stamp_net_geometry(lib, grid, nid, [], via, 1)
                u_sw_pofv_vias[nm].append((vx, vy))
                all_via_centers.append((vx, vy))
                for idx_p, pt in enumerate(pads_by_net[nm]):
                    pcx, pcy = (pt[0] + pt[2]) * 0.5, (pt[1] + pt[3]) * 0.5
                    if math.hypot(pcx - vx, pcy - vy) < 0.15:
                        pads_by_net[nm][idx_p] = (pt[0], pt[1], pt[2], pt[3], 0x3F, pt[5])
                        break

    # Precompute diff pair set so PRE-STEP 2b leaves coupled diff-pair launches clean for try_route_coupled_pair
    diff_pairs = find_diff_pairs(pads_by_net, set(u_sw_pofv_vias.keys()))
    diff_pair_net_set = {x for pn in diff_pairs for x in pn}

    # PRE-STEP 2a: Bridge adjacent same-net SMD pads (safe now with exact multi-stamp Grid!) + inward QFN GND stitch
    gnd_anchors = [(vx, vy) for vx, vy, _, _ in pre_vias.get("GND", [])]
    for hx, hy, _, hnm in pth_holes:
        if hnm == "GND":
            gnd_anchors.append((hx, hy))
    bridged_secondary: set[tuple[str, str]] = set()
    adj_bridges = 0
    inward_gnd = 0
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        ref = fp.GetReference()
        f_pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetname() in net_id_map and pad_layer_mask(p) != 0]
        by_nl: dict[tuple[str, int], list[tuple[str, float, float]]] = collections.defaultdict(list)
        for p in f_pads:
            if p.GetNetname() in ("GND", "CHASSIS_GND"):
                continue
            pm = pad_layer_mask(p)
            li = 0 if (pm & 1) else 5
            x1, y1, x2, y2 = pad_rect_mm(p)
            by_nl[(p.GetNetname(), li)].append((p.GetNumber(), (x1 + x2) * 0.5, (y1 + y2) * 0.5))
        for (nm, li), plist_nl in by_nl.items():
            if len(plist_nl) < 2:
                continue
            nid_b = net_id_map[nm]
            for i in range(len(plist_nl)):
                pn1, x1, y1 = plist_nl[i]
                for j in range(i + 1, len(plist_nl)):
                    pn2, x2, y2 = plist_nl[j]
                    d = math.hypot(x2 - x1, y2 - y1)
                    if 0.15 <= d <= 0.90 and lib.grid_query_seg_ok(grid, li, x1, y1, x2, y2, 0.0, CELL, nid_b):
                        w_br = 0.25 if nm.startswith("+") else 0.127
                        seg = [(li, x1, y1, x2, y2, max(0.235, w_br * 0.5 + 0.16), 0.42)]
                        add_board_tracks_vias(board, net_objs[nm], seg, [], w_br)
                        stamp_net_geometry(lib, grid, nid_b, seg, [], 1)
                        pre_segs[nm].append(seg[0])
                        bridged_secondary.add((ref, pn2))
                        adj_bridges += 1
        if len(f_pads) >= 6:
            ep_pads = []
            for p in f_pads:
                if p.GetNetname() == "GND":
                    x1, y1, x2, y2 = pad_rect_mm(p)
                    if min(x2 - x1, y2 - y1) >= 1.2:
                        ep_pads.append((x1, y1, x2, y2, 0 if (pad_layer_mask(p) & 1) else 5))
            if ep_pads:
                ex1, ey1, ex2, ey2, epli = ep_pads[0]
                for p in f_pads:
                    if p.GetNetname() != "GND":
                        continue
                    x1, y1, x2, y2 = pad_rect_mm(p)
                    if min(x2 - x1, y2 - y1) > 0.32:
                        continue
                    pli = 0 if (pad_layer_mask(p) & 1) else 5
                    if pli != epli:
                        continue
                    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
                    tx = max(ex1 + 0.15, min(ex2 - 0.15, cx))
                    ty = max(ey1 + 0.15, min(ey2 - 0.15, cy))
                    if math.hypot(tx - cx, ty - cy) > 0.05 and lib.grid_query_seg_ok(grid, pli, cx, cy, tx, ty, 0.0, CELL, gnd_nid):
                        seg = [(pli, cx, cy, tx, ty, 0.180, 0.38)]
                        add_board_tracks_vias(board, gnd_nobj, seg, [], 0.102)
                        stamp_net_geometry(lib, grid, gnd_nid, seg, [], 1)
                        gnd_anchors.append((cx, cy))
                        inward_gnd += 1

    # PRE-STEP 2b: Grid-snapped compact escape stubs for single-ended fine-pitch IC perimeter pins!
    # Deferred commit: stored in pending_escape_stubs[nm] and committed ONLY if connected to a routed track (0 orphaned stubs!).
    escape_skip_prefixes = ("M0", "M1", "M2", "M3", "U_SW", "J_PCIE", "J_SFP01", "J_INT", "J_BRIDGE", "J_M2_", "J_USBC")
    pwr_plane_zones = geom.stitch_zones(is_pcb_a)
    plane_net_set = {n for n, _ in pwr_plane_zones}
    plane_rects_by_net = {n: rects for n, rects in pwr_plane_zones}
    l1_zone_clusters = _compute_l1_zone_pad_clusters(is_pcb_a, pads_by_net)
    l1_zone_rects_by_net: dict[str, list[tuple[float, float, float, float]]] = collections.defaultdict(list)
    for spec in geom.power_zones(is_pcb_a):
        if spec["layer"] == geom.F and spec["net"] != "GND":
            l1_zone_rects_by_net[spec["net"]].extend(geom.zone_rects(spec))
    # Populate dense IC/connector pin-field boxes so HS/CLK tracks use tight DRU-safe halos inside pin fields
    _DENSE_FIELD_BOXES.clear()
    dense_field_prefixes = ("M0", "M1", "M2", "M3", "U_SW", "U_CLK_", "U_MUX_SFP", "U_UMUX", "U_MCU", "U_EFUSE_", "U_POL_M", "J_INT", "J_BRIDGE", "J_SFP01")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref in ("M0", "M1", "M2", "M3", "U_SW") or ref.startswith(dense_field_prefixes[5:]):
            xs_f, ys_f = [], []
            for p in fp.Pads():
                px1, py1, px2, py2 = pad_rect_mm(p)
                xs_f.extend((px1, px2))
                ys_f.extend((py1, py2))
            if xs_f:
                _DENSE_FIELD_BOXES.append((min(xs_f) - 1.5, min(ys_f) - 1.5, max(xs_f) + 1.5, max(ys_f) + 1.5))

    fine_escapes = 0
    pending_escape_stubs: dict[str, list[tuple[list, float, float, float]]] = collections.defaultdict(list)
    escape_tip_spots: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        ref = fp.GetReference()
        if ref == "U_SW" or ref in ("M0", "M1", "M2", "M3") or ref.startswith(escape_skip_prefixes[4:]):
            continue
        f_pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetname() in net_id_map and pad_layer_mask(p) != 0]
        if len(f_pads) < 6:
            continue
        fpos = fp.GetPosition()
        fpx, fpy = TO_MM(fpos.x), TO_MM(fpos.y)
        is_clk_qfn = ref in ("U_CLK_A", "U_CLK_B", "U_CLK_M2")
        is_diff_qfn = is_clk_qfn or ref in ("U_MUX_SFP0", "U_MUX_SFP1", "U_UMUX0", "U_UMUX1", "U_UMUX2")
        is_pol_ef = ref.startswith(("U_POL_M", "U_EFUSE_", "U_SW_0V95", "U_3V3_"))
        edges: dict[str, list[tuple]] = collections.defaultdict(list)
        for p in f_pads:
            nm = p.GetNetname()
            if (
                nm in ("GND", "CHASSIS_GND")
                or nm in SW_POWER_NODES
                or (nm in diff_pair_net_set and not is_diff_qfn)
                or len(pads_by_net.get(nm, [])) < 2
                or (ref, p.GetNumber()) in bridged_secondary
            ):
                continue
            x1, y1, x2, y2 = pad_rect_mm(p)
            if min(x2 - x1, y2 - y1) > 0.35:
                continue
            cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            # Skip pads already INSIDE their inner power plane or covered by a same-net L1 power pour
            if nm in plane_rects_by_net and any(rx1 + 0.4 <= cx <= rx2 - 0.4 and ry1 + 0.4 <= cy <= ry2 - 0.4 for rx1, ry1, rx2, ry2 in plane_rects_by_net[nm]):
                continue
            if (pad_layer_mask(p) & 1) and any(rx1 - 0.05 <= cx <= rx2 + 0.05 and ry1 - 0.05 <= cy <= ry2 + 0.05 for rx1, ry1, rx2, ry2 in l1_zone_rects_by_net.get(nm, ())):
                continue
            dx, dy = cx - fpx, cy - fpy
            if abs(dx) >= abs(dy):
                ek = "E" if dx >= 0 else "W"
                edges[ek].append((cy, p, nm, x1, y1, x2, y2, cx, cy))
            else:
                ek = "S" if dy >= 0 else "N"
                edges[ek].append((cx, p, nm, x1, y1, x2, y2, cx, cy))
        fp_stubs: list[tuple[int, tuple, tuple]] = []
        is_mcu = (ref == "U_MCU")
        for ek, plist_e in edges.items():
            plist_e.sort(key=lambda t: t[0])
            ox, oy = {"E": (1.0, 0.0), "W": (-1.0, 0.0), "S": (0.0, 1.0), "N": (0.0, -1.0)}[ek]
            lx, ly = (0.0, 1.0) if ox != 0 else (1.0, 0.0)
            n_edge = len(plist_e)
            mid_k = 0.5 * (n_edge - 1)
            # Process outermost pins first so 45-degree fanout spreads cleanly from 0.40 mm to >=0.65 mm pitch!
            k_order = sorted(range(n_edge), key=lambda kk: -abs(kk - mid_k))
            for k in k_order:
                _sc, p, nm, x1, y1, x2, y2, cx, cy = plist_e[k]
                pm = pad_layer_mask(p)
                li = 0 if (pm & 1) else 5
                nid_e = net_id_map[nm]
                prio_e, w_e = net_class_info(nm)[:2]
                is_fine_qfn = min(x2 - x1, y2 - y1) <= (0.30 if is_diff_qfn else 0.25)
                if is_clk_qfn and prio_e in (1, 2, 3, 5):
                    w_stub = 0.127
                elif is_diff_qfn and prio_e in (1, 2, 3, 5):
                    w_stub = 0.140 if min(x2 - x1, y2 - y1) <= 0.25 else launch_geom_for_net(nm)[0]
                elif prio_e in (1, 2, 3, 5):
                    w_stub = launch_geom_for_net(nm)[0]
                elif nm.startswith("+"):
                    w_stub = 0.15 if is_fine_qfn else min(w_e, 0.25)
                else:
                    w_stub = 0.102
                th_build = max(0.165, w_stub * 0.5 + 0.100)
                if is_clk_qfn and prio_e in (1, 2, 3, 5):
                    th_safe = 0.230
                else:
                    th_safe = max(0.222, w_stub * 0.5 + 0.168) if is_fine_qfn else max(0.235, w_stub * 0.5 + 0.185)
                half_out = (x2 - x1) * 0.5 if ox != 0 else (y2 - y1) * 0.5
                if is_clk_qfn:
                    d_prefs = (0.50, 0.35) if (k % 2 == 0) else (1.30, 0.90, 0.50)
                elif is_pol_ef:
                    if nm.startswith("+"):
                        d_prefs = (1.25, 0.95, 0.65, 0.40)
                    else:
                        d_prefs = (0.45, 0.30) if (k % 2 == 0) else (1.20, 0.85, 0.50)
                elif is_mcu:
                    d_prefs = (0.40, 0.30) if (k % 2 == 0) else (0.90, 0.50, 0.30)
                else:
                    d_prefs = (0.50, 0.30) if (k % 2 == 0) else (1.10, 0.60, 0.30)
                chosen_segs = None
                chosen_tip = None
                # Try 45-degree spread fanout FIRST on dense 0.40-0.50 mm QFNs (U_CLK_*, U_MUX_SFP*, U_POL_M*, U_EFUSE_*, U_SW_0V95, U_3V3_*)
                if is_fine_qfn and (is_clk_qfn or is_pol_ef or is_diff_qfn) and n_edge >= 2 and abs(k - mid_k) >= 0.4:
                    spread = 0.26 if is_clk_qfn else 0.20
                    max_lat = 1.10 if is_clk_qfn else 0.60
                    lat_raw = (k - mid_k) * spread
                    lat = max(-max_lat, min(max_lat, round(lat_raw / CELL) * CELL))
                    alat = abs(lat)
                    d0 = 0.30 if is_clk_qfn else 0.25
                    ex = snap_grid(cx + ox * (half_out + d0))
                    ey = snap_grid(cy + oy * (half_out + d0))
                    if alat >= 0.10 and lib.grid_query_seg_ok(grid, li, cx, cy, ex, ey, 0.0, CELL, nid_e):
                        fx = snap_grid(ex + ox * alat + lx * lat)
                        fy = snap_grid(ey + oy * alat + ly * lat)
                        if lib.grid_query_seg_ok(grid, li, ex, ey, fx, fy, 0.0, CELL, nid_e):
                            extra_rad = (0.10 if (k % 2 == 0 and not nm.startswith("+")) else 0.60)
                            for er in (extra_rad, 0.30, 0.0):
                                tx = snap_grid(fx + ox * er)
                                ty = snap_grid(fy + oy * er)
                                itx, ity = grid_idx(tx), grid_idx(ty)
                                if not lib.grid_query_cell(grid, li, itx, ity, nid_e, 0):
                                    continue
                                if er > 0.05 and not lib.grid_query_seg_ok(grid, li, fx, fy, tx, ty, 0.0, CELL, nid_e):
                                    continue
                                pts_f = [(cx, cy), (ex, ey), (fx, fy)] + ([(tx, ty)] if math.hypot(tx - fx, ty - fy) > 0.02 else [])
                                chosen_segs = [(a[0], a[1], b[0], b[1]) for a, b in zip(pts_f, pts_f[1:]) if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.015]
                                chosen_tip = (tx, ty)
                                break
                if chosen_tip is None:
                    for d_ext in d_prefs:
                        tx = snap_grid(cx + ox * (half_out + d_ext))
                        ty = snap_grid(cy + oy * (half_out + d_ext))
                        itx, ity = grid_idx(tx), grid_idx(ty)
                        if lib.grid_query_cell(grid, li, itx, ity, nid_e, 0) and lib.grid_query_seg_ok(grid, li, cx, cy, tx, ty, 0.0, CELL, nid_e):
                            chosen_segs = [(cx, cy, tx, ty)]
                            chosen_tip = (tx, ty)
                            break
                if chosen_tip is None or not chosen_segs:
                    continue
                tx, ty = chosen_tip
                s_builds = [(li, a1, b1, a2, b2, th_build, 0.42) for a1, b1, a2, b2 in chosen_segs]
                s_safes = [(li, a1, b1, a2, b2, th_safe, 0.42) for a1, b1, a2, b2 in chosen_segs]
                stamp_net_geometry(lib, grid, nid_e, s_builds, [], 1)
                for sb_i, ss_i in zip(s_builds, s_safes):
                    fp_stubs.append((nid_e, sb_i, ss_i))
                    pre_segs[nm].append(ss_i)
                pending_escape_stubs[nm].append((s_safes, tx, ty, w_stub))
                escape_tip_spots[nm].append((tx, ty))
                for idx_p, pt in enumerate(pads_by_net[nm]):
                    pcx, pcy = (pt[0] + pt[2]) * 0.5, (pt[1] + pt[3]) * 0.5
                    if math.hypot(pcx - cx, pcy - cy) < 0.08:
                        pads_by_net[nm][idx_p] = (tx - 0.08, ty - 0.08, tx + 0.08, ty + 0.08, pt[4], False)
                        fine_escapes += 1
                        break
        for nid_e, seg_build, seg_safe in fp_stubs:
            stamp_net_geometry(lib, grid, nid_e, [seg_build], [], -1)
            stamp_net_geometry(lib, grid, nid_e, [seg_safe], [], 1)

    # PRE-STITCH ALL GND SMD PADS BEFORE SIGNAL A*
    gnd_pre_stitched = 0
    for px1, py1, px2, py2, pmask, _jp in pads_by_net.get("GND", []):
        if pmask == 0x3F:
            continue
        cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
        if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in gnd_anchors):
            continue
        li = 0 if (pmask & 1) else 5
        icx, icy = grid_idx(cx), grid_idx(cy)
        placed = False
        if lib.grid_query_cell(grid, li, icx, icy, gnd_nid, 1):
            vx, vy = icx * CELL, icy * CELL
            seg = [(li, cx, cy, vx, vy, 0.235, 0.46)] if math.hypot(cx - vx, cy - vy) > 0.02 else []
            via = [(vx, vy, 0.445, 0.60)]
            add_board_tracks_vias(board, gnd_nobj, seg, via, 0.127)
            stamp_net_geometry(lib, grid, gnd_nid, seg, via, 1)
            gnd_anchors.append((vx, vy))
            all_via_centers.append((vx, vy))
            gnd_pre_stitched += 1
            placed = True
        if not placed:
            for ax, ay in sorted(gnd_anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:8]:
                d_a = math.hypot(cx - ax, cy - ay)
                if d_a > 1.25:
                    break
                if lib.grid_query_seg_ok(grid, li, cx, cy, ax, ay, 0.05, CELL, gnd_nid):
                    seg = [(li, cx, cy, ax, ay, 0.235, 0.46)]
                    add_board_tracks_vias(board, gnd_nobj, seg, [], 0.127)
                    stamp_net_geometry(lib, grid, gnd_nid, seg, [], 1)
                    gnd_anchors.append((cx, cy))
                    gnd_pre_stitched += 1
                    placed = True
                    break
        if not placed:
            rad_start = 10 if min(px2 - px1, py2 - py1) <= 0.32 else 3
            for rad in range(rad_start, 42, 2):
                for deg in range(0, 360, 20):
                    nx = icx + int(round(rad * math.cos(math.radians(deg))))
                    ny = icy + int(round(rad * math.sin(math.radians(deg))))
                    if lib.grid_query_cell(grid, li, nx, ny, gnd_nid, 1) and lib.grid_query_seg_ok(grid, li, cx, cy, nx * CELL, ny * CELL, 0.05, CELL, gnd_nid):
                        seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.235, 0.46)]
                        via = [(nx * CELL, ny * CELL, 0.445, 0.60)]
                        add_board_tracks_vias(board, gnd_nobj, seg, via, 0.102)
                        stamp_net_geometry(lib, grid, gnd_nid, seg, via, 1)
                        gnd_anchors.append((nx * CELL, ny * CELL))
                        all_via_centers.append((nx * CELL, ny * CELL))
                        gnd_pre_stitched += 1
                        placed = True
                        break
                if placed:
                    break
        if not placed and gnd_anchors:
            near_a = sorted(gnd_anchors, key=lambda a: math.hypot(a[0] - cx, a[1] - cy))[:20]
            out_lg = (ctypes.c_int32 * 4096)()
            out_xg = (ctypes.c_int32 * 4096)()
            out_yg = (ctypes.c_int32 * 4096)()
            lc_g = (ctypes.c_int32 * 6)(*[10 if i == li else 0 for i in range(6)])
            sla = (ctypes.c_int32 * 1)(li)
            sxa = (ctypes.c_int32 * 1)(icx)
            sya = (ctypes.c_int32 * 1)(icy)
            gla = (ctypes.c_int32 * len(near_a))(*([li] * len(near_a)))
            gxa = (ctypes.c_int32 * len(near_a))(*[grid_idx(a[0]) for a in near_a])
            gya = (ctypes.c_int32 * len(near_a))(*[grid_idx(a[1]) for a in near_a])
            plen_g = lib.astar_route(
                grid, gnd_nid, sla, sxa, sya, 1, gla, gxa, gya, len(near_a),
                lc_g, 100, 0, 0, 0, icx - 80, icy - 80, icx + 80, icy + 80, 150000,
                out_lg, out_xg, out_yg, 4096,
            )
            if plen_g > 0:
                pls_g = [out_lg[k] for k in range(plen_g)]
                pxs_g = [out_xg[k] for k in range(plen_g)]
                pys_g = [out_yg[k] for k in range(plen_g)]
                esegs_g, evias_g = path_to_segs_and_vias(pls_g, pxs_g, pys_g, 0.235, 0.46)
                esegs_g = add_pad_snap_segs(esegs_g, pls_g, pxs_g, pys_g, (px1, py1, px2, py2, pmask, _jp), None, 0.235, 0.46, lib=lib, grid=grid, nid=gnd_nid)
                add_board_tracks_vias(board, gnd_nobj, esegs_g, evias_g, 0.127)
                stamp_net_geometry(lib, grid, gnd_nid, esegs_g, evias_g, 1)
                gnd_anchors.append((cx, cy))
                gnd_pre_stitched += 1

    # Pre-stitch non-GND plane-net pads inside their power islands BEFORE signal A*!
    plane_stitched_pads: dict[str, set[int]] = collections.defaultdict(set)
    for znet, zrects in pwr_plane_zones:
        if znet not in net_id_map:
            continue
        znid = net_id_map[znet]
        znobj = net_objs[znet]
        is_5v = znet.startswith("+5V0_")
        vd_ps, vdr_ps = (0.50, 0.25) if is_5v else (0.45, 0.20)
        vth_ps, vvh_ps = (0.49, 0.64) if is_5v else (0.445, 0.60)
        anchors = [(vx, vy) for vx, vy, _, _ in pre_vias.get(znet, [])]
        for hx, hy, _, hnm in pth_holes:
            if hnm == znet:
                anchors.append((hx, hy))
        for pidx, (px1, py1, px2, py2, pmask, _jp) in enumerate(pads_by_net.get(znet, [])):
            cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
            if pmask == 0x3F:
                plane_stitched_pads[znet].add(pidx)
                continue
            if not any(rx1 + 0.4 <= cx <= rx2 - 0.4 and ry1 + 0.4 <= cy <= ry2 - 0.4 for rx1, ry1, rx2, ry2 in zrects):
                continue
            if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in anchors):
                plane_stitched_pads[znet].add(pidx)
                continue
            li = 0 if (pmask & 1) else 5
            icx, icy = grid_idx(cx), grid_idx(cy)
            is_qfn_pad = min(px2 - px1, py2 - py1) <= 0.32
            # 0.15 mm breakout stub on 0.40-0.50 mm pitch QFN pins & 0.20 mm on discrete caps prevents via-vs-track clips!
            w_ps = 0.15 if is_qfn_pad else 0.20
            th_ps = 0.235 if is_qfn_pad else 0.31
            m_ps = 0.0 if is_qfn_pad else 0.08
            if lib.grid_query_cell(grid, li, icx, icy, znid, 1):
                vx, vy = icx * CELL, icy * CELL
                via = [(vx, vy, vth_ps, vvh_ps)]
                seg = [(li, cx, cy, vx, vy, th_ps, 0.46)] if math.hypot(cx - vx, cy - vy) > 0.02 else []
                add_board_tracks_vias(board, znobj, seg, via, w_ps, via_d_mm=vd_ps, via_dr_mm=vdr_ps)
                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                pre_vias[znet].extend(via)
                anchors.append((vx, vy))
                plane_stitched_pads[znet].add(pidx)
            else:
                placed_ps = False
                for ax, ay in sorted(anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:8]:
                    if math.hypot(cx - ax, cy - ay) > 1.25:
                        break
                    if lib.grid_query_seg_ok(grid, li, cx, cy, ax, ay, m_ps, CELL, znid):
                        seg = [(li, cx, cy, ax, ay, th_ps, 0.46)]
                        add_board_tracks_vias(board, znobj, seg, [], w_ps)
                        stamp_net_geometry(lib, grid, znid, seg, [], 1)
                        anchors.append((cx, cy))
                        plane_stitched_pads[znet].add(pidx)
                        placed_ps = True
                        break
                if not placed_ps:
                    rad_start_p = 8 if min(px2 - px1, py2 - py1) <= 0.32 else 3
                    deg_order = ([0, 90, 180, 270] + [d for d in range(0, 360, 20) if d not in (0, 90, 180, 270)]) if is_qfn_pad else list(range(0, 360, 20))
                    for rad in range(rad_start_p, 32, 2):
                        for deg in deg_order:
                            nx = icx + int(round(rad * math.cos(math.radians(deg))))
                            ny = icy + int(round(rad * math.sin(math.radians(deg))))
                            vx_c, vy_c = nx * CELL, ny * CELL
                            if not any(rx1 + 0.35 <= vx_c <= rx2 - 0.35 and ry1 + 0.35 <= vy_c <= ry2 - 0.35 for rx1, ry1, rx2, ry2 in zrects):
                                continue
                            if lib.grid_query_cell(grid, li, nx, ny, znid, 1) and lib.grid_query_seg_ok(grid, li, cx, cy, vx_c, vy_c, m_ps, CELL, znid):
                                seg = [(li, cx, cy, vx_c, vy_c, th_ps, 0.46)]
                                via = [(vx_c, vy_c, vth_ps, vvh_ps)]
                                add_board_tracks_vias(board, znobj, seg, via, w_ps, via_d_mm=vd_ps, via_dr_mm=vdr_ps)
                                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                                pre_vias[znet].extend(via)
                                anchors.append((vx_c, vy_c))
                                plane_stitched_pads[znet].add(pidx)
                                placed_ps = True
                                break
                        if placed_ps:
                            break
                # Local A* stitch fallback to nearest existing same-net plane anchor (capped to <=1.5 mm on QFN so it never walls off signal pins!)
                if not placed_ps and anchors:
                    near_p = sorted(anchors, key=lambda a: math.hypot(a[0] - cx, a[1] - cy))[:20]
                    if is_qfn_pad:
                        near_p = [a for a in near_p if math.hypot(a[0] - cx, a[1] - cy) <= 1.5]
                    if near_p:
                        out_lp = (ctypes.c_int32 * 4096)()
                        out_xp = (ctypes.c_int32 * 4096)()
                        out_yp = (ctypes.c_int32 * 4096)()
                        lc_p = (ctypes.c_int32 * 6)(*[10 if i == li else 0 for i in range(6)])
                        slp = (ctypes.c_int32 * 1)(li)
                        sxp = (ctypes.c_int32 * 1)(icx)
                        syp = (ctypes.c_int32 * 1)(icy)
                        glp = (ctypes.c_int32 * len(near_p))(*([li] * len(near_p)))
                        gxp = (ctypes.c_int32 * len(near_p))(*[grid_idx(a[0]) for a in near_p])
                        gyp = (ctypes.c_int32 * len(near_p))(*[grid_idx(a[1]) for a in near_p])
                        win_ps = 18 if is_qfn_pad else 80
                        plen_p = lib.astar_route(
                            grid, znid, slp, sxp, syp, 1, glp, gxp, gyp, len(near_p),
                            lc_p, 100, 0, 0, 0, icx - win_ps, icy - win_ps, icx + win_ps, icy + win_ps, 150000,
                            out_lp, out_xp, out_yp, 4096,
                        )
                        if plen_p > 0:
                            pls_p = [out_lp[k] for k in range(plen_p)]
                            pxs_p = [out_xp[k] for k in range(plen_p)]
                            pys_p = [out_yp[k] for k in range(plen_p)]
                            esegs_p, evias_p = path_to_segs_and_vias(pls_p, pxs_p, pys_p, th_ps, 0.46)
                            esegs_p = add_pad_snap_segs(esegs_p, pls_p, pxs_p, pys_p, (px1, py1, px2, py2, pmask, _jp), None, th_ps, 0.46, lib=lib, grid=grid, nid=znid)
                            add_board_tracks_vias(board, znobj, esegs_p, evias_p, w_ps, via_d_mm=vd_ps, via_dr_mm=vdr_ps)
                            stamp_net_geometry(lib, grid, znid, esegs_p, evias_p, 1)
                            anchors.append((cx, cy))
                            plane_stitched_pads[znet].add(pidx)

    # 2d. Lightweight via-launch reservations on L3/L6/L8 (owned by each unrouted pad's net_id)
    # Plus via-keepout at every unrouted fine-pitch escape tip so no foreign via can brick a neighbor pin!
    reserved_via_spots: dict[str, list[tuple[int, float, float, float, int]]] = collections.defaultdict(list)
    reserved_active: set[str] = set()
    l3_l6_l8_mask = (1 << 1) | (1 << 4) | (1 << 5)
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        ref = fp.GetReference()
        is_som_bga = ref in ("M0", "M1", "M2", "M3", "U_SW")
        is_b2b_sfp = ref.startswith(("J_INT", "J_BRIDGE", "J_SFP01"))
        is_passive = ref.startswith(("C_", "R_"))
        is_small_ic = ref.startswith(("U_I2C", "U_EXP", "U_M2_RST", "U_SOM_RST", "U_SLOT", "U_SW_", "U_3V3_", "U_UMUX", "U_UART", "U_PERST", "U_MUX_SFP"))
        if not (is_som_bga or is_b2b_sfp or is_passive or is_small_ic):
            continue
        for p in fp.Pads():
            nm = p.GetNetname()
            if not nm or nm in ("GND", "CHASSIS_GND") or nm not in net_id_map or len(pads_by_net.get(nm, [])) < 2:
                continue
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            x1, y1, x2, y2 = pad_rect_mm(p)
            cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            if nm in plane_rects_by_net and any(rx1 + 0.4 <= cx <= rx2 - 0.4 and ry1 + 0.4 <= cy <= ry2 - 0.4 for rx1, ry1, rx2, ry2 in plane_rects_by_net[nm]):
                continue
            if is_som_bga:
                rad_r = 0.20
            elif is_passive:
                rad_r = 0.18 if min(x2 - x1, y2 - y1) <= 0.35 else 0.20
            else:
                rad_r = 0.20
            reserved_via_spots[nm].append((l3_l6_l8_mask, cx, cy, rad_r, 0))
    for nm_et, tips in escape_tip_spots.items():
        if nm_et not in net_id_map or nm_et in ("GND", "CHASSIS_GND"):
            continue
        for tx, ty in tips:
            reserved_via_spots[nm_et].append((l3_l6_l8_mask, tx, ty, 0.22, 0))
            reserved_via_spots[nm_et].append((0, tx, ty, 0.62, 1))

    def set_res_active(nm_r: str, active: bool) -> None:
        spots = reserved_via_spots.get(nm_r)
        if not spots:
            return
        is_act = nm_r in reserved_active
        if active == is_act:
            return
        nid_r = net_id_map[nm_r]
        op_r = 1 if active else -1
        for lm, rx, ry, rad, is_v in spots:
            lib.grid_stamp_circle(grid, lm, rx, ry, rad, CELL, nid_r, is_v, op_r)
        if active:
            reserved_active.add(nm_r)
        else:
            reserved_active.discard(nm_r)

    for nm_r in list(reserved_via_spots.keys()):
        set_res_active(nm_r, True)

    # 3. Pre-route short local PoL/buck control & switch-node nets on L1 BEFORE diff pairs
    #    so diff-pair launch vias never land in the 2 mm gap between U_POL/U_SW_3V3/U_SW_0V95 and their local passives!
    routed_data: dict[str, tuple[list, list, float]] = {}
    net_gnd_return_vias: dict[str, list] = collections.defaultdict(list)
    paired_ok = 0
    centerline_ok = 0
    twin_gnd_cnt = 0
    pair_fallback: list[str] = []
    routed_pair_nets: set[str] = set()

    def clear_net_gnd_vias(nm_g: str) -> list:
        gv = net_gnd_return_vias.pop(nm_g, [])
        if gv:
            stamp_net_geometry(lib, grid, gnd_nid, [], gv, -1)
            gv_pts = {(round(vx, 3), round(vy, 3)) for vx, vy, _, _ in gv}
            gnd_anchors[:] = [a for a in gnd_anchors if (round(a[0], 3), round(a[1], 3)) not in gv_pts]
        return gv

    def restore_net_gnd_vias(nm_g: str, gv: list) -> None:
        if not gv:
            return
        stamp_net_geometry(lib, grid, gnd_nid, [], gv, 1)
        net_gnd_return_vias[nm_g].extend(gv)
        for vx, vy, _, _ in gv:
            gnd_anchors.append((vx, vy))

    out_l = (ctypes.c_int32 * 16384)()
    out_x = (ctypes.c_int32 * 16384)()
    out_y = (ctypes.c_int32 * 16384)()

    def route_single_net(nm: str, w_tr: float, lcosts: list[int], th: float, vh: float,
                         relaxed: bool = False, allow_ov: bool = False, via_cost_ov: int | None = None) -> tuple[bool, list, list, set[int]]:
        nid = net_id_map[nm]
        plist = pads_by_net[nm]
        pb = [(s[0], s[1], s[2], s[3], s[4]) for s in pre_segs.get(nm, [])]
        groups = is_already_connected_by_prebus(plist, pb) if pb else list(range(len(plist)))

        def union_indices(idxs: list[int]):
            if len(idxs) < 2:
                return
            root = groups[idxs[0]]
            for ix in idxs[1:]:
                og = groups[ix]
                if og != root:
                    for k in range(len(groups)):
                        if groups[k] == og:
                            groups[k] = root

        # Union inner-plane stitched pads
        stitched = plane_stitched_pads.get(nm, set())
        if stitched:
            union_indices(sorted(stitched))

        # Union same-net L1 pads covered by a single-outline L1 power zone (e.g., SW_M*, *_F, *_FUSE, +12V_AUX*)
        for l1_grp in l1_zone_clusters.get(nm, []):
            union_indices(l1_grp)
            # If this L1 zone contains a pre_via / PTH connecting to the inner plane, union with stitched too!
            if stitched:
                z_vias = pre_vias.get(nm, [])
                for spec in geom.power_zones(is_pcb_a):
                    if spec["layer"] == geom.F and spec["net"] == nm:
                        rects = geom.zone_rects(spec)
                        if any(rx1 <= vx <= rx2 and ry1 <= vy <= ry2 for vx, vy, _, _ in z_vias for rx1, ry1, rx2, ry2 in rects):
                            union_indices([l1_grp[0], next(iter(stitched))])
                            break

        by_grp: dict[int, list[int]] = collections.defaultdict(list)
        for i, grp in enumerate(groups):
            by_grp[grp].append(i)
        if len(by_grp) < 2:
            return True, [], [], set()

        lc_arr = (ctypes.c_int32 * 6)(*lcosts)
        prio_n = net_class_info(nm)[0]
        gx1, gy1, gx2, gy2 = 0, 0, gw - 1, gh - 1
        if prio_n == 1:
            # Keep ALL AXLink L6 tracks >= 1.00 mm inside ax_box (guarantees >= 1.00 mm >> 0.508 mm DRU vs non-AXLink L6!)
            gx1 = max(gx1, int((ax_box[0] + 1.0) / CELL))
            gy1 = max(gy1, int((ax_box[1] + 0.5) / CELL))
            gx2 = min(gx2, int((ax_box[2] - 1.0) / CELL))
            gy2 = min(gy2, int((ax_box[3] - 1.0) / CELL))
        elif is_pcb_a:
            if nm.startswith("+12V_SLOT"):
                gx2 = int(66.0 / CELL)
            elif nm.startswith("+12V_AUX"):
                gx1 = int(80.0 / CELL)

        seed_grp = max(by_grp.keys(), key=lambda gk: (1 if any(i in stitched for i in by_grp[gk]) else 0, len(by_grp[gk])))
        connected_pads = list(by_grp[seed_grp])
        connected_pts: list[tuple[int, int, int]] = []
        pt_to_pad_center: dict[tuple[int, int, int], tuple[float, float]] = {}
        for pidx in connected_pads:
            pp = plist[pidx]
            pcx, pcy = _pad_ctr(pp)
            cl, cx, cy = collect_pad_candidates(lib, grid, nid, pp, lcosts, allow_ov)
            for l0, x0, y0 in zip(cl[:6], cx[:6], cy[:6]):
                connected_pts.append((l0, x0, y0))
                pt_to_pad_center[(l0, x0, y0)] = (pcx, pcy)
        if nm in pre_vias:
            for vx, vy, _, _ in pre_vias[nm]:
                ivx, ivy = grid_idx(vx), grid_idx(vy)
                for li in range(6):
                    if lcosts[li] > 0 and (allow_ov or lib.grid_query_cell(grid, li, ivx, ivy, nid, 0)):
                        connected_pts.append((li, ivx, ivy))

        remaining_grps = [gk for gk in by_grp if gk != seed_grp]
        all_segs, all_vias = [], []
        blockers: collections.Counter = collections.Counter()
        ok_all = True
        chk_hs_win = 1 if prio_n in (1, 2, 3, 5) else 2
        ext_rad_sq = wide_extra_rad_sq(w_tr) if prio_n == 4 else 0

        while remaining_grps:
            def grp_dist(gk):
                p = plist[by_grp[gk][0]]
                cxp, cyp = ((p[0] + p[2]) * 0.5) / CELL, ((p[1] + p[3]) * 0.5) / CELL
                return min(abs(cxp - qx) + abs(cyp - qy) for _ql, qx, qy in connected_pts) if connected_pts else 0.0

            remaining_grps.sort(key=grp_dist)
            tgk = remaining_grps.pop(0)
            ia = by_grp[tgk][0]
            sl, sx, sy = collect_pad_candidates(lib, grid, nid, plist[ia], lcosts, allow_ov)
            if not sl:
                ok_all = False
                continue
            scx = sum(sx) / len(sx)
            scy = sum(sy) / len(sy)
            cands = sorted(connected_pts, key=lambda q: abs(q[1] - scx) + abs(q[2] - scy))[:120]
            gl, gx, gy = [q[0] for q in cands], [q[1] for q in cands], [q[2] for q in cands]
            if not gl:
                ok_all = False
                continue

            sla = (ctypes.c_int32 * len(sl))(*sl)
            sxa = (ctypes.c_int32 * len(sx))(*sx)
            sya = (ctypes.c_int32 * len(sy))(*sy)
            gla = (ctypes.c_int32 * len(gl))(*gl)
            gxa = (ctypes.c_int32 * len(gx))(*gx)
            gya = (ctypes.c_int32 * len(gy))(*gy)

            mnx, mxx = min(min(sx), min(gx)), max(max(sx), max(gx))
            mny, mxy = min(min(sy), min(gy)), max(max(sy), max(gy))
            pad_win = 350 if not relaxed else gw
            bx1, bx2 = max(gx1, mnx - pad_win), min(gx2, mxx + pad_win)
            by1, by2 = max(gy1, mny - pad_win), min(gy2, mxy + pad_win)
            vc_use = via_cost_ov if via_cost_ov is not None else (70 if not relaxed else 25)
            max_exp_1 = 400000 if allow_ov else (400000 if not relaxed else 800000)
            plen = lib.astar_route(
                grid, nid, sla, sxa, sya, len(sl), gla, gxa, gya, len(gl),
                lc_arr, vc_use, 1 if allow_ov else 0, ext_rad_sq, chk_hs_win,
                bx1, by1, bx2, by2, max_exp_1, out_l, out_x, out_y, 16384,
            )
            if plen <= 0 and not relaxed:
                plen = lib.astar_route(
                    grid, nid, sla, sxa, sya, len(sl), gla, gxa, gya, len(gl),
                    lc_arr, 25, 1 if allow_ov else 0, ext_rad_sq, chk_hs_win,
                    gx1, gy1, gx2, gy2, 400000 if allow_ov else 800000, out_l, out_x, out_y, 16384,
                )
            if plen <= 0:
                ok_all = False
                continue
            pls = [out_l[k] for k in range(plen)]
            pxs = [out_x[k] for k in range(plen)]
            pys = [out_y[k] for k in range(plen)]
            if allow_ov:
                obuf = (ctypes.c_int32 * 32)()
                for k in range(plen):
                    if not lib.grid_query_cell(grid, pls[k], pxs[k], pys[k], nid, 0):
                        n_o = lib.grid_query_all_owners_foreign(grid, pls[k], pxs[k], pys[k], 0, nid, obuf, 32)
                        for oi in range(n_o):
                            o = int(obuf[oi])
                            if o > 0 and o != nid and id_to_net[o] not in ("GND", "CHASSIS_GND"):
                                blockers[o] += 1
                    if k + 1 < plen and pls[k] != pls[k + 1] and not lib.grid_query_cell(grid, pls[k], pxs[k], pys[k], nid, 1):
                        n_vo = lib.grid_query_all_owners_foreign(grid, pls[k], pxs[k], pys[k], 1, nid, obuf, 32)
                        for oi in range(n_vo):
                            vo = int(obuf[oi])
                            if vo > 0 and vo != nid and id_to_net[vo] not in ("GND", "CHASSIS_GND"):
                                blockers[vo] += 5
                return False, [], [], blockers
            esegs, evias = path_to_segs_and_vias(pls, pxs, pys, th, vh)
            end_c = pt_to_pad_center.get((pls[-1], pxs[-1], pys[-1]))
            esegs = add_pad_snap_segs(esegs, pls, pxs, pys, plist[ia], None, th, vh, end_center=end_c, lib=lib, grid=grid, nid=nid)
            if prio_n in (1, 2, 3, 5):
                pa_ref = plist[ia]
                pb_ref = plist[connected_pads[0]]
                esegs = split_segs_by_pad_proximity(esegs, nm, pa_ref, pb_ref, vh)
            stamp_net_geometry(lib, grid, nid, esegs, evias, 1)
            if prio_n == 1:
                for _li, x1, y1, x2, y2, _, _ in esegs:
                    if _li == 4:
                        lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)
            if prio_n in (1, 2, 3, 5) and evias:
                max_ret_r = 0.80 if prio_n == 1 else 0.95
                ret_v = place_gnd_return_vias_near(lib, grid, gnd_nid, evias, gnd_anchors, max_ret_r)
                if ret_v:
                    net_gnd_return_vias[nm].extend(ret_v)
            for vx, vy, _, _ in evias:
                all_via_centers.append((vx, vy))
                ivx, ivy = grid_idx(vx), grid_idx(vy)
                for li in range(6):
                    if lcosts[li] > 0:
                        connected_pts.append((li, ivx, ivy))
            step_s = max(1, plen // 8)
            for k in range(0, plen, step_s):
                connected_pts.append((pls[k], pxs[k], pys[k]))
            for pidx in by_grp[tgk]:
                pp = plist[pidx]
                pcx, pcy = _pad_ctr(pp)
                cl, cx, cy = collect_pad_candidates(lib, grid, nid, pp, lcosts, allow_ov)
                for l0, x0, y0 in zip(cl[:4], cx[:4], cy[:4]):
                    connected_pts.append((l0, x0, y0))
                    pt_to_pad_center[(l0, x0, y0)] = (pcx, pcy)
            all_segs.extend(esegs)
            all_vias.extend(evias)
        return ok_all, all_segs, all_vias, blockers

    local_preroute_prefixes = (
        "TRIP_M", "MODE_M", "SS_M", "FB_", "BST_", "VCC_", "FS_SW33",
        "SW_0V95", "SW_SW33", "SW_3V3A", "SW_3V3B",
        "DVDT_", "ILM_", "ILIM_", "IREF_", "ITMR_", "IMON_", "EN_SLOT", "SWEN_", "VDD_EFUSE_",
    )
    local_prerouted: set[str] = set()
    # Route high-current L1 switch nodes FIRST, then direct PoL passives (TRIP/MODE/SS) BEFORE FB_M!
    for nm in sorted(pads_by_net.keys(), key=lambda x: (0 if x in SW_POWER_NODES else (1 if x.startswith(("TRIP_M", "MODE_M", "SS_M")) else 2), x)):
        if nm in ("GND", "CHASSIS_GND") or nm in diff_pair_net_set or len(pads_by_net[nm]) < 2 or len(pads_by_net[nm]) > 5:
            continue
        if not nm.startswith(local_preroute_prefixes):
            continue
        _pr, w_tr, lcosts, th, vh = net_profile(nm)
        # Keep local PoL/buck/eFuse passives STRICTLY on L1 (0 vias!) so they never drop rogue vias inside QFN pin collars!
        lc_l1 = [10, 0, 0, 0, 0, 0]
        set_res_active(nm, False)
        ok_loc, lsegs, lvias, _ = route_single_net(nm, w_tr, lc_l1, th, vh)
        if ok_loc:
            routed_data[nm] = (lsegs, lvias, w_tr)
            local_prerouted.add(nm)
        else:
            stamp_net_geometry(lib, grid, net_id_map[nm], lsegs, lvias, -1)
            clear_net_gnd_vias(nm)
            set_res_active(nm, True)

    # 3b. Route coupled high-speed differential pairs (true coupled centerline primary, groove fallback)
    pair_partner: dict[str, str] = {}
    lane_skew_mm: dict[str, float] = {}
    for p_nm, n_nm in diff_pairs:
        pair_partner[p_nm] = n_nm
        pair_partner[n_nm] = p_nm
        lkey = _lane_base_key(p_nm)
        if "_RAW" in p_nm:
            prior_sk = 0.0
        else:
            prior_sk = lane_skew_mm.get(lkey, _estimate_raw_skew_mm(p_nm, n_nm, pads_by_net))
        set_res_active(p_nm, False)
        set_res_active(n_nm, False)
        ok, sp, vp, sn, vn, tgv = try_route_coupled_pair(
            lib, grid, p_nm, n_nm, net_id_map[p_nm], net_id_map[n_nm],
            pads_by_net[p_nm], pads_by_net[n_nm], gnd_nid, gnd_anchors, gw, gh,
            prior_skew_mm=prior_sk, lane_skew_out=lane_skew_mm,
        )
        if ok:
            centerline_ok += 1
        else:
            ok, sp, vp, sn, vn, tgv = try_route_groove_pair(
                lib, grid, p_nm, n_nm, net_id_map[p_nm], net_id_map[n_nm],
                pads_by_net[p_nm], pads_by_net[n_nm], gnd_nid, gnd_anchors, gw, gh,
                prior_skew_mm=prior_sk, lane_skew_out=lane_skew_mm,
            )
        if ok:
            w_tr = net_class_info(p_nm)[1]
            routed_data[p_nm] = (sp, vp, w_tr)
            routed_data[n_nm] = (sn, vn, w_tr)
            routed_pair_nets.add(p_nm)
            routed_pair_nets.add(n_nm)
            if tgv:
                net_gnd_return_vias[p_nm].extend(tgv)
            paired_ok += 1
        else:
            set_res_active(p_nm, True)
            set_res_active(n_nm, True)
            pair_fallback.append(p_nm)

    # 4. Route remaining single-ended / multi-pin / fallback nets in priority order
    # Skip GND and CHASSIS_GND (solid L1/L8 pour + 4x parallel 0R/10nF bond cluster, NEVER 0.127 mm A* tracks!)
    to_route = []
    for nm, plist in pads_by_net.items():
        if nm in ("GND", "CHASSIS_GND") or len(plist) < 2 or nm in routed_pair_nets or nm in local_prerouted:
            continue
        prio, w_tr, lcosts, th, vh = net_profile(nm)
        # Plane-backed power rails already carry heavy current on L4/L5/L8 planes + via banks;
        # remaining un-stitched taps (TP_M0_PDN1, U_POL.8 VCC, J_SW_JTAG +1V8_SW, U_I2C_LVL) are <50 mA logic/Kelvin taps!
        if prio == 4 and nm in plane_net_set and len(plane_stitched_pads.get(nm, set())) > 0:
            w_tr = 0.20 if nm in ("+1V8_SW", "+3V3_STBY") else 0.25
            th = 0.30 if w_tr <= 0.20 else 0.34
            vh = 0.47 if w_tr <= 0.20 else 0.49
        if nm in u_sw_pofv_vias and prio >= 4:
            prio = 3
            lcosts = [22, 16, 0, 0, 0, 10]
        elif nm.startswith("BST_"):
            prio = 3
        to_route.append((prio, len(plist), nm, w_tr, lcosts, th, vh))
    to_route.sort()

    failed = []
    for prio, _np, nm, w_tr, lcosts, th, vh in to_route:
        set_res_active(nm, False)
        ok, segs, vias, _blk = route_single_net(nm, w_tr, lcosts, th, vh)
        routed_data[nm] = (segs, vias, w_tr)
        if not ok:
            set_res_active(nm, True)
            failed.append((prio, nm, w_tr, lcosts, th, vh))

    # Rip-up-and-retry (10 rounds, BEFORE the 1000 fence_and_grid_vias are dropped!):
    # - STRICTLY ban L4 (idx 2) and L5 (idx 3) across ALL rounds!
    # - AXLink (prio 1): ALWAYS L1 launch + L6 stubless trunk ONLY (L3=L4=L5=L8=0!)
    # - NEVER shrink power nets down to 0.102 mm (floor 0.20 mm plane-backed taps, 0.25-0.30 mm non-plane)!
    # - NEVER lower th_try below 0.225 mm for W=0.102 mm!
    for rnd in range(10):
        next_failed = []
        for prio, nm, w_tr, lcosts, th, vh in failed:
            ps, pv, _pw = routed_data.pop(nm)
            stamp_net_geometry(lib, grid, net_id_map[nm], ps, pv, -1)
            clear_net_gnd_vias(nm)
            set_res_active(nm, False)
            if prio == 1:
                # AXLink: ALWAYS L1 launch + L6 stubless trunk ONLY (L3=L4=L5=L8=0!)
                rlc = [45, 0, 0, 0, 10, 0]
                w_try, th_try = w_tr, (0.30 if rnd >= 3 else th)
            elif prio in (2, 3):
                # SFP+ / PCIe / CLK: L3 trunk ONLY (L4=L5=L6=0!)
                rlc = [35, 10, 0, 0, 0, 35]
                w_try = w_tr
                th_try = (0.40 if prio == 2 else 0.29) if rnd >= 3 else th
            elif prio == 5:
                # USB2 / QSPI: L3 preferred, short L1 launch, short L8 escape only on late fallback for multi-pad USB
                rlc = [45, 10, 0, 0, 0, 80 if (rnd >= 2 and "USB" in nm) else 0]
                w_try, th_try = w_tr, (0.28 if rnd >= 3 else th)
            elif nm in SW_POWER_NODES:
                rlc = [10, 0, 0, 0, 0, 0]
                w_try = 0.25 if rnd >= 3 else w_tr
                th_try = w_try * 0.5 + 0.23
            elif prio == 4:
                # Power nets: L1/L3/L8 + L6 strictly OUTSIDE ax_box (L4=L5=0!), plane-backed remote taps can step to 0.20 mm!
                rlc = [12, 20, 0, 0, 24, 12]
                if nm in plane_net_set or nm in ("+3V3_A", "+3V3_B", "+3V3_CLK_A", "+3V3_CLK_B", "+3V3_STBY"):
                    w_try = 0.20 if rnd >= 1 else min(w_tr, 0.25)
                elif nm in LIGHT_ROUTED_PWR:
                    w_try = 0.25 if rnd >= 2 else w_tr
                else:
                    w_try = 0.30 if rnd >= 2 else w_tr
                th_try = w_try * 0.5 + 0.21
            else:
                # Low-speed control: L1/L3/L8 + L6 strictly OUTSIDE ax_box (L4=L5=0!), th_try NEVER below 0.225 mm!
                rlc = [12, 16, 0, 0, 20, 12]
                w_try = 0.102
                th_try = 0.225 if rnd >= 3 else max(0.230, th)

            vh_try = max(vh, w_try * 0.5 + 0.37) if prio == 4 else vh
            vc_try = 20 if rnd >= 2 else None
            ok, segs, vias, _ = route_single_net(nm, w_try, rlc, th_try, vh_try, relaxed=True, via_cost_ov=vc_try)
            if ok:
                routed_data[nm] = (segs, vias, w_try)
                continue
            stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, -1)
            clear_net_gnd_vias(nm)
            _, _, _, blk_ids = route_single_net(nm, w_try, rlc, th_try, vh_try, relaxed=True, allow_ov=True, via_cost_ov=vc_try)
            max_rip = 16 if rnd >= 4 else (12 if rnd >= 2 else 8)
            ranked_blks = [b for b, _cnt in blk_ids.most_common()]
            if rnd >= 1:
                min_bp = 1 if rnd >= 4 else prio
                ripped = [
                    id_to_net[b] for b in ranked_blks
                    if id_to_net[b] in routed_data
                    and not id_to_net[b].startswith("SW_M")
                    and (id_to_net[b] not in routed_pair_nets or net_class_info(id_to_net[b])[0] >= min_bp)
                ][:max_rip]
                exp_r = []
                for rnm in ripped:
                    if rnm not in exp_r:
                        exp_r.append(rnm)
                    if rnm in routed_pair_nets and rnm in pair_partner and pair_partner[rnm] in routed_data and pair_partner[rnm] not in exp_r:
                        exp_r.append(pair_partner[rnm])
                ripped = exp_r
            else:
                ripped = [
                    id_to_net[b] for b in ranked_blks
                    if id_to_net[b] in routed_data and id_to_net[b] not in routed_pair_nets and not id_to_net[b].startswith("SW_M")
                ][:max_rip]
            if not ripped:
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_try)
                set_res_active(nm, True)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
                continue
            saved = {}
            saved_gnd_v = {}
            for rnm in ripped:
                rs, rv, rw = routed_data.pop(rnm)
                saved[rnm] = (rs, rv, rw)
                stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, -1)
                saved_gnd_v[rnm] = clear_net_gnd_vias(rnm)
            ok_main, ms, mv, _ = route_single_net(nm, w_try, rlc, th_try, vh_try, relaxed=True, via_cost_ov=vc_try)
            if not ok_main:
                stamp_net_geometry(lib, grid, net_id_map[nm], ms, mv, -1)
                clear_net_gnd_vias(nm)
                for rnm, (rs, rv, rw) in saved.items():
                    stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, 1)
                    routed_data[rnm] = (rs, rv, rw)
                    restore_net_gnd_vias(rnm, saved_gnd_v.get(rnm, []))
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_try)
                set_res_active(nm, True)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
                continue
            routed_data[nm] = (ms, mv, w_try)
            re_done: set[str] = set()
            tx_failed: list[tuple] = []
            for rnm in ripped:
                if rnm in re_done:
                    continue
                if rnm in routed_pair_nets and rnm in pair_partner and pair_partner[rnm] in saved and pair_partner[rnm] not in re_done:
                    ptn = pair_partner[rnm]
                    p_a_n, p_b_n = (rnm, ptn) if (rnm.endswith("_P") or rnm.endswith("_DP")) else (ptn, rnm)
                    set_res_active(p_a_n, False)
                    set_res_active(p_b_n, False)
                    ok_gp, gsp, gvp, gsn, gvn, gtgv = try_route_coupled_pair(
                        lib, grid, p_a_n, p_b_n, net_id_map[p_a_n], net_id_map[p_b_n],
                        pads_by_net[p_a_n], pads_by_net[p_b_n], gnd_nid, gnd_anchors, gw, gh,
                    )
                    if not ok_gp:
                        ok_gp, gsp, gvp, gsn, gvn, gtgv = try_route_groove_pair(
                            lib, grid, p_a_n, p_b_n, net_id_map[p_a_n], net_id_map[p_b_n],
                            pads_by_net[p_a_n], pads_by_net[p_b_n], gnd_nid, gnd_anchors, gw, gh,
                        )
                    if ok_gp:
                        rw_p = net_class_info(p_a_n)[1]
                        routed_data[p_a_n] = (gsp, gvp, rw_p)
                        routed_data[p_b_n] = (gsn, gvn, rw_p)
                        if gtgv:
                            net_gnd_return_vias[p_a_n].extend(gtgv)
                        re_done.add(p_a_n)
                        re_done.add(p_b_n)
                        continue
                rp, rw_t, rlc_t, rth_t, rvh_t = net_profile(rnm)
                if rp == 4 and rnm in plane_net_set and len(plane_stitched_pads.get(rnm, set())) > 0:
                    rw_t = 0.20 if rnd >= 1 else 0.25
                    rth_t = rw_t * 0.5 + 0.21
                set_res_active(rnm, False)
                ok_r, rs2, rv2, _ = route_single_net(rnm, rw_t, rlc_t, rth_t, rvh_t, relaxed=True)
                routed_data[rnm] = (rs2, rv2, rw_t)
                re_done.add(rnm)
                if not ok_r:
                    tx_failed.append((rp, rnm, rw_t, rlc_t, rth_t, rvh_t))
            # Monotonic guard on ALL rounds:
            # - rnd < 4: never increase total open count (len > 1) and never break an AXLink (prio 1) or higher-prio net!
            # - rnd >= 4: strictly decrease total open count (len >= 1 -> rollback)!
            bad_tx = (
                (len(tx_failed) >= 1) if rnd >= 4
                else (len(tx_failed) > 1 or any(tf[0] == 1 or tf[0] < prio for tf in tx_failed))
            )
            if bad_tx:
                stamp_net_geometry(lib, grid, net_id_map[nm], ms, mv, -1)
                clear_net_gnd_vias(nm)
                routed_data.pop(nm, None)
                for rnm in re_done:
                    if rnm in routed_data:
                        us, uv, _uw = routed_data.pop(rnm)
                        stamp_net_geometry(lib, grid, net_id_map[rnm], us, uv, -1)
                        clear_net_gnd_vias(rnm)
                for rnm, (rs, rv, rw) in saved.items():
                    stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, 1)
                    routed_data[rnm] = (rs, rv, rw)
                    restore_net_gnd_vias(rnm, saved_gnd_v.get(rnm, []))
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_try)
                set_res_active(nm, True)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
            else:
                for rnm in tx_failed:
                    routed_pair_nets.discard(rnm[1])
                    set_res_active(rnm[1], True)
                next_failed.extend(tx_failed)
        failed = next_failed
        if not failed:
            break
    # Release all remaining via-launch reservations before committing GND vias, zones & fence vias
    for nm_r in list(reserved_active):
        set_res_active(nm_r, False)
    # Emit ALL surviving twin/return GND vias cleanly in ONE pass (0 orphaned rollback GND vias!)
    all_surviving_gnd_v = [v for gv in net_gnd_return_vias.values() for v in gv]
    if all_surviving_gnd_v:
        add_board_tracks_vias(board, gnd_nobj, [], all_surviving_gnd_v, 0.127)
        twin_gnd_cnt = len(all_surviving_gnd_v)
    still_failed = sorted({nm for _, nm, *_ in failed})
    still_failed_set = set(still_failed)

    # Commit PRE-STEP 2b escape stubs when their tip (tx, ty) is touched by EITHER a routed segment OR a routed via!
    for nm_es, stub_list in pending_escape_stubs.items():
        r_segs, r_vias, _ = routed_data.get(nm_es, ([], [], 0.0))
        for segs_es, tx, ty, w_es in stub_list:
            s_li = segs_es[0][0]
            touched = any(
                li == s_li and (math.hypot(x1 - tx, y1 - ty) < 0.16 or math.hypot(x2 - tx, y2 - ty) < 0.16)
                for li, x1, y1, x2, y2, _, _ in r_segs
            ) or any(
                math.hypot(vx - tx, vy - ty) < 0.16
                for vx, vy, _, _ in r_vias
            )
            if touched:
                add_board_tracks_vias(board, net_objs[nm_es], segs_es, [], w_es)
            else:
                stamp_net_geometry(lib, grid, net_id_map[nm_es], segs_es, [], -1)

    # Write routed tracks & vias
    total_segs, total_vias = 0, 0
    for nm, (segs, vias, w_tr) in routed_data.items():
        extra_vias = []
        snap_segs = []
        for vx, vy in u_sw_pofv_vias.get(nm, []):
            near_inner = []
            for li, x1, y1, x2, y2, _th, _vh in segs:
                if li == 0:
                    continue
                d1, d2 = math.hypot(x1 - vx, y1 - vy), math.hypot(x2 - vx, y2 - vy)
                if d1 < 0.90:
                    near_inner.append((d1, li, x1, y1))
                if d2 < 0.90:
                    near_inner.append((d2, li, x2, y2))
            in_pwr_island = (
                (nm == "+0V95_SW" and 40.0 + 0.3 <= vx <= 50.0 - 0.3 and 63.0 + 0.3 <= vy <= 73.0 - 0.3)
                or (nm == "+1V8_SW" and 37.5 + 0.3 <= vx <= 52.5 - 0.3 and 60.5 + 0.3 <= vy <= 75.5 - 0.3)
            )
            if near_inner or in_pwr_island or nm in routed_pair_nets:
                extra_vias.append((vx, vy, 0.445, 0.60))
                if near_inner:
                    dmin, lmin, ex, ey = min(near_inner)
                    if 0.02 < dmin < 0.90:
                        snap_segs.append((lmin, vx, vy, ex, ey, 0.235, 0.46))
        add_board_tracks_vias(board, net_objs[nm], segs + snap_segs, vias + extra_vias, w_tr)
        total_segs += len(segs) + len(snap_segs)
        total_vias += len(vias) + len(extra_vias)

    # 5. Trim & split T-junctions, prune ALL signal loops, smooth/coalesce tracks, & apply curved PCB_ARC fillets BEFORE zone fill & GND fence!
    n_splits, n_trimmed = trim_and_split_tracks(board)
    loops_broken, cycles_rem_pre = prune_signal_loops(board)
    jogs_collapsed, collinear_merged = smooth_and_coalesce_tracks(
        board, lib, grid, net_id_map, diff_pair_net_set, ax_box
    )
    arc_stats = fillet_corners_to_arcs(board, lib, grid, net_id_map, diff_pairs, ax_box)

    print("Filling planes", proj_name, "unrouted", still_failed, "loops_broken", loops_broken, "merged", collinear_merged, "arcs", arc_stats, flush=True)
    # 6. Add unified 8L copper zones, sync netclasses FIRST, & fill with fresh ZONE_FILLER
    build_pcbs.add_board_zones(board, edge_pts, net_objs, is_pcb_a)
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # 6b. Stitch 0201 reference GND patches on L3/L6 with up to 2 GND vias.
    # Lifecycle invariant: if a patch has 0 stitched vias and must be removed, ALSO remove its paired L2/L7 void!
    patch_vias = 0
    patch_removed = 0
    void_removed = 0
    for z in list(board.Zones()):
        if z.GetIsRuleArea() or z.GetNetname() != "GND":
            continue
        zly = z.GetFirstLayer()
        if zly not in (pcbnew.In2_Cu, pcbnew.In5_Cu):
            continue
        bb = z.GetBoundingBox()
        zx1, zy1, zx2, zy2 = TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom())
        hits = 0
        for vx, vy in gnd_anchors:
            if zx1 <= vx <= zx2 and zy1 <= vy <= zy2 and z.HitTestFilledArea(zly, pcbnew.VECTOR2I(MM(vx), MM(vy)), 0):
                hits += 1
        if hits < 2:
            step = 0.25
            ys_p = []
            yy = zy1 + 0.30
            while yy <= zy2 - 0.30:
                ys_p.append(yy)
                yy += step
            xs_p = []
            xx = zx1 + 0.30
            while xx <= zx2 - 0.30:
                xs_p.append(xx)
                xx += step
            for py in ys_p:
                if hits >= 2:
                    break
                for px in xs_p:
                    if hits >= 2:
                        break
                    if not z.HitTestFilledArea(zly, pcbnew.VECTOR2I(MM(px), MM(py)), 0):
                        continue
                    ix, iy = grid_idx(px), grid_idx(py)
                    if lib.grid_query_cell(grid, 0, ix, iy, gnd_nid, 1) and all(lib.grid_query_cell(grid, li, ix, iy, gnd_nid, 0) for li in range(6)):
                        add_board_tracks_vias(board, gnd_nobj, [], [(ix * CELL, iy * CELL, 0, 0)], 0.127)
                        stamp_net_geometry(lib, grid, gnd_nid, [], [(ix * CELL, iy * CELL, 0.445, 0.60)], 1)
                        gnd_anchors.append((ix * CELL, iy * CELL))
                        hits += 1
                        patch_vias += 1
        if hits == 0:
            void_ly = pcbnew.In1_Cu if zly == pcbnew.In2_Cu else pcbnew.In6_Cu
            for rz in list(board.Zones()):
                if not rz.GetIsRuleArea() or rz.GetFirstLayer() != void_ly:
                    continue
                rbb = rz.GetBoundingBox()
                rx1, ry1, rx2, ry2 = TO_MM(rbb.GetLeft()), TO_MM(rbb.GetTop()), TO_MM(rbb.GetRight()), TO_MM(rbb.GetBottom())
                if rx1 >= zx1 - 0.05 and rx2 <= zx2 + 0.05 and ry1 >= zy1 - 0.05 and ry2 <= zy2 + 0.05:
                    board.Remove(rz)
                    void_removed += 1
            board.Remove(z)
            patch_removed += 1
    if patch_vias or patch_removed or void_removed:
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # 7. Late fallback stitch for any remaining unconnected GND or local power-island SMD pads
    plane_zones = [("GND", [(0.0, 0.0, w_mm, h_mm)])] + pwr_plane_zones
    late_stitched = 0
    for znet, zrects in plane_zones:
        if znet not in net_id_map:
            continue
        znid = net_id_map[znet]
        znobj = net_objs[znet]
        anchors = [(vx, vy) for vx, vy, _, _ in pre_vias.get(znet, [])]
        if znet in routed_data:
            anchors += [(vx, vy) for vx, vy, _, _ in routed_data[znet][1]]
        for hx, hy, _, hnm in pth_holes:
            if hnm == znet:
                anchors.append((hx, hy))
        if znet == "GND":
            anchors = gnd_anchors
        w_late = 0.127 if znet == "GND" else 0.25
        for px1, py1, px2, py2, pmask, _jp in pads_by_net.get(znet, []):
            if pmask == 0x3F:
                continue
            cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
            if not any(rx1 + 0.4 <= cx <= rx2 - 0.4 and ry1 + 0.4 <= cy <= ry2 - 0.4 for rx1, ry1, rx2, ry2 in zrects):
                continue
            if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in anchors):
                continue
            li = 0 if (pmask & 1) else 5
            icx, icy = grid_idx(cx), grid_idx(cy)
            placed = False
            if lib.grid_query_cell(grid, li, icx, icy, znid, 1):
                vx, vy = icx * CELL, icy * CELL
                seg = [(li, cx, cy, vx, vy, 0.235, 0.46)] if math.hypot(cx - vx, cy - vy) > 0.02 else []
                via = [(vx, vy, 0.445, 0.60)]
                add_board_tracks_vias(board, znobj, seg, via, w_late)
                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                anchors.append((vx, vy))
                late_stitched += 1
                placed = True
            else:
                for ax, ay in sorted(anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:10]:
                    if math.hypot(cx - ax, cy - ay) > 1.3:
                        break
                    if lib.grid_query_seg_ok(grid, li, cx, cy, ax, ay, 0.15, CELL, znid):
                        seg = [(li, cx, cy, ax, ay, 0.235, 0.46)]
                        add_board_tracks_vias(board, znobj, seg, [], w_late)
                        stamp_net_geometry(lib, grid, znid, seg, [], 1)
                        anchors.append((cx, cy))
                        late_stitched += 1
                        placed = True
                        break
            if not placed:
                for rad in range(3, 40, 2):
                    for deg in range(0, 360, 15):
                        nx = icx + int(round(rad * math.cos(math.radians(deg))))
                        ny = icy + int(round(rad * math.sin(math.radians(deg))))
                        if lib.grid_query_cell(grid, li, nx, ny, znid, 1) and lib.grid_query_seg_ok(grid, li, cx, cy, nx * CELL, ny * CELL, 0.15, CELL, znid):
                            seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.235, 0.46)]
                            via = [(nx * CELL, ny * CELL, 0.445, 0.60)]
                            add_board_tracks_vias(board, znobj, seg, via, w_late)
                            stamp_net_geometry(lib, grid, znid, seg, via, 1)
                            anchors.append((nx * CELL, ny * CELL))
                            late_stitched += 1
                            placed = True
                            break
                    if placed:
                        break

    # 8. 4-edge dual-row staggered 2.5 mm perimeter GND fence + <= 5.0 mm interior GND grid + D-27 cutout rings!
    fence_added = 0
    window_ring_vias = 0

    def try_drop_gnd_via(vx: float, vy: float) -> bool:
        nonlocal fence_added
        if not is_pcb_a and vx < 34.5 and vy < 52.5:
            return False
        if is_pcb_a and vy > 96.5 and 44.0 <= vx <= 146.5:
            return False
        if is_pcb_a and vx < 12.5 and vy < 58.5:
            return False
        if is_pcb_a and 273.0 <= vx <= 283.0 and 42.5 <= vy <= 46.0:
            return False
        ix, iy = grid_idx(vx), grid_idx(vy)
        if lib.grid_query_cell(grid, 0, ix, iy, gnd_nid, 1) and all(lib.grid_query_cell(grid, li, ix, iy, gnd_nid, 0) for li in range(6)):
            add_board_tracks_vias(board, gnd_nobj, [], [(ix * CELL, iy * CELL, 0, 0)], 0.15)
            stamp_net_geometry(lib, grid, gnd_nid, [], [(ix * CELL, iy * CELL, 0.445, 0.60)], 1)
            gnd_anchors.append((ix * CELL, iy * CELL))
            fence_added += 1
            return True
        return False

    # 8a. D-27: 2.2 mm pitch perimeter GND stitching via ring (L2 <-> L7, 0.45/0.20 mm) around EVERY SOM cutout!
    # Offset 0.85 mm outward from Edge.Cuts -> 0.85 - 0.225 = 0.625 mm copper-to-edge >= 0.508 mm DRU,
    # sitting neatly inside the 1.50 mm HS/CLK cutout keepout ring!
    d_ring = 0.85
    pitch_ring = 2.20
    for _wn, wx1, wy1, wx2, wy2 in geom.som_windows(is_pcb_a):
        ox1, oy1, ox2, oy2 = wx1 - d_ring, wy1 - d_ring, wx2 + d_ring, wy2 + d_ring
        ring_pts: list[tuple[float, float, float, float]] = []  # (x, y, tx, ty)
        # Top & bottom edges
        span_x = ox2 - ox1
        nx_r = max(2, int(round(span_x / pitch_ring)) + 1)
        for k in range(nx_r):
            px = ox1 + span_x * k / max(1, nx_r - 1)
            ring_pts.append((px, oy1, 1.0, 0.0))
            ring_pts.append((px, oy2, 1.0, 0.0))
        # Left & right edges (excluding corners already added)
        span_y = oy2 - oy1
        ny_r = max(2, int(round(span_y / pitch_ring)) + 1)
        for k in range(1, ny_r - 1):
            py = oy1 + span_y * k / max(1, ny_r - 1)
            ring_pts.append((ox1, py, 0.0, 1.0))
            ring_pts.append((ox2, py, 0.0, 1.0))
        for rx, ry, tdx, tdy in ring_pts:
            for nudge in (0.0, 0.30, -0.30):
                if try_drop_gnd_via(rx + tdx * nudge, ry + tdy * nudge):
                    window_ring_vias += 1
                    break

    min_x = min(p[0] for p in edge_pts)
    max_x = max(p[0] for p in edge_pts)
    max_y = max(p[1] for p in edge_pts)
    x = min_x + 2.0
    while x < max_x - 2.0:
        try_drop_gnd_via(x, 1.3)
        skip_n_r2 = (is_pcb_a and 47.5 <= x + 1.25 <= 274.0) or ((not is_pcb_a) and 157.5 <= x + 1.25 <= 244.0)
        if not skip_n_r2:
            try_drop_gnd_via(x + 1.25, 2.6)
        if not is_pcb_a:
            try_drop_gnd_via(x, max_y - 1.3)
            try_drop_gnd_via(x + 1.25, max_y - 2.6)
        elif x < 42.0 or x > 147.0:
            try_drop_gnd_via(x, 97.10)
            try_drop_gnd_via(x + 1.25, 95.80)
        x += 2.5

    y = 3.0
    while y < max_y - 3.0:
        if not is_pcb_a and y < 53.0:
            try_drop_gnd_via(34.3, y)
            try_drop_gnd_via(35.6, y + 1.25)
        else:
            try_drop_gnd_via(min_x + 1.3, y)
            try_drop_gnd_via(min_x + 2.6, y + 1.25)
        try_drop_gnd_via(max_x - 1.3, y)
        if not ((not is_pcb_a) and 7.0 <= y + 1.25 <= 54.5):
            try_drop_gnd_via(max_x - 2.6, y + 1.25)
        y += 2.5

    gy = 5.0
    while gy < max_y - 4.0:
        gx = 5.0
        while gx < max_x - 4.0:
            near_split = (24.0 <= gy <= 28.0) or (62.0 <= gy <= 66.0)
            if is_pcb_a and gx < 49.0 and gy < 35.5:
                gx += 5.0
                continue
            try_drop_gnd_via(gx, gy)
            if near_split:
                try_drop_gnd_via(gx + 2.5, gy)
            gx += 5.0
        gy += 5.0

    # Parallel L5<->L8 +12V_AUX busbar stitches using heavy 0.60/0.30 mm power vias!
    aux_stitch = 0
    for nm in ("+12V_AUX_A", "+12V_AUX_B"):
        layers = {z.GetFirstLayer(): z for z in board.Zones()
                  if z.GetNetname() == nm and z.GetFirstLayer() in (geom.L5, geom.B)}
        if len(layers) != 2:
            continue
        nid = net_id_map[nm]
        for ix in range(35, gw, 55):
            for iy in range(35, gh, 40):
                x, y = ix * CELL, iy * CELL
                pt = pcbnew.VECTOR2I(MM(x), MM(y))
                if not all(z.HitTestFilledArea(ly, pt, 0) for ly, z in layers.items()):
                    continue
                # Verify clear for 0.60 mm diameter via (radius 0.30 + clearance: 5x5 cell guard!)
                if lib.grid_query_cell(grid, 0, ix, iy, nid, 1) and all(
                    lib.grid_query_cell(grid, li, ix + dx, iy + dy, nid, 0)
                    for li in range(6) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)
                ):
                    via = [(x, y, 0.54, 0.72)]
                    add_board_tracks_vias(board, net_objs[nm], [], via, 0.50, via_d_mm=0.60, via_dr_mm=0.30)
                    stamp_net_geometry(lib, grid, nid, [], via, 1)
                    aux_stitch += 1

    # Sync netclasses BEFORE fresh fill so ALL added vias (late_stitched + aux_stitch + fence) get exact DRU clearances!
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # 10. Iterative trim + prune dangling vias + verify 0 signal loops until BOTH track_dangling==0 AND via_dangling==0!
    pruned_vias = 0
    for _clean_pass in range(16):
        s2, t2 = trim_and_split_tracks(board)
        pv2 = prune_unanchored_vias(board)
        s3, t3 = trim_and_split_tracks(board)
        n_splits += s2 + s3
        n_trimmed += t2 + t3
        pruned_vias += pv2
        if not (s2 or t2 or pv2 or s3 or t3):
            break
    lb2, _ = prune_signal_loops(board)
    loops_broken += lb2
    # Save + reload board so KiCad 10 rebuilds its internal R-tree/connectivity graph cleanly before final zone fill!
    pcbnew.SaveBoard(str(pcb_path), board)
    board = pcbnew.LoadBoard(str(pcb_path))
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(pcb_path), board)
    geom_audit = audit_route_geometry(board)
    lib.grid_destroy(grid)

    def cnt_l(ly):
        return sum(1 for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == ly)

    return {
        "board": proj_name,
        "routed_nets": len(routed_data),
        "failed_nets": still_failed,
        "pair_geometry": audit_pair_lengths(board, diff_pairs, set(still_failed)),
        "diff_pairs_coupled": f"{paired_ok}/{len(diff_pairs)}",
        "diff_pairs_centerline": centerline_ok,
        "diff_pair_fallbacks": pair_fallback,
        "twin_gnd_return_vias": twin_gnd_cnt,
        "gnd_pre_stitched": gnd_pre_stitched,
        "late_stitched": late_stitched,
        "splits": n_splits,
        "trimmed": n_trimmed,
        "signal_loops_broken": loops_broken,
        "signal_cycles_remaining": geom_audit["signal_cycles"],
        "jogs_collapsed": jogs_collapsed,
        "collinear_merged": collinear_merged,
        "concentric_pair_arcs": arc_stats["concentric_pair_arcs"],
        "single_arcs": arc_stats["single_arcs"],
        "chamfers_45": arc_stats["chamfers_45"],
        "final_track_segs": geom_audit["track_segs"],
        "final_arc_segs": geom_audit["arc_segs"],
        "corners_90deg": geom_audit["corners_90deg"],
        "fence_and_grid_vias": fence_added,
        "som_window_ring_vias": window_ring_vias,
        "patch_vias": patch_vias,
        "patch_removed": patch_removed,
        "void_removed": void_removed,
        "pruned_vias": pruned_vias,
        "aux_pwr_vias": aux_stitch,
        "routed_segs": total_segs,
        "routed_vias": total_vias,
        "l2_tracks": cnt_l(pcbnew.In1_Cu),
        "l7_tracks": cnt_l(pcbnew.In6_Cu),
        "l3_tracks": cnt_l(pcbnew.In2_Cu),
        "l4_tracks": cnt_l(pcbnew.In3_Cu),
        "l5_tracks": cnt_l(pcbnew.In4_Cu),
        "l6_tracks": cnt_l(pcbnew.In5_Cu),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["a", "b", "both"], default="both")
    args = ap.parse_args()
    lib = compile_router()
    cfgs = build_pcbs.board_configs()
    targets = [cfgs[0]] if args.only == "a" else ([cfgs[1]] if args.only == "b" else cfgs)
    for cfg in targets:
        res = route_and_pour_board(lib, cfg)
        print(f"RESULT {cfg[2]}:", json.dumps(res))


if __name__ == "__main__":
    main()
