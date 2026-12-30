"""Sponsor positions on VEXAR Summit, one sheet per language.   python sponsor_sheet.py <visibility.json> <out dir>
visibility.json comes from ../track/summit2/export2.py measure. Slots and packages: ../broadcast/ads.json. No prices and no sponsor names."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.dirname(H); F = lambda z, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""), z)
VIS = json.load(open(sys.argv[1])); A = json.load(open(V + "/broadcast/ads.json")); BG, W, M, VO, LN = "#0C0E11", "#FFFFFF", "#AEB5BE", "#E4FF00", "#262C35"
PL = dict(AD1=("Start gate", "שער הזינוק"), AD2=("Above the waterfall", "מעל המפל"), AD3=("Rock tower, audience side", "צוק הסלע, צד הקהל"), AD4=("Red arch, both faces", "הגשר האדום, שני צדדים"), AD5=("Gate, floor 2", "שער בקומה 2"), AD6=("Suspension bridge", "הגשר התלוי"), AD7=("City tower, 4 sides", "מגדל העיר, 4 צדדים"), AD8=("Desert billboard", "שלט המדבר"), AD9=("Behind the table 1", "מאחורי השולחן 1"), AD10=("Behind the table 2", "מאחורי השולחן 2"), AD11=("Table front, left", "חזית השולחן, שמאל"), AD12=("Table front, middle", "חזית השולחן, אמצע"), AD13=("Table front, right", "חזית השולחן, ימין"))
SC = dict(TITLE=("Track name, hood ad", "שם המסלול, מכסה המנוע במסך"), S4=("Sector split card", "כרטיס זמן ביניים"), S5=("Sector split card", "כרטיס זמן ביניים"), S6=("Timing strip, fastest lap", "פס הזמנים, הקפה מהירה"), S7=("Driver name, results", "שם הנהג וטבלת התוצאות"))
CAR = dict(TITLE=("Doors", "דלתות"), S1=("Front wing", "כנף קדמית"), S2=("Rear wing", "כנף אחורית"), S3=("Side sill", "סף"), S4=("Front lip", "שפה קדמית"), S5=("Rear bumper", "פגוש אחורי"), S6=("Rear pillar", "עמוד אחורי"), S7=("Number plate", "לוח המספר"))
def best(ids): return sorted(((c, round(sum(v.get(i, {}).get("frame_pct", 0) if isinstance(v.get(i, {}), dict) else 0 for i in ids), 1)) for c, v in VIS.items()), key=lambda q: -q[1])[:2]
if __name__ == "__main__":
    for lang in (0, 1):
        top = Image.open(V + "/track/summit2/summit_points.jpg").convert("RGB").crop((0, 0, 1920, 800)); R = ["TITLE"] + ["S%d" % i for i in range(1, 8)] + ["LOCAL"]; rh = 62; im = Image.new("RGB", (1920, 800 + 150 + rh * len(R) + 80), BG); im.paste(top, (0, 0)); d = ImageDraw.Draw(im); rt = lang == 1
        def tx(x, y, t, z=24, c=W, b=False): d.text((1920 - x if rt else x, y), t, font=F(z, b), fill=c, anchor="rm" if rt else "lm", **(dict(direction="rtl") if rt else {}))
        X = (60, 330, 860, 1220, 1500); y = 850; tx(60, y, ("Sponsor positions: one title partner, seven partners, two local boards", "מקומות לספונסרים: ראשי אחד, שבעה משניים ושני שלטים מקומיים")[lang], 32, VO, True); y += 62
        for x, h in zip(X, (("Package", "On the set (video only)", "On screen", "On the car", "Largest in frame"), ("חבילה", "על הסט (רק בווידאו)", "על המסך", "על הרכב", "הכי גדול בפריים"))[lang]): tx(x, y, h, 20, M, True)
        for r in R:
            y += rh; d.line((50, y - rh // 2, 1870, y - rh // 2), fill=LN, width=2); ids = [s["id"] for s in A["slots"] if s["sponsor"] == r and s["kind"] == "board"]; nm = dict(TITLE=("Title partner", "ספונסר ראשי"), LOCAL=("Event partner", "ספונסר אירוע")).get(r, ("Partner " + r[1:], "ספונסר " + r[1:]))[lang]; tx(X[0], y, nm, 24, W, True)
            tx(X[1], y, " + ".join(PL[i][lang] for i in ids), 21); tx(X[2], y, SC.get(r, ("", ""))[lang], 21); tx(X[3], y, CAR.get(r, ("", ""))[lang], 21); q = [a for a in best(ids) if a[1] >= .1]; tx(X[4], y, "   ".join("%s: %s%%" % a for a in q), 21, VO)
        tx(60, y + 72, ("Real boards stay plain grey. Shares of the picture are calculated in the 3D model, not measured on a broadcast.", "השלטים האמיתיים נשארים אפורים. חלק הפריים מחושב במודל התלת־ממד, ולא נמדד בשידור.")[lang], 20, M); im.save(os.path.join(sys.argv[2], "0%d_sponsor_positions_%s.jpg" % (5 - lang, ("en", "he")[lang])), quality=90)
