"""The one-page flyer for sponsors, investors and track operators, Hebrew and English, A4.   VEXAR_CONTACT=<json: name, phone, email> VEXAR_OUT=<dir> python3 make_onepager.py
Writes HTML, then print_onepager.cjs prints it to PDF and PNG. Same rules as make_deck.py: every number is measured, calculated or planned, and says which.
The repository is public: contact details come from a file outside it, and the result then goes to VEXAR_OUT, never here."""
import html, json, os, pathlib, subprocess
H = pathlib.Path(__file__).resolve().parent; OUT = pathlib.Path(os.environ.get("VEXAR_OUT", H)); F = os.environ.get("VEXAR_CONTACT")
C = json.load(open(F)) if F else dict(name=["[Name]", "[שם]"], phone="[Phone]", email="[Email]")
assert not F or H not in (OUT.resolve(), *OUT.resolve().parents), "set VEXAR_OUT: no contact details in the public repository"
IM = (H / "images").as_uri()

T = {
"en": dict(dir="ltr", title="Real racing.<br><b>Open to everyone.</b>", sub="A racing league for 1:43 cars on a real track, driven through the car's own camera. Anyone can compete and be an athlete, right from a phone.",
  stats=[("125 ft", "a lap of the track, on three floors"), ("20 × 8 ft", "the whole track, ready for a mall or an arena"), ("6 cars", "in every heat, two thumbs each"), ("111 ms", "typical video delay, measured on the car's boards")],
  h2="The driver sees one ad.<br><b>It can be yours.</b>",
  pts=[("One logo on the hood", "In view on every lap, never over the road. Title partner only."), ("Equal cars, drawn by lot", "Money does not buy the win. Only driving does."), ("From simulator to World Final", "Qualifying, a monthly league and three tiers, from $19 a month (planned price).")],
  done="<b>Ready:</b> car and track fully designed, video and control tested on a phone, league site and simulator live at <span style=\"white-space:nowrap\">vexar-racing.com</span>.", nxt="<b>Next:</b> build the first car and the first track, and run the first live heat.",
  asks=[("Sponsors", "One title seat and seven partner seats. All eight are open today."), ("Investors", "The money builds car number one, the first track and the first live heat."), ("Track operators", "20 × 8 ft of floor hosts the founding track.")],
  cta="Take your place on the grid", foot="Images are computer renders; brand names in them are examples. The driving screen is a design with demo data. Track size and lap length are from the design model. In development: no complete car or track has been built yet."),
"he": dict(dir="rtl", title="מירוץ אמיתי.<br><b>פתוח לכל אדם.</b>", sub="ליגת מירוצים לרכבי 1:43 על מסלול אמיתי, בנהיגה דרך המצלמה של הרכב. כל אחד יכול להתחרות ולהיות ספורטאי, בנוחות, דרך הסלולרי.",
  stats=[("38 מ׳", "אורך הקפה, בשלוש קומות"), ("6 × 2.5 מ׳", "כל המסלול. מתאים לקניון או לאולם"), ("6 רכבים", "בכל מקצה, נהיגה בשני אגודלים"), ("111 ms", "השהיית וידאו חציונית, נמדדה על האלקטרוניקה של הרכב")],
  h2="הנהג רואה פרסומת אחת.<br><b>היא יכולה להיות שלכם.</b>",
  pts=[("לוגו אחד על מכסה המנוע", "מול העיניים בכל הקפה, ואף פעם לא על הכביש. שמור לספונסר הראשי בלבד."), ("רכבים זהים, בהגרלה", "ניצחון לא קונים בכסף. רק בנהיגה."), ("מהסימולטור ועד הגמר העולמי", "מוקדמות, ליגה חודשית ושלוש דרגות, החל מ־<bdi>$19</bdi> לחודש (מחיר מתוכנן).")],
  done="<b>מוכן:</b> הרכב והמסלול מתוכננים במלואם, הווידאו והשליטה נבדקו בטלפון, והאתר עם הסימולטור באוויר: <bdi style=\"white-space:nowrap\">vexar-racing.com</bdi>.", nxt="<b>השלב הבא:</b> לבנות את הרכב והמסלול הראשונים ולהריץ את המקצה החי הראשון.",
  asks=[("ספונסרים", "מקום ראשי אחד ושבעה מקומות משניים. כל השמונה פנויים היום."), ("משקיעים", "הכסף בונה את הרכב והמסלול הראשונים, עד המקצה החי הראשון."), ("מפעילי מסלולים", "6 × 2.5 מטר של רצפה מארחים את מסלול הדגל.")],
  cta="תפסו מקום על קו הזינוק", foot="התמונות הן הדמיות מחשב, ושמות המותגים בהן לדוגמה. מסך הנהיגה הוא עיצוב עם נתוני הדגמה. מידות המסלול מתוך מודל התכנון. בפיתוח: רכב שלם ומסלול עוד לא נבנו."),
}
FACES = "".join(f"@font-face{{font-family:{n};src:url({(H/'fonts'/f).as_uri()});font-weight:{w};unicode-range:{r}}}" for n, f, w, r in (
  ("Heebo", "Heebo-400_800-hebrew.woff2", "400 800", "U+0590-05FF,U+20AA"), ("Heebo", "Heebo-400_800-latin.woff2", "400 800", "U+0000-00FF,U+2000-206F"),
  ("Saira", "SairaSemiCondensed-600-latin.woff2", "600", "U+0000-00FF,U+2000-206F"), ("Saira", "SairaSemiCondensed-700-latin.woff2", "700", "U+0000-00FF,U+2000-206F")))
