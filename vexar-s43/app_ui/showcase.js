// Screens of showcase.html as transparent PNGs.   node showcase.js <out dir>      (Playwright; pictures from deck_kit/images/app)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), out = path.resolve(process.argv[2]), tmp = path.join(__dirname, '_showcase_tmp.html');
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(tmp, fs.readFileSync(path.join(__dirname, 'showcase.html'), 'utf8').replace('pts=TRACK', 'pts=' + JSON.stringify(JSON.parse(fs.readFileSync(path.join(__dirname, '../track/summit2/centreline.json'))).pts.filter((_, i) => i % 3 == 0))));
(async () => {
  const b = await chromium.launch(), errs = [];
  try {
    await Promise.all(['en', 'he'].flatMap(l => [['drive', 's=drive'], ['drive_ad', 's=drive&ad=1&bg=fpve.jpg'], ['home', 's=home'], ['live', 's=live'], ['quali', 's=quali'], ['win', 's=win']].map(async ([n, a]) => {
      const g = await b.newPage({ deviceScaleFactor: n[0] == 'd' ? 2.4 : 2, viewport: { width: 920, height: 880 } });
      g.on('console', m => errs.push(n + ' ' + m.text())); g.on('pageerror', e => errs.push(n + ' ' + e)); g.on('requestfailed', r => errs.push(n + ' missing ' + r.url()));
      await g.goto(`file://${tmp}?${a}&lang=${l}`); await g.evaluate(() => document.fonts.ready); await g.waitForTimeout(250);
      await g.locator('body').screenshot({ path: path.join(out, `${n}_${l}.png`), omitBackground: true });
    })));
  } finally { await b.close(); fs.unlinkSync(tmp); console.log('errors:', errs); }
})();
