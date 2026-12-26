"""The app's own car: a low endurance-style coupe drawn from scratch, so no picture or 3D file in the public app shows a shell under the legal hold.
Same footprint, wheelbase and wheel size as the S-43 (mm, front axle at x=0, nose at -x, ground z=0), so the race model does not change.
    python neutral_car.py out.pkl      (needs bpy, numpy) -> [(material, vertices, triangles, corner normals)]"""
import math, pickle, sys
import bpy, bmesh, numpy as np
WB, R, TW = 61.5, 7.6, 7.4
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; MATS = {}
def mat(n): return MATS.setdefault(n, bpy.data.materials.new(n))
def obj(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); me.materials.append(mat(m)); me.validate(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons)); return o
ip = lambda x, P: np.interp(x, *zip(*P)); 
def sm(x, P, k=3.0):      # the control points, rounded
    d = np.linspace(-2, 2, 21); w = np.exp(-d * d); return sum(ip(x + a * k, P) * b for a, b in zip(d, w)) / w.sum()
def loft(name, xs, sec, m):
    S = [np.array(sec(x)) for x in xs]; n = len(S[0]); v = np.concatenate([np.c_[np.full(n, x), s] for x, s in zip(xs, S)]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n)]
    f += [tuple(range(n)), tuple(range((len(xs) - 1) * n, len(xs) * n))]; return obj(name, v, f, m)
W = [(-20.5, 15.0), (-17, 18.6), (-8, 20.6), (6, 21.2), (24, 19.8), (40, 20.0), (56, 21.5), (70, 21.5), (80, 20.4), (83.5, 19.4)]
TOP = [(-20.5, 7.6), (-14, 9.2), (0, 11.4), (12, 13.2), (30, 14.2), (50, 15.0), (66, 15.8), (83.5, 16.0)]
bump = lambda x, c, a, s: a * math.exp(-((x - c) / s) ** 2)
def body(x):
    w, t = float(sm(x, W)), float(sm(x, TOP)); zb = 3.4 + 2.2 * max(0, (x - 70) / 13.5) + 1.0 * max(0, (-14 - x) / 6.5); P = []; n = 21
    f = bump(x, .5, 7.6, 10.5) + bump(x, 61, 5.0, 14); waist = bump(x, 30, 1.6, 12)
    for j in range(n + 1):      # belly centre -> side -> top centre
        a = -math.pi / 2 + math.pi * j / n; c, s_ = math.cos(a), math.sin(a); y = w * abs(c) ** .42; zc = (zb + t) / 2; z = zc + (t - zc) * math.copysign(abs(s_) ** .55, s_)
        if s_ > 0: z += f * (math.exp(-((y - .80 * w) / (.27 * w)) ** 2) if y < .8 * w else 1) * s_ ** .4; y -= .5 * s_
        if -.5 < s_ < .55: y -= waist * (1 - abs(s_) / .55 if s_ > 0 else 1)
        P.append((y, z))
    P[0] = (0, zb); P[-1] = (0, P[-1][1]); return P + [(-y, z) for y, z in P[-2:0:-1]]
b = loft("body", np.r_[np.linspace(-20.5, -14, 9), np.linspace(-12.5, 78, 62), np.linspace(79, 83.5, 6)], body, "paint")
CT = [(4, 12.2), (12, 18.6), (21, 24.0), (30, 26.3), (38, 26.2), (50, 23.6), (62, 19.6), (74, 16.0)]; CW = [(4, 12.8), (14, 15.4), (30, 15.6), (46, 13.4), (60, 9.0), (74, 3.2)]
def cab(x):
    t, w = float(sm(x, CT, 2)), float(sm(x, CW, 2)); P = []; n = 12
    for j in range(n + 1): a = math.pi / 2 * j / n; P.append((w * math.cos(a) ** .55 * (1 - .20 * (j / n) ** .8) if j < n else 0, 11 + (t - 11) * math.sin(a) ** .72))
    return [(0, 11)] + P + [(-y, z) for y, z in P[-2::-1]]
