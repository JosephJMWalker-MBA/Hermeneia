# Authoring and publication readiness campaign — continuation ledger

Status: **active** · Opened 2026-12-04 · Development window through 2026-12-08

This ledger is the durable hand-off for the campaign. A new session should be
able to resume from here without repeating the Phase 0 investigation. Update it
at the end of every slice. Keep it factual and dated; do not delete history,
append to it.

---

## 1. How to resume

1. Read this ledger, then `phase-0-report/index.html` (open it in a browser;
   images are relative).
2. Repositories and branches:
   - Hermeneia: work on `claude/great-faraday-dre11k` (session-authorized).
   - Publication Compositor: work on `claude/editorial-proof-integrity`
     (owner-authorized 2026-12-04).
   - Do not push elsewhere, open PRs, merge or deploy without an explicit owner
     request.
3. Rebuild the toolchain with `evidence/setup-scratch-env.sh` (Typst 0.15.1,
   Liberation Serif + FreeSerif, editable installs of both repositories).
4. Run Hermeneia's Compositor-backed tests with the exports that script prints.
   Without `HERMENEIA_COMPOSITOR_PYTHON` those tests are skipped, not passed.

## 2. Standing constraints (from the owner's briefs)

- Compositor retains canonical publication authority. Hermeneia owns reading,
  author interaction, investigations, editorial approval and references.
- Working drafts stay distinct from ratified publication editions.
- No second competing editor; no shared database ownership; no new service
  boundary; no repository consolidation.
- No unreviewed AI-generated prose may enter canonical manuscript content.
- Never retrieve, commit or modify the private Ecology manuscript without
  explicit authorization. Use original synthetic manuscripts for engineering.
- Workspace exports must never claim completeness while omitting durable
  content. Test restore, not only export.
- Escalate: architectural authority changes, destructive migrations,
  production deployment, private manuscript access, irreversible publication
  transitions.
- Investigate the six baseline test failures separately; do not alter
  unrelated tests to manufacture a clean baseline.

## 3. Owner decisions (2026-12-04 Phase 0 disposition)

| ID | Decision |
|---|---|
| Phase 0 | Reconciliation accepted. |
| D-1 Publication integrity | Approved: first slice. Address (1) unbound `bundle` masking refusals, (2) generated-layout plans for folios/running headers/TOC locators, (3) approval of edits that later become unproofable, (4) readiness misrepresentation, (5) topology changes through text replacement, (6) recovery from failed publication transitions. Invariant: *a failed publication transition must not invalidate the last known-good canonical publication state.* Readiness must distinguish write / submit editorial changes / generate proof. |
| D-2 Unified authoring | PR #275's document-first interface is the preferred direction; PR #275 itself is **not** approved for merge. Ordinary saves must **not** become editorial proposals. Distinguish: working manuscript state; historical working revisions; AI-assisted editorial proposals; author-initiated publication candidates; ratified canonical publication state — logical distinctions, not new competing persistence systems. Revision inspection read-only unless the author restores or branches. The S1 drawer may become the editorial review surface. ADR proposal required before major editor integration. |
| D-3 Source-free manuscripts | Core requirement. Prepare the smallest coherent authored-root contract in Compositor (no manufactured PDF). |
| D-4 Ecology validation | Synthetic manuscripts and representative profiles only; real Ecology acceptance is separate and owner-controlled. |
| D-5 Preservation | Exports never claim completeness while excluding manuscript content, revisions or required publication artifacts; test backup *and* restore. |
| Campaign order | Phase 1 publication integrity and recovery → Phase 2 authoring-authority ADR and unified editor design → Phase 3 working-draft persistence, revision recovery, backup completeness → Phase 4 source-free manuscripts and chapter management → Phase 5 end-to-end acceptance. |

## 4. Phase status

| Phase | State | Notes |
|---|---|---|
| 0 Reconciliation | Done 2026-12-04 | Report: `phase-0-report/index.html`; private artifact copy exists for the owner. |
| 1 Publication integrity and recovery | Integrity slice done 2026-12-04; validation-manuscript slice done 2026-12-05; awaiting owner review | See §6. Next: Phase 2 ADR proposal (§6 "Recommended next slice"). |
| 2 Authoring ADR and editor design | Not started | Depends on Phase 1 recovery semantics. |
| 3 Working drafts, revision recovery, backup | Not started | PR #275 defects B-E, B-F, B-J, B-K feed this. |
| 4 Source-free manuscripts and chapters | Not started | Compositor authored-root contract. |
| 5 End-to-end acceptance | Not started | Synthetic book; owner runs Ecology separately. |

