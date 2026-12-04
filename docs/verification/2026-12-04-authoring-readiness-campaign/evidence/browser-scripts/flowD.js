const { start, snap, text } = require('./lib');
const BASE = process.argv[2];
(async () => {
  const { browser, page, errors, ctx } = await start();
  await page.goto(BASE, { waitUntil: 'networkidle' }); await page.waitForTimeout(1200);
  await page.getByRole('button', { name: 'Read', exact: true }).first().click(); await page.waitForTimeout(1500);
  await page.evaluate(() => _crOpenBottomWorkstation('authoring')); await page.waitForTimeout(2500);
  await page.locator('button.cr-authoring-unit', { hasText: 'Every river is a record' }).first().click(); await page.waitForTimeout(1200);
  const orig = await page.inputValue('#cr-authoring-editor');
  await page.fill('#cr-authoring-editor', orig.replace('Every river is a record', 'Every river is a long record'));
  await page.fill('#cr-authoring-rationale', 'Tighten the opening image');
  await page.getByRole('button', { name: 'Propose revision' }).click(); await page.waitForTimeout(3500);
  await page.locator('input[id^="cr-authoring-dr-"]').last().fill('Author approves');
  await page.getByRole('button', { name: 'Approve revision' }).last().click(); await page.waitForTimeout(5000);
  const tp = Date.now();
  await page.getByRole('button', { name: /Generate 6×9 proof|Retry proof/ }).click();
  for (let i = 0; i < 90; i++) { await page.waitForTimeout(2000); const p = await text(page, '#cr-authoring-proof'); if (/open PDF|not updated|refus/i.test(p)) break; }
  console.log('PROOF SECONDS', Math.round((Date.now() - tp) / 1000));
  console.log('PROOF PANEL:', await text(page, '#cr-authoring-proof'));
  await page.locator('#cr-authoring-proof').scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(500);
  await snap(page, '17-main-proof-verified-nofurniture');
  const href = await page.locator('#cr-authoring-proof a', { hasText: 'open PDF' }).first().getAttribute('href').catch(() => null);
  console.log('PDF HREF', href);
  const openUnit = page.getByRole('button', { name: 'Open unit' }).first();
  if (await openUnit.count()) { await openUnit.click(); await page.waitForTimeout(1500); await snap(page, '18-main-open-unit-from-proof'); console.log('AFTER OPEN UNIT:', (await text(page, '#cr-authoring-detail')).slice(0, 300)); }
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
