"""The locked look (default; LOOK=classic brings the older set back): realistic, grown-up scenery for VEXAR Circuit. Same track, decks and half road / half rally.

Chosen for the driver's eye, 25 mm above the road: things that pass close by at an even rhythm (barrier posts, lamps, markers) give speed,
chevrons announce the corners, and one landmark per sector says where you are (hotel, petrol station, ruin, canyon).
Left out on purpose: people, parked cars, pool, podium figures, bright shop signs. No brands, no traffic lights, no flags.

terrain(e)   desert canyon: eroded rock strata on a 4 mm grid        plants(e)  palms, acacias, tufts with real leaves
desert(e)    ruin, power line, road markers                          city(e)    buildings with floors and glass, petrol station, lamps, trees
barriers(e)  steel barrier and chevrons in both halves               backdrop(e) printed dusk with mountain layers and a far skyline"""
import math, os
import numpy as np
from PIL import Image, ImageDraw

BOARDS = ("T_arch", "S4_arch", "S5_pitwall", "S6_tower", "S1_skirt", "S2_skirt", "S3_skirt")      # five large places instead of nineteen
STY = {"TITLE": ("#E4FF00", "#0C0E11"), **{k: ("#0f1114", "#D1D5DB") for k in ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "LOCAL")}}
RUIN = (1190., 1420., 104.)                                                # x, y, height of its hill


def fbm(shape, cells, rng, octs=4, gain=.5):
    """Soft noise 0..1 on a grid; cells = size of the largest blob in samples."""
    out, amp, tot = np.zeros(shape), 1., 0.
    for _ in range(octs):
        g = rng.random((int(shape[0] / cells) + 3, int(shape[1] / cells) + 3)); u, v = np.arange(shape[0]) / cells, np.arange(shape[1]) / cells; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = (a * a * (3 - 2 * a))[:, None], (b * b * (3 - 2 * b))[None]
        out += amp * ((g[i][:, j] * (1 - b) + g[i][:, j + 1] * b) * (1 - a) + (g[i + 1][:, j] * (1 - b) + g[i + 1][:, j + 1] * b) * a); tot += amp; amp *= gain; cells = max(cells / 2.1, 1.01)
    return out / tot


def canyon(e, d, cap, dr, n2):
    """Height field on scene.py's coarse grid: a dry river bed winds between rock walls; one hill carries the ruin."""
    Q = e["Q"]; wd = np.abs(Q[:, 1] - 1240 - 190 * np.sin(Q[:, 0] / 235 + .4)); H = 170 * (1 - np.exp(-(np.clip(d, 0, None) / 80) ** 1.5)) * (.10 + .90 * np.clip((wd - 45) / 170, 0, 1) ** .8) * (1 + .22 * n2)
    r = np.hypot(Q[:, 0] - RUIN[0], (Q[:, 1] - RUIN[1]) * 1.25); w = np.clip((215 - r) / 75, 0, 1); w = w * w * (3 - 2 * w); H = H * (1 - w) + RUIN[2] * w
    return np.clip(np.minimum(H, np.maximum(cap, 0) + dr * 1.2), 0, None)


def terrain(e, H, d, gx, gy):
    """Eroded strata: hard beds stand as steps, soft beds slope, sand lies on the flats. Colour follows the bed, as in the real canyon."""
    srgb = e["srgb"]; rng = np.random.default_rng(4); f = 3; m = gx <= 3300; gx = gx[m]; H, d = H[:, m], d.reshape(-1, len(m))[:, m]
    x, y = np.linspace(gx[0], gx[-1], (len(gx) - 1) * f + 1), np.linspace(gy[0], gy[-1], (len(gy) - 1) * f + 1); up = lambda A: np.array([np.interp(x, gx, r) for r in np.array([np.interp(y, gy, c) for c in A.T]).T]); Z0, D = up(np.maximum(H, 0)), up(d)
    big, mid, fine = fbm(Z0.shape, 60, rng), fbm(Z0.shape, 18, rng), fbm(Z0.shape, 5, rng, 3); Z = Z0 * (1 + .20 * (mid - .5)) + (fine - .5) * 7 * np.clip(Z0 / 30, 0, 1); hb = Z + 16 * (big - .5)
    beds = np.r_[0, np.cumsum(rng.uniform(7, 21, 24))]; q = np.clip(np.searchsorted(beds, hb) - 1, 0, 22); lo, hi = beds[q], beds[q + 1]; t = np.clip((hb - lo) / (hi - lo), 0, 1); hard = rng.uniform(.45, .92, 24)[q]
    t2 = np.where(t < hard, t / hard * .22, .22 + (t - hard) / (1 - hard) * .78); on = np.clip(Z0 / 14, 0, 1); Z = Z + on * (lo + t2 * (hi - lo) - hb); Z = np.minimum(Z, Z0 + 5); Z = np.where(D < 7, np.minimum(Z, np.maximum(D, 0) * .5), Z); Z = np.where(D <= 0, -.1, np.maximum(Z, 0)); Z[:, x > e["RY"].SPLIT_X - 170] *= .999
    X, Y = np.meshgrid(x, y); r = np.hypot((X - RUIN[0]) / 1.35, Y - RUIN[1]); w = np.clip((132 - r) / 28, 0, 1); lvl = float(np.percentile(Z[r < 80], 55)); Z = Z * (1 - w) + (lvl + 2 * mid) * w; print("@ruin hill %.0f mm" % lvl, flush=True)      # level ground for the ruin
    s = np.hypot(*np.gradient(Z, 12.5 / f)); flat = np.clip(1 - s / .55, 0, 1)[..., None]; pal = np.array([srgb(h) for h in ("#6c5d4e", "#7a6b59", "#5a4c40", "#857663", "#634f42", "#4a4038", "#8d7e6a", "#6e5e50")]); rock = pal[(q * 5 + q // 3) % 8] * (.72 + .5 * fine[..., None]); sand = np.array(srgb("#78695592"[:7])) * (.82 + .36 * mid[..., None])
    curv = np.clip(1 + (Z - (np.roll(Z, 3, 0) + np.roll(Z, -3, 0) + np.roll(Z, 3, 1) + np.roll(Z, -3, 1)) / 4) / 9, .55, 1.25)[..., None]; col = (rock * (1 - .8 * flat) + sand * .8 * flat) * curv
    ny, nx = X.shape; cx = e["RY"].SPLIT_X + 26 * np.sin(Y / 61) + 14 * np.sin(Y / 23 + 1); k = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); k = k[(X <= cx + 6).ravel()[k]]
    sm = e["mat"]("rock", (1, 1, 1), 0, .95); vc = sm.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; e["ST"].grain(sm.node_tree, vc.outputs[0], 120, .82, 1.18, .55); V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]; e["mesh"]("terrain", V, np.c_[k, k + 1, k + nx + 1, k + nx], sm, True, col.reshape(-1, 3))
    return lambda a, b: float(Z[int(np.clip(round(b / 12.5 * f), 0, ny - 1)), int(np.clip(round(a / 12.5 * f), 0, nx - 1))])


