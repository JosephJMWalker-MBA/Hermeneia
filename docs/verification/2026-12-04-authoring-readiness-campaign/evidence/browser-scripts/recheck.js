const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  await p.goto('http://127.0.0.1:5304/', { waitUntil: 'networkidle' });
  const S='/tmp/claude-0/s/028746088145/scratchpad/shots/';
  await p.fill('input[placeholder="Name a new workspace"]', 'Mode Check');
  await p.click('text=Create & open');
  await p.waitForTimeout(4000);
  await p.screenshot({ path: S+'21b-pr275-create-open-result.png' });
  console.log('url', p.url());
  const t = await p.evaluate(() => document.body.innerText.slice(0, 600));
  console.log(t);
  await b.close();
})();
