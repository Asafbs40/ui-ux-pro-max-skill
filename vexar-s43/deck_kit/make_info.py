"""Builds VEXAR_deck_info.docx (Hebrew first, English under it) for the partner / advertiser deck.   python3 make_info.py
Every number here comes from the repo; the tag says how we know it. Update the text here, never in the docx."""
import os
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__)); BLUE, INK, GREY = RGBColor(0, 0x66, 0xCC), RGBColor(0x0C, 0x0E, 0x11), RGBColor(0x5A, 0x60, 0x68)
D = Document(); s = D.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(1.8)
D.styles["Normal"].font.name = "Arial"; D.styles["Normal"].font.size = Pt(10.5)


def on(el, tag, **kw):
    e = OxmlElement(tag); [e.set(qn("w:" + k), v) for k, v in kw.items()]; el.append(e)


def para(t, he=True, size=10.5, bold=False, col=INK, box=None, after=4, style=None):
    p = (box or D).add_paragraph(style=style) if not (box is not None and not box.paragraphs[0].text and not box.paragraphs[0].runs) else box.paragraphs[0]
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.space_before = Pt(0)
    if he: on(p._p.get_or_add_pPr(), "w:bidi")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT                      # with bidi on, "left" means the start side: right in Hebrew
    r = p.add_run(t); r.bold = bold; r.font.size = Pt(size); r.font.color.rgb = col; r.font.name = "Arial"; pr = r._r.get_or_add_rPr()
    pr.rFonts.set(qn("w:cs"), "Arial")
    if he:
        on(pr, "w:rtl")
        if bold: on(pr, "w:bCs")
        on(pr, "w:szCs", val=str(int(size * 2)))
    return p


def head(he, en):
    p = para(he, size=15, bold=True, col=BLUE, after=0); p.paragraph_format.space_before = Pt(12); p.paragraph_format.keep_with_next = True
    para(en, he=False, size=9.5, col=GREY, after=5).paragraph_format.keep_with_next = True


def table(rows, widths, he=True, header=True):
    t = D.add_table(rows=0, cols=len(widths)); t.style = "Table Grid"; t.autofit = False
    if he: on(t._tbl.tblPr, "w:bidiVisual")
    for i, r in enumerate(rows):
        row = t.add_row(); on(row._tr.get_or_add_trPr(), "w:cantSplit")
        for c, v, w in zip(row.cells, r, widths):
            c.width = Cm(w); h = header and i == 0; para(v, he=he and any("א" <= q <= "ת" for q in v) or he and h, size=9.5, bold=h, box=c, after=1)
            if h: on(c._tc.get_or_add_tcPr(), "w:shd", val="clear", color="auto", fill="E8EEF5")
    D.add_paragraph().paragraph_format.space_after = Pt(2)


D.add_picture(os.path.join(HERE, "images", "03_track", "17_track_whole.jpg"), width=Cm(17))
para("VEXAR: המידע למצגת לשותפים ולמפרסמים", size=20, bold=True, after=0)
para("Facts for the partner and advertiser deck. As of 30 December 2026.", he=False, col=GREY, after=6)
para("המסמך הזה הוא בשבילך. הוא כולל מידע פנימי, ולכן לא שולחים אותו לשותפים.", size=9.5, col=GREY, after=4)
para("כל התמונות הן הדמיות ממודל התלת־ממד. רכב שלם ומסלול עוד לא נבנו. את זה חייבים לכתוב במצגת, והנוסח מוכן בסעיף 7.", bold=True, after=2)
para("All images are renders of the 3D model. No complete car and no track have been built yet.", he=False, col=GREY)

