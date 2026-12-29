"""VEXAR livery for the RX-1 "Negev" shell, as vertex colours (no UV map needed).

    python render/paint_rx1.py            # writes render/paint.js (window.VEXAR_PAINT), a temporary file
Then node render/shot.js '<views>' draws the car with this livery (the page swaps it in for body_ref).
Delete render/paint.js and render/model.js afterwards (large, not committed).

Livery v4 = brand v2 (owner, 2026-12-22: VEXAR Micro Motorsport logo system). Obsidian Carbon body, a volt-yellow
lower sweep rising to the rear with a signal-blue swoosh riding above it (the two swooshes of the logo), volt arch
outlines, twin hood stripes (volt inboard, blue outboard), a volt roof-to-tail stripe, race number 43 and the VEXAR
wordmark + MICRO MOTORSPORT on the doors, the Apex V emblem in full colour on the hood, silver V on the tail,
silver VEXAR on the ducktail. Colourways from the brand sheet: VEXAR_LIVERY=team (default) | blue | mono.
Earlier (v3.4b): white body, teal sweep, falcon. Unchanged details:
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
# brand v2 palette (../../brand/BRAND.md): obsidian #0C0E11, volt #E4FF00, signal blue #0088FF, silver #D1D5DB
C = dict(VOLT=(228, 255, 0), BLUE=(0, 136, 255), BLACK=(5, 6, 7), GLASS=(14, 18, 24), BASE=(12, 14, 17),
         LAMP=(250, 248, 235), RED=(205, 18, 32), SILVER=(209, 213, 219))
LIVERY = os.environ.get("VEXAR_LIVERY", "team")
if LIVERY == "blue":                       # sheet "Signal Blue mono": the volt parts go blue, the blue parts go silver
    C["VOLT"], C["BLUE"] = C["BLUE"], C["SILVER"]
elif LIVERY == "mono":                     # sheet "Solid monochrome": silver on obsidian
    C["VOLT"] = C["BLUE"] = C["SILVER"]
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
    k = np.full(len(P), 4)                          # brand v2 livery: obsidian base
    def put(mask, i):
        k[mask] = i
    cab = 17.6 - 0.31 * (cz - 23.0)
    sgn = np.where(cy >= 0, 1.0, -1.0)
    side = (ay > rx.W_CORE(cx) - 1.6) & (cz > 5.0) & (cz < 22.0)
    # lower-body sweep: low at the nose, rising to the rear haunch
    t = np.clip((cx + 5.0) / 70.0, 0, 1)
    put(side & (cz < 8.6 + 9.4 * t * t * (3 - 2 * t)), 0)
    # the signal-blue swoosh riding above the volt sweep, tapering in at the nose (the logo's second swoosh)
    zs = 8.6 + 9.4 * t * t * (3 - 2 * t)
    hb = 0.55 * np.clip((cx + 12.0) / 22.0, 0, 1)
    put(side & (cx > -12) & (cx < 72) & (np.abs(cz - (zs + 1.25)) < hb), 1)
    # arch outlines (talons round the wheels)
    for xa in (0.0, rx.WB):
        rr = np.hypot(cx - xa, cz - rx.AXLE_Z - 0.3)
        hw = rx.FLARES[0 if xa == 0.0 else 1][2]
        put((ay > hw - 1.3) & (rr > 10.3) & (rr < 11.9) & (cz > rx.AXLE_Z), 0)
    # volt chin under the bumper blade, twin hood stripes (volt inboard, blue outboard), volt roof-to-tail stripe
    put((cx < -14.5) & (cz < 7.6), 0)
    top = cz > rx.hood_top(cx, cy) - 0.9
    hx = cx + 21.0
    put(top & (cx < 14.0) & (ay > 6.2 + 0.05 * hx) & (ay < 7.3 + 0.03 * hx), 0)
    put(top & (cx < 14.0) & (ay > 7.7 + 0.03 * hx) & (ay < 8.5 + 0.02 * hx), 1)
    put((ay < 2.3) & (((cz > 28.0) & (cx > 16) & (cx < 50)) | (top & (cx >= 50))), 0)
    # doors: race number 43 in volt with a blue drop shadow, silver VEXAR wordmark, MICRO MOTORSPORT under it
    ud = -sgn * (cx - 23.0)
    put(side & (cx > 19) & (cx < 28) & text_mask("43", ud + 0.3, cz - 15.0 + 0.3, 4.6), 1)
    put(side & (cx > 19) & (cx < 28) & text_mask("43", ud, cz - 15.0, 4.6), 0)
    near = side & (cx > 27) & (cx < 44) & (cz > 14.6) & (cz < 19.0)
    put(near & (rx.logo("wordmark", -sgn * (cx - 35.6), cz - 16.9, 14.0) < 0.0), 7)
    near = side & (cx > 27) & (cx < 44) & (cz > 14.2) & (cz < 15.6)
    put(near & (rx.logo("tagline", -sgn * (cx - 35.6), cz - 14.9, 14.0) < 0.0), 7)
    put((cz > 29.4) & (cx > 26.2) & (cx < 29.4) & (ay < 3.1) & (cz < 33.2), 2)     # roof scoop mouth (see below)
    put((cz > 22.6) & (cz < 30.8) & (cx > 15.5) & (cx < 47.5) & (ay > cab - 1.3) & (ay < cab + 0.25), 3)
    # v3.4b nose: black mouth and grille, bright lamp bezels, white lenses, bright bumper blade, black chin lip
    fz = cx - rx.nose_x(cy, cz)
    lyz = np.hypot(ay - rx.FRONT_LAMP[0], cz - rx.FRONT_LAMP[1])
    fr = (cx < -12) & (fz > 0.12)                            # v3.6 front: grilles and intakes black, lamp slots white
    put(fr & ((rx.upper_grille(cy, cz) < 0.06) | (rx.lower_grille(cy, cz) < 0.06) | (rx.corner_intake(cy, cz) < 0.06)), 2)
    put((cx < -12) & (rx.head_slot(cy, cz) < 0.05), 5)
    put((cx < -17.4) & (np.abs(cz - 6.65) < 0.6) & (ay < 15.8), 2)
    fe_z, fe_w = rx.FRONT_EMBLEM
    near = (cx < -12) & (ay < 2.6) & (np.abs(cz - fe_z) < 1.8)
    for key_, ci in (("emblem_v", 7), ("emblem_volt", 0), ("emblem_blue", 1)):
        put(near & (rx.logo(key_, -cy, cz - fe_z, fe_w) < 0.05), ci)
    # v3.4e tail: smooth white body, a dark falcon-eye socket a side, red lenses, bright falcon, black diffuser
    tz = rx.tail_x(cy, cz) - cx
    ryz = np.minimum.reduce([np.hypot(ay - yl, cz - zl) for yl, zl in rx.REAR_LAMPS])
    bz, bh = rx.REAR_BAND                                     # v3.6 rear: black band with silver VEXAR, round lamps in body colour
    band = (cx > 74) & (np.abs(cz - bz) < bh + 0.05) & (ay < rx.W_CORE(cx) - 0.95)
    put(band, 2)
    put(band & (rx.logo("wordmark", cy, cz - bz, 7.6) < 0.0), 7)
    put((cx > 74) & (ryz < 2.25) & (ryz > 1.85), 7)
    put((cx > 74) & (ryz < 1.85), 6)
    near = (cx > 76) & (ay < 2.6) & (cz > 13.4) & (cz < 17.6)
    put(near & (rx.logo("emblem", cy, cz - 15.5, 4.4) < 0.05), 7)
    put((cx > 72.6) & (cx < 77.6) & (cz > 7.7) & (cz < 13.8) & (ay > rx.W_CORE(cx) - 1.2), 2)   # outlet vents
    put((cx > 73.8) & (cz < 8.3) & (ay < 15.2), 2)                                             # diffuser recess + fins
    # v3.4 scoops: black mouths (roof, hood, rear flares)
    ht = rx.hood_top(cx, cy)
    put((cx > 26.2) & (cx < 29.4) & (ay < 3.1) & (cz > 31.6) & (cz < 33.2), 2)
    put((cx > 0.2) & (cx < 3.6) & (ay < 3.4) & (cz > ht + 0.1) & (cz < ht + 1.0), 2)
    xs0, xs1 = rx.WB - rx.FLARES[1][1] - 5.5, rx.WB - rx.FLARES[1][1] + 0.2
    put((cx > xs0 - 0.2) & (cx < xs1 + 0.3) & (cz > 11.4) & (cz < 15.4) & (ay > rx.W_CORE(cx) - 0.75), 2)
    # brand marks in the debossed hood emblem (full colour) and the ducktail wordmark (silver)
    near = (cx > -18) & (cx < -3.5) & (ay < 5.5) & (cz > 14)
    hx_, hw_ = rx.HOOD_EMBLEM
    for key_, ci in (("emblem_v", 7), ("emblem_volt", 0), ("emblem_blue", 1)):
        put(near & (rx.logo(key_, -cy, -(cx - hx_), hw_) < 0.05), ci)
    near = (cx > 72) & (cx < 79) & (ay < 12.5) & (cz > 22)
    put(near & (rx.logo("wordmark", cy, -(cx - 75.4), 22.0) < 0.05), 7)
    return k


# refine only the faces that straddle a colour edge (4 halvings), so the livery edges are crisp
for _ in range(int(os.environ.get("VEXAR_PAINT_REFINE", 4))):
    kv = classify(V)
    kf = kv[F]
    mixed = np.nonzero((kf[:, 0] != kf[:, 1]) | (kf[:, 1] != kf[:, 2]))[0]
    V, F = trimesh.remesh.subdivide(V, F, face_index=mixed)
tri = V[F]
kc = classify(tri.mean(1))
_key = np.round(V, 4)
_u, _inv = np.unique(_key, axis=0, return_inverse=True)
_sm = trimesh.Trimesh(_u, _inv.reshape(-1)[F], process=False)           # welded copy: smooth vertex normals
trimesh.smoothing.filter_taubin(_sm, iterations=12)                    # display normals only: the print mesh's fine marching-cubes ripple shows in dark gloss
NRM = _sm.vertex_normals[_inv.reshape(-1)][F].reshape(-1, 3)           # a dark gloss body shows every facet otherwise
cols = np.array([C[n] for n in ['VOLT', 'BLUE', 'BLACK', 'GLASS', 'BASE', 'LAMP', 'RED', 'SILVER']], float)
col = cols[kc]
m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange(len(F) * 3).reshape(-1, 3), process=False)
X, Y, Z = m.vertices.T
x, y, z = Y - rx.YF_STL, -X, Z + rx.BODY_DZ
vc = np.repeat(255.0 * (col / 255.0) ** 2.2, 3, axis=0)        # glTF vertex colours are linear
cm = trimesh.Trimesh(np.c_[x, y, z], m.faces, process=False)
cm.vertex_normals = np.c_[NRM[:, 1], -NRM[:, 0], NRM[:, 2]]
cm.visual = trimesh.visual.ColorVisuals(cm, vertex_colors=np.c_[vc, np.full(len(vc), 255)].astype(np.uint8))
glb = cm.export(file_type="glb", include_normals=True)
open(os.path.join(HERE, "paint.js"), "w").write('window.VEXAR_PAINT="%s";' % base64.b64encode(glb).decode())
print("paint.js", len(glb) // 1024, "kB,", len(cm.faces), "faces")
