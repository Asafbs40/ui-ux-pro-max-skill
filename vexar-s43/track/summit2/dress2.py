# second half of scene2.py (same names): what stands on the ground
CX = [np.arange(q, min(q + 420, N), 2) for q in range(0, N, 420)]; CT = [cKDTree(C[q]) for q in CX]
def in_car_space(Q, rim=8.):
    Q = np.atleast_2d(Q); bad = np.zeros(len(Q), bool)
    for q, tr_ in zip(CX, CT):
        d, i = tr_.query(Q[:, :2]); j = q[i]; al = np.abs(((Q[:, :2] - C[j]) * TN[j]).sum(1)); bad |= (d - HW[j] < rim) & (al < 12) & (Q[:, 2] > Z[j] + 3) & (Q[:, 2] < Z[j] + 60)
    return bad
def room(x, y, w, d, rot=0., gap=22., n=7):
    """how high something with this footprint may be (0 = no room)"""
    a, b = np.meshgrid(np.linspace(-.5, .5, n) * w, np.linspace(-.5, .5, n) * d); c, s = math.cos(rot), math.sin(rot); px, py = x + a * c - b * s, y + a * s + b * c
    if px.min() < 12 or py.min() < 12 or px.max() > 5988 or py.max() > 2488: return 0
    i, j = np.round(py / g).astype(int), np.round(px / g).astype(int); return 0 if dl[i, j].min() < gap else float(cap[i, j].min())
USED = []
def taken(x, y, r): return any(abs(x - u[0]) < u[2] + r and abs(y - u[1]) < u[3] + r for u in USED)
L_, a_, _ = max(best['arch'], key=lambda q: q[0] - 900 * q[2] - 1.5 * abs(q[1] + q[0] / 2 - 24650)); print('@arch', L_, a_); arch(a_, a_ + L_, .21 * L_)(); L_, a_, _ = max(best['susp'], key=lambda q: q[0] - 900 * q[2] - 1.2 * abs(q[1] + q[0] / 2 - 28350)); print('@susp', L_, a_); suspension(a_, a_ + L_, 260, 215, 40)()


# ---- water
mat("water", "#dfeef2", .12, alpha=.55, coat=1.); mat("foam", "#f4f8f8", .7, alpha=.85); mat("pool", "#0f4a50", .03, coat=1.); mat("wet", "#5a2f20", .15)
ys = np.arange(1379, 1041, -3.); zs = np.array([hz(MX + 9 * math.sin(y / 23), y) for y in ys]); zs = np.minimum.accumulate(zs + 0.); wr = np.random.default_rng(9)
for j in range(26):      # thin sheets, one in front of the other; the streaks are in the material
    o = wr.normal(0, 9); w = wr.uniform(4, 11); lift = wr.uniform(1.2, 6); spread_ = 1 + .8 * ss(280 - zs, 0, 280); xs = MX + 9 * np.sin(ys / 23) + o * spread_ + gf(wr.normal(0, 1, len(ys)), 5) * 5; wid = w * spread_ * (1 + .3 * gf(wr.normal(0, 1, len(ys)), 4)); y0 = ys - lift; z_ = zs + lift * .6; v = np.r_[np.c_[xs - wid / 2, y0, z_], np.c_[xs + wid / 2, y0 - wr.uniform(-1, 1), z_ + .3]]; n = len(ys); mesh("water", v, [(a, a + 1, n + a + 1, n + a) for a in range(n - 1)], B["water" if j % 3 else "foam"], True)
th = np.linspace(0, 2 * math.pi, 73)[:-1]; pz = 9.; mesh("water_pool", [(POOL[0] + 1.18 * POOL[2] * math.cos(a), POOL[1] + 1.18 * POOL[3] * math.sin(a), pz) for a in th], [tuple(range(72))], B["pool"])
for _ in range(160): a = wr.uniform(0, math.pi); r = abs(wr.normal(0, 14)); A.tube((MX + r * math.cos(a) * 1.8, 1055 - r * math.sin(a) * .6, pz - 1), (MX + r * math.cos(a) * 1.8, 1055 - r * math.sin(a) * .6, pz + wr.uniform(.4, 3)), wr.uniform(1, 3.5), .6, "foam", 7)


