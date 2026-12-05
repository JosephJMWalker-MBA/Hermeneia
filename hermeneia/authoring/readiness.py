"""Author-facing readiness and refusal explanations for the S1 Authoring surface.

Readiness is reported at three levels, because they fail for different reasons
and an author needs to know which one is blocked:

``write``
    The current manuscript version can be reconstructed and shown, so drafts
    can be kept against it.
``submit``
    An approved editorial change can be submitted for acceptance: Compositor is
    the attested facade and can judge whether a candidate stays publishable.
``proof``
    A publication proof can be generated for the current version.

Every reason carries a plain-language ``summary`` for the author and keeps
Compositor's exact finding as ``detail`` (code, message, ids). The mapping is a
projection: it never changes what Compositor decided.
"""
from __future__ import annotations

from typing import Any

# Author-language summaries keyed by Compositor or Hermeneia finding code.
_SUMMARIES: dict[str, str] = {
    "EDITORIAL_NAVIGATION_TARGET_EDIT_UNSUPPORTED": (
        "This passage is repeated in the table of contents or navigation. Proofs cannot yet "
        "update that entry to match, so the change would leave the book unproofable."
    ),
    "EDITORIAL_GENERATED_LAYOUT_SOURCE_EDIT_UNSUPPORTED": (
        "This title is repeated in running headers or page references. Proofs cannot yet "
        "update them to match, so the change would leave the book unproofable."
    ),
    "EDITORIAL_SECTION_ANCHOR_EDIT_UNSUPPORTED": (
        "A publication section starts at this passage; it cannot yet be edited as text."
    ),
    "EDITORIAL_FURNITURE_SOURCE_EDIT_UNSUPPORTED": (
        "This text is used on a title, copyright or other furniture page; it cannot yet be "
        "edited as text."
    ),
    "EDITORIAL_SOURCE_ISLAND_EDIT_UNSUPPORTED": (
        "This passage is reproduced from the source page image and cannot be edited as text."
    ),
    "EDITORIAL_JOB_TEXT_REVISION_ADDS_BREAK": (
        "A text edit cannot add a line or paragraph break. Splitting or joining paragraphs "
        "will be a separate structural edit."
    ),
    "EDITORIAL_JOB_TEXT_REVISION_CONTROL_CHARACTER": (
        "The edit contains an invisible control character."
    ),
    "EDITORIAL_GLYPH_COVERAGE_MISSING": (
        "This edit uses characters the book's fonts cannot print. The proof would substitute "
        "another typeface or leave a blank box, so the edit cannot be accepted with these fonts."
    ),
    "EDITORIAL_JOB_STALE_PARENT": (
        "The manuscript changed since this edit was written. Review it against the current "
        "version."
    ),
    "EDITORIAL_GENERATED_LAYOUT_NOT_PLANNABLE": (
        "The publication profile asks for folios, running headers or contents page numbers "
        "that cannot be planned for this work."
    ),
    "EDITORIAL_TYPST_BUNDLE_REFUSED": "The typesetter refused this version of the work.",
    "EDITORIAL_PROOF_BUNDLE_REFUSED": "The typesetter refused this version of the work.",
    "EDITORIAL_PROOF_REBUILD_FAILED": "The proof could not be typeset.",
    "EDITORIAL_PROOF_TYPST_UNAVAILABLE": "The typesetting program could not be started.",
    "EDITORIAL_PROOF_NO_ACCEPTED_VERSION": (
        "Proofs are built from an accepted editorial version; accept a revision first."
    ),
    "EDITORIAL_CANDIDATE_CONSTRUCTION_REFUSED": (
        "Compositor could not build the revised version this edit would create."
    ),
    "CANDIDATE_PROOF_NOT_VERIFIED": (
        "The revised version could not be proofed, so it was not accepted. The manuscript "
        "stays at the last version that could be."
    ),
    "COMPOSITOR_NOT_CONFIGURED": "Publication Compositor is not configured on this machine.",
    "RUNNER_FACADE_PIN_MISMATCH": (
        "The installed Publication Compositor differs from the one this work was last "
        "verified with. Re-verify the work with this Compositor before continuing."
    ),
    "RUNNER_HISTORY_DIVERGED": (
        "This Compositor reproduces the accepted history differently. The work is kept "
        "unchanged until the difference is reviewed."
    ),
    "RUNNER_HISTORY_REPLAY_REFUSED": (
        "This Compositor refuses part of the accepted history. The work is kept unchanged "
        "until the difference is reviewed."
    ),
    "ASSESSMENT_UNSUPPORTED": (
        "This Compositor cannot check that an edit keeps the book publishable. Update "
        "Publication Compositor before submitting edits."
    ),
    "TYPST_NOT_CONFIGURED": "No typesetting program is configured (HERMENEIA_TYPST).",
    "WORK_FONTS_MISSING": "This work was attached without pinned fonts, so it cannot be proofed.",
}

