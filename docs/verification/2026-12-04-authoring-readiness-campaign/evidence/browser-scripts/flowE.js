const { start, snap, text } = require('./lib');
const BASE = process.argv[2];
(async () => {
  const { browser, page, errors, ctx } = await start();
  await page.goto(BASE, { waitUntil: 'networkidle' }); await page.waitForTimeout(1500);
  /*create skipped: already created*/

  await page.waitForTimeout(6000);
  await snap(page, '21-pr275-after-create');
  await page.goto(BASE + 'editor', { waitUntil: 'networkidle' });

  await page.waitForTimeout(6000);
  await snap(page, '22-pr275-editor-empty');
  const frame = page.frameLocator('#writer-frame');
  const body = frame.locator('body');
  await body.click();
  await page.keyboard.type('Chapter One');
  await page.keyboard.press('Enter');
  await page.keyboard.type('The first sentence of a new book. ');
  await page.keyboard.press('Control+b'); await page.keyboard.type('This part is bold.'); await page.keyboard.press('Control+b');
  await page.keyboard.press('Enter');
  await page.keyboard.type('A second paragraph follows.');
  // make first line a heading via block selector
  await body.locator(':scope > *').first().click().catch(()=>{});
  const blockOpts = await page.locator('#writer-block option').allTextContents().catch(() => []);
  console.log('BLOCK OPTIONS', JSON.stringify(blockOpts));
  try { await page.selectOption('#writer-block', { index: 1 }); } catch (e) { console.log('block select failed', e.message); }
  await page.waitForTimeout(500);
  await snap(page, '23-pr275-editor-typed');
  await page.click('#writer-save'); await page.waitForTimeout(2500);
  console.log('SAVE STATUS', await text(page, '#writer-save-status'));
  const htmlBefore = await frame.locator('body').innerHTML();
  await page.reload({ waitUntil: 'networkidle' }); await page.waitForTimeout(3000);
  const htmlAfter = await page.frameLocator('#writer-frame').locator('body').innerHTML();
  console.log('RELOAD PRESERVED', htmlBefore === htmlAfter, '\nHTML:', htmlAfter.slice(0, 400));
  await snap(page, '24-pr275-after-reload');
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