# ------------------------------------------------------------------------------------------------ plants
class Mesh:                                                               # collects quads / tubes of several materials into shared mesh data
    def __init__(s): s.V, s.F, s.M, s.n = [], [], [], 0
    def add(s, v, f, m): s.V.append(np.asarray(v, float)); s.F += [tuple(i + s.n for i in q) for q in f]; s.M += [m] * len(f); s.n += len(v)
    def limb(s, a, b, ra, rb, m, k=6):
        a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); A = np.arange(k) / k * 2 * math.pi; r = np.cos(A)[:, None] * u + np.sin(A)[:, None] * w
        s.add(np.r_[a + ra * r, b + rb * r], [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)], m)
    def leaves(s, c, r, n, size, m, rng, flat=1.):
        """n small leaf blades in an ellipsoid shell around c."""
        p = rng.normal(size=(n, 3)); p /= np.linalg.norm(p, axis=1, keepdims=True); p *= rng.random((n, 1)) ** .4; p = np.array(c) + p * [r, r, r * flat]; a, b = rng.normal(size=(n, 3)), rng.normal(size=(n, 3)); a /= np.linalg.norm(a, axis=1, keepdims=True); b -= (a * b).sum(1, keepdims=True) * a; b /= np.linalg.norm(b, axis=1, keepdims=True); L = size * rng.uniform(.6, 1.3, (n, 1))
        for h in (0, 1): g = rng.random(n) < .5 if h == 0 else ~g; q = int(g.sum()); s.add(np.concatenate([p[g] - a[g] * L[g], p[g] + b[g] * L[g] * .42, p[g] + a[g] * L[g], p[g] - b[g] * L[g] * .42]), [(i, i + q, i + 2 * q, i + 3 * q) for i in range(q)], m + h)
    def data(s, e, name, mats):
        me = e["bpy"].data.meshes.new(name); me.from_pydata((np.concatenate(s.V) / 1000).tolist(), [], s.F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("material_index", s.M); me.update(); return me


def plants(e):
    """Three shapes of each plant, true 1:43 (palm 8 m = 186 mm, acacia 4-5 m, street tree 5 m); returns place(kind, x, y, z, height)."""
    mat, srgb, bpy = e["mat"], e["srgb"], e["bpy"]; rng = np.random.default_rng(17); bark = mat("mt_bark", srgb("#4b3f33"), 0, .9); lf = lambda n, a, b: [bark, mat(n + "a", srgb(a), 0, .7), mat(n + "b", srgb(b), 0, .7)]; lib = {k: [] for k in ("palm", "acacia", "tree", "tuft")}
    for v in range(3):
        m = Mesh(); p = np.zeros(3)                                         # palm, 100 high
        for q in range(9): n_ = p + [rng.uniform(-.5, .9), rng.uniform(-.5, .5), 100 / 9]; m.limb(p, n_, 2.7 - .1 * q, 2.35 - .1 * q, 0, 8); p = n_
        for q in range(34):
            A = q * 2.4 + rng.uniform(-.2, .2); lift = rng.uniform(-.25, 1.05); L = rng.uniform(30, 40); u = np.linspace(0, 1, 13); dn = np.array([math.cos(A), math.sin(A), 0]); sd = np.array([-dn[1], dn[0], 0]); ax = p + dn * (u * L * math.cos(lift * .8))[:, None] + np.array([0, 0, 1]) * (L * (math.sin(lift) * u - .62 * u ** 2))[:, None]
            for i in range(12): m.limb(ax[i], ax[i + 1], .42 * (1.1 - u[i]), .42 * (1.1 - u[i + 1]), 1 + q % 2, 3)
            for i in np.linspace(1.2, 12, 30):
                j = min(int(i), 11); c = ax[j] + (ax[j + 1] - ax[j]) * (i - j); ln = 8.5 * math.sin(math.pi * min(1, i / 12 * .86 + .14)) + 1.2; fw = (ax[j + 1] - ax[j]) / np.linalg.norm(ax[j + 1] - ax[j])
                for sg in (-1, 1): t = c + (sd * sg * .8 + fw * .62) * ln + [0, 0, -ln * rng.uniform(.18, .42)]; m.add([c - fw * .42, c + fw * .42, t], [(0, 1, 2)], 1 + q % 2)
        lib["palm"].append(m.data(e, "palm", lf("mt_palm", "#4a5236", "#39422c")))
        m = Mesh(); top = []                                                # acacia: several stems from the ground, flat open crown
        for q in range(4):
            A = q * 1.6 + rng.uniform(-.4, .4); k1 = np.array([math.cos(A) * 9, math.sin(A) * 9, 38 + rng.uniform(-6, 6)]); m.limb((0, 0, -3), k1, 2.6, 1.7, 0)
            for s_ in range(3): B = A + (s_ - 1) * .8; k2 = k1 + [math.cos(B) * rng.uniform(18, 34), math.sin(B) * rng.uniform(18, 34), rng.uniform(34, 46)]; m.limb(k1, k2, 1.5, .5, 0, 5); top.append(k2)
        for c in top + [np.array([0, 0, 90.])]: m.leaves(c, rng.uniform(15, 22), 420, 1.9, 1, rng, .30)
        lib["acacia"].append(m.data(e, "acacia", lf("mt_acacia", "#59593c", "#47492f")))
        m = Mesh(); m.limb((0, 0, 0), (0, 0, 42), 2.0, 1.5, 0, 8)            # street tree: clean stem, airy round crown
        for q in range(11): A = q * 2.4; c = np.array([math.cos(A) * rng.uniform(4, 19), math.sin(A) * rng.uniform(4, 19), rng.uniform(52, 88)]); m.limb((0, 0, 40), c, 1.1, .3, 0, 4); m.leaves(c, rng.uniform(10, 15), 330, 2.0, 1, rng, .85)
        lib["tree"].append(m.data(e, "tree", lf("mt_tree", "#3c4a34", "#2e3a2a")))
        m = Mesh()                                                          # dry tuft
        for q in range(70): A, b = rng.uniform(0, 6.3), rng.uniform(.2, 1.1); t = np.array([math.cos(A) * math.sin(b), math.sin(A) * math.sin(b), math.cos(b)]) * rng.uniform(55, 100); c = np.array([rng.normal() * 9, rng.normal() * 9, 0]); m.add([c + [2, 0, 0], c - [2, 0, 0], c + t], [(0, 1, 2)], 1 + q % 2)
        lib["tuft"].append(m.data(e, "tuft", lf("mt_tuft", "#8a7a55", "#6b6143")))
    def place(kind, x, y, z, h):
        o = bpy.data.objects.new("frond_" + kind, lib[kind][int(rng.integers(3))]); bpy.context.scene.collection.objects.link(o); o.location = (x / 1000, y / 1000, z / 1000); o.scale = (h / 100,) * 3; o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
    return place


# ------------------------------------------------------------------------------------------------ both halves
def barriers(e, A):
    """W-profile steel barrier on the inside of the ground floor, chevrons outside every bend, marker posts on the rally road."""
    T, NR, TN, ST_ = e["T"], e["NR"], e["TN"], e["STAGE"]; W2 = T.TW / 2; N = len(T.C); K = np.convolve(np.r_[e["KS"][-60:], e["KS"], e["KS"][:60]], np.ones(121) / 121, "valid"); G = T.C[::4], T.Z[::4]; pit = T.PIT["path"][::4]; posts = np.array([u[q] for u in e["U"] for q in "ab"]); cams = np.array([c[1:3] for c in T.CAMS if c[3] < 1000]); steel = e["mat"]("armco", e["srgb"]("#8b9096"), .7, .42)
    def free(p, z, r, tall=60):                                                # r = radius needed; every lane between z and z + tall counts
        q = np.hypot(*(G[0] - p).T); lv = (G[1] > z - 75) & (G[1] < z + tall + 14); return q[lv].min() > W2 + r and np.hypot(*(pit - p).T).min() > 62 + r and np.hypot(*(posts - p).T).min() > 9 + r and np.hypot(*(cams - p).T).min() > 80 and 5 < p[0] < 5995 and 5 < p[1] < 2495
    ok = np.zeros(N, bool)
    for i in range(0, N, 4): ok[i:i + 4] = T.Z[i] < 1 and not (T.C[i][1] < 520 and 2150 < T.C[i][0] < 4200) and free(T.C[i] + (W2 + 14) * NR[i], 0, 12)
    prof = [(12, 9), (14.2, 10.6), (14.2, 12), (12.4, 13.2), (14.2, 14.4), (14.2, 16), (12, 17.6)]
    for (a, za), (b, zb) in zip(prof, prof[1:]): e["ribbon"]("dr_armco", ok, [(W2 + a, za), (W2 + b, zb)], steel, 2)
    for i in np.where(ok)[0][::9]: A.box((*(T.C[i] + (W2 + 16.5) * NR[i]), 8), (2, 3.4, 18), "steel", math.atan2(TN[i][1], TN[i][0]))
    bpy = e["bpy"]; p = os.path.join(e["OUT"], "art"); os.makedirs(p, exist_ok=True); im = Image.new("RGB", (256, 256), (16, 17, 19)); d = ImageDraw.Draw(im); d.polygon([(70, 20), (150, 20), (215, 128), (150, 236), (70, 236), (135, 128)], fill=(222, 224, 226)); m = e["ST"].tex(e, "chevron", im, None, 1, .5); nc = 0
    for i in range(0, N, 44):
        if abs(K[i]) < 1 / 1050: continue
        sg = -np.sign(K[i]); z = T.Z[i]; c = T.C[i] + sg * (W2 + 26) * NR[i]                 # outside of the bend, arrow into the bend
        if not free(c, z, 11, 70): continue
        n = -TN[i] * .92 - sg * NR[i] * .39; r = np.array([-n[1], n[0], 0]) * 13; u = np.array([0, 0, 13.]); C3 = np.r_[c, z + 54]; f = 1 if K[i] < 0 else 0; q = [(1 - f, 0), (f, 0), (f, 1), (1 - f, 1)]      # a right-hander points to the reader's right
        o = e["mesh"]("dr_chevron", [C3 - r - u, C3 + r - u, C3 + r + u, C3 - r + u], [(0, 1, 2, 3)], m); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)] if f else [(1, 0), (0, 0), (0, 1), (1, 1)], "f").ravel()); a = math.atan2(n[1], n[0])
        b_ = C3 - np.r_[n, 0] * 1.1; A.box(b_, (1.6, 27, 27), "steel", a); A.tube((*b_[:2], z - (8 if z > 11 else 0)), (*b_[:2], z + 42), 1.3, 1.3, "steel", 6); nc += 1
    nm = 0
    for i in np.where(ST_)[0][::26]:
        for sg in (-1, 1):
            p = T.C[i] + sg * (W2 + 17) * NR[i]
            if abs(K[i]) > 1 / 1050 and sg == -np.sign(K[i]) or not free(p, T.Z[i], 14, 40) or (sg > 0 and T.Z[i] < 1): continue
            z = T.Z[i] - (6 if T.Z[i] > 11 else 0); A.tube((*p, z), (*p, T.Z[i] + 24), 1.5, 1.4, "steel", 6); A.tube((*p, T.Z[i] + 18), (*p, T.Z[i] + 21.5), 1.75, 1.75, "refl", 6); nm += 1
    print("@barrier m %.1f, chevrons %d, markers %d" % (ok.sum() * T.LAP / N / 1000, nc, nm), flush=True)


