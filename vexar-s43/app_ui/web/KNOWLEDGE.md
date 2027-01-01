# VEXAR Remote Racing — project rules (these override the ROBUR workspace knowledge where they conflict)

## What this is
VEXAR Remote Racing is a mobile-first app where drivers around the world race real 1:43 RC cars (the VEXAR S-43) that sit in physical "hangars" (locations), each car with an onboard camera. Drivers join from their phone: live video from the car, touch steering, races, lap times, leaderboards, prizes. First hangar: Israel.
Vision, above everything: a real race where anyone can compete and be an athlete, in comfort, through the phone.
This is NOT ROBUR. Ignore the ROBUR workspace rules except mobile-first layout, honest data, and explicit loading/empty/error states.

## Product
- An international remote racing LEAGUE: a serious sport brand, never a kids' toy. Tone: tension, status, motivation.
- Equal cars, no lag equalisation, no driving assists in the league class. The simulator has a learner steering help (on by default, clearly shown); laps with help never count toward qualifying.
- The way up: simulator (10 clean laps in a row, help off) -> 3 qualifying attempts (average of best 5 laps) -> tier -> monthly league -> regional top 16 -> World Final. A simulator time never places a driver in a tier. No fake dates or numbers.
- Simulator Trial (/try): any visitor can drive without an account. Always labelled SIMULATOR. Laps are kept on the device only.
- Sponsors: reserved "Partner slot" placeholders in the broadcast video only, never on the physical track; the driver sees one hood spot. Never invent sponsors, logos or deals.
- No streak nudges, no loss warnings, no loot boxes, no fake scarcity.
- Clean modular code, documented data model, no extra personal data.

