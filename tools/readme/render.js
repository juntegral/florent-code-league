// Render SVGs to PNG for a visual check (screenshots are not committed).
// Usage: node tools/readme/render.js OUT_DIR file1.svg [file2.svg ...]
// Each SVG is shown in an <img> at 900 CSS px width, deviceScaleFactor 2,
// on a near-black page, the way a GitHub README shows it.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const [outDir, ...files] = process.argv.slice(2);
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 900, height: 600 }, deviceScaleFactor: 2 });
  for (const f of files) {
    const abs = path.resolve(f);
    const html = `<html><body style="margin:0;background:#0d1117">` +
      `<img id="i" src="file://${abs}" style="display:block;width:900px"></body></html>`;
    const tmp = path.join(outDir, '_render.html');
    fs.writeFileSync(tmp, html);
    await page.goto('file://' + tmp);
    await page.waitForFunction(() => document.getElementById('i').complete);
    const el = await page.$('#i');
    const out = path.join(outDir, path.basename(f, '.svg') + '.png');
    await el.screenshot({ path: out });
    console.log('wrote', out);
  }
  fs.unlinkSync(path.join(outDir, '_render.html'));
  await browser.close();
})();
