"""VEXAR Summit in 3D as one HTML file: the locked scene (../track/summit/scene.py) as it is, cut down to what a phone can turn.
    WR1=... python ../deck_kit/scene_black_summit.py -- <dir> dump 1     writes <dir>/scene.pkl
    SCENE=<dir>/scene.pkl WR1=... LIVERIES=... python build_track.py out.html"""
import base64, io, os, pickle, re, sys
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "track", "summit"), os.path.join(H, "..", "broadcast")]
import track_plan as T, vads
from pack import Pack, liveries, simplify
pk = Pack(); O = pickle.load(open(os.environ["SCENE"], "rb"))
TEX = dict(asphalt="#33363b", mt_conc="#6d7075", mt_conc_w="#83868b", rock="#a08057", mount_rock="#a58560", paving="#54575c", rally_road="#8f7150", cliff="#8b6b47", mt_rockp="#8b6b47")      # textured in the renders, one colour each here
KEEP = {"terrain": 46000, "terrain_mountain": 30000, "terrain_city": 5000, "road_rally": 9000, "fascia": 7000, "rail_top": 6000, "rail": 7000, "deck": 9000, "frond": .16, "paint_stones": 3000, "dr_set": .8, "dr_boulder": .5}
srgb = lambda c: "#%02x%02x%02x" % tuple(int(round(255 * (12.92 * x if x < .0031308 else 1.055 * max(x, 0) ** (1 / 2.4) - .055))) if x < 1 else 255 for x in np.clip(c, 0, 1))
SKIP = re.compile(r"^(cam_|ray|sky|hangar|sign_|paint_no|dr_hotel|test|control|base)"); LAYER = [("rail", "rail"), ("frond", "nature"), ("trunk", "nature"), ("terrain", "ground"), ("paint_stones", "nature"), ("dr_boulder", "nature"), ("dr_ruin", "nature"), ("dr_mt", "nature"), ("dr_city", "city"), ("dr_glass", "city"), ("dr_lobby", "city"), ("lamp", "city"), ("under_led", "deck"), ("clear_tunnel", "road")]
cars = pickle.load(open(os.environ["WR1"] + "/chassis.pkl", "rb")); CAR = {re.sub(r"\.\d+$", "", c[0]) for c in cars} | {"shell"}; B = {}; quads = []
for name, v, f, mi, mats in O:
    k = re.sub(r"\.\d+$", "", name)
    if SKIP.match(k) or k in CAR: continue
    if k in ("dr_glass_w", "dr_lobby"): quads.append((k, v, f)); continue
    lay = next((b for a, b in LAYER if k.startswith(a)), "road")
    for j in np.unique(mi):
        m = mats[j] if j < len(mats) else ("none", (.5, .5, .5), 0, .6); base = m[0].split(".")[0]; c = TEX.get(base) or (srgb(m[1][:3]) if len(m[1]) == 3 else "#777777")
        em = m[2] if len(m) > 4 else 0
        if em > .3: c = srgb(m[4]); em = min(em, 3)
        else: em = 0
        B.setdefault((lay, k, base if c in TEX.values() else c, c, round(m[3], 1), em, "clear" in base), []).append((v, f[mi == j]))
for (lay, k, _, c, r, em, cl), L in sorted(B.items(), key=lambda q: str(q[0])):
    off = 0; V, F = [], []
    for v, f in L: u, inv = np.unique(f, return_inverse=True); V.append(v[u]); F.append(inv.reshape(-1, 3) + off); off += len(u)
    V, F = np.concatenate(V), np.concatenate(F); q = next((x for a, x in sorted(KEEP.items(), key=lambda x: -len(x[0])) if k.startswith(a)), None); target = int(q * len(F)) if q and q < 1 else q
    V, N, F = simplify(V, F, target, 40); pk.add(V, N, F, g=lay, k=k, c=c, r=r, em=em, cl=int(cl))
# facades: quads with their own u (mm along the wall) and v (mm up)
Q = []
for k, v, f in quads:
    a, b = v.min(0), v.max(0); n = np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]]); n /= np.linalg.norm(n); x = np.cross([0, 0, 1], n); c = (a + b) / 2; w = float(np.ptp(v @ x)); Q.append([k == "dr_lobby", *[round(float(t), 1) for t in (*c, w, b[2] - a[2])], round(float(np.arctan2(n[1], n[0])), 4)])
# one light car, eight pictures of it
K = 61.5 / 2.52; M_, LIV = liveries(os.environ["WR1"], os.environ["LIVERIES"], 1024, {0: 9000, 1: 700, 3: 600, 5: 300, 6: 2400}, True)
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
    p = os.path.join(os.environ["ART"], "backdrop_%s.jpg" % nm)
    if os.path.exists(p): bd[nm] = J(Image.open(p).convert("RGB").resize((1400, 420) if nm == "back" else (640, 240)), 78)
data = dict(liv=LIV, lap=lap, L=round(T.LAP / 1000, 2), row=T.ROW, lineX=T.LINE_X, cams=[dict(id=c[0], p=c[1:4], t=c[4], fov=c[5], name=c[6]) for c in T.CAMS], ads=ads, facades=Q, bd=bd, info=dict(rmin=T.info["min_centre_radius_mm"], first=T.info["line_to_corner1_m"], turns=T.info["turns_round_the_mountain"], up=[round(100 * r[4], 1) for r in T.RAMPS]), tun=[[t["s0"], t["s1"], t["height"]] for t in T.TUNNELS])
print(data["info"], data["tun"], len(Q)); pk.html("track.js", "style.css", "VEXAR Summit · 3D", data, sys.argv[1])
