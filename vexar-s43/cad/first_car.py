"""The order list of car no. 1 (Hebrew): one workbook and one A4 PDF.   <venv python> first_car.py <out dir>
Prices were read in search results on 2026-12-27: no shop page could be opened from here, so stock and shipping to Israel are unchecked and say so."""
import html, pathlib, re, subprocess, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
OUT = pathlib.Path(sys.argv[1]).resolve(); H = pathlib.Path(__file__).resolve().parent; KIT = H.parent / "deck_kit"
F, P, Q = "נמצא", "לבחור", "הצעת מחיר"      # listing seen in a search / type is set, pick a listing / needs a quote
# item, exact spec, needed in the car, packs to buy, what one pack is, USD per pack (None = quote), status, link, note
A = ("שלב 1א: אלקטרוניקה. הכול מאלי אקספרס", [
 ("מחשב ומצלמה", "Seeed XIAO ESP32S3 Sense, עם אנטנה בקופסה", 1, 1, "יחידה", 12.87, F, "https://www.aliexpress.us/item/3256807453551230.html", "לקנות מהחנות של Seeed. יש לך כבר אחד מהבדיקה בטלפון? לדלג"),
 ("מצלמת המפרט", "Seeed OV5640 ל-XIAO ESP32S3 Sense", 1, 1, "יחידה", 6.37, F, "https://www.aliexpress.us/item/3256806812593836.html", "לבחור את זו של Seeed, לא מודול כללי: הכבל שלה מתאים ל-XIAO"),
 ("סרוו לינארי", "AGFRC C1.5CLS PRO, ‏1.5 גרם, מהלך 9 מ\"מ, מחבר JST, גרסת Right", 1, 1, "יחידה", 9.95, F, "https://www.aliexpress.us/item/3256801647384224.html", "דיגיטלי וללא ליבה. נראו מחירים מ-9.95$ עד 18.61$"),
 ("בקר מנוע", "מודול DRV8833, ‏18.5×16", 1, 1, "2 יחידות", 2.48, F, "https://www.aliexpress.us/item/3256807449121705.html", "לשאול את המוכר: שבב DRV8833PWP עם משטח מתכת מתחתיו, לא PW. אחד רזרבי. מוכרים כותבים לפעמים את גודל האריזה, ולכן מודדים כשמגיע"),
 ("מנוע 8520", "Ø8.5×20, ‏3.7V, גל Ø1.0", 1, 1, "8 מנועים", 12.00, P, "https://www.aliexpress.us/item/3256808828854746.html", "חובה גל 1.0, לא 1.2. את מחיר החבילה לא ראיתי: זו הערכה"),
 ("סוללה 1S", "702030, ‏300mAh, ‏25C, עם מעגל הגנה", 1, 3, "יחידה", 4.05, P, "https://www.aliexpress.us/item/3256802488998084.html", "לשאול את המוכר לפני שקונים: יש מעגל הגנה? זרם 4A ומעלה? הגודל עד 31.7×19.9×7.6 כולל המעגל?"),
 ("קבל", "‏220µF, ‏6.3V, טנטלום, מארז B 3528", 1, 1, "10 יחידות", 2.50, P, "https://www.aliexpress.us/item/2251832779546992.html", "המחיר הערכה"),
 ("תקעים 1.25", "MX1.25, זוגות זכר-נקבה עם חוט: 2, 3 ו-4 פינים", 3, 1, "סט", 5.00, P, "https://www.aliexpress.us/item/2255800578916075.html", "לא GH ולא ZH: הם נראים דומה ולא מתחברים. המחיר הערכה"),
 ("לדים אדומים", "0603 עם חוט מולחם, ‏3V, אדום", 6, 2, "5 לדים", 1.09, F, "https://www.aliexpress.us/item/3256803685108983.html", "לבחור 0603 ואדום"),
 ("לדים לבנים", "0603 עם חוט מולחם, ‏3V, לבן", 6, 2, "5 לדים", 1.09, F, "https://www.aliexpress.us/item/3256803685108983.html", "אותה מודעה, לבן"),
 ("חיישן תזמון", "Vishay TSSP77038, ‏38kHz, הלחמה משטחית. קולט את קו האור מעל הזינוק", 1, 1, "חבילה, 2 יחידות ומעלה", 5.69, F, "https://www.aliexpress.us/item/3256812285869618.html", "חובה TSSP ולא TSOP: ‏TSOP מתעוור מאור רציף. למדוד לפני הדפסת המכסה, המקום צויר ל-6.8×3.0×2.5. לבדוק במודעה כמה יחידות במחיר הזה"),
 ("נורית תזמון", "לד אינפרה-אדום 940nm, ‏5 מ\"מ, וטרנזיסטור NPN 2N2222", 0, 1, "ערכה", 3.00, P, "https://www.aliexpress.com/w/wholesale-940nm-5mm-ir-led.html", "לניסוי של רכב אחד. קו האור של המסלול מוזמן רק אחרי שהניסוי עובר. המחיר הערכה"),
 ("נגדים", "1/8W: ‏1 × 47Ω ללדים הקדמיים, ‏1 × 100Ω לאחוריים, ‏2 × 100kΩ למדידת הסוללה", 4, 1, "ערכה", 3.00, P, "https://www.aliexpress.com/w/wholesale-1-8w-resistor-kit.html", "הקישור הוא דף חיפוש. המחיר הערכה"),
 ("חוט שחור", "28AWG לזרם ו-30AWG לאותות, ‏5 מטר מכל אחד", 1, 2, "גליל", 4.00, P, "https://www.aliexpress.us/item/3256804720067942.html", "קוטר חיצוני עד 0.66 ו-0.50. המחיר הערכה")])
