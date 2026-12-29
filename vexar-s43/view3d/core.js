// Shared by car.js and track.js: data loader, renderer, orbit camera, flights, labels, panel helpers. World units: mm, z up.
import * as T from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
export { T }
export const META = JSON.parse(document.getElementById('meta').textContent)
export const calm = matchMedia('(prefers-reduced-motion:reduce)').matches
let he = true; const subs = []
export const t = (h, e) => he ? h : e
export const el = (tag, at = {}, ...ch) => { const n = document.createElement(tag); for (const k in at) k.startsWith('on') ? n.addEventListener(k.slice(2), at[k]) : at[k] != null && at[k] !== false && n.setAttribute(k, at[k] === true ? '' : at[k]); for (const c of ch.flat()) c != null && n.append(c); return n }
const app = document.getElementById('app')

export async function geo() {
  const b = Uint8Array.from(atob(document.getElementById('geo').textContent), c => c.charCodeAt(0))
  const buf = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  return META.meshes.map(m => {
    const g = new T.BufferGeometry(), P = new Uint16Array(buf, m.p, m.n * 3), N = new Int16Array(buf, m.nn, m.n * 3), I = new Int32Array(buf, m.i, m.t * 3)
    if (m.uv != null) { const Q = new Uint16Array(buf, m.uv, m.n * 2), w = new Float32Array(m.n * 2); for (let a = 0; a < 2; a++) for (let q = 0, acc = 0; q < m.n; q++) { acc = acc + Q[a * m.n + q] & 65535; w[q * 2 + a] = acc / 65535 } g.setAttribute('uv', new T.BufferAttribute(w, 2)) }
    const p = new Float32Array(m.n * 3), n = new Float32Array(m.n * 3), i = new Uint32Array(m.t * 3)
    for (let a = 0; a < 3; a++) for (let q = 0, acc = 0; q < m.n; q++) { acc = acc + P[a * m.n + q] & 65535; p[q * 3 + a] = m.lo[a] + acc / 65535 * m.sp[a]; n[q * 3 + a] = N[a * m.n + q] / 32767 }
    for (let q = 0, acc = 0; q < i.length; q++) i[q] = acc += I[q]
    g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(n, 3)); g.setIndex(new T.BufferAttribute(i, 1)); return [m, g]
  })
}

// the eight cars of the livery set: one picture each
export const skins = () => META.liv.map(l => { const i = new Image(), x = new T.Texture(i); x.colorSpace = T.SRGBColorSpace; x.anisotropy = 8; x.ready = new Promise(ok => { i.onload = () => { x.needsUpdate = true; ok() } }); i.src = l.img; return x })

