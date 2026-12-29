"""The livery set as real multi-colour prints (owner, 2026-12-29): each car is cut into solid parts, one per filament, and written as one 3MF.

    python print_colour.py <WR1.stl> <livery_set.py out dir> <out dir> [name ...]        one core and about two minutes a car

Rules built in: four filaments a car at most (one feeder unit), the openings' dark colour included; colour goes 0.9 mm deep, so a scratch does not show another
colour; nothing narrower than two lines of a 0.2 mm nozzle (0.44 mm) is kept, because it would not print. The parts add up to the shell exactly.
Built files hold the WR-1 body: send by hand, never commit."""
import json, os, sys, zipfile
from xml.sax.saxutils import escape
import numpy as np, trimesh, shapely, manifold3d as m3
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "render")]
import shell_wr1 as W, livery_set as L
Image.MAX_IMAGE_PIXELS = None
S, DARK, DEPTH, LINE, H = W.S, "#2B2F35", .90, .44, .20
NAME = {L.VO: "volt yellow", L.BL: "signal blue", L.SI: "silver", L.WH: "white", L.TE: "teal", L.OR: "orange", L.RE: "red", L.GR: "green", L.VI: "violet", DARK: "charcoal"}
SWAP = {"04_bridge": {L.WH: L.SI}, "02_glance": {L.BL: L.VO}}      # a car that would need five filaments: this colour is printed as that one
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def palette(q, name):
    sw = SWAP.get(name, {}); c = []
    for h in [q["body"], q["c"], *q["nc"], q["ink"], q["mark"], q["wing"], q["mir"], q["lip"], q["em"]]:
        h = min(NAME, key=lambda k: np.abs(rgb(k) - rgb(h)).sum()); h = sw.get(h, h)
        if h not in c: c.append(h)
    return c


def fields(im, pal, px, sw):
    """picture -> one signed distance (metres, inside < 0) per filament. Lines thinner than LINE and the soft edge pixels go to their widest neighbour."""
    a = np.asarray(im.convert("RGBA"), float); on = a[..., 3] > 127; full = list(NAME)[:-1]
    d = np.stack([np.abs(a[..., :3] - rgb(h)).sum(-1) for h in full]); lab = np.array([pal.index(sw.get(h, h)) if sw.get(h, h) in pal else -1 for h in full]); d[lab < 0] = 9e9; k = np.where(on, lab[d.argmin(0)], len(pal)); r = LINE / 2 / S * px
    best = np.full(k.shape, np.inf); own = np.zeros(k.shape, int)
    for i in range(len(pal) + 1):      # core of every colour, then each pixel to the nearest core
        m = k == i
        if not m.any(): continue
        core = edt(m) > r - 1
        if not core.any(): continue
        q = edt(~core); own = np.where(q < best, i, own); best = np.minimum(best, q)
    sd = lambda m: ((edt(~m) - edt(m)) / px).astype("f4") if m.any() else np.full(m.shape, .5, "f4")
    return [sd(own == i) for i in range(len(pal))], sd(own < len(pal)), own


def look(f, u, v, box, px):
    """value of a sheet field at places (u, v)"""
    r, c = (box[3] - v) * px - .5, (u - box[0]) * px - .5; return map_coordinates(f, [r, c], order=1, mode="nearest")


