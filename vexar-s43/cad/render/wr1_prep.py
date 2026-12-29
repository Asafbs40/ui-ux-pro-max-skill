"""Work files for paint_wr1.py:   python wr1_prep.py <WR1.stl> <q0.pkl from shell_wr1_parts.py> <work dir>"""
import os, pickle, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import shell_wr1 as W
stl, pkl, wd = sys.argv[1:4]; os.makedirs(os.path.join(wd, "art"), exist_ok=True); o = os.path.join(wd, "o.stl")
t = trimesh.load(stl); v = t.vertices; t.vertices = np.c_[v[:, 1] - W.YF_STL, -v[:, 0], v[:, 2] + W.BODY_DZ] / W.S; t.export(o); t = trimesh.load(o, process=False); np.save(o + ".npy", W.classify(t.triangles_center))
pickle.dump([(n, (v / W.S).astype("f4"), f.astype("i4"), c) for (n, s), (v, f, c) in pickle.load(open(pkl, "rb")).items() if len(v) and not n.startswith(("body", "plate_engrave"))], open(os.path.join(wd, "chassis.pkl"), "wb"))
import wr1_art as A
for n in ("team", "blue", "signature"): A.make(n, os.path.join(wd, "art"))
