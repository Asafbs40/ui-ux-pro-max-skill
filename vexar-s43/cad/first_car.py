"""The order list of car no. 1 (Hebrew): one workbook and one A4 PDF.   <venv python> first_car.py <out dir>
Prices were read in search results on 2026-12-26: no shop page could be opened from here, so stock and shipping to Israel are unchecked and say so."""
import html, pathlib, re, subprocess, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
OUT = pathlib.Path(sys.argv[1]).resolve(); H = pathlib.Path(__file__).resolve().parent; KIT = H.parent / "deck_kit"
F, P, Q = "נמצא", "לבחור", "הצעת מחיר"      # listing seen in a search / type is set, pick a listing / needs a quote
# item, exact spec, needed in the car, packs to buy, what one pack is, USD per pack (None = quote), status, link, note
A = ("שלב 1א: להזמין ראשון. אלה הפריטים שחוסמים את כל השאר", [
 ("גלגל תולעת", "M0.3, ‏20 שיניים, דלרין, קדח 2.0, רוחב 2.0", 1, 2, "יחידה", 3.80, F, "http://pojezdy.eu/eshop/lang-en/width-2-mm/495-worm-gear-20t-2-0-2-0-modul-0-3-mm.html", "79 קורונות צ'כיות. אחד רזרבי"),
 ("תולעת", "M0.3, התחלה אחת, פליז, ‏Ø4×4, קדח 1.5", 1, 2, "יחידה", 3.30, F, "https://pojezdy.eu/en/96-m03-worm-gears", "69 קורונות. מאותה חנות כמו הגלגל, כדי שישתלבו"),
 ("מנוע 8520", "Ø8.5×20, ‏3.7V, ‏53,000 סל\"ד, גל Ø1.0", 1, 1, "4 מנועים", 9.99, F, "http://hobbycool.com/8520-8-5x20mm-brushed-coreless-motors", "חובה גל 1.0. יש דגמים עם 1.2, והם לא מתאימים"),
 ("סרוו לינארי", "Spektrum SPMSA2005, ‏1.8 גרם", 1, 1, "יחידה", 22.99, F, "https://horizonhobby.com/product/a2005-ultra-micro-analog-1.8g-linear-aircraft-servo/SPMSA2005.html", "באתר Spektrum נראה גם ב-17.99$"),
 ("מאריך סרוו", "Spektrum SPMA2000, ‏3 אינץ', ‏JST-SHR", 1, 1, "יחידה", 5.99, F, "https://www.spektrumrc.com/product/spektrum-extension-lead-ultra-micro-3/SPMA2000.html", "חותכים אותו ומלחימים צד אחד"),
 ("סוללה 1S", "702030, ‏300mAh, ‏25C, עם מעגל הגנה (PCM), מחבר 1.25", 1, 3, "יחידה", 8.80, F, "https://picclick.de/Lipo-Akku-RC-300mAh-37V-25C-193974925987.html", "לקנות רק אם המוכר מאשר: גודל עד 31.7×19.9×7.6 כולל המעגל, וזרם הגנה 4A לפחות"),
 ("מחשב ומצלמה", "Seeed XIAO ESP32S3 Sense, ‏113991115 (אנטנה בקופסה)", 1, 1, "יחידה", 13.99, F, "https://www.digikey.co.uk/en/products/detail/seeed-technology-co-ltd/113991115/18724504", "יש לך כבר אחד מהבדיקה בטלפון? לדלג"),
 ("מצלמת המפרט", "Seeed OV5640 ל-XIAO, ‏114993115", 1, 1, "יחידה", 14.70, F, "https://thepihut.com/products/seeed-ov5640-camera-for-xiao-esp32s3-sense", "11 ליש\"ט. ב-DigiKey זמן אספקה 4 שבועות. עד שתגיע נוסעים עם המצלמה שבאה על ה-XIAO"),
 ("בקר מנוע", "Pololu ‎#4733 (MP6550)", 1, 2, "יחידה", 5.95, F, "https://www.pololu.com/product/4733", "אחד רזרבי: הוא קטן וקל לשרוף אותו בהלחמה")])
