"""Photoreal 1:1 scene of VEXAR Circuit v3 (Blender 4.5 as a Python module, bpy, Cycles).

    python scene.py -- <outdir> <shots, comma separated> <samples>          RES=1920x1080 EXP=0 SCENERY=1
    shots: overview, cams, car, cartop, carramp, C1..C9, fpv, fpv2, fpv3, fpv4 (fpv, fpv2, fpv3 in the city, fpv4 in the desert), rally, street, stage, blvd; RALLY=0: all tarmac; LOOK=mature: realistic, grown-up set (mature.py)

Everything is built in millimetres from track_plan.py / deck.py and scaled once (0.001); the cars are the CAD model
out_v2/VEXAR_S43_v2.glb (chassis, no shell) at the same scale, so sizes in the picture are the real sizes.
Scenery: left half Negev desert with a cast rally road (rally.py), right half a city at night with a street (street.py), all light foam (no metal). It stays off the lanes, the pit, the ad slots and out from under the decks'
clear height. Smooth, matt, low-detail shapes on purpose: busy texture makes the car's JPEG frames bigger, which costs latency."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ARG = sys.argv[sys.argv.index("--") + 1:]
OUT, SHOTS, SPP = ARG[0], ARG[1].split(","), int(ARG[2]); SCENERY = os.environ.get("SCENERY", "1") == "1"
_photo = open(os.path.join(HERE, "..", "cad", "render", "blender_photo.py")).read().split("# studio:")[0]
g = {"__file__": os.path.join(HERE, "..", "cad", "render", "blender_photo.py"), "__name__": "photo"}
exec(compile(_photo, "blender_photo", "exec"), g)                      # imports the car, gives it its materials
import bpy, mathutils
sys.argv = ["x"]; sys.path.insert(0, HERE)
import track_plan as T, deck as D, rally as RY
RALLY = os.environ.get("RALLY", "1") == "1"; STAGE = RY.MASK if RALLY else np.zeros(len(T.C), bool); RZ = RY.height(T.s) if RALLY else np.zeros(len(T.C))      # rally stage: rally.py
_kh = np.unwrap(np.arctan2(*(np.roll(T.C, -1, 0) - np.roll(T.C, 1, 0)).T[::-1])); _kk = np.roll(_kh, -15) - np.roll(_kh, 15); _kk = ((_kk + math.pi) % (2 * math.pi) - math.pi) / (30 * T.LAP / len(T.C)); KS = np.convolve(np.r_[_kk[-25:], _kk, _kk[:25]], np.ones(51) / 51, "valid")
sc, mat, srgb, root = bpy.context.scene, g["mat"], g["srgb"], g["root"]
V = mathutils.Vector; rng = np.random.default_rng(7)

# ---- the car: one collection, instanced
bpy.context.view_layer.update()
_bb = np.array([list(o.matrix_world @ V(c)) for o in sc.objects if o.type == "MESH" and not o.name.startswith(("antenna", "wire")) for c in o.bound_box]) * 1000
CARBOX = [float(x) for x in (_bb[:, 0].min(), _bb[:, 0].max(), _bb[:, 1].min(), _bb[:, 1].max(), _bb[:, 2].max())]     # x nose, tail; y right, left; top (mm)
car = bpy.data.collections.new("car")
for o in [root] + list(root.children_recursive):
    for c in list(o.users_collection): c.objects.unlink(o)
    car.objects.link(o)


def place(i, e=0.0, name="car_i"):
    """Car with its front axle at centreline sample i, e mm left of the centreline, following the slope."""
    n = len(T.C); step = T.LAP / n; j = (i - int(61.5 / step)) % n
    def P(q):
        t = T.C[(q + 1) % n] - T.C[q - 1]; t = t / np.linalg.norm(t); c = T.C[q] + e * np.array([-t[1], t[0]]); return np.r_[c, T.Z[q] + RZ[q]]
    f, r = P(i), P(j); d = V(f - r).normalized()
    left = V((0, 0, 1)).cross(d).normalized(); up = d.cross(left)
    M = mathutils.Matrix((-d, -left, up)).transposed().to_4x4(); M.translation = V(f / 1000 + np.array([0, 0, .0002]))
    o = bpy.data.objects.new(name, None); o.instance_type = "COLLECTION"; o.instance_collection = car; sc.collection.objects.link(o); o.matrix_world = M
    return f / 1000, np.array(d), np.array(left)


# ---- meshes (mm in, m out)
def mesh(name, v, f, m, smooth=False, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(v, float) / 1000).tolist(), [], [list(map(int, q)) for q in f]); me.materials.append(m)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if col is not None:
        a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[col, np.ones(len(col))].ravel())
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


TN = np.roll(T.C, -1, 0) - np.roll(T.C, 1, 0); TN /= np.linalg.norm(TN, axis=1, keepdims=True); NR = np.c_[-TN[:, 1], TN[:, 0]]
def pt(i, e, dz): return np.c_[T.C[i] + e * NR[i], T.Z[i] + RZ[i] + dz]


def runs(mask):
    """Index runs of a mask on the closed lap, each one sample longer so that pieces meet."""
    n = len(mask)
    if mask.all(): return [np.r_[np.arange(n), 0]]
    s0 = int(np.where(~mask)[0][0]); idx = (np.arange(n) + s0) % n; m = mask[idx]; out = []; cur = []
    for q, on in zip(idx, m):
        if on: cur.append(q)
        elif cur: out.append(np.r_[cur, q]); cur = []
    return out + ([np.r_[cur, s0]] if cur else [])


def ribbon(name, mask, prof, m, every=1):
    """Sweep a closed cross-section prof [(e, dz), ...] along the lap where mask is true (2 points: a flat strip)."""
    for r in runs(mask):
        r = np.r_[r[:-1:every], r[-1]]; k = len(prof); v = np.concatenate([pt(r, e, dz) for e, dz in prof]); L = len(r); f = []
        for a in range(k if k > 2 else 1):
            b = (a + 1) % k; f += [(a * L + q, b * L + q, b * L + q + 1, a * L + q + 1) for q in range(L - 1)]
        mesh(name, v, f, m)


def box(name, c, size, m, rot=0.0):
    x, y, z = np.array(size) / 2; q = np.array([[a * x, b * y, d * z] for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]); ca, sa = math.cos(rot), math.sin(rot)
    q = np.c_[q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca, q[:, 2]] + np.array(c)
    return mesh(name, q, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)


def tube(name, a, b, ra, rb, m, k=14):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u)
    A = np.arange(k) / k * 2 * math.pi; ring = lambda c, r: c + r * (np.cos(A)[:, None] * u + np.sin(A)[:, None] * w)
    return mesh(name, np.r_[ring(a, ra), ring(b, rb)], [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))], m, smooth=False)


MATURE = os.environ.get("LOOK", "") == "mature"; import mature as MT      # the grown-up set, see mature.py
NIGHT = os.environ.get("MOOD", "night") == "night"      # the look only: same lamps on the road in both moods (see README)
asphalt = mat("asphalt", srgb("#3c4046"), 0, .74); import street as ST; _nt = asphalt.node_tree; _rgb = _nt.nodes.new("ShaderNodeRGB"); _rgb.outputs[0].default_value = (*srgb("#3c4046"), 1); ST.grain(_nt, _rgb.outputs[0], 26, .86, 1.12)
asphalt2 = mat("pit_asphalt", srgb("#34383e"), 0, .85); white = mat("line_white", srgb("#eef0f2"), 0, .6)
ply = mat("birch_ply", srgb("#1b1e23" if NIGHT else "#c9a877"), 0, .55); post = mat("post_wood", srgb("#2a2d32"), 0, .5); volt = mat("volt", srgb("#E4FF00"), 0, .4); blue = mat("blue", srgb("#0088FF"), 0, .4)
if NIGHT:                                   # light lines on the outside of the decks, below the road surface: never on the driver's own road, but the upper deck's line is visible from the ground floor
    blue = mat("blue_line", srgb("#0088FF"), 0, .4, emit=srgb("#0088FF"), estr=2.2)
conc, rockp = mat("concrete", srgb("#83868b"), 0, .85), mat("rock_post", srgb("#8c7559"), 0, .95)
black = mat("chk_black", srgb("#0c0e11"), 0, .5); led = mat("led", (1, 1, 1), 0, .5, emit=(1, .97, .92), estr=float(os.environ.get("LED", 9)))
rail = mat("clear_rail", (.9, .96, 1), 0, .03); rail.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .10
trim = mat("rail_edge", srgb("#dfeaf2"), 0, .2); tcol = mat("table_skirt", srgb("#15181c"), 0, .6)

if MATURE:
    def _g(n, h):
        m = mat(n, srgb(h), 0, .88); c = m.node_tree.nodes.new("ShaderNodeRGB"); c.outputs[0].default_value = (*srgb(h), 1); ST.grain(m.node_tree, c.outputs[0], 22, .82, 1.14); return m
    conc, rockp = _g("mt_conc", "#6c6d6e"), _g("mt_rockp", "#75624e"); blue = mat("mt_line", srgb("#9a9fa6"), 0, .5); trim = mat("mt_trim", srgb("#8b9198"), 0, .4)
W2 = T.TW / 2; up = T.Z > 1; allm = np.ones(len(T.C), bool); high = T.Z > 125
ribbon("road", ~up & ~STAGE, [(-W2, 1.0), (W2, 1.0)], asphalt); ribbon("road_up", up & ~STAGE, [(-W2, .5), (W2, .5)], asphalt)
for sg in (-1, 1): ribbon("edge", allm & ~STAGE, [(sg * (W2 - 12), 1.6), (sg * (W2 - 4), 1.6)], white)
dash = np.arange(len(T.C)) % 24 < 9; ribbon("dash", dash & ~STAGE, [(-3, 1.6), (3, 1.6)], white, 1)
dk = T.Z > 11; ribbon("deck", dk, [(-W2 - 20, -.6), (W2 + 20, -.6), (W2 + 20, -10), (-W2 - 20, -10)], ply, 1)
for nm, mk, m in (("fascia", up, conc),):
    for sg in (-1, 1): ribbon(nm, mk & ~STAGE, [(sg * (W2 + 20), -10), (sg * (W2 + 22), -10), (sg * (W2 + 22), -.8 if NIGHT else 2), (sg * (W2 + 20), -.8 if NIGHT else 2)], m)
trimd = mat("rail_edge_desert", srgb("#7a6f61" if MATURE else "#a8957a"), 0, .8)
# guard rails: both sides of everything raised, outer side (right of an anticlockwise lap) of the ground floor where it runs by the table edge
edge = np.minimum.reduce([T.C[:, 0], T.BX - T.C[:, 0], T.C[:, 1], T.BY - T.C[:, 1]]) < 330
for sg, mk in ((1, up), (-1, up | edge)):
    ribbon("rail", mk, [(sg * (W2 + 7), 0), (sg * (W2 + 9), 0), (sg * (W2 + 9), T.RAIL_H), (sg * (W2 + 7), T.RAIL_H)], rail)
    for mk_, m_ in ((mk & ~STAGE, trim), (mk & STAGE, trimd)): ribbon("rail_top", mk_, [(sg * (W2 + 6.5), T.RAIL_H), (sg * (W2 + 9.5), T.RAIL_H), (sg * (W2 + 9.5), T.RAIL_H + 1.5), (sg * (W2 + 6.5), T.RAIL_H + 1.5)], m_)
if NIGHT: ribbon("deck_under", dk, [(-W2 - 19, -10.4), (W2 + 19, -10.4)], mat("under_white", srgb("#f1f2f3"), 0, .9))      # white underside: bounces light onto the ground floor
for e_ in ((-115, 0, 115) if RALLY else (0,)): ribbon("under_led", T.Z > 90, [(e_ - 5, -11), (e_ + 5, -11)], led)      # three strips: a gravel-coloured road sends back less light than tarmac
U = D.supports()
for u in U:
    a, b, z = np.array(u["a"]), np.array(u["b"]), u["z"] - 10
    c = (a + b) / 2; pm = rockp if RALLY and c[0] < RY.SPLIT_X else conc
    for q in (a, b): tube("post", (*q, 0), (*q, z), 10, 10, pm)
    box("beam", (*c, z - 15), (np.linalg.norm(b - a) + 20, 20, 30), pm, math.atan2(*(b - a)[::-1]))
p = T.PIT["path"]; dv = np.gradient(p, axis=0); dv /= np.linalg.norm(dv, axis=1, keepdims=True); nn = np.c_[-dv[:, 1], dv[:, 0]] * T.PIT["w"] / 2; n = len(p)
mesh("pit", np.r_[np.c_[p + nn, np.full(n, .5)], np.c_[p - nn, np.full(n, .5)]], [(q, q + 1, n + q + 1, n + q) for q in range(n - 1)], asphalt2)
for j in range(T.PIT["boxes"]):
    x = T.PIT["x0"] + (j + .5) * (T.PIT["x1"] - T.PIT["x0"]) / T.PIT["boxes"]
    for a in (-65, 65): box("boxline", (x + a, T.PIT["y"] + 32, 1.2), (4, 56, 1), blue)
for j in range(10):
    for q in range(2): box("chk", (T.START_X + (q - .5) * 24, T.START_Y - W2 + (j + .5) * T.TW / 10, 1.8), (24, T.TW / 10, .6), white if (j + q) % 2 else black)
for j in range(4): box("grid", (T.START_X - 170 - j * 180, T.START_Y + (75 if j % 2 else -75), 1.8), (4, 90, .6), white)
# start gantry: wood and foam, 150 mm clear height, 80 mm past the line so that C4 sees the line itself
GX_ = T.START_X + 80
gy = (T.START_Y - W2 - 24, T.START_Y + W2 + 24)
for y in gy: box("gantry", (GX_, y, 85), (18, 14, 170), black)
if not (SCENERY and os.environ.get("DRESS", "1") == "1"): box("gantry_top", (GX_, T.START_Y, 176), (22, gy[1] - gy[0] + 14, 34), black); box("gantry_line", (GX_, T.START_Y, 158), (23, gy[1] - gy[0] + 14, 4), volt)
for j in range(5): box("start_light", (GX_ - 12, T.START_Y - 80 + 40 * j, 178), (3, 16, 16), g["M"]["led_r"])
if RALLY:
    import street as ST; ST.rally(globals())
# table and hangar floor
box("table", (3000, 1250, -45), (6000, 2500, 89), tcol); mesh("base", [(0, 0, -.2), (6000, 0, -.2), (6000, 2500, -.2), (0, 2500, -.2)], [(0, 1, 2, 3)], mat("ground", srgb("#a8967c"), 0, .95))
mesh("hangar", [(-9000, -9000, -900), (15000, -9000, -900), (15000, 12000, -900), (-9000, 12000, -900)], [(0, 1, 2, 3)], mat("hangar_floor", srgb("#0b0b0c" if MATURE else "#1a1d21"), 0, .9 if MATURE else .45))

# ---- scenery
if SCENERY:
    ADS = [s for s in json.load(open(os.path.join(HERE, "..", "broadcast", "ads.json")))["slots"] if s["kind"] == "ground"]
    R_ = 12.5; gx, gy_ = np.arange(0, 6000.1, R_), np.arange(0, 2500.1, R_); X, Y = np.meshgrid(gx, gy_); Q = np.c_[X.ravel(), Y.ravel()]
    def dist(A): return np.concatenate([np.sqrt(((q[:, None] - A[None]) ** 2).sum(2).min(1)) for q in np.array_split(Q, 60)])
    raised = T.C[T.Z > 1][::6]; zr = T.Z[T.Z > 1][::6]
    d = np.minimum(dist(T.C[T.Z <= 70][::6]) - W2 - 24, dist(T.PIT["path"][::6]) - T.PIT["w"] / 2 - 22)
    import dressing as DR
    DRESS = os.environ.get("DRESS", "1") == "1"; SIGNS = [s for s in json.load(open(os.path.join(HERE, "..", "broadcast", "ads.json")))["slots"] if s["kind"] == "board"]; GROUND = ADS
    if MATURE: SIGNS = [s for s in SIGNS if s["id"] in MT.BOARDS]; ADS = GROUND = []
    if DRESS and not MATURE:
        for x0, x1, y0, y1 in DR.PADS: d = np.minimum(d, np.hypot(np.maximum(np.abs(Q[:, 0] - (x0 + x1) / 2) - (x1 - x0) / 2, 0), np.maximum(np.abs(Q[:, 1] - (y0 + y1) / 2) - (y1 - y0) / 2, 0)) - 10)
    for s in ADS:
        w, h = s["size"] if s["rot"] in (0, 180) else s["size"][::-1]
        d = np.minimum(d, np.hypot(np.maximum(np.abs(Q[:, 0] - s["c"][0]) - w / 2, 0), np.maximum(np.abs(Q[:, 1] - s["c"][1]) - h / 2, 0)) - 12)
    for c in T.CAMS: d = np.minimum(d, np.hypot(Q[:, 0] - c[1], Q[:, 1] - c[2]) - 25) if c[3] < 1000 else d
    d = np.minimum(d, .8 * np.minimum.reduce([Q[:, 0], T.BX - Q[:, 0], Q[:, 1], T.BY - Q[:, 1]]))        # no cliff at the table edge
    cap = np.full(len(Q), 1e9)
    for ch in np.array_split(np.arange(len(Q)), 60):
        dd = np.sqrt(((Q[ch][:, None] - raised[None]) ** 2).sum(2)); cap[ch] = np.where(dd < W2 + 45, zr[None] - 95, 1e9).min(1)
    dr = np.maximum(dist(raised) - W2 - 45, 0)
    n2 = sum(a * np.sin(Q[:, 0] / l + p1) * np.cos(Q[:, 1] / (l * .8) + p2) for a, l, p1, p2 in ((1, 210, .4, 1.1), (.55, 105, 2.0, .3), (.3, 57, .7, 2.2)))
    H = np.clip(d, 0, None); H = 135 * (1 - np.exp(-(H / 85.0) ** 1.6)) * (0.8 + .28 * n2); H = np.minimum(H, np.maximum(cap, 0) + dr * 1.2); H = np.maximum(H, 0)
    mesa = np.floor(H / 34) * 34 + 34 * np.clip((H / 34 % 1 - .55) / .45, 0, 1) ** 1.5; H = .35 * H + .65 * mesa          # soft rock terraces
    H = (MT.canyon(globals(), d, cap, dr, n2) if MATURE else H).reshape(X.shape)
    for _ in range(2): H[1:-1, 1:-1] = (H[1:-1, 1:-1] * 4 + H[:-2, 1:-1] + H[2:, 1:-1] + H[1:-1, :-2] + H[1:-1, 2:]) / 8
    cx = RY.SPLIT_X + 26 * np.sin(Q[:, 1] / 61) + 14 * np.sin(Q[:, 1] / 23 + 1); CITY = (Q[:, 0] > cx) if RALLY else np.zeros(len(Q), bool); wc = np.clip((Q[:, 0] - cx + 170) / 170, 0, 1).reshape(X.shape); wc = wc * wc * (3 - 2 * wc) if RALLY else 0 * wc; H = H * (1 - wc) + 3.0 * wc      # flat city, dunes run out before it
    H = np.where(d.reshape(X.shape) <= 0, -.1, H); ny, nx = X.shape
    a, b, c = (np.array(srgb(h)) for h in (("#77644c", "#836a4d", "#a58d6b") if NIGHT else ("#a8967c", "#a98767", "#cdbda2"))); t = np.clip(H.ravel() / 150, 0, 1)[:, None]
    band = (.5 + .5 * np.sin(H.ravel() / 7.0))[:, None] * np.clip(t * 4, 0, 1) * .22
    col = np.where(t < .5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1)) * (1 - band)
    sand = mat("sand", (1, 1, 1), 0, .95); nt = sand.node_tree; vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; import street as ST; ST.grain(nt, vc.outputs[0], 38, .80, 1.18, .5)
    k = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    if MATURE: F_ = np.c_[k, k + 1, k + nx + 1, k + nx]; zat = MT.terrain(globals(), H, d, gx, gy_)
    else: mesh("terrain", np.c_[Q, H.ravel()], (F_ := np.c_[k, k + 1, k + nx + 1, k + nx])[~CITY[k]], sand, True, col)
    if CITY.any(): mesh("terrain_city", np.c_[Q, H.ravel()], F_[CITY[k]], ST.paving(globals()))
    # planting: only where nothing passes above; heights are true 1:43 (palm 8-10 m, acacia 4-5 m, shrub 1 m)
    leaf, leaf2, trunk, stone = mat("palm_leaf", srgb("#33452c" if NIGHT else "#5d7a3a"), 0, .8), mat("acacia_leaf", srgb("#3d4a30" if NIGHT else "#6f7f45"), 0, .9), mat("trunk", srgb("#6b4f35"), 0, .9), mat("limestone", srgb("#7d6b58" if MATURE else "#8d7a68" if NIGHT else "#d8c3a0"), 0, .9)
    camd = np.min([np.hypot(Q[:, 0] - c[1], Q[:, 1] - c[2]) for c in T.CAMS if c[3] < 1000], 0)
    postd = dist(np.array([u[k_] for u in U for k_ in "ab"])); hz = H.ravel()
    def ico(c, r, m, sq=.7, jit=.18, sub=2):
        import trimesh
        s = trimesh.creation.icosphere(subdivisions=sub, radius=1); v = s.vertices * (1 + rng.uniform(-jit, jit, (len(s.vertices), 1))) * [r, r * rng.uniform(.8, 1.2), r * sq] + c; mesh("blob", v, s.faces, m)
    def palm(x, y, z, h):
        lean = rng.uniform(-.09, .09, 2) * h; top = np.array([x + lean[0], y + lean[1], z + h]); mid = np.array([x + lean[0] * .3, y + lean[1] * .3, z + h * .5]); tube("trunk", (x, y, z - 4), mid, 5, 4, trunk, 8); tube("trunk", mid, top, 4, 3.2, trunk, 8)
        for q in range(13):
            A = q / 13 * 6.283 + rng.uniform(-.2, .2); L = h * rng.uniform(.34, .42); u = np.arange(6) / 5; dirn = np.array([math.cos(A), math.sin(A)]); lift = rng.uniform(.25, .6)
            cx = top[:2] + dirn * (u * L)[:, None]; cz = top[2] + L * (lift * u - 1.05 * lift * 1.6 * u ** 2); w = 9 * np.sin(np.pi * np.clip(u * .85 + .12, 0, 1)); s = np.array([-dirn[1], dirn[0]])
            mesh("frond", np.r_[np.c_[cx + s * w[:, None], cz - 4], np.c_[cx, cz], np.c_[cx - s * w[:, None], cz - 4]], [(i, i + 1, 7 + i, 6 + i) for i in range(5)] + [(6 + i, 7 + i, 13 + i, 12 + i) for i in range(5)], leaf)
    def acacia(x, y, z, h):
        for q in range(3): A = q * 2.1 + rng.uniform(0, 1); tube("trunk", (x, y, z - 4), (x + math.cos(A) * h * .3, y + math.sin(A) * h * .3, z + h * .8), 4, 2, trunk, 7)
        for q in range(5): A = q * 1.256; r = h * .33; ico((x + math.cos(A) * h * .3, y + math.sin(A) * h * .3, z + h * rng.uniform(.84, .95)), r, leaf2, .3, .1)
        ico((x, y, z + h * .97), h * .36, leaf2, .3, .1)
    # keep trees out of the line of sight from the camera that sells a ground logo to that logo (and off the plinth car)
    cam_ = {c[0]: np.array(c[1:4], float) for c in T.CAMS}; slot_ = {s["id"]: s for s in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "broadcast", "ads.json")))["slots"]}; sight = np.zeros(len(Q), bool)
    for cid, sid in (("C5", "S1_bridge"), ("C2", "T_infield_E"), ("C2", "S2_end")):
        sl = slot_[sid]; A = math.radians(sl["rot"]); w2, h2 = sl["size"][0] / 2, sl["size"][1] / 2
        for uu in np.linspace(-1, 1, 9):
            for vv in (-1, 0, 1):
                e_ = np.array([sl["c"][0] + uu * w2 * math.cos(A) - vv * h2 * math.sin(A), sl["c"][1] + uu * w2 * math.sin(A) + vv * h2 * math.cos(A)]); s_ = cam_[cid]; v_ = e_ - s_[:2]
                k0 = 1 - min(1, 330 / s_[2])                      # below 330 mm the ray can meet a tree standing on a hill
                tt = np.clip(((Q - s_[:2]) @ v_) / (v_ @ v_), k0, 1); sight |= np.hypot(*(Q - (s_[:2] + tt[:, None] * v_)).T) < 62
    used = [np.array([1545., 1290.]), np.array([1545., 1200.])] if NIGHT else []
    def spots(n_, need_d, need_r, gap, sector=None):      # sector: x0, x1, y0, y1
        ok = ~((Q[:, 0] > 760) & (Q[:, 0] < 1440) & (Q[:, 1] > 740) & (Q[:, 1] < 1220)) & ~(wc.ravel() > .3) & (Q[:, 1] > 420) & (Q[:, 0] > 60) & (Q[:, 0] < 5940) & (d > need_d) & (dr > need_r) & (camd > 130) & (postd > 45) & ~(sight & (need_d >= 30)); idx = np.where(ok & (True if sector is None else (Q[:, 0] > sector[0]) & (Q[:, 0] < sector[1]) & (Q[:, 1] > sector[2]) & (Q[:, 1] < sector[3])))[0]; got = 0
        for q in rng.permutation(idx):
            if all(np.hypot(*(Q[q] - u_[:2])) > gap for u_ in used): used.append(Q[q]); got += 1; yield Q[q][0], Q[q][1], max(0, hz[q])
            if got >= n_: return
    for x, y, z in () if MATURE else spots(16, 30, 85, 105): palm(x, y, z, rng.uniform(150, 215))
    for x, y, z in () if MATURE else spots(20, 30, 60, 95): acacia(x, y, z, rng.uniform(80, 115))
    if MATURE:                              # plants with real leaves, set out by the same rules as before
        plant = MT.plants(globals()); used += [np.array([MT.RUIN[0] + a, MT.RUIN[1] + b]) for a in (-70, 0, 70) for b in (-45, 45)]
        for x, y, z in spots(7, 30, 85, 60, (150, 1500, 850, 1650)): plant("palm", x, y, zat(x, y) - 3, rng.uniform(140, 200))
        for x, y, z in spots(22, 26, 45, 80): plant("acacia", x, y, zat(x, y) - 2, rng.uniform(75, 120))
        for x, y, z in spots(230, 14, 5, 22): plant("tuft", x, y, zat(x, y) - 1, rng.uniform(9, 22))
        ok = np.where((d > 12) & (wc.ravel() < .5) & (cap > 40) & (camd > 60) & (postd > 25))[0]
        for q in rng.choice(ok, 700): r_ = 2.5 + rng.exponential(4.2); ico((*Q[q], zat(*Q[q]) + r_ * .1), min(r_, 20), stone, .72, .10 if r_ > 6 else .2, 2 if r_ > 6 else 1)
    if DRESS:
        for x, y, h in () if MATURE else ((895, 1500, 190), (1310, 1645, 165), (925, 1640, 150), (1325, 1500, 175)): palm(x, y, 0, h)
        clear = lambda x, y: min(np.hypot(*(T.C[T.Z <= 70] - [x, y]).T).min() - W2, np.hypot(*(T.PIT["path"] - [x, y]).T).min() - 70) > 12
        DR.build(globals())
        if MATURE: AM = Acc(); MT.barriers(globals(), AM); MT.desert(globals(), AM, zat, plant); AM.done("mt")
        if RALLY: ST.city(globals())
    ok = np.where((d > 14) & (wc.ravel() < .5) & (cap > 60) & (camd > 60) & (postd > 25))[0]
    for q in () if MATURE else rng.choice(ok, 420): ico((*Q[q], max(0, hz[q]) + 2), rng.uniform(5, 15), stone if rng.random() < .6 else leaf2, .7, .16, 1)
    # backdrop: three layers of matt desert ridges on a board behind the table (audience is at the front)
    for y, hh, cc, sd in () if MATURE else ((2850, 760, "#34303f" if NIGHT else "#b3a8a4", 1), (2720, 520, "#201f2d" if NIGHT else "#a08e80", 2), (2590, 300, "#12131b" if NIGHT else "#8f7862", 3)):
        x = np.linspace(-900, 6900, 160); r2 = np.random.default_rng(sd); ph = r2.uniform(0, 6, 5); z = hh * (.62 + .2 * np.sin(x / 900 + ph[0]) + .12 * np.sin(x / 390 + ph[1]) + .05 * np.sin(x / 140 + ph[2])); z = .5 * z + .5 * np.round(z / (hh * .14)) * hh * .14
        z = z * (.62 if NIGHT else 1); z = z * (np.clip((3500 - x) / 900, .02, 1) if RALLY else 1); mesh("ridge", np.r_[np.c_[x, np.full(160, y), np.full(160, -90)], np.c_[x, np.full(160, y), z]], [(q, q + 1, 161 + q, 160 + q) for q in range(159)], mat("ridge%d" % sd, srgb(cc), 0, 1))
    if MATURE: MT.backdrop(globals())
    sky = mat("sky_board", srgb("#c3cfd8"), 0, 1); MATURE or mesh("sky", [(-1200, 2950, -90), (7200, 2950, -90), (7200, 2950, 1150), (-1200, 2950, 1150)], [(0, 1, 2, 3)], sky)
    if NIGHT and not MATURE: DR.dusk(globals())
    if RALLY and not MATURE: ST.skyline(globals())
    # check: no scenery vertex inside the space a car needs (lane + rails, from the road up to 60 mm); cars are 30 mm high
    P_ = np.concatenate([np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) for o in sc.objects if o.type == "MESH" and o.name.startswith(("terrain", "blob", "frond", "trunk", "dr_", "sign"))]) * 1000
    c6, z6 = T.C[::6], T.Z[::6]; bad = ctl = 0
    for q in np.array_split(P_, 200):
        dd = np.hypot(q[:, None, 0] - c6[None, :, 0], q[:, None, 1] - c6[None, :, 1]); over = q[:, 2][:, None] - z6[None]; hit = dd < W2 + 9
        bad += int(((over > .5) & (over < 60) & hit).any(1).sum()); ctl += int(((over > .5) & (over < 60) & (dd < W2 + 80)).any(1).sum())      # control: a wider band must find some
    json.dump(dict(max_height_mm=round(float(H.max())), min_gap_to_lane_edge_mm=24, vertices_checked=len(P_), vertices_in_car_space=bad, control_wider_band=ctl), open(os.path.join(OUT, "scenery.json"), "w"))
    print("@scenery in car space:", bad, "control", ctl, flush=True); assert bad == 0 and ctl > 0

# ---- light: even LED panel on the truss (as designed) + dim hangar
def area(loc, tgt, sx, sy, W, col=(1, .97, .93)):
    l = bpy.data.lights.new("a", "AREA"); l.energy = W; l.color = col; l.shape = "RECTANGLE"; l.size = sx; l.size_y = sy; o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o
area((3, 1.25, 2.6), (3, 1.2501, 0), 6, 2.5, 260); area((-1.5, -2.5, 2.6), (3, 1.2, .1), 1.2, 1.2, 240, (1, .86, .68)); area((3, .3, 2.4), (3, 2.9, .5), 6, .3, 40)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .065, .09, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6

if NIGHT:                                   # black room for the camera only; the light it gives is unchanged
    nt = w.node_tree; lp, b2, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeMixShader"); b2.inputs[0].default_value = (.0035, .0035, .004, 1) if MATURE else (.004, .005, .008, 1)
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(nt.nodes["Background"].outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0])

# ---- cars on track: 4 in the lap, true size
N = len(T.C); at = lambda x, y, up_=None: int(np.argmin(np.hypot(T.C[:, 0] - x, T.C[:, 1] - y) + (0 if up_ is None else 1e6 * ((T.Z > 200) != up_))))
# ---- broadcast cameras
housing = mat("cam_body", srgb("#1b1d21" if MATURE else "#0088FF"), 0, .35, coat=.4); glass = g["M"]["lens"]; cone = mat("cam_ray", srgb("#0088FF"), 0, .5, emit=(0, .25, 1), estr=3)
def cam_models(rays):
    for cid, x, y, z, t, fov, _ in T.CAMS:
        p_, d_ = np.array([x, y, z], float), np.array(t, float) - [x, y, z]; d_ /= np.linalg.norm(d_)
        tube("cam_b", p_ - d_ * 62, p_ - d_ * 6, 21, 21, housing); tube("cam_l", p_ - d_ * 6, p_ + d_ * -1, 16, 14, glass)
        if z < 1000: tube("cam_b", (*(p_ - d_ * 35)[:2], 0), p_ - d_ * 35 - [0, 0, 18], 5, 5, post)
        if rays and cid != "C1":
            r = np.cross(d_, [0, 0, 1.]); r /= np.linalg.norm(r); u_ = np.cross(r, d_); hw = math.tan(math.radians(fov / 2)); L = 330
            c4 = [p_ + L * (d_ + a * hw * r + b * hw * .5625 * u_) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for q in range(4): tube("ray", p_, c4[q], 1.5, 1.5, cone, 6); tube("ray", c4[q], c4[(q + 1) % 4], 1.5, 1.5, cone, 6)

cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_width = 36; cd.clip_start = .002; cd.clip_end = 60
r = sc.render; r.engine = "CYCLES"; c_ = sc.cycles; c_.device = "CPU"; c_.samples = SPP; c_.use_denoising = True; c_.use_adaptive_sampling = True; c_.adaptive_threshold = .03
c_.max_bounces = 6; c_.transparent_max_bounces = 24; c_.caustics_reflective = c_.caustics_refractive = False
try: sc.view_settings.view_transform = "Khronos PBR Neutral"
except Exception: sc.view_settings.view_transform = "AgX"
sc.view_settings.exposure = float(os.environ.get("EXP", "0")); r.image_settings.file_format = "PNG"; r.use_persistent_data = True


def look(p, t, fov=None, f=None, fstop=None, focus=None):
    cam.location = V(p); d_ = V(t) - V(p); cam.rotation_euler = d_.to_track_quat("-Z", "Y").to_euler()
    if fov: cd.angle = math.radians(fov)
    if f: cd.lens = f
    cd.dof.use_dof = bool(fstop)
    if fstop: cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = focus or d_.length


hero = at(3050, 1290, True); i_ramp = at(2080, 1650, False)
fh, dh, lh = place(hero, 30); place((hero - 95) % N, -45); fr, drr, lr = place(i_ramp, 0)
for i, e in ((at(3900, 250, False), 40), (at(3650, 250, False), -50), (at(5700, 1500, True), 0), (at(2400, 2250, False), -20), (at(700, 1900, True), 25), (at(2300, 1290, True), 20), (at(3560, 1050, True), -30), (at(560, 2060, False), 15), (at(4700, 2250, False), 20), (at(4500, 2010, True), 0)): place(i, e)
xp = T.PIT['path']; o = bpy.data.objects.new('car_pit', None); o.instance_type = 'COLLECTION'; o.instance_collection = car; sc.collection.objects.link(o)      # one car in its pit box
o.matrix_world = mathutils.Matrix.Translation((3.55, (T.PIT['y'] + 32) / 1000, .0008)) @ mathutils.Matrix.Rotation(math.pi, 4, 'Z')
cam_models("cams" in SHOTS)
def studio(c, side):      # soft key + rim just for the close-ups of the car (a photographer's lights, not part of the track)
    for loc, sz, W_, col in ((c + side * .42 + [0, 0, .42], .30, 2.6, (1, .95, .88)), (c - side * .40 + [0, 0, .30], .22, 1.8, (.8, .9, 1))):
        o = area(loc, c, sz, sz, W_, col); o.visible_camera = False
if "car" in SHOTS: studio(fh, dh * .8 - lh * .6)
if "low" in SHOTS: studio(fh, dh * .8 - lh * .6)
if "plinth" in SHOTS: studio(np.array([1.545, 1.29, .02]), np.array([.7, -.7, 0]))
if "carramp" in SHOTS: studio(fr, drr * .8 + lr * .6)
def measure(nx=240, ny=135):
    """What each camera really sees: per sign % of the frame and the height in pixels at 1080p, and how much of the lap the set hides. Ray casting, rails excluded (clear)."""
    for o in sc.objects:
        if o.name.startswith(("rail", "cam_", "ray", "led", "car_")): o.hide_viewport = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for cid, x, y, z, t_, fov, _ in T.CAMS:
        p_ = V((x, y, z)) / 1000; f_ = (V(t_) / 1000 - p_).normalized(); r_ = f_.cross(V((0, 0, 1))) if cid != "C1" else V((1, 0, 0)); r_.normalize(); u_ = r_.cross(f_) if cid != "C1" else V((0, 1, 0)); f_ = f_ if cid != "C1" else V((0, 0, -1))
        tx = math.tan(math.radians(fov / 2)); ty = tx * .5625; hit = {}; ys = {}
        for j in range(ny):
            b = 1 - 2 * (j + .5) / ny
            for i in range(nx):
                ok, _l, _n, _i, o, _m = sc.ray_cast(dg, p_, f_ + r_ * (tx * (2 * (i + .5) / nx - 1)) + u_ * (ty * b))
                if ok and o.name.startswith("sign:"): k = o.name[5:].split(".")[0]; hit[k] = hit.get(k, 0) + 1; ys.setdefault(k, {}).setdefault(i, []).append(j)
        seen = hid = other = 0
        for i in range(0, len(T.C), 10):
            v = V((*T.C[i], T.Z[i] + 15)) / 1000 - p_; w_ = v.dot(f_)
            if w_ <= 0 or abs(v.dot(r_)) > tx * w_ or abs(v.dot(u_)) > ty * w_: continue
            ok, l_, _n, _i, o, _m = sc.ray_cast(dg, p_, v)
            if not ok or (l_ - p_).length > v.length - .02: seen += 1
            elif o.name.startswith(("dr_", "sign", "terrain", "blob", "frond", "trunk", "gantry")): hid += 1
            else: other += 1
        out[cid] = dict(signs={k: dict(frame_pct=round(100 * n / nx / ny, 2), px_high_1080=round(1080 / ny * float(np.percentile([len(q) for q in ys[k].values()], 80)))) for k, n in sorted(hit.items(), key=lambda q: -q[1])}, lap_seen_pct=round(100 * seen / 300, 1), lap_hidden_by_set_pct=round(100 * hid / 300, 1))
        print("@", cid, out[cid], flush=True)
    json.dump(out, open(os.path.join(OUT, "visibility.json"), "w"), indent=1)
if "measure" in SHOTS: measure(); SHOTS.remove("measure")
RES = os.environ.get("RES", "1920x1080").split("x")
from bpy_extras.object_utils import world_to_camera_view as w2c
for s in sorted(SHOTS, key=lambda q: q == "pan"):      # pan last: it leaves the camera animated
    for o in sc.objects:                       # a camera must not film its own body
        if o.name.startswith(("cam_b", "cam_l", "ray")): o.hide_render = s[0] == "C" or s.startswith(("fpv", "car")) or (o.name.startswith("ray") and s != "cams")
    r.resolution_x, r.resolution_y = map(int, RES)
    if s in ("overview", "cams"): look((3.0, -3.55, 2.05) if s == "overview" else (3.0, -3.7, 3.9), (3.0, 1.35, .24) if s == "overview" else (3.0, 1.55, .1), f=26 if s == "overview" else 30)
    elif s == "car": look(fh + dh * .135 + lh * -.10 + [0, 0, .062], fh - dh * .030 + lh * .006 + [0, 0, .013], f=42, fstop=13)
    elif s == "carramp": look(fr + drr * .30 + lr * .17 + [0, 0, .10], fr - drr * .01 + [0, 0, .02], f=62, fstop=13)
    elif s == "pan":           # a real pan: the car does 1.6 m/s, shutter 1/60 s, so the background moves 27 mm and the wheels turn 27 mm / tyre radius
        ip = at(3750, 900, True); f_, d2, l2 = place(ip, 40, "car_pan"); o = bpy.data.objects["car_pan"]; DR.spin(globals(), f_, d2, l2, o)
    elif s == "rally":         # low, on the crest of the second roller
        i_ = at(2300, 1290, True); f0 = np.r_[T.C[i_], T.Z[i_] + RZ[i_]] / 1000; d0 = np.r_[TN[i_], 0]; l0 = np.r_[NR[i_], 0]; look(f0 + d0 * .24 + l0 * -.08 + [0, 0, .050], f0 - d0 * .035 + [0, 0, .016], f=40, fstop=11)
    elif s == "stage": look((3.0, -1.15, 1.25), (3.0, 1.35, .10), f=26)
    elif s == "street":        # a car on the flyover, the city behind it
        i_ = at(4500, 2010, True); f0 = np.r_[T.C[i_], T.Z[i_]] / 1000; d0 = np.r_[TN[i_], 0]; l0 = np.r_[NR[i_], 0]; look(f0 + d0 * .125 + l0 * .145 + [0, 0, .034], f0 - d0 * .035 + [0, 0, .037], f=28, fstop=11)
    elif s == "blvd": look((5.62, .42, .62), (4.62, 1.32, .08), f=26)
    elif s == "dunes": look((.42, .10, .74), (1.13, 1.42, .08), f=27)
    elif s == "ruin": look((1.02, .86, .36), (1.19, 1.42, .14), f=36)
    elif s == "station": look((3.40, 1.25, .12), (3.82, 1.56, .045), f=28)
    elif s == "plinth": look((1.705, 1.115, .165), (1.545, 1.295, .026), f=44, fstop=11)
    elif s == "lounge": look((3.235, .29, .155), (3.50, .66, .088), f=30)
    elif s == "low": look(fh + dh * .20 - lh * .075 + [0, 0, .024], fh - dh * .02 + [0, 0, .015], f=52, fstop=10)
    elif s == "start": look((4.02, -.13, .23), (2.95, .50, .12), f=30)
    elif s == "infield": look((1.75, -1.0, .92), (1.17, 1.15, .06), f=38)
    elif s == "cartop": look(fh - dh * .03 + [0, 0, .95], fh - dh * .0301, f=50); cam.rotation_euler = (0, 0, math.atan2(dh[1], dh[0]))
    elif s.startswith("fpv"):
        i_fpv = at(*{"fpv": (4300, 480, True), "fpv2": (5650, 800, False), "fpv3": (3600, 1500, False), "fpv4": (1150, 2250, False), "fpv5": (4050, 2230, False), "fpv6": (1500, 2130, True), "fpv7": (3400, 1650, False), "fpv8": (700, 700, False)}[s]); n_ = len(T.C); f_ = np.r_[T.C[i_fpv], T.Z[i_fpv]] / 1000; d2 = np.r_[TN[i_fpv], 0]; look(f_ - d2 * .0263 + [0, 0, .0248], f_ + d2 * 1.0 - d2 * .0263 + [0, 0, .0248 - math.tan(math.radians(6))], fov=55)
    else:
        q = next(c for c in T.CAMS if c[0] == s); look(np.array(q[1:4]) / 1000, np.array(q[4]) / 1000, fov=q[5])
        if s == "C1": cam.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update(); r.filepath = os.path.join(OUT, f"{s}.png"); bpy.ops.render.render(write_still=True)
    if s in ("cams", "overview"): json.dump({c[0]: list(w2c(sc, cam, V(np.array(c[1:4]) / 1000)))[:2] for c in T.CAMS}, open(os.path.join(OUT, f"{s}_labels.json"), "w"))
    if s == "cartop":          # points for the dimension lines: lane edges beside the car, and the car's own box
        n_ = len(T.C); step = T.LAP / n_; q = (hero + int(70 / step)) % n_; z_ = T.Z[hero]
        pts = dict(lane_l=[*(T.C[q] + W2 * NR[q]), z_], lane_r=[*(T.C[q] - W2 * NR[q]), z_])
        for k_, a, b in (("nose_l", CARBOX[0], CARBOX[3]), ("tail_l", CARBOX[1], CARBOX[3]), ("nose_r", CARBOX[0], CARBOX[2]), ("tail_r", CARBOX[1], CARBOX[2])): pts[k_] = (fh * 1000 - dh * a + lh * b).tolist()
        json.dump(dict(box=CARBOX, px={k_: list(w2c(sc, cam, V(np.array(v_) / 1000)))[:2] for k_, v_ in pts.items()}), open(os.path.join(OUT, "cartop.json"), "w"))
    print("@done", s, flush=True)