# ---- people, stands, pit building
def person(p, yaw, sit=False):
    c, s = math.cos(yaw), math.sin(yaw); m = "cloth%d" % rng.integers(10); l = "cloth%d" % (3, 7, 2, 3)[rng.integers(4)]; q = lambda a, b, z: (p[0] + a * c - b * s, p[1] + a * s + b * c, p[2] + z); h = rng.uniform(.93, 1.06); t = 9 * h if sit else 17 * h
    if sit: A.box(q(4, 0, 6), (9, 7, 4), l, yaw); A.box(q(8, 0, 2), (3, 7, 7), l, yaw)
    else: [A.tube(q(0, b, 0), q(0, b * .9, 17 * h), 1.7, 2.2, l, 6) for b in (-2.2, 2.2)]
    A.tube(q(0, 0, t - 1), q(rng.uniform(-1, 1), 0, t + 12 * h), 3.9, 4.6, m, 8); up_ = rng.random() < .22
    for b in (-1, 1): A.tube(q(0, b * 5, t + 11 * h), q(2 if up_ else 3, b * 7, t + (20 if up_ else 3) * h), 1.4, 1.1, m, 5)
    A.tube(q(0, 0, t + 12 * h), q(0, 0, t + 15 * h), 1.6, 1.6, "skin", 6); A.tube(q(0, 0, t + 14 * h), q(0, 0, t + 17.4 * h), 2.2, 2.9, "skin", 8); A.tube(q(0, 0, t + 17.4 * h), q(0, 0, t + 20 * h), 3.0, 1.6, ("cloth3", "cloth3", "wood", m)[rng.integers(4)], 8)
def stand(x, y, z, yaw, L, rows, roof=True, fill=.8, name="scr_blue"):
    a = math.radians(yaw); f = np.array([math.cos(a), math.sin(a)]); r = np.array([-f[1], f[0]]); D_ = rows * 17; P_ = lambda u, v, h: (*(np.array([x, y]) + r * u + f * v), z + h)
    for q in range(rows):
        v = D_ / 2 - 8.5 - q * 17; h = 12 + q * 10; A.box(P_(0, v, h / 2), (17, L, h), "conc_dark", a); A.box(P_(0, v - 5, h + 1.5), (6, L - 4, 3), "metal_blue", a)
        for u in np.arange(-L / 2 + 10, L / 2 - 8, 13.5):
            if abs((u + L / 2) % (L / 3) - L / 6) > 5 and rng.random() < fill: person(P_(u + rng.uniform(-1.5, 1.5), v - 4, h), a + rng.uniform(-.25, .25), rng.random() < .72)
    A.box(P_(0, D_ / 2 + 2, 11), (3, L, 22), "white_m", a); board(P_(0, D_ / 2 + 4, 11), L * .5, 20, yaw, name, False)
    A.box(P_(0, -D_ / 2 - 2, (rows * 10 + 40) / 2), (3, L, rows * 10 + 40), "dark", a)
    if roof:
        ht = rows * 10 + 62
        for u in np.linspace(-L / 2 + 6, L / 2 - 6, max(3, int(L / 110) + 1)): A.tube(P_(u, -D_ / 2, 0), P_(u, -D_ / 2, ht), 2.2, 2.2, "steel", 8); A.tube(P_(u, -D_ / 2, ht), P_(u, D_ / 2 + 6, ht + 12), 1.8, 1.3, "steel", 8); A.tube(P_(u, -D_ / 2, ht - 20), P_(u, 6, ht + 6), 1.2, 1.2, "steel", 6)
        c = P_(0, 3, ht + 9); A.box(c, (L, D_ + 14, 2.5), "white_m", a - math.pi / 2, math.atan2(12, D_)); [A.box(P_(u, D_ / 2, ht + 8), (3, 26, 2), "lamp_w", a) for u in np.arange(-L / 2 + 25, L / 2, 50)]
    USED.append((x, y, (abs(r[0]) * L + abs(f[0]) * D_) / 2 + 8, (abs(r[1]) * L + abs(f[1]) * D_) / 2 + 8))
