#!/usr/bin/env python3
"""VEXAR S-43 chassis BOM: one source of truth -> BOM.csv + the table in BOM.md.

Prices are USD per unit at about 100 cars, researched 2026-12-23.
status:
  Q  = price seen on the linked page (snapshot; it moves)
  E  = estimate (custom part, or no price on the page)
  SV = the exact SKU is not verified (size/bore/length still to confirm)
kind: stock = off-the-shelf product, custom = made to our drawing at a service.
The shell (GX-1) is NOT in this BOM: legal hold, see CLAUDE.md.
Run: python cad/bom.py
"""
import csv, pathlib

H = pathlib.Path(__file__).parent

# (group, part, spec, qty, unit_usd, status, kind, link, note)
B = [
 # --- electronics, stock
 ("Electronics","XIAO ESP32S3 Sense","Seeed 113991115, board + Sense camera board, ext. antenna in box",1,13.99,"Q","stock",
  "https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html","list price $13.99 (Makezine / Switch Science snapshots)"),
 ("Electronics","Camera OV5640 for XIAO Sense","Seeed 114993115, the spec sensor (rules 0.2)",1,11.99,"Q","stock",
  "https://www.digikey.co.uk/en/products/detail/seeed-technology-co-ltd/114993115/21277047","Seeed sheet $11.99; skip if the Sense batch already ships OV5640"),
 ("Electronics","Antenna 2.4 GHz FPC + U.FL","in the XIAO box; spare = Molex 146153-0100 (100 mm coax)",1,0.00,"Q","stock",
  "https://www.digikey.com/en/products/detail/molex/1461530100/5455886","spare $1.45 @100"),
 ("Electronics","Motor driver","TI DRV8833RTYR WQFN-16, bridges paralleled",1,0.82,"Q","stock",
  "https://www.lcsc.com/product-detail/C154936.html","LCSC C154936 $0.67-0.99"),
 ("Electronics","Buck-boost 3.3 V","TI TPS63802DLAR",1,0.80,"Q","stock",
  "https://www.lcsc.com/product-detail/C2845237.html","LCSC C2845237 $0.64 @1000, $1.00 @1"),
 ("Electronics","Inductor for TPS63802","0.47 uH, Isat >= 3 A, 2520 class (TI datasheet value)",1,0.15,"E","stock",
  "https://www.lcsc.com/search?q=0.47uH%20power%20inductor","SKU to choose at layout"),
 ("Electronics","Bulk caps","220 uF polymer (motor rail) + 100 uF (ESP rail)",1,0.40,"E","stock",
  "https://www.lcsc.com/search?q=220uF%20polymer","SKU to choose at layout"),
 ("Electronics","0603 passives","resistors + MLCCs, ~20 pcs",1,0.20,"E","stock",
  "https://jlcpcb.com/parts/basic_parts","JLC basic parts"),
 ("Electronics","Power switch","SMD slide switch at the sill",1,0.10,"E","stock",
  "https://www.lcsc.com/search?q=SMD%20slide%20switch","SKU to choose at layout"),
 ("Electronics","J1 servo socket","JST BM03B-SRSS-TB, SH 3p vertical",1,0.20,"Q","stock",
  "https://www.lcsc.com/product-detail/C160389.html","LCSC C160389 $0.20 @150"),
 ("Electronics","J2 front lamp socket","JST BM02B-SRSS-TB, SH 2p vertical",1,0.18,"E","stock",
  "https://www.lcsc.com/search?q=BM02B-SRSS-TB","same family as J1"),
 ("Electronics","J3 rear pod socket","JST B4B-PH-K-S, PH 4p vertical",1,0.06,"SV","stock",
  "https://www.lcsc.com/search?q=B4B-PH-K-S","price not seen"),
 ("Electronics","Mating plugs + crimps","SHR-03V-S-B, SHR-02V-S-B, PHR-4 + pre-crimped leads",1,0.40,"E","stock",
  "https://www.lcsc.com/search?q=SHR-03V-S-B","or buy pre-crimped JST leads"),
 ("Electronics","Battery in-line plug","Molex PicoBlade 51021-0200 + 51047-0200 + crimps",1,0.30,"Q","stock",
  "https://lcsc.com/product-detail/Housings-Wire-To-Board-Wire-To-Wire_MOLEX-510470200_C505086.html","housings $0.04-0.10; crimps extra"),
 ("Electronics","Front LEDs","white side-view 0603",2,0.05,"E","stock",
  "https://www.lcsc.com/search?q=side%20view%20LED%20white","SKU to choose"),
 ("Electronics","Rear LEDs","red 0603 (tail + brake)",2,0.03,"E","stock",
  "https://www.lcsc.com/search?q=0603%20red%20LED","SKU to choose"),
 ("Electronics","Hook-up wire","30 AWG silicone, motor/lamp/battery leads",1,0.30,"E","stock",
  "https://www.mcmaster.com/wire/","consumable share"),
 # --- power
 ("Power","Battery 1S LiPo","702030 class ~300 mAh, >=15C, WITH PCM",1,9.10,"SV","stock",
  "https://ampul.eu/en/battery/4616-li-pol-battery-300mah-37v-702030-25c","EUR 9.10 retail, NO PCM on this one; need a PCM cell from a cell maker (~$4-5 @100)"),
 ("Power","Battery finish","matte black PVC heat-shrink + kapton + silver foil label",1,0.20,"E","stock",
  "https://www.mcmaster.com/heat-shrink-tubing/","consumable"),
 # --- drive
 ("Drive","Servo","Spektrum SPMSA2005 linear, 1.8 g, 16x15x8.2, 9.1 mm stroke, JST-SH",1,22.99,"Q","stock",
  "https://www.horizonhobby.com/product/a2005-ultra-micro-analog-1.8g-linear-aircraft-servo/SPMSA2005.html","Horizon $22.99, Spektrum site $17.99"),
 ("Drive","Motor","8520 coreless 3.7 V ~53k rpm",1,3.00,"Q","stock",
  "https://www.dfrobot.com/product-2311.html","DFRobot FIT0796 4-pack $12 (confirm the 8.5x20 listing); single $5.99 Tinkersphere"),
 ("Drive","Worm","m0.3 single-start brass, bore 1.0",1,3.50,"SV","stock",
  "https://nwsl.com/collections/0-3-mod-gears","NWSL 0.3 mod worms are 1.5/2.0 bore: confirm 8520 shaft and bore"),
 ("Drive","Worm wheel","m0.3 20T POM (Delrin) -> 20:1",1,3.50,"SV","stock",
  "https://nwsl.com/collections/0-3-mod-gears","20T in POM not confirmed; brass 20T is the fallback"),
 ("Drive","Thrust ball","G10 steel ball dia 1.0",1,0.05,"E","stock",
  "https://www.mcmaster.com/balls/","consumable"),
 ("Drive","Rear bearings","MR52ZZ 2x5x2.5",2,0.85,"Q","stock",
  "https://bearingscanada.com/products/mr52zz-miniature-shielded-bearing-2x5x2","50 pcs ~$43 (eBay) = $0.85; VXB retail ~$14"),
 ("Drive","Rear hubs","brass hex standoff M2, 4 mm A/F, 4 mm long, drilled dia 2",2,0.30,"Q","stock",
  "https://www.digikey.co.uk/en/products/detail/harwin-inc/R20-1000402/3924421","Harwin R20-1000402"),
 ("Drive","Rear axle","silver-steel dia 2.0 rod, cut + M2x0.4 both ends",1,0.15,"E","stock",
  "https://www.mcmaster.com/drill-rod/","333 mm bar ~ $4 makes ~10 axles"),
 ("Drive","Pod isolators","silicone 40A 0.6 thick, punched washers",3,0.02,"E","stock",
  "https://www.mcmaster.com/silicone-rubber/","from sheet"),
 # --- steering / front
 ("Front","Front bearings","682 2x5x1.5 open",4,1.00,"Q","stock",
  "https://smallbearings.com/products/682-bearing-2x5x1-5-open-miniature","$5.55 retail each; ~$1 in bulk (estimate)"),
 ("Front","Springs","Lee Spring CID010ZL03S stainless, OD 1.30, wire 0.10, cut to 6 coils",2,1.50,"E","stock",
  "https://www.leespring.com/product/compression-spring-cid010zl03s-stainless-steel","page shows no price"),
 ("Front","Bump O-rings","NBR 1.5 x 0.5",2,0.05,"SV","stock",
  "https://www.mcmaster.com/o-rings/","1.5x0.5 not found yet in a catalogue"),
 ("Front","Kingpins","silver-steel dia 1.0 rod, cut",2,0.05,"E","stock",
  "https://www.mcmaster.com/drill-rod/",""),
 ("Front","Kingpin bushes","brass tube OD 1.6 x wall 0.3 (ID 1.0)",2,0.05,"SV","stock",
  "https://www.scalemodelshop.co.uk/albion-alloys-brass-micro-tube-mbt16/","Albion MBT16 is ID 1.4 (wall 0.1): wrong; find 1.6x1.0 or turn a bush"),
 ("Front","Stub axles","silver-steel dia 2.0 rod, cut + M2x0.4",2,0.15,"E","stock",
  "https://www.mcmaster.com/drill-rod/",""),
 ("Front","Tie rods","music wire dia 0.8, Z-bend",2,0.05,"E","stock",
  "https://www.mcmaster.com/music-wire/",""),
 ("Front","Bump collars","brass top-hat, turned from dia 3.2 rod",2,0.80,"E","custom",
  "https://www.pcbway.com/rapid-prototyping/cnc-machining/","Swiss-turned at 100"),
 # --- fasteners / magnets
 ("Fasteners","Socket cap screws","DIN 912 M1.4 A2, polished (length not set in docs)",5,0.20,"SV","stock",
  "https://accu-components.com/us/metric-cap-head-screws/3774-SSCF-M1-4-5-A2","length to set from CAD"),
 ("Fasteners","Pan-head screws","DIN 7985 M1.4 A2 (pod)",3,0.20,"SV","stock",
  "https://accu-components.com/us/","length to set from CAD"),
 ("Fasteners","Set screws","DIN 913 M2x8 black 45H (front magnets)",2,0.10,"E","stock",
  "https://www.mcmaster.com/din-913-set-screws",""),
 ("Fasteners","Set screws","DIN 913 M2x10 black 45H (rear magnets)",2,0.10,"E","stock",
  "https://www.mcmaster.com/din-913-set-screws",""),
 ("Fasteners","Nuts","DIN 934 M2 steel, black zinc",4,0.03,"E","stock",
  "https://accu-components.com/us/",""),
 ("Fasteners","Magnets","N52 disc dia 3 x 1.5, Ni-Cu-Ni",4,0.15,"Q","stock",
  "https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs","$15 / 100 pcs, cheaper in packs"),
 ("Fasteners","Adhesives","Loctite 638 + 243, CA",1,0.30,"E","stock",
  "https://www.mcmaster.com/loctite/","consumable share"),
 # --- custom: boards and sheet metal
 ("Chassis","Wiring board","4-layer FR4 0.6 mm, ENIG, matte black",1,4.50,"E","custom",
  "https://www.pcbway.com/orderonline.aspx","JLCPCB has no 4L at 0.6 (min 0.8); PCBWay lists 4L 0.6"),
 ("Chassis","Lamp boards","FR4 0.8 front + rear, panelised with the main board",2,0.40,"E","custom",
  "https://www.pcbway.com/orderonline.aspx",""),
 ("Chassis","Isolation film","polyimide 0.1 PSA both sides, die-cut",1,0.50,"E","stock",
  "https://www.mcmaster.com/products/double-sided-kapton/","McMaster stock is 0.064 mm: check 0.1 or accept 0.064"),
 ("Chassis","Chassis plate","6061-T6 0.9, laser cut, hard black anodise, laser engraved",1,6.00,"E","custom",
  "https://sendcutsend.com/materials/6061-aluminum","SCS cuts 0.040\" (1.02) at $1.14 @100 before anodise; 0.9 needs another shop"),
 ("Chassis","Bridge plate","6061-T6 1.0, brushed, engraved",1,1.20,"E","custom",
  "https://sendcutsend.com/materials/6061-aluminum","0.040\" stock fits"),
 ("Chassis","Worm cover","6061 0.8, brushed, engraved",1,1.00,"E","custom",
  "https://sendcutsend.com/materials/6061-aluminum",""),
 ("Chassis","Deck badge","6061 0.5, brushed, engraved",1,0.80,"E","custom",
  "https://sendcutsend.com/materials/6061-aluminum",""),
 ("Chassis","Tail badge","black zirconia 3Y-TZP 0.5, laser cut + mark",1,3.00,"E","custom",
  "","no service chosen yet"),
 # --- custom: printed
 ("Printed","Cockpit module","MJF PA12: cell cage, XIAO cradle, camera, antenna spine",1,6.00,"E","custom",
  "https://jlc3dp.com/3d-printing-quote","JLC3DP PA12 from $1/part"),
 ("Printed","Cockpit cover","MJF PA12 dyed black, vapour smoothed",1,6.00,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Cover enamel fill","volt / blue / silver, hand filled",1,0.30,"E","stock",
  "","consumable"),
 ("Printed","Crash box","MJF PA12, holds lamp board + 2 magnets",1,2.50,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Rear pod gearbox","MJF PA12",1,3.00,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Rack bar","MJF PA12 on the servo slider",1,1.00,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Skid buttons","MJF PA12, 1.3 proud",6,0.25,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Tyres","TPU 85A (MJF/SLS) or cast urethane 30-40A",4,1.50,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Tyre sidewall print","pad print, volt ink",4,0.25,"E","custom",
  "",""),
 # --- custom: titanium
 ("Titanium","Rims","Ti-6Al-4V SLM, polished",4,12.00,"E","custom",
  "https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting","JLC3DP Ti TC4 'from $8'; blog $5-20/cm3"),
 ("Titanium","Knuckles L/R","Ti-6Al-4V SLM, bores reamed",2,10.00,"E","custom",
  "https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting",""),
 ("Titanium","Front bulkhead","Ti-6Al-4V SLM, bead blast, holes reamed",1,10.00,"E","custom",
  "https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting",""),
 ("Titanium","Centre-lock wheel nuts","Ti-6Al-4V turned, M2x0.4 blind, laser V, blue anodise",4,4.00,"E","custom",
  "https://www.pcbway.com/rapid-prototyping/cnc-machining/","CNC small batch"),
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
