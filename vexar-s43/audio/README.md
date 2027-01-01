# VEXAR sound

`PLAN.md` is the plan (Hebrew, with sources). The sound is ours, synthesised in the browser. The English announcer is a computer voice: recordings made with an open model (Kokoro, Apache 2.0). They live in the app, not here.

| File | What it does |
|---|---|
| `vexar_audio.js` | Small electric motor and gears from speed and throttle (silent when the car stands), start and flag sounds, 4-layer music, ducking, three mixes (driver, viewer, room) |
| `commentator.js` | Timing data to events, events to lines: priorities, no stale lines, driver speech on straights only |
| `phrases.json` | The lines, in Hebrew and English |
| `voice_en.py` | Builds the English announcer clips and car numbers 1 to 99 for the app |
| `test_motor.cjs` | The motor: silent at rest, pitch rises with speed, no engine pulse, no clipping |
| `race_sim.py` | Demo race: 6 cars of the league's drive simulation, each alone, 3 laps |
| `demo.js`, `build_demo.py` | The demo page, one offline HTML |

```bash
python race_sim.py race.json && node test_audio.mjs race.json
NODE_DIR=<node_modules with esbuild> python build_demo.py race.json demo.html
NODE_PATH=<playwright> node test_demo.cjs demo.html outdir      # opens it, checks levels, writes a WAV of each mix
python make_plan.py hero.jpg plan.docx
```
In the app: sample announcer on the league page, live announcer in Race Control for the hangar speakers, short driver lines in the simulator. In Hebrew it uses the voice of the phone; if there is none, English speech with Hebrew captions.
Not done: a recorded Hebrew voice, the driving page (`firmware/vexar_car/web.h`), the hangar's timing system, any listening test on real phones.
