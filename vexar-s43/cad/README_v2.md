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

## בסיס גלגלים מתכוונן 61.5–66 מ"מ (v4.5; היה 59–66)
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
| אחורי | 17.6–25.6 | 22.4 | M2×8 | מלמטה, ישר מתחת ללוח הזנב |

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
- `out_v2/VEXAR_S43_v2_chassis.step.gz`: שלדה בלבד ל‑CAD (בגיט דחוס, כי הקובץ 48 MB; `gunzip -k`)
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
- A speed-sensitive steering assist keeps lateral acceleration under 0.75–0.95 g. Static rollover is about 1.42 g with the GT-R shell (CG 11.6 mm), about 1.25 g in practice.
- The RALLY01 shell built in v2.9 was **withdrawn** at Asaf's request (it is in git history, commit `85aea2a`). `ref/RALLY_PROTO_01.png` stays as a reference.

## v2.10: GT-R shell only

At Asaf's request the car stays with the GT-R reference shell `ref/V2.stl` and its livery (`render/livery.js`).
- The RALLY01 shell (v2.9) and the Subaru shell SB01 are withdrawn. Both are in git history: RALLY01 in commit `85aea2a`, SB01 in commit `bb590be`.
- The shell goes into the GLB as one indexed mesh (`glb_add_mesh_part`): GLB 11.9 MB.
- Renders: `out_v2/renders/gtr_hero.png`, `gtr_side.png`, `gtr_rear.png`.

## v2.11: drive simulation and camera check (firmware v0.5)

**Drive simulation** (`firmware/tools/drive_sim.py`, results in `drive_sim_results.json`, details in `firmware/SPEED.md`).
- The firmware loop runs on the real track with logged video latency, a 250°/s servo and a modelled driver.
- Found and fixed a bug: the v0.4 steering assist multiplied the command by `steerFrac`, so steering gain changed with speed. In v0.5 it is a cap (1:1 below it), with expo 0.7 (ROOKIE) / 0.5 (PRO, RACE).
- ROOKIE cap is now 0.75 m/s.
- Offs per lap, PRO with a pro driver: 4.23 → 0.23. Panic test (full throttle, then full lock) stays at or under 0.95 g in every class but OPEN.
- Firmware v0.5: `firmware/bin/vexar_v0.5.bin`. It compiles with no warnings but has not run on hardware.

**Ramp check** (`cad/ramp_check.py`, `out_v2/ramp_check.json`).
- The underside is rolled over a 10% ramp. The GT-R nose lip (x −20.5, z 2.4) is the first contact.
- A sharp break leaves 0.37 mm and scrapes at +0.75 bump. Spec: every break rounded to R ≥ 1200 mm. That gives 1.68 mm, or 0.68 at full bump (see `track/README.md`).

**Camera check** (`cad/fpv_check.py`, `out_v2/fpv_check.json`, renders `out_v2/renders/fpv_*_cam.png` / `fpv_*_phone.png`).
- Rendered from the lens itself (x 26.3, z 24.8, tilt 6°, not moved), OV2640 hfov 55° / vfov 42.7°.
- The ground is a texture of the real track, placed at poses from the drive sim (straight at top speed, braking, peak lateral g) plus a flat calibration grid.
- The optical axis meets the ground 236 mm ahead.
- Horizon: 36.5% from the top of the full frame, 28% on a landscape phone (cover crop keeps rows 19–81%).
- The hood covers everything below 7.2° down (frame row 53%, phone row 54%). The road is seen from 196 mm ahead of the lens (about 150 mm ahead of the nose) out to the horizon.
- Pitching ±5.7° (on the ramps) keeps the horizon on the phone screen (rows 7%–49%).
- Verdict: aimed correctly. The full road band sits inside the phone view with margin; tilting changes only how much sky versus hood is shown, not the road band.
- The viewer's driver-cam view now uses the real lens pose (it still had z 25.4 / fov 60).
- **Not verified:** image orientation (`set_vflip(0)`, `set_hmirror(0)`) depends on how the module is mounted, so check it on the first car. OV3660 has a different FOV.

