"""VEXAR Summit, the league track since 2026-12-30: the world round the new line of track_plan.py. An open red gorge, a waterfall, a red arch bridge, a suspension bridge, kerbs, grandstands, a town with lit rooms. No tunnel, no spiral, three floors: gorge and desert, upper town, sky road.
    python scene2.py <base .blend with the cars and plants: ../../app_ui/web/photo_build.py> <out.blend>        then ../../app_ui/web/photo.py lights and shoots it
Nothing in ../summit is changed. Stops if anything stands in the space a car needs."""
import json, math, os, sys
import bpy, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, zoom
H_ = os.path.dirname(os.path.abspath(__file__)); BASE, OUT = map(os.path.abspath, sys.argv[1:3]); sys.path.insert(0, H_); import track_plan as T, check2; D = check2.supports()
ART = os.path.splitext(OUT)[0] + "_art"; os.makedirs(ART, exist_ok=True); C, Z, HW, S = T.C, T.Z, T.HW, T.s; N = len(C); TW2 = 160.
TN = np.roll(C, -1, 0) - np.roll(C, 1, 0); TN /= np.linalg.norm(TN, axis=1, keepdims=True); NR = np.c_[-TN[:, 1], TN[:, 0]]; K = T.k; rng = np.random.default_rng(3); at = lambda s: int(np.argmin(np.abs(S - s % T.LAP)))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
with bpy.data.libraries.load(BASE) as (a, b): b.collections = [n for n in a.collections if n.startswith("car_0")]; b.objects = [n for n in a.objects if n.split(".")[0] in ("frond_palm", "frond_acacia", "frond_tuft", "frond_tree")]
for c in bpy.data.collections: c.use_fake_user = True
sc["cars"] = json.dumps(sorted(c.name for c in bpy.data.collections if c.name.startswith("car_0"))); PL = {}
for o in bpy.data.objects:
    if o.users_scene or o.type != "MESH": continue
    k = o.data.name.split(".")[0]
    if any(o.name.startswith(q) for q in ("frond_palm", "frond_acacia", "frond_tuft", "frond_tree")): PL.setdefault(o.name.split(".")[0], {})[o.data.name] = o.data


def lin(h): return tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294.6 for i in (1, 3, 5))
def mat(n, h, r=.7, metal=0., emit=0., alpha=1., coat=0.):
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"].inputs; b["Base Color"].default_value = (*lin(h), 1); b["Roughness"].default_value = r; b["Metallic"].default_value = metal; b["Alpha"].default_value = alpha; b["Coat Weight"].default_value = coat
    if emit: b["Emission Color"].default_value = (*lin(h), 1); b["Emission Strength"].default_value = emit
    return m
def tex(n, im, r=.6, emit=0., em=None):
    m = mat(n, "#808080", r); p = os.path.join(ART, n + ".png"); im.save(p); nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); b = nt.nodes["Principled BSDF"].inputs; nt.links.new(t.outputs[0], b["Base Color"])
    if emit:
        if em is not None: p = os.path.join(ART, n + "_e.png"); em.save(p); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p)
        nt.links.new(t.outputs[0], b["Emission Color"]); b["Emission Strength"].default_value = emit
    return m
def mesh(n, v, f, m, smooth=False, uv=None):
    me = bpy.data.meshes.new(n); v = np.asarray(v, float) / 1000; f = np.asarray(f, dtype=np.int64) if not isinstance(f, list) else f; me.from_pydata(v.tolist(), [], f.tolist() if isinstance(f, np.ndarray) else f); me.materials.append(m)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if uv is not None: me.uv_layers.new(name="uv").data.foreach_set("uv", np.asarray(uv, "f").ravel())
    o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
