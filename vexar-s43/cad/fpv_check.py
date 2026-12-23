"""FPV camera check: render what the OV2640 really sees, from the lens, on the track, at poses from the drive sim.

- Poses: firmware/tools/drive_sim.py, class PRO, driver pro, seed 0, 2nd lap (straight at top speed, hardest braking,
  peak lateral g), plus a calibration frame on a flat grid (lines every 100 mm ahead of the lens).
- Ground: a texture of the real track (track/track_plan.py, width from TW, white edge lines, kerbs) laid under the car.
- Camera: lens CAD (26.3, 0, 24.8), tilt 6 deg nose down (NOT moved), OV2640 hfov 55 / vfov 42.65 (4:3).
- Output per pose: <name>_cam.png = full 4:3 sensor frame, <name>_phone.png = what a landscape phone shows
  (object-fit: cover at 19.5:9 keeps the middle 61.5% of rows).
Run (CAD venv, from vexar-s43/cad):  <venv>/python fpv_check.py
"""
import json, math, os, subprocess, sys, shutil, base64
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "firmware", "tools"))
import drive_sim as S  # noqa: E402
T = S.T

LENS = (26.0, 0.0, 24.8)       # 0.3 mm in front of the glass at x 26.3 so the near plane clears the lens barrel
TILT = 6.0
HFOV = 55.0
VFOV = math.degrees(2 * math.atan(math.tan(math.radians(HFOV / 2)) * 3 / 4))
PHONE = 19.5 / 9
WB = 61.5
X0, X1, Y0, Y1, MMPX = -1600.0, 120.0, -900.0, 900.0, 1.0
RENDER = os.path.join(HERE, "render")
OUT = os.path.join(ROOT, "out_v2", "renders")

# dense centreline (2 mm) for the ground texture
C = T.C
seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1)
s = np.concatenate([[0], np.cumsum(seg)])
Cc = np.vstack([C, C[:1]])
sd = np.arange(0, s[-1], 2.0)
D = np.stack([np.interp(sd, s, Cc[:, 0]), np.interp(sd, s, Cc[:, 1])], 1)
TN = np.roll(D, -1, 0) - np.roll(D, 1, 0); TN /= np.linalg.norm(TN, axis=1, keepdims=True)
NR = np.stack([-TN[:, 1], TN[:, 0]], 1)
KD = cKDTree(D)
HW = T.TW / 2


