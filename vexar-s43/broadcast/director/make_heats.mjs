// Simulated heats for training and testing the director: the app's own heat model with nobody at the wheel.
// node make_heats.mjs out.json <first seed> <how many> [cars 4|6] [seconds]
import fs from 'fs'; import { Track, Heat } from '../../app_ui/app/race.js'
const [, , out, s0 = 1, n = 10, cars = 4, secs = 240] = process.argv, M = JSON.parse(fs.readFileSync(new URL('../../firmware/tools/summit_lap.json', import.meta.url)))
const T = new Track(M.lap, M.L ?? M.lapm, M.row, M.lineX), R = []
for (let k = 0; k < n; k++) {
  const seed = +s0 + k, h = new Heat(T, { secs: +secs, level: 'pro', auto: true, grid: 1 + seed % 6, seed }), ev = []
  h.cars = [...h.cars].sort((a, b) => a.gp - b.gp).slice(0, +cars); if (h.trouble) h.trouble.i = h.trouble.i % h.cars.length; h.go = true
  for (let i = 0; i < (+secs + 75) * 20 && !h.cars.every(c => c.fin != null); i++) { h.update(.05); for (const e of h.ev) ev.push({ k: e.k, t: +e.t.toFixed(2), n: e.n, m: e.m, sec: e.sec }) }
  R.push({ seed, hz: 20, secs: +secs, num: h.cars.map(c => +c.num), rec: h.rec.map(r => r.map((x, i) => i % 3 ? x : Math.round(x))), ev, laps: h.cars.map(c => c.times) })
}
fs.writeFileSync(out, JSON.stringify(R)); const c = {}; R.forEach(r => r.ev.forEach(e => c[e.k] = (c[e.k] || 0) + 1)); console.log(R.length, 'heats', R[0].rec.length / 20, 's', c)
