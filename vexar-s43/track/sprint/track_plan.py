"""VEXAR Sprint: TEST track, 4.0 x 3.0 m, three low floors, 8 cars start in one row. Not the league track: that one is locked in ../.
Same names as ../track_plan.py, so firmware/tools/drive_sim.py and cad/ramp_check.py run on it (see check_sprint.py).
The centreline and the ramp positions come from centreline_sprint.json (found by search_sprint.py).   Run: python track_plan.py [plan.png]"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BX, BY, TW = 4000.0, 3000.0, 320.0
CAR_H, CAR_W, DECK_T, RAIL_H, RAIL_T, RAMP_R = 31.5, 45.0, 10.0, 40.0, 2.0, 2000.0
_J = json.load(open(os.environ.get("SPRINT_JSON", os.path.join(HERE, "centreline_sprint.json"))))
H_UP = max(p[2] for p in _J["prof"]); LINE_X, ROW_N, ROW_PITCH, ROW_HALF = 1000.0, 8, 76.0, 320.0      # start line; 8 cars side by side


def _smooth(P, K=64, n=9000, m=4000):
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


# a short rock tunnel just before the start straight, and two bridges on the raised road; mm after the start line
TUNNEL = dict(s0=29780.0, s1=30340.0, wall=16.0, height=112.0)       # clear height over the road; inside wall that far from the road edge
BRIDGES = [dict(kind="arch", s0=23560.0, s1=24760.0, rise=185.0), dict(kind="cable", s0=18300.0, s1=19500.0, tower=300.0)]
SPLIT_X = 1900.0; RALLY = (C[:, 0] < SPLIT_X) & (s < TUNNEL["s1"] + 60) & ~((Z < 1) & (s < 2500))       # cast rally road (as in ../rally.py), tarmac elsewhere and all over the start
PIT = dict(path=np.array([[-9e4, -9e4], [-9e4, -8.9e4]]), w=1.0); CAMS = []                 # no pit lane here: the start row is where cars are placed


def _features():
    m = (s >= TUNNEL["s0"]) & (s <= TUNNEL["s1"]); q = np.arange(0, len(C), 4); D = np.linalg.norm(C[m][::4][:, None] - C[q][None], axis=2); d = np.abs(s[m][::4][:, None] - s[q][None]); far = np.minimum(d, LAP - d) > 700
    ov = far & (D < TW / 2 + 60 + HW[q][None]); free = float((np.broadcast_to(Z[q], D.shape)[ov]).min() - DECK_T) if ov.any() else 9999.0; out = dict(tunnel_length_mm=round(TUNNEL["s1"] - TUNNEL["s0"]), tunnel_clear_height_mm=TUNNEL["height"], tunnel_free_space_above_mm=round(free), tunnel_edge_to_table_mm=round(float((np.minimum(C[m], [BX, BY] - C[m]).min(1) - TW / 2).min())), tunnel_time_s_at_1280=round((TUNNEL["s1"] - TUNNEL["s0"]) / 1280, 2))
    for b in BRIDGES:
        m = (s >= b["s0"]) & (s <= b["s1"]); D = np.linalg.norm(C[m][::4][:, None] - C[q][None], axis=2); under = far_ = np.abs(s[m][::4][:, None] - s[q][None]) > 700; z = Z[m][::4][:, None] - Z[q][None]
        out[b["kind"] + "_bridge"] = dict(length_mm=round(b["s1"] - b["s0"]), crosses_a_road=bool((under & (D < 60) & (z > 60)).any()), nothing_above=not bool((far_ & (D < TW / 2 + 60 + HW[q][None]) & (z < -20)).any()))
    return out


def _checks():
    i = np.arange(0, len(C), 3); Q, S, H, W = C[i], s[i], Z[i], HW[i]; D = np.linalg.norm(Q[:, None] - Q[None], axis=2); d = np.abs(S[:, None] - S[None]); d = np.minimum(d, LAP - d)
    dz = np.abs(H[:, None] - H[None]); far = d > 700; clear = max(CAR_H, RAIL_H) + DECK_T + 20; gap = D - W[:, None] - W[None]
    side = np.where(far & (dz < clear), gap, 1e9); a, b = np.unravel_index(np.argmin(side), side.shape); over = far & (gap < 40); above = far & (H[None] - H[:, None] >= clear) & (D < W[None])
    sg = np.sign(np.where(np.abs(k) > 1 / 3000, k, 0)); sg = sg[sg != 0]; rp = TAG == "ramp"; lapdeg = float(np.degrees((np.abs(k) * seg).sum()))
    return dict(lap_m=round(LAP / 1000, 2), track_width_mm=TW, start_width_mm=2 * ROW_HALF, min_centre_radius_mm=round(float(R[iR])), min_inner_edge_radius_mm=round(float(R[iR] - TW / 2)), car_turn_radius_mm=round(TURN_R),
                min_radius_on_ramps_mm=round(float(R[rp].min())), steepest_inside_line_pct=round(float(max(100 * r[4] / (1 - 137 / R[(s >= r[0]) & (s <= r[1])].min()) for r in RAMPS)), 1), ramps=[dict(s_m=round(r[0] / 1000, 1), length_m=round((r[1] - r[0]) / 1000, 2), to_mm=r[3], grade_pct=round(100 * r[4], 1)) for r in RAMPS],
                direction_changes=int((sg != np.roll(sg, 1)).sum()), turning_deg_per_m=round(lapdeg / LAP * 1000), min_gap_between_road_edges_mm=round(float(side[a, b])), gap_at=Q[a].round().tolist(), min_height_where_surfaces_overlap_mm=round(float(dz[over].min())), needed_height_mm=clear,
                min_edge_to_table_mm=round(float((np.minimum(C, [BX, BY] - C).min(1) - HW).min())), share_of_lap_under_a_deck=round(float(above.any(1).mean()), 2), line_to_corner1_m=round(float(s[(R < 900) & (s > 300)][0]) / 1000, 2))


info = {**_checks(), **_features()}


def draw(out):
    from PIL import Image, ImageDraw, ImageFont
    sys.path.append(os.path.join(HERE, "..")); F = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"; f = lambda z, b=0: ImageFont.truetype(F % ("-Bold" if b else ""), z)
    A = 2; W, H = 2200, 1500; im = Image.new("RGB", (W * A, H * A), (12, 14, 17)); dr = ImageDraw.Draw(im); ink, sil, volt, blue = (240, 242, 245), (180, 186, 194), (228, 255, 0), (0, 136, 255); sc = .36; ox, oy = 50, 120
    P = lambda x, y: ((ox + x * sc) * A, (oy + (BY - y) * sc) * A); tx = lambda x, y, t, z=17, b=0, c=ink, a="la": dr.text((x * A, y * A), t, font=f(z * A, b), fill=c, anchor=a)
    tx(50, 26, "VEXAR SPRINT", 34, 1); tx(50, 74, "TEST TRACK   table 4.0 x 3.0 m   |   lap %.1f m   |   road 320 mm, start 640 mm   |   tightest corner R %d mm" % (LAP / 1000, info["min_centre_radius_mm"]), 19, 0, sil)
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
    for g, c, t, dx, dy in ((TUNNEL, volt, "TUNNEL 0.56 m", 210, 0), (BRIDGES[0], blue, "ARCH BRIDGE 1.2 m", 0, -330), (BRIDGES[1], blue, "CABLE BRIDGE 1.2 m", 0, 330)):
        m = np.where((s >= g["s0"]) & (s <= g["s1"]))[0][::6]; t_ = np.gradient(C[m], axis=0); t_ /= np.linalg.norm(t_, axis=1, keepdims=True); n = np.c_[-t_[:, 1], t_[:, 0]]
        for sg in (-1, 1): dr.line([P(*p) for p in C[m] + sg * 178 * n], fill=c, width=7 * A)
        c0 = C[m[len(m) // 2]]
        w = dr.textlength(t, font=f(17 * A, 1)) / 2 + 12; a = P(c0[0], c0[1]); dr.rounded_rectangle([a[0] - w, a[1] - 26, a[0] + w, a[1] + 26], 10, fill=(12, 14, 17)); dr.text(a, t, font=f(17 * A, 1), fill=c, anchor="mm")
    x = 1545; y = 124
    def block(head, rows, c):
        nonlocal y; tx(x, y, head, 20, 1, c); y += 34
        for r_ in rows: tx(x, y, r_, 17, 0, ink); y += 27
        y += 20
    block("START", ["8 cars in one row, 76 mm apart", "Road narrows from 640 to 320 mm over 1.5 m", "First corner after %.1f m" % info["line_to_corner1_m"]], volt)
    block("LAP", ["Ground floor, then 130 mm, then 260 mm", "Ramps up 9 %, long ramp down 7.5 %", "12 direction changes (league track: 6)", "Brown: cast rally road.  Grey: tarmac"], ink)
    block("BRIDGES AND TUNNEL", ["Bridges cross roads below them", "Tunnel: 112 mm high, lit, windows,", "lift-off roof, no metal"], blue)
    y0 = 1250; tx(x, 760, "HEIGHT ALONG THE LAP", 20, 1); w, h, bx, by = 600, 150, x, 970
    dr.polygon([(bx * A, by * A)] + [((bx + a / LAP * w) * A, (by - b / H_UP * h) * A) for a, b in zip(s[::5], Z[::5])] + [((bx + w) * A, by * A)], fill=(40, 52, 72)); dr.line([((bx + a / LAP * w) * A, (by - b / H_UP * h) * A) for a, b in zip(s[::5], Z[::5])], fill=volt, width=3 * A)
    for m in range(0, 31, 5): tx(bx + m * 1000 / LAP * w, by + 8, "%d m" % m, 14, 0, sil, "ma")
    for z in (130, 260): tx(bx + 4, by - z / H_UP * h - 20, "%d mm" % z, 14, 0, sil)
    tx(50, 1222, "Audience side = bottom edge.  Design drawing and simulation only. Not built or tested on a real table.", 17, 0, sil); im = im.crop((0, 0, W * A, 1262 * A)); im.save(out)


if __name__ == "__main__": print(json.dumps(info)); len(sys.argv) > 1 and draw(sys.argv[1])
