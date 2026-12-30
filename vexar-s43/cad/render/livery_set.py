"""Livery set 2026 for WR-1: eight sponsor cars, no black anywhere in the paint (owner, 2026-12-28: "הצבע השחור לא מחמיא לרכב").
    python livery_set.py <work dir of studio_prep.py> <out dir>       then  LIVERY=<out dir>/<name> python studio_wr1.py ...
    PRINT=1: artwork for real multi-colour prints (../print_colour.py)
    NEUTRAL=1: the same eight cars with the VEXAR word in place of every sponsor (the app shows no sponsor names: app_ui/web/KNOWLEDGE.md)
Artwork is drawn on one unrolled sheet per flank: u = x, v = girth from the sill over the shoulder to the centre line, so a band runs on from door to bonnet and roof.
Pictures only: the printed shell stays plain. Colours: brand palette plus the sponsor's own colour. All sponsor names are examples, no deal exists.
GLANCE, LYXO and THE BRIDGE come from broadcast/ads.json; the other five names are invented (web search 2026-12-28 found no company; not a trademark check)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); import shell_wr1 as W
VEC = json.load(open(os.path.join(HERE, "..", "brand_vec.json"))); FD = os.environ.get("FONT_DIR", "/mnt/skills/examples/canvas-design/canvas-fonts")
VO, BL, SI, WH = "#E4FF00", "#0088FF", "#D1D5DB", "#F2F4F6"
X0, X1, G0, G1, PX, SS, ZC = -1.1, 3.5, 0.0, 2.4, 900, 2, .45


# ---------------------------------------------------------------- unrolled coordinates
def girth(v):
    """Girth of each point: height on the flank, then arc length over the shoulder to the centre line (from the shell's own field)."""
    from scipy.ndimage import gaussian_filter1d
    xs = np.arange(-.86, 3.46, .02); th = np.radians(np.arange(0, 90.1, 1.5)); lo = np.zeros((len(xs), len(th))); hi = np.full_like(lo, 1.3); X = np.repeat(xs[:, None], len(th), 1)
    for _ in range(14):
        m = (lo + hi) / 2; q = W.skin(X.ravel(), (m * np.cos(th)).ravel(), (ZC + m * np.sin(th)).ravel()).reshape(X.shape) < 0; lo, hi = np.where(q, m, lo), np.where(q, hi, m)
    r = gaussian_filter1d(np.maximum(lo, .05), 1.2, axis=0); y, z = r * np.cos(th), r * np.sin(th); g = ZC + np.c_[np.zeros(len(xs)), np.cumsum(np.hypot(np.diff(y), np.diff(z)), axis=1)]
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((xs, th), g, bounds_error=False, fill_value=None); a = np.arctan2(v[:, 2] - ZC, np.abs(v[:, 1]) + 1e-9)
    return np.where(a > 0, f(np.c_[np.clip(v[:, 0], xs[0], xs[-1]), np.clip(a, 0, np.pi / 2)]), v[:, 2])


def uvs(wd, out):
    d = np.load(os.path.join(wd, "shell.npz")); v, f = d["v"].astype(float), d["f"]; g = girth(v); left = v[f][:, :, 1].mean(1) > 0
    u = (v[f][:, :, 0] - X0) / (X1 - X0) / 2 + left[:, None] * .5; np.save(os.path.join(out, "uv.npy"), np.stack([u, (g[f] - G0) / (G1 - G0)], -1).astype("f4"))


# ---------------------------------------------------------------- drawing
def text(s, font, col, h, slant=0.0, track=0.0):
    """One line of capitals as RGBA, cap height h pixels."""
    f = ImageFont.truetype(os.path.join(FD, font + ".ttf"), 400); cap = -f.getbbox("H", anchor="ls")[1]; f = ImageFont.truetype(os.path.join(FD, font + ".ttf"), max(8, int(400 * h / cap)))
    track += .09 * PRINT; w = int(sum(f.getlength(c) + track * h for c in s)); m = Image.new("L", (w + int(h), int(h * 1.5))); d = ImageDraw.Draw(m); x = h * .3
    for c in s: d.text((x, h * 1.25), c, font=f, fill=255, anchor="ls"); x += f.getlength(c) + track * h
    if slant: m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * h * 1.25, 0, 1, 0), Image.BICUBIC)
    if PRINT: from PIL import ImageFilter; m = m.filter(ImageFilter.MaxFilter(2 * int(.028 * h) + 1))
    m = m.crop(m.getbbox()); im = Image.new("RGBA", m.size, col); im.putalpha(m); return im


