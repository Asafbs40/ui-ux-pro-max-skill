#!/usr/bin/env python3
"""VEXAR S-43 chassis BOM: one source of truth -> BOM.csv + the table in BOM.md.

Prices are USD per unit at about 100 cars, researched 2026-12-23, five re-checked 2026-12-24.
v4.4 (2026-12-26): first-car check, see first_car.py; quantities to buy for ONE car are there.
status:
  Q  = price seen on the linked page (snapshot; it moves)
  E  = estimate (custom part, or no price on the page)
  SV = the exact SKU is not verified (size/bore/length still to confirm)
kind: stock = off-the-shelf product, custom = made to our drawing at a service.
The shell (WR-1) is NOT in this BOM: legal hold, see CLAUDE.md.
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
 # v3.8 (2026-12-23): no custom PCB. Stock driver module + hand-made harness of stock wire and in-line plugs.
 ("Electronics","Motor driver module","Pololu #4733 MP6550 carrier 12.7x15.2, VIN 1.8-22 V, 2.5 A limit (ISET 2k)",1,4.63,"Q","stock",
  "https://www.pololu.com/product/4733","$4.63 @100, $5.95 for one (search snapshot 2026-12-24); v4.4: no VCC pin, 3V3 goes to SLEEP (logic supply + enable)"),
 ("Electronics","Driver bulk cap","220 uF 6.3 V polymer, case B 3528, KEMET T520B227M006ATE025, soldered on the carrier's VIN/GND",1,0.30,"E","stock",
  "https://findchips.com/search/T520B227M006ATE025","SKU chosen 2026-12-26; $1.47 for one"),
 ("Electronics","Front lamp plug","Molex PicoBlade 3p in-line: 51021-0300 + 51047-0300 + crimps (pin 2 blank: keying)",1,0.35,"E","stock",
  "https://www.lcsc.com/search?q=51021-0300",""),
 ("Electronics","Rear pod plug","Molex PicoBlade 4p in-line: 51021-0400 + 51047-0400 + crimps (motor x2, lamp, GND)",1,0.40,"E","stock",
  "https://www.lcsc.com/search?q=51021-0400",""),
 ("Electronics","Servo extension","Spektrum SPMA2000 3 inch ultra-micro servo extension, cut: mates the servo's JST-SHR plug",1,5.99,"Q","stock",
  "https://www.spektrumrc.com/product/spektrum-extension-lead-ultra-micro-3/SPMA2000.html","$5.99 on the maker's page, JST-SHR 1.0 (2026-12-26); a crimped JST-SHR pigtail would be far cheaper; check pin order (JST-SH leads can swap pins 1 and 3)"),
 ("Electronics","Battery in-line plug","Molex PicoBlade 51021-0200 + 51047-0200 + crimps",1,0.30,"Q","stock",
  "https://lcsc.com/product-detail/Housings-Wire-To-Board-Wire-To-Wire_MOLEX-510470200_C505086.html","housings $0.04-0.10; crimps extra"),
 ("Electronics","Front LEDs","pre-wired 0603 white on micro litz (EVE Modeler T0603 class)",2,0.40,"E","stock",
  "","no source yet; EVE Modeler L0603 red seen at $7.99 / 20"),
 ("Electronics","Rear LEDs","pre-wired 0603 red on micro litz (EVE Modeler L0603 class): tail + brake",2,0.40,"E","stock",
  "","no source yet; seen at $7.99 / 20"),
 ("Electronics","Harness resistors","axial 1/8 W in heat-shrink: 2 LED resistors + 100k/100k cell divider at the XIAO",4,0.02,"E","stock",
  "https://www.lcsc.com/search?q=axial%20resistor%201%2F8W",""),
 ("Electronics","Harness wire","black: 30 AWG Kynar wire-wrap OD 0.50 (signals) + 28 AWG PTFE OD 0.66 (power), routed by harness_route.py",1,0.40,"E","stock",
  "https://www.mcmaster.com/wire/","consumable share; ~0.8 m a car"),
 ("Electronics","Harness sundries","1 mm heat-shrink, printed wire sleeves, black PET tape round the plugs, 0.6 VHB strip (driver), tinned GND loop under one leg screw",1,0.15,"E","stock",
  "https://www.mcmaster.com/heat-shrink-tubing/","consumable"),
 # --- power
 ("Power","Battery 1S LiPo","702030 class ~300 mAh, >=15C, WITH PCM",1,9.10,"SV","stock",
  "https://ampul.eu/en/battery/4616-li-pol-battery-300mah-37v-702030-25c","EUR 9.10 retail, NO PCM on this one; need a PCM cell from a cell maker (~$4-5 @100)"),
 ("Power","Battery finish","matte black PVC heat-shrink + kapton + silver foil label",1,0.20,"E","stock",
  "https://www.mcmaster.com/heat-shrink-tubing/","consumable"),
 # --- drive
 ("Drive","Servo","Spektrum SPMSA2005 linear, 1.8 g, 16x15x8.2, 9.1 mm stroke, JST-SH",1,22.99,"Q","stock",
  "https://www.horizonhobby.com/product/a2005-ultra-micro-analog-1.8g-linear-aircraft-servo/SPMSA2005.html","Horizon $22.99, Spektrum site $17.99 (kept the higher; seen again 2026-12-24)"),
 ("Drive","Motor","8520 coreless 3.7 V ~53k rpm",1,3.00,"Q","stock",
  "https://www.dfrobot.com/product-2311.html","DFRobot FIT0796 4-pack $12 (confirm the 8.5x20 listing); single $5.99 Tinkersphere"),
 ("Drive","Worm","m0.3 single-start brass, dia 4 x 4, bore 1.5 (pressed over the sleeve)",1,3.30,"SV","stock",
  "https://pojezdy.eu/en/96-m03-worm-gears","v4.4: CZK 69 (about $3.30), search snapshot 2026-12-26; thread hand not stated (only swaps the motor direction). The CAD is drawn round this part"),
 ("Drive","Worm sleeve","brass tube OD 1.5 / ID 1.0, 4 long, Loctite 638 on the 8520 shaft",1,0.10,"SV","stock",
  "https://www.aliexpress.us/item/3256812653328935.html","OD 1.5 x ID 1.0 is listed; concentricity to check on the lathe"),
 ("Drive","Worm wheel","m0.3 20T Delrin, bore 2.0, 2.0 wide, PD 6.0 -> 20:1",1,3.80,"Q","stock",
  "http://pojezdy.eu/eshop/lang-en/width-2-mm/495-worm-gear-20t-2-0-2-0-modul-0-3-mm.html","v4.4: found, an exact match: CZK 79 (about $3.80), search snapshot 2026-12-26; stock not seen"),
 ("Drive","Thrust ball","G10 steel ball dia 1.0",1,0.05,"E","stock",
  "https://www.mcmaster.com/balls/","consumable"),
 ("Drive","Rear bearings","MR52ZZ 2x5x2.5",2,0.85,"Q","stock",
  "https://bearingscanada.com/products/mr52zz-miniature-shielded-bearing-2x5x2","50 pcs ~$43 (eBay) = $0.85; VXB retail ~$14"),
 ("Drive","Rear hubs","brass hex standoff M2, 4 mm A/F, 4 mm long, drilled dia 2",2,0.30,"Q","stock",
  "https://www.digikey.co.uk/en/products/detail/harwin-inc/R20-1000402/3924421","Harwin R20-1000402"),
 ("Drive","Rear axle","silver-steel dia 2.0 rod, cut, ends turned to 1.6 and threaded M1.6x0.35",1,0.15,"E","stock",
  "https://www.mcmaster.com/drill-rod/","333 mm bar ~ $4 makes ~10 axles"),
 ("Drive","Pod isolators","silicone 40A 0.6 thick, punched washers",3,0.02,"E","stock",
  "https://www.mcmaster.com/silicone-rubber/","from sheet"),
 # --- steering / front
 ("Front","Front bearings","682 2x5x1.5 open",4,1.00,"Q","stock",
  "https://www.123bearing.com/bearing-housing/deep-groove-bearing/single-row/682","$3.08 for one (2026-12-26); $5.55 retail each; ~$1 in bulk (estimate)"),
 ("Front","Springs","Lee Spring CID010ZL03S stainless, OD 1.30, wire 0.10, cut to 6 coils",2,1.50,"E","stock",
  "https://www.leespring.com/product/compression-spring-cid010zl03s-stainless-steel","page shows no price"),
 ("Front","Bump O-rings","NBR 1.5 x 0.5",2,0.05,"SV","stock",
  "https://www.mcmaster.com/o-rings/","1.5x0.5 not found yet in a catalogue"),
 ("Front","Kingpins","silver-steel dia 1.0 rod, cut",2,0.05,"E","stock",
  "https://www.mcmaster.com/drill-rod/",""),
 ("Front","Kingpin bushes","brass tube OD 1.6 x wall 0.3 (ID 1.0)",2,0.05,"SV","stock",
  "https://www.scalemodelshop.co.uk/albion-alloys-brass-micro-tube-mbt16/","Albion MBT16 is ID 1.4 (wall 0.1): wrong; find 1.6x1.0 or turn a bush"),
 ("Front","Stub axles","silver-steel dia 2.0 rod, cut, outer end turned to 1.6 and threaded M1.6x0.35",2,0.15,"E","stock",
  "https://www.mcmaster.com/drill-rod/",""),
 ("Front","Tie rods","music wire dia 0.8, Z-bend",2,0.05,"E","stock",
  "https://www.mcmaster.com/music-wire/",""),
 ("Front","Bump collars","brass top-hat, turned from dia 3.2 rod",2,0.80,"E","custom",
  "https://www.pcbway.com/rapid-prototyping/cnc-machining/","Swiss-turned at 100"),
 # --- fasteners / magnets
 ("Fasteners","Socket cap screws","DIN 912 M1.4 A2, polished: bridge 2x M1.4x8, harness lid 2x M1.4x5, motor cage 2x M1.4x4",6,0.20,"Q","stock",
  "https://accu-components.com/us/metric-cap-head-screws/3774-SSCF-M1-4-5-A2","v4.4: lengths set from the CAD; the x4 is 3773-SSCF-M1-4-4-A2"),
 ("Fasteners","Countersunk screws","DIN 965 M1.4 A2, flush under the plate: crash box 2x M1.4x3 (file to 2.8), servo clamp 2x and cockpit legs 4x M1.4x4",8,0.20,"SV","stock",
  "https://accu-components.com/us/","v4.4: 3 more, the cockpit legs were not held to the plate; slotted DIN 963 fits the same seat"),
 ("Fasteners","Pan-head screws","DIN 7985 M1.4x4 A2 (pod)",3,0.20,"Q","stock",
  "https://accu-components.com/us/phillips-pan-head-screws/65354-SIP-M1-4-4-A2","v4.4: length set from the CAD"),
 ("Fasteners","Set screws","DIN 913 M2x8 black 45H (front magnets)",2,0.10,"E","stock",
  "https://www.mcmaster.com/din-913-set-screws",""),
 ("Fasteners","Set screws","DIN 913 M2x8 black 45H (rear magnets; was 10, the CAD stud is 8)",2,0.10,"E","stock",
  "https://www.mcmaster.com/din-913-set-screws",""),
 ("Fasteners","Nuts","DIN 934 M2 steel, black zinc",4,0.03,"E","stock",
  "https://accu-components.com/us/",""),
 ("Fasteners","Magnets","N52 disc dia 3 x 1.5, Ni-Cu-Ni",4,0.15,"Q","stock",
  "https://www.jc-magnetics.com/Magnet-N52-3mmx1_5mm-Discs","$15 / 100 pcs, cheaper in packs"),
 ("Fasteners","Strike discs","mild steel dia 4.4 x 0.5, bonded in the shell (magnet targets)",4,0.10,"E","custom",
  "","v4.4: was missing; punched from 0.5 sheet"),
 ("Fasteners","Adhesives","Loctite 638 + 243, CA",1,0.30,"E","stock",
  "https://www.mcmaster.com/loctite/","consumable share"),
 # --- custom: boards and sheet metal
 ("Chassis","Chassis plate","6061-T6 1.6 (0.063\" stock), laser cut, rib layout from topology optimization (v4.2), hard black anodise, laser engraved; no wiring PCB",1,6.50,"E","custom",
  "https://jlccnc.com/","SendCutSend does not ship to Israel (US and Canada only): use a CNC service; SCS stocks 0.063\" = 1.60: the old 0.9 + 0.1 film + 0.6 PCB stack, every interface z unchanged"),
 ("Chassis","Front bridge","CNC 6061-T6, one piece (plate + legs + ribs), signal-blue hard anodise, laser mark",1,14.00,"E","custom",
  "https://www.pcbway.com/rapid-prototyping/cnc-machining/","v4.0: replaces the bridge plate ($1.20) and the Ti bulkhead ($10.00); get a real quote at 100"),
 ("Chassis","Motor cage","CNC 6061-T6, one piece (worm cover + clamp + fins), signal-blue hard anodise, laser mark",1,14.00,"E","custom",
  "https://www.pcbway.com/rapid-prototyping/cnc-machining/","v4.0: replaces the worm cover ($1.00); 1.0 end mill between the fins; get a real quote at 100"),
 ("Chassis","Thermal pad","silicone 0.5 sheet, cut 14.5 x 5.2",1,0.10,"E","stock",
  "https://www.digikey.com/en/products/filter/thermal-pads-sheets/218","share of a sheet"),
 ("Chassis","Cell guard","black FR4 (G10) sheet 0.25, 30.4 x 18.7, bonded on the ladder plate under the cell",1,0.15,"E","custom",
  "","v4.1: nothing from the track reaches the pouch cell; share of a sheet, no source chosen yet"),
 ("Chassis","Deck badge","6061 0.5, black anodise, laser engraved",1,0.80,"E","custom",
  "https://sendcutsend.com/materials/6061-aluminum",""),
 ("Chassis","Tail badge","black zirconia 3Y-TZP 0.5, laser cut + mark",1,3.00,"E","custom",
  "","no service chosen yet"),
 # --- custom: printed
 ("Printed","Cockpit module","MJF PA12: cell cage, XIAO cradle, camera, antenna spine, two slotted side boxes",1,6.00,"E","custom",
  "https://jlc3dp.com/3d-printing-quote","JLC3DP PA12 from $1/part"),
 ("Printed","Servo clamp","MJF PA12, strap + slotted cheeks",1,1.50,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Harness lid","MJF PA12, over the deck wires",1,1.50,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Cockpit cover","MJF PA12 dyed black, vapour smoothed; rib cage (v4.1)",1,6.00,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Cover enamel fill","volt / blue / silver, hand filled",1,0.30,"E","stock",
  "","consumable"),
 ("Printed","Crash box","MJF PA12, front lamp grille printed in one piece, stiffened middle (v4.3) + 2 magnets",1,2.50,"E","custom",
  "https://jlc3dp.com/3d-printing-quote",""),
 ("Printed","Rear pod gearbox","MJF PA12, gusset beam and open motor cradle (v4.3), rear lamp carrier printed in one piece",1,3.00,"E","custom",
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
  "https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting","JLC3DP Ti TC4 'from $8' before a 47% cut on 2026-07-24; needs a quote with polishing"),
 ("Titanium","Knuckles L/R","Ti-6Al-4V SLM, bores reamed",2,10.00,"E","custom",
  "https://jlc3dp.com/capabilities/3d-printing-service/selective-laser-melting",""),
 ("Fasteners","Wheel nuts","Thin hexagon nut M1.6 ISO 4035 / DIN 439-B, A2",4,0.10,"E","stock",
  "https://accu-components.com/us/","replaces the turned Ti cap nuts (4 x $4); the axle ends need turning to M1.6 at a lathe"),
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
