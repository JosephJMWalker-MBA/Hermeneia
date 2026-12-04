const { start, snap, text } = require('./lib');
const BASE = process.argv[2]; const PFX = process.argv[3] || 'main';
(async () => {
  const { browser, page, errors } = await start();
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Read', exact: true }).first().click().catch(e => console.log('no Read btn', e.message));
  await page.waitForTimeout(2500);
  await snap(page, `05-${PFX}-reader`);
  // select a sentence in the reader and see what appears
  const sel = await page.evaluate(() => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n; while ((n = walker.nextNode())) { if (n.textContent.includes('Every river is a record')) { const r = document.createRange(); r.setStart(n, n.textContent.indexOf('Every river')); r.setEnd(n, n.textContent.indexOf('Every river') + 40); const s = getSelection(); s.removeAllRanges(); s.addRange(r); const b = r.getBoundingClientRect(); return { x: b.left + 5, y: b.top + 5, w: b.width }; } }
    return null;
  });
  console.log('SELECTION TARGET', JSON.stringify(sel));
  if (sel) { await page.mouse.move(sel.x, sel.y); await page.mouse.down(); await page.mouse.move(sel.x + sel.w, sel.y); await page.mouse.up(); await page.waitForTimeout(1000); await snap(page, `06-${PFX}-reader-select-text`); }
  // try to type into the reader
  await page.keyboard.type('XYZ');
  const typed = await page.evaluate(() => document.body.innerText.includes('XYZ'));
  console.log('TYPING INTO READER CHANGED TEXT:', typed);
  // open authoring workstation
  const opened = await page.evaluate(() => { if (typeof _crOpenBottomWorkstation === 'function') { _crOpenBottomWorkstation('authoring'); return true; } return false; });
  console.log('AUTHORING FN', opened);
  await page.waitForTimeout(2500);
  console.log('AUTHORING STATUS:', await text(page, '#cr-authoring'));
  await snap(page, `07-${PFX}-authoring-panel`);
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
