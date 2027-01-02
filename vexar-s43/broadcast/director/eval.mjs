// Judges a cut against the truth of the heat, for the director and for two simpler ways. node eval.mjs heats.json [n] [--lines 1|3|6] [--json out]
import fs from 'fs'; import { Rec, load, VIS, L, HZ } from './core.mjs'; import { Director, PAN } from './director.js'; import { Locator } from './locate.js'
const M = JSON.parse(fs.readFileSync(new URL('pass_model.json', import.meta.url))), see = d => VIS[Math.floor(((d / L) % 1 + 1) % 1 * VIS.length)]
// ---- three ways to cut. Each returns shots [{ t0, cam, car, cars, replay }]
export function runDirector(r, { lines = null, prof = null, delay = 0, down = null, trace = null } = {}) {
  const D = new Director({ L, vis: VIS, weights: M.w }); let loc = null, err = []; const offs = [...r.offs], clr = [...r.clr]; let ps = [...r.passes], prev = null, fin = new Set()
  if (lines) { const P = Array.from({ length: lines }, (_, i) => i / lines); loc = new Locator({ L, ...prof, lines: P }); for (let i = 0; i < r.n; i++) loc.start(i, 0) }
  const nx = loc && r.num.map(() => 1); let stopCar = null
  for (let k = 0; k < r.T; k += 2) { const t = k / HZ
    if (loc) { for (let i = 0; i < r.n; i++) while (r.d(i, k) >= nx[i] * L / lines) { let q = k; while (q > 0 && r.d(i, q - 1) >= nx[i] * L / lines) q--; const a = r.d(i, q - 1), b = r.d(i, q); loc.cross(i, (q - 1 + (nx[i] * L / lines - a) / Math.max(1, b - a)) / HZ); nx[i]++ } }
    const W = r.world(k, loc); if (down) W.down = down(t, W)
    while (offs[0]?.t + (loc ? 1.5 : 0) <= t) { const o = offs.shift(); loc?.halt(o.a, t, true); stopCar = o.a; D.event({ k: 'off', car: o.a, t }, W) } while (clr[0] <= t) { clr.shift(); loc && stopCar != null && loc.halt(stopCar, t, false); D.event({ k: 'clear', t }, W) }
    if (!loc) while (ps[0]?.t + .3 <= t) { const p = ps.shift(); D.event({ k: 'pass', car: p.a, other: p.b, t: p.t }, W) }
    else { const o = W.cars.map(c => c.i); if (prev && t > 6) for (let a = 0; a < o.length - 1; a++) { const w = prev.indexOf(o[a]); if (w > a && prev.indexOf(o[a + 1]) < w && r.fin[o[a]] == null) D.event({ k: 'pass', car: o[a], other: o[a + 1], t, approx: true }, W) } prev = o; if (k % 20 === 0 && t > 32 && t < r.end) for (let i = 0; i < r.n; i++) err.push(Math.abs(loc.d(i, t) - r.d(i, k))) }
    for (const c of W.cars) if (c.fin != null && !fin.has(c.i)) { fin.add(c.i); D.event({ k: 'fin', car: c.i, t }, W) }
    const s = D.tick(W); trace?.(t, W, D, s); if (fin.size === r.n && t > Math.max(...r.fin) + 2) break }
  return { shots: D.log, err }
}
export function runRotation(r, every = 5) { const ring = ['C3', 'on', 'C5', 'C6', 'on', 'C10', 'C9', 'on', 'C2', 'C4', 'on', 'C7', 'C8', 'C1'], S = []; let n = 0, o = 0; for (let t = 0; t < r.T / HZ; t += every, n++) { const cam = ring[n % ring.length], k = Math.round(t * HZ), vis = r.num.map((_, i) => i).filter(i => see(r.d(i, k)).includes(cam)), car = cam === 'on' ? o++ % r.n : vis[0] ?? 0; S.push({ t0: t, cam, car, cars: [car] }) } return { shots: S } }
export function runLeader(r) { const S = []; let cur = null; for (let k = 0; k < r.T; k += 2) { const W = r.world(k), a = W.cars.find(c => c.fin == null) || W.cars[0], ok = cur && (cur.cam === 'on' ? k / HZ - cur.t0 < 5 : see(a.d).includes(cur.cam) && k / HZ - cur.t0 < 8); if (!ok || cur.car !== a.i) { const o = see(a.d); cur = { t0: k / HZ, cam: o.find(c => c !== cur?.cam) || o[0] || 'on', car: a.i, cars: [a.i] }; S.push(cur) } } return { shots: S } }      // always the leader, nearest camera
// ---- the judge: what a viewer really saw
export function judge(r, shots) {
  const at = t => { let s = shots[0]; for (const q of shots) { if (q.t0 <= t) s = q; else break } return s }
  const sees = (s, i, k) => { if (!s || s.replay) return false; if (s.cam === 'on') { if (i === s.car) return true; const g = r.d(i, k) - r.d(s.car, k); return g > 60 && g < 1800 } if (s.cam === 'C1') return false; if (!see(r.d(i, k)).includes(s.cam)) return false; return s.cars.some(c => Math.abs(r.d(c, k) - r.d(i, k)) < PAN) && (s.cars.some(c => see(r.d(c, k)).includes(s.cam))) }
  let ps = 0, pr = 0, off = 0, road = 0, n = 0; const end = Math.max(...r.fin.filter(x => x != null), r.end), air = r.num.map(() => 0), gone = r.num.map(() => 0), worst = r.num.map(() => 0)
  // a pass is told when ONE picture holds from half a second before to half a second after it, with both cars in it. From a car: its own pass, with the other one seen ahead of it in the same shot
  const told = (p, s = at(p.t - .5)) => { if (!s || s.replay || at(p.t + .5) !== s) return false; const k = Math.round(p.t * HZ); if (s.cam !== 'on') return [-10, 0, 10].every(q => sees(s, p.a, k + q) && sees(s, p.b, k + q)); if (s.car !== p.a && s.car !== p.b) return false; const o = s.car === p.a ? p.b : p.a, e = Math.min(k + 60, (shots[shots.indexOf(s) + 1]?.t0 ?? 1e9) * HZ); for (let q = Math.max(k - 60, Math.ceil(s.t0 * HZ)); q < e; q += 2) if (sees(s, o, q)) return true; return false }
  for (const p of r.passes) { const ok = told(p); if (ok) ps++; if (ok || shots.some(s => s.replay && s.replay.from <= p.t && s.replay.to >= p.t && s.cars.includes(p.a))) pr++ }
  for (const o of r.offs) if ([0, .5, 1, 1.5, 2].some(q => sees(at(o.t + q), o.a, Math.round((o.t + q) * HZ)))) off++
  for (let k = 0; k < end * HZ; k += 2) { const s = at(k / HZ); n++; if (s.replay || s.cam === 'C1' || r.num.some((_, i) => sees(s, i, k))) road++; for (let i = 0; i < r.n; i++) if (sees(s, i, k)) { air[i]++; worst[i] = Math.max(worst[i], k - gone[i]); gone[i] = k } } for (let i = 0; i < r.n; i++) worst[i] = Math.max(worst[i], end * HZ - gone[i])
  const fk = Math.round(r.end * HZ), fs = at(r.end - .1), lead = r.fin.indexOf(Math.min(...r.fin.filter(x => x != null))), len = shots.filter(s => s.t0 < end).map((s, i, a) => (a[i + 1]?.t0 ?? end) - s.t0)
  return { passes: r.passes.length, seen: ps, seenR: pr, offs: r.offs.length, offSeen: off, finish: ['C4', 'C3'].includes(fs.cam) && !fs.replay ? 1 : 0, road: road / n, minAir: Math.min(...air) / n, gap: Math.max(...worst) / HZ, len, replays: shots.filter(s => s.replay).length, cams: new Set(shots.map(s => s.cam)).size }
}
export function table(name, J, err) { const S = f => J.reduce((a, j) => a + f(j), 0), len = J.flatMap(j => j.len).sort((a, b) => a - b), q = x => len[Math.floor(len.length * x)]; return { name, heats: J.length, passes: S(j => j.passes), passLive: +(100 * S(j => j.seen) / S(j => j.passes)).toFixed(1), passWithReplay: +(100 * S(j => j.seenR) / S(j => j.passes)).toFixed(1), offLive: +(100 * S(j => j.offSeen) / S(j => j.offs)).toFixed(1), finish: +(100 * S(j => j.finish) / J.length).toFixed(1), carInPicture: +(100 * S(j => j.road) / J.length).toFixed(1), leastSeenCar: +(100 * S(j => j.minAir) / J.length).toFixed(1), longestGone: +(S(j => j.gap) / J.length).toFixed(1), shotMedian: +q(.5).toFixed(1), shotMin: +len[0].toFixed(1), shot95: +q(.95).toFixed(1), replays: +(S(j => j.replays) / J.length).toFixed(1), ...(err ? { errMedian: Math.round(err[err.length >> 1]), err90: Math.round(err[Math.floor(err.length * .9)]) } : {}) } }
if (process.argv[1]?.endsWith('eval.mjs')) {
  const A = process.argv.slice(2), n = +(A[1] ?? 30), R = load(A[0]).slice(0, n).map(r => new Rec(r)), P = JSON.parse(fs.readFileSync(new URL('lap_profile.json', import.meta.url))), out = []
  out.push(table('rotation, 5 s each', R.map(r => judge(r, runRotation(r).shots)))); out.push(table('follow the leader', R.map(r => judge(r, runLeader(r).shots)))); out.push(table('director, exact places', R.map(r => judge(r, runDirector(r).shots))))
  for (const lines of [1, 3, 6]) { const E = [], J = R.map(r => { const x = runDirector(r, { lines, prof: P }); E.push(...x.err); return judge(r, x.shots) }); out.push(table(`director, ${lines} light line${lines > 1 ? 's' : ''}`, J, E.sort((a, b) => a - b))) }
  console.table(out.map(({ name, ...x }) => ({ name: name.slice(0, 24), ...x }))); const j = A.indexOf('--json'); if (j > 0) fs.writeFileSync(A[j + 1], JSON.stringify(out, null, 1) + '\n')
}
