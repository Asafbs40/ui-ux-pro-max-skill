# OBSOLETE since v3.8 (2026-12-23): the custom wiring PCB was cancelled; s43v2.py no longer reads pcb_routes.json.
# The harness is routed by harness_route.py -> harness_routes.json. Kept for the record.
"""VEXAR S-43 chassis PCB: net list and a small grid router (v3.3).

The chassis PCB is the wiring loom: every wire from the XIAO harness, the cell, the servo, the motor
and the lamp boards lands on a pad, and copper on the board joins them. This script lays that copper
so it can be seen and checked; s43v2.py reads pcb_routes.json and draws it.

Stack-up (4-layer, 1.6 mm, JLC standard):
  F.Cu  signals (D0..D5, motor outputs, LED returns)    0.2 mm signal, 0.6 mm motor
  In1   GND plane (whole board)
  In2   battery power: BAT (cell -> switch) and VSYS (switch -> loads), 0.8 mm
  B.Cu  brand art only (isolated exposed silver), no nets

Net list = firmware/README.md "חיבורים" (the pin map the firmware is written against):
  D0 GPIO1 front lamp via 220R, D1 GPIO2 servo signal, D2/D3 GPIO3/4 DRV8833 AIN1/AIN2,
  D4 GPIO5 rear lamp via 220R, D5 GPIO6 battery sense (100k/100k divider), BAT+ to the XIAO
  battery pads, DRV8833 VM and servo +, GND common.

Router: A* on a 0.1 mm grid, 8 directions (45 deg copper), obstacles grown by clearance + half the
trace width. Clearances: 0.2 copper-copper, 0.3 to the board edge and to holes, 0.25 to other parts'
footprints. Run from cad/: <venv python> pcb_route.py  -> pcb_routes.json + pcb_routes.png
"""
import heapq
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from shapely import prepared

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s43v2 as m  # noqa: E402

G = 0.1                                   # grid, mm
CL_CU, CL_EDGE, CL_PART = 0.2, 0.3, 0.25

# ---------------------------------------------------------------- pads (x, y, w, h), F.Cu unless noted
HP_Y, HP_X0, HP_P = 15.55, 33.0, 1.27     # XIAO harness strip along the left sill (the cell covers y < 15.1)
HARNESS = ["GND", "BAT", "D1", "D0", "D4", "D2", "D3", "D5"]   # D1 (servo, outer) leaves first; v3.5 D4 before D2/D3: it now heads to the pod plug at the front
PADS = {f"H_{n}": (HP_X0 + i * HP_P, HP_Y, 0.6, 0.8) for i, n in enumerate(HARNESS)}
PADS.update({
    # v3.5 quick assembly: the leads plug into JST headers (pads = header pins, 1.0 SH / 2.0 PH pitch)
    "SRV_GND": (19.6, 10.0, 0.6, 1.2), "SRV_V": (20.6, 10.0, 0.6, 1.2), "SRV_SIG": (21.6, 10.0, 0.6, 1.2),  # J1 SH 3p servo
    "LF_A": (-6.0, -1.4, 0.6, 1.2), "LF_K": (-5.0, -1.4, 0.6, 1.2),                                        # J2 SH 2p front lamps
    "M_1": (19.4, -11.6, 1.0, 1.6), "M_2": (21.4, -11.6, 1.0, 1.6),                                        # J3 PH 4p rear pod: motor
    "LR_A": (17.4, -11.6, 1.0, 1.6), "LR_K": (15.4, -11.6, 1.0, 1.6),                                      #                    rear lamps
    "R5_T": (44.3, HP_Y, 0.4, 0.5), "R5_M": (45.3, HP_Y, 0.4, 0.5), "R5_B": (46.3, HP_Y, 0.4, 0.5),          # 2x 100k 0402 in line
    "DRV_AIN1": (31.3, -4.85, 0.25, 0.5), "DRV_AIN2": (32.3, -4.85, 0.25, 0.5),
    "DRV_AOUT1": (31.0, -9.15, 0.3, 0.5), "DRV_AOUT2": (32.6, -9.15, 0.3, 0.5),
    "DRV_VM": (29.75, -7.0, 0.5, 0.3),
    "SW_1": (29.4, -13.2, 0.6, 0.5), "SW_2": (33.4, -13.2, 0.6, 0.5),                                       # slide switch: BAT in, VSYS out
    "CELL_P": (56.3, 3.2, 0.9, 1.2), "CELL_N": (56.3, 5.2, 0.9, 1.2),                                       # cell connector (batt_pads)
    "CB_P": (26.4, -6.6, 0.6, 1.6),                                                                         # bulk cap +
})
# vias to the planes / power layer (x, y), Ø0.6 pad, 0.3 drill
VIAS = {
    "GND": [(33.0, 14.5), (19.6, 8.7), (-5.0, -2.9), (15.4, -9.9), (46.3, 14.6), (57.3, 5.2)],
    "VSYS": [(34.27, 14.5), (20.6, 8.7), (44.3, 14.6), (29.75, -7.9), (33.4, -14.3)],
    "BAT": [(56.3, 2.0), (29.4, -14.3)],
}