B = ("שלב 1ב: שאר חלקי המדף", [
 ("קבל", "KEMET T520B227M006ATE025, ‏220µF, ‏6.3V, מארז 3528", 1, 2, "יחידה", 1.47, F, "https://findchips.com/search/T520B227M006ATE025", ""),
 ("תקעים 1.25", "MX1.25 / PicoBlade, זוגות זכר-נקבה עם חוט: 2, 3 ו-4 פינים", 3, 1, "ערכה", 10.00, P, "https://adafruit.com/product/4922", "לא GH ולא ZH: הם נראים דומה ולא מתחברים. הקישור הוא דוגמה ל-2 פינים"),
 ("לדים אדומים", "0603 עם חוט מולחם, אדום (EVE L0603)", 2, 1, "20 לדים", 7.99, F, "https://eve-modeler.com/products/l0603-20pcs-pre-wired-smd-0603-led-pre-soldered-micro-litz-wired", ""),
 ("לדים לבנים", "0603 עם חוט מולחם, לבן (EVE T0603)", 2, 1, "20 לדים", 8.00, P, "https://reach.dog/shop/evemodel/products/t0603-20pcs-smd-led-0603-pre-soldered-micro-litz-wired-leads", "המחיר הערכה לפי האדומים"),
 ("נגדים", "ציריים 1/8W: ‏2 × 100kΩ למדידת הסוללה, ‏2 נגדי לד", 4, 1, "ערכה", 5.00, P, "", "ערך נגד הלד לא נקבע במסמכים. להתחיל ב-330Ω לאדום וב-68Ω ללבן, ולבדוק בהירות"),
 ("חוטים", "PTFE שחור ‎28AWG (זרם) + ‏Kynar שחור ‎30AWG (אותות), מטר מכל אחד", 1, 1, "סט", 12.00, P, "", "קוטר חיצוני עד 0.66 ו-0.50"),
 ("מיסבים אחוריים", "MR52ZZ, ‏2×5×2.5", 2, 1, "10 יחידות", 10.99, F, "https://www.fasteddybearings.com/10-units-2x5x2-5-metal-shielded-bearing-mr52-zz/", "חובה עובי 2.5"),
 ("מיסבים קדמיים", "682 פתוח, ‏2×5×1.5", 4, 1, "10 יחידות", 4.52, F, "https://www.aliexpress.com/i/10000304698557.html", "חובה עובי 1.5"),
 ("קפיצים קדמיים", "חוט 0.1, קוטר חיצוני 1.2 עד 1.4, אורך 5 ומעלה (חותכים)", 2, 1, "10 יחידות", 6.89, F, "https://www.ebay.com/itm/226080845452", "בקישור לבחור קוטר 1.2 או 1.4"),
 ("כדור לחץ", "כדור פלדה Ø1.0", 1, 1, "שקית", 5.00, P, "", ""),
 ("מגנטים", "N52, ‏Ø3×1.5", 4, 1, "20 ומעלה", 6.00, P, "https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs", "נראו 100 יחידות ב-15$")])
