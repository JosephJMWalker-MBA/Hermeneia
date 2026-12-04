# Phase 1 browser evidence — publication integrity and recovery

Captured 2026-12-04 in the real Reader workbench (`herm serve`) against an isolated
workspace holding the synthetic book work only. No private manuscript was used. All
manuscript text is synthetic.

## Environment

- Hermeneia `claude/great-faraday-dre11k` (this commit) and Publication Compositor
  `claude/editorial-proof-integrity`: `59a6e24` for steps 01–07, then `ddd758e`.
- Toolchain from `../setup-scratch-env.sh`: Typst 0.15.1 and pinned fonts.
- The work is `hermeneia/authoring/synthetic_work.py DIR --book`. Its 6×9 profile
  enables folios, running headers and contents-page locators, the generated layout
  that Phase 0 found unplannable (B-B). Attach it with `seed_workspace.py WORKSPACE_DB DIR`.
- Run the flow as `node flow_integrity.js http://localhost:PORT SHOTS_DIR STEP`, where
  STEP is `main`, `reattest`, `failure` or `retry`. Playwright must resolve from the
  working directory.
- **Capture note.** The bottom workstation is a fixed 360 px drawer. Only in the test
  browser, the script raises its height and hides the collapse handle so the whole
  Authoring panel fits in one image. The application's layout is unchanged.

## Sequence

| Image | What it shows |
|---|---|
| `img/p1-01-fresh-readiness.jpg` | Fresh attach. Readiness has three levels: **Write ✓**, **Submit editorial changes ✓**, **Generate publication proof ✕**. The proof reason is in author language ("accept a revision first"), with the Compositor code under *Technical detail*. Versions: C0 current. |
| `img/p1-02-contents-heading-refused.jpg` | Editing "Chapter One" (a contents target and a running-header source) is **refused before approval** (B-C). The notice and the proposal card both explain why in plain language, and the exact Compositor findings stay under *Technical detail*. Only *Record rejection* is offered. |
| `img/p1-03-paragraph-break-refused.jpg` | A text edit that adds a paragraph break is refused (B-D). The proposed change shows the breaks visibly as `↵↵` rather than as invisible whitespace. |
| `img/p1-04-accepted-and-proofed.jpg` | A body edit is approved. Compositor accepts the candidate, the **candidate proof verifies**, and the outcome and its proof are promoted together. Proof readiness turns ✓ and the head is N+1. |
| `img/p1-05-second-version.jpg` | A second edit gives N+2, also proofed at promotion. |
| `img/p1-06-restored-earlier-version.jpg` | The author restores N+1 with a rationale. N+2 stays preserved as **set aside** and can be restored. The restoration event is listed. The proof panel shows **N+1's own proof** as current. |
| `img/p1-07-before-fix-untyped-runner-exception.jpg` | **Defect witness.** The typesetter exits non-zero. The head stayed at N+1, but the failure was an untyped `RUNNER_EXCEPTION` (`CalledProcessError` from `typst --version`). Fixed in Compositor `ddd758e`. |
| `img/p1-08-changed-compositor-blocked.jpg` | After the Compositor upgrade to `ddd758e`, the work was last verified with a different facade. All three readiness levels are blocked with the same plain explanation. Recorded history is unchanged, and re-verification is offered. |
| `img/p1-09-reverified.jpg` | Re-verification replays every accepted version byte-identically, then appends a `facade_reattested` event. The work is usable again. |
| `img/p1-10-candidate-proof-failed-head-kept.jpg` | With the fix and a broken typesetter, an approved edit is **not accepted**: `CANDIDATE_PROOF_NOT_VERIFIED` plus `EDITORIAL_PROOF_TYPST_UNAVAILABLE`, each explained. The manuscript and its proof stay at N+1, the last known-good version. |
| `img/p1-11-retry-accepted-with-proof.jpg` | Typesetter restored. The *same* approved decision is retried, not re-approved. It becomes N+3, the next contiguous accepted version, with its proof. |
| `img/p1-12-n3-proof-pages.jpg`, `p1-n3-proof.pdf` | The N+3 proof. The synthetic work pins its own generated font (*Synthetic Test Serif*), which draws every glyph as a box, so the image shows layout only (contents page, folios, chapter openings). The text below is the substantive check. |

The N+3 proof text, extracted from `p1-n3-proof.pdf`, one line per page:

```text
1  Chapter One | 2 | Chapter Two | 3 | 1                                       (contents with page locators; folio 1)
2  Chapter One | The estuary kept its own counsel. | Evening came slowly to the delta. | 2
3  Chapter Two | Morning found the boats long gone. | 3
```

The text confirms three things:
- The N+1 edit ("estuary") is carried into N+3.
- The set-aside N+2 edit ("Night came…") is absent.
- The retried edit is present.

## Defects found by this evidence and corrected in the slice

1. **Stale panel during reloads (UI).** After a write, the reload took several seconds.
   Meanwhile the panel stayed interactive and showed the version being replaced. A
   fast approval landed on a stale card and failed with a 400, and the screenshot
   paired "Revision accepted" with "current C0". Server integrity held throughout. The
   panel is now `aria-busy` with actions disabled until the fresh projection renders,
   and an older response can no longer overwrite a newer one.
2. **Proof shown after restoration (projection).** After restoring N+1, the panel showed
   N+2's proof as "an earlier version". It now prefers the current version's own
   verified proof and names the version any stale proof shows.
3. **Raw codes in the proposal notice.** The proposal response now carries
   `explained_findings`, like the history, and all error notices pass them through.
4. **Untyped compiler failure (Compositor).** See image 07. Fixed in `ddd758e` with a
   regression test.