## 5. Phase 0 findings carried forward (IDs used everywhere)

- B-A Compositor `rebuild_proof` read an unbound `bundle`, masking every bundle refusal as `UnboundLocalError`.
- B-B `EditorialLocalJob` never built/passed generated-layout plans → any profile with folios, running headers or TOC locators refused (`GENERATED_LAYOUT_PLAN_REQUIRED`). Ecology's reading profile enables all three.
- B-C Proposal validation accepted edits the renderer later refused (navigation targets, generated-layout sources, section anchors, furniture sources). Overlay entries are cumulative, so a later text revert does not clear the refusal; one work per workspace means no fresh start.
- B-D A replacement containing a blank line stayed one unit but rendered as two paragraphs.
- B-E..B-K PR #275 defects (backup omits drafts while claiming completeness; preview writes a version; launch writes a Starter Workspace; Create & open skips mode; one test defect).
- B-H Derivation fidelity on a simple PDF (subtitle→AUTHOR, author→BODY, chapters→section headings, quote→BODY, list items joined).
- B-I Main authoring surface UX; B-L no editorial assistance; B-M no CI, 6 failing tests, stale status record.
- B-N (found 2026-12-04 in Phase 1, pre-existing in Compositor `8167301`): a unit revised by
  version N+1 lost its lineage when N+2 revised a *different* unit (`_replay_units` rebuilt it as
  if it were source-root content). Consequences: (1) the N+2 proof silently rendered the
  source-root text for that unit while the canonical version held the revised text; (2) revising
  the unit again (A→B→A) failed with "absent from the base"; (3) a derived-topology refusal
  vanished after an unrelated edit, with the stale derived text rendered. Nothing verified the
  proof text against the version. Correction to the Phase 0 wording of B-C: overlays were
  per-transition, not cumulative; a revert of the same unit is still refused because it is itself
  an edit of a navigation target.
- B-O (found 2026-12-04 in Phase 1 browser evidence, pre-existing in Compositor): `rebuild_proof`
  classified only a *missing* Typst. A compiler that ran and failed (its `--version` probe raising
  `CalledProcessError`), could not be launched, or timed out on the probe escaped as an exception.
  Hermeneia then recorded an untyped `RUNNER_EXCEPTION` instead of a typed refusal. The head was
  still kept. Fixed in Compositor `ddd758e`.
- B-P (found 2026-12-04, Hermeneia UI): after any write, the Authoring panel reloaded for
  several seconds while staying interactive and showing the version being replaced. An
  approval could land on a stale card (400), and the panel paired "Revision accepted" with
  "current C0". Overlapping reloads could also render out of order. Server-side integrity held.
- B-Q (found 2026-12-04, Hermeneia projection): after restoring an earlier version, the proof
  panel showed the most recent proof, which belonged to the set-aside version, as "an earlier
  version". It should have shown the restored version's own verified proof.
- B-R (found 2026-12-04 with the validation manuscript, pre-existing in Compositor): an edit
  introducing a character no pinned font covers was accepted, and its proof **verified**. The
  witness `evidence/validation/v-before-fix-n11-proof.pdf` embeds `LibertinusSerif-Regular`
  (compiled into Typst, outside the pinned environment) and prints 表 as a missing glyph
  (`\x00`). Compositor runs Typst with `--ignore-system-fonts` but not
  `--ignore-embedded-fonts`; neither fallback fails compilation, and nothing compared the text
  with the pinned fonts. Fixed in Compositor `55e88cf`.
- B-S (found 2026-12-05, Hermeneia UI, backup preview): *Import workspace* previewed a backup
  that held a manuscript with its whole editorial history as Reader counts only, all 0. It
  never mentioned the manuscript, versions or proofs, so an author would read it as an empty
  backup. The API already counted the publication tables, but the overlay did not show them.
  Restore itself was complete. Fixed in this slice.
