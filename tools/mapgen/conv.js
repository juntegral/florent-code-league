const { chromium } = require('playwright'); const path=require('path');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({acceptDownloads:true}); const p = await ctx.newPage();
  p.on('dialog', async d => { console.log('DIALOG', d.message().slice(0,200)); await d.dismiss(); });
  await p.goto('http://127.0.0.1:8765/map-editor.html'); await p.waitForTimeout(2000);
  for (const name of process.argv.slice(2)) {
    await p.setInputFiles('input[type=file]', path.resolve(name+'.png')); await p.waitForTimeout(1200);
    const btn = p.getByRole('button', {name: /Export Map \(\.map26\)/});
    console.log(name, 'export enabled', await btn.isEnabled());
    const [dl] = await Promise.all([p.waitForEvent('download', {timeout:10000}), btn.click()]);
    await dl.saveAs(path.resolve(name+'.map26')); console.log('saved', name, dl.suggestedFilename());
  }
  await b.close();
})();
