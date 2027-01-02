"""The VEXAR race week: one source for the timetable. Writes WEEK.md; with a folder, also a page to print.
python hangar/week_plan.py [out folder] [folder with show-hangar-m.webp and the Heebo fonts]"""
import base64, html, math, os, sys
RACE, TURN, SLOT = 5, 3, 8          # minutes: driving, turnaround, one slot (references/access.md)
CHARGE, COOL = 60, 10               # minutes. Estimate at 1C: measure on car no. 1
hm = lambda m: f"{m // 60:02d}:{m % 60:02d}"
T0 = lambda m: f"{m // 60}:{m % 60:02d}"

def packs(starts, cars):
    """Cells needed so that every slot starts on full ones, and the most on charge together."""
    ready, sets = [], 0
    for s in starts:
        ready.sort()
        if ready and ready[0] <= s: ready.pop(0)
        else: sets += 1
        ready.append(s + RACE + COOL + CHARGE)
    busy = max(sum(1 for s in starts if s + RACE + COOL <= t < s + RACE + COOL + CHARGE) for t in range(min(starts), max(starts) + 80))
    return math.ceil(sets * cars * 1.1), busy * cars

def friday(start, groups, opening, b1, b2, reserve, close):
    t, rows, slots = start, [], []
    def add(n, title, text):
        nonlocal t
        rows.append([f"{hm(t)}–{hm(t + n)}", title, text]); t += n
    def block(title, text):
        slots.extend(t + i * SLOT for i in range(groups)); add(groups * SLOT, title, text)
    add(opening, "פתיחה", "הצגת הנהגים והכללים, הגרלת רכבים")
    block("מוקדמות", f"{groups} סשנים של 5 דקות. ההקפה הטובה ביותר קובעת את הזינוק")
    add(b1, "הפסקה 1", "ניקוי מסלול, החלטות שופטים, חלוקה לקבוצות")
    block("מקצה 1", f"{groups} מקצים: 4 דקות ועוד הקפה")
    add(b2, "הפסקה 2", "ניקוי, בדיקת רכבים, עדכון טבלאות, קליפ ראשון")
    block("מקצה 2", f"{groups} מקצים בקבוצות חדשות, הגרלת רכבים חדשה")
    add(reserve, "רזרבה", "מקצה שנעצר מתקיים כאן. זמן לערעורים")
    add(close, "הכרזת הפיינליסטים", "אישור שופטים, רשימות הזינוק לגמרים, סגירת שידור")
    return rows, slots

def finals(names, close):
    t, rows, slots = 10, [["0:00–0:10", "פתיחה", "הצגת הפיינליסטים ותקציר שישי"]], []
    for n in names:
        rows.append([f"{T0(t)}–{T0(t + 15)}", n, "הקפת הצגה, 6 דקות ועוד הקפה, אישור שופטים, פודיום קצר"]); slots.append(t); t += 15
    rows.append([f"{T0(t)}–{T0(t + close)}", "סיום", "הענקת תארים, דירוג העונה, תאריך האירוע הבא"])
    return rows, slots, t + close