def desert(e, A, zat, place):
    """A ruined stone hall on its hill, a wooden power line, rocks and dry tufts."""
    T, mat, srgb, mesh = e["T"], e["mat"], e["srgb"], e["mesh"]; rng = np.random.default_rng(31); W2 = T.TW / 2; X, Y, _ = RUIN; low = T.C[T.Z <= 90][::5]; upd = T.C[T.Z > 1][::5]; stone = [mat("ruin%d" % q, srgb(h), 0, .95) for q, h in enumerate(("#a4927a", "#8f7d66", "#b3a189"))]; bl = [[], [], []]; ca, sa = math.cos(.35), math.sin(.35)
    def ash(lx, ly, z, w, d, h, tilt=0.):                                      # one dressed stone, slightly out of line
        q = np.array([[a * w / 2, b * d / 2, c * h] for a in (-1, 1) for b in (-1, 1) for c in (0, 1)]) + rng.uniform(-.35, .35, (8, 3)); q = (q + [lx, ly, z - z0]) * 1.5 + [0, 0, z0]; bl[int(rng.integers(3))].append(np.c_[q[:, 0] * ca - q[:, 1] * sa + X, q[:, 0] * sa + q[:, 1] * ca + Y, q[:, 2]])
    z0 = min(zat(X + a, Y + b) for a in (-80, 0, 80) for b in (-50, 0, 50)) - 2
    def wall(x0, y0, x1, y1, prof):
        L = math.hypot(x1 - x0, y1 - y0); al = abs(x1 - x0) > abs(y1 - y0); n = int(L / 9)
        for c in range(14):
            for k in range(n):
                t = (k + .5 + .5 * (c % 2)) / n
                if t > 1 or c * 5.2 > prof(t) + rng.uniform(-5, 5): continue
                ash(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + c * 5.2, 8.7 if al else 7.5, 7.5 if al else 8.7, 5.0)
    wall(-62, 38, 62, 38, lambda t: 62 - 40 * abs(t - .35)); wall(-62, -38, -62, 38, lambda t: 18 + 38 * t); wall(62, -38, 62, 38, lambda t: 8 + 26 * t ** 2); wall(-62, -38, -30, -38, lambda t: 22); wall(34, -38, 62, -38, lambda t: 14)
    for q in range(9):                                                          # free arch at the front
        a = math.pi * (q + .5) / 9; ash(2 + 17 * math.cos(a), -38, z0 + 36 + 17 * math.sin(a) - 3, 7, 8, 6.5)
    for s in (-1, 1):
        for c in range(7): ash(2 + s * 18, -38, z0 + c * 5.2, 9, 9, 5)
    for x, h in ((-34, 52), (-6, 58), (22, 27), (46, 11)):                          # columns, two still standing
        x, h = 1.5 * x, 1.5 * h; px, py = X + x * ca - 3 * sa, Y + x * sa + 3 * ca; A.tube((px, py, z0), (px, py, z0 + 6), 9, 8.2, "ruin", 14); A.tube((px, py, z0 + 6), (px, py, z0 + h), 6.4, 5.7, "ruin", 14)
        if h > 40: A.tube((px, py, z0 + h), (px, py, z0 + h + 6), 6, 9.6, "ruin", 14)
    for _ in range(46): ash(rng.uniform(-85, 85), rng.uniform(-62, 62), z0 + rng.uniform(-1, 1), 8, 7, 5)
    for c in range(3):
        n = len(bl[c]); mesh("dr_ruin", np.concatenate(bl[c]), [tuple(i * 8 + q for q in f) for i in range(n) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))], stone[c])
    P = []                                                                     # power line along the back of the table, out over the canyon
    for x, y in ((90, 2420), (470, 1720), (720, 1180), (900, 760), (1330, 560), (1760, 900), (2060, 2000), (2560, 1830)):
        best = None
        for _ in range(60):
            p = np.array([x, y]) + rng.uniform(-90, 90, 2)
            if np.hypot(*(low - p).T).min() > W2 + 20 and np.hypot(*(upd - p).T).min() > W2 + 48 and np.hypot(*(T.PIT["path"] - p).T).min() > 100 and np.hypot(*(p - [X, Y])) > 125 and 20 < p[0] < 2980 and 20 < p[1] < 2480: best = p; break
        if best is None: continue
        z = zat(*best); h = 178; A.tube((*best, z - 4), (*best, z + h), 3.2, 2.3, "pole_w", 8); P.append(np.r_[best, z + h])
    for a, b in zip(P, P[1:]):
        v = (b - a)[:2]; L = np.hypot(*v)
        if L > 900: continue
        n = np.array([-v[1], v[0]]) / L
        for p in (a, b): A.box((*p[:2], p[2] - 12), (3, 46, 3), "pole_w", math.atan2(v[1], v[0]))
        for s in (-19, 0, 19):
            t = np.linspace(0, 1, 13)[:, None]; w = a + (b - a) * t; w[:, :2] += n * s; w[:, 2] += -9 - 60 * (L / 900) ** 2 * (t * (1 - t))[:, 0]; zz = np.array([np.where(np.hypot(*(T.C[::6] - q[:2]).T) < W2 + 30, np.abs(T.Z[::6] + 30 - q[2]), 999).min() for q in w])
            if zz.min() > 55: [A.tube(p, q, .35, .35, "steel", 4) for p, q in zip(w, w[1:])]                    # a wire never hangs near a car
    print("@poles", len(P), flush=True)


