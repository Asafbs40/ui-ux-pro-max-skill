"""Makes one private knowledge folder per teammate of VEXAR Control.

python build_pack.py <out dir> <extra dir>     extra: files that are never committed (may be missing)
Every folder gets memory.md (shared core + own part), documents and pictures. manifest.json lists them.
Never put contact details, the owner's pictures or STL/3D files with the shell body in here.
"""
import json, re, shutil, sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; RULES = ROOT.parent / ".claude/skills/vexar-league/references"
OUT = Path(sys.argv[1]); EXTRA = Path(sys.argv[2]) if len(sys.argv) > 2 else None
IMG = "deck_kit/images/"
L = lambda n, t: (RULES / n, t)
P = lambda n, t: (ROOT / n, t)
X = lambda n, t: ((EXTRA / n) if EXTRA else Path("/none"), t)
STD, WEEK = P("hangar/STANDARD.md", "תקן התפעול, התחרות והשידור"), P("hangar/WEEK.md", "שבוע המירוצים המלא")
ACCESS, FORMATS = L("access.md", "מנויים, גישה ומגבלות"), L("formats.md", "מתכונת וניקוד")
PACK = {
 "chief": [STD, WEEK, P("WORKPLAN.md", "תוכנית עבודה"), P("hangar/HANGAR.md", "ההאנגר: נהיגה מרחוק"), P("hangar/CONTROL_LINK.md", "החיבור לאפליקציה"), P("PRESENTATION.md", "עקרון ההצגה"), P(IMG+"03_track/17_track_whole.jpg", "המסלול כולו"), P(IMG+"02_car/01_car_hero.jpg", "הרכב")],
 "race": [WEEK, FORMATS, L("tiers.md", "דרגות והתקדמות"), L("drivers.md", "נהגים ודירוג"), L("race-control.md", "בקרת מירוץ"), STD, P("track/summit2/README.md", "VEXAR Summit: נתוני המסלול"), P(IMG+"03_track/09_track_plan.jpg", "תוכנית המסלול"), P(IMG+"03_track/03_start_grid.jpg", "קו הזינוק: 6 מקומות")],
 "stew": [L("race-control.md", "דגלים, עונשים וערעור"), L("tech.md", "בדיקה טכנית"), FORMATS, P("hangar/TIMING.md", "מערכת התזמון"), STD, P(IMG+"03_track/09_track_plan.jpg", "תוכנית המסלול"), P(IMG+"04_sponsors/06_camera_map.jpg", "מפת המצלמות")],
 "cast": [P("broadcast/director/README.md", "הבמאי האוטומטי"), P("broadcast/README.md", "פרסום בשכבת הווידאו"), P("audio/PLAN.md", "תוכנית הקול"), WEEK, STD, P(IMG+"04_sponsors/06_camera_map.jpg", "מפת 10 המצלמות"), P(IMG+"03_track/08_broadcast_camera_ramps.jpg", "תמונת שידור"), P(IMG+"03_track/10_driver_view_city.jpg", "מבט הנהג, עיר"), P(IMG+"03_track/11_driver_view_desert.jpg", "מבט הנהג, מדבר")],
 "cont": [P("GROWTH.md", "מה עוצר את הגלילה"), P("PRESENTATION.md", "עקרון ההצגה"), WEEK, P("brand/BRAND.md", "ספר המותג"), P(IMG+"02_car/05_livery_set.jpg", "שמונה צביעות"), P(IMG+"02_car/01_car_hero.jpg", "תמונת פתיחה, רכב"), P(IMG+"03_track/06_car_on_track.jpg", "רכב על המסלול"), P(IMG+"03_track/12_car_low.jpg", "זווית נמוכה"), P(IMG+"03_track/14_waterfall.jpg", "המפל"), P(IMG+"03_track/15_red_arch.jpg", "הקשת האדומה"), P(IMG+"03_track/07_rally_road.jpg", "דרך ראלי"), P(IMG+"05_brand/lockup_on_dark.png", "לוגו על כהה")],
 "brand": [P("brand/BRAND.md", "ספר המותג"), P("PRESENTATION.md", "עקרון ההצגה"), P("brand/src/v2/logo_system_sheet.jpg", "גיליון הלוגו המקורי"), *[P(f"brand/src/v2/{a}_on_{b}.png", f"{h}, רקע {c}") for a, h in (("lockup", "לוגו מלא"), ("vmark", "סמל V"), ("wordmark", "שם בלבד"), ("badge", "תג הצוות"), ("numerals", "ספרות מירוץ")) for b, c in (("dark", "כהה"), ("light", "בהיר"))], P("brand/web/v2_app_icon_512.png", "אייקון האפליקציה"), P(IMG+"02_car/05_livery_set.jpg", "דוגמה מאושרת: שמונה צביעות"), P(IMG+"02_car/01_car_hero.jpg", "דוגמה מאושרת: הרכב")],
 "driv": [L("drivers.md", "רישום, קטינים ודירוג"), ACCESS, L("tiers.md", "דרגות והתקדמות"), L("incentives.md", "רישיונות ותגמולים"), P("GROWTH.md", "מסע הנהג, מה אימצנו ומה דחינו"), WEEK, P("app_ui/LEGAL.md", "הסכמות, קטינים ופרטיות"), P("app_ui/shots/joy_thr_he.png", "מסך הנהיגה (אב טיפוס)")],
 "spon": [P("broadcast/README.md", "איך לוגו עולה לשידור"), P("PRESENTATION.md", "עקרון ההצגה"), P(IMG+"04_sponsors/04_sponsor_positions_he.jpg", "מיקומי החסות"), P(IMG+"04_sponsors/05_sponsor_positions_en.jpg", "Sponsor positions"), P(IMG+"04_sponsors/03_video_logo_vs_real_board.jpg", "לוגו בווידאו מול השלט האמיתי"), P(IMG+"04_sponsors/06_camera_map.jpg", "מפת המצלמות"), P(IMG+"02_car/05_livery_set.jpg", "צביעות. שמות לדוגמה בלבד"), P("deck_kit/VEXAR_deck_he.pdf", "מצגת לשותפים, עברית"), P("deck_kit/VEXAR_deck_en.pdf", "Partner deck, English")],
 "fin": [ACCESS, L("tiers.md", "דרגות, מחירים ומימון פרסים"), P("cad/BOM.md", "עלות חלקים לרכב"), P("cad/BOM.csv", "רשימת החלקים"), P("hangar/CONTROL_LINK.md", "מחירים באפליקציה: מי משנה ואיך"), X("VEXAR_first_car_order.pdf", "הזמנת רכב מספר 1"), X("VEXAR_first_car_order.xlsx", "הזמנת רכב מספר 1, גיליון")],
 "cars": [P("cad/CHASSIS_V46.md", "שאסי v4.6"), P("cad/CHASSIS_V48.md", "שאסי v4.8: גלגלים"), P("cad/WHEELS_TYRES.md", "חישוקים וצמיגים"), P("cad/ASSEMBLY.md", "הרכבה"), P("cad/WORKSHOP.md", "סדנה"), P("cad/BOM.md", "חלקים"), P("firmware/README.md", "קושחה"), P("firmware/LATENCY_PLAN.md", "תוכנית ההשהיה"), P("firmware/LATENCY_LOG.md", "מדידות השהיה"), P("hangar/TIMING.md", "חיישן הזמנים"), P("track/summit2/README.md", "המסלול"), L("tech.md", "בדיקה טכנית"), P(IMG+"01_chassis/01_chassis_hero.jpg", "השאסי"), P(IMG+"01_chassis/03_chassis_top.jpg", "השאסי מלמעלה"), P(IMG+"01_chassis/05_chassis_underside.jpg", "השאסי מלמטה"), P(IMG+"03_track/09_track_plan.jpg", "תוכנית המסלול"), X("VEXAR_S43_JLC_order.pdf", "הוראות הזמנה ב־JLC")],
 "comp": [P("app_ui/LEGAL.md", "חוקים והיישום באפליקציה"), ACCESS, L("tiers.md", "פרסים: מה חייב להיסגר"), L("drivers.md", "קטינים ומידע"), P("GROWTH.md", "מה נדחה ולמה"), P("broadcast/README.md", "פרסום וירטואלי"), X("VEXAR_legal_report.pdf", "דוח בדיקת החוקים")],
 "ready": [STD, WEEK, L("tech.md", "בדיקה טכנית"), P("hangar/TIMING.md", "תזמון: מה נבנה ומה לא נמדד"), P("firmware/LATENCY_LOG.md", "מה נמדד באמת"), P("broadcast/director/README.md", "מה נמדד בסימולציה"), P("HANDOFF.md", "מצב הפרויקט")],
}
def run():
    shutil.rmtree(OUT, ignore_errors=True); man = {}; core = (HERE / "core.md").read_text()
    assert set(PACK) == {p.stem for p in HERE.glob("*.md")} - {"core"}, "a memory file is missing"
    for k, files in PACK.items():
        d = OUT / k; d.mkdir(parents=True); own = (HERE / f"{k}.md").read_text()
        (d / "memory.md").write_text(own.rstrip() + "\n\n" + core)
        man[k] = [{"file": "memory.md", "title": "הזיכרון שלי", "kind": "memory"}]
        for src, title in files:
            if not src.exists():
                print("missing", k, src.name); continue
            n = src.name
            if src.suffix.lower() in (".jpg", ".png") and "brand/src" not in str(src) and "brand/web" not in str(src) and "05_brand" not in str(src):
                im = Image.open(src).convert("RGB"); im.thumbnail((1600, 1600)); n = src.stem + ".jpg"; im.save(d / n, quality=86)
            else:
                shutil.copy(src, d / n)
            kind = "image" if n.endswith((".jpg", ".png")) else "document"
            man[k].append({"file": n, "title": title, "kind": kind})
    (OUT / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1))
    bad = [str(f) for f in OUT.rglob("*.md") if re.search(r"[\w.]+@[\w.]+\.(com|co\.il)|\b05\d-?\d{7}\b|\bEIN\b", f.read_text())]
    print({k: len(v) for k, v in man.items()}, "size MB", round(sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e6, 1), "check these:", bad)
run()
