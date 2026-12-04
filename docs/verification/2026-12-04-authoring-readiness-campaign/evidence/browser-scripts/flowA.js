const { start, snap, text } = require('./lib');
const BASE = process.argv[2];
(async () => {
  const { browser, page, errors } = await start();
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Create workspace' }).first().click();
  await page.waitForTimeout(3000);
  await snap(page, '02-main-after-create-workspace');
  await page.getByText('Upload your own PDF').first().click();
  await page.waitForTimeout(1500);
  await snap(page, '03-main-upload-screen');
  await page.setInputFiles('#ob-file-input', '/tmp/claude-0/s/028746088145/scratchpad/fixture/river.pdf');
  for (let i = 0; i < 60; i++) { await page.waitForTimeout(2000); const t = await text(page, '#ob-upload-status'); if (/✓|✗|observations|Open|Read/i.test(t) && !/Compiling corpus/.test(t)) break; }
  console.log('UPLOAD STATUS:', await text(page, '#ob-upload-status'));
  await snap(page, '04-main-after-upload');
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
