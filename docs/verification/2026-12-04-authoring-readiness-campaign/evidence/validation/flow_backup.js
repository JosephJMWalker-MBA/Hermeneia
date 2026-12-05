// Backup and restore through the workbench's own Export / Import, as an author would.
// Usage: node flow_backup.js SOURCE_URL FRESH_URL SHOTS_DIR
// SOURCE_URL serves the workspace holding the attached work; FRESH_URL serves an empty
// managed workspace. The bundle is downloaded from one and restored into the other, then
// the Authoring panel, the proof bytes and the work projection are compared.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const [SOURCE, FRESH, SHOTS] = process.argv.slice(2);

async function workbench(browser, base) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1400 }, deviceScaleFactor: 2, acceptDownloads: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR ' + e.message.slice(0, 300)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
  await page.goto(base, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  return { page, errors };
}

async function openAuthoring(page) {
  await page.evaluate(() => _crOpenBottomWorkstation('authoring'));
  // Capture only: raise the fixed 360px drawer so the whole panel fits in one image.
  await page.addStyleTag({ content: '.cr-bottom-workstation { height: 1300px !important; max-height: none !important; } .cr-bottom-collapse-handle { display: none !important; }' });
  await page.waitForFunction(() => /readiness/i.test(document.querySelector('#cr-authoring-proof')?.innerText || ''), null, { timeout: 120000 });
  await page.waitForFunction(() => !document.querySelector('#cr-authoring')?.hasAttribute('aria-busy'), null, { timeout: 120000 });
  await page.waitForTimeout(400);
}

async function work(page) {
  return page.evaluate(async () => (await fetch('/api/authoring/work')).json());
}

async function proofBytes(page, id) {
  return page.evaluate(async (pid) => {
    const r = await fetch(`/api/authoring/proofs/${pid}/pdf`);
    const b = new Uint8Array(await r.arrayBuffer());
    return { status: r.status, bytes: Array.from(b) };
  }, id);
}

(async () => {
  const browser = await chromium.launch();
  const report = {};

  // 1. Export from the source workspace via Workspace ▾ → Export workspace.
  const src = await workbench(browser, SOURCE);
  await src.page.click('#workspace-menu-btn');
  const [download] = await Promise.all([
    src.page.waitForEvent('download', { timeout: 180000 }),
    src.page.click('button.workspace-drawer-export:has-text("Export workspace")'),
  ]);
  const zip = path.join(SHOTS, 'validation-backup.zip');
  await download.saveAs(zip);
  report.downloaded = download.suggestedFilename();
  const before = await work(src.page);

  // 2. Import into the fresh workspace via Workspace ▾ → Import workspace: preview first.
  const dst = await workbench(browser, FRESH);
  await dst.page.click('#workspace-menu-btn');
  await dst.page.click('button.workspace-drawer-export:has-text("Import workspace")');
  await dst.page.setInputFiles('#ws-import-file', zip);
  await dst.page.waitForFunction(() => !document.getElementById('ws-import-confirm')?.disabled
    || /ws-import-warn/.test(document.getElementById('ws-import-body')?.innerHTML || ''), null, { timeout: 120000 });
  report.preview_text = await dst.page.locator('#ws-import-body').innerText();
  await dst.page.locator('#ws-import-overlay').screenshot({ path: path.join(SHOTS, 'v-06-import-preview-shows-manuscript.png') });

  // 3. Restore, then open the restored work.
  await Promise.all([
    dst.page.waitForEvent('load', { timeout: 180000 }),
    dst.page.click('#ws-import-confirm'),
  ]);
  await dst.page.waitForTimeout(1500);
  await openAuthoring(dst.page);
  await dst.page.locator('#cr-authoring').screenshot({ path: path.join(SHOTS, 'v-07-restored-work-and-proof.png') });
  const after = await work(dst.page);

  for (const key of ['current_version_ref', 'current_version_label', 'versions', 'units', 'proposals', 'outcomes', 'proof_state', 'readiness']) {
    report[`${key}_equal`] = JSON.stringify(before[key]) === JSON.stringify(after[key]);
  }
  const pid = before.proof_state && before.proof_state.proof_id;
  const a = await proofBytes(src.page, pid);
  const b = await proofBytes(dst.page, pid);
  report.current_proof = { id: pid, label: before.proof_state.proof_version_label, source_status: a.status, restored_status: b.status,
    bytes: a.bytes.length, byte_identical: a.status === 200 && b.status === 200 && Buffer.from(a.bytes).equals(Buffer.from(b.bytes)) };
  report.errors = { source: src.errors, restored: dst.errors };
  console.log(JSON.stringify(report, null, 1));
  await browser.close();
})();