# ---------------------------------------------------------------- nets: (name, layer, width, [pad-or-point, ...])
F_NETS = [
    ("D1", 0.2, ["H_D1", "SRV_SIG"]),           # routed front to back: the front-most pad takes the outer path
    ("D0", 0.2, ["H_D0", "LF_A"]),              # 220R on the front lamp board
    ("D2", 0.2, ["H_D2", "DRV_AIN1"]),
    ("D3", 0.2, ["H_D3", "DRV_AIN2"]),
    ("D4", 0.2, ["H_D4", "LR_A"]),              # 220R on the rear lamp board
    ("D5", 0.2, ["H_D5", "R5_M"]),
    ("AOUT1", 0.6, ["DRV_AOUT1", "M_1"]),
    ("AOUT2", 0.6, ["DRV_AOUT2", "M_2"]),
    ("GND_H", 0.4, ["H_GND", (33.0, 14.5)]),
    ("GND_SRV", 0.4, ["SRV_GND", (19.6, 8.7)]),
    ("GND_LF", 0.4, ["LF_K", (-5.0, -2.9)]),
    ("GND_LR", 0.4, ["LR_K", (15.4, -9.9)]),
    ("GND_R5", 0.3, ["R5_B", (46.3, 14.6)]),
    ("GND_CELL", 0.6, ["CELL_N", (57.3, 5.2)]),
    ("VSYS_H", 0.4, ["H_BAT", (34.27, 14.5)]),
    ("VSYS_SRV", 0.4, ["SRV_V", (20.6, 8.7)]),
    ("VSYS_R5", 0.3, ["R5_T", (44.3, 14.6)]),
    ("VSYS_VM", 0.6, ["DRV_VM", (29.75, -7.9)]),
    ("VSYS_SW", 0.6, ["SW_2", (33.4, -14.3)]),
    ("BAT_CELL", 0.6, ["CELL_P", (56.3, 2.0)]),
    ("BAT_SW", 0.6, ["SW_1", (29.4, -14.3)]),
]
IN2_NETS = [                                       # battery power on the inner layer
    ("BAT", 0.8, [(56.3, 2.0), (29.4, -14.3)]),
    ("VSYS", 0.8, [(33.4, -14.3), (29.75, -7.9)]),
    ("VSYS", 0.8, [(29.75, -7.9), (34.27, 14.5)]),
    ("VSYS", 0.8, [(34.27, 14.5), (44.3, 14.6)]),
    ("VSYS", 0.8, [(29.75, -7.9), (20.6, 8.7)]),
]


def board_and_holes():
    o = m.board_poly()
    voids = [sbox(m.WB_RANGE[0] - 4.7, m.MOTOR_Y - 3.8, 80, m.MOTOR_Y + 3.4)]                 # gear-well channel
    voids += [LineString([(x0, y), (x1, y)]).buffer(0.75) for x0, x1, y in m.POD_SLOTS]
    voids += [Point(x, y).buffer(0.75) for x, y in m.PCB_HOLES]
    voids += [Point(x, y).buffer(m.KP_PTH_D / 2) for x, y in m.KP_HOLES]
    voids += [Point(m.MAG_F_X, y).buffer(1.15) for y in m.MAG_F_Y]
    keep = [sbox(-6.0, s * 7.0, -2.8, s * 10.2) if s > 0 else sbox(-6.0, -10.2, -2.8, -7.0) for s in (1, -1)]   # Ti bulkhead legs: no copper
    return o, unary_union(voids), unary_union(keep)


def parts_top():
    """Top-side component bodies (x0, x1, y0, y1) that copper must not run under their pins."""
    return [(29.8, 33.8, -9.0, -5.0), (26.0, 29.5, -8.0, -5.2), (8.0, 11.0, -12.6, -10.6), (11.2, 13.2, -12.6, -10.6),
            (9.6, 12.8, -15.0, -13.4), (28.0, 34.7, -16.0, -13.4)] + \
           [(x - 0.8, x + 0.8, y - 0.4, y + 0.4) for x, y in m.PASSIVES if True] + \
           [(24.2, 25.0, -9.8, -8.2)]