- `p0002-b0002`: fixed on Compositor main by #157 (located navigation `0.5.0-located`); Compositor #156 remains open.

## 6. Phase 1 — design and progress

### Design (2026-12-04)

Investigation result: the invariant can be enforced **within the existing
architecture** by separating *candidate assessment* from *promotion*:

1. **Compositor owns the judgment.** `EditorialLocalJob` builds the
   generated-layout plan its profile requires from the job's own verified inputs
   (section and furniture plans remain explicit, optional inputs), and offers a
   candidate assessment: build the successor version and overlay, check derived
   topology (navigation targets, generated-layout sources, section anchors,
   furniture sources, source islands) and build the editorial Typst bundle
   through the capability gate. New transitions can require it
   (`require_publishable_candidate=True`); replay of already-accepted history
   does not re-judge (acceptance is an immutable fact).
2. **Hermeneia owns promotion.** A proposal is validated with the candidate
   assessment (refusal before approval). An approved decision is promoted only
   if Compositor accepts the candidate and — when the proof toolchain is ready —
   the candidate proof verifies; the accepted outcome and its proof are then
   recorded in one transaction. Any failure records a refused outcome and leaves
   the head at the last known-good version.
3. **Recovery** is an append-only, human-decided lineage event: return the head
   to an earlier version on the active lineage. Later versions stay preserved
   and visible as set aside; replay follows the active lineage. A second event
   kind re-attests the Compositor facade pin after verifying that the entire
   history replays byte-identically, so a Compositor upgrade does not lock
   existing works.
4. **Topology guard**: a text revision may not add line or paragraph breaks;
   splitting/joining stays a separately approved structural edit (tasks 9–10).
5. **Readiness** is reported as three levels: write, submit editorial changes,
   generate proof — each with author-language reasons and technical detail kept
   separate.

### Progress log

- 2026-12-04 Ledger created; Phase 0 report and synthetic evidence preserved.
  Compositor branch `claude/editorial-proof-integrity` created from `8167301`.
