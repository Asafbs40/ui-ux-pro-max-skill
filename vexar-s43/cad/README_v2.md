# VEXAR S-43 v2: שלדה הנדסית לחופה V2

גרסה 2 נבנתה מאפס אחרי הביקורת על v1 (אין גלגלי שיניים, סרוו לא ליניארי, מצלמה גבוהה מהחופה, היגוי לא ניתן לייצור, אין חיווט, לא ברור איפה ה‑ESP).
כל החלקים ממוקמים ונבדקים מול החופה המצורפת `ref/V2.stl`.

## איך מריצים
```bash
python cad/s43v2.py          # יוצר out_v2/: GLB, STEP של השלדה, report.json
```
צריך CadQuery 2.8 + trimesh, python-fcl ו‑manifold3d לבדיקות ההתנגשות.
התצוגה נמצאת ב‑`viewer_v2/index.html` (עברית/אנגלית, חופה שקופה/כבויה/מלאה, פיצוץ, חיווט, סליידר היגוי ±25°, מבט FPV).

## מערכת צירים
X=0 בסרן הקדמי, חיובי לאחור. Y חיובי לשמאל. Z=0 בקרקע. היחידות במ"מ.
החופה: X = Y_stl − 26.25, Y = −X_stl, Z = Z_stl + 1.0 (גובה ראלי, 43 מ"מ בקנה מידה מלא).

## בסיס גלגלים מתכוונן 59–66 מ"מ (7 מ"מ)
השלדה מתאימה לכמה סוגי חופות 1:43. התא האחורי, כלומר המנוע, ה‑worm, הסרן, לוח הזנב, הפנסים והמגנטים האחוריים, הוא יחידה אחת שמחליקה לאורך ה‑PCB:
- בור ה‑worm רץ בתעלה פתוחה בכרטיס, והיא מכוונת את התא לצדדים.
- 3 ברגי M1.4 עם ראש שטוח נכנסים מלמטה דרך חריצים של 7 מ"מ, עם גרומטי סיליקון.
- כיוון הבסיס: הופכים את הרכב, משחררים 3 ברגים, מזיזים עד הקו בסקאלת WHEELBASE בזהב (קו כל 0.5 מ"מ, סימן V2 ב‑61.5) ומהדקים. ראש הבורג משמש כמחוג.
- חוטי המנוע והפנס האחורי יורדים ל‑PCB בלולאה רפויה אחת, כך שאין מה לנתק.
- בנייה לפי חופה: `VEXAR_WB=59 VEXAR_REAR_OH=13 VEXAR_BODY_STL=path.stl python cad/s43v2.py out`.

כדי שזה ייכנס בכל הטווח היו צריכים כמה שינויים:
- מפשק אחורי 37 (היה 36), כדי שהצמיג לא ייגע בסוללה בבסיס 59.
- רגלי הקוקפיט האחוריות הוזזו כך שיפנו מקום לסרן.
- מחבר הסוללה עבר מעל הסרן.
- DRV8833 והקבלים זזו קדימה.
- הכרטיס הוארך לאחור עד x 71.
- הכפתורים בולטים עכשיו 0.8 מ"מ, כדי שראשי הברגים לא ייגעו במסלול.

## החלטות עיקריות
| נושא | החלטה | למה |
|---|---|---|
| שלדה | PCB ‏FR4 ‏1.6 הוא השלדה. מסכה שחורה מט, תחתית ממותגת: לוגו הנשר ו‑VEXAR בכסף, פסי שחמט ופסי מירוץ בטורקיז (ראו "מיתוג השלדה") | חלק אחד במקום שלדה, חיווט וכרטיס בקר. מי שהופך את הרכב רואה את המיתוג |
| הנעה | מנוע 8520, ‏worm m0.3 דו‑התחלתי, גלגל POM הליקלי 20T, יחס 10:1, כדור דחף Ø1, שימים | שקט, קומפקטי, גל מקביל לסרן. יחס נבחר לפי מהירות |
| מהירות | 4.2 מ'/ש' ללא עומס, מוגבל בקושחה ל‑70% (~2.9) | הגבלה בקושחה לא מוסיפה השהיה. **לא** הוספנו רמפת PWM (מוסיפה השהיה); במקום זה הגבלת זרם בחומרה |
| היגוי | סרוו ליניארי SPMSA2005 (מהלך ±2.62), מוט הגה, מוטות קשר עם כדורים, קינגפין מוחלק (sliding pillar) עם קפיץ | ליניארי באמת, חלקי MJF פשוטים, קינגפינים מולחמים ב‑PTH |
| מתלה קדמי | +0.75 מ"מ עד עוצר פליז, קפיץ 0.12/OD 1.54, ‏5 כריכות (v2.1) | מרווח מהקשתות בכל מצב היגוי |
| מסבים | 682 (2×5×1.5) מקדימה, MR52ZZ מאחור | MR52 פתוח הוא 2×5×2 ולא נכנס |
| חשמל | DRV8833 עם הגבלת זרם ~1.5A, ממיר TPS63802 נפרד ל‑3.3V, קבל 220µF | מונע איפוס של ה‑ESP32 בזינוק |
| סוללה | 702030 1S ‏≥15C, תכנון לגובה 7.6 מ"מ כולל התנפחות, מחבר 1.25 מ"מ | |
| בקר | XIAO ESP32S3 Sense מאחורי התא, מצלמה בגובה zc 25.4, ‏0.95 מ"מ מתחת לגג | רואה את הקרקע מ‑~18 ס"מ קדימה |
| אנטנה | λ/4 ‏~26 מ"מ לאורך עמוד השדרה לחלון האחורי | |
| חופה | 4 מגנטים על ברגי כיוון M2: גובה מתכוונן, קדמי 13.6–19.6, אחורי 17.6–25.6 | שלדה אחת לחופות בגבהים שונים. מכוונים מלמטה עם החופה עליה |

## מידות ומסה
מפשק 33 מקדימה, 37 מאחור.
בסיס גלגלים 59–66 (החופה V2: ‏61.5). מסה 36.9 גרם בלי חופה. מרכז כובד x 37.0, ‏z 10.3. חלוקה 40/60.

## בדיקות שבוצעו (out_v2/checks.txt)
- בדיקת התנגשות FCL ו‑manifold לכל זוגות החלקים, בחמישה מצבים: היגוי 0/±25°, מתלה 0/+0.6/−0.3. נשארו רק מגעים מתוכננים: לחיצות, כדורים, מסבים ושיני worm (0.01 מ"מ³ אחרי כיוון פאזה).
- בסיס 59, ‏61.5 ו‑66, כל אחד עם היגוי 0° ו‑±25° ועם דחיסה ושחרור: אין שום התנגשות פנימית. החופה V2 נבדקה רק ב‑61.5, הבסיס שלה.
- מרווח מהחופה: לדים קדמיים 0.49, כרטיס פנסים 0.64, מצלמה 0.91, צמיגים 0.79–0.96 בנעילה.
- מבט המצלמה רונדר מתוך התצוגה (`renders/fpv.png`).

## סקירת DFM (מהנדס, עם מקורות)
**נבדק ברשת:** SPMSA2005 16×15×8.2, ‏1.8 גרם. MR52 פתוח 2×5×2 מול 682 2×5×1.5. תאי 702030 בפועל בעובי 7.3–7.5. ל‑8520 יש גל 1.0 וזרם עצירה 5.1A. אין סט worm m0.3 מוכן מהמדף. OV2640 הופסק (OV3660 מחליף). קירות מינימליים ב‑MJF: 0.5–1.5 לפי היצרן. ENIG בעובי 0.05–0.1µm מול זהב קשה 0.76–1.27µm.
**שיקול דעת:** טולרנס MJF ±0.2 גס מדי למרחק צירי ה‑worm, לכן שימים או פלטה מעובדת. הקפיץ מגיע לכריכות צמודות במהלך מלא. אקרמן 100%. חופש בסרוו 1–2°. עלויות ב‑100 יח': PCB ‏$3–6, סט MJF ‏$15–30, סרוו ‏~$25–30 (הפריט היקר).

## מיתוג השלדה (לפי `../brand/`)
הצורות נלקחו מקבצי המותג הרשמיים והפכו לווקטורים: `brand_vec.py` מייצר את `brand_vec.json` (נשר, VEXAR, פסי השחמט של הלוגו). `brand_solid()` ב‑`s43v2.py` הופך אותם לגוף CAD.

| מקום | מה | איך |
|---|---|---|
| תחתית, מרכז (x 25.8–34) | נשר + VEXAR, רוחב 25 | נחושת חשופה בגימור immersion silver, מראה כרום (`pcb_gold_underside`, השם נשמר בשביל הצופה) |
| תחתית | פסי השחמט של הלוגו, 2 פסי מירוץ לכל צד | כסף חשוף כמו הנשר (`pcb_brand_stripes`). למפעלי PCB אין הדפסה בטורקיז (JLCPCB/PCBWay: לבן, שחור, צהוב). טורקיז = הדפסת טמפון אופציונלית אחרי הייצור |
| תחתית | S‑43, No. 001, ENGINEERED IN ISRAEL, VEXAR RACING, סקאלת בסיס | כסף |
| תיבת התרסקות | VEXAR, רוחב 13 | סימון לייזר 0.05 אחרי ההדפסה |
| עמוד הקוקפיט | VEXAR, רוחב 9 | סימון לייזר 0.05 |
| גלגלים | מכסה טורקיז מאולגן עם נשר חרוט (רוחב 2.3), VEXAR באפור #918c8e על הדופן | |
| כפתורי החלקה | POM שחור | |

הסלוגן "UNLEASH YOUR INNER RACER" לא נכנס: ברוחב שמתאים ל‑PCB הקווים שלו דקים מ‑0.1 מ"מ, מתחת למה שמפעל PCB יכול להדפיס.

## מגנטים בגובה מתכוונן
כל מגנט N52 ‏(Ø3×1.5) מודבק בכוס אלומיניום מחורצת Ø4.4×2 (טורקיז מאולגן). הכוס לחוצה על בורג M2 מנירוסטה, ובקצה התחתון של הבורג יש שקע אלן 0.9.
הבורג מתברג לבוס ב‑PA12 (הברגה שנוצרת בהכנסה). החיכוך מחזיק אותו, ואחרי הכיוון מוסיפים טיפה של דבק הברגה חלש. כל סיבוב מזיז 0.4 מ"מ.

| | טווח (ראש המגנט, z) | ב‑V2 | בורג | איך מגיעים |
|---|---|---|---|---|
| קדמי | 13.6–19.6 | 16.8 | M2×8 | מלמטה, דרך חור Ø2.3 ב‑PCB |
| אחורי | 17.6–25.6 | 22.4 | M2×10 | מלמטה, ישר מתחת ללוח הזנב |

- **בחופה:** דסקית פלדה Ø4.4×0.5 מודבקת מעל כל מגנט, במקום הפדים העבים הקודמים.
- **הכיוון:** הופכים את הרכב עם החופה עליו ומסובבים עד שהמגנט נוגע בדסקית. מפנים 0.15 מ"מ (חצי סיבוב פחות), כדי שהחופה תשתחרר נקי במכה.
- **המודל:** הוא מחשב את הגובה לבד מקובץ ה‑STL של החופה (`fit_magnet_heights`) ובודק שהגובה בטווח. אפשר לקבוע גובה ידנית עם `VEXAR_MAG_F_Z` / `VEXAR_MAG_R_Z`.
- **בדיקת התנגשויות:** נבדקו בסיס 59 ו‑66 עם המגנטים בגובה הנמוך ביותר. בגובה הגבוה ביותר הם נוגעים בחופה V2, וזה צפוי: V2 צריכה 16.8/22.4.

## השראה ממיתוג (התמונות של VEXAR PERFORMANCE)
- **חלקי MJF:** אפור טבעי אחרי התזת חול, במקום צבוע שחור. זה הצבע האמיתי של MJF, והוא נותן מראה של חלק מעובד ב‑CNC.
- **גלגלים:** על הדופן VEXAR למעלה ו‑PERFORMANCE למטה, בטורקיז. מכסים בטורקיז עם הנשר.
- **חריטות:**
  - נשר על משטח הקוקפיט.
  - AEQUITAS על לוח הזנב.
  - S‑43 על מכסה ה‑worm.
  - VEXAR על תיבת ההתרסקות.
- **ברגים גלויים:** טיטניום M1.4 עם ראש כפתור ושקע אלן. נשר על ראש של 2.5 מ"מ לא יהיה קריא, אז לא חרטתי.
- **הצגה:** במקום רצפה מראה יש משטח אפור כהה עם קווי טורקיז ומשטח קרבון. מאחור עומד טלפון בגודל אמיתי (1:1 מול רכב 1:43) ועליו צילום המסך האמיתי של אפליקציית הנהיגה.

## חלקים אמיתיים במודל
החלקים הקנויים מצוירים לפי המידות והפרטים האמיתיים שלהם, לא כקופסאות:
- **XIAO ESP32S3 + Sense:**
  - שני כרטיסים עם מחבר B2B.
  - 14 פדים קסטלציה.
  - מכסה מתכת, USB‑C עליון, U.FL, BOOT/RESET.
  - חריץ microSD ומחבר FPC למצלמה.
- **קפיצים:** סליל אמיתי (helix sweep).
- **מנוע 8520:** מכסה שחור בצד המברשות.
- **סוללה 702030:** שקית אלומיניום עם תפר, ולוח הגנה בקפטון צהוב.
- **מסבים:** עם מגן.
- **רכיבי SMD:** 0603 סביב הדרייבר.
- **ברגי הכיוון:** הברגה מצוירת ושקע אלן.

## לא אומת
- ברגי הכיוון: לא נבדק כמה טוב החיכוך בהברגה שנוצרת ב‑PA12 מחזיק מול רעידות, ולא נבדק כוח ההחזקה של N52 Ø3×1.5 מול דסקית 0.5. צריך בדיקה על ספסל.
- AEQUITAS: השם לקוח מתמונות ההשראה. אפשר להחליף אותו בשורה אחת בקוד.
- מיתוג: immersion silver צריך לאשר מול המפעל (JLC/PCBWay). טורקיז על ה‑PCB רק בהדפסת טמפון אחרי הייצור. כסף מתחמצן בלי לכה שקופה. חלופה עמידה יותר: HASL ללא עופרת, פחות חד בפרטים קטנים.
- הנשר במכסה הגלגל (2.3 מ"מ) והחריטות ב‑MJF: הפרטים הדקים ביותר עלולים להיעלם. צריך הדפסת ניסיון.
- חופות אחרות: עוד לא נבדקו. לכל חופה צריך למדוד בסיס גלגלים, גובה מגנטים ואורך זנב, ולהריץ את הבדיקה עם קובץ ה‑STL שלה.
- בבסיס 59 המרווחים קטנים: 0.65 מ"מ בין הסוללה לצמיג ו‑0.6 בין הסוללה לבית המיסב.
- אב טיפוס פיזי: לא נבנה.
- גובה ערימת ה‑XIAO והתאמת OV3660 ל‑FPC של 75 מ"מ.
- קצב האות של SPMSA2005: לבדוק 50/100/200Hz על ספסל (קצב גבוה = פחות השהיה).
- כיוון אורך האנטנה.
- מקור לייצור worm m0.3 מותאם.
- הגבלת הזרם ב‑DRV (נגדי xISEN) על ספסל.

## קבצים
- `cad/s43v2.py`: המודל הפרמטרי
- `cad/gears.py`: worm וגלגל הליקלי
- `cad/ref/V2.stl`: החופה כרפרנס
- `out_v2/VEXAR_S43_v2.glb`: הרכבה עם חופה
- `out_v2/VEXAR_S43_v2_chassis.step`: שלדה בלבד ל‑CAD
- `out_v2/checks.txt`, `report.json`, `mass.json`, `renders/`
- `viewer_v2/`: התצוגה

## בדיקת skills חיצוניים (דצמבר 2026)
הרצתי את ה‑skills שהותקנו ב‑`.claude/skills/` על התכנון. מה נמצא ומה שונה:

| skill | ממצא | מה עשיתי |
|---|---|---|
| jlcpcb, pcbway | צבעי מסך: לבן/שחור/צהוב בלבד; אין טורקיז | פסי השחמט ופסי המירוץ עברו לכסף חשוף. טורקיז רק כהדפסת טמפון אופציונלית |
| dfm-review | ב‑MJF: קו טקסט מינימלי 0.5, חור מינימלי 1.5. החריטות (0.1–0.2 קו) והחורים של M1.4 (Ø1.1) מתחת לזה | כל הכיתובים על PA12 (VEXAR, נשר, AEQUITAS, S‑43) הפכו לסימון לייזר בעומק 0.05 (`LASER_D`). את חורי M1.4 מדפיסים Ø1.1 וקודחים ל‑Ø1.15 אחרי ההדפסה |
| machine-element-sizing | קפיץ קדמי 0.2/Ø2.2/3 כריכות: k≈0.51 N/mm, שקיעה סטטית 0.12, מאמץ 49.5 MPa (מקדם ביטחון 25). אורך חופשי 1.2 ‏ואורך סגור ~0.8: **רק ~0.4 מ"מ מהלך כלפי מעלה** | **תוקן ב‑v2.1:** ראש הקינגפין עלה ל‑12.1 (חלל החישוק מסתיים ב‑12.3), זרוע ה‑bulkhead הוקטנה ל‑1.0. לקפיץ יש שקע בעומק 0.5 בראש הפרק. קפיץ חדש: 0.12/D 1.42, ‏5 כריכות פעילות, k 0.148, טעינה מוקדמת = עומס הפינה, כך שגובה הנסיעה לא השתנה. מאמץ 147 MPa, מקדם ביטחון 9.2, אינדקס 11.8, הכול PASS. המגבלה האמיתית היא תחתית חלל החישוק שפוגשת את לשונית ה‑PCB בכ‑0.8 מ"מ, לכן שרוול פליז עוצר ב‑0.75 (בערך פי 2 מ‑v2.0). התנגשויות ב‑0.75 ובהיגוי ±25: נקי. מרווח צמיג‑חופה ≥0.7 |

**לא נבדק:** סימון לייזר על PA12 אפור (ניגודיות), קידוח Ø1.15 ב‑PA12 (חום), זמינות קפיץ 0.12 בהזמנה מותאמת (קפיצים זעירים מיוצרים לפי שרטוט), התנהגות המתלה על מסלול.

## v2.2 "Atelier": בנייה בבית מלאכה, מתכת + הדפסה, חומרה מהמדף בלבד (דצמבר 2026)

פירוט מלא ב‑[WORKSHOP.md](WORKSHOP.md). בקצרה:
- **מתכת מחומר גלם מהמדף:** גשר קדמי מאלומיניום 6061 ‏1.0 (נושא את ראשי הקינגפינים), מכסה worm מ‑6061 ‏0.8, ותגי חריטה מ‑6061 ‏0.5 (נשר, AEQUITAS). מוטות silver‑steel ופליז חתוכים.
- **הוחלפו חלקים בייצור מיוחד בחלקי מדף:** כוס מגנט מאלומיניום צבוע → אום DIN 934 M2; בורג מגנט → DIN 913; ברגי טיטניום → DIN 912 M1.4; קפיץ לפי שרטוט → Lee CID010ZL03S חתוך; שרוול עצירה → צווארון PA12 מודפס; רכזת משושה צבועה → ספייסר פליז M2 קדוח; worm דו‑התחלתי ממחרטה שוויצרית → worm m0.3 חד‑התחלתי מהמדף (‏20:1).
- **שפה עיצובית:** אלומיניום מוברש, שחור סאטן, פלדה מלוטשת, פליז בחלקים הנעים. טורקיז רק בנקודות המותג.
- **חריטה:** כל הסימונים ב‑CAD הם מדריכי מיקום לחריטה ידנית בזמן ההרכבה.
- תמונות: `../out_v2/renders/atelier_*.png`.

## v2.3: חופה נמוכה ב-0.5 מ"מ, צביעת מירוץ, מבט מפורק (דצמבר 2026)
- **מרווח גלגל–קשת קטן ב-0.5 מ"מ** (בערך 21 מ"מ בקנה מידה מלא): `BODY_DZ` ירד מ-1.0 ל-0.5. אפשר להחזיר עם `VEXAR_BODY_DZ=1.0`. השאסי עצמו לא השתנה. גובה המגנטים מחושב מחדש אוטומטית לפי החופה, ונשאר בתוך טווח הבורג.
- **מרווחים לחופה אחרי השינוי:**
  - הכי צמוד: לדי הפנס הקדמי, 0.33 מ"מ (היה 0.49).
  - מצלמה: 0.41.
  - צמיג קדמי בהיגוי 25° ועלייה מלאה של 0.75: 0.42 (היה 0.71).
  - נבדק ב-0/0, ‎±25/0.75, בלי פגיעות חדשות.
- **צביעת מירוץ** (`render/livery.js`) וכן הדמיות `livery_*.png`. שמות הספונסרים כתובים בגופן שלנו והם placeholders עד לאישור של כל ספונסר.
- **מבט מפורק:** `exploded_full.png` (עם החופה) ו-`exploded_chassis.png`. ב-`render/index.html` נוסף `shot({ex:1})`, והמרחקים מוגדרים בפונקציה `EXPL`.
- **לא אומת:** מרווח של 0.33 מ"מ בחופה מודפסת אמיתית, עם סטיות הדפסה וגמישות. אם יש שפשוף, מעלים חזרה ל-0.7.

## v2.4: תחתית בסגנון "מתכת מעובדת" (דצמבר 2026)
- **השראה:** שלדות אלומיניום יוקרתיות ב-1:43. לקחתי רק את שפת העיצוב, בלי מותג ובלי צורות של יצרן אחר:
  - קו בהיר לאורך כל הקצוות, שנראה כמו שבירת יהלום.
  - כיסים לאורך המכונית.
  - כיסים טרפזיים בצדדים.
  - מסגרות סביב החריצים של הברגים.
- **ביצוע:** הכל נחשוף מנחושת עם ציפוי כסף טבולה (immersion silver) בשכבה התחתונה, עם פתח במסכה (B.Cu ו-B.Mask). הנחושת מבודדת, בלי net.
  - אפס חלקים נוספים, אפס משקל ואפס גובה.
  - מרווח הקרקע לא השתנה, ולא שום דבר אחר שקשור להשהיה.
  - הקוד ב-`_underside_lines_2d()` (נבנה עם shapely). הפסים הישרים הקודמים הוסרו.
- **פרטי הקו:**
  - קו הקצה: רוחב 0.25 מ"מ, 0.40 מ"מ פנימה מכל קצה.
  - מסגרות הכיסים: 0.28 מ"מ.
  - הכפתורים מ-PA12 יושבים על המסכה, והקו נקטע סביבם.
- **הדמיות:** `underside_atelier.png`, `underside_atelier_top.png`.
- **לא אומת:**
  - בדיקת DRC של בית הייצור על קווים של 0.25 מ"מ ליד קצה הכרסום. דרישה מקובלת היא 0.2–0.3 מ"מ נחושת מהקצה.
  - האם ה-immersion silver נשאר בהיר לאורך זמן. הוא מתכהה, ולכן כדאי לשקול ENIG (זהב) או לכה שקופה.

## v2.5: מרווח היגוי לגלגלים הקדמיים (דצמבר 2026)
- **הבעיה שנמצאה:** בנעילת היגוי של 25° הקצה הפנימי של הצמיג הקדמי עבר 0.07–0.10 מ"מ מקצה הלוח, ליד x ±6.6. ב-28° (גלישת יתר של הסרוו) הוא נגע.
  - בנוסף, בסוף מהלך הבולם, לפעמים יחד עם נעילה, שפת החישוק נגעה בלשונית הקינגפין של הלוח. זה היה מסומן כ"מגע ידוע".
  - בשיא ה-droop שפת החישוק עברה 0.04 מ"מ מזרוע לוח הגשר.
- **התיקון:**
  - **`board_poly()`:** קווי המתאר של הלוח נחתכים לאורך המסלול המחושב של הצמיג בכל זווית עד ±25° (`RELIEF_STEER`, גבול הקושחה), ועוד 0.8 מ"מ (`TYRE_RELIEF`), שמכסים גם גלישת סרוו עד 28°.
  - **לשונית הקינגפין בלוח** ו**קצה זרוע לוח הגשר** קיבלו קצה מעוגל סביב הקינגפין (R0.7 ו-R0.8) במקום פינות ישרות.
  - **שפת החישוק הפנימית** בחישוקים הקדמיים נכנסה פנימה ב-0.6 מ"מ (הייתה 0.2).
- **מדידות אחרי התיקון:**
  - צמיג לקצה הלוח: 0.79 מ"מ ב-25°, ו-0.42 מ"מ ב-28°.
  - חישוק ללוח: ≥0.29 מ"מ בכל זווית ובכל מהלך.
  - חישוק ללוח הגשר: ≥0.16 מ"מ.
  - בבדיקת ההתנגשויות המלאה (0/0, ±25 ב-0.75 וב-−0.3, בסיס גלגלים 59 ו-66): המגעים חישוק–לוח נעלמו, ואין מגע חדש בין חלקים.
- **הדמיה:** `steer_clearance.png` (מבט על של מסלול הצמיג מול הלוח).
- **לא אומת:**
  - דופן של 0.2 מ"מ FR4 סביב חור הקינגפין בלשונית. זה נשאר כמו קודם, אבל עכשיו רק בנקודה אחת.
  - דופן של 0.3 מ"מ אלומיניום בזרוע לוח הגשר.
  - הצמיג חופף 0.6 מ"מ מעבר לשפת החישוק בצד הפנימי, וצריך להדביק אותו.
  - כשבסיס הגלגלים מכוון ל-59 או ל-66, חופת הרפרנס (61.5) כבר לא מתאימה. זה צפוי, כי בבסיסים האלה משתמשים בחופה אחרת.

## v2.6: מצלמת הנהג (דצמבר 2026)
- **מה נבדק:** עשיתי ray-trace מהעדשה דרך החופה, ורינדרתי את מה שהנהג רואה (`pov_v26.png`, `pov_v26_phone.png`).
  - האפליקציה מציגה את הווידאו ב-`object-fit:cover`. לכן בטלפון לרוחב (19.5:9) רואים רק כ-62% מגובה הפריים, את האמצע.
- **הבעיות שנמצאו:**
  - **זווית:** המצלמה הייתה ישרה (0°), ולכן חצי מהתמונה הנראית בטלפון הייתה תקרה.
    - זה מבזבז שורות ב-QVGA.
    - אור התקרה מושך את החשיפה האוטומטית ומחשיך את המסלול.
  - **אין שמשה ואין קוֹאוּל (cowl):** לחופה אין שמשה קדמית ואין לוח מתחת לשמשה, והפתח נמשך מ-x 12.5 עד x 26.5. מתחת לקו המכסה המצלמה ראתה לתוך הרכב: את המתלה הקדמי ואת הברגים של המגנטים.
- **התיקון:**
  - `CAM_TILT = 6°`: המצלמה מוטה כלפי מטה. הסיבוב הוא סביב העדשה, והעדשה ירדה ל-z 24.8 כדי שהחלק העליון של המודול יישאר במקום שנבדק (29.64).
    - פס המסלול הרלוונטי, 100–1000 מ"מ מהעדשה (‎−1.5° עד ‎−12.6°), נמצא עכשיו במרכז התמונה שנראית בטלפון, וקצה המכסה נשאר בתמונה.
  - **דשבורד:** פלטה של 0.9 מ"מ ב-PA12 שחור מט, חלק מ-`cockpit_module` (צלע מתחתיה ועמוד לדק). היא סוגרת את פתח השמשה מתחת לקו הראייה אל קצה המכסה.
    - הקצה הקדמי נכנס 1.5 מ"מ מתחת לשפת המכסה, במדרגות שעוקבות אחרי השפה.
    - `DASH_Z = 20.85`.
- **מדידות:**
  - דשבורד–חופה 0.359 מ"מ.
  - המצלמה יושבת בעריסה (מרחק 0).
  - בבדיקת ההתנגשויות (0/0, ‏25/0.75) אין מגע חדש בין חלקים.
  - המרווח המינימלי לחופה נשאר 0.33 (לדים קדמיים).
  - **השפעה על latency:** אין. אותו חיישן, אותה רזולוציה ואותו קצב.
- **לא אומת:**
  - שדה הראייה של המצלמה. חישבתי לפי OV2640 עם כ-66° אלכסוני, וב-XIAO Sense שנמכר היום יכולה להגיע OV3660 עם שדה ראייה אחר.
  - נשאר חריץ צר של כמה פיקסלים בין שפת המכסה לדשבורד.
  - צריך לבדוק במצלמה אמיתית על הרכב: אור, חשיפה, ומה בדיוק נראה בטלפון.

## v2.7: caster 4°, O-ring bump stops, and servo choice

**Caster 4° (trail 0.52 mm).** The kingpin tilts back about a pivot at z 4.4.
- The PCB hole is a PTH, Ø1.15. The pin is soldered in a 4° jig.
- The bridge-plate hole moves +0.52 mm in X.
- The knuckle, stub axle, bearings, spring, bush, wheel and tie-rod ball all follow the same axis.
- The knuckle arm is raised by `ARM_X*tan(4°)` and keeps a flat bottom parallel to the PCB, which acts as the droop stop.
- The self-centring is mechanical. It adds no latency or software.

**Bump stops.** A stock NBR O-ring, 1.5 × 0.5, is bonded with CA under each collar.
- It starts at about 0.55 mm of bump and reaches about 40% squeeze at 0.75, so the stop is progressive instead of a hard knock.
- Collar Ø3.0 with a 4° wedge top. Ø3.6 hit the bearing.

**Checks run:**
- collide at 0/0, ±25/0.75, ±25/−0.3 and 0/0.75
- rimlock at ±25/±28 with bump −0.3, 0 and 0.75

**Results:**

| Pair | Result |
|---|---|
| tie rods – PCB | 0.1 mm |
| tyre – PCB | ≥0.40 mm at ±28°, ≥0.50 mm at ±25° |
| knuckle – PCB at droop | 0.03 mm³, negligible |
| O-ring – knuckle at full bump | squeezed, as intended |
| tyre – shell at full lock + full bump | 0.22 mm (was 0.35) |

The tyre-to-shell gap is the tightest on the car.

**Not verified:**
- the O-ring SKU
- that the pillar slides without binding on a tilted pin
- the soldering jig
- the 0.22 mm tyre-to-shell gap on a printed shell

**Servo: decided.** The car uses the Spektrum **SPMSA2005** (A2005, 1.8 g, 16.0 × 15.0 × 8.2 mm, throw 9.1 mm, 0.14 s, 3.2–4.2 V, JST-SHR).
- The SPMAS2000L Long Throw is 22.0 × 16.9 × 8.2 mm. It does not fit without moving the battery PCM, notching the deck and moving the front leg.
- It has the same electrical specs and speed, it is listed as discontinued at one retailer, and its extra throw is unused: we use ±2.62 mm.
- Bench candidate for lower latency: GS-1502 (Goteck), 1.5 g, digital, coreless.
  - Seller data puts it at about 21.4 × 15.2 × 6.0 mm and 0.11–0.12 s.
  - There is no datasheet and no stroke figure, so it must be measured before any CAD change.

## v2.8: metal-printed silver rims

The four rims are now metal-printed (SLM/DMLS) in **Ti-6Al-4V**, with the spokes bead-blasted and the outer lip polished to silver. The geometry is unchanged.

**Masses (from CAD volume):**

| Material | Front rim | Rear rim | 4 rims |
|---|---|---|---|
| Ti-6Al-4V (chosen) | 0.66 g | 0.79 g | **2.9 g** |
| 316L steel | 1.20 g | 1.41 g | 5.2 g |
| AlSi10Mg | 0.40 g | 0.47 g | 1.7 g |

**Why titanium.**
- 316L is the cheapest silver metal, but it is 2.3 g heavier and adds rotating mass on every corner.
- AlSi10Mg is the lightest, but it prints matte grey, and most services want walls of at least 0.8–1.0 mm in aluminium.
- Our walls are 0.5–0.7 mm. Ti-6Al-4V prints thin walls well, polishes to silver, and does not corrode.

**Weight.** Printed polymer rims weigh about 0.6 g for four. The car gets about +2.3 g heavier, roughly 42.8 g without the shell. That is about 0.8 g over the 42 g budget in IMPROVEMENTS_v3.md, so it has to be found elsewhere.

**After printing:**
- remove supports
- ream the front MR52 seats to Ø5.0 H7
- size the rear hex bore to the brass standoff
- bead-blast, then polish the lip

**Not verified:**
- the service's minimum-wall rule against our 0.5 mm lip and spoke sections (ask for a DFM check before ordering)
- the price
- whether the tyre bead holds on a polished metal seat (CA or a light knurl may be needed)

## v2.9: speed classes (firmware v0.4)

See `firmware/SPEED.md`.
- ROOKIE 0.90, PRO 1.25 (main class) and RACE 1.50 m/s.
- The cap is battery-compensated, set by race control only (packet 0x04 with PIN), and calibrated per car.
- A speed-sensitive steering assist keeps lateral acceleration under 0.75–0.95 g. Static rollover is about 1.42 g with either shell (CG 11.6 mm).
- The RALLY01 shell built in v2.9 was **withdrawn** at Asaf's request (it is in git history, commit `85aea2a`). `ref/RALLY_PROTO_01.png` stays as a reference.

## v2.10: GT-R shell back as the default, Subaru shell SB01 added

**Default: `ref/V2.stl` (GT-R), unchanged.** The livery is the old bbox-fraction `render/livery.js`. The shell still goes into the GLB as one indexed mesh (`glb_add_mesh_part`): GLB 11.9 MB.

**SB01: `cad/shell_sb.py` builds `ref/SB01.stl` from Asaf's `ref/sarubaru_Gen2.stl`.** Build with `VEXAR_BODY_STL=ref/SB01.stl python s43v2.py out`.
- **Scale 1.790:** the source arches (y −17.75 / 16.6) land on our 61.5 wheelbase.
- **Height:** an unscaled height would put the cowl at 25.3, above the lens. So z is squashed 0.92 about the axle and dropped 2.0 (roof ~35, cowl ~22).
- **Outer skin only, 1.1 mm.** Voxels at 0.25 mm. The body is filled column by column, and only air reachable from outside counts. Skin deeper than 2.6 mm under each x-slice's convex hull is dropped, which removes the source's inner tunnel and nose block. Below z 2.4 is open. A one-voxel opening removes sheets under ~0.75 mm, so glass remnants do not print as lace.
- **Openings:** our arches (R 9.5), windscreen, and front and rear side windows, with 2.0 mm pillars.
- **Camera sightline. The camera was not moved** (lens x 26.3, z 24.8):
  - The hood drops up to 3.0 mm at x < 6, fading to 0 at x 11, the cockpit front.
  - The cowl lip at 2 < x < 11.5, between the pillars, is trimmed under a plane falling 10° from the lens.
  - The hood scoop is kept whole.
- **Keep-out:** the shell is cleared ≥ 1.6 mm (voxel centres) from the real cockpit module; the mesh has 2.1 mm.
- **Mesh:** smoothed with Taubin on the marching-cubes mesh, then decimated to 120k faces. Taubin after decimation had slid vertices up to 20 mm.
- **Size:** 108.2 × 47.1 × 35.3 mm. About **7.7 g** in PA12 (V2: about 12 g). One body, no open edges.
- **Dropped:** the side mirrors. They are thinner than 0.75 mm and would not print in MJF.

**Camera view (shell only, ray-cast), ground / occluded:**

| View | V2 GT-R | SB01 |
|---|---|---|
| hfov 55, tilt 5° | 22.1 % / 39.6 % | **25.5 % / 36.1 %** |
| hfov 55, tilt 8° | 22.6 % / 45.8 % | **32.4 % / 35.9 %** |
| hfov 90, tilt 5° | 32.4 % / 22.6 % | **37.7 % / 17.3 %** |
| hfov 120, tilt 5° | 26.4 % / 27.0 % | **30.5 % / 23.3 %** |

**SB01 clearances (WB 61.5).** No contact at 0/0, at ±25° with bump +0.75, or at 25° with −0.3.

| Part | Smallest gap to SB01 |
|---|---|
| front tyres, full lock + bump | 0.70 mm |
| rear magnets | 0.74 mm (auto-fitted studs) |
| front magnets | 0.81 mm (auto-fitted, top 15.4) |
| cockpit module | 2.1 mm |

At WB 59 there is no contact. At WB 66 the rear pod, lamp board and LEDs touch, the same as V2: both shells are built for 61.5.

**Renders:**
- GT-R: `out_v2/renders/gtr_hero.png`, `gtr_side.png`, `gtr_rear.png`
- SB01: `out_v2/renders/sb01_hero.png`, `sb01_side.png`, `sb01_rear.png`

**Not verified:**
- **The livery on SB01.** It is the GT-R livery laid out by bbox fractions. On SB01, GLANCE is cut at the A-pillar and the eagle lands on the hood scoop. A livery laid out for this shell is still to do.
- **The print:** 1.1 mm walls and the wing in PA12 MJF.
- **Lamp alignment on SB01:** the front and rear LEDs are not aligned to its lamp shapes.
- **A small crease across the nose**, from the source mesh.
- **Rights.** `sarubaru_Gen2.stl` is a downloaded model, and its licence is unknown. The shape reads as one production rally car (Subaru trade dress). Before any shell is sold, confirm the STL licence and have an attorney check the design rights. The same applies to the GT-R reference V2.stl.