def split(name, stl, ld):
    q = L.SET[name]; pal = palette(q, name); sw = SWAP.get(name, {}); near = lambda h: (lambda k: sw.get(k, k))(min(NAME, key=lambda k: np.abs(rgb(k) - rgb(h)).sum()))
    t = trimesh.load(stl); v = t.vertices; t.vertices = np.c_[v[:, 1] - W.YF_STL, -v[:, 0], v[:, 2] + W.BODY_DZ] / S; shell = W.man(t); total = shell.volume()
    ax = W.grid(H); x, y, z = ax; F = W.sample(ax, floor=False); G = W.true_dist(F, ax); b = np.argwhere((G > -(DEPTH + .5) / S) & (G < .9 / S)); P = np.c_[x[b[:, 0]], y[b[:, 1]], z[b[:, 2]]].astype("f4"); at = tuple(b.T); ay = np.abs(P[:, 1])
    vol = lambda f: (lambda A: (A.__setitem__(at, f), W.iso(A, ax))[1])(np.full(G.shape, .05, "f4")); g = G[at]; skin = -(g + DEPTH / S); nx = np.gradient(G, x[1] - x[0], axis=0)[at]
    gi = L.girth(P.astype(float)); I = {k: Image.open(f"{ld}/{name}_{k}.png") for k in "STFB"}; lost = []
    half = I["S"].width // 2; base = [None] * len(pal); f = [np.full(len(P), .05, "f4") for _ in pal]
    for s, im in enumerate((I["S"].crop((0, 0, half, I["S"].height)), I["S"].crop((half, 0, 2 * half, I["S"].height)))):
        m = (P[:, 1] > 0) == bool(s); fs, _, _ = fields(im, pal, L.PX, sw); box = (L.X0, L.X1, L.G0, L.G1)
        for i, k in enumerate(fs): f[i][m] = look(k, P[m, 0], gi[m], box, L.PX)
    def over(where, art):      # art: list of fields; replaces what lies under it
        for i in range(len(pal)): f[i] = np.minimum(np.maximum(f[i], -where), np.maximum(art[i], where) if art[i] is not None else 9)
    yes = lambda h: [None if p != near(h) else np.full(len(P), -9., "f4") for p in pal]
    X, Z = P[:, 0], P[:, 2]
    wing = np.maximum(2.95 - X, np.minimum(.965 - Z, np.maximum(.905 - Z, 3.330 - (.16 * ay ** 2 + .33 * ay ** 4) - X))); over(wing, yes(q["wing"]))
    r = np.clip((X - .53) / .275, .02, 1) ** .60; y_ = ay - .66; mq = (np.abs(y_ / (r * .215)) ** 2.4 + np.abs((Z - .945 - y_ * .06) / (r * .083)) ** 2.4) ** (1 / 2.4)
    over(np.maximum((mq - 1.05) * .083 * r, np.maximum(.55 - X, X - .812)), yes(q["mir"])); over(np.maximum(X + .40, Z - .243), yes(q["lip"]))
    for k, u, w, box, cond in (("T", X, P[:, 1], (-1.1, 3.5, -1., 1.), .62 - Z), ("F", P[:, 1], Z, (-1., 1., 0., 1.4), np.maximum(X + .60, (nx + .25) * .2)), ("B", P[:, 1], Z, (-1., 1., 0., 1.4), np.maximum(3.10 - X, (.30 - nx) * .2))):
        fs, any_, _ = fields(I[k], pal, L.PX, sw); over(np.maximum(look(any_, u, w, box, L.PX), cond), [look(q_, u, w, box, L.PX) for q_ in fs])
    # dark parts: lamp panels round the lamps, honeycomb, vent slats, louvres; the emblem on the tail
    FR = (-1.2, -.50); lamps = m3.Manifold.batch_boolean([W.prism(shapely.Point(k * a / S, c / S).buffer((W.CONE[0] + .02) / S), "yz", *FR) for a, c, _ in W.LAMP_HF for k in (1, -1)], m3.OpType.Add); under = lambda d: W.iso(G + d / S, ax)
    dark = (W.prism(W.B2(W.PANEL.buffer(.002)), "yz", *FR) ^ under(.45)) - lamps - under(1.15) + (W.prism(W.mesh_art(), "yz", -.95, -.55) ^ (under(.60) - under(1.95)))
    dark = dark + (W.prism(shapely.unary_union([shapely.transform(q_, lambda c, k=k: c * (1, k)) for q_ in W.VENTS[:2] for k in (1, -1)]), "xy", .70, 1.05) ^ under(.10)) + (W.prism(W.lou_zone(1 / W.LOU_N + .03, .97), "xy", .86, 1.42) - under(1.9))
    em = W.rear_prism() - under(-.02); parts, rest = [], shell
    def take(volume, col):
        nonlocal rest
        a, b_ = rest.split(volume)      # one cut for both halves: two separate Booleans left films of the wrong colour, microns thick
        if a.volume() * S ** 3 > .05: rest = b_; parts.append((col, a))
    take(dark, DARK); take(em, near(q["em"]) if near(q["em"]) != near(q["body"]) else DARK)
    body = near(q["body"])
    for h, k in zip(pal, f):
        if h != body: take(vol(np.maximum(k, skin)), h)
    parts.append((body, rest)); out = {}
    for c, m in parts: out[c] = out[c] + m if c in out else m
    return out, total


def write(path, parts, name):
    """3MF core file: one object made of one part per filament, so a slicer loads it as a single model with coloured parts."""
    cols = list(parts); O, C = [], []; vol = {}
    for i, c in enumerate(cols):
        q = parts[c].to_mesh(); v = q.vert_properties[:, :3] * S; v = np.c_[-v[:, 1], v[:, 0] + W.YF_STL, v[:, 2] - W.BODY_DZ]; v[:, 2] -= Z0; vol[c] = parts[c].volume() * S ** 3
        O.append('<object id="%d" type="model" name="%s" pid="1" pindex="%d"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>' % (i + 2, escape("%d %s" % (i + 1, NAME[c])), i, "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(p) for p in v), "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(p) for p in q.tri_verts)))
        C.append('<component objectid="%d"/>' % (i + 2))
    n = len(cols) + 2; mdl = '<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">%s</metadata><resources><basematerials id="1">%s</basematerials>%s<object id="%d" type="model" name="%s"><components>%s</components></object></resources><build><item objectid="%d"/></build></model>' % (
        escape(name), "".join('<base name="ASA %s" displaycolor="%sFF"/>' % (NAME[c], c) for c in cols), "".join(O), n, escape(name), "".join(C), n)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f:
        f.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        f.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'); f.writestr("3D/3dmodel.model", mdl)
    return vol


if __name__ == "__main__":
    stl, ld, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True); Z0 = trimesh.load(stl).bounds[0, 2]
    for name in sys.argv[4:] or L.SET:
        parts, total = split(name, stl, ld); vol = write(f"{out}/WR1_{name}.3mf", parts, "VEXAR WR-1 " + name); s = sum(vol.values()); np.savez_compressed(f"{out}/{name}.npz", **{c[1:]: np.concatenate([(lambda q: q.vert_properties[:, :3][q.tri_verts].reshape(-1, 9))(m.to_mesh())]) for c, m in parts.items()})
        print(name, len(parts), "filaments:", ", ".join("%s %.2f g" % (NAME[c], a * 1.07e-3) for c, a in vol.items()), "| parts add up to %.3f %% of the shell" % (100 * s / (total * S ** 3)), "| every part closed:", all(m.status() == m3.Error.NoError for m in parts.values()), flush=True)
        assert len(parts) <= 4 and abs(s / (total * S ** 3) - 1) < 1e-3
