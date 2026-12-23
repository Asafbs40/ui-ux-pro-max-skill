# VEXAR S-43: רשימת חלקים (BOM) לשאסי

![S-43 chassis](../out_v2/renders/atelier33_hero.png)

גרסה: 2026-12-23. המחירים בדולר ליחידה, בהזמנה של כ‑100 מכוניות.
- הטבלה נוצרת מ‑`cad/bom.py`. המקור הוא הסקריפט: מעדכנים בו ומריצים `python cad/bom.py`. הסקריפט כותב את `cad/BOM.csv` ואת הטבלה כאן.
- החופה GX-1 **לא** כלולה: היא בהקפאה משפטית עד אישור עורך הדין.
- החשבון לא כולל עבודת הרכבה, משלוח, מכס ומע"מ.

## מקרא סטטוס
- **Q**: המחיר נראה בעמוד המקושר. זו תמונת מצב, והמחיר משתנה.
- **E**: הערכה שלי. חל על חלק מותאם, או על עמוד שלא הציג מחיר. צריך הצעת מחיר.
- **SV**: המק"ט המדויק לא אומת. מידה, קדח או אורך עוד פתוחים.

## דגלים שנמצאו בבדיקה (לפני הזמנה)
1. **הלוח 4 שכבות 0.6 מ"מ**: ב‑JLCPCB אין 4 שכבות בעובי 0.6 (המינימום שלהם 0.8). ב‑PCBWay מופיע 4L 0.6. לכן הלוח מוזמן ב‑PCBWay, או שמשנים עובי ל‑0.8 (פלוס 0.2 מ"מ בגובה).
2. **הסוללה**: לא מצאתי מוצר מדף אחד שהוא 702030 עם PCM ושקע 1.25. קונים תא עם PCM מיצרן תאים ומלחימים PicoBlade. החלק המקושר (Ampul) הוא **בלי PCM**, והוא שם רק כייחוס למידה ולמחיר.
3. **התמסורת**: תולעת m0.3 עם קדח 1.0 וגלגל 20T POM לא נמצאו כמוצר מדף מדויק. ל‑NWSL יש m0.3 בקדחים 1.5/2.0. צריך לבדוק את קוטר הציר של ה‑8520 ולהתאים, או לקדוח/להלביש.
4. **תותבי הקינגפין**: בצינור Albion MBT16 בקוטר 1.6 הקוטר הפנימי 1.4 (דופן 0.1), ולא 1.0 כמו שצריך. צריך למצוא צינור 1.6×1.0 או לחרוט תותב.
5. **פלטת האלומיניום 0.9**: ב‑SendCutSend יש 0.040" (1.02 מ"מ) ולא 0.9. או שמשתמשים ב‑1.0 (פלוס 0.1 מ"מ ופלוס כ‑0.3 ג'), או שמזמינים 0.9 בסדנה אחרת.
6. **אורכי ברגי M1.4** לא כתובים במסמכים. צריך לקבוע אותם מה‑CAD לפני הזמנה.
7. **המצלמה**: OV5640 הוא החיישן במפרט. אם אצוות ה‑Sense כבר מגיעה עם OV5640, שורה 2 יורדת (פחות $11.99).
8. **הפילם**: במלאי של McMaster יש Kapton דו‑צדדי בעובי 0.064 ולא 0.1. צריך לבדוק אם 0.064 מספיק לבידוד, ולדעתי כן.

## הטבלה

<!-- BOM:START -->
| # | Group | Part | Spec | Qty | Unit $ | Line $ | Status | Link |
|---|---|---|---|---|---|---|---|---|
| 1 | Electronics | XIAO ESP32S3 Sense | Seeed 113991115, board + Sense camera board, ext. antenna in box | 1 | 13.99 | 13.99 | Q | [link](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) |
| 2 | Electronics | Camera OV5640 for XIAO Sense | Seeed 114993115, the spec sensor (rules 0.2) | 1 | 11.99 | 11.99 | Q | [link](https://www.digikey.co.uk/en/products/detail/seeed-technology-co-ltd/114993115/21277047) |
| 3 | Electronics | Antenna 2.4 GHz FPC + U.FL | in the XIAO box; spare = Molex 146153-0100 (100 mm coax) | 1 | 0.00 | 0.00 | Q | [link](https://www.digikey.com/en/products/detail/molex/1461530100/5455886) |
| 4 | Electronics | Motor driver | TI DRV8833RTYR WQFN-16, bridges paralleled | 1 | 0.82 | 0.82 | Q | [link](https://www.lcsc.com/product-detail/C154936.html) |
| 5 | Electronics | Buck-boost 3.3 V | TI TPS63802DLAR | 1 | 0.80 | 0.80 | Q | [link](https://www.lcsc.com/product-detail/C2845237.html) |
| 6 | Electronics | Inductor for TPS63802 | 0.47 uH, Isat >= 3 A, 2520 class (TI datasheet value) | 1 | 0.15 | 0.15 | E | [link](https://www.lcsc.com/search?q=0.47uH%20power%20inductor) |
| 7 | Electronics | Bulk caps | 220 uF polymer (motor rail) + 100 uF (ESP rail) | 1 | 0.40 | 0.40 | E | [link](https://www.lcsc.com/search?q=220uF%20polymer) |
| 8 | Electronics | 0603 passives | resistors + MLCCs, ~20 pcs | 1 | 0.20 | 0.20 | E | [link](https://jlcpcb.com/parts/basic_parts) |
| 9 | Electronics | Power switch | SMD slide switch at the sill | 1 | 0.10 | 0.10 | E | [link](https://www.lcsc.com/search?q=SMD%20slide%20switch) |
| 10 | Electronics | J1 servo socket | JST BM03B-SRSS-TB, SH 3p vertical | 1 | 0.20 | 0.20 | Q | [link](https://www.lcsc.com/product-detail/C160389.html) |
| 11 | Electronics | J2 front lamp socket | JST BM02B-SRSS-TB, SH 2p vertical | 1 | 0.18 | 0.18 | E | [link](https://www.lcsc.com/search?q=BM02B-SRSS-TB) |
| 12 | Electronics | J3 rear pod socket | JST B4B-PH-K-S, PH 4p vertical | 1 | 0.06 | 0.06 | SV | [link](https://www.lcsc.com/search?q=B4B-PH-K-S) |
| 13 | Electronics | Mating plugs + crimps | SHR-03V-S-B, SHR-02V-S-B, PHR-4 + pre-crimped leads | 1 | 0.40 | 0.40 | E | [link](https://www.lcsc.com/search?q=SHR-03V-S-B) |
| 14 | Electronics | Battery in-line plug | Molex PicoBlade 51021-0200 + 51047-0200 + crimps | 1 | 0.30 | 0.30 | Q | [link](https://lcsc.com/product-detail/Housings-Wire-To-Board-Wire-To-Wire_MOLEX-510470200_C505086.html) |
| 15 | Electronics | Front LEDs | white side-view 0603 | 2 | 0.05 | 0.10 | E | [link](https://www.lcsc.com/search?q=side%20view%20LED%20white) |
| 16 | Electronics | Rear LEDs | red 0603 (tail + brake) | 2 | 0.03 | 0.06 | E | [link](https://www.lcsc.com/search?q=0603%20red%20LED) |
| 17 | Electronics | Hook-up wire | 30 AWG silicone, motor/lamp/battery leads | 1 | 0.30 | 0.30 | E | [link](https://www.mcmaster.com/wire/) |
| 18 | Power | Battery 1S LiPo | 702030 class ~300 mAh, >=15C, WITH PCM | 1 | 9.10 | 9.10 | SV | [link](https://ampul.eu/en/battery/4616-li-pol-battery-300mah-37v-702030-25c) |
| 19 | Power | Battery finish | matte black PVC heat-shrink + kapton + silver foil label | 1 | 0.20 | 0.20 | E | [link](https://www.mcmaster.com/heat-shrink-tubing/) |
| 20 | Drive | Servo | Spektrum SPMSA2005 linear, 1.8 g, 16x15x8.2, 9.1 mm stroke, JST-SH | 1 | 22.99 | 22.99 | Q | [link](https://www.horizonhobby.com/product/a2005-ultra-micro-analog-1.8g-linear-aircraft-servo/SPMSA2005.html) |
| 21 | Drive | Motor | 8520 coreless 3.7 V ~53k rpm | 1 | 3.00 | 3.00 | Q | [link](https://www.dfrobot.com/product-2311.html) |
| 22 | Drive | Worm | m0.3 single-start brass, bore 1.0 | 1 | 3.50 | 3.50 | SV | [link](https://nwsl.com/collections/0-3-mod-gears) |
| 23 | Drive | Worm wheel | m0.3 20T POM (Delrin) -> 20:1 | 1 | 3.50 | 3.50 | SV | [link](https://nwsl.com/collections/0-3-mod-gears) |
| 24 | Drive | Thrust ball | G10 steel ball dia 1.0 | 1 | 0.05 | 0.05 | E | [link](https://www.mcmaster.com/balls/) |
| 25 | Drive | Rear bearings | MR52ZZ 2x5x2.5 | 2 | 0.85 | 1.70 | Q | [link](https://bearingscanada.com/products/mr52zz-miniature-shielded-bearing-2x5x2) |
| 26 | Drive | Rear hubs | brass hex standoff M2, 4 mm A/F, 4 mm long, drilled dia 2 | 2 | 0.30 | 0.60 | Q | [link](https://www.digikey.co.uk/en/products/detail/harwin-inc/R20-1000402/3924421) |
| 27 | Drive | Rear axle | silver-steel dia 2.0 rod, cut + M2x0.4 both ends | 1 | 0.15 | 0.15 | E | [link](https://www.mcmaster.com/drill-rod/) |
| 28 | Drive | Pod isolators | silicone 40A 0.6 thick, punched washers | 3 | 0.02 | 0.06 | E | [link](https://www.mcmaster.com/silicone-rubber/) |
| 29 | Front | Front bearings | 682 2x5x1.5 open | 4 | 1.00 | 4.00 | Q | [link](https://smallbearings.com/products/682-bearing-2x5x1-5-open-miniature) |
| 30 | Front | Springs | Lee Spring CID010ZL03S stainless, OD 1.30, wire 0.10, cut to 6 coils | 2 | 1.50 | 3.00 | E | [link](https://www.leespring.com/product/compression-spring-cid010zl03s-stainless-steel) |
| 31 | Front | Bump O-rings | NBR 1.5 x 0.5 | 2 | 0.05 | 0.10 | SV | [link](https://www.mcmaster.com/o-rings/) |
| 32 | Front | Kingpins | silver-steel dia 1.0 rod, cut | 2 | 0.05 | 0.10 | E | [link](https://www.mcmaster.com/drill-rod/) |
| 33 | Front | Kingpin bushes | brass tube OD 1.6 x wall 0.3 (ID 1.0) | 2 | 0.05 | 0.10 | SV | [link](https://www.scalemodelshop.co.uk/albion-alloys-brass-micro-tube-mbt16/) |
| 34 | Front | Stub axles | silver-steel dia 2.0 rod, cut + M2x0.4 | 2 | 0.15 | 0.30 | E | [link](https://www.mcmaster.com/drill-rod/) |
| 35 | Front | Tie rods | music wire dia 0.8, Z-bend | 2 | 0.05 | 0.10 | E | [link](https://www.mcmaster.com/music-wire/) |
| 36 | Front | Bump collars | brass top-hat, turned from dia 3.2 rod | 2 | 0.80 | 1.60 | E | [link](https://www.pcbway.com/rapid-prototyping/cnc-machining/) |
| 37 | Fasteners | Socket cap screws | DIN 912 M1.4 A2, polished (length not set in docs) | 5 | 0.20 | 1.00 | SV | [link](https://accu-components.com/us/metric-cap-head-screws/3774-SSCF-M1-4-5-A2) |
| 38 | Fasteners | Pan-head screws | DIN 7985 M1.4 A2 (pod) | 3 | 0.20 | 0.60 | SV | [link](https://accu-components.com/us/) |
| 39 | Fasteners | Set screws | DIN 913 M2x8 black 45H (front magnets) | 2 | 0.10 | 0.20 | E | [link](https://www.mcmaster.com/din-913-set-screws) |
| 40 | Fasteners | Set screws | DIN 913 M2x10 black 45H (rear magnets) | 2 | 0.10 | 0.20 | E | [link](https://www.mcmaster.com/din-913-set-screws) |
| 41 | Fasteners | Nuts | DIN 934 M2 steel, black zinc | 4 | 0.03 | 0.12 | E | [link](https://accu-components.com/us/) |
| 42 | Fasteners | Magnets | N52 disc dia 3 x 1.5, Ni-Cu-Ni | 4 | 0.15 | 0.60 | Q | [link](https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs) |
| 43 | Fasteners | Adhesives | Loctite 638 + 243, CA | 1 | 0.30 | 0.30 | E | [link](https://www.mcmaster.com/loctite/) |
| 44 | Chassis | Wiring board | 4-layer FR4 0.6 mm, ENIG, matte black | 1 | 4.50 | 4.50 | E | [link](https://www.pcbway.com/orderonline.aspx) |
| 45 | Chassis | Lamp boards | FR4 0.8 front + rear, panelised with the main board | 2 | 0.40 | 0.80 | E | [link](https://www.pcbway.com/orderonline.aspx) |
| 46 | Chassis | Isolation film | polyimide 0.1 PSA both sides, die-cut | 1 | 0.50 | 0.50 | E | [link](https://www.mcmaster.com/products/double-sided-kapton/) |
| 47 | Chassis | Chassis plate | 6061-T6 0.9, laser cut, hard black anodise, laser engraved | 1 | 6.00 | 6.00 | E | [link](https://sendcutsend.com/materials/6061-aluminum) |
| 48 | Chassis | Bridge plate | 6061-T6 1.0, brushed, engraved | 1 | 1.20 | 1.20 | E | [link](https://sendcutsend.com/materials/6061-aluminum) |
| 49 | Chassis | Worm cover | 6061 0.8, brushed, engraved | 1 | 1.00 | 1.00 | E | [link](https://sendcutsend.com/materials/6061-aluminum) |
| 50 | Chassis | Deck badge | 6061 0.5, brushed, engraved | 1 | 0.80 | 0.80 | E | [link](https://sendcutsend.com/materials/6061-aluminum) |
| 51 | Chassis | Tail badge | black zirconia 3Y-TZP 0.5, laser cut + mark | 1 | 3.00 | 3.00 | E | no source yet |
| 52 | Printed | Cockpit module | MJF PA12: cell cage, XIAO cradle, camera, antenna spine | 1 | 6.00 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 53 | Printed | Cockpit cover | MJF PA12 dyed black, vapour smoothed | 1 | 6.00 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 54 | Printed | Cover enamel fill | volt / blue / silver, hand filled | 1 | 0.30 | 0.30 | E | no source yet |
| 55 | Printed | Crash box | MJF PA12, holds lamp board + 2 magnets | 1 | 2.50 | 2.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 56 | Printed | Rear pod gearbox | MJF PA12 | 1 | 3.00 | 3.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 57 | Printed | Rack bar | MJF PA12 on the servo slider | 1 | 1.00 | 1.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 58 | Printed | Skid buttons | MJF PA12, 1.3 proud | 6 | 0.25 | 1.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 59 | Printed | Tyres | TPU 85A (MJF/SLS) or cast urethane 30-40A | 4 | 1.50 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 60 | Printed | Tyre sidewall print | pad print, volt ink | 4 | 0.25 | 1.00 | E | no source yet |
| 61 | Titanium | Rims | Ti-6Al-4V SLM, polished | 4 | 12.00 | 48.00 | E | [link](https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting) |
| 62 | Titanium | Knuckles L/R | Ti-6Al-4V SLM, bores reamed | 2 | 10.00 | 20.00 | E | [link](https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting) |
| 63 | Titanium | Front bulkhead | Ti-6Al-4V SLM, bead blast, holes reamed | 1 | 10.00 | 10.00 | E | [link](https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting) |
| 64 | Titanium | Centre-lock wheel nuts | Ti-6Al-4V turned, M2x0.4 blind, laser V, blue anodise | 4 | 4.00 | 16.00 | E | [link](https://www.pcbway.com/rapid-prototyping/cnc-machining/) |

**Per car: $226.32** (stock $86.42, custom $139.90; of which $165.33 is estimate or unverified SKU). **100 cars: $22,632.**
<!-- BOM:END -->

## איפה הכסף
- **טיטניום** (חישוקים, פרקים, מחיצה, אומים): כ‑$94, החלק הגדול ביותר. לגרסת Garage אפשר חישוקים ופרקים מ‑PA12, בלי לגעת בביצועים: AEQUITAS נשמר כל עוד כל מכוניות המקצה זהות.
- **סרוו + XIAO + מצלמה**: כ‑$49. אלה חלקי מדף ואין מה לחסוך בהם.
- **הדפסות PA12/TPU**: כ‑$27, הערכה. מחיר אמיתי מקבלים רק בהעלאת קבצים ל‑JLC3DP.

## הצעד הבא
- להעלות את קובצי ה‑STL/STEP ל‑JLC3DP (PA12 + Ti), ל‑PCBWay (לוח) ול‑SendCutSend (פלטות), ולקבל הצעות מחיר. כך שורות E הופכות ל‑Q.
- לסגור את דגלים 2–6.