- 2026-12-04 Compositor slice committed and pushed: `59a6e24` on
  `claude/editorial-proof-integrity` (write access confirmed; no PR opened). Covers B-A, B-B, B-C
  (assessment + gate), B-D (break/control-character guard) and B-N (lineage fix, cumulative
  overlays, lineage verification, overlay-completeness refusal). Compositor suite 469 passed
  (447 baseline + 22 new); 7 of the new tests fail against the pre-fix version builder, including
  a pinned-Typst N+2 proof under a folio/running-header/TOC-locator profile. Repo-wide ruff
  findings 30 → 28 (CI's `ruff check .` already failed on main; pre-existing findings untouched).

- 2026-12-04 Compositor follow-up `ddd758e` on `claude/editorial-proof-integrity` (pushed, no PR).
  B-O: `rebuild_proof` now reports any `OSError`/`SubprocessError` from launching or probing
  the compiler as `EDITORIAL_PROOF_TYPST_UNAVAILABLE`. Compile timeouts keep
  `EDITORIAL_PROOF_REBUILD_FAILED`, since that handler is ordered first. The regression test
  covers a failing compiler and a missing one; the failing case fails against `59a6e24`.
  Compositor suite: 471 passed, with Typst 0.15.1 on PATH. Without Typst on PATH,
  `test_repeated_editorial_job_rebuilds_verified_n_plus_two_pdf` fails at either commit; it has
  no skip guard (pre-existing). This commit changes the facade pin, so works attested under
  `59a6e24` must be re-verified. Browser evidence 08–09 exercises exactly that.
- 2026-12-04 Hermeneia slice committed on `claude/great-faraday-dre11k` as `8d0089c` (pushed;
  no PR). The six Decision-1 items and where each is handled:
  1. *Unbound bundle*: Compositor B-A. Hermeneia now shows the typed refusal with an
     author-language summary.
  2. *Generated-layout plans*: Compositor B-B. The synthetic `--book` work exercises folios,
     running headers and contents locators end to end.
  3. *Approval of edits that later become unproofable*: proposals are validated with the
     candidate assessment and refused before approval. Approve is never offered for them.
     Apply re-runs the assessment and calls `apply_approved(require_publishable_candidate=True)`.
     Old facades without assessment fail closed at submit (`ASSESSMENT_UNSUPPORTED`).
  4. *Readiness misrepresentation*: `hermeneia/authoring/readiness.py` computes three levels
     (write / submit editorial changes / generate proof). Every reason has a plain summary plus
     Compositor's exact `{code, message, ids}` as technical detail. The projection never
     rewrites Compositor's findings. Propose/Approve and Generate proof are disabled when their
     level is blocked. A history that cannot be reconstructed blocks all three levels and keeps
     the recorded history visible.
  5. *Topology through text replacement*: Compositor B-D guard. Refused proposals show line
     breaks and control characters visibly.
  6. *Recovery from failed publication transitions*:
     - **Candidate proof and transactional promotion.** When the proof toolchain is ready, an
       approved candidate is proofed before promotion. The accepted outcome and its proof rows
       are inserted in one `BEGIN IMMEDIATE` transaction, and proof artifacts are stored inside
       it. Any failure records a refused outcome (`CANDIDATE_PROOF_NOT_VERIFIED`,
       `ASSESSMENT_UNSUPPORTED` or `EDITORIAL_JOB_STALE_PARENT`) and leaves the head at the last
       known-good version. A refused decision can be retried as-is.
     - **Restoration.** An append-only `head_restored` event in `publication_work_events`,
       with a required rationale. The target lineage is replayed before the event is recorded.
       Later versions stay preserved as *set aside* and can themselves be restored. Replay
       follows the active lineage.
     - **Facade re-attestation.** An append-only `facade_reattested` event, recorded only if
       every leaf lineage replays byte-identically under the installed Compositor. On any
       replay failure nothing is recorded.
     - **Backup.** The events travel with the backup under the capability
       `publication-authoring-lineage-v1`, which is declared only when events exist, so older
       backups are byte-unchanged. Restore checks timeline closure and that the capability
       declaration agrees with the rows. A restorer that predates the capability refuses it.

  UI fixes from browser evidence: B-P (busy state, disabled actions, out-of-order reload
  guard), B-Q (the restored version shows its own proof; a stale proof names its version), and
  explained findings on every notice.

  Tests:
  - New `tests/test_publication_authoring_integrity.py`: 16 tests (pure, integration and HTTP).
  - Authoring + S1: 40 passed. The related set (lineage, read paths, preparation, export,
    restore): 174 passed, 1 skipped.
  - Full suite with Compositor and Typst configured: 6 failed / 3240 passed / 6 skipped /
    7 xfailed (`evidence/logs/hermeneia-phase1-full-suite.txt`). The 6 failures are exactly the
    baseline six; see the investigation entry below.
  - Two existing S1 tests were adjusted, each with a recorded reason:
    - `test_new_edit_marks_previous_proof_stale` makes its second edit without Typst, so that
      it still tests staleness now that promotion proofs candidates.
    - The S1 export test's capability assertion became a membership check. That assertion also
    fails on unmodified HEAD whenever Compositor is configured (verified in a clean worktree),
    because the capability list grew before this campaign.
  - Lint: no new ruff findings in changed files.

  Browser evidence: `evidence/phase1/README.md` (12 images, the proof PDF, scripts).

- 2026-12-04 Six baseline failures investigated read-only (`evidence/baseline-failures/`).
  All six come from the test environment; no product defect was found and no test was changed.
  - Four (the r251 golden prompt ×3 and the blueprint live protocol) depend on the installed
    PyMuPDF. The synthetic fixture PDFs embed the MuPDF version, which changes document and
    Observation IDs and the fixture's ID tie-break. The golden reproduces byte-for-byte only
    with `pymupdf==1.27.2.3`; nine other versions differ. PyMuPDF is unpinned.
  - Two (`test_corpus_scope_boundary`) need the optional `ollama` package. It is declared in
    `requirements.txt` and the `providers` extra, not in the base install.
  - With both conditions met, the affected files give 51 passed.
  - Options (pin, de-couple the fixtures, `importorskip`) are listed there for the owner;
    applying them changes tests or dependencies, so they await a decision.

- 2026-12-04 Compositor `55e88cf` on `claude/editorial-proof-integrity` (pushed, no PR). B-R:
  new `renderers/typst/glyph_coverage.py` reads the cmap of every pinned font. Rules:
  - Each revised unit's text is judged in NFC form.
  - A decomposition counts as printable when every part is covered.
  - Format characters and variation selectors need no glyph.
  - Characters already in the unit's source-derived text are exempt.

  Uncovered characters give `EDITORIAL_GLYPH_COVERAGE_MISSING`, both in the candidate
  assessment (refused before approval) and in `rebuild_proof` (refused, not verified).
  Compositor suite: 478 passed with Typst on PATH (5 coverage unit tests and 2 job tests are
  new). **The facade pin changed again**, so works attested under `ddd758e` must be
  re-verified (one click, Phase 1 image 09).
- 2026-12-05 Hermeneia validation-manuscript slice on `claude/great-faraday-dre11k`: `cc33365`
  (code and tests) and `e43ca67` (evidence and ledger), both pushed, no PR. Evidence: `evidence/validation/README.md`.
  - **Work.** `synthetic_work.py --validation` builds an original four-page book with:
    - title, author and copyright front matter, and a contents list;
    - two chapters and a section heading;
    - body text, a block quotation, list items and footnotes;
    - typographic punctuation, precomposed and combining accents, Hebrew and Arabic words, and
      CJK.

    It uses the Phase 1 reading profile (folios, running headers, contents locators). The
    synthetic font is now byte-reproducible (fixed `head` timestamp).
  - **Edit matrix.** One edit per content class, approved with Typst configured: 10 accepted
    (N+1…N+10), each with a verified proof; 2 refused before approval.
    - The chapter title is refused (B-C: contents target and running-header source).
    - A new CJK character is refused (B-R).

    The N+10 proof contains every accepted edit, embeds only the pinned font, and has no
    missing glyphs.
  - **Readiness.** Author-language explanation for `EDITORIAL_GLYPH_COVERAGE_MISSING`.
  - **Backup and restore (Decision 5).**
    - *In the browser* (`flow_backup.js`): Export workspace, then Import workspace into a fresh
      managed workspace, then Restore. The work, versions, units, proposals, outcomes, proof
      state and readiness are equal after restore, and the current proof PDF is byte-identical.
    - *Through the library, on the full N+10 history* (`backup_roundtrip.py`): every authoring
      table has the same row count, all 10 proofs are byte-identical, and `verify_history`
      replays to the same head.
    - *Damaged bundles.* A bundle with a missing or altered proof file is refused whole, and no
      workspace is written.
  - **B-S fix.** `preview_restore` adds a `publication` summary (null when the bundle has
    none): the label, synthetic flag, accepted versions, proposals, decisions, drafts, verified
    proofs, lineage events and files. The import overlay shows it above the "Not in this
    bundle" list. Images 05 (before) and 06 (after).
  - **Tests.**
    - `test_publication_authoring_integrity.py` gains 4 validation tests: attach, glyph
      refusal, Unicode proof fidelity, and backup/restore with preview and damaged-bundle
      refusal. The import UI test asserts `publication is None` for a Reader-only bundle.
    - Authoring, publication, restore and WBS sets: 186 passed, 1 skipped; then 130 passed
      after the preview change.
    - Lint: no new findings in changed files.

### Limitations (Phase 1)

- Proofs are built only from accepted editorial versions. C0 cannot be proofed, so proof
  readiness starts ✕ by design.
- Proof readiness ✓ means configured (Typst set, fonts pinned), not proven runnable. A broken
  compiler is discovered at promotion and refused there (image 10).
- The projection runs the full candidate assessment, which builds the bundle, on every load,
  and `apply` assesses twice (runner pre-check and gated apply). This is correct but slow on
  large works. Cache by (head, facade pin) when real manuscripts show it matters.
- A work attested under an older facade is locked (all three levels ✕) until the author
  re-verifies it. Works whose history no longer replays byte-identically (B-N) stay locked;
  see §7.
- Navigation targets, generated-layout sources, section anchors and furniture sources are
  still not editable as text. They are refused clearly, but supporting them needs Compositor
  to regenerate derived text (Typst editorial schema 0.1 limit).
- Splitting and joining paragraphs (structural edits) remain unimplemented.
- The bottom-workstation drawer is 360 px. The whole Authoring panel needs scrolling, and the
  evidence enlarges it only in the test browser.
- Glyph coverage judges revised units only. Source-derived root text the pinned fonts cannot
  print would still fall back silently. That is a profile/font-selection check Compositor
  could run at attach.
- A candidate refusal names the unit id the edit would have created (`e-…`). No recorded
  version carries it, so it matches nothing the author sees. The proof panel lists units by id
  only. Hermeneia must not rewrite the finding, but it could show the unit's role and text
  beside the id (UI projection).
- Chapter titles (contents targets, running-header sources) remain uneditable as text; see
  above.

### Recommended next slice

(2026-12-05) **Phase 2: the authoring-authority ADR proposal** (Decision 2), drafted against
what Phase 1 established. It should cover:
- the five logical states (working manuscript; historical working revisions; AI-assisted
  editorial proposals; author-initiated publication candidates; ratified canonical
  publication state) mapped onto existing records, with no new persistence system;
- how ordinary saves stay out of the proposal path;
- read-only revision inspection;
- the lineage events (`head_restored`, `facade_reattested`) as Hermeneia decision kinds;
- the PR #275 document-first editor as the main surface, with the S1 drawer as the editorial
  review surface.

The owner must accept the ADR before any major editor integration. Small independent fixes
that could go alongside it: naming the unit (role and text) beside unit ids in findings and the
proof panel, and attach-time coverage of root text (Compositor). The baseline-failure options still await the
owner.

Earlier recommendation (2026-12-04, now done): synthetic validation manuscript (Decision 4). Build an original synthetic book with front
matter, several chapters, lists, block quotations, non-ASCII Unicode (combining marks,
right-to-left words, CJK), footnotes and title/copyright furniture, plus a matching furniture
profile modeled on the Ecology reading profile's *shape* only. Run it through attach →
readiness → edit → proof → restore → backup/restore in the browser. That pressure-tests the
Phase 1 machinery on the content classes that real manuscripts carry, and it will show which
classes still lock units or refuse proofs before Phase 2 designs the editor around them. Then
decide the baseline-failure options above (owner).

## 7. Escalations and open questions

- Facade re-attestation and head restoration add Hermeneia decision kinds
  (append-only) and a backup capability. They stay inside Hermeneia's editorial
  approval authority and do not change Compositor authority; recorded here for
  the Phase 2 ADR.

- **B-N changes canonical version hashes** for any accepted history in which a revised unit is
  carried past a later revision of another unit. The old hashes encoded the defect (lost lineage,
  wrong proofs). Hermeneia's facade pin already refuses such works after a Compositor upgrade;
  re-attestation is allowed only when the whole history replays byte-identically, so affected
  works fail closed rather than silently re-hash. How to migrate affected works (re-derive the
  versions as a new attested lineage with the old records preserved) is an owner decision; no
  migration has been performed.

## 8. Evidence index

- `phase-0-report/` — Phase 0 report page and screenshots (synthetic fixture only).
- `evidence/fixture/` — synthetic manuscript source (`river.typ`, `river.md`) and the furniture-free 6×9 profile used in Phase 0.
- `evidence/browser-scripts/` — Playwright flows used for Phase 0 (paths inside refer to the original scratch directory).
- `evidence/logs/` — Hermeneia main baseline (6 failed, 3207 passed) and Compositor main (447 passed) test logs.
- `evidence/setup-scratch-env.sh` — toolchain rebuild.
- `evidence/baseline-failures/` — read-only diagnosis of the six baseline failures and the
  prompt-capture script.
- `evidence/phase1/` — Phase 1 browser evidence: `README.md` (sequence and findings),
  `img/` (12 images), `p1-n3-proof.pdf`, `flow_integrity.js`, `seed_workspace.py`.
- `evidence/validation/` — the validation manuscript:
  - `README.md` (manuscript, edit matrix, B-R, browser sequence, backup and restore);
  - `img/` (7 images);
  - `v-n10-proof.pdf`, and the B-R witness `v-before-fix-n11-proof.pdf`;
  - `edit_matrix.py`, `backup_roundtrip.py` and its `backup_roundtrip-result.txt`;
  - `flow_validation.js` and `flow_backup.js`.
