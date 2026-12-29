#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Deterministic surgical post-route finisher for TorusCore-A4 Rev. 1.6.

Preserves all coupled differential pairs and continuous 1 oz power planes while:
1. Ripping & rerouting any clearance-violating non-pair tracks from DRC JSON.
2. Enforcing L4=0, L5=0 signal routing ban, P1 X-guards (+12V_SLOT* <= 66 mm,
   +12V_AUX* >= 80 mm), D-27 SOM cutout HS/CLK keepouts (>= 1.50 mm), and exact
   Tier B (Dk=3.68) controlled-impedance per-layer widths without shrinking HS
   or power tracks down to 0.102 mm.
3. Placing immediate 360-deg GND return vias beside any added HS/CLK via.
4. Pruning unanchored dangling stubs/vias, refilling all 8 zones natively, and saving.
"""

import argparse
import collections
import ctypes
import json
import math
import pathlib
import subprocess
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hardware" / "scripts"))
import build_pcbs  # noqa: E402
import board_geometry as geom  # noqa: E402
import route_astar as ra  # noqa: E402

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM
CELL = ra.CELL
ROUTE_LAYERS = ra.ROUTE_LAYERS
LAYER_TO_IDX = ra.LAYER_TO_IDX


def run_drc_json(pcb_path: pathlib.Path, out_json: pathlib.Path) -> dict:
    subprocess.run(
        ["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "--output", str(out_json), str(pcb_path)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return json.loads(out_json.read_text(encoding="utf-8"))


def build_grid_from_board(lib, board: pcbnew.BOARD, w_mm: float, h_mm: float, is_pcb_a: bool):
    gw = int(math.ceil(w_mm / CELL)) + 2
    gh = int(math.ceil(h_mm / CELL)) + 2
    grid = lib.grid_create(gw, gh)
    ax_box = (66.5, 0.0, 237.5, 55.0) if is_pcb_a else (77.5, 0.0, 243.5, 55.0)
    lib.grid_set_ax_box(grid, ax_box[0], ax_box[1], ax_box[2], ax_box[3], CELL)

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
    nc_pads = []
    npth_holes, pth_holes = [], []
    for fp in board.GetFootprints():
        is_jp = fp.GetReference() == "J_PCIE"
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
            x1, y1, x2, y2 = ra.pad_rect_mm(p)
            pm = ra.pad_layer_mask(p)
            if pm == 0:
                continue
            if nm and nm in net_id_map:
                pads_by_net[nm].append((x1, y1, x2, y2, pm, is_jp))
            else:
                nc_pads.append((x1, y1, x2, y2, pm))

    for hx, hy, hr in npth_holes:
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.38, CELL, 0, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.48, CELL, 0, 1, 1)

    def stamp_pads(plist, nid):
        fine_tiny = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) <= 0.25]
        fine_med = [p for p in plist if 0.25 < min(p[2] - p[0], p[3] - p[1]) <= 0.36]
        coarse = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) > 0.36]
        for sub, th, vh in ((fine_tiny, 0.180, 0.37), (fine_med, 0.200, 0.39), (coarse, 0.235, 0.41)):
            if not sub:
                continue
            n = len(sub)
            lib.grid_stamp_pad_sets(
                grid,
                (ctypes.c_int32 * n)(*[p[4] for p in sub]),
                (ctypes.c_double * n)(*[p[0] for p in sub]),
                (ctypes.c_double * n)(*[p[1] for p in sub]),
                (ctypes.c_double * n)(*[p[2] for p in sub]),
                (ctypes.c_double * n)(*[p[3] for p in sub]),
                n, th, vh, CELL, nid,
            )

    if nc_pads:
        stamp_pads(nc_pads, 0)
    for nm, plist in pads_by_net.items():
        stamp_pads(plist, net_id_map[nm])
    for hx, hy, hr, hnm in pth_holes:
        hnid = net_id_map.get(hnm, 0) if hnm else 0
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.36, CELL, hnid, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.44, CELL, 0, 1, 1)

    segs_by_net: dict[str, list] = collections.defaultdict(list)
    vias_by_net: dict[str, list] = collections.defaultdict(list)
    tr_items_by_net: dict[str, list] = collections.defaultdict(list)
    gnd_anchors: list[tuple[float, float]] = [(hx, hy) for hx, hy, _, hnm in pth_holes if hnm == "GND"]
    for tr in list(board.GetTracks()):
        nm = tr.GetNetname()
        if not nm or nm not in net_id_map:
            continue
        tr_items_by_net[nm].append(tr)
        if isinstance(tr, pcbnew.PCB_VIA):
            vp = tr.GetPosition()
            vx, vy = TO_MM(vp.x), TO_MM(vp.y)
            vd = TO_MM(tr.GetWidth(pcbnew.F_Cu))
            v_th = (vd * 0.5 + 0.240) if vd >= 0.48 else max(0.445, vd * 0.5 + 0.220)
            v_vh = max(0.60, vd * 0.5 + 0.38)
            vias_by_net[nm].append((vx, vy, v_th, v_vh))
            if nm == "GND":
                gnd_anchors.append((vx, vy))
        elif isinstance(tr, pcbnew.PCB_ARC):
            li = LAYER_TO_IDX.get(tr.GetLayer())
            if li is None:
                continue
            s, m, e = tr.GetStart(), tr.GetMid(), tr.GetEnd()
            sx, sy, mx, my, ex, ey = TO_MM(s.x), TO_MM(s.y), TO_MM(m.x), TO_MM(m.y), TO_MM(e.x), TO_MM(e.y)
            tw = TO_MM(tr.GetWidth())
            prio = ra.net_class_info(nm)[0]
            t_th = max(0.235, tw * 0.5 + 0.185)
            t_vh = max(0.46, tw * 0.5 + 0.37)
            if nm in ra.SW_POWER_NODES:
                t_th = max(t_th, tw * 0.5 + 0.34)
            elif prio in (1, 2, 3) or (prio == 5 and "USB" in nm):
                t_th = max(t_th, ra.hs_external_halo(nm, li, near_pad=False))
            apts = ra.sample_arc_points(sx, sy, mx, my, ex, ey, step_mm=0.12)
            for p0, p1 in zip(apts, apts[1:]):
                if prio == 1 and li == 4:
                    lib.grid_stamp_seg_hard(grid, 3, p0[0], p0[1], p1[0], p1[1], 0.70, CELL)
                segs_by_net[nm].append((li, p0[0], p0[1], p1[0], p1[1], t_th, t_vh))
        else:
            li = LAYER_TO_IDX.get(tr.GetLayer())
            if li is None:
                continue
            s, e = tr.GetStart(), tr.GetEnd()
            x1, y1, x2, y2 = TO_MM(s.x), TO_MM(s.y), TO_MM(e.x), TO_MM(e.y)
            tw = TO_MM(tr.GetWidth())
            prio = ra.net_class_info(nm)[0]
            ln = math.hypot(x2 - x1, y2 - y1)
            t_th = max(0.235, tw * 0.5 + 0.185)
            t_vh = max(0.46, tw * 0.5 + 0.37)
            if nm in ra.SW_POWER_NODES:
                t_th = max(t_th, tw * 0.5 + 0.34)
            elif prio in (1, 2, 3) or (prio == 5 and "USB" in nm):
                t_th = max(t_th, ra.hs_external_halo(nm, li, near_pad=(ln <= 4.0)))
                if prio == 1 and li == 4:
                    lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)
            segs_by_net[nm].append((li, x1, y1, x2, y2, t_th, t_vh))

    for nm in set(segs_by_net) | set(vias_by_net):
        ra.stamp_net_geometry(lib, grid, net_id_map[nm], segs_by_net[nm], vias_by_net[nm], 1)

    return gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors


def extract_unconn_nets(drc: dict) -> list[str]:
    nets = []
    seen = set()
    for x in drc.get("unconnected_items", []):
        items = x.get("items", [])
        if not items:
            continue
        desc = items[0].get("description", "")
        if "[" in desc and "]" in desc:
            nm = desc.split("[")[1].split("]")[0]
            if nm and nm not in seen:
                seen.add(nm)
                nets.append(nm)
    return nets


def net_is_protected_pair(nm: str) -> bool:
    prio = ra.net_class_info(nm)[0]
    return prio in (1, 2)


def remove_net_from_board_and_grid(lib, board, grid, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm: str):
    nid = net_id_map[nm]
    ra.stamp_net_geometry(lib, grid, nid, segs_by_net.get(nm, []), vias_by_net.get(nm, []), -1)
    for it in tr_items_by_net.get(nm, []):
        board.Delete(it)
    tr_items_by_net[nm] = []
    segs_by_net[nm] = []
    vias_by_net[nm] = []


def add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net,
                      nm: str, segs: list, vias: list, w_mm: float,
                      via_d_mm: float = 0.45, via_dr_mm: float = 0.20):
    nobj = net_objs[nm]
    nid = net_id_map[nm]
    new_items = []
    for lidx, x1, y1, x2, y2, _, _ in segs:
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetNet(nobj)
        t.SetLayer(ROUTE_LAYERS[lidx])
        t.SetWidth(MM(ra.width_for_layer(nm, lidx, w_mm)))
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        board.Add(t)
        new_items.append(t)
    for vx, vy, _, _ in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetNet(nobj)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetWidth(MM(via_d_mm))
        v.SetDrill(MM(via_dr_mm))
        v.SetPosition(pcbnew.VECTOR2I(MM(vx), MM(vy)))
        board.Add(v)
        new_items.append(v)
    ra.stamp_net_geometry(lib, grid, nid, segs, vias, 1)
    segs_by_net[nm].extend(segs)
    vias_by_net[nm].extend(vias)
    tr_items_by_net[nm].extend(new_items)


def connected_groups_from_board(board: pcbnew.BOARD, nm: str, pad_list: list[tuple]) -> tuple[list[int], dict[int, list[tuple[int, float, float]]]]:
    """Compute electrical connectivity groups of pads_by_net[nm] and collect track endpoints per group."""
    n = len(pad_list)
    if n <= 1:
        return [0] * n, {}
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra_, rb_ = find(a), find(b)
        if ra_ != rb_:
            parent[ra_] = rb_

    trks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == nm]
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == nm]
    zones = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == nm]

    node_parent = {}

    def nfind(a):
        node_parent.setdefault(a, a)
        while node_parent[a] != a:
            node_parent[a] = node_parent[node_parent[a]]
            a = node_parent[a]
        return a

    def nunion(a, b):
        ra_, rb_ = nfind(a), nfind(b)
        if ra_ != rb_:
            node_parent[ra_] = rb_

    def key(li, x, y):
        return (li, int(round(x * 10)), int(round(y * 10)))

    # Index pad nodes
    pad_nodes = []
    for i, (x1, y1, x2, y2, pm, _jp) in enumerate(pad_list):
        layers = [li for li in range(6) if pm & (1 << li)]
        pk = ("P", i)
        nfind(pk)
        pad_nodes.append(pk)
        for li in layers:
            for t in trks:
                if LAYER_TO_IDX.get(t.GetLayer()) != li:
                    continue
                sx, sy, ex, ey = TO_MM(t.GetStart().x), TO_MM(t.GetStart().y), TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y)
                if (x1 - 0.12 <= sx <= x2 + 0.12 and y1 - 0.12 <= sy <= y2 + 0.12) or (x1 - 0.12 <= ex <= x2 + 0.12 and y1 - 0.12 <= ey <= y2 + 0.12):
                    nunion(pk, key(li, sx, sy))
                    nunion(pk, key(li, ex, ey))
            for v in vias:
                vx, vy = TO_MM(v.GetPosition().x), TO_MM(v.GetPosition().y)
                if x1 - 0.18 <= vx <= x2 + 0.18 and y1 - 0.18 <= vy <= y2 + 0.18:
                    nunion(pk, ("V", int(round(vx * 10)), int(round(vy * 10))))

    for t in trks:
        li = LAYER_TO_IDX.get(t.GetLayer())
        if li is None:
            continue
        k1 = key(li, TO_MM(t.GetStart().x), TO_MM(t.GetStart().y))
        k2 = key(li, TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y))
        nunion(k1, k2)

    for v in vias:
        vx, vy = TO_MM(v.GetPosition().x), TO_MM(v.GetPosition().y)
        vk = ("V", int(round(vx * 10)), int(round(vy * 10)))
        for t in trks:
            li = LAYER_TO_IDX.get(t.GetLayer())
            if li is None:
                continue
            sx, sy, ex, ey = TO_MM(t.GetStart().x), TO_MM(t.GetStart().y), TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y)
            if math.hypot(sx - vx, sy - vy) < 0.22:
                nunion(vk, key(li, sx, sy))
            if math.hypot(ex - vx, ey - vy) < 0.22:
                nunion(vk, key(li, ex, ey))
        for zi, z in enumerate(zones):
            zly = z.GetFirstLayer()
            if z.HitTestFilledArea(zly, v.GetPosition(), 0):
                pl = z.GetFilledPolysList(zly)
                for oi in range(pl.OutlineCount()):
                    o = pl.Outline(oi)
                    if o.PointInside(v.GetPosition()):
                        nunion(vk, ("Z", zi, oi))
                        break

    # Also match zone outlines directly to PTH pads AND same-layer SMD pads (unites L1 power pours!)
    for i, (x1, y1, x2, y2, pm, _jp) in enumerate(pad_list):
        cp = pcbnew.VECTOR2I(MM((x1 + x2) * 0.5), MM((y1 + y2) * 0.5))
        for zi, z in enumerate(zones):
            zly = z.GetFirstLayer()
            zli = LAYER_TO_IDX.get(zly)
            if pm != 0x3F:
                if zli is None or not (pm & (1 << zli)):
                    continue
            if z.HitTestFilledArea(zly, cp, 0):
                pl = z.GetFilledPolysList(zly)
                for oi in range(pl.OutlineCount()):
                    if pl.Outline(oi).PointInside(cp):
                        nunion(pad_nodes[i], ("Z", zi, oi))
                        break

    for i in range(n):
        for j in range(i + 1, n):
            if nfind(pad_nodes[i]) == nfind(pad_nodes[j]):
                union(i, j)
    grps = [find(i) for i in range(n)]
    root_to_grp = {nfind(pad_nodes[i]): grps[i] for i in range(n)}
    trk_pts_by_grp: dict[int, list[tuple[int, float, float]]] = collections.defaultdict(list)
    for t in trks:
        li = LAYER_TO_IDX.get(t.GetLayer())
        if li is None:
            continue
        sx, sy, ex, ey = TO_MM(t.GetStart().x), TO_MM(t.GetStart().y), TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y)
        r1 = nfind(key(li, sx, sy))
        if r1 in root_to_grp:
            gk = root_to_grp[r1]
            trk_pts_by_grp[gk].append((li, sx, sy))
            trk_pts_by_grp[gk].append((li, ex, ey))
    return grps, trk_pts_by_grp


def try_stitch_pad_to_zone_via(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm: str, cx: float, cy: float, li: int, zrect: tuple, max_r: float = 2.8) -> bool:
    nid = net_id_map[nm]
    x1, y1, x2, y2 = zrect
    icx, icy = ra.grid_idx(cx), ra.grid_idx(cy)
    steps = [0] + list(range(3, int(max_r / CELL) + 1, 1))
    for rad in steps:
        degs = [0] if rad == 0 else range(0, 360, 15)
        for deg in degs:
            nx = icx + int(round(rad * math.cos(math.radians(deg))))
            ny = icy + int(round(rad * math.sin(math.radians(deg))))
            vx, vy = nx * CELL, ny * CELL
            if not (x1 + 0.4 <= vx <= x2 - 0.4 and y1 + 0.4 <= vy <= y2 - 0.4):
                continue
            if not lib.grid_query_cell(grid, li, nx, ny, nid, 1):
                continue
            if math.hypot(vx - cx, vy - cy) > 0.02 and not lib.grid_query_seg_ok(grid, li, cx, cy, vx, vy, 0.0, CELL, nid):
                continue
            segs = [(li, cx, cy, vx, vy, 0.34, 0.45)] if math.hypot(vx - cx, vy - cy) > 0.02 else []
            vias = [(vx, vy, 0.42, 0.58)]
            add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm, segs, vias, 0.25)
            return True
    return False


def route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net,
                     gnd_anchors: list[tuple[float, float]], nm: str, is_pcb_a: bool, w_tr: float, lcosts: list[int], th: float, vh: float,
                     allow_ov: bool = False) -> tuple[bool, set[int]]:
    nid = net_id_map[nm]
    plist = pads_by_net.get(nm, [])
    if len(plist) < 2:
        return True, set()
    groups, trk_pts_by_grp = connected_groups_from_board(board, nm, plist)
    by_grp: dict[int, list[int]] = collections.defaultdict(list)
    for i, g in enumerate(groups):
        by_grp[g].append(i)
    if len(by_grp) < 2:
        return True, set()

    out_l = (ctypes.c_int32 * 16384)()
    out_x = (ctypes.c_int32 * 16384)()
    out_y = (ctypes.c_int32 * 16384)()
    lc_arr = (ctypes.c_int32 * 6)(*lcosts)

    # P1 safety isolation X-guards on PCB-A (+12V_SLOT* <= 66 mm, +12V_AUX* >= 80 mm)
    gx1, gy1, gx2, gy2 = 0, 0, gw - 1, gh - 1
    if is_pcb_a:
        if nm.startswith("+12V_SLOT"):
            gx2 = int(66.0 / CELL)
        elif nm.startswith("+12V_AUX"):
            gx1 = int(80.0 / CELL)

    prio_n = ra.net_class_info(nm)[0]
    chk_hs_win = 1 if prio_n in (1, 2, 3, 5) else 2
    ext_rad_sq = ra.wide_extra_rad_sq(w_tr) if prio_n == 4 else 0

    seed_grp = max(by_grp.keys(), key=lambda gk: len(by_grp[gk]))
    connected_pts: list[tuple[int, int, int]] = []
    pt_to_ctr: dict[tuple[int, int, int], tuple[float, float]] = {}

    # Seed from connected pads AND existing board tracks belonging to seed_grp
    for pidx in by_grp[seed_grp]:
        pp = plist[pidx]
        pcx = (pp[0] + pp[2]) * 0.5
        pcy = (pp[1] + min(pp[3], 105.6)) * 0.5 if pp[5] else (pp[1] + pp[3]) * 0.5
        cl, cx, cy = ra.collect_pad_candidates(lib, grid, nid, pp, lcosts, allow_ov)
        for l0, x0, y0 in zip(cl[:6], cx[:6], cy[:6]):
            connected_pts.append((l0, x0, y0))
            pt_to_ctr[(l0, x0, y0)] = (pcx, pcy)

    seen_tpt = set()
    for li, tx, ty in trk_pts_by_grp.get(seed_grp, []):
        if lcosts[li] <= 0:
            continue
        itx, ity = ra.grid_idx(tx), ra.grid_idx(ty)
        tk = (li, itx, ity)
        if tk in seen_tpt:
            continue
        seen_tpt.add(tk)
        if allow_ov or lib.grid_query_cell(grid, li, itx, ity, nid, 0):
            connected_pts.append(tk)
            pt_to_ctr[tk] = (tx, ty)

    # Include vias of this net only when grid cell is legal for via/trace
    for vx, vy, _, _ in vias_by_net.get(nm, []):
        ivx, ivy = ra.grid_idx(vx), ra.grid_idx(vy)
        if nm in ("+12V_AUX_A", "+12V_AUX_B", "+0V95_SW", "+1V8_SW", "+3V3_CLK_A", "+3V3_CLK_B"):
            for li in range(6):
                if lcosts[li] > 0 and (allow_ov or lib.grid_query_cell(grid, li, ivx, ivy, nid, 0)):
                    connected_pts.append((li, ivx, ivy))

    rem_grps = [gk for gk in by_grp if gk != seed_grp]
    blockers: collections.Counter = collections.Counter()
    all_ok = True
    gnd_nid = net_id_map.get("GND", 0)
    while rem_grps:
        def gdist(gk):
            p = plist[by_grp[gk][0]]
            cxp, cyp = ((p[0] + p[2]) * 0.5) / CELL, ((p[1] + p[3]) * 0.5) / CELL
            return min(abs(cxp - qx) + abs(cyp - qy) for _ql, qx, qy in connected_pts) if connected_pts else 0.0

        rem_grps.sort(key=gdist)
        tgk = rem_grps.pop(0)
        ia = by_grp[tgk][0]
        sl, sx, sy = ra.collect_pad_candidates(lib, grid, nid, plist[ia], lcosts, allow_ov)
        if not sl:
            all_ok = False
            continue
        scx, scy = sum(sx) / len(sx), sum(sy) / len(sy)
        cands = sorted(connected_pts, key=lambda q: abs(q[1] - scx) + abs(q[2] - scy))[:160]
        gl, gx, gy = [q[0] for q in cands], [q[1] for q in cands], [q[2] for q in cands]
        if not gl:
            all_ok = False
            continue

        plen = lib.astar_route(
            grid, nid,
            (ctypes.c_int32 * len(sl))(*sl), (ctypes.c_int32 * len(sx))(*sx), (ctypes.c_int32 * len(sy))(*sy), len(sl),
            (ctypes.c_int32 * len(gl))(*gl), (ctypes.c_int32 * len(gx))(*gx), (ctypes.c_int32 * len(gy))(*gy), len(gl),
            lc_arr, 15, 1 if allow_ov else 0, ext_rad_sq, chk_hs_win,
            gx1, gy1, gx2, gy2, 180000 if allow_ov else 280000,
            out_l, out_x, out_y, 16384,
        )
        if plen <= 0:
            all_ok = False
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
            return False, blockers
        esegs, evias = ra.path_to_segs_and_vias(pls, pxs, pys, th, vh)
        end_c = pt_to_ctr.get((pls[-1], pxs[-1], pys[-1]))
        esegs = ra.add_pad_snap_segs(esegs, pls, pxs, pys, plist[ia], None, th, vh, end_center=end_c, lib=lib, grid=grid, nid=nid)
        if prio_n in (1, 2, 3, 5):
            pb_ref = plist[by_grp[seed_grp][0]]
            esegs = ra.split_segs_by_pad_proximity(esegs, nm, plist[ia], pb_ref, vh)
        add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm, esegs, evias, w_tr)
        if prio_n == 1:
            for _li, x1, y1, x2, y2, _, _ in esegs:
                if _li == 4:
                    lib.grid_stamp_seg_hard(grid, 3, x1, y1, x2, y2, 0.70, CELL)
        for pidx in by_grp[tgk]:
            pp = plist[pidx]
            pcx, pcy = (pp[0] + pp[2]) * 0.5, (pp[1] + pp[3]) * 0.5
            cl, cx, cy = ra.collect_pad_candidates(lib, grid, nid, pp, lcosts, False)
            for l0, x0, y0 in zip(cl[:4], cx[:4], cy[:4]):
                connected_pts.append((l0, x0, y0))
                pt_to_ctr[(l0, x0, y0)] = (pcx, pcy)
        for k in range(0, plen, max(1, plen // 10)):
            connected_pts.append((pls[k], pxs[k], pys[k]))
    return all_ok, blockers


def prune_dangling_from_drc(board: pcbnew.BOARD, drc_dict: dict) -> int:
    """Delete DRC-reported track_dangling & via_dangling items (safe: board.Delete) except on unconnected nets."""
    open_nets = set(extract_unconn_nets(drc_dict))
    bad_trk_uuids = set()
    bad_via_uuids = set()
    for v in drc_dict.get("violations", []):
        vt = v.get("type")
        if vt not in ("track_dangling", "via_dangling"):
            continue
        for it in v.get("items", []):
            desc = it.get("description", "")
            nm = desc.split("[")[1].split("]")[0] if ("[" in desc and "]" in desc) else ""
            if nm and nm in open_nets:
                continue
            uid = it.get("uuid")
            if uid:
                if vt == "track_dangling":
                    bad_trk_uuids.add(uid)
                else:
                    bad_via_uuids.add(uid)
    if not bad_trk_uuids and not bad_via_uuids:
        return 0
    removed = 0
    for tr in list(board.GetTracks()):
        uid = str(tr.m_Uuid.AsString())
        if isinstance(tr, pcbnew.PCB_VIA):
            if uid in bad_via_uuids:
                board.Delete(tr)
                removed += 1
        elif uid in bad_trk_uuids:
            board.Delete(tr)
            removed += 1
    return removed


def finish_lcosts(nm: str) -> tuple[float, list[int], float, float]:
    """DRC-safe, Tier B controlled-impedance layer/width policy with strict L4=0 and L5=0 signal ban."""
    prio, w_tr, _g, _trunk_l, _sk, _lc, th, vh = ra.net_class_info(nm)
    if nm in ra.SW_POWER_NODES:
        return (0.35, [10, 0, 0, 0, 0, 0], 0.51, 0.58)
    if prio == 1:
        # AXLink: ALWAYS L1 launch + L6 stubless trunk ONLY (L3=L4=L5=L8=0!)
        return (0.155, [55, 0, 0, 0, 10, 0], 0.44, 0.48)
    if prio == 2:
        # SFP+: L3 trunk ONLY (L4=L5=L6=0!), exact Tier B 100 Ohm width
        return (0.124, [50, 10, 0, 0, 0, 50], 0.55, 0.45)
    if prio == 3:
        if nm.startswith(("SW_UP_TX", "SW_DN")) and "_RAW_" in nm:
            return (0.175, [0, 60, 0, 0, 0, 10], 0.36, 0.45)
        # PCIe Gen 3 & 100 MHz REFCLK: L3 trunk ONLY (L4=L5=L6=0!), exact Tier B 85 Ohm width
        is_clk = ("CLK" in nm or nm.startswith("XO_100M"))
        return (0.155, [50, 10, 0, 0, 0, 50], 0.70 if is_clk else 0.55, 0.45)
    if prio == 5:
        if "USB" in nm:
            # USB2 90 Ohm: shielded L3, short L1/L8 launch (ban L4/L5/L6!)
            return (0.140, [55, 10, 0, 0, 0, 50], 0.55, 0.45)
        return (0.120, [24, 10, 0, 0, 0, 0], 0.255, 0.43)
    if prio == 4:
        # Power nets: L1/L3/L8 + L6 strictly OUTSIDE ax_box (L4=L5=0!), plane-backed remote taps can use 0.20 mm!
        if nm in ("+3V3_A", "+3V3_B", "+3V3_CLK_A", "+3V3_CLK_B", "+3V3_STBY", "+1V8_SW", "+0V95_SW", "+12V_SLOT", "+12V_SLOT_PROT", "+3V3_SW", "+5V0_M0", "+5V0_M1", "+5V0_M2", "+5V0_M3"):
            w_p = 0.20
        elif nm in ra.HEAVY_ROUTED_PWR:
            w_p = 0.35
        else:
            w_p = max(0.25 if nm in ra.LIGHT_ROUTED_PWR else 0.30, min(w_tr, 0.35))
        return (w_p, [12, 20, 0, 0, 24, 12], w_p * 0.5 + 0.22, max(0.47, w_p * 0.5 + 0.37))
    # Low-speed control: L1/L3/L8 + L6 strictly OUTSIDE ax_box (L4=L5=0!), th >= 0.235 mm
    return (0.102, [12, 16, 0, 0, 20, 12], max(0.235, th), 0.46)


def finish_board(lib, cfg: tuple, scratch: pathlib.Path) -> dict:
    _bkey, out_dir, proj_name, w_mm, h_mm, edge_pts, _fx, _bs, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    drc_json = scratch / f"finish_drc_{proj_name}.json"

    board = pcbnew.LoadBoard(str(pcb_path))
    gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors = build_grid_from_board(lib, board, w_mm, h_mm, is_pcb_a)

    diff_pairs = ra.find_diff_pairs(pads_by_net)
    diff_pair_net_set = {x for pn in diff_pairs for x in pn}

    # 1. Remove any non-GND/non-CHASSIS_GND tracks involved in DRC collisions/crossings
    drc0 = run_drc_json(pcb_path, drc_json)
    ripped_for_clr = set()
    for v in drc0.get("violations", []):
        if v.get("type") in ("clearance", "shorting_items", "tracks_crossing", "holes_co_located"):
            for it in v.get("items", []):
                desc = it.get("description", "")
                if "[" in desc and "]" in desc:
                    nm = desc.split("[")[1].split("]")[0]
                    if nm and nm not in ("GND", "CHASSIS_GND") and not nm.startswith("+") and nm not in diff_pair_net_set and not net_is_protected_pair(nm):
                        ripped_for_clr.add(nm)
    for nm in sorted(ripped_for_clr):
        if nm in net_id_map:
            remove_net_from_board_and_grid(lib, board, grid, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm)

    # Plane pads are already stitched by route_astar using board_geometry.
    # Do not recreate the old point connections across the new series fuses.
    # 3. Refill all 8 zones natively with fresh ZONE_FILLER before iterative route pass
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # 4. Iteratively route all unconnected non-GND/non-CHASSIS_GND nets with STRICT MONOTONIC ROLLBACK!
    # Never displace one leg of a differential pair to close an unrelated net.
    # The single-net repair path cannot restore pair spacing or length matching.
    for rnd in range(4):
        if rnd == 0 and not ripped_for_clr:
            drc = drc0
        else:
            pcbnew.SaveBoard(str(pcb_path), board)
            drc = run_drc_json(pcb_path, drc_json)
        unconn_nets = [nm for nm in extract_unconn_nets(drc) if nm not in ("GND", "CHASSIS_GND")]
        if not unconn_nets:
            break
        if rnd > 0 or ripped_for_clr:
            lib.grid_destroy(grid)
            gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors = build_grid_from_board(lib, board, w_mm, h_mm, is_pcb_a)
        min_rip_prio = 4 if rnd < 2 else (2 if rnd == 2 else 1)
        gnd_nid_f = net_id_map.get("GND", 0)
        for nm in unconn_nets:
            w_tr, lcosts, th, vh = finish_lcosts(nm)
            prev_seg_n = len(segs_by_net[nm])
            prev_via_n = len(vias_by_net[nm])
            prev_item_n = len(tr_items_by_net[nm])
            ok, _ = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors, nm, is_pcb_a, w_tr, lcosts, th, vh, allow_ov=False)
            if ok:
                new_v = vias_by_net[nm][prev_via_n:]
                pn_m = ra.net_class_info(nm)[0]
                if pn_m in (1, 2, 3, 5) and new_v and gnd_nid_f > 0:
                    ret_v = ra.place_gnd_return_vias_near(lib, grid, gnd_nid_f, new_v, gnd_anchors, 0.80 if pn_m == 1 else 0.95)
                    if ret_v:
                        add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "GND", [], ret_v, 0.127)
                continue
            # Roll back partial attempt cleanly
            ra.stamp_net_geometry(lib, grid, net_id_map[nm], segs_by_net[nm][prev_seg_n:], vias_by_net[nm][prev_via_n:], -1)
            for it in tr_items_by_net[nm][prev_item_n:]:
                board.Delete(it)
            segs_by_net[nm] = segs_by_net[nm][:prev_seg_n]
            vias_by_net[nm] = vias_by_net[nm][:prev_via_n]
            tr_items_by_net[nm] = tr_items_by_net[nm][:prev_item_n]
            # Targeted rip-up of <= 10 blocking nets with STRICT MONOTONIC TRANSACTIONAL ROLLBACK!
            _, blk = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors, nm, is_pcb_a, w_tr, lcosts, th, vh, allow_ov=True)
            ripped = [
                id_to_net[b] for b, _cnt in blk.most_common()
                if id_to_net[b] not in ("GND", "CHASSIS_GND")
                and id_to_net[b] not in diff_pair_net_set
                and id_to_net[b] != nm
                and ra.net_class_info(id_to_net[b])[0] >= min_rip_prio
                and not id_to_net[b].startswith("SW_M")
            ][:8]
            if not ripped:
                continue
            saved = {}
            for rnm in ripped:
                orig_trks = []
                orig_arcs = []
                orig_vias = []
                for it in tr_items_by_net.get(rnm, []):
                    if isinstance(it, pcbnew.PCB_VIA):
                        vp = it.GetPosition()
                        orig_vias.append((int(vp.x), int(vp.y), int(it.GetWidth(pcbnew.F_Cu)), int(it.GetDrill())))
                    elif isinstance(it, pcbnew.PCB_ARC):
                        sp, mp, ep = it.GetStart(), it.GetMid(), it.GetEnd()
                        orig_arcs.append((int(it.GetLayer()), int(sp.x), int(sp.y), int(mp.x), int(mp.y), int(ep.x), int(ep.y), int(it.GetWidth())))
                    else:
                        sp, ep = it.GetStart(), it.GetEnd()
                        orig_trks.append((int(it.GetLayer()), int(sp.x), int(sp.y), int(ep.x), int(ep.y), int(it.GetWidth())))
                saved[rnm] = (list(segs_by_net[rnm]), list(vias_by_net[rnm]), orig_trks, orig_arcs, orig_vias)
                remove_net_from_board_and_grid(lib, board, grid, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, rnm)
            prev_seg_n = len(segs_by_net[nm])
            prev_via_n = len(vias_by_net[nm])
            prev_item_n = len(tr_items_by_net[nm])
            ok_main, _ = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors, nm, is_pcb_a, w_tr, lcosts, th, vh, allow_ov=False)
            tx_ok = ok_main
            if tx_ok:
                for rnm in ripped:
                    rw, rlc, rth, rvh = finish_lcosts(rnm)
                    ok_r, _ = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors, rnm, is_pcb_a, rw, rlc, rth, rvh, allow_ov=False)
                    if not ok_r:
                        tx_ok = False
                        break
            if not tx_ok:
                # Full transactional rollback: undo nm additions + undo ALL partial rnm routes + restore ALL ripped nets with EXACT original widths/drills!
                ra.stamp_net_geometry(lib, grid, net_id_map[nm], segs_by_net[nm][prev_seg_n:], vias_by_net[nm][prev_via_n:], -1)
                for it in tr_items_by_net[nm][prev_item_n:]:
                    board.Delete(it)
                segs_by_net[nm] = segs_by_net[nm][:prev_seg_n]
                vias_by_net[nm] = vias_by_net[nm][:prev_via_n]
                tr_items_by_net[nm] = tr_items_by_net[nm][:prev_item_n]
                for rnm in ripped:
                    remove_net_from_board_and_grid(lib, board, grid, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, rnm)
                for rnm, (rs, rv, orig_trks, orig_arcs, orig_vias) in saved.items():
                    nobj_r = net_objs[rnm]
                    new_it = []
                    for ly_r, sx_r, sy_r, ex_r, ey_r, w_r in orig_trks:
                        t = pcbnew.PCB_TRACK(board)
                        t.SetNet(nobj_r)
                        t.SetLayer(ly_r)
                        t.SetWidth(w_r)
                        t.SetStart(pcbnew.VECTOR2I(sx_r, sy_r))
                        t.SetEnd(pcbnew.VECTOR2I(ex_r, ey_r))
                        board.Add(t)
                        new_it.append(t)
                    for ly_r, sx_r, sy_r, mx_r, my_r, ex_r, ey_r, w_r in orig_arcs:
                        a = pcbnew.PCB_ARC(board)
                        a.SetNet(nobj_r)
                        a.SetLayer(ly_r)
                        a.SetWidth(w_r)
                        a.SetStart(pcbnew.VECTOR2I(sx_r, sy_r))
                        a.SetMid(pcbnew.VECTOR2I(mx_r, my_r))
                        a.SetEnd(pcbnew.VECTOR2I(ex_r, ey_r))
                        board.Add(a)
                        new_it.append(a)
                    for vx_r, vy_r, vd_r, vdr_r in orig_vias:
                        v = pcbnew.PCB_VIA(board)
                        v.SetNet(nobj_r)
                        v.SetViaType(pcbnew.VIATYPE_THROUGH)
                        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                        v.SetWidth(vd_r)
                        v.SetDrill(vdr_r)
                        v.SetPosition(pcbnew.VECTOR2I(vx_r, vy_r))
                        board.Add(v)
                        new_it.append(v)
                    ra.stamp_net_geometry(lib, grid, net_id_map[rnm], rs, rv, 1)
                    segs_by_net[rnm].extend(rs)
                    vias_by_net[rnm].extend(rv)
                    tr_items_by_net[rnm].extend(new_it)
                continue
            # Transaction committed: now safely place twin GND return vias for any newly added HS/CLK vias!
            if gnd_nid_f > 0:
                for tnm in [nm] + ripped:
                    pn_t = ra.net_class_info(tnm)[0]
                    if pn_t in (1, 2, 3, 5) and vias_by_net[tnm]:
                        ret_v = ra.place_gnd_return_vias_near(lib, grid, gnd_nid_f, vias_by_net[tnm], gnd_anchors, 0.80 if pn_t == 1 else 0.95)
                        if ret_v:
                            add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "GND", [], ret_v, 0.127)
        board.SynchronizeNetsAndNetClasses(True)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # 5. Post-finish signal-loop pruning, collinear smoothing/coalescing, curved PCB_ARC fillets, & dangling cleanup!
    ax_box = (66.5, 0.0, 237.5, 55.0) if is_pcb_a else (77.5, 0.0, 243.5, 55.0)
    ra.trim_and_split_tracks(board)
    loops_broken, _ = ra.prune_signal_loops(board)
    # Rebuild grid from clean post-finish board before smoothing & arc filleting
    lib.grid_destroy(grid)
    gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, gnd_anchors = build_grid_from_board(lib, board, w_mm, h_mm, is_pcb_a)
    jogs_collapsed, collinear_merged = ra.smooth_and_coalesce_tracks(
        board, lib, grid, net_id_map, diff_pair_net_set, ax_box
    )
    arc_stats = ra.fillet_corners_to_arcs(board, lib, grid, net_id_map, diff_pairs, ax_box)

    board.SynchronizeNetsAndNetClasses(True)
    for _clean in range(3):
        ra.trim_and_split_tracks(board)
        lb_c, _ = ra.prune_signal_loops(board)
        loops_broken += lb_c
        board.SynchronizeNetsAndNetClasses(True)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard(str(pcb_path), board)
        drc_c = run_drc_json(pcb_path, drc_json)
        n_del = prune_dangling_from_drc(board, drc_c)
        n_vdel = ra.prune_unanchored_vias(board)
        if not n_del and not n_vdel and not lb_c:
            break
    # Save + reload board so KiCad 10 rebuilds internal R-tree/connectivity graph cleanly before final zone fill!
    pcbnew.SaveBoard(str(pcb_path), board)
    board = pcbnew.LoadBoard(str(pcb_path))
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(pcb_path), board)
    geom_audit = ra.audit_route_geometry(board)
    drc_final = run_drc_json(pcb_path, drc_json)
    lib.grid_destroy(grid)

    v = drc_final.get("violations", [])
    u = drc_final.get("unconnected_items", [])
    sev = dict(collections.Counter(x["severity"] for x in v))
    types = dict(collections.Counter((x["severity"], x["type"]) for x in v))
    return {
        "board": proj_name,
        "ripped_for_clr": sorted(ripped_for_clr),
        "still_open": sorted(extract_unconn_nets(drc_final)),
        "pair_geometry": ra.audit_pair_lengths(board, diff_pairs, set(extract_unconn_nets(drc_final))),
        "drc_sev": sev,
        "drc_types": {f"{k[0]}:{k[1]}": c for k, c in types.items()},
        "unconnected": len(u),
        "unconn_nets": extract_unconn_nets(drc_final),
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
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["a", "b", "both"], default="both")
    args = ap.parse_args()
    scratch = build_pcbs.DEFAULT_SCRATCH
    scratch.mkdir(parents=True, exist_ok=True)
    lib = ra.compile_router()
    cfgs = build_pcbs.board_configs()
    targets = [cfgs[0]] if args.only == "a" else ([cfgs[1]] if args.only == "b" else cfgs)
    for cfg in targets:
        res = finish_board(lib, cfg, scratch)
        print(f"FINISH {cfg[2]}:", json.dumps(res))


if __name__ == "__main__":
    main()
