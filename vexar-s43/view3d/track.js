import { T, META as M, geo, stage, ui, el, t, h2, row, btn, slider, calm, skins } from './core.js'
const st = { cut: 700, rail: true, nature: true, city: true, logos: true, pins: innerWidth > 760, sel: null, ride: false, speed: 1 }
const S = stage({ near: 6, far: 42000, exposure: 1.0, env: .42 }), { scene, cam, ctl } = S
S.r.localClippingEnabled = true; const plane = new T.Plane(new T.Vector3(0, 0, -1), 700), G = {}, D2 = Math.PI / 180
const sun = new T.DirectionalLight('#ffe2bd', 1.5); sun.position.set(-3000, -5000, 5200); const sky = new T.HemisphereLight('#a9c8ff', '#4a3a2a', .9); sky.position.set(0, 0, 1); const lamp = new T.PointLight('#fff', 0, 900, 0); scene.add(sun, sky, lamp)
ctl.minDistance = 120; ctl.maxDistance = 27000; ctl.maxPolarAngle = Math.PI * .53; ctl.autoRotate = !calm; ctl.autoRotateSpeed = .45
const lay = g => G[g] ||= (() => { const o = new T.Group(); scene.add(o); return o })()
const canvas = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d')); const x = new T.CanvasTexture(c); x.colorSpace = T.SRGBColorSpace; x.anisotropy = 4; return x }
const img = (src, f) => { const i = new Image(), x = new T.Texture(i); x.colorSpace = T.SRGBColorSpace; x.anisotropy = 8; i.onload = () => { x.needsUpdate = true; S.wake() }; i.src = src; return x }
// ---- the lap
const N = M.lap.length, LAP = M.L * 1000, STEP = LAP / N, wrap = i => (i % N + N) % N
const at = (s, e = 0) => { const u = ((s / STEP) % N + N) % N, i = u | 0, f = u - i, a = M.lap[i], b = M.lap[wrap(i + 1)], c = M.lap[wrap(i - 1)], d = M.lap[wrap(i + 2)], L = (k) => a[k] + (b[k] - a[k]) * f, tx = (b[0] - c[0]) * (1 - f) + (d[0] - a[0]) * f, ty = (b[1] - c[1]) * (1 - f) + (d[1] - a[1]) * f, n = Math.hypot(tx, ty), tz = ((b[2] - c[2]) * (1 - f) + (d[2] - a[2]) * f) / n; return { x: L(0) - ty / n * e, y: L(1) + tx / n * e, z: L(2) + 3, h: Math.atan2(ty, tx), g: tz, w: L(3) } }
let cars = [], t0 = 0, dist = 0, last = 0
// ---- shots
const home = ms => { st.sel = null; const R = S.fit(innerWidth <= 760 ? 2950 : 2700); S.go([3000 - R * .32, 1050 - R * .72, R * .56], [3000, 1050, 60], ms) }
const FEATS = {      // s along the lap, camera offsets, texts
  start: [[1750, -260, 420], [1000, 330, 40], 'שישה רכבים בשורה אחת', 'Six cars in one row', `כולם יוצאים מאותו קו. הכביש נפתח ברוחב 500 מ״מ ומצטמצם ל־320. הפנייה הראשונה אחרי ${M.info.first} מ׳.`, `Everyone leaves from the same line. The road starts 500 mm wide and narrows to 320. The first corner comes after ${M.info.first} m.`],
  falls: [[1750, 250, 330], [1000, 1150, 150], 'המפל', 'The waterfall', 'כביש הראלי עוקף את הסלע, ויציע קהל עומד מעל המפל. המים הם שרף: אין מים אמיתיים ליד אלקטרוניקה.', 'The rally road goes round the rock, with a grandstand above the falls. The water is resin: no real water near electronics.'],
  gorge: [[2500, 350, 300], [3150, 1300, 120], 'הקניון', 'The gorge', 'הכביש יורד בין קירות סלע אדומים, ומעליו עובר הגשר האדום.', 'The road runs between red rock walls, with the red arch passing overhead.'],
  arch: [[4500, -250, 720], [3350, 900, 260], 'הגשר האדום', 'The red arch', `העלייה לקומה השלישית. השיפוע בעליות ${Math.max(...M.info.up)}% לכל היותר.`, `The climb to the third floor. No ramp is steeper than ${Math.max(...M.info.up)}% at its centre.`],
  city: [[6100, -350, 800], [4850, 1100, 130], 'העיר', 'The town', 'שלוש קומות של כביש סביב עיר קטנה ומוארת.', 'Three floors of road round a small lit town.'],
  bridge: [[2300, 3100, 620], [3500, 2150, 270], 'הגשר התלוי', 'The suspension bridge', 'מהקומה העליונה חזרה אל המדבר.', 'From the top floor back to the desert.'],
  rally: [[1350, -100, 1050], [1150, 1350, 60], 'כביש הראלי', 'Rally road', `${Math.round(M.info.rally * 100)}% מההקפה, בשלושה קטעים, על משטח עם פחות אחיזה.`, `${Math.round(M.info.rally * 100)}% of the lap, in three stages, on a surface with less grip.`] }