head("1. מה זה VEXAR", "What VEXAR is")
para("VEXAR היא ליגת מירוצים של רכבים זעירים בקנה מידה 1:43. הנהג יושב מול הטלפון ורואה את המסלול ממצלמה שבתוך הרכב. כל הרכבים זהים, כך שהנהג עושה את ההבדל. מתחילים בישראל.")
para("VEXAR is a racing league for 1:43-scale cars. Each driver steers from a phone and sees the track through a camera inside the car. Every car is identical, so the driver makes the difference. It starts in Israel.", he=False, col=GREY)
para("שם המותג: VEXAR Micro Motorsport. השם AEQUITAS הוא עקרון הליגה: רכבים שווים לכולם.")

head("2. הרכב והשאסי: VEXAR S-43", "The car and its chassis")
table([["נתון", "ערך", "איך יודעים"],
       ["קנה מידה", "1:43 לשאסי", "תכנון"],
       ["מידות הרכב עם החופה", "105 × 44 × 32 מ\"מ", "מודל"],
       ["בסיס גלגלים", "61.5 מ\"מ", "מודל"],
       ["מצלמה ומחשב", "OV5640 על XIAO ESP32S3 Sense, Wi-Fi", "נבחר"],
       ["השהיית וידאו", "111 אלפיות שנייה בחציון. 95% מהמדידות היו עד 161", "נמדד 13.12, בקר ומצלמה מול iPhone"],
       ["יעד השהיה מקומית", "55–65 אלפיות שנייה", "הערכה, עוד לא נמדד"],
       ["מהירות בקטגוריה הראשית", "עד 1.25 מטר לשנייה. לפי קנה המידה: כ-194 קמ\"ש", "תקרה מתוכננת, סימולציה"],
       ["זמן נהיגה בסוללה", "8–10 דקות", "הערכה"]], (5, 7.5, 4.5))
para("VEXAR S-43: a 1:43 camera car driven from a phone. Measured so far: 111 ms median video delay (161 ms p95) with an early firmware, controller and camera only. Planned top speed in the main class: 194 VEXAR Speed (1.25 m/s on the track, multiplied by the 1:43 scale).", he=False, col=GREY)

head("3. המסלול: VEXAR Summit", "The track")
table([["נתון", "ערך", "איך יודעים"],
       ["אורך הקפה", "34.2 מטר", "מודל נעול"],
       ["שטח", "שולחן של 6.0 × 2.5 מטר, שלוש קומות (0, 13 ו-26 ס\"מ)", "מודל נעול"],
       ["רוחב הנתיב", "320 מ\"מ, כ-7 רוחבי רכב. בקו הזינוק 500 מ\"מ, 6 רכבים בשורה אחת", "מודל נעול"],
       ["נוף", "מדבר אדום עם קניון ומפל, עיר קטנה בלילה, גשר קשת אדום וגשר תלוי. 44% מההקפה על דרך ראלי, בשלושה קטעים. בלי מנהרות", "מודל נעול"],
       ["זמן הקפה", "כ-31 שניות בקטגוריה הראשית, נהג ממוצע", "סימולציה"],
       ["שידור", "10 מצלמות סביב המסלול, מצלמה בחדר הנהגים ומצלמה בכל רכב", "תכנון"]], (5, 7.5, 4.5))
para("A 34.2 m lap on three floors, on a 6.0 x 2.5 m table: a red desert with a gorge and a waterfall, a small night town, a red arch and a suspension bridge. 44 % of the lap is rally road, in three stages. Planned coverage: 10 fixed cameras, one in the drivers' room and one in every car.", he=False, col=GREY)

head("4. מה מפרסם מקבל", "What an advertiser gets")
para("ההצעה: ספונסר ראשי אחד ו-7 משניים. הלוגואים מתווספים לווידאו בלבד. במסלול עצמו השלטים נשארים אפורים, ולכן אפשר להחליף ספונסר בין מרוץ למרוץ.")
para("One title sponsor and seven secondary sponsors. Logos are added to the video only; the real boards stay plain grey, so a position can change between races.", he=False, col=GREY)
import json      # ../broadcast/visibility.json: scene_black_summit.py, measure
VIS = json.load(open(os.path.join(HERE, "..", "broadcast", "visibility.json")))
def vis(*ids):
    q = sorted(((c, sum(v[i]["frame_pct"] for i in ids if i in v)) for c, v in VIS.items()), key=lambda a: -a[1]); return "; ".join("%s: %.1f%%" % a for a in q[:2] if a[1] >= .1) or "פחות מ-0.1%"
