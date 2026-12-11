const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const dir = process.argv[2], fps = 30, dur = 30;
  fs.mkdirSync(dir, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const lang = process.argv[3] || 'en';
  await p.goto('file://' + path.resolve('index.html') + '?lang=' + lang);
  await p.evaluate(() => document.fonts.ready);
  const only = process.argv[4] ? process.argv[4].split(',').map(Number) : null;
  for (let f = 0; f < fps * dur; f++) {
    const t = f / fps;
    if (only && !only.includes(Math.round(t * 10) / 10)) continue;
    await p.evaluate(t => window.render(t), t);
    await p.screenshot({ path: path.join(dir, `f${String(f).padStart(4, '0')}.png`) });
  }
  await b.close();
})();
