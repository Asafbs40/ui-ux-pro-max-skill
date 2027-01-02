// The phone page of the car and the app's simulator must answer the thumb alike, to the last digit.   node test_feel.mjs
import fs from 'node:fs'; import assert from 'node:assert/strict'; import { FEEL, Stick } from '../../app_ui/app/feel.js'
const w = fs.readFileSync(new URL('../vexar_car/web.h', import.meta.url), 'utf8'), a = w.indexOf('const FEEL='), b = w.indexOf('const buzz='); const car = new Function(w.slice(a, b) + 'return{FEEL,feel}')()
assert.deepEqual(car.FEEL, FEEL); let n = 0
for (const k of ['steer', 'thr']) { const s = new Stick(FEEL[k]), c = car.feel(car.FEEL[k]); let p = 300; s.down(p); c.down(p); for (let i = 0; i < 4000; i++) { p += Math.round((Math.sin(i * 1.7) + Math.sin(i * .013)) * 9); const [v, r] = c.move(p); assert.equal(s.move(p), v); assert.ok(Math.abs(s.raw - r) < 1e-12); n++ } }
for (const k of ['steer', 'thr']) { const s = new Stick(FEEL[k]); s.down(0); let last = 0; for (let p = 0; p <= 90; p += .5) { const v = s.move(p); assert.ok(v >= last && v - last < .03, `${k} jumps at ${p}`); last = v } assert.equal(last, 1); s.down(0); let m = 0; for (let p = 0; p >= -90; p -= .5) { const v = s.move(p); assert.ok(v <= m); m = v } assert.equal(m, -1); assert.equal(s.up(), 0) }
console.log('ok', n, 'touches, car page = simulator; no jump, full is reached both ways')
