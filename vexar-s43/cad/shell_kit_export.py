"""Export the S-43 shell designer's kit: everything a shell must clear, in the shell-STL frame.

Writes shell_kit/ (README.md there is written by hand):
  S43_keepout.stl     chassis parts at steer 0 / +-25, wheel parts also at bump +0.75 (multi-body, raw: keep >= 0.3 off)
  S43_tyres_swept.stl the four tyres only, same states (what the arches must clear)
  S43_camera_cone.stl the fixed FPV view (55 x 42 deg, 6 deg down) out to 60 mm: keep it as open as you can
  S43_markers.stl     magnet strike-disc seats (Dia 4.4 x 0.5) at the nominal heights, lamp windows, lens
  sections.json       per-x height and half-width the shell must stay outside of (from the keep-out)
Frame of every file = the shell STL frame s43v2.body_mesh() reads:
  X_stl = -Y_chassis (+X_stl = the car's right), Y_stl = X_chassis + 26.25 (front axle at Y 26.25, +Y rearward),
  Z_stl = Z_chassis - BODY_DZ (0.5: the STL's z 0 is the ground).
Run: VEXAR_MAG_F_Z=14.7 VEXAR_MAG_R_Z=13.6 python shell_kit_export.py   (studs at their lowest setting)
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, trimesh
import s43v2 as m

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shell_kit")
os.makedirs(OUT, exist_ok=True)
WHEEL = ("tyre", "rim", "cap", "knuckle", "nut", "stub")


def to_stl(P):
    P = np.asarray(P, float)
    return np.c_[-P[:, 1], P[:, 0] + m.YF_STL, P[:, 2] - m.BODY_DZ]


keep, tyres = [], []
for steer in (0, 25, -25):
    for name, wp, c, desc in m.build(with_body=False, steer=steer):
        if name.startswith("body"):
            continue
        if steer and not name.startswith(WHEEL + ("steer", "tie", "rack", "arm", "servo")):
            continue
        try:
            v, f = wp.val().tessellate(0.05, 0.3)
        except Exception:
            continue
        V = np.array([(q.x, q.y, q.z) for q in v]); F = np.array(f)
        if len(F) == 0:
            continue
        for dz in ((0.0, 0.75) if name.startswith(WHEEL) else (0.0,)):
            mesh = trimesh.Trimesh(to_stl(V + [0, 0, dz]), F, process=False)
            keep.append(mesh)
            if name.startswith("tyre"):
                tyres.append(mesh)
K = trimesh.util.concatenate(keep); K.export(os.path.join(OUT, "S43_keepout.stl"))
trimesh.util.concatenate(tyres).export(os.path.join(OUT, "S43_tyres_swept.stl"))

# camera cone (fixed: do not move the camera)
lens = np.array([26.0, 0.0, 24.8]); R = 60.0
Hf, Vf = np.radians(55), 2 * np.arctan(np.tan(np.radians(27.5)) * 0.75)
corners = []
for vv, uu in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
    az, el = np.arctan(uu * np.tan(Hf / 2)), np.arctan(vv * np.tan(Vf / 2)) - np.radians(m.CAM_TILT)
    corners.append(lens + R * np.array([-np.cos(el) * np.cos(az), np.sin(az) * np.cos(el), np.sin(el)]))
cone = trimesh.Trimesh(to_stl([lens] + corners), [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1], [1, 3, 2], [1, 4, 3]])
cone.fix_normals(); cone.export(os.path.join(OUT, "S43_camera_cone.stl"))

# markers: strike discs at the nominal magnet tops (+gap), lamp windows, lens
mk = []
for x, ys, ztop in ((m.MAG_F_X, m.MAG_F_Y, m.MAG_F_Z1), (m.MAG_R_X, m.MAG_R_Y, m.MAG_R_Z1)):
    for y in ys:
        d = trimesh.creation.cylinder(2.2, m.STRIKE_T, sections=32)
        d.apply_translation([x, y, ztop + m.MAG_GAP + m.STRIKE_T / 2]); mk.append(d)
for (x, y, z) in [(m.LED_X - 1.0, s * y, z) for s in (1, -1) for y, z in m.LAMP_F] + [(m.REAR_LED_X + dx + 0.6, s * y, z) for s in (1, -1) for y, z, dx in m.LAMP_R]:
    b = trimesh.creation.box([0.6, 3.0, 2.0]); b.apply_translation([x, y, z]); mk.append(b)
s = trimesh.creation.icosphere(2, 0.8); s.apply_translation(lens); mk.append(s)
M = trimesh.util.concatenate(mk); M.vertices = to_stl(M.vertices); M.export(os.path.join(OUT, "S43_markers.stl"))

# sections: what the inside of the shell must stay above / outside of (chassis frame numbers, easier to read)
Kc = np.c_[K.vertices[:, 1] - m.YF_STL, -K.vertices[:, 0], K.vertices[:, 2] + m.BODY_DZ]
sec = []
for x in np.arange(np.floor(Kc[:, 0].min()), np.ceil(Kc[:, 0].max()) + 1, 2.0):
    sel = Kc[np.abs(Kc[:, 0] - x) < 1.0]
    if len(sel):
        mid = sel[np.abs(sel[:, 1]) < 8]
        sec.append({"x": float(x), "top_z": round(float(sel[:, 2].max()), 2),
                    "top_z_centre_16mm": round(float(mid[:, 2].max()), 2) if len(mid) else None,
                    "half_width": round(float(np.abs(sel[:, 1]).max()), 2)})
info = {"frame": "chassis numbers: x rearward from the front axle, y + left, z up from the ground",
        "keepout_bbox_chassis": {"x": [round(float(Kc[:, 0].min()), 2), round(float(Kc[:, 0].max()), 2)],
                                 "y": [round(float(Kc[:, 1].min()), 2), round(float(Kc[:, 1].max()), 2)],
                                 "z": [round(float(Kc[:, 2].min()), 2), round(float(Kc[:, 2].max()), 2)]},
        "magnets": {"front": {"x": m.MAG_F_X, "y": list(m.MAG_F_Y), "top_range": list(m.MAG_F_RANGE)},
                    "rear": {"x": round(m.MAG_R_X, 2), "y": list(m.MAG_R_Y), "top_range": list(m.MAG_R_RANGE)},
                    "magnet": "N52 dia %.1f x %.1f, gap %.2f to a dia 4.4 x %.1f steel disc" % (m.MAG_D, m.MAG_T, m.MAG_GAP, m.STRIKE_T)},
        "sections": sec}
json.dump(info, open(os.path.join(OUT, "sections.json"), "w"), indent=1)
print(json.dumps(info["keepout_bbox_chassis"]), len(sec), "sections")
for r in sec:
    print(r)
