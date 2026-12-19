"""VEXAR Circuit 6.0 x 2.5 m: centreline, checks, plan drawing with broadcast cameras and sponsor zones.
Run: python track_plan.py [out.png]   (needs numpy + Pillow)"""
import math, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BX, BY = 6000.0, 2500.0          # table, mm
TW = 280.0                       # track width (~6 car widths, 12 m full scale)
# centreline waypoints, driving order (figure-8: left lobe clockwise, right lobe anticlockwise)
WP = [(3000, 1250), (2620, 720), (2180, 400), (1500, 330), (850, 345), (430, 640), (320, 1250), (430, 1860),
      (850, 2155), (1500, 2170), (2180, 2100), (2620, 1780),
      (3000, 1250), (3380, 720), (3820, 400), (4500, 330), (5150, 345), (5560, 620), (5690, 1080),
      (5560, 1700), (5150, 2120), (4800, 2175), (4430, 2100), (4040, 2170), (3700, 2080), (3380, 1780)]
BRIDGE_LEG = 1                   # waypoint 12 (2nd pass of the crossing) is on the bridge


def catmull(pts, n=60):
    P = np.array(pts, float); N = len(P); out = []
    for i in range(N):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % N], P[(i + 2) % N]
        t0 = 0; t1 = t0 + np.linalg.norm(p1 - p0) ** .5; t2 = t1 + np.linalg.norm(p2 - p1) ** .5; t3 = t2 + np.linalg.norm(p3 - p2) ** .5
        for t in np.linspace(t1, t2, n, endpoint=False):
            A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
            B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return np.array(out)


C = catmull(WP)
seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.concatenate([[0], np.cumsum(seg)])[:-1]; LAP = seg.sum()
d1 = (np.roll(C, -1, 0) - np.roll(C, 1, 0)) / 2; d2 = np.roll(C, -1, 0) - 2 * C + np.roll(C, 1, 0)
k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.linalg.norm(d1, axis=1) ** 3, 1e-9)
R = 1 / np.maximum(np.abs(k), 1e-9)
iR = int(np.argmin(R))
# separation of non-adjacent parts (exclude the bridge crossing)
X0 = np.array([3000, 1250.0]); far = np.linalg.norm(C - X0, axis=1) > 420
sub = np.arange(0, len(C), 3); best = (1e9, None)
for i in sub:
    if not far[i]: continue
    dd = np.linalg.norm(C[sub] - C[i], axis=1); ds = np.abs(s[sub] - s[i]); ds = np.minimum(ds, LAP - ds)
    m = (ds > 1200) & far[sub]
    if m.any():
        j = sub[m][np.argmin(dd[m])]; v = np.linalg.norm(C[j] - C[i])
        if v < best[0]: best = (v, (C[i].round(), C[j].round()))
edge = min(C[:, 0].min(), BX - C[:, 0].max(), C[:, 1].min(), BY - C[:, 1].max())
TURN_R = 61.5 / math.tan(math.radians(25))          # S-43 rear-axle turning radius at full lock, WB 61.5
info = dict(lap_m=round(LAP / 1000, 2), min_centre_radius_mm=round(R[iR]), at=C[iR].round().tolist(),
            min_inner_edge_radius_mm=round(R[iR] - TW / 2), car_turn_radius_mm=round(TURN_R),
            min_gap_between_track_centrelines_mm=round(best[0]), gap_at=[p.tolist() for p in best[1]],
            min_centreline_to_table_edge_mm=round(edge))
if __name__ == "__main__":
    print(json.dumps(info))


# ------------------------------------------------------------------ plan drawing
SC, MG, LEG = 0.30, 60, 520                       # px/mm, margin px, legend width px
TEAL, GREY, INK = (38, 142, 147), (145, 140, 142), (232, 234, 236)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f12, f14, f16, f22 = (ImageFont.truetype(F, n) for n in (12, 14, 16, 22)); b14, b18, b26 = (ImageFont.truetype(FB, n) for n in (14, 18, 26))


def P(x, y): return (MG + x * SC, MG + (BY - y) * SC)


