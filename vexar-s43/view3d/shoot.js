// node shoot.js file.html outprefix  -> opens the page, runs a few actions, saves pictures, fails on any page error
const { chromium } = require('playwright'); const [, , f, out, ...only] = process.argv
const car = [['hero', () => V.see('hero', 1)], ['liv', () => { V.st.paint = V.LIV[7].k; V.apply(); V.U.draw(); V.see('rear', 1) }], ['glass', () => { V.st.shell = 'glass'; V.apply(); V.U.draw(); V.see('side', 1) }], ['explode', () => { V.st.shell = 'on'; V.st.ex = 1; V.apply(); V.U.draw(); V.see('hero', 1) }], ['select', () => { V.st.ex = 0; V.select('motor') }], ['cut', () => { V.select('motor'); V.st.cut = 50; V.apply(); V.see('side', 1); V.U.draw() }]]
const track = [['hero', () => {}], ['ride', () => V.ride(true, 9500)], ['board', () => V.board('AD3')], ['mount', () => V.feat('mount')], ['light', () => V.feat('light')], ['cam', () => { V.ride(false); V.shot('C5') }], ['cut', () => { V.home(1); V.st.cut = 100; V.apply(); V.U.draw() }], ['points', () => { V.st.sel = null; V.U.info.hidden = true; V.st.cut = 700; V.st.pins = true; V.apply(); V.U.draw() }]]
;(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); let bad = 0
  for (const [n, w, h] of [['pc', 1280, 800], ['ph', 390, 844]]) {
    const p = await b.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', e => { bad++; console.log('ERR', e.message) }); p.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader/i.test(m.text()) && (bad++, console.log(m.type(), m.text().slice(0, 300))))
    const t0 = Date.now(); await p.goto('file://' + f); await p.waitForFunction(() => window.V, null, { timeout: 120000 }); console.log(n, 'ready', Date.now() - t0, 'ms')
    for (const [k, fn] of /car/.test(f) ? car : track) { if (only.length && !only.includes(k)) continue; await p.evaluate(() => V.S.ctl.autoRotate = false); await p.evaluate(fn); await p.waitForTimeout(k === 'select' || k === 'cam' ? 3500 : 1800); await p.screenshot({ path: `${out}_${n}_${k}.png` }) }
    const r = await p.evaluate(() => { document.querySelector('.lang').click(); return { sx: document.documentElement.scrollWidth - innerWidth, small: [...document.querySelectorAll('button')].filter(b => b.offsetHeight && !b.matches('.grip') && (b.offsetHeight < 43.5 || b.offsetWidth < 43.5)).length, over: [...document.querySelectorAll('.b,.li span,h1')].filter(b => b.scrollWidth > b.clientWidth + 1 && b.clientWidth).map(b => b.textContent) } }); await p.waitForTimeout(900); await p.screenshot({ path: `${out}_${n}_en.png` }); console.log(n, JSON.stringify(r)); await p.close()
  }
  await b.close(); console.log(bad ? 'FAIL ' + bad : 'OK'); process.exit(bad ? 1 : 0)
})()
