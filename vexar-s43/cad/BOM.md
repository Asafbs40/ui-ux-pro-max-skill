# VEXAR S-43: רשימת חלקים (BOM) לשאסי

![S-43 v4.5](../out_v2/renders/s43_v45_hero.jpg)

גרסה: 2026-12-29, שאסי v4.6. מחירים בדולר ליחידה, בהזמנה של כ‑100 מכוניות.
- הטבלה נוצרת מ‑`cad/bom.py`. מעדכנים שם ומריצים `python cad/bom.py` ואז `bom_xlsx.py`.
- לא כולל: חופה, הרכבה, משלוח, מכס ומע"מ.
- כל האלקטרוניקה מאלי אקספרס. אין חרט. בורג אחד ואום אחד בכל הרכב.
- הרשימה לקנייה של רכב אחד: `first_car.py`.

## מקרא סטטוס
- **Q**: מחיר שנראה בתוצאת חיפוש. דפי המוצר לא נפתחו מכאן.
- **E**: הערכה. צריך הצעת מחיר.
- **SV**: המידה או הדגם המדויק עוד לא אומתו.

## הטבלה
<!-- BOM:START -->
| # | Group | Part | Spec | Qty | Unit $ | Line $ | Status | Link |
|---|---|---|---|---|---|---|---|---|
| 1 | Electronics | XIAO ESP32S3 Sense | Seeed board + Sense camera board; 2.4 GHz FPC antenna with U.FL in the box | 1 | 12.87 | 12.87 | Q | [link](https://www.aliexpress.us/item/3256807453551230.html) |
| 2 | Electronics | Camera OV5640 for XIAO Sense | Seeed OV5640 module made for the XIAO Sense, the spec sensor (rules 0.2) | 1 | 6.37 | 6.37 | Q | [link](https://www.aliexpress.us/item/3256806812593836.html) |
| 3 | Electronics | Motor driver module | DRV8833 dual H-bridge, 18.5 x 16 x 1, two rows of six holes along the 16 mm edges, both bridges in parallel, EEP (nSLEEP) to 3V3 | 1 | 1.24 | 1.24 | Q | [link](https://www.aliexpress.com/item/32752397186.html) |
| 4 | Electronics | Servo | AGFRC C1.5CLS PRO linear, 1.5 g, digital coreless, 9 mm stroke, JST version, right-hand | 1 | 9.95 | 9.95 | Q | [link](https://www.aliexpress.us/item/3256801647384224.html) |
| 5 | Electronics | Motor | 8520 coreless 3.7 V, shaft 1.0 mm (not 1.2) | 1 | 1.50 | 1.50 | E | [link](https://www.aliexpress.us/item/3256808828854746.html) |
| 6 | Electronics | Battery 1S LiPo | 702030 ~300 mAh 25C WITH protection board, up to 31.7 x 19.9 x 7.6 over all | 1 | 4.05 | 4.05 | SV | [link](https://www.aliexpress.us/item/3256802488998084.html) |
| 7 | Electronics | Driver bulk cap | 220 uF 6.3 V tantalum, case B 3528, soldered on the driver's VCC/GND | 1 | 0.20 | 0.20 | E | [link](https://www.aliexpress.us/item/2251832779546992.html) |
| 8 | Electronics | In-line plugs MX1.25 | pre-crimped male + female with wire: 2p battery, 3p front lamp, 4p rear pod | 3 | 0.30 | 0.90 | E | [link](https://www.aliexpress.us/item/2255800578916075.html) |
| 9 | Electronics | Front LEDs | 0603 white on micro litz, 3 V: one behind each lamp hole | 6 | 0.22 | 1.32 | Q | [link](https://www.aliexpress.us/item/3256806434588593.html) |
| 10 | Electronics | Rear LEDs | 0603 red on micro litz, 3 V: tail + brake, one behind each lamp hole | 6 | 0.22 | 1.32 | Q | [link](https://www.aliexpress.us/item/3256806434588593.html) |
| 11 | Electronics | Timing sensor | Vishay TSSP77038, SMD, 38 kHz IR receiver for light barriers, 2.5 to 5.5 V: OUT to D8, VS to 3V3, GND | 1 | 1.00 | 1.00 | E | [link](https://www.aliexpress.com/w/wholesale-TSSP77038.html) |
| 12 | Electronics | Harness resistors | axial 1/8 W: 1x 47 ohm (front LEDs) + 1x 100 ohm (rear LEDs) + 2x 100k (cell divider) | 4 | 0.02 | 0.08 | E | [link](https://www.aliexpress.com/w/wholesale-1-8w-resistor-kit.html) |
| 13 | Electronics | Harness wire | black: 30 AWG OD 0.50 (signals) + 28 AWG OD 0.66 (power), routed by harness_route.py | 1 | 0.40 | 0.40 | E | [link](https://www.aliexpress.us/item/3256804720067942.html) |
| 14 | Electronics | Harness sundries | 1 mm heat-shrink, black tape round the plugs, 0.6 double-sided foam tape (driver), kapton | 1 | 0.15 | 0.15 | E | [link](https://www.aliexpress.com/w/wholesale-heat-shrink-tube-1mm-black.html) |
| 15 | Drive | Worm | m0.3 single-start brass, dia 4 x 4, bore 1.5 (pressed over the sleeve) | 1 | 3.30 | 3.30 | SV | [link](https://pojezdy.eu/en/96-m03-worm-gears) |
| 16 | Drive | Worm wheel | m0.3 20T Delrin, bore 2.0, 2.0 wide, PD 6.0 -> 20:1 | 1 | 3.80 | 3.80 | Q | [link](http://pojezdy.eu/eshop/lang-en/width-2-mm/495-worm-gear-20t-2-0-2-0-modul-0-3-mm.html) |
| 17 | Drive | Brass tube 1.5 / 1.0 | one size, cut with a blade: worm sleeve, 2 knuckle bushes, 2 bridge bushes | 1 | 0.15 | 0.15 | SV | [link](https://www.aliexpress.us/item/3256812653328935.html) |
| 18 | Drive | Thrust ball | steel ball dia 1.5, G10 to G100 | 1 | 0.05 | 0.05 | E | [link](https://simplybearings.co.uk/shop/p35906/1.5mm-Diameter-Grade-100-Hardened-52100-Chrome-Steel-Ball-Bearings/product_info.html) |
| 19 | Drive | Rear bearings | MR52ZZ 2x5x2.5 | 2 | 0.85 | 1.70 | Q | [link](https://bearingscanada.com/products/mr52zz-miniature-shielded-bearing-2x5x2) |
| 20 | Drive | Axles | stock Ø2.0 ground steel shaft: 1 rear, 2 front stubs; M2 thread cut by hand with a round die | 3 | 0.12 | 0.36 | E | [link](https://www.aliexpress.us/item/3256808032571507.html) |
| 21 | Drive | Rear hubs | brass hex standoff M2 x 3, female-female, 4 mm across flats, filed to 2.3 long | 2 | 0.10 | 0.20 | SV | [link](https://www.aliexpress.us/item/2251832718469363.html) |
| 22 | Front | Front bearings | 682 2x5x1.5 open | 4 | 0.45 | 1.80 | Q | [link](https://www.aliexpress.com/i/10000304698557.html) |
| 23 | Front | Springs | stainless, wire 0.10, OD 1.2 to 1.4, cut to 6 coils | 2 | 0.69 | 1.38 | Q | [link](https://www.ebay.com/itm/226080845452) |
| 24 | Front | Kingpins | stock hardened dowel pin Ø1 x 8 | 2 | 0.05 | 0.10 | E | [link](https://www.aliexpress.com/i/3256803957537916.html) |
| 25 | Front | Bump O-rings | NBR 1.5 x 0.5 | 2 | 0.05 | 0.10 | SV | [link](https://www.mcmaster.com/o-rings/) |
| 26 | Front | Tie rods | music wire dia 0.8, Z-bend, bent by hand | 2 | 0.05 | 0.10 | E | [link](https://www.mcmaster.com/music-wire/) |
| 27 | Fasteners | The screw: M2 x 5 countersunk | DIN 965 / ISO 7046 A2: crash box 2, bridge 2, servo clamp 2, cockpit 4, pod 3, lid 1, cage 2 | 16 | 0.06 | 0.96 | E | [link](https://lcsc.com/product-detail/phillips-recessed-countersunk-machine-screws_AOFENG-GB819-M2-0-4X5-304-A2-70-B_C5138760.html) |
| 28 | Fasteners | The nut: M2 thin hexagon | DIN 439 / GB 6172 A2, 4.0 across flats x 1.2: wheels 4 (painted signal blue), bridge feet 2 | 6 | 0.04 | 0.24 | E | [link](https://www.aliexpress.com/item/33012003529.html) |
| 29 | Fasteners | Magnets | N52 disc dia 3 x 1.5, bonded in the printed posts | 4 | 0.15 | 0.60 | Q | [link](https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs) |
| 30 | Fasteners | Strike discs | mild steel dia 4.4 x 0.5, bonded in the shell (magnet targets) | 4 | 0.10 | 0.40 | E | no source yet |
| 31 | Fasteners | Adhesives | Loctite 638, CA | 1 | 0.30 | 0.30 | E | [link](https://il.farnell.com/loctite/638/urethane-methacrylate-bottle-grn/dp/4313370) |
| 32 | Chassis | Chassis plate | 6061-T6 1.6, JLCCNC, rib layout from topology optimization, black anodise | 1 | 8.00 | 8.00 | E | [link](https://jlccnc.com/capabilities/cnc-machining-service) |
| 33 | Chassis | Thermal + washer sheet | silicone thermal sheet 0.5: pad 14.5 x 5.2 and three punched Ø4 pod washers | 1 | 0.10 | 0.10 | E | [link](https://www.aliexpress.com/w/wholesale-thermal-pad-0.5mm.html) |
| 34 | Chassis | Cell guard | black FR4 (G10) sheet 0.25, 30.4 x 18.7, bonded on the plate under the cell | 1 | 0.15 | 0.15 | E | [link](https://www.aliexpress.com/w/wholesale-fr4-sheet-0.25mm.html) |
| 35 | Chassis | Skid dots | UHMW-PE tape 1.0, Ø3 punched | 6 | 0.03 | 0.18 | SV | [link](https://www.mcmaster.com/products/uhmw-polyethylene-tape/) |
| 36 | Chassis | Decal sheet | one vinyl sheet: all marks, volt / blue / silver | 1 | 1.50 | 1.50 | E | no source yet |
| 37 | Printed | Cockpit module | JLC3DP MJF PA12-HP black | 1 | 6.00 | 6.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 38 | Printed | Rear pod gearbox | JLC3DP MJF PA12-HP black | 1 | 3.50 | 3.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 39 | Printed | Crash box | JLC3DP MJF PA12-HP black, lamp grille and magnet posts in one piece | 1 | 2.50 | 2.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 40 | Printed | Cockpit cover | JLC3DP MJF PA12-HP black | 1 | 2.50 | 2.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 41 | Printed | Servo clamp | JLC3DP MJF PA12-HP black | 1 | 1.50 | 1.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 42 | Printed | Harness lid | JLC3DP MJF PA12-HP black | 1 | 1.50 | 1.50 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 43 | Printed | Rack bar | JLC3DP MJF PA12-HP black; pinned to the servo's own arm by two 0.8 wire pins | 1 | 1.00 | 1.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 44 | Printed | Knuckles L/R | JLC3DP MJF PA12-HP black (was titanium) | 2 | 1.00 | 2.00 | E | [link](https://jlc3dp.com/3d-printing-quote) |
| 45 | Bought | Tyres | Turbo Racing C90 rubber tyre, 16 x 5.3, no. 430008 (60A), taken off its own rim; rim seat follows the measured tyre | 4 | 1.71 | 6.84 | E | [link](https://www.aliexpress.com/item/3256813593186329.html) |
| 46 | Metal print | Rims | JLC3DP SLM aluminium 6061, 12-blade rally face, 13.2 x 5.05, about 1.3 g, painted white (JLC paint if they accept it on aluminium, else by hand), window pockets black | 4 | 5.00 | 20.00 | E | [link](https://jlc3dp.com/help/article/aluminium6061) |
| 47 | Metal print | Front bridge | JLC3DP SLM titanium TC4, 1.5 walls, painted signal blue | 1 | 12.00 | 12.00 | E | [link](https://jlc3dp.com/3d-printing/selective-laser-melting) |
| 48 | Metal print | Motor cage | JLC3DP SLM titanium TC4, 1.5 walls, plain top without fins, painted signal blue | 1 | 14.00 | 14.00 | E | [link](https://jlc3dp.com/3d-printing/selective-laser-melting) |

**Per car: $140.16** (stock $57.17, custom $82.99; of which $97.81 is estimate or unverified SKU). **100 cars: $14,016.**
<!-- BOM:END -->

## דגלים פתוחים
1. **סוללה**: לוודא עם המוכר מעגל הגנה, זרם 4A ומעלה, ומידה כולל המעגל.
2. **בקר מנוע**: למדוד את הכרטיס ולבדוק את סדר הפינים לפני הלחמה.
3. **סרוו**: מיקום הזחלן לא אומת. מדפיסים את `rack_bar` אחרון.
4. **משושה פליז**: לוודא מפתח 4.0.
5. **תולעת וגלגל**: מ‑Pojezdy.EU. לא נמצאו מתאימים באלי אקספרס.
6. **זרם דרך תקע 1.25**: כ‑1A לפין מול שיא גבוה יותר במנוע. למדוד חום, או להכפיל פינים.
7. **חלקים בייצור**: כל המחירים הערכה עד שמעלים קבצים ל‑JLC.