B = ("שלב 1ב: תמסורת, מיסבים וצירים. הכול מוצרי מדף, בלי חרט", [
 ("גלגל תולעת", "M0.3, ‏20 שיניים, דלרין, קדח 2.0, רוחב 2.0", 1, 2, "יחידה", 3.80, F, "http://pojezdy.eu/eshop/lang-en/width-2-mm/495-worm-gear-20t-2-0-2-0-modul-0-3-mm.html", "חלק מכני. לא נמצא מתאים באלי אקספרס. 79 קורונות צ'כיות"),
 ("תולעת", "M0.3, התחלה אחת, פליז, ‏Ø4×4, קדח 1.5", 1, 2, "יחידה", 3.30, F, "https://pojezdy.eu/en/96-m03-worm-gears", "69 קורונות. מאותה חנות כמו הגלגל, כדי שישתלבו"),
 ("צינור פליז", "‏1.5 חיצוני, ‏1.0 פנימי", 1, 1, "סט", 4.00, P, "https://www.aliexpress.us/item/3256812653328935.html", "צינור אחד לכל התותבים ולשרוול התולעת. חותכים בסכין. המחיר הערכה"),
 ("ציר פלדה", "Ø2.0 מושחז, אורך 100", 3, 2, "יחידה", 1.50, P, "https://www.aliexpress.us/item/3256808032571507.html", "סרן אחורי ושני צירים קדמיים. המחיר הערכה"),
 ("פין Ø1×8", "פין פלדה מוקשה", 2, 1, "שקית", 2.00, P, "https://www.aliexpress.com/i/3256803957537916.html", "ציר ההיגוי, מוכן במידה. המחיר הערכה"),
 ("משושה פליז", "עמודון M2×3, נקבה-נקבה, מפתח 4", 2, 1, "שקית", 2.00, P, "https://www.aliexpress.us/item/2251832718469363.html", "רכזת אחורית. מקצרים בפצירה ל-2.3. לוודא מפתח 4.0. המחיר הערכה"),
 ("מיסבים אחוריים", "MR52ZZ, ‏2×5×2.5", 2, 1, "10 יחידות", 10.99, F, "https://www.fasteddybearings.com/10-units-2x5x2-5-metal-shielded-bearing-mr52-zz/", "חובה עובי 2.5"),
 ("מיסבים קדמיים", "682 פתוח, ‏2×5×1.5", 4, 1, "10 יחידות", 4.52, F, "https://www.aliexpress.com/i/10000304698557.html", "חובה עובי 1.5"),
 ("קפיצים קדמיים", "חוט 0.1, קוטר חיצוני 1.2 עד 1.4, אורך 5 ומעלה", 2, 1, "10 יחידות", 6.89, F, "https://www.ebay.com/itm/226080845452", "חותכים ל-6 כריכות"),
 ("כדור לחץ", "כדור פלדה Ø1.5", 1, 1, "שקית", 3.00, P, "https://simplybearings.co.uk/shop/p35906/1.5mm-Diameter-Grade-100-Hardened-52100-Chrome-Steel-Ball-Bearings/product_info.html", "המחיר הערכה"),
 ("מגנטים", "N52, ‏Ø3×1.5", 4, 1, "100 יחידות", 15.00, F, "https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs", "אפשר גם חבילה קטנה ממוכר אחר"),
 ("צמיגים", "Turbo Racing C90, ‏16×5.3, גומי, מק\"ט 430008 (‏60A). מגיעים על חישוק", 4, 1, "8 גלגלים", 13.65, F, "https://www.aliexpress.com/item/3256813593186329.html", "רק את הגומי לוקחים. לבחור באפשרויות 430008. ראיתי מחיר אחד למודעה, לא לכל אפשרות. מודדים קוטר פנימי ומתקנים את החישוק"),
 ("צמיגים רכים לניסוי", "אותה מודעה, מק\"ט 430007 (‏40A)", 0, 0, "8 גלגלים", 13.65, F, "https://www.aliexpress.com/item/3256813593186329.html", "לא חובה. אוחזים יותר, ולכן קודם מודדים אחיזה: צמיג דביק מדי מפיל את הרכב"),
 ("חוט קפיץ", "Ø0.8", 1, 1, "סט", 4.00, P, "https://www.mcmaster.com/music-wire/", "שני מוטות היגוי. בכל חנות טיסנים. המחיר הערכה")])