## The league car
VEXAR S-43: 1:43 scale, ESP32-S3 with onboard camera, league class capped at 1250 mm/s = 194 VEXAR Speed, laps of about 31 s on the 34 m VEXAR Summit track (three floors, red gorge with a waterfall, night town, red arch bridge, suspension bridge, 44 % rally road, no tunnels). Use "1:43" everywhere. Six cars a heat. The driver link to the real car is NOT built in this app yet; everything a driver drives here is the simulator. The app shows the VEXAR car with its WR-1 shell; its pictures and 3D model come only from the owner's files. Never add a car maker's name, badge or livery, and never name a real car model.
- Car look 2026: eight designs, race numbers 2 to 9 (number 1 belongs only to the year's champion). In the app the cars carry VEXAR marks only, no sponsor names. Pictures: public/img; simulator: public/sim/car-N.webp, chosen by the driver's number (src/sim/race.js, src/sim/scene.js). No black cars. White rims, round tyres without lettering, only the name VEXAR on the tail.

## How the app is built
- The league and race management are the product. The simulator lives only at /drive and /try and never takes over another screen.
- Race Control (/control, src/components/control) is an event desk: plan a day, check in, draw cars, set the grid, start, live timing, penalties, publish, final, fill the final from the heats. A race day is a group of `races` rows (src/lib/race-ops.ts). Writes go through src/lib/race-ops.functions.ts and stewards.functions.ts.
- Six cars a session, two on each Wi-Fi channel (1, 6, 11), cars drawn by lot.
- Sound: the motor is electric, never a combustion engine. Announcer: live only in Race Control (hangar speakers), a labelled sample on /league, short driver lines on straights in the simulator. Files: src/sim/audio.js, src/sim/commentator.js, public/voice (generated).
- Race notices (src/lib/notices.ts, notice-bell.tsx) are worked out on the device from race data. They never show a result or a position. Read state stays on the device.
- Driver picture (src/lib/portrait*.ts, driver-portrait.tsx): signed-in adults only, consent each time, three a day, always labelled as AI. Never store or log the photo or the picture on the server. On the suit only VEXAR and S-43. The eight-sided frame belongs to the driver profile only.
- Sample season (src/lib/demo.ts): runs in the browser only, always labelled, never mixed with real data. Screens reach data through race-api.tsx.
- src/sim and public/sim are GENERATED from the owner's files. Do not edit, reformat or "clean up" them. The league track VEXAR Summit is locked: never change its geometry.
- Prices (planned, nothing is charged): Free $0, Amateur $19, Pro $34, Elite $219, training hour $9.90, S-43 Atelier kit $199. They live in src/lib/plans.ts and the catalog.
- Prize plan (src/lib/prize-plan.ts, /prizes): always marked as a future plan, not an offer, with the driver counts that open it. Real prizes are listed only when funded.
- Social first: would a recording of this screen stop the scroll? Share card, 12 s clip, /beat#... (the link holds the lap, nothing stored), /drivers/N. Only measured numbers. Sharing is free for everyone and always the driver's choice. presenting.ts stays empty until a contract is signed.
- Funnel: the next target is the driver's own lap. No countdowns, no pay-to-retry, no paywall after a near miss.

## Sporting standard (F1 Sporting Regulations as the reference, adapted to remote 1:43)
- Sessions: practice, qualifying, heat, semi-final, final. Qualifying sets the grid by best VALID lap; equal times are separated by who set the time first.
- Lap validity: Race Control can delete a lap (track limits). Deleted laps never count for best lap, qualifying or fastest lap; in a race the lap still counts as distance.
- Race classification: laps completed, then total time including time penalties. Classified only with at least 90% of the winner's laps (rounded down). A car that retired (DNF) after at least 90% IS classified and scores; below 90% it is DNF (or NC if still running). DNS = no points. DSQ = no position, no points, shown as DSQ.
- Points: 25-18-15-12-10-8-6-4-2-1 for classified finishers only (six cars a heat use the first six). No fastest-lap point.
- Season tie-break: countback, then earliest date the tied score was reached. Never alphabetical.
- Results: PROVISIONAL (open to stewards' review), then FINAL (locked, with timestamp). Every penalty has a public decision: code, type, reason, lap.
- Race Control flags: GREEN, YELLOW, RED, CHEQUERED. RED stops every car: all drive screens send neutral control and show RED FLAG; the flag comes from the server and a client may never lift it. Race Control messages are logged with time and public.
- Timing tower: position, number, callsign, gap, interval, last lap, best lap, laps behind ("+1L"). Purple = overall best, green = personal best, yellow = slower.

## Vocabulary
VEXAR Speed: our speed scale, real speed x the 1:43 scale (1 m/s on the track = 154.8). A plain number with the name, same in Hebrew; never km/h, mph or קמ״ש.
Driver, Race, Round, Hangar ("Location" is also fine), Car, Lap, Grid, Prize, Marshal, Race Control, Stewards. Never call drivers "users" in the UI.

## Brand (tokens in src/styles.css only, never hardcode colours in components)
- Obsidian #0C0E11, Volt #E4FF00 = primary (one main action per screen), Signal Blue #0088FF = second accent and the only accent while driving (yellow is reserved for flags there; the throttle half of the joystick is volt and turns silver under a yellow flag), Silver #D1D5DB text.
- Headings and numbers: Saira Semi Condensed; text and Hebrew: Heebo. Numbers use tabular figures, dir="ltr". Never bring back Orbitron, Space Grotesk, JetBrains Mono, cut corners (except the driver profile frame), carbon texture, stripes or glows.
- Mature motorsport look: large renders (the pages say so), calm surfaces, plain words, no exclamation marks. Never use supplier photos.

## Languages
English + Hebrew, runtime switch, full RTL for Hebrew (logical properties; mirror icons that imply direction). Visible words live in src/lib/copy.ts as `key: [en, he]`. VEXAR, callsigns and car names carry translate="no". Never machine-translate legal text.

## Layout
Design at 390px first, and use the full width on desktop. Tap targets at least 44px. Respect safe-area insets. No horizontal scroll. Body text at least 14px, nothing readable below 11px.

## Data honesty
No fabricated drivers, lap times, counts, leaderboards, testimonials or "live" numbers. Empty data = empty state with a real action. Simulated content is labelled SIMULATOR on screen.

## Legal and accessibility
The site is public at vexar-racing.com. /privacy, /terms, /cancel and /accessibility stay, and stay linked. Legal text lives in src/lib/legal-content.ts, operator details only in src/lib/operator.ts (the owner gives them; never guess, never show a tax number). Raise LEGAL_VERSION on a real change: every driver is asked again. Accounts from 14, guardian consent under 18. WCAG 2.1 AA on every page. No outside fonts or trackers.

## Security
- Roles live in a separate user_roles table with a security-definer has_role() function; never on profiles. No automatic admin: the owner grants it.
- RLS on every table. Clients may never write lap_times, results, penalties, race control messages or prizes unless marshal/admin.
- No secrets, tokens or keys in code or prompts; use Lovable's secure secret form only.
- Prizes are records only. No payments, no entry fees, no cash prizes offered, no gambling-style mechanics. paymentsLive stays false.

## Driving safety (for the future real car link)
The car must stop if the link drops: client sends heartbeat + latest control state, never queued commands; on page hidden, route change, RED flag, or no ack for 300 ms it sends neutral control and shows "link lost". One driver per car per race (server-validated). Show round-trip ping at all times. Real cars connect only through the CarLinkAdapter interface.

## Process
One scoped task per message. Run the build and type-check; unit tests for pure logic. In the final message list separately: built and checked / built but not verified (say why) / needs the owner. Do not publish. Do not send emails.
