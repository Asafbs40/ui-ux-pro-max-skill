"""VEXAR virtual ads: put sponsor logos into the video, not on the track.

Inventory: ads.json (track: VEXAR Summit). Kinds of slot:
- board   : a plain matt grey panel that stands on the set. boards() puts the logo on it, lit by
            the panel's own light, and keeps everything in front of it (cars, rails, posts) in front.
- ground  : (earlier tracks only, retired) a logo "painted" flat on the infield mat (mm on the track plan). Placed per pixel by
            intersecting each camera ray with the floor, so it works for fixed broadcast cameras
            and for a moving onboard camera alike, even when part of the slot is behind the lens.
            Lit like the floor (shading ratio from the mat around it) and hidden wherever something
            stands on it (anything that is not mat colour: a car, a hand, a shadowed object).
- hood    : the car-fixed panel on the onboard view. Same geometry as the live overlay in
            firmware/vexar_car/web.h, so the driver and the viewers see the same panel.
- graphic : screen-space cards (timing strip, lower third, bug).

Every ground slot is checked against the track: it must stay on the mat, clear of the racing
surface and the kerbs (validate()). The driver's live view only ever gets the hood panel.

numpy + scipy + Pillow only.
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates, binary_dilation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "track"))
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
KERB, MARGIN = 22.0, 40.0          # kerb width outside the edge line, and the clear gap beyond it (mm)
PAINT_OPACITY = 0.92


def load(path=os.environ.get("ADS_JSON", os.path.join(HERE, "ads.json"))):      # ADS_JSON=ads_summit1.json: the previous track
    return json.load(open(path))


# ------------------------------------------------------------------ artwork (our own type only)
def font(size, mono=False):
    return ImageFont.truetype(FM if mono else FB, size)


def italic(img, shear=0.18):
    w, h = img.size; extra = int(h * shear)
    return img.transform((w + extra, h), Image.AFFINE, (1, shear, -extra, 0, 1, 0), Image.BICUBIC)


def wordmark(sp, w_px, h_px, tag=True):
    """RGBA logo: the name in the sponsor's ink over a thin accent bar; transparent around it."""
    im = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    name = sp["name"]; sub = sp.get("tag") if tag else None
    hn = int(h_px * (0.62 if sub else 0.8))
    f = font(hn)
    while f.getlength(name) > w_px * 0.86 and hn > 8:
        hn -= 2; f = font(hn)
    txt = Image.new("RGBA", (int(f.getlength(name)) + 4, int(hn * 1.25)), (0, 0, 0, 0))
    ImageDraw.Draw(txt).text((2, 0), name, font=f, fill=tuple(sp["ink"]) + (255,))
    txt = italic(txt)
    y0 = int(h_px * (0.06 if sub else 0.1))
    im.alpha_composite(txt, ((w_px - txt.width) // 2, y0))
    d = ImageDraw.Draw(im)
    by = y0 + int(hn * 1.12)
    bw = int(min(w_px * 0.8, txt.width * 0.9))
    d.rectangle([(w_px - bw) // 2, by, (w_px + bw) // 2, by + max(2, h_px // 28)], fill=tuple(sp["accent"]) + (255,))
    if sub:
        fs = font(max(8, int(h_px * 0.13)), mono=True)
        d.text((w_px / 2, by + h_px * 0.06), sub, font=fs, fill=tuple(sp["accent"]) + (255,), anchor="mt")
    return im


PANEL = (20, 23, 28)               # the dark panel a sponsor's logo sits on


def panel(sp, w, h, px=1200, solid=True):
    """The picture that goes on a standing board of w x h mm: logo centred on a dark panel with a thin frame (uint8 RGB)."""
    W, H = (px, max(64, int(px * h / w))) if w >= h else (max(64, int(px * w / h)), px)
    im = Image.new("RGBA", (W, H), PANEL + (255,)); ch = min(H, int(W * .42)); cw = W
    lo = wordmark(sp, cw, ch, tag=ch > 180); im.alpha_composite(lo, (0, (H - ch) // 2))
    b = max(3, int(min(W, H) * .02)); ImageDraw.Draw(im).rectangle((b, b, W - b - 1, H - b - 1), outline=tuple(sp["accent"]) + (255,), width=max(2, b // 2))
    return np.asarray(im.convert("RGB"))


# ------------------------------------------------------------------ geometry
def track_distance(X, Y):
    """Distance (mm) from points to the nearest track centreline (any part of the lap)."""
    import track_plan as T
    from scipy.spatial import cKDTree
    C = T.C
    seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1)
    s = np.concatenate([[0], np.cumsum(seg)]); Cc = np.vstack([C, C[:1]])
    sd = np.arange(0, s[-1], 2.0)
    D = np.stack([np.interp(sd, s, Cc[:, 0]), np.interp(sd, s, Cc[:, 1])], 1)
    return cKDTree(D).query(np.stack([np.ravel(X), np.ravel(Y)], 1))[0].reshape(np.shape(X)), T


def slot_outline(sl, n=24):
    w, h = sl["size"]; th = math.radians(sl["rot"])
    u = np.linspace(-w / 2, w / 2, n); v = np.linspace(-h / 2, h / 2, n)
    U, V = np.meshgrid(u, v)
    return sl["c"][0] + U * math.cos(th) - V * math.sin(th), sl["c"][1] + U * math.sin(th) + V * math.cos(th)


def validate(cfg):
    """Every ground slot on the mat: >= TW/2 + kerb + margin from any centreline, on the table, off the pit lane."""
    rep = []
    for sl in cfg["slots"]:
        if sl["kind"] == "board" and cfg.get("track") == "VEXAR Summit":
            rep.append(check_board(sl))
        if sl["kind"] != "ground":
            continue
        X, Y = slot_outline(sl)
        d, T = track_distance(X, Y)
        need = T.TW / 2 + KERB + MARGIN
        P = T.PIT
        from scipy.spatial import cKDTree
        in_pit = bool((cKDTree(P["path"]).query(np.stack([np.ravel(X), np.ravel(Y)], 1))[0] <= P["w"] / 2 + KERB + MARGIN).any())
        on_table = (X.min() >= 0) and (X.max() <= 6000) and (Y.min() >= 0) and (Y.max() <= 2500)
        ok = bool(d.min() >= need and on_table and not in_pit)
        rep.append(dict(id=sl["id"], clearance_mm=round(float(d.min() - T.TW / 2 - KERB), 1), ok=ok))
    return rep


def summit():
    """track/summit2/track_plan.py by path: it shares its name with ../track/track_plan.py."""
    import importlib.util
    if "_summit_plan" not in sys.modules:
        q = importlib.util.spec_from_file_location("_summit_plan", os.path.join(HERE, "..", "track", "summit2", "track_plan.py")); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); sys.modules["_summit_plan"] = m
    return sys.modules["_summit_plan"]


def check_board(sl):
    """A board slot repeats the locked plan: same panel, same place, same faces."""
    T = summit(); a = next((q for q in T.ADS if q["id"] == sl["id"]), None)
    if a is None:
        return dict(id=sl["id"], ok=False, why="not on the plan")
    if "c" in a:
        ok = np.allclose(a["c"], sl["c"], atol=.2) and np.allclose(sorted(q % 360 for q in a["yaw"]), sorted(q % 360 for q in sl["yaw"]), atol=.02)
    else:
        at = T.TUNNELS[a["tunnel"]]["s1"] if "tunnel" in a else a["gate"]; i = int(np.argmin(np.abs(T.s - at)))
        ok = math.hypot(T.C[i][0] - sl["c"][0], T.C[i][1] - sl["c"][1]) < 15 and sl["c"][2] > T.Z[i] + T.CAR_H
    return dict(id=sl["id"], ok=bool(ok and list(a["size"]) == list(sl["size"])))


class Cam:
    """Pinhole camera in track mm (X, Y on the plan, Z up), aimed like three.js lookAt; vfov in degrees."""

    def __init__(self, pos, target, vfov, W, H):
        self.p = np.asarray(pos, float); f = np.asarray(target, float) - self.p; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 0, 1.0]); self.r = r / np.linalg.norm(r); self.u = np.cross(self.r, self.f)
        self.ty = math.tan(math.radians(vfov) / 2); self.tx = self.ty * W / H; self.W, self.H = W, H

    def floor(self, ss=2):
        """World X, Y where each (supersampled) pixel's ray meets the floor; NaN above the horizon."""
        xs = (np.arange(self.W * ss) + .5) / (self.W * ss) * 2 - 1
        ys = 1 - (np.arange(self.H * ss) + .5) / (self.H * ss) * 2
        d = (self.f[None, None] + xs[None, :, None] * self.tx * self.r[None, None]
             + ys[:, None, None] * self.ty * self.u[None, None])
        dz = d[..., 2]
        t = np.where(dz < -1e-6, -self.p[2] / np.where(dz < -1e-6, dz, -1), np.nan)
        return self.p[0] + t * d[..., 0], self.p[1] + t * d[..., 1]


    @classmethod
    def fixed(cls, cid, W=1920, H=1080):
        """Broadcast camera C1-C10 of VEXAR Summit. The plan gives horizontal fields of view."""
        c = next(q for q in summit().CAMS if q[0] == cid); v = math.degrees(2 * math.atan(math.tan(math.radians(c[5] / 2)) * H / W))
        t = (c[4][0], c[4][1] + .01, c[4][2]) if cid == "C1" else c[4]
        q = cls(c[1:4], t, v, W, H); q.cid = cid; return q

    def px(self, P):
        """World points (mm) -> pixel x, y and depth."""
        d = np.atleast_2d(P) - self.p; z = d @ self.f; q = np.where(z > 1, z, np.nan)
        return np.c_[(d @ self.r / q / self.tx + 1) / 2 * self.W, (1 - d @ self.u / q / self.ty) / 2 * self.H, z]


def onboard_cam(x, y, psi, W=640, H=480, lens_back=26.0, lens_z=24.8, tilt=6.0, hfov=55.0, wb=61.5):
    """The car's own camera from the drive-sim pose (rear-axle reference): lens CAD x 26.0, z 24.8, 6 deg down."""
    fw = np.array([math.cos(psi), math.sin(psi), 0.0])
    p = np.array([x, y, 0.0]) + (wb - lens_back) * fw + [0, 0, lens_z]
    t = p + 1000 * fw - [0, 0, 1000 * math.tan(math.radians(tilt))]
    vfov = math.degrees(2 * math.atan(math.tan(math.radians(hfov / 2)) * H / W))
    return Cam(p, t, vfov, W, H)


# ------------------------------------------------------------------ compositing
class Ground:
    """A ground slot with its artwork, ready to composite."""

    def __init__(self, sl, sp, px_per_mm=4):
        self.sl = sl; w, h = sl["size"]
        self.art = np.asarray(wordmark(sp, int(w * px_per_mm), int(h * px_per_mm), tag=sl["sponsor"] == "TITLE"), float) / 255
        self.th = math.radians(sl["rot"])

    def sample(self, X, Y):
        """Premultiplied RGB and alpha of the artwork at floor points (NaN-safe), plus the slot-rectangle mask."""
        w, h = self.sl["size"]; cx, cy = self.sl["c"]
        dx, dy = np.nan_to_num(X - cx, nan=1e9), np.nan_to_num(Y - cy, nan=1e9)
        du = dx * math.cos(self.th) + dy * math.sin(self.th); dv = -dx * math.sin(self.th) + dy * math.cos(self.th)
        inside = (np.abs(du) <= w / 2) & (np.abs(dv) <= h / 2)
        th_, tw_ = self.art.shape[:2]
        s = (du / w + .5) * tw_ - .5; t = (.5 - dv / h) * th_ - .5
        a = map_coordinates(self.art[..., 3], [t, s], order=1, mode="constant", cval=0) * inside
        rgb = np.stack([map_coordinates(self.art[..., k] * self.art[..., 3], [t, s], order=1, mode="constant") for k in range(3)], -1)
        return rgb * inside[..., None], a, inside


def down(a, ss):
    H, W = a.shape[0] // ss, a.shape[1] // ss
    return a.reshape(H, ss, W, ss, *a.shape[2:]).mean((1, 3))


def composite(frame, cam, grounds, keep=None, ss=2, key=38.0):
    """Paint the ground slots into one frame (uint8 HxWx3). keep: bool mask never painted (e.g. the car's own body)."""
    X, Y = cam.floor(ss)
    out = frame.astype(float)
    lum = out.mean(-1)
    for g in grounds:
        rgb, a, inside = g.sample(X, Y)
        a, inside = down(a, ss), down(inside.astype(float), ss) > 0.5
        if a.max() <= 0:
            continue
        rgb = down(rgb, ss)
        mat = np.median(out[inside], 0) if inside.sum() > 50 else out.reshape(-1, 3).mean(0)
        occ = np.linalg.norm(out - mat, axis=-1) > key                       # anything that is not mat sits on top
        occ = binary_dilation(occ & (a > 0) | occ & inside, iterations=2)
        if keep is not None:
            occ |= keep
        shade = np.clip(lum / max(mat.mean(), 1.0), 0.35, 1.25)[..., None]   # the floor's light falls on the paint
        paint = np.where(a[..., None] > 0, rgb / np.maximum(a[..., None], 1e-6), 0) * 255 * shade
        aa = (a * PAINT_OPACITY * ~occ)[..., None]
        out = out * (1 - aa) + paint * aa
    return np.clip(out, 0, 255).astype(np.uint8)


FACE_OFF = 3.0                     # a gate or wall panel is 6 mm thick: its face stands 3 mm in front of c


def faces(sl):
    """The corners of every face of a board slot, seen from its front: top left, top right, bottom right, bottom left."""
    w, h = sl["size"]; out = []
    for y in sl["yaw"]:
        a = math.radians(y); n = np.array([math.cos(a), math.sin(a), 0]); u = np.array([-n[1], n[0], 0]); c = np.asarray(sl["c"], float) + n * (w / 2 + FACE_OFF if sl.get("box") else FACE_OFF)
        out.append((n, np.array([c + u * i * w / 2 + np.array([0, 0, j * h / 2]) for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))])))
    return out


def _homography(P, Q):
    A = []
    for (x, y), (u, v) in zip(P, Q): A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    return np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)


MIN_READ = 30                      # visible height in lines of a 1080 picture; under that a logo cannot be read
_VIS = {}


def readable(cam, sid):
    """False when the set hides so much of a board from this fixed camera that no logo can be read on it (visibility.json, from the model):
    then nothing is painted there. A beam or post of the same grey as the board could otherwise be painted over."""
    cid = getattr(cam, "cid", None)
    if cid is None: return True
    if not _VIS: _VIS.update(json.load(open(os.path.join(HERE, "visibility.json"))))
    return _VIS.get(cid, {}).get(sid, {"px_high_1080": 0})["px_high_1080"] >= MIN_READ


def boards(frame, cam, cfg, clean=None, key=20.0, ss=3, min_px=6):
    """Logos on the standing boards of one frame (uint8 HxWx3). clean: the same fixed camera with an empty track, taken before the
    race. With it, whatever differs from it by more than `key` stands in front of the board and stays; without it the test is against
    the panel's own grey, which also works but is less sure under coloured light. Returns the frame and the slots that were drawn."""
    out = frame.astype(float); ref = out if clean is None else clean.astype(float); done = {}
    for sl in cfg["slots"]:
        if sl["kind"] != "board" or not readable(cam, sl["id"]): continue
        w, h = sl["size"]; art = panel(cfg["sponsors"][sl["sponsor"]], w, h).astype(float)
        for n, K in faces(sl):
            if (cam.p - K.mean(0)) @ n <= 0: continue
            q = cam.px(K)
            if np.isnan(q).any(): continue                          # partly behind the lens: only for a moving camera
            x0, y0 = np.floor(q[:, :2].min(0)).astype(int) - 1; x1, y1 = np.ceil(q[:, :2].max(0)).astype(int) + 2; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, cam.W), min(y1, cam.H)
            if x1 - x0 < min_px or y1 - y0 < min_px // 2: continue
            U, V_ = np.meshgrid(x0 + (np.arange((x1 - x0) * ss) + .5) / ss, y0 + (np.arange((y1 - y0) * ss) + .5) / ss); M = _homography(q[:, :2], [(0, 0), (1, 0), (1, 1), (0, 1)])
            d = M[2, 0] * U + M[2, 1] * V_ + M[2, 2]; u, v = (M[0, 0] * U + M[0, 1] * V_ + M[0, 2]) / d, (M[1, 0] * U + M[1, 1] * V_ + M[1, 2]) / d; ins = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1); a = down(ins.astype(float), ss)
            if a.sum() < 20: continue
            lod = max(1.0, art.shape[1] / max(1.0, np.linalg.norm(q[1, :2] - q[0, :2])) / 1.5); A = np.asarray(Image.fromarray(art.astype(np.uint8)).resize((max(8, int(art.shape[1] / lod)), max(4, int(art.shape[0] / lod))), Image.BOX), float)
            pic = np.stack([down(map_coordinates(A[..., k], [np.clip(v, 0, 1) * A.shape[0] - .5, np.clip(u, 0, 1) * A.shape[1] - .5], order=1, mode="nearest") * ins, ss) for k in range(3)], -1) / np.maximum(a, 1e-6)[..., None]
            box = (slice(y0, y1), slice(x0, x1)); full = a > .98; now, base = out[box], ref[box]; mat = np.median(base[full], 0) if full.sum() > 12 else np.median(base[a > .5], 0)
            stands = np.linalg.norm(base - mat, axis=-1) > key * 1.4                                                                              # rails, posts and lamps that are always there
            if clean is not None: stands |= np.linalg.norm(now - base, axis=-1) > key                                                              # and what came by
            stands = down(np.repeat(np.repeat(binary_dilation(stands & (a > .5)), 2, 0), 2, 1).astype(float), 2) > .4
            lum = np.clip(base.mean(-1) / max(mat.mean(), 1), .5, 1.5); glow = np.clip(.62 + .38 * mat.mean() / 58, .5, 1.25)                      # the hall's light on the panel, plus the screen look of the broadcast
            al = (a * ~stands)[..., None]; out[box] = now * (1 - al) + np.clip(pic * (lum * glow)[..., None], 0, 255) * al; done[sl["id"]] = done.get(sl["id"], 0) + round(float(al.sum() / (cam.W * cam.H) * 100), 3)
    return np.clip(out, 0, 255).astype(np.uint8), done


