# Synthetic validation manuscript — content classes, Unicode, proof fidelity, backup and restore

Captured 2026-12-04 and 2026-12-05. The work is synthetic and its wording is original. No
private manuscript was used (Decision 4).

## Environment

- Hermeneia is `claude/great-faraday-dre11k` at the commit that adds this folder.
- Publication Compositor is `claude/editorial-proof-integrity` at `55e88cf`. That commit adds
  pinned-font glyph coverage (B-R).
- Typst 0.15.1 and the pinned fonts come from `../setup-scratch-env.sh`. Both `herm serve`
  instances run with the Compositor exports that script prints.
- Build the work with
  `<compositor-python> hermeneia/authoring/synthetic_work.py DIR --validation`.
  - Two builds produce byte-identical files (7 of 7). The synthetic font now carries a fixed
    `head` timestamp.
- Attach the work with `../phase1/seed_workspace.py WORKSPACE_DB DIR`.

## The manuscript

The manuscript has four source pages under the 6×9 reading profile used in Phase 1, with
folios, running headers and contents-page locators.

| Content class | Example (synthetic) |
|---|---|
| Title, author, copyright front matter | *The Tidewater Almanac* · *A synthetic surveyor* · `Copyright © 2026 …` |
| Contents list | Two entries that resolve to the chapter titles |
| Chapter titles, section heading | *Salt and Sediment*, *The Lantern Survey*; *Soundings* |
| Body | Typographic quotes and dashes; precomposed accents (`café, naïve, Ångström`); combining accents kept decomposed (`Résumé`); right-to-left words (Hebrew `דוד`, Arabic `ميناء`); CJK (`潮汐`) |
| Block quotation, list items, footnotes | One quotation, two list items, two numbered footnotes |

The pinned font is the work's own *Synthetic Test Serif*. It covers:
- Latin with accents and punctuation;
- combining marks;
- Hebrew and Arabic letters;
- only the CJK characters the manuscript already uses, like a subset font.

So an edit can still introduce a character no pinned font can print. Every glyph is drawn as a
box, so proofs are checked by their extracted text and embedded fonts, not by eye.

## Edit matrix (12 edits, one per content class)

`edit_matrix.py` proposed each edit and approved every valid one, with Typst configured, so
each acceptance was proofed before promotion:
- **10 were accepted**, and each became the next contiguous version (N+1 … N+10) with a
  verified proof;
- **2 were refused before approval**, and the head was unchanged.

| # | Content class | Edit | Result |
|---|---|---|---|
| 1 | Title | Tidewater → Tidewater and Estuary | accepted, proofed |
| 2 | Author | surveyor → cartographer | accepted, proofed |
| 3 | Copyright front matter | 2026 → 2026–2027 (en dash) | accepted, proofed |
| 4 | Chapter title | Salt → Brine | **refused**: `EDITORIAL_NAVIGATION_TARGET_EDIT_UNSUPPORTED`, `EDITORIAL_GENERATED_LAYOUT_SOURCE_EDIT_UNSUPPORTED` (a contents target and running-header source, B-C) |
| 5 | Section heading | Soundings → Depth soundings | accepted, proofed |
| 6 | Block quotation | flood → spring flood | accepted, proofed |
| 7 | List item | adds "— north side" | accepted, proofed |
| 8 | Footnote | adds ", 1932" | accepted, proofed |
| 9 | Body, precomposed | naïve → naïveté | accepted, proofed |
| 10 | Body, decomposed | étude → études (`e` + U+0301 kept decomposed) | accepted, proofed |
| 11 | Body, right-to-left | `דוד` → `דוד בן ישי` | accepted, proofed |
| 12 | Body, CJK | `潮汐` → `潮汐表` | **refused**: `EDITORIAL_GLYPH_COVERAGE_MISSING` (表 U+8868; B-R) |

The N+10 proof is `v-n10-proof.pdf`. Its text, extracted with PyMuPDF, one line per page:

```text
1  The Tidewater and Estuary | Almanac | A synthetic cartographer | Copyright © 2026–2027 Synthetic Fixture Press. … | Salt and Sediment | 2 | The Lantern Survey | 3
2  Salt and Sediment | The surveyor’s notebook — water-stained, dog-eared — | listed café, naïveté and Ångström among its | marginalia. | “Every channel remembers the spring flood that cut it.” | Tide tables for the outer bar | Soundings at the old ferry slip — north side | Depth soundings | A decomposed accent survives here: Résumé of the | études. | 1 Soundings were taken at low water, 1932. | 2
3  The Lantern Survey | The ferryman wrote his name as דוד בן ישי and the | harbour as ميناء. | On the last crate someone had stamped 潮汐, the word for | tide. | 2 The crate is not otherwise described. | 3
```

All ten accepted edits are present, and the contents page still resolves to pages 2 and 3. The
only embedded font is `SyntheticTestSerif-Regular`, and the text contains no missing-glyph
characters.

## B-R: silent font fallback in "verified" proofs (found here, fixed in Compositor `55e88cf`)

**Defect witness: `v-before-fix-n11-proof.pdf`.** Before the fix, edit 12 was accepted as N+11
and its proof **verified**. Yet the PDF:
- embeds `LibertinusSerif-Regular`, a font compiled into Typst and outside the pinned
  renderer environment;
- extracts `潮汐\x00`, where 表 printed as a missing glyph.

Compositor runs Typst with `--ignore-system-fonts` but not `--ignore-embedded-fonts`. Neither
fallback fails compilation, and nothing compared the characters against the pinned fonts. A
proof could therefore claim to verify a version it printed in another typeface, or did not
print at all.