_PREFIX_SUMMARIES = (
    ("EDITORIAL_RENDERER_", "The typesetter cannot yet reproduce part of this work."),
    ("EDITORIAL_JOB_", "Compositor refused this edit."),
    ("EDITORIAL_", "Compositor refused this edit."),
    ("RUNNER_", "Hermeneia could not reconstruct this work through Compositor."),
    ("COMPOSITOR_", "Publication Compositor could not be reached."),
)


def explain(finding: dict[str, Any]) -> dict[str, Any]:
    """One finding as ``{code, summary, detail}`` without altering Compositor's text."""
    code = str(finding.get("code") or "FINDING")
    summary = _SUMMARIES.get(code)
    if summary is None:
        summary = next((text for prefix, text in _PREFIX_SUMMARIES if code.startswith(prefix)), None)
    return {
        "code": code,
        "summary": summary or "Compositor reported a problem.",
        "detail": {
            "code": code,
            "message": str(finding.get("message") or ""),
            "ids": list(finding.get("ids") or []),
        },
    }


def explain_all(findings: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [explain(item) for item in findings or []]


def _level(reasons: list[dict[str, Any]], *, notes: list[dict[str, Any]] | None = None) -> dict:
    return {"ready": not reasons, "reasons": reasons, "notes": notes or []}


def compute(
    *,
    history_error: dict[str, Any] | None,
    capabilities: list[str],
    assessment: dict[str, Any] | None,
    has_accepted_version: bool,
    typst_configured: bool,
    work_has_fonts: bool,
) -> dict[str, dict]:
    """Three-level readiness from facts the projection already established."""
    if history_error is not None:
        blocked = [explain(history_error)]
        return {"write": _level(blocked), "submit": _level(blocked), "proof": _level(blocked)}

    submit_reasons: list[dict] = []
    if "candidate_assessment" not in capabilities:
        submit_reasons.append(explain({"code": "ASSESSMENT_UNSUPPORTED",
                                       "message": "facade lacks assess_publication_candidate"}))

    proof_reasons: list[dict] = []
    submit_notes: list[dict] = []
    if not typst_configured:
        proof_reasons.append(explain({"code": "TYPST_NOT_CONFIGURED", "message": "HERMENEIA_TYPST is unset"}))
    if not work_has_fonts:
        proof_reasons.append(explain({"code": "WORK_FONTS_MISSING", "message": "work inputs declare no fonts"}))
    if not has_accepted_version:
        proof_reasons.append(explain({"code": "EDITORIAL_PROOF_NO_ACCEPTED_VERSION",
                                      "message": "the current version is the source-derived root"}))
    if assessment is not None and assessment.get("status") != "publishable":
        current_problems = explain_all(assessment.get("findings") or [])
        proof_reasons.extend(current_problems)
        # Edits stay possible: Compositor refuses only edits that add problems,
        # so the author can still work while these are resolved.
        submit_notes.extend(current_problems)
    return {
        "write": _level([]),
        "submit": _level(submit_reasons, notes=submit_notes),
        "proof": _level(proof_reasons),
    }
