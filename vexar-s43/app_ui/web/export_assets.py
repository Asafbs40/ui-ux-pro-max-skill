"""The asset pack of the web app: the locked Summit track with the WR-1 car (cleared, see CLAUDE.md) in the eight neutral liveries, without sponsor names.
    Build the track page with LIVERIES=<out dir of NEUTRAL=1 livery_set.py>; the app serves track3d.* as public/sim/summit.*
    TRACK=<built view3d track page> [CAR=<neutral_car.py result> PICS=<scene_web.py renders: low, fly, rally .png>: the neutral car instead] python export_assets.py <out dir>      (needs numpy, pillow)
Writes track3d.bin (gzip: meshes), track3d.json (their list, boards, cameras, backdrops), lap.json (line and start row, for the race), low/live/win.jpg, logo.webp"""
import base64, gzip, io, json, os, pickle, re, sys
import numpy as np
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(H, "..", ".."); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
m = re.search(r'<script id="meta" type="application/json">(.*?)</script><script id="geo" type="text/plain">(.*?)</script>', open(os.environ["TRACK"]).read(), re.S); M = json.loads(m[1]); buf = gzip.decompress(base64.b64decode(m[2]))
car = [q for q in M["meshes"] if q["g"] == "car"]; cut = min(q["p"] for q in car); keep = [q for q in M["meshes"] if q["g"] != "car"]
assert car and all(max(q["p"], q["nn"], q["i"]) < cut for q in keep) and all(min(q["p"], q["nn"], q["i"]) >= cut for q in car)      # the shell is one block at the end
NEUTRAL = os.environ.get("CAR"); b = bytearray(buf[:cut] if NEUTRAL else buf); keep = keep if NEUTRAL else list(M["meshes"]); COL = dict(paint=("#0b0c0e", .2, .3), glass=("#050607", .05, 0), head=("#f2f6ff", .3, 0), tail=("#c40a0a", .3, 0), dark=("#0d0e10", .55, 0), tyre=("#111214", .7, 0), rim=("#d5d9de", .35, .4), accent=("#E4FF00", .4, 0))
def put(a):
    while len(b) % 4: b.append(0)
    o = len(b); b.extend(a.tobytes()); return o
for k, v, f, n in (pickle.load(open(NEUTRAL, "rb")) if NEUTRAL else []):
    lo, sp = v.min(0), np.maximum(v.max(0) - v.min(0), 1e-6); q = np.round((v - lo) / sp * 65535).astype(np.int64); d = np.diff(q, axis=0, prepend=0).T.astype(np.uint16); i = f.reshape(-1).astype(np.int64); c, r, me = COL[k]
    keep.append(dict(g="car", k=k, c=c, r=r, m=me, n=len(v), t=len(f), lo=lo.round(4).tolist(), sp=sp.round(5).tolist(), p=put(d), nn=put(np.round(n * 32767).astype(np.int16).T), i=put(np.diff(i, prepend=0).astype(np.int32))))
logo = Image.open(os.path.join(V, "brand/src/v2/lockup_on_dark.png")).convert("RGBA"); logo = logo.crop(logo.getbbox())
def board(w, h):      # our own mark, repeated on the long skirts
    k = 1024 / max(w, h); W, Q = round(w * k), round(h * k); im = Image.new("RGB", (W, Q), "#0C0E11"); n = max(1, round(w / h / 9)); l = logo.copy(); l.thumbnail((W / n * .74, Q * .62), Image.LANCZOS)
    for j in range(n): im.paste(l, (round((j + .5) * W / n - l.width / 2), (Q - l.height) // 2), l)
    if min(w, h) > 60: ImageDraw.Draw(im).rectangle((0, Q - max(3, Q // 28), W, Q), fill="#E4FF00")
    o = io.BytesIO(); im.save(o, "JPEG", quality=86); return "data:image/jpeg;base64," + base64.b64encode(o.getvalue()).decode()
ads = [dict(c=a["c"], size=a["size"], yaw=a["yaw"], box=a["box"], img=board(*a["size"])) for a in M["ads"]]
liv = []      # the eight cars: one picture each, neutral (no sponsor names), beside the pack
for l in M.get("liv", []):
    open(os.path.join(OUT, f"car-{l['n']}.webp"), "wb").write(base64.b64decode(l["img"].split(",")[1])); liv.append({**{k: l[k] for k in ("n", "c", "rim", "nut", "r", "m")}, "img": f"/sim/car-{l['n']}.webp"}); print("@", f"car-{l['n']}.webp")
z = lambda n, o: (open(os.path.join(OUT, n), "w").write(json.dumps(o, separators=(",", ":"))), print("@", n, os.path.getsize(os.path.join(OUT, n))))
z("track3d.json", dict(meshes=keep, ads=ads, liv=liv, facades=M["facades"], bd=M["bd"], cams=[dict(id=c["id"], p=c["p"], t=c["t"]) for c in M["cams"]])); z("lap.json", {k: M[k] for k in ("lap", "L", "row", "lineX")})
open(os.path.join(OUT, "track3d.bin"), "wb").write(gzip.compress(bytes(b), 9, mtime=0)); print("@ track3d.bin", os.path.getsize(os.path.join(OUT, "track3d.bin")))
PICS = os.environ["PICS"] if NEUTRAL else os.path.join(V, "deck_kit/images/app"); SRC = ("low.png", "fly.png", "rally.png") if NEUTRAL else ("low.jpg", "live.jpg", "win.jpg")
def crop(p, w, h):
    im = Image.open(os.path.join(PICS, p)).convert("RGB")
    if w: W = min(im.width, int(im.height * w)); x = (im.width - W) // 2; im = im.crop((x, 0, x + W, im.height))
    im.thumbnail((1280 if not w else 9999, h), Image.LANCZOS); return im
for p, n, w in zip(SRC, ("low.jpg", "live.jpg", "win.jpg"), (1.05, 0, 1.25)):
    if os.path.exists(os.path.join(PICS, p)): crop(p, w, 1080).save(os.path.join(OUT, n), quality=82, progressive=True); print("@", n)
    else: print("@ missing", p)
logo.thumbnail((900, 900), Image.LANCZOS); logo.save(os.path.join(OUT, "logo.webp"), quality=90)