## v2.12: hood share 30% and a hood ad (firmware v0.6)

- What fills the bottom of the camera image is not the hood. It is the base of the windscreen frame, at CAD x 10–12.7, z 21.6–22.7, only ~14 mm in front of the lens (UV and world-position passes in `render/index.html`, `shot({uv:1..4})`).
- Its top edge sits at frame row 51.3% at the centre and 53.8% at the sides. The true hood is hidden behind it.
- The driver page (`firmware/vexar_car/web.h`) now uses `object-fit: cover` with a computed `object-position`. The body takes 30% of the screen on any landscape phone (it was ~46% on 19.5:9). The camera is not moved, and the change is CSS only.
- Hood ad: a canvas overlay with the same crop. It is clipped to the body edge, 2% below it, and has a sponsor name (`AD`).
- A physical sticker there would be out of focus. By my estimate (f ≈ 2.5 mm, f/2.8, focus at infinity) the blur is ~0.16 mm on the sensor, about 4% of the frame width. The sponsor's physical decal belongs on the exterior for the broadcast cameras.
- Screens: `out_v2/renders/hood_ad_phone_*.png` (Chromium, real `web.h`, sim frames).


## v2.9: DfAM for printing

- The gearbox is now **one solid**. Before, the motor tube was a separate body, 1.1 mm from the well.
- The wall behind the worm thrust ball went from 0.3 to 1.2 mm. The front bulkhead legs went from 0.15–0.25 mm walls to 0.85 mm. Debris solids were removed from the cockpit and the rack bar.
- Full detail and the open items: [MANUFACTURING_3D.md](MANUFACTURING_3D.md). The check script is `dfam_check.py`.

### v2.9b: the open printability items closed

- Collars are turned brass, the isolators are stock silicone, and the wordmark is pad-printed: none of these are printed now.
- Wall fixes: knuckles 0.9, pod (window, floor, front, back wall, shoulder), crash box rabbet, cockpit legs Ø2.8 and spine, rack bar 2.4.
- Below the 0.8 rule by area: cockpit 0.6%, crash box 0.6%, rack 0.5%, pod 2.4%.
- Renders: `out_v2/renders/v29_hero.png`, `v29_rear.png`, `v29_front.png`, `v29_exploded.png`, `v29_shell.png`.

## v3.1: retail-ready wheels, Ti parts, fixes found in review

### Docs
- `DRIVETRAIN.md`: the power path, why a worm, all 6 ball bearings.
- `WHEELS_TYRES.md`: fixed interface vs free design zone, print rules per material.
- `METAL_PLAN.md`: which parts are metal and why, with the mass numbers.
- `INTERFACES.md`: swap-safe interfaces and the draft spare-parts catalogue.
- `SHELLS.md`: the real-proportion rule; the Subaru measured against the real car.

### Changes
- **Centre-lock Ti M2 nut on all 4 wheels.** The closed face is 0.4 (it was 0.25, and the axle end ran into it). Axles stop 0.15 short of the drill bottom, with 1.25 mm (3 threads) engaged.
- **Rim hub tube Ø6.0.** The inboard front 682 had no seat, and the rear hex engaged only ~1.5 mm.
- **Tie rods 1.0 higher.** They ran inside the arm and bar eyes; now they pass over them and the Z-bend drops through. Holes are 1.0 (knuckle, with the caster tilt) and 0.9 (bar) for the 0.8 wire.
- **Knuckles and front bulkhead are SLM Ti-6Al-4V** (+0.69 g). The rack bar stays PA12, because it clips on the servo.
- **Realistic 8520 motor and SPMSA2005 servo.** End bell and lamp leads now clear the pod.

### Checks
- Overlap at steer 0 / ±25: only intended contacts remain: threads, press fits, motor tabs, and the wire bearing in its hole (0.001).
- DfAM: rims pass (Ti wall ≥ 0.45). The pod is still at 2.4 % below 0.8, as before.