table([["חבילה", "במסלול ועל המסך", "על הרכב", "נראות במצלמות (מחושב)"],
       ["ראשי", "שם המסלול ושער הזינוק", "מכסה מנוע ודלתות. הפרסום היחיד שהנהג רואה בזמן נהיגה", vis("AD1")],
       ["S1", "מעל המפל", "כנף קדמית", vis("AD2")],
       ["S2", "צוק הסלע, צד הקהל", "כנף אחורית", vis("AD3")],
       ["S3", "הגשר האדום", "סף", vis("AD4")],
       ["S4", "שער בקומה 2, כרטיס זמן ביניים", "שפה קדמית", vis("AD5")],
       ["S5", "שער בקומה 3, חזית השולחן משמאל, כרטיס זמן ביניים", "פגוש אחורי", vis("AD6", "AD11")],
       ["S6", "מגדל העיר, חזית השולחן באמצע, פס הזמנים וההקפה המהירה", "עמוד C", vis("AD7", "AD12")],
       ["S7", "שלט המדבר, חזית השולחן מימין, שם הנהג וטבלת התוצאות", "לוח המספר", vis("AD8", "AD13")],
       ["אירוע", "שני שלטים בקיר האחורי, מתחלפים בכל אירוע", "אין", vis("AD9", "AD10")]], (2.2, 5.3, 4.9, 4.6))
para("האחוזים חושבו במודל, ולא נמדדו בשידור. המנוע שמוסיף לוגו לשלט עומד עובד על תמונות מהמודל, ועוד לא נוסה עם מצלמה אמיתית.")
para("Percentages are calculated in the 3D model, not measured on a broadcast. The engine that places logos on standing boards works on pictures from the model and has not been tried with a real camera yet.", he=False, col=GREY)

head("5. מבנה הליגה", "How the league works")
para("סימולטור ← מוקדמות ← ליגה חודשית ← אליפות אזורית ← גמר עולמי. מקצים של 6 רכבים, 5 דקות, והרכבים מחולקים בהגרלה.")
para("Simulator, qualifying, monthly league, regional championship, world final. Heats of 6 cars, five minutes, with cars drawn by lot. The first test sessions run 4 cars.", he=False, col=GREY)
table([["דרגה", "מחיר מתוכנן לחודש", "עיקר ההצעה"],
       ["חובבן / Amateur", "$19", "ליגת החובבנים, 10 שעות סימולטור"],
       ["מקצוען / Pro", "$34", "ליגת המקצוענים, ניתוח הקפות, שעת מסלול"],
       ["עלית / Elite", "$219", "ליגת העלית, 8 שעות מסלול, מאמן אישי"]], (4.5, 4.5, 8))
para("גם שעת אימון בודדת ב-$9.90 מתוכננת. התשלומים עוד לא פעילים, והסימולטור פתוח לכולם באתר vexar-racing.com. ליד כל מחיר לכתוב \"מתוכנן\".")

head("6. איפה הפרויקט עומד", "Where the project stands")
table([["מוכן", "עוד לא"],
       ["מודל מלא של השאסי והחופה, אחרי בדיקות מרווחים ועובי במחשב", "הדפסה, הרכבה ונסיעה ראשונה"],
       ["וידאו ושליטה מהטלפון נמדדו על בקר ומצלמה", "מדידה עם הקושחה החדשה ועם רכב שלם"],
       ["תכנון המסלול, הנוף והמצלמות ננעל", "בניית המסלול, עלות, תאורה ו-Wi-Fi מתחת לקומה העליונה"],
       ["שער הנהיגה מרחוק עבר בדיקה עם רכבים מדומים", "נהיגה מהבית ברכב אמיתי, דרך האינטרנט"],
       ["האפליקציה באוויר ב-vexar-racing.com: ניהול ליגה, סימולטור ועמודי חוק ונגישות", "סבב ראשון, האנגר ראשון ונהגים רשומים"],
       ["מקומות הפרסום מוגדרים", "ספונסר חתום, מחירים ונתוני צפייה"]], (8.5, 8.5))