def sign(kind, col, h, bg=None):
    k = 4; n = int(h * k); m = Image.new("L", (n, n)); d = ImageDraw.Draw(m); q = lambda *p: [(a * n, b * n) for a, b in p]
    if kind == "eye": d.ellipse((0, 0, n, n), fill=255); d.ellipse((.2 * n, .2 * n, .8 * n, .8 * n), fill=0); d.ellipse((.42 * n, .28 * n, .72 * n, .58 * n), fill=255)
    if kind == "arch": d.pieslice((0, .12 * n, n, 1.62 * n), 180, 360, fill=255); d.pieslice((.2 * n, .42 * n, .8 * n, 1.42 * n), 180, 360, fill=0); d.rectangle((0, .80 * n, n, .93 * n), fill=255); d.rectangle((0, .93 * n, n, n), fill=0)
    if kind == "x": d.polygon(q((0, 0), (.34, 0), (1, 1), (.66, 1)), fill=255); d.polygon(q((.70, 0), (1, 0), (.66, .44), (.50, .22)), fill=255); d.polygon(q((0, 1), (.30, 1), (.50, .78), (.34, .56)), fill=255)
    if kind == "hex": d.polygon(q((.25, .07), (.75, .07), (1, .5), (.75, .93), (.25, .93), (0, .5)), fill=255); d.polygon(q((.30, .28), (.44, .28), (.70, .72), (.56, .72)), fill=0)
    if kind == "bean": d.ellipse((0, 0, n, n), fill=255); d.line(q((.70, .02), (.44, .36), (.56, .64), (.30, .98)), fill=0, width=int(.11 * n), joint="curve")
    if kind == "bolt": d.polygon(q((.58, 0), (.08, .58), (.44, .58), (.32, 1), (.92, .38), (.54, .38), (.74, 0)), fill=255)
    if kind == "wave":
        for r, w in ((1.0, .15), (.70, .15), (.40, .40)): d.pieslice(((0 - r) * n, (1 - r) * n, r * n, (1 + r) * n), 270, 360, fill=255); d.pieslice(((0 - r + w) * n, (1 - r + w) * n, (r - w) * n, (1 + r - w) * n), 270, 360, fill=0) if w < r else None
    if kind == "tread":
        for i in range(3): d.polygon(q((.02 + i * .34, 0), (.22 + i * .34, 0), (.34 + i * .32, .5), (.22 + i * .34, 1), (.02 + i * .34, 1), (.14 + i * .32, .5)), fill=255)
    m = m.resize((int(h), int(h)), Image.LANCZOS); im = Image.new("RGBA", m.size, col); im.putalpha(m); return im


NEUTRAL = os.environ.get("NEUTRAL") == "1"
PRINT = os.environ.get("PRINT") == "1"      # artwork for print_colour.py: numbers in one colour without outline, slimmer strokes with open gaps, heavier names, no hairlines
BRAND = {"GLANCE": ("Outfit-Bold", 0, .10, "eye"), "LYXO": ("Tektur-Medium", 0, .10, "x"), "THE BRIDGE": ("InstrumentSans-Bold", 0, .10, "arch"), "NORVAKT": ("BigShoulders-Bold", .10, .06, "hex"), "KAFRELO": ("BricolageGrotesque-Bold", 0, .03, "bean"),
         "ENERVIQ": ("WorkSans-BoldItalic", 0, .03, "bolt"), "OMBRIXEL": ("Outfit-Bold", 0, .04, "wave"), "TAVROK": ("WorkSans-BoldItalic", 0, .02, "tread")}

