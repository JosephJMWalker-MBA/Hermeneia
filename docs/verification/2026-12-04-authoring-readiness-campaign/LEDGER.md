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
| 1 Publication integrity and recovery | In progress | See §6. |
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

## 7. Escalations and open questions

- Facade re-attestation and head restoration add Hermeneia decision kinds
  (append-only) and a backup capability. They stay inside Hermeneia's editorial
  approval authority and do not change Compositor authority; recorded here for
  the Phase 2 ADR.

## 8. Evidence index

- `phase-0-report/` — Phase 0 report page and screenshots (synthetic fixture only).
- `evidence/fixture/` — synthetic manuscript source (`river.typ`, `river.md`) and the furniture-free 6×9 profile used in Phase 0.
- `evidence/browser-scripts/` — Playwright flows used for Phase 0 (paths inside refer to the original scratch directory).
- `evidence/logs/` — Hermeneia main baseline (6 failed, 3207 passed) and Compositor main (447 passed) test logs.
- `evidence/setup-scratch-env.sh` — toolchain rebuild.
