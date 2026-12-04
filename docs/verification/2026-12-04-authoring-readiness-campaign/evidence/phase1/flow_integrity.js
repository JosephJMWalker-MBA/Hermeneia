// Phase 1 browser evidence: readiness, refusal before approval, promotion with proof,
// restoration, and (with STEP=reattest / failure / retry) the recovery paths.
// Usage: node flow_integrity.js BASE_URL SHOTS_DIR STEP
// Capture note: the bottom workstation is a fixed 360px drawer. To show the whole
// Authoring panel in one image, this script raises that drawer's height in the
// test browser only. The application's layout is unchanged.
const { chromium } = require('playwright');
const [BASE, SHOTS, STEP] = process.argv.slice(2);

async function open() {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1400 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR ' + e.message.slice(0, 300)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  await page.evaluate(() => _crOpenBottomWorkstation('authoring'));
  await page.addStyleTag({ content: '.cr-bottom-workstation { height: 1300px !important; max-height: none !important; } .cr-bottom-collapse-handle { display: none !important; }' });
  await page.waitForFunction(() => /readiness/i.test(document.querySelector('#cr-authoring-proof')?.innerText || '')
    || /verified again|re-verify/i.test(document.querySelector('#cr-authoring')?.innerText || ''), null, { timeout: 60000 });
  return { browser, page, errors };
}

// Every write ends with a reload; the panel is aria-busy until it has rendered.
async function settled(page) {
  await page.waitForFunction(() => !document.querySelector('#cr-authoring')?.hasAttribute('aria-busy'), null, { timeout: 180000 });
  await page.waitForTimeout(300);
}

async function shot(page, name) {
  await settled(page);
  const panel = page.locator('#cr-authoring');
  await panel.screenshot({ path: `${SHOTS}/${name}.png` }).catch(async () => page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true }));
  const summary = await page.evaluate(() => ({
    status: document.querySelector('#cr-authoring-status')?.innerText.replace(/\s+/g, ' ').slice(0, 600),
    readiness: [...document.querySelectorAll('[data-readiness]')].map(li => li.innerText.replace(/\s+/g, ' ').slice(0, 300)),
    versions: [...document.querySelectorAll('.cr-authoring-versions li')].map(li => li.className + ':' + li.innerText.split('\n')[0]),
  }));
  console.log('### ' + name, JSON.stringify(summary));
}

async function select(page, prefix) {
  await settled(page);
  await page.locator('.cr-authoring-unit', { hasText: prefix }).first().click();
  await page.waitForTimeout(300);
}

async function propose(page, text, rationale) {
  await page.fill('#cr-authoring-editor', text);
  await page.fill('#cr-authoring-rationale', rationale);
  await page.getByRole('button', { name: 'Propose revision' }).click();
  await settled(page);
}

async function approveLatest(page, rationale) {
  const input = page.locator('input[id^="cr-authoring-dr-"]').last();
  await input.fill(rationale);
  await page.locator('.cr-authoring-proposal').last().getByRole('button', { name: 'Approve revision' }).click();
  await settled(page);
}

(async () => {
  const { browser, page, errors } = await open();
  if (STEP === 'main') {
    await shot(page, 'p1-01-fresh-readiness');
    await select(page, 'Chapter One');
    await propose(page, 'Chapter the First', 'Try a grander chapter title.');
    await page.locator('.cr-authoring-proposal details').last().evaluate(d => { d.open = true; }).catch(() => {});
    await shot(page, 'p1-02-contents-heading-refused');
    await select(page, 'The river');
    await propose(page, 'The river kept\n\nits own counsel.', 'Split for emphasis.');
    await shot(page, 'p1-03-paragraph-break-refused');
    await select(page, 'The river');
    await propose(page, 'The estuary kept its own counsel.', 'Name the place precisely.');
    await approveLatest(page, 'Accepted: more precise.');
    await shot(page, 'p1-04-accepted-and-proofed');
    await select(page, 'Evening');
    await propose(page, 'Night came slowly to the delta.', 'Darker tone.');
    await approveLatest(page, 'Accepted for now.');
    await shot(page, 'p1-05-second-version');
    const restore = page.locator('.cr-authoring-versions li[data-version="N+1"] details');
    await restore.evaluate(d => { d.open = true; });
    await restore.locator('input').fill('The darker tone does not fit; return to N+1.');
    await restore.getByRole('button').click();
    await page.waitForFunction(() => /restored/i.test(document.querySelector('#cr-authoring-status')?.innerText || ''), null, { timeout: 120000 });
    await page.waitForTimeout(500);
    await shot(page, 'p1-06-restored-earlier-version');
  } else if (STEP === 'failure') {
    await select(page, 'Morning');
    await propose(page, 'Morning found the boats long gone.', 'Change the ending.');
    await approveLatest(page, 'Approve; the typesetter is broken in this run.');
    await page.locator('#cr-authoring details').last().evaluate(d => { d.open = true; }).catch(() => {});
    await shot(page, 'p1-10-candidate-proof-failed-head-kept');
  } else if (STEP === 'retry') {
    // Typesetter restored: the same approved decision is retried, not re-approved.
    await select(page, 'Morning');
    await page.getByRole('button', { name: 'Retry request' }).last().click();
    await settled(page);
    await shot(page, 'p1-11-retry-accepted-with-proof');
  } else if (STEP === 'reattest') {
    await shot(page, 'p1-08-changed-compositor-blocked');
    await page.fill('#cr-authoring-reattest-rationale', 'Compositor upgraded; confirm it reproduces every version.');
    await page.getByRole('button', { name: 'Re-verify with installed Compositor' }).click();
    await page.waitForFunction(() => /re-verified|Not re-verified/i.test(document.querySelector('#cr-authoring-status')?.innerText || ''), null, { timeout: 180000 });
    await page.waitForTimeout(800);
    await shot(page, 'p1-09-reverified');
  }
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