def flag(x, y, z, h, m, d=0.):
    A.tube((x, y, z - 4), (x, y, z + h), 1.1, .8, "steel", 8); n = 9; w = 44; c, s = math.cos(d), math.sin(d); v = []; f = []; uv = []
    for j in range(n + 1): u = j / n; o = 5 * u * math.sin(6.5 * u + x); v += [(x + c * w * u - s * o, y + s * w * u + c * o, z + h - 26 - 4 * u), (x + c * w * u - s * o, y + s * w * u + c * o, z + h - 1 - 4 * u)]
    for j in range(n): f.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1)); uv += [(j / n, 0), ((j + 1) / n, 0), ((j + 1) / n, 1), (j / n, 1)]
    A.add(v, f, m, uv)
def fit(xr, yr, w, d, gap=16., hmin=900):      # the free place nearest to the middle of a window
    best_ = None
    for x in np.arange(*xr, 10.):
        for y in np.arange(*yr, 10.):
            h = room(x, y, w, d, 0, gap)
            if h > hmin and (best_ is None or abs(x - sum(xr) / 2) + 2 * abs(y - sum(yr) / 2) < best_[2]): best_ = (x, y, abs(x - sum(xr) / 2) + 2 * abs(y - sum(yr) / 2))
    return best_
g1 = next((q for q in ((L, r, fit((3560, 5000), (1480, 1700), L, r * 17 + 12)) for L, r in ((520, 6), (440, 5), (360, 5), (300, 4), (240, 3))) if q[2]), None); print("@stand paddock", g1)
if g1: A.box((*g1[2][:2], 48), (g1[0] + 10, g1[1] * 17 + 14, 96), 'conc_dark'); stand(g1[2][0], g1[2][1], 96, 90, g1[0], g1[1])
g2 = next((q for q in ((L, w, fit((3700, 5300), (950, 1130), L, w)) for L, w in ((430, 90), (360, 80), (300, 70), (240, 60))) if q[2]), None); print("@pit", g2)
if g2:
    L, w, (x, y, _) = g2; n = int(L // 54); A.box((x, y, 32), (L, w, 3), "conc_dark"); A.box((x, y + w / 2 - 2, 32), (L, 4, 64), "white_m"); A.box((x, y - 4, 66), (L + 16, w + 22, 5), "white_m"); A.box((x, y + 4, 90), (L, w - 26, 44), "glass_dark"); A.box((x, y, 114), (L + 14, w + 14, 5), "white_m"); A.box((x, y + w / 2 - 6, 34), (L - 6, 2, 50), "room_lit")
    for j in range(n + 1): A.box((x - L / 2 + j * L / n, y, 34), (4, w, 62), "white_m"); A.box((x - L / 2 + j * L / n, y - (w - 26) / 2 + 4, 90), (2.5, 3, 44), "steel")
    for j in range(n):
        cx = x - L / 2 + (j + .5) * L / n; A.box((cx, y, 62), (L / n - 14, 30, 1.5), "lamp_w"); A.box((cx, y + w / 2 - 12, 14), (L / n - 16, 12, 20), "cloth%d" % (j * 3 % 10)); [person((cx + rng.uniform(-16, 16), y + rng.uniform(-w / 2, 8), 3), rng.uniform(-2.5, -.6)) for _ in range(rng.integers(1, 4))]
    board((x, y - w / 2 - 12, 66.5), L * .6, 11, -90, "scr_volt", False); board((x, y, 142), 230, 50, -90, "scr_big"); USED.append((x, y, L / 2 + 12, w / 2 + 14)); [person((x + rng.uniform(-L / 2, L / 2), y - w / 2 + rng.uniform(-4, 6), 116), -math.pi / 2 + rng.uniform(-.5, .5)) for _ in range(16)]
for L, r in ((300, 4), (260, 4), (220, 3), (180, 3)):
    q = fit((60, 330), (60, 330), r * 17 + 14, L, 14)
    if q: stand(q[0], q[1], max(2, hz(q[0], q[1])), 0, L, r, True, .85, "scr_volt"); print("@stand finish", q, L, r); break
tx, ty = 1235, 1290; w = 11; tz = float(np.percentile(H[int(ty / g) - w:int(ty / g) + w, int(tx / g) - 24:int(tx / g) + 24], 80)); print("@mesa top", tz); A.box((tx, ty, tz - 18), (240, 90, 40), "conc_dark"); stand(tx, ty, tz, -90, 220, 4, True)
for j, x in enumerate(np.linspace(900, 1370, 8)): z = hz(x, 1520); z > 150 and flag(x, 1520, z, 105, ("flag_v", "flag_b", "flag_w")[j % 3], .2)
board((1000, 1450, hz(1000, 1450) + 78), 300, 130, -100, "scr_big"); [A.tube((1000 + s_ * 90, 1454, hz(1000, 1450) - 40), (1000 + s_ * 90, 1454, hz(1000, 1450) + 20), 4, 4, "steel", 10) for s_ in (-1, 1)]
if g1: [flag(g1[2][0] - g1[0] / 2 + 12 + j * (g1[0] - 24) / 6, g1[2][1] - g1[1] * 8.5, 96 + g1[1] * 10 + 60, 62, ("flag_b", "flag_w", "flag_v")[j % 3], .3) for j in range(7)]


# ---- town: shops below, lit rooms above, real piers and sills
FLH, BAY = 66., 44.
def glass_tex(k, lit):
    n, m = 12, 8; W_, Q = 96, 128; r = np.random.default_rng(40 + k); im = Image.new("RGB", (n * W_, m * Q)); em = Image.new("RGB", im.size); d, e = ImageDraw.Draw(im), ImageDraw.Draw(em)
    for a in range(n):
        for b in range(m):
            x, y = a * W_, b * Q; on = r.random() < lit; warm = [(255, 196, 120), (255, 214, 150), (240, 226, 200), (255, 176, 96)][r.integers(4)]; v = r.uniform(.45, 1.); c = tuple(int(q * v) for q in warm) if on else tuple(int(q * r.uniform(.6, 1.4)) for q in (16, 21, 27)); d.rectangle((x, y, x + W_, y + Q), fill=c); on and e.rectangle((x, y, x + W_, y + Q), fill=c)
            if on:
                for _ in range(r.integers(1, 4)): u = x + r.integers(5, 70); t_ = y + r.integers(45, 95); col = tuple(int(q * r.uniform(.15, .55)) for q in c); [q_.rectangle((u, t_, u + r.integers(10, 26), y + Q), fill=col) for q_ in (d, e)]
                if r.random() < .5: h = r.integers(12, 50); col = tuple(int(q * .7) for q in c); [q_.rectangle((x, y, x + W_, y + h), fill=col) for q_ in (d, e)]
            for q_ in (d, e): q_.rectangle((x + W_ // 2 - 3, y, x + W_ // 2 + 2, y + Q), fill=(30, 30, 31) if q_ is d else (0, 0, 0)); q_.rectangle((x, y + 40, x + W_, y + 44), fill=(30, 30, 31) if q_ is d else (0, 0, 0))
    return tex("win%d" % k, im, .12, 2.0, em)
[glass_tex(k, l) for k, l in enumerate((.55, .38, .7))]
def house(x, y, w, d, fl, wall, z=2.):
    H_t = fl * FLH + 6; gl = "win%d" % rng.integers(3)
    for nx_, ny_, ww, dd in ((0, -1, w, d), (1, 0, d, w), (0, 1, w, d), (-1, 0, d, w)):
        n2 = np.array([nx_, ny_], float); r = np.array([-ny_, nx_], float); q = np.array([x, y]) + n2 * (dd / 2); an = math.atan2(r[1], r[0]); n = max(2, round(ww / BAY)); bw = ww / n; u0, v0 = rng.integers(0, 6), rng.integers(0, 3); at2 = lambda s, o, h: (*(q + r * s - n2 * o), z + h)
        A.quad([(*(q + r * s * ww / 2 - n2 * 4), z + h) for s, h in ((-1, 0), (1, 0), (1, fl * FLH), (-1, fl * FLH))], gl, [((u0 + a * n) / 12, (v0 + b * fl) / 8) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
        for s in range(n + 1): A.box(at2(-ww / 2 + s * bw, 2.5, H_t / 2), (11 if 0 < s < n else 9, 6, H_t), wall, an)
        for f in range(1, fl + 1): A.box(at2(0, 2.6, f * FLH), (ww, 6, 15), wall, an); f < fl and [A.box(at2(-ww / 2 + (s + .5) * bw, -1.2, f * FLH + 8), (bw - 9, 4, 1.8), "white_m", an) for s in range(n)]
        A.box(at2(0, -1.5, FLH - 5), (ww + 4, 6, 7), "white_m" if rng.random() < .5 else "conc_dark", an); A.box(at2(0, -2, H_t), (ww + 9, 9, 5), "white_m", an); A.box(at2(0, 1, H_t + 7), (ww, 3, 12), wall, an)
        for s in range(n):
            if rng.random() < .45: A.box(at2(-ww / 2 + (s + .5) * bw, -9, FLH - 13), (bw - 8, 15, 1.5), "cloth%d" % (0, 2, 5, 8)[rng.integers(4)], an, .35)
            if rng.random() < .12 and fl > 1: A.box(at2(-ww / 2 + (s + .5) * bw, -3, FLH * rng.integers(1, fl) + 13), (9, 5, 6), "white_m", an)
    A.box((x, y, z + H_t - 1), (w - 3, d - 3, 3), "roof_m"); [A.box((x + rng.uniform(-.3, .3) * w, y + rng.uniform(-.3, .3) * d, z + H_t + 8), (rng.uniform(12, 30), rng.uniform(10, 24), rng.uniform(9, 18)), "steel" if j else "conc_dark", rng.uniform(0, .1)) for j in range(4)]
    if rng.random() < .5: a, b = x + rng.uniform(-.28, .28) * w, y + rng.uniform(-.28, .28) * d; A.tube((a, b, z + H_t), (a, b, z + H_t + 12), 6, 6, "steel", 8); A.tube((a, b, z + H_t + 12), (a, b, z + H_t + 32), 10, 10, "wood", 16); A.tube((a, b, z + H_t + 32), (a, b, z + H_t + 39), 10.5, 1, "wood", 16)
    USED.append((x, y, w / 2 + 16, d / 2 + 16))
nb = 0; cand = []
for sz, (w, d) in enumerate(((240, 170), (190, 150), (150, 190), (150, 130), (120, 120), (100, 90))):
    for _ in range(1500):
        x, y = rng.uniform((2700, 60), (5930, 2440)); i, j = int(y / g), int(x / g)
        if desert[i, j] > .02 or (y < 760 and x < 2600) or taken(x, y, max(w, d) / 2 - 10): continue
        h = room(x, y, w, d, 0, 26); fl = int(min((h - 45) // FLH, (3, 4, 4, 3, 3, 2)[sz]))
        if fl >= 1: house(x, y, w, d, fl, ("brick_a", "brick_b", "brick_c", "concrete")[nb % 4]); nb += 1
        if nb >= (8, 16, 24, 34, 44, 54)[sz]: break
print("@houses", nb)


# ---- light masts, lamps on the decks, tyre walls, plants, stones
def mast(x, y, h, to):
    z = hz(x, y); a = math.atan2(to[1] - y, to[0] - x); A.tube((x, y, z - 5), (x, y, z + h), 6, 3.5, "steel", 14); c = np.array([x, y, z + h]); f = np.array([math.cos(a), math.sin(a), 0]); r = np.array([-f[1], f[0], 0]); A.box(c + f * 5, (6, 96, 52), "dark", a)
    for u in np.linspace(-36, 36, 4):
        for v in (-15, 0, 15): A.box(c + f * 9 + r * u + [0, 0, v], (4, 17, 10), "flood", a)
    USED.append((x, y, 20, 20))
for x0, y0, to in ((5940, 60, (4900, 1000)), (5945, 2440, (4700, 1200)), (60, 2440, (1300, 1300)), (3480, 2470, (2900, 1200))):
    q = min(((math.hypot(x - x0, y - y0), x, y) for x in np.arange(max(20, x0 - 260), min(5980, x0 + 260), 12) for y in np.arange(max(20, y0 - 260), min(2480, y0 + 260), 12) if room(x, y, 16, 16, 0, 12, 2) > 900 and not taken(x, y, 14)), default=None)
    if q: mast(q[1], q[2], 430 if hz(q[1], q[2]) < 120 else 230, to)
npole = 0
for sg in (-1, 1):      # marker posts: the driver sees where the sand road ends
    last = -1e9
    for i in np.where(ral)[0]:
        if S[i] - last < 95: continue
        p = side(i, sg * (HW[i] + 19), 0); last = S[i]
        if min(p[0], p[1], 6000 - p[0], 2500 - p[1]) < 8 or in_car_space(np.array([p + [0, 0, q] for q in (5, 20, 34)])).any(): continue
        A.tube(p - [0, 0, 8], p + [0, 0, 24], 1.5, 1.5, "white_m", 8); A.tube(p + [0, 0, 24], p + [0, 0, 33], 1.6, 1.6, "kerb_red" if sg > 0 else "metal_blue", 8); npole += 1
for _ in range(400):      # street lamps between the houses
    x, y = rng.uniform((3500, 930), (5250, 1650))
    if desert[int(y / g), int(x / g)] > .02 or taken(x, y, 2) or room(x, y, 12, 12, 0, 20, 2) < 112: continue
    A.tube((x, y, 0), (x, y, 92), 1.6, 1.1, "dark", 8); A.tube((x, y, 92), (x + 13, y, 95), 1, .8, "dark", 6); A.box((x + 14, y, 93.5), (10, 5, 1.2), "lamp_w"); USED.append((x, y, 90, 90))
nl = 0
for s0 in np.arange(14300, 34000, 430.):
    i = at(s0)
    for sg in (1, -1):
        p = side(i, sg * (HW[i] + 25), -8); top = p + [0, 0, 118]; arm_ = side(i, sg * (HW[i] - 12), 112)
        if Z[i] > 20 and not above[i] and not in_car_space(np.array([p + (top - p) * t for t in np.linspace(0, 1, 9)] + [arm_ + (top - arm_) * t for t in np.linspace(0, 1, 5)])).any() and not ral[i]: A.tube(p, top, 1.7, 1.2, "dark", 8); A.tube(top, arm_, 1.1, .9, "dark", 6); A.box(arm_, (16, 6, 2), "dark", math.atan2(*NR[i][::-1])); A.box(arm_ - [0, 0, 1.6], (13, 4.5, 1), "lamp_w", math.atan2(*NR[i][::-1])); nl += 1; break
nt = 0
for sg in (-1, 1):
    for i in np.where((sg * bend < -1 / 1500) & (Z < 5) & ~ral)[0][::1]:
        if S[i] // 15 == S[i - 1] // 15: continue
        e = sg * (HW[i] + (36 if sg < 0 and edge[i] else 27)); p = side(i, e, 0)
        if min(p[0], p[1], 6000 - p[0], 2500 - p[1]) < 9 or room(p[0], p[1], 6, 6, 0, 12, 2) < 40 or taken(p[0], p[1], 6): continue
        [A.tube((p[0], p[1], 2 + 6 * q), (p[0], p[1], 7.6 + 6 * q), 7, 7, "tyre_stack", 14) for q in range(2)]; A.tube((p[0], p[1], 14), (p[0], p[1], 16), 7.1, 7.1, "kerb_red" if int(S[i] // 75) % 2 else "white_m", 14); nt += 1
def plant(kind, x, y, h, sink=2.):
    me = [m for k_, d_ in PL.items() if k_.endswith(kind) for m in d_.values()]; m = me[rng.integers(len(me))]; z = np.empty(len(m.vertices) * 3, "f"); m.vertices.foreach_get("co", z); s = h / 1000 / max(z.reshape(-1, 3)[:, 2].max(), 1e-6); o = bpy.data.objects.new("dr_" + kind, m); sc.collection.objects.link(o); o.location = (x / 1000, y / 1000, (hz(x, y) - sink) / 1000); o.scale = (s, s, s * rng.uniform(.9, 1.1)); o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
print("@plants from the base scene", {k: len(v) for k, v in PL.items()}); np_ = 0
def spread(kind, n, r, hr, where, gap):
    global np_
    got = 0
    for _ in range(n * 60):
        x, y = rng.uniform((15, 15), (5985, 2485)); i, j = int(y / g), int(x / g); sl = abs(H[min(i + 2, ny - 1), j] - H[max(i - 2, 0), j]) + abs(H[i, min(j + 2, nx - 1)] - H[i, max(j - 2, 0)]); h = rng.uniform(*hr)
        if not where(x, y, i, j) or sl > 11 or dl[i, j] < r + 8 or cap[i, j] < H[i, j] + h + 12 or room(x, y, 2 * r, 2 * r, 0, 10 + r * .3, 3) < H[i, j] + h or taken(x, y, gap): continue
        plant(kind, x, y, h); USED.append((x, y, gap, gap)); got += 1; np_ += 1
        if got >= n: return
wet = lambda x, y, i, j: math.hypot((x - POOL[0]) / 1.6, y - POOL[1]) < 130 and math.hypot((x - POOL[0]) / 1.5, y - POOL[1]) > 56; dry = lambda x, y, i, j: desert[i, j] > .8 and H[i, j] < 230; town = lambda x, y, i, j: desert[i, j] < .05
USED.append((MX, 1229, 45, 170)); spread("palm", 9, 20, (95, 150), wet, 14); spread("palm", 7, 24, (110, 150), dry, 30); spread("acacia", 26, 26, (55, 95), dry, 26); spread("tuft", 260, 5, (7, 17), dry, 5); spread("tuft", 40, 4, (10, 18), wet, 4); spread("tree", 34, 24, (70, 115), town, 24)
ST_ = []
for q in range(7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; v = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); r_ = np.random.default_rng(q); 
    for _ in range(9): n_ = r_.normal(size=3); n_ /= np.linalg.norm(n_); dd = v @ n_; lim_ = r_.uniform(.55, .9); v = v - np.clip(dd - lim_, 0, None)[:, None] * n_
    v *= r_.uniform(.7, 1.2, 3); o.data.vertices.foreach_set("co", v.ravel()); o.data.materials.append(B["sandstone"]); ST_.append(o.data); bpy.data.objects.remove(o)
ns = 0
for _ in range(9000):
    x, y = rng.uniform((10, 10), (5000, 2490)); i, j = int(y / g), int(x / g); r = 2.2 + 12 * rng.random() ** 5 if rng.random() < .9 else rng.uniform(8, 17)
    if desert[i, j] < .8 or dl[i, j] < r * 1.3 + 9 or cap[i, j] < H[i, j] + 2 * r or taken(x, y, r) and r > 5: continue
    if dl[i, j] > 90 and rng.random() < .6: continue
    o = bpy.data.objects.new("dr_stone", ST_[rng.integers(7)]); sc.collection.objects.link(o); o.location = (x / 1000, y / 1000, (H[i, j] + r * .25) / 1000); o.scale = (r / 1000,) * 3; o.rotation_euler = rng.uniform(0, 6.28, 3); ns += 1
for x, y, h, m in ((2230, 1575, 150, 'flag_v'), (2265, 1565, 120, 'flag_b'), (2195, 1580, 120, 'flag_w'), (3150, 1815, 110, 'flag_b'), (3190, 645, 110, 'flag_v')): flag(x, y, hz(x, y), h, m, .3)
print("@posts", npole, "lamps", nl, "tyres", nt, "plants", np_, "stones", ns, flush=True)
board((3000, -10, -58), 1500, 56, -90, "scr_wide", False)


# ---- nothing may stand where a car drives
bad = {}
for m_, (Vs, Fs, _) in A.d.items():
    if m_ in ("line_white", "line_black"): continue
    v = np.concatenate(Vs); e_ = np.array([(q[a], q[(a + 1) % len(q)]) for q in Fs for a in range(len(q))]); a, b = v[e_[:, 0]], v[e_[:, 1]]; lg = np.linalg.norm(a - b, axis=1) > 20; pts = np.unique(np.round(np.concatenate([v] + [a[lg] + (b[lg] - a[lg]) * t for t in np.linspace(.08, .92, 12)])), axis=0); pts = pts[pts[:, 2] < 400]; hit = in_car_space(pts)
    if hit.any(): bad[m_] = (int(hit.sum()), pts[hit][:3].tolist())
hit = in_car_space(np.c_[P, H.ravel()], 6.); 
if hit.any(): bad["ground"] = (int(hit.sum()), np.c_[P, H.ravel()][hit][:4].tolist())
for o in sc.objects:
    if o.name.startswith("dr_") and o.type == "MESH" and not o.name.startswith("dr_stone"):
        v = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3) * np.array(o.scale); c, s = math.cos(o.rotation_euler[2]), math.sin(o.rotation_euler[2]); v = np.c_[v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]] + np.array(o.location); hit = in_car_space(v * 1000, 4.)
        if hit.any(): bpy.data.objects.remove(o); bad["plants taken away"] = bad.get("plants taken away", 0) + 1
i = np.arange(0, N, 9); ctl = [int((~in_car_space(np.c_[C[i] + NR[i] * (f * HW[i])[:, None], Z[i] + 30])).sum()) for f in (-1, 0, 1)]; print("@test points missed", ctl, "@in the way", bad, flush=True); assert not any(ctl)
A.done("set"); assert not [k for k in bad if k != "plants taken away"], "something stands on the road"
def area(loc, to, sx, sy, W, col):
    q = bpy.data.lights.new("a", "AREA"); q.shape = "RECTANGLE"; q.size, q.size_y, q.energy, q.color = sx, sy, W, col; o = bpy.data.objects.new("a", q); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (__import__("mathutils").Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler()
area((3, 1.25, 2.9), (3, 1.2501, 0), 6, 2.2, 230, (1, .9, .78)); area((-2.2, -2.2, 2.6), (2.4, 1.2, .1), 1, 1, 260, (1, .74, .48)); area((7.5, 4.2, 2.6), (4, 1.2, .1), 1.4, 1.4, 150, (.62, .78, 1))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt_ = w.node_tree; bg = nt_.nodes["Background"]; lp, b2, mx = nt_.nodes.new("ShaderNodeLightPath"), nt_.nodes.new("ShaderNodeBackground"), nt_.nodes.new("ShaderNodeMixShader"); b2.inputs[0].default_value = (.0045, .0042, .0042, 1); nt_.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt_.links.new(bg.outputs[0], mx.inputs[1]); nt_.links.new(b2.outputs[0], mx.inputs[2]); nt_.links.new(mx.outputs[0], nt_.nodes["World Output"].inputs[0])
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False); print("@saved", OUT, os.path.getsize(OUT) >> 20, "MB", flush=True)