class Acc:
    """many small solids, one mesh for each material"""
    def __init__(s): s.d = {}
    def add(s, v, f, m, uv=None): V, F, U = s.d.setdefault(m, ([], [], [])); o = sum(map(len, V)); V.append(np.asarray(v, float)); F += [tuple(i + o for i in q) for q in f]; U += list(uv) if uv is not None else [(0, 0)] * sum(map(len, f))
    def tube(s, a, b, ra, rb, m, k=10):
        a, b = np.array(a, float), np.array(b, float); d = b - a; d = d / np.linalg.norm(d); u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); q = np.arange(k) / k * 2 * math.pi; r = np.cos(q)[:, None] * u + np.sin(q)[:, None] * w
        s.add(np.r_[a + ra * r, b + rb * r], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))], m)
    def path(s, P, r, m, k=8): [s.tube(p, q, r, r, m, k) for p, q in zip(P, P[1:])]
    def box(s, c, z, m, rot=0., tilt=0.):
        x, y, h = np.array(z, float) / 2; q = np.array([[a * x, b * y, e * h] for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)])
        if tilt: ct, st = math.cos(tilt), math.sin(tilt); q = np.c_[q[:, 0], q[:, 1] * ct - q[:, 2] * st, q[:, 1] * st + q[:, 2] * ct]
        ca, sa = math.cos(rot), math.sin(rot); s.add(np.c_[q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca, q[:, 2]] + np.array(c, float), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
    def quad(s, p, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))): s.add(p, [(0, 1, 2, 3)], m, uv)
    def done(s, name): return [mesh(name, np.concatenate(V), F, bpy.data.materials[m], uv=U) for m, (V, F, U) in s.d.items()]
def fbm(sh, cells, r, octs=5, gain=.5):
    o = np.zeros(sh); a = 1.; t = 0.
    for _ in range(octs): g = r.random((int(sh[0] / cells) + 4, int(sh[1] / cells) + 4)); o += a * zoom(g, cells, order=3)[:sh[0], :sh[1]] if cells >= 2 else a * r.random(sh); t += a; a *= gain; cells = max(1, int(cells / 2))
    return o / t
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
FT = lambda z: ImageFont.truetype(os.path.join(os.environ.get("FONT_DIR", "/mnt/skills/examples/canvas-design/canvas-fonts"), "InstrumentSans-BoldItalic.ttf"), z)
side = lambda i, e, z: np.r_[C[i] + e * NR[i], Z[i] + z]
def runs(mask):
    i = np.where(mask)[0]
    if not len(i): return []
    r = [np.array(q) for q in np.split(i, np.where(np.diff(i) > 1)[0] + 1)]
    if len(r) > 1 and r[0][0] == 0 and r[-1][-1] == N - 1: r[0] = np.r_[r.pop(), r[0]]
    elif len(r) == 1 and len(i) == N: r = [np.r_[i, 0]]
    return r


for n, h, r, me in (("asphalt", "#3c4046", .75, 0), ("line_white", "#eceae4", .55, 0), ("line_black", "#17181a", .6, 0), ("kerb_red", "#b3171b", .5, 0), ("rally_road", "#a8714b", .95, 0), ("sandstone", "#b5653f", .92, 0), ("paving", "#55585c", .8, 0), ("concrete", "#8c8d8c", .75, 0), ("conc_dark", "#4a4b4d", .75, 0), ("steel", "#9ea3a8", .35, .9), ("dark", "#17191c", .5, .2), ("red_steel", "#a3161a", .38, .1), ("table_black", "#0d0e10", .45, .1), ("white_m", "#dcdedf", .5, 0), ("roof_m", "#3a3c3f", .85, 0), ("wood", "#7a5a3c", .8, 0), ("tyre_stack", "#141416", .85, 0), ("hall_floor", "#4b4744", .5, 0), ("brick_a", "#7c4331", .85, 0), ("brick_b", "#9a8a73", .85, 0), ("brick_c", "#5b4a44", .85, 0), ("skin", "#b98263", .7, 0), ("metal_blue", "#0b4fa8", .4, .2)): mat(n, h, r, me)
mat("under_led", "#3d8bff", emit=14.); mat("lamp_w", "#ffe2b8", emit=26.); mat("flood", "#fff1dc", emit=45.); mat("gate_red", "#ff1a12", emit=9.); mat("clear_rail", "#e6f3ff", .05, alpha=.12); mat("glass_dark", "#0c1014", .05, coat=1.); mat("room_lit", "#ffbf78", emit=2.6)
CL = ["#c8232b", "#e8e6e0", "#1f4f9c", "#2c2d30", "#e4c21c", "#2e7a4a", "#d56a1e", "#7a7f86", "#0088ff", "#8a3b6a"]; [mat("cloth%d" % i, c, .85) for i, c in enumerate(CL)]


