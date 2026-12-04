const { chromium } = require('playwright');
const { snap, text } = require('./lib');
const BASE = process.argv[2];
const S = '/tmp/claude-0/s/028746088145/scratchpad/';
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, acceptDownloads: true });
  const page = await ctx.newPage();
  page.on('dialog', async d => { console.log('DIALOG(accepted):', d.message().slice(0, 120)); await d.accept(); });
  await page.goto(BASE + 'editor', { waitUntil: 'networkidle' }); await page.waitForTimeout(2500);
  await page.setInputFiles('#writer-file', S + 'fixture/river.md'); await page.waitForTimeout(3500);
  const fr = page.frameLocator('#writer-frame').locator('body');
  const imported = await fr.innerHTML();
  console.log('NON-ASCII PRESERVED:', ['—', 'Naïve', 'café', 'Ελληνικά', 'ποταμός'].map(s => s + '=' + imported.includes(s)).join(' '));
  console.log('STRUCTURE:', JSON.stringify(await fr.evaluate(b => ({ h1: b.querySelectorAll('h1').length, h2: b.querySelectorAll('h2').length, blockquote: b.querySelectorAll('blockquote').length, li: b.querySelectorAll('li').length, em: b.querySelectorAll('em,i').length }))));
  console.log('OUTLINE:', await text(page, '#writer-outline'));
  await snap(page, '25-pr275-markdown-imported');
  await page.click('#writer-save'); await page.waitForTimeout(2500);
  console.log('SAVE', await text(page, '#writer-save-status'));
  await page.reload({ waitUntil: 'networkidle' }); await page.waitForTimeout(3000);
  await snap(page, '26-pr275-css-persisted-after-reload');
  console.log('CSS PERSISTED (h2 color):', await page.frameLocator('#writer-frame').locator('h2').first().evaluate(e => getComputedStyle(e).color).catch(e => 'n/a ' + e.message));
  // history recovery
  console.log('HISTORY:', await text(page, '#writer-history'));
  await page.locator('#writer-history button').last().click().catch(e => console.log('history click fail', e.message.slice(0, 100)));
  await page.waitForTimeout(2000);
  console.log('AFTER LOADING OLDEST VERSION:', (await page.frameLocator('#writer-frame').locator('body').innerText()).slice(0, 160).replace(/\n+/g, ' / '));
  console.log('STATUS:', await text(page, '#writer-save-status'));
  await snap(page, '28-pr275-history-preview');
  // export
  const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 10000 }).catch(() => null), page.click('#writer-export')]);
  if (dl) { const p = S + 'shots/export.html'; await dl.saveAs(p); console.log('EXPORT saved', dl.suggestedFilename()); } else console.log('NO DOWNLOAD EVENT; url', page.url());
  await browser.close();
})();