g = loft("cabin", np.linspace(4, 74, 50), cab, "glass"); g.data.materials.append(mat("paint"))
for p in g.data.polygons:      # glass in front and at the sides, painted roof, pillars and engine cover
    c, n = p.center, p.normal
    if (c.x > 24 and abs(c.y) < 8.6 * (1 - max(0, c.x - 40) / 60) and n.z > .5) or c.x > 47 or c.z < 13.4 or (21.6 < c.x < 24.4 and abs(c.y) > 9): p.material_index = 1
def cyl(x, y0, y1, r, m, n=40, name="c"):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); v = np.concatenate([np.c_[x + r * np.cos(a), np.full(n, y), R + r * np.sin(a)] for y in (y0, y1)]); return obj(name, v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], m)
for x in (0, WB):      # wheel arches
    for s in (-1, 1):
        k = cyl(x, s * 13.7, s * 26, R + 1.15, "dark", 64); mo = b.modifiers.new("a", "BOOLEAN"); mo.object = k; mo.operation = "DIFFERENCE"; mo.solver = "EXACT"; k.hide_render = True; k["cut"] = 1
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(b.evaluated_get(dg)); b.modifiers.clear(); b.data = me
for o in [o for o in sc.objects if o.get("cut")]: bpy.data.objects.remove(o)
def box(x0, x1, y0, y1, z0, z1, m, dz=0, name="box"):      # dz: how much higher the back is
    v = [(x, y, z + (dz if x == x1 else 0)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; return obj(name, v, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], m, False)
for x in (0, WB):
    for s in (-1, 1):
        y1 = s * 21.6; y0 = y1 - s * TW; cyl(x, y0, y1, R - .35, "tyre"); cyl(x, y0 + s * .5, y1 - s * .5, R, "tyre"); cyl(x, y1 - s * 1.5, y1 + s * .06, 5.5, "dark", 32); cyl(x, y1 - s, y1 + s * .28, 1.5, "rim", 16)
        ring = np.linspace(0, 2 * np.pi, 41)[:-1]; v = np.concatenate([np.c_[x + r * np.cos(ring), np.full(40, y1 + s * d), R + r * np.sin(ring)] for r, d in ((5.75, .1), (5.75, .35), (5.0, .35), (5.0, -.6))]); obj("lip", v, [(a * 40 + i, a * 40 + (i + 1) % 40, (a + 1) * 40 + (i + 1) % 40, (a + 1) * 40 + i) for a in range(3) for i in range(40)], "rim")
        for q in range(10):
            a = q * math.pi / 5 + (.16 if q % 2 else -.16); d, e = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); P = [d * 1.0 + e * .42, d * 5.2 + e * .3, d * 5.2 - e * .3, d * 1.0 - e * .42]; v = [(x + p[0], y1 + s * h, R + p[1]) for h in (.3, -.5) for p in P]; obj("sp", v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "rim", False)
def plate(pts, z0, z1, m):      # outline in x, y
    n = len(pts); v = [(x, y, z) for z in (z0, z1) for x, y in pts]; return obj("pl", v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, False)
plate([(-21.6, -12), (-20.2, -17.6), (-12, -20.4), (-12, 20.4), (-20.2, 17.6), (-21.6, 12)], 2.5, 3.3, "dark")      # splitter
for s in (-1, 1): plate([(10, s * 18), (10, s * 20.6), (51, s * 20.9), (51, s * 18)], 2.6, 3.4, "dark")
for y in (-13, -6.5, 0, 6.5, 13): box(72, 84.4, y - .25, y + .25, 3.2, 7.4, "dark", 1.6)      # diffuser
box(80.6, 83.75, -17.6, 17.6, 9.2, 12.4, "dark"); box(83.2, 84.0, -18.4, 18.4, 13.0, 14.3, "tail"); box(-20.95, -19.4, -9.5, 9.5, 4.4, 6.4, "dark")
def wing(x):      # profile along the chord
    return x