# ---------------------------------------------------------------- the ground: one height field, 5 mm
g = 5.; X, Y = np.meshgrid(np.arange(0, 6000.1, g), np.arange(0, 2500.1, g)); P = np.c_[X.ravel(), Y.ravel()]; low = Z <= 62; E = np.c_[HW]
def near(m):      # distance to the road edge and the road's height there, for the roads in mask m
    d, i = cKDTree(C[m][::2]).query(P); i = np.where(m)[0][::2][i]; return (d - HW[i]).reshape(X.shape), Z[i].reshape(X.shape)
dl, zl = near(low)
for i in np.where((HW > 161) & low)[0][::4]: d = np.hypot(X - C[i, 0], Y - C[i, 1]) - HW[i]; zl = np.where(d < dl, Z[i], zl); dl = np.minimum(dl, d)      # the wide start: the nearest centre is not the nearest edge
cap = np.full(X.shape, 1e9)
for a, b in ((62, 135), (135, 300)): m = (Z > a) & (Z <= b); du, zu = near(m); cap = np.where(du < 34, np.minimum(cap, zu - 16), cap)
i_ = np.arange(0, N, 3); hi = i_[Z[i_] > 62]; tr = cKDTree(C[hi])      # exact ceiling: every deck over a cell counts, not only the nearest
for q, L in enumerate(tr.query_ball_point(P, TW2 + 34)):
    if L: cap.ravel()[q] = min(cap.ravel()[q], Z[hi[L]].min() - 16)
R0 = np.hypot(X - 3000, Y - 1250); w1, w2, w3 = (fbm(X.shape, k, np.random.default_rng(s)) - .5 for k, s in ((90, 1), (36, 2), (9, 3))); joint = np.abs(2 * fbm(X.shape, 14, np.random.default_rng(21), 3, .6) - 1); wob = 1 + .55 * w1 + .34 * w2 + .22 * np.clip(.30 - joint, 0, .3) / .3 * .5
ridge = 1 - np.abs(2 * fbm(X.shape, 40, np.random.default_rng(8), 5) - 1)
def mesa(cx, cy, rx, ry, h, rot=0., soft=.10, talus=.38, dome=0.):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); u, v = (X - cx) * c + (Y - cy) * s, -(X - cx) * s + (Y - cy) * c; r = np.hypot(u / rx, v / ry) * wob
    return h * np.maximum((1 - ss(r, 1 - soft, 1 + soft)) * (1 - dome * np.clip(r, 0, 1)) * (.93 + .5 * w2), talus * (1 - ss(r, .9, 1.55)))
