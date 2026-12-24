"""VEXAR Circuit v3 "Two Storeys": 30 m lap on the 6.0 x 2.5 m table, two floors joined by two ramps.
Run: python track_plan.py [plan.png [view3d.png]]   (needs numpy + Pillow)

The centreline (centreline_v3.json, found by search_v3.py) is smoothed with a periodic Fourier series.
Ground floor -> 9 % ramp up -> upper floor (250 mm) -> 9 % ramp down. The floors cross each other freely,
so no corner is tighter than ~600 mm (v2 spiral: 280). The upper floor is open-sided and non-metal: no tunnel."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BX, BY = 6000.0, 2500.0          # table, mm
TW = 320.0                       # track width (7 car widths)
H_UP, RAMP_G, RAMP_R = 250.0, 0.09, 2000.0   # upper floor height, ramp grade, slope-break radius (cad/ramp_check.py)
CAR_H, DECK_T = 31.5, 10.0       # car height; deck thickness (sized in deck.py)
RAIL_H, RAIL_T = 40.0, 2.0       # clear guard rail, both sides of everything raised, and the outer side of the ground floor
RAMP_UP0, RAMP_DN1 = 13000.0, 29600.0        # foot of the up-ramp / down-ramp on the stored centreline: the pair that
                                             # gives the most height where the floors cross
_P = np.array(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "centreline_v3.json")))["pts"])


def _smooth(P, K=40, n=6000, m=3000):
    """Periodic Fourier fit -> equal-spacing points and exact curvature."""
    F = np.fft.fft(P[:, 0] + 1j * P[:, 1]) / len(P); f = np.fft.fftfreq(len(P), 1 / len(P)); q = np.abs(f) <= K
    # keep the shape (harmonics <= K/2) untouched, fade the rest out: no ripple in the curvature, no shrinking
    fade = 0.5 + 0.5 * np.cos(np.pi * np.clip((np.abs(f[q]) - K / 2) / (K / 2), 0, 1))
    w, F, f = 2j * np.pi * f[q], F[q] * fade, f[q]
    ev = lambda u, c: np.exp(2j * np.pi * np.outer(u, f)) @ c
    u = np.arange(n + 1) / n; z = ev(u, F); s = np.r_[0, np.cumsum(np.abs(np.diff(z)))]
    v = np.interp(np.arange(m) * s[-1] / m, s, u); z, d, dd = ev(v, F), ev(v, F * w), ev(v, F * w * w)
    return np.c_[z.real, z.imag], (d.real * dd.imag - d.imag * dd.real) / np.abs(d) ** 3


C, k = _smooth(_P)
seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.r_[0, np.cumsum(seg)][:-1]; LAP = float(seg.sum())
_th = math.atan(RAMP_G); _lt, _ht = RAMP_R * math.sin(_th), RAMP_R * (1 - math.cos(_th))
RAMP_L = 2 * _lt + (H_UP - 2 * _ht) / RAMP_G
GROUND_L, UPPER_L = LAP - RAMP_DN1 + RAMP_UP0, RAMP_DN1 - RAMP_UP0 - 2 * RAMP_L


def _ramp(d):
    """Height d mm after the foot of a ramp."""
    d = np.clip(d, 0, RAMP_L); u = np.minimum(d, RAMP_L - d)
    lo = np.where(u < _lt, RAMP_R - np.sqrt(RAMP_R ** 2 - np.minimum(u, _lt) ** 2), _ht + (u - _lt) * RAMP_G)
    return np.where(d < RAMP_L / 2, lo, H_UP - lo)


Z = np.minimum(_ramp(s - RAMP_UP0), _ramp(RAMP_DN1 - s))
_mid = (RAMP_UP0 + RAMP_DN1) / 2
TAG = np.where(Z <= 0.01, "ground", np.where(Z >= H_UP - 0.01, "upper", np.where(s < _mid, "ramp_up", "ramp_down")))
START_X = 3100.0                                 # start/finish on the front straight, ground floor (cars run +X)
_i0 = int(np.argmin(np.where((TAG == "ground") & (C[:, 1] < 400), np.abs(C[:, 0] - START_X), 1e9)))
S_START = float(s[_i0])
C, k, Z, TAG, seg = (np.roll(a, -_i0, 0) for a in (C, k, Z, TAG, seg)); s = np.r_[0, np.cumsum(seg)][:-1]
R = 1 / np.maximum(np.abs(k), 1e-9); iR = int(np.argmin(R))
TURN_R = 61.5 / math.tan(math.radians(25))       # S-43 rear-axle turning radius at full lock, WB 61.5
START_Y = float(C[0, 1])


def _pit():
    """Pit lane inside the front straight, ground floor: S-bend in, straight past the boxes, S-bend out."""
    off, r, w = 285.0, 400.0, 140.0; ph = math.acos(1 - off / (2 * r)); L = 2 * r * math.sin(ph); x0, x1 = 1650.0, 4350.0
    y = lambda q: np.where(q < L / 2, r - np.sqrt(np.maximum(r * r - q * q, 0)), off - r + np.sqrt(np.maximum(r * r - (L - q) ** 2, 0)))
    x = np.arange(x0, x1 + 1, 5.0); q = np.minimum(np.minimum(x - x0, x1 - x), L)
    base = np.interp(x, *C[(TAG == "ground") & (C[:, 1] < 420)][np.argsort(C[(TAG == "ground") & (C[:, 1] < 420)][:, 0])].T)
    p = np.c_[x, base + y(q)]
    return dict(path=p, w=w, x0=x0 + L, x1=x1 - L, y=START_Y + off, boxes=8,
                length_m=round(float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) / 1000, 2))


PIT = _pit()


def _checks():
    i = np.arange(0, len(C), 2); Q, S, H = C[i], s[i], Z[i]
    D = np.linalg.norm(Q[:, None] - Q[None], axis=2); d = np.abs(S[:, None] - S[None]); d = np.minimum(d, LAP - d)
    dz = np.abs(H[:, None] - H[None]); far = d > 900
    clear = max(CAR_H, RAIL_H) + DECK_T + 20     # a car (or a ramp's rail) under a deck, 20 mm spare
    side = np.where(far & (dz < clear), D, 1e9); a, b = np.unravel_index(np.argmin(side), side.shape)
    over = far & (D < TW + 40)                   # surfaces incl. parapets overlap in plan
    under = (far & (H[None] - H[:, None] >= clear) & (D < TW / 2)).any(1)
    sg = np.sign(np.where(np.abs(k) > 1 / 3000, k, 0)); sg = sg[sg != 0]
    edge = min(C.min(), BX - C[:, 0].max(), BY - C[:, 1].max())
    low = C[(Z < clear)]; px = PIT["path"]; mid = px[(px[:, 0] > PIT["x0"]) & (px[:, 0] < PIT["x1"])]
    pit_gap = float(np.linalg.norm(mid[:, None] - low[None], axis=2).min() - TW / 2 - PIT["w"] / 2)
    return dict(lap_m=round(LAP / 1000, 2), track_width_mm=TW, min_centre_radius_mm=round(float(R[iR])), at=C[iR].round().tolist(),
                min_inner_edge_radius_mm=round(float(R[iR] - TW / 2)), car_turn_radius_mm=round(TURN_R),
                share_of_lap_tighter_than_800=round(float((R < 800).mean()), 2), direction_changes=int((sg != np.roll(sg, 1)).sum()),
                min_side_by_side_centrelines_mm=round(float(side[a, b])), side_at=[Q[a].round().tolist(), Q[b].round().tolist()],
                min_height_where_surfaces_overlap_mm=round(float(dz[over].min())), needed_height_mm=clear,
                min_centreline_to_table_edge_mm=round(float(edge)), upper_floor_mm=H_UP, ramp_m=round(RAMP_L / 1000, 2),
                ground_floor_m=round(GROUND_L / 1000, 2), upper_floor_m=round(UPPER_L / 1000, 2), rail_mm=RAIL_H, share_of_lap_under_a_deck=round(float(under.mean()), 2),
                min_radius_on_ramps_mm=round(float(R[np.char.startswith(TAG, "ramp")].min())),
                pit_m=PIT["length_m"], pit_to_track_gap_mm=round(pit_gap))


info = _checks()
if __name__ == "__main__":
    print(json.dumps(info))


# ------------------------------------------------------------------ drawings
VOLT, BLUE, SILVER, INK, GREY, BG = (228, 255, 0), (0, 136, 255), (209, 213, 219), (232, 234, 236), (145, 148, 154), (12, 14, 17)
GOLD = (230, 190, 40)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAMS = [  # id, x, y, z (mm), aim point, horizontal field of view (deg), label
    ("C1", 3000, 1250, 2400, (3000, 1251, 0), 112, "SKY: truss, 2.4 m, whole table"),
    ("C2", 3900, 1250, 1200, (5200, 1250, 100), 62, "CABLE: 1.2 m over the long axis, 0.5-5.5 m travel"),
    ("C3", 4150, 45, 130, (2700, 260, 20), 42, "GRID: low, head-on to the field"),
    ("C4", START_X, 40, 60, (START_X - 1, 420, 10), 70, "FINISH: at the line, 60 mm, high-fps"),
    ("C5", 2600, 2460, 420, (2350, 1450, 90), 72, "RAMPS: back, cars climbing and descending together"),
    ("C6", 5960, 1250, 480, (4600, 1250, 120), 74, "TOWER: right end, 480 mm, both floors in one frame"),
    ("C7", 45, 800, 120, (290, 1500, 30), 72, "UNDER: left end, cars coming at you under the deck"),
    ("C8", 4330, 1200, 420, (2900, 1330, 220), 52, "ESSES: over the rail of the upper floor"),
    ("C9", 4150, 655, 130, (2800, 540, 10), 46, "PIT: 130 mm, along the boxes"),
]


def _col(z, a=(58, 74, 100), b=(150, 156, 166)):
    t = z / H_UP; return tuple(int(p + (q - p) * t) for p, q in zip(a, b))


def _edge(d):
    t = np.roll(C, -1, 0) - np.roll(C, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    return C + d * np.c_[-t[:, 1], t[:, 0]]


def _floor(dr, P, sc, sel, labels=True):
    """Draw the parts of the lap in `sel`, lowest first."""
    n = len(C); L, Rr, Lo, Ro = _edge(TW / 2), _edge(-TW / 2), _edge(TW / 2 + 20), _edge(-TW / 2 - 20)
    order = [i for i in np.argsort(np.round(Z / 4), kind="stable") if sel[i]]
    for lv in sorted(set(np.round(Z[order] / 4))):
        ids = [i for i in order if round(Z[i] / 4) == lv]
        for A, B, c, a, b in ((Lo, Ro, INK if lv > 2 else (92, 96, 104), 0, 1), (L, Rr, None, -2, 3)):
            for i in ids:
                i, j = (i + a) % n, (i + b) % n; dr.polygon([P(*A[i]), P(*A[j]), P(*B[j]), P(*B[i])], fill=c or _col(Z[i]))
    for i in range(0, n, 24):
        if sel[i] and sel[(i + 9) % n]:
            hidden = Z[i] < 150 and sel.all() and (np.linalg.norm(C[Z > Z[i] + 60] - C[i], axis=1) < TW / 2 + 20).any()
            if not hidden: dr.line([P(*C[i]), P(*C[(i + 9) % n])], fill=(215, 218, 224), width=2)


def _arrows(dr, P, sel, step=0.09, w=5):
    for f in np.arange(0.03, 1, step):
        i = int(f * len(C)); a, b = C[i], C[(i + 12) % len(C)]
        if not sel[i]: continue
        if sel.all() and Z[i] < 150 and (np.linalg.norm(C[Z > Z[i] + 60] - C[i], axis=1) < TW / 2 + 60).any(): continue
        t = (b - a) / np.linalg.norm(b - a); m = np.array([-t[1], t[0]])
        dr.line([P(*a), P(*b)], fill=VOLT, width=w); dr.polygon([P(*(b + t * 75)), P(*(b - m * 50)), P(*(b + m * 50))], fill=VOLT)


def _start(dr, P):
    for j in range(10):
        for q in range(2):
            x, y = START_X + (q - 1) * 24, START_Y - TW / 2 + j * TW / 10
            dr.rectangle([*P(x, y + TW / 10), *P(x + 24, y)], fill=(255, 255, 255) if (j + q) % 2 else (0, 0, 0))
    for j in range(4):
        gx, gy = START_X - 170 - j * 180, START_Y + (75 if j % 2 else -75); dr.line([P(gx, gy - 50), P(gx, gy + 50)], fill=INK, width=3)


def _pitdraw(dr, P, sc):
    pts = [P(*p) for p in PIT["path"]]
    for w, c in ((PIT["w"] + 24, (92, 96, 104)), (PIT["w"], (36, 48, 66))): dr.line(pts, fill=c, width=int(w * sc), joint="curve")
    for j in range(PIT["boxes"]):
        x = PIT["x0"] + (j + .5) * (PIT["x1"] - PIT["x0"]) / PIT["boxes"]
        dr.rectangle([*P(x - 65, PIT["y"] + 60), *P(x + 65, PIT["y"] + 5)], outline=BLUE, width=2)


def draw(out):
    W, H = 2300, 1840; im = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(im); f = lambda z, b=0: ImageFont.truetype(FB if b else F, z)
    def pane(ox, oy, sc):
        P = lambda x, y: (ox + x * sc, oy + (BY - y) * sc); dr.rectangle([*P(0, BY), *P(BX / 2, 0)], fill=(58, 47, 35)); dr.rectangle([*P(BX / 2, BY), *P(BX, 0)], fill=(27, 32, 40)); dr.rectangle([*P(0, BY), *P(BX, 0)], outline=GREY, width=2); return P
    dr.text((50, 24), "VEXAR CIRCUIT v3  TWO STOREYS", font=f(34, 1), fill=INK)
    dr.text((50, 70), "table 6.0 x 2.5 m   |   lap %.1f m   |   track %d mm wide   |   tightest corner R %d mm (v2: 280)   |   upper floor %d mm"
            % (LAP / 1000, TW, info["min_centre_radius_mm"], H_UP), font=f(20), fill=SILVER)
    sc = .27; P = pane(50, 120, sc); al = np.ones(len(C), bool)
    low = Z < 150; _floor(dr, P, sc, al)
    im2 = im.copy(); _pitdraw(dr, P, sc)
    # upper floor back on top of the pit lane where it crosses
    m = Image.new("L", im.size, 0); md = ImageDraw.Draw(m)
    for q in C[Z > 60][::3]: a = P(*q); r = (TW / 2 + 20) * sc; md.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=255)
    for q in C[(TAG == "ground") & (C[:, 1] < 420)][::3]: a = P(*q); r = (TW / 2 + 5) * sc; md.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=255)
    im.paste(im2, (0, 0), m); dr = ImageDraw.Draw(im); _start(dr, P); _arrows(dr, P, al)
    for cid, x, y, *_ in CAMS:
        a = P(x, y); dr.ellipse([a[0] - 15, a[1] - 15, a[0] + 15, a[1] + 15], fill=BLUE, outline=INK, width=2); dr.text(a, cid, font=f(13, 1), fill=INK, anchor="mm")
    lx, y = 1710, 120
    dr.text((lx, y), "LAP ORDER", font=f(20, 1), fill=VOLT); y += 32
    for t in ("1  Start: front straight, ground floor", "2  Ground floor, anticlockwise, %.1f m" % (GROUND_L / 1000), "3  Ramp up, 9 %%, %.1f m" % (RAMP_L / 1000),
              "4  Upper floor: left end, front, right end, back", "5  Ramp down, back to the ground floor"): dr.text((lx, y), t, font=f(16), fill=INK); y += 25
    y += 16; dr.text((lx, y), "BROADCAST CAMERAS", font=f(20, 1), fill=BLUE); y += 32
    for cid, *_, t in CAMS:
        a, _, b = t.partition(": "); dr.text((lx, y), f"{cid}  {a}", font=f(16, 1), fill=INK); dr.text((lx + 130, y), b[:52], font=f(14), fill=SILVER); y += 25
    y += 16; dr.text((lx, y), "COLOUR = HEIGHT", font=f(20, 1), fill=INK); y += 32
    for j in range(200): dr.line([lx + j * 2, y, lx + j * 2, y + 22], fill=_col(j / 200 * H_UP), width=2)
    dr.text((lx, y + 28), "ground", font=f(14), fill=SILVER); dr.text((lx + 400, y + 28), "%d mm" % H_UP, font=f(14), fill=SILVER, anchor="ra")
    y0 = 860
    for ox, t, sel in ((50, "GROUND FLOOR + ramp feet", Z < 100), (1180, "UPPER FLOOR + ramp tops", Z >= 100)):
        dr.text((ox, y0), t, font=f(20, 1), fill=INK); Q = pane(ox, y0 + 32, .178); _floor(dr, Q, .178, sel); _arrows(dr, Q, sel, .06, 4)
        if ox == 50: _pitdraw(dr, Q, .178); _start(dr, Q); dr.text(Q(4300, 690), "PIT, 8 boxes", font=f(16, 1), fill=BLUE, anchor="mm")
    y0 = 1390; dr.text((50, y0), "HEIGHT ALONG THE LAP (from the start line; height exaggerated)", font=f(20, 1), fill=INK)
    X = lambda q: 60 + q / LAP * 2160; Y = lambda z: y0 + 270 - z * .8
    dr.polygon([(X(0), Y(0))] + [(X(a), Y(b)) for a, b in zip(s, Z)] + [(X(LAP), Y(0))], fill=(40, 52, 72)); dr.line([(X(a), Y(b)) for a, b in zip(s, Z)], fill=VOLT, width=4)
    for m_ in range(0, 31, 5): dr.text((X(min(m_ * 1000, LAP)), Y(0) + 10), f"{m_} m", font=f(16), fill=SILVER, anchor="ma")
    dr.text((50, H - 90), "Audience side = bottom edge of each plan. Upper floor: open sides, non-metal deck and posts, 40 mm clear guard rails, LED strips underneath.", font=f(18), fill=SILVER)
    dr.text((50, H - 120), "Brown half: desert, cast rally road (rally.py).  Blue-grey half: city street, tarmac; the start grid and the pit boxes are on tarmac.", font=f(18), fill=SILVER)
    dr.text((50, H - 60), "Design drawing. Not built or tested on a real table.", font=f(18), fill=GREY)
    im.save(out)


def draw3d(out):
    """Painter's-order 3D view from the audience side."""
    A = 2; W, H = 2200 * A, 1150 * A; im = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(im, "RGBA"); eye = np.array([2500., -4300., 3900.]); tgt = np.array([3000., 1230., 0.])
    fw = (tgt - eye) / np.linalg.norm(tgt - eye); r = np.cross(fw, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, fw)
    def P(x, y, z=0.): v = np.array([x, y, z]) - eye; d = v @ fw; return (W / 2 + v @ r / d * W * 1.0, H * .53 - v @ u / d * W * 1.0)
    dr.polygon([P(0, 0), P(BX / 2, 0), P(BX / 2, BY), P(0, BY)], fill=(62, 50, 37)); dr.polygon([P(BX / 2, 0), P(BX, 0), P(BX, BY), P(BX / 2, BY)], fill=(30, 35, 43)); dr.polygon([P(0, 0), P(BX, 0), P(BX, 0, -140), P(0, 0, -140)], fill=(19, 21, 25))
    L, Rr = _edge(TW / 2), _edge(-TW / 2); Lo, Ro = _edge(TW / 2 + 15), _edge(-TW / 2 - 15); n = len(C); st = 4; items = []
    for i in range(0, n, st):
        j = (i + st) % n; dep = (np.r_[C[i], Z[i]] - eye) @ fw
        items.append((round(Z[i] / 25), -dep, i, j))
        if Z[i] > 60:   # shadow
            dr.polygon([P(*L[i]), P(*L[j]), P(*Rr[j]), P(*Rr[i])], fill=(19, 21, 25))
    pit = PIT["path"]; dv = np.gradient(pit, axis=0); dv /= np.linalg.norm(dv, axis=1, keepdims=True); nn = np.c_[-dv[:, 1], dv[:, 0]] * PIT["w"] / 2
    dr.polygon([P(*p) for p in np.r_[pit + nn, (pit - nn)[::-1]]], fill=(36, 50, 72))
    import deck
    supports = deck.supports()
    drawn_posts = False
    for lv, _, i, j in sorted(items):
        if lv >= 2 and not drawn_posts:           # all posts, over the ground floor and under every deck
            drawn_posts = True
            for sp in supports:
                a, b, zq = sp["a"], sp["b"], sp["z"] - 10
                for q in (a, b): dr.line([P(*q, 0), P(*q, zq)], fill=(120, 126, 136), width=6 * A)
                dr.line([P(*a, zq - 15), P(*b, zq - 15)], fill=(98, 104, 114), width=8 * A)
        z0, z1 = Z[i], Z[j]; wall = RAIL_H if z0 > 1 else 14
        t = 10 if z0 > 5 else 0
        sh = _col(z0, (62, 78, 104), (158, 164, 174)); back, front = (L, Rr) if L[i][1] > Rr[i][1] else (Rr, L)
        glass = (200, 222, 240, 60)                 # clear rail: tinted panel + bright top edge
        dr.polygon([P(*back[i], z0), P(*back[j], z1), P(*back[j], z1 + wall), P(*back[i], z0 + wall)], fill=glass)
        dr.line([P(*back[i], z0 + wall), P(*back[j], z1 + wall)], fill=(225, 232, 240), width=2 * A)
        dr.polygon([P(*L[i], z0), P(*L[j], z1), P(*Rr[j], z1), P(*Rr[i], z0)], fill=sh)
        if (i // st) % 8 < 4: dr.line([P(*C[i], z0), P(*C[j], z1)], fill=(235, 238, 242), width=2 * A)
        e = front; dr.polygon([P(*e[i], z0 - t), P(*e[j], z1 - t), P(*e[j], z1 + 5), P(*e[i], z0 + 5)], fill=VOLT if z0 > 100 else BLUE)
        dr.polygon([P(*e[i], z0 + 5), P(*e[j], z1 + 5), P(*e[j], z1 + wall), P(*e[i], z0 + wall)], fill=glass)
        dr.line([P(*e[i], z0 + wall), P(*e[j], z1 + wall)], fill=(225, 232, 240), width=2 * A)
    for j in range(10):
        y = START_Y - TW / 2 + j * TW / 10; dr.polygon([P(START_X - 20, y, 1), P(START_X + 20, y, 1), P(START_X + 20, y + 32, 1), P(START_X - 20, y + 32, 1)], fill=(255, 255, 255) if j % 2 else (0, 0, 0))
    im = im.resize((W // A, H // A), Image.LANCZOS); dr = ImageDraw.Draw(im)
    dr.text((50, 36), "VEXAR CIRCUIT v3  TWO STOREYS", font=ImageFont.truetype(FB, 38), fill=INK)
    dr.text((50, 88), "%.0f m lap on 6.0 x 2.5 m   |   blue edge: ground floor   |   volt edge: upper floor, %d mm   |   clear guard rails, 40 mm" % (LAP / 1000, H_UP), font=ImageFont.truetype(F, 22), fill=SILVER)
    im.save(out)


if __name__ == "__main__" and len(sys.argv) > 1:
    draw(sys.argv[1])
    if len(sys.argv) > 2: draw3d(sys.argv[2])