START_X = 1700.0                                   # start/finish line on the main straight (cars run -X)
PIT = dict(y=640.0, x0=2150.0, x1=760.0, w=150.0)  # pit lane inside the main straight, entry before the line
CAMS = [  # id, x, y, heading deg (0=+X, 90=+Y), half-FOV deg, range mm, label
    ("C1", 3000, 1250, None, 0, 0, "SKY: truss, 2.4 m, top-down, whole table"),
    ("C2", 3000, 1250, None, 0, 0, "CABLE: wire cam 1.2 m over the long axis, 0.5-5.5 m travel"),
    ("C3", 1640, 330, 0, 10, 1100, "GRID: on the start gantry, 250 mm, head-on to the field"),
    ("C4", 1700, 60, 90, 16, 420, "FINISH: low at the line, 30 mm, high-fps photo finish + slo-mo"),
    ("C5", 3330, 960, 128, 28, 600, "BRIDGE: 120 mm, crossing - cars over and under in one frame"),
    ("C6", 5900, 1080, 180, 30, 700, "HAIRPIN: outside, 200 mm, braking + overtakes"),
    ("C7", 620, 1250, 180, 40, 500, "KERB: carousel apex, 15 mm, inside kerb"),
    ("C8", 4430, 1750, 90, 32, 650, "CHICANE: 250 mm, the bus-stop from inside"),
    ("C9", 1450, 900, 270, 38, 450, "PIT: 120 mm, boxes, releases, penalties"),
    ("C10", 3000, 2440, None, 0, 0, "DRIVERS: race room, faces + phones (PiP)"),
]
SPON = [  # id, polygon or rect in mm, colour, label
    ("T", (1560, 160, 1720, 500), (230, 190, 40), "TITLE: start/finish gantry + line"),
    ("T", (1150, 1000, 1850, 1500), (230, 190, 40), "TITLE: infield logo (sky cam)"),
    ("T", (4200, 1000, 4950, 1500), (230, 190, 40), "TITLE: infield logo (sky cam)"),
    ("S1", (2850, 1150, 3150, 1350), (230, 90, 60), "S1 bridge parapets"),
    ("S2", (5880, 620, 5960, 1560), (90, 160, 230), "S2 hairpin barrier boards"),
    ("S3", (40, 700, 120, 1800), (150, 110, 220), "S3 carousel barrier boards"),
    ("S4", (4150, 2300, 4700, 2380), (80, 200, 120), "S4 chicane arch / boards"),
    ("S5", (900, 740, 2050, 800), (240, 140, 200), "S5 pit building + pit wall"),
    ("S6", (2300, 560, 2420, 1000), (240, 240, 240), "S6 timing tower + fastest-lap graphic"),
    ("S7", (0, -70, 6000, -20), (200, 200, 120), "S7 table skirt (audience side) + driver room"),
]


def offset(C, d):
    t = np.roll(C, -1, 0) - np.roll(C, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], 1); return C + n * d


def band(dr, pts, w, col):
    xy = [P(*p) for p in pts]; dr.line(xy, fill=col, width=int(w * SC), joint="curve")
    r = w * SC / 2
    for q in xy[::4]: dr.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)


