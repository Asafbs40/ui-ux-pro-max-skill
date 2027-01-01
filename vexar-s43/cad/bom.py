#!/usr/bin/env python3
"""VEXAR S-43 chassis BOM: one source of truth -> BOM.csv + the table in BOM.md.

v4.5 (2026-12-27, owner): no lathe work at all, every electronic part from AliExpress (best fit, not cheapest), one screw and one nut
for the whole car, every made part inside JLC's own rules (dfam_check.py). Quantities to buy for ONE car: first_car.py.
Prices are USD per unit at about 100 cars. AliExpress prices are search snapshots (Dec 2026): the pages could not be opened from here.
status:
  Q  = price seen in a search result (snapshot; it moves)
  E  = estimate (custom part, or no price seen)
  SV = the exact SKU is not verified (size/bore/length still to confirm)
kind: stock = off-the-shelf product, custom = made to our drawing at a service.
The shell (WR-1) is not in this BOM.
Run: python cad/bom.py
"""
import csv, pathlib

H = pathlib.Path(__file__).parent

# (group, part, spec, qty, unit_usd, status, kind, link, note)
B = [
 # --- electronics: AliExpress only
 ("Electronics","XIAO ESP32S3 Sense","Seeed board + Sense camera board; 2.4 GHz FPC antenna with U.FL in the box",1,12.87,"Q","stock",
  "https://www.aliexpress.us/item/3256807453551230.html","buy from Seeed's own shop: the antenna and the 8 MB PSRAM must be the real ones"),
 ("Electronics","Camera OV5640 for XIAO Sense","Seeed OV5640 module made for the XIAO Sense, the spec sensor (rules 0.2)",1,6.37,"Q","stock",
  "https://www.aliexpress.us/item/3256806812593836.html","skip if the Sense batch already ships OV5640"),
 ("Electronics","Motor driver module","DRV8833 dual H-bridge, 18.5 x 16 x 1, two rows of six holes along the 16 mm edges, both bridges in parallel, EEP (nSLEEP) to 3V3",1,1.24,"Q","stock",
  "https://www.aliexpress.com/item/32752397186.html","$2.48 for two; the chip must be DRV8833PWP (metal pad under it), not PW: 3 A against 1 A in parallel; measure the board before gluing: sellers print package sizes, not board sizes"),
 ("Electronics","Servo","AGFRC C1.5CLS PRO linear, 1.5 g, digital coreless, 9 mm stroke, JST version, right-hand",1,9.95,"Q","stock",
  "https://www.aliexpress.us/item/3256801647384224.html","maker's store; $9.95 to $18.61 seen on different days"),
 ("Electronics","Motor","8520 coreless 3.7 V, shaft 1.0 mm (not 1.2)",1,1.50,"E","stock",
  "https://www.aliexpress.us/item/3256808828854746.html","8 pcs a pack; pack price not seen"),
 ("Electronics","Battery 1S LiPo","702030 ~300 mAh 25C WITH protection board, up to 31.7 x 19.9 x 7.6 over all",1,4.05,"SV","stock",
  "https://www.aliexpress.us/item/3256802488998084.html","ask the seller: protection board, trip current 4 A or more, plug"),
 ("Electronics","Driver bulk cap","220 uF 6.3 V tantalum, case B 3528, soldered on the driver's VCC/GND",1,0.20,"E","stock",
  "https://www.aliexpress.us/item/2251832779546992.html","10 pcs a pack"),
 ("Electronics","In-line plugs MX1.25","pre-crimped male + female with wire: 2p battery, 3p front lamp, 4p rear pod",3,0.30,"E","stock",
  "https://www.aliexpress.us/item/2255800578916075.html","one family for the whole car; not GH, not ZH"),
 ("Electronics","Front LEDs","0603 white on micro litz, 3 V: one behind each lamp hole",6,0.22,"Q","stock",
  "https://www.aliexpress.us/item/3256806434588593.html","50 pcs a lot, about $10.25"),
 ("Electronics","Rear LEDs","0603 red on micro litz, 3 V: tail + brake, one behind each lamp hole",6,0.22,"Q","stock",
  "https://www.aliexpress.us/item/3256806434588593.html","same listing, red"),
 ("Electronics","Timing sensor","Vishay TSSP77038, SMD, 38 kHz IR receiver for light barriers, 2.5 to 5.5 V: OUT to D8, VS to 3V3, GND",1,2.85,"Q","stock",
  "https://www.aliexpress.us/item/3256812285869618.html","TSSP77038TR, $5.69 seen for the smallest choice of a 2 to 20 pcs listing, taken as 2 pcs (pack not confirmed); must be TSSP, not TSOP (TSOP goes blind in a steady light); measure the body before printing the lid: seat drawn for 6.8 x 3.0 x 2.5"),
 ("Electronics","Harness resistors","axial 1/8 W: 1x 47 ohm (front LEDs) + 1x 100 ohm (rear LEDs) + 2x 100k (cell divider)",4,0.02,"E","stock",
  "https://www.aliexpress.com/w/wholesale-1-8w-resistor-kit.html","search page, any 1/8 W kit"),
 ("Electronics","Harness wire","black: 30 AWG OD 0.50 (signals) + 28 AWG OD 0.66 (power), routed by harness_route.py",1,0.40,"E","stock",
  "https://www.aliexpress.us/item/3256804720067942.html","about 0.8 m a car; check the outer diameter"),
 ("Electronics","Harness sundries","1 mm heat-shrink, black tape round the plugs, 0.6 double-sided foam tape (driver), kapton",1,0.15,"E","stock",
  "https://www.aliexpress.com/w/wholesale-heat-shrink-tube-1mm-black.html","consumable, search page"),
 # --- drive: stock parts, nothing turned
 ("Drive","Worm","m0.3 single-start brass, dia 4 x 4, bore 1.5 (pressed over the sleeve)",1,3.30,"SV","stock",
  "https://pojezdy.eu/en/96-m03-worm-gears","CZK 69; no match found on AliExpress; the CAD is drawn round this part"),
 ("Drive","Worm wheel","m0.3 20T Delrin, bore 2.0, 2.0 wide, PD 6.0 -> 20:1",1,3.80,"Q","stock",
  "http://pojezdy.eu/eshop/lang-en/width-2-mm/495-worm-gear-20t-2-0-2-0-modul-0-3-mm.html","CZK 79; same shop as the worm, so they mesh"),
 ("Drive","Brass tube 1.5 / 1.0","one size, cut with a blade: worm sleeve, 2 knuckle bushes, 2 bridge bushes",1,0.15,"SV","stock",
  "https://www.aliexpress.us/item/3256812653328935.html","replaces the turned bushes and the drilled worm; Loctite 638"),
 ("Drive","Thrust ball","steel ball dia 1.5, G10 to G100",1,0.05,"E","stock",
  "https://simplybearings.co.uk/shop/p35906/1.5mm-Diameter-Grade-100-Hardened-52100-Chrome-Steel-Ball-Bearings/product_info.html","consumable"),
 ("Drive","Rear bearings","MR52ZZ 2x5x2.5",2,0.85,"Q","stock",
  "https://bearingscanada.com/products/mr52zz-miniature-shielded-bearing-2x5x2","50 pcs ~$43"),
 ("Drive","Axles","stock Ø2.0 ground steel shaft: 1 rear, 2 front stubs; M2 thread cut by hand with a round die",3,0.12,"E","stock",
  "https://www.aliexpress.us/item/3256808032571507.html","no lathe: the thread is the shaft's own diameter"),
 ("Drive","Rear hubs","brass hex standoff M2 x 3, female-female, 4 mm across flats, filed to 2.3 long",2,0.10,"SV","stock",
  "https://www.aliexpress.us/item/2251832718469363.html","screwed on the axle with Loctite 638; check 4.0 across flats"),
 # --- front
 ("Front","Front bearings","682 2x5x1.5 open",4,0.45,"Q","stock",
  "https://www.aliexpress.com/i/10000304698557.html","10 pcs $4.52"),
 ("Front","Springs","stainless, wire 0.10, OD 1.2 to 1.4, cut to 6 coils",2,0.69,"Q","stock",
  "https://www.ebay.com/itm/226080845452","10 pcs $6.89"),
 ("Front","Kingpins","stock hardened dowel pin Ø1 x 8",2,0.05,"E","stock",
  "https://www.aliexpress.com/i/3256803957537916.html","replaces the cut and faced rod"),
 ("Front","Bump O-rings","NBR 1.5 x 0.5",2,0.05,"SV","stock",
  "https://www.mcmaster.com/o-rings/","not found in a catalogue yet: the first car runs without"),
 ("Front","Tie rods","music wire dia 0.8, Z-bend, bent by hand",2,0.05,"E","stock",
  "https://www.mcmaster.com/music-wire/",""),
 # --- fasteners: ONE screw, ONE nut
 ("Fasteners","The screw: M2 x 5 countersunk","DIN 965 / ISO 7046 A2: crash box 2, bridge 2, servo clamp 2, cockpit 4, pod 3, lid 1, cage 2",16,0.06,"E","stock",
  "https://lcsc.com/product-detail/phillips-recessed-countersunk-machine-screws_AOFENG-GB819-M2-0-4X5-304-A2-70-B_C5138760.html","one screw for the whole car (was six kinds)"),
 ("Fasteners","The nut: M2 thin hexagon","DIN 439 / GB 6172 A2, 4.0 across flats x 1.2: wheels 4 (painted signal blue), bridge feet 2",6,0.04,"E","stock",
  "https://www.aliexpress.com/item/33012003529.html","one nut for the whole car (was two kinds + studs)"),
 ("Fasteners","Magnets","N52 disc dia 3 x 1.5, bonded in the printed posts",4,0.15,"Q","stock",
  "https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs","$15 / 100"),
 ("Fasteners","Strike discs","mild steel dia 4.4 x 0.5, bonded in the shell (magnet targets)",4,0.10,"E","stock",
  "","punched from 0.5 steel sheet, not stainless; no source chosen yet"),
 ("Fasteners","Adhesives","Loctite 638, CA",1,0.30,"E","stock",
  "https://il.farnell.com/loctite/638/urethane-methacrylate-bottle-grn/dp/4313370","consumable share"),
 # --- plate and sheet
 ("Chassis","Chassis plate","6061-T6 1.6, JLCCNC, rib layout from topology optimization, black anodise",1,8.00,"E","custom",
  "https://jlccnc.com/capabilities/cnc-machining-service","get a real quote"),
 ("Chassis","Thermal + washer sheet","silicone thermal sheet 0.5: pad 14.5 x 5.2 and three punched Ø4 pod washers",1,0.10,"E","stock",
  "https://www.aliexpress.com/w/wholesale-thermal-pad-0.5mm.html","one sheet does both jobs (was two materials); search page"),
 ("Chassis","Cell guard","black FR4 (G10) sheet 0.25, 30.4 x 18.7, bonded on the plate under the cell",1,0.15,"E","custom",
  "https://www.aliexpress.com/w/wholesale-fr4-sheet-0.25mm.html","SAFETY part, never leave it out; search page"),
 ("Chassis","Skid dots","UHMW-PE tape 1.0, Ø3 punched",6,0.03,"SV","stock",
  "https://www.mcmaster.com/products/uhmw-polyethylene-tape/","replaces six tiny printed buttons that JLC would refuse"),
 ("Chassis","Decal sheet","one vinyl sheet: all marks, volt / blue / silver",1,1.50,"E","custom",
  "","replaces the engraved badges, the zirconia badge and the enamel fill; any local sticker shop"),
 # --- printed, MJF PA12-HP
 ("Printed","Cockpit module","JLC3DP MJF PA12-HP black",1,6.00,"E","custom","https://jlc3dp.com/3d-printing-quote","JLC3DP PA12 from $1 a part"),
 ("Printed","Rear pod gearbox","JLC3DP MJF PA12-HP black",1,3.50,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Crash box","JLC3DP MJF PA12-HP black, lamp grille and magnet posts in one piece",1,2.50,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Cockpit cover","JLC3DP MJF PA12-HP black",1,2.50,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Servo clamp","JLC3DP MJF PA12-HP black",1,1.50,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Harness lid","JLC3DP MJF PA12-HP black",1,1.50,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Rack bar","JLC3DP MJF PA12-HP black; pinned to the servo's own arm by two 0.8 wire pins",1,1.00,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Knuckles L/R","JLC3DP MJF PA12-HP black (was titanium)",2,1.00,"E","custom","https://jlc3dp.com/3d-printing-quote",""),
  ("Bought","Tyres","Turbo Racing C90 rubber tyre, 16 x 5.3, no. 430008 (60A), taken off its own rim; rim seat follows the measured tyre",4,1.71,"E","3256813593186329","https://www.aliexpress.com/item/3256813593186329.html","8 wheels for $13.65; JLC prints TPU by FDM only, from 30 x 30 x 15 mm"),
 # --- metal print
 ("Metal print","Rims","JLC3DP SLM aluminium 6061, 12-blade rally face, 13.2 x 5.05, about 1.3 g, painted white (JLC paint if they accept it on aluminium, else by hand), window pockets black",4,5.00,"E","custom",
  "https://jlc3dp.com/help/article/aluminium6061","body walls 1.5 and up; bearing seat dia 5 reamed by hand; get a real quote"),
 ("Metal print","Front bridge","JLC3DP SLM titanium TC4, 1.5 walls, painted signal blue",1,12.00,"E","custom",
  "https://jlc3dp.com/3d-printing/selective-laser-melting","was CNC; JLC lists TC4 from $8 a part; get a real quote"),
 ("Metal print","Motor cage","JLC3DP SLM titanium TC4, 1.5 walls, plain top without fins, painted signal blue",1,14.00,"E","custom",
  "https://jlc3dp.com/3d-printing/selective-laser-melting","was CNC; JLC lists TC4 from $8 a part; get a real quote"),
]

ST = {"Q":"price seen","E":"estimate","SV":"SKU not verified"}

def main():
    rows, tot, stock, custom, est = [], 0.0, 0.0, 0.0, 0.0
    for i, (g, p, s, q, u, st, k, l, n) in enumerate(B, 1):
        line = round(q * u, 2)
        tot += line
        if k == "stock": stock += line
        else: custom += line
        if st != "Q": est += line
        rows.append([i, g, p, s, q, f"{u:.2f}", f"{line:.2f}", st, k, l, n])
    with open(H / "BOM.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["#","group","part","spec","qty_per_car","unit_usd_at_100","line_usd","status","kind","link","note"])
        w.writerows(rows)
    md = ["| # | Group | Part | Spec | Qty | Unit $ | Line $ | Status | Link |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lk = f"[link]({r[9]})" if r[9] else "no source yet"
        md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {r[7]} | {lk} |")
    md += ["", f"**Per car: ${tot:.2f}** (stock ${stock:.2f}, custom ${custom:.2f}; "
           f"of which ${est:.2f} is estimate or unverified SKU). **100 cars: ${tot*100:,.0f}.**"]
    p = H / "BOM.md"
    t = p.read_text()
    a, b = "<!-- BOM:START -->", "<!-- BOM:END -->"
    t = t[:t.index(a)+len(a)] + "\n" + "\n".join(md) + "\n" + t[t.index(b):]
    p.write_text(t)
    print(f"{len(rows)} lines, per car ${tot:.2f}, stock {stock:.2f}, custom {custom:.2f}, est {est:.2f}")
    return tot, stock, custom, est

if __name__ == "__main__":
    main()
