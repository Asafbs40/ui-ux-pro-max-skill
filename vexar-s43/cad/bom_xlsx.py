"""BOM.csv -> BOM.xlsx with live formulas (change a unit price or a quantity and every total follows). Run after bom.py."""
import csv, pathlib
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
H = pathlib.Path(__file__).parent
R = list(csv.DictReader(open(H / "BOM.csv")))
HD, W, IN = PatternFill("solid", fgColor="0C0E11"), Font(bold=True, color="FFFFFF"), Font(color="0000FF")
G = {"Electronics": "אלקטרוניקה", "Power": "סוללה", "Drive": "הנעה וסרוו", "Front": "מתלה קדמי", "Fasteners": "ברגים ומגנטים", "Chassis": "מתכת בשלדה", "Printed": "הדפסות", "Titanium": "טיטניום"}
wb = Workbook(); s = wb.active; s.title = "סיכום"; b = wb.create_sheet("BOM"); d = wb.create_sheet("214 עד היום")
def head(ws, r, v):
    for i, x in enumerate(v, 1):
        c = ws.cell(r, i, x); c.fill, c.font = HD, W
b_cols = ["#", "Group", "Part", "Spec", "Qty", "Unit $", "Line $", "Status", "Kind", "Link", "Note"]
head(b, 1, b_cols); n = len(R) + 1
for i, r in enumerate(R, 2):
    v = [int(r["#"]), r["group"], r["part"], r["spec"], int(r["qty_per_car"]), float(r["unit_usd_at_100"]), f"=E{i}*F{i}", r["status"], r["kind"], r["link"], r["note"]]
    for j, x in enumerate(v, 1):
        c = b.cell(i, j, x); c.alignment = Alignment(vertical="top", wrap_text=j in (4, 11))
    b.cell(i, 5).font = b.cell(i, 6).font = IN
    if r["link"]: b.cell(i, 10).hyperlink = r["link"]
    b.cell(i, 6).number_format = b.cell(i, 7).number_format = "0.00"
b.cell(n + 1, 3, "TOTAL").font = Font(bold=True); c = b.cell(n + 1, 7, f"=SUM(G2:G{n})"); c.font = Font(bold=True); c.number_format = "0.00"
for k, w in zip("ABCDEFGHIJK", (5, 12, 26, 52, 6, 9, 9, 8, 9, 38, 52)): b.column_dimensions[k].width = w
b.freeze_panes = "D2"; b.auto_filter.ref = f"A1:K{n}"
s.sheet_view.rightToLeft = d.sheet_view.rightToLeft = True
s["A1"] = "עלות חלקי שאסי לרכב, הזמנה של 100 רכבים (S-43 v4.4)"; s["A1"].font = Font(bold=True, size=14)
head(s, 3, ["קבוצה", "דולר לרכב", "חלק מהסכום"])
for i, (g, he) in enumerate(G.items(), 4):
    s.cell(i, 1, he); s.cell(i, 2, f'=SUMIF(BOM!B$2:B${n},"{g}",BOM!G$2:G${n})').number_format = "0.00"; s.cell(i, 3, f"=B{i}/B$12").number_format = "0%"
s["A12"], s["B12"] = "סה\"כ לרכב", "=SUM(B4:B11)"; s["A13"], s["B13"] = "סה\"כ ל-100 רכבים", "=B12*100"
head(s, 15, ["כמה בטוח המחיר", "דולר לרכב", "חלק מהסכום"])
for i, (k, he) in enumerate((("Q", "מחיר שנראה אצל ספק"), ("E", "הערכה, צריך הצעת מחיר"), ("SV", "הדגם המדויק לא אומת")), 16):
    s.cell(i, 1, he); s.cell(i, 2, f'=SUMIF(BOM!H$2:H${n},"{k}",BOM!G$2:G${n})').number_format = "0.00"; s.cell(i, 3, f"=B{i}/B$12").number_format = "0%"
s["A20"] = "לא כולל: חופה, הרכבה, משלוח, מכס ומע\"מ. מספרים בכחול בגיליון BOM ניתנים לשינוי."
for c in ("A12", "B12", "A13", "B13"): s[c].font = Font(bold=True)
s["B12"].number_format = "0.00"; s["B13"].number_format = "#,##0"
head(d, 1, ["שלב", "דולר לרכב"])
S = [("חישוקי טיטניום (4), v3.9", 48), ("פרקי היגוי טיטניום (2), v3.9", 20), ("מחיצה קדמית טיטניום, v3.9", 10), ("אלקטרוניקה, v3.9", 38.51), ("הנעה וסרוו, v3.9", 35.55), ("הדפסות, v3.9", 27.90), ("מתכת בשלדה, v3.9", 12.50), ("סוללה, v3.9", 9.30), ("מתלה קדמי, v3.9", 9.30), ("ברגים ומגנטים, v3.9", 3.42), ("סה\"כ v3.9", "=SUM(B2:B11)"),
     ("ירדה מחיצת טיטניום", -10), ("ירדה פלטת גשר", -1.2), ("ירד מכסה worm", -1), ("גשר קדמי CNC", 14), ("כלוב מנוע CNC", 14), ("תפס סרוו", 1.5), ("מכסה רתמה", 1.5), ("ברגים (7)", 1.4), ("כרית תרמית", .1), ("סה\"כ v4.0", "=SUM(B12:B21)"),
     ("מחיר מעודכן: בקר מנוע (5.95 > 4.63)", "=4.63-5.95"), ("מחיר מעודכן: מאריך סרוו (3.00 > 8.99)", "=8.99-3"), ("v4.1: תושבות הפנסים אוחדו לחלקים שכנים", -.6), ("v4.1: יריעת מגן מתחת לסוללה", .15), ("סה\"כ v4.1", "=SUM(B22:B26)"), ("v4.4: חלקים שאותרו לרכב הראשון, ברגי רגליים, דיסקיות פלדה", "=BOM!G%d-B27" % (n + 1)), ("סה\"כ היום", "=B27+B28")]
for i, (a, v) in enumerate(S, 2):
    d.cell(i, 1, a); c = d.cell(i, 2, v); c.number_format = "0.00"
    if a.startswith("סה"): d.cell(i, 1).font = c.font = Font(bold=True)
for w in (s, d): w.column_dimensions["A"].width = 44; w.column_dimensions["B"].width = w.column_dimensions["C"].width = 14
wb.save(H / "BOM.xlsx")
