// Synthetic validation manuscript, browser evidence: every content class attached and
// editable, an unprintable edit refused before approval, a right-to-left edit proofed.
// Usage: node flow_validation.js BASE_URL SHOTS_DIR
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
  await shot(page, 'v-01-validation-manuscript-attached');
  await select(page, 'On the last crate');
  await propose(page, 'On the last crate someone had stamped \u6f6e\u6c50\u8868, the word for tide.',
    'Name the tide table.');
  await page.locator('.cr-authoring-proposal details').last().evaluate(d => { d.open = true; }).catch(() => {});
  await shot(page, 'v-02-unprintable-character-refused');
  await select(page, 'The ferryman');
  await propose(page, 'The ferryman wrote his name as \u05d3\u05d5\u05d3 \u05d1\u05df \u05d9\u05e9\u05d9 and the harbour as \u0645\u064a\u0646\u0627\u0621.',
    'Give the full name.');
  await approveLatest(page, 'Accepted: the full name is attested.');
  await shot(page, 'v-03-right-to-left-edit-accepted-and-proofed');
  await select(page, 'The surveyor');
  await propose(page, 'The surveyor\u2019s notebook \u2014 water-stained, dog-eared \u2014 listed caf\u00e9, na\u00efvet\u00e9 and \u00c5ngstr\u00f6m among its marginalia.',
    'Prefer the noun.');
  await approveLatest(page, 'Accepted.');
  await shot(page, 'v-04-accented-edit-accepted-and-proofed');
  console.log('ERRORS', JSON.stringify(errors));
  await browser.close();
})();
