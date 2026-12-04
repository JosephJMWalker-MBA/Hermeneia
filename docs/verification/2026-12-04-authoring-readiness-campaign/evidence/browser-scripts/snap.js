// usage: node snap.js URL OUT.png [waitMs]
const { chromium } = require('playwright');
(async () => {
  const [url, out, waitMs] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + e.message));
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(Number(waitMs || 1500));
  await page.screenshot({ path: out });
  const info = await page.evaluate(() => {
    const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
    const heads = [...document.querySelectorAll('h1,h2,h3')].filter(vis).map(e => e.tagName + ': ' + e.innerText.trim().slice(0, 80));
    const buttons = [...document.querySelectorAll('button,a')].filter(vis).map(e => (e.innerText || e.title || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40)).filter(Boolean);
    return { title: document.title, url: location.href, heads: heads.slice(0, 30), buttons: [...new Set(buttons)].slice(0, 80) };
  });
  console.log(JSON.stringify({ ...info, errors }, null, 1));
  await browser.close();
})();
