"""VEXAR Circuit v2 ("Spiral") 6.0 x 2.5 m, 30 m lap: centreline, elevation, checks, plan drawing
with broadcast cameras and sponsor zones.
Run: python track_plan.py [out.png]   (needs numpy + Pillow)

Layout: three concentric rings of track, driven clockwise one after the other (outer -> middle -> inner),
joined by two S-bend lane changes ("jogs") at the back. From the inner ring the lap climbs a 10 % ramp and
crosses back to the outer ring on one bridge that passes over both jogs. Lanes are separated by low walls,
so a ring runs 340 mm (track 280 + wall 60) from its neighbour. One bridge, no tunnels."""
import math, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BX, BY = 6000.0, 2500.0          # table, mm
TW = 280.0                       # track width (~6 car widths, 12 m full scale)
WALL = 60.0                      # lane wall: 30 mm wall + 15 mm clear each side
PITCH = TW + WALL                # ring-to-ring centreline distance, 340
RC = 280.0                       # corner centre radius: inner edge 140 > car turning radius 132
EX, EY = 760.0, 226.0            # outer ring centreline from the short / long table edges (sets the lap to 30 m)
XM, DL = 3840.0, 1080.0          # jog positions on the back straight (before the mirror)
RX, PHIX = 500.0, 45.0           # bridge S: arc radius, angle
H_BR, RAMP_G, RAMP_R = 80.0, 0.10, 1200.0   # bridge height, ramp grade, slope-break radius (cad/ramp_check.py)
DS = 5.0                         # sample spacing, mm
CL = 120.0                       # clothoid easement at each corner entry and exit, mm (see _corner_tangent)


class _Turtle:
    def __init__(self, x, y, hd):
        self.p = np.array([x, y], float); self.h = math.radians(hd); self.pts = [self.p.copy()]; self.tag = ["straight"]

    def line(self, L, tag="straight"):
        n = max(1, int(round(L / DS))); d = np.array([math.cos(self.h), math.sin(self.h)])
        for i in range(1, n + 1):
            self.pts.append(self.p + d * L * i / n); self.tag.append(tag)
        self.p = self.pts[-1].copy()

    def arc(self, R, deg, tag="corner"):
        a = math.radians(deg); n = max(2, int(round(abs(a) * R / DS))); sg = 1 if deg > 0 else -1
        c = self.p + R * np.array([math.cos(self.h + sg * math.pi / 2), math.sin(self.h + sg * math.pi / 2)])
        a0 = self.h - sg * math.pi / 2
        for i in range(1, n + 1):
            t = a0 + a * i / n; self.pts.append(c + R * np.array([math.cos(t), math.sin(t)])); self.tag.append(tag)
        self.h += a; self.p = self.pts[-1].copy()

    def clothoid(self, L, k0, k1, tag="corner"):
        """Easement: curvature changes linearly from k0 to k1 (1/mm, + = left) over length L."""
        n = max(2, int(round(L / DS))); h = L / n
        for i in range(n):
            km = k0 + (k1 - k0) * (i + 0.5) / n
            self.h += km * h / 2; self.p = self.p + h * np.array([math.cos(self.h), math.sin(self.h)]); self.h += km * h / 2
            self.pts.append(self.p.copy()); self.tag.append(tag)

    def corner(self, R, deg, L, tag="corner"):
        """90-degree-type corner with clothoid entry and exit of length L each (L = 0: plain arc)."""
        sg = 1 if deg > 0 else -1
        if L <= 0: return self.arc(R, deg, tag)
        self.clothoid(L, 0.0, sg / R, tag)
        self.arc(R, deg - sg * math.degrees(L / R), tag)
        self.clothoid(L, sg / R, 0.0, tag)

    def jog(self, d, R, tag="jog"):
        ph = math.degrees(math.acos(1 - abs(d) / (2 * R))); sg = 1 if d > 0 else -1
        self.arc(R, sg * ph, tag); self.arc(R, -sg * ph, tag)


def _corner_tangent():
    """Distance from the corner's start to the vertex of its two straights (RC for a plain arc)."""
    t = _Turtle(0.0, 0.0, 0.0); t.corner(RC, 90, CL)
    return float(t.p[0])                                      # the exit heads +Y; its x is the vertex distance


TC = _corner_tangent()


