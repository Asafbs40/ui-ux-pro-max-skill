"""Rib patterns for the S-43 (v4.1): cut a flat wall into ribs, inside its own outline, with every corner rounded.

Only removes material, so nothing around the part moves. All windows come from one call:
    windows(region, ribs, w, keep, r)  -> shapely polygons
    cut(shape, polys, plane, a, b)     -> shape minus the windows, between a and b along the plane's normal
"""
import cadquery as cq
from shapely.geometry import LineString, Polygon, Point, box as sbox
from shapely.ops import unary_union


def windows(region, ribs, w, keep=(), r=0.4, amin=1.5):
    """region: shapely polygon that may be opened. ribs: lines to leave standing, each w wide."""
    g = region if hasattr(region, "area") else Polygon(region)
    left = [LineString(l).buffer(w / 2, cap_style=2) for l in ribs] + list(keep)
    if left:
        g = g.difference(unary_union(left))
    g = g.buffer(-r, join_style=1).buffer(r, quad_segs=3).simplify(0.015)
    return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.area >= amin]


def raked(x0, x1, z0, z1, pitch, lean=0.32):
    """Parallel leaning ribs, the S-43's own line (side pods, servo cheeks)."""
    out, x = [], x0 - (z1 - z0) * lean
    while x <= x1:
        out.append([(x - lean, z0 - 1), (x + (z1 - z0 + 1) * lean, z1 + 1)])
        x += pitch
    return out


def warren(x0, x1, z0, z1, n):
    """Zigzag truss line with n triangles."""
    p = [(x0 + (x1 - x0) * k / n, z0 if k % 2 == 0 else z1) for k in range(n + 1)]
    return [[p[k], p[k + 1]] for k in range(n)]


def cut(shape, polys, plane, a, b):
    """plane XY: (x, y), a..b in z. XZ: (x, z), a..b in y. YZ: (y, z), a..b in x."""
    for p in polys:
        w = cq.Workplane(plane).polyline(list(p.exterior.coords)[:-1]).close()
        for h in p.interiors:
            w = w.polyline(list(h.coords)[:-1]).close()
        if plane == "XZ":
            s = w.extrude(-(b - a)).translate((0, a, 0))
        else:
            s = w.extrude(b - a).translate((0, 0, a) if plane == "XY" else (a, 0, 0))
        shape = shape.cut(s)
    return shape