# ------------------------------------------------------------------------------------------------ city
BAY, FL, NB, NF = 36., 70., 14, 16


def window_tex(e, k, lit, seed):
    """Glass of a whole tower at night: rooms with a ceiling, curtains and people who went home; most of it dark."""
    rng = np.random.default_rng(seed); cw, ch = 72, 140; im, em = Image.new("RGB", (NB * cw, NF * ch), (13, 16, 21)), Image.new("RGB", (NB * cw, NF * ch), 0); d, l = ImageDraw.Draw(im), ImageDraw.Draw(em); warm = [(255, 188, 118), (255, 206, 150), (255, 226, 190), (222, 230, 245)]
    for f in range(NF):
        busy = rng.random() < .22
        for b in range(NB):
            x, y = b * cw, f * ch; s = int(rng.integers(0, 10)); d.rectangle((x, y, x + cw, y + ch), fill=(14 + s, 18 + s, 25 + s)); d.polygon([(x, y), (x + cw * .7, y), (x, y + ch * .8)], fill=(20 + s, 25 + s, 34 + s))
            if rng.random() < (lit * 2.2 if busy else lit * .7):
                c = warm[int(rng.choice(4, p=(.38, .32, .2, .1)))]; g = rng.uniform(.28, 1)
                for q in range(14): v = g * (1 - .62 * q / 14); l.rectangle((x + 3, y + q * ch / 14, x + cw - 3, y + (q + 1) * ch / 14), fill=tuple(int(z * v) for z in c))
                if rng.random() < .55: w = cw * rng.uniform(.15, .5); a = x + (0 if rng.random() < .5 else cw - w); l.rectangle((a, y, a + w, y + ch), fill=tuple(int(z * g * .30) for z in c))
                if rng.random() < .5: a = x + rng.uniform(5, cw * .5); l.rectangle((a, y + ch * rng.uniform(.6, .75), a + rng.uniform(18, 40), y + ch), fill=tuple(int(z * g * .13) for z in c))
            for D, c in ((d, (30, 32, 35)), (l, (0, 0, 0))): D.rectangle((x + cw / 2 - 1, y, x + cw / 2 + 1, y + ch), fill=c); D.rectangle((x, y + ch - 30, x + cw, y + ch - 28), fill=c)
    return e["ST"].tex(e, "win%d" % k, im, em, .95, .12)