def _build():
    x0 = [EX + i * PITCH for i in range(3)]; x1 = [BX - EX - i * PITCH for i in range(3)]
    y0 = [EY + i * PITCH for i in range(3)]; y1 = [BY - EY - i * PITCH for i in range(3)]
    Lj = 2 * RC * math.sin(math.acos(1 - PITCH / (2 * RC)))
    a = math.radians(PHIX); mid = (2 * PITCH - 2 * RX * (1 - math.cos(a))) / math.sin(a)
    SX = 2 * RX * math.sin(a) + mid * math.cos(a)
    xl = XM - DL; b = xl; a3 = b + SX
    t = _Turtle(a3, y0[0], 0.0)
    t.line(x1[0] - TC - a3, "ramp"); t.corner(RC, 90, CL)
    for i in range(3):
        if i: t.line(x1[i] - TC - t.p[0]); t.corner(RC, 90, CL)
        t.line(y1[i] - y0[i] - 2 * TC); t.corner(RC, 90, CL)
        t.line(x1[i] - x0[i] - 2 * TC); t.corner(RC, 90, CL)
        t.line(y1[i] - y0[i] - 2 * TC); t.corner(RC, 90, CL)
        if i == 0: t.line(XM - Lj - t.p[0]); t.jog(PITCH, RC)
        if i == 1: t.line(xl - t.p[0]); t.jog(PITCH, RC)
    t.line(b - t.p[0], "ramp")
    t.arc(RX, -PHIX, "bridge"); t.line(mid, "bridge"); t.arc(RX, PHIX, "bridge")
    P = np.array(t.pts[:-1]); tag = np.array(t.tag[:-1])
    P[:, 1] = BY - P[:, 1]                                   # mirror: long straight to the audience side, clockwise
    return P, tag


def _ramp_h(d):
    """Height at distance d (mm) from the end of the deck, along a 10 % ramp with R slope breaks."""
    th = math.atan(RAMP_G); lt = RAMP_R * math.sin(th); ht = RAMP_R * (1 - math.cos(th))
    lin = (H_BR - 2 * ht) / RAMP_G; L = 2 * lt + lin
    if d <= 0: return H_BR
    if d >= L: return 0.0
    u = L - d
    if u < lt: return RAMP_R - math.sqrt(RAMP_R ** 2 - u ** 2)
    if u < lt + lin: return ht + (u - lt) * RAMP_G
    v = L - u; return H_BR - (RAMP_R - math.sqrt(max(RAMP_R ** 2 - v ** 2, 0)))


RAMP_L = 2 * RAMP_R * math.sin(math.atan(RAMP_G)) + (H_BR - 2 * RAMP_R * (1 - math.cos(math.atan(RAMP_G)))) / RAMP_G
C0, TAG0 = _build()
START_X = 2300.0                                   # start/finish line on the main straight (cars run -X)
i0 = int(np.argmin(np.where(np.abs(C0[:, 1] - EY) < 1, np.abs(C0[:, 0] - START_X), 1e9)))
C, TAG = np.roll(C0, -i0, 0), np.roll(TAG0, -i0)   # lap starts on the line
seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.concatenate([[0], np.cumsum(seg)])[:-1]; LAP = seg.sum()
ib = np.where(TAG == "bridge")[0]; sb0, sb1 = s[ib[0]], s[ib[-1]]
Z = np.array([H_BR if sb0 <= q <= sb1 else _ramp_h(min((sb0 - q) % LAP, (q - sb1) % LAP)) for q in s])
d1 = (np.roll(C, -1, 0) - np.roll(C, 1, 0)) / 2; d2 = np.roll(C, -1, 0) - 2 * C + np.roll(C, 1, 0)
k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.linalg.norm(d1, axis=1) ** 3, 1e-9)
k = np.convolve(np.concatenate([k[-2:], k, k[:2]]), np.ones(5) / 5, "valid")   # tame the sample noise at arc joints
R = 1 / np.maximum(np.abs(k), 1e-9)
iR = int(np.argmin(R))
TURN_R = 61.5 / math.tan(math.radians(25))          # S-43 rear-axle turning radius at full lock, WB 61.5


