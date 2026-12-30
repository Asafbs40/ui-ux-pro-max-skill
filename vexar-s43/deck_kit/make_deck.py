"""The partner / advertiser / investor deck, one source for both languages.   python3 make_deck.py
Writes VEXAR_deck_en.pptx (US English, US units) and VEXAR_deck_he.pptx (right to left: the layout is mirrored). Pictures: images/ (build_kit.py).
Rule for the copy: it may excite, but every number is measured, calculated or planned, and says which. No cash prizes, no signed-sponsor claims, no invented deadlines."""
import io, json, os, re, sys
from PIL import Image, ImageChops
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR as TC
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
H = os.path.dirname(os.path.abspath(__file__)); IM = os.path.join(H, "images"); W, HH = 13.333, 7.5
BG, INK, MUTE, VOLT, BLUE, CARD = TC.BACKGROUND_1, TC.TEXT_1, TC.TEXT_2, TC.ACCENT_1, TC.ACCENT_2, TC.BACKGROUND_2
THEME = dict(dk1="FFFFFF", lt1="0C0E11", dk2="D1D5DB", lt2="1A1E24", accent1="E4FF00", accent2="0088FF", accent3="D1D5DB", accent4="5A6068", accent5="C08A4A", accent6="FFFFFF", hlink="0088FF", folHlink="D1D5DB")
CAR = "02_car/"
# the repository is public: real contact details come from a file outside it, VEXAR_CONTACT=<json: name [en, he], phone, email>, and the decks then go to VEXAR_OUT
CONTACT = json.load(open(os.environ["VEXAR_CONTACT"])) if os.environ.get("VEXAR_CONTACT") else dict(name=("[Name]", "[שם]"), phone="[Phone]", email="[Email]"); OUT = os.environ.get("VEXAR_OUT", H)
assert OUT != H or not os.environ.get("VEXAR_CONTACT"), "set VEXAR_OUT: no contact details in the public repository"