CSS = FACES + """@page{size:210mm 297mm;margin:0}*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact}body{width:210mm;height:297mm;background:#0C0E11;color:#D1D5DB;font:400 10.5pt/1.42 Heebo;position:relative;overflow:hidden}
b{font-weight:inherit;color:#E4FF00}h1,h2,h3,.n,.cta{font-family:Saira,Heebo;font-weight:700;color:#fff;line-height:1.08}
.hero{height:112mm;position:relative;background-size:212mm auto;background-repeat:no-repeat}.hero:after,.track:after{content:"";position:absolute;inset:0}
.hero:after{background:linear-gradient(#0C0E11 0,#0C0E11f2 8%,#0C0E11a8 17%,#0C0E1100 30%,#0C0E1100 66%,#0C0E11e8 79%,#0C0E11 92%)}
.logo{position:absolute;z-index:1;top:7mm;inset-inline-start:14mm;width:48mm}.lead{position:absolute;z-index:1;inset-inline:14mm;bottom:1mm;display:grid;grid-template-columns:auto 76mm;justify-content:space-between;gap:6mm;align-items:end}
h1{white-space:nowrap;font-size:35pt;letter-spacing:-.01em}.lead p{color:#fff;font-size:11pt;line-height:1.42}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:6mm;margin:4mm 14mm 0;padding-bottom:3.5mm;border-bottom:.25mm solid #2b3037}.n{font-size:21pt;white-space:nowrap}.stats p{font-size:8.8pt;line-height:1.35;margin-top:1mm}
.mid{display:grid;grid-template-columns:100mm 1fr;gap:9mm;margin:3.5mm 14mm 0;align-items:center}.mid img{width:100%;display:block}
h2{font-size:18pt;margin-bottom:2.4mm}h3{font-size:11.5pt;font-weight:600}.mid p{font-size:9.5pt;line-height:1.38;margin:.2mm 0 1.6mm}
.track{position:absolute;top:202.5mm;left:0;right:0;height:32mm;background-size:cover;background-position:50% 54%}
.track:after{background:linear-gradient(#0C0E11 0,#0C0E1100 30%,#0C0E1100 62%,#0C0E11)}
.low{position:absolute;top:235mm;left:14mm;right:14mm}
.st{display:grid;grid-template-columns:1fr 1fr;gap:9mm;font-size:9.5pt;line-height:1.38;color:#fff}.st b{font-weight:700}
.asks{display:grid;grid-template-columns:repeat(3,1fr);gap:7mm;margin-top:4mm}.asks h3{font-size:13.5pt;font-weight:700;color:#E4FF00;margin-bottom:.6mm}.asks p{font-size:9.5pt;line-height:1.38}
.bar{position:absolute;left:14mm;right:14mm;bottom:13.5mm;height:12.5mm;border-radius:2mm;background:#E4FF00;color:#0C0E11;display:flex;align-items:center;justify-content:space-between;padding:0 5mm}
.cta{color:#0C0E11;font-size:15pt}.ct{display:flex;gap:6mm;font-weight:600;font-size:10pt}.ct a{color:inherit;text-decoration:none}
.foot{position:absolute;left:14mm;right:14mm;bottom:4.2mm;font-size:6.9pt;line-height:1.35;color:#8b929b}"""

def page(l):
    t = T[l]; i = l == "he"; e = html.escape; name = C["name"] if isinstance(C["name"], str) else C["name"][i]; tel = C["phone"].replace(" ", "").replace("-", "")
    row = lambda xs, k: "".join(f"<div><{k[0]}>{a}</{k[1]}><p>{b}</p></div>" for a, b in xs)
    return f"""<!doctype html><html lang={l} dir={t['dir']}><meta charset=utf-8><title>VEXAR Micro Motorsport</title><style>{CSS}</style><body>
<div class=hero style="background-image:url({IM}/03_track/06_car_on_track.jpg);background-position:50% -1mm"><img class=logo alt="VEXAR Micro Motorsport" src="{IM}/05_brand/lockup_on_dark.png"><div class=lead><h1>{t['title']}</h1><p>{t['sub']}</p></div></div>
<div class=stats>{row(t['stats'], ('div class=n dir=auto', 'div'))}</div>
<div class=mid><img alt="" src="{IM}/app/drive_ad_{l}.png"><div><h2>{t['h2']}</h2>{row(t['pts'], ('h3', 'h3'))}</div></div>
<div class=track style="background-image:url({IM}/03_track/01_track_overview.jpg)"></div>
<div class=low><div class=st><p>{t['done']}</p><p>{t['nxt']}</p></div><div class=asks>{row(t['asks'], ('h3', 'h3'))}</div></div>
<div class=bar><div class=cta>{t['cta']}</div><div class=ct><span>{e(name)}</span><a dir=ltr href="tel:{e(tel)}">{e(C['phone'])}</a><a dir=ltr href="mailto:{e(C['email'])}">{e(C['email'])}</a></div></div>
<p class=foot>{t['foot']}</p></body></html>"""

for l in T:
    (OUT / f"VEXAR_onepager_{l}.html").write_text(page(l), encoding="utf-8")
subprocess.run(["node", str(H / "print_onepager.cjs"), str(OUT.resolve())], check=True)
for l in T: (OUT / f"VEXAR_onepager_{l}.html").unlink()