### Not verified
- Whether the right rear nut can back off under drive torque (both nuts are right-hand thread).
- Prints of any Ti part.
- The Subaru surface (rejected, see `SHELLS.md`).

## v3.2: RX-1 "Negev", the original VEXAR shell (2026-12-19)

### Why
- The GT-R and Subaru shells copy real cars' designs. They cannot be sold (`../PRESENTATION.md`, "own the glass").

### Changes
- **New shell `ref/RX1.stl`**, built by `shell_rx1.py` from rally ideas (short overhangs, pumped arches, roof scoop, louvres, wing, mud flaps). It is now the default `BODY_STL`.
- **Brand in the surface:** chrome eagle on the hood and the tail; the VEXAR wordmark on the wing.
- **Ground clearance:** every shell edge ≥ 3.0 mm; nose underside 6.5, tail 7.0.
- **Lamp tunnels** are cut after the cavity, so the LED light paths stay open.
- The assembly `out_v2/VEXAR_S43_v2.glb` and the STEP were rebuilt with RX-1.

### Checks
- `shell_check.py ref/RX1.stl`: **PASS** (watertight, wall p5 1.02, magnets 16.7 / 23.8 in range, tightest 0.65, 10.1 g).
- Ramp: sharp crest at bump 0.29 (the GT-R touched); R 1200 static 1.95. The limit is now the chassis nose, not the shell.
- Camera: 43.5 % road, same −7° hood line as before. **The camera was not moved.**

### Not verified
- Print, and whether the 0.3 mm debossed marks read on MJF.
- The owner's approval of the form.
- Kerbs and objects other than ramps.


## v3.3 "Atelier": luxury meets sport, wiring in the model, falcon-head brand (2026-12-19)

Details: `ATELIER.md`.

**What changed**
- **Cockpit cover:** PA12, satin black, 0.59 g. It carries the falcon head and the coachline in teal enamel, louvres over the XIAO, and a wiring window in the left wall.
- **CMF ledger:**
  - polished Ti rims;
  - bead-blast Ti knuckles and bulkhead;
  - brushed 6061 plates;
  - black-zinc magnet nuts;
  - black shrink-wrapped cell with a silver label;
  - black zirconia tail badge. Alu sat 5 mm from the antenna; the keep-out is 15.
- **Deck badge** now carries the VEXAR wordmark.
- **Brand (owner, "ראש בז"):** falcon head, primary teal `#268E93`, everywhere (`../brand/BRAND.md`).
- **Antenna coax:** re-routed from the real U.FL along the board edge.

**Wiring**
- 4-layer PCB route (`pcb_route.py` → `pcb_routes.json`), in the model as copper parts `cu_*`.
- 8-wire XIAO harness: `wire_h_*`.
- The servo, motor and rear-lamp leads end on their pads.
- The passives moved off the DRV8833 traces.
- Render mode: `{"wiring":1}`.

**Checks**
- RX-1 gate PASS: min 0.63 at the cockpit cover, harness 1.06.
- Cover DfAM ok: 1.8 % of the area below 0.8.
- Every wire checked against every part: only the intended contacts remain.

**Power supply decision**
- Finding: the TPS63802 is in the BOM and the CAD, but no net feeds it or uses it. The cell feeds the XIAO BAT pads (onboard charger and LDO).
- Decision, latency first: a reset during a launch costs a whole race, so the TPS63802 will supply the XIAO and camera 3V3, as originally intended.
  - VSYS (after the switch) feeds the TPS63802 input. Its 3V3 output goes to the XIAO 3V3 pin through the harness BAT wire.
  - The XIAO BAT pads are no longer connected to the cell.
  - Charging moves to an MCP73831 on the chassis, fed from VBUS.
  - Side effect: charging works with the switch off as well.
- **Not yet in the CAD and route.** That is the next PCB change. Until then, the model is the current wiring of firmware/README.

**SB-04W** (Subaru WRC look study): parked. Owner, 2026-12-19: "continue with RX-1 only". The files stay for reference (`SHELLS.md`).

