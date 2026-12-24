"""Turns the raw renders of scene.py into the published pictures.   python scene_sheets.py <render dir> <out dir>

The sponsor sheet (EN and HE) needs visibility.json (shot "measure") and real_start.png (shot "start" with ADS=0) in the render dir.
Its numbers are ray-cast in the 3D model, not measured on a real broadcast, and the sheet says so."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
import track_plan as T
R, O = sys.argv[1:3]; im = lambda n: Image.open(os.path.join(R, n + ".png")).convert("RGB"); js = lambda n: json.load(open(os.path.join(R, n + ".json")))
F = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s)
BG, BL, SI, W = "#0C0E11", "#0088FF", "#D1D5DB", "#ffffff"
save = lambda a, n: a.save(os.path.join(O, n), quality=90)
a = im("overview"); w, h = a.size; save(a.crop((0, int(h * .20), w, int(h * .79))), "vexar_circuit_scene.jpg"); save(im("car"), "s43_on_track.jpg")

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

# sponsor inventory, one sheet per language
VIS = js("visibility"); SL = [s for s in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "broadcast", "ads.json")))["slots"] if s["kind"] in ("board", "ground")]      # retired slots are left out
TURNED = {(i, k) for i in ("T_infield_E", "S2_end") for k in ("C1", "C6")}      # sideways or upside down in these cameras
def best(i):
    c = [(v["signs"][i]["px_high_1080"], v["signs"][i]["frame_pct"], k) for k, v in VIS.items() if i in v["signs"] and v["signs"][i]["px_high_1080"] >= 40 and v["signs"][i]["frame_pct"] >= .3 and (i, k) not in TURNED]      # our own floor for "clear"
    return sorted(c, key=lambda q: -q[1])
HEB = {"S1_skirt": "חצאית השולחן לכיוון הקהל, שליש שמאלי", "S2_skirt": "חצאית השולחן לכיוון הקהל, שליש אמצעי", "S3_skirt": "חצאית השולחן לכיוון הקהל, שליש ימני", "T_arch": "שער הזינוק, שני הצדדים", "T_podium": "קיר הפודיום", "S4_arch": "שער מעל הקומה העליונה, סקטור 2", "S5_pitwall": "קיר הפיטס, שני הצדדים", "S7_garage": "מבנה הפיטס, מעל הדלתות", "S6_tower": "מגדל הזמנים, ארבעה צדדים", "S1_ramp": "דופן הרמפה העולה", "S2_curve": "דופן הקומה העליונה, חזית ימין", "S3_curve": "דופן הקומה העליונה, חזית שמאל", "S3_back": "שלט חוצות מאחורי השולחן", "S7_skirt": "חזית השולחן, צד הקהל",
       "T_infield_W": "לוגו על הקרקע, לולאה שמאלית", "T_infield_E": "לוגו על הקרקע, לולאה ימנית", "S1_bridge": "לוגו על הקרקע, בין הרמפות", "S2_end": "לוגו על הקרקע, קצה ימני", "S3_corner": "לוגו על הקרקע, ליד הפודיום"}
ENG = {"T_infield_W": "ground logo, left loop", "T_infield_E": "ground logo, right loop", "S1_bridge": "ground logo, between the ramps", "S2_end": "ground logo, right end", "S3_corner": "ground logo, by the podium"}
TX = {"en": dict(t="VEXAR Circuit: sponsor positions", s="Every logo is added to the video only. In the hangar the boards stay plain matt grey, so a position can change sponsor between races.", a="What viewers see", b="The real board in the hangar", h=("Code", "Position", "Package", "Cameras that show it clearly"), pk={"TITLE": "Title", "LOCAL": "Per event"}, ev="billboard behind the table", no="edited clips and photos; not clear from C1-C9", n="Clear = at least 40 px high and 0.3% of the frame, right way up. px = sign height in a 1080p frame; % = share of the frame.\nCalculated in the 3D model; not yet measured on a real broadcast. All positions are open: no sponsor has signed."),
      "he": dict(t="VEXAR Circuit: מקומות לספונסרים", s="כל לוגו מתווסף לווידאו בלבד. בהנגר השלטים נשארים אפורים וחלקים, ולכן אפשר להחליף ספונסר בין מרוץ למרוץ.", a="מה שהצופים רואים", b="השלט האמיתי בהנגר", h=("קוד", "מקום", "חבילה", "מצלמות שמראות אותו ברור"), pk={"TITLE": "ראשי", "LOCAL": "לפי אירוע"}, ev="שלט חוצות מאחורי השולחן", no="קליפים ותמונות ערוכות; לא ברור מ-C1–C9", n="ברור = לפחות 40 פיקסלים גובה ו-0.3% מהפריים, בכיוון הקריאה. px = גובה השלט בפריים 1080p; % = חלק מהפריים.\nחושב במודל התלת-ממד, עוד לא נמדד בשידור אמיתי. כל המקומות פנויים: אין ספונסר חתום.")}
for lang, X in TX.items():
    rt = lang == "he"; K, M, G = 1920, 40, 24; rows = sorted(SL, key=lambda s: -sum(b[1] for b in best(s["id"]))); RH = 46; hw = (K - 2 * M - G) // 2; hh = hw * 9 // 16
    top = 170; ih = (K - 2 * M) * 9 // 16; y1 = top + ih + G; y2 = y1 + hh + 60 + G; s = Image.new("RGB", (K, y2 + 60 + RH * len(rows) + 90), BG); d = ImageDraw.Draw(s)
    def tx(x, y, t, f, fill=W): d.text((K - x if rt else x, y), t, font=f, fill=fill, anchor="rm" if rt else "lm", **(dict(direction="rtl") if rt else {}))
    tx(M, 58, X["t"], F(46)); tx(M, 118, X["s"], F(23, False), SI); s.paste(im("infield").resize((K - 2 * M, ih), Image.LANCZOS), (M, top))
    for j, (n, k) in enumerate((("start", "a"), ("real_start", "b"))):
        x = M + (j if not rt else 1 - j) * (hw + G); s.paste(im(n).resize((hw, hh), Image.LANCZOS), (x, y1)); d.text((x + hw / 2, y1 + hh + 32), X[k], font=F(26), fill=W, anchor="mm")
    cx = (M, M + 190, M + 820, M + 980)
    for x, h_ in zip(cx, X["h"]): tx(x, y2 + 24, h_, F(23), BL)
    for r, sl in enumerate(rows):
        y = y2 + 60 + r * RH + RH / 2; i = sl["id"]; sp = sl["sponsor"]
        if r % 2 == 0: d.rectangle((M - 14, y - RH / 2, K - M + 14, y + RH / 2), fill="#171a1f")
        w_ = X["ev"] if sp == "LOCAL" else HEB[i] if rt else ENG.get(i) or sl["where"]; b_ = best(i)[:3]; tx(cx[0], y, i.split("_")[0] if sp != "TITLE" else "T", F(22), "#E4FF00"); tx(cx[1], y, w_, F(21, False)); tx(cx[2], y, X["pk"].get(sp, sp), F(21, False), SI)
        x = cx[3]
        for px, pc, c in b_:
            q_ = f"{c}  {px} px  {pc:.1f}%"; bw = 285; x0 = K - x - bw if rt else x; d.rounded_rectangle((x0, y - 17, x0 + bw - 12, y + 17), 8, outline=BL, width=2); d.text((x0 + (bw - 12) / 2, y), q_, font=F(18), fill=W, anchor="mm"); x += bw
        if not b_: tx(x, y, X["no"], F(20, False), SI)
    [tx(M, s.size[1] - 62 + 30 * j, l_, F(17, False), SI) for j, l_ in enumerate(X["n"].split("\n"))]; save(s, f"vexar_sponsor_positions_{lang}.jpg")
g = 12; s = Image.new("RGB", (1920, 1080 + g), BG)      # four close-ups on one sheet
for i, n in enumerate(("street", "dunes", "ruin", "station")): s.paste(im(n).resize((954, 540), Image.LANCZOS), ((i % 2) * 966, (i // 2) * (540 + g)))
save(s, "vexar_circuit_details.jpg"); save(im("start"), "vexar_circuit_start.jpg"); save(im("infield"), "vexar_circuit_infield.jpg")
if os.path.exists(os.path.join(R, "fpv.png")):      # what the driver sees (shots fpv ... fpv5, ADS=0)
    s = Image.new("RGB", (1920, 966), BG)
    for i, n in enumerate(("fpv", "fpv2", "fpv3", "fpv4", "fpv5")): s.paste(im(n).resize((632, 474)), ((i % 3) * 644, (i // 3) * 492))
    save(s, "vexar_circuit_driver.jpg")
