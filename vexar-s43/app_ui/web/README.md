# The app inside Lovable

The app is the league and race-management system in Lovable project "VEXAR Remote Racing". Its source lives there, not here. The simulator is one part of it, only at `/drive` and `/try`.

- `KNOWLEDGE.md`: the project rules set in Lovable. Change both together.
- `race_day_check.cjs <url> [out folder] [m]`: plays one whole race day in the sample season (penalty, finish, publish, final, car draw, next heat, final filled from the heats, planning a round, entering it). `m` = phone size. Needs a running copy of the app.
- `export_assets.py`: packs the locked track and the WR-1 car for the simulator. The WR-1 was cleared for the app by the owner's report of 2026-12-26. `neutral_car.py` and `scene_web.py` make a neutral car as a fallback.

How a change gets in: build and test a copy, zip the changed files with a `MANIFEST.sha256`, send the zip with `send_message`, and let Lovable check the sums, types, build and tests. Never publish from here, and never write to its database without the owner.

The earlier full-screen race app (2026-12-26) was removed on the owner's request: it had pushed the league and race management aside. It is in the git history.
