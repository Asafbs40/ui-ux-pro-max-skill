"""Collects the deck images (VEXAR Summit).   python build_kit.py <dir>
<dir>/a: ../app_ui/web/photo.py + photo_grade.py on the scene of ../track/summit2/scene2.py with ADART=ads: wide,grid,descent,town,side,rally,C5,p_city,p_sand,low,street,falls,arch,bridge,gate + visibility.json (export2.py measure); <dir>/b: gate with ADART=plain
<dir>/ch: cad/render/blender_photo.py;  <dir>/wr: LIVERY=<NEUTRAL=1 out>/03_lyxo cad/render/studio_wr1.py (our own blue car), and liveries.jpg from cad/render/livery_sheet.py ... wide. ch and wr may be missing: the chassis and car pictures then stay as they are.
App screens: this script fills images/app, then node ../app_ui/showcase.js images/app"""
import os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.dirname(H); R = sys.argv[1]; OUT = os.path.join(H, "images"); BG = "#0C0E11"; F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
op = lambda p: Image.open(os.path.join(R, p)).convert("RGB")
def put(im, n): p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p, quality=91); print(n, im.size)
def cp(src, n): p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy(os.path.join(V, src), p); print(n)
if os.path.isdir(os.path.join(R, "ch")):
    for i, (s, n) in enumerate((("hero", "hero"), ("low", "side"), ("top", "top"), ("rear", "rear"), ("belly", "underside")), 1): put(op(f"ch/s43_photo_{s}.png"), f"01_chassis/{i:02d}_chassis_{n}.jpg")
if os.path.isdir(os.path.join(R, "wr")):
    for i, s in enumerate(("hero", "rear", "side", "front"), 1): put(op(f"wr/wr1_{s}.png"), f"02_car/{i:02d}_car_{s}.jpg")
    put(op("wr/liveries.jpg"), "02_car/05_livery_set.jpg")
a = op("a/wide.png"); w, h = a.size; put(a.crop((0, int(h * .10), w, int(h * .66))), "03_track/01_track_overview.jpg"); put(a, "03_track/17_track_whole.jpg")
up = int(h * .13); q = Image.new("RGB", (w, h), BG); q.paste(a.crop((0, up, w, h)), (0, 0)); m = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(255 * min(1, max(0, (v / 255 - .68) / .15))))      # the track moves up, the title gets a calm floor
put(Image.composite(Image.new("RGB", (w, h), BG), q, m), "03_track/02_track_overview_16x9_space_for_title.jpg")
for p, n in (("grid", "03_start_grid"), ("descent", "04_desert_loop"), ("town", "05_city_flyover"), ("side", "06_car_on_track"), ("rally", "07_rally_road"), ("C5", "08_broadcast_camera_ramps"), ("p_city", "10_driver_view_city"), ("p_sand", "11_driver_view_desert"), ("low", "12_car_low"), ("street", "13_boulevard"), ("falls", "14_waterfall"), ("arch", "15_red_arch"), ("bridge", "16_suspension_bridge")): put(op(f"a/{p}.png"), f"03_track/{n}.jpg")
cp("track/summit2/summit_plan.jpg", "03_track/09_track_plan.jpg")
for p, n in (("p_sand", "fpva"), ("p_city", "fpve"), ("low", "low"), ("street", "live"), ("falls", "win")): put(op(f"a/{p}.png"), f"app/{n}.jpg")
x, y = op("a/gate.png"), op("b/gate.png"); y = y.resize(x.size, Image.LANCZOS); g = 12; hh = int(960 * x.height / x.width); q = Image.new("RGB", (1920 + g, hh + 80), BG); dr = ImageDraw.Draw(q)
for i, (im, t) in enumerate(((x, "What viewers see"), (y, "The real board in the hangar"))): q.paste(im.resize((960, hh), Image.LANCZOS), (i * (960 + g), 0)); dr.text((i * (960 + g) + 480, hh + 40), t, font=F(28), fill="white", anchor="mm")
put(x, "04_sponsors/07_gate_with_logo.jpg"); put(y, "04_sponsors/08_gate_real_board.jpg"); put(q, "04_sponsors/03_video_logo_vs_real_board.jpg")
subprocess.run([sys.executable, os.path.join(H, "sponsor_sheet.py"), os.path.join(R, "a", "visibility.json"), os.path.join(OUT, "04_sponsors")], check=True); cp("track/summit2/summit_cameras.jpg", "04_sponsors/06_camera_map.jpg")
for n in ("lockup_on_dark", "lockup_on_light", "vmark_on_dark", "vmark_on_light", "wordmark_on_dark", "wordmark_on_light", "badge_on_dark"): cp(f"brand/src/v2/{n}.png", f"05_brand/{n}.png")
