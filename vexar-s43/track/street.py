"""City half and desert half of VEXAR Circuit for scene.py. Millimetres at 1:43 (one storey 70, a person 41, a parked car 104).

city(e)     right side: pavements, buildings, shops, street lamps, parked cars, zebra crossings, the flyover
rally(e)    left side: the cast rally road (limits in rally.py), rock faces under the decks, boulders along the road
skyline(e)  printed night skyline behind the city half
No traffic lights on purpose: next to a driver's road a red or green light would read as a race signal. Shop signs say what the shop is; no brands."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font = lambda z: ImageFont.truetype(FB, int(z), layout_engine=ImageFont.Layout.BASIC)
SHOPS = ["קפה"[::-1], "CAFE", "פלאפל"[::-1], "GARAGE", "מאפייה"[::-1], "RECORDS", "קיוסק"[::-1], "RAMEN", "צמיגים"[::-1], "BAR", "פיצה"[::-1], "24 / 7"]


def grain(nt, colour, scale, lo, hi, bump=0., fine=0.):
    """Multiply a colour by soft noise (large, low contrast: cheap in the car's JPEG) and add a little bump."""
    N, L = nt.nodes.new, nt.links.new; B = nt.nodes["Principled BSDF"]; tc = N("ShaderNodeTexCoord"); no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = .62; L(tc.outputs["Object"], no.inputs["Vector"])
    mr = N("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .32; mr.inputs["From Max"].default_value = .68; mr.inputs["To Min"].default_value = lo; mr.inputs["To Max"].default_value = hi; L(no.outputs["Fac"], mr.inputs["Value"])
    mu = N("ShaderNodeVectorMath"); mu.operation = "SCALE"; L(colour, mu.inputs[0]); L(mr.outputs[0], mu.inputs["Scale"]); L(mu.outputs[0], B.inputs["Base Color"])
    if bump: b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = .0015; L(no.outputs["Fac"], b.inputs["Height"]); L(b.outputs["Normal"], B.inputs["Normal"])


def gravel(nt, relief, scale=520, con=.25):
    """Fine cast stones: speckle and bump at 1-3 mm. Fades out at the camera's own resolution a few car lengths ahead."""
    N, L = nt.nodes.new, nt.links.new; B = nt.nodes["Principled BSDF"]; tc = N("ShaderNodeTexCoord"); vo = N("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale; L(tc.outputs["Object"], vo.inputs["Vector"]); src = B.inputs["Base Color"].links[0].from_socket
    hs = N("ShaderNodeSeparateColor"); L(vo.outputs["Color"], hs.inputs[0]); mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - con; mr.inputs["To Max"].default_value = 1 + con; L(hs.outputs[0], mr.inputs["Value"]); mu = N("ShaderNodeVectorMath"); mu.operation = "SCALE"; L(src, mu.inputs[0]); L(mr.outputs[0], mu.inputs["Scale"]); L(mu.outputs[0], B.inputs["Base Color"])
    b0 = B.inputs["Normal"].links[0].from_socket; b = N("ShaderNodeBump"); b.invert = True; b.inputs["Strength"].default_value = .9; b.inputs["Distance"].default_value = relief / 1000; L(vo.outputs["Distance"], b.inputs["Height"]); L(b0, b.inputs["Normal"]); L(b.outputs["Normal"], B.inputs["Normal"])


def paving(e):
    m = e["mat"]("paving", (1, 1, 1), 0, .8); nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; tc = N("ShaderNodeTexCoord"); br = N("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1; br.inputs["Brick Width"].default_value = .024; br.inputs["Row Height"].default_value = .012; br.inputs["Mortar Size"].default_value = .0006
    for k, h in (("Color1", "#5a5d62"), ("Color2", "#515459"), ("Mortar", "#3d4045")): br.inputs[k].default_value = (*e["srgb"](h), 1)
    L(tc.outputs["Object"], br.inputs["Vector"]); grain(nt, br.outputs["Color"], 9, .82, 1.15); return m


# ------------------------------------------------------------------------------------------------ desert
def rally(e):
    T, mesh, mat, srgb, NR, TN, RZ, pt = (e[k] for k in ("T", "mesh", "mat", "srgb", "NR", "TN", "RZ", "pt")); RY = e["RY"]; W2 = T.TW / 2; rng = np.random.default_rng(21); n_ = len(T.C); KS = e["KS"]
    MATURE = e["MATURE"]; m = mat("rally_road", (1, 1, 1), 0, .95); vc = m.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; grain(m.node_tree, vc.outputs[0], 60, .78, 1.22, .5); gravel(m.node_tree, RY.RELIEF, *((1100, .13) if MATURE else ()))
    base, rut, side, tar = (np.array(srgb(h)) for h in ("#5b4a38", "#3b2f25", "#75624a", "#3c4046")) if not MATURE else (np.array(srgb(h)) for h in ("#62564a", "#3c332b", "#786a58", "#3c4046")); E = np.linspace(-W2, W2, 65); k = len(E); BL = 34      # BL samples of mixed surface at each end
    smooth = lambda a, w: np.convolve(np.r_[a[-w:], a, a[:w]], np.ones(2 * w + 1) / (2 * w + 1), "valid"); ln_all = np.clip(smooth(KS, 90) / 1.5e-3, -1, 1) * 62
    stones = [mat("paint_stone%d" % q, srgb(h), 0, .9) for q, h in enumerate(("#c4b596" if MATURE else "#d9ccb2", "#94816a", "#463a2e"))]; SV, SF = [[], [], []], [[], [], []]; cn = [0, 0, 0]
    def flat(i, e_, r, c, dz):                                          # one cast stone, flush: an irregular flat chip
        q = int(rng.integers(5, 8)); a = np.sort(rng.uniform(0, 2 * math.pi, q)); p = np.r_[T.C[i] + e_ * NR[i] + rng.uniform(-5, 5) * TN[i], T.Z[i] + RZ[i] + dz]; sl = (T.Z[(i + 1) % n_] - T.Z[i - 1]) / 20.04
        o = np.c_[np.cos(a) * r, np.sin(a) * r * rng.uniform(.6, 1)]; SV[c].append(np.c_[p[0] + o[:, 0], p[1] + o[:, 1], p[2] + sl * (o @ TN[i])]); SF[c].append(tuple(range(cn[c], cn[c] + q))); cn[c] += q
    for a, b in RY.SEG:
        r = np.arange(a, b + 2) % n_; n = len(r); s = T.s[r]; v = np.concatenate([np.c_[T.C[r] + e_ * NR[r], T.Z[r] + RZ[r] + (1.0 if e_ else 1.0)] for e_ in E]); col = []; end = np.minimum(np.arange(n), np.arange(n)[::-1]); wob = np.interp(np.arange(n), np.arange(0, n + 40, 40), rng.uniform(-1, 1, len(np.arange(0, n + 40, 40))))
        def patchy():                                                       # soft 2D noise, 0..1, along x across: where the gravel has spread over the asphalt
            z = np.zeros((k, n))
            for st, am in ((14, .5), (6, .3), (2, .2)):
                g_ = rng.uniform(0, 1, (k // st + 3, n // st + 3)); u, w_ = np.arange(k) / st, np.arange(n) / st; i0, j0 = u.astype(int), w_.astype(int); fu, fw = (u - i0)[:, None], (w_ - j0)[None]
                z += am * ((g_[i0][:, j0] * (1 - fw) + g_[i0][:, j0 + 1] * fw) * (1 - fu) + (g_[i0 + 1][:, j0] * (1 - fw) + g_[i0 + 1][:, j0 + 1] * fw) * fu)
            return z
        jag = patchy()
        for j, e_ in enumerate(E):
            w = np.zeros(n)
            for c0, wd, am in ((0, 13, 1), (-31, 9, .55), (27, 8, .45)):                    # three braided pairs of wheel tracks, the main one on the racing line
                for q in (-19, 19): w = np.maximum(w, am * np.exp(-((e_ - ln_all[r] - c0 - q - 9 * wob) / wd) ** 2))
            sh = np.clip((abs(e_ - .45 * ln_all[r]) - 78) / 60, 0, 1); c = base * (1 - sh[:, None]) + side * sh[:, None]; c = c * (1 - .8 * w[:, None]) + rut * .8 * w[:, None]
            mix = np.clip((end - 1 - 26 * (jag[j] - .18)) / 6, 0, 1)[:, None]; col.append(tar * (1 - mix) + c * mix)                       # asphalt breaks up into gravel, no straight joint
        mesh("road_rally", v, [(q * n + i, q * n + i + 1, (q + 1) * n + i + 1, (q + 1) * n + i) for q in range(k - 1) for i in range(n - 1)], m, True, np.concatenate(col))
        for i in range(a + 6, b - 6):
            for sg in (-1, 1):
                if rng.random() < .80: flat(i, sg * (W2 - 7 + rng.uniform(-2.5, 2.5)), rng.uniform(3.2, 6.2), 0, 1.35)                # pale stones: the edge the driver steers by
                if rng.random() < .9: flat(i, sg * (W2 - 14 - 34 * rng.beta(1, 2.4)), rng.uniform(1.0, 2.6), int(rng.integers(0, 3)), 1.3)
    for c in range(3): mesh("paint_stones", np.concatenate(SV[c]), SF[c], stones[c])
    sh_ = mat("shoulder", srgb("#75624a"), 0, .95)
    for sg in (-1, 1): e["ribbon"]("paint_shoulder", e["STAGE"] & (T.Z > 11), [(sg * W2, .6), (sg * (W2 + 21), -.4)], sh_)      # the deck rim takes the colour of the road
    # ---- real boulders outside the lane: W2+13 .. W2+30 on the ground floor (inside of the lap only; the outside has the rail)
    V, F, o = [[], []], [[], []], [0, 0]; ph = (1 + 5 ** .5) / 2; ic = np.array([(-1, ph, 0), (1, ph, 0), (-1, -ph, 0), (1, -ph, 0), (0, -1, ph), (0, 1, ph), (0, -1, -ph), (0, 1, -ph), (ph, 0, -1), (ph, 0, 1), (-ph, 0, -1), (-ph, 0, 1)]) / 1.9
    fc = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    pit = T.PIT["path"]; posts = np.array([u[q] for u in e["U"] for q in "ab"]); G = T.C[T.Z < 70]
    for i in np.where(e["STAGE"] & (T.Z < 1))[0]:
        for sg in (-1, 1):
            if rng.random() > .62: continue
            R = rng.uniform(2.5, 9) * (1.5 if rng.random() < .08 else 1); p = T.C[i] + sg * (W2 + 13 + R * 1.15 + rng.exponential(5)) * NR[i]
            if not (8 < p[0] < 5990 and 8 < p[1] < 2492) or np.hypot(*(G[::4] - p).T).min() < W2 + 11 + R or np.hypot(*(pit[::4] - p).T).min() < 90 or np.hypot(*(posts - p).T).min() < 12 + R: continue
            c = int(rng.random() < .4); V[c].append(ic * rng.uniform(.75, 1.25, (12, 1)) * [R, R * rng.uniform(.7, 1.1), R * .75] + [*p, R * .3]); F[c] += [tuple(np.array(f) + o[c]) for f in fc]; o[c] += 12
    for c, h in enumerate(("#a08c70", "#7f6c55")): mesh("dr_boulder", np.concatenate(V[c]), F[c], mat("boulder%d" % c, srgb(h), 0, .95))
    # ---- rock faces hung on the deck edges. Only where the lane below keeps 95 mm; scene.py checks every vertex against the car space
    rk = mat("cliff", (1, 1, 1), 0, .95); vc = rk.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; grain(rk.node_tree, vc.outputs[0], 55, .72, 1.2, 1.0); low = T.Z < 180; cc = [np.array(srgb(h)) for h in ("#a08a6b", "#8a7459", "#74604a", "#8d775b", "#6b5844", "#5a4a3a")]
    board = {1: np.zeros(n_, bool), -1: np.zeros(n_, bool)}                  # no rock where a sponsor board is fixed to the deck edge
    for sl in json.load(open(os.path.join(e["HERE"], "..", "broadcast", "ads.json")))["slots"]:
        if "toward" not in sl: continue
        ix = np.arange(*sl["track"]) if "track" in sl else np.where((T.Z > 249) & (T.C[:, 0] > sl["track_x"][0]) & (T.C[:, 0] < sl["track_x"][1]) & (T.C[:, 1] < 700))[0]
        board[1 if (NR[ix] @ (np.array(sl["toward"]) - T.C[ix].mean(0))).mean() > 0 else -1][ix] = True
    for a, b in RY.SEG:
        j0 = np.arange(a, b + 1); j0 = j0[T.Z[j0] > 11]
        for sg in (-1, 1):
            j = j0[::2]; L_ = len(j); nz = lambda st, amp: np.interp(np.arange(L_), np.arange(0, L_ + st, st), rng.uniform(0, 1, len(np.arange(0, L_ + st, st)))) * amp; o0 = T.C[j] + sg * (W2 + 21) * NR[j]
            lane = np.array([max([T.Z[low][d_] for d_ in np.where(np.hypot(*(T.C[low] - p_).T) < W2 + 60)[0]] + [-999]) for p_ in o0]); dep = np.minimum(15 + nz(14, 26) + nz(4, 14) + nz(1, 5), T.Z[j] - np.maximum(lane + 95, 1)); dep *= np.clip(.3 + np.minimum(np.arange(L_), np.arange(L_)[::-1]) / 14, 0, 1); dep = np.maximum(dep, np.minimum(11, T.Z[j] - 1)); sign_ = board[sg][j]; dep = np.where(sign_, 11, dep)
            O = [np.full(L_, -.0), 5 + nz(3, 5), 9 + nz(5, 9) + nz(1, 3), 6 + nz(4, 9), 8 + nz(4, 10), nz(3, 8), np.full(L_, -14.)]; O = O[:1] + [np.where(sign_, 0, o_) for o_ in O[1:]]; Zz = [-.6, -2.5, -.24, -.42, -.62, -.84, -1.]
            P = [np.c_[o0 + sg * o_[:, None] * NR[j], T.Z[j] + (z_ if z_ < -1.01 or q == 0 else z_ * dep)] for q, (o_, z_) in enumerate(zip(O, Zz))]; col = np.concatenate([np.tile(cc[min(q, 5)], (L_, 1)) * (.86 + nz(3, .28))[:, None] for q in range(7)])
            mesh("terrain_cliff", np.concatenate(P), [(q * L_ + i, q * L_ + i + 1, (q + 1) * L_ + i + 1, (q + 1) * L_ + i) for q in range(6) for i in range(L_ - 1) if j[i + 1] - j[i] < 5], rk, False, col)


# ------------------------------------------------------------------------------------------------ city
def tex(e, name, im, em=None, estr=1.0, rough=.8):
    bpy = e["bpy"]; p = os.path.join(e["OUT"], "art"); os.makedirs(p, exist_ok=True); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; B = nt.nodes["Principled BSDF"]; B.inputs["Roughness"].default_value = rough
    for i_, key in ((im, "Base Color"), (em, "Emission Color")):
        if i_ is None: continue
        f = os.path.join(p, f"{name}_{key[:2]}_{os.getpid()}.png"); i_.save(f); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f); nt.links.new(t.outputs[0], B.inputs[key])
    if em is not None: B.inputs["Emission Strength"].default_value = estr
    return m


def facade(rng, w, floors, wall, shop, K=3):
    """Front of w mm x floors*70 mm. Returns (colour, light) images; K px per mm."""
    H = floors * 70; im = Image.new("RGB", (int(w * K), H * K), wall); em = Image.new("RGB", im.size, 0); d, l = ImageDraw.Draw(im), ImageDraw.Draw(em); bays = max(1, round(w / 62)); bw = w / bays; shade = lambda c, f: tuple(int(min(255, q * f)) for q in c)
    R = lambda D, x0, y0, x1, y1, c: D.rectangle((x0 * K, y0 * K, x1 * K, y1 * K), fill=c); warm = [(255, 196, 120), (255, 214, 158), (255, 178, 96), (214, 226, 255), (255, 206, 140)]
    for _ in range(60): x, y = rng.uniform(0, w), rng.uniform(0, H); R(d, x, y, x + rng.uniform(8, 60), y + rng.uniform(2, 14), shade(wall, rng.uniform(.95, 1.05)))
    for f in range(floors):
        y0 = H - (f + 1) * 70
        if f: R(d, 0, y0 + 67, w, y0 + 70, shade(wall, .78))
        for b in range(bays):
            x0 = b * bw; cx = x0 + bw / 2
            if f == 0 and shop:
                c = warm[int(rng.integers(5))]; dim = rng.uniform(.55, 1); R(d, x0 + 4, y0 + 22, x0 + bw - 4, y0 + 66, (24, 26, 30)); g = shade(c, dim * .8); R(l, x0 + 6, y0 + 24, x0 + bw - 6, y0 + 62, g); R(d, x0 + 6, y0 + 24, x0 + bw - 6, y0 + 62, shade(c, .5))
                for q in range(int(rng.integers(3, 7))): xx, hh = rng.uniform(x0 + 8, x0 + bw - 14), rng.uniform(6, 22); [R(D, xx, y0 + 62 - hh, xx + rng.uniform(4, 9), y0 + 62, shade(c, .16)) for D in (l,)]
                for D in (d, l): R(D, cx - .8, y0 + 24, cx + .8, y0 + 62, (12, 12, 14))
                continue
            ww, wh = min(36, bw * .62), 40; x1, y1 = cx - ww / 2, y0 + 12; R(d, x1 - 2, y1 - 2, x1 + ww + 2, y1 + wh + 2, shade(wall, .62)); lit = rng.random() < .46
            if lit:
                c = shade(warm[int(rng.integers(5))], rng.uniform(.3, .85)); R(l, x1, y1, x1 + ww, y1 + wh, c); R(d, x1, y1, x1 + ww, y1 + wh, shade(c, .5)); z = rng.random()
                if z < .35: R(l, x1, y1, x1 + ww * .32, y1 + wh, shade(c, .45))
                elif z < .5: a = x1 + rng.uniform(6, ww - 12); R(l, a, y1 + 16, a + 7, y1 + wh, shade(c, .12)); l.ellipse(((a) * K, (y1 + 9) * K, (a + 7) * K, (y1 + 17) * K), fill=shade(c, .12))
            else: R(d, x1, y1, x1 + ww, y1 + wh, (20, 25, 34)); R(d, x1 + 2, y1 + 2, x1 + ww * .45, y1 + wh * .4, (30, 38, 52))
            if rng.random() < .4: q = wh * rng.uniform(.2, .75); R(d, x1, y1, x1 + ww, y1 + q, shade(wall, .9)); R(l, x1, y1, x1 + ww, y1 + q, 0)
            for D in (d, l): R(D, cx - .7, y1, cx + .7, y1 + wh, (14, 15, 18))
    return im, em


def city(e):
    bpy, T, mesh, mat, srgb, NR, TN, OUT = (e[k] for k in ("bpy", "T", "mesh", "mat", "srgb", "NR", "TN", "OUT")); W2 = T.TW / 2; rng = np.random.default_rng(43); C_ = e["C_"]; A = e["Acc"](); ribbon = e["ribbon"]; STAGE = e["STAGE"]; white = e["white"]; N = len(T.C); XS = e["RY"].SPLIT_X
    for k, h in dict(kerb="#a7a9ac", pole="#22252a", trunk="#4a3a2c", leaf="#2f4a33", leafb="#3d5a3a", roof="#33363b", boiler="#c9ccd1", bench="#7a5a3c", road="#3c4046", patch="#33363b").items(): C_[k] = mat("ct_" + k, srgb(h), 0, .8)
    C_["lamp"] = mat("ct_lamp", srgb("#ffd9a0"), 0, .4, emit=srgb("#ffc070"), estr=9)
    ads = e["slot_"]; cams = [c for c in T.CAMS if c[3] < 1000]; posts = np.array([u[q] for u in e["U"] for q in "ab"]); LOW = T.C[T.Z < 95][::4]; RZs = T.C[T.Z > 1][::4], T.Z[T.Z > 1][::4]; pit = T.PIT["path"][::4]
    # what the city must keep clear of: lanes, pit, deck posts, cameras, ground logos; and how high it may be there (deck above, sight line of the camera that sells a logo)
    cam_ = {c[0]: np.array(c[1:4], float) for c in T.CAMS}; rays = []
    for cid, sid in (("C2", "T_infield_E"), ("C2", "S2_end")):
        sl = ads[sid]; a = math.radians(sl["rot"]); w2, h2 = sl["size"][0] / 2, sl["size"][1] / 2
        for u in np.linspace(-1, 1, 7):
            for v in (-1, 0, 1): rays.append((cam_[cid], np.array([sl["c"][0] + u * w2 * math.cos(a) - v * h2 * math.sin(a), sl["c"][1] + u * w2 * math.sin(a) + v * h2 * math.cos(a)])))
    grounds = [(s["c"], s["size"] if s["rot"] in (0, 180) else s["size"][::-1]) for s in e["GROUND"]]
    def room(P, h, lane=22):
        """Free height over footprint points P (n x 2); 0 = not free."""
        P = np.atleast_2d(P); q = lambda A_: np.hypot(P[:, None, 0] - A_[None, :, 0], P[:, None, 1] - A_[None, :, 1])
        if P[:, 0].max() > 5990 or P[:, 1].min() < 10 or P[:, 1].max() > 2490 or q(LOW).min() < W2 + lane or q(pit).min() < 90 or q(posts).min() < 15 or q(np.array([c[1:3] for c in cams])).min() < 40: return 0
        for c, sz in grounds:
            if ((np.abs(P[:, 0] - c[0]) < sz[0] / 2 + 12) & (np.abs(P[:, 1] - c[1]) < sz[1] / 2 + 12)).any(): return 0
        dd = q(RZs[0]); ov = dd < W2 + 30; h = min([h] + ([float((np.broadcast_to(RZs[1], dd.shape)[ov]).min()) - 45] if ov.any() else []))
        for s_, g_ in rays:
            v = g_ - s_[:2]; t = np.clip(((P - s_[:2]) @ v) / (v @ v), 0, 1); near = np.hypot(*(P - s_[:2] - t[:, None] * v).T) < 26
            if near.any(): h = min(h, float((s_[2] * (1 - t[near])).min()) - 6)
        return max(0, h)
    if e["MATURE"]: rays.clear()
    # ---- pavements: kerb stone and slabs along the ground-floor street, stopping at the pit lane and where another lane is near
    pv = paving(e); gs = np.where(~STAGE & (T.Z < 1))[0]
    def strip(name, ii, e0, e1, z, m, face=True):
        for r in np.split(ii, np.where(np.diff(ii) > 1)[0] + 1):
            if len(r) < 4: continue
            n = len(r); a, b = T.C[r] + e0[:, None][np.isin(ii, r)] * NR[r], T.C[r] + e1[:, None][np.isin(ii, r)] * NR[r]; v = np.r_[np.c_[a, np.zeros(n)], np.c_[a, np.full(n, z)], np.c_[b, np.full(n, z)]]
            mesh(name, v, [(k * n + q, k * n + q + 1, (k + 1) * n + q + 1, (k + 1) * n + q) for k in range(2) for q in range(n - 1)], m)
    for sg in (-1, 1):
        ok, wd = [], []
        for i in gs:
            w = 0
            for w_ in (14, 24, 36, 50):
                p = T.C[i] + sg * (W2 + 10 + w_) * NR[i]
                if not (2 < p[0] < 5998 and 2 < p[1] < 2498) or np.hypot(*(pit - p).T).min() < 66 or np.hypot(*(LOW - p).T).min() < W2 + 9 + w_ * .9: break
                w = w_
            if w: ok.append(i); wd.append(w)
        ok, wd = np.array(ok), np.convolve(np.pad(np.array(wd, float), 6, mode="edge"), np.ones(13) / 13, "valid"); one = np.ones(len(ok)) * sg
        strip("dr_kerb", ok, one * (W2 + 10), one * (W2 + 14.5), 4.2, C_["kerb"]); strip("dr_pave", ok, one * (W2 + 14.5), sg * (W2 + 10 + wd), 3.8, pv)
    # ---- street paint: zebra crossings, stop lines, manholes. All flat
    def rect(i, e_, a, w, h, m, dz=1.7): p = T.C[i] + e_ * NR[i] + a * TN[i]; e["box"]("paint_street", (*p, T.Z[i] + dz), (w, h, .3), m, math.atan2(TN[i][1], TN[i][0]))
    at = lambda x, y, u: int(np.argmin(np.hypot(T.C[:, 0] - x, T.C[:, 1] - y) + 1e6 * ((T.Z > 200) != u)))
    for x, y in ((4480, 250), (5700, 1250), (4350, 2260), (3440, 1300)):
        i = at(x, y, False)
        for q in range(9): rect(i, -W2 + 26 + q * (T.TW - 52) / 8, 0, 62, 15, white)
        rect(i, W2 / 2 - 4, -58, 7, W2 - 24, white); rect(i, -W2 / 2 + 4, -58, 7, W2 - 24, white)
    for x, y, u in ((3950, 300, False), (5300, 330, False), (5250, 2170, False), (3700, 1950, False), (4700, 400, True), (5600, 1700, True), (4500, 2050, True)):
        i = at(x, y, u)
        p = T.C[(i + 14) % N] - 78 * NR[i]; a = np.arange(20) / 20 * 2 * math.pi; mesh("paint_manhole", [(*p, T.Z[i] + 1.6)] + [(p[0] + 8 * math.cos(q), p[1] + 8 * math.sin(q), T.Z[i] + 1.6) for q in a], [(0, 1 + q, 1 + (q + 1) % 20) for q in range(20)], C_["roof"])
    if e["MATURE"]: import mature; mature.city(e, room, A, C_, e["plant"]); A.done("city"); return
    # ---- buildings
    walls = [(196, 188, 174), (150, 142, 132), (118, 84, 68), (92, 99, 108), (178, 160, 134), (70, 74, 82)]; sn = [0]
    def bld(x, y, w, d, fl, shop=True, rot=0., z0=0, free=False, balc=True, only=None):
        P = np.array([[x + a * w / 2, y + b * d / 2] for a in np.linspace(-1, 1, 7) for b in np.linspace(-1, 1, 7)]); fr = 9999 if free else room(P, fl * 70 + 30); fl = min(fl, int((fr - 22) // 70))
        if fl < 1: print("@no room for building", x, y, round(fr)); return
        c = walls[sn[0] % 6]; sn[0] += 1; h = fl * 70; nm = "bld%d" % sn[0]; A.box((x, y, z0 + h + 1), (w - 1, d - 1, 2), "roof")
        for k, (nx, ny, ww) in enumerate(((0, -1, w), (1, 0, d), (0, 1, w), (-1, 0, d))):
            if only is not None and k not in only: continue
            im, em = facade(rng, ww, fl, c, shop); m = tex(e, f"{nm}_{k}", im, em, .85); q = np.array([x + nx * w / 2, y + ny * d / 2]); r = np.array([-ny, nx]) * ww / 2
            o = mesh("dr_bld", [(*(q - r), z0), (*(q + r), z0), (*(q + r), z0 + h), (*(q - r), z0 + h)], [(0, 1, 2, 3)], m); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
            bays = max(1, round(ww / 62)); bw = ww / bays; ang = math.atan2(r[1], r[0]); n2 = np.array([nx, ny])
            for a_ in (-1, 1): A.box((*(q + a_ * r - n2 * 1), z0 + h + 5), (4, 4, 10), "roof")
            A.box((*(q - n2 * 1.5), z0 + h + 5), (ww, 3, 10), "kerb", ang)
            if balc:
                for f in range(1, fl):
                    for b in range(bays):
                        if (b + k + sn[0]) % 2 == 0: continue
                        p = q + (2 * (b + .5) / bays - 1) * r + n2 * 9; A.box((*p, z0 + f * 70 + 3), (bw * .8, 18, 2.5), "kerb", ang); A.box((*(p + n2 * 8.4), z0 + f * 70 + 12), (bw * .8, 1.2, 16), "glass", ang)
                    if rng.random() < .7: p = q + rng.uniform(-.85, .85) * r + n2 * 4; A.box((*p, z0 + f * 70 + 56), (15, 7, 10), "boiler", ang)
            if shop and k in (0, 2) or (shop and only is None and rng.random() < .5):
                t = SHOPS[int(rng.integers(len(SHOPS)))]; col = [(255, 190, 90), (90, 220, 255), (255, 90, 120), (255, 255, 255), (150, 255, 170)][int(rng.integers(5))]; sw = min(ww * .8, 130); im = Image.new("RGB", (int(sw * 8), 128), (14, 15, 18)); dr = ImageDraw.Draw(im); dr.text((im.size[0] / 2, 64), t, font=font(84), fill=col, anchor="mm")
                p = q + n2 * 4.5; mm = tex(e, f"{nm}_s{k}", im, im, 1.6); r2 = r / (ww / 2) * sw / 2; zc = z0 + 60; o = mesh("dr_shop", [(*(p + n2 * 1.2 - r2), zc - 8), (*(p + n2 * 1.2 + r2), zc - 8), (*(p + n2 * 1.2 + r2), zc + 8), (*(p + n2 * 1.2 - r2), zc + 8)], [(0, 1, 2, 3)], mm); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel()); A.box((*(p - n2 * 1.5), zc), (sw + 3, 5, 19), "pole", ang)
                A.box((*(q + n2 * 10), z0 + 49), (ww * .92, 20, 1.5), ["red", "navy", "pole"][int(rng.integers(3))], ang)
        for _ in range(int(max(1, w * d // 14000))):                                   # flat roof: solar boilers and a stair head, as on every roof here
            x1, y1 = x + rng.uniform(-.32, .32) * w, y + rng.uniform(-.32, .32) * d; A.tube((x1 - 13, y1, z0 + h + 17), (x1 + 13, y1, z0 + h + 17), 6, 6, "boiler", 10); A.box((x1, y1 - 12, z0 + h + 9), (26, 18, 1.5), "navy"); [A.tube((x1 + s_, y1, z0 + h), (x1 + s_, y1, z0 + h + 14), 1, 1, "pole", 5) for s_ in (-10, 10)]
        used.append((x, y, max(w, d) / 2 + 20)); return fl
    used = []; lowcam = [(np.array(c[1:3], float), np.array(c[4][:2], float)) for c in T.CAMS if c[0] in ("C3", "C4", "C9")]
    def inview(p):                                                       # nobody and no lamp in front of the low race cameras
        for a, b in lowcam:
            v = (b - a) / np.linalg.norm(b - a); q = np.asarray(p) - a; r = np.hypot(*q)
            if r < 90 or (r < 1500 and q @ v > r * math.cos(math.radians(38))): return True
        return False
    for b in ((4560, 1215, 190, 150, 3), (4560, 1420, 190, 170, 3), (4600, 800, 250, 130, 3), (4700, 1655, 200, 150, 3), (4860, 640, 170, 110, 2), (5190, 640, 180, 110, 2), (5330, 1010, 150, 190, 2), (5330, 1330, 150, 210, 2), (5280, 1680, 170, 170, 2), (4170, 1330, 130, 90, 2), (5030, 1980, 180, 60, 2)): bld(*b)
    x = 3170; k = 0                                                       # the back row stands behind the table; the billboards hang on its walls
    while x < 5960:
        w = float(rng.choice([250, 300, 340])); fl = [7, 9, 6, 10, 8, 7, 11, 6, 9, 8][k % 10]; bld(x + w / 2, 2625, w - 6, 120, fl, True, z0=-10, free=True, only=(0, 1, 3)); x += w; k += 1
    A.box((4570, 2535, -5.8), (2860, 70, 10), "kerb")
    # ---- street lamps, street trees, parked cars, people
    def lamp(p, toward, z=0, h=150):
        d = np.asarray(toward, float); d /= np.linalg.norm(d); A.tube((*p, z), (*p, z + h), 2.6, 1.7, "pole", 8); q = np.asarray(p) + d * 26; A.tube((*p, z + h), (*q, z + h + 5), 1.6, 1.3, "pole", 6); A.box((*(q + d * 5), z + h + 5), (20, 8, 3), "pole", math.atan2(d[1], d[0])); A.box((*(q + d * 5), z + h + 3), (17, 6, 1.2), "lamp", math.atan2(d[1], d[0]))
    nl = 0
    for i in np.where(~STAGE)[0][::44]:
        sg = -1 if (i // 44) % 2 else 1
        for sg in (sg, -sg):
            if T.Z[i] > 11: p = T.C[i] + sg * (W2 + 16) * NR[i]; lamp(p, -sg * NR[i], T.Z[i] - 8, 120); nl += 1; break      # flyover lamps stand on the deck edge, outside the rail
            p = T.C[i] + sg * (W2 + 24) * NR[i]
            if room(p, 200, 13) >= 170 and not inview(p): lamp(p, -sg * NR[i]); used.append((*p, 14)); nl += 1; break
    PC = [mat("ct_paint%d" % q, srgb(h), .3, .25, coat=1.0) for q, h in enumerate(("#1c2a44", "#7c1620", "#c9ccd1", "#2b2e33", "#9c8a5f", "#23413a"))]; gls = mat("ct_carglass", srgb("#0b0e13"), 0, .06, coat=.6)
    def parked(x, y, rot, c, kind):
        """A generic parked car, 104 x 42 x 34 mm: lofted body, dark glass, four wheels. No real model, no badge."""
        ca, sa = math.cos(rot), math.sin(rot); W = lambda v: np.c_[x + v[:, 0] * ca - v[:, 1] * sa, y + v[:, 0] * sa + v[:, 1] * ca, v[:, 2] + 4]
        side = [(-52, 6), (-52, 15), (-48, 19), (-26 if kind else -30, 20.5), (30 if not kind else 44, 21.5), (50, 20), (52, 14), (51, 5)] ; hw = lambda s: 21 - 3.2 * (abs(s) / 52) ** 4
        def loft(prof, wf, top=0): n = len(prof); v = np.array([(s, sg * wf(s, z), z) for sg in (-1, 1) for s, z in prof]); return v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(q, (q + 1) % n, n + (q + 1) % n, n + q) for q in range(n)]
        v, f = loft(side, lambda s, z: hw(s) - (1.2 if z > 18 or z < 7 else 0)); mesh("dr_car", W(v), f, PC[c])
        cab = [(-24, 20), (-8, 32), (18 if not kind else 40, 32.5), (34 if not kind else 48, 21)]; v, f = loft(cab, lambda s, z: 19 - (z - 20) * .42); mesh("dr_car", W(v), f, gls)
        rf = [(-7, 32.2), (17.5 if not kind else 39.5, 32.8), (16.5 if not kind else 38.5, 34), (-6, 33.6)]; v, f = loft(rf, lambda s, z: 13.6); mesh("dr_car", W(v), f, PC[c])
        for s_ in (-33, 32):
            for sg in (-1, 1): a, b = W(np.array([(s_, sg * 15., 3.8), (s_, sg * 20.6, 3.8)], float)); A.tube(a, b, 7.8, 7.8, "rubber", 16); A.tube(b, b + (b - a) * .06, 4.8, 4.4, "boiler", 10)
        used.append((x, y, 60))
    spots = [(4290, 1060, 1.57), (4420, 1180, 1.57), (4420, 1300, 1.57), (4425, 1440, 1.57), (4690, 1180, 1.57), (4700, 1330, 1.57), (4830, 780, 0), (5130, 780, 0), (5000, 780, 0), (5210, 1180, 1.57), (5212, 1330, 1.57), (4830, 1530, 1.3), (5205, 1000, 1.57), (4750, 1000, .0), (4010, 1830, 0), (3260, 690, 0), (5120, 1700, 1.57), (5120, 1830, 1.57), (4760, 1500, 0)]; nc = 0
    for k, (x, y, r_) in enumerate(spots):
        P = np.array([[x + a * 56 * math.cos(r_) - b * 24 * math.sin(r_), y + a * 56 * math.sin(r_) + b * 24 * math.cos(r_)] for a in np.linspace(-1, 1, 5) for b in (-1, 0, 1)])
        if room(P, 60) >= 40 and all(max(abs(x - u[0]), abs(y - u[1])) > 24 + (u[2] - 20) * .8 for u in used if u[2] > 60): parked(x, y, r_ + (math.pi if k % 3 == 0 else 0), k % 6, k % 2); nc += 1
        else: print("@no room for car", x, y)
    import trimesh
    nt_ = hid = 0
    for _ in range(4000):
        if nt_ >= 26: break
        x, y = rng.uniform(3080, 5960), rng.uniform(300, 2480); h = rng.uniform(85, 130)
        if room([[x + a, y + b] for a in (-20, 0, 20) for b in (-20, 0, 20)], 200) < h + 20 or any(math.hypot(x - u[0], y - u[1]) < u[2] + 32 for u in used): continue
        used.append((x, y, 30)); nt_ += 1; show = not inview((x, y)); hid = hid + (not show)                    # a tree in front of a low race camera is left out
        if show: A.tube((x, y, 0), (x, y, h * .6), 3.4, 2.6, "trunk", 7); A.box((x, y, 4.4), (26, 26, 1.5), "kerb")
        for q in range(4):
            s = trimesh.creation.icosphere(subdivisions=2, radius=1); tv = s.vertices * (1 + rng.uniform(-.12, .12, (len(s.vertices), 1))) * h * rng.uniform(.19, .27) + [x + rng.uniform(-13, 13), y + rng.uniform(-13, 13), h * rng.uniform(.62, .86)]
            if show: mesh("dr_tree", tv, s.faces, C_["leaf" if q % 2 else "leafb"])
    np_ = 0; shirts = ["grey", "white", "navy", "red", "dark", "orange", "tent"]
    for _ in range(9000):                                                # people stand on the pavement, behind the kerb, most of them by the street
        if np_ >= 170: break
        if rng.random() < .75: i = int(rng.choice(gs)); p = T.C[i] + rng.choice([-1, 1]) * (W2 + rng.uniform(26, 58)) * NR[i]
        else: p = np.array([rng.uniform(4300, 5450), rng.uniform(560, 1900)])
        if p[0] < XS + 60 or inview(p) or room(p, 100, 17) < 60 or any(math.hypot(p[0] - u[0], p[1] - u[1]) < u[2] * (1.05 if u[2] > 40 else .8) for u in used): continue
        A.person(*p, 3.8, shirts[int(rng.integers(7))], False, rng.random() < .12); used.append((*p, 9)); np_ += 1
    # ---- road signs where the surface changes: what is ahead, in three languages of the road
    def sign(i, sd, txt, sub, bg):
        p = T.C[i] + sd * (W2 + 17) * NR[i]; z = T.Z[i] - (8 if T.Z[i] > 11 else 0); w, h = 104, 44; im = Image.new("RGB", (w * 10, h * 10), bg); d = ImageDraw.Draw(im); d.rounded_rectangle((12, 12, w * 10 - 13, h * 10 - 13), 36, outline="white", width=9); d.text((w * 5, 160), txt, font=font(170), fill="white", anchor="mm"); d.text((w * 5, 330), sub, font=font(104), fill="white", anchor="mm")
        m = tex(e, "rs%d_%d" % (i, sd), im); out = p + sd * (w / 2 - 6) * NR[i]; c = np.r_[out - TN[i] * 1.6, z + 82]; r = np.r_[-NR[i], 0] * w / 2; u = np.array([0, 0, h / 2]); o = mesh("dr_rsign", [c - r - u, c + r - u, c + r + u, c - r + u], [(0, 1, 2, 3)], m); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
        A.box((*out, z + 82), (2, w, h), "pole", math.atan2(TN[i][1], TN[i][0])); A.tube((*p, z), (*p, z + 84), 2.2, 2.2, "pole", 8)
    (a0, a1), (b0, b1) = e["RY"].SEG; ng, cy = ("נגב"[::-1], "NEGEV"), ("העיר"[::-1], "CITY")
    for i, sd, t, bg in ((a0 - 30, 1, ng, "#7a4a1f"), (a1 - 30, -1, cy, "#1c5a3a"), (b0 - 30, -1, ng, "#7a4a1f"), (b1 - 30, 1, cy, "#1c5a3a")): sign(i % N, sd, *t, bg)
    A.done("city"); print("@city: lamps %d, cars %d, trees %d, people %d" % (nl, nc, nt_ - hid, np_), flush=True)


def skyline(e):
    """Two printed layers of towers behind the city half, windows lit; they fade out where the desert ridges begin."""
    rng = np.random.default_rng(9)
    for y, hh, c, lum, sd in ((2860, 1000, (24, 27, 42), .5, 1), (2740, 700, (15, 17, 26), .7, 2)):
        W, H = 4200, 1100; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); em = Image.new("RGB", (W, H), 0); d, l = ImageDraw.Draw(im), ImageDraw.Draw(em); x = 0
        while x < W:
            w = int(rng.uniform(90, 230)); h = int(hh * rng.uniform(.42, .95) * min(1, .25 + x / 900)); d.rectangle((x, H - h, x + w - 6, H), fill=(*c, 255)); t = rng.random()
            if t < .3: d.rectangle((x + w * .3, H - h - 40, x + w * .6, H - h), fill=(*c, 255))
            elif t < .45: d.line((x + w / 2, H - h - 80, x + w / 2, H - h), fill=(*c, 255), width=5)
            for yy in range(H - h + 16, H, 24):
                for xx in range(x + 10, x + w - 20, 19):
                    if rng.random() < .13: k = lum * rng.uniform(.25, .9); l.rectangle((xx, yy, xx + 9, yy + 11), fill=tuple(int(q * k) for q in ((255, 200, 130), (255, 224, 180), (190, 214, 255))[int(rng.integers(3))]))
            x += w
        m = tex(e, "skyline%d" % sd, im, em, .7, 1); nt = m.node_tree; t = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.outputs[0].links[0].to_socket.name == "Base Color"); nt.links.new(t.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"])
        o = e["mesh"]("skyline", [(2950, y, -90), (7150, y, -90), (7150, y, 1010), (2950, y, 1010)], [(0, 1, 2, 3)], m); q = o.data.uv_layers.new(name="uv"); q.data.foreach_set("uv", np.array([(0, 0), (1, 0), (1, 1), (0, 1)], "f").ravel())
