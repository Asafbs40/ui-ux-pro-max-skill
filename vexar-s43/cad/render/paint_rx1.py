"""VEXAR livery for the RX-1 "Negev" shell, as vertex colours (no UV map needed).

    python render/paint_rx1.py            # writes render/paint.js (window.VEXAR_PAINT), a temporary file
Then node render/shot.js '<views>' draws the car with this livery (the page swaps it in for body_ref).
Delete render/paint.js and render/model.js afterwards (large, not committed).

Livery v3.4b (owner's reference, 2026-12-19): white body, teal #268E93 lower sweep rising to the rear with
three claw strokes, teal arch talons, hood stripes, a roof-to-tail centre stripe, the falcon disc + VEXAR RACING
on the doors; earlier: 
chrome-silver eagles (hood, tail) and VEXAR wordmark
(wing), smoked glass, v3.4 black falcon-eye lamp pods with white LEDs, black V grille, red wrap-around
v3.4e tail: dark falcon-eye lamp sockets, chrome falcon, big black diffuser.
"""
import base64, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import shell_rx1 as rx                                     # noqa: E402

src = os.environ.get("VEXAR_PAINT_SRC") or os.path.join(os.path.dirname(HERE), "ref", "RX1.stl")             # full print mesh: keeps the 0.3 mm brand marks
C = dict(TEAL=(38, 142, 147), GREY=(145, 140, 142), BLACK=(24, 25, 28), GLASS=(14, 18, 24), WHITE=(238, 238, 234),
         LAMP=(250, 248, 235), RED=(205, 18, 32), CHROME=(214, 218, 224))
m = trimesh.load(src)
V, F = np.asarray(m.vertices), np.asarray(m.faces)


_TXT = {}


def text_mask(txt, u, v, height):
    """True where (u, v) mm falls inside `txt` set `height` mm tall, centred on (0, 0) (Inter Display Bold)."""
    from PIL import Image, ImageDraw, ImageFont
    if txt not in _TXT:
        f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 200)
        l, t, r, b = f.getbbox(txt)
        im = Image.new("L", (r - l + 20, b - t + 20), 0)
        ImageDraw.Draw(im).text((10 - l, 10 - t), txt, fill=255, font=f)
        _TXT[txt] = (np.asarray(im) > 127, b - t)
    a, hpx = _TXT[txt]
    sc = hpx / height
    col = np.round(u * sc + a.shape[1] / 2).astype(int)
    row = np.round(-v * sc + a.shape[0] / 2).astype(int)
    ok = (col >= 0) & (col < a.shape[1]) & (row >= 0) & (row < a.shape[0])
    out = np.zeros(np.shape(u), bool)
    out[ok] = a[row[ok], col[ok]]
    return out


