"""VEXAR livery for the RX-1 "Negev" shell, as vertex colours (no UV map needed).

    python render/paint_rx1.py            # writes render/paint.js (window.VEXAR_PAINT), a temporary file
Then node render/shot.js '<views>' draws the car with this livery (the page swaps it in for body_ref).
Delete render/paint.js and render/model.js afterwards (large, not committed).

Livery (brand/BRAND.md): teal #268E93 body, satin black roof, wing and mirrors, grey #918c8e lower body,
chrome-silver eagles (hood, tail) and VEXAR wordmark
(wing), smoked glass, white lamps, red light bar, black flaps and diffuser.
"""
import base64, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import shell_rx1 as rx                                     # noqa: E402

src = os.path.join(os.path.dirname(HERE), "ref", "RX1.stl")             # full print mesh: keeps the 0.3 mm brand marks
C = dict(TEAL=(38, 142, 147), GREY=(145, 140, 142), BLACK=(24, 25, 28), GLASS=(14, 18, 24), WHITE=(238, 238, 234),
         LAMP=(250, 248, 235), RED=(205, 18, 32), CHROME=(214, 218, 224))
m = trimesh.load(src)
V, F = np.asarray(m.vertices), np.asarray(m.faces)


def classify(P):
    """Livery colour index for points P (shell-STL frame)."""
    cx, cy, cz = P[:, 1] - rx.YF_STL, -P[:, 0], P[:, 2] + rx.BODY_DZ
    ay = np.abs(cy)
    k = np.zeros(len(P), int)                       # 0 teal
    def put(mask, i):
        k[mask] = i
    cab = 17.6 - 0.31 * (cz - 23.0)
    put((cz > 29.4) & (cx > 19) & (cx < 49), 2)                                   # roof + scoop
    put((cx > 66.5) & (cz > 26.6), 2)                                             # wing
    put((cx > 19.8) & (cx < 23.8) & (ay > 17.2) & (cz > 22.8) & (cz < 25.8), 2)    # mirrors
    put((cz > 22.6) & (cz < 30.8) & (cx > 15.5) & (cx < 47.5) & (ay > cab - 0.6) & (ay < cab + 0.25), 3)
    band = (np.abs(cx - (-1.0 + 0.62 * ay)) < 1.3) & (cz > 17.0) & (cx < 14.5) & (cx > -17)
    put((cx < -16.5) & (ay > 8.4) & (ay < 15.6) & (cz > 9.6) & (cz < 11.8), 5)
    put((cx > 79.0) & (ay < 14.2) & (cz > 15.7) & (cz < 17.7), 6)
    put((cx > 73.5) & (cz < 6.4), 2)                                              # diffuser fins
    for xa, r in zip((0.0, rx.WB), rx.ARCH_R):
        put((cx > xa + r) & (cx < xa + r + 2.0) & (cz < 6.8) & (ay > 15.4), 2)    # mud flaps
    put((cx < -15.5) & (cz > 3.8) & (cz < 6.0) & (ay < 17.2), 2)                   # splitter
    # brand marks: chrome where the debossed marks are
    near = (cx > -18) & (cx < -3.5) & (ay < 5.5) & (cz > 14)
    put(near & (rx.logo("eagle", -(cx + 10.8), -cy, 11.6) < 0.05), 7)
    near = (cx > 68) & (cx < 78.2) & (ay < 17.5) & (cz > 29)
    put(near & (rx.logo("wordmark", cy, -(cx - 73.1), 30.0) < 0.05), 7)
    near = (cx > 78) & (ay < 6.5) & (cz > 7) & (cz < 15.4)
    put(near & (rx.logo("eagle", cy, cz - 11.0, 11.0) < 0.05), 7)
    return k


# refine only the faces that straddle a colour edge (4 halvings), so the livery edges are crisp
for _ in range(4):
    kv = classify(V)
    kf = kv[F]
    mixed = np.nonzero((kf[:, 0] != kf[:, 1]) | (kf[:, 1] != kf[:, 2]))[0]
    V, F = trimesh.remesh.subdivide(V, F, face_index=mixed)
tri = V[F]
kc = classify(tri.mean(1))
cols = np.array([C[n] for n in ['TEAL', 'GREY', 'BLACK', 'GLASS', 'WHITE', 'LAMP', 'RED', 'CHROME']], float)
col = cols[kc]
m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange(len(F) * 3).reshape(-1, 3), process=False)
X, Y, Z = m.vertices.T
x, y, z = Y - rx.YF_STL, -X, Z + rx.BODY_DZ
vc = np.repeat(255.0 * (col / 255.0) ** 2.2, 3, axis=0)        # glTF vertex colours are linear
cm = trimesh.Trimesh(np.c_[x, y, z], m.faces, process=False)
cm.visual = trimesh.visual.ColorVisuals(cm, vertex_colors=np.c_[vc, np.full(len(vc), 255)].astype(np.uint8))
glb = cm.export(file_type="glb")
open(os.path.join(HERE, "paint.js"), "w").write('window.VEXAR_PAINT="%s";' % base64.b64encode(glb).decode())
print("paint.js", len(glb) // 1024, "kB,", len(cm.faces), "faces")
