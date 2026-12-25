"""Collects the deck images.   python build_kit.py <render dir>
<render dir>/a (EXP=.25), b (ADS=0): scene_black.py, the locked track with the black shell on the cars; b/fpva,fpvc,fpve: driver's views (FP=3900,250,0,a;5650,800,0,c;4050,2230,0,e CARS=300:-44,560:38 EXP=.3 RES=1950x900);  ch: cad/render/blender_photo.py;  wr: LOOK=black cad/render/studio_wr1.py
App screens: this script fills images/app, then node ../app_ui/showcase.js images/app"""
import os, shutil, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.dirname(H); R = sys.argv[1]; OUT = os.path.join(H, "images"); sys.path.insert(0, os.path.join(V, "broadcast")); import vads
BG = "#0C0E11"; F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
op = lambda p: Image.open(os.path.join(R, p)).convert("RGB")
def put(im, n):
    p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p, quality=92); print(n, im.size)
def cp(src, n): p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy(os.path.join(V, src), p); print(n)


for i, (s, n) in enumerate((("hero", "hero"), ("low", "side"), ("top", "top"), ("rear", "rear"), ("belly", "underside")), 1): put(op(f"ch/s43_photo_{s}.png"), f"01_chassis/{i:02d}_chassis_{n}.jpg")
for i, s in enumerate(("hero", "rear", "side", "front"), 1): put(op(f"wr/wr1_{s}.png"), f"02_car/{i:02d}_car_{s}.jpg")
a = op("a/overview.png"); w, h = a.size; put(a.crop((0, int(h * .20), w, int(h * .77))), "03_track/01_track_overview.jpg"); put(a, "03_track/02_track_overview_16x9_space_for_title.jpg")
put(op("a/street.png").crop((400, 200, 1920, 1055)), "03_track/05_city_flyover.jpg")      # the hotel sign, seen from behind, stays out
for p, n in (("a/start", "03_start_grid"), ("a/infield", "04_desert_loop"), ("a/car", "06_car_on_track"), ("a/rally", "07_rally_road"), ("a/C5", "08_broadcast_camera_ramps"), ("b/fpva", "10_driver_view_city"), ("b/fpve", "11_driver_view_desert"), ("a/low", "12_car_low"), ("a/blvd", "13_boulevard")): put(op(p + ".png"), f"03_track/{n}.jpg")
cp("track/vexar_circuit_plan.png", "03_track/09_track_plan.png")
for p, n in (("b/fpva", "fpva"), ("b/fpve", "fpve"), ("a/low", "low"), ("a/street", "live"), ("a/rally", "win")): im = op(p + ".png"); im = im.crop((400, 200, 1920, 1055)) if n == "live" else im; p_ = os.path.join(OUT, "app", n + ".jpg"); os.makedirs(os.path.dirname(p_), exist_ok=True); im.save(p_, quality=92)
x, y = op("a/start.png"), op("b/start.png")
g = 12; q = Image.new("RGB", (1920 + g, 523), BG); dr = ImageDraw.Draw(q)      # what viewers see / the real board
for i, (im, t) in enumerate(((x, "What viewers see"), (y, "The real board in the hangar"))): q.paste(im.crop((0, 97, 1920, 983)).resize((960, 443), Image.LANCZOS), (i * (960 + g), 0)); dr.text((i * (960 + g) + 480, 483), t, font=F(28), fill="white", anchor="mm")
put(x, "04_sponsors/07_gate_with_logo.jpg"); put(y, "04_sponsors/08_gate_real_board.jpg"); put(q, "04_sponsors/03_video_logo_vs_real_board.jpg")
cp("track/vexar_sponsor_positions_he.jpg", "04_sponsors/04_sponsor_positions_he.jpg"); cp("track/vexar_sponsor_positions_en.jpg", "04_sponsors/05_sponsor_positions_en.jpg"); cp("track/vexar_circuit_cameras.jpg", "04_sponsors/06_camera_map.jpg")
for n in ("lockup_on_dark", "lockup_on_light", "vmark_on_dark", "vmark_on_light", "wordmark_on_dark", "wordmark_on_light", "badge_on_dark"): cp(f"brand/src/v2/{n}.png", f"05_brand/{n}.png")
