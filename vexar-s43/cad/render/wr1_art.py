"""Livery artwork for WR-1, as projection images at 1000 px per real metre:  python wr1_art.py <out dir>
Three brand designs (owner 2026-12-24): team (Obsidian, volt + blue swoosh), blue (Signal Blue + silver), signature (silver + Obsidian, one volt line).
Pictures only: the printed shell itself stays plain white. Artwork comes from brand_vec.json / BRAND.md v2; no real team's livery is copied."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import CubicSpline
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); import shell_wr1 as W
V = json.load(open(os.path.join(HERE, "..", "brand_vec.json"))); PX, SS = 1000, 2
OB, VO, BL, SI, WH = "#0C0E11", "#E4FF00", "#0088FF", "#D1D5DB", "#F2F4F6"
X0, X1, Z0, Z1, Y1 = -1.1, 3.5, .1, 1.5, 1.0


class Sheet:
    """Drawing in metres: side sheet (x, z), top sheet (x, y), end sheets (y, z). flip mirrors u, so lettering reads right on the other flank."""
    def __init__(s, u0, u1, v0, v1): s.b = (u0, u1, v0, v1); s.im = Image.new("RGBA", (int((u1 - u0) * PX * SS), int((v1 - v0) * PX * SS))); s.d = ImageDraw.Draw(s.im)
    def p(s, q): q = np.asarray(q, float); return [tuple(a) for a in np.c_[(q[:, 0] - s.b[0]) * PX * SS, (s.b[3] - q[:, 1]) * PX * SS]]
    def poly(s, q, c): s.d.polygon(s.p(q), fill=c)
    def band(s, pts, w, c):
        """A swoosh: spline centre line, half-width given at each point."""
        pts = np.asarray(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; T = np.linspace(0, t[-1], 300); f = CubicSpline(t, pts); q = f(T); n = f(T, 1); n = np.c_[-n[:, 1], n[:, 0]] / np.linalg.norm(n, axis=1)[:, None]; h = np.interp(T, t, w)[:, None]
        s.poly(np.r_[q + n * h, (q - n * h)[::-1]], c)
    def art(s, key, c, at, width, rot=0, flip=1):
        for e, hs in V[key]:
            e = np.asarray(e, float); a = np.radians(rot); q = e @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) * width; s.poly(np.c_[at[0] + flip * q[:, 0], at[1] + q[:, 1]], c)
    def emblem(s, cv, c1, c2, at, width, rot=0, flip=1):
        k = lambda q: np.c_[(np.asarray(q, float)[:, 0] - 450) / 860, (np.asarray(q, float)[:, 1] - 296) / 860]
        def arc(q): q = k(q); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** .5)]; return CubicSpline(t, q)(np.linspace(0, t[-1], 80))
        a = np.radians(rot); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        for q, c in ((k(W._V), cv), (np.r_[arc(W._VOLT[0]), arc(W._VOLT[1])], c1), (np.r_[arc(W._BLUE[0]), arc(W._BLUE[1])], c2)):
            q = q @ R * width; s.poly(np.c_[at[0] + flip * q[:, 0], at[1] + q[:, 1]], c)
    def num(s, txt, at, h, c, edge, flip=1, rot=0):
        f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf", int(h * PX * SS / .73)); m = Image.new("RGBA", (int(h * 3.2 * PX * SS), int(h * 1.8 * PX * SS))); ImageDraw.Draw(m).text((m.width / 2, m.height / 2), txt, font=f, fill=c, stroke_width=int(h * .055 * PX * SS), stroke_fill=edge, anchor="mm")
        if flip < 0: m = m.transpose(Image.FLIP_LEFT_RIGHT)
        if rot: m = m.rotate(rot, expand=True)
        (x, y), = s.p([at]); s.im.alpha_composite(m, (int(x - m.width / 2), int(y - m.height / 2)))
    def save(s, n): s.im.resize((s.im.width // SS, s.im.height // SS), Image.LANCZOS).save(n)


BON = [(-.80, .335), (-.62, .400), (-.3, .530), (.10, .640), (.36, .700)]
bonnet = [(-.80 + .108 * y ** 2, y) for y in np.linspace(-.335, .335, 21)] + BON + [(.36, -.700)] + [(x, -y) for x, y in BON[::-1]]


def make(name, out):
    for f, tag in ((1, "R"), (-1, "L")):                        # R: seen from y < 0 the nose is left; L: mirrored lettering, same shapes
        s = Sheet(X0, X1, Z0, Z1)
        if name == "team":
            s.band([(-.60, .40), (.35, .47), (1.35, .55), (2.15, .68), (2.80, .855)], [.004, .055, .100, .095, .004], VO); s.poly([(X0, .1), (-.36, .1), (-.36, .245), (X0, .245)], VO); s.band([(.30, .335), (1.20, .375), (2.05, .46), (2.70, .62), (3.22, .85)], [.003, .026, .044, .044, .003], BL)
            s.art("wordmark", WH, (1.03, .405), .62, 0, f); s.num("01", (1.10, .715), .20, WH, OB, f)
        elif name == "blue":
            s.poly([(X0, .1), (X1, .1), (X1, .60), (2.70, .50), (1.60, .375), (.40, .325), (X0, .30)], WH); s.band([(-.9, .335), (.40, .360), (1.60, .415), (2.70, .55), (3.45, .67)], [.010, .014, .017, .020, .02], OB)
            s.art("wordmark", WH, (1.10, .585), .98, 0, f); s.num("43", (1.84, .700), .14, WH, OB, f)
        else:
            s.poly([(-.36, .1), (X1, .1), (X1, .43), (2.52, .43), (.0, .335), (-.36, .335)], OB); s.poly([(X0, .1), (-.36, .1), (-.36, .245), (X0, .245)], OB); s.band([(.0, .350), (2.52, .445), (3.45, .445)], [.008] * 3, VO)
            s.poly([(.38, .893), (2.60, .905), (2.86, .955), (2.86, 1.6), (.2, 1.6)], OB)
            s.emblem(OB, OB, "#8b9198", (1.05, .665), .36, 0, f)
        s.save(f"{out}/{name}_{tag}.png")
    t = Sheet(X0, X1, -Y1, Y1)                                  # u = x, v = y; text turned so it reads from the front of the car
    if name == "team":
        t.band([(-.90, -.02), (-.45, .10), (.0, .30), (.40, .62)], [.004, .070, .080, .01], VO); t.band([(-.84, .12), (-.45, .27), (-.12, .44), (.10, .60)], [.003, .026, .028, .004], BL); t.num("01", (1.98, 0), .44, WH, OB, 1, -90)
    elif name == "blue":
        t.poly(bonnet, OB); t.poly([(X0, -.09), (X1, -.09), (X1, .09), (X0, .09)], (0, 0, 0, 0)); t.num("43", (1.95, 0), .42, WH, OB, 1, -90)
    else:
        t.poly(bonnet, OB); t.poly([(-.95, -.52), (.6, -.52), (.6, -.505), (-.95, -.505)], (0, 0, 0, 0)); t.emblem(SI, VO, SI, (1.95, 0), .55, -90, 1)
    t.save(f"{out}/{name}_T.png")
    e = Sheet(-1.0, 1.0, Z0, Z1); b = Sheet(-1.0, 1.0, Z0, Z1)
    if name == "team": e.poly([(-1, .1), (1, .1), (1, .245), (-1, .245)], VO); b.art("wordmark", WH, (0, .70), .44)
    elif name == "blue": e.poly([(-1, .1), (1, .1), (1, .30), (-1, .30)], WH); b.poly([(-1, .1), (1, .1), (1, .52), (-1, .52)], WH); b.art("wordmark", WH, (0, .70), .44)
    else: e.poly([(-1, .1), (1, .1), (1, .245), (-1, .245)], OB); b.poly([(-1, .1), (1, .1), (1, .43), (-1, .43)], OB); b.art("wordmark", WH, (0, .70), .44)
    e.save(f"{out}/{name}_F.png"); b.save(f"{out}/{name}_B.png")


if __name__ == "__main__":
    for n in ("team", "blue", "signature"): make(n, sys.argv[1])