C = ("שלב 1ג: בורג אחד, אום אחד, דבקים ויריעות", [
 ("בורג M2×5 שקוע", "DIN 965 / GB 819, ‏A2. הבורג היחיד ברכב", 16, 1, "שקית 100", 4.00, P, "https://lcsc.com/product-detail/phillips-recessed-countersunk-machine-screws_AOFENG-GB819-M2-0-4X5-304-A2-70-B_C5138760.html", "המחיר הערכה. הקישור ל-LCSC, החנות של JLC. לא מצאתי מודעה מדויקת באלי אקספרס"),
 ("אום דק M2", "DIN 439, ‏A2, מפתח 4, גובה 1.2. האום היחיד ברכב", 6, 1, "שקית", 3.00, P, "https://www.aliexpress.com/item/33012003529.html", "4 לגלגלים (צובעים בכחול המותג #0088FF), 2 לגשר. המחיר הערכה"),
 ("תבריג ידני", "מצע (die) M2×0.4 עם ידית", 1, 1, "סט", 12.99, F, "https://www.ebay.com/itm/333333535169", "כלי חד-פעמי. עושה את ההברגה בקצות הציר, ביד"),
 ("דבק נעילה", "Loctite 638, ‏10 מ\"ל", 1, 1, "בקבוק", 14.50, F, "https://il.farnell.com/loctite/638/urethane-methacrylate-bottle-grn/dp/4313370", "Farnell ישראל. המחיר לפי Rapid"),
 ("יריעת G10", "שחור, עובי 0.25. מגן הסוללה", 1, 1, "יריעה", 5.00, P, "https://www.aliexpress.com/w/wholesale-fr4-sheet-0.25mm.html", "חלק בטיחות: לא נוסעים בלעדיו. דף חיפוש, המחיר הערכה"),
 ("יריעת סיליקון תרמי", "עובי 0.5", 1, 1, "יריעה", 3.00, P, "https://www.aliexpress.com/w/wholesale-thermal-pad-0.5mm.html", "גם הפד של המנוע וגם 3 הדיסקיות של התא האחורי. דף חיפוש, המחיר הערכה"),
 ("סרטים", "דו-צדדי 0.6, קפטון שחור, ‏UHMW-PE ‏1.0", 1, 1, "סט", 15.00, P, "https://www.mcmaster.com/products/uhmw-polyethylene-tape/", "ה-UHMW מגן על הגחון. עובי 1.0 לא אומת. המחיר הערכה"),
 ("דיסקיות פלדה", "Ø4.4×0.5, פלדה מגנטית, לא נירוסטה", 4, 1, "סט", 4.00, P, "", "מודבקות בחופה מול המגנטים. אפשר לגזור מפח. המחיר הערכה")])
