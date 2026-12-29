"""One light car mesh and one picture per livery, for three.js (../../view3d, ../../app_ui/web): the same rules as paint() in studio_wr1.py, baked.
    from livery_atlas import atlas;  meshes, pics = atlas(<work dir>, <livery_set.py out dir>, tris, size)
meshes: [(name, vertices in shell units, normals, faces, uv)];  pics: {livery: RGB image}. Colours that belong to a part (trim, emblem, rims, nuts) are swatches in the same picture, so a car is one material."""
import json, os, sys
from glob import glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import livery_set as L, shell_wr1 as W
Image.MAX_IMAGE_PIXELS = None
# regions of the atlas in shell units: name -> (u0, u1, v0, v1) of the car, placed one over the other (flanks, top) and side by side (front, rear, swatches)
FX, GMAX, TY = (-1.05, 3.50), 1.60, .92; RW = FX[1] - FX[0]
BOX = dict(R=(FX[0], FX[1], 0, GMAX, 0, 0), L=(FX[0], FX[1], 0, GMAX, 0, GMAX), T=(FX[0], FX[1], -TY, TY, 0, 2 * GMAX), F=(-1, 1, 0, 1.4, 0, 2 * GMAX + 2 * TY), B=(-1, 1, 0, 1.4, 2.0, 2 * GMAX + 2 * TY))      # last two: place
HT = 2 * GMAX + 2 * TY + 1.4; SW = ("mir", "trim", "em", "rim", "nut")


def region(c, n, cls):
    """0 R flank, 1 L flank, 2 top, 3 front, 4 rear, 5 mirror (swatch)."""
    x, y, z = c.T; r = (y > 0).astype(int); r[(z > .62) & (n[:, 2] > .3)] = 2; r[(x < -.6) & (n[:, 0] < -.5) & (r != 2)] = 3; r[(x > 3.1) & (n[:, 0] > .5) & (r != 2)] = 4; ay = np.abs(y); rr = np.clip((x - .53) / .275, .02, 1) ** .60; y_ = ay - .66
    q = np.abs(y_ / (rr * .215)) ** 2.4 + np.abs((z - .945 - y_ * .06) / (rr * .083)) ** 2.4; r[(q < 1.16) & (x > .55) & (x < .812)] = 5; return r


def uvw(v, g, r):
    """Atlas place of vertices v (girth g) that belong to region r, in shell units from the bottom left."""
    k = "RLTFB"[r]; b = BOX[k]; a, c = {"R": (v[:, 0], g), "L": (v[:, 0], g), "T": (v[:, 0], v[:, 1]), "F": (v[:, 1], v[:, 2]), "B": (v[:, 1], v[:, 2])}[k]
    return np.c_[(np.clip(a, b[0], b[1]) - b[0] + b[4]) / RW, (np.clip(c, b[2], b[3]) - b[2] + b[5]) / HT]


