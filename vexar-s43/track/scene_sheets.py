"""Turns the raw renders of scene.py into the three published pictures.   python scene_sheets.py <render dir> <out dir>"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
import track_plan as T
R, O = sys.argv[1:3]; im = lambda n: Image.open(os.path.join(R, n + ".png")).convert("RGB"); js = lambda n: json.load(open(os.path.join(R, n + ".json")))
F = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s)
BG, BL, SI, W = "#0C0E11", "#0088FF", "#D1D5DB", "#ffffff"
save = lambda a, n: a.save(os.path.join(O, n), quality=90)
a = im("overview"); w, h = a.size; save(a.crop((0, int(h * .13), w, int(h * .87))), "vexar_circuit_scene.jpg"); save(im("car"), "s43_on_track.jpg")

# 1:1 top view with dimensions; the lines come from projected 3D points, not from hand-placed pixels
a = im("cartop"); d = ImageDraw.Draw(a); w, h = a.size; q = js("cartop"); b = q["box"]; P = {k: (x * w, (1 - y) * h) for k, (x, y) in q["px"].items()}
def dim(p, r, txt, at, lead=()):
    for s, e in lead: d.line((s, e), fill=W, width=2)
    d.line((p, r), fill=BL, width=5); v = p[1] == r[1]
    for z in (p, r): d.line(((z[0], z[1] - 14), (z[0], z[1] + 14)) if v else ((z[0] - 14, z[1]), (z[0] + 14, z[1])), fill=BL, width=5)
    f = F(30); x0, y0, x1, y1 = d.textbbox(at, txt, font=f, anchor="mm"); d.rounded_rectangle((x0 - 12, y0 - 9, x1 + 12, y1 + 9), 8, fill=BG); d.text(at, txt, font=f, fill=W, anchor="mm")
L, Wd = b[1] - b[0], b[3] - b[2]; y = max(P["nose_r"][1], P["nose_l"][1]) + 120; xl, xr = P["tail_l"][0], P["nose_l"][0]; yt, yb = sorted((P["nose_l"][1], P["nose_r"][1]))
dim((xl, y), (xr, y), f"{L:.0f} mm", ((xl + xr) / 2, y + 44), [((xl, yb), (xl, y)), ((xr, yb), (xr, y))])
x = xl - 90; dim((x, yt), (x, yb), f"{Wd:.0f} mm", (x - 95, (yt + yb) / 2), [((xl, yt), (x, yt)), ((xl, yb), (x, yb))])
mm = abs(P["nose_l"][1] - P["nose_r"][1]) / Wd; yl = P["lane_l"][1]; lw = abs(P["lane_l"][1] - P["lane_r"][1]) / mm; assert abs(lw - T.TW) < 3, lw      # the picture itself must measure 320 mm
xx = P["lane_l"][0] + 150; yr = yl + T.TW * mm; assert 0 < yl < yr < h, "lane edges must be in the frame"; dim((xx, yl), (xx, yr), "", (xx, -99)); f = F(30)
t = f"lane {T.TW:.0f} mm = {T.TW / Wd:.1f} car widths"; bx = d.textbbox((xx, h * .78), t, font=f, anchor="mm"); d.rounded_rectangle((bx[0] - 12, bx[1] - 9, bx[2] + 12, bx[3] + 9), 8, fill=BG); d.text((xx, h * .78), t, font=f, fill=W, anchor="mm")
save(a, "s43_on_track_scale.jpg"); print("px/mm %.3f, lane measured in the picture %.1f mm, car %.1f x %.1f mm" % (mm, lw, L, Wd))

# camera map + what each camera sees
a = im("cams"); w, h = a.size; q = js("cams_labels"); d = ImageDraw.Draw(a)
for cid, (x, y) in q.items():
    if not 0 < y < 1: x, y = .5, .855      # C1 hangs above the frame
    x, y = min(max(x * w, 44), w - 44), (1 - y) * h - 34; d.rounded_rectangle((x - 32, y - 20, x + 32, y + 20), 10, fill=BL, outline=W, width=2); d.text((x, y), cid, font=F(24), fill=W, anchor="mm")
a = a.crop((0, int(h * .06), w, int(h * .84))); K = 1920; cw = (K - 4 * 24) // 3; ch = cw * 9 // 16; row = ch + 62
s = Image.new("RGB", (K, 100 + a.size[1] + 24 + 3 * row + 10), BG); d = ImageDraw.Draw(s); d.text((28, 50), "VEXAR Circuit: camera positions and what each one sees", font=F(38), fill=W, anchor="lm"); s.paste(a, (0, 100)); y0 = 100 + a.size[1] + 24
for i, (cid, x, y, z, tg, fov, lab) in enumerate(T.CAMS):
    X, Y = 24 + (i % 3) * (cw + 24), y0 + (i // 3) * row; s.paste(im(cid).resize((cw, ch), Image.LANCZOS), (X, Y)); d.rounded_rectangle((X + 10, Y + 10, X + 70, Y + 46), 8, fill=BL); d.text((X + 40, Y + 28), cid, font=F(22), fill=W, anchor="mm"); d.text((X, Y + ch + 22), lab, font=F(18, False), fill=SI, anchor="lm")
save(s, "vexar_circuit_cameras.jpg")