D = ("שלב 2: ייצור ב-JLC. מזמינים רק אחרי מדידת חלקי שלב 1", [
 ("חופה", "MJF PA12S-HP בצבע Grayish White. תיקייה 1", 1, 1, "יחידה", 12.00, Q, "https://jlc3dp.com/capabilities/3d-printing-service/multi-jet-fusion", "ב-PA12-HP הרגיל אין לבן. אם הלבן לא מופיע בהזמנה: אפור, וצובעים. המחיר הערכה"),
 ("הדפסות ניילון שחור", "MJF PA12-HP שחור. תיקייה 2: ‏9 קבצים", 1, 1, "סט", 18.00, Q, "https://jlc3dp.com/3d-printing-quote", "3 יחידות מכל פרק היגוי. המחיר הערכה"),
 ("הדפסות מתכת", "SLM טיטניום TC4. תיקייה 3: גשר קדמי וכלוב מנוע", 2, 1, "סט", None, Q, "https://jlc3dp.com/3d-printing/selective-laser-melting", "ב-JLC כתוב החל מ-8$ לחלק. מעלים את ה-STL. צובעים בכחול אחרי שמגיע"),
 ("חישוקים", "SLM אלומיניום 6061. ‏4 חישוקים. הקובץ ייצא אחרי מדידת הצמיג", 4, 1, "סט", None, Q, "https://jlc3dp.com/help/article/aluminium6061", "לא להזמין עדיין: הקוטר נקבע לפי הצמיג. אין לבן באלומיניום, לכן צובעים ביד. לא צובעים את חור המיסב. את החלונות שבין החישורים צובעים בשחור"),
 ("פלטת השלדה", "JLCCNC, ‏6061-T6, ‏1.6, ‏STEP, אנודייז שחור", 1, 1, "יחידה", None, Q, "https://jlccnc.com/", "חלק שטוח אחד. יש גם DXF לחיתוך לייזר בארץ")])
G = [A, B, C, D]
MEAS = [("צמיג", "16.0 × 5.3, קוטר פנימי בערך 11 עד 12", "קוטר החישוק"), ("מנוע", "Ø8.5 × 20, גל Ø1.0", "התא האחורי, השרוול"), ("סרוו", "21.4 × 15.2 × 6.0, זרוע בגובה 12.0 עם 3 חורים Ø1", "תפס הסרוו ומוט ההיגוי. המידות משרטוט היצרן"), ("בקר מנוע", "18.5 × 16.0, וסדר הפינים", "מדף הבקר והחיווט"), ("תולעת", "Ø4.0 × 4.0, קדח 1.5", "מרחק הצירים 4.7"),
        ("גלגל תולעת", "קדח 2.0, קוטר חיצוני בערך 6.6, רוחב 2.0", "חלל התא האחורי"), ("סוללה, כולל המעגל", "עד 31.7 × 19.9 × 7.6", "הקוקפיט"), ("מיסבים", "2×5×2.5 ו-2×5×1.5", "התא והחישוקים"), ("משושה פליז", "מפתח 4.0, אורך 3.0 לפני הפצירה", "החישוק האחורי"), ("ראש הבורג M2", "קוטר עד 3.8", "השקעים בפלטה")]
HAND = [("סרן אחורי", 1, "ציר Ø2, חותכים ל-44.5. הברגה M2 באורך 5.2 בכל קצה, ומשטח קטן בפצירה מתחת לגלגל התולעת"), ("ציר קדמי", 2, "ציר Ø2, חותכים ל-7.4. הברגה M2 באורך 1.6 בקצה אחד"), ("שרוול תולעת", 1, "צינור פליז 1.5/1.0, חותכים ל-4.0"),
        ("תותב פרק היגוי", 2, "צינור פליז 1.5/1.0, חותכים ל-3.4"), ("תותב גשר", 2, "צינור פליז 1.5/1.0, חותכים ל-1.35"), ("מוט היגוי", 2, "חוט קפיץ Ø0.8, כיפוף Z. מודדים על הרכב"), ("רכזת אחורית", 2, "משושה פליז, פוצרים מ-3.0 ל-2.3"), ("חישוק אלומיניום", 4, "מקדד Ø5 למושב המיסב בקדמיים. מתאימים את המשושה באחוריים"), ("פין זרוע הסרוו", 2, "חוט קפיץ Ø0.8, חותכים ל-3. מחבר את rack_bar לזרוע"), ("מגן סוללה", 1, "גוזרים G10 לפי ה-DXF"), ("דיסקיות סיליקון", 3, "מנקבים Ø4 מהיריעה, חור Ø2.2"), ("נקודות גחון", 6, "מנקבים Ø3 מסרט UHMW")]
