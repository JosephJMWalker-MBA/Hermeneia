const { chromium } = require('playwright');
const SHOTS = '/tmp/claude-0/s/028746088145/scratchpad/shots/';
async function start(opts = {}) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: opts.viewport || { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + e.message.slice(0, 300)));
  page.on('dialog', async d => { console.log('DIALOG', d.type(), d.message().slice(0, 300)); await d.dismiss(); });
  return { browser, ctx, page, errors };
}
async function snap(page, name, note) {
  await page.screenshot({ path: SHOTS + name + '.png' });
  const info = await page.evaluate(() => {
    const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.bottom > 0 && r.top < innerHeight; };
    const buttons = [...document.querySelectorAll('button,a,[role=button]')].filter(vis).map(e => (e.innerText || e.title || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50)).filter(Boolean);
    return { url: location.href, buttons: [...new Set(buttons)].slice(0, 60) };
  });
  console.log('### ' + name + (note ? ' — ' + note : ''), JSON.stringify(info));
}
async function text(page, sel) { try { return (await page.locator(sel).first().innerText({ timeout: 3000 })).replace(/\s+/g, ' ').slice(0, 1500); } catch (e) { return '<none: ' + sel + '>'; } }
module.exports = { start, snap, text, SHOTS };
