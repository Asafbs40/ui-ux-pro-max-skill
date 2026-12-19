"""VEXAR SB-04W: display study of the 2007 Impreza WRC look on the S-43 chassis, for owner approval.

REFERENCE / DISPLAY STUDY ONLY, NEVER FOR SALE (CLAUDE.md): the body is a real car's protected design.
No Subaru marks, no sponsor logos: the livery (paint_sb4w.py) keeps only colours and shapes.

Start: ref/SB03.stl (the GD Impreza source surface at its real proportions, uniform 1:38.9, WB 64.6,
watertight, fit-gated). Nothing in the proportions is changed. Added, as in the owner's photo:
  - WRC wheel-arch flares: the skin around each arch moves out by FLARE (0.8 mm = 31 mm full size,
    the WRC car's 1800 mm against the road car's 1740), cosine fall-off, inner wall moves with it
    (wall thickness unchanged, tyre clearance only grows);
  - roof vent (the WRC roof scoop) at the front of the roof.
Chassis, camera and everything else: untouched (owner, 2026-12-19: shell first, camera after approval).

    python shell_sb4w.py      ->  ref/SB04W.stl     gate: python shell_check.py ref/SB04W.stl --wb 64.6
"""
import os
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
YF_STL, BODY_DZ, WB = 26.25, 0.5, 64.6
FLARE = 0.8
# owner 2026-12-19: "the body-to-wheel ratio as in the photo". The S12B rolls on 205/65 R15 gravel tyres,
# 647 mm; ours are 15.0 -> 1:43.1, WB 2535/43.1 = 58.8. The pod's shortest slot is 59.0, so WB 59.0
# (1:42.97, wheel/body 0.3 % off the photo). SB03 was 1:38.9 (set by the chassis width): wheels 10 % small.
WB_NEW = float(os.environ.get("VEXAR_SB4W_WB", "59.0"))
K = WB_NEW / WB                 # uniform: every proportion of the car is kept, about front axle / centre / ground


def to_chassis(V):
    return np.c_[V[:, 1] - YF_STL, -V[:, 0], V[:, 2] + BODY_DZ]


def to_stl(P):
    return np.c_[-P[:, 1], P[:, 0] + YF_STL, P[:, 2] - BODY_DZ]


def main():
    import manifold3d as mf
    m = trimesh.load(os.path.join(HERE, "ref", "SB03.stl"))
    P = to_chassis(np.asarray(m.vertices))
    x, y, z = P.T
    ay = np.abs(y)
    d = np.zeros(len(P))
    for xa in (0.0, WB):
        wx = np.clip(1 - np.abs(x - xa) / 14.0, 0, 1)
        wx = 0.5 - 0.5 * np.cos(np.pi * wx)                       # smooth 0..1..0 along the car
        wz = np.clip((19.0 - z) / 3.0, 0, 1) * np.clip((z - 3.0) / 2.0, 0, 1)
        wy = np.clip((ay - 14.0) / 4.0, 0, 1)                    # outer panels only (not the cockpit pockets)
        d = np.maximum(d, FLARE * wx * wz * wy)
    P[:, 1] += np.sign(y) * d
    body = trimesh.Trimesh(to_stl(P), m.faces, process=False)
    M = mf.Manifold(mf.Mesh(vert_properties=np.asarray(body.vertices, np.float32), tri_verts=np.asarray(body.faces, np.uint32)))
    # roof vent: a low scoop at the front of the roof, open face painted black
    roof = trimesh.creation.box(extents=[6.4, 5.0, 2.0])
    roof.apply_translation([0, 0, 0])
    sc = trimesh.Trimesh(roof.vertices * [1, 1, 1], roof.faces)
    # place in chassis frame: x 22.5..27.5, centred y, bottom buried in the roof, top 0.9 above it
    zr = float(np.max(z[(np.abs(x - 25) < 2.5) & (ay < 3)]))
    c = np.array([25.0, 0.0, zr - 0.1])
    sv = to_stl(np.asarray(sc.vertices)[:, [1, 0, 2]] * [1, 1, 1] + c)
    S = mf.Manifold(mf.Mesh(vert_properties=np.asarray(sv, np.float32), tri_verts=np.asarray(sc.faces[:, ::-1] if trimesh.Trimesh(sv, sc.faces).volume < 0 else sc.faces, np.uint32)))
    M = M + S
    o = M.to_mesh()
    Q = to_chassis(np.asarray(o.vert_properties[:, :3], float)) * K
    out = trimesh.Trimesh(to_stl(Q), o.tri_verts, process=False)
    q = Q[(np.abs(Q[:, 0] - WB_NEW) < 6) & (Q[:, 2] > 8) & (Q[:, 2] < 18)]
    print("scale 1:%.2f  WB %.1f  L %.1f  W %.1f  H %.1f  half-width over the rear arch %.2f (rear tyre outer face 21.25)"
          % (38.9 / K, WB_NEW, np.ptp(Q[:, 0]), np.ptp(Q[:, 1]), Q[:, 2].max(), np.abs(q[:, 1]).max()))
    out.export(os.path.join(HERE, "ref", "SB04W.stl"))
    print("SB04W faces", len(out.faces), "watertight", out.is_watertight, "vol %.0f mm3 (PA12 %.1f g)" % (out.volume, out.volume * 1.01e-3),
          "roof z %.2f, flare max %.2f" % (zr, d.max()))


if __name__ == "__main__":
    main()
