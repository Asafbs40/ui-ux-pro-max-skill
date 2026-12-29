"""The locked track scene with the WR-1 shell in gloss black on every car (owner, 2026-12-25: black for the deck). track/scene.py is read, never changed.
    WR1=<work dir of cad/render/studio_prep.py> python scene_black.py -- <outdir> <shots> <samples>      same options as track/scene.py
    FP="x,y,up,name;..." adds driver's views fpv<name>;  CARS="d:e,d:e" puts rivals d mm ahead and e mm left of each of them"""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "..", "track", "scene.py"); t = open(P).read(); sys.path.insert(0, os.path.join(H, "..", "track"))
DRESS = r'''
def dress():
    import pickle; wd = os.environ["WR1"]; K = SHELL_MM / 1000
    for o in list(car.objects): car.objects.unlink(o)
    d = np.load(os.path.join(wd, "shell.npz")); f, G = d["f"], d["g"].copy(); G[(G == 2) & (d["v"][f].mean(1)[:, 0] > 1)] = 4      # tail lamps: slot 4
    lin = lambda h: srgb(h); q = lambda n, c, r, m=0, coat=0, e=None, s=0: mat("wr_" + n, lin(c), m, r, coat=coat, emit=lin(e) if e else None, estr=s)
    me = bpy.data.meshes.new("shell"); me.from_pydata((d["v"] * K).tolist(), [], f.tolist())
    for m in (q("paint", "#0b0c0e", .20, .25, 1), q("glass", "#050607", .04, 0, 1), q("head", "#e9eef5", .2, 0, 1, "#eaf2ff", 3.2), q("dark", "#0a0b0c", .55), q("tail", "#6a0202", .2, 0, 1, "#ff0600", 1.6), q("emblem", "#e6e8ea", .25, .6), q("carbon", "#0d0e10", .3, .1, 1), q("sig", "#f4f6f8", .3)): me.materials.append(m)
    me.polygons.foreach_set("material_index", G); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.normals_split_custom_set(d["n"].reshape(-1, 3).tolist()); car.objects.link(bpy.data.objects.new("shell", me)); ms = {}
    for n, vv, ff, c in pickle.load(open(os.path.join(wd, "chassis.pkl"), "rb")):
        if n.startswith(("mag_", "magnet")): continue
        k = "tyre" if n.startswith("tyre") else "rim" if n.startswith("rim") else "letters" if n.startswith("letters") else c if isinstance(c, str) and c[0] == "#" else "#444444"
        if k not in ms: ms[k] = q(k, *dict(tyre=("#0f1012", .72), rim=("#f1f2f2", .32), letters=("#54575b", .7)).get(k, (k, .5)))
        m = bpy.data.meshes.new(n); m.from_pydata((vv * K).tolist(), [], ff.tolist()); m.materials.append(ms[k]); car.objects.link(bpy.data.objects.new(n, m))


dress()


def place('''
W = re.search(r"^WB_REAL, WB = ([\d.]+), ([\d.]+)$", open(os.path.join(H, "..", "cad", "shell_wr1.py")).read(), re.M); mm = float(W[2]) / float(W[1])      # mm per shell unit
assert t.count("\ndef place(") == 1; t = t.replace("\ndef place(", DRESS.replace("SHELL_MM", str(float(mm))), 1)
fp = [q.split(",") for q in os.environ.get("FP", "").split(";") if q]; cars = [tuple(map(float, c.split(":"))) for c in os.environ.get("CARS", "").split(",") if c]
if fp:
    assert t.count("xp = T.PIT[") == 1; t = t.replace("xp = T.PIT[", f"for x_, y_, u_, _n in {fp!r}:\n    i0 = at(float(x_), float(y_), u_ == '1')\n    for d_, e_ in {cars!r}: place((i0 + int(d_ / (T.LAP / N))) % N, e_)\nxp = T.PIT[", 1)
    t = t.replace('"fpv": (4300, 480, True),', '"fpv": (4300, 480, True), ' + "".join(f'"fpv{n}": ({x}, {y}, {u == "1"}), ' for x, y, u, n in fp), 1)
# the phone shows a higher slice of the 4:3 sensor (camera untouched): horizon at row .54, body line at row .71 instead of .46
a = "elif s.startswith(\"fpv\"):\n"; assert t.count(a) == 1; t = t.replace(a, a + "        cd.shift_y = .125\n", 1); b = "for s in sorted(SHOTS, key=lambda q: q == \"pan\"):"; assert t.count(b) == 1; i = t.index("\n", t.index(b)); t = t[:i] + "\n    cd.shift_y = 0" + t[i:]
exec(compile(t, P, "exec"), {"__name__": "__main__", "__file__": P})
