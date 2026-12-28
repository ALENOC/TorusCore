#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Deterministic surgical post-route finisher for TorusCore-A4 Rev. 1.4.

Preserves all coupled differential pairs and continuous 1 oz power planes while:
1. Ripping & rerouting any tiny clearance-violating non-pair tracks from DRC JSON.
2. Stitching local B.Cu/F.Cu power pads directly into underlying 1 oz planes
   (e.g. U_3V3_A.5/6 -> L8 +12V_AUX_A, U_3V3_B.5/6 -> L8 +12V_AUX_B,
   C_SW095_0..MID1 bus -> L4 +0V95_SW, L5 +12V_SLOT island stitch).
3. Routing all remaining unconnected nets with exact DRC-safe halos and
   targeted rip-up-and-reroute (up to 24 blockers, respecting L2/L7 GND planes
   and L6 AXLink exclusivity).
4. Pruning unanchored dangling stubs, refilling all 8 zones natively, and saving.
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
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.30, CELL, 0, 0, 1)
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.45, CELL, 0, 1, 1)

    def stamp_pads(plist, nid):
        fine = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) <= 0.32]
        coarse = [p for p in plist if min(p[2] - p[0], p[3] - p[1]) > 0.32]
        for sub, th, vh in ((fine, 0.165, 0.35), (coarse, 0.175, 0.35)):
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
    for hx, hy, hr, _nm in pth_holes:
        lib.grid_stamp_circle(grid, 0x3F, hx, hy, hr + 0.36, CELL, 0, 1, 1)

    segs_by_net: dict[str, list] = collections.defaultdict(list)
    vias_by_net: dict[str, list] = collections.defaultdict(list)
    tr_items_by_net: dict[str, list] = collections.defaultdict(list)
    for tr in list(board.GetTracks()):
        nm = tr.GetNetname()
        if not nm or nm not in net_id_map:
            continue
        tr_items_by_net[nm].append(tr)
        if isinstance(tr, pcbnew.PCB_VIA):
            vp = tr.GetPosition()
            vd = TO_MM(tr.GetWidth(pcbnew.F_Cu))
            v_th = vd * 0.5 + 0.175
            v_vh = vd + 0.14
            vias_by_net[nm].append((TO_MM(vp.x), TO_MM(vp.y), v_th, v_vh))
        else:
            li = LAYER_TO_IDX.get(tr.GetLayer())
            if li is None:
                continue
            s, e = tr.GetStart(), tr.GetEnd()
            tw = TO_MM(tr.GetWidth())
            # Exact safe halo (+0.072 covers 0.102 track half-width + 0.020 diagonal rounding!)
            t_th = tw * 0.5 + 0.178
            t_vh = tw * 0.5 + 0.355
            if ra.net_class_info(nm)[0] == 2 and li == 1:
                t_th = tw * 0.5 + 0.32
            segs_by_net[nm].append((li, TO_MM(s.x), TO_MM(s.y), TO_MM(e.x), TO_MM(e.y), t_th, t_vh))

    for nm in set(segs_by_net) | set(vias_by_net):
        ra.stamp_net_geometry(lib, grid, net_id_map[nm], segs_by_net[nm], vias_by_net[nm], 1)

    return gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net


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


def add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm: str, segs: list, vias: list, w_mm: float):
    nobj = net_objs[nm]
    nid = net_id_map[nm]
    new_items = []
    for lidx, x1, y1, x2, y2, _, _ in segs:
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetNet(nobj)
        t.SetLayer(ROUTE_LAYERS[lidx])
        t.SetWidth(MM(w_mm))
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        board.Add(t)
        new_items.append(t)
    for vx, vy, _, _ in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetNet(nobj)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetWidth(MM(0.45))
        v.SetDrill(MM(0.20))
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

    # Also match zone outlines directly to PTH pads
    for i, (x1, y1, x2, y2, pm, _jp) in enumerate(pad_list):
        if pm != 0x3F:
            continue
        cp = pcbnew.VECTOR2I(MM((x1 + x2) * 0.5), MM((y1 + y2) * 0.5))
        for zi, z in enumerate(zones):
            zly = z.GetFirstLayer()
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
    icx, icy = int(round(cx / CELL)), int(round(cy / CELL))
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
            segs = [(li, cx, cy, vx, vy, 0.225, 0.42)] if math.hypot(vx - cx, vy - cy) > 0.02 else []
            vias = [(vx, vy, 0.42, 0.58)]
            add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm, segs, vias, 0.102)
            return True
    return False


