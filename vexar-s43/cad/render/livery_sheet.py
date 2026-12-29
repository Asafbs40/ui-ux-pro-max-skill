"""Sheet of the eight liveries:   python livery_sheet.py <render dir> <shot> <out.png|jpg> [wide: 4 x 2 on the brand dark, for slides]"""
import glob, json, os, sys
from PIL import Image, ImageDraw, ImageFont
from livery_set import FD, SET, vexar
d, shot, out = sys.argv[1:4]; CW, CH, M, HD = 1160, 640, 24, 130; W, H = 2 * CW + 3 * M, HD + 4 * (CH + M) + 70
o = Image.new("RGB", (W, H), "#FFFFFF"); g = ImageDraw.Draw(o); f = lambda n, s: ImageFont.truetype(os.path.join(FD, n + ".ttf"), s)
q = vexar("#0088FF", 1200).resize((480, 60), 3); o.paste(q, (M, 38), q); g.text((W - M, 84), "S-43  /  LIVERY SET 2026", font=f("Outfit-Regular", 34), fill="#5B6470", anchor="rs")
if sys.argv[4:] == ["wide"]:
    CW, CH, M = 860, 474, 16; o = Image.new("RGB", (4 * CW + 3 * M, 2 * CH + M), "#0C0E11")
    for i, n in enumerate(SET):
        im = Image.open(f"{d}/{n}_{shot}.png").convert("RGB"); k = im.width / 1200; o.paste(im.crop([int(a * k) for a in (70, 135, 1070, 135 + 1000 * CH / CW)]).resize((CW, CH), Image.LANCZOS), (i % 4 * (CW + M), i // 4 * (CH + M)))
    o.save(out, quality=92); sys.exit()
for i, (n, c) in enumerate(SET.items()):
    im = Image.open(f"{d}/{n}_{shot}.png").convert("RGB"); k = im.width / 1200; x0, y0, x1 = (70, 135, 1070) if shot == "s_q" else (70, 135, 1070); im = im.crop([int(a * k) for a in (x0, y0, x1, y0 + (x1 - x0) * CH / CW)]).resize((CW, CH), Image.LANCZOS)
    x, y = M + (i % 2) * (CW + M), HD + (i // 2) * (CH + M); o.paste(im, (x, y)); g.text((x + 26, y + 62), c["n"], font=f("Outfit-Bold", 40), fill="#FFFFFF", anchor="ls"); g.text((x + 62, y + 60), c["sp"], font=f("Outfit-Regular", 28), fill="#FFFFFF", anchor="ls")
g.text((M, H - 28), "Computer renders. Sponsor names are examples, not signed partners.", font=f("Outfit-Regular", 26), fill="#5B6470", anchor="ls"); o.save(out, quality=92)
