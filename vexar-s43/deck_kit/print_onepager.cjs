// prints the one-page HTML of make_onepager.py to PDF and PNG; fails when a text leaves its block or the page
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), d = process.argv[2]; let bad = 0;
  for (const l of ['he', 'en']) {
    const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 2.5 }), f = `${d}/VEXAR_onepager_${l}`;
    await p.goto('file://' + f + '.html'); await p.evaluate(() => document.fonts.ready);
    const o = await p.evaluate(() => { const r = q => document.querySelector(q).getBoundingClientRect(), out = [];
      for (const [a, c] of [['.stats', '.mid'], ['.mid', '.track'], ['.track', '.low'], ['.low', '.bar'], ['.bar', '.foot']]) if (r(a).bottom > r(c).top) out.push(`${a} over ${c} by ${(r(a).bottom - r(c).top).toFixed(1)}`);
      if (r('.foot').bottom > 1123) out.push('.foot leaves the page'); for (const e of document.querySelectorAll('.n,.cta,.ct')) if (e.scrollWidth > e.clientWidth + 1) out.push('wide: ' + e.textContent);
      return { out, gaps: [r('.mid').bottom, r('.low').top, r('.low').bottom, r('.bar').top].map(Math.round) } });
    console.log(l, JSON.stringify(o)); bad += o.out.length;
    await p.screenshot({ path: f + '.png' }); await p.pdf({ path: f + '.pdf', width: '210mm', height: '297mm', printBackground: true }); await p.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