def route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, nm: str, is_pcb_a: bool, w_tr: float, lcosts: list[int], th: float, vh: float, allow_ov: bool = False) -> tuple[bool, set[int]]:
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
        itx, ity = int(round(tx / CELL)), int(round(ty / CELL))
        tk = (li, itx, ity)
        if tk in seen_tpt:
            continue
        seen_tpt.add(tk)
        if allow_ov or lib.grid_query_cell(grid, li, itx, ity, nid, 0):
            connected_pts.append(tk)
            pt_to_ctr[tk] = (tx, ty)

    # Include vias of this net only when grid cell is legal for via/trace
    for vx, vy, _, _ in vias_by_net.get(nm, []):
        ivx, ivy = int(round(vx / CELL)), int(round(vy / CELL))
        if nm in ("+12V_AUX_A", "+12V_AUX_B", "+0V95_SW", "+1V8_SW", "+3V3_CLK_A", "+3V3_CLK_B"):
            for li in range(6):
                if lcosts[li] > 0 and (allow_ov or lib.grid_query_cell(grid, li, ivx, ivy, nid, 0)):
                    connected_pts.append((li, ivx, ivy))

    rem_grps = [gk for gk in by_grp if gk != seed_grp]
    blockers: set[int] = set()
    all_ok = True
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
            lc_arr, 15, 1 if allow_ov else 0, 0, 0, gw - 1, gh - 1, 1500000,
            out_l, out_x, out_y, 16384,
        )
        if plen <= 0:
            all_ok = False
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
            return False, blockers
        esegs, evias = ra.path_to_segs_and_vias(pls, pxs, pys, th, vh)
        end_c = pt_to_ctr.get((pls[-1], pxs[-1], pys[-1]))
        esegs = ra.add_pad_snap_segs(esegs, pls, pxs, pys, plist[ia], None, th, vh, end_center=end_c)
        add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm, esegs, evias, w_tr)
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
    """Delete DRC-reported track_dangling tracks (safe: board.Delete) except on unconnected nets."""
    open_nets = set(extract_unconn_nets(drc_dict))
    bad_uuids = set()
    for v in drc_dict.get("violations", []):
        if v.get("type") != "track_dangling":
            continue
        for it in v.get("items", []):
            desc = it.get("description", "")
            nm = desc.split("[")[1].split("]")[0] if ("[" in desc and "]" in desc) else ""
            if nm and nm in open_nets:
                continue
            uid = it.get("uuid")
            if uid:
                bad_uuids.add(uid)
    if not bad_uuids:
        return 0
    removed = 0
    for tr in list(board.GetTracks()):
        if isinstance(tr, pcbnew.PCB_VIA):
            continue
        if str(tr.m_Uuid.AsString()) in bad_uuids:
            board.Delete(tr)
            removed += 1
    return removed


