"""Drawings of the league track.   python sheets2.py plan   |   python sheets2.py <dir with C1..C10.png>  -> summit_points.jpg, summit_cameras.jpg   (all in this folder)
The camera pictures come from ../../app_ui/web/photo.py with ADART=ads; the points are placed with the geometry of camera C1, which looks straight down."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import track_plan as T
FN = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"; F = lambda z, b=1: ImageFont.truetype(FN % ("-Bold" if b else ""), int(z)); BLUE, VOLT, INK, W_, SIL = (0, 136, 255), (228, 255, 0), (12, 14, 17), (240, 242, 245), (180, 186, 194)
short = lambda c: c[6].split(",")[0].split(" and ")[0]


def pill(dr, x, y, t, c, k, z): w = dr.textlength(t, font=F(z)) / 2 + z * .5; dr.rounded_rectangle([x - w, y - z * .78, x + w, y + z * .78], z * .78, fill=c, outline=INK, width=3); dr.text((x, y), t, font=F(z), fill=k, anchor="mm")


def plan(out):
    d = T.checks(); A = 2; W, H = 2140, 1480; im = Image.new("RGB", (W * A, H * A), INK); dr = ImageDraw.Draw(im); sc, ox, oy = .34, 50, 120; C, Z, HW, s, N = T.C, T.Z, T.HW, T.s, len(T.C)
    P = lambda x, y: ((ox + x * sc) * A, (oy + (T.BY - y) * sc) * A); tx = lambda x, y, t, z=17, b=0, c=W_, a="la": dr.text((x * A, y * A), t, font=F(z * A, b), fill=c, anchor=a); nr = np.roll(C, -1, 0) - np.roll(C, 1, 0); nr /= np.linalg.norm(nr, axis=1, keepdims=True); nr = np.c_[-nr[:, 1], nr[:, 0]]
    tx(50, 26, "VEXAR SUMMIT", 34, 1); tx(50, 74, "LEAGUE TRACK, locked 2026-12-30   table 6.0 x 2.5 m, three floors   |   lap %.1f m   |   road 320 mm, start 500 mm   |   tightest corner R %d mm" % (d["lap_m"], d["min_centre_radius_mm"]), 19, 0, SIL)
    dr.rectangle([*P(0, T.BY), *P(T.BX, 0)], fill=(24, 28, 34), outline=(90, 96, 104), width=3); m = 6
    for i in sorted(range(0, N, m), key=lambda i: Z[i]):       # low roads first, so that a high road covers them
        j = (i + m) % N; t = (C[j] - C[i]) * .12; base = np.array((122, 98, 70) if T.RALLY[i] else (70, 80, 96)) * (.62 + .75 * Z[i] / T.H_UP)
        for w, c in ((14, INK), (0, tuple(int(min(255, v)) for v in base))): a, b = (C[i], C[j]) if w else (C[i] - t, C[j] + t); dr.polygon([P(*(a + nr[i] * (HW[i] + w))), P(*(b + nr[j] * (HW[j] + w))), P(*(b - nr[j] * (HW[j] + w))), P(*(a - nr[i] * (HW[i] + w)))], fill=c)
    for i in range(110, N, 110):
        n = nr[i]; t = np.array([n[1], -n[0]])
        if not ((np.linalg.norm(C - C[i], axis=1) < HW) & (Z > Z[i] + 40)).any(): dr.polygon([P(*(C[i] + t * 42)), P(*(C[i] - t * 26 + n * 26)), P(*(C[i] - t * 26 - n * 26))], fill=W_)
    for y in range(16):
        for q in range(2): x, y0, h = T.LINE_X + (q - 1) * 26, T.START_Y - T.ROW_HALF + y * T.ROW_HALF / 8, T.ROW_HALF / 8; dr.rectangle([*P(x, y0 + h), *P(x + 26, y0)], fill=W_ if (y + q) % 2 else INK)
    for n_, y in enumerate(T.ROW): dr.rounded_rectangle([*P(T.LINE_X - 135, y + 23), *P(T.LINE_X - 42, y - 23)], 8, fill=VOLT); dr.text(P(T.LINE_X - 89, y), str(n_ + 1), font=F(13 * A), fill=INK, anchor="mm")
    for t, p in (("GORGE", (2420, 640)), ("WATERFALL", (1330, 1130)), ("TOWN", (4560, 1010)), ("RED ARCH", (T._over(T.ARCH[0] + T.ARCH[1] / 2, 0)[0], T._over(T.ARCH[0] + T.ARCH[1] / 2, 0)[1] - 110)), ("SUSPENSION BRIDGE", (T._over(T.SUSP[0] + T.SUSP[1] / 2, 0)[0], T._over(T.SUSP[0] + T.SUSP[1] / 2, 0)[1] - 100))):
        w = dr.textlength(t, font=F(13 * A)) / 2 + 10; a = P(*p); dr.rounded_rectangle([a[0] - w, a[1] - 22, a[0] + w, a[1] + 22], 10, fill=INK); dr.text(a, t, font=F(13 * A), fill=W_, anchor="mm")
    for c in T.CAMS:
        p = np.array(c[1:3], float); v = np.array(c[4][:2], float) - p; h = math.atan2(v[1], v[0]); w_ = math.radians(c[5] / 2); q0 = p + (np.array([0, -330.]) if c[0] == "C1" else 0)
        if c[0] != "C1": dr.line([P(*(p + 330 * np.array([math.cos(h + q), math.sin(h + q)]))) if q else P(*p) for q in (-w_, 0, w_)], fill=BLUE, width=2 * A)
        pill(dr, *P(*q0), c[0], BLUE, (255, 255, 255), 14 * A)
    for a in T.ADS: p = np.array(a["c"][:2], float) + dict(AD1=(150, 420), AD4=(210, 150), AD8=(0, -60), AD11=(420, 0)).get(a["id"], (0, 0)); pill(dr, *P(p[0], min(max(p[1], -20), T.BY + 30)), a["id"], VOLT, INK, 14 * A)
    y = 1010
    def col(x, head, rows, c):
        tx(x, y, head, 19, 1, c)
        for i, r in enumerate(rows): tx(x, y + 34 + 25 * i, r, 16)
    col(50, "ADVERTISING POINTS", ["%s  %s" % (a["id"], a["name"]) for a in T.ADS], VOLT); col(420, "CAMERAS", ["%s  %s" % (c[0], c[6]) for c in T.CAMS], BLUE); tx(420, y + 300, "plus the camera in every car", 16, 0, SIL)
    col(960, "LAP", ["6 cars in one row, then 500 to 320 mm road", "First corner %.1f m after the line" % d["line_to_corner1_m"], "Ramps up 5.7 % and 7.5 %, down 7.5 %", "%d bends of 20 degrees or more" % d["bends_of_20_deg_or_more"], "Rally on %d %% of the lap, three stages" % round(100 * d["rally_share"]), "Brown: rally road. Grey: tarmac"], W_)
    w, h, bx, by = 620, 170, 1450, 1290; tx(bx, y, "HEIGHT ALONG THE LAP", 19, 1); pt = [((bx + a / T.LAP * w) * A, (by - b / T.H_UP * h) * A) for a, b in zip(s[::5], Z[::5])]; dr.polygon([(bx * A, by * A)] + pt + [((bx + w) * A, by * A)], fill=(40, 52, 72)); dr.line(pt, fill=W_, width=3 * A)
    for q in range(0, 35, 5): tx(bx + q * 1000 / T.LAP * w, by + 8, "%d m" % q, 14, 0, SIL, "ma")
    for z in (130, 260): tx(bx + 4, by - z / T.H_UP * h - 20, "%d mm" % z, 14, 0, SIL)
    tx(960, 1395, "Audience side = bottom edge. Boards are plain panels in the hangar; logos are added in the video only.", 16, 0, SIL); tx(960, 1420, "Design drawing and simulation only. Not built or tested on a real table.", 16, 0, SIL); im.resize((W, H), Image.LANCZOS).save(out, quality=92)


def photos(D):
    W, H = 1920, 800; im = Image.open(os.path.join(D, "C1.png")).convert("RGB").resize((W, 1080), Image.LANCZOS).crop((0, 140, W, 140 + H)); out = Image.new("RGB", (W, H + 333), INK); out.paste(im, (0, 0)); dr = ImageDraw.Draw(out); c1 = T.CAMS[0]; f = W / 2 / math.tan(math.radians(c1[5] / 2))
    px = lambda x, y, z: (W / 2 + f * (x - c1[1]) / (c1[3] - z), H / 2 - f * (y - c1[2]) / (c1[3] - z))
    OFF = dict(AD1=(40, -70), AD4=(-70, 46), C10=(56, -40), AD10=(-30, 0), AD6=(-20, 44), C3=(40, 30), C4=(-10, 34), AD8=(40, 40), AD3=(50, 34), C5=(0, 24), C7=(-50, 40), AD2=(-60, -20), C8=(40, -10), C9=(70, 40))
    for grp, c, k in (([(a["id"], *a["c"]) for a in T.ADS], VOLT, INK), ([q[:4] for q in T.CAMS], BLUE, (255, 255, 255))):
        for n, x, y, z in grp:
            if n == "C1": pill(dr, W / 2, 26, "C1  2.4 m above the centre", c, k, 18); continue
            x, y = px(x, y, z); dx, dy = OFF.get(n, (0, 0)); x, y = min(max(x, 6), W - 6), min(max(y, 6), H - 6); X, Y = min(max(x + dx, 34), W - 34), min(max(y + dy, 20), H - 18)
            if dx or dy: dr.line([x, y, X, Y], fill=c, width=3); dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=c)
            pill(dr, X, Y, n, c, k, 21)
    y0 = H + 22; dr.text((40, y0), "ADVERTISING  13 points", font=F(22), fill=VOLT); dr.text((1010, y0), "CAMERAS  10 fixed, plus one in every car", font=F(22), fill=BLUE)
    for i, t in enumerate(["%s  %s" % (a["id"], a["name"]) for a in T.ADS]): dr.text((40 + i // 7 * 460, y0 + 42 + i % 7 * 34), t, font=F(19, 0), fill=W_)
    for i, t in enumerate(["%s  %s" % (c[0], short(c)) for c in T.CAMS]): dr.text((1010 + i // 7 * 480, y0 + 42 + i % 7 * 34), t, font=F(19, 0), fill=W_)
    out.save(os.path.join(HERE, "summit_points.jpg"), quality=90); S = Image.new("RGB", (4 * 484 + 26, 3 * 304 + 14), INK); dr = ImageDraw.Draw(S)
    for i, c in enumerate(T.CAMS): x, y = 15 + i % 4 * 484, 10 + i // 4 * 304; S.paste(Image.open(os.path.join(D, c[0] + ".png")).convert("RGB").resize((470, 264), Image.LANCZOS), (x, y)); dr.text((x + 2, y + 270), "%s  %s" % (c[0], short(c)), font=F(15, 0), fill=W_)
    S.save(os.path.join(HERE, "summit_cameras.jpg"), quality=90)


if __name__ == "__main__": plan(os.path.join(HERE, "summit_plan.jpg")) if sys.argv[1] == "plan" else photos(sys.argv[1])