def pt(t):
    return (PADS[t][0], PADS[t][1]) if isinstance(t, str) else t


def pad_poly(t):
    x, y, w, h = PADS[t]
    return sbox(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


class Grid:
    def __init__(self, allowed):
        b = allowed.bounds
        self.x0, self.y0 = b[0] - 1, b[1] - 1
        self.nx, self.ny = int((b[2] - b[0] + 2) / G) + 1, int((b[3] - b[1] + 2) / G) + 1
        xs = self.x0 + np.arange(self.nx) * G
        ys = self.y0 + np.arange(self.ny) * G
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        from shapely import contains_xy
        self.free = contains_xy(allowed, X.ravel(), Y.ravel()).reshape(self.nx, self.ny)

    def idx(self, p):
        return int(round((p[0] - self.x0) / G)), int(round((p[1] - self.y0) / G))

    def xy(self, i, j):
        return (round(self.x0 + i * G, 3), round(self.y0 + j * G, 3))

    def route(self, a, b):
        sa, sb = self.idx(a), self.idx(b)
        free = self.free
        moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        h = lambda p: math.hypot(p[0] - sb[0], p[1] - sb[1])
        g = {sa: 0.0}
        came = {}
        dirn = {sa: None}
        pq = [(h(sa), 0.0, sa)]
        while pq:
            f, gc, cur = heapq.heappop(pq)
            if cur == sb:
                break
            if gc > g.get(cur, 1e18):
                continue
            for dx, dy, c in moves:
                nb = (cur[0] + dx, cur[1] + dy)
                if not (0 <= nb[0] < self.nx and 0 <= nb[1] < self.ny):
                    continue
                if not free[nb] and nb != sb:
                    continue
                turn = 0.0 if dirn[cur] in (None, (dx, dy)) else 0.6          # fewer bends
                ng = gc + c + turn
                if ng < g.get(nb, 1e18):
                    g[nb] = ng
                    came[nb] = cur
                    dirn[nb] = (dx, dy)
                    heapq.heappush(pq, (ng + h(nb), ng, nb))
        if sb not in came and sa != sb:
            return None
        path = [sb]
        while path[-1] != sa:
            path.append(came[path[-1]])
        path.reverse()
        pts = [self.xy(*p) for p in path]
        out = [pts[0]]                                                       # keep the corners only
        for k in range(1, len(pts) - 1):
            d1 = (round(pts[k][0] - pts[k - 1][0], 3), round(pts[k][1] - pts[k - 1][1], 3))
            d2 = (round(pts[k + 1][0] - pts[k][0], 3), round(pts[k + 1][1] - pts[k][1], 3))
            if d1 != d2:
                out.append(pts[k])
        out.append(pts[-1])
        out[0], out[-1] = a, b
        return out


def route_layer(nets, board, holes, keep, fixed, layer):
    """Route nets one by one; `fixed` = copper already on the layer [(geom, net)]."""
    done = []
    for name, w, ends in nets:
        a, b = pt(ends[0]), pt(ends[1])
        base = name.split("_")[0]
        obst = [board.exterior.buffer(CL_EDGE + w / 2), holes.buffer(CL_EDGE + w / 2), keep.buffer(CL_CU + w / 2)]
        if layer == "F":
            obst += [sbox(x0, y0, x1, y1).buffer(CL_PART + w / 2) for x0, x1, y0, y1 in parts_top()]
        for geom, net in fixed + done:
            if net.split("_")[0] != base:
                obst.append(geom.buffer(CL_CU + w / 2))
        allowed = board.difference(unary_union(obst))
        for e in ends:                                                       # own terminals are reachable
            p = pad_poly(e) if isinstance(e, str) else Point(e).buffer(0.3)
            allowed = allowed.union(p.buffer(0.15)).union(Point(pt(e)).buffer(w))
        gr = Grid(allowed)
        path = gr.route(a, b)
        if path is None:
            raise SystemExit(f"no route for {name} on {layer}")
        geom = LineString(path).buffer(w / 2, cap_style=1, join_style=1)
        done.append((geom, name))
        yield dict(net=name, layer=layer, width=w, path=[list(p) for p in path], length=round(LineString(path).length, 2))


def main():
    board, holes, keep = board_and_holes()
    board_ok = board.difference(holes)
    pads_f = [(pad_poly(k), k.split("_")[0] if not k.startswith("H_") else k[2:]) for k in PADS]
    # net of each pad for the obstacle test: harness pads carry their signal name
    padnet = {}
    for k in PADS:
        padnet[k] = {"H_GND": "GND", "H_BAT": "VSYS", "SRV_GND": "GND", "SRV_V": "VSYS", "SRV_SIG": "D1", "LF_A": "D0", "LF_K": "GND",
                     "M_1": "AOUT1", "M_2": "AOUT2", "LR_A": "D4", "LR_K": "GND", "R5_T": "VSYS", "R5_M": "D5", "R5_B": "GND", "DRV_AIN1": "D2", "DRV_AIN2": "D3", "DRV_AOUT1": "AOUT1",
                     "DRV_AOUT2": "AOUT2", "DRV_VM": "VSYS", "SW_1": "BAT", "SW_2": "VSYS", "CELL_P": "BAT", "CELL_N": "GND",
                     "CB_P": "VSYS"}.get(k, k[2:] if k.startswith("H_") else k)
    fixed_f = [(pad_poly(k), padnet[k]) for k in PADS]
    fixed_f += [(Point(v).buffer(0.3), n) for n, vs in VIAS.items() for v in vs]
    # D0 and D4 legs share the base name with their LED legs; GND_*/VSYS_*/BAT_* stubs share the plane name
    def base(n):
        return {"D0": "D0", "D4": "D4"}.get(n.split("_")[0], n.split("_")[0])
    F = [(n, w, e) for n, w, e in F_NETS]
    routes = []
    done = []
    for name, w, ends in F:
        res = list(route_layer([(name, w, ends)], board, holes, keep,
                               [(g, nn) for g, nn in fixed_f if base(nn) != base(name)] + done, "F"))
        r = res[0]
        routes.append(r)
        done.append((LineString(r["path"]).buffer(w / 2), name))
    fixed_in2 = [(Point(v).buffer(0.3), n) for n, vs in VIAS.items() for v in vs if n == "GND"]
    done2 = []
    for name, w, ends in IN2_NETS:
        r = list(route_layer([(name, w, ends)], board, holes, keep, fixed_in2 + [(g, n) for g, n in done2 if n != name], "In2"))[0]
        routes.append(r)
        done2.append((LineString(r["path"]).buffer(w / 2), name))
    # ---- independent check: copper to copper of different nets, copper to edge / holes
    issues = []
    cu = [(LineString(r["path"]).buffer(r["width"] / 2), r["net"], r["layer"]) for r in routes]
    for i in range(len(cu)):
        gi, ni, li = cu[i]
        if gi.distance(board.exterior) < CL_EDGE - 0.06 or gi.distance(holes) < CL_EDGE - 0.06:
            issues.append(f"{ni}: edge/hole {min(gi.distance(board.exterior), gi.distance(holes)):.2f}")
        for j in range(i + 1, len(cu)):
            gj, nj, lj = cu[j]
            if li == lj and base(ni) != base(nj):
                d = gi.distance(gj)
                if d < CL_CU - 0.06:
                    issues.append(f"{ni}/{nj} {li}: {d:.2f}")
        if li == "F":
            for g, nn in fixed_f:
                if base(nn) != base(ni) and gi.distance(g) < CL_CU - 0.06:
                    issues.append(f"{ni} to pad/via {nn}: {gi.distance(g):.2f}")
    gnd_plane = board.buffer(-0.5).difference(holes.buffer(0.5))
    for vs in (VIAS["VSYS"], VIAS["BAT"]):                                   # antipads in the GND plane
        for v in vs:
            gnd_plane = gnd_plane.difference(Point(v).buffer(0.55))
    out = dict(stackup="v3.4: 4-layer 0.6 on a 0.9 6061 plate (+0.1 polyimide): F.Cu signals, In1 GND plane, In2 BAT/VSYS, B.Cu GND (brand art is laser-engraved in the plate)",
               pads={k: list(v) + [padnet[k]] for k, v in PADS.items()},
               vias={k: [list(p) for p in v] for k, v in VIAS.items()},
               routes=routes,
               gnd_plane=[list(c) for c in gnd_plane.exterior.coords] if gnd_plane.geom_type == "Polygon" else
               [list(c) for c in max(gnd_plane.geoms, key=lambda g: g.area).exterior.coords],
               gnd_holes=[[list(c) for c in h.coords] for h in (gnd_plane if gnd_plane.geom_type == "Polygon" else
                                                                  max(gnd_plane.geoms, key=lambda g: g.area)).interiors],
               check=dict(clearance_cu=CL_CU, clearance_edge=CL_EDGE, issues=issues))
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "pcb_routes.json"), "w") as f:
        json.dump(out, f, indent=1)
    for r in routes:
        print(f"{r['layer']:4} {r['net']:9} w {r['width']}  {r['length']:6.1f} mm  {len(r['path'])} pts")
    print("issues:", issues or "none")
    plot(out, board, holes)