class Deck:
    def __init__(s, lang):
        s.he = lang == "he"; s.lang = lang; s.p = Presentation(); s.p.slide_width, s.p.slide_height = Inches(W), Inches(HH); s.cache = {}; s.theme(); s.n = 0
        s.p.core_properties.title = "VEXAR Micro Motorsport"; s.p.core_properties.author = "VEXAR"; s.p.core_properties.language = "he-IL" if s.he else "en-US"

    def theme(s):
        m = s.p.slide_master; part = next(r.target_part for r in m.part.rels.values() if r.reltype.endswith("/theme")); x = part.blob.decode()
        for k, v in THEME.items(): x = re.sub(rf"<a:{k}>.*?</a:{k}>", f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>', x, flags=re.S)
        x = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', r"\1Arial", x); x = re.sub(r'(<a:(?:major|minor)Font>.*?<a:cs typeface=")[^"]*', r"\1Arial", x, flags=re.S); x = x.replace('name="Office Theme"', 'name="VEXAR v2"', 1); part._blob = x.encode()
        f = m.background.fill; f.solid(); f.fore_color.theme_color = BG; s.lay = s.p.slide_layouts[5]      # title only
        for l in s.p.slide_layouts:
            for ph in list(l.placeholders):
                if ph.placeholder_format.type in (13, 15, 16): ph._element.getparent().remove(ph._element)      # date, footer, number: drawn below

    def x(s, x, w): return W - x - w if s.he else x
    def t(s, pair): return pair if isinstance(pair, str) else pair[1 if s.he else 0]

    def slide(s, note):
        s.s = s.p.slides.add_slide(s.lay); s.n += 1; s.s.notes_slide.notes_text_frame.text = s.t(note); s.top = []; return s.s

    def pic(s, name, x, y, w, h, alt, focus=(.5, .5), zoom=1.0, shade=None, mirror=True):
        """cover-crop; shade = (side, strength): 'text' darkens the text side, 'bottom', 'all', 'top'; an optional third value, 0-255, moves the start of the fade towards the edge"""
        a = Image.open(os.path.join(IM, name)).convert("RGB"); iw, ih = a.size; r = w / h; cw, ch = (iw, iw / r) if iw / ih < r else (ih * r, ih); cw, ch = cw / zoom, ch / zoom
        l = min(max(focus[0] * iw - cw / 2, 0), iw - cw); t = min(max(focus[1] * ih - ch / 2, 0), ih - ch); px = min(1920, max(300, int(w * 150))); a = a.crop((round(l), round(t), round(l + cw), round(t + ch))).resize((px, round(px / r)), Image.LANCZOS)
        for sd, k, *st in (shade or ()):
            g = Image.linear_gradient("L")      # black at the top, white at the bottom
            g = {"bottom": g, "top": g.rotate(180), "text": g.rotate(270 if not s.he else 90), "all": Image.new("L", (256, 256), 255)}[sd].resize(a.size)
            a = Image.composite(Image.new("RGB", a.size, "#0C0E11"), a, g.point(lambda v: int(min(255, 255 * k * (v / 255 if sd == "all" else max(0, (v - (st or [95])[0]) / (255 - (st or [95])[0])) ** 1.3)))))
        b = io.BytesIO(); a.save(b, "JPEG", quality=88); b.seek(0); q = s.s.shapes.add_picture(b, Inches(s.x(x, w) if mirror else x), Inches(y), Inches(w), Inches(h)); q._element.nvPicPr.cNvPr.set("descr", s.t(alt)); q.name = "Picture: " + os.path.basename(name); return q

    def png(s, name, x, y, w, alt):
        p = os.path.join(IM, "05_brand", name); iw, ih = Image.open(p).size; a = Image.open(p); a.thumbnail((900, 900)); b = io.BytesIO(); a.save(b, "PNG"); b.seek(0)
        q = s.s.shapes.add_picture(b, Inches(s.x(x, w)), Inches(y), Inches(w)); q._element.nvPicPr.cNvPr.set("descr", alt); q.name = "Logo"

    def phone(s, name, x, y, w, alt, keep=1.0):
        """a screen of the app from app_ui/showcase.html, in the deck's language"""
        a = Image.open(os.path.join(IM, "app", f"{name}_{s.lang}.png")); a.thumbnail((int(w * 230), 4000), Image.LANCZOS)
        if keep < 1:      # the lower end melts into the slide
            a = a.crop((0, 0, a.width, int(a.height * keep))); n = a.height // 7; m = Image.new("L", a.size, 255); m.paste(Image.linear_gradient("L").rotate(180).resize((a.width, n)), (0, a.height - n)); a.putalpha(ImageChops.multiply(a.getchannel("A"), m))
        b = io.BytesIO(); a.save(b, "PNG", optimize=True); b.seek(0)
        q = s.s.shapes.add_picture(b, Inches(s.x(x, w)), Inches(y), Inches(w)); q._element.nvPicPr.cNvPr.set("descr", s.t(alt)); q.name = "App: " + name

    def box(s, x, y, w, h, col=CARD, shape=MSO_SHAPE.RECTANGLE, line=None, name="Card"):
        q = s.s.shapes.add_shape(shape, Inches(s.x(x, w)), Inches(y), Inches(w), Inches(h)); q.fill.solid(); q.fill.fore_color.theme_color = col; q.shadow.inherit = False; q.name = name
        if line: q.line.color.theme_color = line; q.line.width = Pt(1.5)
        else: q.line.fill.background()
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE: q.adjustments[0] = .06
        return q

    def fill(s, tf, text, size, col, bold, align, after=0, spacing=None):
        tf.word_wrap = True; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, line in enumerate(s.t(text).split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); pp = p._p.get_or_add_pPr(); pp.set("rtl", "1" if s.he else "0"); p.alignment = {"start": PP_ALIGN.RIGHT if s.he else PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER}[align]; p.space_after = Pt(after)
            if spacing: p.line_spacing = spacing
            for j, part in enumerate(re.split(r"(\*[^*]+\*)", line)):      # *volt*
                if not part: continue
                r = p.add_run(); hot = part[0] == "*"; r.text = part.strip("*") if hot else part; r.font.size = Pt(size); r.font.bold = bold; r.font.color.theme_color = VOLT if hot else col; r._r.get_or_add_rPr().set("lang", "he-IL" if s.he else "en-US")

    def text(s, text, x, y, w, h, size=16, col=INK, bold=False, align="start", anchor=MSO_ANCHOR.TOP, after=0, name="Text"):
        q = s.s.shapes.add_textbox(Inches(s.x(x, w)), Inches(y), Inches(w), Inches(h)); q.name = name; q.text_frame.vertical_anchor = anchor; s.fill(q.text_frame, text, size, col, bold, align, after); return q

    def title(s, text, x=.7, y=.55, w=11.9, h=1.0, size=38, anchor=MSO_ANCHOR.TOP):
        q = s.s.shapes.title; q.left, q.top, q.width, q.height = (Inches(v) for v in (s.x(x, w), y, w, h)); q.text_frame.vertical_anchor = anchor; s.fill(q.text_frame, text, size, INK, True, "start", spacing=.95)
        e = q._element; e.getparent().append(e)      # above the pictures

    def foot(s, extra=None):
        a = ("Images are computer renders; sponsor names in them are examples. Product in development.", "התמונות הן הדמיות מחשב, ושמות הספונסרים בהן לדוגמה. המוצר בפיתוח."); t = s.t(a) + (" " + s.t(extra) if extra else ""); s.text(t, .7, 7.05, 11.2, .25, size=10, col=MUTE, name="Footer"); s.text(str(s.n), 12.03, 7.05, .6, .25, size=10, col=MUTE, name="Number")
        r = s.s.shapes[-1].text_frame.paragraphs[0]; r.alignment = PP_ALIGN.LEFT if s.he else PP_ALIGN.RIGHT

    def stat(s, big, small, x, y, w, size=44, col=VOLT):
        s.text(big, x, y, w, .8, size=size, col=col, bold=True, name="Stat"); s.text(small, x, y + size * .0165 + .1, w, .75, size=14, col=MUTE, name="Stat label")


def build(lang):
    d = Deck(lang); full = (0, 0, W, HH)
    # 1 cover
    d.slide(("Open with silence. Let them look at the track first.", "לפתוח בשקט. לתת להם להסתכל על המסלול קודם."))
    d.pic("03_track/02_track_overview_16x9_space_for_title.jpg", *full, ("VEXAR Summit: three floors of road around a mountain, a night city and a desert", "VEXAR Summit: שלוש קומות של כביש סביב הר, עיר לילית ומדבר"), mirror=False)
    d.png("lockup_on_dark.png", .7, .4, 2.5, "VEXAR Micro Motorsport"); d.title(("Real racing. *Open to everyone*", "מירוץ אמיתי. *פתוח לכל אדם*"), y=5.7, h=.8, size=42); d.text(("Compete and become an athlete, right from your phone.", "להתחרות ולהיות ספורטאי, בנוחות, דרך הסלולרי."), .7, 6.5, 11, .45, size=20, col=MUTE); d.foot()
    # 2 emotion
    d.slide(("Pause after the title. Ask who here has ever wanted to race.", "לעצור אחרי הכותרת. לשאול מי כאן חלם פעם לנהוג במירוץ."))
    d.pic("03_track/07_rally_road.jpg", *full, ("A VEXAR car cresting the desert rally road", "רכב VEXAR על דרך הראלי במדבר"), shade=(("top", .9), ("bottom", 1.0)), mirror=False)
    d.title(("We all dreamed of racing.\nAlmost no one gets *the seat*", "כולנו חלמנו לנהוג במירוץ.\nכמעט אף אחד לא מקבל *הגה*"), y=.7, w=9.2, h=1.6, size=42); d.text(("Real racing takes a license, a team and a fortune.\nVEXAR takes the phone you already own.", "מירוץ אמיתי דורש רישיון, קבוצה והון.\nב-VEXAR צריך רק את הטלפון שכבר יש לכם."), .7, 5.5, 9, 1.2, size=22, col=INK, after=8); d.foot()
    # 3 vision (owner, 2026-12-25: a real race where anyone can compete and be an athlete, in comfort, through the phone)
    d.slide(("This is the whole company in one sentence. Say it slowly. Driving from home is planned: the system passed tests with simulated cars, not yet with a real one.", "זו כל החברה במשפט אחד. לומר אותו לאט. נהיגה מהבית היא בתכנון: המערכת עברה בדיקות עם רכבים מדומים, עוד לא עם רכב אמיתי."))
    d.pic("03_track/12_car_low.jpg", 5.7, 0, W - 5.7, HH, ("A VEXAR car on the track", "רכב VEXAR על המסלול"), focus=(.50, .5), shade=(("text", 1.0), ("top", .8))); d.text(("Our vision", "החזון שלנו"), .7, .6, 8, .4, size=20, col=VOLT, bold=True)
    d.title(("A real race where *anyone*\ncan be *an athlete*", "מירוץ אמיתי שבו *כל אדם*\nיכול להיות *ספורטאי*"), y=1.05, h=1.6, size=44)
    for i, (a, b) in enumerate(((("It is real", "זה אמיתי"), ("Real cars, real corners, a real podium. This is a sport, not a video game.", "רכבים אמיתיים, פניות אמיתיות ופודיום אמיתי. זה ספורט, לא משחק מחשב.")), (("It is for you", "זה בשבילכם"), ("No license, no garage, no sponsor. Practice, qualify, compete.", "בלי רישיון, בלי מוסך ובלי ספונסר. מתאמנים, עולים ומתחרים.")), (("It is on your phone", "זה בסלולרי"), ("The driver's seat goes where you go. Sit back and race.", "מושב הנהג נמצא איפה שאתם נמצאים. יושבים בנוח ומתחרים.")))): d.text(a, .7, 3.0 + i * 1.32, 4.9, .4, size=22, col=VOLT, bold=True); d.text(b, .7, 3.43 + i * 1.32, 4.9, .7, size=16)
    d.foot(("Racing from home is planned.", "נהיגה מהבית היא בתכנון."))
    # 4 why now
    d.slide(("The gap is the business. Sources: Formula 1's own 2025 season figures; Newzoo, Global Games Market Report 2025; Toto Wolff, May 2021, on one good karting season (press reports quote him in pounds or dollars). The $19 is our planned price.", "הפער הוא העסק. מקורות: נתוני עונת 2025 של פורמולה 1; דוח שוק המשחקים של Newzoo לשנת 2025; טוטו וולף, מאי 2021, על עונת קארטינג טובה אחת (בעיתונות מצוטט בליש\"ט או בדולר). ה-19$ הוא המחיר המתוכנן שלנו."))
    d.pic("03_track/13_boulevard.jpg", 7.9, 0, W - 7.9, HH, ("The city half of the track at night", "חצי העיר של המסלול בלילה"), shade=(("text", 1.0), ("top", .7), ("bottom", .6)))
    d.title(("827 million fans.\nAlmost no way *to race*", "827 מיליון אוהדים.\nכמעט אין דרך *להתחרות*"), w=9.5, h=1.6, size=42)
    for i, (a, b) in enumerate(((("827M", "827 מיליון"), ("Formula 1 fans worldwide. They watch.", "אוהדי פורמולה 1 בעולם. הם צופים.")), (("$250K+", "250 אלף $ ומעלה"), ("for one good karting season. That is the ticket today.", "לעונת קארטינג טובה אחת. זה כרטיס הכניסה היום.")), (("3 billion", "3 מיליארד"), ("people already play on their phones.", "אנשים כבר משחקים בסלולרי.")), (("$19 a month", "19$ לחודש"), ("puts them on a real grid with VEXAR.", "וב-VEXAR הם על קו זינוק אמיתי.")))):
        y = 2.45 + i * 1.12; d.text(a, .7, y, 3.75, .7, size=32, col=VOLT if i == 3 else INK, bold=True, anchor=MSO_ANCHOR.MIDDLE, name="Stat"); d.text(b, 4.5, y, 3.5, .7, size=16, col=INK if i == 3 else MUTE, bold=i == 3, anchor=MSO_ANCHOR.MIDDLE)
    d.foot(("Sources: Formula 1 (2025), Newzoo (2025), T. Wolff (2021). $19 is a planned price.", "מקורות: Formula 1 (2025), Newzoo (2025), ט. וולף (2021). 19$ הוא מחיר מתוכנן."))
    # 5 the driving screen
    d.slide(("Let the screen do the talking: third place, two cars to catch. New design direction for the driving screen, with demo data. The live version on the car today is simpler.", "לתת למסך לדבר: מקום שלישי, שני רכבים להשיג. כיוון עיצוב חדש למסך הנהיגה, עם נתוני הדגמה. הגרסה שרצה היום על הרכב פשוטה יותר."))
    d.title(("You are not watching the race. You are *in it*", "אתם לא צופים במירוץ. אתם *בתוכו*")); d.phone("drive", 2.02, 1.35, 9.3, ("The driving screen: two rivals ahead, live positions, lap time, two thumb controls", "מסך הנהיגה: שני יריבים מלפנים, מיקומים, זמן הקפה ושליטה בשני האגודלים"))
    for i, (a, b) in enumerate(((("A real car", "רכב אמיתי"), ("with a camera in the driver's seat", "עם מצלמה במושב הנהג")), (("A real track", "מסלול אמיתי"), ("Around a mountain, on three floors", "סביב הר, בשלוש קומות")), (("Real rivals", "יריבים אמיתיים"), ("One start line. One winner", "קו זינוק אחד. מנצח אחד")))): d.text(a, .7 + i * 4.05, 6.0, 3.83, .4, size=20, col=VOLT, bold=True, align="center"); d.text(b, .7 + i * 4.05, 6.4, 3.83, .4, size=15, align="center")
    d.foot(("Screen design with demo data.", "עיצוב מסך עם נתוני הדגמה."))
    # 6 the app
    d.slide(("Walk through one evening: lights out, race, win, come back faster. These are design screens with demo data; the app is not in the stores.", "לספר ערב אחד: יוצאים לדרך, מתחרים, מנצחים, חוזרים מהירים יותר. אלה מסכי עיצוב עם נתוני הדגמה. האפליקציה עוד לא בחנויות."))
    d.title(("A whole racing career *in your pocket*", "קריירת מירוצים שלמה *בכיס*"))
    for i, (n, a, b) in enumerate((("home", ("Get the call", "מקבלים קריאה"), ("Your car and your countdown", "הרכב שלך והספירה לאחור")), ("live", ("Race live", "מתחרים בזמן אמת"), ("Every gap, every second", "כל פער, כל שנייה")), ("win", ("Win and share", "מנצחים ומשתפים"), ("The clip is ready to post", "הסרטון מוכן לפרסום")), ("quali", ("Come back faster", "חוזרים מהירים יותר"), ("Your progress to the next tier", "ההתקדמות לדרגה הבאה")))):
        x = .7 + i * 3.09; d.text(a, x, 1.4, 2.66, .4, size=20, col=VOLT, bold=True, align="center"); d.text(b, x, 1.8, 2.66, .4, size=14, col=MUTE, align="center"); d.phone(n, x - .06, 2.2, 2.78, a, keep=.85)
    d.foot(("Screen design with demo data. The league site and simulator are live at vexar-racing.com.", "עיצוב מסכים עם נתוני הדגמה. אתר הליגה והסימולטור באוויר: vexar-racing.com"))
    # 7 shell: in the VEXAR livery of the 2026 set (owner, 2026-12-29); legal status of the body: CLAUDE.md
    d.slide(("Let the picture work. Then give the four numbers.", "לתת לתמונה לעבוד. ואז ארבעת המספרים."))
    d.pic(CAR + "01_car_hero.jpg", 4.0, 1.45, 9.333, 5.25, ("The VEXAR S-43 with its rally body in VEXAR blue", "ה-VEXAR S-43 עם חופת הראלי בכחול של VEXAR"), shade=(("text", .85),))
    d.title(("It looks fast *standing still*", "נראה מהיר גם *כשהוא עומד*"))
    for i, (a, b) in enumerate(((("4.1 in", "10.5 ס\"מ"), ("long, fits in your palm", "אורך. נכנס לכף היד")), (("1:43", "1:43"), ("the classic collector scale", "קנה המידה הקלאסי של האספנים")), (("0.36 oz", "10.2 גרם"), ("body weight, calculated", "משקל החופה, מחושב")), (("121 mph", "194 קמ\"ש"), ("to scale: planned main-class limit", "לפי קנה המידה: התקרה המתוכננת בקטגוריה הראשית")))): d.stat(a, b, .7, 1.5 + i * 1.33, 3.2, size=32)
    d.foot()
    # 5 chassis
    d.slide(("Current chassis, version 4.6. Everything here is our own design.", "השאסי הנוכחי, גרסה 4.6. הכול כאן תכנון שלנו."))
    d.pic("01_chassis/01_chassis_hero.jpg", 3.6, .75, W - 3.6, 5.95, ("The S-43 chassis", "השאסי של ה-S-43"), shade=(("text", 1.0, 200), ("top", 1.0, 205), ("bottom", 1.0, 205)))
    d.title(("Under the skin:\n*a race car*, not a toy", "מתחת לחופה:\n*מכונת מירוץ*, לא צעצוע"), w=7.4, h=1.5)
    for i, a in enumerate((("Camera about 1 inch above the road. The speed hits you.", "מצלמה 2.5 ס\"מ מעל הכביש. המהירות מרגישה אמיתית."), ("Metal base plate, steering up front, motor in the back.", "פלטת בסיס ממתכת, היגוי מלפנים, מנוע מאחור."), ("Every gram fought for. Every part has a job.", "נלחמנו על כל גרם. לכל חלק יש תפקיד."))):
        d.text(a, .7, 3.9 + i * .95, 3.7, .75, size=17, bold=i == 2)
    d.foot()
    # 6 fairness
    d.slide(("AEQUITAS is the league's name for equal cars. Cars, batteries and tires come from the organizer.", "AEQUITAS הוא השם של הליגה לשוויון בין הרכבים. הרכב, הסוללה והצמיגים מגיעים מהמארגן."))
    d.title(("Money can't buy the win. *Only driving can*", "ניצחון לא קונים בכסף. *רק בנהיגה*"))
    for n, x, w, z in (("03_chassis_top", .7, 2.83, 1.25), ("02_chassis_side", 3.73, 5.87, 1.0), ("04_chassis_rear", 9.8, 2.83, 1.1)): d.pic(f"01_chassis/{n}.jpg", x, 1.8, w, 2.5, ("S-43 chassis, another view", "שאסי S-43, מבט נוסף"), zoom=z)
    for i, (a, b) in enumerate(((("Same car", "אותו רכב"), ("Every driver races an identical S-43. No tuning, no upgrades.", "כל נהג מתחרה ב-S-43 זהה. בלי כיוונים ובלי שדרוגים.")), (("Drawn by lot", "בהגרלה"), ("Before every heat, luck picks your car. Skill does the rest.", "לפני כל מקצה, ההגרלה בוחרת רכב. היכולת עושה את השאר.")), (("Open to anyone", "פתוח לכולם"), ("Age, budget and zip code stop mattering when the lights go out.", "כשהאורות כבים, זה כבר לא משנה מאיפה באתם וכמה כסף יש לכם.")))):
        d.text(a, .7 + i * 4.05, 4.75, 3.75, .45, size=22, col=VOLT, bold=True); d.text(b, .7 + i * 4.05, 5.25, 3.75, 1.2, size=16)
    d.foot()
    # 7 track
    d.slide(("The track design was locked on December 25, 2026. Lap length and size come from the model; it is not built yet.", "תכנון המסלול ננעל ב-25.12.2026. המידות מהמודל. המסלול עוד לא נבנה."))
    d.pic("03_track/01_track_overview.jpg", 0, 1.55, W, 3.75, ("The whole VEXAR Summit track", "כל מסלול VEXAR Summit"), mirror=False); d.title(("VEXAR Summit. *Three floors, one peak*", "VEXAR Summit. *שלוש קומות סביב הר*"))
    for i, (a, b) in enumerate(((("125 ft", "38 מטר"), ("per lap", "להקפה")), (("20 × 8 ft", "6 × 2.5 מטר"), ("the whole footprint: any mall, arena or lobby", "כל השטח. מתאים לקניון, לאולם או ללובי")), (("3 floors", "3 קומות"), ("a climb around the mountain and two tunnels", "טיפוס סביב ההר ושתי מנהרות")), (("~34 sec", "כ-34 שניות"), ("a main-class lap, simulated", "הקפה בקטגוריה הראשית, בסימולציה")))): d.stat(a, b, .7 + i * 3.05, 5.5, 2.8, size=32)
    d.foot()
    # 8 two worlds
    d.slide(("About 21 of the 125 feet are rally road.", "כ-6.5 מתוך 38 המטרים הם דרך ראלי."))
    d.pic("03_track/04_desert_loop.jpg", 0, 0, W / 2 - .04, HH, ("The desert half", "חצי המדבר"), focus=(.67, .5), shade=(("top", .97, 60), ("bottom", .95, 70)), mirror=False); d.pic("03_track/05_city_flyover.jpg", W / 2 + .04, 0, W / 2 - .04, HH, ("The city half", "חצי העיר"), shade=(("top", .97, 60), ("bottom", .95, 70)), mirror=False)
    d.title(("Night city. Open desert. *Same lap*", "עיר בלילה. מדבר פתוח. *באותה הקפה*"))
    des, city = (("Rally road", "דרך ראלי"), ("Rolling crests and rock walls. Hold your nerve.", "גבשושיות וקירות סלע. לא מורידים את הרגל.")), (("Street circuit", "מסלול עירוני"), ("Three floors, lit towers, asphalt. Hold your line.", "שלוש קומות, מגדלים מוארים ואספלט. שומרים על הקו."))
    for x, (a, b) in ((.7, city if d.he else des), (7.3, des if d.he else city)): d.text(a, x, 5.55, 5.3, .45, size=24, col=VOLT, bold=True); d.text(b, x, 6.05, 5.3, .7, size=16)
    d.foot()
    # 9 pathway
    d.slide(("Simulator, qualifying, monthly league, regional championship, world final. Planned structure, rules version 0.5.", "סימולטור, מוקדמות, ליגה חודשית, אליפות אזורית, גמר עולמי. מבנה מתוכנן, תקנון 0.5."))
    d.title(("From your phone to the *World Final*", "מהסלולרי ועד *הגמר העולמי*"))
    st = (("03_track/11_driver_view_desert.jpg", ("Simulator", "סימולטור"), ("10 clean laps in a row open the gate", "10 הקפות נקיות ברצף פותחות את השער"), 1.7), ("03_track/06_car_on_track.jpg", ("Qualifying", "מוקדמות"), ("Real car. Your best 5 laps set your level", "רכב אמיתי. 5 ההקפות הטובות קובעות את הדרגה"), 1.3), ("03_track/03_start_grid.jpg", ("Monthly league", "ליגה חודשית"), ("Six cars, one start line. Points at stake", "שישה רכבים, קו זינוק אחד. נקודות על הכף"), 1.35), ("03_track/13_boulevard.jpg", ("Regional championship", "אליפות אזורית"), ("The top 16 in each tier go head to head", "16 הטובים בכל דרגה נפגשים"), 1.3), ("03_track/14_mountain.jpg", ("World Final", "גמר עולמי"), ("Regional champions. One title per tier", "אלופי האזורים. תואר אחד בכל דרגה"), 1.0))
    for i, (n, a, b, z) in enumerate(st):
        x = .7 + i * 2.42; y = 2.75 - i * .24; d.pic(n, x, y, 2.24, 2.3, a, focus=(.66, .62) if "driver_view" in n else (.42, .5) if "light_tunnel" in n else (.5, .5), zoom=z); d.text(str(i + 1), x, y + 2.42, .45, .5, size=28, col=VOLT, bold=True); d.text(a, x + .45, y + 2.46, 1.79, .72, size=16, bold=True, anchor=MSO_ANCHOR.TOP); d.text(b, x, y + 3.12, 2.2, .85, size=14, col=MUTE)
    d.foot(("Planned format.", "מבנה מתוכנן."))
    # 10 tiers
    d.slide(("Prices are planned. Payments are not open yet and wait for legal review.", "המחירים מתוכננים. התשלומים עוד לא פתוחים וממתינים לבדיקה משפטית."))
    d.title(("Three tiers. *A champion in each one*", "שלוש דרגות. *אלוף בכל אחת*"))
    for i, (n, pr, sub, li) in enumerate(((("Amateur", "חובבן"), "$19", ("Your first grid", "הזינוק הראשון שלכם"), ("Amateur league season\n10 simulator hours a month\n1 qualifying session a month", "עונה בליגת החובבנים\n10 שעות סימולטור בחודש\nמוקדמות אחת בחודש")), (("Pro", "מקצוען"), "$34", ("You came to win", "באתם לנצח"), ("Pro league season\nUnlimited simulator\nLap and video analysis\n1 track hour a month", "עונה בליגת המקצוענים\nסימולטור ללא הגבלה\nניתוח הקפות ווידאו\nשעת מסלול בחודש")), (("Elite", "עלית"), "$219", ("The names people follow", "השמות שכולם עוקבים אחריהם"), ("Elite league season\n8 track hours a month\nPersonal coach and telemetry\nPriority on camera", "עונה בליגת העלית\n8 שעות מסלול בחודש\nמאמן אישי ונתוני נהיגה\nעדיפות במצלמות")))):
        x = .7 + i * 4.05; d.box(x, 1.75, 3.83, 4.45, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=(None, BLUE, VOLT)[i]); d.text(n, x + .3, 1.98, 3.2, .5, size=24, bold=True); d.text(sub, x + .3, 2.48, 3.2, .35, size=14, col=MUTE); d.text(pr, x + .3, 2.92, 1.9, .8, size=44, col=VOLT, bold=True); d.text(("a month", "לחודש"), x + 2.05, 3.3, 1.5, .35, size=14, col=MUTE); d.text(li, x + .3, 4.0, 3.25, 2.0, size=15, after=6)
    d.text(("Just want to drive? A full track hour for $9.90, split any way you like. It never expires.", "רק רוצים לנהוג? שעת מסלול ב-$9.90, מתחלקת איך שרוצים. בלי תאריך תפוגה."), .7, 6.4, 11.9, .4, size=16, bold=True); d.foot(("Planned prices. Sign-ups are not open yet.", "מחירים מתוכננים. ההרשמה עוד לא פתוחה."))
    # 11 broadcast
    d.slide(("Ten cameras around the track plus one in the drivers' room. Every car streams too. Planned coverage, tested in the 3D model.", "עשר מצלמות סביב המסלול ואחת בחדר הנהגים. גם כל רכב משדר. הכיסוי מתוכנן ונבדק במודל."))
    d.pic("03_track/08_broadcast_camera_ramps.jpg", *full, ("View from the broadcast camera at the mountain", "מבט ממצלמת השידור שליד ההר"), shade=(("top", .98, 62), ("bottom", .95, 80)), mirror=False); d.title(("Built for *the screen* from day one", "נבנה בשביל *המסך* מהיום הראשון"))
    for i, (a, b) in enumerate((("10", ("cameras around the track", "מצלמות סביב המסלול")), (("Every car", "כל רכב"), ("is an onboard camera", "הוא גם מצלמה")), (("5 min", "5 דקות"), ("per heat: made for short video", "למקצה. נולד לסרטונים קצרים")))): d.stat(a, b, .7 + i * 4.05, 5.4, 3.7, size=40)
    d.foot(("Planned coverage.", "כיסוי מתוכנן."))
    # 12 sponsors
    d.slide(("Logos are added to the video only; the real boards stay grey. The engine for standing boards works on pictures from the model, not yet on a real camera. Shares of frame are calculated in the 3D model.", "הלוגו מתווסף לווידאו בלבד, והשלט האמיתי נשאר אפור. המנוע לשלטים עומדים עובד על תמונות מהמודל, ועוד לא על מצלמה אמיתית. חלק הפריים חושב במודל."))
    d.title(("Your name, *right where the race is won*", "השם שלכם, *במקום שבו המירוץ מוכרע*"))
    d.pic("04_sponsors/08_gate_real_board.jpg", .7, 1.7, 3.6, 2.45, ("The real board: plain grey", "השלט האמיתי: אפור"), focus=(.4, .5), zoom=1.1); d.text(("In the room: a clean set", "באולם: שלט נקי"), .7, 4.22, 3.6, .3, size=13, col=MUTE)
    d.pic("04_sponsors/07_gate_with_logo.jpg", 4.6, 1.7, 8.03, 3.3, ("What viewers see: the sponsor's logo on the start gate", "מה שהצופים רואים: לוגו הספונסר על שער הזינוק"), focus=(.4, .45), zoom=1.15); d.text(("On screen: your brand", "על המסך: המותג שלכם"), 4.6, 5.07, 8.0, .3, size=13, col=VOLT, bold=True)
    for i, (a, b) in enumerate(((("1 title partner", "ספונסר ראשי אחד"), ("Track name, start gate, hood and doors", "שם המסלול, שער הזינוק, מכסה המנוע והדלתות")), (("7 partners", "7 ספונסרים"), ("A place on screen and a place on every car", "מקום על המסך ומקום על כל רכב")), (("New race, new campaign", "מירוץ חדש, קמפיין חדש"), ("Logos live in the video, so they can change between races", "הלוגו נמצא בווידאו, ולכן אפשר להחליף אותו בין מירוצים")))): d.text(a, .7 + i * 4.05, 5.6, 3.8, .4, size=20, col=VOLT, bold=True); d.text(b, .7 + i * 4.05, 6.03, 3.8, .75, size=14)
    d.foot()
    # 13 hood
    d.slide(("The hood ad is the only ad the driver sees while racing. It sits on the part of the picture the car body hides anyway, so it never covers the road.", "מכסה המנוע הוא הפרסום היחיד שהנהג רואה בזמן מירוץ. הוא יושב על חלק התמונה שהרכב ממילא מסתיר, ולכן לא מכסה את הכביש."))
    d.phone("drive_ad", 4.5, 1.75, 8.35, ("Driving screen with the title partner on the hood", "מסך הנהיגה עם הספונסר הראשי על מכסה המנוע")); d.title(("One logo rides *every lap*", "לוגו אחד נוסע *בכל הקפה*"))
    d.text(("Drivers can't skip it.\nThey can't scroll past it.\nThey are holding it.", "אי אפשר לדלג עליו.\nאי אפשר לגלול הלאה.\nהוא אצלם בידיים."), .7, 1.9, 3.6, 2.2, size=22, bold=True, after=8); d.text(("The hood is the only ad a driver sees during a race. It never covers the road, and it belongs to one partner.", "מכסה המנוע הוא הפרסום היחיד שהנהג רואה במירוץ. הוא לא מסתיר את הכביש, והוא שייך לספונסר אחד."), .7, 4.35, 3.6, 2.2, size=16, col=MUTE); d.foot()
    # 14 the livery set
    d.slide(("Eight designs for eight places. The sponsor names are examples, not signed partners. The printed shell is plain white today; the designs are renders.", "שמונה עיצובים לשמונה מקומות. שמות הספונסרים הם דוגמאות, לא שותפים חתומים. החופה המודפסת לבנה היום, והעיצובים הם הדמיות."))
    d.title(("Eight cars. *One can be yours*", "שמונה רכבים. *אחד יכול להיות שלכם*"))
    d.pic("02_car/05_livery_set.jpg", .7, 1.6, 11.93, 3.33, ("The eight car designs of 2026, numbers 2 to 9", "שמונת עיצובי הרכבים של 2026, מספרים 2 עד 9"), mirror=False)
    for i, (a, b) in enumerate(((("Your colors, our car", "הצבעים שלכם, הרכב שלנו"), ("A full design in your brand's colors, down to the wheels.", "עיצוב מלא בצבעי המותג, עד החישוקים.")), (("Seen from every side", "רואים מכל כיוון"), ("Name and number on the doors, hood, roof, front and rear.", "שם ומספר על הדלתות, מכסה המנוע, הגג, החזית והאחור.")), (("Number 1 is earned", "את מספר 1 מרוויחים"), ("Cars start at 2. Only the year's champion drives number 1.", "המספרים מתחילים ב-2. רק אלוף השנה נוהג עם מספר 1.")))): d.text(a, .7 + i * 4.05, 5.25, 3.8, .4, size=20, col=VOLT, bold=True); d.text(b, .7 + i * 4.05, 5.7, 3.8, .8, size=15)
    d.foot(("Sponsor names are examples.", "שמות הספונסרים הם דוגמאות."))
    # 15 expansion
    d.slide(("Franchise sales start only after the first track in Israel shows real revenue. The 310-mile radius keeps the video delay low. Terms need legal review in each country.", "זכיינות נמכרת רק אחרי שהמסלול הראשון בישראל מראה הכנסות. הרדיוס של 500 ק\"מ שומר על השהיה נמוכה. התנאים דורשים בדיקה משפטית בכל מדינה."))
    d.title(("One track proves it. *A network owns it*", "מסלול אחד מוכיח. *רשת כובשת*"))
    for i, (n, a, b, z) in enumerate((("03_track/03_start_grid.jpg", ("Israel: the flagship", "ישראל: מסלול הדגל"), ("The first track, the first season, the first champions. We prove the show and the numbers here.", "המסלול הראשון, העונה הראשונה, האלופים הראשונים. כאן מוכיחים את המופע ואת המספרים."), 1.2), ("03_track/05_city_flyover.jpg", ("Local track partners", "זכייני מסלול"), ("Operators abroad run a VEXAR track with a protected area of about 310 miles.", "מפעילים בחו\"ל מנהלים מסלול VEXAR, עם אזור מוגן של כ-500 ק\"מ."), 1.0), ("03_track/14_mountain.jpg", ("Country partners", "שותפי מדינה"), ("One group opens a whole country: three tracks or more within five years.", "קבוצה אחת פותחת מדינה שלמה: שלושה מסלולים ומעלה בתוך חמש שנים."), 1.0))):
        x = .7 + i * 4.05; d.pic(n, x, 1.7, 3.83, 2.2, a, zoom=z); d.text(str(i + 1), x, 4.02, .5, .6, size=32, col=VOLT, bold=True); d.text(a, x + .5, 4.1, 3.3, .45, size=20, bold=True); d.text(b, x, 4.68, 3.75, 1.1, size=15, col=MUTE)
    d.box(.7, 5.95, 11.93, .85, shape=MSO_SHAPE.ROUNDED_RECTANGLE); d.text(("One car. One rulebook. One world ranking. A win in Tel Aviv counts the same everywhere.", "רכב אחד. תקנון אחד. דירוג עולמי אחד. ניצחון בתל אביב שווה אותו דבר בכל מקום."), 1.0, 5.95, 11.3, .85, size=18, bold=True, anchor=MSO_ANCHOR.MIDDLE); d.foot(("Planned rollout.", "תוכנית הרחבה."))
    # 15 revenue
    d.slide(("The planned revenue lines. No revenue yet.", "מקורות ההכנסה המתוכננים. אין עדיין הכנסות."))
    d.title(("One race. *Five ways to earn*", "מירוץ אחד. *חמישה מקורות הכנסה*"))
    for i, (n, a, b, z) in enumerate((("03_track/07_rally_road.jpg", ("Memberships", "מנויים"), ("Monthly plans in three tiers", "מנוי חודשי בשלוש דרגות"), 1.1), ("04_sponsors/07_gate_with_logo.jpg", ("Sponsorship", "חסויות"), ("1 title partner and 7 partners", "ספונסר ראשי אחד ו-7 משניים"), 1.5), ("03_track/10_driver_view_city.jpg", ("Track time", "זמן מסלול"), ("Pay-per-hour driving and events", "נהיגה לפי שעה ואירועים"), 1.7), ("03_track/15_light_tunnel.jpg", ("Track partners", "זכיינים"), ("Entry fee, royalties and technology", "דמי כניסה, תמלוגים וטכנולוגיה"), 1.0), (CAR + "01_car_hero.jpg", ("Home car", "רכב ביתי"), ("Own one. Practice. Then come race", "קונים, מתאמנים ובאים להתחרות"), 1.15))):
        x = .7 + i * 2.42; d.pic(n, x, 1.8, 2.24, 2.9, a, focus=(.66, .62) if "driver_view" in n else (.42, .5) if "light_tunnel" in n else (.5, .5), zoom=z); d.text(a, x, 4.9, 2.24, .4, size=19, col=VOLT, bold=True); d.text(b, x, 5.35, 2.2, .95, size=15)
    d.foot(("Planned model. No revenue yet.", "מודל מתוכנן. אין עדיין הכנסות."))
    # 16 status
    d.slide(("No complete car has been printed or driven yet. The 111 ms figure was measured on December 13, 2026, with the car's controller and camera and an iPhone.", "רכב שלם עוד לא הודפס ולא נסע. ה-111 אלפיות נמדדו ב-13.12.2026, עם הבקר והמצלמה של הרכב מול iPhone."))
    d.pic("03_track/06_car_on_track.jpg", 8.6, 0, W - 8.6, HH, ("The S-43 leaving the light tunnel", "ה-S-43 יוצא ממנהרת האור"), focus=(.55, .5), shade=(("text", 1.0), ("top", .6))); d.title(("The hard thinking is done. *Now we build*", "התכנון מאחורינו. *עכשיו בונים*"))
    for x, w, hd, li, c in ((.7, 4.5, ("Done", "מוכן"), ("Car fully designed and checked on the computer\nTrack design locked: mountain, city and desert\nLive video and control on a phone: 111 ms typical video delay, measured on the car's electronics\nRemote-driving system passed its tests with simulated cars\nLeague site and simulator live at vexar-racing.com", "הרכב מתוכנן במלואו ונבדק במחשב\nתכנון המסלול ננעל: הר, עיר ומדבר\nוידאו חי ושליטה מהטלפון: השהיית וידאו חציונית של 111 אלפיות שנייה, נמדדה על האלקטרוניקה של הרכב\nמערכת הנהיגה מרחוק עברה בדיקות עם רכבים מדומים\nאתר הליגה והסימולטור באוויר: vexar-racing.com"), VOLT), (5.75, 2.75, ("Next, with you", "יחד איתכם"), ("Print and assemble car number one\nBuild the first track\nRun the first live heat\nCrown the first champions", "מדפיסים ומרכיבים את הרכב הראשון\nבונים את המסלול הראשון\nמריצים את המקצה החי הראשון\nמכתירים את האלופים הראשונים"), BLUE)): d.text(hd, x, 1.9, w, .5, size=26, col=c, bold=True); d.text(li, x, 2.6, w, 4.3, size=17, after=14)
    d.foot()
    # close: the ask
    d.slide(("Stop here and ask: which seat is yours? Have the investment amount and the sponsor prices ready; they are not on the slide.", "לעצור כאן ולשאול: איזה מקום שלכם? סכום ההשקעה ומחירי החסויות צריכים להיות מוכנים אצלכם. הם לא על השקף."))
    d.pic(CAR + "02_car_rear.jpg", 7.9, 0, W - 7.9, 2.62, ("The S-43 from behind, already leaving", "ה-S-43 מאחור, כבר יוצא לדרך"), focus=(.5, .5), shade=(("text", 1.0, 130),))
    d.title(("There is only one *first lap*", "הקפה ראשונה יש *רק אחת*"), y=.55, w=8.2, h=.85, size=42); d.text(("A sport where anyone can be an athlete starts here. Three ways to be there when it does:", "כאן מתחיל ספורט שבו כל אדם יכול להיות ספורטאי. שלוש דרכים להיות שם מההתחלה:"), .7, 1.5, 7.4, .9, size=20)
    for i, (h, a, b, c) in enumerate(((("Sponsors", "ספונסרים"), ("1 title seat, 7 partner seats", "מקום ראשי אחד ו-7 משניים"), ("Your name on the first track, the first cars and the first champions. All eight seats are open today.", "השם שלכם על המסלול הראשון, הרכבים הראשונים והאלופים הראשונים. כל שמונת המקומות פנויים היום."), VOLT), (("Investors", "משקיעים"), ("From design to first race", "מהתכנון למירוץ הראשון"), ("Your money builds car number one, the first track and the first live heat. You come in before the first ticket is sold.", "הכסף בונה את הרכב הראשון, את המסלול הראשון ואת המקצה החי הראשון. נכנסים לפני שנמכר הכרטיס הראשון."), BLUE), (("Track operators", "מפעילי מסלולים"), ("20 × 8 ft of floor", "6 × 2.5 מטר של רצפה"), ("Your venue hosts the founding track, then becomes the model for every track that follows.", "המקום שלכם מארח את מסלול הדגל, והופך לדגם לכל מסלול שיבוא אחריו."), None))):
        x = .7 + i * 4.05; d.box(x, 2.75, 3.83, 2.75, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=c); d.text(h, x + .28, 2.95, 3.3, .45, size=24, bold=True, col=VOLT); d.text(a, x + .28, 3.45, 3.3, .4, size=16, bold=True); d.text(b, x + .28, 3.92, 3.3, 1.45, size=15, col=MUTE)
    d.box(.7, 5.8, 11.93, .95, col=VOLT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Call to action"); d.text(("Take your place on the grid", "תפסו מקום על קו הזינוק"), 1.0, 5.86, 11.33, .4, size=20, col=BG, bold=True, align="center", anchor=MSO_ANCHOR.MIDDLE)
    for i, (a, u) in enumerate(((CONTACT["name"], None), ("\u200e" + CONTACT["phone"], "tel:" + CONTACT["phone"].replace(" ", "").replace("-", "")), ("\u200e" + CONTACT["email"], "mailto:" + CONTACT["email"]))):
        q = d.text(a, .95 + i * 3.81, 6.27, 3.81, .4, size=18, col=BG, bold=True, align="center", anchor=MSO_ANCHOR.MIDDLE, name="Contact")
        if u and "[" not in u: q.click_action.hyperlink.address = u; d.foot()
    o = os.path.join(OUT, f"VEXAR_deck_{lang}.pptx"); d.p.save(o); print(o, d.n, "slides", os.path.getsize(o) // 1024, "KB")


for l in sys.argv[1:] or ("en", "he"):
    build(l)
