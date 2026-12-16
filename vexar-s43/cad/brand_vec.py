"""Vectorise the official VEXAR brand files (../brand/src) into 2D outlines for the CAD model.

Output brand_vec.json: {name: [[exterior, [hole, ...]], ...]} in a unit frame:
x to the right, y up, the layer group 1.0 wide and centred on (0, 0). Re-run only when the brand files change:
    python brand_vec.py
"""
import json, os
import numpy as np
from PIL import Image, ImageFilter
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

SRC = os.path.join(os.path.dirname(__file__), "..", "brand", "src")


def load(name):
    return np.asarray(Image.open(os.path.join(SRC, name)).convert("RGBA")).astype(float)


def outline(mask, simplify=1.2, min_area=40):
    """Binary mask -> shapely geometry (even-odd nesting), in pixel coords with y down."""
    m = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    m = np.pad(np.asarray(m).astype(float) / 255, 2)
    cs = plt.contour(m, levels=[0.5])
    rings = [Polygon(seg - 2) for seg in cs.allsegs[0] if len(seg) > 3]
    plt.close("all")
    rings = [r.buffer(0) for r in rings if r.area > min_area]
    rings.sort(key=lambda r: -r.area)
    geo = Polygon()
    for r in rings:                                    # even-odd: holes and islands alternate
        geo = geo.symmetric_difference(r)
    return geo.simplify(simplify, preserve_topology=True).buffer(0)


def to_list(geo, ox, oy, s):
    polys = [geo] if isinstance(geo, Polygon) else list(getattr(geo, "geoms", []))
    out = []
    for p in polys:
        if p.is_empty or p.area * s * s < 1e-7:
            continue
        f = lambda cs: [[round((x - ox) * s, 5), round(-(y - oy) * s, 5)] for x, y in list(cs)[:-1]]
        out.append([f(p.exterior.coords), [f(h.coords) for h in p.interiors]])
    return out


def main():
    out = {}
    # 1) lockup: teal eagle + black checker streaks + VEXAR (eagle_teal_checkers_on_white)
    a = load("eagle_teal_checkers_on_white.png")
    al = a[..., 3] > 128
    rgb = a[..., :3]
    teal = al & (rgb[..., 2] - rgb[..., 0] > 40)
    dark = al & (rgb.max(2) < 90)
    rows = np.arange(a.shape[0])[:, None]
    eagle = outline(teal & (rows < 1125))
    word = outline(teal & (rows >= 1125))
    checks = outline(dark & (rows < 1125)).difference(eagle.buffer(6))
    allg = unary_union([eagle, word, checks])
    x0, y0, x1, y1 = allg.bounds
    s, ox, oy = 1 / (x1 - x0), (x0 + x1) / 2, (y0 + y1) / 2
    out["lockup_eagle"], out["lockup_word"], out["lockup_checks"] = (to_list(g, ox, oy, s) for g in (eagle, word, checks))
    out["_lockup_aspect"] = (y1 - y0) / (x1 - x0)
    # 2) eagle alone (chrome file: the cleanest silhouette)
    a = load("eagle_chrome.png")
    g = outline(a[..., 3] > 128, simplify=1.5)
    x0, y0, x1, y1 = g.bounds
    out["eagle"] = to_list(g, (x0 + x1) / 2, (y0 + y1) / 2, 1 / (x1 - x0))
    out["_eagle_aspect"] = (y1 - y0) / (x1 - x0)
    # 3) wordmark VEXAR and tagline (black lockup on white)
    a = load("lockup_black_on_white.png")
    al = (a[..., 3] > 128) & (a[..., :3].max(2) < 120)
    for name, (r0, r1) in (("wordmark", (860, 1055)), ("tagline", (790, 850))):
        m = al.copy(); m[:r0] = False; m[r1:] = False
        g = outline(m, simplify=0.8, min_area=15)
        x0, y0, x1, y1 = g.bounds
        out[name] = to_list(g, (x0 + x1) / 2, (y0 + y1) / 2, 1 / (x1 - x0))
        out["_" + name + "_aspect"] = (y1 - y0) / (x1 - x0)
    with open(os.path.join(os.path.dirname(__file__), "brand_vec.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))
    for k, v in out.items():
        print(k, v if k.startswith("_") else (len(v), sum(len(p[0]) + sum(map(len, p[1])) for p in v)))


if __name__ == "__main__":
    main()