def city(e, room, A, C_, place, zat=None):
    T, mat, srgb, mesh = e["T"], e["mat"], e["srgb"], e["mesh"]; W2 = T.TW / 2; NR, TN = e["NR"], e["TN"]; rng = np.random.default_rng(12); XS = e["RY"].SPLIT_X
    glass = [window_tex(e, k, p, 50 + k) for k, p in enumerate((.20, .34, .27, .15))]; nb = 0; used = []
    lob = Image.new("RGB", (512, 128)); dl = ImageDraw.Draw(lob)
    for q in range(16): dl.rectangle((0, q * 8, 512, q * 8 + 8), fill=tuple(int(z * (.95 - .042 * q)) for z in (255, 206, 150)))
    for q in range(26): a = rng.uniform(0, 500); dl.rectangle((a, rng.uniform(60, 96), a + rng.uniform(6, 30), 128), fill=(48, 34, 24))
    for q in range(0, 512, 64): dl.rectangle((q, 0, q + 3, 128), fill=(12, 12, 13))
    lobby = e["ST"].tex(e, "lobby", lob, lob, 1.1, .15)
    def face(name, a, b, z0, z1, m, uv): o = mesh(name, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], m); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array(uv, "f").ravel())
    def bld(x, y, w, d, fl, sty, wall, z0=0., faces=(0, 1, 2, 3), base=True, shops=True):
        """Glass set back 5 mm behind real floors, piers or fins: the relief is what makes it a building and not a box."""
        nonlocal nb; nb += 1; gl = glass[int(rng.integers(4))]; H = fl * FL
        for k in faces:
            nx, ny, ww = ((0, -1, w), (1, 0, d), (0, 1, w), (-1, 0, d))[k]; n2 = np.array([nx, ny], float); r = np.array([-ny, nx], float); q = np.array([x + nx * w / 2, y + ny * d / 2]); n = max(1, round(ww / BAY)); bw = ww / n; ang = math.atan2(r[1], r[0]); g = q - n2 * 5; f0 = 1 if shops else 0; u0, v0 = int(rng.integers(NB)), int(rng.integers(NF))
            face("dr_glass_w", g - r * ww / 2, g + r * ww / 2, z0 + f0 * FL, z0 + H, gl, [((u0 + a * n) / NB, (v0 + b * (fl - f0)) / NF) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
            if shops: u = rng.random(); face("dr_lobby", g - r * ww / 2 - n2 * 3, g + r * ww / 2 - n2 * 3, z0, z0 + FL - 8, lobby, [(u + a * ww / 300, b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]); A.box((*(q + n2 * 5), z0 + FL - 7), (ww + 4, 18, 2.4), "metal", ang)
            at_ = lambda s, o: q + r * s - n2 * o
            if sty == 0:                                                        # wide floors with a glass balustrade
                for f in range(f0, fl): A.box((*at_(0, -1), z0 + f * FL + 1), (ww + 8, 16, 5), wall, ang); A.box((*at_(0, -8.4), z0 + f * FL + 11), (ww + 8, .7, 14), "rail_m", ang)
                for s in range(n + 1): A.box((*at_(-ww / 2 + s * bw, 3), z0 + H / 2), (2.2, 5, H), "metal", ang)
            elif sty == 1:                                                      # close vertical fins
                for s in range(2 * n + 1): A.box((*at_(-ww / 2 + s * bw / 2, 1.5), z0 + f0 * FL + (H - f0 * FL) / 2), (2.0, 7, H - f0 * FL), wall, ang)
                for f in range(f0, fl): A.box((*at_(0, 3), z0 + f * FL), (ww, 4, 6), "metal", ang)
            else:                                                               # stone frame, deep windows
                pw, sh = ((10, 14), (15, 22))[sty - 2]
                for s in range(n + 1): A.box((*at_(-ww / 2 + s * bw, 2.5), z0 + H / 2), (pw, 7.5, H), wall, ang)
                for f in range(f0, fl): A.box((*at_(0, 2.8), z0 + f * FL + 2), (ww, 6.5, sh), wall, ang)
        A.box((x, y, z0 + H + 1), (w + (8 if sty == 0 else 1), d + (8 if sty == 0 else 1), 5), wall); A.box((x, y, z0 + H + 4), (w - 6, d - 6, 2), "roof_m")
        for nx, ny, ww in ((0, -1, w), (1, 0, d), (0, 1, w), (-1, 0, d)): A.box((x + nx * (w / 2 - 1), y + ny * (d / 2 - 1), z0 + H + 8), (ww, 2.4, 14), wall, math.atan2(nx, -ny))
        u_, v_ = rng.uniform(-.22, .22, 2); A.box((x + w * u_, y + d * v_, z0 + H + 13), (w * rng.uniform(.18, .4), d * rng.uniform(.2, .42), rng.uniform(12, 26)), wall); [A.box((x + rng.uniform(-.36, .36) * w, y + rng.uniform(-.34, .34) * d, z0 + H + 9), (rng.uniform(10, 24), 11, rng.uniform(6, 12)), "steel" if s else "metal") for s in range(int(rng.integers(2, 6)))]
        used.append((x, y, w / 2 + (24 if z0 > 0 else 14), d / 2 + (24 if z0 > 0 else 14)))
    grid = lambda x, y, w, d: [[x + a * w / 2, y + b * d / 2] for a in np.linspace(-1, 1, 6) for b in np.linspace(-1, 1, 6)]; hit = lambda x, y, w, d: any(abs(x - u[0]) < w / 2 + u[2] and abs(y - u[1]) < d / 2 + u[3] for u in used)
    # ---- petrol station on the edge of the desert: the last light before the rally road
    best = None
    for w, d in ((330, 170), (290, 150), (250, 130), (210, 120)):
        for x in range(3080, 4300, 20):
            for y in range(700, 2420, 20):
                c_ = math.hypot(x - 3280, y - 1500)
                if (best is None or c_ < best[4]) and room(grid(x, y, w, d), 200) >= 105: best = (x, y, w, d, c_)
        if best: break
    if best:
        x, y, w, d, _ = best; used.append((x, y, w / 2 + 14, d / 2 + 14)); A.box((x, y, 3.4), (w, d, 1.5), "slab"); cy = y - d * .17; A.box((x, cy, 88), (w * .92, d * .56, 9), "white_m"); A.box((x, cy, 83), (w * .86, d * .48, 1.2), "ice_m")
        for s in (-1, 1): A.tube((x + s * w * .27, cy, 0), (x + s * w * .27, cy, 84), 3.6, 3.6, "white_m", 14); A.box((x + s * w * .27, cy, 6), (56, 15, 5), "slab"); [A.box((x + s * w * .27 + q * 16, cy, 24), (11, 8, 34), "metal") for q in (-1, 1)]; [A.box((x + s * w * .27 + q * 16, cy - 4.3, 32), (8, .6, 8), "ice_m") for q in (-1, 1)]
        bx, by, bw, bd = x, y + d * .33, w * .74, d * .27; A.box((bx, by, 60), (bw + 8, bd + 8, 5), "white_m"); A.box((bx, by + 3, 30), (bw - 2, bd - 8, 56), "metal"); face("dr_lobby", (bx - bw / 2, by - bd / 2), (bx + bw / 2, by - bd / 2), 2, 57, lobby, [(0, 0), (bw / 300, 0), (bw / 300, 1), (0, 1)])
    # ---- infield quarter
    def blocks(x, y, w, d):                                                     # no building in front of the start, finish and pit cameras
        for c in T.CAMS:
            if c[0] not in ("C3", "C4", "C9"): continue
            a, v = np.array(c[1:3], float), np.array(c[4][:2], float) - c[1:3]; s = np.array(grid(x, y, w, d)) - a; r = np.hypot(*s.T)
            if ((r < 700) & (s @ (v / np.linalg.norm(v)) > r * math.cos(math.radians(c[5] / 2 + 4)))).any(): return True
        return False
    W = ("conc_w", "bronze", "lime", "graph"); plan = [(4560, 1215, 210, 150), (4560, 1420, 210, 170), (4600, 800, 252, 130), (4710, 1655, 216, 150), (4860, 640, 180, 110), (5190, 640, 180, 110), (5330, 1010, 150, 190), (5330, 1330, 150, 210), (5280, 1680, 180, 170), (4170, 1330, 130, 100), (5030, 1980, 180, 70), (4860, 1130, 180, 144), (4870, 1400, 180, 150), (5060, 880, 180, 144), (5060, 1560, 144, 144)] + [(rng.uniform(3500, 5920), rng.uniform(480, 2440), *((144, 110), (110, 144), (108, 90), (90, 72))[q // 150]) for q in range(600)]; k = 0
    for x, y, w, d in plan:
        if hit(x, y, w, d) or np.hypot(x - 4420, y - 1000) < 70 + max(w, d) / 2: continue
        h = room(grid(x, y, w, d), 400); fl = min(int((h - 22) // FL), 3 if 4400 < x < 5450 and 700 < y < 1800 else 2)
        if fl < 1 or blocks(x, y, w, d): continue
        bld(x, y, w, d, fl, (2, 0, 3, 1)[k % 4], W[(k * 3 + k // 4) % 4], 3.); k += 1
    # ---- the avenue behind the table; the hotel is the landmark of the back straight
    x = 3060.; q = 0
    while x < 6060:
        w = BAY * [6, 5, 7, 5, 8, 6, 4, 6, 7, 5][q % 10]; fl = [5, 8, 6, 11, 7, 12, 9, 6, 10, 7][q % 10]; bld(x + w / 2, 2632 + (q % 3) * 16, w, 130, fl, (2, 1, 0, 1, 3, 0, 1, 2, 0, 3)[q % 10], W[(q * 3 + 1) % 4], -10., (0, 1, 3))
        if q == 5:
            f = Image.new("RGB", (128, 640), (12, 12, 14)); df = ImageDraw.Draw(f); [df.text((64, 70 + 125 * i), c, font=e["ST"].font(104), fill=(255, 214, 160), anchor="mm") for i, c in enumerate("HOTEL")]; m = e["ST"].tex(e, "hotel", f, f, 2.4); cx, cy = x + 16, 2632 + 32 - 65 - 26; [face("dr_hotel", (cx + s * 3.2, cy + s * 22), (cx + s * 3.2, cy - s * 22), 330, 550, m, [(0, 0), (1, 0), (1, 1), (0, 1)]) for s in (-1, 1)]; A.box((cx, cy, 440), (6, 46, 224), "metal")
        x += w + 12; q += 1
    A.box((4570, 2535, -5.8), (2860, 70, 10), "slab")
    # ---- lamps at an even beat, trees
    N = len(T.C); low = [(np.array(c[1:3], float), np.array(c[4][:2], float)) for c in T.CAMS if c[0] in ("C3", "C4", "C9")]; nl = nt = 0
    def inview(p):
        for a, b in low:
            v = (b - a) / np.linalg.norm(b - a); s = np.asarray(p) - a; r = np.hypot(*s)
            if r < 90 or (r < 1500 and s @ v > r * math.cos(math.radians(38))): return True
        return False
    def lamp(p, to, z, h): to = to / np.linalg.norm(to); s = np.asarray(p) + to * 30; A.tube((*p, z), (*p, z + h), 1.9, 1.3, "metal", 8); A.box((*(np.asarray(p) + to * 14), z + h), (32, 2.2, 1.6), "metal", math.atan2(to[1], to[0])); A.box((*s, z + h - 1.2), (14, 4, .9), "lamp_m", math.atan2(to[1], to[0]))
    for i in np.where(~e["STAGE"])[0][::34]:
        for sg in (1, -1):
            p = T.C[i] + sg * (W2 + (16 if T.Z[i] > 11 else 24)) * NR[i]
            if T.Z[i] > 11: lamp(p, -sg * NR[i], T.Z[i] - 8, 118); nl += 1; break
            if room(p, 200, 13) >= 170 and not inview(p) and not hit(*p, 0, 0): lamp(p, -sg * NR[i], 0, 150); nl += 1; break
    for _ in range(5000):
        if nt >= 34: break
        p = rng.uniform((3080, 300), (5960, 2480)); h = rng.uniform(95, 135)
        if inview(p) or hit(*p, 26, 26) or room([[p[0] + a, p[1] + b] for a in (-24, 0, 24) for b in (-24, 0, 24)], 200) < h + 12: continue
        used.append((*p, 30, 30)); place("tree", *p, 3, h); nt += 1
    print("@city: buildings %d, station %s, lamps %d, trees %d" % (nb, best, nl, nt), flush=True)


def palette(e, C_):
    mat, srgb = e["mat"], e["srgb"]; g = lambda n, h, s: mat(n, srgb(h), 0, .4, emit=srgb(h), estr=s)
    C_.update({k: mat("mt_" + k, srgb(h), me, r) for k, (h, me, r) in dict(conc_w=("#66676a", 0, .85), bronze=("#3d342b", .5, .45), lime=("#7a736a", 0, .9), graph=("#393c41", 0, .7), metal=("#1d1f22", .4, .45), steel=("#6d7278", .6, .45), slab=("#55585c", 0, .8), roof_m=("#26282b", 0, .9), white_m=("#6f7275", 0, .45), ruin=("#a4927a", 0, .95), pole_w=("#4a3d30", 0, .9), refl=("#e6e7e8", 0, .3)).items()})
    C_.update(ice_m=g("mt_ice", "#f2f4ff", 3), lamp_m=g("mt_lampm", "#ffe3bd", 14))
    rm = mat("mt_railglass", (.12, .15, .17), 0, .08); rm.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .45; C_["rail_m"] = rm
    for m in ("conc_w", "lime", "slab"): b = C_[m].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value; rgb = C_[m].node_tree.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = tuple(b); e["ST"].grain(C_[m].node_tree, rgb.outputs[0], 24, .84, 1.12)


def fixtures(e, A, C_):
    """Pit: a low modern pavilion with a glass front. Start lights under the arch. Rubber on the racing line."""
    bpy = e["bpy"]; A.box((3480, 690, 30), (430, 84, 60), "graph"); A.box((3500, 676, 95), (520, 128, 6), "metal"); A.box((3480, 647, 34), (400, 1, 30), "warm"); A.box((3500, 690, 76), (400, 70, 32), "warm"); A.box((3500, 650, 76), (440, 1.2, 32), "glass"); [A.box((x, 647, 47), (3, 4, 92), "metal") for x in range(3290, 3720, 70)]
    for o in [o for o in bpy.data.objects if o.name.startswith("start_light")]: bpy.data.objects.remove(o, do_unlink=True)
    A.box((3168, 247.5, 154), (6, 236, 14), "metal"); [A.box((3164.5, 247.5 - 88 + q * 44, 154), (1.5, 15, 5), "gred") for q in range(5)]
    k_, T, NR = e["KS"], e["T"], e["NR"]; rb = e["mat"]("rubber_line", e["srgb"]("#0b0c0e"), 0, .55); rb.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .18; K = np.convolve(np.r_[k_[-150:], k_, k_[:150]], np.ones(301) / 301, "valid"); line = np.clip(K / 1.5e-3, -1, 1) * 78
    for off in (-19, 19):
        for r in e["runs"]((np.abs(k_) > 1 / 1500) & ~e["STAGE"]):
            r = np.r_[r[:-1:3], r[-1]]; n = len(r); t = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 12) * 4.5 + .2; p = lambda s: np.c_[T.C[r] + (line[r] + off + s * t)[:, None] * NR[r], T.Z[r] + 1.75]; e["mesh"]("paint_rubber", np.r_[p(-1), p(1)], [(q, q + 1, n + q + 1, n + q) for q in range(n - 1)], rb)


def backdrop(e):
    """Printed matt boards on three sides, so that a driver never looks into a dark hall: mountains on the left, a far city on the right."""
    z0, z1 = -90, 1150; board(e, "back", 4096, .33, .47, .5, [(-1200, 2950), (7200, 2950)], z0, z1, 6)
    board(e, "left", 1700, .8, 2., 2., [(-560, -420), (-560, 2950)], z0, 800, 7); board(e, "right", 1700, .15, -.3, -.4, [(6560, 2950), (6560, -420)], z0, 800, 8)
    board(e, "cornerl", 700, .5, 2., 2., [(260, -1250), (-560, -420)], z0, 800, 9); board(e, "cornerr", 700, .5, -.6, -.8, [(6560, -420), (5740, -1250)], z0, 800, 11)      # the front stays open for the audience


def board(e, name, W, glow, city0, fall, ends, z0, z1, seed):
    H = 700; rng = np.random.default_rng(seed); srgb = e["srgb"]; t = np.linspace(0, 1, H)[:, None]; st = [(0, "#05070b"), (.25, "#0c1119"), (.42, "#1b212c"), (.52, "#37343a"), (.60, "#6b5145"), (.67, "#a0744d"), (1, "#a0744d")]; c = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for _, h in st], float); sky = np.concatenate([np.interp(t, [s for s, _ in st], c[:, k]) for k in range(3)], 1)[:, None].repeat(W, 1)
    u = np.arange(W) / W; sky *= (.45 + .55 * np.exp(-((u - glow) / (.30 * 4096 / W)) ** 2))[None, :, None]; cl = fbm((H, W // 8), 90, rng, 5); cl = np.array([np.interp(np.arange(W), np.arange(W // 8) * 8, r) for r in cl]); band = np.exp(-((t - .46) / .13) ** 2); sky *= 1 + .5 * band[..., None] * (cl[..., None] - .5) * 2 * .55
    im = Image.fromarray(np.clip(sky, 0, 255).astype("uint8")); d = ImageDraw.Draw(im); em = Image.new("RGB", (W, H)); l = ImageDraw.Draw(em)
    for k, (h, col) in enumerate(((.36, "#4b4245"), (.33, "#38343b"), (.29, "#28272e"), (.23, "#1a1a20"), (.16, "#0f0f13"))):
        n = fbm((3, W), 620 - 80 * k, np.random.default_rng(10 * seed + 10 + k), 8, .47)[1]; y = H - H * h * (.45 + .85 * n) * (1 - .55 * np.clip((u - fall) / .2, 0, 1)); d.polygon([(0, H)] + list(zip(range(W), y)) + [(W, H)], fill=col)
    for hh, col, lum in ((.62, (38, 38, 46), .5), (.48, (24, 25, 31), .85)):
        x = max(0, int(W * city0))
        while x < W:
            w = int(rng.uniform(26, 74)); h = H * hh * rng.uniform(.35, 1) * min(1, .3 + (x / W - city0) * 5); d.rectangle((x, H - h, x + w, H), fill=col)
            for yy in range(int(H - h) + 8, H, 11):
                for xx in range(x + 4, x + w - 5, 8):
                    if rng.random() < .15: v = lum * rng.uniform(.2, .9); l.rectangle((xx, yy, xx + 3, yy + 5), fill=tuple(int(z * v) for z in ((255, 200, 140), (255, 226, 190))[int(rng.integers(2))]))
            x += w + int(rng.uniform(0, 12))
    a = np.asarray(im).astype(float) * .55 + np.asarray(em); m = e["ST"].tex(e, "backdrop_" + name, im, Image.fromarray(np.clip(a, 0, 255).astype("uint8")), .55, 1)
    o = e["mesh"]("sky", [(*ends[0], z0), (*ends[1], z0), (*ends[1], z1), (*ends[0], z1)], [(0, 1, 2, 3)], m); q = o.data.uv_layers.new(name="uv"); q.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
