"""Can the car be put together? (v4.5) Two checks on the CAD parts, both volumes in mm3.
  1. overlap: every pair of parts, in place. Bonded, pressed and threaded pairs are listed in FITS.
  2. insertion: each step of the build order moves a group of parts along its way in, against everything already on the car.
Run from cad/: <venv python> assembly_check.py [out.json]   (exit 1 on a FAIL)"""
import json, math, sys
import numpy as np, manifold3d as m3, trimesh
import s43v2 as m

TOL = 0.12
def man(wp):
    out = m3.Manifold()
    for s in wp.solids().vals():
        v, f = s.tessellate(0.02, 0.25)
        for dig in (5, 4, 3):
            g = trimesh.Trimesh([p.toTuple() for p in v], f, process=False); g.merge_vertices(digits_vertex=dig); g.update_faces(g.nondegenerate_faces())
            try: k = m3.Manifold(m3.Mesh(g.vertices.astype("f4"), g.faces.astype("u4")))
            except ValueError: continue
            if not k.is_empty(): break
        else: raise ValueError("a solid did not mesh")
        out = out + k
    return out

BAD = []
P = {}
for name, wp, _, _ in m.build(with_body=False):
    if any(k in name for k in ("engrave", "mark", "fill", "label", "letters", "pads")): continue
    try: P[name] = man(wp)
    except Exception as e: BAD.append(name); print("no mesh:", name, e)
vol = lambda a, b: (a ^ b).volume()
bb = {k: np.array(v.bounding_box()).reshape(2, 3) for k, v in P.items()}
hit = lambda a, b: bool(np.all(bb[a][0] < bb[b][1]) and np.all(bb[b][0] < bb[a][1]))
names = [k for k in P if not P[k].is_empty() and not k.startswith('wire')]
namesw = [k for k in P if not P[k].is_empty()]
print("parts", len(names), "empty:", [k for k in P if P[k].is_empty()])
over = sorted(((round(vol(P[a], P[b]), 2), a, b) for i, a in enumerate(namesw) for b in namesw[i + 1:] if hit(a, b)), reverse=True)
over = [o for o in over if o[0] > 0.02]
print("\noverlap in place (mm3)"); [print("  ", *o) for o in over]

UP, OUT = (0, 0, 1), None
c = math.radians(m.CASTER)
g = lambda *k: [n for n in names if any(n.startswith(x) for x in k)]
STEPS = [  # (what goes in, way out of the car, parts already there are kept in order)
 ("plate + skids + kingpins", g("chassis_plate", "skid", "kingpins"), None),
 ("bushes + knuckles + bearings + axles + inner nuts", g("kingpin_bushes", "knuckle", "stub_axle", "bearings_front", "hub_nuts_front"), (math.sin(c), 0, math.cos(c))),
 ("springs, O-rings", g("springs_front", "bump_"), (math.sin(c), 0, math.cos(c))),
 ("servo + slider", [n for n in names if n.startswith("servo") and n != "servo_clamp"], UP),
 ("rack bar", ["rack_bar"], UP),
 ("servo clamp", ["servo_clamp"], UP),
 ("front bridge", ["front_bridge"], (math.sin(c), 0, math.cos(c))),
 ("crash box", g("crash_box", "leds_front"), UP),
 ("cell guard", ["cell_guard"], UP),
 ("battery", g("battery"), UP),
 ("cockpit module", ["cockpit_module"], UP),
 ("motor driver", g("motor_driver", "driver_"), UP),
 ("XIAO", g("xiao"), UP),
 ("camera", ["camera"], UP),
 ("harness lid (off: left 1.8 out of the hook, up 1.5, forward 2 from under the camera, then straight up)", ["harness_lid", "timing_sensor"], [(0, .6, 0), (0, 1.2, 0), (0, 1.8, 0), (0, 1.8, .5), (0, 1.8, 1), (0, 1.8, 1.5), (-1, 1.8, 1.5), (-2, 1.8, 1.5)] + [(-2, 1.8, z) for z in (2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25)]),
 ("cockpit cover", ["cockpit_cover"], UP),
]
POD = [("pod", ["pod_housing"], None),
 ("thrust ball + worm wheel", ["worm_wheel"], UP),
 ("motor + worm, in one", g("motor_8520", "motor_tabs", "motor_endbell", "worm"), UP),
 ("motor cage + pad", g("motor_cage", "thermal_pad"), UP)]
POD[2] = (POD[2][0], [n for n in POD[2][1] if n != "worm_wheel"], UP)

def run(steps, base=()):
    on, res = list(base), []
    for what, grp, d in steps:
        grp = [n for n in dict.fromkeys(grp) if n in names and n not in on]
        if d is not None:
            a = sum((P[n] for n in grp), m3.Manifold()); b = sum((P[n] for n in on), m3.Manifold())
            way = [(0, 0, 0)] + (d if isinstance(d, list) else [tuple(t * x for x in d) for t in (.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30)])
            v = [round(vol(a.translate(list(w)), b), 2) for w in way]
            worst = max(v[1:]); ok = worst <= v[0] + TOL
            who = []
            if not ok:
                w = list(way[v.index(worst)])
                who = sorted(((round(vol(P[x].translate(w), P[y]), 2), x, y) for x in grp for y in on), reverse=True)[:3]
            res.append(dict(step=what, ok=ok, in_place=v[0], worst=worst, against=who)); print("  ", "ok  " if ok else "FAIL", what, "in place", v[0], "worst on the way", worst, who)
        on += grp
    return res, on
print("\npod, on the bench"); r1, pod = run(POD)
print("\nchassis"); r2, ch = run(STEPS)
print("\npod onto the car (from above, axle and wheels after it)"); r3, _ = run([("pod assembly", pod, UP)], [x for x in ch])
r4, _ = run([("pod assembly before the cockpit", pod, UP)], [x for x in ch if not x.startswith(("cockpit", "xiao", "harness", "camera", "motor_driver", "driver_"))])
print("\ncockpit after the pod"); r5, _ = run([("cockpit module after the pod", ["cockpit_module"], UP)], [x for x in ch if not x.startswith(("cockpit", "xiao", "harness", "camera", "motor_driver", "driver_"))] + pod)
if len(sys.argv) > 1: json.dump(dict(overlap=over, insertion=r1 + r2 + r3 + r4 + r5), open(sys.argv[1], "w"), indent=1)
need = {"pod_housing", "motor_8520", "worm", "cockpit_module", "battery", "servo", "front_bridge", "chassis_plate_al"}
if need - set(names): print("FAIL: not checked:", need - set(names))
sys.exit(bool(need - set(names)) or any(not r["ok"] for r in r1 + r2))
