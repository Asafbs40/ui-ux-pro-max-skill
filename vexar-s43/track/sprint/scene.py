"""Photoreal 1:1 scene of the Sprint test track (Blender 4.5 as a Python module). It borrows the look of the league track (../scene.py, ../mature.py,
../street.py are read, never changed) and builds its own road: variable width, one-row start, three floors, a tunnel and two bridges.
    python scene.py -- <outdir> <shots> <samples>      RES=1920x1080     shots: hero, start, tunnel, inside, arch, cable, top, fpvstart, fpvtunnel"""
import math, os, sys, types
import numpy as np
from PIL import Image, ImageDraw
__file__ = os.path.abspath(__file__); HERE = os.path.dirname(__file__); LG = os.path.join(HERE, ".."); sys.path[:0] = [HERE]; sys.path.append(LG)
import track_plan as T
SPLIT = T.SPLIT_X
_m = T.RALLY; _c = np.where(np.diff(_m.astype(int)))[0]
RY = types.ModuleType("rally"); RY.SPLIT_X, RY.MASK, RY.RELIEF, RY.height = SPLIT, _m, .3, lambda s: np.zeros(len(np.atleast_1d(s))); RY.SEG = [(int(a) + 1, int(b)) for a, b in zip(_c[::2], _c[1::2])]; assert not _m[0]; sys.modules["rally"] = RY
SRC = open(os.path.join(LG, "scene.py")).read()
def cut(a, b): i = SRC.index(a); return SRC[i:SRC.index(b, i)].replace('HERE, "..", "cad"', 'HERE, "..", "..", "cad"').replace('"..", "broadcast"', '"..", "..", "broadcast"')
exec(compile(cut("import json, math, os, sys", "\nW2 = T.TW / 2; up ="), "scene.py (league)", "exec"), globals())      # car, mesh helpers, materials
import dressing as DR, street as ST
SLOTS = []; W2 = T.TW / 2; N = len(T.C); up = T.Z > 1; wrap = lambda m: m
IN = (T.s >= T.TUNNEL["s0"]) & (T.s <= T.TUNNEL["s1"])


def strip(name, mask, prof, m, every=1):
    """Like ribbon, but each point is (side, mm outside the road edge, height), so it follows the road where it gets wider."""
    for r in runs(mask):
        r = np.r_[r[:-1:every], r[-1]]; k = len(prof); v = np.concatenate([T.C[r] + (sg * (T.HW[r] + o))[:, None] * NR[r] for sg, o, _ in prof]); z = np.concatenate([T.Z[r] + dz for _, _, dz in prof]); L = len(r); f = []
        for a in range(k if k > 2 else 1): b = (a + 1) % k; f += [(a * L + q, b * L + q, b * L + q + 1, a * L + q + 1) for q in range(L - 1)]
        mesh(name, np.c_[v, z], f, m)


# ---- road, decks, rails
tar = ~STAGE; strip("road", tar, [(-1, 0, 1.0), (1, 0, 1.0)], asphalt)
for sg in (-1, 1): strip("edge", tar, [(sg, -12, 1.6), (sg, -4, 1.6)], white)
wide = T.HW > W2 + 4; ribbon("dash", (np.arange(N) % 24 < 9) & tar & ~wide, [(-3, 1.6), (3, 1.6)], white)
dk = T.Z > 11; ribbon("deck", dk, [(-W2 - 20, -.6), (W2 + 20, -.6), (W2 + 20, -10), (-W2 - 20, -10)], ply); strip("under", dk, [(-1, 19, -10.4), (1, 19, -10.4)], mat("under_white", srgb("#f1f2f3"), 0, .9))
for sg in (-1, 1): strip("fascia", up & tar, [(sg, 20, -10), (sg, 22, -10), (sg, 22, -.8), (sg, 20, -.8)], conc)
for e_ in (-115, 0, 115): ribbon("under_led", T.Z > 90, [(e_ - 5, -11), (e_ + 5, -11)], led)
edge = np.minimum(T.C, [T.BX, T.BY] - T.C).min(1) - T.HW < 230; trimd = mat("rail_edge_desert", srgb("#7a6f61"), 0, .8)
for sg, mk in ((1, up), (-1, up | edge)):
    mk = mk & ~IN; strip("rail", mk, [(sg, 7, 0), (sg, 9, 0), (sg, 9, T.RAIL_H), (sg, 7, T.RAIL_H)], rail)
    for k_, m_ in ((mk & tar, trim), (mk & STAGE, trimd)): strip("rail_top", k_, [(sg, 6.5, T.RAIL_H), (sg, 9.5, T.RAIL_H), (sg, 9.5, T.RAIL_H + 1.5), (sg, 6.5, T.RAIL_H + 1.5)], m_)
