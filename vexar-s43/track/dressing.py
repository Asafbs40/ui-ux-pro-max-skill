"""Race furniture, sign boards and extra landscape for scene.py (called with scene.py's own helpers). All sizes in mm at 1:43.

Sign boards come from broadcast/ads.json (kind "board"). In the hangar they are plain white panels: the owner's rule of 2026-12-18 is
that no advertising exists on the real track. ADS=1 shows the viewer's picture (logo added in video), ADS=0 the real one.
No marshal flags on purpose: a permanent yellow or blue flag in the driver's view would look like a race signal."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# flat pads (x0, x1, y0, y1) the terrain must leave free
PADS = [(770, 1430, 1470, 1660), (1100, 1400, 560, 700), (3250, 3710, 625, 725), (4370, 4470, 950, 1050), (4530, 5330, 585, 845), (4480, 4880, 1370, 1610), (590, 760, 1010, 1180), (1455, 1635, 1200, 1380)]
HE = "המותג שלך כאן"[::-1]          # drawn with the BASIC layout engine, which has no bidi, so the string is stored reversed
NIGHT = os.environ.get("MOOD", "night") == "night"
STY = {"TITLE": ("#E4FF00", "#0C0E11"), "S1": ("#0088FF", "#ffffff"), "S2": ("#D1D5DB", "#0C0E11"), "S3": ("#ffffff", "#0C0E11"), "S4": ("#0088FF", "#ffffff"),
       "S5": ("#0C0E11", "#ffffff"), "S6": ("#0C0E11", "#E4FF00"), "S7": ("#0088FF", "#ffffff"), "LOCAL": ("#ffffff", "#0088FF")}

if NIGHT: STY.update(S2=("#16191e", "#ffffff"), S3=("#16191e", "#E4FF00"), LOCAL=("#16191e", "#ffffff"), S7=("#0C0E11", "#ffffff"))


def art(path, sl, w, h, alpha=False):
    """Honest sales artwork: 'your brand here' and the slot code, never an invented sponsor."""
    bg, ink = STY[sl["sponsor"]]; n = sl.get("repeat", 1); vert = sl.get("vertical"); W, H = (h, w) if vert else (w, h); k = 260 / H
    im = Image.new("RGBA", (max(1, int(W * k)), 260), (0, 0, 0, 0) if alpha else bg); d = ImageDraw.Draw(im); cw = im.size[0] / n; code = sl["id"].split("_")[0]
    F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(s), layout_engine=ImageFont.Layout.BASIC)
    for i in range(n):
        big = HE if (i % 2 or sl["id"] in ("S3_back", "L3_back", "T_podium")) else "YOUR BRAND HERE"; x = (i + .5) * cw; two = cw < 1500; s = 150
        while d.textlength(big, font=F(s)) > cw * .86: s -= 4
        s = min(s, 118 if two else 150); d.text((x, 105 if two else 130), big, font=F(s), fill=ink, anchor="mm")
        if two: d.text((x, 212), f"{code}  ·  AVAILABLE", font=F(46), fill=ink, anchor="mm")
        if n > 1 and i: d.line((i * cw, 40, i * cw, 220), fill=ink, width=5)
    if vert: im = im.rotate(90, expand=True)
    im.save(path)


def build(e):
    """e: namespace of scene.py (bpy, mesh, tube, box, mat, srgb, T, ...). Returns nothing; adds objects named dr_*, paint_* and sign:<id>."""
    bpy, T, mesh, tube, box, mat, srgb, OUT = (e[k] for k in ("bpy", "T", "mesh", "tube", "box", "mat", "srgb", "OUT")); W2 = T.TW / 2; NR, TN = e["NR"], e["TN"]; ADS = os.environ.get("ADS", "1") == "1"; rng = np.random.default_rng(11); N = len(T.C)
    C_ = {k: mat("dr_" + k, srgb(v), 0, .7) for k, v in dict(dark="#15181c", white="#e9ebee", red="#c8322b", blue="#0088FF", volt="#E4FF00", grey="#8b9199", orange="#f07a1f", skin="#c89a78", navy="#2b3a55", green="#4d7a4a", rubber="#1a1a1c", wood="#a98a62", rock="#c79a72", tent="#efe6d6").items()}
    water = mat("dr_water", srgb("#3f8f94"), 0, .08, coat=.6); blank = mat("board_blank", srgb("#7d838b" if NIGHT else "#f1f2f3"), 0, .85)      # matt grey: a big white board in view pulls the car camera's auto exposure down

    if NIGHT:
        for k, v in dict(red="#9c1420", orange="#d2571e", grey="#3a3f47", white="#c9ccd1", green="#2c4331", rock="#7a4f3c", tent="#17191d", navy="#14171d", wood="#1b1e23").items(): C_[k] = mat("drn_" + k, srgb(v), 0, .6)
    glow = lambda n, h, s: mat("glow_" + n, srgb(h), 0, .4, emit=srgb(h), estr=s)
    C_.update(ice=glow("ice", "#dcebff", 5), gvolt=glow("volt", "#E4FF00", 2.5), gblue=glow("blue", "#0088FF", 4), warm=glow("warm", "#ffc890", 2.2), gred=glow("red", "#ff1a12", 3))
    gl = mat("dr_glass", (.6, .72, .8), 0, .03); gl.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .22; C_["glass"] = gl; C_["gloss"] = mat("dr_gloss", srgb("#08090b"), 0, .08, coat=1.0)

    class Acc:                                         # many small solids in one mesh per material
        def __init__(s): s.d = {}
        def tube(s, a, b, ra, rb, m, k=8):
            a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); A = np.arange(k) / k * 2 * math.pi
            r = np.cos(A)[:, None] * u + np.sin(A)[:, None] * w; s.add(np.r_[a + ra * r, b + rb * r], [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))], m)
        def box(s, c, z, m, rot=0.):
            x, y, h = np.array(z) / 2; q = np.array([[a * x, b * y, d * h] for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]); ca, sa = math.cos(rot), math.sin(rot)
            s.add(np.c_[q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca, q[:, 2]] + np.array(c, float), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
        def add(s, v, f, m):
            V, F = s.d.setdefault(m, ([], [])); o = sum(len(q) for q in V); V.append(v); F += [tuple(i + o for i in q) for q in f]
        def person(s, x, y, z, m, seated=False, arm=False):          # 1.75 m / 43 = 41 mm
            leg = 6 if seated else 19; s.tube((x, y, z), (x, y, z + leg), 4.2, 4.6, "navy", 6); s.tube((x, y, z + leg), (x, y, z + leg + 14), 5.6, 5.0, m, 6); s.tube((x, y, z + leg + 15), (x, y, z + leg + 22), 3.0, 2.6, "skin", 6)
            if arm: s.tube((x + 4, y, z + leg + 12), (x + 9, y, z + leg + 27), 1.6, 1.3, m, 5)
        def done(s, name):
            for m, (V, F) in s.d.items(): mesh("dr_" + name, np.concatenate(V), F, C_[m])
    shirts = ["dark", "grey", "white", "navy", "dark", "red", "grey"] if NIGHT else ["white", "blue", "red", "volt", "orange", "grey", "green"]

    # ---- boards
    def imgmat(sl, w, h, alpha=False):
        p = os.path.join(OUT, "art"); os.makedirs(p, exist_ok=True); p = os.path.join(p, f"{sl['id']}_{os.getpid()}.png"); art(p, sl, w, h, alpha); m = bpy.data.materials.new("art_" + sl["id"]); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .75
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha: nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        return m
    def uv(o, uvs):
        l = o.data.uv_layers.new(name="uv"); vi = [lp.vertex_index for lp in o.data.loops]; l.data.foreach_set("uv", np.array([uvs[i] for i in vi], float).ravel())
    def quad(sl, c, w, h, yaw, m):
        a = math.radians(yaw); n = np.array([math.cos(a), math.sin(a), 0]); r = np.array([-n[1], n[0], 0]); c = np.array(c, float); z = np.array([0, 0, h / 2]); r = r * w / 2       # r points to the reader's right
        uv(mesh("sign:" + sl["id"], [c - r - z, c + r - z, c + r + z, c - r + z], [(0, 1, 2, 3)], m), [(0, 0), (1, 0), (1, 1), (0, 1)])
    def fascia(sl, idx, h):
        x = T.C[idx]; tw = np.array(sl["toward"]) - x.mean(0); side = 1 if (NR[idx] @ tw).mean() > 0 else -1; e_ = side * (W2 + 24.5); P = x + e_ * NR[idx]; z = T.Z[idx]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = len(idx)
        u = s / s[-1]; u = 1 - u if side > 0 else u; m = imgmat(sl, s[-1], h) if ADS else blank            # seen from its own side the text reads left to right
        uv(mesh("sign:" + sl["id"], np.r_[np.c_[P, z - 1 - h], np.c_[P, z - 1]], [(q, q + 1, n + q + 1, n + q) for q in range(n - 1)], m), np.r_[np.c_[u, np.zeros(n)], np.c_[u, np.ones(n)]])
        P2 = P - side * 3 * NR[idx]; mesh("dr_fascia_back", np.r_[np.c_[P2, z - 1 - h], np.c_[P2, z - 1]], [(q, q + 1, n + q + 1, n + q) for q in range(n - 1)], C_["dark" if NIGHT else "white"]); sl["_len"] = round(float(s[-1]))
    A = Acc()
    for sl in e["SIGNS"]:
        if "track" in sl: fascia(sl, np.arange(*sl["track"], 4), sl["h"]); continue
        if "track_x" in sl:
            ok = np.where((T.Z > 249) & (T.C[:, 0] > sl["track_x"][0]) & (T.C[:, 0] < sl["track_x"][1]) & (T.C[:, 1] < 700))[0]; fascia(sl, ok[::4], sl["h"]); continue
        w, h = sl["size"]; t = 8 if not sl.get("vertical") else w
        if "on_track" in sl:
            i = int(np.argmin(np.hypot(*(T.C - sl["on_track"]).T) + 1e6 * (T.Z < 240))); a = math.degrees(math.atan2(TN[i][1], TN[i][0])); sl["c"] = [*T.C[i], T.Z[i] + sl["lift"]]; sl["yaw"] = [a, a + 180]; t = 14
            for sg in (-1, 1): p = T.C[i] + sg * (W2 + 15) * NR[i]; A.box((*p, T.Z[i] + 94), (12, 9, 190), "dark", math.radians(a))
        if sl["id"] == "T_arch": t = 20
        c = np.array(sl["c"], float); m = imgmat(sl, w, h) if ADS else blank
        a0 = math.radians(sl["yaw"][0]); A.box(c, (t, w + (0 if sl.get("vertical") else 6), h + 6), "dark" if ADS or NIGHT or sl.get("vertical") else "white", a0)
        for y in sl["yaw"]:
            n = np.array([math.cos(math.radians(y)), math.sin(math.radians(y)), 0]); quad(sl, c + n * (t / 2 + .6), w, h, y, m)
        if sl["id"].endswith("_back"):
            for sg in (-1, 1): A.tube((c[0] + sg * w * .36, c[1] + 10, -80), (c[0] + sg * w * .36, c[1] + 10, c[2] + h / 2), 7, 7, "dark")
    if ADS:                                                     # virtual ground logos, as the viewer sees them
        for sl in e["GROUND"]:
            w, h = sl["size"]; a = math.radians(sl["rot"]); r, u = np.array([math.cos(a), math.sin(a)]) * w / 2, np.array([-math.sin(a), math.cos(a)]) * h / 2; c = np.array(sl["c"], float)
            uv(mesh("sign:" + sl["id"], [[*(c + q), .9] for q in (-r - u, r - u, r + u, -r + u)], [(0, 1, 2, 3)], imgmat(dict(sl, sponsor="S5"), w, h, True)), [(0, 0), (1, 0), (1, 1), (0, 1)])

    # ---- kerbs: flat paint, nothing for a 2.3 mm ground clearance to touch
    head = np.unwrap(np.arctan2(TN[:, 1], TN[:, 0])); kap = (np.roll(head, -15) - np.roll(head, 15)); kap = (kap + math.pi) % (2 * math.pi) - math.pi; kap /= 30 * T.LAP / N; k_ = np.convolve(np.r_[kap[-25:], kap, kap[:25]], np.ones(51) / 51, "valid")
    for sg in (1, -1):
        for col, ph in (("red", 0), ("white", 1)): e["ribbon"]("paint_kerb", (sg * k_ > 1 / 850) & ((np.arange(N) // 5) % 2 == ph), [(sg * (W2 - 24), 1.9), (sg * (W2 - 3), 1.9)], C_[col], 1)
    # ---- tyre walls (soft foam) on the outside of the four ground corners, outside the guard rail
    g_ = np.where((T.Z < 1) & (np.abs(k_) > 1 / 900) & (np.minimum.reduce([T.C[:, 0], T.BX - T.C[:, 0], T.C[:, 1], T.BY - T.C[:, 1]]) < 420))[0]; last = None; cams = np.array([c[1:3] for c in T.CAMS if c[3] < 1000]); posts = np.array([u[q] for u in e["U"] for q in "ab"])
    for i in g_:
        p = T.C[i] - (W2 + 36) * NR[i]
        if (last is None or np.hypot(*(p - last)) > 17) and 12 < p[0] < 5988 and 12 < p[1] < 2488 and np.hypot(*(cams - p).T).min() > 45 and np.hypot(*(posts - p).T).min() > 22:
            last = p; A.tube((*p, 0), (*p, 16), 8, 8, "rubber", 9); A.tube((*p, 16), (*p, 21), 8, 8, ("rubber" if (i // 25) % 4 else "white") if NIGHT else "white" if (i // 40) % 2 else "red", 9)
    # ---- braking boards 3-2-1 before turn 1
    for j, x in enumerate((4980, 4680, 4380)):
        A.tube((x, 50, 0), (x, 50, 30), 1.5, 1.5, "dark", 6); A.box((x, 50, 44), (3, 30, 30), "white")
        for q in range(j + 1): A.box((x - 2, 50, 34 + q * 9.5), (1, 24, 5), "red")
    # ---- pit building, pit crew
    A.box((3480, 678, 47), (420, 88, 94), "dark"); A.box((3480, 676, 97), (440, 104, 5), "dark" if NIGHT else "white")
    for q in range(5): A.box((3480 - 164 + q * 82, 633, 26), (66, 2, 48), "warm" if NIGHT else "grey")
    if NIGHT:                                                   # glass lounge on the pit roof, light lines, silhouettes in the garage doors
        A.box((3480, 623.5, 98), (440, 1.5, 2.5), "ice"); A.box((3500, 690, 151), (400, 76, 5), "dark"); A.box((3500, 651.5, 151), (400, 1.5, 2.5), "gvolt"); A.box((3500, 727, 124), (396, 2, 50), "warm")
        A.box((3500, 653, 124), (392, 1.2, 50), "glass"); A.box((3304, 690, 124), (1.2, 74, 50), "glass"); A.box((3696, 690, 124), (1.2, 74, 50), "glass")
        for x in range(3310, 3700, 78): A.box((x, 653, 124), (3, 3, 50), "dark")
        for x in (3360, 3440, 3520, 3600, 3670): A.tube((x, 676, 99), (x, 676, 118), 5, 7, "gloss", 12)
        for q in range(5): A.person(3480 - 170 + q * 82 + rng.uniform(-14, 26), 627, 0, "dark")
    for x in range(3310, 3680, 55): A.person(x, 690, 99, shirts[(x // 55) % 7])
    for q in range(8): A.person(2350 + q * 184 + rng.uniform(-15, 15), 452, 0, ["blue", "orange"][q % 2])
    # ---- grandstand with a crowd
    for r in range(6):
        y, z = 1500 + r * 24, 14 + r * 15; A.box((1100, y, z / 2), (600, 24, z), "grey")
        for x in np.arange(812, 1390, 12.5):
            if rng.random() < .82: A.person(x + rng.uniform(-2, 2), y, z, shirts[rng.integers(7)], True, rng.random() < .15)
    A.box((1100, 1648, 80), (600, 5, 160), "dark"); A.box((1100, 1590, 162), (620, 130, 4), "dark" if NIGHT else "white")
    for x in (810, 1100, 1390): A.tube((x, 1640, 0), (x, 1640, 162), 4, 4, "dark")
    # ---- podium
    for x, h, s in ((1250, 30, "volt"), (1190, 21, "grey"), (1310, 14, "orange")): A.box((x, 625, h / 2), (56, 44, h), "white"); A.person(x, 625, h, s, False, True)
    # ---- paddock: team trailers (plain boxes, no real truck) and tents
    for j, m in enumerate(("white", "blue", "dark")):
        x = 4600 + j * 105; A.box((x, 722, 52), (60, 210, 84), "gloss" if NIGHT else m); NIGHT and [A.box((x + q * 30.6, 722, 30), (1, 206, 3), ("gvolt", "gblue", "ice")[j]) for q in (-1, 1)]; A.box((x, 604, 38), (56, 22, 56), "grey")
        for y in (647, 672, 772, 797): A.tube((x - 31, y, 11), (x + 31, y, 11), 11, 11, "rubber", 10)
    for x in (4985, 5085, 5185, 5270):
        for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)): A.tube((x + 34 * a, 692 + 34 * b, 0), (x + 34 * a, 692 + 34 * b, 56), 1.6, 1.6, "white", 5)
        A.add(np.array([[x - 38, 654, 56], [x + 38, 654, 56], [x + 38, 730, 56], [x - 38, 730, 56], [x, 692, 86]]), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], ["blue", "tent"][int(x) % 2]); A.person(x + 8, 687, 0, "volt")
    # ---- marshals (no flags) and pennants in brand colours behind the table
    for x, y in ((4000, 720), (2960, 668), (560, 640), (5330, 1950), (2440, 1640)):
        A.person(x, y, 0, "orange") if e["clear"](x, y) else None
    for j, x in enumerate((250, 1275, 2900, 4400, 5750) if NIGHT else ()):          # floodlight masts: a look, the light on the road comes from the truss
        for a in (-9, 9): A.tube((x + a, 2525, -80), (x + a * .5, 2525, 610), 3, 2.4, "dark", 7)
        for q in range(14): A.tube((x - 9 + q * .3, 2525, -60 + q * 48), (x + 9 - q * .3, 2525, -12 + q * 48), 1.4, 1.4, "dark", 5)
        A.box((x, 2522, 632), (128, 8, 58), "dark")
        for a in range(4):
            for b in range(2): A.box((x - 46 + a * 30.6, 2517, 619 + b * 26), (25, 2, 21), "ice")
    for j, x in enumerate(() if NIGHT else (250, 2350, 2900, 4400, 5750)):
        A.tube((x, 2520, -80), (x, 2520, 470), 3, 2.5, "white", 7); A.box((x + 24, 2520, 405), (46, 1.2, 120), ["volt", "blue", "dark"][j % 3])
    # ---- landscape: oasis pool, rock pillars, camp
    th = np.arange(48) / 48 * 2 * math.pi; r = 1 + .10 * np.sin(3 * th) + .06 * np.sin(5 * th + 1); mesh("dr_water", np.r_[[[4680, 1490, 1.5]], np.c_[4680 + 165 * r * np.cos(th), 1490 + 95 * r * np.sin(th), np.full(48, 1.5)]], [(0, 1 + q, 1 + (q + 1) % 48) for q in range(48)], water)
    for a in th[::3]: A.tube((4680 + 178 * math.cos(a), 1490 + 106 * math.sin(a), -1), (4680 + 178 * math.cos(a) + rng.uniform(-4, 4), 1490 + 106 * math.sin(a), rng.uniform(16, 34)), 5, .6, "green", 5)
    for j, (dx, dy, h, r) in enumerate(((0, 0, 190, 26), (48, 22, 160, 22), (-42, 26, 140, 21), (20, 60, 120, 20), (62, -24, 92, 17))):
        z = 0; rr = r
        for q in range(7): z1 = z + h / 7; r1 = r * (1 + .16 * math.sin(q * 2.1 + j)) * (1 - .05 * q); A.tube((670 + dx, 1085 + dy, z), (670 + dx, 1085 + dy, z1), rr, r1, "rock", 11); z, rr = z1, r1
    if NIGHT:
        # grandstand and podium light lines
        for r in range(6): A.box((1100, 1487.6 + r * 24, 13 + r * 15), (600, 1, 1.6), "gblue" if r % 2 else "ice")
        A.box((1100, 1524.5, 162), (620, 1.5, 3), "gvolt")
        # winner's plinth: a real S-43 on black gloss with a light ring
        A.tube((1545, 1290, -1), (1545, 1290, 16), 84, 80, "gloss", 64); A.tube((1545, 1290, 10.5), (1545, 1290, 13), 83, 83, "ice", 96)
        a = math.radians(-65); d3 = np.array([math.cos(a), math.sin(a), 0]); l3 = np.array([-d3[1], d3[0], 0]); mu = e["mathutils"]; M = mu.Matrix((-mu.Vector(d3), -mu.Vector(l3), mu.Vector((0, 0, 1)))).transposed().to_4x4(); M.translation = mu.Vector((np.array([1545, 1290, 16.2]) + d3 * 32) / 1000)
        o = bpy.data.objects.new("car_plinth", None); o.instance_type = "COLLECTION"; o.instance_collection = e["car"]; bpy.context.scene.collection.objects.link(o); o.matrix_world = M
        # five start lights, facing the grid, under the title arch
        for o in [o for o in bpy.data.objects if o.name.startswith("start_light")]: bpy.data.objects.remove(o, do_unlink=True)
        A.box((3168, 247.5, 154), (6, 236, 17), "dark")
        for q in range(5):
            for z in (150, 158): A.box((3164.5, 247.5 - 88 + q * 44, z), (1.5, 15, 6), "gred")
        # rubber on the racing line: thin dark film, nothing to feel under a wheel
        rb = mat("rubber_line", srgb("#0b0c0e"), 0, .55); rb.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .22
        K = np.convolve(np.r_[k_[-150:], k_, k_[:150]], np.ones(301) / 301, "valid"); line = np.clip(K / 1.5e-3, -1, 1) * 78
        for off, wd, mk in ((-19, 8, np.abs(k_) > 1 / 1500), (19, 8, np.abs(k_) > 1 / 1500), (-34, 6, np.abs(k_) > 1 / 780), (2, 7, np.abs(k_) > 1 / 780)):
            for r in e["runs"](mk):
                r = np.r_[r[:-1:3], r[-1]]; n = len(r); t = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 12) * wd / 2 + .2
                p = lambda s: np.c_[T.C[r] + (line[r] + off + s * t)[:, None] * NR[r], T.Z[r] + 1.75]
                mesh("paint_rubber", np.r_[p(-1), p(1)], [(q, q + 1, n + q + 1, n + q) for q in range(n - 1)], rb)
    A.done("set")


def dusk(e):
    """Printed night backdrop: a matt board, not a screen (a screen would flicker in the cameras)."""
    bpy = e["bpy"]; H, W = 512, 2048; t = np.linspace(0, 1, H)[:, None]                     # 0 = top
    stops = [(0, "#05070d"), (.45, "#0b1226"), (.66, "#171a33"), (.80, "#3c2440"), (.90, "#8a3a35"), (1, "#c9682f")]; c = np.array([e["srgb"](h) for _, h in stops]); im = np.concatenate([np.interp(t, [s for s, _ in stops], c[:, k]) for k in range(3)], 1)[:, None, :].repeat(W, 1)
    rng = np.random.default_rng(5); s = rng.random((420, 3)); y = (s[:, 0] ** 1.5 * H * .6).astype(int); x = (s[:, 1] * W).astype(int); im[y, x] = np.maximum(im[y, x], .15 + .6 * s[:, 2:3]); a = np.ones((H, W, 4), "f"); a[..., :3] = im[::-1]
    img = bpy.data.images.new("dusk", W, H, float_buffer=True); img.colorspace_settings.name = "Linear Rec.709"; img.pixels.foreach_set(a.ravel()); img.update(); m = e["mat"]("dusk", (0, 0, 0), 0, 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; x = nt.nodes.new("ShaderNodeTexImage"); x.image = img; nt.links.new(x.outputs[0], b.inputs["Base Color"])
    o = next(o for o in bpy.data.objects if o.name.startswith("sky")); o.data.materials.clear(); o.data.materials.append(m); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array([(0, -.35), (1, -.35), (1, 1), (0, 1)], "f")[[lp.vertex_index for lp in o.data.loops]].ravel()); x.extension = "EXTEND"


def spin(e, f, d, l, o):
    """Motion for the pan shot: car and camera travel together, wheels roll without slip."""
    sc, V, mu, cam = e["sc"], e["V"], e["mathutils"], e["cam"]; sc.render.fps = 120; v = 1.6 / 120; wheels = {}
    for c in e["car"].objects:
        if c.type == "MESH" and c.name.startswith(("tyre", "rim", "letters", "cap_")):
            bb = np.array([list(c.matrix_world @ V(q)) for q in c.bound_box]); wheels[c] = (bb.min(0) + bb.max(0)) / 2, c.matrix_world.copy()
    zc = [w[0] for w in wheels.values()]; print("@wheel parts", len(wheels), "radius", max(float(z[2]) for z in zc))
    e["look"](f + d * .035 - l * .165 + [0, 0, .034], f - d * .030 + [0, 0, .016], f=34, fstop=11); e["studio"](f - d * .03, d * .3 - l * .8); c0, m0 = cam.matrix_world.copy(), o.matrix_world.copy(); bpy = e["bpy"]; bpy.context.view_layer.update(); c0 = cam.matrix_world.copy()
    for fr in range(0, 5):
        s = (fr - 2) * v; t = mu.Matrix.Translation(V(d * s))
        for ob, m in ((cam, c0), (o, m0)): ob.matrix_world = t @ m; ob.keyframe_insert("location", frame=fr)
        for c, (p, m) in wheels.items():
            axle = min((0, .0615), key=lambda x: abs(x - p[0])); r = min(.0131, max(.009, p[2])); q = mu.Matrix.Translation((axle, p[1], p[2])) @ mu.Matrix.Rotation(-s / r, 4, "Y") @ mu.Matrix.Translation((-axle, -p[1], -p[2])); c.rotation_mode = "QUATERNION"; c.matrix_world = q @ m; c.keyframe_insert("location", frame=fr); c.keyframe_insert("rotation_quaternion", frame=fr)
    for ob in [cam, o, *wheels]:
        ob.cycles.use_motion_blur = True; ob.cycles.motion_steps = 3
    sc.frame_set(2); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 2.0