DIFF = ["חישוקים מאלומיניום מודפס ופרקי היגוי מניילון, במקום טיטניום. זה גם מפרט המירוץ מגרסה 4.5.", "בלי מדבקות, צביעה והדפסה על הצמיגים. הם לא משפיעים על הנהיגה.", "בלי טבעות הגומי 1.5×0.5 בבולם: לא מצאתי אותן בקטלוג.", "הרכב הראשון הוא אב טיפוס לבדיקה, לא רכב מירוץ מאושר."]
# keep "2×5×1.5" in this order inside Hebrew: every latin/number run becomes a left-to-right isolate
RUN = re.compile(r"[A-Za-z0-9Ø#][A-Za-z0-9Ø×./#°Ωµ_+\- ]*[A-Za-z0-9°Ω]"); iso = lambda s: RUN.sub(lambda m: "\u2066" + m[0] + "\u2069", s.replace("\u200f", "").replace("\u200e", ""))
G = [(iso(t), [(iso(r[0]), iso(r[1]), *r[2:4], iso(r[4]), *r[5:8], iso(r[8])) for r in rows]) for t, rows in G]
MEAS, HAND, DIFF = [tuple(map(iso, m)) for m in MEAS], [(iso(a), n, iso(c)) for a, n, c in HAND], [iso(d) for d in DIFF]
usd = lambda r: None if r[5] is None else r[5] * r[3]
tot = [sum(usd(r) or 0 for r in g[1]) for g in G]; ALL = sum(tot); quotes = [r[0] for g in G for r in g[1] if r[5] is None]


def book():
    w = Workbook(); s = w.active; s.title = "הזמנה"; s.sheet_view.rightToLeft = True; dark = PatternFill("solid", fgColor="0C0E11"); volt = PatternFill("solid", fgColor="E4FF00")
    hd = ["#", "הוזמן", "פריט", "מפרט מדויק", "נדרש ברכב", "כמות לקנייה", "מה בחבילה", "$ לחבילה", "$ סה\"כ", "מצב", "קישור", "הערה"]
    s.append(["VEXAR S-43: הזמנה לרכב הראשון"]); s["A1"].font = Font(bold=True, size=16); s.append(["מחירים מתוצאות חיפוש, 27.12.2026. מלאי ומשלוח לישראל לא נבדקו. בלי משלוח, מכס ומע\"מ."]); s.append([]); n = 0; subs = []
    for t, rows in G:
        s.append([t]); r = s.max_row
        for c in range(1, 13): s.cell(r, c).fill = dark; s.cell(r, c).font = Font(bold=True, color="FFFFFF")
        s.append(hd); a = s.max_row + 1
        for c in range(1, 13): s.cell(a - 1, c).font = Font(bold=True)
        for x in rows:
            n += 1; s.append([n, None, x[0], x[1], x[2], x[3], x[4], x[5], None, x[6], x[7] or None, x[8]]); r = s.max_row; s.cell(r, 9).value = f'=IF(H{r}="","",F{r}*H{r})'
            if x[7]: s.cell(r, 11).hyperlink = x[7]; s.cell(r, 11).value = "פתיחה"; s.cell(r, 11).font = Font(color="0563C1", underline="single")
            for c in (8, 9): s.cell(r, c).number_format = '"$"0.00'
            for c in range(1, 13): s.cell(r, c).alignment = Alignment(vertical="top", wrap_text=True)
        s.append([None] * 7 + ["סיכום", f"=SUM(I{a}:I{s.max_row})"]); r = s.max_row; subs.append(f"I{r}"); s.cell(r, 9).number_format = '"$"0.00'; s.cell(r, 8).font = s.cell(r, 9).font = Font(bold=True); s.append([])
    s.append([None] * 7 + ["סה\"כ", "=" + "+".join(subs)]); r = s.max_row; s.cell(r, 9).number_format = '"$"0.00'
    for c in (8, 9): s.cell(r, c).fill = volt; s.cell(r, c).font = Font(bold=True)
    s.append([None] * 7 + ["לא כולל הצעות מחיר: " + ", ".join(quotes)])
    for c, v in zip(range(1, 13), (5, 8, 20, 46, 9, 9, 12, 10, 10, 11, 10, 60)): s.column_dimensions[L(c)].width = v
    s.freeze_panes = "D4"; s.page_setup.orientation = "landscape"; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr.fitToPage = True
    for t, h, rows in (("מדידה", ["חלק", "מידה בתכנון", "על מה משפיע", "נמדד"], MEAS), ("עבודת יד", ["חלק", "כמות", "מידות (מ\"מ)"], HAND)):
        k = w.create_sheet(t); k.sheet_view.rightToLeft = True; k.append(h); [setattr(c, "font", Font(bold=True)) for c in k[1]]; [k.append(list(x)) for x in rows]
        for c, v in zip("ABCD", (24, 40 if t == "מדידה" else 10, 80 if t == "עבודת יד" else 40, 14)): k.column_dimensions[c].width = v
    w.save(OUT / "VEXAR_first_car_order.xlsx")