xb = 3330 + 1700 * ss(Y, 1900, 2020); desert = 1 - ss(X + 90 * w1 + 40 * w2, xb - 60, xb + 60); desert *= np.maximum(ss(Y + 20 * w1, 440, 500), ss(560 - X, 0, 120))
sand = 10 + 26 * np.clip(w1 + .5 + .4 * w2, 0, 1.2) + 26 * np.clip(ridge - .62, 0, 1)
nat = np.maximum.reduce([sand, mesa(1130, 1350, 300, 262, 292, 0), mesa(1000, 1460, 170, 140, 360, 0), mesa(1330, 1240, 120, 130, 225, 0), mesa(1540, 1150, 130, 100, 170, 0), mesa(1780, 575, 130, 55, 80, 0), mesa(5000, 2010, 120, 60, 120, 0)])
mt = np.maximum.reduce([mesa(2120, 1575, 210, 95, 330, 0, .12, .5, .1), mesa(2230, 1570, 105, 85, 455, 0, .12, .5, .1), mesa(2620, 1590, 80, 70, 230, 0, .13, .5, .12), mesa(3110, 690, 190, 150, 300, 0, .13, .5, .12), mesa(3190, 640, 105, 95, 420, 0, .12, .5, .1), mesa(2850, 590, 130, 80, 190, 0, .13, .5, .12), mesa(3110, 1850, 170, 135, 400, 0, .13, .5, .12), mesa(3150, 1810, 100, 90, 520, 0, .12, .5, .1)]) + 40 * (ridge - .55) * (np.hypot((X - 2850) / 900, (Y - 1300) / 800) < 1)
hu, hz_ = near(RU := T.RALLY & (Z > 25) & (S > 18000)); mt = np.maximum(mt, (hz_ - 14 + 8 * w3) * (1 - ss(hu + 26 * w2, 26, 74)))      # the upper rally road lies on a cliff, not on posts
dr_, _z = near(low & T.RALLY); desert = np.maximum.reduce([desert, 1 - ss(dr_ + 60 * w1, 90, 150), ss(gf(mt, 6), 25, 60)])      # rock and the edge of a sand road are never paving
MX, MY = 1050, 1099; ch = np.exp(-((X - MX - 9 * np.sin(Y / 23)) / 26) ** 2) * ss(Y, MY - 60, MY + 20) * (1 - ss(Y, 1369, 1459)); nat = nat * (1 - .10 * ch) - 10 * ch      # the bed of the stream that feeds the waterfall
nat = np.maximum(nat, mt); hb = nat + 18 * w1 + 9 * w2; beds = np.r_[0, np.cumsum(np.random.default_rng(5).uniform(9, 30, 60))]; q = np.clip(np.searchsorted(beds, hb) - 1, 0, 58); lo, hi_ = beds[q], beds[q + 1]; t = np.clip((hb - lo) / (hi_ - lo), 0, 1); st = lo + np.where(t < .62, t / .62 * .20, .20 + (t - .62) / .38 * .80) * (hi_ - lo) - 18 * w1 - 9 * w2; nat = np.where(nat > 34, .25 * nat + .75 * st, nat) + 5 * w3 * np.clip(nat / 40, 0, 1)
POOL = (MX, 1037, 84, 40); inp = np.hypot((X - POOL[0]) / POOL[2], (Y - POOL[1]) / POOL[3]) * (1 + .3 * w2); H = zl + (nat - zl) * ss(dl + 14 * w2, 10, 62); H = np.where(H < 0, 0, H); H = H * desert + 2.2 * (1 - desert); H = np.where(inp < 1.25, np.minimum(H, 5 + 26 * np.clip(inp - .8, 0, 1)), H)
front = Y < 1031; H = np.where(front & (inp < 3.2), np.minimum(H, 13 + 34 * np.clip(inp - 1.7, 0, None)), H); step = (np.abs(X - MX) < 48 + 16 * w1) & (Y > 1055) & (Y < 1129 + 40 * w2); H = np.where(step, np.minimum(H, 128 + 14 * w2), H)      # the bank is open to the road; the water falls in two steps
H = np.minimum(H, np.maximum(cap, 0)); H = gf(H, .6); H = np.where(dl < 9, np.minimum(H, zl - .8), H); H = np.where((dl >= 9) & (dl < 40), np.minimum(H, zl + (dl - 9) * 2.6), H);
ny, nx = X.shape; k = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); F = np.c_[k, k + 1, k + nx + 1, k + nx]; isd = desert.ravel()[k] > .5; V = np.c_[P, H.ravel()]
def part(name, f, m): u, inv = np.unique(f, return_inverse=True); return mesh(name, V[u], inv.reshape(-1, 4), m, True)
part("terrain_rock", F[isd], bpy.data.materials["sandstone"]); part("terrain_city", F[~isd], bpy.data.materials["paving"]); hz = lambda x, y: float(H[int(np.clip(round(y / g), 0, ny - 1)), int(np.clip(round(x / g), 0, nx - 1))]); print("@ground top %.0f mm, desert %.0f %%" % (H.max(), 100 * desert.mean()), flush=True)
for e_, (xs, ys) in enumerate(((X[0], Y[0]), (X[-1], Y[-1]), (X[:, 0], Y[:, 0]), (X[:, -1], Y[:, -1]))):      # the black side of the table follows the cut through the land
    h = (H[0], H[-1], H[:, 0], H[:, -1])[e_]; h = np.maximum(gf(h, 3), h) + 3; o = np.array([(0, -9), (0, 9), (-9, 0), (9, 0)][e_], float); n = len(xs); A_ = np.c_[xs, ys]; v = np.concatenate([np.c_[A_ + o * a, z] for a, z in ((0, np.full(n, -95.)), (1, np.full(n, -95.)), (1, h), (0, h))]); mesh("skirt", v, [(a * n + j, a * n + j + 1, ((a + 1) % 4) * n + j + 1, ((a + 1) % 4) * n + j) for a in range(4) for j in range(n - 1)], bpy.data.materials["table_black"])
A = Acc(); A.box((3000, 1250, -70), (6010, 2510, 50), "table_black")
for x in (90, 2050, 3950, 5910):
    for y in (70, 2430): A.box((x, y, -495), (70, 70, 800), "table_black")
for y in (70, 2430): A.box((3000, y, -130), (5900, 50, 70), "table_black")
mesh("hall", [(-60000, -60000, -895), (66000, -60000, -895), (66000, 62000, -895), (-60000, 62000, -895)], [(0, 1, 2, 3)], bpy.data.materials["hall_floor"])


