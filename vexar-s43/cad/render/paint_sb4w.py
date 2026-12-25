"""Livery of the SB-04W display study (the owner's 2007 WRC photo), as vertex colours.
Colours and shapes only: World Rally blue body, yellow-green side swoosh with the blue disc,
yellow fender stripe, gold-free (rims are chassis parts, not painted here), dark glass, white lamps,
black grille/lower bumper/sills. NO Subaru stars, NO sponsor names or logos.

    python render/paint_sb4w.py      # writes render/paint.js (temporary, not committed)
"""
import base64, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
YF_STL, BODY_DZ = 26.25, 0.5
C = [(22, 66, 168), (196, 228, 38), (16, 17, 20), (12, 16, 22), (236, 238, 240), (120, 124, 130)]
BLUE, YEL, BLACK, GLASS, LAMP, GREY = range(6)
m = trimesh.load(os.path.join(os.path.dirname(HERE), "ref", "SB04W.stl"))
V, F = np.asarray(m.vertices), np.asarray(m.faces)


def classify(P, N=None):
    K = 59.0 / 64.6                                   # SB04W is SB03 x K (shell_sb4w.py): paint in the SB03 frame
    x, y, z = (P[:, 1] - YF_STL) / K, -P[:, 0] / K, (P[:, 2] + BODY_DZ) / K
    ay = np.abs(y)
    k = np.full(len(P), BLUE)
    side = ay > 17.0
    # swoosh: big yellow-green blade over the doors and rear quarter, rising to the C-pillar
    top = 15.5 + 0.26 * (x - 22)                     # upper edge climbs rearward
    blade = side & (x > 20) & (x < 66) & (z > 5.6) & (z < np.minimum(top, 26.5)) & ((x - 20) > (13.5 - z) * 1.4)
    k[blade] = YEL
    disc = side & (((x - 31.5) / 6.6) ** 2 + ((z - 12.6) / 6.0) ** 2 < 1)   # the blue disc at the front of the blade
    k[disc] = BLUE
    # yellow stripe along the front fender top, into the door
    k[side & (x > -14) & (x < 22) & (np.abs(z - (17.2 + 0.03 * x)) < 0.55)] = YEL
    # glass: above the beltline in the cabin
    belt = 26.6
    k[(z > belt) & (x > 14.5) & (x < 66) & (ay > 14.5) & (z < 34.8)] = GLASS            # side windows
    k[(x > 8.5) & (x < 24.5) & (z > 25.6) & (z < 0.58 * (x - 8.5) + 26.0) & (ay < 16)] = GLASS   # windscreen
    k[(x > 57) & (x < 71) & (z > 29.5) & (ay < 15.5) & (z < 37.0 - 0.55 * (x - 57))] = GLASS    # rear window
    # lamps
    k[(x < -14) & (z > 17.2) & (z < 21.2) & (ay > 10.0) & (ay < 19.5)] = LAMP
    k[(x > 82) & (z > 21.0) & (z < 25.0) & (ay > 10.5)] = LAMP
    # black: grille, lower intake, splitter, sills, rear valance, roof vent mouth
    k[(x < -19) & (ay < 8.0) & (z > 13.5) & (z < 18.0)] = BLACK
    k[(x < -18) & (ay < 15.0) & (z > 6.0) & (z < 11.5)] = BLACK
    k[z < 5.6] = BLACK
    k[(x > 82) & (z < 9.0)] = BLACK
    k[(x > 22.2) & (x < 22.9) & (ay < 3.2) & (z > 37.6)] = BLACK
    return k


# uniform subdivision (no T-junctions: refining only the edge faces left cracks that showed the dark
# inner wall), then smooth per-vertex colours on an indexed mesh
V, F = trimesh.remesh.subdivide_to_size(V, F, max_edge=0.9)
col = np.array(C, float)[classify(V)]
X, Y, Z = V.T
vc = 255.0 * (col / 255.0) ** 2.2
cm = trimesh.Trimesh(np.c_[Y - YF_STL, -X, Z + BODY_DZ], F, process=False)
cm.visual = trimesh.visual.ColorVisuals(cm, vertex_colors=np.c_[vc, np.full(len(vc), 255)].astype(np.uint8))
glb = cm.export(file_type="glb")
open(os.path.join(HERE, "paint.js"), "w").write('window.VEXAR_PAINT="%s";' % base64.b64encode(glb).decode())
print("paint.js", len(glb) // 1024, "kB,", len(cm.faces), "faces")
