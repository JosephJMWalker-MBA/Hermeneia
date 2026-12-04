const { start, snap, text } = require('./lib');
const BASE = process.argv[2];
const S = '/tmp/claude-0/s/028746088145/scratchpad/';
(async () => {
  const { browser, page, errors, ctx } = await start();
  await page.goto(BASE + 'editor', { waitUntil: 'networkidle' }); await page.waitForTimeout(2500);
  // Markdown import
  await page.setInputFiles('#writer-file', S + 'fixture/river.md'); await page.waitForTimeout(3000);
  const fr = page.frameLocator('#writer-frame').locator('body');
  const imported = await fr.innerHTML();
  console.log('IMPORTED HTML:', imported.slice(0, 900));
  console.log('NON-ASCII PRESERVED:', ['—', 'Naïve', 'café', 'Ελληνικά', 'ποταμός'].map(s => s + '=' + imported.includes(s)).join(' '));
  console.log('STRUCTURE:', JSON.stringify(await fr.evaluate(b => ({ h1: b.querySelectorAll('h1').length, h2: b.querySelectorAll('h2').length, blockquote: b.querySelectorAll('blockquote').length, li: b.querySelectorAll('li').length, em: b.querySelectorAll('em,i').length }))));
  await snap(page, '25-pr275-markdown-imported');
  console.log('SAVE STATUS AFTER IMPORT', await text(page, '#writer-save-status'));
  // CSS
  await page.click('#writer-styles-toggle'); await page.waitForTimeout(800);
  await page.fill('#writer-css', 'body { background:#fbf7ee; color:#222; font-family: Georgia, serif; } h1,h2 { color:#7a2e12; font-variant: small-caps; } blockquote { border-left: 4px solid #7a2e12; padding-left: 1em; font-style: italic; }');
  await page.waitForTimeout(1500);
  await snap(page, '26-pr275-document-css');
  const chrome = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  console.log('APP CHROME BG (should be unchanged dark):', chrome);
  await page.click('#writer-styles-close').catch(() => {});
  await page.click('#writer-save'); await page.waitForTimeout(2500);
  console.log('SAVE STATUS', await text(page, '#writer-save-status'));
  // second tab conflict
  const page2 = await ctx.newPage();
  await page2.goto(BASE + 'editor', { waitUntil: 'networkidle' }); await page2.waitForTimeout(2500);
  const b2 = page2.frameLocator('#writer-frame').locator('body'); await b2.click(); await page2.keyboard.press('Control+End'); await page2.keyboard.type(' Tab two edit.');
  await page2.click('#writer-save'); await page2.waitForTimeout(2500);
  console.log('TAB2 SAVE', await text(page2, '#writer-save-status'));
  await fr.click(); await page.keyboard.press('Control+End'); await page.keyboard.type(' Tab one stale edit.');
  await page.click('#writer-save'); await page.waitForTimeout(2500);
  console.log('TAB1 STALE SAVE STATUS', await text(page, '#writer-save-status'), '| WARNING:', await text(page, '#writer-warning'));
  console.log('TAB1 KEEPS LOCAL EDIT:', (await fr.innerText()).includes('Tab one stale edit'));
  await snap(page, '27-pr275-stale-conflict');
  // history recovery
  console.log('HISTORY:', await text(page, '#writer-history'));
  await page.locator('#writer-history button, #writer-history a, #writer-history li').last().click().catch(e => console.log('history click fail', e.message));
  await page.waitForTimeout(2000);
  console.log('AFTER LOADING OLDEST VERSION:', (await fr.innerText()).slice(0, 200));
  await snap(page, '28-pr275-history-preview');
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