# ---------------------------------------------------------------- roads
def ribbon(name, mask, prof, m, close=True):
    for r in runs(mask):
        n = len(r); v = np.concatenate([np.c_[C[r] + (np.sign(sd) * HW[r] * (sd != 0) + o)[:, None] * NR[r], Z[r] + z] for sd, o, z in prof]); q = len(prof)
        if n > 1: mesh(name, v, [(a * n + j, ((a + 1) % q) * n + j, ((a + 1) % q) * n + j + 1, a * n + j + 1) for a in range(q if close and q > 2 else q - 1) for j in range(n - 1)], m)
B = bpy.data.materials; ral = T.RALLY.copy(); up = Z > 62; tar = ~ral
ribbon("road", np.convolve(np.r_[tar[-4:], tar, tar[:4]], np.ones(9), "valid") > 0, [(-1, 0, 1.), (1, 0, 1.)], B["asphalt"])
for r in runs(ral):      # packed sand with two ruts and a crumbled edge, never more than a millimetre deep
    e = np.linspace(-1, 1, 41); n = len(r); line = np.clip(gf(K, 60, mode="wrap")[r] / 1.5e-3, -1, 1) * 55; w = np.random.default_rng(2); v = []; ru = []; nn = gf(w.random((n, 41)) - .5, (4, 1)) * 5
    for j, u in enumerate(e): x = u * HW[r]; rut = sum(np.exp(-((x - line - o) / 11) ** 2) for o in (-17, 17)); ru.append(np.clip(rut, 0, 1) + .35 * np.exp(-((x - line) / 60) ** 2)); v.append(np.c_[C[r] + (x + (abs(u) > .99) * 14 * np.sign(u) * w.random(n))[:, None] * NR[r], Z[r] + 1 - .7 * rut + nn[:, j] - 1.2 * (abs(u) > .99)])
    mesh("rally", np.concatenate(v), [(j * n + a, (j + 1) * n + a, (j + 1) * n + a + 1, j * n + a + 1) for j in range(40) for a in range(n - 1)], B["rally_road"], True, [(ru[q][b], 0) for j in range(40) for a in range(n - 1) for q, b in ((j, a), (j + 1, a), (j + 1, a + 1), (j, a + 1))])
