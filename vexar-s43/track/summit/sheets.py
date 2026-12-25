"""Labels the pictures of scene.py.  python sheets.py <dir with map.png, labels.json, C1..C10.png>  -> summit_points.jpg, summit_cameras.jpg (in this folder)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import track_plan as T
D = sys.argv[1]; F = lambda z: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", z); BLUE, VOLT, INK = (0, 136, 255), (228, 255, 0), (12, 14, 17)
im = Image.open(os.path.join(D, "map.png")).convert("RGB"); W, H0 = im.size; H = int(H0 * .79); im = im.crop((0, 0, W, H)); L = json.load(open(os.path.join(D, "labels.json"))); out = Image.new("RGB", (W, H + 330), INK); out.paste(im, (0, 0)); dr = ImageDraw.Draw(out)
OFF = dict(C1=(0, 0), C10=(-60, -34), C6=(-10, -44), C4=(-46, 34), AD1=(40, -70), AD4=(74, 8), AD5=(0, -34), AD6=(50, -30), AD7=(0, -52), C3=(40, 30), C7=(0, 36), C5=(40, -30), C2=(0, -40), C9=(0, -34), C8=(-6, -40), AD3=(46, -26))
def pill(x, y, t, c, k, z=21): w = dr.textlength(t, font=F(z)) / 2 + 10; dr.rounded_rectangle([x - w, y - z * .75, x + w, y + z * .75], z * .75, fill=c, outline=INK, width=2); dr.text((x, y), t, font=F(z), fill=k, anchor="mm")
for grp, c, k in ((L["ads"], VOLT, INK), (L["cams"], BLUE, (255, 255, 255))):
    for n, (u, v) in grp.items():
        if n == "C1": x, y = W * .5, 26; pill(x, y, "C1  2.4 m above the centre", c, k, 18); continue
        x, y = u * W, (1 - v) * H0; dx, dy = OFF.get(n, (0, 0)); X, Y = min(max(x + dx, 34), W - 34), min(max(y + dy, 20), H - 16)
        if dx or dy: dr.line([x, y, X, Y], fill=c, width=3); dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=c)
        pill(X, Y, n, c, k)
y0 = H + 22; dr.text((40, y0), "ADVERTISING  13 points", font=F(22), fill=VOLT); dr.text((1010, y0), "CAMERAS  10 fixed, plus one in every car", font=F(22), fill=BLUE); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
for i, a in enumerate(T.ADS): dr.text((40 + i // 7 * 460, y0 + 42 + i % 7 * 34), "%s  %s" % (a["id"], a["name"]), font=f, fill=(240, 242, 245))
for i, c in enumerate(T.CAMS): dr.text((1010 + i // 7 * 480, y0 + 42 + i % 7 * 34), "%s  %s" % (c[0], c[6].split(",")[0]), font=f, fill=(240, 242, 245))
out.save(os.path.join(HERE, "summit_points.jpg"), quality=90)
S = Image.new("RGB", (4 * 480 + 50, 3 * 320 + 10), INK); dr = ImageDraw.Draw(S)
for i, c in enumerate(T.CAMS): a = Image.open(os.path.join(D, c[0] + ".png")).convert("RGB").resize((470, 264)); x, y = 15 + i % 4 * 484, 10 + i // 4 * 320; S.paste(a, (x, y)); dr.text((x + 2, y + 270), "%s  %s" % (c[0], c[6].split(",")[0]), font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15), fill=(240, 242, 245))
S.save(os.path.join(HERE, "summit_cameras.jpg"), quality=90)