if PRINT: BRAND["NORVAKT"] = ("WorkSans-BoldItalic", 0, .02, "hex")      # the condensed face closes up at this size


def logo(name, ink, mark, h, small=False):
    if NEUTRAL: return vexar(ink, h * 8)
    fo, sl, tr, k = BRAND[name]; t, s = text(name, fo, ink, h, sl, tr), sign(k, mark, h * 1.12)
    if PRINT and small: return t
    im = Image.new("RGBA", (s.width + int(h * .38) + t.width, max(s.height, t.height))); im.alpha_composite(s, (0, (im.height - s.height) // 2)); im.alpha_composite(t, (s.width + int(h * .38), (im.height - t.height) // 2)); return im


def vexar(col, w):
    im = Image.new("RGBA", (int(w), int(w * .125))); d = ImageDraw.Draw(im)
    for e, _ in VEC["wordmark"]: d.polygon([(w * (.5 + a), im.height / 2 - w * b) for a, b in e], fill=col)
    return im


class Sheet:
    def __init__(s, u0, u1, v0, v1, base=None): s.b = (u0, u1, v0, v1); s.k = PX * SS; s.im = Image.new("RGBA", (int((u1 - u0) * s.k), int((v1 - v0) * s.k)), base or (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def poly(s, q, c): s.d.polygon([((a - s.b[0]) * s.k, (s.b[3] - b) * s.k) for a, b in q], fill=c)
    def slash(s, x, w, c, lean=.55, g0=0.0, g1=2.4): s.poly([(x + lean * g0, g0), (x + w + lean * g0, g0), (x + w + lean * g1, g1), (x + lean * g1, g1)], c)
    def ring(s, at, r0, r1, c):
        t = np.linspace(0, 2 * np.pi, 361); s.poly([(at[0] + r1 * np.cos(a), at[1] + r1 * np.sin(a)) for a in t] + [(at[0] + r0 * np.cos(a), at[1] + r0 * np.sin(a)) for a in t[::-1]], c)
    def put(s, im, at, w=None, h=None, flip=1, rot=0):
        k = (w * s.k / im.width) if w else h * s.k / im.height; im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
        if flip < 0: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if rot: im = im.rotate(rot, expand=True)
        s.im.alpha_composite(im, (int((at[0] - s.b[0]) * s.k - im.width / 2), int((s.b[3] - at[1]) * s.k - im.height / 2)))
    def out(s): return s.im.resize((s.im.width // SS, s.im.height // SS), Image.LANCZOS)


def digit(n):
    """Race numerals 2 to 9 in the style of the brand sheet's 01 and 43 (wide, square, heavy, leaning); the sheet has no font file, so they are drawn here. Unit height. Number 1 is kept for the reigning champion (owner, 2026-12-28)."""
    import shapely.geometry as sg
    from shapely.ops import unary_union
    from shapely import affinity
    t, l, r, b, m, T = .235, .1175, .80, .1175, .5, .8825; e = .0
    if PRINT: t, l, b, T = .18, .09, .09, .91
    P = {2: [[(e, T), (r, T), (r, m), (l, m), (l, b), (.93, b)]], 3: [[(e, T), (r, T), (r, b), (e, b)], [(.24, m), (r, m)]], 5: [[(.93, T), (l, T), (l, m), (r, m), (r, b), (e, b)]], 6: [[(.90, T), (l, T), (l, b), (r, b), (r, m), (l, m)]],
         8: [[(l, b), (r, b), (r, T), (l, T), (l, b)], [(l, m), (r, m)]], 9: [[(.02, b), (r, b), (r, T), (l, T), (l, m), (r, m)]]}
    if n == 4: g = sg.Polygon([(.40, 1), (.74, 1), (.74, .40), (.92, .40), (.92, .17), (.74, .17), (.74, 0), (.47, 0), (.47, .17), (0, .17), (0, .40)], [[(.47, .40), (.47, .70), (.27, .40)]])
    elif n == 7: g = sg.Polygon([(0, 1), (.9175, 1), (.9175, .70), (.50, 0), (.19, 0), (.61, .765), (0, .765)])
    else: g = unary_union([sg.LineString(q).buffer(t / 2, cap_style=2, join_style=2) for q in P[n]])
    g = g.buffer(-.05).buffer(.05); return affinity.affine_transform(g, [1, .20, 0, 1, 0, 0])


def num(n, cols, h=700):
    """cols: fill, line, outer line (the double outline of the brand numerals)."""
    g = digit(int(n)); L = [g] if PRINT else [g.buffer(.105), g.buffer(.050), g]; cols = cols[:1] if PRINT else cols; x0, y0, x1, y1 = L[0].bounds; im = Image.new("RGBA", (int((x1 - x0) * h), int((y1 - y0) * h)))
    for q, c in zip(L, cols[::-1]):
        m = Image.new("L", im.size); d = ImageDraw.Draw(m)
        for o in getattr(q, "geoms", [q]):
            f = lambda R: [((x - x0) * h, (y1 - y) * h) for x, y in R.coords]; d.polygon(f(o.exterior), fill=255); [d.polygon(f(i), fill=0) for i in o.interiors]
        im.paste(Image.new("RGBA", im.size, c), (0, 0), m)
    return im


def shards(s, tones, accent):
    """Calm facets: a jittered triangle net in tones of the sponsor's colour, a few brand facets around the rear arch."""
    from scipy.spatial import Delaunay
    r = np.random.default_rng(12); p = np.array([(x + r.uniform(-.13, .13), g + r.uniform(-.10, .10)) for x in np.arange(-1.3, 3.8, .42) for g in np.arange(-.2, 2.7, .34)])
    for t in Delaunay(p).simplices:
        c = p[t].mean(0); a = 1 - abs(c[0] - 2.30 - .30 * (c[1] - .5)) / .55; s.poly(p[t], accent[int(r.integers(len(accent)))] if a > r.uniform(.10, .75) and c[0] < 2.8 and c[1] < 1.1 else tones[int(r.integers(len(tones)))])


TE, OR, RE, GR, VI = "#00959E", "#FF6A13", "#D0142C", "#00A862", "#5B2BD9"
# sponsor, sponsor colour, number, body colour, body finish (roughness, metallic), ink, mark, solid parts (wing, mirrors, front lip), trim (vents, louvres, intake frames), emblem; nc numeral fill, line, outer line; rim and wheel nut (owner: "תשחק גם עם הצבע של הגלגלים")
SET = {
    "02_glance": dict(sp="GLANCE", c=TE, n="2", nc=(VO, TE, WH), body=TE, fin=(.26, .25), rim=VO, nut=BL, ink=WH, mark=VO, wing=VO, mir=VO, lip=VO, trim=TE, em=VO),
    "03_lyxo": dict(sp="LYXO", c=BL, n="3", nc=(WH, BL, VO), body=BL, fin=(.24, .20), rim=WH, nut=BL, ink=WH, mark=VO, wing=WH, mir=WH, lip=WH, trim=WH, em=BL),
    "04_bridge": dict(sp="THE BRIDGE", c=SI, n="4", nc=(BL, WH, BL), body="#D1D5DB", fin=(.24, .25), rim=VO, nut=BL, ink=BL, mark=BL, wing=BL, mir=BL, lip=VO, trim=SI, em=VO),
    "05_norvakt": dict(sp="NORVAKT", c=OR, n="5", nc=(OR, WH, OR), body=WH, fin=(.26, 0), rim=OR, nut=WH, ink=OR, mark=OR, wing=OR, mir=OR, lip=OR, trim=SI, em=OR),
    "06_kafrelo": dict(sp="KAFRELO", c=RE, n="6", nc=(WH, RE, WH), body=RE, fin=(.24, .20), rim=WH, nut=RE, ink=WH, mark=WH, wing=RE, mir=WH, lip=WH, trim=WH, em=RE),
    "07_enerviq": dict(sp="ENERVIQ", c=GR, n="7", nc=(VO, GR, WH), body=GR, fin=(.28, .15), rim=VO, nut=WH, ink=WH, mark=VO, wing=WH, mir=WH, lip=WH, trim=GR, em=WH),
    "08_ombrixel": dict(sp="OMBRIXEL", c=VI, n="8", nc=(WH, VI, BL), body=VI, fin=(.24, .25), rim=WH, nut=BL, ink=WH, mark=WH, wing=BL, mir=BL, lip=BL, trim=VI, em=WH),
    "09_tavrok": dict(sp="TAVROK", c=WH, n="9", nc=(BL, VO, BL), body=VO, fin=(.28, 0), rim=BL, nut=VO, ink=BL, mark=BL, wing=BL, mir=BL, lip=BL, trim=BL, em=BL),
}


_GP = []


def gill_panel():
    """Outline of the rear quarter intake on the unrolled sheet."""
    if not _GP:
        c = np.array(W.WIN_Q.buffer(.017, join_style=1).segmentize(.02).exterior.coords); lo, hi = np.full(len(c), .2), np.full(len(c), 1.1)
        for _ in range(16): m = (lo + hi) / 2; q = W.skin(c[:, 0], m, c[:, 1]) < 0; lo, hi = np.where(q, m, lo), np.where(q, hi, m)
        _GP.extend(zip(c[:, 0], girth(np.c_[c[:, 0], lo, c[:, 1]])))
    return _GP


def flank(name, f):
    q = SET[name]; c = q["c"]; s = Sheet(X0, X1, G0, G1, q["body"]); vx = q["ink"]; sill = lambda k, h=.225: s.poly([(X0, 0), (X1, 0), (X1, h), (X0, h)], k)
    if name == "02_glance": s.slash(1.56, .40, VO); s.slash(1.43, .05, WH); s.slash(2.06, .10, VO); s.slash(2.28, .035, VO)
    elif name == "03_lyxo": s.poly([(1.72, 0), (X1, 0), (X1, G1), (1.72 + .55 * G1, G1)], WH); [s.slash(1.72 - a, w, WH) for a, w in ((.15, .095), (.28, .060), (.39, .030))]; vx = BL
    elif name == "04_bridge": s.poly([(-.76, .90), (-.2, .90), (2.6, .92), (X1, .86), (X1, G1), (-.76, G1)] if PRINT else [(X0, .66), (-.2, .765), (2.6, .80), (X1, .72), (X1, G1), (X0, G1)], BL); s.poly([(.36, .16), (2.16, .16), (2.16, .240), (.36, .200)], VO)
    elif name == "05_norvakt": s.slash(1.42, .40, OR, .62); s.slash(1.87, .20, SI, .62); s.slash(2.12, .055, OR, .62); sill(OR)
    elif name == "06_kafrelo": s.poly([(2.05, 0), (X1, 0), (X1, G1), (2.05 - .5 * G1, G1)], WH); [s.slash(2.05 - a, w, WH, -.5) for a, w in ((.115, .075), (.215, .048), (.295, .026))]; vx = RE
    elif name == "07_enerviq": shards(s, [GR, "#00B86B", "#009A59", "#00A862"], [WH, VO, "#00C878"])
    elif name == "08_ombrixel": o = (-.10, .10); R = ((2.24, 2.31, WH), (2.42, 2.46, WH), (1.74, 2.18, BL)); [s.ring(o, a, b, k) for a, b, k in R[:2]]; PRINT and s.poly([(X0, 1.24), (X1, 1.24), (X1, G1), (X0, G1)], VI); s.ring(o, *R[2])      # printed car: no white ring under the white roof number
    elif name == "09_tavrok":
        s.poly([(X0, 0), (X1, 0), (X1, .62), (2.6, .55), (1.62 if PRINT else 1.2, .285), (X0, .255)], BL); vx = WH
        for i, w in enumerate((.17, .125, .085, .05)): x = 1.93 + i * .235; s.poly([(x, .56), (x + w, .56), (x + w + .22, 1.02), (x + w + .12, 1.25), (x + .12, 1.25), (x + .22, 1.02)], BL)
    s.poly(gill_panel(), q["trim"])      # the gills and the bars between them are one panel in one colour
    s.put(num(q["n"], q["nc"]), (1.02, .675), h=.36, flip=f); s.put(logo(q["sp"], q["ink"], q["mark"], 300), (1.02 if name != "06_kafrelo" else .98, .385), w=.60 if q["sp"] == "LYXO" else .84 if q["sp"] == "KAFRELO" else .90, flip=f)
    if not NEUTRAL and not PRINT: s.put(vexar(vx, 1600), (3.12, .46), w=.40, flip=f)
    return s.out()


# colours of the sponsor line on: bonnet, roof, wing, rear bumper (None: the car's ink and mark)
LINE = {"02_glance": dict(wing=(TE, TE)), "03_lyxo": dict(wing=(BL, BL), rear=(BL, BL)), "04_bridge": dict(hood=(WH, VO), roof=(WH, VO), wing=(WH, VO)), "05_norvakt": dict(wing=(WH, WH)),
        "06_kafrelo": dict(roof=(RE, RE), wing=(WH, WH), rear=(RE, RE)), "07_enerviq": dict(wing=(GR, GR)), "08_ombrixel": dict(), "09_tavrok": dict(wing=(VO, VO), rear=(WH, WH))}
REAR_NUM = {"03_lyxo": (BL, WH, BL), "06_kafrelo": (RE, WH, RE), "09_tavrok": (VO, BL, WH)}


def ends(name):
    """Top sheet (bonnet and roof, read from the front), front sheet and rear sheet (bumper and ducktail): number and sponsor face every camera."""
    q = SET[name]; w = {"LYXO": .70, "THE BRIDGE": 1.12 if PRINT else 1.0}.get(q["sp"], 1.0); L = lambda k: logo(q["sp"], *LINE[name].get(k, (q["ink"], q["mark"])), 300, q["sp"] == "THE BRIDGE")
    t = Sheet(X0, X1, -1.0, 1.0); t.put(L("hood"), (-.690, 0), w=.80 * w, rot=-90); t.put(num(q["n"], (WH, BL, WH) if name == "04_bridge" else q["nc"]), (-.428, 0), h=.34, rot=-90)
    t.put(num(q["n"], {"06_kafrelo": (RE, WH, RE), "04_bridge": (WH, BL, WH)}.get(name, q["nc"])), (1.62, 0), h=.52, rot=-90); t.put(L("roof"), (2.06, 0), w=.74 * w, rot=-90)
    f = Sheet(-1.0, 1.0, 0.0, 1.4); [f.put(num(q["n"], q["nc"]), (y, .444), h=.105, flip=-1) for y in (-.63, .63)]; b = Sheet(-1.0, 1.0, 0.0, 1.4); b.put(num(q["n"], REAR_NUM.get(name, q["nc"])), (-.40, .415), h=.215); b.put(L("rear"), (.165 if PRINT else .135, .415), w=.72 * w)
    if not NEUTRAL: b.put(L("wing"), (0, .985), w=(.80 if PRINT else .62) * w)
    return dict(T=t.out(), F=f.out(), B=b.out())


if __name__ == "__main__":
    wd, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); uvs(wd, out)
    for n in SET:
        r, l = flank(n, 1), flank(n, -1); a = Image.new("RGB", (r.width * 2, r.height)); a.paste(r.convert("RGB"), (0, 0)); a.paste(l.convert("RGB"), (r.width, 0)); a.save(f"{out}/{n}_S.png"); [i.save(f"{out}/{n}_{k}.png") for k, i in ends(n).items()]; json.dump(SET[n], open(f"{out}/{n}.json", "w"))
