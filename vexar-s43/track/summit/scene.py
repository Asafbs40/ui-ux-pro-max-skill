"""Photoreal 1:1 scene of VEXAR Summit (Blender 4.5 as a Python module). It borrows the look of the league track (../scene.py, ../mature.py,
../street.py are read, never changed) and builds its own road, the mountain, the rock tunnel, the light tunnel, the boards and the cameras.
    python scene.py -- <outdir> <shots> <samples>      RES=1920x1080     shots: hero, map, start, helix, light, rock, city, top, fpvlight, fpvring, C1 ... C10
Shot map also writes labels.json (where every camera and board is in the picture) for sheets.py."""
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
INS = [(T.s >= q["s0"]) & (T.s <= q["s1"]) for q in T.TUNNELS]; IN = INS[0] | INS[1]; MCX, MCY = T.MC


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
box("table", (3000, 1250, -45), (6000, 2500, 89), tcol); mesh("hangar", [(-9000, -9000, -900), (13000, -9000, -900), (13000, 12000, -900), (-9000, 12000, -900)], [(0, 1, 2, 3)], mat("hangar_floor", srgb("#0b0b0c"), 0, .9))
gx, gy_ = np.arange(0, 6000.1, 12.5), np.arange(0, 2500.1, 12.5); X, Y = np.meshgrid(gx, gy_); Q = np.c_[X.ravel(), Y.ravel()]; low = T.Z <= 70; ra = T.Z > 1
def dist(A, W=0.): return np.concatenate([(np.linalg.norm(q[:, None] - A[None], axis=2) - W).min(1) for q in np.array_split(Q, 60)])
d = dist(T.C[low][::6], T.HW[low][::6]) - 24; d = np.minimum(d, .8 * np.minimum(Q, [T.BX, T.BY] - Q).min(1)); tun = T.C[IN][::6]; d = np.minimum(d, dist(tun) - W2 - 50); rm = np.hypot(Q[:, 0] - MCX, Q[:, 1] - MCY); d = np.minimum(d, rm - 830)
for c in T.CAMS: d = np.minimum(d, np.hypot(Q[:, 0] - c[1], Q[:, 1] - c[2]) - 25) if c[3] < 1000 else d
for c in T.CAMS:                                                                       # low cameras look over open ground
    if c[3] < 130: a_ = np.array(c[1:3], float); v_ = np.array(c[4][:2], float) - a_; u_ = np.clip(((Q[:, :2] - a_) @ v_) / (v_ @ v_), 0, 1); d = np.minimum(d, np.hypot(*(Q[:, :2] - a_ - u_[:, None] * v_).T) - 70 - 170 * u_)