def _checks():
    sub = np.arange(0, len(C), 2); Q, S, H = C[sub], s[sub], Z[sub]
    D = np.linalg.norm(Q[:, None] - Q[None], axis=2)
    dsv = np.abs(S[:, None] - S[None]); dsv = np.minimum(dsv, LAP - dsv)
    over = np.abs(H[:, None] - H[None]) >= 60           # a real overpass: one part on the deck, the other on the floor
    Dp = np.where((dsv < 1.6 * TW) | over, 1e9, D); i, j = np.unravel_index(np.argmin(Dp), Dp.shape)
    near = (D < TW) & (dsv >= 1.6 * TW)                 # parts whose surfaces overlap in plan
    under = float(np.abs(H[:, None] - H[None])[near].min()) if near.any() else None
    edge = min(C[:, 0].min(), BX - C[:, 0].max(), C[:, 1].min(), BY - C[:, 1].max())
    tight = (R < 0.95 * RC).sum()
    return dict(lap_m=round(LAP / 1000, 2), track_width_mm=TW, lane_pitch_mm=PITCH,
                min_centre_radius_mm=round(float(R[iR])), at=C[iR].round().tolist(),
                min_inner_edge_radius_mm=round(float(R[iR] - TW / 2)), car_turn_radius_mm=round(TURN_R),
                min_gap_between_track_centrelines_mm=round(float(Dp[i, j])), gap_at=[Q[i].round().tolist(), Q[j].round().tolist()],
                min_height_difference_where_surfaces_overlap_mm=under,
                min_centreline_to_table_edge_mm=round(float(edge)), bridge_h_mm=H_BR,
                bridge_deck_m=round((sb1 - sb0) / 1000, 2), ramp_m=round(RAMP_L / 1000, 2),
                ramp_tags=sorted(set(TAG[(Z > 0) & (Z < H_BR)].tolist())), samples_below_corner_radius=int(tight),
                corners_90=int(np.sum((TAG == "corner") & (np.roll(TAG, 1) != "corner"))), easement_mm=CL)


info = _checks()
if __name__ == "__main__":
    print(json.dumps(info))


# ------------------------------------------------------------------ pit lane (left end, outside ring 0's left side)
def _pit():
    """Pit lane: S-bend out of the left side, straight past the boxes, S-bend back in. Cars run +Y here."""
    xr = EX; xp = EX - 330.0                       # ring 0 left side, pit lane centreline
    yA = EY + TC; yB = BY - EY - TC                # straight part of the left side
    ph = math.acos(1 - (xr - xp) / (2 * RC)); Lj = 2 * RC * math.sin(ph)
    t = _Turtle(xr, yA, 90.0); t.jog(xr - xp, RC, "pit"); y_in = t.p[1]
    t.line(yB - Lj - t.p[1], "pit"); y_out = t.p[1]; t.jog(-(xr - xp), RC, "pit")
    return dict(x=xp, y0=y_in, y1=y_out, w=150.0, boxes=4, path=np.array(t.pts),
                length_m=round(float(np.sum(np.linalg.norm(np.diff(np.array(t.pts), axis=0), axis=1))) / 1000, 2))


PIT = _pit()

# ------------------------------------------------------------------ plan drawing
SC, MG, LEG = 0.30, 60, 560                       # px/mm, margin px, legend width px
VOLT, BLUE, SILVER, INK, GREY = (228, 255, 0), (0, 136, 255), (209, 213, 219), (232, 234, 236), (145, 148, 154)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f12, f14, f16, f22 = (ImageFont.truetype(F, n) for n in (12, 14, 16, 22)); b14, b18, b26 = (ImageFont.truetype(FB, n) for n in (14, 18, 26))


def P(x, y): return (MG + x * SC, MG + (BY - y) * SC)


