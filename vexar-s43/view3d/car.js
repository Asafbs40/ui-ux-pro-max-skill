import { T, META, geo, stage, ui, el, t, h2, row, btn, slider, calm, skins } from './core.js'
const sz = b => b[1].map((x, i) => (x - b[0][i]).toFixed(1))
const INFO = {      // name, one line, what it does, material. Text checked against cad/BOM.csv and cad/CHASSIS_V41.md
  shell: ['חופה WR‑1', 'WR‑1 shell', 'הגוף שרואים במירוץ. יורד ועולה ביד: ארבעה מגנטים מחזיקים אותו.', 'The body people see in the race. It comes off by hand: four magnets hold it.', 'הדפסת PA12, כ־10 גרם (חישוב)', 'PA12 print, about 10 g (calculated)'],
  camera: ['מצלמת הנהג', 'Driver camera', 'העין של הנהג. התמונה שלה היא מה שרואים בטלפון.', 'The driver\u2019s eye. Its picture is what the phone shows.', 'OV5640', 'OV5640'],
  brain: ['מחשב ואנטנה', 'Computer and antenna', 'מקבל את ההיגוי והגז מהטלפון ושולח חזרה את הווידאו.', 'Takes steering and throttle from the phone and sends the video back.', 'XIAO ESP32S3 Sense, Wi‑Fi 2.4 GHz', 'XIAO ESP32S3 Sense, 2.4 GHz Wi-Fi'],
  cockpit: ['תא האלקטרוניקה', 'Electronics cockpit', 'מחזיק את המצלמה, המחשב והסוללה במקום אחד.', 'Holds the camera, the computer and the cell in one place.', 'הדפסת PA12', 'PA12 print'],
  battery: ['סוללה', 'Battery', 'תא אחד. מגן דק מתחתיו מפריד בינו לבין הכביש.', 'One cell. A thin guard under it keeps the road away.', 'LiPo 1S, כ־300 mAh, עם לוח הגנה', '1S LiPo, about 300 mAh, with a protection board'],
  driver: ['בקר מנוע', 'Motor driver', 'הופך את פקודת הגז לזרם למנוע.', 'Turns the throttle command into motor current.', 'מודול DRV8833', 'DRV8833 module'],
  motor: ['מנוע ותמסורת', 'Motor and drive', 'מנוע 8520 מסובב תולעת וגלגל תולעת ביחס 20:1. התושבת הכחולה מחזיקה אותו ומכסה את התולעת.', 'An 8520 motor turns a worm and wheel, 20:1. The blue mount holds it and covers the worm.', 'תושבת טיטניום TC4 בהדפסת מתכת', 'Mount: 3D-printed TC4 titanium'],
  pod: ['יחידה אחורית', 'Rear pod', 'תיבת ההינע, הסרן האחורי ופנסי הבלימה. יושבת על בידוד סיליקון.', 'Gearbox, rear axle and brake lamps. It sits on silicone isolators.', 'הדפסת PA12, סרן פלדה 2 מ״מ', 'PA12 print, 2 mm steel axle'],
  crash: ['קופסת ריסוק ופנסים', 'Crash box and lamps', 'סופגת את המכה הראשונה מלפנים ומחזיקה את פנסי ה־LED.', 'Takes the first hit at the front and carries the LED lamps.', 'הדפסת PA12', 'PA12 print'],
  steering: ['היגוי', 'Steering', 'סרוו קווי: מנוע זעיר מסובב בורג, הבורג מזיז זרוע, והזרוע דוחפת את מוט ההיגוי.', 'A linear servo: a tiny motor turns a screw, the screw moves an arm, and the arm pushes the steering bar.', 'AGFRC C1.5CLS PRO, ‏1.5 גרם', 'AGFRC C1.5CLS PRO, 1.5 g'],
  front: ['מתלה קדמי', 'Front suspension', 'גשר אחד מטיטניום, ציר היגוי וקפיץ לכל צד.', 'One titanium bridge, a kingpin and a spring on each side.', 'טיטניום TC4 מודפס, פלדה, פליז', '3D-printed TC4 titanium, steel, brass'],
  wheels: ['גלגלים', 'Wheels', 'צמיגים רכים על חישוקי ראלי, בצבע של כל עיצוב, מיסבים בכל ארבע הפינות.', 'Soft tyres on rally rims in each design\u2019s colour, with bearings at all four corners.', 'אלומיניום 6061 בהדפסת מתכת, צמיג TPU 85A', '3D-printed 6061 aluminium, TPU 85A tyres'],
  plate: ['פלטת השאסי', 'Chassis plate', 'השלדה שעליה הכול מתברג. מחורצת לצלעות כדי להוריד משקל.', 'The spine everything bolts to. Cut into ribs to save weight.', 'אלומיניום 6061, ‏1.6 מ״מ, אנודייז שחור', '6061 aluminium, 1.6 mm, black anodised'],
  wires: ['חיווט', 'Wiring', 'חוטים שחורים במסלול קבוע, בלי לוח מעגלים מיוחד.', 'Black wires on a fixed route, with no special circuit board.', 'AWG 30 ו־28', '30 and 28 AWG'] }
