"""VEXAR Summit in 3D as one HTML file: the league track (../track/summit2/scene2.py) as it is, cut down to what a phone can turn.
    python ../track/summit2/export2.py <scene.blend> <dir> dump     writes <dir>/scene.pkl
    SCENE=<dir>/scene.pkl WR1=... LIVERIES=... python build_track.py out.html"""
import base64, io, os, pickle, re, sys
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "track", "summit2"), os.path.join(H, "..", "broadcast")]
import track_plan as T, vads
from pack import Pack, liveries, simplify
pk = Pack(); O = pickle.load(open(os.environ["SCENE"], "rb")); INFO = T.checks()
TEX = dict(asphalt="#33363b", concrete="#83868b", conc_dark="#4c4f54", sandstone="#a5593a", rally_road="#a8704a", paving="#54575c", water="#cfe2ea", pool="#1d5a63", clear_rail="#e9f5ff", flag_v="#e4ff00", flag_b="#0088ff", flag_w="#eef0f2", scr_volt="#e4ff00", scr_blue="#0088ff", scr_big="#0088ff")      # textured in the renders, one colour each here
NAME = dict(rally="road_rally", dr_stone="dr_boulder", led="under_led", dr_acacia="frond_acacia", dr_tree="frond_tree", dr_palm="frond_palm", dr_tuft="frond_tuft", water="water", water_pool="pool", kerb="edge")
KEEP = {"terrain_rock": 80000, "terrain_city": 5000, "road_rally": 14000, "dr_boulder": .12, "skirt": 2500, "frond": .16, "deck": 12000, "set/steel": .4, "set/cloth": .35, "set/skin": .25, "set/tyre_stack": .5, "set/white_m": .6}
srgb = lambda c: "#%02x%02x%02x" % tuple(int(round(255 * (12.92 * x if x < .0031308 else 1.055 * max(x, 0) ** (1 / 2.4) - .055))) if x < 1 else 255 for x in np.clip(c, 0, 1))
LAYER = [("rail", "rail"), ("frond", "nature"), ("terrain", "ground"), ("dr_boulder", "nature"), ("water", "nature"), ("pool", "nature"), ("under_led", "deck"), ("deck", "deck")]; CITY = re.compile("brick|wood|roof|cloth|skin|room|glass|lamp_w|metal_blue"); B = {}; quads = []
for name, v, f, mi, mats in O:
    k = re.sub(r"\.\d+$", "", name); k = NAME.get(k, k)
    if k == "hall": continue
    for j in np.unique(mi):
        m = mats[j] if j < len(mats) else ("none", (.5, .5, .5), 0, .6, (0, 0, 0), 1.); base = m[0].split(".")[0]; g = f[mi == j]
        if base.startswith("ad_"): continue      # drawn from ads.json
        if re.match(r"win\d", base): quads += [v[g[i:i + 2].ravel()] for i in range(0, len(g), 2)]; continue
        lay = "city" if k == "set" and CITY.match(base) else next((b for a, b in LAYER if k.startswith(a)), "road"); c = TEX.get(base) or (srgb(m[1][:3]) if len(m[1]) == 3 else "#777777"); em = m[2] if m[2] > .3 else 0
        if em: c = srgb(m[4]); em = min(em, 3)
        B.setdefault((lay, k, base, c, round(m[3], 1), em, m[5] < .3), []).append((v, g))
for (lay, k, base, c, r, em, cl), L in sorted(B.items(), key=lambda q: str(q[0])):
    off = 0; V, F = [], []
    for v, f in L: u, inv = np.unique(f, return_inverse=True); V.append(v[u]); F.append(inv.reshape(-1, 3) + off); off += len(u)
    V, F = np.concatenate(V), np.concatenate(F); q = next((x for a, x in sorted(KEEP.items(), key=lambda x: -len(x[0])) if (k + "/" + base if "/" in a else k).startswith(a)), None); target = int(q * len(F)) if q and q < 1 else q
    V, N, F = simplify(V, F, target, 40); pk.add(V, N, F, g=lay, k=k, c=c, r=r, em=em, cl=int(cl))
