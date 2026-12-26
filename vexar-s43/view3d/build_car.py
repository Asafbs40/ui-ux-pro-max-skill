"""The car in 3D: chassis v4.4 and the WR-1 shell, as one HTML file.
    WR1=<work dir of cad/render/studio_prep.py> python build_car.py out.html
Do not publish the result: the WR-1 shell is on hold until the attorney clears it (../CLAUDE.md)."""
import os, pickle, sys
import numpy as np
from pack import Pack, simplify, weld
W = os.environ["WR1"]; K = 61.5 / 2.52
G = {  # id: names (prefix), explode vector (mm)
    "wires": (("wire_", "connectors"), (0, 0, 9)),
    "plate": (("chassis_plate", "skid", "flush_screws", "screws_ti", "cell_guard"), (0, 0, -14)),
    "camera": (("camera", "wire_camera"), (-6, 0, 48)),
    "brain": (("xiao", "antenna", "wire_antenna"), (6, 0, 40)),
    "cockpit": (("cockpit", "harness_lid", "deck_badge"), (0, 0, 24)),
    "driver": (("motor_driver", "driver_cap"), (0, -26, 10)),
    "battery": (("battery",), (0, 34, 6)),
    "motor": (("motor", "thermal", "cage_screws", "worm", "thrust"), (22, -8, 26)),
    "pod": (("pod_", "leds_rear", "magnets_rear", "mag_studs_rear", "mag_nuts_rear", "tail_badge", "rear_axle", "bearings_rear", "rear_hubs"), (34, 0, 0)),
    "crash": (("crash_box", "leds_front", "magnets_front", "mag_studs_front", "mag_nuts_front"), (-44, 0, 0)),
    "steering": (("servo", "rack_bar", "tie_rods"), (-4, 0, 30)),
    "front": (("front_bridge", "kingpin", "springs", "bump", "knuckle", "stub_axle", "bearings_front"), (-22, 0, 14)),
    "wheels": (("rim", "tyre", "cap", "letters"), None)}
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
    if c in ("#d6d8db", "#e6e6e6", "#c9a24a", "#8d939b", "#c8ccd2", "#a9aeb5", "#d0d3d6", "#9aa0a8", "#2a2b2e", "#c9ccd1", "#a4a8ad"): return .30, .9
    return .62, 0


pk = Pack(); d = np.load(W + "/shell.npz"); f, g, n = d["f"], d["g"].copy(), d["n"]; g[(g == 2) & (d["v"][f].mean(1)[:, 0] > 1)] = 4
SH = {0: ("paint", "#0b5fd0", .30, .6), 1: ("glass", "#050607", .05, 0), 2: ("head", "#e9eef5", .15, 0), 3: ("dark", "#0d0e10", .55, 0), 4: ("tail", "#c40a0a", .2, 0), 5: ("emblem", "#e6e8ea", .25, .6), 6: ("carbon", "#141618", .28, .1), 7: ("sig", "#f4f6f8", .3, 0)}
for q in np.unique(g):
    m = g == q; V, N, F = weld(d["v"] * K, n[m], f[m]); name, c, r, me = SH[int(q)]; pk.add(V, N, F, g="shell", k=name, c=c, r=r, m=me)
box = {}; tot = 0
for name, v, ff, c in pickle.load(open(W + "/chassis.pkl", "rb")):
    v = np.asarray(v, float) * K; ff = np.asarray(ff); gr = group(name); c = c if isinstance(c, str) else "#444444"
    if name.startswith("rim"): c = "#f1f2f2"
    big = len(ff); target = None
    if name.startswith("springs"): target = 14000
    elif name.startswith("mag_studs"): target = 3000
    elif name.startswith("wire"): target = max(500, big // 4)
    elif name.startswith("bump_o"): target = 1500
    V, N, F = simplify(v, ff, target, 30); r, me = look(name, c); ex = G[gr][1]
    if gr == "wheels": ex = (-16 if "front" in name else 16, 36 * np.sign(v[:, 1].mean()), 0); ex = tuple(float(x) for x in ex)
    pk.add(V, N, F, g=gr, k=name, c=c, r=r, m=me, e=ex)
    lo, hi = box.get(gr, (v.min(0), v.max(0))); box[gr] = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
gb = {k: [[round(float(x), 1) for x in a] for a in b] for k, b in box.items()}
sv = d["v"] * K; data = dict(boxes=gb, shell=[sv.min(0).round(2).tolist(), sv.max(0).round(2).tolist()], wb=61.5); print({k: b for k, b in gb.items()}, data["shell"])
pk.html("car.js", "style.css", "VEXAR S-43 · 3D", data, sys.argv[1])
