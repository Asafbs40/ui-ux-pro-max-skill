# VEXAR Remote Racing — project rules (these override the ROBUR workspace knowledge where they conflict)

## What this is
VEXAR Remote Racing is a mobile-first app where drivers around the world race real 1:43 RC cars (the VEXAR S-43) that sit in physical "hangars" (locations), each car with an onboard camera. Drivers join from their phone: live video from the car, touch steering, races, lap times, leaderboards, prizes. First hangar: Israel.
Vision, above everything: a real race where anyone can compete and be an athlete, in comfort, through the phone.
This is NOT ROBUR. Ignore the ROBUR workspace sections on vocabulary (Earner/Mission), legal/custody wording and "never volunteer" metrics. Still follow ROBUR's rules on mobile-first layout, honest data, and explicit loading/empty/error states.

## Product
- An international remote racing LEAGUE: a serious sport brand, never a kids' toy. Tone: tension, status, motivation.
- Equal cars, no lag equalisation, no driving assists in the league class. The simulator has a learner steering help (on by default, clearly shown); laps with help never count toward qualifying.
- The way up: simulator (10 clean laps in a row, help off) -> 3 qualifying attempts (average of best 5 laps) -> tier -> monthly league -> regional top 16 -> World Final. A simulator time never places a driver in a tier. No fake dates or numbers.
- Simulator Trial (/try): any visitor can drive without an account. Always labelled SIMULATOR. Laps are kept on the device only.
- Sponsors: reserved "Partner slot" placeholders in the broadcast video only, never on the physical track; the driver sees one hood spot. Never invent sponsors, logos or deals.
- No streak nudges, no loss warnings, no loot boxes, no fake scarcity.
- Clean modular code, documented data model, no extra personal data.

## The league car
VEXAR S-43: 1:43 scale, ESP32-S3 with onboard camera, league class capped at 1250 mm/s, laps of about 34 s on the 38 m VEXAR Summit track. Use "1:43" everywhere. Six cars a heat. The driver link to the real car is NOT built in this app yet; everything a driver drives here is the simulator. The race app shows the VEXAR car with its WR-1 shell; its pictures and 3D model come only from the owner's files. Never add a car maker's name, badge or livery, and never name a real car model.

## The race app (src/race-app, src/components/race-app.tsx)
- Home, Race, Progress, Profile, Drive and Try are drawn by one plain JavaScript app with a three.js track. RaceApp in __root.tsx mounts it for the routes in RACE_APP_ROUTES, outside RacingProvider. Those route files only hold metadata.
- src/race-app/*.js, *.css, *.json and everything in public/race-app are GENERATED from the owner's prototype. Do not edit, reformat, split or "clean up" them. Changes arrive as new files. When a file in public/race-app changes, bump ASSETS_VERSION in race-app.tsx.
- Real data reaches it only through src/lib/race-app-data.ts. No race = no countdown; no published results = no league table; simulated heats carry the SIMULATOR tag.
- The league track VEXAR Summit is locked: never change its geometry.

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
Driver, Race, Round, Hangar ("Location" is also fine), Car, Lap, Grid, Prize, Marshal, Race Control, Stewards. Never call drivers "users" in the UI.

## Brand: DESIGN V3 (tokens in src/styles.css only, never hardcode colours in components)
- Obsidian background, Volt = primary (one main action per screen, active tab, own row), Signal Blue = second accent and the only accent while driving (yellow is reserved for flags there), Silver text.
- One font: Rubik Variable (self-hosted @fontsource-variable/rubik). Headings are bold italic. Numbers use tabular figures, dir="ltr". Never bring back Orbitron, Space Grotesk, JetBrains Mono, cut corners, carbon texture, stripes or glows.
- Rounded cards (22 px), buttons (15-18 px), inputs (13 px). Premium motorsport, confident, no exclamation marks.
- Tab bar everywhere: Home /, Race /live, Progress /progress, Profile /me; icons only, with aria-labels.

## Languages
English + Hebrew, runtime switch, full RTL for Hebrew (logical properties; mirror icons that imply direction). Page strings come from the single dictionary file. VEXAR, callsigns and car names carry translate="no". Never machine-translate legal text.

## Layout
Design at 390px first. Tap targets at least 44px. Respect safe-area insets. No horizontal scroll. Body text at least 14px, nothing readable below 11px.

## Data honesty
No fabricated drivers, lap times, counts, leaderboards, testimonials or "live" numbers. Empty data = empty state with a real action. Simulated content is labelled SIMULATOR on screen.

## Security
- Roles live in a separate user_roles table with a security-definer has_role() function; never on profiles. No automatic admin: the owner grants it.
- RLS on every table. Clients may never write lap_times, results, penalties, race control messages or prizes unless marshal/admin.
- No secrets, tokens or keys in code or prompts; use Lovable's secure secret form only.
- Prizes are records only. No payments, no entry fees, no cash-prize wording, no gambling-style mechanics. paymentsLive stays false. Prize structure needs legal review per market.

## Driving safety (for the future real car link)
The car must stop if the link drops: client sends heartbeat + latest control state, never queued commands; on page hidden, route change, RED flag, or no ack for 300 ms it sends neutral control and shows "link lost". One driver per car per race (server-validated). Show round-trip ping at all times. Real cars connect only through the CarLinkAdapter interface.

## Process
One scoped task per message. Run the build and type-check; unit tests for pure logic. In the final message list separately: built and checked / built but not verified (say why) / needs the owner. Do not publish. Do not send emails.