U = D.supports(); pa = np.array([u[k] for u in U for k in "ab"])
for u in U:
    a, b, z = np.array(u["a"]), np.array(u["b"]), u["z"] - 10; pm = rockp if (a + b)[0] / 2 < SPLIT else conc
    for q in (a, b): tube("post", (*q, 0), (*q, z), 8, 8, pm)
    box("beam", (*(a + b) / 2, z - 15), (np.linalg.norm(b - a) + 18, 20, 30), pm, math.atan2(*(b - a)[::-1]))
ST.rally(globals())
# ---- the start: one line right across, eight numbered places
nw = 20; w_ = 2 * T.ROW_HALF / nw
for j in range(nw):
    for q in range(2): box("chk", (T.LINE_X + (q - .5) * 26, T.START_Y - T.ROW_HALF + (j + .5) * w_, 1.8), (26, w_, .6), white if (j + q) % 2 else black)
def label(txt, x, y, w, h, col=(238, 240, 242)):
    im = Image.new("RGB", (256, 256), (60, 64, 70)); dr = ImageDraw.Draw(im); dr.text((128, 128), txt, font=ST.font(230), fill=col, anchor="mm"); im = im.rotate(90)
    o = mesh("paint_no", [(x - w / 2, y - h / 2, 1.7), (x + w / 2, y - h / 2, 1.7), (x + w / 2, y + h / 2, 1.7), (x - w / 2, y + h / 2, 1.7)], [(0, 1, 2, 3)], ST.tex(globals(), "no" + txt, im)); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
for j, y in enumerate(T.ROW):
    for sg in (-1, 1): box("grid", (T.LINE_X - 70, y + sg * 32, 1.8), (100, 3, .6), white)
    box("grid", (T.LINE_X - 20, y, 1.8), (3, 64, .6), white); label(str(j + 1), T.LINE_X - 158, y, 44, 44)
for j in range(7):                                                                    # lane lines that run out as the road narrows
    y0 = T.START_Y + (3 - j) * T.ROW_PITCH
    for q in range(9):
        x = T.LINE_X + 90 + q * 75; i = int(np.argmin(np.abs(T.s - (x - T.LINE_X)))); f = T.HW[i] / T.ROW_HALF; box("grid", (x, T.START_Y + (y0 - T.START_Y) * f, 1.8), (30, 2.4, .6), white)
