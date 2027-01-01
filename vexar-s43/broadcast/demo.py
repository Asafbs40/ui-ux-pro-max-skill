"""Demo of the virtual ads: one car (drive sim, PRO class) through the hairpin.

1. Pose from firmware/tools/drive_sim.py at 24 fps.
2. A clean track texture for the right half of the table (no ads exist on the real track).
3. Frames rendered from the CAD model (cad/render/frames.js):
   - broadcast camera C2 (cable cam parked over the right lobe, 1.15 m up), 1280x720
   - the car's own camera (lens x 26.0 / z 24.8, 6 deg down, hfov 55), 640x480
4. vads.composite paints the ground slots, vads.hood the onboard panel, then a 9:16 social cut.
Out: broadcast/out/*.mp4 and before/after stills.
Run (CAD venv): <venv>/python demo.py
"""
import json, math, os, shutil, subprocess, sys, base64
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "firmware", "tools"))
import drive_sim as S  # noqa: E402
import vads as V        # noqa: E402

RENDER = os.path.join(ROOT, "cad", "render")
OUT = os.path.join(HERE, "out")
TMP = os.environ.get("VADS_TMP", "/tmp/claude-0/s/344267892890/scratchpad/vads")
FPS = 24
WX0, WY0 = 4650.0, 1250.0                    # world origin of the render scene (track mm)
REG = (3300.0, 6000.0, 0.0, 2500.0)          # textured part of the table
C2 = dict(pos=(4650, 1250, 1150), tgt=(5450, 1150, 0), vfov=36.0, W=1280, H=720)   # hfov 60
OB = dict(W=640, H=480)


def three(X, Y, Z=0.0):
    return [X - WX0, Z, -(Y - WY0)]


