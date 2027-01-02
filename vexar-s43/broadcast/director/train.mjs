// Learns the pass model from recorded heats. node train.mjs model.json heats1.json [heats2.json ...]
// The same file format comes out of the hangar (gateway log), so it can be trained again on real races.
import fs from 'fs'; import { Rec, load, HZ, profile } from './core.mjs'; import { features, pPass } from './director.js'
const [, , out, ...files] = process.argv
export function samples(heats) { const X = [], Y = []; for (const r of heats) { const R = new Rec(r), P = new Set(R.passes.flatMap(p => Array.from({ length: 5 * 2 }, (_, j) => `${p.a}>${p.b}@${Math.floor(p.t * 2) - j}`)))
  for (let q = 14; q < R.T / HZ * 2; q++) { const W = R.world(q * HZ / 2), C = W.cars.filter(c => c.fin == null); for (let j = 1; j < C.length; j++) { const a = C[j - 1], b = C[j], g = (a.d - b.d) / Math.max(b.v, 400); if (g > 2.2) continue; const k0 = q * HZ / 2 - 40, g0 = (R.d(a.i, k0) - R.d(b.i, k0)) / Math.max(b.v, 400); X.push(features(g, clamp2((g0 - g) / 2), j - 1, C[j + 1] && (b.d - C[j + 1].d) / Math.max(b.v, 400) < .5, W.last || W.left < 30)); Y.push(P.has(`${b.i}>${a.i}@${q}`) ? 1 : 0) } } } return { X, Y } }
const clamp2 = x => Math.max(-.3, Math.min(.3, x))
export function auc(p, y) { const o = p.map((v, i) => [v, y[i]]).sort((a, b) => a[0] - b[0]); let r = 0, n1 = 0; o.forEach((q, i) => { if (q[1]) { r += i + 1; n1++ } }); return (r - n1 * (n1 + 1) / 2) / (n1 * (y.length - n1)) }
if (process.argv[1]?.endsWith('train.mjs')) {
  const { X, Y } = samples(files.flatMap(load)), n = X[0].length, w = new Array(n).fill(0)
  for (let it = 0; it < 25; it++) { const g = new Array(n).fill(0), H = Array.from({ length: n }, (_, i) => new Array(n).fill(0).map((_, j) => i === j ? 1 : 0)); X.forEach((x, k) => { const p = pPass(w, x), e = Y[k] - p, v = p * (1 - p); for (let i = 0; i < n; i++) { g[i] += e * x[i]; for (let j = 0; j < n; j++) H[i][j] += v * x[i] * x[j] } }); w.forEach((q, i) => { g[i] -= q })
    for (let i = 0; i < n; i++) { const d = H[i][i]; for (let j = i; j < n; j++) H[i][j] /= d; g[i] /= d; for (let r = 0; r < n; r++) if (r !== i) { const f = H[r][i]; for (let j = i; j < n; j++) H[r][j] -= f * H[i][j]; g[r] -= f * g[i] } } g.forEach((q, i) => { w[i] += q }); if (Math.max(...g.map(Math.abs)) < 1e-6) break }
  const p = X.map(x => pPass(w, x)); fs.writeFileSync(out, JSON.stringify({ made: 'train.mjs', from: 'simulated heats', samples: X.length, passShare: +(Y.reduce((a, b) => a + b) / Y.length).toFixed(3), w: w.map(q => +q.toFixed(4)) }) + '\n'); console.log('samples', X.length, 'pass within 5 s', (Y.reduce((a, b) => a + b) / Y.length).toFixed(3), 'AUC on its own data', auc(p, Y).toFixed(3), 'w', w.map(q => q.toFixed(2)).join(' '))
  fs.writeFileSync(out.replace(/[^/]*$/, 'lap_profile.json'), JSON.stringify(profile(files.flatMap(load).map(r => new Rec(r)))) + '\n')
}
