#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Coupled differential-pair & 6-layer C++17 A* router + 8L plane pourer for TorusCore-A4 Rev. 1.4.

Routes all non-GND nets across [L1(F), L3(In2), L4(In3), L5(In4), L6(In5), L8(B)] with ZERO tracks
on solid GND planes L2(In1) & L7(In6). Enforces:
- 2D-solved JLC08161H-3313 impedances:
    NC_AXLINK_32G   (85 Ohm): L6 ONLY (W=0.135, S=0.178 mm, +/-1% nom), L5 keepout under routed L6
    NC_SFP_10G_100D (100 Ohm): L3 ONLY (W=0.102, S=0.256 mm, >=0.254 mm DRU)
    NC_PCIE_G3_8G*  (85 Ohm): L3 ONLY (W=0.127, S=0.152 mm)
    NC_CLK_100M_HCSL(85 Ohm): L3 ONLY (W=0.127, S=0.152 mm)
    NC_USB2_90D     (90 Ohm): L1 (W=0.140, S=0.152) / L3 (W=0.110, S=0.152), BANNED on L4/L5
    NC_QSPI_50SE    (50 Ohm): L3 (W=0.120) / L1 (W=0.152)
- Coupled centerline diff-pair routing (*_P/*_N, *_DP/*_DN) with mitered 45 deg legs,
  inline skew matching (<=0.10 mm AXLink/CLK, <=0.15 mm PCIe/SFP+/USB2), and atomic twin GND return vias
- Pre-stitches ALL GND SMD pads BEFORE signal A* (eliminates boxed-in unconnected GND pads)
- Skips paste-only pads (pm == 0) in nc_pads obstacle stamping
- Separates SW_M*/SW_0V95/SW_3V3*/SW_SW33 power switch nodes from SW_* signals
- Parameterized via sizes (0.45/0.20 signal/escape, 0.60/0.30 power stitch)
- T-junction track splitter + dead-end dangling trimmer (0 track_dangling)
- 4-edge dual-row staggered 2.5 mm GND fence + <=5.0 mm interior GND grid (2.5 mm by L4/L5 islands)
"""

import argparse
import collections
import ctypes
import json
import math
import pathlib
import re
import subprocess
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hardware" / "scripts"))
import build_pcbs  # noqa: E402

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM

# Routable layers: L2 (In1_Cu) and L7 (In6_Cu) are NEVER routed (solid GND planes!)
ROUTE_LAYERS = [
    pcbnew.F_Cu,    # 0 -> L1
    pcbnew.In2_Cu,  # 1 -> L3 (10GBASE-R SFP+, PCIe Gen 3, 100 MHz REFCLK, USB2)
    pcbnew.In3_Cu,  # 2 -> L4 (PWR1 / ctrl outside power islands)
    pcbnew.In4_Cu,  # 3 -> L5 (PWR2 / ctrl outside power islands & L6 shadow)
    pcbnew.In5_Cu,  # 4 -> L6 (EXCLUSIVELY 32 GT/s AXLink!)
    pcbnew.B_Cu,    # 5 -> L8
]
LAYER_TO_IDX = {ly: i for i, ly in enumerate(ROUTE_LAYERS)}

SW_POWER_NODES = {"SW_M0", "SW_M1", "SW_M2", "SW_M3", "SW_0V95", "SW_3V3A", "SW_3V3B", "SW_SW33"}

CELL = 0.10  # mm grid step
SO_PATH = pathlib.Path("/tmp/tca4_astar.so")
CPP_PATH = pathlib.Path("/tmp/tca4_astar.cpp")

CPP_SRC = r"""
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <queue>
#include <vector>

static const int NL = 6;
static const uint16_t HARD = 60000;

struct Grid {
    int W, H;
    size_t plane_sz;
    std::vector<uint16_t> trk_cnt, trk_xor;
    std::vector<uint16_t> via_cnt, via_xor;
    std::vector<uint16_t> via_hard;
    std::vector<uint32_t> stamp_mark;
    uint32_t cur_mark = 1;

    std::vector<uint32_t> gen;
    std::vector<uint32_t> closed_gen;
    std::vector<int32_t> g_cost;
    std::vector<int32_t> parent;
    uint32_t cur_gen = 1;

    Grid(int w, int h) : W(w), H(h), plane_sz((size_t)w * (size_t)h),
        trk_cnt((size_t)NL * plane_sz, 0), trk_xor((size_t)NL * plane_sz, 0),
        via_cnt(plane_sz, 0), via_xor(plane_sz, 0), via_hard(plane_sz, 0),
        stamp_mark((size_t)NL * plane_sz, 0),
        gen((size_t)NL * plane_sz, 0), closed_gen((size_t)NL * plane_sz, 0),
        g_cost((size_t)NL * plane_sz, 0), parent((size_t)NL * plane_sz, -1) {}

    inline size_t idx(int l, int y, int x) const { return (size_t)l * plane_sz + (size_t)y * W + (size_t)x; }
    inline size_t vidx(int y, int x) const { return (size_t)y * W + (size_t)x; }

    inline bool trk_ok(int l, int y, int x, uint16_t net_id) const {
        size_t i = idx(l, y, x);
        uint16_t c = trk_cnt[i];
        return c == 0 || (c == 1 && trk_xor[i] == net_id);
    }
    inline bool trk_ok_pair(int l, int y, int x, uint16_t nid1, uint16_t nid2, int rad_sq) const {
        int rad = (int)std::ceil(std::sqrt((double)rad_sq));
        for (int dy = -rad; dy <= rad; ++dy) {
            int yy = y + dy;
            if (yy < 0 || yy >= H) return false;
            for (int dx = -rad; dx <= rad; ++dx) {
                if (dx * dx + dy * dy > rad_sq) continue;
                int xx = x + dx;
                if (xx < 0 || xx >= W) return false;
                size_t i = idx(l, yy, xx);
                uint16_t c = trk_cnt[i];
                if (c == 0) continue;
                if (c >= HARD) return false;
                if (c == 1 && (trk_xor[i] == nid1 || trk_xor[i] == nid2)) continue;
                return false;
            }
        }
        return true;
    }
    inline bool via_ok(int y, int x, uint16_t net_id) const {
        size_t i = vidx(y, x);
        if (via_hard[i] > 0) return false;
        uint16_t c = via_cnt[i];
        return c == 0 || (c == 1 && via_xor[i] == net_id);
    }
    inline void next_mark() {
        cur_mark++;
        if (cur_mark == 0) {
            std::fill(stamp_mark.begin(), stamp_mark.end(), 0);
            cur_mark = 1;
        }
    }
    inline void add_trk_cell(int l, int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        size_t i = idx(l, y, x);
        if (net_id == 0) { trk_cnt[i] = HARD; trk_xor[i] = 0; return; }
        if (trk_cnt[i] >= HARD || stamp_mark[i] == cur_mark) return;
        stamp_mark[i] = cur_mark;
        trk_cnt[i]++;
        trk_xor[i] ^= net_id;
    }
    inline void sub_trk_cell(int l, int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H || net_id == 0) return;
        size_t i = idx(l, y, x);
        if (trk_cnt[i] >= HARD || trk_cnt[i] == 0 || stamp_mark[i] == cur_mark) return;
        stamp_mark[i] = cur_mark;
        trk_cnt[i]--;
        trk_xor[i] ^= net_id;
    }
    inline void add_via_cell(int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        size_t i = vidx(y, x);
        if (net_id == 0) { via_cnt[i] = HARD; via_xor[i] = 0; return; }
        if (via_cnt[i] >= HARD || stamp_mark[i] == cur_mark) return;
        stamp_mark[i] = cur_mark;
        via_cnt[i]++;
        via_xor[i] ^= net_id;
    }
    inline void sub_via_cell(int y, int x, uint16_t net_id) {
        if (x < 0 || x >= W || y < 0 || y >= H || net_id == 0) return;
        size_t i = vidx(y, x);
        if (via_cnt[i] >= HARD || via_cnt[i] == 0 || stamp_mark[i] == cur_mark) return;
        stamp_mark[i] = cur_mark;
        via_cnt[i]--;
        via_xor[i] ^= net_id;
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
    int steps = std::max(1, (int)std::ceil(len / (cell_mm * 0.7)));
    int r = (rad_mm <= 0.0) ? 0 : (int)std::ceil(rad_mm / cell_mm);
    for (int s = 0; s <= steps; ++s) {
        double t = (double)s / steps;
        int cx = (int)std::round((x1 + t * (x2 - x1)) / cell_mm);
        int cy = (int)std::round((y1 + t * (y2 - y1)) / cell_mm);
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

int grid_query_owner(void* ptr, int l, int x, int y, int is_via) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H) return -1;
    if (is_via) {
        size_t i = g->vidx(y, x);
        if (g->via_cnt[i] == 1) return (int)g->via_xor[i];
        return (g->via_cnt[i] >= HARD) ? -1 : 0;
    }
    size_t i = g->idx(l, y, x);
    if (g->trk_cnt[i] == 1) return (int)g->trk_xor[i];
    return (g->trk_cnt[i] >= HARD) ? -1 : 0;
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
                     int sx, int sy, int gx, int gy,
                     int vax1, int vay1, int vax2, int vay2,
                     int vbx1, int vby1, int vbx2, int vby2,
                     int bx1, int by1, int bx2, int by2, int max_expansions,
                     int32_t* out_x, int32_t* out_y, int max_out) {
    Grid* g = (Grid*)ptr;
    int rmax = (int)std::ceil(std::sqrt((double)rad_sq));
    bx1 = std::max(rmax, bx1); by1 = std::max(rmax, by1);
    bx2 = std::min(g->W - 1 - rmax, bx2); by2 = std::min(g->H - 1 - rmax, by2);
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
        return d2(vax1, vay1) < 36 || d2(vax2, vay2) < 36 || d2(vbx1, vby1) < 36 || d2(vbx2, vby2) < 36;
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
            if (near_ep_via(nx, ny)) continue;
            // Allow tight arrival/launch within 6 cells of start/goal (checked per-leg afterward!)
            int ds = std::abs(nx - sx) + std::abs(ny - sy);
            int dg = std::abs(nx - gx) + std::abs(ny - gy);
            int rchk_sq = (ds <= 6 || dg <= 6) ? std::min(rad_sq, 4) : rad_sq;
            if (!g->trk_ok_pair(layer, ny, nx, nid1, nid2, rchk_sq)) continue;
            int bend = (pdir_x != 0 || pdir_y != 0) && (pdir_x != DX8[d] || pdir_y != DY8[d]) ? 6 : 0;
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
                int bx1, int by1, int bx2, int by2, int max_expansions,
                int32_t* out_l, int32_t* out_x, int32_t* out_y, int max_out) {
    Grid* g = (Grid*)ptr;
    bx1 = std::max(0, bx1); by1 = std::max(0, by1);
    bx2 = std::min(g->W - 1, bx2); by2 = std::min(g->H - 1, by2);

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

    auto heur = [&](int x, int y) -> int32_t {
        int dx = std::abs(x - gcx), dy = std::abs(y - gcy);
        int d = 10 * (dx + dy) - 6 * std::min(dx, dy);
        return (int32_t)((int64_t)d * min_lc * 14 / 100);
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
        if (x < bx1 || x > bx2 || y < by1 || y > by2) continue;
        if (layer_cost[l] <= 0) continue;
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

            int penalty = 0;
            if (!g->trk_ok(ul, ny, nx, net_id)) {
                bool at_goal = false;
                if (nx >= gmnx && nx <= gmxx && ny >= gmny && ny <= gmxy) {
                    for (uint32_t gn : goal_nodes) { if (v == gn) { at_goal = true; break; } }
                }
                if (!at_goal) {
                    if (!allow_overlap || g->trk_cnt[v] >= HARD) continue;
                    penalty = 800 * (int)g->trk_cnt[v];
                }
            }
            int bend = (pdir_x != 0 || pdir_y != 0) && (pdir_x != DX8[d] || pdir_y != DY8[d]) ? 4 : 0;
            int pref_pen = 0;
            if ((ul == 0 || ul == 2 || ul == 4) && DX8[d] == 0) pref_pen = 2;
            else if ((ul == 1 || ul == 3 || ul == 5) && DY8[d] == 0) pref_pen = 2;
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
            if (!allow_overlap || g->via_cnt[vi] >= HARD || g->via_hard[vi] > 0) continue;
            vpen = 1500 * (int)g->via_cnt[vi];
        }
        for (int nl = 0; nl < NL; ++nl) {
            if (nl == ul || layer_cost[nl] <= 0) continue;
            uint32_t v = (uint32_t)g->idx(nl, uy, ux);
            if (g->closed_gen[v] == G) continue;
            if (!g->trk_ok(nl, uy, ux, net_id)) {
                bool at_goal = false;
                if (ux >= gmnx && ux <= gmxx && uy >= gmny && uy <= gmxy) {
                    for (uint32_t gn : goal_nodes) { if (v == gn) { at_goal = true; break; } }
                }
                if (!at_goal) {
                    if (!allow_overlap || g->trk_cnt[v] >= HARD) continue;
                    vpen += 800 * (int)g->trk_cnt[v];
                }
            }
            int32_t ng_cost = ug + via_cost + vpen;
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
                    const int32_t* layer_cost, int via_cost,
                    int bx1, int by1, int bx2, int by2, int max_expansions,
                    int32_t* out_l, int32_t* out_x, int32_t* out_y, int max_out) {
    Grid* g = (Grid*)ptr;
    bx1 = std::max(0, bx1); by1 = std::max(0, by1);
    bx2 = std::min(g->W - 1, bx2); by2 = std::min(g->H - 1, by2);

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

    // Slightly greedy heuristic outside the groove keeps search fast while 7x savings inside groove pulls N tightly parallel to P!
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
        uint32_t u = (uint32_t)g->idx(l, y, x);
        if (g->gen[u] != G) {
            g->gen[u] = G; g->g_cost[u] = 0; g->parent[u] = -1;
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
            if (!g->trk_ok(ul, ny, nx, net_id)) {
                bool at_goal = false;
                if (nx >= gmnx && nx <= gmxx && ny >= gmny && ny <= gmxy) {
                    for (uint32_t gn : goal_nodes) { if (v == gn) { at_goal = true; break; } }
                }
                if (!at_goal) continue;
            }
            int bend = (pdir_x != 0 || pdir_y != 0) && (pdir_x != DX8[d] || pdir_y != DY8[d]) ? 4 : 0;
            int step_lc = lc;
            if (ul == layer) {
                size_t vi = g->vidx(ny, nx);
                if (dmark[vi] == dgen) {
                    int diff = std::abs((int)dval[vi] - target_d_cells);
                    if (diff <= 4) step_lc = 4;        // exact target groove (7x savings vs far!)
                    else if (diff <= 10) step_lc = 9;  // near groove
                    else step_lc = 18;                 // mid (<= 12 cells)
                } else {
                    step_lc = 28;                      // far (> 12 cells)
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
            uint32_t v = (uint32_t)g->idx(nl, uy, ux);
            if (g->closed_gen[v] == G) continue;
            if (!g->trk_ok(nl, uy, ux, net_id)) {
                bool at_goal = false;
                if (ux >= gmnx && ux <= gmxx && uy >= gmny && uy <= gmxy) {
                    for (uint32_t gn : goal_nodes) { if (v == gn) { at_goal = true; break; } }
                }
                if (!at_goal) continue;
            }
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


def compile_router() -> ctypes.CDLL:
    CPP_PATH.write_text(CPP_SRC, encoding="utf-8")
    subprocess.run(
        ["g++", "-O3", "-shared", "-fPIC", "-std=c++17", str(CPP_PATH), "-o", str(SO_PATH)],
        check=True,
    )
    lib = ctypes.CDLL(str(SO_PATH))
    lib.grid_create.argtypes = [ctypes.c_int, ctypes.c_int]
    lib.grid_create.restype = ctypes.c_void_p
    lib.grid_destroy.argtypes = [ctypes.c_void_p]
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
    lib.grid_query_seg_ok.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_uint16]
    lib.grid_query_seg_ok.restype = ctypes.c_int
    lib.grid_query_owner.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.grid_query_owner.restype = ctypes.c_int
    lib.astar_route_pair.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_int,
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
        ctypes.POINTER(ctypes.c_int32), ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.astar_route.restype = ctypes.c_int
    lib.astar_route_hug.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_uint16,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.c_int, ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.astar_route_hug.restype = ctypes.c_int
    return lib


def net_class_info(name: str) -> tuple[int, float, float, int, float, list[int], float, float]:
    """Return (prio, width_mm, gap_mm, trunk_layer, max_skew_mm, layer_costs[6], trk_halo, via_halo).

    Exact 2D-solved JLC08161H-3313 geometries (indices: 0=L1, 1=L3, 2=L4, 3=L5, 4=L6, 5=L8).
    """
    if name in SW_POWER_NODES:
        if name.startswith("SW_M"):
            # Tight L1-only switching nodes (zero vias, <= 30 mm^2 pour!)
            return (0, 0.25, 0.0, 0, 0.0, [10, 0, 0, 0, 0, 0], 0.315, 0.50)
        return (4, 0.127, 0.0, 0, 0.0, [10, 0, 0, 0, 0, 0], 0.320, 0.46)
    if name.startswith(("AX_", "J2_M", "BA_M1", "BB_M3")):
        # 85 Ohm AXLink 32 GT/s: L6 ONLY trunk, W=0.135, S=0.178 mm
        return (1, 0.135, 0.178, 4, 0.10, [45, 0, 0, 0, 10, 45], 0.255, 0.43)
    if (
        "SFP0_TD" in name or "SFP0_RD" in name or "SFP1_TD" in name or "SFP1_RD" in name
        or "_P3_TX" in name or "_P3_RX" in name
    ):
        # 100 Ohm 10GBASE-R SFP+: L3 ONLY trunk, W=0.102, S=0.256 mm (>=0.254 DRU!)
        return (2, 0.102, 0.256, 1, 0.15, [45, 10, 0, 0, 0, 45], 0.235, 0.42)
    if (
        name.startswith(("HOST_", "SW_UP_", "SW_DN", "M0_P0", "M1_P0", "J1_M2", "J1_M3", "M2_0_TX", "M2_0_RX", "M2_1_TX", "M2_1_RX", "XO_100M"))
        or "CLK" in name or "J1_CLKB" in name
    ):
        # 85 Ohm PCIe Gen 3 & 100 MHz REFCLK: L3 ONLY trunk, W=0.127, S=0.152 mm
        sk = 0.10 if ("CLK" in name or name.startswith("XO_100M")) else 0.15
        return (3, 0.127, 0.152, 1, sk, [45, 10, 0, 0, 0, 45], 0.245, 0.43)
    if "USB" in name:
        # 90 Ohm USB 2.0: L3 (0.110/0.152) or L1 (0.140/0.152), BANNED on L4/L5!
        return (5, 0.110, 0.152, 1, 0.15, [14, 10, 0, 0, 0, 0], 0.235, 0.42)
    if "QSPI" in name:
        return (5, 0.120, 0.0, 1, 0.0, [20, 10, 0, 0, 0, 0], 0.245, 0.42)
    if name.startswith(("+", "CHASSIS_")):
        return (4, 0.127, 0.0, 2, 0.0, [14, 22, 32, 38, 0, 14], 0.255, 0.45)
    # Low-speed control: strongly prefer L1/L8/L3 to keep L4/L5 GND planes intact!
    return (6, 0.102, 0.0, 0, 0.0, [14, 18, 45, 55, 0, 14], 0.225, 0.42)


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
            vias.append((vx, vy, 0.42, 0.58))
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


def add_skew_bump(pts: list[tuple[float, float]], delta_mm: float, sign: float, max_amp: float = 0.45) -> list[tuple[float, float]]:
    """Insert compact trapezoidal tuning bump(s) on the longest straight segment to absorb delta_mm."""
    if delta_mm <= 0.04 or len(pts) < 2:
        return pts
    # Pick longest segment >= 2.4 mm
    best_i, best_l = -1, 0.0
    for i in range(len(pts) - 1):
        ln = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if ln > best_l:
            best_l, best_i = ln, i
    if best_i < 0 or best_l < 2.2:
        return pts
    p0, p1 = pts[best_i], pts[best_i + 1]
    ux, uy = (p1[0] - p0[0]) / best_l, (p1[1] - p0[1]) / best_l
    nx, ny = -uy * sign, ux * sign
    # 45-degree trapezoid of height h adds 2*h*(sqrt(2)-1) = 0.8284*h!
    rem = delta_mm
    bumps = []
    pos = best_l * 0.25
    while rem > 0.02 and pos + 1.4 < best_l - 0.6:
        h = min(max_amp, rem / 0.828427)
        if h < 0.05:
            break
        flat = max(0.20, min(0.60, best_l - pos - 2 * h - 0.6))
        s0 = pos
        s1 = s0 + h
        s2 = s1 + flat
        s3 = s2 + h
        bumps.extend([
            (p0[0] + ux * s0, p0[1] + uy * s0),
            (p0[0] + ux * s1 + nx * h, p0[1] + uy * s1 + ny * h),
            (p0[0] + ux * s2 + nx * h, p0[1] + uy * s2 + ny * h),
            (p0[0] + ux * s3, p0[1] + uy * s3),
        ])
        rem -= h * 0.828427
        pos = s3 + 0.5
    if not bumps:
        return pts
    return pts[: best_i + 1] + bumps + pts[best_i + 1 :]


def collect_pad_candidates(lib, grid, net_id: int, pad_info: tuple, layer_cost: list[int], allow_overlap: bool = False):
    x1, y1, x2, y2, mask, is_jpcie = pad_info
    if is_jpcie:
        y2 = min(y2, 105.6)
        if y2 < y1:
            y2 = y1
    cx_mm, cy_mm = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    rx_mm = max(0.05, (x2 - x1) * 0.5 - 0.08)
    ry_mm = max(0.05, (y2 - y1) * 0.5 - 0.08)
    is_pth = (mask == 0x3F)
    cx = int(round(cx_mm / CELL))
    cy = int(round(cy_mm / CELL))
    # Tight 0.08 mm inset keeps roundrect corners strictly inside pad copper
    ix1, iy1 = int(math.ceil((x1 + 0.08) / CELL)), int(math.ceil((y1 + 0.08) / CELL))
    ix2, iy2 = int(math.floor((x2 - 0.08) / CELL)), int(math.floor((y2 - 0.08) / CELL))
    if ix2 < ix1:
        ix1 = ix2 = cx
    if iy2 < iy1:
        iy1 = iy2 = cy
    step_x = max(1, (ix2 - ix1) // 4)
    step_y = max(1, (iy2 - iy1) // 4)
    ls, xs, ys = [], [], []
    for li in range(6):
        if not (mask & (1 << li)) or layer_cost[li] <= 0:
            continue
        if lib.grid_query_cell(grid, li, cx, cy, net_id, 0):
            ls.append(li); xs.append(cx); ys.append(cy)
        for y in range(iy1, iy2 + 1, step_y):
            for x in range(ix1, ix2 + 1, step_x):
                if is_pth:
                    if ((x * CELL - cx_mm) / rx_mm) ** 2 + ((y * CELL - cy_mm) / ry_mm) ** 2 > 0.85:
                        continue
                if allow_overlap or lib.grid_query_cell(grid, li, x, y, net_id, 0):
                    ls.append(li); xs.append(x); ys.append(y)
    if not ls:
        for li in range(6):
            if (mask & (1 << li)) and layer_cost[li] > 0:
                ls.append(li); xs.append(cx); ys.append(cy)
    return ls, xs, ys


def add_pad_snap_segs(segs: list, pls: list[int], pxs: list[int], pys: list[int],
                      pad_a: tuple, pad_b: tuple | None, trk_halo: float, via_halo: float,
                      end_center: tuple[float, float] | None = None) -> list:
    """Always snap both ends cleanly to pad copper center (no 0.90 mm orphaned-end cap!)."""
    extra = []
    if pls:
        x1, y1, x2, y2, _m, jp = pad_a
        y2e = min(y2, 105.6) if jp else y2
        cx, cy = (x1 + x2) * 0.5, (y1 + y2e) * 0.5
        sx, sy, sl = pxs[0] * CELL, pys[0] * CELL, pls[0]
        inside_a = (x1 + 0.08 <= sx <= x2 - 0.08) and (y1 + 0.08 <= sy <= y2e - 0.08)
        if not inside_a and math.hypot(cx - sx, cy - sy) > 0.02:
            extra.append((sl, cx, cy, sx, sy, trk_halo, via_halo))
        if end_center is not None:
            ex, ey, el = pxs[-1] * CELL, pys[-1] * CELL, pls[-1]
            if math.hypot(end_center[0] - ex, end_center[1] - ey) > 0.02:
                extra.append((el, ex, ey, end_center[0], end_center[1], trk_halo, via_halo))
        elif pad_b is not None:
            bx1, by1, bx2, by2, _bm, bjp = pad_b
            by2e = min(by2, 105.6) if bjp else by2
            bcx, bcy = (bx1 + bx2) * 0.5, (by1 + by2e) * 0.5
            ex, ey, el = pxs[-1] * CELL, pys[-1] * CELL, pls[-1]
            inside_b = (bx1 + 0.08 <= ex <= bx2 - 0.08) and (by1 + 0.08 <= ey <= by2e - 0.08)
            if not inside_b and math.hypot(bcx - ex, bcy - ey) > 0.02:
                extra.append((el, ex, ey, bcx, bcy, trk_halo, via_halo))
    return extra + segs


def add_board_tracks_vias(board: pcbnew.BOARD, net_obj: pcbnew.NETINFO_ITEM,
                          segs: list, vias: list, width_mm: float,
                          via_d_mm: float = 0.45, via_dr_mm: float = 0.20) -> None:
    for lidx, x1, y1, x2, y2, _, _ in segs:
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetNet(net_obj)
        t.SetLayer(ROUTE_LAYERS[lidx])
        t.SetWidth(MM(width_mm))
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
    """Pair all 2-pad *_P/*_N and *_DP/*_DN high-speed differential nets."""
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

    # Shortest pairs first per priority; within prio==3 prioritize U_SW pairs so BGA balls escape cleanly!
    usw = u_sw_nets or set()
    pairs.sort(key=lambda pn: (
        net_class_info(pn[0])[0],
        0 if (net_class_info(pn[0])[0] == 3 and (pn[0] in usw or pn[1] in usw)) else 1,
        _p_dist(pn[0]),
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


def try_skew_match_leg(
    lib, grid, nid: int, segs_leg: list, segs_partner: list,
    trunk_l: int, delta_mm: float, min_cc: float, th_l: float, vh: float,
) -> list:
    """Insert compact 45-deg tuning bump(s) on the longest straight trunk_l segment of segs_leg."""
    if delta_mm <= 0.04:
        return segs_leg
    best_i, best_l = -1, 0.0
    for i, (li, x1, y1, x2, y2, _th, _vh) in enumerate(segs_leg):
        if li != trunk_l:
            continue
        ln = math.hypot(x2 - x1, y2 - y1)
        if ln > best_l:
            best_l, best_i = ln, i
    if best_i < 0 or best_l < 2.2:
        return segs_leg
    _li, x1, y1, x2, y2, _th, _vh = segs_leg[best_i]
    partner_trunk = [((s[1], s[2]), (s[3], s[4])) for s in segs_partner if s[0] == trunk_l]
    for sign in (1.0, -1.0):
        bpts = add_skew_bump([(x1, y1), (x2, y2)], delta_mm, sign, max_amp=0.45)
        if len(bpts) <= 2:
            continue
        ok = True
        new_segs = []
        for a, b in zip(bpts, bpts[1:]):
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.02:
                continue
            if not lib.grid_query_seg_ok(grid, trunk_l, a[0], a[1], b[0], b[1], 0.0, CELL, nid):
                ok = False
                break
            if any(seg_to_seg_dist(a, b, p1, p2) < min_cc for p1, p2 in partner_trunk):
                ok = False
                break
            new_segs.append((trunk_l, a[0], a[1], b[0], b[1], th_l, vh))
        if ok and new_segs:
            return segs_leg[:best_i] + new_segs + segs_leg[best_i + 1 :]
    return segs_leg


def try_route_groove_pair(
    lib, grid, p_nm: str, n_nm: str, nid_p: int, nid_n: int,
    pads_p: list[tuple], pads_n: list[tuple],
    gnd_nid: int, gw: int, gh: int,
) -> tuple[bool, list, list, list, list, list]:
    """Route a 2-pad diff pair using Groove-Coupled Hugging A* with inline skew matching & twin GND vias."""
    prio, w_tr, _gap, trunk_l, max_skew, lcosts, th, vh = net_class_info(p_nm)
    p_a, p_b = pads_p[0], pads_p[1]
    n_a, n_b = pads_n[0], pads_n[1]

    def pctr(p):
        y2 = min(p[3], 105.6) if p[5] else p[3]
        return ((p[0] + p[2]) * 0.5, (p[1] + y2) * 0.5)

    if math.hypot(pctr(p_a)[0] - pctr(n_b)[0], pctr(p_a)[1] - pctr(n_b)[1]) < math.hypot(pctr(p_a)[0] - pctr(n_a)[0], pctr(p_a)[1] - pctr(n_a)[1]):
        n_a, n_b = n_b, n_a
    na_c, nb_c = pctr(n_a), pctr(n_b)

    # Temporarily reserve N's endpoint spots on trunk_l & via layer so P NEVER runs underneath N's via drop!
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
        lc_arr, 55, 0, bx1, by1, bx2, by2, 600000, out_l, out_x, out_y, 16384,
    )
    unreserve_n()
    if plen_p < 2:
        return (False, [], [], [], [], [])

    pls_p = [out_l[k] for k in range(plen_p)]
    pxs_p = [out_x[k] for k in range(plen_p)]
    pys_p = [out_y[k] for k in range(plen_p)]
    th_intra = 0.365 if prio == 2 else 0.245
    segs_p, vias_p = path_to_segs_and_vias(pls_p, pxs_p, pys_p, th_intra, 0.42)
    vias_p = [(vx, vy, 0.42, 0.58) for (vx, vy, _, _) in vias_p]
    segs_p = add_pad_snap_segs(segs_p, pls_p, pxs_p, pys_p, p_a, p_b, th_intra, 0.42)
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
    tgt_d = 40 if prio == 2 else 30
    plen_n = lib.astar_route_hug(
        grid, trunk_l, nid_n,
        (ctypes.c_int32 * len(sl2))(*sl2), (ctypes.c_int32 * len(sx2))(*sx2), (ctypes.c_int32 * len(sy2))(*sy2), len(sl2),
        (ctypes.c_int32 * len(gl2))(*gl2), (ctypes.c_int32 * len(gx2))(*gx2), (ctypes.c_int32 * len(gy2))(*gy2), len(gl2),
        (ctypes.c_int32 * max(1, len(pt_x)))(*(pt_x or [0])),
        (ctypes.c_int32 * max(1, len(pt_y)))(*(pt_y or [0])),
        len(pt_x), tgt_d, lc_arr, 55, bx1n, by1n, bx2n, by2n, 800000, out_l, out_x, out_y, 16384,
    )
    if plen_n < 2:
        stamp_net_geometry(lib, grid, nid_p, segs_p, vias_p, -1)
        return (False, [], [], [], [], [])

    pls_n = [out_l[k] for k in range(plen_n)]
    pxs_n = [out_x[k] for k in range(plen_n)]
    pys_n = [out_y[k] for k in range(plen_n)]

    th_ext = 0.37 if prio == 2 else th
    segs_p_ext = [(li, x1, y1, x2, y2, th_ext if li == trunk_l else th, vh) for (li, x1, y1, x2, y2, _, _) in segs_p]
    segs_n, vias_n = path_to_segs_and_vias(pls_n, pxs_n, pys_n, th_ext, vh)
    vias_n = [(vx, vy, 0.42, 0.58) for (vx, vy, _, _) in vias_n]
    segs_n = add_pad_snap_segs(segs_n, pls_n, pxs_n, pys_n, n_a, n_b, th_ext, vh)

    # Inline skew match on shorter leg (re-verifying grid + exact intra-pair clearance!)
    len_p = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_p_ext)
    len_n = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs_n)
    diff = len_p - len_n
    min_pair_cc = w_tr + (0.258 if prio == 2 else 0.108)
    stamp_net_geometry(lib, grid, nid_p, segs_p, vias_p, -1)
    stamp_net_geometry(lib, grid, nid_p, segs_p_ext, vias_p, 1)
    stamp_net_geometry(lib, grid, nid_n, segs_n, vias_n, 1)
    if abs(diff) > max_skew:
        if diff > 0:
            s_cand = try_skew_match_leg(lib, grid, nid_n, segs_n, segs_p_ext, trunk_l, diff, min_pair_cc, th_ext, vh)
            if s_cand is not segs_n:
                stamp_net_geometry(lib, grid, nid_n, segs_n, vias_n, -1)
                segs_n = s_cand
                stamp_net_geometry(lib, grid, nid_n, segs_n, vias_n, 1)
        else:
            s_cand = try_skew_match_leg(lib, grid, nid_p, segs_p_ext, segs_n, trunk_l, -diff, min_pair_cc, th_ext, vh)
            if s_cand is not segs_p_ext:
                stamp_net_geometry(lib, grid, nid_p, segs_p_ext, vias_p, -1)
                segs_p_ext = s_cand
                stamp_net_geometry(lib, grid, nid_p, segs_p_ext, vias_p, 1)

    # Stamp L5 shadow keepout directly under L6 AXLink segments (keeps L5 GND plane continuous!)
    if trunk_l == 4:
        for _li, x1, y1, x2, y2, _, _ in segs_p_ext + segs_n:
            if _li == 4:
                lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)

    # Twin GND return vias are deferred to Step 3b (after all diff pairs finish) so they never block later pairs!
    return (True, segs_p_ext, vias_p, segs_n, vias_n, [])


def trim_and_split_tracks(board: pcbnew.BOARD) -> tuple[int, int]:
    """Split same-net same-layer T-junctions & prune true dead-end track stubs (0 track_dangling)."""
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
        nl = (t.GetNetname(), t.GetLayer())
        x1, y1 = TO_MM(t.GetStart().x), TO_MM(t.GetStart().y)
        x2, y2 = TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y)
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 < 1e-4:
            continue
        cuts = []
        for ak in anchors_by_nl[nl]:
            ax, ay = ak[0] / 1000.0, ak[1] / 1000.0
            proj = ((ax - x1) * dx + (ay - y1) * dy) / l2
            if 0.01 < proj < 0.99:
                px, py = x1 + proj * dx, y1 + proj * dy
                if math.hypot(ax - px, ay - py) < 0.04:
                    cuts.append((proj, ax, ay))
        if not cuts:
            continue
        cuts.sort()
        pts = [(x1, y1)] + [(c[1], c[2]) for c in cuts] + [(x2, y2)]
        net_obj = t.GetNet()
        layer = t.GetLayer()
        w = t.GetWidth()
        board.Remove(t)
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

    # 2. Index pads & vias so we never trim any connected segment
    pad_boxes: dict[tuple[str, int], list[tuple[float, float, float, float]]] = collections.defaultdict(list)
    for fp in board.GetFootprints():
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

    trimmed = 0
    for _pass in range(3):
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
            # Remove dangling single-ended stubs (<= 1.80 mm) or fully floating segments
            seg_len = math.hypot(ex - sx, ey - sy)
            if (d1 and d2) or ((d1 or d2) and seg_len <= 1.80):
                rem.append(t)
        if not rem:
            break
        for t in rem:
            board.Remove(t)
        trimmed += len(rem)
    return splits, trimmed


def route_and_pour_board(lib: ctypes.CDLL, cfg: tuple) -> dict:
    _bkey, out_dir, proj_name, w_mm, h_mm, edge_pts, _fixed, _boss, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb_path))

    gw = int(math.ceil(w_mm / CELL)) + 2
    gh = int(math.ceil(h_mm / CELL)) + 2
    grid = lib.grid_create(gw, gh)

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
        # Protect L4/L5 power islands from foreign track shredding (only same-net vias enter via zone fill!)
        for r in [(67.0, 8.0, 142.0, 25.5), (153.0, 8.0, 228.0, 25.5), (40.0, 63.0, 50.0, 73.0), (52.0, 48.0, 63.5, 58.0)]:
            lib.grid_stamp_rect(grid, 2, *r, 0.15, CELL, 0, 0, 1)
        for r in [(275.0, 2.0, 310.5, 33.4), (280.0, 34.5, 290.0, 67.0), (263.0, 46.0, 280.0, 67.0), (88.0, 65.0, 290.0, 86.0), (37.5, 60.5, 52.5, 75.5), (40.0, 79.5, 56.0, 95.5)]:
            lib.grid_stamp_rect(grid, 3, *r, 0.15, CELL, 0, 0, 1)
        # Keep L8 1 oz +12V_AUX_A (south of J_MGMT_INT & bypassing J_M2_1 via X=263..271) and +12V_AUX_B feeder rails unobstructed
        lib.grid_stamp_rect(grid, 5, 88.0, 1.5, 236.0, 8.2, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 5, 228.0, 8.2, 262.0, 26.0, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 5, 250.0, 26.0, 290.0, 46.0, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 5, 263.0, 46.0, 272.0, 66.0, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 5, 265.0, 2.0, 302.0, 16.0, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 5, 291.5, 16.0, 302.0, 42.0, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 0, 106.0, 2.2, 148.0, 7.6, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 156.0, 2.2, 227.0, 7.6, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 229.0, 9.5, 249.0, 15.0, 0.0, CELL, 0, 1, 1)
        lib.grid_stamp_rect(grid, 0, 264.0, 47.0, 271.0, 65.0, 0.0, CELL, 0, 1, 1)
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
        for r in [(166.0, 8.0, 241.0, 25.5), (80.0, 8.0, 155.0, 25.5), (52.5, 20.5, 64.5, 30.5)]:
            lib.grid_stamp_rect(grid, 2, *r, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 3, 2.0, 52.0, 217.0, 82.0, 0.15, CELL, 0, 0, 1)
        # Keep L8 1 oz +12V_AUX_B northern rail (with via keepout bridging L_DM_M3 -> L_DM_M2) and eastern riser unobstructed
        lib.grid_stamp_rect(grid, 5, 158.0, 1.5, 243.5, 8.2, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 5, 234.5, 8.2, 243.5, 52.0, 0.15, CELL, 0, 0, 1)
        lib.grid_stamp_rect(grid, 0, 165.0, 2.2, 209.0, 7.6, 0.0, CELL, 0, 1, 1)

    # 2. Index nets & collect pads (SKIP paste-only pm == 0 in nc_pads!)
    net_objs = {str(nm): ni for nm, ni in board.GetNetsByName().items() if str(nm)}
    net_names = sorted(net_objs.keys())
    net_id_map = {nm: i + 1 for i, nm in enumerate(net_names)}
    id_to_net = {i + 1: nm for i, nm in enumerate(net_names)}

    pads_by_net: dict[str, list[tuple]] = collections.defaultdict(list)
    nc_pads: list[tuple] = []
    npth_holes, pth_holes = [], []
    for fp in board.GetFootprints():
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
                continue  # paste-only pad (no copper layer -> must NOT block routing/vias!)
            if nm and nm in net_id_map:
                pads_by_net[nm].append((x1, y1, x2, y2, pm, is_jpcie))
            else:
                nc_pads.append((x1, y1, x2, y2, pm))

    for hx, hy, hr in npth_holes:
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.30, CELL, 0, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.45, CELL, 0, 1, 1)

    def stamp_adaptive_pads(plist, nid):
        fine = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) <= 0.32]
        coarse = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) > 0.32]
        for sub, th, vh in ((fine, 0.168, 0.35), (coarse, 0.215, 0.36)):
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
    for hx, hy, hr, _nm in pth_holes:
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.36, CELL, 0, 1, 1)

    # Stamp pre-existing tracks/vias (preroute_gnd_vias + prebus_vsys_5v0)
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
            pre_vias[nm].append((vx, vy, 0.40, 0.58))
            all_via_centers.append((vx, vy))
        else:
            li = LAYER_TO_IDX.get(tr.GetLayer())
            if li is None:
                continue
            s, e = tr.GetStart(), tr.GetEnd()
            tw = TO_MM(tr.GetWidth())
            h_t = tw * 0.5 + (0.15 if (nm == "GND" and tw <= 0.13) else 0.24)
            h_v = tw * 0.5 + (0.33 if (nm == "GND" and tw <= 0.13) else 0.42)
            pre_segs[nm].append((li, TO_MM(s.x), TO_MM(s.y), TO_MM(e.x), TO_MM(e.y), h_t, h_v))
    for nm in set(pre_segs) | set(pre_vias):
        stamp_net_geometry(lib, grid, net_id_map[nm], pre_segs[nm], pre_vias[nm], 1)

    gnd_nid = net_id_map["GND"]
    gnd_nobj = net_objs["GND"]

    # Reserve U_SW POFV vias BEFORE GND pre-stitching so every multi-pin U_SW ball (incl. N7!) gets a POFV via!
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
                via = [(vx, vy, 0.40, 0.58)]
                stamp_net_geometry(lib, grid, nid, [], via, 1)
                # Do NOT append to pre_vias[nm]: otherwise seed_grp dumps U_SW into connected_pts and A* self-hits in 0 steps!
                u_sw_pofv_vias[nm].append((vx, vy))
                all_via_centers.append((vx, vy))
                for idx_p, pt in enumerate(pads_by_net[nm]):
                    pcx, pcy = (pt[0] + pt[2]) * 0.5, (pt[1] + pt[3]) * 0.5
                    if math.hypot(pcx - vx, pcy - vy) < 0.15:
                        pads_by_net[nm][idx_p] = (pt[0], pt[1], pt[2], pt[3], 0x3F, pt[5])
                        break

    # PRE-STEP 2a: Bridge adjacent same-net SMD pads (0.15..0.90 mm) + stitch fine QFN GND pins inward to EP!
    gnd_anchors = [(vx, vy) for vx, vy, _, _ in pre_vias.get("GND", [])]
    for hx, hy, _, hnm in pth_holes:
        if hnm == "GND":
            gnd_anchors.append((hx, hy))
    bridged_secondary: set[tuple[str, str]] = set()
    adj_bridges = 0
    inward_gnd = 0
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        f_pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetname() in net_id_map and pad_layer_mask(p) != 0]
        # 1. Adjacent same-net SMD pad bridges (non-GND ONLY! gnd_pre_stitched handles GND connectors cleanly)
        by_nl: dict[tuple[str, int], list[tuple[str, float, float]]] = collections.defaultdict(list)
        for p in f_pads:
            if p.GetNetname() == "GND":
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
                        seg = [(li, x1, y1, x2, y2, 0.225, 0.42)]
                        add_board_tracks_vias(board, net_objs[nm], seg, [], 0.127)
                        stamp_net_geometry(lib, grid, nid_b, seg, [], 1)
                        pre_segs[nm].append(seg[0])
                        bridged_secondary.add((ref, pn2))
                        adj_bridges += 1
        # 2. Inward GND-to-EP stitch on multi-pin QFN/SON with exposed pad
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
                        seg = [(pli, cx, cy, tx, ty, 0.160, 0.38)]
                        add_board_tracks_vias(board, gnd_nobj, seg, [], 0.102)
                        stamp_net_geometry(lib, grid, gnd_nid, seg, [], 1)
                        gnd_anchors.append((cx, cy))
                        inward_gnd += 1

    # PRE-STEP 2b: Staggered straight-outward escape stubs for fine-pitch IC perimeter pins!
    # Skip power-plane nets (+12V_AUX*, +5V0_*, +0V95_*, +1V8_*, +3V3_CLK_*) so plane_stitched_pads handles them cleanly.
    escape_skip_prefixes = ("M0", "M1", "M2", "M3", "U_SW", "J_PCIE", "J_SFP01", "J_INT", "J_BRIDGE", "J_M2_", "J_USBC")
    plane_net_set = {"+5V0_M0", "+5V0_M1", "+5V0_M2", "+5V0_M3", "+0V95_SW", "+1V8_SW", "+3V3_CLK_A", "+3V3_CLK_B", "+12V_AUX_A", "+12V_AUX_B", "+12V_SLOT"}
    fine_escapes = 0
    emitted_escape_stubs: list[tuple[str, tuple, float]] = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref == "U_SW" or ref in ("M0", "M1", "M2", "M3") or ref.startswith(escape_skip_prefixes[4:]):
            continue
        f_pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetname() in net_id_map and pad_layer_mask(p) != 0]
        if len(f_pads) < 6:
            continue
        fpos = fp.GetPosition()
        fpx, fpy = TO_MM(fpos.x), TO_MM(fpos.y)
        edges: dict[str, list[tuple]] = collections.defaultdict(list)
        for p in f_pads:
            nm = p.GetNetname()
            if nm == "GND" or nm in plane_net_set or len(pads_by_net.get(nm, [])) < 2 or (ref, p.GetNumber()) in bridged_secondary:
                continue
            x1, y1, x2, y2 = pad_rect_mm(p)
            if min(x2 - x1, y2 - y1) > 0.35:
                continue
            cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            dx, dy = cx - fpx, cy - fpy
            if abs(dx) >= abs(dy):
                ek = "E" if dx >= 0 else "W"
                edges[ek].append((cy, p, nm, x1, y1, x2, y2, cx, cy))
            else:
                ek = "S" if dy >= 0 else "N"
                edges[ek].append((cx, p, nm, x1, y1, x2, y2, cx, cy))
        fp_stubs: list[tuple[int, tuple, float]] = []
        for ek, plist_e in edges.items():
            plist_e.sort(key=lambda t: t[0])
            ox, oy = {"E": (1.0, 0.0), "W": (-1.0, 0.0), "S": (0.0, 1.0), "N": (0.0, -1.0)}[ek]
            for k, (_sc, p, nm, x1, y1, x2, y2, cx, cy) in enumerate(plist_e):
                pm = pad_layer_mask(p)
                li = 0 if (pm & 1) else 5
                nid_e = net_id_map[nm]
                prio_e, w_e = net_class_info(nm)[:2]
                w_stub = min(w_e, 0.127) if prio_e in (1, 2, 3, 5) else 0.102
                th_build = 0.170 if w_stub > 0.11 else 0.160
                th_safe = 0.245 if w_stub > 0.11 else 0.225
                half_out = (x2 - x1) * 0.5 if ox != 0 else (y2 - y1) * 0.5
                d_pref = 0.65 if (k % 2 == 0) else 1.35
                chosen_tip = None
                for d_ext in (d_pref, 0.55, 0.35):
                    tx = cx + ox * (half_out + d_ext)
                    ty = cy + oy * (half_out + d_ext)
                    itx, ity = int(round(tx / CELL)), int(round(ty / CELL))
                    if lib.grid_query_cell(grid, li, itx, ity, nid_e, 0) and lib.grid_query_seg_ok(grid, li, cx, cy, tx, ty, 0.0, CELL, nid_e):
                        chosen_tip = (tx, ty)
                        break
                if chosen_tip is None:
                    continue
                tx, ty = chosen_tip
                seg_build = (li, cx, cy, tx, ty, th_build, 0.42)
                seg_safe = (li, cx, cy, tx, ty, th_safe, 0.42)
                stamp_net_geometry(lib, grid, nid_e, [seg_build], [], 1)
                fp_stubs.append((nid_e, seg_build, seg_safe))
                emitted_escape_stubs.append((nm, seg_safe, w_stub))
                pre_segs[nm].append(seg_safe)
                for idx_p, pt in enumerate(pads_by_net[nm]):
                    pcx, pcy = (pt[0] + pt[2]) * 0.5, (pt[1] + pt[3]) * 0.5
                    if math.hypot(pcx - cx, pcy - cy) < 0.08:
                        pads_by_net[nm][idx_p] = (tx - 0.10, ty - 0.10, tx + 0.10, ty + 0.10, pt[4], False)
                        fine_escapes += 1
                        break
        # Immediately upgrade all parallel escape stubs on this IC to FULL DRC-safe halo before foreign routing!
        for nid_e, seg_build, seg_safe in fp_stubs:
            stamp_net_geometry(lib, grid, nid_e, [seg_build], [], -1)
            stamp_net_geometry(lib, grid, nid_e, [seg_safe], [], 1)
    for nm_es, seg_es, w_es in emitted_escape_stubs:
        add_board_tracks_vias(board, net_objs[nm_es], [seg_es], [], w_es)

    # PRE-STITCH ALL GND SMD PADS BEFORE SIGNAL A*! (Eliminates 44 + 5 boxed-in GND pads!)
    gnd_pre_stitched = 0
    for px1, py1, px2, py2, pmask, _jp in pads_by_net.get("GND", []):
        if pmask == 0x3F:
            continue
        cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
        if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in gnd_anchors):
            continue
        li = 0 if (pmask & 1) else 5
        icx, icy = int(round(cx / CELL)), int(round(cy / CELL))
        placed = False
        if lib.grid_query_cell(grid, li, icx, icy, gnd_nid, 1):
            seg = [(li, cx, cy, icx * CELL, icy * CELL, 0.215, 0.40)] if math.hypot(cx - icx * CELL, cy - icy * CELL) > 0.02 else []
            via = [(icx * CELL, icy * CELL, 0.40, 0.58)]
            add_board_tracks_vias(board, gnd_nobj, seg, via, 0.127)
            stamp_net_geometry(lib, grid, gnd_nid, seg, via, 1)
            gnd_anchors.append((icx * CELL, icy * CELL))
            all_via_centers.append((icx * CELL, icy * CELL))
            gnd_pre_stitched += 1
            placed = True
        if not placed:
            for ax, ay in sorted(gnd_anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:8]:
                d_a = math.hypot(cx - ax, cy - ay)
                if d_a > 1.25:
                    break
                if lib.grid_query_seg_ok(grid, li, cx, cy, ax, ay, 0.05, CELL, gnd_nid):
                    seg = [(li, cx, cy, ax, ay, 0.215, 0.40)]
                    add_board_tracks_vias(board, gnd_nobj, seg, [], 0.127)
                    stamp_net_geometry(lib, grid, gnd_nid, seg, [], 1)
                    gnd_anchors.append((cx, cy))
                    gnd_pre_stitched += 1
                    placed = True
                    break
        if not placed:
            rad_start = 12 if min(px2 - px1, py2 - py1) <= 0.32 else 3
            for rad in range(rad_start, 42, 2):
                for deg in range(0, 360, 20):
                    nx = icx + int(round(rad * math.cos(math.radians(deg))))
                    ny = icy + int(round(rad * math.sin(math.radians(deg))))
                    if lib.grid_query_cell(grid, li, nx, ny, gnd_nid, 1) and lib.grid_query_seg_ok(grid, li, cx, cy, nx * CELL, ny * CELL, 0.05, CELL, gnd_nid):
                        seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.160, 0.40)]
                        via = [(nx * CELL, ny * CELL, 0.42, 0.58)]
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
            # A* fallback on outer layer so tight QFN/MCU GND pads always connect
            near_a = sorted(gnd_anchors, key=lambda a: math.hypot(a[0] - cx, a[1] - cy))[:20]
            out_lg = (ctypes.c_int32 * 4096)()
            out_xg = (ctypes.c_int32 * 4096)()
            out_yg = (ctypes.c_int32 * 4096)()
            lc_g = (ctypes.c_int32 * 6)(*[10 if i == li else 0 for i in range(6)])
            sla = (ctypes.c_int32 * 1)(li)
            sxa = (ctypes.c_int32 * 1)(icx)
            sya = (ctypes.c_int32 * 1)(icy)
            gla = (ctypes.c_int32 * len(near_a))(*([li] * len(near_a)))
            gxa = (ctypes.c_int32 * len(near_a))(*[int(round(a[0] / CELL)) for a in near_a])
            gya = (ctypes.c_int32 * len(near_a))(*[int(round(a[1] / CELL)) for a in near_a])
            plen_g = lib.astar_route(
                grid, gnd_nid, sla, sxa, sya, 1, gla, gxa, gya, len(near_a),
                lc_g, 100, 0, icx - 80, icy - 80, icx + 80, icy + 80, 150000,
                out_lg, out_xg, out_yg, 4096,
            )
            if plen_g > 0:
                pls_g = [out_lg[k] for k in range(plen_g)]
                pxs_g = [out_xg[k] for k in range(plen_g)]
                pys_g = [out_yg[k] for k in range(plen_g)]
                esegs_g, evias_g = path_to_segs_and_vias(pls_g, pxs_g, pys_g, 0.215, 0.40)
                esegs_g = add_pad_snap_segs(esegs_g, pls_g, pxs_g, pys_g, (px1, py1, px2, py2, pmask, _jp), None, 0.215, 0.40)
                add_board_tracks_vias(board, gnd_nobj, esegs_g, evias_g, 0.127)
                stamp_net_geometry(lib, grid, gnd_nid, esegs_g, evias_g, 1)
                gnd_anchors.append((cx, cy))
                gnd_pre_stitched += 1

    # Pre-stitch non-GND plane-net pads inside their power islands BEFORE signal A*!
    pwr_plane_zones = (
        [
            ("+5V0_M0", [(67.0, 8.0, 142.0, 25.5)]),
            ("+5V0_M1", [(153.0, 8.0, 228.0, 25.5)]),
            ("+0V95_SW", [(40.0, 63.0, 50.0, 73.0)]),
            ("+1V8_SW", [(37.5, 60.5, 52.5, 75.5)]),
            ("+3V3_CLK_A", [(52.0, 48.0, 63.5, 58.0)]),
            ("+12V_AUX_A", [(88.0, 65.0, 290.0, 86.0), (263.0, 46.0, 290.0, 67.0), (280.0, 34.5, 290.0, 67.0), (88.0, 1.5, 236.0, 8.2), (228.0, 8.2, 262.0, 26.0), (250.0, 26.0, 290.0, 46.0)]),
            ("+12V_AUX_B", [(291.5, 16.0, 302.0, 42.0), (265.0, 2.0, 302.0, 16.0)]),
            ("+12V_SLOT", [(40.0, 79.5, 56.0, 95.5)]),
        ]
        if is_pcb_a
        else [
            ("+5V0_M2", [(166.0, 8.0, 241.0, 25.5)]),
            ("+5V0_M3", [(80.0, 8.0, 155.0, 25.5)]),
            ("+3V3_CLK_B", [(52.5, 20.5, 64.5, 30.5)]),
            ("+12V_AUX_B", [(2.0, 52.0, 217.0, 82.0), (234.5, 8.2, 243.5, 82.0), (158.0, 1.5, 243.5, 8.2)]),
        ]
    )
    plane_stitched_pads: dict[str, set[int]] = collections.defaultdict(set)
    for znet, zrects in pwr_plane_zones:
        if znet not in net_id_map:
            continue
        znid = net_id_map[znet]
        znobj = net_objs[znet]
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
            icx, icy = int(round(cx / CELL)), int(round(cy / CELL))
            if lib.grid_query_cell(grid, li, icx, icy, znid, 1):
                via = [(icx * CELL, icy * CELL, 0.42, 0.58)]
                seg = [(li, cx, cy, icx * CELL, icy * CELL, 0.160, 0.40)] if math.hypot(cx - icx * CELL, cy - icy * CELL) > 0.02 else []
                add_board_tracks_vias(board, znobj, seg, via, 0.102)
                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                pre_vias[znet].extend(via)
                anchors.append((icx * CELL, icy * CELL))
                plane_stitched_pads[znet].add(pidx)
            else:
                placed_ps = False
                for ax, ay in sorted(anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:8]:
                    if math.hypot(cx - ax, cy - ay) > 1.25:
                        break
                    if lib.grid_query_seg_ok(grid, li, cx, cy, ax, ay, 0.0, CELL, znid):
                        seg = [(li, cx, cy, ax, ay, 0.160, 0.40)]
                        add_board_tracks_vias(board, znobj, seg, [], 0.102)
                        stamp_net_geometry(lib, grid, znid, seg, [], 1)
                        anchors.append((cx, cy))
                        plane_stitched_pads[znet].add(pidx)
                        placed_ps = True
                        break
                if not placed_ps:
                    rad_start_p = 12 if min(px2 - px1, py2 - py1) <= 0.32 else 3
                    for rad in range(rad_start_p, 28, 2):
                        for deg in range(0, 360, 20):
                            nx = icx + int(round(rad * math.cos(math.radians(deg))))
                            ny = icy + int(round(rad * math.sin(math.radians(deg))))
                            if lib.grid_query_cell(grid, li, nx, ny, znid, 1) and lib.grid_query_seg_ok(grid, li, cx, cy, nx * CELL, ny * CELL, 0.0, CELL, znid):
                                seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.160, 0.40)]
                                via = [(nx * CELL, ny * CELL, 0.42, 0.58)]
                                add_board_tracks_vias(board, znobj, seg, via, 0.102)
                                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                                pre_vias[znet].extend(via)
                                anchors.append((nx * CELL, ny * CELL))
                                plane_stitched_pads[znet].add(pidx)
                                placed_ps = True
                                break
                        if placed_ps:
                            break

    # 3. Route coupled high-speed differential pairs FIRST!
    routed_data: dict[str, tuple[list, list, float]] = {}
    paired_ok = 0
    twin_gnd_cnt = 0
    pair_fallback: list[str] = []
    routed_pair_nets: set[str] = set()
    twin_gnd_vias_all: list = []

    diff_pairs = find_diff_pairs(pads_by_net, set(u_sw_pofv_vias.keys()))
    pair_partner: dict[str, str] = {}
    routed_pair_via_lists: list[tuple[list, list]] = []
    for p_nm, n_nm in diff_pairs:
        pair_partner[p_nm] = n_nm
        pair_partner[n_nm] = p_nm
        ok, sp, vp, sn, vn, _tgv = try_route_groove_pair(
            lib, grid, p_nm, n_nm, net_id_map[p_nm], net_id_map[n_nm],
            pads_by_net[p_nm], pads_by_net[n_nm], gnd_nid, gw, gh,
        )
        if ok:
            w_tr = net_class_info(p_nm)[1]
            routed_data[p_nm] = (sp, vp, w_tr)
            routed_data[n_nm] = (sn, vn, w_tr)
            routed_pair_nets.add(p_nm)
            routed_pair_nets.add(n_nm)
            routed_pair_via_lists.append((vp, vn))
            paired_ok += 1
        else:
            pair_fallback.append(p_nm)

    # Step 3b: Deferred twin GND return vias around matching P/N via transitions (after ALL pairs finished!)
    for vias_p, vias_n in routed_pair_via_lists:
        for px, py, _, _ in vias_p:
            if not vias_n:
                break
            nx, ny = min(((vx, vy) for vx, vy, _, _ in vias_n), key=lambda q: math.hypot(q[0] - px, q[1] - py))
            dl = math.hypot(px - nx, py - ny)
            if dl < 1e-4 or dl > 3.0:
                continue
            ux, uy = (px - nx) / dl, (py - ny) / dl
            for base_x, base_y, sdir in ((px, py, 1.0), (nx, ny, -1.0)):
                for step in (0.65, 0.75, 0.85):
                    gx_mm = round((base_x + ux * sdir * step) / CELL) * CELL
                    gy_mm = round((base_y + uy * sdir * step) / CELL) * CELL
                    igx, igy = int(round(gx_mm / CELL)), int(round(gy_mm / CELL))
                    if lib.grid_query_cell(grid, 0, igx, igy, gnd_nid, 1) and all(lib.grid_query_cell(grid, li, igx, igy, gnd_nid, 0) for li in range(6)):
                        gv = (gx_mm, gy_mm, 0.40, 0.58)
                        stamp_net_geometry(lib, grid, gnd_nid, [], [gv], 1)
                        twin_gnd_vias_all.append(gv)
                        twin_gnd_cnt += 1
                        break

    if twin_gnd_vias_all:
        add_board_tracks_vias(board, gnd_nobj, [], twin_gnd_vias_all, 0.127)

    # 4. Route remaining single-ended / multi-pin / fallback nets in priority order
    # Prioritize U_SW single-ended nets (on L8!) and local bootstrap nets before general control nets wall off U_SW!
    to_route = []
    for nm, plist in pads_by_net.items():
        if nm == "GND" or len(plist) < 2 or nm in routed_pair_nets:
            continue
        prio, w_tr, lcosts, th, vh = net_profile(nm)
        if nm in u_sw_pofv_vias and prio >= 4:
            prio = 3
            lcosts = [22, 16, 45, 55, 0, 10]
        elif nm.startswith("BST_"):
            prio = 3
        to_route.append((prio, len(plist), nm, w_tr, lcosts, th, vh))
    to_route.sort()

    out_l = (ctypes.c_int32 * 16384)()
    out_x = (ctypes.c_int32 * 16384)()
    out_y = (ctypes.c_int32 * 16384)()

    def route_single_net(nm: str, w_tr: float, lcosts: list[int], th: float, vh: float,
                         relaxed: bool = False, allow_ov: bool = False, via_cost_ov: int | None = None) -> tuple[bool, list, list, set[int]]:
        nid = net_id_map[nm]
        plist = pads_by_net[nm]
        pb = [(s[0], s[1], s[2], s[3], s[4]) for s in pre_segs.get(nm, [])]
        groups = is_already_connected_by_prebus(plist, pb) if pb else list(range(len(plist)))
        stitched = plane_stitched_pads.get(nm, set())
        if stitched:
            first_st = next(iter(stitched))
            st_grp = groups[first_st]
            for idx_s in stitched:
                og = groups[idx_s]
                if og != st_grp:
                    groups = [st_grp if g == og else g for g in groups]

        by_grp: dict[int, list[int]] = collections.defaultdict(list)
        for i, grp in enumerate(groups):
            by_grp[grp].append(i)
        if len(by_grp) < 2:
            return True, [], [], set()

        lc_arr = (ctypes.c_int32 * 6)(*lcosts)
        gx1, gy1, gx2, gy2 = 0, 0, gw - 1, gh - 1
        if is_pcb_a:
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
            pcx, pcy = (pp[0] + pp[2]) * 0.5, ((pp[1] + min(pp[3], 105.6)) * 0.5 if pp[5] else (pp[1] + pp[3]) * 0.5)
            cl, cx, cy = collect_pad_candidates(lib, grid, nid, pp, lcosts, allow_ov)
            for l0, x0, y0 in zip(cl[:6], cx[:6], cy[:6]):
                connected_pts.append((l0, x0, y0))
                pt_to_pad_center[(l0, x0, y0)] = (pcx, pcy)
        if nm in pre_vias:
            for vx, vy, _, _ in pre_vias[nm]:
                ivx, ivy = int(round(vx / CELL)), int(round(vy / CELL))
                for li in range(6):
                    if lcosts[li] > 0:
                        connected_pts.append((li, ivx, ivy))

        remaining_grps = [gk for gk in by_grp if gk != seed_grp]
        all_segs, all_vias = [], []
        blockers: set[int] = set()
        ok_all = True
        prio_n = net_class_info(nm)[0]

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
            plen = lib.astar_route(
                grid, nid, sla, sxa, sya, len(sl), gla, gxa, gya, len(gl),
                lc_arr, vc_use, 1 if allow_ov else 0, bx1, by1, bx2, by2,
                400000 if not relaxed else 800000, out_l, out_x, out_y, 16384,
            )
            if plen <= 0 and not relaxed:
                plen = lib.astar_route(
                    grid, nid, sla, sxa, sya, len(sl), gla, gxa, gya, len(gl),
                    lc_arr, 25, 1 if allow_ov else 0, gx1, gy1, gx2, gy2, 800000,
                    out_l, out_x, out_y, 16384,
                )
            if plen <= 0:
                ok_all = False
                continue
            pls = [out_l[k] for k in range(plen)]
            pxs = [out_x[k] for k in range(plen)]
            pys = [out_y[k] for k in range(plen)]
            if allow_ov:
                for k in range(plen):
                    o = lib.grid_query_owner(grid, pls[k], pxs[k], pys[k], 0)
                    if o > 0 and o != nid and id_to_net[o] != "GND":
                        blockers.add(o)
                    if k + 1 < plen and pls[k] != pls[k + 1]:
                        vo = lib.grid_query_owner(grid, pls[k], pxs[k], pys[k], 1)
                        if vo > 0 and vo != nid and id_to_net[vo] != "GND":
                            blockers.add(vo)
                return False, [], [], blockers
            esegs, evias = path_to_segs_and_vias(pls, pxs, pys, th, vh)
            end_c = pt_to_pad_center.get((pls[-1], pxs[-1], pys[-1]))
            esegs = add_pad_snap_segs(esegs, pls, pxs, pys, plist[ia], None, th, vh, end_center=end_c)
            if prio_n == 2:
                esegs = [(li, x1, y1, x2, y2, 0.37 if li == 1 else th, vh) for (li, x1, y1, x2, y2, _, _) in esegs]
            stamp_net_geometry(lib, grid, nid, esegs, evias, 1)
            if prio_n == 1:
                for _li, x1, y1, x2, y2, _, _ in esegs:
                    if _li == 4:
                        lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)
            for vx, vy, _, _ in evias:
                all_via_centers.append((vx, vy))
                ivx, ivy = int(round(vx / CELL)), int(round(vy / CELL))
                for li in range(6):
                    if lcosts[li] > 0:
                        connected_pts.append((li, ivx, ivy))
            step_s = max(1, plen // 8)
            for k in range(0, plen, step_s):
                connected_pts.append((pls[k], pxs[k], pys[k]))
            for pidx in by_grp[tgk]:
                pp = plist[pidx]
                pcx, pcy = (pp[0] + pp[2]) * 0.5, ((pp[1] + min(pp[3], 105.6)) * 0.5 if pp[5] else (pp[1] + pp[3]) * 0.5)
                cl, cx, cy = collect_pad_candidates(lib, grid, nid, pp, lcosts, allow_ov)
                for l0, x0, y0 in zip(cl[:4], cx[:4], cy[:4]):
                    connected_pts.append((l0, x0, y0))
                    pt_to_pad_center[(l0, x0, y0)] = (pcx, pcy)
            all_segs.extend(esegs)
            all_vias.extend(evias)
        return ok_all, all_segs, all_vias, blockers

    failed = []
    for prio, _np, nm, w_tr, lcosts, th, vh in to_route:
        ok, segs, vias, _blk = route_single_net(nm, w_tr, lcosts, th, vh)
        routed_data[nm] = (segs, vias, w_tr)
        if not ok:
            failed.append((prio, nm, w_tr, lcosts, th, vh))

    # Rip-up-and-retry (6 rounds; up to 16 blockers; narrow prio>=4 power/ctrl to 0.102 mm if stuck!)
    for rnd in range(6):
        next_failed = []
        for prio, nm, w_tr, lcosts, th, vh in failed:
            ps, pv, _pw = routed_data.pop(nm)
            stamp_net_geometry(lib, grid, net_id_map[nm], ps, pv, -1)
            # Keep impedance-controlled nets off L4/L5/L6 (except AXLink on L6)!
            if prio == 1:
                rlc = [30, 0, 0, 0, 10, 30] if rnd < 2 else [25, 25, 0, 0, 10, 25]
            elif prio in (2, 3, 5):
                rlc = [25, 10, 0, 0, 0, 25]
            elif nm in SW_POWER_NODES:
                rlc = [10, 0, 0, 0, 0, 0]
            elif rnd >= 1 and prio >= 4:
                rlc = [14, 18, 25, 30, 0, 14]
            else:
                rlc = [max(10, c) if i != 4 else 0 for i, c in enumerate(lcosts)]
            w_try = 0.102 if (rnd >= 2 and w_tr > 0.102 and nm not in SW_POWER_NODES and prio >= 4) else (0.127 if (rnd >= 2 and w_tr > 0.15 and nm not in SW_POWER_NODES) else w_tr)
            th_try = 0.210 if (rnd >= 2 and prio >= 4 and w_try == 0.102) else th
            vc_try = 25 if rnd >= 2 else None
            ok, segs, vias, _ = route_single_net(nm, w_try, rlc, th_try, vh, relaxed=True, via_cost_ov=vc_try)
            if ok:
                routed_data[nm] = (segs, vias, w_try)
                continue
            stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, -1)
            _, _, _, blk_ids = route_single_net(nm, w_try, rlc, th_try, vh, relaxed=True, allow_ov=True, via_cost_ov=vc_try)
            max_rip = 16 if rnd >= 4 else 12
            if rnd >= 4:
                ripped = [
                    id_to_net[b] for b in sorted(blk_ids)
                    if id_to_net[b] in routed_data and (id_to_net[b] not in routed_pair_nets or net_class_info(id_to_net[b])[0] >= 3)
                ][:max_rip]
                # Keep diff-pair partners together if ripped
                exp_r = []
                for rnm in ripped:
                    if rnm not in exp_r:
                        exp_r.append(rnm)
                    if rnm in routed_pair_nets and rnm in pair_partner and pair_partner[rnm] in routed_data and pair_partner[rnm] not in exp_r:
                        exp_r.append(pair_partner[rnm])
                ripped = exp_r
            else:
                ripped = [id_to_net[b] for b in sorted(blk_ids) if id_to_net[b] in routed_data and id_to_net[b] not in routed_pair_nets][:max_rip]
            if not ripped:
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_try)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
                continue
            saved = {}
            for rnm in ripped:
                rs, rv, rw = routed_data.pop(rnm)
                saved[rnm] = (rs, rv, rw)
                stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, -1)
            ok_main, ms, mv, _ = route_single_net(nm, w_try, rlc, th_try, vh, relaxed=True, via_cost_ov=vc_try)
            if not ok_main:
                stamp_net_geometry(lib, grid, net_id_map[nm], ms, mv, -1)
                for rnm, (rs, rv, rw) in saved.items():
                    stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, 1)
                    routed_data[rnm] = (rs, rv, rw)
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_try)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
                continue
            routed_data[nm] = (ms, mv, w_try)
            re_done: set[str] = set()
            for rnm in ripped:
                if rnm in re_done:
                    continue
                if rnm in routed_pair_nets and rnm in pair_partner and pair_partner[rnm] in saved and pair_partner[rnm] not in re_done:
                    ptn = pair_partner[rnm]
                    p_a_n, p_b_n = (rnm, ptn) if (rnm.endswith("_P") or rnm.endswith("_DP")) else (ptn, rnm)
                    ok_gp, gsp, gvp, gsn, gvn, _ = try_route_groove_pair(
                        lib, grid, p_a_n, p_b_n, net_id_map[p_a_n], net_id_map[p_b_n],
                        pads_by_net[p_a_n], pads_by_net[p_b_n], gnd_nid, gw, gh,
                    )
                    if ok_gp:
                        rw_p = net_class_info(p_a_n)[1]
                        routed_data[p_a_n] = (gsp, gvp, rw_p)
                        routed_data[p_b_n] = (gsn, gvn, rw_p)
                        re_done.add(p_a_n)
                        re_done.add(p_b_n)
                        continue
                    routed_pair_nets.discard(p_a_n)
                    routed_pair_nets.discard(p_b_n)
                rp, rw_t, rlc_t, rth_t, rvh_t = net_profile(rnm)
                ok_r, rs2, rv2, _ = route_single_net(rnm, rw_t, rlc_t, rth_t, rvh_t, relaxed=True)
                routed_data[rnm] = (rs2, rv2, rw_t)
                re_done.add(rnm)
                if not ok_r:
                    next_failed.append((rp, rnm, rw_t, rlc_t, rth_t, rvh_t))
        failed = next_failed
        if not failed:
            break
    still_failed = sorted({nm for _, nm, *_ in failed})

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
                extra_vias.append((vx, vy, 0.42, 0.58))
                if near_inner:
                    dmin, lmin, ex, ey = min(near_inner)
                    if 0.02 < dmin < 0.90:
                        snap_segs.append((lmin, vx, vy, ex, ey, 0.22, 0.40))
        add_board_tracks_vias(board, net_objs[nm], segs + snap_segs, vias + extra_vias, w_tr)
        total_segs += len(segs) + len(snap_segs)
        total_vias += len(vias) + len(extra_vias)

    # 5. Trim & split T-junctions before zone fill
    n_splits, n_trimmed = trim_and_split_tracks(board)

    # 6. Add unified 8L copper zones & fill natively
    build_pcbs.add_board_zones(board, edge_pts, net_objs, is_pcb_a)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # 6b. Stitch 0201 reference GND patches on L3/L6 with up to 2 GND vias (or remove orphan patch -> 0 isolated_copper!)
    patch_vias = 0
    patch_removed = 0
    for z in list(board.Zones()):
        if z.GetIsRuleArea() or z.GetNetname() != "GND":
            continue
        zly = z.GetFirstLayer()
        if zly not in (pcbnew.In2_Cu, pcbnew.In5_Cu):
            continue
        bb = z.GetBoundingBox()
        zx1, zy1, zx2, zy2 = TO_MM(bb.GetLeft()), TO_MM(bb.GetTop()), TO_MM(bb.GetRight()), TO_MM(bb.GetBottom())
        # Count existing GND vias inside patch fill
        hits = 0
        for vx, vy in gnd_anchors:
            if zx1 <= vx <= zx2 and zy1 <= vy <= zy2 and z.HitTestFilledArea(zly, pcbnew.VECTOR2I(MM(vx), MM(vy)), 0):
                hits += 1
        if hits < 2:
            # Sample grid points inside patch (edges first so signals exiting center stay clear)
            step = 0.4
            ys_p = []
            yy = zy1 + 0.35
            while yy <= zy2 - 0.35:
                ys_p.append(yy)
                yy += step
            xs_p = []
            xx = zx1 + 0.35
            while xx <= zx2 - 0.35:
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
                    ix, iy = int(round(px / CELL)), int(round(py / CELL))
                    if lib.grid_query_cell(grid, 0, ix, iy, gnd_nid, 1) and all(lib.grid_query_cell(grid, li, ix, iy, gnd_nid, 0) for li in range(6)):
                        add_board_tracks_vias(board, gnd_nobj, [], [(ix * CELL, iy * CELL, 0, 0)], 0.127)
                        stamp_net_geometry(lib, grid, gnd_nid, [], [(ix * CELL, iy * CELL, 0.40, 0.58)], 1)
                        gnd_anchors.append((ix * CELL, iy * CELL))
                        hits += 1
                        patch_vias += 1
        if hits == 0:
            board.Remove(z)
            patch_removed += 1
    if patch_vias or patch_removed:
        filler.Fill(board.Zones())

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
        for px1, py1, px2, py2, pmask, _jp in pads_by_net.get(znet, []):
            if pmask == 0x3F:
                continue
            cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
            if not any(rx1 + 0.4 <= cx <= rx2 - 0.4 and ry1 + 0.4 <= cy <= ry2 - 0.4 for rx1, ry1, rx2, ry2 in zrects):
                continue
            if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in anchors):
                continue
            li = 0 if (pmask & 1) else 5
            icx, icy = int(round(cx / CELL)), int(round(cy / CELL))
            placed = False
            if lib.grid_query_cell(grid, li, icx, icy, znid, 1):
                seg = [(li, cx, cy, icx * CELL, icy * CELL, 0.21, 0.38)] if math.hypot(cx - icx * CELL, cy - icy * CELL) > 0.02 else []
                via = [(icx * CELL, icy * CELL, 0.40, 0.60)]
                add_board_tracks_vias(board, znobj, seg, via, 0.127)
                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                anchors.append((icx * CELL, icy * CELL))
                late_stitched += 1
                placed = True
            else:
                for ax, ay in sorted(anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:10]:
                    if math.hypot(cx - ax, cy - ay) > 1.3:
                        break
                    if lib.grid_query_seg_ok(grid, li, cx, cy, ax, ay, 0.15, CELL, znid):
                        seg = [(li, cx, cy, ax, ay, 0.21, 0.38)]
                        add_board_tracks_vias(board, znobj, seg, [], 0.127)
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
                            seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.22, 0.39)]
                            via = [(nx * CELL, ny * CELL, 0.40, 0.60)]
                            add_board_tracks_vias(board, znobj, seg, via, 0.127)
                            stamp_net_geometry(lib, grid, znid, seg, via, 1)
                            anchors.append((nx * CELL, ny * CELL))
                            late_stitched += 1
                            placed = True
                            break
                    if placed:
                        break

    # 8. 4-edge dual-row staggered 2.5 mm perimeter GND fence + <= 5.0 mm interior GND grid!
    fence_added = 0

    def try_drop_gnd_via(vx: float, vy: float) -> bool:
        nonlocal fence_added
        if not is_pcb_a and vx < 34.5 and vy < 52.5:
            return False
        if is_pcb_a and vy > 96.5 and 44.0 <= vx <= 146.5:
            return False
        if is_pcb_a and vx < 12.5 and vy < 58.5:
            return False  # keep J_USBC CHASSIS_GND bridge solid
        if is_pcb_a and 273.0 <= vx <= 283.0 and 42.5 <= vy <= 46.0:
            return False  # keep J_FAN body clear
        ix, iy = int(round(vx / CELL)), int(round(vy / CELL))
        if lib.grid_query_cell(grid, 0, ix, iy, gnd_nid, 1) and all(lib.grid_query_cell(grid, li, ix, iy, gnd_nid, 0) for li in range(6)):
            add_board_tracks_vias(board, gnd_nobj, [], [(ix * CELL, iy * CELL, 0, 0)], 0.15)
            stamp_net_geometry(lib, grid, gnd_nid, [], [(ix * CELL, iy * CELL, 0.40, 0.58)], 1)
            fence_added += 1
            return True
        return False

    min_x = min(p[0] for p in edge_pts)
    max_x = max(p[0] for p in edge_pts)
    max_y = max(p[1] for p in edge_pts)
    # N & S edges (dual-row staggered 2.5 mm!)
    x = min_x + 2.0
    row_i = 0
    while x < max_x - 2.0:
        try_drop_gnd_via(x, 1.3)
        skip_n_r2 = (is_pcb_a and 87.5 <= x + 1.25 <= 263.0) or ((not is_pcb_a) and 157.5 <= x + 1.25 <= 244.0)
        if not skip_n_r2:
            try_drop_gnd_via(x + 1.25, 2.6)
        if not is_pcb_a:
            try_drop_gnd_via(x, max_y - 1.3)
            try_drop_gnd_via(x + 1.25, max_y - 2.6)
        elif x < 42.0 or x > 147.0:
            try_drop_gnd_via(x, 97.10)
            try_drop_gnd_via(x + 1.25, 95.80)
        x += 2.5
        row_i += 1
    # W & E edges (dual-row staggered 2.5 mm!)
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

    # Interior GND grid (5.0 mm nominal; 2.5 mm dense ring along L4/L5 power boundaries!)
    gy = 5.0
    while gy < max_y - 4.0:
        gx = 5.0
        while gx < max_x - 4.0:
            near_split = (24.0 <= gy <= 28.0) or (62.0 <= gy <= 66.0)
            if is_pcb_a:
                # Stay out of L1 CHASSIS_GND island [1..48, 4..34.5] and J_SFP01/J_USBC shell!
                if gx < 49.0 and gy < 35.5:
                    gx += 5.0
                    continue
            try_drop_gnd_via(gx, gy)
            if near_split:
                try_drop_gnd_via(gx + 2.5, gy)
            gx += 5.0
        gy += 5.0

    # 9. L5 <-> L8 +12V_AUX & L1 <-> L8 high-current 0.60/0.30 mm power stitch vias
    # (Skip li in (3, 5) in grid_query_cell because L5 & L8 feeders are stamped HARD(net_id=0) to block foreign tracks!)
    aux_name = "+12V_AUX_A" if is_pcb_a else "+12V_AUX_B"
    aux_stitch = 0

    def try_aux_via(net_nm: str, vx: float, vy: float) -> bool:
        nonlocal aux_stitch
        nid_a = net_id_map[net_nm]
        ix, iy = int(round(vx / CELL)), int(round(vy / CELL))
        if lib.grid_query_cell(grid, 0, ix, iy, nid_a, 1) and all(lib.grid_query_cell(grid, li, ix, iy, nid_a, 0) for li in (0, 1, 2, 4)):
            add_board_tracks_vias(board, net_objs[net_nm], [], [(ix * CELL, iy * CELL, 0, 0)], 0.15, via_d_mm=0.60, via_dr_mm=0.30)
            stamp_net_geometry(lib, grid, nid_a, [], [(ix * CELL, iy * CELL, 0.54, 0.74)], 1)
            aux_stitch += 1
            return True
        return False

    if aux_name in net_id_map:
        def aux_in_bus(vx: float, vy: float) -> bool:
            if is_pcb_a:
                return (90.0 <= vx <= 288.0 and 67.0 <= vy <= 85.0) or (264.0 <= vx <= 289.0 and 47.0 <= vy <= 67.0) or (281.0 <= vx <= 289.0 and 36.0 <= vy <= 47.0)
            return (7.0 <= vx <= 215.0 and 56.0 <= vy <= 80.0)
        xs = list(range(92, 288, 12)) if is_pcb_a else list(range(10, 214, 12))
        ys_a = [71.0, 76.0, 81.0] if is_pcb_a else [60.0, 68.0, 76.0]
        for sx in xs:
            for sy in ys_a:
                if aux_in_bus(float(sx), sy):
                    try_aux_via(aux_name, float(sx), sy)
        if is_pcb_a:
            # Eastern feeder riser vias (L5<->L8, including J_M2_0..J_M2_1 corridor X=265..270!) + L1<->L8 at U_EFUSE_A/B pours
            for ry in range(48, 66, 4):
                for rx in (265.5, 267.5, 269.5, 283.0, 285.0, 287.0):
                    if aux_in_bus(rx, float(ry)):
                        try_aux_via(aux_name, rx, float(ry))
            for ry in range(38, 48, 4):
                for rx in (283.0, 285.0, 287.0):
                    if aux_in_bus(rx, float(ry)):
                        try_aux_via(aux_name, rx, float(ry))
            for rx in (282.5, 284.5, 286.5, 288.0):
                for ry in (36.8, 38.6, 40.4):
                    try_aux_via(aux_name, rx, ry)
            if "+12V_AUX_B" in net_id_map:
                for rx in (293.0, 295.0, 297.0, 299.0):
                    for ry in (36.8, 38.6, 40.4):
                        try_aux_via("+12V_AUX_B", rx, ry)

    # Re-fill all 8 copper zones natively after final stitch vias
    filler.Fill(board.Zones())

    # 10. Prune any dangling power/signal/GND via (outside pads) touching <= 1 copper layer
    pruned_vias = 0
    for tr in list(board.GetTracks()):
        if not isinstance(tr, pcbnew.PCB_VIA):
            continue
        nm = tr.GetNetname()
        vp = tr.GetPosition()
        vx, vy = TO_MM(vp.x), TO_MM(vp.y)
        layers_hit = set()
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() != nm:
                    continue
                x1, y1, x2, y2 = pad_rect_mm(p)
                if x1 - 0.15 <= vx <= x2 + 0.15 and y1 - 0.15 <= vy <= y2 + 0.15:
                    for ly in ROUTE_LAYERS:
                        if p.GetLayerSet().Contains(ly):
                            layers_hit.add(ly)
        if nm == "GND" and layers_hit:
            continue  # keep GND via-in-pad
        for t2 in board.GetTracks():
            if isinstance(t2, pcbnew.PCB_VIA) or t2.GetNetname() != nm:
                continue
            if math.hypot(TO_MM(t2.GetStart().x) - vx, TO_MM(t2.GetStart().y) - vy) < 0.15 or math.hypot(TO_MM(t2.GetEnd().x) - vx, TO_MM(t2.GetEnd().y) - vy) < 0.15:
                layers_hit.add(t2.GetLayer())
        for z in board.Zones():
            if not z.GetIsRuleArea() and z.GetNetname() == nm:
                zly = z.GetFirstLayer()
                if z.HitTestFilledArea(zly, vp, 0):
                    layers_hit.add(zly)
        if len(layers_hit) < 2:
            board.Remove(tr)
            pruned_vias += 1
    s2, t2 = trim_and_split_tracks(board)
    n_splits += s2
    n_trimmed += t2
    if pruned_vias or s2 or t2:
        filler.Fill(board.Zones())
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.SaveBoard(str(pcb_path), board)
    lib.grid_destroy(grid)

    def cnt_l(ly):
        return sum(1 for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == ly)

    return {
        "board": proj_name,
        "routed_nets": len(routed_data),
        "failed_nets": still_failed,
        "diff_pairs_coupled": f"{paired_ok}/{len(diff_pairs)}",
        "diff_pair_fallbacks": pair_fallback,
        "twin_gnd_return_vias": twin_gnd_cnt,
        "gnd_pre_stitched": gnd_pre_stitched,
        "late_stitched": late_stitched,
        "splits": n_splits,
        "trimmed": n_trimmed,
        "fence_and_grid_vias": fence_added,
        "patch_vias": patch_vias,
        "patch_removed": patch_removed,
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
