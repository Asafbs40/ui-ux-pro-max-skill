// Labelled technical illustrations: render a view with shot(), project CAD label anchors, then lay out
// EN + HE callouts in HTML (the browser handles RTL) and screenshot the result.
// usage: node illus.js views.json out_dir     (model.js with window.VEXAR_GLB must exist next to index.html)
const { chromium } = require('playwright'); const path = require('path'), fs = require('fs');
const NM = '/tmp/claude-0/s/344267892890/scratchpad/viewer/node_modules/three'; const D = __dirname;
const views = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')); const OUT = process.argv[3];
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const W = 1600, H = 1000;
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 }); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three@0.170.0/')) return r.fulfill({ body: fs.readFileSync(path.join(NM, u.split('three@0.170.0/')[1])), contentType: 'application/javascript' });
    if (u.startsWith('http://local/')) { const f = path.join(D, u.slice(13) || 'index.html'); return r.fulfill({ body: fs.readFileSync(f), contentType: f.endsWith('.html') ? 'text/html' : f.endsWith('.png') ? 'image/png' : 'application/javascript' }) }
    return r.abort()
  });
  await p.goto('http://local/index.html'); await p.waitForFunction(() => window.ready, null, { timeout: 180000 });
  const lab = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  for (const [name, v] of Object.entries(views)) {
    const img = await p.evaluate(v => window.shot(v), v.shot);
    const xy = await p.evaluate(pts => window.proj(pts), v.labels.map(l => l.at));
    const items = v.labels.map((l, i) => ({ ...l, x: xy[i][0] * W, y: xy[i][1] * H, side: v.autoside === false ? l.side : (xy[i][0] < 0.5 ? 'l' : 'r') }));
    // callouts on the side given by l.side ('l'|'r'), stacked in the order of their anchor height
    const place = side => { const g = items.filter(l => l.side === side).sort((a, b) => a.y - b.y);
      const top = 120, bot = H - 60, step = Math.max(62, (bot - top) / Math.max(1, g.length));
      g.forEach((l, k) => { l.ly = top + k * step + step / 2 - 20; l.lx = side === 'l' ? 28 : W - 28 - 330 }) };
    place('l'); place('r');
    const html = `<html><head><meta charset="utf-8"><style>
      body{margin:0;width:${W}px;height:${H}px;position:relative;font-family:'DejaVu Sans',sans-serif;background:#0d0e10}
      img{position:absolute;left:0;top:0;width:${W}px;height:${H}px}
      .c{position:absolute;width:330px;background:rgba(13,14,16,.86);border-left:3px solid #00959e;padding:5px 9px;box-sizing:border-box}
      .r{border-left:none;border-right:3px solid #00959e}
      .en{color:#fff;font-size:13.5px;font-weight:bold}.sp{color:#9aa0a6;font-size:11.5px;margin-top:1px}
      .he{color:#7fd6dc;font-size:13px;direction:rtl;text-align:right;margin-top:2px}
      h1{position:absolute;left:28px;top:18px;margin:0;color:#fff;font-size:24px;letter-spacing:.5px}
      h2{position:absolute;left:28px;top:52px;margin:0;color:#7fd6dc;font-size:17px;font-weight:normal;direction:rtl}
      .h2r{position:absolute;right:28px;top:22px;color:#918c8e;font-size:12px}
      .ft{position:absolute;left:0;bottom:0;color:#c9ccd1;font-size:12px;width:${W}px;box-sizing:border-box;padding:8px 28px;background:rgba(13,14,16,.92);border-top:1px solid #00959e}
      svg{position:absolute;left:0;top:0}</style></head><body>
      <img src="${img}"><svg width="${W}" height="${H}">${items.map(l => {
        const x0 = l.side === 'l' ? l.lx + 330 : l.lx, y0 = l.ly + 20;
        return `<polyline points="${x0},${y0} ${x0 + (l.side === 'l' ? 18 : -18)},${y0} ${l.x},${l.y}" fill="none" stroke="#00959e" stroke-width="1.4"/><circle cx="${l.x}" cy="${l.y}" r="3.2" fill="#fff" stroke="#00959e" stroke-width="1.5"/>`
      }).join('')}</svg>
      <h1>${v.title}</h1><h2>${v.title_he}</h2><div class="h2r">VEXAR S-43 · CAD v3 · 1:43</div>
      ${items.map(l => `<div class="c ${l.side === 'r' ? 'r' : ''}" style="left:${l.lx}px;top:${l.ly}px"><div class="en">${l.en}</div>${l.spec ? `<div class="sp">${l.spec}</div>` : ''}<div class="he">${l.he}</div></div>`).join('')}
      ${v.foot ? `<div class="ft">${v.foot}</div>` : ''}</body></html>`;
    await lab.setContent(html); await lab.waitForTimeout(150);
    await lab.screenshot({ path: path.join(OUT, name + '.png') }); console.log('ok', name);
  }
  console.log(errs); await b.close()
})();