rC, rZ = T.C[ra][::6], T.Z[ra][::6]; cap = np.full(len(Q), 1e9)
for ch in np.array_split(np.arange(len(Q)), 60): dd = np.linalg.norm(Q[ch][:, None] - rC[None], axis=2); cap[ch] = np.where(dd < W2 + 45, rZ[None] - 95, 1e9).min(1)
dr = np.maximum(dist(rC) - W2 - 45, 0); n2 = sum(a * np.sin(Q[:, 0] / l + p1) * np.cos(Q[:, 1] / (l * .8) + p2) for a, l, p1, p2 in ((1, 210, .4, 1.1), (.55, 105, 2.0, .3), (.3, 57, .7, 2.2)))
lz = [i for i in np.where((np.abs(Q[:, 0] - 1500) < 300) & (np.abs(Q[:, 1] - 1580) < 120))[0]]; bst = max(lz, key=lambda i: min(d[i], dr[i])); MT.RUIN = (float(Q[bst][0]), float(Q[bst][1]), 70.); print("@ruin at", MT.RUIN, "free", round(min(d[bst], dr[bst])), flush=True)
H = MT.canyon(globals(), d, cap, dr, n2).reshape(X.shape)
for _ in range(2): H[1:-1, 1:-1] = (H[1:-1, 1:-1] * 4 + H[:-2, 1:-1] + H[2:, 1:-1] + H[1:-1, :-2] + H[1:-1, 2:]) / 8
cx = SPLIT + 26 * np.sin(Q[:, 1] / 61) + 14 * np.sin(Q[:, 1] / 23 + 1); cx = np.where(Q[:, 1] < 760, 330 + (cx - SPLIT), cx); CITY = Q[:, 0] > cx; wc = np.clip((Q[:, 0] - cx + 170) / 170, 0, 1).reshape(X.shape); wc = wc * wc * (3 - 2 * wc)
fl_ = np.where(Q[:, 0] > 330, np.clip((Q[:, 1] - 760) / 170, 0, 1), 1).reshape(X.shape); fl_ = 1 - (1 - fl_) * np.clip((X - 330) / 120, 0, 1); H = H * fl_ * (1 - wc) + 3.0 * wc; H = np.where(d.reshape(X.shape) <= 0, -.1, H); ny, nx = X.shape; F_ = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); Fq = np.c_[F_, F_ + 1, F_ + nx + 1, F_ + nx]
mesh("base", [(0, 0, -.2), (6000, 0, -.2), (6000, 2500, -.2), (0, 2500, -.2)], [(0, 1, 2, 3)], mat("ground", srgb("#6c5d4e"), 0, .95))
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
gx0, gh = T.LINE_X + 90, T.HW[at_s(90)] + 22; C_["cam"] = mat("camb", srgb("#d8dce2"), 0, .35); C_["lens"] = mat("lens", srgb("#05070a"), 0, .05); C_["vled"] = mat("vled", srgb("#E4FF00"), 0, .4, emit=srgb("#E4FF00"), estr=3)
for sg in (-1, 1): A.box((gx0, T.START_Y + sg * gh, 95), (16, 14, 190), "dark")
A.box((gx0, T.START_Y, 183), (22, 2 * gh + 14, 26), "dark"); [A.box((gx0 - 12, y, 183), (2, 20, 7), "gred") for y in T.ROW]
# ---- advertising boards: plain dark panels; the number is only there so that the owner finds the position in the picture
SIGN = {}
def board(ad, c, size, yaw, back=True):
    w, h = size; a = math.radians(yaw); n = np.array([math.cos(a), math.sin(a), 0]); r_ = np.array([-n[1], n[0], 0]); c = np.array(c, float); u = np.array([0, 0, 1.])
    if ad["id"] not in SIGN:
        W_ = 1200; H_ = max(80, int(W_ * h / w)); im = Image.new("RGB", (W_, H_), (20, 23, 28)); dr = ImageDraw.Draw(im); q = max(4, int(min(W_, H_) * .035)); dr.rectangle((q, q, W_ - q, H_ - q), outline=(209, 213, 219), width=max(2, q // 2)); fs = int(min(H_ * .62, W_ * .27)); dr.text((W_ / 2, H_ / 2), ad["id"][:2] + " " + ad["id"][2:], font=ST.font(fs), fill=(228, 255, 0), anchor="mm"); SIGN[ad["id"]] = ST.tex(globals(), "ad_" + ad["id"], im, im, .55)
    p = [c + n * 3.2 + s_ * r_ * w / 2 + v_ * u * h / 2 for s_, v_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; o = mesh("sign_" + ad["id"], p, [(0, 1, 2, 3)], SIGN[ad["id"]]); o.data.uv_layers.new(name="uv").data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
    if back: A.box(c, (5, w + 6, h + 6), "dark", a)
ADP = {}
for ad in T.ADS:
    if "gate" in ad:
        i = at_s(ad["gate"]); n = TN[i]; yw = math.degrees(math.atan2(n[1], n[0]))
        if ad.get("start"): c = np.array([gx0, T.START_Y, 214.]); [A.box((gx0, T.START_Y + s_ * 180, 198), (6, 6, 8), "dark") for s_ in (-1, 1)]
        else:                                                                          # a slim timing gate over a raised road, blue light line on its inside
            e_ = W2 + 26; top = 104; c = side(i, 0, top + 14.); ang = math.radians(yw)
            for s_ in (-1, 1): A.box(side(i, s_ * e_, top / 2 - 8), (14, 8, top + 16), "dark", ang); A.box(side(i, s_ * (e_ - 5), top / 2 + 6), (4, 1.6, top - 24), "bled", ang)
            A.box(side(i, 0, top - 10), (14, 2 * e_ + 8, 7), "dark", ang); A.box(side(i, 0, top - 14.5), (4, 2 * e_ - 14, 1.6), "bled", ang)
        for q in (0, 180): board(ad, c, ad["size"], yw + q, back=q == 0)
    elif "tunnel" in ad: t_ = T.TUNNELS[1]; i = at_s(t_["s1"]); c = side(i, 0, t_["height"] + 40.) + np.r_[TN[i], 0] * 6; board(ad, c, ad["size"], math.degrees(math.atan2(TN[i][1], TN[i][0])))
    else:
        c = np.array(ad["c"], float)
        if ad.get("mast") and len(ad["yaw"]) == 4:
            for y_ in ad["yaw"]: v_ = np.array([math.cos(math.radians(y_)), math.sin(math.radians(y_)), 0]); board(ad, c + v_ * ad["size"][0] / 2, ad["size"], y_, False)
            A.box(c, (ad["size"][0], ad["size"][0], ad["size"][1] + 8), "dark"); A.tube((*c[:2], 0), (*c[:2], c[2] - ad["size"][1] / 2), 16, 12, "dark", 16); A.box((*c[:2], c[2] + ad["size"][1] / 2 + 8), (ad["size"][0] + 6, ad["size"][0] + 6, 3), "bled")
        else:
            for y_ in ad["yaw"]: board(ad, c, ad["size"], y_, back=ad["c"][1] > 0)
            if ad.get("mast") or ad.get("back") or ad["name"].startswith("Mountain, front"): [A.tube((c[0] + s_ * ad["size"][0] * (.18 if ad['name'].startswith('Mountain') else .36), c[1] + (36 if ad['name'].startswith('Mountain') else 6), -90 if ad.get("back") else 0 if ad.get("mast") else 150), (c[0] + s_ * ad["size"][0] * (.18 if ad['name'].startswith('Mountain') else .36), c[1] + (36 if ad['name'].startswith('Mountain') else 6), c[2]), 5, 5, "dark", 10) for s_ in (-1, 1)]
    ADP[ad["id"]] = [float(x) for x in c]
# ---- cameras: a light body with a blue ring, on a mast
rayb = mat("cam_ray", srgb("#0088FF"), 0, .5, emit=(0, .25, 1), estr=2.5)
for cid, x, y, z, t_, fov, _ in T.CAMS:
    p_ = np.array([x, y, z], float); d_ = np.array(t_, float) - p_; d_ /= np.linalg.norm(d_); tube("cam_b", p_ - d_ * 58, p_ - d_ * 6, 19, 19, C_["cam"]); tube("cam_r", p_ - d_ * 12, p_ - d_ * 7, 20.5, 20.5, C_["bled"]); tube("cam_l", p_ - d_ * 6, p_ - d_ * 1, 15, 13, C_["lens"])
    if z < 1000 and cid != "C10": tube("cam_m", (*(p_ - d_ * 32)[:2], 0), p_ - d_ * 32 - [0, 0, 17], 5, 5, C_["dark"])
    if cid != "C1":
        r_ = np.cross(d_, [0, 0, 1.]); r_ /= np.linalg.norm(r_); u_ = np.cross(r_, d_); hw = math.tan(math.radians(fov / 2)); L_ = 240; c4 = [p_ + L_ * (d_ + a * hw * r_ + b * hw * .5625 * u_) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q in range(4): tube("ray", p_, c4[q], 1.3, 1.3, rayb, 6); tube("ray", c4[q], c4[(q + 1) % 4], 1.3, 1.3, rayb, 6)
# ---- the mountain: a rock massif inside the ring road, its foot under the ring; the road looks cut into it. Light foam, hollow, in two halves
rg = np.random.default_rng(11); st = 5.; mx = np.arange(MCX - 880, MCX + 881, st); my = np.arange(max(6, MCY - 880), min(2494, MCY + 880) + 1, st); MX, MY = np.meshgrid(mx, my); mq = np.c_[MX.ravel(), MY.ravel()]; rr = np.hypot(MX - MCX, MY - MCY); th = np.arctan2(MY - MCY, MX - MCX)
nb, nm, nf = MT.fbm(MX.shape, 90, rg), MT.fbm(MX.shape, 28, rg), MT.fbm(MX.shape, 7, rg, 3)
RI = 449.                                                                              # nothing of the mountain above road level further out than this
rid = lambda c, s_: 1 - np.abs(2 * MT.fbm(MX.shape, c, np.random.default_rng(s_), 5, .5) - 1)      # sharp crests instead of round lumps
sx, sy = 0, 0; rs = np.hypot(MX - MCX, MY - MCY); u = np.clip(rs / (RI + 40), 0, 1.2); arm = .5 + .5 * np.cos(5 * th + 1.1 + 1.6 * u); arm2 = .5 + .5 * np.cos(11 * th + 2 + 2.2 * u)      # five ridges run down from the peak, small ones between them
PEAK = 660.; core = PEAK * np.clip(1 - u, 0, 1) ** (.62 + .55 * (1 - arm)) * (.90 + .10 * arm2) + (150 * (rid(70, 3) - .62) + 60 * (rid(26, 4) - .62)) * np.clip(u * 3, 0, 1) * np.clip((1.15 - u) * 2, 0, 1); wall_ = np.clip((RI - rr - 13 * nm) / 22, 0, 1); hill = np.maximum(core, 175 + 90 * (rid(60, 5) - .4)) * wall_ ** .5
foot = np.clip((800 + 60 * (nb - .5) - rr) / 330, 0, 1); hill = np.where(rr >= RI - 13 * nm, 130 * foot ** .8 * (.72 + .5 * nm), np.maximum(hill, 100 * foot))
lim = np.full(len(mq), 1e9); al = []
for ch in np.array_split(np.arange(len(mq)), 160):
    D_ = np.linalg.norm(mq[ch][:, None] - T.C[None, ::5], axis=2) - T.HW[::5]; z_ = T.Z[::5]; out_ = rr.ravel()[ch] > RI - 1; own_ = (np.abs(np.hypot(*(T.C[::5] - T.MC).T) - T.MR) < 45) & (z_ > 60); over = (D_ < 34) & (z_ > 45)
    deck_ = np.where(over, z_ - np.where(own_, 15, 95), 1e9).min(1); low_ = z_ <= 45; gd = np.where(low_, D_ - 24, 1e9).min(1); lim[ch] = np.where(out_, np.minimum(deck_, np.maximum(gd, 0) * 1.1), 1e9)
low_t = T.C[INS[0]]; cor = (np.abs(mq[:, 1] - MCY) < W2 + 22).reshape(MX.shape); tx0, tx1 = low_t[:, 0].min(), low_t[:, 0].max(); inx = (MX > tx0) & (MX < tx1); hz_ = np.minimum(hill, lim.reshape(MX.shape)); hz_ = np.where(cor & inx, np.maximum(hz_, T.TUNNELS[0]["height"] + 16), hz_); hz_ = np.where(cor & ~inx & (rr < 900), 0, hz_)
beds = np.r_[0, np.cumsum(rg.uniform(9, 26, 60))]; hb = hz_ + 20 * (nb - .5); q_ = np.clip(np.searchsorted(beds, hb) - 1, 0, 58); lo, hi = beds[q_], beds[q_ + 1]; tt = np.clip((hb - lo) / (hi - lo), 0, 1); step_ = lo + np.where(tt < .7, tt / .7 * .25, .25 + (tt - .7) / .3 * .75) * (hi - lo) - 20 * (nb - .5); hz2 = np.where(hz_ > 14, np.minimum(step_ + 7 * (nf - .5), hz_ + 6), hz_); hz2 = np.where(rr > RI - 1, np.minimum(hz2, np.maximum(lim.reshape(MX.shape), 0)), hz2); hz2 = np.where(cor & inx, np.maximum(hz2, T.TUNNELS[0]["height"] + 16), hz2)
for ad in T.ADS:                                                                       # a flat ledge behind the two boards on the mountain
    if ad["name"].startswith("Mountain"):
        c, (w_, h_) = ad["c"], ad["size"]; yw = math.radians(ad["yaw"][0]); n_ = np.array([math.cos(yw), math.sin(yw)]); v_ = np.c_[MX.ravel() - c[0], MY.ravel() - c[1]]; o_ = (v_ @ n_).reshape(MX.shape); s_ = np.abs(v_ @ np.array([-n_[1], n_[0]])).reshape(MX.shape)
        dep = np.clip((-11 - o_) / 60, 0, 1); room_ = c[2] - h_ / 2 - 10; hz2 = np.where((o_ > -30) & (o_ < 80) & (s_ < w_ / 2 + 14) & (rr < RI), np.minimum(hz2, room_ + 8 * (nm - .5)), hz2)
pal = np.array([srgb(h) for h in ("#6c5d4e", "#7f6d5a", "#594b40", "#8d7a66", "#634f42", "#75655a", "#9a8873")]); slope = np.hypot(*np.gradient(hz2, st)); flat = np.clip(1 - slope / .6, 0, 1)[..., None]; co = pal[(q_ * 4 + q_ // 3) % 7] * (.68 + .6 * nf[..., None]); co = co * (1 - .55 * flat) + np.array(srgb("#8a7964")) * .55 * flat * (.8 + .4 * nm[..., None])
tone = np.clip((hz2 - 330) / 260, 0, 1)[..., None]; co = co * (1 - .45 * tone) + np.array(srgb("#b9ada0")) * .45 * tone * (.7 + .6 * nf[..., None]); city_ = np.clip((MX - MCX - 200 + 160 * (nb - .5)) / 400, 0, 1)[..., None] * (1 - .6 * tone); co = co * (1 - .5 * city_) + np.array(srgb("#4d4a49")) * .5 * city_
curv = np.clip(1 + (hz2 - (np.roll(hz2, 3, 0) + np.roll(hz2, -3, 0) + np.roll(hz2, 3, 1) + np.roll(hz2, -3, 1)) / 4) / 24, .55, 1.25)[..., None]; co = co * curv
nyy, nxx = MX.shape; k0 = (np.arange(nyy - 1)[:, None] * nxx + np.arange(nxx - 1)[None]).ravel(); FQ = np.c_[k0, k0 + 1, k0 + nxx + 1, k0 + nxx]; hv = hz2.ravel()[FQ]; ci, ix = cor.ravel()[FQ], inx.ravel()[FQ]; keep = (hv.max(1) > 1.2) & ~(ci.any(1) & ix.any(1) & ~ix.all(1)); mrock = mat("mount_rock", (1, 1, 1), 0, .95); vc = mrock.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; ST.grain(mrock.node_tree, vc.outputs[0], 110, .80, 1.18, .6)
used_v, inv = np.unique(FQ[keep], return_inverse=True); mesh("terrain_mountain", np.c_[mq, hz2.ravel() + .3][used_v], inv.reshape(-1, 4), mrock, True, np.clip(co, 0, 1).reshape(-1, 3)[used_v]); mz = lambda x, y: float(hz2[int(np.clip(round((y - my[0]) / st), 0, nyy - 1)), int(np.clip(round((x - mx[0]) / st), 0, nxx - 1))])
print("@mountain top %.0f mm" % hz2.max(), flush=True)
# race control on the summit: a glass ring with a light line that takes the colour of the flag, and the camera on top
px, py = T.CAMS[9][1], T.CAMS[9][2]; tz = max(mz(px + a_, py + b_) for a_ in (-30, 0, 30) for b_ in (-30, 0, 30)); ztop = T.CAMS[9][3] - 48
A.tube((px, py, tz - 130), (px, py, ztop - 24), 26, 22, "conc_w", 40); A.tube((px, py, ztop - 30), (px, py, ztop - 26), 44, 47, "dark", 48); A.tube((px, py, ztop - 26), (px, py, ztop - 8), 40, 43, "ice_m", 48); A.tube((px, py, ztop - 8), (px, py, ztop - 3), 48, 45, "dark", 48); A.tube((px, py, ztop - 6.4), (px, py, ztop - 5), 49, 49, "bled", 48); A.tube((px, py, ztop - 3), (px, py, ztop + 30), 5, 5, "dark", 16)
# the light line round the mountain, 70 mm over the top turn of the ring road: the drivers see the flag colour from everywhere
for zc in (345.,):
    pr = []
    for a_ in np.linspace(0, 2 * math.pi, 241)[:-1]:
        v_ = np.array([math.cos(a_), math.sin(a_)]); rs_ = np.arange(RI - 6, 60, -4.); hh = np.array([mz(MCX + q * v_[0], MCY + q * v_[1]) for q in rs_]); hit_ = np.where(hh >= zc)[0]; pr.append(rs_[hit_[0]] if len(hit_) else 60.)
    pr = np.array(pr); pr = np.convolve(np.r_[pr[-4:], pr, pr[:4]], np.ones(9) / 9, "valid") + 7; pr = np.minimum(pr, RI - 5); P_ = [np.array([MCX + q * math.cos(a_), MCY + q * math.sin(a_), zc]) for q, a_ in zip(pr, np.linspace(0, 2 * math.pi, 241)[:-1])]
    for p_, q in zip(P_, P_[1:] + P_[:1]):
        if min(abs((p_[0] - ad["c"][0]) * math.cos(math.radians(ad["yaw"][0])) + (p_[1] - ad["c"][1]) * math.sin(math.radians(ad["yaw"][0]))) + 999 * (abs((p_[0] - ad["c"][0]) * math.sin(math.radians(ad["yaw"][0])) - (p_[1] - ad["c"][1]) * math.cos(math.radians(ad["yaw"][0]))) > ad["size"][0] / 2 + 8) for ad in T.ADS if ad["name"].startswith("Mountain")) > 60: A.tube(p_, q, 2.2, 2.2, "bled", 6)
# ---- rock tunnel: straight through the mountain, lit inside so that the picture never goes dark
def tube_in(q_, name, m, step=2):
    ti = np.arange(at_s(q_["s0"]), at_s(q_["s1"]) + 1)[::step]; wl, ht = q_["wall"], q_["height"]; arc = np.linspace(0, math.pi, 13); inn = [(W2 + wl, 0), (W2 + wl, 24), (W2 + wl, ht - 38)] + [((W2 + wl) * math.cos(a), ht - 28 + 28 * math.sin(a) ** .8) for a in arc] + [(-W2 - wl, ht - 38), (-W2 - wl, 24), (-W2 - wl, 0)]
    pts = [np.c_[T.C[ti] + e * NR[ti], T.Z[ti] + z] for e, z in inn]; n_ = len(ti); mesh(name, np.concatenate(pts), [(a * n_ + q, a * n_ + q + 1, (a + 1) * n_ + q + 1, (a + 1) * n_ + q) for a in range(len(inn) - 1) for q in range(n_ - 1)], m); return ti, inn, pts
rt = T.TUNNELS[0]; ti, inn, inp = tube_in(rt, "dr_tunnel_in", mat("tunnel_in", srgb("#8f8576"), 0, .9)); nt_ = len(ti)
for q, dn in ((0, -1), (nt_ - 1, 1)):                                                    # a ring of cut stones round both mouths, deep enough to close the gap to the rock
    tq = np.r_[TN[ti[q]], 0] * dn; c_i = np.r_[T.C[ti[q]], 40.]
    for a in range(len(inn) - 1):
        p0, p1 = inp[a][q], inp[a + 1][q]; o0, o1 = (p + (p - c_i) / np.linalg.norm(p - c_i) * 17 for p in (p0, p1)); g_ = [p0 + (p1 - p0) * .03, p0 + (p1 - p0) * .97, o0 + (o1 - o0) * .97, o0 + (o1 - o0) * .03]; dp = 11 + 2.5 * (a % 2); A.add(np.array([p - tq * 14 for p in g_] + [p + tq * dp for p in g_]), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "st%d" % (a % 3))
for q, xin in ((0, tx1 - 12), (nt_ - 1, tx0 + 12)):                                       # rock face over both mouths, from the arch up to the mountain
    ys = np.linspace(-W2 - 40, W2 + 40, 73); ro = W2 + rt["wall"] + 4; zb = np.where(np.abs(ys) < ro, rt["height"] - 28 + 30 * np.sqrt(np.clip(1 - (ys / ro) ** 2, 0, 1)) ** .8, 0.); xm = T.C[ti[q]][0]; dn = 1 if xin > MCX else -1; rows = 9; vv = []
    for k_ in range(rows):
        f_ = k_ / (rows - 1); zt = np.array([max(mz(xin - dn * 14, MCY + y_), b_ + 2) for y_, b_ in zip(ys, zb)]); z_ = zb + (zt - zb) * f_; vv += [(xm + dn * (4 * math.sin(3.1 * k_ + y_ / 17) * math.sin(math.pi * f_)) - dn * 12 * f_, MCY + y_, z) for y_, z in zip(ys, z_)]
    n_ = len(ys); vv = np.array(vv); sh = .75 + .35 * np.sin(vv[:, 2] / 9 + vv[:, 1] / 60) ** 2; mesh("dr_portal", vv, [(a * n_ + b, a * n_ + b + 1, (a + 1) * n_ + b + 1, (a + 1) * n_ + b) for a in range(rows - 1) for b in range(n_ - 1)], mrock, True, np.array(srgb("#7f6d5a"))[None] * sh[:, None])
ledt = mat("tunnel_led", (1, 1, 1), 0, .5, emit=(1, .90, .74), estr=8)
for e0 in (-70, 70): mesh("tunnel_led", np.concatenate([np.c_[T.C[ti] + (e0 + w) * NR[ti], np.full(nt_, rt["height"] - 5)] for w in (-4, 4)]), [(q, q + 1, nt_ + q + 1, nt_ + q) for q in range(nt_ - 1)], ledt)
# ---- light tunnel: clear shell, hoops of light that run from blue to volt towards the finish. Clear plastic and LED strip: open to the radio and to every camera
lt = T.TUNNELS[1]; clear = mat("clear_shell", (.85, .93, 1), 0, .04); clear.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .07; tl, inl, ipl = tube_in(lt, "clear_tunnel", clear); wl, ht = lt["wall"], lt["height"]; nh = 15
for h_ in range(nh):
    i = tl[int(round(h_ * (len(tl) - 1) / (nh - 1)))]; f_ = h_ / (nh - 1); c0, c1 = np.array(srgb("#0088FF")), np.array(srgb("#E4FF00")); cl = c0 * (1 - f_) + c1 * f_; C_["hp%d" % h_] = mat("hoop%d" % h_, tuple(cl), 0, .4, emit=tuple(cl), estr=4.5); pl = [side(i, e * 1.012, z) for e, z in inl]
    for p_, q in zip(pl, pl[1:]): A.tube(p_, q, 2.6, 2.6, "hp%d" % h_, 8); v1, v2 = [(x - side(i, 0, 40)) / np.linalg.norm(x - side(i, 0, 40)) * 6 for x in (p_, q)]; A.tube(p_ + v1, q + v2, 4.2, 4.2, "dark", 8)
for sg in (-1, 1):
    for a_, b_ in zip(tl[:-1:4], tl[4::4]): A.tube(side(a_, sg * (W2 + wl + 4), 3), side(b_, sg * (W2 + wl + 4), 3), 3, 3, "dark", 6)
ribbon("dr_refl", INS[0], [(-W2 - 15, 20), (-W2 - 15, 23)], C_["refl"])
# ---- plants, ruin, city
plant = MT.plants(globals()); wcr, hz = wc.ravel(), H.ravel(); postd = dist(pa); used = [np.array([1700., 1620.]), np.array([1860., 1620.])] + [np.array([MT.RUIN[0] + a, MT.RUIN[1] + b]) for a in (-60, 0, 60) for b in (-40, 40)]
def spots(n_, need_d, need_r, gap):
    got = 0
    for q in rng.permutation(np.where((wcr < .3) & (rm > 860) & (d > need_d) & (dr > need_r) & (postd > 35))[0]):
        if all(np.hypot(*(Q[q] - u_)) > gap for u_ in used): used.append(Q[q]); got += 1; yield Q[q]
        if got >= n_: return
for x, y in spots(12, 26, 75, 60): plant("palm", x, y, zat(x, y) - 3, rng.uniform(120, 180))
for x, y in spots(22, 22, 45, 70): plant("acacia", x, y, zat(x, y) - 2, rng.uniform(70, 110))
for x, y in spots(220, 10, 5, 20): plant("tuft", x, y, zat(x, y) - 1, rng.uniform(9, 20))
wd = np.where(T.HW > W2 + 2)[0]; T2 = types.SimpleNamespace(**{k: getattr(T, k) for k in ("TW", "PIT", "CAMS", "LAP", "s")}); ex = [T.C[wd] + (f * (T.HW[wd] - W2))[:, None] * NR[wd] for f in (-1, -.5, .5, 1)]      # the league scenery code knows one road width: show it the wide start as extra lanes
T2.C, T2.Z = np.concatenate([T.C] + ex), np.concatenate([T.Z] + [T.Z[wd]] * 4)
AM = Acc(); MT.desert({**globals(), "T": T2}, AM, zat, plant); AM.done("mt")
LOW, LW = T.C[T.Z < 95][::4], T.HW[T.Z < 95][::4]; RZs = T.C[ra][::4], T.Z[ra][::4]
def room(P, h, lane=22):
    P = np.atleast_2d(P); q = lambda A_: np.linalg.norm(P[:, None] - A_[None], axis=2)
    if P.min() < 10 or P[:, 0].max() > 5990 or P[:, 1].max() > 2490 or P[:, 0].min() < SPLIT + 40 or np.hypot(P[:, 0] - MCX, P[:, 1] - MCY).min() < 850 or np.hypot(P[:, 0] - 4980, P[:, 1] - 1020).min() < 85 or (q(LOW) - LW).min() < lane or q(pa).min() < 15: return 0
    dd = q(RZs[0]); ov = dd < W2 + 30; return max(0, min([h] + ([float(np.broadcast_to(RZs[1], dd.shape)[ov].min()) - 45] if ov.any() else [])))
def lamp_free(p, z):                      # a lamp on a deck must not grow into a lane that passes higher up, nor hang over its edge
    dd = np.linalg.norm(T.C[::4] - p, axis=1) - T.HW[::4]; return dd[(T.Z[::4] > z - 75) & (T.Z[::4] < z + 135)].min() > 11 and dd[(T.Z[::4] > z + 20) & (T.Z[::4] < z + 135)].min(initial=999) > 50
def arm_free(p): dd = np.linalg.norm(T.C[::4] - p, axis=1) - T.HW[::4]; return dd[(T.Z[::4] > 70) & (T.Z[::4] < 165)].min() > 50
MT.lamp_free, MT.arm_free = lamp_free, arm_free
cs = open(os.path.join(LG, "mature.py")).read(); cs = cs[cs.index("def city(e, room"):cs.index("\ndef palette(e")]
for a, b in (("if T.Z[i] > 11: lamp(", "if T.Z[i] > 11 and lamp_free(p, T.Z[i]): lamp("), ("if room(p, 200, 13)", "if T.Z[i] <= 11 and arm_free(p) and room(p, 200, 13)")): assert cs.count(a) == 1, a; cs = cs.replace(a, b)
exec(compile(cs, "mature.city", "exec"), MT.__dict__); AC = Acc(); MT.city(globals(), room, AC, C_, plant, zat); AC.done("city"); A.done("set")
z0 = -90
MT.board(globals(), "back", 4096, .33, .47, .5, [(-2200, 3000), (8200, 3000)], z0, 1450, 6); MT.board(globals(), "left", 1700, .8, 2., 2., [(-1500, -500), (-1500, 3000)], z0, 900, 7); MT.board(globals(), "right", 1700, .15, -.3, -.4, [(7500, 3000), (7500, -500)], z0, 900, 8)
bpy.context.view_layer.update()
# ---- check: nothing stands in the space a car needs
from scipy.spatial import cKDTree
TREE = cKDTree(T.C[::6]); t6 = (np.roll(T.C, -1, 0) - np.roll(T.C, 1, 0))[::6]; t6 = t6 / np.linalg.norm(t6, axis=1, keepdims=True); st6 = T.LAP / len(t6)
def in_car_space(q, rim=9):      # compared with the road straight across from the point, not with the road further up or down a ramp
    v = q[:, None, :2] - c6[None]; al = np.abs((v * t6[None]).sum(2)); ov = q[:, 2][:, None] - z6[None]; return ((ov > .5) & (ov < 60) & (np.linalg.norm(v, axis=2) - h6 < rim) & (al < st6)).any(1)
bad, ctl, c6, z6, h6 = {}, 0, T.C[::6], T.Z[::6], T.HW[::6]
for o in sc.objects:
    if o.type != "MESH" or not o.data.vertices or not o.name.startswith(("terrain", "dr_", "blob", "post", "beam", "frond", "sign", "cam_b", "cam_m")): continue
    q = np.empty(3 * len(o.data.vertices), "f"); o.data.vertices.foreach_get("co", q); mw = np.array(o.matrix_world, "f"); q = np.unique(np.round((q.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]) * 1000), axis=0)
    if o.name.startswith(("dr_", "post", "beam", "cam_m")):                                      # long thin parts have corners only at their ends: look along their edges too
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
exec(compile(cut("def area(loc", "area((3, 1.25"), "area", "exec"), globals()); area((3, 1.25, 2.7), (3, 1.2501, 0), 6, 2.5, 270); area((-1.5, -2.5, 2.6), (3, 1.2, .1), 1.2, 1.2, 260, (1, .86, .68)); area((3, .3, 2.4), (3, 2.9, .5), 6, .3, 40)
exec(compile(cut("w = bpy.data.worlds.new", "# ---- cars on track"), "world", "exec"), globals()); exec(compile(cut("cd = bpy.data.cameras.new", "hero = at("), "cam", "exec"), globals())
rowi = at_s(-34)
for y in T.ROW: place(rowi, y - T.START_Y)
for x, e in ((21900, 30), (23250, -35), (25200, 25), (27700, -20), (28600, 35), (17300, 10), (31500, -10), (37000, 25), (10900, -20), (36950, 15), (5600, 0)): place(at_s(x), e)
RES = os.environ.get("RES", "1920x1080").split("x"); r.resolution_x, r.resolution_y = map(int, RES)
def rel(x, a, e, z): i = at_s(x); return np.r_[T.C[i] + a * TN[i] + e * NR[i], T.Z[i] + z] / 1000
RT0, LT0 = (q["s0"] for q in T.TUNNELS)
VIEW = dict(hero=lambda: look((2.93, -3.15, 2.05), (2.97, 1.12, .16), f=29), map=lambda: look((3.0, -2.75, 3.75), (3.0, 1.10, .02), f=27), start=lambda: look((1.72, -.16, .30), (.98, .42, .04), f=28), helix=lambda: look((4.05, -.25, .98), (3.05, 1.12, .27), f=30), light=lambda: look((.62, .52, .30), (.20, 1.22, .05), f=26),
            rock=lambda: look(rel(RT0 - 330, 0, 95, 62), rel(RT0 + 60, 0, -10, 62), f=22), city=lambda: look((5.65, -.35, .95), (4.75, 1.15, .14), f=27), desert=lambda: look((-.25, .35, .95), (1.35, 1.55, .08), f=28), top=lambda: look((3, 1.2499, 6.2), (3, 1.25, 0), f=36), fpvlight=lambda: look(rel(LT0 - 60, 0, 0, 24.8), rel(LT0 + 380, 0, 0, 26), f=17), fpvring=lambda: look(rel(24700, 0, 25, 24.8), rel(25150, 0, 60, 34), f=17), fpvrock=lambda: look(rel(RT0 - 150, 0, 0, 24.8), rel(RT0 + 370, 0, 0, 32), f=17))
from bpy_extras.object_utils import world_to_camera_view as w2c
for s in SHOTS:
    for o in sc.objects:
        if o.name.startswith("ray"): o.hide_render = s != "map"
        elif o.name.startswith("cam_"): o.hide_render = s[0] == "C" or s.startswith("fpv")
    if s[0] == "C":
        q = next(c for c in T.CAMS if c[0] == s); look(np.array(q[1:4]) / 1000, np.array(q[4]) / 1000, fov=q[5])
        if s == "C1": cam.rotation_euler = (0, 0, 0)
    else: VIEW[s]()
    r.resolution_x, r.resolution_y = (960, 540) if s[0] == "C" else (int(RES[0]), int(int(RES[0]) * dict(hero=.45, map=.53)[s])) if s in ("hero", "map") else map(int, RES); bpy.context.view_layer.update()
    if s == "map": f_ = lambda p: list(w2c(sc, cam, V(np.array(p, float) / 1000)))[:2]; json.dump(dict(cams={c[0]: f_(c[1:4]) for c in T.CAMS}, ads={k_: f_(p) for k_, p in ADP.items()}), open(os.path.join(OUT, "labels.json"), "w"))
    r.filepath = os.path.join(OUT, s + ".png"); bpy.ops.render.render(write_still=True); print("@done", s, flush=True)
