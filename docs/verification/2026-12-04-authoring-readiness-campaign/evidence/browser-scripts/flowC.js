const { start, snap, text } = require('./lib');
const BASE = process.argv[2];
async function openAuthoring(page) {
  await page.goto(BASE, { waitUntil: 'networkidle' }); await page.waitForTimeout(1200);
  await page.getByRole('button', { name: 'Read', exact: true }).first().click(); await page.waitForTimeout(1500);
  await page.evaluate(() => _crOpenBottomWorkstation('authoring')); await page.waitForTimeout(2500);
}
async function selectUnit(page, startsWith) {
  await page.locator('button.cr-authoring-unit', { hasText: startsWith }).first().click(); await page.waitForTimeout(1500);
}
async function propose(page, newText, why) {
  await page.fill('#cr-authoring-editor', newText);
  await page.fill('#cr-authoring-rationale', why);
  await page.getByRole('button', { name: 'Propose revision' }).click(); await page.waitForTimeout(4000);
}
async function approve(page, why) {
  const inp = page.locator('input[id^="cr-authoring-dr-"]').last();
  await inp.fill(why);
  await page.getByRole('button', { name: 'Approve revision' }).last().click(); await page.waitForTimeout(6000);
}
(async () => {
  const { browser, page, errors } = await start();
  await openAuthoring(page);
  const t0 = Date.now();
  await selectUnit(page, 'Every river is a record');
  await snap(page, '10-main-unit-selected');
  const orig = await page.inputValue('#cr-authoring-editor');
  await propose(page, orig.replace('Every river is a record', 'Every river is a long record'), 'Tighten the opening image');
  console.log('AFTER PROPOSE:', (await text(page, '#cr-authoring-detail')).slice(0, 900));
  await snap(page, '11-main-proposal-review');
  await approve(page, 'Author approves');
  console.log('AFTER APPROVE:', (await text(page, '#cr-authoring')).slice(0, 700));
  await snap(page, '12-main-after-approve');
  // proof
  const tp = Date.now();
  await page.getByRole('button', { name: /Generate 6×9 proof|Retry proof/ }).click();
  for (let i = 0; i < 90; i++) { await page.waitForTimeout(2000); const p = await text(page, '#cr-authoring-proof'); if (/open PDF|failed|not updated|refus/i.test(p)) break; }
  console.log('PROOF SECONDS', Math.round((Date.now() - tp) / 1000));
  console.log('PROOF PANEL:', await text(page, '#cr-authoring-proof'));
  await page.locator('#cr-authoring-proof').scrollIntoViewIfNeeded().catch(() => {});
  await snap(page, '13-main-proof-panel');
  // second edit on the same (successor) unit
  await selectUnit(page, 'Every river is a long record');
  const cur = await page.inputValue('#cr-authoring-editor');
  await propose(page, cur.replace('carrying evidence of hills', 'carrying quiet evidence of hills'), 'Second pass on the same paragraph');
  await approve(page, 'Approve second edit');
  console.log('VERSION LABEL AFTER 2nd:', await text(page, '#cr-authoring-version'));
  // whole-unit erasure attempt
  await selectUnit(page, 'The author hopes this account');
  await propose(page, '', 'Try deleting the paragraph');
  console.log('ERASURE ATTEMPT:', (await text(page, '#cr-authoring-detail')).slice(0, 500));
  await snap(page, '14-main-erasure-refused');
  // heading edit attempt
  await selectUnit(page, 'The Middle Reach');
  await propose(page, 'The Middle Distance', 'Rename chapter');
  console.log('HEADING EDIT ATTEMPT:', (await text(page, '#cr-authoring-detail')).slice(0, 600));
  await snap(page, '15-main-heading-edit');
  // paragraph split attempt (newline)
  await selectUnit(page, 'In the middle reach the river slows');
  const mid = await page.inputValue('#cr-authoring-editor');
  await propose(page, mid.replace('. It cuts', '.\n\nIt cuts'), 'Split the paragraph');
  console.log('SPLIT ATTEMPT:', (await text(page, '#cr-authoring-detail')).slice(0, 600));
  await snap(page, '16-main-split-attempt');
  console.log('TOTAL s', Math.round((Date.now() - t0) / 1000));
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
