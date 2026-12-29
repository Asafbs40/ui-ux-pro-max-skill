"""Involute spur gears for CadQuery (20 deg pressure angle, standard addendum/dedendum).

Small pinions (z < 17) undercut with a standard rack; real 8T/10T micro pinions are
cut with positive profile shift. `shift` (x, in modules) moves the tooth outward and is
compensated by the operating centre distance helper below.
"""
import math

import cadquery as cq


def _inv(a):
    return math.tan(a) - a


def gear_profile(m, z, shift=0.0, pa_deg=20.0, n_inv=7, clearance=0.25):
    pa = math.radians(pa_deg)
    rp = m * z / 2
    rb = rp * math.cos(pa)
    ra = rp + m * (1 + shift)
    rf = max(rp - m * (1 + clearance - shift), 0.3 * rp)
    # tooth half-thickness angle at the pitch circle (with profile shift)
    s_half = (math.pi / 2 + 2 * shift * math.tan(pa)) / z
    pts = []
    for i in range(z):
        c = 2 * math.pi * i / z
        flank = []
        r0 = max(rb, rf)
        for k in range(n_inv + 1):
            r = r0 + (ra - r0) * k / n_inv
            a = math.acos(min(1.0, rb / r))
            t = s_half + _inv(pa) - _inv(a)          # half angle of the tooth at radius r
            flank.append((r, t))
        right = [(r * math.cos(c - t), r * math.sin(c - t)) for r, t in flank]
        left = [(r * math.cos(c + t), r * math.sin(c + t)) for r, t in reversed(flank)]
        # root: radial drop from base/involute start to root circle
        t0 = flank[0][1]
        pts.append((rf * math.cos(c - t0 - 0.02), rf * math.sin(c - t0 - 0.02)))
        pts += right + left
        pts.append((rf * math.cos(c + t0 + 0.02), rf * math.sin(c + t0 + 0.02)))
    return pts, ra, rf


def spur(m, z, width, bore, shift=0.0, hub=None):
    """Gear in the XZ plane, axis along +Y, face from y=0 to y=width, centred on the origin.
    hub = (d, length) adds a hub on the +Y side."""
    pts, ra, rf = gear_profile(m, z, shift)
    g = cq.Workplane("XZ").polyline(pts).close().extrude(-width)
    if hub:
        d, l = hub
        g = g.union(cq.Workplane("XZ").circle(d / 2).extrude(-(width + l)))
    if bore:
        g = g.cut(cq.Workplane("XZ").circle(bore / 2).extrude(-(width + (hub[1] if hub else 0) + 2))
                  .translate((0, -1, 0)))
    return g


def helical(m, z, width, bore, helix_deg, shift=0.0, dflat=0.0):
    """Helical gear (worm wheel) in the XZ plane, axis +Y, face y=0..width. The tooth
    twists by width*tan(helix)/r over the face. dflat: depth of a D-flat on the bore."""
    pts, ra, rf = gear_profile(m, z, shift)
    r = m * z / 2
    twist = math.degrees(width * math.tan(math.radians(helix_deg)) / r)
    g = cq.Workplane("XZ").polyline(pts).close().twistExtrude(-width, twist)
    if bore:
        hole = cq.Workplane("XZ").circle(bore / 2).extrude(-(width + 2)).translate((0, -1, 0))
        if dflat:
            hole = hole.cut(cq.Workplane("XY").box(bore, width + 4, bore).translate((0, width / 2, bore - dflat)))
        g = g.cut(hole)
    return g


def outside_d(m, z, shift=0.0):
    return m * (z + 2 + 2 * shift)


def centre_distance(m, z1, z2, x1=0.0, x2=0.0, pa_deg=20.0):
    """Operating centre distance for a profile-shifted pair (zero backlash)."""
    pa = math.radians(pa_deg)
    inv_w = 2 * math.tan(pa) * (x1 + x2) / (z1 + z2) + _inv(pa)
    # solve inv(a_w) = inv_w by Newton
    a = pa
    for _ in range(30):
        a -= (_inv(a) - inv_w) / (math.tan(a) ** 2)
    return m * (z1 + z2) / 2 * math.cos(pa) / math.cos(a)