const show = (sel, title, txt, dl) => { st.sel = sel; U.info.hidden = false; U.info.replaceChildren(el('button', { class: 'x', 'aria-label': t('סגירה', 'Close'), onclick: () => { U.info.hidden = true; st.sel = null; apply(); U.draw(); home() } }, '×'), el('h3', {}, title), el('p', {}, txt), ...(dl ? [el('dl', {}, ...dl.flatMap(([a, b]) => [el('dt', {}, a), el('dd', {}, el('bdi', {}, b))]))] : [])); apply(); U.draw() }
const feat = (k, stay) => { ride(false); const f = FEATS[k], d = new T.Vector3(...f[0]).sub(new T.Vector3(...f[1])).multiplyScalar(innerWidth <= 760 ? 1.5 : 1.1); stay || S.go([f[1][0] + d.x, f[1][1] + d.y, f[1][2] + d.z], f[1]); show(k, t(f[2], f[3]), t(f[4], f[5])) }
const CN = { C1: ['מלמעלה', 'Sky'], C2: ['כבל', 'Cable'], C3: ['זינוק', 'Grid'], C4: ['קו סיום', 'Finish'], C5: ['קניון', 'Gorge'], C6: ['עיר', 'City'], C7: ['מפל', 'Waterfall'], C8: ['גשר תלוי', 'Bridge'], C9: ['מדבר', 'Desert'], C10: ['קשת', 'Arch'] }
function shot(id, stay) {      // stand exactly where the broadcast camera stands. Its field of view is horizontal
  ride(false); const c = M.cams.find(c => c.id === id), asp = innerWidth / innerHeight, up = c.id === 'C1'; ctl.autoRotate = false
  const v = Math.min(100, 2 * Math.atan(Math.tan(c.fov * D2 / 2) / Math.max(asp, .8)) / D2); if (!stay) { S.go([c.p[0], c.p[1] - (up ? 4 : 0), c.p[2]], c.t, 1100, v); S.full = true; S.size() }
  show(id, `${id} · ${t(...CN[id])}`, id === 'C10' ? t('יושבת על ראש הקשת ומסתובבת 360 מעלות.', 'Sits on the crown of the arch and turns 360 degrees.') : t('זה מה שהמצלמה הזו רואה.', 'This is what this camera sees.'), [[t('זווית ראייה', 'Field of view'), c.fov + '°'], [t('גובה', 'Height'), c.p[2] / 10 + ' cm']])
}
const AN = { AD1: ['שער הזינוק', 'Start gate'], AD2: ['מעל המפל', 'Above the waterfall'], AD3: ['צוק הסלע', 'Rock tower'], AD4: ['הגשר האדום', 'Red arch'], AD5: ['שער, קומה 2', 'Gate, floor 2'], AD6: ['הגשר התלוי', 'Suspension bridge'], AD7: ['מגדל העיר', 'City tower'], AD8: ['שלט המדבר', 'Desert billboard'], AD9: ['מאחור 1', 'Behind the table 1'], AD10: ['מאחור 2', 'Behind the table 2'], AD11: ['דופן שמאל', 'Table front, left'], AD12: ['דופן אמצע', 'Table front, middle'], AD13: ['דופן ימין', 'Table front, right'] }
function board(id, stay) {
  ride(false); ctl.autoRotate = false; const a = M.ads.find(a => a.id === id), y = (id === 'AD5' || id === 'AD6' ? a.yaw[1] : id === 'AD1' ? a.yaw[0] : a.yaw[0]) * D2, asp = innerWidth / innerHeight * (innerWidth <= 760 ? 1 : .7), R = Math.max(a.size[0] / 2 / Math.tan(19 * D2) / asp, a.size[1] * 3) * 1.25, q = 28 * D2
  stay || S.go([a.c[0] + R * Math.cos(y + q), a.c[1] + R * Math.sin(y + q), a.c[2] + R * .3], a.c); show(id, `${id} · ${t(...AN[id])}`, st.logos ? t('הלוגו מתווסף רק בשידור. בהאנגר זה שלט חלק.', 'The logo is added in the broadcast only. In the hangar this is a plain panel.') : t('כך השלט נראה באמת בהאנגר: חלק.', 'This is the real board in the hangar: plain.'), [[t('גודל', 'Size'), a.size.map(x => x / 10).join(' × ') + ' cm']])
}
// ---- drive a lap from the driver's camera: 24.8 mm up, 6 degrees down, 93 degrees wide; every car at the average PRO pace, 30.8 s a lap (simulation)
function ride(on, s0) {
  if (on === st.ride && s0 == null) return; st.ride = on; ctl.enabled = !on; U.hud.hidden = !on
  if (on) { ctl.autoRotate = false; S.fly = null; S.full = true; S.size(); U.info.hidden = true; st.sel = null; dist = s0 ?? 0; t0 = last = performance.now(); if (innerWidth <= 760) { U.panel.classList.add('min'); setTimeout(S.size, 230) } hud() }
  else { S.hold = false; S.full = false; cam.fov = 38; S.size(); cars.forEach((c, i) => put(c, i)); home(700) } apply(); U.draw()
}
const time = el('b', { dir: 'ltr', style: 'white-space:nowrap' }); let lt = 0
const hud = () => U.hud.replaceChildren(time, btn('sp', st.speed + '×', null, () => { st.speed = { 1: .5, .5: .25, .25: 1 }[st.speed]; hud() }), btn('stop', t('יציאה', 'Leave'), null, () => ride(false), 'go'))
const m4 = new T.Matrix4(), E = new T.Euler(0, 0, 0, 'ZYX')
const seat = (c, p) => { c.position.set(p.x, p.y, p.z); E.set(0, -Math.atan(p.g), p.h, 'ZYX'); c.quaternion.setFromEuler(E) }
const put = (c, i) => { c.visible = true; c.position.set(M.lineX - 89 , M.row[i], 3); c.rotation.set(0, 0, 0) }
const PACE = LAP / 30.8
S.tick.push(now => {
  if (!st.ride) { if (last) last = 0; return false } const dt = Math.min(100, now - last) / 1000; last = now; if (document.hidden) return true; dist += dt * PACE * st.speed
  cars.forEach((c, i) => { if (i === 0) { c.visible = false; return } const k = Math.min(1, dist / 1500), off = [0, 260, 520, 900, 1500, 2300][i], lane = [0, 45, -50, 30, -35, 48][i]; seat(c, at(dist + off, lane)) })
  const p = at(dist), a = at(dist + 60); S.hold = true; const pit = Math.atan(p.g) - 6 * D2, dx = Math.cos(p.h) * Math.cos(pit), dy = Math.sin(p.h) * Math.cos(pit); cam.position.set(p.x + Math.cos(p.h) * 18, p.y + Math.sin(p.h) * 18, p.z + 24.8 - 3); ctl.target.set(cam.position.x + dx * 300, cam.position.y + dy * 300, cam.position.z + Math.sin(pit) * 300); cam.lookAt(ctl.target)
  const v = Math.min(88, 2 * Math.atan(Math.tan(46.5 * D2) / cam.aspect) / D2); if (Math.abs(cam.fov - v) > .1) { cam.fov = v; cam.updateProjectionMatrix() } lamp.position.copy(cam.position); lamp.intensity = .5
  if (now - lt > 90) { lt = now; time.textContent = ((dist % LAP) / PACE).toFixed(1) + ' s · ' + ((dist % LAP) / 1000).toFixed(1) + ' m' } return true
})
let boards = []
function apply() {
  for (const g of ['rail', 'nature', 'city']) lay(g).visible = st[g]; plane.constant = [[112, 134], [240, 266]].reduce((c, [a, b]) => c > a && c < b ? (c < (a + b) / 2 ? a : b) : c, st.cut); boards.forEach(b => { b.material.map = st.logos ? b.userData.map : null; b.material.emissiveMap = b.material.map; b.material.color.set(st.logos ? '#000' : '#3a3d42'); b.material.emissive.set(st.logos ? '#fff' : '#000'); b.material.needsUpdate = true }); lamp.visible = st.ride; lay('camera').visible = !st.ride && !/^C\d/.test(st.sel || ''); S.wake()
}
const tog = (k, h, e) => btn('t' + k, t(h, e), st[k], () => { st[k] = !st[k]; apply(); U.draw() })
const U = ui(S, () => [
  el('div', { class: 'row' }, btn('ride', t('נסיעה בהקפה מעיני הנהג', 'Ride a lap as the driver'), null, () => ride(true), 'go')),
  h2(t('להסתכל על', 'Look at')), row(btn('home', t('כל המסלול', 'The whole track'), null, () => { ride(false); U.info.hidden = true; st.sel = null; apply(); home(); U.draw() }), ...Object.keys(FEATS).map(k => btn('f' + k, t(FEATS[k][2], FEATS[k][3]), st.sel === k, () => feat(k)))),
  h2(t('פתיחה לפי גובה', 'Open it up by height')), slider('cut', t('פתיחה לפי גובה', 'Open it up by height'), st.cut, v => { st.cut = v; apply() }, 40, 700),
  row(...[[100, 'קומה 1', 'Floor 1'], [225, 'עד קומה 2', 'Up to 2'], [700, 'הכול', 'All']].map(([v, h, e]) => btn('c' + v, t(h, e), st.cut === v, () => { st.cut = v; apply(); U.draw() }))),
  h2(t('שכבות', 'Layers')), row(tog('city', 'עיר', 'City'), tog('nature', 'נוף', 'Scenery'), tog('rail', 'מעקות', 'Rails'), tog('pins', 'סימונים', 'Markers'), tog('logos', 'לוגואים בשידור', 'Broadcast logos')),
  h2(t('10 מצלמות השידור', 'The 10 broadcast cameras')), row(...M.cams.map(c => btn('k' + c.id, `${c.id} ${t(...CN[c.id])}`, st.sel === c.id, () => { shot(c.id) }))),
  h2(t('13 נקודות פרסום', 'The 13 ad positions')), row(...M.ads.map(a => btn('a' + a.id, `${a.id.slice(2)} ${t(...AN[a.id])}`, st.sel === a.id, () => { board(a.id) }))),
  el('p', { class: 'note' }, t('מודל תכנון של המסלול הנעול (30.12.2026). עוד לא נבנה. קצב הנסיעה, 30.8 שניות להקפה, הוא ממוצע בסימולציה.', 'Design model of the locked track (December 30, 2026). Not built yet. The ride\u2019s pace, 30.8 seconds a lap, is a simulated average.'))
], () => ({ doc: 'VEXAR Summit · 3D', title: el('h1', {}, el('bdi', {}, 'VEXAR Summit')), sub: t(`${M.L.toFixed(1)} מ׳ הקפה, שלוש קומות, על שולחן של 6 × 2.5 מ׳. גוררים לסיבוב, צובטים לזום.`, `A ${M.L.toFixed(1)} m lap on three floors, on a 6 × 2.5 m table. Drag to turn, pinch to zoom.`) }))
U.relang = () => { const k = st.sel; k && (FEATS[k] ? feat : k[0] === 'C' ? shot : board)(k, true) }
geo().then(L => {
  const car = new T.Group()
  // height bands on rock, grain on everything: one shader for the whole track
  const grain = (m, rock) => { m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vw;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvw=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vw;float hs(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(hs(i),hs(i+vec3(1,0,0)),f.x),mix(hs(i+vec3(0,1,0)),hs(i+vec3(1,1,0)),f.x),f.y),mix(mix(hs(i+vec3(0,0,1)),hs(i+vec3(1,0,1)),f.x),mix(hs(i+vec3(0,1,1)),hs(i+vec3(1,1,1)),f.x),f.y),f.z);}').replace('#include <color_fragment>', '#include <color_fragment>\nfloat q=ns(vw*vec3(.02,.02,.06))*.6+ns(vw*.11)*.4;' + (rock ? 'float b=sin((vw.z+ns(vw*.012)*34.)*.21);diffuseColor.rgb*=.72+.34*q+.13*b;' : 'diffuseColor.rgb*=.86+.24*q;')) }; m.customProgramCacheKey = () => 'g' + rock; return m }
  for (const [m, g] of L) {
    const rock = /terrain|portal|cliff|boulder/.test(m.k) && m.k !== 'terrain_city', a = { color: m.c, roughness: Math.max(m.r, .25), metalness: m.m || 0, side: T.DoubleSide }
    if (m.g !== 'car') a.clippingPlanes = [plane]
    if (m.cl) Object.assign(a, { transparent: true, opacity: .13, depthWrite: false, roughness: .15 }); if (m.em) Object.assign(a, { color: '#000', emissive: m.c, emissiveIntensity: Math.min(1, m.em * .35) })
    if (m.k === 'tail') Object.assign(a, { emissive: '#ff0600', emissiveIntensity: .7 }); if (m.k === 'head') Object.assign(a, { emissive: '#dfe9ff', emissiveIntensity: 1 })
    const o = new T.Mesh(g, new T.MeshStandardMaterial(a)); if (!m.cl && !m.em && m.g !== 'car') grain(o.material, rock ? 1 : 0); if (m.g === 'car') { o.name = m.k; car.add(o); continue } o.renderOrder = m.cl ? 3 : 0; lay(m.g).add(o)
  }
  // light grid of windows, drawn once
  let sd = 7; const rnd = () => (sd = sd * 16807 % 2147483647) / 2147483647, win = canvas(256, 256, x => { x.fillStyle = '#0b0e13'; x.fillRect(0, 0, 256, 256); for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { const l = rnd(); x.fillStyle = l > .62 ? ['#ffd9a0', '#ffe9c8', '#ffc27a'][rnd() * 3 | 0] : l > .5 ? '#5a4a36' : '#1a212b'; x.fillRect(i * 32 + 5, j * 32 + 5, 22, 21) } }), lob = canvas(64, 64, x => { x.fillStyle = '#1a1410'; x.fillRect(0, 0, 64, 64); x.fillStyle = '#ffcf8f'; for (let i = 0; i < 4; i++) x.fillRect(i * 16 + 2, 14, 12, 44) })
  for (const x of [win, lob]) x.wrapS = x.wrapT = T.RepeatWrapping
  for (const lo of [0, 1]) { const P = [], Uv = [], I = [], Nn = []; for (const [k, x, y, z, w, h, a] of M.facades) { if (+k !== lo) continue; const b = P.length / 3, dx = -Math.sin(a) * w / 2, dy = Math.cos(a) * w / 2, f = lo ? 60 : 110; for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(x + dx * i + Math.cos(a) * .6, y + dy * i + Math.sin(a) * .6, z + j * h / 2); Uv.push((i + 1) / 2 * Math.max(1, Math.round(w / f * 8) / 8) + (x % 7 | 0) / 8, lo ? (j + 1) / 2 : (j + 1) / 2 * Math.max(.25, Math.round(h / f * 8) / 8) + (y % 5 | 0) / 8); Nn.push(Math.cos(a), Math.sin(a), 0) } I.push(b, b + 1, b + 2, b, b + 2, b + 3) } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(Nn, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(Uv, 2)); g.setIndex(I); const x = lo ? lob : win; lay('city').add(new T.Mesh(g, new T.MeshStandardMaterial({ color: '#222', map: x, emissive: '#fff', emissiveMap: x, emissiveIntensity: .75, roughness: .4, side: T.DoubleSide, clippingPlanes: [plane] }))) }
  // backdrops face the table only, so they vanish when you look from behind
  for (const [k, w, h, p, r] of [['back', 10400, 1540, [3000, 3000, 680], 0], ['left', 3500, 990, [-1500, 1250, 405], Math.PI / 2], ['right', 3500, 990, [7500, 1250, 405], -Math.PI / 2]]) if (M.bd[k]) { const o = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: img(M.bd[k]), toneMapped: false, color: '#b9b9b9' })); o.rotation.set(Math.PI / 2, 0, r, 'ZXY'); o.position.set(...p); lay('city').add(o) }
  const gnd = new T.Mesh(new T.CircleGeometry(9000, 48), new T.MeshBasicMaterial({ color: '#0a0b0d' })); gnd.position.set(3000, 1250, -900); scene.add(gnd)
  for (const a of M.ads) { const map = img(a.img); a.yaw.forEach(y => { const m = new T.Mesh(new T.PlaneGeometry(...a.size), new T.MeshStandardMaterial({ roughness: .85, clippingPlanes: a.id > 'AD1' && a.c[2] > 0 ? [plane] : [] })); y *= D2; m.rotation.set(Math.PI / 2, y + Math.PI / 2, 0, 'YXZ'); m.rotation.order = 'ZXY'; m.rotation.set(Math.PI / 2, 0, y + Math.PI / 2); const o = a.box ? a.size[0] / 2 + 3.5 : 3.8; m.position.set(a.c[0] + o * Math.cos(y), a.c[1] + o * Math.sin(y), a.c[2]); m.userData.map = map; boards.push(m); scene.add(m) }); const p = [...a.c]; p[2] += a.size[1] / 2 + 34; if (/AD1[123]/.test(a.id)) p[2] = a.c[2]; S.label(a.id, p, 'v', () => st.pins && !st.ride && !st.sel && a.c[2] < st.cut) }
  const cb = new T.CylinderGeometry(17, 17, 62, 20).rotateZ(-Math.PI / 2), cl = new T.CylinderGeometry(19, 19, 8, 20).rotateZ(-Math.PI / 2).translate(33, 0, 0), pole = new T.CylinderGeometry(3.5, 3.5, 1, 8).rotateX(Math.PI / 2).translate(0, 0, -.5), wh = new T.MeshStandardMaterial({ color: '#cfd3d8', roughness: .4 }), bl = new T.MeshStandardMaterial({ color: '#0088FF', emissive: '#0088FF', emissiveIntensity: 1.2 }), dk = new T.MeshStandardMaterial({ color: '#1c1f24', roughness: .6 })
  for (const c of M.cams) { const o = new T.Group(), v = new T.Vector3(...c.t).sub(new T.Vector3(...c.p)); o.add(new T.Mesh(cb, wh), new T.Mesh(cl, bl)); o.quaternion.setFromUnitVectors(new T.Vector3(1, 0, 0), v.normalize()); o.position.set(...c.p); lay('camera').add(o); if (!/^C(1|2|10)$/.test(c.id)) { const q = new T.Mesh(pole, dk); q.scale.z = c.p[2] + 90; q.position.set(...c.p); lay('camera').add(q) } S.label(c.id, [c.p[0], c.p[1], c.p[2] + 62], 'u', () => st.pins && !st.ride && !st.sel) }
  const SK = skins(); SK.forEach(x => x.ready.then(S.wake))
  M.row.forEach((m, i) => { const c = car.clone(), l = M.liv[i % M.liv.length]; c.children.forEach(o => { o.position.x = 0; if (/^(body|rim|nut)$/.test(o.name)) { o.material = o.material.clone(); if (o.name === 'body') { o.material.map = SK[i % SK.length]; o.material.roughness = l.r; o.material.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nif(!gl_FrontFacing)diffuseColor.rgb=vec3(.012);') } } else o.material.color.set(l[o.name]) } }); const w = new T.Group(); c.rotation.z = Math.PI; c.position.set(30.75, 0, 0); w.add(c); w.traverse(o => o.matrixAutoUpdate = true); cars.push(w); scene.add(w) }); cars.forEach(put)
  U.draw(); apply(); S.start(); S.size(); home(1); window.V = { S, st, apply, ride, shot, feat, board, home, U, at }
})