def classify(P):
    """Livery colour index for points P (shell-STL frame)."""
    cx, cy, cz = P[:, 1] - rx.YF_STL, -P[:, 0], P[:, 2] + rx.BODY_DZ
    ay = np.abs(cy)
    k = np.full(len(P), 4)                          # v3.4b owner livery: white base, teal claw sweeps
    def put(mask, i):
        k[mask] = i
    cab = 17.6 - 0.31 * (cz - 23.0)
    sgn = np.where(cy >= 0, 1.0, -1.0)
    side = (ay > rx.W_CORE(cx) - 1.6) & (cz > 5.0) & (cz < 22.0)
    # lower-body sweep: low at the nose, rising to the rear haunch
    t = np.clip((cx + 5.0) / 70.0, 0, 1)
    put(side & (cz < 8.6 + 9.4 * t * t * (3 - 2 * t)), 0)
    # three claw strokes ahead of the rear flare, pointed forward
    for x0, z0 in ((31.0, 12.2), (37.5, 14.6), (44.0, 16.9)):
        u = cx - x0
        put(side & (u > 0) & (u < 17) & (np.abs(cz - (z0 + 0.30 * u)) < 0.95 * np.clip(u / 7.0, 0, 1)), 0)
    # arch outlines (talons round the wheels)
    for xa in (0.0, rx.WB):
        rr = np.hypot(cx - xa, cz - rx.AXLE_Z - 0.3)
        hw = rx.FLARES[0 if xa == 0.0 else 1][2]
        put((ay > hw - 1.3) & (rr > 10.3) & (rr < 11.9) & (cz > rx.AXLE_Z), 0)
    # lower nose teal under the bumper blade, teal hood stripes, teal roof-to-tail centre stripe
    put((cx < -14.5) & (cz < 7.6), 0)
    top = cz > rx.hood_top(cx, cy) - 0.9
    hx = cx + 21.0
    put(top & (cx < 14.0) & (ay > 6.2 + 0.05 * hx) & (ay < 8.0 + 0.02 * hx), 0)
    put((ay < 2.3) & (((cz > 28.0) & (cx > 16) & (cx < 50)) | (top & (cx >= 50))), 0)
    # door emblem: teal disc with the white falcon, VEXAR / RACING behind it
    ud = -sgn * (cx - 23.5)
    disc = side & (np.hypot(cx - 23.5, cz - 15.2) < 3.3)
    put(disc, 0)
    put(disc & (rx.logo("eagle", ud, cz - 15.2, 4.8) < 0.0), 4)
    near = side & (cx > 27) & (cx < 44) & (cz > 13.6) & (cz < 19.0)
    put(near & (rx.logo("wordmark", -sgn * (cx - 35.2), cz - 16.6, 14.0) < 0.0), 0)
    rac = side & (cx > 28) & (cx < 43) & text_mask("RACING", -sgn * (cx - 35.2), cz - 13.9, 1.5)
    k[rac] = np.where(k[rac] == 0, 4, 0)                     # white where it lands on the teal sweep
    put((cz > 29.4) & (cx > 26.2) & (cx < 29.4) & (ay < 3.1) & (cz < 33.2), 2)     # roof scoop mouth (see below)
    put((cz > 22.6) & (cz < 30.8) & (cx > 15.5) & (cx < 47.5) & (ay > cab - 1.3) & (ay < cab + 0.25), 3)
    # v3.4b nose: black mouth and grille, bright lamp bezels, white lenses, bright bumper blade, black chin lip
    fz = cx - rx.nose_x(cy, cz)
    lyz = np.hypot(ay - rx.FRONT_LAMP[0], cz - rx.FRONT_LAMP[1])
    put((cx < -12) & (fz > 0.12) & (rx.mouth(cy, cz) < 0.06), 2)
    put((cx < -12) & (lyz < rx.FRONT_LAMP[2] + 0.05), 7)
    put((cx < -12) & (lyz < rx.FRONT_LAMP[3] + 0.05), 5)
    put((cx < -18.4) & (np.abs(cz - 8.0) < 0.6) & (ay < 16.8), 7)
    put((cx < -17.4) & (np.abs(cz - 6.65) < 0.6) & (ay < 15.8), 2)
    # v3.4e tail: smooth white body, a dark falcon-eye socket a side, red lenses, bright falcon, black diffuser
    tz = rx.tail_x(cy, cz) - cx
    ryz = np.minimum.reduce([np.hypot(ay - yl, cz - zl) for yl, zl in rx.REAR_LAMPS])
    put((cx > 74) & (tz > 0.12) & (rx.tail_panel(cy, cz) < 0.06), 2)
    put((cx > 74) & (ryz < 1.85), 6)
    near = (cx > 76) & (ay < 2.6) & (cz > 13.4) & (cz < 17.6)
    put(near & (rx.logo("eagle", cy, cz - 15.5, 3.8) < 0.05), 7)
    put((cx > 72.6) & (cx < 77.6) & (cz > 7.7) & (cz < 13.8) & (ay > rx.W_CORE(cx) - 1.2), 2)   # outlet vents
    put((cx > 73.8) & (cz < 8.3) & (ay < 15.2), 2)                                             # diffuser recess + fins
    # v3.4 scoops: black mouths (roof, hood, rear flares)
    ht = rx.hood_top(cx, cy)
    put((cx > 26.2) & (cx < 29.4) & (ay < 3.1) & (cz > 31.6) & (cz < 33.2), 2)
    put((cx > 0.2) & (cx < 3.6) & (ay < 3.4) & (cz > ht + 0.1) & (cz < ht + 1.0), 2)
    xs0, xs1 = rx.WB - rx.FLARES[1][1] - 5.5, rx.WB - rx.FLARES[1][1] + 0.2
    put((cx > xs0 - 0.2) & (cx < xs1 + 0.3) & (cz > 11.4) & (cz < 15.4) & (ay > rx.W_CORE(cx) - 0.75), 2)
    # brand marks: chrome where the debossed / proud marks are
    near = (cx > -18) & (cx < -3.5) & (ay < 5.5) & (cz > 14)
    put(near & (rx.logo("eagle", -(cx + 10.8), -cy, 11.6) < 0.05), 0)
    near = (cx > 72) & (cx < 79) & (ay < 12.5) & (cz > 22)
    put(near & (rx.logo("wordmark", cy, -(cx - 75.4), 22.0) < 0.05), 0)
    return k


# refine only the faces that straddle a colour edge (4 halvings), so the livery edges are crisp
for _ in range(int(os.environ.get("VEXAR_PAINT_REFINE", 4))):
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
