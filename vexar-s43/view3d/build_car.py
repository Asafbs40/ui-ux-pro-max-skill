"""The car in 3D: chassis v4.6 and the WR-1 shell in the eight cars of the livery set, as one HTML file.
    WR1=<work dir of cad/render/studio_prep.py> LIVERIES=<out dir of livery_set.py> python build_car.py out.html
Send the result by hand; do not publish or commit it (../CLAUDE.md)."""
import os, pickle, sys
import numpy as np
from pack import Pack, liveries, simplify
W = os.environ["WR1"]; K = 61.5 / 2.52
G = {  # id: names (prefix), explode vector (mm)
    "wires": (("wire_", "connectors"), (0, 0, 9)),
    "plate": (("chassis_plate", "skid", "flush_screws", "screws_ti", "cell_guard"), (0, 0, -14)),
    "camera": (("camera", "wire_camera"), (-6, 0, 48)),
    "brain": (("xiao", "antenna", "wire_antenna"), (6, 0, 40)),
    "cockpit": (("cockpit", "harness_lid", "deck_badge"), (0, 0, 24)),
    "driver": (("motor_driver", "driver_"), (0, -26, 10)),
    "battery": (("battery",), (0, 34, 6)),
    "motor": (("motor", "thermal", "cage_screws", "worm", "thrust"), (22, -8, 26)),
    "pod": (("pod_", "leds_rear", "magnets_rear", "tail_badge", "rear_axle", "bearings_rear", "hub_nuts_rear"), (34, 0, 0)),
    "crash": (("crash_box", "leds_front", "magnets_front"), (-44, 0, 0)),
    "steering": (("servo", "rack_bar", "tie_rods"), (-4, 0, 30)),
    "front": (("front_bridge", "bridge_", "kingpin", "springs", "bump", "knuckle", "stub_axle", "bearings_front", "hub_nuts_front"), (-22, 0, 14)),
    "wheels": (("rim", "tyre", "cap", "letters", "spokepaint"), None)}
ORDER = ["wires", "camera", "brain", "battery", "wheels", "motor", "driver", "pod", "crash", "steering", "front", "cockpit", "plate"]
# first match wins, in this order; exact cases that share a prefix
FIX = {"motor_driver": "driver", "driver_cap": "driver", "servo_clamp": "steering"}


def group(n):
    if n in FIX: return FIX[n]
    for g in ORDER:
        if n.startswith(G[g][0]): return g
    raise SystemExit("no group for " + n)


def look(n, c):      # roughness, metalness
    c = c.lower()
    if n.startswith(("tyre", "wire", "bump_o", "pod_gro")): return .75, 0
    if n in ("front_bridge", "motor_cage", "chassis_plate_al", "deck_badge"): return .38, .55
    if n.startswith("camera_lens"): return .05, .2
    if c in ("#d6d8db", "#e6e6e6", "#c9a24a", "#8d939b", "#c8ccd2", "#a9aeb5", "#d0d3d6", "#9aa0a8", "#2a2b2e", "#c9ccd1", "#a4a8ad", "#d9dce0", "#d8dadd"): return .30, .9
    return .62, 0


pk = Pack(); M_, LIV = liveries(W, os.environ["LIVERIES"], 2048)
for name, V, N, F, uv in M_: pk.add(V * K, N, F, uv=uv, g="shell", k=name, c={"body": "#ffffff", "glass": "#0b0d0f", "dark": "#0d0e10"}[name], r={"glass": .05, "dark": .55}.get(name, .28), m=0)
d = np.load(W + "/shell.npz")
box = {}; tot = 0
for name, v, ff, c in pickle.load(open(W + "/chassis.pkl", "rb")):
    v = np.asarray(v, float) * K; ff = np.asarray(ff); gr = group(name); c = c if isinstance(c, str) else "#444444"
    big = len(ff); target = None
    if name.startswith("springs"): target = 14000
    elif name.startswith("wire"): target = max(500, big // 4)
    elif name.startswith("bump_o"): target = 1500
    V, N, F = simplify(v, ff, target, 30); r, me = look(name, c); ex = G[gr][1]
    if gr == "wheels": ex = (-16 if "front" in name else 16, 36 * np.sign(v[:, 1].mean()), 0); ex = tuple(float(x) for x in ex)
    pk.add(V, N, F, g=gr, k=name, c=c, r=r, m=me, e=ex)
    lo, hi = box.get(gr, (v.min(0), v.max(0))); box[gr] = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
gb = {k: [[round(float(x), 1) for x in a] for a in b] for k, b in box.items()}
sv = d["v"] * K; data = dict(boxes=gb, shell=[sv.min(0).round(2).tolist(), sv.max(0).round(2).tolist()], wb=61.5, liv=LIV); print({k: b for k, b in gb.items()}, data["shell"])
pk.html("car.js", "style.css", "VEXAR S-43 · 3D", data, sys.argv[1])