full, fs = friday(600, 6, 15, 15, 20, 20, 26)
pilot, ps = friday(660, 3, 15, 10, 15, 15, 13)
night, ns, nend = finals(["גמר B חובבן", "גמר A חובבן", "גמר B מקצוען", "גמר A מקצוען", "גמר B עלית", "גמר A עלית"], 20)
pnight, pns, pend = finals(["גמר C (מקומות 9–12)", "גמר B (מקומות 5–8)", "גמר A (מקומות 1–4)"], 15)
openst = [1095 + i * SLOT for i in range((1305 - 1095) // SLOT)]
P = {k: packs(*v) for k, v in dict(full=(fs, 6), pilot=(ps, 4), open6=(openst, 6), open4=(openst, 4)).items()}
seats = len(openst)
assert full[-1][0].endswith("14:00") and nend == 120, (full[-1], nend)
final_min = 6.5
D = []                              # the document: kind, content
h = lambda t: D.append(("h", t)); h3 = lambda t: D.append(("h3", t)); p = lambda t: D.append(("p", t))
ck = lambda *a: D.append(("check", a)); ul = lambda *a: D.append(("ul", a)); tb = lambda head, rows: D.append(("table", head, rows))

h("השבוע במבט אחד")
tb(["יום", "שעות", "מסלול", "מה קורה"], [
    ["ראשון", "18:00–22:00", "סגור", "תחזוקה, ניקוי וכיול"],
    ["שני", "18:00–22:00", "סגור", "תוכן, דוחות ותכנון. הצוות הטכני במנוחה"],
    ["שלישי", "18:00–22:00", "פתוח", "כניסה חופשית, מוקדמות ואימונים. הסימולטור במקביל"],
    ["רביעי", "18:00–22:00", "פתוח", "כמו שלישי"],
    ["חמישי", "18:00–22:00", "פתוח, ואז נעול", "מוקדמות אחרונות, בדיקת השהיה ורכבים, נעילת רשימות"],
    ["שישי", "10:00–14:00", "מירוץ, שידור חי", "מוקדמות האירוע ושני מקצים לכל נהג"],
    ["מוצאי שבת", "שעתיים משעת הפתיחה", "מירוץ, שידור חי", "גמר B וגמר A לכל דרגה"]])
p("**שעת הפתיחה במוצאי שבת (ש):** שעה אחרי צאת השבת, בעיגול למעלה לרבע שעה, ולא לפני 20:00. ההכנות מתחילות רק אחרי צאת השבת. את השעה המדויקת מפרסמים בכל יום ראשון.")
p("זה הלו״ז המלא. מתחילים מאירוע פיילוט אחד בחודש, כמו בפרק הבא, ועולים שלב רק לפי המדדים.")

h("שלב הפיילוט: כך מתחילים")
p("אירוע אחד בחודש, 12 נהגים, 4 רכבים במקצה, קבוצה אחת בלי חלוקה לדרגות. בשבוע של האירוע פועלים כל הימים. בשאר השבועות מספיקים ערב אימונים אחד וערב תחזוקה אחד.")
h3("שישי, פיילוט"); tb(["שעה", "שלב", "פירוט"], pilot)
h3("מוצאי שבת, פיילוט"); tb(["זמן מהפתיחה", "שלב", "פירוט"], pnight)
h3("מתי עולים שלב")
tb(["שלב", "מתכונת", "תנאי מעבר לשלב הבא"], [
    ["1. פיילוט", "אירוע בחודש, 12 נהגים, 4 רכבים", "שני אירועים רצופים שעמדו בכל היעדים בפרק המדדים"],
    ["2. הרחבה", "אירוע כל שבועיים, עד 24 נהגים, 6 רכבים", "מבחן עומס של 6 רכבים עבר בפער של עד 20 אלפיות שנייה, ועוד שני אירועים ביעד"],
    ["3. שבועי", "הלו״ז המלא, 36 נהגים בשלוש דרגות", "לפחות 12 נהגים פעילים בכל דרגה"]])

h("ראשון: תחזוקה וכיול")
ck("**18:00–19:30 רכבים.** מנוע, גלגלים, צמיגים, שלדה, היגוי ומגנטים. חלק שחוק מוחלף. כל רכב מסומן: תקין, או לא למירוץ.",
   "**18:00–19:30 סוללות.** מתח ונפיחות. סוללה נפוחה יוצאת משימוש מיד ונשמרת בשקית מגן.",
   "**19:30–20:30 מסלול.** שאיבת אספלט וקטע ראלי, מעקות, אבני שפה, גשרים ופס הזינוק.",
   "**20:30–21:30 מצלמות, תאורה ורשת.** ניקוי עדשות, זוויות, תאורה. מדידת השהיה ברכב אחד בכל אחד מהערוצים 1, 6 ו־11.",
   "**21:30–22:00 יומן.** תקלות, חלקים שהוחלפו, מלאי חלפים והזמנות.")
h("שני: תוכן ודוחות")
ck("**18:00–19:30 קליפים.** 4–6 סרטונים לאורך מסופ״ש: עקיפות, פוטו־פיניש, מבט מתוך הרכב. רק דברים שקרו, עם מספרים שנמדדו.",
   "**19:30–20:30 כרטיסי נהג.** תוצאות ודירוג מעודכנים. הכרטיס נשלח לנהג באפליקציה, והוא מחליט אם לשתף.",
   "**20:30–21:15 תזמון פרסומים** לשלישי עד שישי. כל פרסום עובר אישור לפני שהוא עולה.",
   "**21:15–22:00 דוח שבועי.** מדדים, צפיות, וזמן הופעה של ספונסרים בשכבת הווידאו, אם יש ספונסר.")
p("**לפני שמפרסמים נהג:** בגיר, רק בהסכמה. קטין, רק שם פרטי ומספר רכב ובאישור הורה. תמונת נהג שנוצרה ב־AI, רק לבגירים ועם סימון.")

h("שלישי ורביעי: מסלול פתוח")
tb(["שעה", "מה קורה על המסלול", "במקביל"], [
    ["18:00–18:15", "הדלקה ובדיקת רכבים", "פתיחת אתגר היום בסימולטור"],
    ["18:15–19:30", "כניסה חופשית לנהגים רשומים, לפי סדר הגעה", "עזרה לנהגים חדשים"],
    ["19:30–21:00", "מוקדמות: שלושה ניסיונות לנהג, ממוצע חמש ההקפות הטובות", "מקצי ראש בראש בסימולטור"],
    ["21:00–21:45", "אימונים לפי הזמנה מראש", "קליפים ואתגר חברים"],
    ["21:45–22:00", "סגירה, טעינה ויומן", "טבלת היום"]])
ul(f"כל סבב הוא 8 דקות: 5 דקות נהיגה ו־3 דקות החלפת סוללה. זה נותן {seats} סבבים בערב: {seats * 4} מקומות עם 4 רכבים, {seats * 6} עם 6.",
   "הסימולטור פותח את הדרך למוקדמות: 10 הקפות נקיות ברצף. הוא לא קובע דרגה ולא מקום זינוק.",
   "מי שהיה קרוב לשיא רואה את הפער שלו ומוזמן לנסות שוב בחינם. אין הצעת תשלום במסך הזה.",
   "בפיילוט הכול בלי תשלום. מכירת מנויים ושעות אימון מתחילה רק אחרי אישור עורך דין ורואה חשבון.")

h("חמישי: בדיקות ונעילה")
ck("**18:00–19:30 מוקדמות אחרונות** (הסבב הראשון ב־18:15).",
   "**19:30–21:20 בדיקת השהיה ואימון.** 6 קבוצות, כ־18 דקות לקבוצה: 5 מדידות לכל נהג עם הטלפון שלו, ואז פעמיים 3 דקות אימון.",
   "**19:30–21:20 בדיקה טכנית** לרכבי האירוע ולשני רכבי הרזרבה: משקל, מרווח גחון, חותמות, קושחה זהה, מצלמה זהה.",
   "**21:20–21:40 נעילת רשימות.** קבוצות, ערוצי רשת, שני נהגים לכל ערוץ.",
   "**21:40–22:00 פרסום באפליקציה** של הקבוצות ושעות ההתייצבות. כל הסוללות נכנסות לטעינה בהשגחה.")
p("**תנאי השתתפות:** השהיה חציונית של עד 60 אלפיות שנייה, תנודה של עד 15, והפרש של עד 20 בין המהיר לאיטי באותו מקצה. מי שלא עומד בזה מקבל סיוע ברשת ובטלפון ומדידה חוזרת בשישי ב־09:15.")

h("שישי: יום המקצים")
h3("הכנה, 08:30–10:00")
ck("**08:30** תאורה, שאיבת מסלול, רשת ורשת גיבוי, שעון ומדידת הקפות.",
   "**09:00** כל הרכבים על המסלול, הקפה לכל אחד. שני רכבי רזרבה מוכנים.",
   "**09:15** מדידות השהיה חוזרות.", "**09:40** בדיקת שידור: תמונה, קול, טבלת זמנים. אין ספונסר? לא מציגים ספונסר.",
   "**09:50** תדריך שופטים. שני שופטים שלא נוהגים באותו מקצה.")
h3("שידור, 10:00–14:00 (36 נהגים, 12 בכל דרגה)"); tb(["שעה", "שלב", "פירוט"], full)
ul("לפני כל מקצה, 60 שניות לרכב: חותמת, סוללה מעל 3.9 וולט, תמונה נקייה, הגה וגז מגיבים, השהיה תקינה.",
   "**מי עולה:** סכום המיקומים בשני המקצים. מקומות 1–6 בכל דרגה לגמר A, מקומות 7–12 לגמר B. בשוויון קובעת ההקפה המהירה.",
   "**14:00–15:00:** פריקת הציוד, טעינה בהשגחה, הכנת הרכבים לגמר. הכול מוכן לפני כניסת השבת.")

h("מוצאי שבת: הגמרים")
p("**הכנה, 45 דקות לפני ש:** מסלול, רשת, שעון, בדיקת 6 רכבים ושני רכבי רזרבה, מדידת השהיה לפיינליסטים.")
tb(["זמן מהפתיחה", "שלב", "פירוט"], night)
ul(f"{len(ns)} גמרים הם כ־{round(len(ns) * final_min)} דקות מירוץ בתוך שעתיים.",
   "הגרלת רכבים לפני כל גמר. מקום הזינוק לפי התוצאות של שישי.",
   "גמר חובבן ראשון, כדי שקטינים יסיימו מוקדם.",
   "ניקוד בגמר A: ‏25, 18, 15, 12, 10, 8. בגמר B: ‏6, 5, 4, 3, 2, 1.",
   "תארים וגביעים בלבד. אין פרס כספי בלי חוות דעת משפטית כתובה.")

h("צוות")
tb(["תפקיד", "ימים", "אחריות"], [
    ["מנהל אירוע", "חמישי, שישי, מוצאי שבת", "לו״ז, החלטות, ערעורים"],
    ["שני שופטים", "שישי, מוצאי שבת", "דגלים ועונשים, כל החלטה עם ראיה"],
    ["טכנאי רכבים", "ראשון, חמישי, שישי, מוצאי שבת", "בדיקות, תיקונים, החלפת רכב"],
    ["טכנאי סוללות ומסלול", "שלישי עד שישי, מוצאי שבת", "טעינה, החלפות, ניקוי, החזרת רכב למסלול"],
    ["מנהל קהילה", "שלישי עד שישי, מוצאי שבת", "נהגים, התייצבות, מדידת השהיה"],
    ["שידור ותוכן", "שני, שישי, מוצאי שבת", "בימוי, טבלאות, קליפים"]])
p("בפיילוט מנהל האירוע יכול לנהל גם את הקהילה, ולכן מספיקים 6 אנשים. לכל תפקיד יש לפחות יום מנוחה מלא בשבוע. את סידור העבודה סביב שבת מאשר עורך דין לפני המשמרת הראשונה.")

h("ציוד לאירוע")
tb(["מה", "פיילוט", "לו״ז מלא"], [
    ["רכבים במקצה, ועוד רזרבה", "4 + 2", "6 + 2"],
    ["סוללות ליום שישי", str(P["pilot"][0]), str(P["full"][0])],
    ["סוללות בטעינה בו־זמנית, שישי", str(P["pilot"][1]), str(P["full"][1])],
    ["סוללות לערב פתוח ברצף מלא", str(P["open4"][0]), str(P["open6"][0])]])
p("החישוב מניח שעת טעינה ועוד 10 דקות קירור, ו־10% רזרבה. זו הערכה. **לפני שקונים סוללות** מודדים על הרכב הראשון את זמן הנהיגה, זמן הטעינה והחום. אם יש פחות סוללות, מרווחים את הסבבים.")

h("כשמשהו משתבש")
tb(["מה קרה", "מה עושים"], [
    ["תמונה מתחת ל־15 בשנייה או השהיה מעל 120 אלפיות, יותר משתי שניות", "צהוב טכני. הנהג חוזר בלי עונש"],
    ["רכב מת לפני הזינוק", "רכב רזרבה, עד 3 דקות. אחר כך המקצה יוצא לדרך והנהג מקבל מקצה ברזרבה"],
    ["הרשת נפלה לכולם", "דגל אדום. מעבר לרשת הגיבוי. המקצה מתחיל מחדש בזמן הרזרבה"],
    ["סוללה חמה, נפוחה או מעשנת", "עוצרים, מרחיקים אנשים, לא נוגעים ביד. אם יש עשן או אש: 102"],
    ["איחור של יותר מ־30 דקות", "מקצרים את ההפסקות. אם לא מספיק, הגמרים נקבעים לפי מוקדמות ומקצה 1"],
    ["השידור נפל והמירוץ תקין", "המירוץ ממשיך, מקליטים ומעלים אחר כך"]])

h("מדדים: ממלאים בכל יום שני")
tb(["מדד", "איך מודדים", "יעד"], [
    ["השהיה", "חציון לכל נהג, והפרש בכל מקצה", "100% מהמקצים בגבולות"],
    ["תפוסת זינוק", "נהגים שזינקו חלקי מקומות", "80% ומעלה"],
    ["השבתה", "דקות עצירה לא מתוכננות חלקי דקות שידור", "עד 5%"],
    ["דיוק בלו״ז", "איחור בזינוק האחרון של שישי", "עד 15 דקות"],
    ["חזרה", "נהגים שנרשמו שוב לאירוע הבא", "50% ומעלה"],
    ["שיתופים", "נהגים ששיתפו כרטיס או קליפ מרצונם", "מודדים, בלי יעד עדיין"],
    ["הכנסה", "מנויים וחסויות", "ריק עד שנפתחת מכירה"]])
p("היעדים הם הצעה לפיילוט. אחרי שני אירועים מעדכנים אותם לפי מה שנמדד.")

TITLE, VISION = "שבוע מירוצים ב־VEXAR", "מירוץ אמיתי, שכל אחד יכול להתחרות בו ולהיות ספורטאי, בנוחות, דרך הטלפון."
here = os.path.dirname(os.path.abspath(__file__))
def md():
    o = [f"# {TITLE}", "", VISION, "", "גרסה 1, ינואר 2027. נוצר מ־`hangar/week_plan.py`: משנים שם, לא כאן.", ""]
    for d in D:
        if d[0] in ("h", "h3"): o += [("## " if d[0] == "h" else "### ") + d[1], ""]
        elif d[0] == "p": o += [d[1], ""]
        elif d[0] in ("ul", "check"): o += [("- [ ] " if d[0] == "check" else "- ") + x for x in d[1]] + [""]
        else: o += ["| " + " | ".join(d[1]) + " |", "|" + "---|" * len(d[1])] + ["| " + " | ".join(r) + " |" for r in d[2]] + [""]
    return "\n".join(o)
open(os.path.join(here, "WEEK.md"), "w").write(md())
print({k: v for k, v in P.items()}, "slots fri", len(fs), "racing min", len(fs) * RACE, "finals", round(len(ns) * final_min), "open seats", seats)
if len(sys.argv) > 2:
    out, A = sys.argv[1:3]
    b = lambda f: base64.b64encode(open(f, "rb").read()).decode()
    def inl(s):
        s = html.escape(s); parts = s.split("**")
        s = "".join(f"<b>{x}</b>" if i % 2 else x for i, x in enumerate(parts))
        import re
        return re.sub(r"(\d{1,2}:\d\d)–(\d{1,2}:\d\d)", r"<bdi dir=ltr class=t>\1–\2</bdi>", s)
    o, open_ = [], False
    for d in D:
        if d[0] == "h":
            o.append(("</section>" if open_ else "") + f"<section><h2>{d[1]}</h2>"); open_ = True
        elif d[0] == "h3": o.append(f"<h3>{inl(d[1])}</h3>")
        elif d[0] == "p": o.append(f"<p>{inl(d[1])}</p>")
        elif d[0] == "ul": o.append("<ul>" + "".join(f"<li>{inl(x)}</li>" for x in d[1]) + "</ul>")
        elif d[0] == "check": o.append("<ul class=check>" + "".join(f"<li><i></i><span>{inl(x)}</span></li>" for x in d[1]) + "</ul>")
        else: o.append(f"<table class=c{len(d[1])}><thead><tr>" + "".join(f"<th>{inl(x)}</th>" for x in d[1]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f'<td data-l="{html.escape(d[1][i])}">{inl(x)}</td>' for i, x in enumerate(r)) + "</tr>" for r in d[2]) + "</tbody></table>")
    css = """*{box-sizing:border-box;min-width:0}body{margin:0;background:#fff;color:#14171b;color-scheme:light;font:16px/1.55 Heebo,Arial,sans-serif;overflow-x:clip}
header{background:#0c0e11;color:#fff}header img{display:block;width:100%;height:clamp(200px,38vw,430px);object-fit:cover}header div{padding:26px 20px 30px}header div,main{max-width:940px;margin:auto}
h1{font-size:clamp(32px,5vw,46px);line-height:1.08;margin:0 0 8px;font-weight:800}header p{margin:0;color:#d1d5db;font-size:18px;max-width:60ch}header small{display:block;margin-top:12px;color:#9aa1ac;font-size:14px}
main{padding:8px 20px 50px}section{padding-top:30px}h2{font-size:25px;line-height:1.2;margin:0 0 12px;font-weight:800}h3{font-size:18px;margin:20px 0 8px}p{margin:0 0 12px;max-width:74ch}
table{width:100%;border-collapse:collapse;margin:0 0 16px;font-size:15px}th{background:#0c0e11;color:#fff;text-align:start;padding:8px 10px;font-weight:600}td{padding:8px 10px;border-bottom:1px solid #d5d9df;vertical-align:top}td:first-child{font-weight:700}.c3 td:first-child,.c3 th:first-child{width:27%}.c4 td:first-child{white-space:nowrap}
.t{white-space:nowrap;font-variant-numeric:tabular-nums}ul{margin:0 0 14px;padding-inline-start:20px}li{margin:0 0 7px}.check{list-style:none;padding:0}.check li{display:flex;gap:11px;padding:7px 0;border-bottom:1px solid #e3e6ea;margin:0}.check i{flex:none;width:17px;height:17px;margin-top:4px;border:1.6px solid #14171b;border-radius:4px}
@media(max-width:600px){thead{display:none}tr{display:block;padding:9px 0;border-bottom:1px solid #d5d9df}td{display:block;border:0;padding:1px 0}td:first-child,.c3 td:first-child{width:auto;font-size:16px}}
@media print{@page{size:A4;margin:13mm 12mm}body{font-size:11.5px}header{margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}header img{height:62mm}header div{padding:12px 16px}h1{font-size:28px}header p{font-size:14px}header small{font-size:11px}main{padding:0;max-width:none}section{padding-top:15px}h2{font-size:18px;margin-bottom:7px;break-after:avoid}h3{font-size:13.5px;margin:10px 0 5px;break-after:avoid}table{font-size:11px;margin-bottom:9px}th{-webkit-print-color-adjust:exact;print-color-adjust:exact}th,td{padding:4.5px 7px}tr,li,table{break-inside:avoid}p{margin-bottom:8px;max-width:none}.check li{padding:4px 0}.check i{width:12px;height:12px;margin-top:3px}li{margin-bottom:4px}}"""
    face = "".join(f"@font-face{{font-family:Heebo;src:url(data:font/woff2;base64,{b(f'{A}/fonts/heebo-{n}-wght-normal.woff2')});font-weight:100 900;unicode-range:{u}}}" for n, u in (("hebrew", "U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F"), ("latin", "U+0000-00FF,U+2000-206F,U+2212")))
    page = f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>{TITLE}</title><meta name="claude:search" content="Weekly operations plan of the VEXAR micro racing league, in Hebrew: a timetable for each day, checklists, staff, equipment, failure steps and weekly measures. A white printable document under a dark header with a concept picture of the hangar."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{face}{css}</style></head><body><header><img alt="ההנגר והמסלול, תמונת קונספט" src="data:image/webp;base64,{b(A + '/img/show-hangar-m.webp')}"><div><h1>{TITLE}</h1><p>{VISION}</p><small>תוכנית עבודה לצוות, גרסה 1, ינואר 2027. התמונה: קונספט.</small></div></header><main>{"".join(o)}</section></main></body></html>'''
    open(out + "/index.html", "w").write(page)