## v3.4: metal chassis, RX-1 new face and tail, the VEXAR livery (2026-12-19)

Owner requests of the day, each one done:

**Metal lower chassis** ("I prefer the lower chassis not to be PCB but metal"). The 1.6 mm FR4 board becomes a stack of the same 1.6, so every interface, part height and the camera stay where they were:

| Layer | z | What |
|---|---|---|
| `chassis_plate_al` | 3.6–4.5 | 6061-T6 0.9 mm, CNC/laser cut, hard black anodise (insulating). The structure. |
| `chassis_iso_film` | 4.5–4.6 | polyimide 0.1, PSA both sides: no short even through a scratched anodise |
| `pcb_chassis` | 4.6–5.2 | 4-layer 0.6 FR4 wiring board (F signals, In1 GND, In2 BAT/VSYS, B GND), the same outline and holes |
| `plate_engrave_*` | underside | the falcon + VEXAR lockup, S-43, No. 001, the wheelbase scale and the Atelier lines, laser-engraved through the anodise (bright aluminium on black) |

- **Why it is safe now** (the earlier reasons for FR4 were shorts and RF). Shorts: anodise plus film, and the plate is bonded to GND at the 4 cockpit-leg screws (anodise masked under the plated rings), so it never floats. RF: the antenna is a vertical λ/4 element whose base is 10.8 mm above the plate. Under it the In1 GND plane already sat at the same distance, and a ground plane under a vertical monopole is its counterpoise. The 15 mm metal keep-out stays for metal *beside* the element (the zirconia tail badge). **Not verified: a range test with the plate fitted** (on the test plan).
- The 4° caster pins press into the plate (drilled at 4°, reamed Ø0.98): steel in aluminium, stiffer than a solder joint in FR4.
- Mass, plate area A: FR4 1.6 = A·2.96 mg/mm²; the new stack = A·3.68 (Al 2.43 + FR4 0.6 1.11 + film 0.14), so +24% on the chassis board.

**RX-1 front and rear** ("significantly improve the look"), then four more owner notes. The details are in the `shell_rx1.py` docstring.
- **Front and rear:** in the spirit of a 70s muscle car (the owner sent a photo "as inspiration"); the face is ours, not that car's. Shark nose, a full-width deep mouth with round lamps on the chassis LEDs, a horizontal grille, a bright bumper blade and a black chin lip. The hood has a centre power dome, closer to the photo.
- **Rear, redone (v3.4e)** after "I don't like the rear" (owner photos of a front-engine supercar, as inspiration only): a smooth body-colour tail; one dark "falcon-eye" socket per side, pointed inboard, holding the two round lamps; the falcon debossed between them; the ducktail as the lip; a wide black diffuser (0.8 mm deep, |y| < 15) with five fins. No fake exhausts: the car is electric.
- **Front slope:** 50% gentler.
- **Width:** never wider than the wheels. Shell width 41.9 against 42.5 over the rear tyres.
- **Flares:** crisp body-to-flare joints, and a haunch rising into the rear flare.
- **Scoops:** on the roof, the hood (1.1 proud: the camera looks over it) and the rear flares.
- **Body cut:** to the owner's red lines (three markups): a side profile at 4.3–5.0 above the ground, no skirts left near the arches.
- **Wheel gap:** elliptical arch openings that hug the tyre, as small as the gate allows at full steer and bump.
- **Wing:** removed; the ducktail carries the VEXAR wordmark.