const ORDER = ['shell', 'camera', 'brain', 'cockpit', 'battery', 'driver', 'motor', 'pod', 'steering', 'front', 'crash', 'wheels', 'plate', 'wires']
const LIV = META.liv, SKIN = skins(), WHITE = { k: 'white', c: '#eceeef', rim: '#eceeef', nut: '#0088FF', r: .34, m: 0 }, look = () => LIV.find(l => l.k === st.paint) || WHITE
const st = { shell: 'on', ex: 0, cut: 0, sel: null, paint: LIV[0].k, view: 'hero' }
const S = stage({ near: 2, far: 2000, exposure: .86, env: .5 }), { scene, cam, ctl } = S
const key = new T.DirectionalLight('#fff', 2.2); key.position.set(-90, -140, 190); const rim = new T.DirectionalLight('#8fc4ff', 1.4); rim.position.set(120, 150, 60); scene.add(key, rim)
S.r.localClippingEnabled = true; const plane = new T.Plane(new T.Vector3(0, 1, 0), 100)
ctl.minDistance = 25; ctl.maxDistance = 700; ctl.autoRotate = !calm; ctl.autoRotateSpeed = .9
const C = [32, 0, 15], parts = []
const floor = new T.Mesh(new T.CircleGeometry(330, 64), new T.MeshStandardMaterial({ color: '#0e1115', roughness: 1, metalness: 0, transparent: true })); floor.position.set(C[0], 0, -.65); scene.add(floor)
floor.material.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vq;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvq=position.xy;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vq;').replace('#include <opaque_fragment>', 'float d=length(vq*vec2(1.,1.9));outgoingLight*=mix(.18,1.,smoothstep(18.,70.,d));diffuseColor.a*=1.-smoothstep(150.,325.,length(vq));\n#include <opaque_fragment>') }