def draw(out):
    W, H = int(BX * SC + 2 * MG + LEG), int(BY * SC + 2 * MG + 70)
    im = Image.new("RGB", (W, H), (14, 16, 19)); dr = ImageDraw.Draw(im)
    dr.rectangle([*P(0, BY), *P(BX, 0)], fill=(33, 37, 42), outline=GREY, width=2)
    # crossing: ground leg first, bridge leg drawn last on top
    n = len(C); i2 = 12 * 60                     # second pass of the crossing (waypoint 12) is the bridge
    bridge = (np.arange(n) > i2 - 95) & (np.arange(n) < i2 + 95)               # deck + 10 % ramps, ~0.9 m each side
    band(dr, C, TW + 40, (70, 74, 80)); band(dr, C, TW, (52, 55, 60))
    # kerbs on corner insides
    for side in (1, -1):
        e = offset(C, side * (TW / 2 - 6))
        for i in range(0, n, 3):
            if R[i] < 900 and np.sign(k[i]) == side:
                q = P(*e[i]); dr.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], fill=(210, 40, 40) if (i // 3) % 2 else (240, 240, 240))
    # bridge leg on top
    bl = C[bridge]
    band(dr, bl, TW + 50, (20, 22, 25)); band(dr, bl, TW + 30, (110, 115, 122)); band(dr, bl, TW, (60, 64, 70))
    for side in (1, -1):
        e = offset(C, side * (TW / 2 + 12))[bridge]; dr.line([P(*p) for p in e], fill=INK, width=2)
    # centre dashes
    for i in range(0, n, 12):
        dr.line([P(*C[i]), P(*C[min(i + 5, n - 1)])], fill=(120, 124, 130), width=2)
    # pit lane
    p = PIT; dr.rectangle([*P(p["x1"], p["y"] + p["w"] / 2), *P(p["x0"], p["y"] - p["w"] / 2)], fill=(44, 47, 52))
    dr.line([P(p["x0"] + 150, 470), P(p["x0"], p["y"])], fill=(44, 47, 52), width=int(p["w"] * SC))
    dr.line([P(p["x1"], p["y"]), P(p["x1"] - 170, 470)], fill=(44, 47, 52), width=int(p["w"] * SC))
    dr.line([P(p["x1"], p["y"] - p["w"] / 2 - 15), P(p["x0"], p["y"] - p["w"] / 2 - 15)], fill=INK, width=2)  # pit wall
    for j in range(8):
        x = p["x1"] + 120 + j * 150; dr.rectangle([*P(x, p["y"] + 60), *P(x + 110, p["y"] + 10)], outline=TEAL, width=1)
    # start line + grid (cars run -X, so the grid is to the right of the line)
    for j in range(10):
        a = P(START_X, 330 - TW / 2 + j * TW / 10); dr.rectangle([a[0] - 4, a[1] - TW / 10 * SC, a[0] + 4, a[1]], fill=(255, 255, 255) if j % 2 else (0, 0, 0))
    for j in range(8):
        gx = START_X + 140 + j * 150; gy = 330 + (55 if j % 2 else -55)
        dr.line([P(gx, gy - 45), P(gx, gy + 45)], fill=INK, width=2)
    # direction arrows
    for i in (200, 520, 940, 1300):
        a, b = C[i], C[i + 8]; dr.line([P(*a), P(*b)], fill=TEAL, width=4)
        t = (b - a) / np.linalg.norm(b - a); nrm = np.array([-t[1], t[0]])
        dr.polygon([P(*(b + t * 60)), P(*(b - nrm * 40)), P(*(b + nrm * 40))], fill=TEAL)
    # sponsors
    for sid, (x0, y0, x1, y1), col, lab in SPON:
        dr.rectangle([*P(x0, y1), *P(x1, y0)], outline=col, width=3)
        q = P((x0 + x1) / 2, (y0 + y1) / 2); dr.text(q, sid, font=b18 if sid == "T" else b14, fill=col, anchor="mm")
    # cameras
    for cid, x, y, hd, hf, rg, lab in CAMS:
        q = P(x, y)
        if hd is not None:
            a0, a1 = math.radians(hd - hf), math.radians(hd + hf)
            pts = [q] + [P(x + rg * math.cos(a), y + rg * math.sin(a)) for a in np.linspace(a0, a1, 12)]
            ov = Image.new("RGBA", im.size); ImageDraw.Draw(ov).polygon(pts, fill=(38, 142, 147, 60), outline=(0, 200, 210, 200))
            im.paste(ov, (0, 0), ov); dr = ImageDraw.Draw(im)
        if cid == "C2":
            dr.line([P(500, 1250), P(5500, 1250)], fill=(0, 200, 210), width=2); q = P(5500, 1250)
        if cid == "C1": q = P(3000, 2000)
        dr.ellipse([q[0] - 13, q[1] - 13, q[0] + 13, q[1] + 13], fill=TEAL, outline=INK, width=2)
        dr.text(q, cid, font=f12, fill=(255, 255, 255), anchor="mm")
    dr.text(P(3000, 1250 - 330), "BRIDGE  h 80 mm", font=b14, fill=INK, anchor="mm")
    dr.text(P(START_X, 140), "START / FINISH", font=b14, fill=INK, anchor="mm")
    dr.text(P(1080, PIT["y"] + 230), "PIT LANE - 8 boxes", font=f12, fill=INK, anchor="mm")
    dr.text((MG, H - 50), "AUDIENCE SIDE (front)", font=b14, fill=GREY)
    dr.text((MG, 16), "VEXAR CIRCUIT  6.0 x 2.5 m  |  lap %.1f m  |  track 280 mm  |  min radius %d mm (car needs %d)  |  1:43 FPV" % (LAP / 1000, R[iR], TURN_R), font=b18, fill=INK)
    # legend
    lx = int(BX * SC + 2 * MG); y = MG
    dr.text((lx, y), "BROADCAST CAMERAS", font=b18, fill=TEAL); y += 30
    for cid, *_, lab in CAMS: dr.text((lx, y), f"{cid}  {lab}", font=f12, fill=INK); y += 20
    dr.text((lx, y), "+ every car's FPV as onboard (relayed, never a 2nd link)", font=f12, fill=INK); y += 34
    dr.text((lx, y), "SPONSORS ON TRACK", font=b18, fill=(230, 190, 40)); y += 30
    seen = set()
    for sid, _, col, lab in SPON:
        if lab in seen: continue
        seen.add(lab); dr.text((lx, y), lab, font=f12, fill=col); y += 20
    im.save(out)


if __name__ == "__main__" and len(sys.argv) > 1:
    draw(sys.argv[1])
