const { start, snap, text } = require('./lib');
const BASE = process.argv[2];
(async () => {
  const { browser, page, errors } = await start();
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Read', exact: true }).first().click();
  await page.waitForTimeout(2000);
  await page.evaluate(() => _crOpenBottomWorkstation('authoring'));
  await page.waitForTimeout(2000);
  await snap(page, '08-main-authoring-configured');
  const t0 = Date.now();
  await page.getByRole('button', { name: 'Prepare current primary source for authoring' }).click();
  for (let i = 0; i < 120; i++) {
    await page.waitForTimeout(2000);
    const st = await text(page, '#cr-authoring');
    if (i % 5 === 0) console.log('t+' + Math.round((Date.now() - t0) / 1000) + 's', st.slice(0, 300));
    if (/refus|failed|error|Units|unit/i.test(st) && !/Preparing|in progress|running/i.test(st)) break;
  }
  console.log('PREP ELAPSED s', Math.round((Date.now() - t0) / 1000));
  console.log('AUTHORING AFTER PREPARE:', await text(page, '#cr-authoring'));
  await snap(page, '09-main-after-prepare');
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