**Livery** (owner's reference image, colours and graphics only): white body, teal #268E93 lower sweep rising to the rear with three claw strokes, teal arch outlines, twin hood stripes, a roof-to-tail centre stripe, and the falcon disc plus VEXAR RACING on the doors. The livery is in `render/paint_rx1.py`, as vertex colours for the renders. It would be printed as a waterslide/vinyl set (not made yet).

## v3.5: lower rear magnet mount (2026-12-19)

Owner: "the rear magnet mount on the chassis is too high and forces the shell to be high."
- **Tail plate down 5.1 mm:** z 14.4–15.6 → 9.3–10.5 (`TAIL_Z` 11.1 → 6.0). The worm-well back wall keeps its top at 16.3 (it carries the worm thrust ball).
- **Rear magnets outboard:** y ±9.6 → ±14.0, beside the board (half width 12.8) instead of over it, so the stud can run down to z 2.5 at any wheelbase 59–66. The stud is now an M2×8 (was ×10). Magnet top 13.6–19.6 (was 18.7–26.7). The stud is still set from below with the hex key.
- **Rear LEDs** down with the plate: z 16.7 → 11.6. The lamp board is 2.4 tall.
- **RX-1** follows: tail sockets, falcon and diffuser moved with the lamps; two Ø4.8 pads reach down to the outboard magnets (seat 17.1).
- **Checks:** RX-1 gate PASS (clearance 0.49, rear magnets 0.70, antenna 0.53, wall p5 0.99, rear magnet seat 17.1 inside 13.6–19.6). Part-to-part check at WB 59 and 66 with the studs at both ends of their range: no new contacts against v3.4. Car build OK.
- **Now the highest item behind the cabin is the antenna's top arm** (z 24.6 → 21.4 between x 56.7 and 69.6). Lowered in the next step (below).
- **Not verified:** a printed pod; the outboard bosses' stiffness under a rear hit.

### v3.5: the dash tray under the camera is removed

Owner: "remove the tray under the camera." The 0.9 mm dash at z 20.85 (x 11–27, v2.6, made for the GT-R shell, which had no cowl), its rib and its post are gone (`DASH = False` in `s43v2.py`).
- The chassis is now free of parts from x 11 to 26 above z ≈ 18 (the front magnets and the steering are lower).
- **Effect on the driver** (`fpv_check.py`, renders `fpv_*`): the track view is unchanged; the bottom quarter of the phone image now shows the front magnet studs and the steering under the hood edge. A shell closes this with its own cowl (`shell_kit/README.md`, rule 6). RX-1 has none.
- RX-1 gate PASS (unchanged numbers), car build OK.

### v3.5: antenna raked back

Owner: "make the antenna at a slight angle backward." Goal: drop the highest point behind the cabin without losing the link (latency: a weaker link means retries).
- **Geometry** (`ANT_PTS`, `ANT_RAKE` in `s43v2.py`): feed (56.7, 12, 15.3 → 14.5), 0.7 above the deck. Mast raked 8° back to the knee (57.9, 12, 23.0), then the arm to (71.5, 9, 21.4), turned 3 mm inboard so it passes inside the rear magnet seat. Top of the wire: 24.9 → 23.3, now under the cockpit cover (23.8).
- **Same electrical length** (22.6 mm), so the tuning start point is unchanged (trim on test).
- **Polarisation:** a current-weighted sum along the element (I ∝ cos) gives the same vertical moment as before (7.31 against 7.32). The horizontal part grows a little (5.6 → 7.4), from the longer arm. A straight raked element with the same length would have stood 34 mm high. Dropping the tip instead (an arm bent down to the tail) halved the vertical moment, so it was rejected.
- **The spine** is now a fin raked with the mast, top 25.0 → 22.4.
- **Not verified: range test.** It was already on the test plan for the metal plate; run both together.

### v3.5: plug-in modules for quick assembly

Owner: "build the layout for simple, quick assembly." Every module is built and bench-tested on its own, then plugs in. Full procedure: [`ASSEMBLY.md`](ASSEMBLY.md).
- **Three keyed plugs** on the chassis board (`CONN` in `s43v2.py`): J1 JST-SH 3p servo (x 18.4-22.8, left), J2 JST-SH 2p front lamps (at the nose), J3 JST-PH 4p rear pod = motor + rear lamps in one plug (x 13.4-23.4, right). Each has a different pin count or pitch, so none can go into the wrong socket.
- **The cell** swaps on the existing in-line 1.25 mm plug.
- **Layout moves:** TPS63802 and its cap moved forward (x 8-13) to free the copper for J3. `pcb_route.py` re-routed: all nets routed, no issues. Firmware pins unchanged.
- **Why the motor plug is at the front and not by the pod:** the axle moves with the wheelbase (59-66). A plug at x 56-60 hits the pod at WB 59. One PH-4 at x 13-23 is clear over the whole range and steer ±25.
- **Final assembly:** 19 solder joints → 8 (the XIAO harness only).
- **Checks:** interference at WB 59 / 66, steer ±25: only the intended contacts. Shell gate rerun.
- **Not verified:** JST envelopes against the datasheets, real assembly time, the harness is still soldered, the crash box / spine leg / pod still screw in from below (one flip).

### v3.5: brand v2, VEXAR Micro Motorsport

Owner, 2026-12-22: "this is the new branding, apply it everywhere." Source: `../brand/BRAND.md`.
- `brand_vec.py` re-traced from the owner's sheet. The keys are: `emblem*` (Apex V), `lockup_*`, `wordmark`, `tagline`.
- **Chassis:**
  - Cockpit cover: Apex V 9 mm, debossed 0.25, with three enamel fills (silver V, volt swoosh plus coachline, blue swoosh).
  - Underside: the lockup is laser-engraved, and MICRO MOTORSPORT is at the nose.
  - Wheel nuts: Ti anodised signal blue.
  - Sidewall letters: volt ink.
- **RX-1 shell:**
  - Apex V debossed on the hood (10 mm, upright seen from above) and the tail (4.4 mm). VEXAR stays on the ducktail.
  - Livery v4: obsidian body, volt sweep plus blue swoosh, door number 43.
  - Colourways: `VEXAR_LIVERY=team|blue|mono`.
- Earlier sections on this page that mention the eagle, falcon or teal are history.

## v3.6: RX-1 face, tail and proportions (owner, 2026-12-22)

- **Front**, drawn from a modern rally-hatch face: slim angular lamp slots over the chassis LEDs joined by a narrow upper grille, with the **Apex V in its centre** (owner: "my V instead of their badge"), a big trapezoid lower grille with a 1.2 mm mesh, vertical corner intakes and the black splitter. The old full-width muscle mouth and bright blade are gone.
- **Rear**, drawn from a 70s mid-engine rally tail: two round lamps a side straight in the body-colour face, and a black band across the tail carrying the VEXAR wordmark.
- **Proportions** (owner: "the hood is too long and deformed; the rear is very high, take 30 % off"):
  - The cowl moves from x 14.2 to x 4.0, so the hood goes from 35 to 25 mm, about a third of the length (cab-forward hatch). The power dome and hood scoop are removed, leaving one clean surface. The face is upright with a rounded top edge.
  - The tail face drops from 22.5 to 15.8 mm tall (−30 %) and the deck from z 26.9 to z 20.2. A short steep hatch, (44, 31.6) to (63, 23.2), replaces the long fastback.
  - The antenna arm follows the lower deck: its end moves from z 21.4 to z 17.2, and its length goes from 14.0 to 14.2 mm.
  - The mirrors move to the new A-pillar base. The fuel cap goes to z 19.0.
- **Gate** (`shell_check.py ref/RX1.stl`): PASS. Wall p5 1.00, magnets F/R PASS, clearance min 0.49, camera view covered 41.3 % (was 48.4 %: the lower cowl opens the view). All 4 lamp paths are CLEAR. PA12 mass is 8.9 g (was 9.6 g).
- Renders: `out_v2/renders/rx1_v36_{front,rear}.jpg`, the profile before/after in `rx1_v36_profile.png`, and the painted faces in `rx1_v36_faces.png`.
- Not verified: the three.js livery still shows streaky paint edges (a vertex-colour resolution limit), and the Blender finals were not re-rendered.

## v3.8: no custom PCB, stock modules and a routed harness (owner, 2026-12-23)
Owner: "Why a board from JLC? Cancel it. Find suitable parts online and adapt the chassis."
- **One 6061-T6 plate, 1.6 mm** (SendCutSend 0.063" stock) replaces the 0.9 plate + 0.1 film + 0.6 wiring PCB. The stack is the same thickness, so no interface height moves (camera, ride height, kingpins). Kingpin hole 1.12 in the plate.
- **Motor driver: Pololu MP6550 carrier #4733** (12.7 × 15.2, 2.5 A limit). It stands on edge right of the cockpit (x 18.0–33.2; the pod's front wall reaches x 33.6 at WB 59), bonded with VHB to a new 0.8 cockpit wall with a 0.8 ledge. A 220 µF cap sits on VIN/GND.
- **3V3 from the XIAO's own regulator.** The separate buck-boost and the switch are gone; the battery plug is the switch.
- **In-line PicoBlade plugs** (2p battery, 3p front lamps, 4p rear pod) and an SPMA2000 servo lead. Each plug has a different pin count, so none can go in the wrong socket.
- **Pre-wired 0603 LEDs** on PA12 carriers (`lamp_carrier_front/rear`) replace the FR4 lamp boards.
- **Harness: 22 wires + 4 sill drops, 721 mm in all**, routed by `harness_route.py`, a 3D search through the free space of the model (0.25 mm voxels, shell included, one wire at a time; wires may touch but never pass through each other). The occupancy is the union of the model at steer 0, ±12 and ±25, so no wire sits in the steering's sweep. A final pass against the exact shell mesh keeps every wire ≥ 0.32 from the shell (the gate wants 0.3). The pod plug's 4 contacts are one row at the PicoBlade 1.25 pitch; the old diagonal put contact 4 outside the plug, 0.04 from the shell.
- **The pod-side wires** (motor, rear LEDs) are routed again at WB 59 and 66 (`harness_routes_wb59.json`, `_wb66.json`), because they cross chassis parts on the way to the moving pod and no single shift fits. The model takes the nearest stored route. Cut them to the WB-66 length: motor leads 12 mm, rear LED pairs 68 / 54 mm.
- **Cockpit cover:** a 2.1 × 3.3 wiring notch in the right wall over the XIAO 3V3 pin (the VCC lead left through the wall).
- **`_path` (wire solids):** a sweep round a turn tighter than its radius gave an invalid solid, and booleans on it returned garbage (a 2.6 mm³ wire "overlapping" a screw by 11 mm³). It now drops points closer than one diameter, tries fillet radii from large to none and keeps the first valid sweep; all 28 wires are valid at WB 59 / 61.5 / 66.
- **Gate** (`shell_check.py ref/GX1.stl`): **PASS**. Clearance min 0.33 (front tyre at steer −20 / bump 0.6, as before); the nearest wires are the sill drops at 0.34. Walls p5 0.97, magnets F/R PASS, camera view covered 47.3 %.
- **Checks:** exact centreline check (`hcheck`): no wire inside any part; worst wire-to-wire −0.034 mm (touching, at tessellation level). OCC overlap of all new parts and wires at WB 59 / 61.5 / 66 and steer 0 / ±25 (the routes before the last shell pass also at ±12): no wire enters a part; what remains is the motor leads at the motor tabs (that is the solder joint), the M1.4 screws in their cockpit pilot holes (0.03) and the antenna in its groove (0.0014), both from before. Wire-to-wire OCC overlaps are all under 0.2 mm³ (touching). DfAM: the new parts pass (lamp carriers 0 %, cockpit cradle wall 0.8).
- **Open:** the Pololu pinout and price are not verified (pololu.com is not reachable from here); PicoBlade is 1 A per pin against a 2.5 A motor peak (check the heat, or double the pins); the slack loop of the pod-side wires at short wheelbase is not modelled; `pod_housing` (4.4 % of its surface under 0.8) and `cockpit_cover` (2.2 %) were already thin before v3.8 and stay open. `mass.py` is for v1 and was not rerun.
- Image: `out_v2/renders/s43_v38_harness_map.png`.