# facades: quads with their own u (mm along the wall) and v (mm up)
Q = []
for v in quads: a, b = v.min(0), v.max(0); n = np.cross(v[1] - v[0], v[2] - v[0]); n /= np.linalg.norm(n); x = np.cross([0, 0, 1], n); c = (a + b) / 2; Q.append([False, *[round(float(t), 1) for t in (*c, np.ptp(v @ x), b[2] - a[2])], round(float(np.arctan2(n[1], n[0])), 4)])
# one light car, eight pictures of it
cars = pickle.load(open(os.environ["WR1"] + "/chassis.pkl", "rb")); K = 61.5 / 2.52; M_, LIV = liveries(os.environ["WR1"], os.environ["LIVERIES"], 1024, {0: 9000, 1: 700, 3: 600, 5: 300, 6: 2400}, True)
for name, V, N, F, uv in M_: pk.add(V * K, N, F, uv=uv, g="car", k=name, c={"body": "#ffffff", "glass": "#0b0d0f", "dark": "#0d0e10"}[name], r={"glass": .05, "dark": .6}.get(name, .28), m=0)
for pre, c, n in (("tyre", "#111214", 260), ("rim", "#f1f2f2", 260), ("cap_", "#0088FF", 40), ("leds_front", "#f2f6ff", 80), ("leds_rear", "#c40a0a", 80)):
    V, F, o = [], [], 0
    for q in cars:
        if q[0].startswith(pre): V.append(np.asarray(q[1], float) * K); F.append(np.asarray(q[2]) + o); o += len(q[1])
    V, N, F = simplify(np.concatenate(V), np.concatenate(F), n * 4, 40); pk.add(V, N, F, g="car", k={"cap_": "nut", "leds_front": "head", "leds_rear": "tail"}.get(pre, pre), c=c, r=.5, m=0)
# the lap: centre, height, half width and heading every 40 mm
n = int(T.LAP // 40); q = np.arange(n) * T.LAP / n; ip = lambda a: np.interp(q, np.r_[T.s, T.LAP], np.r_[a, a[0]]); lap = np.c_[ip(T.C[:, 0]), ip(T.C[:, 1]), ip(T.Z), ip(T.HW)].round(1).tolist()
cfg = vads.load(); slot = {s["id"]: s for s in cfg["slots"]}; ads = []; J = lambda im, q=82: (lambda b: (im.save(b, "JPEG", quality=q), "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode())[1])(io.BytesIO())
for a in T.ADS:
    s = slot[a["id"]]; w, h = s["size"]; im = Image.fromarray(vads.panel(cfg["sponsors"][s["sponsor"]], w, h)); im.thumbnail((640, 640)); y = [s["yaw"][0]] if len(s["yaw"]) == 2 else s["yaw"]
    ads.append(dict(id=a["id"], name=a["name"], c=s["c"], size=[w, h], yaw=s["yaw"], box=s.get("box", False), img=J(im)))
bd = {}
for nm in ("back", "left", "right"):
    p = os.path.join(os.environ.get("ART", ""), "backdrop_%s.jpg" % nm)      # optional: the hall behind the table is dark by default
    if os.path.exists(p): bd[nm] = J(Image.open(p).convert("RGB").resize((1400, 420) if nm == "back" else (640, 240)), 78)
data = dict(liv=LIV, lap=lap, L=round(T.LAP / 1000, 2), row=T.ROW, lineX=T.LINE_X, cams=[dict(id=c[0], p=c[1:4], t=c[4], fov=c[5], name=c[6]) for c in T.CAMS], ads=ads, facades=Q, bd=bd, info=dict(rmin=INFO["min_centre_radius_mm"], first=INFO["line_to_corner1_m"], rally=INFO["rally_share"], up=[round(100 * r[4], 1) for r in T.RAMPS]))
print(data["info"], len(Q)); pk.html("track.js", "style.css", "VEXAR Summit · 3D", data, sys.argv[1])