for sg in (-1, 1): ribbon("edge", tar, [(sg, -sg * 15, 1.35), (sg, -sg * 9, 1.35)], B["line_white"])
bend = gf(K, 25, mode="wrap")
for sg in (-1, 1):      # painted kerbs, flush: red and white on the inside of a bend and on its way out
    m = np.maximum(gf((sg * bend > 1 / 1900).astype(float), 20, mode="wrap") > .3, gf((-sg * np.roll(bend, 110) > 1 / 1300).astype(float), 20, mode="wrap") > .5) & tar; blk = (S // 34).astype(int) % 2
    for c_, nme in ((0, "kerb_red"), (1, "line_white")): ribbon("kerb", m & (blk == c_), [(sg, -sg * 9, 1.4), (sg, -sg * 9 + sg * 25, 1.9)], B[nme])
_t = cKDTree(C[::3]); _q = _t.query_ball_point(C, 420); over = np.array([any(Z[q_ * 3] < Z[i] - 60 for q_ in q) for i, q in enumerate(_q)]); above = np.array([any(Z[q_ * 3] > Z[i] + 60 for q_ in q) for i, q in enumerate(_q)])
dk = (Z > 11) & (~ral | over & (Z > 62))
for q_, t_ in ((dk & ~ral, .4), (dk & ral, -4.)): ribbon("deck", q_, [(-1, -24, t_), (1, 24, t_), (1, 24, -9), (1, 4, -13), (-1, -4, -13), (-1, -24, -9)], B["concrete"])
ribbon("led", up & (~ral | over), [(1, 24.4, -7.5), (1, 24.4, -4.5)], B["under_led"]); ribbon("led", up & (~ral | over), [(-1, -24.4, -4.5), (-1, -24.4, -7.5)], B["under_led"])
edge = np.minimum(C, [T.BX, T.BY] - C).min(1) - HW < 230
hi_ral = ral & (Z > 30) & (S > 18000)
for sg, mk in ((1, up | hi_ral), (-1, up | edge | hi_ral)):
    mk = mk & ~(ral & (Z < 30)); ribbon("rail", mk, [(sg, sg * 20, 4), (sg, sg * 20, 38)], B["clear_rail"])
    for r in runs(mk):
        for h_, r_ in ((39, 1.5), (13, 1.1)): A.path([side(i, sg * (HW[i] + 20), h_) for i in np.r_[r[::7], r[-1]]], r_, "steel", 6)
        for i in r[::9]: A.tube(side(i, sg * (HW[i] + 21), -3), side(i, sg * (HW[i] + 21), 40), 1.5, 1.3, "steel", 6)
U = D.supports()
for u in U:
    a, b, z = np.array(u["a"]), np.array(u["b"]), u["z"] - 13; A.box((*(a + b) / 2, z - 13), (np.linalg.norm(b - a) + 22, 22, 26), "conc_dark", math.atan2(*(b - a)[::-1]))
    for q in (a, b): A.tube((*q, max(0, hz(*q) - 5)), (*q, z - 20), 9.5, 8, "conc_dark", 20)
for q in check2.girders()[0]:      # the long span over the gorge: two steel tubes carry it
    for sg in (-1, 1): ribbon("tie", (S >= q["s0"]) & (S <= q["s1"]), [(sg, sg * 2, -13), (sg, sg * 22, -13), (sg, sg * 22, -33), (sg, sg * 2, -33)], B["red_steel"])
# start: line, six boxes, gantry
nw = 20; w_ = 2 * T.ROW_HALF / nw
for j in range(nw): [A.box((T.LINE_X + (q - .5) * 26, T.START_Y - T.ROW_HALF + (j + .5) * w_, 1.3), (26, w_, .5), "line_white" if (j + q) % 2 else "line_black") for q in range(2)]
for j, y in enumerate(T.ROW):
    for sg in (-1, 1): A.box((T.LINE_X - 70, y + sg * 32, 1.3), (100, 3, .5), "line_white")
    A.box((T.LINE_X - 20, y, 1.3), (3, 64, .5), "line_white")
def word(n, w, h, t="VEXAR", ink=(245, 247, 250), bg=(9, 10, 12), em=2.2):
    W, Q = int(w * 4), int(h * 4); im = Image.new("RGB", (W, Q), bg); d = ImageDraw.Draw(im); f = FT(int(min(Q * .66, W / len(t) * 1.05))); d.text((W / 2, Q / 2), t, font=f, fill=ink, anchor="mm"); return tex(n, im, .4, em)
def board(c, w, h, yaw, m, frame=True, tilt=0.):
    a = math.radians(yaw); n = np.array([math.cos(a), math.sin(a), 0.]); r = np.array([-n[1], n[0], 0.]); u = np.array([0, 0, 1.]) * math.cos(tilt) - n * math.sin(tilt); c = np.array(c, float); A.quad([c + n * 4 + s_ * r * w / 2 + v * u * h / 2 for s_, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], m); frame and A.box(c, (6, w + 8, h + 8), "dark", a)
word("scr_wide", 420, 44); word("scr_sum", 420, 44, "SUMMIT"); word("scr_big", 300, 130); word("scr_blue", 300, 50, "VEXAR", (245, 247, 250), (0, 70, 160)); word("scr_volt", 300, 50, "VEXAR", (12, 14, 17), (205, 230, 0), 1.); word("flag_v", 60, 34, "V", (12, 14, 17), (205, 230, 0), 0); word("flag_b", 60, 34, "V", (245, 247, 250), (0, 90, 190), 0); word("flag_w", 60, 34, "V", (12, 14, 17), (225, 226, 228), 0)
gx, gh = T.LINE_X + 90, HW[at(90)] + 26
for sg in (-1, 1):
    for ox in (-9, 9):
        for oy in (-9, 9): A.tube((gx + ox, T.START_Y + sg * gh + oy, 0), (gx + ox, T.START_Y + sg * gh + oy, 190), 1.8, 1.8, "steel", 6)
    for z in range(0, 180, 20):
        for ox in (-9, 9): A.tube((gx + ox, T.START_Y + sg * gh - 9, z), (gx + ox, T.START_Y + sg * gh + 9, z + 20), 1, 1, "steel", 5)
A.box((gx, T.START_Y, 196), (22, 2 * gh + 30, 14), "dark");
for y in T.ROW:
    for q in (-9, 0, 9): A.tube((gx - 12, y + q, 184), (gx - 15, y + q, 184), 3.4, 3.4, "gate_red", 12)
    A.box((gx - 9, y, 184), (6, 30, 11), "dark")


# ---------------------------------------------------------------- the 13 advertising panels of track_plan.ADS: plain grey here, as they are in the hangar; photo.py puts a picture on them (ADART)
def ad(a):
    n = "ad_" + a["id"]; m = mat(n, "#3a3d42", .6); w, h = a["size"]; c = np.array(a["c"], float); off = w / 2 if a.get("mast") else 0
    for j, y in enumerate(a["yaw"]): v = np.array([math.cos(math.radians(y)), math.sin(math.radians(y)), 0]); board(c + v * off, w, h, y, n, not off and j == 0)
    q = math.radians(a["yaw"][0]); f = np.array([math.cos(q), math.sin(q), 0]); r = np.array([-f[1], f[0], 0]); low = c[2] - h / 2
    if off: A.box(c, (w, w, h), "dark"); A.tube((c[0], c[1], max(0, hz(c[0], c[1]) - 5)), (c[0], c[1], low), 11, 9, "conc_dark", 18); USED.append((c[0], c[1], 62, 62))
    if a.get("stand"):
        for sg in (-1, 1): p = c - f * 7 + r * sg * w * .36; A.tube((p[0], p[1], hz(p[0], p[1]) - 8), (p[0], p[1], c[2] + h * .3), 4, 4, "steel", 10)
        USED.append((c[0], c[1], abs(r[0]) * w / 2 + 14, abs(r[1]) * w / 2 + 14))
    if a.get("back"): [A.tube((c[0] + sg * w * .4, c[1] + 9, -895), (c[0] + sg * w * .4, c[1] + 9, c[2] + h * .4), 12, 12, "dark", 12) for sg in (-1, 1)]
    if a.get("gate"):
        i = at(a["gate"])
        for sg in (-1, 1): A.tube(side(i, sg * (HW[i] + 30), -13), side(i, sg * (HW[i] + 30), c[2] - Z[i] + h / 2), 4, 4, "steel", 10); A.tube(side(i, sg * (w / 2), c[2] - Z[i]), side(i, sg * (HW[i] + 30), c[2] - Z[i]), 3, 3, "steel", 8)
    if a["id"] == "AD4":
        i = at(T.ARCH[0] + T.ARCH[1] / 2); top = .21 * T.ARCH[1] - 6; A.tube(side(i, -HW[i] - 34, top), side(i, HW[i] + 34, top), 4, 4, "red_steel", 10); [A.tube(side(i, sg * 110, c[2] - Z[i] + h / 2), side(i, sg * 110, top), 2, 2, "steel", 8) for sg in (-1, 1)]
USED = [(1700, 620, 130, 60), (1500, 690, 60, 60)]      # camera C7 stands here and looks past: no plants


# ---------------------------------------------------------------- bridges
def free_of_roads(Q, own, rad):      # no part of a bridge in the space above any lane
    for p in Q:
        d = np.linalg.norm(C - p[:2], axis=1) - HW; bad = (d < rad) & (p[2] > Z - 12) & (p[2] < Z + 62)
        if bad.any(): return False
    return True
def arch(s0, s1, h, m="red_steel"):
    L = np.linspace(s0, s1, 41); out = []; e = lambda i: HW[i] + 34
    ribs = [[side(at(s), sg * e(at(s)), h * 4 * t * (1 - t) - 6) for s, t in zip(L, np.linspace(0, 1, 41))] for sg in (-1, 1)]
    if not free_of_roads([p for r in ribs for p in r], None, 11): return None
    def draw():
        for r, sg in zip(ribs, (-1, 1)):
            A.path(r, 8, m, 14); A.path([p + [0, 0, 24 * min(1, 6 * t * (1 - t))] for p, t in zip(r, np.linspace(0, 1, 41))], 4.5, m, 10)
            for j in range(2, 39, 2): i = at(L[j]); p = r[j]; q = side(i, sg * e(i), -5); A.tube(q, p, 1.3, 1.3, "steel", 6); t = j / 40; A.tube(p, p + [0, 0, 24 * min(1, 6 * t * (1 - t))], 2, 2, m, 6)
        for j in range(3, 38, 3):
            if h * 4 * (j / 40) * (1 - j / 40) > 78: A.tube(ribs[0][j], ribs[1][j], 3, 3, m, 8); j < 34 and A.tube(ribs[0][j], ribs[1][j + 3], 1.8, 1.8, m, 6)
        for q in (0, 40): [A.box(r[q] - [0, 0, 8], (34, 24, 30), "concrete", math.atan2(*TN[at(L[q])][::-1])) for r in ribs if not in_car_space(r[q] + np.array([[a, b, c] for a in (-20, 0, 20) for b in (-20, 0, 20) for c in (-24, -8, 8)])).any()]
    return draw
def suspension(ta, tb, back, h=235, sag=46):
    e = lambda i: HW[i] + 34; tw = [at(ta), at(tb)]; a0, b0 = at(ta - back), at(tb + back); Q = [side(i, sg * e(i), z) for i in tw for sg in (-1, 1) for z in (20, 60, 120, h)]
    if not free_of_roads(Q, None, 9): return None
    def draw():
        for i in tw:
            an = math.atan2(*TN[i][::-1])
            for sg in (-1, 1): A.box(side(i, sg * e(i), h / 2 - 20), (24, 17, h + 44), "concrete", an); A.box(side(i, sg * e(i), h + 6), (32, 24, 8), "concrete", an); A.tube(side(i, sg * e(i), h + 10), side(i, sg * e(i), h + 24), 2, 1, "gate_red", 8)
            for sg in (-1, 1):
                q = side(i, sg * e(i), 0); g0 = hz(*q[:2]); col = np.array([[q[0] + a, q[1] + b, z] for a in (-13, 0, 13) for b in (-13, 0, 13) for z in np.arange(g0, q[2] - 30, 12)])
                if len(col) and not in_car_space(col, 5).any(): A.box((q[0], q[1], (g0 - 6 + q[2] - 30) / 2), (24, 17, q[2] - 30 - g0 + 6), 'concrete', an)
            for z in (92, 158, h - 12): A.box(side(i, 0, z), (15, 2 * e(i), 13), "concrete", an)
            A.box(side(i, 0, -26), (26, 2 * e(i) + 30, 24), "concrete", an)
        for sg in (-1, 1):
            L = np.linspace(ta, tb, 61); cab = [side(at(s), sg * e(at(s)), 0)[:2].tolist() + [side(at(s), 0, 0)[2] + sag + (h - sag) * (2 * t - 1) ** 2] for s, t in zip(L, np.linspace(0, 1, 61))]; A.path(cab, 2.8, "steel", 10)
            for j in range(2, 60, 2): i = at(L[j]); A.tube(side(i, sg * e(i), 0), cab[j], .9, .9, "steel", 5)
            for i, s_, d in ((tw[0], ta, -1), (tw[1], tb, 1)):
                end = at(s_ + d * back); P_ = [side(at(s_ + d * back * t), sg * e(at(s_ + d * back * t)), h * (1 - t) ** 1.25) for t in np.linspace(0, 1, 25)]; A.path(P_, 2.8, "steel", 10); [A.tube(side(at(s_ + d * back * t), sg * e(at(s_ + d * back * t)), 0), P_[j], .9, .9, "steel", 5) for j, t in enumerate(np.linspace(0, 1, 25)) if 0 < j < 22 and j % 2 == 0]
    return draw
best = {}
bend_ = lambda a, L: float(abs(K[at(a):at(a + L)].sum()) * T.LAP / N)
for a0 in range(23600, 25000, 50):      # the red arch carries the sky road across the gorge
    for L in (1700, 1600, 1500, 1400, 1300, 1200, 1100, 1000, 900):
        if Z[at(a0)] < 62 or bend_(a0, L) > .8: continue
        if arch(a0, a0 + L, .21 * L): best.setdefault("arch", []).append((L, a0, round(bend_(a0, L), 2))); break
for a0 in range(27300, 29300, 50):      # the suspension bridge, back over the gorge to the cliff
    for L in (1500, 1400, 1300, 1200, 1100, 1000, 900):
        if bend_(a0, L) > .75: continue
        if suspension(a0, a0 + L, 260, 215, 40): best.setdefault("susp", []).append((L, a0, round(bend_(a0, L), 2))); break
print("@bridges", {k_: sorted(v_)[-6:] for k_, v_ in best.items()}, flush=True)
[ad(a) for a in T.ADS]; exec(open(os.path.join(H_, "dress2.py")).read())
