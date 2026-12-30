# VEXAR presentation principle: "the glass and the juice"

*Standing rule from the owner (2026-12-19). It applies to every VEXAR decision, past and future: car, shell, parts, packaging, app, league, broadcast, shop and the reports written to the owner.*

## The principle

In Victor Antonio's sales demonstration, one jug of orange juice is poured into three glasses:
- a plain cup sells at 50 cents;
- a tall glass sells at $2;
- a stemmed glass on a silver tray, with an orange slice, sells at $6.

The juice never changes. People price the glass before they taste the juice. Before you spend money on core features, improve how the product is packaged, delivered and presented. That raises what people will pay straight away.

## How VEXAR applies it (the rules)

1. **The juice comes first and is never traded away.**
   - Latency stays the only criterion for every technical choice.
   - Fairness (AEQUITAS) and safety are never traded for looks.
   - On a racing part, presentation may not cost latency, cost grip, or move the camera.
   - A race-class shell stays ≤ 12 g. Display shells may weigh more.
2. **Then, the glass is designed on purpose, not left to chance.** Every deliverable gets an answer to three questions:
   - What does the customer see first?
   - What do they touch first?
   - What do they keep?
3. **Same juice, three glasses.** The product line sells one chassis in three presentations (below). The tiers differ in real presentation and service, never in fairness-relevant performance. Every car in a race class is equal.
4. **The garnish has to be true.**
   - Make no claim we cannot prove: no fake scarcity, no fake reviews, no invented specs.
   - A number on the box (latency, calibration, serial) is a measured number.
   - The source for these limits is Israeli consumer-protection law and the `consumer-psychology-ethics` limits.
5. **Own the glass.**
   - The visible design has to be ours: the shell, the livery and the Apex V emblem (brand v2, `brand/BRAND.md`).
   - A copy of a real car's body cannot be sold and cannot be built into a brand. This is why the WR-1's written attorney opinion must cover sales before a printed shell is sold (see `CLAUDE.md`, `cad/SHELLS.md`).
6. **Show the hero first.** Every report, shop page and pitch opens with the best real image of the thing, such as a studio render or a photo. Tables and specs come after it.

## Same juice, three glasses: the S-43 line (proposal of 2026-12-19, prices not set, paymentsLive=false; the shell today is WR-1)

| | Garage (the cup) | Race (the tall glass) | Signature (the goblet on a tray) |
|---|---|---|---|
| Chassis | S-43 kit, builder assembles | assembled, calibrated, sealed for the league | assembled, calibrated, sealed |
| Shell | RX-1 raw MJF grey | RX-1 vapour-smoothed, VEXAR livery | RX-1 hand-finished, numbered livery, clear-coated |
| Metal | standard | standard | visible Ti parts: knuckles, bulkhead, caps (`cad/METAL_PLAN.md`) |
| Box | recycled kraft tray | black box, foam insert, quick-start card | display plinth with clear cover, the car on show |
| Papers | QR to the manual | **Car Passport** card: serial, calibrated speed cap, measured latency | Passport + homologation certificate signed by race control |
| Service | — | one league entry | league entry, a track session on the VEXAR Circuit, onboard video of it |

- The chassis, firmware, latency and race-class speed are identical in all three. The car is the juice.
- The Signature tier anchors the price; most buyers take Race. Prices are for the owner and an accountant to set.

## Past decisions, re-read through the principle

| Decision | Verdict | Change |
|---|---|---|
| GT-R V2 reference shell as the body | wrong glass: a copy of a protected design, not ours, not print-ready | **replaced by the original RX-1 "Negev" rally shell** (this change). GT-R stays in git history. |
| SB03 shell | same problem (a maker's design) | display study only, not for sale |
| MJF parts left natural sand-blasted grey | fine hidden, cheap-looking when visible | visible parts are dyed black and vapour-smoothed (satin); hidden parts stay raw |
| Signal-blue anodised Ti wheel nuts with the V | right: this is the orange slice | keep it on every tier |
| Ti printed knuckles and bulkhead (METAL_PLAN) | right glass, but only if it is seen | show it through the arches and in the box (Signature) |
| Per-car speed calibration (AEQUITAS) | hidden juice | print it: the **Car Passport** shows the car's own calibration and measured latency |
| Digital hood ad in the driver view | right: sponsor glass that costs no latency | keep it; ads must never cover the road |
| Broadcast overlays (`broadcast/`) | right: the race as a show | the same look goes on the shop and the app (motorsport grade, one type system) |
| Shop page with placeholder images | wrong glass | real renders on a dark studio set; never supplier photos (owner rule) |
| Reports to the owner | started with tables | open with the hero image, then the facts |

## Checklist for any new VEXAR decision

- [ ] Does it hurt the juice: latency, fairness, safety or grip? If yes, stop.
- [ ] What is the first thing seen, touched and kept? Is each one designed?
- [ ] Is the visible design ours (no copied trade dress)?
- [ ] Which glass (tier) does it belong to? Does it stay true at that tier?
- [ ] Is every number shown to the customer measured?
- [ ] Does the report open with the hero image?