def world_texture(path, mm=1.0):
    import track_plan as TP
    C = TP.C; seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1)
    s = np.concatenate([[0], np.cumsum(seg)]); Cc = np.vstack([C, C[:1]])
    sd = np.arange(0, s[-1], 2.0)
    D = np.stack([np.interp(sd, s, Cc[:, 0]), np.interp(sd, s, Cc[:, 1])], 1)
    TN = np.roll(D, -1, 0) - np.roll(D, 1, 0); TN /= np.linalg.norm(TN, axis=1, keepdims=True)
    NR = np.stack([-TN[:, 1], TN[:, 0]], 1); kd = cKDTree(D); HW = TP.TW / 2
    x0, x1, y0, y1 = REG; nx, ny = int((x1 - x0) / mm), int((y1 - y0) / mm)
    img = np.empty((ny, nx, 3), np.uint8); rng = np.random.default_rng(3)
    cx = x0 + (np.arange(nx) + .5) * mm
    for r0 in range(0, ny, 250):
        rows = np.arange(r0, min(ny, r0 + 250)); cy = y1 - (rows + .5) * mm
        X, Y = np.meshgrid(cx, cy)
        _, i = kd.query(np.stack([X.ravel(), Y.ravel()], 1), workers=-1); i = i.reshape(X.shape)
        d = (X - D[i, 0]) * NR[i, 0] + (Y - D[i, 1]) * NR[i, 1]; a = np.abs(d)
        t = np.empty(X.shape + (3,), np.float32); t[:] = (34, 58, 46)                 # infield mat
        t[a <= HW] = (62, 64, 68)
        t += rng.normal(0, 5, X.shape + (1,))
        t[(a > HW - 10) & (a < HW - 4)] = (245, 245, 245)
        kerb = (a > HW) & (a < HW + V.KERB); red = ((sd[i] // 40).astype(int) % 2) == 0
        t[kerb & red] = (200, 40, 40); t[kerb & ~red] = (240, 240, 240)
        t[(Y < 0) | (Y > 2500) | (X > 6000)] = (18, 18, 20)
        img[rows] = np.clip(t, 0, 255).astype(np.uint8)
    Image.fromarray(img).save(path)


def poses():
    S.use(S.FW_V05)
    res, log = S.simulate("PRO", "pro", laps=2, seed=0, log_every=1 / FPS)
    lap = res["lap_s"]
    L = [p for p in log if p["t"] > lap * 0.95]
    i0 = next(k for k, p in enumerate(L) if p["x"] > 4900 and p["y"] < 700)
    i1 = next(k for k, p in enumerate(L) if k > i0 and p["x"] < 4700 and p["y"] > 1700)
    return L[i0:i1 + 1]


def render(shots, W, H, name):
    sf = os.path.join(TMP, name + ".json"); json.dump(shots, open(sf, "w"))
    subprocess.run(["node", "frames.js", sf, os.path.join(TMP, name), str(W), str(H)], cwd=RENDER, check=True)


def body_keep(W, H):
    """The car's own body in the onboard frame (rows below the EDGE line): never painted by ground slots."""
    n = len(V.EDGE) - 1; cols = np.arange(W) / (W - 1) * n
    e = np.interp(cols, np.arange(n + 1), V.EDGE) * H
    return np.arange(H)[:, None] >= e[None, :]


def social(bc, ob, p, cfg, k, n):
    """1080x1920: title bar, broadcast 16:9, onboard 4:3, timing strip. Sponsor cards are vads 'graphic' slots."""
    sp = cfg["sponsors"]; W = 1080
    im = Image.new("RGB", (W, 1920), (11, 12, 14)); d = ImageDraw.Draw(im)
    d.text((40, 48), "VEXAR CIRCUIT", font=V.font(46), fill=(255, 255, 255))
    d.text((40, 108), "presented by " + sp["TITLE"]["name"], font=V.font(26, mono=True), fill=tuple(sp["TITLE"]["accent"]))
    im.paste(Image.fromarray(bc).resize((W, 608), Image.LANCZOS), (0, 170))
    d.rounded_rectangle([24, 190, 220, 238], 8, fill=(11, 12, 14)); d.text((40, 198), "LIVE · C2", font=V.font(24, mono=True), fill=(255, 255, 255))
    im.paste(Image.fromarray(ob).resize((W, 810), Image.LANCZOS), (0, 790))
    d.rounded_rectangle([24, 810, 300, 858], 8, fill=(11, 12, 14)); d.text((40, 818), "ONBOARD #001", font=V.font(24, mono=True), fill=(255, 255, 255))
    y = 1620; d.rectangle([0, y, W, y + 6], fill=tuple(sp["TITLE"]["accent"]))
    vs = p["v"] / 1000 * 154.8                    # VEXAR Speed: 1 m/s on the track = 154.8 (CLAUDE.md)
    d.text((40, y + 40), f"{vs:5.0f}", font=V.font(96), fill=(255, 255, 255))
    d.text((40, y + 160), "VEXAR SPEED", font=V.font(24, mono=True), fill=(145, 140, 142))
    d.text((W - 40, y + 50), "LAP 2/5", font=V.font(40), fill=(255, 255, 255), anchor="ra")
    d.text((W - 40, y + 110), "HAIRPIN · PRO", font=V.font(26, mono=True), fill=(145, 140, 142), anchor="ra")
    d.text((W - 40, y + 160), "TIMING BY " + sp["S6"]["name"], font=V.font(24, mono=True), fill=(145, 140, 142), anchor="ra")
    d.rectangle([0, 1914, int(W * (k + 1) / n), 1920], fill=tuple(sp["TITLE"]["accent"]))
    return np.asarray(im)


def encode(dirn, out, fps=FPS):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", os.path.join(dirn, "%04d.png"),
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)


def main():
    cfg = V.load(); cfg["slots"] += cfg["retired_slots"]; assert all(r["ok"] for r in V.validate(cfg)), V.validate(cfg)
    os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    P = poses()
    if os.environ.get("VADS_N"): P = P[::max(1, len(P) // int(os.environ["VADS_N"]))]   # quick look
    print("frames", len(P), "t", P[0]["t"], "->", P[-1]["t"])
    tex = os.path.join(RENDER, "world_tex.png"); world_texture(tex)
    glb = os.path.join(ROOT, "out_v2", "VEXAR_S43_v2.glb")
    open(os.path.join(RENDER, "model.js"), "w").write('window.VEXAR_GLB="' + base64.b64encode(open(glb, "rb").read()).decode() + '";')
    gt = dict(url="http://local/world_tex.png", x0=REG[0] - WX0, x1=REG[1] - WX0, y0=REG[2] - WY0, y1=REG[3] - WY0, raw=True)
    bshots, oshots = {}, {}
    for k, p in enumerate(P):
        th = p["psi"] + math.pi; rx, _, rz = three(p["x"], p["y"])
        pose = [rx - 30.5 * math.cos(th), rz + 30.5 * math.sin(th), th]
        base = dict(body=1, livery=1, ground=1, noao=1, pose=pose, gt=gt)
        bshots[f"{k:04d}"] = dict(base, p=three(*C2["pos"][:2], C2["pos"][2]), t=three(*C2["tgt"][:2], C2["tgt"][2]), fov=C2["vfov"], near=5)
        oshots[f"{k:04d}"] = dict(base, carcam=1, p=[-5, 24.8, 0], t=[-1005, 24.8 - 1000 * math.tan(math.radians(6)), 0],
                                  fov=math.degrees(2 * math.atan(math.tan(math.radians(27.5)) * 3 / 4)), near=0.3)
    try:
        render(bshots, C2["W"], C2["H"], "bc"); render(oshots, OB["W"], OB["H"], "ob")
    finally:
        for f in ("model.js", "world_tex.png"):
            if os.path.exists(os.path.join(RENDER, f)): os.remove(os.path.join(RENDER, f))
    sp = cfg["sponsors"]
    G = [V.Ground(sl, sp[sl["sponsor"]]) for sl in cfg["slots"] if sl["kind"] == "ground"]
    bcam = V.Cam(C2["pos"], C2["tgt"], C2["vfov"], C2["W"], C2["H"]); keep = body_keep(OB["W"], OB["H"])
    hood_sp = dict(sp["TITLE"]); dirs = {n: os.path.join(TMP, n) for n in ("bc_v", "ob_v", "so")}
    for dn in dirs.values(): shutil.rmtree(dn, ignore_errors=True); os.makedirs(dn)
    for k, p in enumerate(P):
        f = f"{k:04d}.png"
        bc = np.asarray(Image.open(os.path.join(TMP, "bc", f)).convert("RGB"))
        ob = np.asarray(Image.open(os.path.join(TMP, "ob", f)).convert("RGB"))
        bcv = V.composite(bc, bcam, G)
        obv = V.hood(V.composite(ob, V.onboard_cam(p["x"], p["y"], p["psi"], OB["W"], OB["H"]), G, keep=keep), hood_sp)
        Image.fromarray(bcv).save(os.path.join(dirs["bc_v"], f)); Image.fromarray(obv).save(os.path.join(dirs["ob_v"], f))
        Image.fromarray(social(bcv, obv, p, cfg, k, len(P))).save(os.path.join(dirs["so"], f))
        if k == len(P) // 2:
            for nm, a, b in (("broadcast", bc, bcv), ("onboard", ob, obv)):
                w, h = a.shape[1], a.shape[0]; im = Image.new("RGB", (w * 2 + 12, h), (11, 12, 14))
                im.paste(Image.fromarray(a), (0, 0)); im.paste(Image.fromarray(b), (w + 12, 0)); im.save(os.path.join(OUT, f"{nm}_before_after.png"))
    encode(dirs["bc_v"], os.path.join(OUT, "broadcast_C2.mp4")); encode(dirs["ob_v"], os.path.join(OUT, "onboard.mp4"))
    encode(dirs["so"], os.path.join(OUT, "social_9x16.mp4"))
    json.dump(dict(frames=len(P), fps=FPS, t0=P[0]["t"], t1=P[-1]["t"], slots=V.validate(cfg), cam_C2=C2),
              open(os.path.join(OUT, "demo.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
