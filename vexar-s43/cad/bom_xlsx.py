"""BOM.csv -> BOM.xlsx with live formulas (change a unit price or a quantity and every total follows). Run after bom.py."""
import csv, json, pathlib
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
H = pathlib.Path(__file__).parent
R = list(csv.DictReader(open(H / "BOM.csv")))
HD, W, IN = PatternFill("solid", fgColor="0C0E11"), Font(bold=True, color="FFFFFF"), Font(color="0000FF")
G = {"Electronics": "אלקטרוניקה (אלי אקספרס)", "Drive": "תמסורת וצירים", "Front": "מתלה קדמי", "Fasteners": "בורג, אום, מגנטים ודבק", "Chassis": "פלטה ויריעות", "Printed": "הדפסות פלסטיק", "Metal print": "הדפסות טיטניום"}
wb = Workbook(); s = wb.active; s.title = "סיכום"; b = wb.create_sheet("BOM"); d = wb.create_sheet("מ-237 להיום")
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
s["A1"] = "עלות חלקי שאסי לרכב, הזמנה של 100 רכבים (S-43 v4.6)"; s["A1"].font = Font(bold=True, size=14)
head(s, 3, ["קבוצה", "דולר לרכב", "חלק מהסכום"])
for i, (g, he) in enumerate(G.items(), 4):
    s.cell(i, 1, he); s.cell(i, 2, f'=SUMIF(BOM!B$2:B${n},"{g}",BOM!G$2:G${n})').number_format = "0.00"; s.cell(i, 3, f"=B{i}/B$11").number_format = "0%"
s["A11"], s["B11"] = "סה\"כ לרכב", "=SUM(B4:B10)"; s["A12"], s["B12"] = "סה\"כ ל-100 רכבים", "=B11*100"
head(s, 15, ["כמה בטוח המחיר", "דולר לרכב", "חלק מהסכום"])
for i, (k, he) in enumerate((("Q", "מחיר שנראה אצל ספק"), ("E", "הערכה, צריך הצעת מחיר"), ("SV", "הדגם המדויק לא אומת")), 16):
    s.cell(i, 1, he); s.cell(i, 2, f'=SUMIF(BOM!H$2:H${n},"{k}",BOM!G$2:G${n})').number_format = "0.00"; s.cell(i, 3, f"=B{i}/B$11").number_format = "0%"
s["A20"] = "לא כולל: חופה, הרכבה, משלוח, מכס ומע\"מ. מספרים בכחול בגיליון BOM ניתנים לשינוי."
for c in ("A11", "B11", "A12", "B12"): s[c].font = Font(bold=True)
s["B11"].number_format = "0.00"; s["B12"].number_format = "#,##0"
head(d, 1, ["שלב", "דולר לרכב"])
V44 = json.loads((H / "bom_v44_groups.json").read_text()); now = {}
for r in R: now[r["group"]] = now.get(r["group"], 0) + int(r["qty_per_car"]) * float(r["unit_usd_at_100"])
S = [("סה\"כ v4.4", round(sum(V44.values()), 2))] + [(f"{he}", round(a, 2)) for he, a in (
    ("אלקטרוניקה, סוללה וסרוו: אלי אקספרס", now["Electronics"] - V44["elec"]), ("תמסורת, מתלה וברגים: בורג אחד, אום אחד, בלי חרט", now["Drive"] + now["Front"] + now["Fasteners"] - V44["mech"]),
    ("פרקי היגוי מניילון במקום טיטניום, ושאר ההדפסות (החישוקים עברו לשורת המתכת)", now["Printed"] - V44["print"]), ("פלטה, גשר, כלוב וחישוקים: מתכת מודפסת, מדבקות במקום תגים", now["Chassis"] + now["Metal print"] - V44["metal"]))] + [("סה\"כ v4.5", f"=SUM(B2:B6)")]
for i, (a, v) in enumerate(S, 2):
    d.cell(i, 1, a); c = d.cell(i, 2, v); c.number_format = "0.00"
    if a.startswith("סה"): d.cell(i, 1).font = c.font = Font(bold=True)
for w in (s, d): w.column_dimensions["A"].width = 44; w.column_dimensions["B"].width = w.column_dimensions["C"].width = 14
wb.save(H / "BOM.xlsx")
