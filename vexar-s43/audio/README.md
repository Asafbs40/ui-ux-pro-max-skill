# VEXAR sound

`PLAN.md` is the plan (Hebrew, with sources). Everything here is ours: synthesised in the browser, no sound files.

| File | What it does |
|---|---|
| `vexar_audio.js` | Engine from speed and throttle, start and flag sounds, 4-layer music, ducking, three mixes (driver, viewer, room) |
| `commentator.js` | Timing data to events, events to lines: priorities, no stale lines, driver speech on straights only |
| `phrases.json` | 29 lines in Hebrew and 29 in English |
| `race_sim.py` | Demo race: 8 cars of the league's drive simulation, each alone, 3 laps |
| `demo.js`, `build_demo.py` | The demo page, one offline HTML |

```bash
python race_sim.py race.json && node test_audio.mjs race.json
NODE_DIR=<node_modules with esbuild> python build_demo.py race.json demo.html
NODE_PATH=<playwright> node test_demo.cjs demo.html outdir      # opens it, checks levels, writes a WAV of each mix
python make_plan.py hero.jpg plan.docx
```
Not done: recorded voices, the driving page (`firmware/vexar_car/web.h`), the hangar's timing system, any listening test on real phones.