_BR = C[TAG == "bridge"].mean(0)                   # bridge centre
CAMS = [  # id, x, y, heading deg (0=+X, 90=+Y), half-FOV deg, range mm, label
    ("C1", 3000, 1250, None, 0, 0, "SKY: truss, 2.4 m, top-down, whole table"),
    ("C2", 3000, 1250, None, 0, 0, "CABLE: wire cam 1.2 m over the long axis, 0.5-5.5 m travel"),
    ("C3", START_X - 60, 60, 0, 10, 1100, "GRID: low on the start gantry, head-on to the field"),
    ("C4", START_X, 20, 90, 14, 330, "FINISH: low at the line, 30 mm, high-fps photo finish"),
    ("C5", _BR[0] + 120, BY - 40, 260, 30, 760, "BRIDGE: 120 mm, a car over and two under in one frame"),
    ("C6", 5960, 1250, 180, 32, 700, "SPIRAL: right end, 200 mm, three rings side by side"),
    ("C7", 1640, 1250, 0, 40, 450, "INFIELD: 15 mm kerb cam in the inner ring"),
    ("C8", 520, 2440, 300, 28, 600, "JOG: back-left, the lane changes from outside"),
    ("C9", 120, 1250, 0, 34, 420, "PIT: 120 mm, boxes, releases, penalties"),
    ("C10", 3000, -40, None, 0, 0, "DRIVERS: race room, faces + phones (PiP)"),
]
SPON = [  # id, rect in mm (x0, y0, x1, y1), colour, label
    ("T", (START_X - 90, 60, START_X + 90, 380), (230, 190, 40), "TITLE: start/finish gantry + line"),
    ("T", (1840, 1155, 2460, 1345), (230, 190, 40), "TITLE: infield logo (sky cam)"),
    ("T", (3540, 1155, 4160, 1345), (230, 190, 40), "TITLE: infield logo (sky cam)"),
    ("S1", (2850, 1210, 3150, 1290), (230, 90, 60), "S1 infield centre + bridge parapets"),
    ("S2", (5640, 1060, 5760, 1440), (90, 160, 230), "S2 right-end barrier boards"),
    ("S3", (140, 2225, 520, 2335), (150, 110, 220), "S3 back-left corner boards"),
    ("S5", (40, PIT["y0"], 120, PIT["y1"]), (240, 140, 200), "S5 pit building + pit wall"),
    ("S6", (5500, 60, 5900, 140), (240, 240, 240), "S6 timing tower + fastest-lap graphic"),
    ("S7", (0, -70, 6000, -20), (200, 200, 120), "S7 table skirt (audience side) + driver room"),
]


def offset(Cx, d):
    t = np.roll(Cx, -1, 0) - np.roll(Cx, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], 1); return Cx + n * d


def band(dr, pts, w, col, closed=False):
    xy = [P(*p) for p in pts]
    if closed: xy = xy + xy[:1]
    dr.line(xy, fill=col, width=max(1, int(w * SC)), joint="curve")
    r = w * SC / 2
    for q in xy[::6]: dr.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)