def texture(pose, path, grid=False):
    nx, ny = int((X1 - X0) / MMPX), int((Y1 - Y0) / MMPX)
    cx = X0 + (np.arange(nx) + 0.5) * MMPX                     # columns: CAD x (X0 -> X1)
    cy = Y1 - (np.arange(ny) + 0.5) * MMPX                     # rows: CAD y (Y1 at the top row)
    CX, CY = np.meshgrid(cx, cy)
    rng = np.random.default_rng(1)
    if grid:
        img = np.full((ny, nx, 3), 70, np.float32) + rng.normal(0, 4, (ny, nx, 1))
        ahead = LENS[0] - CX                                    # mm ahead of the lens
        for d in range(100, 1600, 100):
            w = 3 if d % 500 else 6
            img[np.abs(ahead - d) < w] = (240, 240, 240) if d % 500 else (0, 200, 210)
        img[np.abs(CY) < 2] = (230, 60, 50)
        for side in (-HW, HW):                                  # track edges of a straight, car on the centreline
            img[np.abs(np.abs(CY) - (HW - 7)) < 3] = (250, 250, 250)
        img[np.abs(CY) > HW] = (34, 58, 46)
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path)
        return
    c, sn = math.cos(pose["psi"]), math.sin(pose["psi"])
    WX = pose["x"] + (WB - CX) * c - CY * sn
    WY = pose["y"] + (WB - CX) * sn + CY * c
    _, i = KD.query(np.stack([WX.ravel(), WY.ravel()], 1), workers=-1)
    i = i.reshape(WX.shape)
    d = (WX - D[i, 0]) * NR[i, 0] + (WY - D[i, 1]) * NR[i, 1]
    a = np.abs(d)
    img = np.empty((ny, nx, 3), np.float32)
    img[:] = (34, 58, 46)                                       # infield mat
    img[a <= HW] = (62, 64, 68)                                 # asphalt
    img += rng.normal(0, 5, (ny, nx, 1))
    img[(a > HW - 10) & (a < HW - 4)] = (245, 245, 245)         # edge lines
    kerb = (a > HW) & (a < HW + 22)
    red = ((sd[i] // 40).astype(int) % 2) == 0
    img[kerb & red] = (200, 40, 40); img[kerb & ~red] = (240, 240, 240)
    img[(np.abs(d) < 1.5) & ((sd[i] // 60).astype(int) % 2 == 0)] = (150, 150, 150)  # faint dashed centre for reference
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path)


def aim_numbers():
    """Where things land in the frame (fractions from the top), flat ground, no pitch."""
    tv = math.tan(math.radians(VFOV / 2))
    row = lambda ang_down: 0.5 + 0.5 * math.tan(math.radians(ang_down - TILT)) / tv  # ang below horizontal
    keep = (4 / 3) / PHONE
    top, bot = 0.5 - keep / 2, 0.5 + keep / 2
    out = dict(hfov=HFOV, vfov=round(VFOV, 2), tilt=TILT, lens_z=LENS[2],
               axis_hits_ground_mm_ahead=round(LENS[2] / math.tan(math.radians(TILT))),
               horizon_row_full=round(row(0.0), 3), phone_rows=[round(top, 3), round(bot, 3)],
               horizon_row_phone=round((row(0.0) - top) / keep, 3))
    for name, frac in (("full_bottom", 1.0), ("phone_bottom", bot)):
        ang = TILT + math.degrees(math.atan((frac - 0.5) * 2 * tv))
        out[name + "_ground_mm_ahead_of_lens"] = round(LENS[2] / math.tan(math.radians(ang)))
    out["nose_mm_ahead_of_lens"] = round(LENS[0] + 20.5, 1)
    for dist in (300, 1000):
        out[f"row_full_at_{dist}mm"] = round(row(math.degrees(math.atan(LENS[2] / dist))), 3)
    return out


def main():
    res, log = S.simulate("PRO", "pro", laps=2, seed=0, log_every=0.02)
    L = [p for p in log if p["t"] > res["lap_s"] * 0.9 if res["lap_s"]] or log
    v = np.array([p["v"] for p in L]); t = np.array([p["t"] for p in L])
    acc = np.gradient(v, t)
    poses = dict(straight=L[int(np.argmax(v))], braking=L[int(np.argmin(acc))],
                 apex=L[int(np.argmax([abs(p["alat_g"]) for p in L]))])
    lx, ly, lz = LENS
    p = [lx - 31, lz, 0]
    tgt = [lx - 31 - 1000, lz - 1000 * math.tan(math.radians(TILT)), 0]
    shots = {}
    for n, pose in list(poses.items()) + [("calib", None)]:
        tex = f"tex_{n}.png"
        texture(pose, os.path.join(RENDER, tex), grid=pose is None)
        shots["fpv_" + n] = dict(body=1, livery=1, ground=1, noao=1, p=p, t=tgt, fov=VFOV, near=0.3,
                                 gt=dict(url="http://local/" + tex, x0=X0, x1=X1, y0=Y0, y1=Y1))
    glb = os.path.join(ROOT, "out_v2", "VEXAR_S43_v2.glb")
    open(os.path.join(RENDER, "model.js"), "w").write('window.VEXAR_GLB="' + base64.b64encode(open(glb, "rb").read()).decode() + '";')
    try:
        subprocess.run(["node", "shot.js", json.dumps(shots)], cwd=RENDER, check=True)
    finally:
        os.remove(os.path.join(RENDER, "model.js"))
    keep = (4 / 3) / PHONE
    for n in shots:
        im = Image.open(os.path.join(RENDER, n + ".png")); W, H = im.size
        w = round(H * 4 / 3); cam = im.crop(((W - w) // 2, 0, (W - w) // 2 + w, H))
        cam.save(os.path.join(OUT, n + "_cam.png"))
        h = round(H * keep); cam.crop((0, (H - h) // 2, w, (H - h) // 2 + h)).save(os.path.join(OUT, n + "_phone.png"))
        os.remove(os.path.join(RENDER, n + ".png")); os.remove(os.path.join(RENDER, "tex_" + n[4:] + ".png"))
    # measured: where the hood (teal livery) starts in the calibration frame, and horizon rows when the car pitches
    a = np.asarray(Image.open(os.path.join(OUT, "fpv_calib_cam.png")).convert("RGB")).astype(int); H, W, _ = a.shape
    rows = []
    for fx in (0.3, 0.5, 0.7):
        col = a[int(H * 0.4):, int(W * fx) + 40]
        rows.append((int(np.argmax((col[:, 2] > 150) & (col[:, 0] < 120))) + int(H * 0.4)) / H)
    tv = math.tan(math.radians(VFOV / 2)); top = 0.5 - keep / 2
    edge = min(rows); ang = TILT + math.degrees(math.atan((edge - 0.5) * 2 * tv))
    hood = dict(hood_row_full=round(edge, 3), hood_row_phone=round((edge - top) / keep, 3), hood_angle_down=round(ang, 2),
                nearest_visible_ground_mm_ahead_of_lens=round(LENS[2] / math.tan(math.radians(ang))),
                road_band_phone=[round((0.5 - 0.5 * math.tan(math.radians(TILT)) / tv - top) / keep, 3), round((edge - top) / keep, 3)])
    pitch = {f"{p:+.1f}deg": round((0.5 - 0.5 * math.tan(math.radians(TILT - p)) / tv - top) / keep, 3)
             for p in (-5.71, -1.5, 1.5, 5.71)}
    rep = dict(aim=aim_numbers(), hood=hood, horizon_row_phone_when_pitched_nose_up=pitch, sim=dict(cls="PRO", driver="pro", seed=0, lap_s=res["lap_s"]),
               poses={k: {kk: v for kk, v in pp.items() if kk in ("t", "v", "alat_g", "R_here", "delta", "e")}
                      for k, pp in poses.items()})
    json.dump(rep, open(os.path.join(ROOT, "out_v2", "fpv_check.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