export function stage({ near, far, exposure = 1, env = .6 }) {
  const r = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); r.domElement.className = 'gl'; r.domElement.tabIndex = 0; r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = exposure; app.append(r.domElement)
  const scene = new T.Scene(); scene.background = new T.Color('#0C0E11'); const pm = new T.PMREMGenerator(r); const e = pm.fromScene(new RoomEnvironment(), .04).texture; scene.environment = e; scene.environmentIntensity = env; scene.environmentRotation.set(Math.PI / 2, 0, 0)
  const cam = new T.PerspectiveCamera(38, 1, near, far); cam.up.set(0, 0, 1); const ctl = new OrbitControls(cam, r.domElement); ctl.enableDamping = !calm; ctl.dampingFactor = .08
  const S = { r, scene, cam, ctl, labels: [], tick: [], fly: null, busy: 2, hold: false }
  S.wake = () => { S.busy = 40 }; ctl.addEventListener('change', S.wake); ctl.addEventListener('start', () => { ctl.autoRotate = false; S.fly = null; S.onuser && S.onuser() })
  S.size = () => {      // keep the subject clear of the panel
    const w = innerWidth, h = innerHeight; r.setSize(w, h, false); cam.aspect = w / h; const P = document.querySelector('.panel'), m = w <= 760
    if (P && !S.full) { const q = P.getBoundingClientRect(); m ? cam.setViewOffset(w, h, 0, Math.round((h - q.top) / 2), w, h) : cam.setViewOffset(w, h, Math.round((q.left < w / 2 ? -1 : 1) * q.width / 2), 0, w, h) } else cam.clearViewOffset()
    cam.updateProjectionMatrix(); S.wake()
  }; addEventListener('resize', S.size)
  // distance that fits a sphere of radius R in the free part of the screen
  S.fit = R => { const w = innerWidth, h = innerHeight, m = w <= 760, fw = m ? w : w - 350, fh = m ? h * .5 : h; const v = Math.tan(cam.fov * Math.PI / 360); return R / Math.min(v * fh / h, v * w / h * fw / w) }
  S.go = (pos, tgt, ms = 900, fov = 38, done) => { S.full = false; S.fly = { a: cam.position.clone(), b: ctl.target.clone(), p: new T.Vector3(...pos), q: new T.Vector3(...tgt), f0: cam.fov, f1: fov, t0: performance.now(), ms: calm ? 1 : ms, done }; S.size() }
  const v3 = new T.Vector3()
  const loop = now => {
    requestAnimationFrame(loop); let live = S.busy > 0 || ctl.autoRotate
    if (S.fly) { const f = S.fly, k = Math.min(1, (now - f.t0) / f.ms), e = k < .5 ? 4 * k ** 3 : 1 - (2 - 2 * k) ** 3 / 2; cam.position.lerpVectors(f.a, f.p, e); ctl.target.lerpVectors(f.b, f.q, e); cam.fov = f.f0 + (f.f1 - f.f0) * e; cam.updateProjectionMatrix(); live = true; if (k >= 1) { S.fly = null; S.busy = 10; f.done && f.done() } }
    for (const q of S.tick) live = q(now) || live
    if (!live) return; S.busy--; if (!S.hold) ctl.update(); r.render(scene, cam)
    for (const l of S.labels) { const on = l.on(); l.el.hidden = !on; if (!on) continue; v3.copy(l.at).project(cam); const c = v3.z < 1; l.el.hidden = !c; c && (l.el.style.transform = `translate(${(v3.x + 1) / 2 * innerWidth}px,${(1 - v3.y) / 2 * innerHeight}px) translate(-50%,-50%)`) }
  }
  S.start = () => { S.size(); requestAnimationFrame(loop); document.querySelector('.load')?.remove() }
  S.label = (text, at, cls, on) => { const n = el('div', { class: 'lab ' + cls, dir: 'ltr' }, text); app.append(n); S.labels.push({ el: n, at: new T.Vector3(...at), on }); return n }
  return S
}

// The panel is rebuilt on every change; state lives in the page's own object
export function ui(S, build, head) {
  const top = el('div', { class: 'top' }), panel = el('div', { class: 'panel' }), info = el('div', { class: 'info', hidden: true, 'aria-live': 'polite' }), hud = el('div', { class: 'hud', hidden: true }); app.append(top, panel, info, hud)
  const scroll = el('div', { class: 'scroll' }), grip = el('button', { class: 'grip', onclick: () => { panel.classList.toggle('min'); setTimeout(S.size, 220) } }); panel.append(grip, scroll)
  const U = { info, hud, panel, draw() {
    const y = scroll.scrollTop, a = document.activeElement?.dataset?.k; document.documentElement.lang = he ? 'he' : 'en'; document.documentElement.dir = he ? 'rtl' : 'ltr'; grip.setAttribute('aria-label', t('הקטנה או הגדלה של הלוח', 'Shrink or grow the panel'))
    const h = head(); top.replaceChildren(el('div', {}, h.title, el('p', {}, h.sub)), el('button', { class: 'lang', 'aria-label': he ? 'English' : 'עברית', onclick: () => { he = !he; U.draw(); U.relang?.(); S.size() } }, he ? 'EN' : 'עב')); document.title = h.doc
    scroll.replaceChildren(...build().flat().filter(Boolean)); scroll.scrollTop = y; a && scroll.querySelector(`[data-k="${a}"]`)?.focus({ preventScroll: true }); S.wake()
  } }
  return U
}
export const h2 = s => el('h2', {}, s), row = (...c) => el('div', { class: 'row' }, ...c)
export const btn = (k, label, on, f, cls = '') => el('button', { class: 'b ' + cls, 'data-k': k, 'aria-pressed': on == null ? null : String(!!on), onclick: f }, label)
export const slider = (k, label, val, f, a = 0, b = 100) => { const i = el('input', { type: 'range', min: a, max: b, value: val, 'aria-label': label, 'data-k': k }); i.addEventListener('input', () => f(+i.value)); return i }
document.body.append(el('div', { class: 'load' }, 'VEXAR 3D'))