C = ("שלב 1ג: ברגים, חומרי גלם וכלים", [
 ("בורג אלן M1.4×8", "DIN 912, ‏A2", 2, 10, "יחידה", 0.55, P, "https://accu-components.com/us/metric-cap-head-screws/3774-SSCF-M1-4-5-A2", "הגשר הקדמי. בקישור מופיע אורך 5, ולכן לבחור שם אורך 8"),
 ("בורג אלן M1.4×5", "DIN 912, ‏A2 (SSCF-M1.4-5-A2)", 2, 5, "יחידה", 0.55, F, "https://accu-components.com/us/metric-cap-head-screws/3774-SSCF-M1-4-5-A2", "מכסה הרתמה"),
 ("בורג אלן M1.4×4", "DIN 912, ‏A2 (SSCF-M1.4-4-A2)", 2, 5, "יחידה", 0.53, F, "https://accu-components.com/us/metric-cap-head-screws/3773-SSCF-M1-4-4-A2", "כלוב המנוע"),
 ("בורג שקוע M1.4×4", "DIN 963 או DIN 965", 6, 1, "שקית 100", 10.00, P, "https://uk.rs-online.com/web/p/machine-screws/1795636", "4 רגלי קוקפיט, 2 תפס סרוו. המחיר הערכה"),
 ("בורג שקוע M1.4×3", "DIN 963 או DIN 965", 2, 1, "שקית 100", 10.00, P, "https://uk.rs-online.com/web/p/machine-screws/1795634", "קופסת הריסוק. לשייף את הקצה ל-2.8. המחיר הערכה"),
 ("בורג עגול M1.4×4", "DIN 7985, ‏A2 (SIP-M1.4-4-A2)", 3, 10, "יחידה", 0.55, F, "https://accu-components.com/us/phillips-pan-head-screws/65354-SIP-M1-4-4-A2", "התא האחורי. המחיר הערכה"),
 ("בורג ללא ראש M2×8", "DIN 913, פלדה", 4, 10, "יחידה", 0.30, P, "https://www.mcmaster.com/din-913-set-screws", "עמודי המגנטים. המחיר הערכה"),
 ("אום M2", "DIN 934, פלדה", 4, 10, "יחידה", 0.10, P, "", ""),
 ("אום דק M1.6", "DIN 439 / ‏ISO 4035, ‏A2 (HFN-M1.6-A2)", 4, 10, "יחידה", 0.30, F, "https://accu-components.com/us/hex-jam-nuts/73040-HFN-M1-6-A2", "אומי הגלגלים. המחיר הערכה"),
 ("קידוח ותבריג", "מקדח 1.15 ומברז M1.4×0.3", 1, 1, "סט", 12.00, P, "", "2 חורי הגשר בפלטה וכל חורי הפלסטיק שמקבלים בורג"),
 ("צינוריות פליז", "‏1.5/1.0 (שרוול לתולעת) ו-1.6/1.0 (תותבי פרק)", 3, 1, "סט", 8.00, P, "https://www.aliexpress.us/item/3256812653328935.html", "1.5/1.0 נראה בקישור. את 1.6/1.0 לאשר, או לתת לחרט"),
 ("מוטות", "פלדת כסף Ø1.0 ו-Ø2.0, חוט קפיץ Ø0.8, פליז עגול Ø3.2", 1, 1, "סט", 15.00, P, "", "חומר לעבודת החרט"),
 ("משושה פליז", "Harwin R20-1000402, מפתח 4", 2, 3, "יחידה", 0.50, F, "https://www.digikey.co.uk/en/products/detail/harwin-inc/R20-1000402/3924421", "החרט מקצר ל-3.95 וקודח Ø2. המחיר הערכה"),
 ("דבק נעילה", "Loctite 638, ‏10 מ\"ל", 1, 1, "בקבוק", 14.50, F, "https://il.farnell.com/loctite/638/urethane-methacrylate-bottle-grn/dp/4313370", "Farnell ישראל. המחיר לפי Rapid"),
 ("יריעות", "G10 שחור 0.25 (מגן סוללה), פד תרמי 0.5, סיליקון 0.6, ‏VHB 0.6, קפטון", 1, 1, "סט", 28.00, P, "", "מגן הסוללה הוא חלק בטיחות. לא נוסעים בלעדיו"),
 ("דיסקיות פלדה", "Ø4.4×0.5, פלדה מגנטית (לא נירוסטה)", 4, 1, "סט", 4.00, P, "", "מודבקות בחופה מול המגנטים. אפשר לגזור מפח")])
D = ("שלב 2: ייצור. מזמינים רק אחרי מדידת חלקי שלב 1", [
 ("הדפסות PA12 שחור", "MJF. כל התיקייה print_PA12: ‏13 קבצים, כולל החופה", 1, 1, "סט", 30.00, Q, "https://jlc3dp.com/3d-printing-quote", "להזמין 3 זוגות פרקי היגוי. המחיר הערכה"),
 ("חישוקים", "שרף קשיח, תיקיית print_resin: ‏4 קבצים", 4, 2, "סט", 6.00, Q, "https://jlc3dp.com/3d-printing-quote", "ברכב המירוץ הם טיטניום. שרף מספיק לרכב הראשון. המחיר הערכה"),
 ("צמיגים", "TPU 85A, תיקיית print_TPU: ‏4 קבצים", 4, 2, "סט", 12.00, Q, "https://jlc3dp.com/3d-printing-quote", "המחיר הערכה"),
 ("פלטת השלדה", "6061-T6, ‏1.6, ‏STEP + DXF, אנודייז שחור", 1, 1, "יחידה", None, Q, "https://jlccnc.com/", "לבקש גם מחרטה או חיתוך לייזר בארץ. SendCutSend לא שולחים לישראל"),
 ("גשר קדמי", "CNC 6061-T6, ‏STEP, אנודייז כחול", 1, 1, "יחידה", None, Q, "https://www.pcbway.com/rapid-prototyping/cnc-machining/", "יש קובץ PA12 לבדיקת התאמה לפני שמשלמים על מתכת"),
 ("כלוב מנוע", "CNC 6061-T6, ‏STEP, אנודייז כחול", 1, 1, "יחידה", None, Q, "https://www.pcbway.com/rapid-prototyping/cnc-machining/", "חייב מתכת בנסיעה: הוא מקרר את המנוע"),
 ("עבודת חרט", "לפי טבלת החרט בסוף המסמך", 1, 1, "עבודה", None, Q, "", "חרט מקומי. להביא איתך את המיסבים, המנוע, התולעת והגלגל")])