def page():
    e = html.escape; n = 0; body = ""
    for i, (t, rows) in enumerate(G):
        body += f'<h2>{e(t)}</h2><table><thead><tr><th>#<th>פריט<th>מפרט<th>ברכב<th>לקנות<th>$<th>מצב</tr></thead><tbody>'
        for x in rows:
            n += 1; nm = f'<a href="{e(x[7])}">{e(x[0])}</a>' if x[7] else e(x[0]); v = usd(x)
            body += f'<tr><td>{n}<td class=i>{nm}<td>{e(x[1])}{f"<p>{e(x[8])}</p>" if x[8] else ""}<td>{x[2]}<td class=q>{x[3]} × {e(x[4])}<td class=m>{"—" if v is None else f"{v:.2f}"}<td>{x[6]}'
        body += f'</tbody></table><p class=sum>סיכום השלב: ${tot[i]:.0f}{" ועוד הצעות מחיר" if i == 3 else ""}</p>'
    tb = lambda h, r: "<table><thead><tr>" + "".join(f"<th>{e(x)}" for x in h) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{e(str(c))}" for c in x) for x in r) + "</tbody></table>"
    css = """@page{size:210mm 297mm;margin:13mm 12mm 14mm}*{box-sizing:border-box;margin:0;padding:0}html{-webkit-print-color-adjust:exact}body{font:400 9pt/1.4 Heebo;color:#15181d;direction:rtl}
.hero{position:relative;height:88mm;border-radius:2mm;background-size:cover;background-position:50% 45%;overflow:hidden}.hero:after{content:"";position:absolute;inset:0;background:linear-gradient(#0C0E1100 45%,#0C0E11f0)}.hero img{position:absolute;top:6mm;right:7mm;width:44mm;z-index:1}
h1{position:absolute;z-index:1;bottom:6mm;right:7mm;color:#fff;font:700 25pt/1.1 Heebo}h2{font:700 12.5pt/1.25 Heebo;margin:7mm 0 2mm;break-after:avoid}.box{display:grid;grid-template-columns:repeat(3,1fr);gap:6mm;margin:5mm 0 1mm}.box b{font:700 17pt/1.2 Heebo;display:block}
ol,ul{margin:2mm 5mm 0 0;padding-right:3mm}li{margin:.8mm 0}table{width:100%;border-collapse:collapse}th{text-align:right;font-weight:600;background:#0C0E11;color:#fff;padding:1.3mm 1.6mm;font-size:8.5pt}td{padding:1.3mm 1.6mm;border-bottom:.2mm solid #d1d5db;vertical-align:top}tr{break-inside:avoid}thead{display:table-header-group}
td p{color:#4b525c;font-size:8pt}.i{font-weight:600;width:30mm}a{color:#0061b8}.q{white-space:nowrap}.m{direction:ltr;text-align:right}.sum{font-weight:700;margin-top:1.5mm;break-before:avoid}.keep{break-inside:avoid}"""
    face = "".join(f"@font-face{{font-family:Heebo;src:url({(KIT/'fonts'/f).as_uri()});font-weight:400 800;unicode-range:{r}}}" for f, r in (("Heebo-400_800-hebrew.woff2", "U+0590-05FF,U+20AA"), ("Heebo-400_800-latin.woff2", "U+0000-00FF,U+2000-206F")))
    t = f'''<!DOCTYPE html><html lang=he dir=rtl><meta charset=utf-8><title>VEXAR S-43: הזמנה לרכב הראשון</title><style>{face}{css}</style>
<div class=hero style="background-image:url({(KIT/'images/02_car/01_car_hero.jpg').as_uri()})"><img src="{(KIT/'images/05_brand/lockup_on_dark.png').as_uri()}"><h1>הזמנה לרכב הראשון</h1></div>
<div class=box><div><b>${sum(tot[:3]):.0f}</b>חלקי מדף, כולל רזרבות (שלב 1)</div><div><b>${tot[3]:.0f}</b>הדפסות פלסטיק, הערכה (שלב 2)</div><div><b>3 הצעות מחיר</b>טיטניום מודפס, חישוקי אלומיניום ופלטת השלדה. לא כלולות בסכום</div></div>
<h2>הסדר שחוסך כסף</h2><ol><li><b>שלב 1:</b> מזמינים את חלקי המדף, ומתחילים מ-1א.</li><li><b>מודדים</b> את מה שהגיע מול טבלת המדידה. אם מידה שונה, מתקנים את הקובץ לפני שמייצרים.</li><li><b>שלב 2:</b> מעלים את הקבצים ל-JLC: הדפסות ופלטה.</li></ol>
<h2>מה לא בדוק</h2><ul><li>המחירים מתוצאות חיפוש ב-27.12.2026. לא הצלחתי לפתוח את דפי המוצר, ולכן לא ראיתי מלאי או משלוח לישראל.</li><li>המחירים בלי משלוח, מכס ומע"מ. מטבעות זרים הומרו בערך.</li><li>JLC הודיעו במרץ 2026 על השעיית משלוחים לחלק מהמזרח התיכון. לבדוק בקופה אם ישראל פתוחה לפני שמעלים קבצים.</li><li>כל חלק מודפס עבר בדיקה אוטומטית מול כללי JLC (דופן, חור, גודל). המילה האחרונה היא של הבדיקה שלהם אחרי ההעלאה.</li><li><b>נמצא</b>: ראיתי מודעה מתאימה בחיפוש. <b>לבחור</b>: המפרט סגור, המודעה עוד לא. <b>הצעת מחיר</b>: המחיר תלוי בספק.</li></ul>
{body}<div class=keep><h2>טבלת מדידה: לפני שמזמינים את שלב 2</h2>{tb(["חלק","מידה בתכנון (מ\"מ)","על מה משפיע","נמדד"],[(*m,"") for m in MEAS])}</div><div class=keep><h2>עבודת יד במקום חרט (מ"מ)</h2>{tb(["חלק","כמות","מה עושים"],HAND)}</div>
<div class=keep><h2>במה הרכב הראשון שונה מרכב המירוץ</h2><ul>{"".join(f"<li>{e(d)}</li>" for d in DIFF)}</ul></div></html>'''
    f = OUT / "VEXAR_first_car_order.html"; f.write_text(t)
    js = "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage();await p.goto(process.argv[1]);await p.evaluate(()=>document.fonts.ready);await p.pdf({path:process.argv[2],preferCSSPageSize:true,printBackground:true});await b.close()})()"
    subprocess.run(["node", "-e", js, f.as_uri(), str(OUT / "VEXAR_first_car_order.pdf")], check=True); f.unlink()


book(); page(); print("lines", sum(len(g[1]) for g in G), "stages $", [round(x, 2) for x in tot], "all", round(ALL, 2), "quotes", quotes)