head("7. נוסחים שחייבים להופיע", "Lines the deck must carry")
for he, en in (("התמונות הן הדמיות מחשב. המוצר בשלב פיתוח, והמפרט עשוי להשתנות.", "Images are computer renders. The product is in development and specifications may change."),
               ("נתוני הנראות והביצועים חושבו או נבדקו בסימולציה, אלא אם כתוב שנמדדו.", "Visibility and performance figures are calculated or simulated unless marked as measured."),
               ("המחירים מתוכננים. ההרשמה למירוצים והתשלומים עוד לא פתוחים.", "Prices are planned. Race entry and payments are not open yet.")):
    para(he, bold=True, after=0); para(en, he=False, col=GREY)

head("8. מה לא לכתוב", "Leave out")
for t in ("פרסים כספיים. הם כבויים עד חוות דעת של עורך דין, ואין להם מימון.",
          "Subaru, ‏Impreza, ‏WRC או כל שם של יצרן.",
          "שמות של ספונסרים. אין ספונסר חתום. GLANCE, ‏LYXO ו-THE BRIDGE היו שמות לדוגמה בלבד.",
          "\"הרכב נוסע\", \"נבדק במסלול\" או השהיה של 55–65 אלפיות שנייה כעובדה.",
          "עלות החלקים (כ-$138 לשאסי ב-100 יחידות). רובה הערכה, והיא מידע פנימי. לתת רק לשותף שמבקש, עם ההסתייגות.",
          "מספרי צופים או חשיפות. אין עדיין נתונים."): para("• " + t, after=2)

head("9. מה חסר, ורק אתה יכול להשלים", "Missing: only you can fill these in")
for t in ("מה מבקשים: השקעה, שותפות תפעולית, חסות או מקום להנגר.", "מחירי חבילות החסות.", "תאריך ומקום של האירוע הראשון.", "מי הצוות, ופרטי קשר.", "קהל היעד במספרים, עם מקור."): para("☐ " + t, after=2)

head("10. התמונות", "Image list")
table([["תיקייה", "מה יש בה", "מותר לשלוח?"],
       ["01_chassis", "השאסי העדכני, v4.6", "כן"],
       ["02_car", "הרכב עם החופה WR-1, ושמונת העיצובים של 2026", "כן, למצגת ולאפליקציה. שמות הספונסרים הם דוגמאות"],
       ["03_track", "המסלול הנעול, מבט הנהג ותוכנית", "כן"],
       ["04_sponsors", "מקומות הפרסום, מכסה המנוע והמצלמות", "כן"],
       ["05_brand", "לוגו, סמל וצבעים", "כן"]], (5.2, 7.3, 4.5))
para("החופה משחזרת מרכב של רכב אמיתי. ב-26.12.2026 נמסר שיש אישור עורך דין, והוא ניתן לגבי האפליקציה. לפני מכירה של חופות מודפסות צריך לוודא שחוות הדעת הכתובה מכסה גם מכירה.")
para("The car body reproduces a real car's design. Attorney clearance was reported on December 26, 2026, for the app. Before selling printed shells, check that the written opinion covers sales. Sponsor names on the cars are examples, not signed partners.", he=False, col=GREY)
para("צבעים: ‎#0C0E11 שחור, ‎#E4FF00 צהוב, ‎#0088FF כחול, ‎#D1D5DB כסף. לא להשתמש בטורקיז ובראש הבז הישנים.")
D.save(os.path.join(HERE, "VEXAR_deck_info.docx"))