c = np.linspace(0, 1, 13); th = 1.5 * (np.sqrt(c) - c) * 2; cam_ = -1.0 * np.sin(np.pi * c); X = 74.5 + 11 * c; Z = 24.0 + 1.9 * c + cam_; pr = [(x, z + t) for x, z, t in zip(X, Z, th)] + [(x, z - .3 * t) for x, z, t in zip(X[-2:0:-1], Z[-2:0:-1], th[-2:0:-1])]
n = len(pr); obj("wing", [(x, y, z) for y in (-19.6, 19.6) for x, z in pr], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "paint")
for s in (-1, 1):
    v = [(73.6, 21.2), (75, 27.2), (86.4, 28.4), (86.4, 22.2)]; obj("end", [(x, s * y, z) for y in (19.6, 20.3) for x, z in v], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "accent", False)
    v = [(70, 14.5), (76, 24.2), (80.5, 24.6), (77, 15)]; obj("st", [(x, s * y, z) for y in (8.2, 9.0) for x, z in v], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "dark", False)
    box(13.5, 16.2, min(s * 16.4, s * 19.6), max(s * 16.4, s * 19.6), 18.4, 20.4, "paint", .3); obj("ms", [(14.2, s * 13.6, 17.4), (15.6, s * 13.6, 17.4), (15.6, s * 13.6, 18.0), (14.2, s * 13.6, 18.0), (14.2, s * 17, 18.8), (15.6, s * 17, 18.8), (15.6, s * 17, 19.3), (14.2, s * 17, 19.3)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "dark", False)      # mirror
# head lamps: a slim blade lying on each fender, taken from the body surface itself
bpy.context.view_layer.update(); bv = b
for s in (-1, 1):
    for a, wd in ((0, 1.35), (2.6, .8)):
        L_ = []
        for u in np.linspace(0, 1, 12):
            y = 9.2 + 8.0 * u; x = -30.0; ok, p, nn, _ = bv.ray_cast((x, s * y, 6.7 + a + 1.9 * u), (1, 0, 0)); ok2, p2, n2, _ = bv.ray_cast((x, s * y, 6.7 + a + wd * (1 - .45 * u) + 1.9 * u), (1, 0, 0))
            if ok and ok2: L_ += [tuple(p + nn * .22), tuple(p2 + n2 * .22)]
        m = len(L_) // 2; obj("lamp", L_, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(m - 1)], "head")
out = {}
for o in sc.objects:
    me = o.data; me.calc_loop_triangles()
    b_ = bmesh.new(); b_.from_mesh(me); bmesh.ops.triangulate(b_, faces=b_.faces); b_.to_mesh(me); b_.free()
    me.set_sharp_from_angle(angle=math.radians(34)); v = np.array([q.co for q in me.vertices]); f = np.array([p.vertices[:] for p in me.polygons]); cn = np.array([c.vector for c in me.corner_normals]).reshape(-1, 3, 3)
    if o.name.startswith("lamp"): cn[cn[..., 0].mean(1) > 0] *= -1; 
    for i, sl in enumerate(o.material_slots):
        q = np.array([p.material_index for p in me.polygons]) == i
        if q.any(): out.setdefault(sl.material.name, []).append((v[f[q]].reshape(-1, 3), cn[q].reshape(-1, 3)))
res = []
for k, P in out.items():
    v, n = np.concatenate([p[0] for p in P]), np.concatenate([p[1] for p in P]); key = np.round(np.c_[v * 50, n * 60]).astype(int); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); res.append((k, v[i], inv.reshape(-1, 3), n[i])); print("@", k, len(i), len(inv) // 3)
A = np.concatenate([r[1] for r in res]); print("@size", A.min(0).round(1), A.max(0).round(1)); pickle.dump(res, open(sys.argv[1], "wb"))