**Correction.** Compositor now refuses such an edit before approval. It checks every revised
unit's text against the cmap of the pinned fonts, with these rules:
- characters are judged in composed (NFC) form;
- a decomposition counts as printable when the font covers every part;
- format characters need no glyph;
- characters already present in the unit's source-derived text are exempt.

`rebuild_proof` refuses the same condition instead of verifying. Hermeneia explains the finding
in author language ("…the book's fonts cannot print…") and keeps the exact Compositor finding
under *Technical detail*.

## Browser sequence

| Image | What it shows |
|---|---|
| `img/v-01-validation-manuscript-attached.jpg` | The attached manuscript. Every content class is listed as an editable unit with its role, and the Unicode text is displayed as the author wrote it. Readiness: Write ✓, Submit ✓, Proof ✕ (no accepted version yet). |
| `img/v-02-unprintable-character-refused.jpg` | Adding 表 is **refused before approval**. The notice and the proposal card say why in plain language. *Technical detail* shows `EDITORIAL_GLYPH_COVERAGE_MISSING … 表 (U+8868)`. Only *Record rejection* is offered, and the head stays C0. |
| `img/v-03-right-to-left-edit-accepted-and-proofed.jpg` | A right-to-left edit is approved, accepted as N+1, and proofed at promotion. |
| `img/v-04-accented-edit-accepted-and-proofed.jpg` | An edit next to decomposed accents is accepted as N+2 with its proof. |
| `img/v-05-before-fix-import-preview-omits-manuscript.jpg` | **Defect witness (B-S).** The backup from this workspace (N+2) is previewed in *Import workspace* in a fresh workspace. The preview lists only Reader records, all 0, and never mentions the manuscript, its versions or its proofs. An author would read it as an empty backup. |
| `img/v-06-import-preview-shows-manuscript.jpg` | After the fix, the same preview names the manuscript. It counts 2 accepted versions, 3 proposed revisions, 2 decisions and 2 verified proofs, plus the 20 publication files, each of which restore checks against its hash. |
| `img/v-07-restored-work-and-proof.jpg` | After *Restore*, the fresh workspace opens the work at **N+2**: the same versions, all three readiness levels ✓, and *Proof matches the current accepted version*. |

Run the first four with `node flow_validation.js URL SHOTS_DIR`. Run the backup sequence with
`node flow_backup.js SOURCE_URL FRESH_URL SHOTS_DIR`. The fresh workspace is an empty managed
workspace, created with `hermeneia.workspace.lifecycle.create_workspace` under a scratch root.
Playwright must resolve from the working directory. As in Phase 1, the scripts enlarge the
360 px bottom drawer only in the test browser.

## Backup and restore (Decision 5)

**Through the workbench.** `flow_backup.js` covers the path an author takes:
1. *Workspace ▾ → Export workspace* downloads the zip.
2. *Workspace ▾ → Import workspace* previews it in a fresh workspace.
3. *Restore* restores it.

The script then compares `/api/authoring/work` before and after, and fetches the current proof
from both servers:
- the current ref and label, versions, units, proposals, outcomes, proof state and readiness
  are all equal;
- the N+2 proof is byte-identical (10,169 bytes);
- there are no page errors.

**Through the library, on the full N+10 history.** `backup_roundtrip.py` exports the
twelve-proposal workspace and restores it into a new database. Its output is in
`backup_roundtrip-result.txt`:
- every authoring table has the same row count: 1 work, 76 artifacts, 12 proposals,
  10 decisions, 10 requests, 10 outcomes and 10 proofs;
- all 10 verified proof PDFs are restored byte-identical;
- `verify_history` replays the restored history to the same head;
- versions, units, proposals, outcomes, proof state, readiness and history verification are
  equal.

**Completeness claims.**
- The manifest's `not_exported` names every surface the bundle omits, with its source row
  counts. The bundle omits no publication record (a table with no rows, such as lineage events here, is simply absent).
- Restore refuses a bundle in either of these cases, and writes no workspace:
  - a listed publication file is missing (`publication component file missing: …`);
  - a listed publication file was altered (`… failed its hash check: …`).

Regression tests are in `tests/test_publication_authoring_integrity.py`:
- `test_validation_manuscript_attaches_every_content_class_as_editable`
- `test_an_edit_the_book_fonts_cannot_print_is_refused_before_approval`
- `test_unicode_edits_reach_the_proof_in_the_pinned_font`
- `test_backup_restores_unicode_history_with_byte_identical_proofs`. This test also covers the
  preview summary and refusal of a bundle missing a proof.

## Limitations seen here

- **Chapter titles cannot be edited as text.** They are contents targets and running-header
  sources, so the edit is refused (B-C, the Typst editorial schema 0.1 limit). Front matter,
  section headings, quotations, lists and footnotes can be edited.
- **Coverage applies only to revised units.** Text that comes unchanged from the source root is
  not judged: the source was printed once, and its fonts are the profile's responsibility.
  Root text the pinned fonts cannot print would still fall back silently.
- **A refusal names a unit id nobody can see.** The finding names the id the edit *would*
  have created (`e-…`). No recorded version carries that id, so it matches nothing in the
  panel; the card shows the unit's current id (`c…` until it is first revised). The proof
  panel lists revised units by their current ids, which do match their cards, but gives no role
  or text. Hermeneia must not rewrite the finding. It could show the unit's role and text
  beside the id.
- **The import preview's counts are derived from the bundle.** They are not re-checked against
  the source workspace. Restore itself verifies closure and hashes.