# ---- table, terrain
box("table", (2000, 1500, -45), (4000, 3000, 89), tcol); mesh("hangar", [(-9000, -9000, -900), (13000, -9000, -900), (13000, 12000, -900), (-9000, 12000, -900)], [(0, 1, 2, 3)], mat("hangar_floor", srgb("#0b0b0c"), 0, .9))
gx, gy_ = np.arange(0, 4000.1, 12.5), np.arange(0, 3000.1, 12.5); X, Y = np.meshgrid(gx, gy_); Q = np.c_[X.ravel(), Y.ravel()]; low = T.Z <= 70; ra = T.Z > 1
def dist(A, W=0.): return np.concatenate([(np.linalg.norm(q[:, None] - A[None], axis=2) - W).min(1) for q in np.array_split(Q, 60)])
d = dist(T.C[low][::6], T.HW[low][::6]) - 24; d = np.minimum(d, .8 * np.minimum(Q, [T.BX, T.BY] - Q).min(1)); tun = T.C[IN][::6]; d = np.minimum(d, dist(tun) - W2 - 50)
rC, rZ = T.C[ra][::6], T.Z[ra][::6]; cap = np.full(len(Q), 1e9)
for ch in np.array_split(np.arange(len(Q)), 60): dd = np.linalg.norm(Q[ch][:, None] - rC[None], axis=2); cap[ch] = np.where(dd < W2 + 45, rZ[None] - 95, 1e9).min(1)
dr = np.maximum(dist(rC) - W2 - 45, 0); n2 = sum(a * np.sin(Q[:, 0] / l + p1) * np.cos(Q[:, 1] / (l * .8) + p2) for a, l, p1, p2 in ((1, 210, .4, 1.1), (.55, 105, 2.0, .3), (.3, 57, .7, 2.2)))
lz = [i for i in np.where((np.abs(Q[:, 0] - 1000) < 350) & (np.abs(Q[:, 1] - 1850) < 330))[0]]; bst = max(lz, key=lambda i: min(d[i], dr[i])); MT.RUIN = (float(Q[bst][0]), float(Q[bst][1]), 70.); print("@ruin at", MT.RUIN, "free", round(min(d[bst], dr[bst])), flush=True)
H = MT.canyon(globals(), d, cap, dr, n2).reshape(X.shape)
for _ in range(2): H[1:-1, 1:-1] = (H[1:-1, 1:-1] * 4 + H[:-2, 1:-1] + H[2:, 1:-1] + H[1:-1, :-2] + H[1:-1, 2:]) / 8
cx = SPLIT + 26 * np.sin(Q[:, 1] / 61) + 14 * np.sin(Q[:, 1] / 23 + 1); cx = np.where(Q[:, 1] < 760, 330 + (cx - SPLIT), cx); CITY = Q[:, 0] > cx; wc = np.clip((Q[:, 0] - cx + 170) / 170, 0, 1).reshape(X.shape); wc = wc * wc * (3 - 2 * wc)
fl_ = np.where(Q[:, 0] > 330, np.clip((Q[:, 1] - 760) / 170, 0, 1), 1).reshape(X.shape); fl_ = 1 - (1 - fl_) * np.clip((X - 330) / 120, 0, 1); H = H * fl_ * (1 - wc) + 3.0 * wc; H = np.where(d.reshape(X.shape) <= 0, -.1, H); ny, nx = X.shape; F_ = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); Fq = np.c_[F_, F_ + 1, F_ + nx + 1, F_ + nx]
mesh("base", [(0, 0, -.2), (4000, 0, -.2), (4000, 3000, -.2), (0, 3000, -.2)], [(0, 1, 2, 3)], mat("ground", srgb("#6c5d4e"), 0, .95))
zat = MT.terrain(globals(), H, d, gx, gy_); pave = ST.paving(globals()); mesh("terrain_city", np.c_[Q, np.where(d <= 0, .3, np.maximum(H.ravel(), 0) + .6)], Fq[CITY[F_]], pave)
# ---- things that stand on it
C_ = {k: mat("sp_" + k, srgb(v), 0, .7) for k, v in dict(dark="#15181c", white="#c9ccd1", rock="#8d775b").items()}; MT.palette(globals(), C_); C_["bridge"] = mat("bridge", srgb("#e3e5e8"), 0, .35); [C_.__setitem__("st%d" % q, mat("st%d" % q, srgb(h), 0, .92)) for q, h in enumerate(("#80715d", "#8b7b66", "#75674f"))]; C_["cord"] = mat("cord", srgb("#b9bec6"), 0, .5); C_["gred"] = mat("gred", srgb("#ff1a12"), 0, .4, emit=srgb("#ff1a12"), estr=3); C_["bled"] = mat("bled", srgb("#0088FF"), 0, .4, emit=srgb("#0088FF"), estr=3.5)
class Acc:                                                                             # many small solids, one mesh per material (as in ../dressing.py)
    def __init__(s): s.d = {}
    def add(s, v, f, m): V_, F = s.d.setdefault(m, ([], [])); o = sum(len(q) for q in V_); V_.append(np.asarray(v, float)); F += [tuple(i + o for i in q) for q in f]
    def tube(s, a, b, ra, rb, m, k=8):
        a, b = np.array(a, float), np.array(b, float); d_ = (b - a) / np.linalg.norm(b - a); u = np.cross(d_, [0, 0, 1.] if abs(d_[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d_, u); A_ = np.arange(k) / k * 2 * math.pi; r = np.cos(A_)[:, None] * u + np.sin(A_)[:, None] * w
        s.add(np.r_[a + ra * r, b + rb * r], [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))], m)
    def box(s, c, z, m, rot=0.):
        x, y, h = np.array(z) / 2; q = np.array([[a * x, b * y, e * h] for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]); ca, sa = math.cos(rot), math.sin(rot); s.add(np.c_[q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca, q[:, 2]] + np.array(c, float), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
    def done(s, name): [mesh("dr_" + name, np.concatenate(V_), F, C_[m]) for m, (V_, F) in s.d.items()]
A = Acc(); at_s = lambda x: int(np.argmin(np.abs(T.s - x % T.LAP))); side = lambda i, e, z: np.r_[T.C[i] + e * NR[i], T.Z[i] + z]
# start gantry over the whole row, low enough to be in the driver's view, 80 mm past the line
gx0, gh = T.LINE_X + 90, T.HW[at_s(90)] + 22
for sg in (-1, 1): A.box((gx0, T.START_Y + sg * gh, 95), (16, 14, 190), "dark")
A.box((gx0, T.START_Y, 183), (22, 2 * gh + 14, 26), "dark"); [A.box((gx0 - 12, y, 183), (2, 20, 7), "gred") for y in T.ROW]
im_ = Image.new("RGB", (1600, 128), (12, 14, 17)); ImageDraw.Draw(im_).text((800, 64), "VEXAR   SPRINT", font=ST.font(104), fill=(228, 255, 0), anchor="mm"); o = mesh("sign_gantry", [(gx0 + 11.5, T.START_Y - 163, 170), (gx0 + 11.5, T.START_Y + 163, 170), (gx0 + 11.5, T.START_Y + 163, 196), (gx0 + 11.5, T.START_Y - 163, 196)], [(0, 1, 2, 3)], ST.tex(globals(), "gantry", im_, im_, .8)); o.data.uv_layers.new(name="uv").data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
# bridges. Light parts only (foam, wood, cord): they carry nothing, the posts carry the deck
for b in T.BRIDGES:
    L = b["s1"] - b["s0"]; ii = [at_s(b["s0"] + q * L / 48) for q in range(49)]
    for sg in (-1, 1):
        if b["kind"] == "arch":
            rib = [side(i, sg * (W2 + 27), -14 + (b["rise"] + 14) * 4 * (q / 48) * (1 - q / 48)) for q, i in enumerate(ii)]
            for p, q in zip(rib, rib[1:]): A.tube(p, q, 6.5, 6.5, "bridge", 10)
            for q in range(5, 46, 3): A.tube(rib[q], side(ii[q], sg * (W2 + 24), -4), .8, .8, "cord", 5)
            for q in range(0, 48): A.tube(side(ii[q], sg * (W2 + 23), -5), side(ii[q + 1], sg * (W2 + 23), -5), 1.3, 1.3, "bled", 6)
        else:
            i0 = at_s((b["s0"] + b["s1"]) / 2); top = side(i0, sg * (W2 + 10), b["tower"]); foot = side(i0, sg * (W2 + 34), -40); A.tube(foot, top, 9, 5.5, "bridge", 12)
            for q in range(49):
                if q % 3 == 0 and abs(q - 24) > 3: f = abs(q - 24) / 24; c0, c1 = foot + (top - foot) * (.62 + .36 * f), side(ii[q], sg * (W2 + 24), -4); cl = c0 + (c1 - c0) * np.linspace(0, 1, 60)[:, None]; cd_ = np.linalg.norm(cl[:, None, :2] - T.C[None, ::4], axis=2) - T.HW[::4]; cz_ = cl[:, 2][:, None] - T.Z[None, ::4]; ((cd_ < 13) & (cz_ > 0) & (cz_ < 66)).any() or A.tube(c0, c1, .8, .8, "cord", 5)      # the bridge bends: a cable that would cut over the kerb is left out
            for q in range(0, 48): A.tube(side(ii[q], sg * (W2 + 23), -5), side(ii[q + 1], sg * (W2 + 23), -5), 1.3, 1.3, "bled", 6)
    if b["kind"] == "cable": A.tube(side(i0, -W2 - 16, 215), side(i0, W2 + 16, 215), 5, 5, "bridge", 10); A.tube(side(i0, -W2 - 10, b["tower"]), side(i0, W2 + 10, b["tower"]), 4, 4, "bridge", 10)
# ---- the tunnel: a lift-off rock shell with windows on the inside of the lap, lit inside so that the picture never goes dark
ti = np.arange(at_s(T.TUNNEL["s0"]), at_s(T.TUNNEL["s1"]) + 1)[::2]; nt_ = len(ti); wl, ht = T.TUNNEL["wall"], T.TUNNEL["height"]; rg = np.random.default_rng(5)
def shell(pts, name, m, flip=False, skip=None, smooth=True, col=None): k = len(pts); mesh(name, np.concatenate(pts), [(a * nt_ + q, a * nt_ + q + 1, (a + 1) * nt_ + q + 1, (a + 1) * nt_ + q) for a in range(k - 1) for q in range(nt_ - 1) if not (skip and skip(a, q))], m, smooth, col)
arc = np.linspace(0, math.pi, 13); inn = [(W2 + wl, 0), (W2 + wl, 24), (W2 + wl, 74)] + [((W2 + wl) * math.cos(a), 84 + (ht - 84) * math.sin(a) ** .8) for a in arc] + [(-W2 - wl, 74), (-W2 - wl, 24), (-W2 - wl, 0)]      # + = inside of the lap
win = lambda a, q: a == 1 and 5 < q % 30 < 25 and 6 < q < nt_ - 6
wall_in = mat("tunnel_in", srgb("#8f8576"), 0, .9); shell([np.c_[T.C[ti] + e * NR[ti], np.full(nt_, z)] for e, z in inn], "dr_tunnel_in", wall_in, skip=win, smooth=False)
cu = np.cumsum(np.r_[0, [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(inn, inn[1:])]]); out_e = []
RN = MT.fbm((len(inn), nt_), 5, rg, 3); BG_ = MT.fbm((len(inn), nt_), 14, rg, 2)
for a, (e, z) in enumerate(inn):
    c0 = np.array([0, 40.]); v = np.array([e, z - 0.]) - c0; hill = 1 if z < 80 else 1 + .10 * (1 - abs(e) / (W2 + wl)); th = 12 + 16 * RN[a] + 12 * BG_[a]; th = th * (.55 if z < 80 else 1.6)
    if e < 0 and z < 80: th = np.minimum(th, 24)
    if 0 < e and z < 80: th = np.where([win(1, q) or win(1, q - 1) for q in range(nt_)], np.minimum(th, 11), th)
    n = np.array([np.sign(e), 0.]) if z < 80 else np.array([e / (W2 + wl) * .8, 1.]); n = n / np.linalg.norm(n); out_e.append(np.c_[T.C[ti] + (e + n[0] * th)[:, None] * NR[ti], z * hill + n[1] * th])
pal = np.array([srgb(h) for h in ("#7a6b59", "#6c5d4e", "#8d7e6a", "#5f5144", "#857663")]); co = np.concatenate([pal[((p[:, 2] + 10 * BG_[a]) // 13).astype(int) % 5] * (.8 + .45 * RN[a])[:, None] for a, p in enumerate(out_e)]); rm_ = mat("tunnel_rock", (1, 1, 1), 0, .95); vc = rm_.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; ST.grain(rm_.node_tree, vc.outputs[0], 90, .75, 1.2, .8)
shell(out_e, "dr_tunnel_out", rm_, skip=win, smooth=False, col=co)
inp = [np.c_[T.C[ti] + e * NR[ti], np.full(nt_, z)] for e, z in inn]
for q in (0, nt_ - 1): mesh("dr_tunnel_face", np.r_[[p[q] for p in inp], [p[q] for p in out_e]], [(a, a + 1, len(inn) + a + 1, len(inn) + a) for a in range(len(inn) - 1)], C_["lime"])
for a_ in (1, 2):                                                                      # sills and heads of the windows
    ed = [q for q in range(nt_ - 1) if win(1, q)]; mesh("dr_tunnel_sill", np.r_[inp[a_], out_e[a_]], [(q, q + 1, nt_ + q + 1, nt_ + q) for q in ed], C_["lime"])
js = [q for q in range(1, nt_ - 1) if win(1, q) != win(1, q - 1)]; mesh("dr_tunnel_jamb", np.concatenate([[inp[1][q], inp[2][q], out_e[2][q], out_e[1][q]] for q in js]), [tuple(range(4 * k, 4 * k + 4)) for k in range(len(js))], C_["lime"])
for q, dn in ((0, -1), (nt_ - 1, 1)):                                                    # a ring of cut stones round both mouths
    tq = np.r_[TN[ti[q]], 0] * dn; c_i = np.r_[T.C[ti[q]], 40.]
    for a in range(len(inn) - 1):
        p0, p1 = inp[a][q], inp[a + 1][q]; o0, o1 = (p + (p - c_i) / np.linalg.norm(p - c_i) * 22 for p in (p0, p1)); g_ = [p0 + (p1 - p0) * .03, p0 + (p1 - p0) * .97, o0 + (o1 - o0) * .97, o0 + (o1 - o0) * .03]; dp = 9 + 2.5 * (a % 2)
        A.add(np.array(g_ + [p + tq * dp for p in g_]), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "st%d" % (a % 3))
ledt = mat("tunnel_led", (1, 1, 1), 0, .5, emit=(1, .90, .74), estr=8)
for e0 in (-70, 70): shell([np.c_[T.C[ti] + (e0 + w) * NR[ti], np.full(nt_, ht - 9)] for w in (-4, 4)], "tunnel_led", ledt)
ribbon("dr_refl", IN, [(-W2 - wl + 1, 20), (-W2 - wl + 1, 23)], C_["refl"])
# ---- plants, ruin, city
plant = MT.plants(globals()); wcr, hz = wc.ravel(), H.ravel(); postd = dist(pa); used = [np.array([MT.RUIN[0] + a, MT.RUIN[1] + b]) for a in (-60, 0, 60) for b in (-40, 40)]
def spots(n_, need_d, need_r, gap):
    got = 0
    for q in rng.permutation(np.where((wcr < .3) & (d > need_d) & (dr > need_r) & (postd > 35))[0]):
        if all(np.hypot(*(Q[q] - u_)) > gap for u_ in used): used.append(Q[q]); got += 1; yield Q[q]
        if got >= n_: return
for x, y in spots(8, 26, 75, 60): plant("palm", x, y, zat(x, y) - 3, rng.uniform(120, 180))
for x, y in spots(16, 22, 45, 70): plant("acacia", x, y, zat(x, y) - 2, rng.uniform(70, 110))
for x, y in spots(150, 10, 5, 20): plant("tuft", x, y, zat(x, y) - 1, rng.uniform(9, 20))
wd = np.where(T.HW > W2 + 2)[0]; T2 = types.SimpleNamespace(**{k: getattr(T, k) for k in ("TW", "PIT", "CAMS", "LAP", "s")}); ex = [T.C[wd] + (f * (T.HW[wd] - W2))[:, None] * NR[wd] for f in (-1, -.5, .5, 1)]      # the league scenery code knows one road width: show it the wide start as extra lanes
T2.C, T2.Z = np.concatenate([T.C] + ex), np.concatenate([T.Z] + [T.Z[wd]] * 4)
AM = Acc(); MT.desert({**globals(), "T": T2}, AM, zat, plant); AM.done("mt")
LOW, LW = T.C[T.Z < 95][::4], T.HW[T.Z < 95][::4]; RZs = T.C[ra][::4], T.Z[ra][::4]
def room(P, h, lane=22):
    P = np.atleast_2d(P); q = lambda A_: np.linalg.norm(P[:, None] - A_[None], axis=2)
    if P.min() < 10 or P[:, 0].max() > 3990 or P[:, 1].max() > 2990 or P[:, 0].min() < SPLIT + 40 or (q(LOW) - LW).min() < lane or q(pa).min() < 15: return 0
    dd = q(RZs[0]); ov = dd < W2 + 30; return max(0, min([h] + ([float(np.broadcast_to(RZs[1], dd.shape)[ov].min()) - 45] if ov.any() else [])))
def lamp_free(p, z):                      # a lamp on a deck must not grow into a lane that passes higher up, nor hang over its edge
    dd = np.linalg.norm(T.C[::4] - p, axis=1) - T.HW[::4]; return dd[(T.Z[::4] > z - 75) & (T.Z[::4] < z + 135)].min() > 11 and dd[(T.Z[::4] > z + 20) & (T.Z[::4] < z + 135)].min(initial=999) > 50
def arm_free(p): dd = np.linalg.norm(T.C[::4] - p, axis=1) - T.HW[::4]; return dd[(T.Z[::4] > 70) & (T.Z[::4] < 165)].min() > 50
MT.lamp_free, MT.arm_free = lamp_free, arm_free
cs = open(os.path.join(LG, "mature.py")).read(); cs = cs[cs.index("def city(e, room"):cs.index("\ndef palette(e")]
for a, b in (("x = 3060.; q = 0", "x = 1960.; q = 0"), ("while x < 6060:", "while x < 3990:"), ("2632 + (q % 3) * 16", "3118 + (q % 3) * 16"), ("cx, cy = x + 16, 2632 + 32 - 65 - 26", "cx, cy = x + 16, 3118 + 32 - 65 - 26"), ("(4570, 2535, -5.8), (2860, 70, 10)", "(2975, 3027, -5.8), (2060, 50, 10)"), ("range(3080, 4300, 20)", "range(2000, 3800, 20)"), ("range(700, 2420, 20)", "range(500, 2900, 20)"), ("x - 3280, y - 1500", "x - 2600, y - 800"),
             ("rng.uniform(3500, 5920), rng.uniform(480, 2440)", "rng.uniform(1980, 3940), rng.uniform(420, 2940)"), ("rng.uniform((3080, 300), (5960, 2480))", "rng.uniform((1980, 300), (3960, 2960))"), ("np.hypot(x - 4420, y - 1000) < 70", "np.hypot(x - 4420, y - 1000) < -900"), ("if T.Z[i] > 11: lamp(", "if T.Z[i] > 11 and lamp_free(p, T.Z[i]): lamp("), ("if room(p, 200, 13)", "if T.Z[i] <= 11 and arm_free(p) and room(p, 200, 13)")): assert cs.count(a) == 1, a; cs = cs.replace(a, b)
exec(compile(cs, "mature.city", "exec"), MT.__dict__); AC = Acc(); MT.city(globals(), room, AC, C_, plant, zat); AC.done("city"); A.done("set")
z0 = -90
MT.board(globals(), "back", 4096, .33, .47, .5, [(-1700, 3500), (5700, 3500)], z0, 1250, 6); MT.board(globals(), "left", 1700, .8, 2., 2., [(-1000, -300), (-1000, 3500)], z0, 800, 7); MT.board(globals(), "right", 1700, .15, -.3, -.4, [(5000, 3500), (5000, -300)], z0, 800, 8)
bpy.context.view_layer.update()
# ---- check: nothing stands in the space a car needs
from scipy.spatial import cKDTree
TREE = cKDTree(T.C[::6]); t6 = (np.roll(T.C, -1, 0) - np.roll(T.C, 1, 0))[::6]; t6 = t6 / np.linalg.norm(t6, axis=1, keepdims=True); st6 = T.LAP / len(t6)
def in_car_space(q, rim=9):      # compared with the road straight across from the point, not with the road further up or down a ramp
    v = q[:, None, :2] - c6[None]; al = np.abs((v * t6[None]).sum(2)); ov = q[:, 2][:, None] - z6[None]; return ((ov > .5) & (ov < 60) & (np.linalg.norm(v, axis=2) - h6 < rim) & (al < st6)).any(1)
bad, ctl, c6, z6, h6 = {}, 0, T.C[::6], T.Z[::6], T.HW[::6]
for o in sc.objects:
    if o.type != "MESH" or not o.data.vertices or not o.name.startswith(("terrain", "dr_", "blob", "post", "beam", "frond")): continue
    q = np.empty(3 * len(o.data.vertices), "f"); o.data.vertices.foreach_get("co", q); mw = np.array(o.matrix_world, "f"); q = np.unique(np.round((q.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]) * 1000), axis=0)
    if o.name.startswith(("dr_", "post", "beam")):                                      # long thin parts have corners only at their ends: look along their edges too
        ee = np.empty(2 * len(o.data.edges), "i"); o.data.edges.foreach_get("vertices", ee); ee = ee.reshape(-1, 2); q0 = np.empty(3 * len(o.data.vertices), "f"); o.data.vertices.foreach_get("co", q0); q0 = (q0.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]) * 1000
        a_, b_ = q0[ee[:, 0]], q0[ee[:, 1]]; lg = np.linalg.norm(a_ - b_, axis=1) > 25; q = np.r_[q, np.concatenate([a_[lg] + (b_[lg] - a_[lg]) * f for f in np.linspace(.05, .95, 13)])]
    near_ = TREE.query(q[:, :2], distance_upper_bound=420)[0] < 420; q = q[near_ & (q[:, 2] < 325)]
    if not len(q): continue
    for q in np.array_split(q, len(q) // 3000 + 1):
        hit_ = in_car_space(q); n_ = int(hit_.sum()); ctl += int(in_car_space(q, 80).sum())
        if n_: bad[o.name] = bad.get(o.name, 0) + n_; print("@in the way", o.name, o.data.materials[0].name, q[hit_][:3].tolist(), flush=True)
nr_ = np.c_[-t6[:, 1], t6[:, 0]]; miss = [int((~in_car_space(np.c_[c6 + nr_ * (f * h6)[:, None], z6 + 30])).sum()) for f in (-1, -.5, 0, .5, 1)]; print("@test obstacles missed:", miss, flush=True); assert not any(miss)
print("@scenery in car space:", bad, "control", ctl, flush=True); assert not bad and ctl > 0
# ---- light and camera
exec(compile(cut("def area(loc", "area((3, 1.25"), "area", "exec"), globals()); area((2, 1.5, 2.6), (2, 1.5001, 0), 4, 3, 215); area((-1.5, -2.5, 2.6), (2, 1.4, .1), 1.2, 1.2, 200, (1, .86, .68)); area((2, .3, 2.4), (2, 3.4, .5), 4, .3, 30)
exec(compile(cut("w = bpy.data.worlds.new", "# ---- cars on track"), "world", "exec"), globals()); exec(compile(cut("cd = bpy.data.cameras.new", "hero = at("), "cam", "exec"), globals())
rowi = at_s(-34)
for y in T.ROW: place(rowi, y - T.START_Y)
if "run" in SHOTS or "cable" in SHOTS or "arch" in SHOTS or "hero" in SHOTS:
    for x, e in ((23950, 45), (24260, -40), (18700, 30), (19080, -20), (13300, 0), (29560, 20)): place(at_s(x), e)
RES = os.environ.get("RES", "1920x1080").split("x"); r.resolution_x, r.resolution_y = map(int, RES)
def rel(x, a, e, z): i = at_s(x); return np.r_[T.C[i] + a * TN[i] + e * NR[i], T.Z[i] + z] / 1000
VIEW = dict(hero=lambda: look((1.62, -2.55, 2.55), (1.99, 1.42, .0), f=33), start=lambda: look((1.62, -.10, .30), (.96, .42, .03), f=30), front=lambda: look((1.95, .37, .17), (.95, .375, .03), f=32), tunnel=lambda: look((.70, .16, .24), (.25, .95, .07), f=26),
            inside=lambda: look((.98, 1.02, .30), (.22, .86, .05), f=30), arch=lambda: look((2.95, .10, .62), (2.35, 1.12, .27), f=32), cable=lambda: look((3.55, 1.55, .95), (2.45, 2.62, .28), f=32), top=lambda: look((2, 1.4999, 5.4), (2, 1.5, 0), f=52), fpvstart=lambda: look(rel(-40, 0, 38, 24.8), rel(400, 0, 0, 20), f=17), fpvtunnel=lambda: look(rel(29650, 0, 0, 24.8), rel(30050, 0, 0, 26), f=17))
for s in SHOTS: VIEW[s](); bpy.context.view_layer.update(); r.filepath = os.path.join(OUT, s + ".png"); bpy.ops.render.render(write_still=True); print("@done", s, flush=True)
