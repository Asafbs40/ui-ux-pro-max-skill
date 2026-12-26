// Driver record, kept on the phone only. No screen in here.
export const REF = 30.91      // reference lap R of the demo tables: Pro line 110 % = 34.00 s, Elite line 103 % = 31.84 s
const KEY = 'vexar.app.1', blank = () => ({ lang: 'he', name: '', num: '07', laps: [], row: 0, bestRow: 0, best: null, trace: null, heats: 0, wins: 0, pts: 0, secs: 120, level: 'am', vol: { engine: .62, voice: .9, music: 0 }, flip: false, delay: false, help: true, seen: 0 })
export const load = (st) => { try { st ??= globalThis.localStorage; return { ...blank(), ...JSON.parse(st.getItem(KEY) || '{}') } } catch { return blank() } }
export const save = (d, st) => { try { st ??= globalThis.localStorage; st.setItem(KEY, JSON.stringify(d)) } catch { } }
export const wipe = (st) => { try { st ??= globalThis.localStorage; st.removeItem(KEY) } catch { } return blank() }
export function addLap(d, lap, clean, trace, help) { d.laps.push({ t: +lap.toFixed(2), c: clean ? 1 : 0, ...(help ? { h: 1 } : {}) }); d.laps = d.laps.slice(-200); d.total = (d.total || 0) + 1; if (clean) { if (help) d.row = 0; else d.row++; d.bestRow = Math.max(d.bestRow, d.row); if (d.best == null || lap < d.best) { d.best = +lap.toFixed(2); d.trace = trace.map(x => +x.toFixed(2)) } } else d.row = 0; return d }
export const avg5 = laps => { const c = laps.filter(l => l.c).map(l => l.t).sort((a, b) => a - b).slice(0, 5); return c.length === 5 ? c.reduce((a, b) => a + b) / 5 : null }
export const trend = laps => { const a = laps.slice(-8).map(l => l.t); if (a.length < 4) return 0; const h = a.length >> 1, m = x => x.reduce((p, q) => p + q) / x.length; const d = m(a.slice(0, h)) - m(a.slice(h)); return d > .15 ? 1 : d < -.15 ? -1 : 0 }
// licence ladder of the league (incentives.md): pace of the best 3 clean laps against R, clean laps, clean rate. The simulator shows it, only the real track grants it.
export const LIC = [['rookie', 9, 0, 0], ['bronze', 1.2, 10, 0], ['silver', 1.1, 30, .7], ['gold', 1.05, 60, .8], ['pro', 1.02, 100, .85]]
export const licence = all => { const laps = all.filter(l => !l.h), c = laps.filter(l => l.c), b = c.map(l => l.t).sort((a, b) => a - b).slice(0, 3), p = b.length === 3 ? (b[0] + b[1] + b[2]) / 3 / REF : 9, r = c.length / Math.max(1, Math.min(laps.length, 50)); let k = 0; LIC.forEach((l, i) => { if (p <= l[1] && c.length >= l[2] && r >= l[3]) k = i }); return k }
export const mmss = s => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, '0')}`
export const clock = s => { const c = Math.round(s * 100); return `${c / 6000 | 0}:${(c % 6000 / 100).toFixed(2).padStart(5, '0')}` }