def swatch(i): return (4.15 + .1 * (i % 3) ) / RW, (2 * GMAX + 2 * TY + .3 + .35 * (i // 3)) / HT


def bake(v, f, c, r, ld, size):
    """The picture of every livery. Each pixel gets the car point it shows (from the full mesh), then the colour rules of paint()."""
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    k = size / RW; g = L.girth(v); P = {}
    for i, n in enumerate("RLTFB"):
        b = BOX[n]; w, h = int((b[1] - b[0]) * k), int((b[3] - b[2]) * k); u = b[0] + (np.arange(w) + .5) / k; t = b[2] + (np.arange(h) + .5) / k; U, Q = np.meshgrid(u, t)
        q = np.unique(f[(r == i) & (c == 0)]); p = v[q]; key = np.c_[p[:, 0], g[q]] if i < 2 else np.c_[p[:, 0], p[:, 1]] if i == 2 else p[:, 1:]; st = 4; Us, Qs = U[::st, ::st], Q[::st, ::st]
        val = np.c_[p, g[q]]; lin, near = LinearNDInterpolator(key, val)(Us, Qs), NearestNDInterpolator(key, val)(Us, Qs); m = np.where(np.isnan(lin), near, lin); m = np.stack([np.asarray(Image.fromarray(m[..., j].astype("f4")).resize((w, h), Image.BILINEAR)) for j in range(4)], -1)
        if i < 2: m[..., 0], m[..., 3] = U, Q
        elif i == 2: m[..., 0], m[..., 1] = U, Q
        else: m[..., 1], m[..., 2] = U, Q
        P[n] = m
    rgb = lambda h: np.array([int(h[j:j + 2], 16) for j in (1, 3, 5)], float); pics = {}
    def take(im, u, t):      # u, t in 0..1 from the bottom left
        a = np.asarray(im, float); y, x = np.clip(((1 - t) * a.shape[0]), 0, a.shape[0] - 1).astype(int), np.clip(u * a.shape[1], 0, a.shape[1] - 1).astype(int); o = a[y, x]; o[(u < 0) | (u > 1) | (t < 0) | (t > 1), -1] *= 0 if a.shape[2] == 4 else 1; return o
    for js in sorted(glob(os.path.join(ld, "0*.json"))):
        nm = js[:-5]; LV = json.load(open(js)); im = np.zeros((int(HT * k), size, 3)) + rgb(LV["body"]); I = {s: Image.open(nm + f"_{s}.png") for s in "STFB"}
        I = {s: q.resize((max(1, int(q.width * min(1, k / L.PX * 1.0))), max(1, int(q.height * min(1, k / L.PX)))), Image.LANCZOS) for s, q in I.items()}
        for n, m in P.items():
            x, y, z, gg = np.moveaxis(m, -1, 0); ay = np.abs(y); left = {"R": 0 * x, "L": 0 * x + 1}.get(n, (y > 0).astype(float)); o = take(I["S"].convert("RGB"), np.clip((x - L.X0) / (L.X1 - L.X0), .001, .999) / 2 + left * .5, (gg - L.G0) / (L.G1 - L.G0))
            wing = (x > 2.95) & ((z > .965) | ((z > .905) & (x > 3.330 - (.16 * ay ** 2 + .33 * ay ** 4)))); o[wing] = rgb(LV["wing"]); o[(x < -.40) & (z < .243)] = rgb(LV["lip"])
            if n in "TFB": t = take(I[n], *(((x + 1.1) / 4.6, (y + 1) / 2) if n == "T" else ((y + 1) / 2, z / 1.4))); a = t[..., 3:] / 255; o = o * (1 - a) + t[..., :3] * a
            b = BOX[n]; X, Y = int(b[4] * k), im.shape[0] - int(b[5] * k); im[Y - o.shape[0]:Y, X:X + o.shape[1]] = o[::-1]
        for i, s in enumerate(SW): u, t = swatch(i); X, Y = int(u * size), int((1 - t) * im.shape[0]); d = int(.045 * k); im[Y - d * 3:Y + d * 3, X - d:X + d] = rgb(LV[s])
        pics[os.path.basename(nm)] = Image.fromarray(im.round().clip(0, 255).astype(np.uint8))
    return pics


def sub(v, f): u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(-1, 3)


def atlas(wd, ld, simplify=None, size=2048, budget=None, outer=False):
    """simplify(v, f, target) -> vertices, corner-split normals, faces (view3d/pack.py) with budget {class: triangles}; without a budget the full mesh with its own normals. outer: leave out the inside of the shell."""
    d = np.load(os.path.join(wd, "shell.npz")); v, f, c, N = d["v"].astype(float), d["f"], d["g"], d["n"]; fn = lambda v, f: (lambda q: q / (np.linalg.norm(q, axis=1)[:, None] + 1e-12))(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])); C = v[f].mean(1); r = region(C, fn(v, f), c)
    sk = W.skin(C[:, 0], np.abs(C[:, 1]), C[:, 2]); out_ = sk > -.03; pics = bake(v, f[out_], c[out_], r[out_], ld, size); meshes = []; keep = out_ | np.isin(c, (3, 5, 6, 7)) if outer else np.ones(len(f), bool)
    if not outer: c = np.where((c == 0) & ~out_, 3, c)      # the inside is dark, no lettering seen through the screen
    for q in np.unique(c):
        m = keep & (c == q)
        if budget: V, NN, F = simplify(*sub(v, f[m]), budget.get(int(q), 600))
        else:
            import importlib; V, NN, F = importlib.import_module("pack").weld(v, N[m], f[m])
        if q in (1, 3, 7): meshes.append(({1: "glass", 3: "dark", 7: "dark"}[int(q)], V, NN, F, None)); continue
        if q in (5, 6): meshes.append(("body", V, NN, F, np.tile(swatch(SW.index("em" if q == 5 else "trim")), (len(V), 1)))); continue
        rr = region(V[F].mean(1), fn(V, F), None); g = L.girth(V)
        for i in range(6):
            k = rr == i
            if k.any(): u, inv = np.unique(F[k], return_inverse=True); meshes.append(("body", V[u], NN[u], inv.reshape(-1, 3), np.tile(swatch(0), (len(u), 1)) if i == 5 else uvw(V[u], g[u], i)))
    b = [m for m in meshes if m[0] == "body"]; o = np.cumsum([0] + [len(m[1]) for m in b]); one = ("body", np.concatenate([m[1] for m in b]), np.concatenate([m[2] for m in b]), np.concatenate([m[3] + k for m, k in zip(b, o)]), np.concatenate([m[4] for m in b])); return [one] + [m for m in meshes if m[0] != "body"], pics


if __name__ == "__main__":
    wd, ld, out = sys.argv[1:4]; sys.path.insert(0, os.path.join(HERE, "..", "..", "view3d")); import pack
    M, P = atlas(wd, ld, pack.simplify, 1024, {0: 14000, 1: 700, 3: 600, 5: 300, 6: 3000}, True); print([(m[0], len(m[1]), len(m[3])) for m in M], {k: p.size for k, p in P.items()}); os.makedirs(out, exist_ok=True); [p.save(os.path.join(out, k + ".png")) for k, p in P.items()]
