"""Eight views of the car on one picture:  python sheet8.py <prefix of studio_wr1.py s_* pictures> <out.png>"""
import sys
from PIL import Image, ImageDraw, ImageFont, features
pre, out = sys.argv[1:3]
V = [("s_q", "שלושת רבעי קדמי"), ("s_qr", "שלושת רבעי אחורי"), ("s_front", "חזית"), ("s_rear", "אחור"), ("s_left", "צד שמאל"), ("s_right", "צד ימין"), ("s_top", "מלמעלה"), ("s_under", "מלמטה")]
im = [Image.open(f"{pre}_{k}.png").convert("RGB") for k, _ in V]; w, h = im[0].size; g = w // 100
o = Image.new("RGB", (2 * w + 3 * g, 4 * h + 5 * g), "#0C0E11"); d = ImageDraw.Draw(o)
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", h // 22)
for i, (a, (_, t)) in enumerate(zip(im, V)):
    x, y = g + (1 - i % 2) * (w + g), g + i // 2 * (h + g); o.paste(a, (x, y))         # right to left
    t = t if features.check("raqm") else t[::-1]
    d.text((x + w - h // 24, y + h // 24), t, font=f, fill="#0C0E11" if sum(a.getpixel((w - 60 * w // 1200, h // 16))) > 330 else "#FFFFFF", anchor="ra")
o.save(out)
