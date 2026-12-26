# VEXAR S-43: רשימת חלקים (BOM) לשאסי

![S-43 chassis v4.0](../out_v2/renders/s43_v41_hero.jpg)

גרסה: 2026-12-24, שאסי v4.0. המחירים בדולר ליחידה, בהזמנה של כ‑100 מכוניות.
- הטבלה נוצרת מ‑`cad/bom.py`. המקור הוא הסקריפט: מעדכנים בו ומריצים `python cad/bom.py`. הסקריפט כותב את `cad/BOM.csv` ואת הטבלה כאן.
- החופה WR-1 **לא** כלולה: היא בהקפאה משפטית עד אישור עורך הדין.
- החשבון לא כולל עבודת הרכבה, משלוח, מכס ומע"מ.

## מקרא סטטוס
- **Q**: המחיר נראה בעמוד המקושר. זו תמונת מצב, והמחיר משתנה.
- **E**: הערכה שלי. חל על חלק מותאם, או על עמוד שלא הציג מחיר. צריך הצעת מחיר.
- **SV**: המק"ט המדויק לא אומת. מידה, קדח או אורך עוד פתוחים.

## v3.8: בלי לוח מודפס מותאם
הלוח בהזמנה מיוחדת (JLC/PCBWay) בוטל. במקומו:
- **פלטת 6061 אחת בעובי 1.6** (מלאי 0.063" ב‑SendCutSend). זה בדיוק העובי של הערימה הישנה (0.9 + פילם 0.1 + לוח 0.6), כך שאף גובה בשלדה לא זז: לא המצלמה, לא גובה הנסיעה ולא הקינגפינים.
- **בקר מנוע מוכן**: Pololu MP6550 ‏(#4733), עומד על הצד מימין לקוקפיט ומודבק ב‑VHB לקיר שנוסף בקוקפיט.
- **3.3V מה‑XIAO עצמו**: הממיר המובנה בלוח. הממיר הנפרד והמתג בוטלו. התקע של הסוללה משמש כמתג.
- **רתמת חוטים** ממוצרי מדף: 22 חוטים ו‑4 ירידות. המסלולים חושבו ב‑`cad/harness_route.py`. החוטים נוגעים זה בזה אבל לא חודרים, ואף חוט לא נכנס לחלק.
- **תקעים in-line** מסוג PicoBlade: ‏2p לסוללה, ‏3p לפנסים הקדמיים ו‑4p לתא האחורי. מספר הפינים שונה בכל תקע, אז אי אפשר לחבר לא נכון.
- **לדים עם חוט מוכן** על תושבות PA12 במקום לוחות FR4.

## דגלים שנמצאו בבדיקה (לפני הזמנה)
1. ~~הלוח 4 שכבות 0.6~~: בוטל ב‑v3.8, אין לוח. **במקומו**: המחיר של Pololu נמצא בחיפוש ($4.63 ב-100 יחידות). פיני הלוגיקה (VCC/SLEEP) לא אומתו. את זה צריך לבדוק על החלק לפני הלחמה.
2. **הסוללה**: לא מצאתי מוצר מדף אחד שהוא 702030 עם PCM ושקע 1.25. קונים תא עם PCM מיצרן תאים ומלחימים PicoBlade. החלק המקושר (Ampul) הוא **בלי PCM**, והוא שם רק כייחוס למידה ולמחיר.
3. **התמסורת**: תולעת m0.3 עם קדח 1.0 וגלגל 20T POM לא נמצאו כמוצר מדף מדויק. ל‑NWSL יש m0.3 בקדחים 1.5/2.0. צריך לבדוק את קוטר הציר של ה‑8520 ולהתאים, או לקדוח/להלביש.
4. **תותבי הקינגפין**: בצינור Albion MBT16 בקוטר 1.6 הקוטר הפנימי 1.4 (דופן 0.1), ולא 1.0 כמו שצריך. צריך למצוא צינור 1.6×1.0 או לחרוט תותב.
5. ~~פלטת 0.9~~: נסגר ב‑v3.8. הפלטה היא 1.6, עובי מלאי.
6. **אורכי ברגי M1.4** לא כתובים במסמכים. צריך לקבוע אותם מה‑CAD לפני הזמנה.
7. **המצלמה**: OV5640 הוא החיישן במפרט. אם אצוות ה‑Sense כבר מגיעה עם OV5640, שורה 2 יורדת (פחות $11.99).
8. ~~הפילם~~: בוטל ב‑v3.8. אין לוח, אז אין מה לבודד.
9. **מאריך הסרוו SPMA2000**: לא מצאתי מקור. צריך לבדוק את סדר הפינים, כי בכבלי JST-SH פין 1 ופין 3 יכולים להתחלף.
10. **אורכי החוטים לתא האחורי**: הם נחתכים לפי בסיס הגלגלים הארוך (66): כבלי המנוע 12 מ"מ, זוגות הלדים האחוריים 68 ו‑54 מ"מ. בבסיס קצר (59) העודף נשאר לולאה קטנה, וזה עוד לא ממודל.
11. **זרם דרך PicoBlade**: ‏1A לפין מול שיא של 2.5A במנוע. צריך למדוד חום, או להכפיל פינים.

## הטבלה

<!-- BOM:START -->
| # | Group | Part | Spec | Qty | Unit $ | Line $ | Status | Link |
|---|---|---|---|---|---|---|---|---|
| 1 | Electronics | XIAO ESP32S3 Sense | Seeed 113991115, board + Sense camera board, ext. antenna in box | 1 | 13.99 | 13.99 | Q | [link](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) |
| 2 | Electronics | Camera OV5640 for XIAO Sense | Seeed 114993115, the spec sensor (rules 0.2) | 1 | 11.99 | 11.99 | Q | [link](https://www.digikey.co.uk/en/products/detail/seeed-technology-co-ltd/114993115/21277047) |
| 3 | Electronics | Antenna 2.4 GHz FPC + U.FL | in the XIAO box; spare = Molex 146153-0100 (100 mm coax) | 1 | 0.00 | 0.00 | Q | [link](https://www.digikey.com/en/products/detail/molex/1461530100/5455886) |
| 4 | Electronics | Motor driver module | Pololu #4733 MP6550 carrier 12.7x15.2, VIN 1.8-22 V, 2.5 A limit (ISET 2k) | 1 | 4.63 | 4.63 | Q | [link](https://www.pololu.com/product/4733) |
| 5 | Electronics | Driver bulk cap | 220 uF 6.3 V polymer, case B 3528, KEMET T520B227M006ATE025, soldered on the carrier's VIN/GND | 1 | 0.30 | 0.30 | E | [link](https://findchips.com/search/T520B227M006ATE025) |
| 6 | Electronics | Front lamp plug | Molex PicoBlade 3p in-line: 51021-0300 + 51047-0300 + crimps (pin 2 blank: keying) | 1 | 0.35 | 0.35 | E | [link](https://www.lcsc.com/search?q=51021-0300) |
| 7 | Electronics | Rear pod plug | Molex PicoBlade 4p in-line: 51021-0400 + 51047-0400 + crimps (motor x2, lamp, GND) | 1 | 0.40 | 0.40 | E | [link](https://www.lcsc.com/search?q=51021-0400) |
| 8 | Electronics | Servo extension | Spektrum SPMA2000 3 inch ultra-micro servo extension, cut: mates the servo's JST-SHR plug | 1 | 5.99 | 5.99 | Q | [link](https://www.spektrumrc.com/product/spektrum-extension-lead-ultra-micro-3/SPMA2000.html) |
| 9 | Electronics | Battery in-line plug | Molex PicoBlade 51021-0200 + 51047-0200 + crimps | 1 | 0.30 | 0.30 | Q | [link](https://lcsc.com/product-detail/Housings-Wire-To-Board-Wire-To-Wire_MOLEX-510470200_C505086.html) |
| 10 | Electronics | Front LEDs | pre-wired 0603 white on micro litz (EVE Modeler T0603 class) | 2 | 0.40 | 0.80 | E | no source yet |
| 11 | Electronics | Rear LEDs | pre-wired 0603 red on micro litz (EVE Modeler L0603 class): tail + brake | 2 | 0.40 | 0.80 | E | no source yet |
| 12 | Electronics | Harness resistors | axial 1/8 W in heat-shrink: 2 LED resistors + 100k/100k cell divider at the XIAO | 4 | 0.02 | 0.08 | E | [link](https://www.lcsc.com/search?q=axial%20resistor%201%2F8W) |
| 13 | Electronics | Harness wire | black: 30 AWG Kynar wire-wrap OD 0.50 (signals) + 28 AWG PTFE OD 0.66 (power), routed by harness_route.py | 1 | 0.40 | 0.40 | E | [link](https://www.mcmaster.com/wire/) |
| 14 | Electronics | Harness sundries | 1 mm heat-shrink, printed wire sleeves, black PET tape round the plugs, 0.6 VHB strip (driver), tinned GND loop under one leg screw | 1 | 0.15 | 0.15 | E | [link](https://www.mcmaster.com/heat-shrink-tubing/) |
| 15 | Power | Battery 1S LiPo | 702030 class ~300 mAh, >=15C, WITH PCM | 1 | 9.10 | 9.10 | SV | [link](https://ampul.eu/en/battery/4616-li-pol-battery-300mah-37v-702030-25c) |
| 16 | Power | Battery finish | matte black PVC heat-shrink + kapton + silver foil label | 1 | 0.20 | 0.20 | E | [link](https://www.mcmaster.com/heat-shrink-tubing/) |
| 17 | Drive | Servo | Spektrum SPMSA2005 linear, 1.8 g, 16x15x8.2, 9.1 mm stroke, JST-SH | 1 | 22.99 | 22.99 | Q | [link](https://www.horizonhobby.com/product/a2005-ultra-micro-analog-1.8g-linear-aircraft-servo/SPMSA2005.html) |
| 18 | Drive | Motor | 8520 coreless 3.7 V ~53k rpm | 1 | 3.00 | 3.00 | Q | [link](https://www.dfrobot.com/product-2311.html) |
| 19 | Drive | Worm | m0.3 single-start brass, dia 4 x 4, bore 1.5 (pressed over the sleeve) | 1 | 3.30 | 3.30 | SV | [link](https://pojezdy.eu/en/96-m03-worm-gears) |
| 20 | Drive | Worm sleeve | brass tube OD 1.5 / ID 1.0, 4 long, Loctite 638 on the 8520 shaft | 1 | 0.10 | 0.10 | SV | [link](https://www.aliexpress.us/item/3256812653328935.html) |
| 21 | Drive | Worm wheel | m0.3 20T Delrin, bore 2.0, 2.0 wide, PD 6.0 -> 20:1 | 1 | 3.80 | 3.80 | Q | [link](http://pojezdy.eu/eshop/lang-en/width-2-mm/495-worm-gear-20t-2-0-2-0-modul-0-3-mm.html) |
| 22 | Drive | Thrust ball | G10 steel ball dia 1.0 | 1 | 0.05 | 0.05 | E | [link](https://www.mcmaster.com/balls/) |
| 23 | Drive | Rear bearings | MR52ZZ 2x5x2.5 | 2 | 0.85 | 1.70 | Q | [link](https://bearingscanada.com/products/mr52zz-miniature-shielded-bearing-2x5x2) |
| 24 | Drive | Rear hubs | brass hex standoff M2, 4 mm A/F, 4 mm long, drilled dia 2 | 2 | 0.30 | 0.60 | Q | [link](https://www.digikey.co.uk/en/products/detail/harwin-inc/R20-1000402/3924421) |
| 25 | Drive | Rear axle | silver-steel dia 2.0 rod, cut, ends turned to 1.6 and threaded M1.6x0.35 | 1 | 0.15 | 0.15 | E | [link](https://www.mcmaster.com/drill-rod/) |
| 26 | Drive | Pod isolators | silicone 40A 0.6 thick, punched washers | 3 | 0.02 | 0.06 | E | [link](https://www.mcmaster.com/silicone-rubber/) |
| 27 | Front | Front bearings | 682 2x5x1.5 open | 4 | 1.00 | 4.00 | Q | [link](https://www.123bearing.com/bearing-housing/deep-groove-bearing/single-row/682) |
| 28 | Front | Springs | Lee Spring CID010ZL03S stainless, OD 1.30, wire 0.10, cut to 6 coils | 2 | 1.50 | 3.00 | E | [link](https://www.leespring.com/product/compression-spring-cid010zl03s-stainless-steel) |
| 29 | Front | Bump O-rings | NBR 1.5 x 0.5 | 2 | 0.05 | 0.10 | SV | [link](https://www.mcmaster.com/o-rings/) |
| 30 | Front | Kingpins | silver-steel dia 1.0 rod, cut | 2 | 0.05 | 0.10 | E | [link](https://www.mcmaster.com/drill-rod/) |
| 31 | Front | Kingpin bushes | brass tube OD 1.6 x wall 0.3 (ID 1.0) | 2 | 0.05 | 0.10 | SV | [link](https://www.scalemodelshop.co.uk/albion-alloys-brass-micro-tube-mbt16/) |
| 32 | Front | Stub axles | silver-steel dia 2.0 rod, cut, outer end turned to 1.6 and threaded M1.6x0.35 | 2 | 0.15 | 0.30 | E | [link](https://www.mcmaster.com/drill-rod/) |
| 33 | Front | Tie rods | music wire dia 0.8, Z-bend | 2 | 0.05 | 0.10 | E | [link](https://www.mcmaster.com/music-wire/) |
| 34 | Front | Bump collars | brass top-hat, turned from dia 3.2 rod | 2 | 0.80 | 1.60 | E | [link](https://www.pcbway.com/rapid-prototyping/cnc-machining/) |
| 35 | Fasteners | Socket cap screws | DIN 912 M1.4 A2, polished: bridge 2x M1.4x8, harness lid 2x M1.4x5, motor cage 2x M1.4x4 | 6 | 0.20 | 1.20 | Q | [link](https://accu-components.com/us/metric-cap-head-screws/3774-SSCF-M1-4-5-A2) |
| 36 | Fasteners | Countersunk screws | DIN 965 M1.4 A2, flush under the plate: crash box 2x M1.4x3 (file to 2.8), servo clamp 2x and cockpit legs 4x M1.4x4 | 8 | 0.20 | 1.60 | SV | [link](https://accu-components.com/us/) |
| 37 | Fasteners | Pan-head screws | DIN 7985 M1.4x4 A2 (pod) | 3 | 0.20 | 0.60 | Q | [link](https://accu-components.com/us/phillips-pan-head-screws/65354-SIP-M1-4-4-A2) |
| 38 | Fasteners | Set screws | DIN 913 M2x8 black 45H (front magnets) | 2 | 0.10 | 0.20 | E | [link](https://www.mcmaster.com/din-913-set-screws) |
| 39 | Fasteners | Set screws | DIN 913 M2x8 black 45H (rear magnets; was 10, the CAD stud is 8) | 2 | 0.10 | 0.20 | E | [link](https://www.mcmaster.com/din-913-set-screws) |
| 40 | Fasteners | Nuts | DIN 934 M2 steel, black zinc | 4 | 0.03 | 0.12 | E | [link](https://accu-components.com/us/) |
| 41 | Fasteners | Magnets | N52 disc dia 3 x 1.5, Ni-Cu-Ni | 4 | 0.15 | 0.60 | Q | [link](https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs) |
| 42 | Fasteners | Strike discs | mild steel dia 4.4 x 0.5, bonded in the shell (magnet targets) | 4 | 0.10 | 0.40 | E | no source yet |
| 43 | Fasteners | Adhesives | Loctite 638 + 243, CA | 1 | 0.30 | 0.30 | E | [link](https://www.mcmaster.com/loctite/) |
| 44 | Chassis | Chassis plate | 6061-T6 1.6 (0.063" stock), laser cut, rib layout from topology optimization (v4.2), hard black anodise, laser engraved; no wiring PCB | 1 | 6.50 | 6.50 | E | [link](https://jlccnc.com/) |
| 45 | Chassis | Front bridge | CNC 6061-T6, one piece (plate + legs + ribs), signal-blue hard anodise, laser mark | 1 | 14.00 | 14.00 | E | [link](https://www.pcbway.com/rapid-prototyping/cnc-machining/) |
| 46 | Chassis | Motor cage | CNC 6061-T6, one piece (worm cover + clamp + fins), signal-blue hard anodise, laser mark | 1 | 14.00 | 14.00 | E | [link](https://www.pcbway.com/rapid-prototyping/cnc-machining/) |
| 47 | Chassis | Thermal pad | silicone 0.5 sheet, cut 14.5 x 5.2 | 1 | 0.10 | 0.10 | E | [link](https://www.digikey.com/en/products/filter/thermal-pads-sheets/218) |
| 48 | Chassis | Cell guard | black FR4 (G10) sheet 0.25, 30.4 x 18.7, bonded on the ladder plate under the cell | 1 | 0.15 | 0.15 | E | no source yet |
| 49 | Chassis | Deck badge | 6061 0.5, black anodise, laser engraved | 1 | 0.80 | 0.80 | E | [link](https://sendcutsend.com/materials/6061-aluminum) |
| 50 | Chassis | Tail badge | black zirconia 3Y-TZP 0.5, laser cut + mark | 1 | 3.00 | 3.00 | E | no source yet |
| 51 | Printed | Cockpit module | MJF PA12: cell cage, XIAO cradle, camera, antenna spine, two slotted side boxes | 1 | 6.00 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 52 | Printed | Servo clamp | MJF PA12, strap + slotted cheeks | 1 | 1.50 | 1.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 53 | Printed | Harness lid | MJF PA12, over the deck wires | 1 | 1.50 | 1.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 54 | Printed | Cockpit cover | MJF PA12 dyed black, vapour smoothed; rib cage (v4.1) | 1 | 6.00 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 55 | Printed | Cover enamel fill | volt / blue / silver, hand filled | 1 | 0.30 | 0.30 | E | no source yet |
| 56 | Printed | Crash box | MJF PA12, front lamp grille printed in one piece, stiffened middle (v4.3) + 2 magnets | 1 | 2.50 | 2.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 57 | Printed | Rear pod gearbox | MJF PA12, gusset beam and open motor cradle (v4.3), rear lamp carrier printed in one piece | 1 | 3.00 | 3.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 58 | Printed | Rack bar | MJF PA12 on the servo slider | 1 | 1.00 | 1.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 59 | Printed | Skid buttons | MJF PA12, 1.3 proud | 6 | 0.25 | 1.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 60 | Printed | Tyres | TPU 85A (MJF/SLS) or cast urethane 30-40A | 4 | 1.50 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 61 | Printed | Tyre sidewall print | pad print, volt ink | 4 | 0.25 | 1.00 | E | no source yet |
| 62 | Titanium | Rims | Ti-6Al-4V SLM, polished | 4 | 12.00 | 48.00 | E | [link](https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting) |
| 63 | Titanium | Knuckles L/R | Ti-6Al-4V SLM, bores reamed | 2 | 10.00 | 20.00 | E | [link](https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting) |
| 64 | Fasteners | Wheel nuts | Thin hexagon nut M1.6 ISO 4035 / DIN 439-B, A2 | 4 | 0.10 | 0.40 | E | [link](https://accu-components.com/us/) |

**Per car: $237.00** (stock $98.55, custom $138.45; of which $161.61 is estimate or unverified SKU). **100 cars: $23,700.**
<!-- BOM:END -->

## מ-214$ ל-237$ (v4.4)
| שלב | $ |
|---|---|
| v3.9 | 214.48 |
| ירדו: מחיצת טיטניום 10.00, פלטת גשר 1.20, מכסה worm 1.00 | −12.20 |
| נוספו: גשר CNC 14.00, כלוב מנוע CNC 14.00, תפס סרוו 1.50, מכסה רתמה 1.50, 7 ברגים 1.40, כרית תרמית 0.10 | +32.50 |
| v4.0 | 234.78 |
| עדכון מחיר: בקר מנוע 5.95 ← 4.63 | −1.32 |
| עדכון מחיר: מאריך סרוו 3.00 ← 8.99 | +5.99 |
| v4.1: תושבות הפנסים אוחדו לקופסת הריסוק ולפוד | −0.60 |
| v4.1: יריעת מגן מתחת לסוללה | +0.15 |
| v4.1 | 239.00 |
| v4.4: חלקי מדף שאותרו לרכב הראשון, 3 ברגי רגליים, 4 דיסקיות פלדה לחופה | -1.80 |
| **היום** | **237.20** |

## איפה הכסף
- **טיטניום** (4 חישוקים, 2 פרקים): 68$, הסעיף הגדול ביותר, וכולו הערכה. לגרסת Garage אפשר חישוקים ופרקים מ‑PA12: AEQUITAS נשמר כל עוד כל מכוניות המקצה זהות.
- **מתכת בשלדה** (פלטה, גשר, כלוב, תגים): כ‑38$, הערכה.
- **סרוו + XIAO + מצלמה**: כ‑$49. אלה חלקי מדף ואין מה לחסוך בהם.
- **הדפסות PA12/TPU**: כ‑$31, הערכה. מחיר אמיתי מקבלים רק בהעלאת קבצים ל‑JLC3DP.

## הצעד הבא
- להעלות את קובצי ה‑STL/STEP ל‑JLC3DP (PA12 + Ti) ול‑SendCutSend (פלטות), ולקבל הצעות מחיר. כך שורות E הופכות ל‑Q.
- לסגור את דגלים 1–4, 6 ו‑9.
