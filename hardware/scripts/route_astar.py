#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fast 0.10 mm 6-layer obstacle-avoiding C++17 A* router & 8-layer plane pourer for TorusCore-A4 Rev. 1.4.

Routes all non-GND nets across [F.Cu, L3(In2), L4(In3), L5(In4), L6(In5), B.Cu] with zero tracks
on solid GND planes L2(In1) & L7(In6). Enforces:
- L6 (In5.Cu) reserved EXCLUSIVELY for 32 GT/s NC_AXLINK_32G (eliminates cross-class guard violations)
- L3 (In2.Cu) preferred for NC_SFP_10G_100D (100 Ohm, >=0.254 mm clearance), PCIe Gen 3, 100 MHz REFCLK
- P1 +12V_AUX vs +12V_SLOT bounding-box isolation on PCB-A (X >= 80 mm vs X <= 66 mm >> 0.508 mm)
- Reversible O(1) cnt/xor ownership grids with exact Euclidean pad/track/via/edge clearance halos
- Rip-up-and-retry, collinear segment merging, deduplicated vias, 8L ZONE_FILLER, and iterative GND stitch
"""

import argparse
import collections
import ctypes
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hardware" / "scripts"))
import build_pcbs  # noqa: E402

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM

# Routable layers: L2 (In1_Cu) and L7 (In6_Cu) are NEVER routed (solid GND planes!)
ROUTE_LAYERS = [
    pcbnew.F_Cu,    # 0 -> L1
    pcbnew.In2_Cu,  # 1 -> L3 (10GBASE-R SFP+, PCIe Gen 3, 100 MHz REFCLK)
    pcbnew.In3_Cu,  # 2 -> L4 (PWR1 / ctrl)
    pcbnew.In4_Cu,  # 3 -> L5 (PWR2 / ctrl)
    pcbnew.In5_Cu,  # 4 -> L6 (EXCLUSIVELY 32 GT/s AXLink!)
    pcbnew.B_Cu,    # 5 -> L8
]
LAYER_TO_IDX = {ly: i for i, ly in enumerate(ROUTE_LAYERS)}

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
    std::vector<uint16_t> via_hard;  // reversible drill-to-drill keepout (blocks even same-net < 0.48 mm!)
    std::vector<uint32_t> stamp_mark;
    uint32_t cur_mark = 1;

    // A* scratch buffers (generation-stamped for O(visited) reset)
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

void grid_stamp_rect_batch(void* ptr, int l_mask, double x1, double y1, double x2, double y2,
                           double trk_halo, double via_halo, double cell_mm, uint16_t net_id, int op) {
    // Stamp using a single mark pass per layer/via target to prevent double-counting
    for (int l = 0; l < NL; ++l) {
        if (l_mask & (1 << l)) {
            if (trk_halo >= 0.0) grid_stamp_rect(ptr, l, x1, y1, x2, y2, trk_halo, cell_mm, net_id, 0, op);
        }
    }
    if (via_halo >= 0.0) grid_stamp_rect(ptr, 0, x1, y1, x2, y2, via_halo, cell_mm, net_id, 1, op);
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

void grid_stamp_seg(void* ptr, int l, double x1, double y1, double x2, double y2,
                    double trk_halo, double via_halo, double cell_mm, uint16_t net_id, int op) {
    Grid* g = (Grid*)ptr;
    double mh = std::max(trk_halo, via_halo);
    int ix1 = std::max(0, (int)std::floor((std::min(x1, x2) - mh) / cell_mm));
    int iy1 = std::max(0, (int)std::floor((std::min(y1, y2) - mh) / cell_mm));
    int ix2 = std::min(g->W - 1, (int)std::ceil((std::max(x1, x2) + mh) / cell_mm));
    int iy2 = std::min(g->H - 1, (int)std::ceil((std::max(y1, y2) + mh) / cell_mm));
    if (trk_halo >= 0.0) {
        g->next_mark();
        for (int y = iy1; y <= iy2; ++y) {
            double py = y * cell_mm;
            for (int x = ix1; x <= ix2; ++x) {
                double px = x * cell_mm;
                if (pt_to_seg_dist(px, py, x1, y1, x2, y2) <= trk_halo) {
                    if (op > 0) g->add_trk_cell(l, y, x, net_id);
                    else g->sub_trk_cell(l, y, x, net_id);
                }
            }
        }
    }
    if (via_halo >= 0.0) {
        g->next_mark();
        for (int y = iy1; y <= iy2; ++y) {
            double py = y * cell_mm;
            for (int x = ix1; x <= ix2; ++x) {
                double px = x * cell_mm;
                if (pt_to_seg_dist(px, py, x1, y1, x2, y2) <= via_halo) {
                    if (op > 0) g->add_via_cell(y, x, net_id);
                    else g->sub_via_cell(y, x, net_id);
                }
            }
        }
    }
}

void grid_stamp_cells(void* ptr, const int32_t* layers, const int32_t* xs, const int32_t* ys,
                      int n, double trk_halo, double via_halo, double cell_mm, uint16_t net_id, int op) {
    // Stamp entire path/vias in ONE shared mark pass per layer so overlapping halos increment cnt ONCE per path
    Grid* g = (Grid*)ptr;
    int rt = (int)std::ceil(trk_halo / cell_mm);
    int rv = (int)std::ceil(via_halo / cell_mm);
    double rt2 = (trk_halo / cell_mm) * (trk_halo / cell_mm);
    double rv2 = (via_halo / cell_mm) * (via_halo / cell_mm);
    if (trk_halo >= 0.0) {
        g->next_mark();
        for (int k = 0; k < n; ++k) {
            int l = layers[k], cx = xs[k], cy = ys[k];
            for (int dy = -rt; dy <= rt; ++dy) {
                int y = cy + dy;
                if (y < 0 || y >= g->H) continue;
                for (int dx = -rt; dx <= rt; ++dx) {
                    if (dx * dx + dy * dy <= rt2) {
                        if (op > 0) g->add_trk_cell(l, y, cx + dx, net_id);
                        else g->sub_trk_cell(l, y, cx + dx, net_id);
                    }
                }
            }
        }
    }
    if (via_halo >= 0.0) {
        g->next_mark();
        for (int k = 0; k < n; ++k) {
            int cx = xs[k], cy = ys[k];
            for (int dy = -rv; dy <= rv; ++dy) {
                int y = cy + dy;
                if (y < 0 || y >= g->H) continue;
                for (int dx = -rv; dx <= rv; ++dx) {
                    if (dx * dx + dy * dy <= rv2) {
                        if (op > 0) g->add_via_cell(y, cx + dx, net_id);
                        else g->sub_via_cell(y, cx + dx, net_id);
                    }
                }
            }
        }
    }
}

void grid_stamp_pad_sets(void* ptr, const int32_t* layers, const double* x1s, const double* y1s,
                         const double* x2s, const double* y2s, int n,
                         double trk_halo, double via_halo, double cell_mm, uint16_t net_id) {
    // Stamp all pads of a single net across all layers using ONE mark pass per target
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
    // Reversible single-mark stamping for a whole net's routed tracks & vias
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

int grid_query_cell(void* ptr, int l, int x, int y, uint16_t net_id, int is_via) {
    Grid* g = (Grid*)ptr;
    if (x < 0 || x >= g->W || y < 0 || y >= g->H) return 0;
    if (is_via) return g->via_ok(y, x, net_id) ? 1 : 0;
    return g->trk_ok(l, y, x, net_id) ? 1 : 0;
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

    // Goal centroid for fast octile heuristic
    int gcx = 0, gcy = 0;
    for (int i = 0; i < ng; ++i) { gcx += gx[i]; gcy += gy[i]; }
    gcx /= std::max(1, ng); gcy /= std::max(1, ng);

    auto heur = [&](int x, int y) -> int32_t {
        int dx = std::abs(x - gcx), dy = std::abs(y - gcy);
        int d = 10 * (dx + dy) - 6 * std::min(dx, dy);
        // 1.4x weighted A* drives long cross-board nets straight to goal (10x fewer expansions!)
        return (int32_t)((int64_t)d * min_lc * 14 / 100);
    };

    // Pack goal marker inside fast lookup (use bit via std::vector? Fast bounding box + map via goal_flag)
    std::priority_queue<PQNode, std::vector<PQNode>, std::greater<PQNode>> pq;
    // Mark goals via small hash set / linear scan when ng <= 64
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

        // 8 planar moves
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
            // Subtle alternating preferred direction keeps routing channels orderly (L1/L4/L6 H, L3/L5/L8 V)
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

        // Layer transitions (vias) - forbid second transition within 0.52 mm of an ancestor via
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
    lib.grid_stamp_seg.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_uint16, ctypes.c_int,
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
    lib.grid_query_owner.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.grid_query_owner.restype = ctypes.c_int
    lib.astar_route.argtypes = [
        ctypes.c_void_p, ctypes.c_uint16,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ]
    lib.astar_route.restype = ctypes.c_int
    return lib


def net_profile(name: str) -> tuple[int, float, list[int], float, float]:
    """Return (priority, width_mm, layer_costs[6], trk_stamp_halo, via_stamp_halo).

    Indices: 0=L1(F), 1=L3(In2), 2=L4(In3), 3=L5(In4), 4=L6(In5), 5=L8(B).
    L6 (idx 4) is EXCLUSIVELY for NC_AXLINK_32G!
    """
    if name.startswith("AX_") or name.startswith("J2_M") or name.startswith("BA_M1") or name.startswith("BB_M3"):
        return (1, 0.127, [100, 50, 60, 60, 10, 100], 0.24, 0.42)
    if (
        "SFP0_TD" in name or "SFP0_RD" in name or "SFP1_TD" in name or "SFP1_RD" in name
        or "_P3_TX" in name or "_P3_RX" in name
    ):
        return (2, 0.102, [40, 10, 32, 32, 0, 40], 0.23, 0.42)
    if (
        name.startswith("HOST_") or name.startswith("SW_UP_") or name.startswith("SW_DN")
        or name.startswith("M0_P0") or name.startswith("M1_P0") or name.startswith("J1_M2")
        or name.startswith("J1_M3") or name.startswith("M2_0_TX") or name.startswith("M2_0_RX")
        or name.startswith("M2_1_TX") or name.startswith("M2_1_RX") or "CLK" in name
        or name.startswith("XO_100M") or "J1_CLKB" in name
    ):
        return (3, 0.102, [30, 10, 70, 22, 0, 30], 0.23, 0.42)
    if name.startswith("USB"):
        return (5, 0.102, [10, 16, 70, 22, 0, 28], 0.23, 0.42)
    if name.startswith(("+", "SW_", "CHASSIS_")):
        return (4, 0.108, [12, 26, 10, 10, 0, 14], 0.25, 0.43)
    return (6, 0.102, [20, 16, 70, 12, 0, 20], 0.23, 0.42)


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


def stamp_net_geometry(lib, grid, net_id: int, segs: list[tuple[int, float, float, float, float, float, float]],
                       vias: list[tuple[float, float, float, float]], op: int) -> None:
    if not segs and not vias:
        return
    nt = len(segs)
    nv = len(vias)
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


def path_to_segs_and_vias(
    ls: list[int], xs: list[int], ys: list[int], width_mm: float, trk_halo: float, via_halo: float
) -> tuple[list[tuple[int, float, float, float, float, float, float]], list[tuple[float, float, float, float]]]:
    """Merge collinear planar segments & emit every layer-transition via (collapse only stacked same-XY)."""
    segs = []
    vias = []
    if len(ls) < 2:
        return segs, vias
    i = 0
    while i < len(ls) - 1:
        if ls[i] != ls[i + 1]:
            vx, vy = xs[i] * CELL, ys[i] * CELL
            vias.append((vx, vy, 0.43, 0.62))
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


def collect_pad_candidates(lib, grid, net_id: int, pad_info: tuple, layer_cost: list[int], allow_overlap: bool = False):
    x1, y1, x2, y2, mask, is_jpcie = pad_info
    # Restrict J_PCIE gold-finger pad entries strictly to northern end (Y <= 105.6 mm)
    if is_jpcie:
        y2 = min(y2, 105.6)
        if y2 < y1:
            y2 = y1
    cx_mm, cy_mm = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    rx_mm = max(0.05, (x2 - x1) * 0.5 - 0.10)
    ry_mm = max(0.05, (y2 - y1) * 0.5 - 0.10)
    is_pth = (mask == 0x3F)
    cx = int(round(cx_mm / CELL))
    cy = int(round(cy_mm / CELL))
    # Strictly INSIDE pad copper (inscribed ellipse for PTH/round pads so corners never miss!)
    ix1, iy1 = int(math.ceil(x1 / CELL)), int(math.ceil(y1 / CELL))
    ix2, iy2 = int(math.floor(x2 / CELL)), int(math.floor(y2 / CELL))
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
                    # Stay strictly inside inscribed circle/ellipse (r - 0.10 mm)
                    if ((x * CELL - cx_mm) / rx_mm) ** 2 + ((y * CELL - cy_mm) / ry_mm) ** 2 > 0.85:
                        continue
                if allow_overlap or lib.grid_query_cell(grid, li, x, y, net_id, 0):
                    ls.append(li); xs.append(x); ys.append(y)
    # Fallback for ultra-tight pads: allow exact center
    if not ls:
        for li in range(6):
            if (mask & (1 << li)) and layer_cost[li] > 0:
                ls.append(li); xs.append(cx); ys.append(cy)
    return ls, xs, ys


def add_pad_snap_segs(segs: list, pls: list[int], pxs: list[int], pys: list[int],
                      pad_a: tuple, pad_b: tuple | None, trk_halo: float, via_halo: float,
                      end_center: tuple[float, float] | None = None) -> list:
    """Only emit a snap segment when endpoint is NOT already strictly inside pad copper."""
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
                # Only snap when outside small neighborhood (avoids dragging across adjacent fine pins)
                if math.hypot(end_center[0] - ex, end_center[1] - ey) < 0.90:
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


def build_net_mst(pads: list[tuple]) -> list[tuple[int, int]]:
    n = len(pads)
    if n < 2:
        return []
    centers = [((p[0] + p[2]) * 0.5, (p[1] + p[3]) * 0.5) for p in pads]
    visited = {0}
    edges = []
    while len(visited) < n:
        best = None
        for i in visited:
            xi, yi = centers[i]
            for j in range(n):
                if j in visited:
                    continue
                xj, yj = centers[j]
                d = abs(xi - xj) + abs(yi - yj)
                if best is None or d < best[0]:
                    best = (d, i, j)
        edges.append((best[1], best[2]))
        visited.add(best[2])
    return edges


def add_board_tracks_vias(board: pcbnew.BOARD, net_obj: pcbnew.NETINFO_ITEM,
                          segs: list, vias: list, width_mm: float) -> None:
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
        v.SetWidth(MM(0.45))
        v.SetDrill(MM(0.20))
        v.SetPosition(pcbnew.VECTOR2I(MM(vx), MM(vy)))
        board.Add(v)


def is_already_connected_by_prebus(pad_list: list[tuple], prebus_segs: list[tuple[int, float, float, float, float]]) -> list[int]:
    """Union-Find grouping of pads already linked by prebus_vsys_5v0 segments."""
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


def route_and_pour_board(lib: ctypes.CDLL, cfg: tuple) -> dict:
    _bkey, out_dir, proj_name, w_mm, h_mm, edge_pts, _fixed, _boss, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb_path))

    gw = int(math.ceil(w_mm / CELL)) + 2
    gh = int(math.ceil(h_mm / CELL)) + 2
    grid = lib.grid_create(gw, gh)

    # 1. Hard edge keepout covering ALL cells past 0.60 mm inset up to gw*CELL / gh*CELL!
    bdr = 0.60
    gw_mm = gw * CELL + 1.0
    gh_mm = gh * CELL + 1.0
    if is_pcb_a:
        for l in range(6):
            lib.grid_stamp_rect(grid, l, 0, 0, gw_mm, bdr, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, 0, 0, bdr, gh_mm, 0.0, CELL, 0, 0, 1)
            lib.grid_stamp_rect(grid, l, w_mm - bdr, 0, gw_mm, gh_mm, 0.0, CELL, 0, 0, 1)
            # Stepped PCIe CEM x16 outline keepouts (bottom edge at Y = 98.40 mm except gold-finger tongue!)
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
        # Keep vias completely out of J_PCIE gold-finger strip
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

    # 2. Index nets (1..N) & collect pads + existing pre-routed tracks/vias
    net_objs = {str(nm): ni for nm, ni in board.GetNetsByName().items() if str(nm)}
    net_names = sorted(net_objs.keys())
    net_id_map = {nm: i + 1 for i, nm in enumerate(net_names)}
    id_to_net = {i + 1: nm for i, nm in enumerate(net_names)}

    pads_by_net: dict[str, list[tuple]] = collections.defaultdict(list)
    nc_pads: list[tuple] = []
    npth_holes = []
    pth_holes = []
    for fp in board.GetFootprints():
        is_jpcie = fp.GetReference() == "J_PCIE"
        for p in fp.Pads():
            attr = p.GetAttribute()
            if attr == pcbnew.PAD_ATTRIB_NPTH:
                pos = p.GetPosition()
                r = TO_MM(p.GetDrillSize().x) * 0.5
                npth_holes.append((TO_MM(pos.x), TO_MM(pos.y), r))
                continue
            nm = p.GetNetname()
            if attr == pcbnew.PAD_ATTRIB_PTH:
                pos = p.GetPosition()
                r = TO_MM(p.GetDrillSize().x) * 0.5
                pth_holes.append((TO_MM(pos.x), TO_MM(pos.y), r, nm))
            x1, y1, x2, y2 = pad_rect_mm(p)
            pm = pad_layer_mask(p)
            if nm and nm in net_id_map:
                pads_by_net[nm].append((x1, y1, x2, y2, pm, is_jpcie))
            else:
                # CRITICAL: <no net> / NC pads are HARD OBSTACLES for tracks & vias!
                nc_pads.append((x1, y1, x2, y2, pm))

    # Stamp NPTH holes as permanent hard obstacles
    for hx, hy, hr in npth_holes:
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.30, CELL, 0, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.45, CELL, 0, 1, 1)

    # Adaptive DRC-exact halo: 0.185 mm fine-pitch, 0.215 mm coarse pads, 0.34 mm via halo
    def stamp_adaptive_pads(plist, nid):
        fine = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) <= 0.32]
        coarse = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) > 0.32]
        for sub, th, vh in ((fine, 0.185, 0.34), (coarse, 0.215, 0.34)):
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

    # Stamp ALL net pads (one mark pass per net so overlapping same-net pads stay cnt == 1!)
    for nm, plist in pads_by_net.items():
        stamp_adaptive_pads(plist, net_id_map[nm])

    # Stamp PTH drill circles as hard hole-to-hole obstacles (0.45 mm -> min 0.25 mm drill web!)
    for hx, hy, hr, nm in pth_holes:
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
            pre_vias[nm].append((vx, vy, 0.43, 0.62))
            all_via_centers.append((vx, vy))
        else:
            li = LAYER_TO_IDX.get(tr.GetLayer())
            if li is None:
                continue
            s, e = tr.GetStart(), tr.GetEnd()
            tw = TO_MM(tr.GetWidth())
            # Tighter halo on thin 0.127 mm QFN GND tie-in traces so adjacent +3V3_CLK pins stay accessible
            h_t = tw * 0.5 + (0.15 if (nm == "GND" and tw <= 0.13) else 0.24)
            h_v = tw * 0.5 + (0.33 if (nm == "GND" and tw <= 0.13) else 0.42)
            pre_segs[nm].append((li, TO_MM(s.x), TO_MM(s.y), TO_MM(e.x), TO_MM(e.y), h_t, h_v))
    for nm in set(pre_segs) | set(pre_vias):
        stamp_net_geometry(lib, grid, net_id_map[nm], pre_segs[nm], pre_vias[nm], 1)

    # Pre-drop POFV thermal GND vias inside large exposed GND pads (>= 2.0 x 2.0 mm) only if not placed by build_pcbs.py
    gnd_nid = net_id_map["GND"]
    gnd_nobj = net_objs["GND"]
    for fp in board.GetFootprints():
        if fp.GetReference() in ("M0", "M1", "M2", "M3", "J_PCIE", "U_SW"):
            continue
        for p in fp.Pads():
            if p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            bx1, by1, bx2, by2 = pad_rect_mm(p)
            pw, ph = bx2 - bx1, by2 - by1
            if pw < 2.0 or ph < 2.0:
                continue
            if any(bx1 <= ex <= bx2 and by1 <= ey <= by2 for ex, ey in all_via_centers):
                continue
            li = 0 if (pad_layer_mask(p) & 1) else 5
            nx = max(2, int((pw - 0.8) // 1.0) + 1)
            ny = max(2, int((ph - 0.8) // 1.0) + 1)
            xs = [bx1 + 0.4 + i * (pw - 0.8) / max(1, nx - 1) for i in range(nx)]
            ys = [by1 + 0.4 + j * (ph - 0.8) / max(1, ny - 1) for j in range(ny)]
            for vx in xs:
                for vy in ys:
                    ivx, ivy = int(round(vx / CELL)), int(round(vy / CELL))
                    if any(math.hypot(vx - ex, vy - ey) < 0.55 for ex, ey in all_via_centers):
                        continue
                    if lib.grid_query_cell(grid, li, ivx, ivy, gnd_nid, 1):
                        via = [(ivx * CELL, ivy * CELL, 0.43, 0.62)]
                        add_board_tracks_vias(board, gnd_nobj, [], via, 0.127)
                        stamp_net_geometry(lib, grid, gnd_nid, [], via, 1)
                        pre_vias["GND"].extend(via)
                        all_via_centers.append((ivx * CELL, ivy * CELL))

    # Pre-drop POFV escape vias on ALL connected multi-pin U_SW balls (PCB-A)
    # Upgrade those pad masks to 0x3F so A* escapes immediately on L1/L3/L4/L5/L8!
    # Commit a POFV via to board ONLY if the routed net actually uses a non-L1 layer touching that ball (0 via_dangling!).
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
                if any(math.hypot(vx - ex, vy - ey) < 0.55 for ex, ey in all_via_centers):
                    continue
                nid = net_id_map[nm]
                via = [(vx, vy, 0.43, 0.62)]
                stamp_net_geometry(lib, grid, nid, [], via, 1)
                pre_vias[nm].extend(via)
                u_sw_pofv_vias[nm].append((vx, vy))
                all_via_centers.append((vx, vy))
                # Upgrade matching pad tuple mask -> 0x3F
                for idx_p, pt in enumerate(pads_by_net[nm]):
                    pcx, pcy = (pt[0] + pt[2]) * 0.5, (pt[1] + pt[3]) * 0.5
                    if math.hypot(pcx - vx, pcy - vy) < 0.15:
                        pads_by_net[nm][idx_p] = (pt[0], pt[1], pt[2], pt[3], 0x3F, pt[5])
                        break

    # Pre-stitch non-GND plane-net pads INSIDE their own copper zone BEFORE A* routing!
    pwr_plane_zones = (
        [
            ("+5V0_M0", [(67.0, 8.5, 142.0, 62.5)]),
            ("+5V0_M1", [(153.0, 8.5, 228.0, 62.5)]),
            ("+0V95_SW", [(41.0, 64.0, 49.0, 72.0)]),
            ("+1V8_SW", [(37.5, 60.5, 52.5, 75.5)]),
            ("+3V3_CLK_A", [(52.5, 49.5, 60.5, 57.5)]),
            ("+12V_AUX_A", [(88.0, 65.0, 285.0, 86.0)]),
            ("+12V_SLOT", [(35.0, 76.5, 62.0, 97.4)]),
        ]
        if is_pcb_a
        else [
            ("+5V0_M2", [(166.0, 7.5, 241.0, 52.5)]),
            ("+5V0_M3", [(80.0, 7.5, 155.0, 52.5)]),
            ("+3V3_CLK_B", [(56.0, 22.0, 64.0, 30.0)]),
            ("+12V_AUX_B", [(5.0, 54.0, 217.0, 82.0)]),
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
            if not any(rx1 + 0.5 <= cx <= rx2 - 0.5 and ry1 + 0.5 <= cy <= ry2 - 0.5 for rx1, ry1, rx2, ry2 in zrects):
                continue
            if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in anchors):
                plane_stitched_pads[znet].add(pidx)
                continue
            li = 0 if (pmask & 1) else 5
            icx, icy = int(round(cx / CELL)), int(round(cy / CELL))
            if lib.grid_query_cell(grid, li, icx, icy, znid, 1):
                via = [(icx * CELL, icy * CELL, 0.43, 0.62)]
                seg = [(li, cx, cy, icx * CELL, icy * CELL, 0.23, 0.42)] if math.hypot(cx - icx * CELL, cy - icy * CELL) > 0.02 else []
                add_board_tracks_vias(board, znobj, seg, via, 0.108)
                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                pre_vias[znet].extend(via)
                anchors.append((icx * CELL, icy * CELL))
                plane_stitched_pads[znet].add(pidx)
            else:
                placed = False
                # Direct 0.102 mm bridge to existing same-net anchor within 1.20 mm
                for ax, ay in sorted(anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:8]:
                    d_a = math.hypot(cx - ax, cy - ay)
                    if d_a > 1.20:
                        break
                    steps = max(2, int(math.ceil(d_a / CELL)))
                    ok_line = True
                    for t in range(1, steps):
                        sx = int(round((cx + (ax - cx) * (t / steps)) / CELL))
                        sy = int(round((cy + (ay - cy) * (t / steps)) / CELL))
                        if not lib.grid_query_cell(grid, li, sx, sy, znid, 0):
                            ok_line = False
                            break
                    if ok_line:
                        seg = [(li, cx, cy, ax, ay, 0.22, 0.39)]
                        add_board_tracks_vias(board, znobj, seg, [], 0.102)
                        stamp_net_geometry(lib, grid, znid, seg, [], 1)
                        anchors.append((cx, cy))
                        plane_stitched_pads[znet].add(pidx)
                        placed = True
                        break
                if placed:
                    continue
                for rad in range(3, 26, 2):
                    for deg in range(0, 360, 20):
                        nx = icx + int(round(rad * math.cos(math.radians(deg))))
                        ny = icy + int(round(rad * math.sin(math.radians(deg))))
                        if lib.grid_query_cell(grid, li, nx, ny, znid, 1) and lib.grid_query_cell(grid, li, nx, ny, znid, 0):
                            ok_line = True
                            for t in range(1, rad):
                                sx = int(round(icx + (nx - icx) * (t / rad)))
                                sy = int(round(icy + (ny - icy) * (t / rad)))
                                if not lib.grid_query_cell(grid, li, sx, sy, znid, 0):
                                    ok_line = False
                                    break
                            if ok_line:
                                seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.23, 0.42)]
                                via = [(nx * CELL, ny * CELL, 0.43, 0.62)]
                                add_board_tracks_vias(board, znobj, seg, via, 0.127)
                                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                                pre_vias[znet].extend(via)
                                anchors.append((nx * CELL, ny * CELL))
                                plane_stitched_pads[znet].add(pidx)
                                placed = True
                                break
                    if placed:
                        break

    # 3. Route all non-GND nets in priority order
    to_route = []
    for nm, plist in pads_by_net.items():
        if nm == "GND" or len(plist) < 2:
            continue
        prio, w_tr, lcosts, th, vh = net_profile(nm)
        to_route.append((prio, len(plist), nm, w_tr, lcosts, th, vh))
    to_route.sort()

    routed_data: dict[str, tuple[list, list, float]] = {}
    out_l = (ctypes.c_int32 * 16384)()
    out_x = (ctypes.c_int32 * 16384)()
    out_y = (ctypes.c_int32 * 16384)()

    def route_single_net(nm: str, w_tr: float, lcosts: list[int], th: float, vh: float,
                         relaxed: bool = False, allow_ov: bool = False) -> tuple[bool, list, list, set[int]]:
        nid = net_id_map[nm]
        plist = pads_by_net[nm]
        # Skip edges already connected by prebus_vsys_5v0 OR plane_stitched_pads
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
        grp_reps = [idxs[0] for idxs in by_grp.values()]
        if len(grp_reps) < 2:
            return True, [], [], set()

        lc_arr = (ctypes.c_int32 * 6)(*lcosts)
        # P1 +12V_AUX vs +12V_SLOT bounding-box isolation on PCB-A
        gx1, gy1, gx2, gy2 = 0, 0, gw - 1, gh - 1
        if is_pcb_a:
            if nm.startswith("+12V_SLOT"):
                gx2 = int(66.0 / CELL)
            elif nm.startswith("+12V_AUX"):
                gx1 = int(80.0 / CELL)

        # Multi-target A*: seed connected_pts from the largest group (or plane-stitched group)
        seed_grp = max(by_grp.keys(), key=lambda gk: (1 if any(i in stitched for i in by_grp[gk]) else 0, len(by_grp[gk])))
        connected_pads: list[int] = list(by_grp[seed_grp])
        connected_pts: list[tuple[int, int, int]] = []  # (layer_idx, ix, iy)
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

        while remaining_grps:
            # Pick remaining group closest to connected_pts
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
            # Pass nearest ~120 candidates from connected_pts as multi-target goal set!
            cands = sorted(connected_pts, key=lambda q: abs(q[1] - scx) + abs(q[2] - scy))[:120]
            gl = [q[0] for q in cands]
            gx = [q[1] for q in cands]
            gy = [q[2] for q in cands]
            if not gl:
                ok_all = False
                continue

            sla = (ctypes.c_int32 * len(sl))(*sl)
            sxa = (ctypes.c_int32 * len(sx))(*sx)
            sya = (ctypes.c_int32 * len(sy))(*sy)
            gla = (ctypes.c_int32 * len(gl))(*gl)
            gxa = (ctypes.c_int32 * len(gx))(*gx)
            gya = (ctypes.c_int32 * len(gy))(*gy)

            mnx = min(min(sx), min(gx))
            mxx = max(max(sx), max(gx))
            mny = min(min(sy), min(gy))
            mxy = max(max(sy), max(gy))
            pad_win = 350 if not relaxed else gw
            bx1 = max(gx1, mnx - pad_win)
            bx2 = min(gx2, mxx + pad_win)
            by1 = max(gy1, mny - pad_win)
            by2 = min(gy2, mxy + pad_win)
            vc = 40 if not relaxed else 20
            mx_exp = 500000 if not relaxed else 2500000
            plen = lib.astar_route(
                grid, nid, sla, sxa, sya, len(sl), gla, gxa, gya, len(gl),
                lc_arr, vc, 1 if allow_ov else 0, bx1, by1, bx2, by2, mx_exp,
                out_l, out_x, out_y, 16384,
            )
            if plen <= 0 and not relaxed:
                plen = lib.astar_route(
                    grid, nid, sla, sxa, sya, len(sl), gla, gxa, gya, len(gl),
                    lc_arr, 20, 1 if allow_ov else 0, gx1, gy1, gx2, gy2, 2500000,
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
            esegs, evias = path_to_segs_and_vias(pls, pxs, pys, w_tr, th, vh)
            # Snap start AND end strictly to exact pad copper center (eliminates PTH corner misses!)
            end_c = pt_to_pad_center.get((pls[-1], pxs[-1], pys[-1]))
            esegs = add_pad_snap_segs(esegs, pls, pxs, pys, plist[ia], None, th, vh, end_center=end_c)
            # Enforce SFP_10G_Diff_Clearance >= 0.254 mm on L3 (idx 1) track-to-track ONLY
            if net_profile(nm)[0] == 2:
                esegs = [(li, x1, y1, x2, y2, 0.37 if li == 1 else th, vh) for (li, x1, y1, x2, y2, _, _) in esegs]
            stamp_net_geometry(lib, grid, nid, esegs, evias, 1)
            for vx, vy, _, _ in evias:
                all_via_centers.append((vx, vy))
                ivx, ivy = int(round(vx / CELL)), int(round(vy / CELL))
                for li in range(6):
                    if lcosts[li] > 0:
                        connected_pts.append((li, ivx, ivy))
            # Add newly connected group pads & sampled path points to connected_pts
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

    # Up to 3 rip-up-and-retry rounds (ripping up to 8 blockers per edge)
    still_failed: list[str] = []
    for _rnd in range(3):
        next_failed = []
        for prio, nm, w_tr, lcosts, th, vh in failed:
            ps, pv, _pw = routed_data.pop(nm)
            stamp_net_geometry(lib, grid, net_id_map[nm], ps, pv, -1)
            rlc = [max(10, c) if i != 4 else 0 for i, c in enumerate(lcosts)] if prio >= 2 else [25, 20, 25, 25, 10, 25]
            ok, segs, vias, _ = route_single_net(nm, w_tr, rlc, th, vh, relaxed=True)
            if ok:
                routed_data[nm] = (segs, vias, w_tr)
                continue
            stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, -1)

            _, _, _, blk_ids = route_single_net(nm, w_tr, rlc, th, vh, relaxed=True, allow_ov=True)
            ripped = [id_to_net[b] for b in sorted(blk_ids) if id_to_net[b] in routed_data][:8]
            if not ripped:
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_tr)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
                continue
            saved = {}
            for rnm in ripped:
                rs, rv, rw = routed_data.pop(rnm)
                saved[rnm] = (rs, rv, rw)
                stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, -1)
            ok_main, ms, mv, _ = route_single_net(nm, w_tr, rlc, th, vh, relaxed=True)
            if not ok_main:
                stamp_net_geometry(lib, grid, net_id_map[nm], ms, mv, -1)
                for rnm, (rs, rv, rw) in saved.items():
                    stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, 1)
                    routed_data[rnm] = (rs, rv, rw)
                stamp_net_geometry(lib, grid, net_id_map[nm], segs, vias, 1)
                routed_data[nm] = (segs, vias, w_tr)
                next_failed.append((prio, nm, w_tr, lcosts, th, vh))
                continue
            routed_data[nm] = (ms, mv, w_tr)
            for rnm in ripped:
                rp, rw_t, rlc_t, rth_t, rvh_t = net_profile(rnm)
                rrlc = [max(10, c) if i != 4 else 0 for i, c in enumerate(rlc_t)] if rlc_t[4] == 0 else rlc_t
                ok_r, rs2, rv2, _ = route_single_net(rnm, rw_t, rrlc, rth_t, rvh_t, relaxed=True)
                routed_data[rnm] = (rs2, rv2, rw_t)
                if not ok_r:
                    next_failed.append((rp, rnm, rw_t, rlc_t, rth_t, rvh_t))
        failed = next_failed
        if not failed:
            break
    still_failed = sorted({nm for _, nm, *_ in failed})

    # Write routed tracks & vias to KiCad board
    total_segs, total_vias = 0, 0
    for nm, (segs, vias, w_tr) in routed_data.items():
        # Commit pre-dropped U_SW POFV via if a non-L1 routed segment touches it OR net is inside its L4/L5 island (0 via_dangling!)
        extra_vias = []
        for vx, vy in u_sw_pofv_vias.get(nm, []):
            used_inner = any(
                li != 0 and (math.hypot(x1 - vx, y1 - vy) < 0.25 or math.hypot(x2 - vx, y2 - vy) < 0.25)
                for (li, x1, y1, x2, y2, _, _) in segs
            )
            in_pwr_island = (
                (nm == "+0V95_SW" and 41.0 + 0.3 <= vx <= 49.0 - 0.3 and 64.0 + 0.3 <= vy <= 72.0 - 0.3)
                or (nm == "+1V8_SW" and 37.5 + 0.3 <= vx <= 52.5 - 0.3 and 60.5 + 0.3 <= vy <= 75.5 - 0.3)
            )
            if used_inner or in_pwr_island:
                extra_vias.append((vx, vy, 0.43, 0.62))
        add_board_tracks_vias(board, net_objs[nm], segs, vias + extra_vias, w_tr)
        total_segs += len(segs)
        total_vias += len(vias) + len(extra_vias)

    # 4. Add unified 8-layer copper zones & fill natively
    build_pcbs.add_board_zones(board, edge_pts, net_objs, is_pcb_a)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # 5. Iterative plane-pad stitching (GND + local power islands) using exact occupancy grid!
    plane_zones = [
        ("GND", [(0.0, 0.0, w_mm, h_mm)]),
    ]
    if is_pcb_a:
        plane_zones += [
            ("+5V0_M0", [(67.0, 8.5, 142.0, 62.5)]),
            ("+5V0_M1", [(153.0, 8.5, 228.0, 62.5)]),
            ("+0V95_SW", [(41.0, 64.0, 49.0, 72.0)]),
            ("+1V8_SW", [(37.5, 60.5, 52.5, 75.5)]),
            ("+3V3_CLK_A", [(52.5, 49.5, 60.5, 57.5)]),
            ("+12V_AUX_A", [(88.0, 65.0, 285.0, 86.0)]),
            ("+12V_SLOT", [(35.0, 76.5, 62.0, 97.4)]),
        ]
    else:
        plane_zones += [
            ("+5V0_M2", [(166.0, 7.5, 241.0, 52.5)]),
            ("+5V0_M3", [(80.0, 7.5, 155.0, 52.5)]),
            ("+3V3_CLK_B", [(56.0, 22.0, 64.0, 30.0)]),
            ("+12V_AUX_B", [(5.0, 54.0, 217.0, 82.0)]),
        ]

    gnd_id = net_id_map["GND"]
    gnd_net = net_objs["GND"]
    gnd_stitched = 0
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
        for px1, py1, px2, py2, pmask, _jp in pads_by_net.get(znet, []):
            if pmask == 0x3F:
                continue
            cx, cy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
            # Only stitch into plane zone if pad lies inside one of its rects
            if not any(rx1 + 0.5 <= cx <= rx2 - 0.5 and ry1 + 0.5 <= cy <= ry2 - 0.5 for rx1, ry1, rx2, ry2 in zrects):
                continue
            if any(px1 <= ax <= px2 and py1 <= ay <= py2 for ax, ay in anchors):
                continue
            li = 0 if (pmask & 1) else 5
            icx, icy = int(round(cx / CELL)), int(round(cy / CELL))
            placed = False
            if lib.grid_query_cell(grid, li, icx, icy, znid, 1):
                seg = [(li, cx, cy, icx * CELL, icy * CELL, 0.22, 0.39)] if math.hypot(cx - icx * CELL, cy - icy * CELL) > 0.02 else []
                add_board_tracks_vias(board, znobj, seg, [(icx * CELL, icy * CELL, 0, 0)], 0.102)
                stamp_net_geometry(lib, grid, znid, seg, [(icx * CELL, icy * CELL, 0.40, 0.60)], 1)
                anchors.append((icx * CELL, icy * CELL))
                gnd_stitched += 1
                placed = True
            else:
                # Direct 0.102 mm bridge to existing same-net anchor within 1.20 mm (zero extra via!)
                for ax, ay in sorted(anchors, key=lambda a: math.hypot(cx - a[0], cy - a[1]))[:10]:
                    d_a = math.hypot(cx - ax, cy - ay)
                    if d_a > 1.20:
                        break
                    steps = max(2, int(math.ceil(d_a / CELL)))
                    ok_line = True
                    for t in range(1, steps):
                        sx = int(round((cx + (ax - cx) * (t / steps)) / CELL))
                        sy = int(round((cy + (ay - cy) * (t / steps)) / CELL))
                        if not lib.grid_query_cell(grid, li, sx, sy, znid, 0):
                            ok_line = False
                            break
                    if ok_line:
                        seg = [(li, cx, cy, ax, ay, 0.22, 0.39)]
                        add_board_tracks_vias(board, znobj, seg, [], 0.102)
                        stamp_net_geometry(lib, grid, znid, seg, [], 1)
                        anchors.append((cx, cy))
                        gnd_stitched += 1
                        placed = True
                        break
            if not placed:
                for rad in range(3, 38, 2):
                    for deg in range(0, 360, 15):
                        nx = icx + int(round(rad * math.cos(math.radians(deg))))
                        ny = icy + int(round(rad * math.sin(math.radians(deg))))
                        if lib.grid_query_cell(grid, li, nx, ny, znid, 1) and lib.grid_query_cell(grid, li, nx, ny, znid, 0):
                            ok_line = True
                            for t in range(1, rad):
                                sx = int(round(icx + (nx - icx) * (t / rad)))
                                sy = int(round(icy + (ny - icy) * (t / rad)))
                                if not lib.grid_query_cell(grid, li, sx, sy, znid, 0):
                                    ok_line = False
                                    break
                            if ok_line:
                                seg = [(li, cx, cy, nx * CELL, ny * CELL, 0.23, 0.39)]
                                via = [(nx * CELL, ny * CELL, 0.40, 0.60)]
                                add_board_tracks_vias(board, znobj, seg, via, 0.127)
                                stamp_net_geometry(lib, grid, znid, seg, via, 1)
                                anchors.append((nx * CELL, ny * CELL))
                                gnd_stitched += 1
                                placed = True
                                break
                    if placed:
                        break
            if not placed and znet == "GND":
                # C++ A* fallback on pad's outer layer to nearest GND anchor OR grounded same-layer GND pad (e.g. QFN EP!)
                same_l_gnd = [
                    ((gx1 + gx2) * 0.5, (gy1 + gy2) * 0.5)
                    for gx1, gy1, gx2, gy2, gm, _gj in pads_by_net.get("GND", [])
                    if (gm & (1 << li))
                    and math.hypot((gx1 + gx2) * 0.5 - cx, (gy1 + gy2) * 0.5 - cy) > 0.25
                    and any(gx1 <= ax <= gx2 and gy1 <= ay <= gy2 for ax, ay in anchors)
                ]
                near_a = sorted(anchors + same_l_gnd, key=lambda a: math.hypot(a[0] - cx, a[1] - cy))[:28]
                if near_a:
                    gl_a = [li] * len(near_a)
                    gx_a = [int(round(a[0] / CELL)) for a in near_a]
                    gy_a = [int(round(a[1] / CELL)) for a in near_a]
                    lc_g = (ctypes.c_int32 * 6)(*[10 if i == li else 0 for i in range(6)])
                    sla = (ctypes.c_int32 * 1)(li)
                    sxa = (ctypes.c_int32 * 1)(icx)
                    sya = (ctypes.c_int32 * 1)(icy)
                    gla = (ctypes.c_int32 * len(gl_a))(*gl_a)
                    gxa = (ctypes.c_int32 * len(gx_a))(*gx_a)
                    gya = (ctypes.c_int32 * len(gy_a))(*gy_a)
                    plen = lib.astar_route(
                        grid, znid, sla, sxa, sya, 1, gla, gxa, gya, len(gl_a),
                        lc_g, 100, 0, icx - 80, icy - 80, icx + 80, icy + 80, 200000,
                        out_l, out_x, out_y, 16384,
                    )
                    if plen > 0:
                        pls = [out_l[k] for k in range(plen)]
                        pxs = [out_x[k] for k in range(plen)]
                        pys = [out_y[k] for k in range(plen)]
                        esegs, evias = path_to_segs_and_vias(pls, pxs, pys, 0.127, 0.23, 0.42)
                        esegs = add_pad_snap_segs(esegs, pls, pxs, pys, (px1, py1, px2, py2, pmask, _jp), None, 0.23, 0.42)
                        add_board_tracks_vias(board, znobj, esegs, evias, 0.127)
                        stamp_net_geometry(lib, grid, znid, esegs, evias, 1)
                        anchors.append((cx, cy))
                        gnd_stitched += 1

    # 6. Safe perimeter GND fence & L5<->L8 +12V_AUX stitch vias (ONLY where grid says completely clear!)
    fence_added = 0
    min_x = min(p[0] for p in edge_pts)
    max_x = max(p[0] for p in edge_pts)
    max_y = max(p[1] for p in edge_pts)
    x = min_x + 4.0
    while x < max_x - 4.0:
        ys_fence = [1.3]
        if not is_pcb_a:
            ys_fence.append(max_y - 1.3)
        elif x < 42.0 or x > 147.0:
            ys_fence.append(97.10)
        for y in ys_fence:
            if not is_pcb_a and x < 34.5 and y < 53.0:
                continue
            ix, iy = int(round(x / CELL)), int(round(y / CELL))
            if lib.grid_query_cell(grid, 0, ix, iy, gnd_id, 1) and all(lib.grid_query_cell(grid, li, ix, iy, gnd_id, 0) for li in range(6)):
                add_board_tracks_vias(board, gnd_net, [], [(ix * CELL, iy * CELL, 0, 0)], 0.15)
                stamp_net_geometry(lib, grid, gnd_id, [], [(ix * CELL, iy * CELL, 0.45, 0.65)], 1)
                fence_added += 1
        x += 8.0

    aux_name = "+12V_AUX_A" if is_pcb_a else "+12V_AUX_B"
    aux_stitch = 0
    if aux_name in net_id_map:
        aid = net_id_map[aux_name]
        xs = range(96, 280, 18) if is_pcb_a else range(13, 210, 18)
        y = 76.0 if is_pcb_a else 64.0
        for sx in xs:
            ix, iy = int(round(float(sx) / CELL)), int(round(y / CELL))
            if lib.grid_query_cell(grid, 0, ix, iy, aid, 1) and all(lib.grid_query_cell(grid, li, ix, iy, aid, 0) for li in range(6)):
                add_board_tracks_vias(board, net_objs[aux_name], [], [(ix * CELL, iy * CELL, 0, 0)], 0.15)
                stamp_net_geometry(lib, grid, aid, [], [(ix * CELL, iy * CELL, 0.45, 0.65)], 1)
                aux_stitch += 1

    # Re-fill all 8 copper zones natively after final stitch vias
    filler.Fill(board.Zones())
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.SaveBoard(str(pcb_path), board)
    lib.grid_destroy(grid)

    l2_cnt = sum(1 for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == pcbnew.In1_Cu)
    l7_cnt = sum(1 for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == pcbnew.In6_Cu)
    l6_cnt = sum(1 for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == pcbnew.In5_Cu)
    l3_cnt = sum(1 for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == pcbnew.In2_Cu)

    return {
        "board": proj_name,
        "routed_nets": len(routed_data),
        "failed_nets": still_failed,
        "routed_segs": total_segs,
        "routed_vias": total_vias,
        "gnd_pad_stitch": gnd_stitched,
        "fence_vias": fence_added,
        "aux_stitch_vias": aux_stitch,
        "l2_tracks": l2_cnt,
        "l7_tracks": l7_cnt,
        "l6_tracks": l6_cnt,
        "l3_tracks": l3_cnt,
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