const views = { hero: [[-150, -165, 85], C], side: [[32, -260, 18], C], front: [[-240, 0, 34], C], rear: [[300, -40, 60], C], top: [[32, -2, 270], C], under: [[-60, -90, -200], C] }
const see = (k, ms) => { st.view = k; const [p, q] = views[k], d = new T.Vector3(...p).sub(new T.Vector3(...q)).normalize().multiplyScalar(S.fit(k === 'front' ? 42 : 62) * (1 + st.ex * .75)); S.go([q[0] + d.x, q[1] + d.y, q[2] + d.z + st.ex * 6], [q[0], q[1], q[2] + st.ex * 6], ms) }
function apply() {
  const P = look(), map = SKIN[LIV.indexOf(P)] || null
  for (const o of parts) {
    const { g, k, e } = o.userData, m = o.material, sh = g === 'shell', x = sh ? [0, 0, 78] : e; o.position.set(x[0] * st.ex, x[1] * st.ex, x[2] * st.ex)
    if (k === 'body') { m.map = map; m.color.set(map ? '#fff' : P.c); m.roughness = P.r; m.metalness = P.m } if (k.startsWith('rim')) m.color.set(P.rim); if (k.startsWith('cap')) m.color.set(P.nut)
    let a = 1; if (sh) a = st.shell === 'glass' ? .16 : 1; if (st.sel && st.sel !== g) a = Math.min(a, sh ? .05 : .13)
    o.visible = !(sh && st.shell === 'off' && st.sel !== 'shell') && !(g === 'wires' && st.ex > .04 && st.sel !== 'wires'); m.transparent = a < 1; m.opacity = a; m.depthWrite = a > .5; m.needsUpdate = true; o.renderOrder = a < 1 ? 2 : 0
  }
  plane.constant = 24 - st.cut * .48; floor.visible = cam.position.z > 0; S.wake()
}
S.tick.push(() => { const v = cam.position.z > 0 && st.ex < .3; if (floor.visible !== v) { floor.visible = v; return true } })
function select(k) {
  st.sel = st.sel === k ? null : k; if (st.sel) { ctl.autoRotate = false; const b = k === 'shell' ? META.shell : META.boxes[k], q = INFO[k], c = [0, 1, 2].map(i => (b[0][i] + b[1][i]) / 2), R = Math.max(12, Math.hypot(...[0, 1, 2].map(i => b[1][i] - b[0][i])) / 2), e = k === 'shell' ? [0, 0, 78] : k === 'wheels' ? [0, 0, 0] : parts.find(o => o.userData.g === k).userData.e, d = cam.position.clone().sub(ctl.target).normalize().multiplyScalar(S.fit(R * 1.25)); for (let i = 0; i < 3; i++) c[i] += e[i] * st.ex; if (d.z < 0 && k !== 'plate') d.z *= -1; S.go([c[0] + d.x, c[1] + d.y, c[2] + d.z], c) }
  card(); apply(); U.draw()
}
function card() {
  const k = st.sel; U.info.hidden = !k; if (!k) return; const q = INFO[k], s = sz(k === 'shell' ? META.shell : META.boxes[k])
  U.info.replaceChildren(el('button', { class: 'x', 'aria-label': t('סגירה', 'Close'), onclick: () => { st.sel = null; card(); apply(); U.draw(); see(st.view) } }, '×'), el('h3', {}, t(q[0], q[1])), el('p', {}, t(q[2], q[3])), el('dl', {}, el('dt', {}, t('חומר', 'Made of')), el('dd', {}, t(q[4], q[5])), el('dt', {}, t('מידות', 'Size')), el('dd', {}, el('bdi', {}, `${s[0]} × ${s[1]} × ${s[2]}`), t(' מ״מ', ' mm'))))
}
const U = ui(S, () => [
  h2(t('חופה', 'Shell')), row(...[['on', 'שלמה', 'Solid'], ['glass', 'שקופה', 'See-through'], ['off', 'בלי', 'Off']].map(([k, h, e]) => btn('s' + k, t(h, e), st.shell === k, () => { st.shell = k; apply(); U.draw() }))),
  el('div', { class: 'row', style: 'margin-top:8px' }, ...[...LIV, WHITE].map(l => { const n = l.sp ? t(`רכב ${l.n}, ${l.sp}`, `Car ${l.n}, ${l.sp}`) : t('לבן, כמו שהחופה מודפסת', 'White, as the shell is printed'); return el('button', { class: 'sw', style: `background:${l.c};color:${/^#(E|D|F)/i.test(l.c) && l.c !== '#D0142C' ? '#0C0E11' : '#fff'}`, 'data-k': 'p' + l.k, 'aria-label': n, title: n, 'aria-pressed': String(st.paint === l.k), onclick: () => { st.paint = l.k; apply(); U.draw() } }, el('b', {}, l.n || '')) })), el('p', { class: 'note' }, t('שמונת העיצובים של 2026. שמות הספונסרים הם דוגמאות.', 'The eight designs of 2026. The sponsor names are examples.')),
  h2(t('פירוק לחלקים', 'Take it apart')), slider('ex', t('פירוק לחלקים', 'Take it apart'), st.ex * 100, v => { const a = st.ex; st.ex = v / 100; if (v > 2 && st.shell === 'on' && a < .02) ctl.autoRotate = false; apply(); if (!st.sel) { const d = cam.position.clone().sub(ctl.target).normalize().multiplyScalar(S.fit(62) * (1 + st.ex * .75)); ctl.target.set(C[0], 0, C[2] + st.ex * 26); cam.position.copy(ctl.target).add(d) } }),
  h2(t('חתך לאורך הרכב', 'Slice along the car')), slider('cut', t('חתך לאורך הרכב', 'Slice along the car'), st.cut, v => { st.cut = v; apply() }),
  h2(t('מבט', 'View')), row(...[['hero', 'שלושת רבעי', 'Three-quarter'], ['side', 'צד', 'Side'], ['front', 'חזית', 'Front'], ['rear', 'אחור', 'Rear'], ['top', 'מלמעלה', 'Top'], ['under', 'מלמטה', 'Under']].map(([k, h, e]) => btn('v' + k, t(h, e), null, () => { ctl.autoRotate = false; st.sel = null; card(); apply(); see(k); U.draw() }))),
  h2(t('חלקים (לחיצה מבליטה)', 'Parts (tap to single out)')), ...ORDER.map((k, i) => el('button', { class: 'li', 'data-k': 'l' + k, 'aria-pressed': String(st.sel === k), onclick: () => select(k) }, el('i', {}, i + 1), el('span', {}, t(INFO[k][0], INFO[k][1]), el('small', {}, t(INFO[k][4], INFO[k][5]))))),
  el('p', { class: 'note' }, t('מודל תכנון (CAD), שאסי v4.6 וחופה WR‑1. עוד לא נבנה ולא נוסע.', 'Design model (CAD), chassis v4.6 and WR-1 shell. Not built or driven yet.'))
], () => { const s = sz(META.shell); return { doc: 'VEXAR S-43 · 3D', title: el('h1', {}, el('bdi', {}, 'VEXAR S‑43')), sub: t(`רכב מירוץ ‎1:43. החופה: ${s[0]} × ${s[1]} מ״מ, מרחק סרנים ${META.wb} מ״מ. גוררים לסיבוב, צובטים לזום.`, `1:43 race car. Shell ${s[0]} × ${s[1]} mm, wheelbase ${META.wb} mm. Drag to turn, pinch to zoom.`) } })
U.relang = card
geo().then(L => {
  for (const [m, g] of L) { const o = new T.Mesh(g, new (m.k === 'body' || m.k === 'glass' ? T.MeshPhysicalMaterial : T.MeshStandardMaterial)({ color: m.c, roughness: m.r, metalness: m.m, side: T.DoubleSide, clippingPlanes: [plane] })); if (m.k === 'body' || m.k === 'glass') { o.material.clearcoat = 1; o.material.clearcoatRoughness = .06 } if (m.k === 'head' || m.k === 'leds_front') { o.material.emissive.set('#dfe9ff'); o.material.emissiveIntensity = .7 } if (m.k === 'tail' || m.k === 'leds_rear') { o.material.emissive.set('#ff0600'); o.material.emissiveIntensity = .5 } o.userData = { g: m.g, k: m.k, e: m.e || [0, 0, 0] }; parts.push(o); scene.add(o) }
  // tap a part in the picture to select it
  const ray = new T.Raycaster(); let dn; S.r.domElement.addEventListener('pointerdown', e => dn = [e.clientX, e.clientY]); S.r.domElement.addEventListener('pointerup', e => { if (!dn || Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) > 6) return; const rc = new T.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); ray.setFromCamera(rc, cam); const h = ray.intersectObjects(parts.filter(o => o.visible && o.material.opacity > .5)).find(h => plane.distanceToPoint(h.point) >= 0); if (h) select(h.object.userData.g); else if (st.sel) select(st.sel) })
  SKIN.forEach(x => x.ready.then(S.wake)); U.draw(); apply(); S.start(); see('hero', 1); window.V = { S, st, LIV, apply, select, see, U, parts }
})