# hood panel: same geometry and text as the live overlay in web.h (4:3 frame fractions)
EDGE = [.538, .536, .534, .532, .53, .527, .525, .522, .52, .518, .518, .517, .516, .515, .514, .514, .513, .514, .514,
        .515, .516, .517, .518, .518, .52, .522, .525, .527, .53, .532, .534, .536, .538]


def hood(frame, sp, o=0.02):
    im = Image.fromarray(frame).convert("RGBA"); W, H = im.size; n = len(EDGE) - 1
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    pts = [(i / n * W, (EDGE[i] + o) * H) for i in range(n + 1)]
    d.polygon([(0, H)] + pts + [(W, H)], fill=(13, 14, 16, 255))
    d.line([(x, y + .004 * H) for x, y in pts], fill=tuple(sp["accent"]) + (255,), width=max(2, int(H * .006)))
    ce = EDGE[n // 2] + o
    f = font(int(H * .05)); name = Image.new("RGBA", (int(f.getlength(sp["name"])) + 4, int(H * .065)), (0, 0, 0, 0))
    ImageDraw.Draw(name).text((2, 0), sp["name"], font=f, fill=(255, 255, 255, 255)); name = italic(name)
    ov.alpha_composite(name, (int(W / 2 - name.width / 2), int(H * (ce + .074) - H * .05)))
    if sp.get("tag"):
        d.text((W / 2, H * (ce + .025)), sp["tag"], font=font(max(8, int(H * .016)), mono=True), fill=(145, 140, 142, 255), anchor="ms")
    im.alpha_composite(ov)
    return np.asarray(im.convert("RGB"))