def draw(out):
    W, H = int(BX * SC + 2 * MG + LEG), int(BY * SC + 2 * MG + 70)
    im = Image.new("RGB", (W, H), (12, 14, 17)); dr = ImageDraw.Draw(im)
    dr.rectangle([*P(0, BY), *P(BX, 0)], fill=(33, 37, 42), outline=GREY, width=2)
    n = len(C); onb = TAG == "bridge"; ramp = Z > 0.5
    # walls first (a wide light band under the whole lap), then the racing surface
    band(dr, C, TW + WALL, (92, 96, 104), True); band(dr, C, TW, (52, 55, 60), True)
    # pit lane
    pp = PIT["path"]; band(dr, pp, PIT["w"] + 30, (92, 96, 104)); band(dr, pp, PIT["w"], (44, 47, 52))
    for j in range(PIT["boxes"]):
        y = PIT["y0"] + 40 + j * (PIT["y1"] - PIT["y0"] - 80) / max(1, PIT["boxes"] - 1)
        dr.rectangle([*P(PIT["x"] - 260, y + 45), *P(PIT["x"] - 90, y - 45)], outline=BLUE, width=1)
    # kerbs on corner insides (alternate red/white)
    for side in (1, -1):
        e = offset(C, side * (TW / 2 - 6))
        for i in range(0, n, 3):
            if R[i] < 900 and np.sign(k[i]) == side and not onb[i]:
                q = P(*e[i]); dr.ellipse([q[0] - 2.5, q[1] - 2.5, q[0] + 2.5, q[1] + 2.5], fill=(210, 40, 40) if (i // 6) % 2 else (240, 240, 240))
    # ramps tinted, then the bridge deck drawn last on top with its parapets
    rp = C[ramp & ~onb]
    for q in rp[::2]:
        a = P(*q); r = TW * SC / 2 * 0.98; dr.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=(62, 66, 74))
    bl = C[onb]
    band(dr, bl, TW + 60, (14, 16, 19)); band(dr, bl, TW + 34, (125, 130, 138)); band(dr, bl, TW, (66, 70, 78))
    for side in (1, -1):
        e = offset(C, side * (TW / 2 + 12))[onb]; dr.line([P(*p) for p in e], fill=INK, width=2)
    # the two jogs pass under the deck: show their centrelines through it
    for i in np.where(TAG == "jog")[0][::4]:
        q = P(*C[i]); dr.ellipse([q[0] - 1.6, q[1] - 1.6, q[0] + 1.6, q[1] + 1.6], fill=VOLT)
    # centre dashes
    for i in range(0, n, 24):
        if not onb[i]: dr.line([P(*C[i]), P(*C[min(i + 10, n - 1)])], fill=(120, 124, 130), width=2)
    # start line + grid (cars run -X on the main straight, so the grid is to the right of the line)
    for j in range(10):
        a = P(START_X, EY - TW / 2 + j * TW / 10); dr.rectangle([a[0] - 4, a[1] - TW / 10 * SC, a[0] + 4, a[1]], fill=(255, 255, 255) if j % 2 else (0, 0, 0))
    for j in range(4):
        gx = START_X + 160 + j * 170; gy = EY + (60 if j % 2 else -60)
        dr.line([P(gx, gy - 45), P(gx, gy + 45)], fill=INK, width=2)
    # direction arrows, one per ring + the bridge
    for frac in (0.08, 0.38, 0.62, 0.82, 0.97):
        i = int(frac * n); a, b = C[i], C[(i + 10) % n]; dr.line([P(*a), P(*b)], fill=VOLT, width=4)
        tt = (b - a) / np.linalg.norm(b - a); nr = np.array([-tt[1], tt[0]])
        dr.polygon([P(*(b + tt * 60)), P(*(b - nr * 40)), P(*(b + nr * 40))], fill=VOLT)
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
            ov = Image.new("RGBA", im.size); ImageDraw.Draw(ov).polygon(pts, fill=(0, 136, 255, 55), outline=(0, 160, 255, 200))
            im.paste(ov, (0, 0), ov); dr = ImageDraw.Draw(im)
        if cid == "C2":
            dr.line([P(500, 1250), P(5500, 1250)], fill=BLUE, width=2); q = P(5500, 1250)
        
        dr.ellipse([q[0] - 13, q[1] - 13, q[0] + 13, q[1] + 13], fill=BLUE, outline=INK, width=2)
        dr.text(q, cid, font=f12, fill=(255, 255, 255), anchor="mm")
    dr.text(P(_BR[0] + 600, _BR[1] - 60), "BRIDGE h 80 mm (jogs dotted below)", font=b14, fill=INK, anchor="mm")
    dr.text(P(START_X, EY + 230), "START / FINISH", font=b14, fill=INK, anchor="mm")
    dr.text(P(PIT["x"], PIT["y1"] + 330), "PIT - 4 boxes", font=f12, fill=INK, anchor="mm")
    dr.text((MG, H - 50), "AUDIENCE SIDE (front)", font=b14, fill=GREY)
    dr.text((MG, 16), "VEXAR CIRCUIT v2 SPIRAL  6.0 x 2.5 m  |  lap %.1f m  |  track %d mm  |  corner R %d mm (car needs %d)  |  1:43 FPV"
            % (LAP / 1000, TW, RC, round(TURN_R)), font=b18, fill=INK)
    # legend
    lx = int(BX * SC + 2 * MG); y = MG
    dr.text((lx, y), "LAP ORDER", font=b18, fill=VOLT); y += 28
    for line in ("1 start, main straight (front), outer ring", "2 jog in at the back -> middle ring",
                 "3 jog in at the back -> inner ring", "4 10 % ramp up, bridge over both jogs",
                 "5 ramp down onto the outer ring"):
        dr.text((lx, y), line, font=f12, fill=INK); y += 19
    y += 14; dr.text((lx, y), "BROADCAST CAMERAS", font=b18, fill=BLUE); y += 28
    for cid, *_, lab in CAMS: dr.text((lx, y), f"{cid}  {lab}", font=f12, fill=INK); y += 19
    dr.text((lx, y), "+ every car's FPV as onboard (relayed, never a 2nd link)", font=f12, fill=INK); y += 30
    dr.text((lx, y), "SPONSORS (virtual, added to video)", font=b18, fill=(230, 190, 40)); y += 28
    seen = set()
    for sid, _, col, lab in SPON:
        if lab in seen: continue
        seen.add(lab); dr.text((lx, y), lab, font=f12, fill=col); y += 19
    im.save(out)


if __name__ == "__main__" and len(sys.argv) > 1:
    draw(sys.argv[1])