COL = {"D0": "#f2f2f2", "D1": "#ffd23f", "D2": "#ff8c42", "D3": "#ff6b1a", "D4": "#ff3b5c", "D5": "#b388ff",
       "AOUT1": "#ff8c42", "AOUT2": "#ff6b1a", "GND": "#5f6b7a", "VSYS": "#e63946", "BAT": "#c1121f"}


def plot(out, board, holes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(16, 7.2), dpi=150)
    fig.patch.set_facecolor("#0e0f11"); ax.set_facecolor("#0e0f11")
    bx, by = board.exterior.xy
    ax.fill(bx, by, color="#16181b", zorder=0); ax.plot(bx, by, color="#3a3d42", lw=1)
    for h in (holes.geoms if hasattr(holes, "geoms") else [holes]):
        hx, hy = h.exterior.xy; ax.fill(hx, hy, color="#0e0f11", zorder=1)
    gx, gy = zip(*out["gnd_plane"]); ax.fill(gx, gy, color="#5f6b7a", alpha=0.10, zorder=1)
    for r in out["routes"]:
        n = r["net"].split("_")[0]
        p = np.array(r["path"])
        ax.plot(p[:, 0], p[:, 1], color=COL.get(n, "#aaa"), lw=r["width"] * 9, solid_capstyle="round",
                ls="-" if r["layer"] == "F" else (0, (2, 1.2)), alpha=0.95 if r["layer"] == "F" else 0.8, zorder=3)
    for k, (x, y, w, h, net) in out["pads"].items():
        ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, color="#d8dde2", zorder=4))
    for n, vs in out["vias"].items():
        for x, y in vs:
            ax.add_patch(plt.Circle((x, y), 0.3, color=COL[n], zorder=5)); ax.add_patch(plt.Circle((x, y), 0.15, color="#0e0f11", zorder=6))
    lab = [("XIAO harness\nGND BAT D1 D0 D2..D5", 37.4, 17.3), ("servo", 20.2, 7.3), ("front lamps", -8.0, -3.0),
           ("DRV8833", 31.8, -3.4), ("motor + rear lamp", 36.0, -15.2), ("switch", 31.3, -17.1), ("cell", 58.4, 4.2),
           ("D5 divider", 45.3, 17.3), ]
    for t, x, y in lab:
        ax.text(x, y, t, color="#c9ccd1", fontsize=8, ha="center", va="center", zorder=7)
    from matplotlib.lines import Line2D
    leg = [Line2D([0], [0], color=COL[k], lw=3, label=l) for k, l in
           (("D0", "D0 front lamps"), ("D1", "D1 servo"), ("D2", "D2/D3 motor drive in"), ("AOUT1", "motor out 0.6"),
            ("D4", "D4 rear lamps"), ("D5", "D5 battery sense"))] + \
          [Line2D([0], [0], color=COL["VSYS"], lw=3, ls=(0, (2, 1.2)), label="In2 VSYS (after switch)"),
           Line2D([0], [0], color=COL["BAT"], lw=3, ls=(0, (2, 1.2)), label="In2 BAT (cell to switch)"),
           Line2D([0], [0], color=COL["GND"], lw=6, alpha=.4, label="In1 GND plane")]
    ax.legend(handles=leg, loc="lower right", fontsize=7.5, facecolor="#16181b", edgecolor="#3a3d42", labelcolor="#c9ccd1", ncol=3)
    ax.set_aspect("equal"); ax.set_xlim(-15, 76); ax.set_ylim(-19.5, 19.5); ax.invert_xaxis()
    ax.set_title("VEXAR S-43 chassis PCB: wiring by copper (top view, front at right). Camera: flex straight to the XIAO Sense; antenna: U.FL coax", color="#e6e8eb", fontsize=10)
    ax.tick_params(colors="#6b7078", labelsize=7)
    for s in ax.spines.values(): s.set_color("#3a3d42")
    fig.tight_layout()
    fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out_v2", "renders", "pcb_wiring_top.png"),
                facecolor=fig.get_facecolor())


if __name__ == "__main__":
    main()