def prune_unanchored_vias(board: pcbnew.BOARD) -> int:
    """Delete vias outside pads touching < 2 copper layers (safe: board.Delete)."""
    pad_boxes: dict[str, list[tuple[float, float, float, float, int]]] = collections.defaultdict(list)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            nm = p.GetNetname()
            if not nm:
                continue
            x1, y1, x2, y2 = ra.pad_rect_mm(p)
            pad_boxes[nm].append((x1 - 0.15, y1 - 0.15, x2 + 0.15, y2 + 0.15, ra.pad_layer_mask(p)))
    trk_pts: dict[str, list[tuple[float, float, int]]] = collections.defaultdict(list)
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            continue
        nm = t.GetNetname()
        if not nm:
            continue
        ly = t.GetLayer()
        trk_pts[nm].append((TO_MM(t.GetStart().x), TO_MM(t.GetStart().y), ly))
        trk_pts[nm].append((TO_MM(t.GetEnd().x), TO_MM(t.GetEnd().y), ly))
    zones_by_net: dict[str, list] = collections.defaultdict(list)
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetname():
            zones_by_net[z.GetNetname()].append(z)
    removed = 0
    for tr in list(board.GetTracks()):
        if not isinstance(tr, pcbnew.PCB_VIA):
            continue
        nm = tr.GetNetname()
        vp = tr.GetPosition()
        vx, vy = TO_MM(vp.x), TO_MM(vp.y)
        layers_hit = set()
        in_pad = False
        for x1, y1, x2, y2, pm in pad_boxes.get(nm, ()):
            if x1 <= vx <= x2 and y1 <= vy <= y2:
                in_pad = True
                for li in range(6):
                    if pm & (1 << li):
                        layers_hit.add(ROUTE_LAYERS[li])
        if nm == "GND" and in_pad:
            continue
        for tx, ty, ly in trk_pts.get(nm, ()):
            if math.hypot(tx - vx, ty - vy) < 0.15:
                layers_hit.add(ly)
        for z in zones_by_net.get(nm, ()):
            zly = z.GetFirstLayer()
            if z.HitTestFilledArea(zly, vp, 0):
                layers_hit.add(zly)
        if len(layers_hit) < 2:
            board.Delete(tr)
            removed += 1
    return removed


