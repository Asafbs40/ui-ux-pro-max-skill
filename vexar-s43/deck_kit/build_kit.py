"""Collects the deck images.   python build_kit.py <render dir>
<render dir>/a,b,c: track/scene.py (EXP=.2; b with ADS=0);  ch: cad/render/blender_photo.py;  wr: cad/render/studio_wr1.py"""
import os, shutil, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.dirname(H); R = sys.argv[1]; OUT = os.path.join(H, "images"); sys.path.insert(0, os.path.join(V, "broadcast")); import vads
BG = "#0C0E11"; F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
op = lambda p: Image.open(os.path.join(R, p)).convert("RGB")
def put(im, n):
    p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p, quality=92); print(n, im.size)
def cp(src, n): p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy(os.path.join(V, src), p); print(n)


def hood(im, o=-.05):
    """The hood ad in brand v2, larger than today's firmware draws it, with the two thumb controls. o puts the body line where WR-1 hides the road: road visible from 31 cm = 4.6 deg down = row .456 of the phone picture."""
    W, Hh = im.size[0] * 2, im.size[1] * 2; im = im.resize((W, Hh), Image.LANCZOS); d = ImageDraw.Draw(im); E = vads.EDGE; n = len(E) - 1; pts = [(i / n * W, (E[i] + o) * Hh) for i in range(n + 1)]
    d.polygon([(0, Hh)] + pts + [(W, Hh)], fill="#0C0E11"); d.line(pts, fill="#0088FF", width=int(Hh * .009), joint="curve")
    d.text((W / 2, Hh * .60), "VEXAR TITLE PARTNER", font=F(int(Hh * .026)), fill="#9AA1AC", anchor="mm"); f = F(int(Hh * .105)); t = "YOUR BRAND"; q = Image.new("RGBA", (int(f.getlength(t)) + 20, int(Hh * .15)), (0, 0, 0, 0)); ImageDraw.Draw(q).text((8, 0), t, font=f, fill="white")
    q = vads.italic(q); im.paste(q, (int(W / 2 - q.width / 2), int(Hh * .635)), q)
    for x, dot in ((.115, (0, 0)), (.885, (0, -.045))):      # left: steering, right: throttle
        r, k = Hh * .15, Hh * .055; c = (W * x, Hh * .75); d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline="#4a4f57", width=int(Hh * .006)); c = (c[0] + dot[0] * Hh, c[1] + dot[1] * Hh); d.ellipse((c[0] - k, c[1] - k, c[0] + k, c[1] + k), fill="#0088FF")
    return im.resize((W // 2, Hh // 2), Image.LANCZOS)


def phone(screen):
    W, Hh = 1920, 1080; b = Image.new("RGB", (W, Hh), BG); w = 1720; h = round(w * screen.size[1] / screen.size[0]); x, y = (W - w) // 2, (Hh - h) // 2; d = ImageDraw.Draw(b)
    d.rounded_rectangle((x - 22, y - 22, x + w + 22, y + h + 22), 88, fill="#1b1e23", outline="#4a4f57", width=3); m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 66, fill=255)
    b.paste(screen.resize((w, h), Image.LANCZOS), (x, y), m); return b


for i, (s, n) in enumerate((("hero", "hero"), ("low", "side"), ("top", "top"), ("rear", "rear"), ("belly", "underside")), 1): put(op(f"ch/s43_photo_{s}.png"), f"01_chassis/{i:02d}_chassis_{n}.jpg")
for i, s in enumerate(("hero", "rear", "side", "front", "plan"), 1): put(op(f"wr/wr1_{s}.png"), f"02_car_LEGAL_HOLD/{i:02d}_car_{s}.jpg")
a = op("a/overview.png"); w, h = a.size; put(a.crop((0, int(h * .20), w, int(h * .77))), "03_track/01_track_overview.jpg"); put(a, "03_track/02_track_overview_16x9_space_for_title.jpg")
put(op("a/street.png").crop((400, 200, 1920, 1055)), "03_track/05_city_flyover.jpg")      # the hotel sign, seen from behind, stays out
for p, n in (("a/start", "03_start_grid"), ("a/infield", "04_desert_loop"), ("a/car", "06_chassis_on_track"), ("c/rally", "07_rally_road"), ("c/C5", "08_broadcast_camera_ramps")): put(op(p + ".png"), f"03_track/{n}.jpg")
cp("track/vexar_circuit_plan.png", "03_track/09_track_plan.png")
f = op("b/fpv.png"); put(f, "03_track/10_driver_view_city.jpg"); put(op("b/fpv4.png"), "03_track/11_driver_view_desert.jpg")
put(phone(hood(f)), "04_sponsors/01_hood_ad_driver_phone_city.jpg"); put(phone(hood(op("b/fpv4.png"))), "04_sponsors/02_hood_ad_driver_phone_desert.jpg")
x, y = op("a/start.png").crop((0, 97, 1920, 983)), op("b/start.png")      # same lens, so the same crop
g = 12; q = Image.new("RGB", (1920 + g, 523), BG); dr = ImageDraw.Draw(q)      # what viewers see / the real board
for i, (im, t) in enumerate(((x, "What viewers see"), (y, "The real board in the hangar"))): q.paste(im.resize((960, 443), Image.LANCZOS), (i * (960 + g), 0)); dr.text((i * (960 + g) + 480, 483), t, font=F(28), fill="white", anchor="mm")
put(x, "04_sponsors/07_gate_with_logo.jpg"); put(y, "04_sponsors/08_gate_real_board.jpg"); put(q, "04_sponsors/03_video_logo_vs_real_board.jpg")
cp("track/vexar_sponsor_positions_he.jpg", "04_sponsors/04_sponsor_positions_he.jpg"); cp("track/vexar_sponsor_positions_en.jpg", "04_sponsors/05_sponsor_positions_en.jpg"); cp("track/vexar_circuit_cameras.jpg", "04_sponsors/06_camera_map.jpg")
for n in ("lockup_on_dark", "lockup_on_light", "vmark_on_dark", "vmark_on_light", "wordmark_on_dark", "wordmark_on_light", "badge_on_dark"): cp(f"brand/src/v2/{n}.png", f"05_brand/{n}.png")