G = [A, B, C, D]
MEAS = [("מנוע", "Ø8.5 × 20, גל Ø1.0", "התא האחורי, השרוול"), ("סרוו", "16 × 15 × 8.2", "תפס הסרוו"), ("תולעת", "Ø4.0 × 4.0, קדח 1.5", "מרחק הצירים 4.7"), ("גלגל תולעת", "קדח 2.0, קוטר חיצוני בערך 6.6, רוחב 2.0", "חלל התא האחורי"),
        ("סוללה, כולל המעגל", "עד 31.7 × 19.9 × 7.6", "הקוקפיט"), ("בקר מנוע", "15.2 × 12.7", "מדף הבקר"), ("מיסבים", "2×5×2.5 ו-2×5×1.5", "התא והפרקים")]
LATHE = [("סרן אחורי", 1, "פלדת כסף Ø2 × 44.3. שני הקצוות Ø1.6 עם M1.6×0.35, ומשטח D בעומק 0.3"), ("סרן קדמי קצר", 2, "פלדת כסף Ø2 × 7.0. קצה חיצוני Ø1.6 עם M1.6×0.35"), ("קינגפין", 2, "פלדת כסף Ø1.0 × 8.3"),
         ("רכזת אחורית", 2, "פליז משושה 4 × 3.95, קדח Ø2"), ("תותב פרק", 2, "פליז 1.6/1.0 × 3.3"), ("צווארון עצירה", 2, "פליז Ø3.2, גובה 0.8, קדח 1.05, שקע Ø1.5, פנים עליונות בשיפוע 4°"), ("שרוול תולעת", 1, "פליז 1.5/1.0 × 4.0"), ("מוט היגוי", 2, "חוט קפיץ Ø0.8, כיפוף Z. מודדים על הרכב")]
DIFF = ["חישוקים משרף ופרקי היגוי מ-PA12 במקום טיטניום.", "בלי תגים, צביעה והדפסה על הצמיגים. הם לא משפיעים על הנהיגה.", "בלי טבעות הגומי 1.5×0.5 בבולם: לא מצאתי אותן בקטלוג. הצווארון עצמו עוצר את המהלך.", "לכן הרכב הזה הוא אב טיפוס לבדיקה, לא רכב מירוץ לפי המפרט."]
# keep "2×5×1.5" in this order inside Hebrew: every latin/number run becomes a left-to-right isolate
RUN = re.compile(r"[A-Za-z0-9Ø#][A-Za-z0-9Ø×./#°Ωµ+\- ]*[A-Za-z0-9°Ω]"); iso = lambda s: RUN.sub(lambda m: "\u2066" + m[0] + "\u2069", s.replace("\u200f", "").replace("\u200e", ""))
G = [(iso(t), [(iso(r[0]), iso(r[1]), *r[2:4], iso(r[4]), *r[5:8], iso(r[8])) for r in rows]) for t, rows in G]
MEAS, LATHE, DIFF = [tuple(map(iso, m)) for m in MEAS], [(iso(a), n, iso(c)) for a, n, c in LATHE], [iso(d) for d in DIFF]
usd = lambda r: None if r[5] is None else r[5] * r[3]
tot = [sum(usd(r) or 0 for r in g[1]) for g in G]; ALL = sum(tot); quotes = [r[0] for g in G for r in g[1] if r[5] is None]


