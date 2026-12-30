# VEXAR

![S-43 עם חופת WR-1](out_v2/renders/wr1_white_hero.jpg)

מירוץ אמיתי, שכל אחד יכול להתחרות בו ולהיות ספורטאי, בנוחות, דרך הטלפון. רכבים זעירים בקנה מידה 1:43 נוסעים על מסלול פיזי, והנהג רואה את הדרך ממצלמה שבתוך הרכב. מתחילים בישראל. האתר והאפליקציה: [vexar-racing.com](https://vexar-racing.com).

**מצב ב-30.12.2026: הרכב והמסלול מתוכננים ונבדקו במחשב. שום רכב שלם עוד לא הודפס, הורכב או נסע.** התמונות הן הדמיות.

## הרכב
- **שאסי S-43 v4.6** (1:43): בלי חרט, בורג אחד ואום אחד בכל הרכב, 12 פנסים. בסיס גלגלים 61.5 מ"מ. מוח: XIAO ESP32S3 Sense עם מצלמת OV5640.
- **חופה WR-1** (1:41, כדי לשבת על השאסי בלי עיוות): 105.2×43.5×28.5 מ"מ, 10.2 גרם מחושב, ניילון PA12 לבן. כל כונס אוויר הוא פתח אמיתי. שמונה עיצובי צבע במספרים 2 עד 9; מספר 1 שמור לאלוף.
- **השהיה, המדד היחיד שקובע החלטות טכניות:** וידאו 111 ms חציוני ו-161 ms ב-p95, פקודה כ-5 ms. נמדד ב-13.12.2026 על בקר ומצלמה מול iPhone. קושחה v0.10 בנויה ועוד לא נמדדה על חומרה.

## המסלול
VEXAR Summit: הקפה של 38.2 מ' בשלוש קומות, על שולחן של 6.0×2.5 מ', עם הר, עיר לילית, מדבר ושתי מנהרות. עשר מצלמות שידור. התכנון נעול מ-25.12.2026. הצעה חדשה (`track/summit2/`) הוצגה ועוד לא אושרה.

## איפה כל דבר
| נושא | מסמך |
|---|---|
| סיכום מצב מלא | [HANDOFF.md](HANDOFF.md) |
| מה נשאר לעשות | [WORKPLAN.md](WORKPLAN.md) |
| כללי הפרויקט | [CLAUDE.md](CLAUDE.md), [PRESENTATION.md](PRESENTATION.md) |
| שאסי | [cad/CHASSIS_V46.md](cad/CHASSIS_V46.md), רשימת חלקים [cad/BOM.md](cad/BOM.md), הרכבה [cad/ASSEMBLY.md](cad/ASSEMBLY.md) |
| הזמנת הרכב הראשון | [cad/first_car.py](cad/first_car.py) |
| חופה והדפסה בצבע | [cad/SHELLS.md](cad/SHELLS.md), [cad/PRINT_COLOUR.md](cad/PRINT_COLOUR.md) |
| קושחה והשהיה | [firmware/README.md](firmware/README.md), [firmware/LATENCY_PLAN.md](firmware/LATENCY_PLAN.md), [firmware/LATENCY_LOG.md](firmware/LATENCY_LOG.md) |
| נהיגה מהבית | [hangar/HANGAR.md](hangar/HANGAR.md) |
| מסלול | [track/summit/README.md](track/summit/README.md) |
| שידור ופרסום בווידאו | [broadcast/README.md](broadcast/README.md) |
| קול | [audio/PLAN.md](audio/PLAN.md) |
| אפליקציה ודרישות חוק | [app_ui/web/README.md](app_ui/web/README.md), [app_ui/LEGAL.md](app_ui/LEGAL.md) |
| מצגת, דף אחד ומסמך מידע | `deck_kit/` |
| מותג | [brand/BRAND.md](brand/BRAND.md) |

מסמכים עם מספר גרסה ישן (`CHASSIS_V4` עד `CHASSIS_V45`, `README_v2`) ותמונות של גרסאות קודמות נשמרים כהיסטוריה. הדגם הראשון (13.12) נמצא בהיסטוריה של git.