def finish_board(lib, cfg: tuple, scratch: pathlib.Path) -> dict:
    _bkey, out_dir, proj_name, w_mm, h_mm, edge_pts, _fx, _bs, is_pcb_a = cfg
    pcb_path = out_dir / f"{proj_name}.kicad_pcb"
    drc_json = scratch / f"finish_drc_{proj_name}.json"

    board = pcbnew.LoadBoard(str(pcb_path))
    gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net = build_grid_from_board(lib, board, w_mm, h_mm, is_pcb_a)

    # 1. Remove any non-GND tracks involved in DRC collisions/crossings
    drc0 = run_drc_json(pcb_path, drc_json)
    ripped_for_clr = set()
    for v in drc0.get("violations", []):
        if v.get("type") in ("clearance", "shorting_items", "tracks_crossing", "holes_co_located"):
            for it in v.get("items", []):
                desc = it.get("description", "")
                if "[" in desc and "]" in desc:
                    nm = desc.split("[")[1].split("]")[0]
                    if nm and nm != "GND" and not net_is_protected_pair(nm):
                        ripped_for_clr.add(nm)
    for nm in sorted(ripped_for_clr):
        if nm in net_id_map:
            remove_net_from_board_and_grid(lib, board, grid, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, nm)

    # 2. Targeted plane-pad stitches before A*
    if is_pcb_a:
        # U_3V3_A.6 (+12V_AUX_A) -> L8 +12V_AUX_A (250..262, 9.0..26.0)
        try_stitch_pad_to_zone_via(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "+12V_AUX_A", 256.65, 22.75, 0, (250.0, 9.0, 262.0, 26.0), max_r=6.0)
        # U_POL_M0 VIN (+12V_AUX_A) at (91.2, 7.1) -> L8 +12V_AUX_A northern rail (88.0..228.0, 1.5..8.2)
        try_stitch_pad_to_zone_via(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "+12V_AUX_A", 91.2, 7.1, 0, (88.0, 1.5, 228.0, 8.2), max_r=4.0)
        # L5 +12V_SLOT island stitch (40..56, 79.5..95.5) connected to existing +12V_SLOT pad/via
        try_stitch_pad_to_zone_via(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "+12V_SLOT", 46.6, 102.1, 5, (40.0, 79.5, 56.0, 95.5), max_r=9.0)
        # C_SW095_0..MID1 (B.Cu X=35.9, Y=62.82..74.78) -> bridge strip & stitch into L4 +0V95_SW (40..50, 63..73)
        if "+0V95_SW" in net_id_map:
            fp_by_ref = {f.GetReference(): f for f in board.GetFootprints()}
            sw_pts = []
            for r in ("C_SW095_0", "C_SW095_1", "C_SW095_2", "C_SW095_3", "C_SW095_MID0", "C_SW095_MID1"):
                fp = fp_by_ref.get(r)
                if fp is not None:
                    for p in fp.Pads():
                        if p.GetNetname() == "+0V95_SW":
                            sw_pts.append((TO_MM(p.GetPosition().x), TO_MM(p.GetPosition().y)))
            sw_pts.sort(key=lambda q: q[1])
            for a, b in zip(sw_pts, sw_pts[1:]):
                if lib.grid_query_seg_ok(grid, 5, a[0], a[1], b[0], b[1], 0.0, CELL, net_id_map["+0V95_SW"]):
                    add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "+0V95_SW", [(5, a[0], a[1], b[0], b[1], 0.28, 0.45)], [], 0.25)
    else:
        # U_3V3_B.5 (+12V_AUX_B) -> L8/L5 +12V_AUX_B (2..217, 52..82)
        try_stitch_pad_to_zone_via(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, "+12V_AUX_B", 20.0, 58.25, 0, (2.0, 52.0, 217.0, 82.0), max_r=6.0)

    # 3. Refill all 8 zones natively before iterative route pass
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # 4. Iteratively route all unconnected non-GND nets (up to 6 passes with targeted rip-up)
    def finish_lcosts(nm: str) -> tuple[float, list[int], float, float]:
        prio, w_tr, _g, trunk_l, _sk, lc, th, vh = ra.net_class_info(nm)
        if nm in ra.SW_POWER_NODES:
            return (0.127, [10, 18, 0, 0, 0, 18], 0.31, 0.46)
        if prio == 1:
            return (0.135, [22, 22, 0, 0, 10, 22], 0.255, 0.43)
        if prio in (2, 3, 5):
            return (0.102, [14, 12, 24, 28, 0, 14], 0.230, 0.42)
        return (0.102, [12, 16, 24, 28, 0, 12], 0.228, 0.42)

    still_open = []
    for rnd in range(6):
        pcbnew.SaveBoard(str(pcb_path), board)
        drc = run_drc_json(pcb_path, drc_json)
        unconn_nets = [nm for nm in extract_unconn_nets(drc) if nm != "GND"]
        if not unconn_nets:
            break
        # Rebuild fresh grid every round after zone fill
        lib.grid_destroy(grid)
        gw, gh, grid, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net = build_grid_from_board(lib, board, w_mm, h_mm, is_pcb_a)
        still_open = []
        for nm in unconn_nets:
            w_tr, lcosts, th, vh = finish_lcosts(nm)
            prev_seg_n = len(segs_by_net[nm])
            prev_via_n = len(vias_by_net[nm])
            prev_item_n = len(tr_items_by_net[nm])
            ok, _ = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, nm, is_pcb_a, w_tr, lcosts, th, vh, allow_ov=False)
            if ok:
                continue
            # Roll back partial attempt cleanly
            ra.stamp_net_geometry(lib, grid, net_id_map[nm], segs_by_net[nm][prev_seg_n:], vias_by_net[nm][prev_via_n:], -1)
            for it in tr_items_by_net[nm][prev_item_n:]:
                board.Delete(it)
            segs_by_net[nm] = segs_by_net[nm][:prev_seg_n]
            vias_by_net[nm] = vias_by_net[nm][:prev_via_n]
            tr_items_by_net[nm] = tr_items_by_net[nm][:prev_item_n]
            # Targeted rip-up of up to 36 blocking non-protected tracks
            _, blk = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, nm, is_pcb_a, w_tr, lcosts, th, vh, allow_ov=True)
            ripped = [id_to_net[b] for b in sorted(blk) if id_to_net[b] != "GND" and id_to_net[b] != nm and not net_is_protected_pair(id_to_net[b])][:36]
            if not ripped:
                still_open.append(nm)
                continue
            saved = {}
            for rnm in ripped:
                saved[rnm] = (list(segs_by_net[rnm]), list(vias_by_net[rnm]), ra.net_class_info(rnm)[1])
                remove_net_from_board_and_grid(lib, board, grid, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, rnm)
            prev_seg_n = len(segs_by_net[nm])
            prev_via_n = len(vias_by_net[nm])
            prev_item_n = len(tr_items_by_net[nm])
            ok_main, _ = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, nm, is_pcb_a, w_tr, lcosts, th, vh, allow_ov=False)
            if not ok_main:
                # Roll back partial route on nm BEFORE restoring ripped blockers!
                ra.stamp_net_geometry(lib, grid, net_id_map[nm], segs_by_net[nm][prev_seg_n:], vias_by_net[nm][prev_via_n:], -1)
                for it in tr_items_by_net[nm][prev_item_n:]:
                    board.Delete(it)
                segs_by_net[nm] = segs_by_net[nm][:prev_seg_n]
                vias_by_net[nm] = vias_by_net[nm][:prev_via_n]
                tr_items_by_net[nm] = tr_items_by_net[nm][:prev_item_n]
                for rnm, (rs, rv, rw) in saved.items():
                    add_and_track_net(lib, board, grid, net_objs, net_id_map, segs_by_net, vias_by_net, tr_items_by_net, rnm, rs, rv, rw)
                still_open.append(nm)
                continue
            for rnm in ripped:
                rw, rlc, rth, rvh = finish_lcosts(rnm)
                ok_r, _ = route_net_direct(lib, board, grid, gw, gh, net_objs, net_id_map, id_to_net, pads_by_net, segs_by_net, vias_by_net, tr_items_by_net, rnm, is_pcb_a, rw, rlc, rth, rvh, allow_ov=False)
                if not ok_r:
                    still_open.append(rnm)
        filler.Fill(board.Zones())

    # 5. Iterative DRC-driven dangling track/via cleanup using safe board.Delete()
    board.SynchronizeNetsAndNetClasses(True)
    for _clean in range(3):
        filler.Fill(board.Zones())
        pcbnew.SaveBoard(str(pcb_path), board)
        drc_c = run_drc_json(pcb_path, drc_json)
        n_del = prune_dangling_from_drc(board, drc_c)
        n_vdel = prune_unanchored_vias(board)
        if not n_del and not n_vdel:
            break
    filler.Fill(board.Zones())
    board.SynchronizeNetsAndNetClasses(True)
    pcbnew.SaveBoard(str(pcb_path), board)
    drc_final = run_drc_json(pcb_path, drc_json)
    lib.grid_destroy(grid)

    v = drc_final.get("violations", [])
    u = drc_final.get("unconnected_items", [])
    sev = dict(collections.Counter(x["severity"] for x in v))
    types = dict(collections.Counter((x["severity"], x["type"]) for x in v))
    return {
        "board": proj_name,
        "ripped_for_clr": sorted(ripped_for_clr),
        "still_open": sorted(set(still_open)),
        "drc_sev": sev,
        "drc_types": {f"{k[0]}:{k[1]}": c for k, c in types.items()},
        "unconnected": len(u),
        "unconn_nets": extract_unconn_nets(drc_final),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["a", "b", "both"], default="both")
    args = ap.parse_args()
    scratch = pathlib.Path("/tmp/toruscore")
    scratch.mkdir(parents=True, exist_ok=True)
    lib = ra.compile_router()
    cfgs = build_pcbs.board_configs()
    targets = [cfgs[0]] if args.only == "a" else ([cfgs[1]] if args.only == "b" else cfgs)
    for cfg in targets:
        res = finish_board(lib, cfg, scratch)
        print(f"FINISH {cfg[2]}:", json.dumps(res))


if __name__ == "__main__":
    main()
