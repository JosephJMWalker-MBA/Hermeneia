"""Build a synthetic, verified Publication Compositor work for S1 fixtures.

Run with a configured Publication Compositor Python (it imports only the
Compositor package, never Hermeneia)::

    <compositor-python> synthetic_work.py OUTPUT_DIR [--book]

``--book`` builds a small synthetic book instead: a contents list and two
chapters under a reading profile with folios, running headers and contents page
numbers, so derived page furniture is exercised.

``--validation`` builds the campaign's synthetic validation manuscript: front
matter, a contents list, two chapters with section headings, block quotations,
list items, footnotes and non-ASCII text (typographic punctuation, precomposed
and combining accents, right-to-left words, CJK), under the same reading
profile. It exists to show which content classes Compositor accepts, locks or
refuses, and whether every character survives into the proof.

Every artifact is produced by Compositor's own builders and verified before it
is written. The text is synthetic; no manuscript content is involved. Two body
paragraphs share identical wording so tests can prove that an edit targets one
exact unit identity rather than a textual match.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

WORK_MANIFEST = "compositor-work.json"
WORK_MANIFEST_SCHEMA = "hermeneia-compositor-work/0.1"
FONT_FAMILY = "Synthetic Test Serif"
SYNTHETIC_FONT_TIMESTAMP = 3_870_000_000  # seconds since 1904-01-01 (OpenType epoch), mid-2026
TEXTS = (
    ("Synthetic Heading", "SECTION_HEADING"),
    ("The lamp glows.", "BODY"),
    ("The lamp glows.", "BODY"),
    ("A closing paragraph.", "BODY"),
)
BOOK_TEXTS = (
    ("Chapter One", "CONTENTS"),
    ("Chapter Two", "CONTENTS"),
    ("Chapter One", "CHAPTER_TITLE"),
    ("The river kept its own counsel.", "BODY"),
    ("Evening came slowly to the delta.", "BODY"),
    ("Chapter Two", "CHAPTER_TITLE"),
    ("Morning found the boats already out.", "BODY"),
)
# Synthetic validation manuscript: one tuple of (text, role) per source page.
# All wording is original and synthetic. Contents entries match chapter titles
# exactly so Compositor can resolve the navigation.
VALIDATION_PAGES = (
    (
        ("The Tidewater Almanac", "TITLE"),
        ("A synthetic surveyor", "AUTHOR"),
        ("Copyright \u00a9 2026 Synthetic Fixture Press. Every word in this book is synthetic.", "FRONT_MATTER"),
    ),
    (
        ("Salt and Sediment", "CONTENTS"),
        ("The Lantern Survey", "CONTENTS"),
    ),
    (
        ("Salt and Sediment", "CHAPTER_TITLE"),
        (("The surveyor\u2019s notebook \u2014 water-stained, dog-eared \u2014 listed caf\u00e9, na\u00efve "
          "and \u00c5ngstr\u00f6m among its marginalia."), "BODY"),
        ("\u201cEvery channel remembers the flood that cut it.\u201d", "BLOCK_QUOTE"),
        ("Tide tables for the outer bar", "LIST"),
        ("Soundings at the old ferry slip", "LIST"),
        ("Soundings", "SECTION_HEADING"),
        ("A decomposed accent survives here: Re\u0301sume\u0301 of the e\u0301tude.", "BODY"),
        ("1 Soundings were taken at low water.", "FOOTNOTE"),
    ),
    (
        ("The Lantern Survey", "CHAPTER_TITLE"),
        ("The ferryman wrote his name as \u05d3\u05d5\u05d3 and the harbour as \u0645\u064a\u0646\u0627\u0621.",
         "BODY"),
        ("On the last crate someone had stamped \u6f6e\u6c50, the word for tide.", "BODY"),
        ("2 The crate is not otherwise described.", "FOOTNOTE"),
    ),
)
VALIDATION_TEXTS = tuple(item for page in VALIDATION_PAGES for item in page)
# The validation font covers what a book font for this manuscript would: Latin
# with its accents and punctuation, combining marks, Hebrew and Arabic letters.
# CJK is covered only for the characters the manuscript uses, like a subset, so
# an edit can still introduce a character the pinned font cannot print.
VALIDATION_FONT_RANGES = (
    (0x00A0, 0x017F),  # Latin-1 Supplement, Latin Extended-A
    (0x0300, 0x036F),  # combining diacritical marks
    (0x05D0, 0x05EA),  # Hebrew letters
    (0x0621, 0x064A),  # Arabic letters
    (0x2010, 0x2027),  # dashes, quotation marks, ellipsis
    (0x2030, 0x205E),  # per mille, primes, other punctuation
)


def _font(path: Path, extra_text: str = "") -> Path:
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    # ASCII plus every character the manuscript uses, so the pinned font covers
    # the whole text. Every glyph is a box: proofs are checked by their text.
    characters = "".join(dict.fromkeys(
        "".join(chr(code) for code in range(32, 127)) + "".join(c for c in extra_text if c >= " ")
    ))
    glyph_order = list(dict.fromkeys([".notdef", "space"] + [
        f"uni{ord(c):04X}" for c in characters if c != " "
    ]))
    cmap = {ord(c): ("space" if c == " " else f"uni{ord(c):04X}") for c in characters}
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(glyph_order)
    builder.setupCharacterMap(cmap)
    glyphs, metrics = {}, {}
    for name in glyph_order:
        pen = TTGlyphPen(None)
        if name not in {".notdef", "space"}:
            pen.moveTo((80, 0)); pen.lineTo((520, 0)); pen.lineTo((520, 700)); pen.lineTo((80, 700)); pen.closePath()
        glyphs[name] = pen.glyph()
        metrics[name] = (600, 0)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({
        "familyName": FONT_FAMILY,
        "styleName": "Regular",
        "uniqueFontIdentifier": "Hermeneia-SyntheticTestSerif-Regular",
        "fullName": f"{FONT_FAMILY} Regular",
        "psName": "SyntheticTestSerif-Regular",
    })
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200, usWeightClass=400)
    builder.setupPost()
    builder.setupMaxp()
    # A fixed timestamp keeps the font, and so the whole work, byte-reproducible.
    builder.font["head"].created = builder.font["head"].modified = SYNTHETIC_FONT_TIMESTAMP
    builder.save(path)
    return path


def _document(texts=TEXTS, pages=None):
    from publication_compositor.ir import (
        BoundingBox, DocumentIR, SourceBlock, SourceCharacter, SourceLine,
        SourceManifest, SourcePage, SourceSpan, StructuralRole,
    )

    pages = pages or (texts,)
    texts = tuple(item for page in pages for item in page)
    characters, spans, lines, blocks, source_pages = [], [], [], [], []
    for page_number, page_texts in enumerate(pages, start=1):
        first = len(blocks)
        for index, (text, role_name) in enumerate(page_texts, start=1):
            role = getattr(StructuralRole, role_name)
            prefix = f"p{page_number:04d}"
            cid, lid, bid = f"{prefix}-c{index:06d}", f"{prefix}-l{index:04d}", f"{prefix}-b{index:04d}"
            sid = f"{lid}-s001"
            top = 80.0 + index * 40.0
            bbox = BoundingBox(x0=60.0, y0=top, x1=320.0, y1=top + 12.0)
            characters.append(SourceCharacter(id=cid, value=text, page_number=page_number, bbox=bbox,
                                              font_name="Synthetic", font_size=10.0))
            spans.append(SourceSpan(id=sid, page_number=page_number, character_ids=(cid,), text=text, bbox=bbox,
                                    font_name="Synthetic", font_size=10.0))
            lines.append(SourceLine(id=lid, page_number=page_number, span_ids=(sid,), character_ids=(cid,),
                                    text=text, bbox=bbox))
            blocks.append(SourceBlock(
                id=bid, page_number=page_number, line_ids=(lid,), span_ids=(sid,), character_ids=(cid,), text=text,
                bbox=bbox, inferred_role=role, role_confidence=0.99, role_evidence=(f"synthetic role={role.value}",),
            ))
        page_blocks = blocks[first:]
        source_pages.append(SourcePage(
            page_number=page_number, width=432.0, height=648.0,
            character_ids=tuple(b.character_ids[0] for b in page_blocks),
            span_ids=tuple(b.span_ids[0] for b in page_blocks),
            line_ids=tuple(b.line_ids[0] for b in page_blocks), block_ids=tuple(b.id for b in page_blocks),
        ))
    return DocumentIR(
        pages=tuple(source_pages), blocks=tuple(blocks), lines=tuple(lines), spans=tuple(spans),
        characters=tuple(characters),
        manifest=SourceManifest(
            source_filename="hermeneia-s1-synthetic.pdf",
            source_pdf_sha256=hashlib.sha256(b"hermeneia-s1-synthetic-source").hexdigest(),
            page_count=len(source_pages),
            ordered_character_ids=tuple(item.id for item in characters),
            ordered_block_ids=tuple(item.id for item in blocks),
            canonical_text_sha256=SourceManifest.hash_text("".join(text for text, _role in texts)),
        ),
    )


def _profile():
    from publication_compositor.construction import PresentationStyleToken
    from publication_compositor.profiles import PageProfile, PaginationProfile, PublicationProfile, StyleRule

    return PublicationProfile(
        profile_id="hermeneia-s1-6x9",
        revision="1",
        language="en",
        page=PageProfile(width_pt=432.0, height_pt=648.0, margin_top_pt=54.0, margin_bottom_pt=54.0, margin_inner_pt=63.0, margin_outer_pt=45.0),
        pagination=PaginationProfile(show_folios=False, show_running_headers=False, toc_locators=False),
        styles=(
            StyleRule(
                style_token=PresentationStyleToken.SECTION_HEADING, font_families=(FONT_FAMILY,), font_size_pt=14.0,
                leading_em=0.2, weight="regular", italic=False, alignment="left",
            ),
            StyleRule(
                style_token=PresentationStyleToken.BODY, font_families=(FONT_FAMILY,), font_size_pt=10.0,
                leading_em=0.2, weight="regular", italic=False, alignment="left",
            ),
        ),
    )


def _book_profile(*, validation: bool = False):
    from publication_compositor.construction import PresentationStyleToken
    from publication_compositor.profiles import (
        PageProfile,
        PaginationProfile,
        PublicationProfile,
        StyleRule,
    )

    def style(token, size, alignment="left"):
        return StyleRule(style_token=token, font_families=(FONT_FAMILY,), font_size_pt=size,
                         leading_em=0.2, weight="regular", italic=False, alignment=alignment)

    styles = (
        style(PresentationStyleToken.CHAPTER_TITLE, 16.0),
        style(PresentationStyleToken.BODY, 10.0),
        style(PresentationStyleToken.CONTENTS_ENTRY, 10.0),
        style(PresentationStyleToken.FOLIO, 8.0, "center"),
        style(PresentationStyleToken.RUNNING_HEADER, 8.0),
        style(PresentationStyleToken.TOC_LOCATOR, 9.0, "right"),
    )
    if validation:
        styles += (
            style(PresentationStyleToken.TITLE, 20.0, "center"),
            style(PresentationStyleToken.AUTHOR, 12.0, "center"),
            style(PresentationStyleToken.FRONT_MATTER, 9.0),
            style(PresentationStyleToken.SECTION_HEADING, 12.0),
            style(PresentationStyleToken.BLOCK_QUOTE, 9.5),
            style(PresentationStyleToken.LIST, 10.0),
            style(PresentationStyleToken.FOOTNOTE, 8.0),
        )
    return PublicationProfile(
        profile_id="hermeneia-s1-6x9-validation" if validation else "hermeneia-s1-6x9-book",
        revision="1",
        language="en",
        page=PageProfile(width_pt=432.0, height_pt=648.0, margin_top_pt=54.0, margin_bottom_pt=54.0, margin_inner_pt=63.0, margin_outer_pt=45.0),
        pagination=PaginationProfile(show_folios=True, show_running_headers=True, toc_locators=True),
        styles=styles,
    )


def build(output_dir: Path, *, book: bool = False, validation: bool = False) -> dict:
    from publication_compositor.canonical import (
        build_canonical_publication, propose_text_preserving_dispositions, verify_canonical_publication,
    )
    from publication_compositor.construction import (
        NavigationEmissionMode, build_canonical_construction_plan, verify_construction_plan,
    )
    from publication_compositor.profiles import resolve_layout_plan, verify_resolved_layout_plan
    from publication_compositor.renderers.typst import build_typst_renderer_environment
    from publication_compositor.renderers.typst.fonts import hash_typst_renderer_environment

    output_dir.mkdir(parents=True, exist_ok=False)
    if book or validation:
        from publication_compositor.canonical import canonicalize_classified_document
        from publication_compositor.construction import (
            build_publication_construction_plan,
        )

        source = _document(pages=VALIDATION_PAGES) if validation else _document(BOOK_TEXTS)
        c0, report = canonicalize_classified_document(source)
        if not report.export_ready or not c0.navigation:
            raise SystemExit(f"synthetic book C0 did not verify with navigation: {report.model_dump_json()[:2000]}")
        construction = build_publication_construction_plan(source, c0)
        profile = _book_profile(validation=validation)
    else:
        source = _document()
        c0 = build_canonical_publication(source, propose_text_preserving_dispositions(source))
        if not verify_canonical_publication(source, c0).export_ready:
            raise SystemExit("synthetic C0 did not verify")
        base = build_canonical_construction_plan(c0)
        construction = base.model_copy(update={"manifest": base.manifest.model_copy(
            update={"navigation_emission_mode": NavigationEmissionMode.COMPLETE})})
        profile = _profile()
    if not verify_construction_plan(source, c0, construction).passed:
        raise SystemExit("synthetic construction did not verify")
    resolved = resolve_layout_plan(source, c0, construction, profile)
    if not verify_resolved_layout_plan(source, c0, construction, profile, resolved).passed:
        raise SystemExit("synthetic resolved layout did not verify")
    (output_dir / "fonts").mkdir()
    repertoire = ""
    if validation:
        repertoire = "".join(text for text, _role in VALIDATION_TEXTS) + "".join(
            chr(code) for low, high in VALIDATION_FONT_RANGES for code in range(low, high + 1)
        )
    font = _font(output_dir / "fonts" / "SyntheticTestSerif-Regular.ttf", repertoire)
    environment = build_typst_renderer_environment(resolved, [font], profile=profile)

    files = {
        "source_ir": ("source_ir.json", source.model_dump_json()),
        "canonical_c0": ("canonical_c0.json", c0.model_dump_json()),
        "construction": ("construction.json", construction.model_dump_json()),
        "profile": ("profile.json", profile.model_dump_json()),
        "resolved_layout": ("resolved_layout.json", resolved.model_dump_json()),
    }
    inputs = {}
    for kind, (name, text) in files.items():
        data = text.encode("utf-8")
        (output_dir / name).write_bytes(data)
        inputs[kind] = {"path": name, "sha256": hashlib.sha256(data).hexdigest()}
    inputs["fonts"] = [{"path": "fonts/" + font.name, "sha256": hashlib.sha256(font.read_bytes()).hexdigest()}]
    manifest = {
        "schema": WORK_MANIFEST_SCHEMA,
        "label": ("Synthetic validation manuscript" if validation
                  else "Synthetic S1 book" if book else "Synthetic S1 work"),
        "synthetic": True,
        "inputs": inputs,
        "renderer_environment_sha256": hash_typst_renderer_environment(environment),
        "profile": {"id": profile.profile_id, "revision": profile.revision, "page_pt": [432.0, 648.0]},
    }
    (output_dir / WORK_MANIFEST).write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    print(json.dumps(build(Path(sys.argv[1]), book="--book" in sys.argv[2:],
                           validation="--validation" in sys.argv[2:]), sort_keys=True))
