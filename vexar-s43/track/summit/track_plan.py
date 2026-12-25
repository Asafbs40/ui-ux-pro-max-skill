"""VEXAR Summit: 6.0 x 2.5 m, three floors, one and a half turns round a mountain, a rock tunnel through it and a light tunnel before the line.
The league track, locked by the owner on 2026-12-25 (../lock.py). It replaced VEXAR Circuit v3 in ../, which stays as it was because this one borrows its scenery code. Same names as ../track_plan.py, so drive_sim.py and ramp_check.py run on it.
The centreline and the ramps come from centreline_summit.json (found by search_summit.py).   Run: python track_plan.py [plan.png]"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BX, BY, TW = 6000.0, 2500.0, 320.0
CAR_H, CAR_W, DECK_T, RAIL_H, RAIL_T, RAMP_R = 31.5, 45.0, 10.0, 40.0, 2.0, 2000.0
_J = json.load(open(os.environ.get("SUMMIT_JSON", os.path.join(HERE, "centreline_summit.json"))))
H_UP = max(p[2] for p in _J["prof"]); LINE_X, ROW_N, ROW_PITCH, ROW_HALF = 1000.0, 8, 76.0, 320.0      # start line; 8 cars side by side


def _smooth(P, K=80, n=12000, m=5000):
    F = np.fft.fft(P[:, 0] + 1j * P[:, 1]) / len(P); f = np.fft.fftfreq(len(P), 1 / len(P)); q = np.abs(f) <= K
    fade = 0.5 + 0.5 * np.cos(np.pi * np.clip((np.abs(f[q]) - K / 2) / (K / 2), 0, 1)); w, F, f = 2j * np.pi * f[q], F[q] * fade, f[q]
    ev = lambda u, c: np.exp(2j * np.pi * np.outer(u, f)) @ c
    u = np.arange(n + 1) / n; z = ev(u, F); s = np.r_[0, np.cumsum(np.abs(np.diff(z)))]
    v = np.interp(np.arange(m) * s[-1] / m, s, u); z, d, dd = ev(v, F), ev(v, F * w), ev(v, F * w * w)
    return np.c_[z.real, z.imag], (d.real * dd.imag - d.imag * dd.real) / np.abs(d) ** 3


def _climb(d, L, H):
    """Height d mm into a ramp of length L that gains H; both slope breaks are arcs of RAMP_R."""
    lo, hi = 0.0, 0.5
    for _ in range(50):
        g = (lo + hi) / 2; th = math.atan(g); ht = RAMP_R * (1 - math.cos(th)); lo, hi = (g, hi) if 2 * RAMP_R * math.sin(th) + (H - 2 * ht) / g > L else (lo, g)
    lt = RAMP_R * math.sin(th); d = np.clip(d, 0, L); u = np.minimum(d, L - d)
    z = np.where(u < lt, RAMP_R - np.sqrt(RAMP_R ** 2 - np.minimum(u, lt) ** 2), ht + (u - lt) * g); return np.where(d < L / 2, z, H - z), g


C, k = _smooth(np.array(_J["pts"])); seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.r_[0, np.cumsum(seg)][:-1]; LAP = float(seg.sum())
Z = np.zeros(len(C)); TAG = np.full(len(C), "ground", dtype="<U6"); RAMPS = []; _z0 = 0.0; _f = LAP / _J["lap"] / 1000
for a, b, z1 in _J["prof"]:
    a, b = a * _f, b * _f; h, g = _climb(s - a, b - a, abs(z1 - _z0)); Z = np.where(s >= a, _z0 + math.copysign(1, z1 - _z0) * h, Z)
    TAG[(s >= a) & (s <= b)] = "ramp"; TAG[s > b] = "ground" if z1 == 0 else "upper" if z1 == H_UP else "mid"; RAMPS.append([a, b, _z0, z1, round(g, 4)]); _z0 = z1
_i0 = int(np.argmin(np.where((s < 1500), np.abs(C[:, 0] - LINE_X), 1e9))); S_START = float(s[_i0])
C, k, Z, TAG, seg = (np.roll(a, -_i0, 0) for a in (C, k, Z, TAG, seg)); s = np.r_[0, np.cumsum(seg)][:-1]
for q in RAMPS: q[0] -= S_START; q[1] -= S_START
R = 1 / np.maximum(np.abs(k), 1e-9); iR = int(np.argmin(R)); START_X, START_Y = LINE_X, float(C[0, 1]); TURN_R = 61.5 / math.tan(math.radians(25))
_sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); _q = (s + S_START + 300) % LAP - 300
HW = TW / 2 * (1 + _sm((_q + 250) / 500) * (1 - _sm((_q - 500) / 1500)))        # half width: 320 at the row, 160 from the end of the funnel on
FUNNEL_END = 2000.0 - S_START
ROW = [START_Y + (ROW_N - 1 - 2 * j) / 2 * ROW_PITCH for j in range(ROW_N)]     # lane 1 = inside of corner 1 (left)


MC, MR = np.array([3000.0, 1250.0]), 625.0                                         # the mountain and the ring road round it
_o = np.hypot(*(C - MC).T); _t = np.where((_o < 372) & (Z < 5))[0]; _e = float(s[int(np.argmin(np.where(s > LAP - 4000, np.abs(C[:, 1] - 1550) + 9e9 * (C[:, 0] > 700), 1e19)))])
TUNNELS = [dict(kind="rock", s0=float(s[_t[0]]), s1=float(s[_t[-1]]), wall=16.0, height=100.0), dict(kind="light", s0=_e, s1=_e + 700.0, wall=16.0, height=112.0)]
SPLIT_X = 2450.0; RALLY = (C[:, 0] < SPLIT_X) & (s > 2500) & (s < TUNNELS[1]["s0"] - 60) & (_o > MR + 200)      # cast rally road on the desert side; the ring, the city, the light tunnel and the start are tarmac
PIT = dict(path=np.array([[-9e4, -9e4], [-9e4, -8.9e4]]), w=1.0)                # no pit lane: the start row is where cars are placed
CAMS = [  # id, x, y, z (mm), aim point, horizontal field of view (deg), label        (same layout as ../track_plan.py)
    ("C1", 3000, 1250, 2400, (3000, 1251, 0), 112, "SKY: truss, 2.4 m, whole table"),
    ("C2", 3900, 1250, 1250, (5250, 1250, 130), 62, "CABLE: runs along the long axis, over the peak"),
    ("C3", 2470, 45, 110, (950, 385, 25), 36, "GRID: head-on to the row of 8"),
    ("C4", 1000, 12, 60, (999, 420, 10), 80, "FINISH: at the line, high-fps"),
    ("C5", 4330, 22, 640, (3050, 1080, 210), 52, "HELIX: cars climbing round the mountain"),
    ("C6", 5968, 1250, 720, (4500, 1250, 130), 74, "CITY: right end, three floors in one frame"),
    ("C7", 1900, 850, 100, (2640, 1225, 40), 50, "ROCK: out of the mountain, straight at you"),
    ("C8", 60, 430, 95, (238, 1200, 50), 46, "LIGHT: into the light tunnel, cars coming"),
    ("C9", 1900, 2484, 640, (900, 1450, 60), 72, "DESERT: down ramp and rally road"),
    ("C10", 3000, 1250, 705, (4050, 50, 120), 60, "SUMMIT: on the peak, turns 360 degrees"),
]
# Advertising positions. The boards are plain panels in the hangar; every logo is added in the video only (owner, 2026-12-18). gate: s along the lap; else centre, size, yaws the board faces
ADS = [
    dict(id="AD1", name="Start gate, both faces", gate=90.0, start=True, size=(420, 40)),
    dict(id="AD2", name="Mountain, front face", c=(3000, 800, 398), size=(430, 120), yaw=(-90,)),
    dict(id="AD3", name="Mountain, city face", c=(3452, 1250, 398), size=(360, 110), yaw=(0,)),
    dict(id="AD4", name="Light tunnel, exit", tunnel=1, size=(300, 40)),
    dict(id="AD5", name="Sector gate, middle floor", gate=19100.0, size=(372, 44)),
    dict(id="AD6", name="Sector gate, top floor", gate=30900.0, size=(372, 44)),
    dict(id="AD7", name="City tower, 4 faces", c=(4980, 1020, 300), size=(110, 200), yaw=(-90, 0, 90, 180), mast=True),
    dict(id="AD8", name="Desert billboard", c=(1780, 1640, 215), size=(380, 120), yaw=(-90,), mast=True),
    dict(id="AD9", name="Back wall, left", c=(700, 2545, 470), size=(760, 200), yaw=(-90,), back=True),
    dict(id="AD10", name="Back wall, right of it", c=(1750, 2545, 470), size=(760, 200), yaw=(-90,), back=True),
    dict(id="AD11", name="Table skirt, left", c=(1060, -4, -46), size=(1840, 66), yaw=(-90,)),
    dict(id="AD12", name="Table skirt, middle", c=(3000, -4, -46), size=(1840, 66), yaw=(-90,)),
    dict(id="AD13", name="Table skirt, right", c=(4940, -4, -46), size=(1840, 66), yaw=(-90,)),
]      # plus the bonnet in the driver's own view (firmware/vexar_car/web.h), as on the league track


def _features():
    out = {}
    for t in TUNNELS:
        m = (s >= t["s0"]) & (s <= t["s1"]); q = np.arange(0, len(C), 4); D = np.linalg.norm(C[m][::4][:, None] - C[q][None], axis=2); d = np.abs(s[m][::4][:, None] - s[q][None]); far = np.minimum(d, LAP - d) > 900
        ov = far & (D < TW / 2 + 50 + HW[q][None]); free = float((np.broadcast_to(Z[q], D.shape)[ov]).min() - DECK_T) if ov.any() else 9999.0
        out[t["kind"] + "_tunnel"] = dict(length_mm=round(t["s1"] - t["s0"]), clear_mm=t["height"], space_under_the_next_deck_mm=round(free), highest_road_inside_mm=round(float(Z[m].max())), time_s_at_1280=round((t["s1"] - t["s0"]) / 1280, 2))
    r = (np.abs(_o - MR) < 40) & (Z > 60); out["turns_round_the_mountain"] = round(float(seg[r].sum() / (2 * math.pi * MR)), 2); return out


def bends(deg=20):
    """Corners that turn at least `deg` before the lap bends the other way (ripples and flicks are not counted)."""
    n = 0; cur = 0.0; sg = 0.0
    for q, l in zip(np.roll(k, -400), np.roll(seg, -400)):
        g = np.sign(q) if abs(q) > 1 / 3000 else 0
        if g and g != sg: n += abs(cur) >= deg; cur, sg = 0.0, g
        cur += math.degrees(q * l)
    return int(n + (abs(cur) >= deg))


def _checks():
    i = np.arange(0, len(C), 3); Q, S, H, W = C[i], s[i], Z[i], HW[i]; D = np.linalg.norm(Q[:, None] - Q[None], axis=2); d = np.abs(S[:, None] - S[None]); d = np.minimum(d, LAP - d)
    dz = np.abs(H[:, None] - H[None]); far = d > 700; clear = max(CAR_H, RAIL_H) + DECK_T + 20; gap = D - W[:, None] - W[None]
    side = np.where(far & (dz < clear), gap, 1e9); a, b = np.unravel_index(np.argmin(side), side.shape); over = far & (gap < 40); above = far & (H[None] - H[:, None] >= clear) & (D < W[None])
    sg = np.sign(np.where(np.abs(k) > 1 / 3000, k, 0)); sg = sg[sg != 0]; rp = TAG == "ramp"; lapdeg = float(np.degrees((np.abs(k) * seg).sum()))
    return dict(lap_m=round(LAP / 1000, 2), track_width_mm=TW, start_width_mm=2 * ROW_HALF, min_centre_radius_mm=round(float(R[iR])), min_inner_edge_radius_mm=round(float(R[iR] - TW / 2)), car_turn_radius_mm=round(TURN_R),
                min_radius_on_ramps_mm=round(float(R[rp].min())), steepest_inside_line_pct=round(float(max(100 * r[4] / (1 - 137 / R[(s >= r[0]) & (s <= r[1])].min()) for r in RAMPS)), 1), ramps=[dict(s_m=round(r[0] / 1000, 1), length_m=round((r[1] - r[0]) / 1000, 2), to_mm=r[3], grade_pct=round(100 * r[4], 1)) for r in RAMPS],
                bends_of_20_deg_or_more=bends(), turning_deg_per_m=round(lapdeg / LAP * 1000), min_gap_between_road_edges_mm=round(float(side[a, b])), gap_at=Q[a].round().tolist(), min_height_where_surfaces_overlap_mm=round(float(dz[over].min())), needed_height_mm=clear,
                min_edge_to_table_mm=round(float((np.minimum(C, [BX, BY] - C).min(1) - HW).min())), share_of_lap_under_a_deck=round(float(above.any(1).mean()), 2), line_to_corner1_m=round(float(s[(R < 900) & (s > 300)][0]) / 1000, 2))


info = {**_checks(), **_features()}


def draw(out):
    from PIL import Image, ImageDraw, ImageFont
    sys.path.append(os.path.join(HERE, "..")); F = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"; f = lambda z, b=0: ImageFont.truetype(F % ("-Bold" if b else ""), z)
    A = 2; W, H = 2140, 1480; im = Image.new("RGB", (W * A, H * A), (12, 14, 17)); dr = ImageDraw.Draw(im); ink, sil, volt, blue = (240, 242, 245), (180, 186, 194), (228, 255, 0), (0, 136, 255); sc = .34; ox, oy = 50, 120
    P = lambda x, y: ((ox + x * sc) * A, (oy + (BY - y) * sc) * A); tx = lambda x, y, t, z=17, b=0, c=ink, a="la": dr.text((x * A, y * A), t, font=f(z * A, b), fill=c, anchor=a)
    tx(50, 26, "VEXAR SUMMIT", 34, 1); tx(50, 74, "LEAGUE TRACK, locked 2026-12-25   table 6.0 x 2.5 m, three floors   |   lap %.1f m   |   road 320 mm, start 640 mm   |   tightest corner R %d mm" % (LAP / 1000, info["min_centre_radius_mm"]), 19, 0, sil)
    dr.rectangle([*P(0, BY), *P(BX, 0)], fill=(24, 28, 34), outline=(90, 96, 104), width=3); j = np.arange(0, len(C), 3)
    for i in sorted(j, key=lambda i: Z[i]):
        n = np.array([-(C[(i + 1) % len(C)] - C[i - 1])[1], (C[(i + 1) % len(C)] - C[i - 1])[0]]); n = n / np.linalg.norm(n); i2 = (i + 6) % len(C); m_ = C[(i + 7) % len(C)] - C[(i + 5) % len(C)]; n2 = np.array([-m_[1], m_[0]]) / np.linalg.norm(m_); q = Z[i] / H_UP; base = np.array((122, 98, 70) if RALLY[i] else (70, 80, 96)) * (.62 + .75 * q)
        for w, c in ((14, (12, 14, 17)), (0, tuple(int(min(255, v)) for v in base))): e_ = 0 if w else 1; w1, w2 = HW[i] + w, HW[i2] + w; q1, q2 = C[i] - e_ * 3 * (C[i2] - C[i]) / 60, C[i2] + e_ * 3 * (C[i2] - C[i]) / 60; dr.polygon([P(*(q1 + n * w1)), P(*(q2 + n2 * w2)), P(*(q2 - n2 * w2)), P(*(q1 - n * w1))], fill=c)
    for i in range(110, len(C), 110):
        t = C[(i + 1) % len(C)] - C[i - 1]; t = t / np.linalg.norm(t); n = np.array([-t[1], t[0]]); cov = (np.linalg.norm(C - C[i], axis=1) < HW) & (Z > Z[i] + 40)
        if not cov.any(): dr.polygon([P(*(C[i] + t * 42)), P(*(C[i] - t * 26 + n * 26)), P(*(C[i] - t * 26 - n * 26))], fill=ink)
    for y in range(20):
        for q in range(2): x, y0 = LINE_X + (q - 1) * 26, START_Y - ROW_HALF + y * 32; dr.rectangle([*P(x, y0 + 32), *P(x + 26, y0)], fill=ink if (y + q) % 2 else (12, 14, 17))
    for n_, y in enumerate(ROW): dr.rounded_rectangle([*P(LINE_X - 135, y + 23), *P(LINE_X - 42, y - 23)], 8, fill=volt); a = P(LINE_X - 89, y); dr.text(a, str(n_ + 1), font=f(13 * A, 1), fill=(12, 14, 17), anchor="mm")
    a = P(*MC); q = 440 * sc * A; dr.ellipse([a[0] - q, a[1] - q, a[0] + q, a[1] + q], fill=(74, 62, 50), outline=(140, 120, 98), width=4); dr.text((a[0], a[1] - 26 * A), "MOUNTAIN", font=f(17 * A, 1), fill=ink, anchor="mm"); dr.text((a[0], a[1] - 4 * A), "650 mm", font=f(14 * A), fill=sil, anchor="mm")
    for g, t in zip(TUNNELS, ("ROCK TUNNEL %.2f m" % ((TUNNELS[0]["s1"] - TUNNELS[0]["s0"]) / 1000), "LIGHT TUNNEL")):
        m = np.where((s >= g["s0"]) & (s <= g["s1"]))[0][::6]; t_ = np.gradient(C[m], axis=0); t_ /= np.linalg.norm(t_, axis=1, keepdims=True); n = np.c_[-t_[:, 1], t_[:, 0]]
        for sg in (-1, 1): l_ = [P(*p) for p in C[m] + sg * 178 * n]; [dr.line(l_[q:q + 4], fill=ink, width=4 * A) for q in range(0, len(l_), 8)]
        c0 = C[m[len(m) // 2]] + (np.array([0, -90]) if g["kind"] == "rock" else np.array([0, 0])); w = dr.textlength(t, font=f(14 * A, 1)) / 2 + 10; a = P(max(c0[0], 330), c0[1]); dr.rounded_rectangle([a[0] - w, a[1] - 22, a[0] + w, a[1] + 22], 10, fill=(12, 14, 17)); dr.text(a, t, font=f(14 * A, 1), fill=ink, anchor="mm")
    def pill(p, t, c, k_): w = dr.textlength(t, font=f(14 * A, 1)) / 2 + 9 * A; dr.rounded_rectangle([p[0] - w, p[1] - 13 * A, p[0] + w, p[1] + 13 * A], 13 * A, fill=c, outline=(12, 14, 17), width=4); dr.text(p, t, font=f(14 * A, 1), fill=k_, anchor="mm")
    for c in CAMS:
        p = np.array(c[1:3], float); v = np.array(c[4][:2], float) - p; h = math.atan2(v[1], v[0]); w_ = math.radians(c[5] / 2); off = np.array([0, 250.]) if c[0] == "C10" else np.array([0, -230.]) if c[0] == "C1" else 0
        if c[0] != "C1": dr.line([P(*(p + 330 * np.array([math.cos(h + q), math.sin(h + q)]))) if q else P(*p) for q in (-w_, 0, w_)], fill=blue, width=2 * A)
        pill(P(*(p + off)), c[0], blue, (255, 255, 255))
    for a_ in ADS:
        if "gate" in a_: i = int(np.argmin(abs(s - a_["gate"]))); p = C[i] + (np.array([-60., 420.]) if a_.get("start") else np.array([0, 230.]))
        elif "tunnel" in a_: i = int(np.argmin(abs(s - TUNNELS[1]["s1"]))); p = C[i] + np.array([60, -40.])
        else: p = np.array(a_["c"][:2], float)
        p = np.array([p[0] + 300 * (a_["id"] == "AD11"), min(max(p[1], -20), BY + 30)]); pill(P(*p), a_["id"], volt, (12, 14, 17))
    y = 1010
    def col(x, y, head, rows, c, z=16, st=25):
        tx(x, y, head, 19, 1, c); y += 34
        for r_ in rows: tx(x, y, r_, z, 0, ink); y += st
    col(50, y, "ADVERTISING POINTS", ["%s  %s" % (a_["id"], a_["name"]) for a_ in ADS], volt)
    col(420, y, "CAMERAS", ["%s  %s" % (c[0], c[6]) for c in CAMS], blue); tx(420, y + 300, "plus the camera in every car", 16, 0, sil)
    col(960, y, "LAP", ["8 cars in one row, then 640 to 320 mm road", "First corner %.1f m after the line" % info["line_to_corner1_m"], "1.7 turns round the mountain", "Ramps up 8.7 % and 8.7 %, down 7.5 %", "%d bends of 20 degrees or more" % info["bends_of_20_deg_or_more"], "Brown: cast rally road. Grey: tarmac"], ink)
    w, h, bx, by = 620, 170, 1450, 1290; tx(bx, y, "HEIGHT ALONG THE LAP", 19, 1)
    dr.polygon([(bx * A, by * A)] + [((bx + a / LAP * w) * A, (by - b / H_UP * h) * A) for a, b in zip(s[::5], Z[::5])] + [((bx + w) * A, by * A)], fill=(40, 52, 72)); dr.line([((bx + a / LAP * w) * A, (by - b / H_UP * h) * A) for a, b in zip(s[::5], Z[::5])], fill=ink, width=3 * A)
    for m in range(0, 36, 5): tx(bx + m * 1000 / LAP * w, by + 8, "%d m" % m, 14, 0, sil, "ma")
    for z in (130, 260): tx(bx + 4, by - z / H_UP * h - 20, "%d mm" % z, 14, 0, sil)
    tx(960, 1395, "Audience side = bottom edge. Boards are plain panels in the hangar; logos are added in the video only.", 16, 0, sil); tx(960, 1420, "Design drawing and simulation only. Not built or tested on a real table.", 16, 0, sil); im.save(out)


if __name__ == "__main__": print(json.dumps(info)); len(sys.argv) > 1 and draw(sys.argv[1])
