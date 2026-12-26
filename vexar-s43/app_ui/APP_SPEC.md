# The VEXAR app: what it is, screen by screen

Version 1, 2026-12-26. The working prototype is in `app/`. It is the reference for the Lovable build: same screens, same words, same numbers.

## The idea
A real race where anyone can compete and be an athlete, in comfort, through the phone. So the app does one thing at a time, and the next step is always one large button.

From opening the app to the start line: two taps ("Take the wheel", "Ready to race").

## Screens
| Screen | The one question it answers | Main button |
|---|---|---|
| Home | When do I race? | Take the wheel |
| Live | What is happening now? Tap the picture for the full broadcast | (watch) |
| Grid | How long, against whom? | Ready to race |
| Drive | Where am I, how fast am I? | Two thumbs, and stop |
| Result | How did I do? | Share your race |
| Progress | Am I getting faster, what is next? | One more run |
| Me | My number, licence, hands, sound, data | (settings) |

## Driving screen
- Phone on its side. If the phone is upright, the whole screen turns by itself.
- Left thumb steers, right thumb is throttle (up) and brake (down). The hands can be swapped. Lifting a thumb puts that control back to zero.
- Four things only: positions, lap time with the difference to your best, your place, the map.
- Yellow means a flag and nothing else. The accent here is blue.
- Stop is always on screen. The page going to the background also stops the car (tested); an incoming call was not tested on a real phone.
- The only advertising is on the bonnet strip.
- Sound: safety cues first, then the engine, short lines on straights, music off.

## Steering help
- Mild (0.2 of the road's curve, plus a light pull to the middle). On for a new driver, always written on the driving screen.
- Laps with help do not count for the "10 clean laps" and do not build the licence.
- Simulator only. The real car has no such help, and adding it there would be a rules decision (equal for everyone or for nobody).
- Chosen with `app/human.mjs`, a model of reaction time and unsteady hands, not a test with people. Beginner model, median lap and wall touches a lap: no help 37.5 s and 21; help 0.2: 33.6 s and 5.

## Way of a driver
1. Simulator, free: 10 clean laps in a row, help off, open qualifying.
2. Qualifying on the real track: 3 attempts, the average of the best 5 laps sets the tier.
3. Monthly league: 6 cars, 5 minutes, points 25-18-15-12-10-8.
4. Regional championship, then the World Final.

A simulator time never places a driver in a tier.

## Real today, and not yet
| Part | Prototype | Needed for the real one |
|---|---|---|
| Track, line, 6 cars, start places, points | Same data and rules as the project | - |
| Driving | Simulator in the phone; optional 111 ms delay as measured on the car's electronics | Gateway link (WebRTC) and the car |
| Rivals, live heat, league table | Simulated, marked as a demo | Accounts, timing gates, hangar cameras |
| Record of laps | On this phone only, can be deleted in Me | Account, guardian consent for minors |
| Plans ($19, $34, $219, hour $9.90) | Text, "planned, not on sale" | Attorney and accountant. `paymentsLive=false` |
| Replay, share card | Work, made on the phone | - |

## Rules that never bend
- Minors: guardian consent, first name and car number only.
- No cash prizes without written legal advice. No loot boxes, no guilt messages, no sold advantages.
- Every number is measured or marked as an example.
- The Lovable build shows the WR-1 (owner, 2026-12-26: "יש אישור מעורך דין"). Never a car maker's name, badge or livery. A neutral car is kept in `web/` as a fallback.

## For the Lovable build
Order: (1) type, colours, tab bar and the four portrait screens; (2) result and progress with real lap data; (3) driving screen on the existing WebRTC link; (4) live broadcast. After each step compare with the prototype at 390 x 844 and 844 x 390, Hebrew and English.
