// node test_web.cjs http://127.0.0.1:5199 [out dir] [flow|nav|first]   the race app inside the real site: routes, Back, sign-in state, a whole heat.
const { chromium } = require('playwright'), [, , url, out, part] = process.argv; let bad = 0
const ok = (n, c, x = '') => { c || bad++; console.log(c ? 'ok  ' : 'FAIL', n, x) }
;(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), errs = []
  const open = async (path, w, h, lang = 'he', mock = 0) => {
    const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true, isMobile: true })
    await c.addInitScript(([l, m]) => { localStorage['vexar.language'] ??= l; if (m) localStorage.mock = 1 }, [lang, mock])
    const p = await c.newPage(); p.on('pageerror', e => errs.push(e.stack.slice(0, 300))); p.on('console', m => m.type() === 'error' && !/404/.test(m.text()) && errs.push(m.text().slice(0, 300)))
    p.on('request', r => { if (!r.url().startsWith(url) && !/^(data|blob):/.test(r.url())) errs.push('outside request ' + r.url()) })
    await p.goto(url + path + (path.includes('?') ? '&' : '?') + 'test&q=.4'); await p.waitForSelector('.vx #app .scr, .vx .hud, .vx [data-k=ready]', { timeout: 60000 }); return p
  }, at = (p, path) => p.waitForFunction(q => location.pathname === q, path, { timeout: 15000 }).then(() => 1, () => 0), shot = (p, n) => out && p.screenshot({ path: `${out}/${n}.png`, timeout: 60000 })
  const nav = async () => {
    const p = await open('/', 390, 844); await p.waitForFunction(() => window.APP, null, { timeout: 60000 }); let st
    for (const [k, q] of [['race', '/live'], ['rank', '/progress'], ['me', '/me']]) { await p.tap(`[data-k=${k}]`); ok('tab ' + k + ' has its own address', await at(p, q)); if (k === 'race') st = await p.waitForSelector('.vx canvas') }
    await p.goBack(); ok('Back goes to the previous tab', await at(p, '/progress') && await p.evaluate(() => document.querySelector('[data-k=rank]').classList.contains('on') || document.querySelector('[data-k=rank][aria-current]') != null), await p.evaluate(() => document.querySelector('[data-k=rank]').outerHTML.slice(0, 80)))
    await p.goForward(); await at(p, '/me'); await p.waitForTimeout(300)
    await p.evaluate(() => [...document.querySelectorAll('.vx button')].find(n => n.textContent.trim() === 'English').click()); ok('language button changes the site too', await p.waitForFunction(() => document.documentElement.lang === 'en' && document.documentElement.dir === 'ltr' && localStorage['vexar.language'] === 'en', null, { timeout: 5000 }).then(() => 1, () => 0))
    await p.evaluate(() => [...document.querySelectorAll('.vx .li, .vx button, .vx [data-to]')].find(n => /^Results/.test(n.textContent.trim()))?.click()); ok('league link opens the site page', await at(p, '/results')); await p.waitForSelector('.remote-shell'); ok('site page scrolls and the 3D is off screen', await p.evaluate(() => !document.querySelector('.vx') && getComputedStyle(document.documentElement).overflowY !== 'hidden')); await p.waitForTimeout(400); await shot(p, 'site_results')
    await p.tap('.remote-bottom a[href="/live"]'); ok('site tab bar returns to the race', await at(p, '/live')); await p.waitForSelector('.vx canvas'); ok('same canvas came back', await p.evaluate(c => c.isConnected, st)); await p.context().close()
  }
  const flow = async () => {
    const p = await open('/', 844, 390, 'he', 1); ok('sideways home: the button is above the tab bar', await p.evaluate(() => { const s = document.querySelector('.vx .scr'); s.scrollTop = 9999; return document.querySelector('[data-k=drive]').getBoundingClientRect().bottom <= document.querySelector('.tab').getBoundingClientRect().top })); await p.waitForFunction(() => window.APP, null, { timeout: 60000 }); await p.tap('[data-k=drive]'); ok('take the wheel opens /drive', await at(p, '/drive')); await p.tap('[data-k=ready]'); await p.waitForFunction(() => APP.heat?.go, null, { timeout: 30000 }); await p.waitForTimeout(500); await shot(p, 'site_drive')
    await p.evaluate(() => { const h = APP.heat, u = h.update.bind(h); h.update = (dt, i) => { const E = []; for (let k = 0; k < 40 && !h.over; k++) { u(1 / 30, APP.pilot(h)); E.push(...h.ev.map(e => ({ ...e }))) } if (h.over && !E.length) u(dt, i); else h.ev = E } })
    await p.waitForSelector('.vx #app[data-v=win] .btn', { timeout: 60000 }); await p.waitForTimeout(1500); ok('the finish screen stays (address /live)', await at(p, '/live') && await p.evaluate(() => !!document.querySelector('.vx #app[data-v=win] .btn'))); await p.setViewportSize({ width: 390, height: 844 }); await p.waitForTimeout(800); await shot(p, 'site_win')
    await p.goBack(); ok('Back does not restart the heat', await at(p, '/')); await p.context().close()
  }
  const first = async () => { for (const [q, w, h, n] of [['/try', 844, 390, 'site_try'], ['/drive', 390, 844, 'site_drive_up'], ['/progress', 390, 844, 'site_progress'], ['/', 390, 844, 'site_home']]) { const p = await open(q, w, h, 'en'); await p.waitForFunction(() => window.APP, null, { timeout: 60000 }); await p.waitForTimeout(700); ok('direct link ' + q, await at(p, q)); await shot(p, n); await p.context().close() } }
  for (const [k, fn] of Object.entries({ nav, flow, first })) if (!part || part === k) await fn().catch(e => ok(k, false, e.message.slice(0, 500)))
  ok('no page errors, no outside requests', !errs.length, [...new Set(errs)].join('\n')); await b.close(); console.log(bad ? 'FAIL ' + bad : 'ALL OK'); process.exit(bad ? 1 : 0)
})()
