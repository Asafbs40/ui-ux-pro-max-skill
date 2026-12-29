"""Vectorise the official VEXAR Micro Motorsport brand (v2, owner 2026-12-22) into 2D outlines for the CAD model.

Source: ../brand/src/v2/logo_system_sheet.jpg (light-background panels: the cleanest edges), upscaled 8x
and traced by colour: volt yellow, signal blue, charcoal (letters and the V chevron).

Output brand_vec.json: {name: [[exterior, [hole, ...]], ...]} in a unit frame: x to the right, y up,
each group 1.0 wide and centred on (0, 0). Groups:
    emblem   = the Apex V mark: emblem_v (chevron) + emblem_volt + emblem_blue swooshes; `emblem` is their union
    lockup   = primary lockup: lockup_word (VEXAR) + lockup_tag (MICRO MOTORSPORT) + lockup_volt + lockup_blue
    wordmark = VEXAR alone;  tagline = MICRO MOTORSPORT alone
Re-run only when the brand files change:
    python brand_vec.py
The sheet is ~100 px per mark, so these outlines are good for marks down to a few mm (deboss, laser, paint
masks), not for print masters: replace the source with the designer's vector file when it exists.
"""
import json, os
import numpy as np
from PIL import Image, ImageFilter
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from shapely.geometry import Polygon
from shapely.ops import unary_union

SHEET = os.path.join(os.path.dirname(__file__), "..", "brand", "src", "v2", "logo_system_sheet.jpg")
UP = 8


def crop(box):
    im = Image.open(SHEET).convert("RGB").crop(box)
    im = im.resize((im.width * UP, im.height * UP), Image.LANCZOS)
    return np.asarray(im).astype(float)


def masks(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    volt = (r > 140) & (g > 150) & (b < 130) & (g - b > 60)
    blue = (b > 140) & (b - r > 60)
    dark = a.max(2) < 115
    return volt, blue, dark


def outline(mask, simplify=1.6, min_area=60 * UP):
    """Binary mask -> shapely geometry (even-odd nesting), in pixel coords with y down."""
    m = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(UP * 0.35))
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


def group(out, prefix, parts, union_key=None):
    allg = unary_union(list(parts.values()))
    x0, y0, x1, y1 = allg.bounds
    s, ox, oy = 1 / (x1 - x0), (x0 + x1) / 2, (y0 + y1) / 2
    for k, g in parts.items():
        out[k] = to_list(g, ox, oy, s)
    if union_key:
        out[union_key] = to_list(allg, ox, oy, s)
    out["_" + prefix + "_aspect"] = (y1 - y0) / (x1 - x0)
    for k in list(parts) + ([union_key] if union_key else []):          # parts share the group frame
        out["_" + k + "_aspect"] = out["_" + prefix + "_aspect"]


def main():
    out = {}
    rows = lambda a: np.arange(a.shape[0])[:, None] / UP
    # 1) Apex V mark (light panel 02)
    a = crop((822, 462, 950, 548))
    volt, blue, dark = masks(a)
    vg = outline(dark)
    vg = unary_union([Polygon(p.exterior) for p in getattr(vg, "geoms", [vg])])     # bevel highlights are not holes
    group(out, "emblem", {"emblem_v": vg, "emblem_volt": outline(volt), "emblem_blue": outline(blue)}, "emblem")
    # 2) primary lockup (light panel 01): VEXAR rows 40-73 px, tagline 75-90 px of the crop
    a = crop((700, 330, 1062, 426))
    volt, blue, dark = masks(a)
    r = rows(a)
    group(out, "lockup", {"lockup_word": outline(dark & (r >= 38) & (r < 74)),
                          "lockup_tag": outline(dark & (r >= 74) & (r < 92), simplify=0.8, min_area=8 * UP),
                          "lockup_volt": outline(volt), "lockup_blue": outline(blue)})
    # 3) horizontal wordmark (light panel 03): VEXAR rows 6-34, tagline 36-51
    a = crop((765, 572, 1000, 632))
    _, _, dark = masks(a)
    r = rows(a)
    for name, (r0, r1), kw in (("wordmark", (5, 35), {}), ("tagline", (35, 52), dict(simplify=0.8, min_area=8 * UP))):
        g = outline(dark & (r >= r0) & (r < r1), **kw)
        x0, y0, x1, y1 = g.bounds
        out[name] = to_list(g, (x0 + x1) / 2, (y0 + y1) / 2, 1 / (x1 - x0))
        out["_" + name + "_aspect"] = (y1 - y0) / (x1 - x0)
    with open(os.path.join(os.path.dirname(__file__), "brand_vec.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))
    for k, v in out.items():
        print(k, v if k.startswith("_") else (len(v), sum(len(p[0]) + sum(map(len, p[1])) for p in v)))


if __name__ == "__main__":
    main()
