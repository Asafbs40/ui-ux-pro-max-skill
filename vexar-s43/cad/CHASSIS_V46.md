# Chassis v4.6 and shell of 2026-12-28

![close-up](../out_v2/renders/wr1_front_wing.jpg)

Owner's requests of 2026-12-28: lamps as plain holes with the LEDs behind them, mirrors tight on the shell, every intake a real hole, vented front wings, a stronger hold of the shell in crashes.

## Lamps
- The shell has three plain round holes a side, front (2.1 mm) and rear (1.9 mm). No lens, no ring, no recess.
- One LED sits on the axis of each hole: 12 LEDs, was 4. Front y 10.4 / 13.5 / 16.6, z 14.45 mm; rear y 11.1 / 13.9 / 16.7, z 17.0 mm (17.8 until 2026-12-29) (`LAMP_F`, `LAMP_R` in `s43v2.py`, `LAMP_HF`, `LAMP_HR` in `shell_wr1.py`: change them together).
- One resistor per pin: 47 ohm for the six white, 100 ohm for the six red. The six share the current of one pin (12 to 15 mA, calculated, not measured), so each is dimmer than a single LED would be.

## Shell in a crash
- The shell already sits on **four** magnet posts, two in front and two at the back (a picture from one side shows two). A magnet holds against a pull, hardly against a push from the side, so a fifth magnet would not have helped much there.
- New: the shell has a printed collar round each post, 0.45 mm larger than the post, open to the rear at the back pair. In a hit the plastic collar meets the post, and the magnets only keep the shell down. It still lifts straight off.
- The four posts are as thick as their magnet cup all the way down.
- Same loads, before = 100 (`topo_parts.py cmp`, estimated loads, a comparison and not a crash test):

| Part | Mass g | Stiffness | Highest stress MPa |
|---|---|---|---|
| crash box | 0.585 -> 0.769 | wall hit 129, corner hit 229, shell pushed 169, shell pushed sideways 151 | 14.7 -> 7.3 |
| rear pod | 1.885 -> 2.051 | rear hit on the shell 114, shell pulled off 112, motor pushes 96, others 101 to 108 | 4.9 -> 4.4 |

(The first mass is that of v4.5, so it also holds the higher lamp carriers.)

## Shell outside
- Front (owner's picture, evening of 2026-12-28): four louvred vents in the bonnet, two plain openings behind the inner pair instead of the one wide scoop (flush with the bonnet since 2026-12-29, owner: they were raised scoops by mistake; `SCOOP`), front wings that rise about 1 mm over the bonnet above the wheels, with a crease between them. The arch lip and the wheels did not move. The inner vents start behind the front magnet pads, which need closed skin; the front collars are 1.1 mm thick at the back to clear them.
- Mirrors: a teardrop that grows out of the door, no stalk.
- Behind each front wheel: one tall curved slot with a slim rib (`SLOT`, `RIB`), on the owner's line.
- Rear side window: replaced by an intake of four gills in body colour. Its upper edge runs back to the owner's line (`WIN_Q`, `GILL_X`).
- Upper part of the car: closes towards the tail in a curve, seen from above, in the same shape as the rear screen (owner's line; `gs` in `skin()`).
- Rear screen: five slats with real gaps, 2.4 mm further back than before, narrower towards the tail with a round end (`lou_x`, `lou_w`, `louvres()`).
- Tail: a ducktail that grows out of the boot, instead of the separate wing (`tail()`).
- Every intake is open: grille, lower intake, bumper ducts, bonnet vents and bonnet intakes, wing slots, rear quarters, side intakes, rear screen. `shell_check.py` has a gate for it ("openings").
- Cancelled by the owner, not to come back: scoops above the front wheel, the one wide bonnet scoop, roof vent, separate wing, any raised scoop on the bonnet.

## Open
- Nothing here has been printed. Stray LED light inside the white shell towards the camera, LED brightness and the snugness of the collars need the first print.
- The slats and gill ribs are about 1.05 mm thick, close to the print minimum. Look at them first on the first shell.
- The rear lamp leads end 6 to 9 mm from the antenna tip (9.2 before); the rule for metal is 15 mm. Tune and measure the antenna on car no. 1.
- Open wings and an open rear screen let dust and rubber reach the inside. Look at the electronics after the first sessions.