def book():
    w = Workbook(); s = w.active; s.title = "הזמנה"; s.sheet_view.rightToLeft = True; dark = PatternFill("solid", fgColor="0C0E11"); volt = PatternFill("solid", fgColor="E4FF00")
    hd = ["#", "הוזמן", "פריט", "מפרט מדויק", "נדרש ברכב", "כמות לקנייה", "מה בחבילה", "$ לחבילה", "$ סה\"כ", "מצב", "קישור", "הערה"]
    s.append(["VEXAR S-43: הזמנה לרכב הראשון"]); s["A1"].font = Font(bold=True, size=16); s.append(["מחירים מתוצאות חיפוש, 26.12.2026. מלאי ומשלוח לישראל לא נבדקו. בלי משלוח, מכס ומע\"מ."]); s.append([]); n = 0; subs = []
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
    for t, h, rows in (("מדידה", ["חלק", "מידה בתכנון", "על מה משפיע", "נמדד"], MEAS), ("חרט", ["חלק", "כמות", "מידות (מ\"מ)"], LATHE)):
        k = w.create_sheet(t); k.sheet_view.rightToLeft = True; k.append(h); [setattr(c, "font", Font(bold=True)) for c in k[1]]; [k.append(list(x)) for x in rows]
        for c, v in zip("ABCD", (24, 40 if t == "מדידה" else 10, 80 if t == "חרט" else 30, 14)): k.column_dimensions[c].width = v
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
<div class=box><div><b>${sum(tot[:3]):.0f}</b>חלקי מדף, כולל רזרבות (שלב 1)</div><div><b>${tot[3]:.0f}</b>הדפסות, הערכה (שלב 2)</div><div><b>4 הצעות מחיר</b>3 חלקי מתכת ועבודת חרט. לא כלולות בסכום</div></div>
<h2>הסדר שחוסך כסף</h2><ol><li><b>שלב 1:</b> מזמינים את חלקי המדף, ומתחילים מ-1א.</li><li><b>מודדים</b> את מה שהגיע מול טבלת המדידה. אם מידה שונה, מתקנים את הקובץ לפני שמייצרים.</li><li><b>שלב 2:</b> מזמינים הדפסות, מתכת ועבודת חרט.</li></ol>
<h2>מה לא בדוק</h2><ul><li>המחירים מתוצאות חיפוש ב-26.12.2026. לא הצלחתי לפתוח את דפי המוצר, ולכן לא ראיתי מלאי או משלוח לישראל.</li><li>המחירים בלי משלוח, מכס ומע"מ. מטבעות זרים הומרו בערך.</li><li>JLC הודיעו במרץ 2026 על השעיית משלוחים לחלק מהמזרח התיכון. לבדוק בקופה אם ישראל פתוחה לפני שמעלים קבצים.</li><li><b>נמצא</b>: ראיתי מודעה מתאימה בחיפוש. <b>לבחור</b>: המפרט סגור, המודעה עוד לא. <b>הצעת מחיר</b>: המחיר תלוי בספק.</li></ul>
{body}<div class=keep><h2>טבלת מדידה: לפני שמזמינים את שלב 2</h2>{tb(["חלק","מידה בתכנון (מ\"מ)","על מה משפיע","נמדד"],[(*m,"") for m in MEAS])}</div><div class=keep><h2>עבודת חרט (מ"מ)</h2>{tb(["חלק","כמות","מידות"],LATHE)}</div>
<div class=keep><h2>במה הרכב הראשון שונה מרכב המירוץ</h2><ul>{"".join(f"<li>{e(d)}</li>" for d in DIFF)}</ul></div></html>'''
    f = OUT / "VEXAR_first_car_order.html"; f.write_text(t)
    js = "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage();await p.goto(process.argv[1]);await p.evaluate(()=>document.fonts.ready);await p.pdf({path:process.argv[2],preferCSSPageSize:true,printBackground:true});await b.close()})()"
    subprocess.run(["node", "-e", js, f.as_uri(), str(OUT / "VEXAR_first_car_order.pdf")], check=True); f.unlink()


book(); page(); print("lines", sum(len(g[1]) for g in G), "stages $", [round(x, 2) for x in tot], "all", round(ALL, 2), "quotes", quotes)
