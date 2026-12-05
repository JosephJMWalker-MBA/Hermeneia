"""
Publication integrity and recovery for S1 authoring (authoring-readiness campaign, Phase 1).

Invariant: a failed publication transition must not invalidate the last
known-good canonical publication state.

Integration tests drive the real Publication Compositor through Hermeneia's
runner and skip with an explicit reason when it is not configured (see
``tests/test_publication_authoring_s1.py``). All text is synthetic.
"""
from __future__ import annotations

import io
import json
import os
import sqlite3
import subprocess
from pathlib import Path

import pytest

from hermeneia.authoring import readiness, service, store
from hermeneia.authoring.service import AuthoringError, CompositorConfig
from hermeneia.web.app import create_app
from hermeneia.workspace import restore as restore_module
from hermeneia.workspace.export import export_workspace_bundle
from hermeneia.workspace.restore import RestoreError, preview_restore, restore_workspace

NOW = "2026-12-04T00:00:00+00:00"
BUILDER = Path(__file__).parent.parent / "hermeneia" / "authoring" / "synthetic_work.py"
COMPOSITOR = CompositorConfig.from_env()
NO_TYPST = CompositorConfig(python=COMPOSITOR.python, pythonpath=COMPOSITOR.pythonpath, typst=None)
needs_compositor = pytest.mark.skipif(
    not COMPOSITOR.configured,
    reason="Publication Compositor environment not configured (HERMENEIA_COMPOSITOR_PYTHON)",
)
needs_typst = pytest.mark.skipif(
    not (COMPOSITOR.configured and COMPOSITOR.typst and Path(COMPOSITOR.typst).is_file()),
    reason="pinned typst executable not configured (HERMENEIA_TYPST)",
)


# ── Pure contract tests ─────────────────────────────────────────────────────


def _outcome(index: int, parent: str, result: str) -> dict:
    return {"chain_index": index, "expected_parent_ref": parent, "result_version_ref": result}


def _restored(index: int, after: int, prior: str, target: str) -> dict:
    return {"kind": store.EVENT_HEAD_RESTORED, "event_index": index, "after_chain_count": after,
            "prior_head_ref": prior, "target_version_ref": target}


def test_timeline_head_follows_outcomes_and_restorations():
    accepted = [_outcome(0, "c0", "v1"), _outcome(1, "v1", "v2"), _outcome(2, "v1", "v3")]
    events = [_restored(0, 2, "v2", "v1")]
    assert store.timeline_head("c0", accepted, events) == "v3"
    assert [o["result_version_ref"] for o in store.lineage_to("c0", accepted, "v3")] == ["v1", "v3"]
    assert [o["result_version_ref"] for o in store.lineage_to("c0", accepted, "v2")] == ["v1", "v2"]
    # A restoration after the last outcome is the head; restoring to C0 is allowed.
    assert store.timeline_head("c0", accepted, [*events, _restored(1, 3, "v3", "c0")]) == "c0"
    assert store.lineage_to("c0", accepted, "c0") == []
    with pytest.raises(ValueError):
        store.lineage_to("c0", accepted, "unknown")


def test_readiness_separates_write_submit_and_proof():
    ready = readiness.compute(history_error=None, capabilities=["candidate_assessment"],
                              assessment={"status": "publishable", "findings": []},
                              has_accepted_version=True, typst_configured=True, work_has_fonts=True)
    assert {level: value["ready"] for level, value in ready.items()} == {"write": True, "submit": True, "proof": True}

    root = readiness.compute(history_error=None, capabilities=["candidate_assessment"],
                             assessment={"status": "publishable", "findings": []},
                             has_accepted_version=False, typst_configured=False, work_has_fonts=True)
    assert root["submit"]["ready"] and not root["proof"]["ready"]
    assert {r["code"] for r in root["proof"]["reasons"]} == {"TYPST_NOT_CONFIGURED", "EDITORIAL_PROOF_NO_ACCEPTED_VERSION"}

    unplannable = {"code": "EDITORIAL_GENERATED_LAYOUT_NOT_PLANNABLE", "message": "Generated layout requires ..."}
    blocked = readiness.compute(history_error=None, capabilities=[],
                                assessment={"status": "refused", "findings": [unplannable]},
                                has_accepted_version=True, typst_configured=True, work_has_fonts=True)
    assert not blocked["submit"]["ready"] and blocked["submit"]["reasons"][0]["code"] == "ASSESSMENT_UNSUPPORTED"
    reason = blocked["proof"]["reasons"][0]
    assert reason["code"] == "EDITORIAL_GENERATED_LAYOUT_NOT_PLANNABLE"
    assert "folios" in reason["summary"]
    assert reason["detail"]["message"] == "Generated layout requires ...", "technical detail is kept verbatim"

    pinned = readiness.compute(history_error={"code": "RUNNER_FACADE_PIN_MISMATCH", "message": "differs"},
                               capabilities=[], assessment=None, has_accepted_version=True,
                               typst_configured=True, work_has_fonts=True)
    assert not any(level["ready"] for level in pinned.values())
    assert "Re-verify" in pinned["write"]["reasons"][0]["summary"]


def test_explanations_never_rewrite_compositor_findings():
    finding = {"code": "EDITORIAL_RENDERER_SOMETHING_NEW", "message": "exact text", "ids": ["u1"]}
    explained = readiness.explain(finding)
    assert explained["detail"] == {"code": "EDITORIAL_RENDERER_SOMETHING_NEW", "message": "exact text", "ids": ["u1"]}
    assert explained["summary"]


# ── Integration fixtures ────────────────────────────────────────────────────


def _build(tmp_path_factory, name: str, *flags: str) -> Path:
    if not COMPOSITOR.configured:
        pytest.skip("Publication Compositor environment not configured")
    out = tmp_path_factory.mktemp("compositor") / name
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if COMPOSITOR.pythonpath:
        env["PYTHONPATH"] = COMPOSITOR.pythonpath
    proc = subprocess.run([COMPOSITOR.python, str(BUILDER), str(out), *flags],
                          env=env, capture_output=True, text=True, timeout=180, check=False)
    assert proc.returncode == 0, proc.stderr[-2000:]
    return out


@pytest.fixture(scope="session")
def synthetic_s1(tmp_path_factory) -> Path:
    return _build(tmp_path_factory, "s1-work")


@pytest.fixture(scope="session")
def synthetic_book(tmp_path_factory) -> Path:
    return _build(tmp_path_factory, "book-work", "--book")


@pytest.fixture(scope="session")
def synthetic_validation(tmp_path_factory) -> Path:
    return _build(tmp_path_factory, "validation-work", "--validation")


def _attach(tmp_path: Path, work: Path) -> Path:
    db = tmp_path / "ws" / "hermeneia.db"
    service.attach_work(db, work, actor="author", config=COMPOSITOR)
    return db


@pytest.fixture()
def s1(tmp_path, synthetic_s1) -> Path:
    return _attach(tmp_path, synthetic_s1)


@pytest.fixture()
def book(tmp_path, synthetic_book) -> Path:
    return _attach(tmp_path, synthetic_book)


@pytest.fixture()
def validation(tmp_path, synthetic_validation) -> Path:
    return _attach(tmp_path, synthetic_validation)


def _unit(projection: dict, text_prefix: str) -> dict:
    return next(u for u in projection["units"] if u["text"].startswith(text_prefix))


def _propose(db, unit, parent, text, config=COMPOSITOR):
    return service.propose(db, unit_id=unit["id"], parent_version_ref=parent, new_text=text,
                           rationale="synthetic edit", actor="author", config=config)


def _edit(db, unit, parent, text, config=COMPOSITOR):
    proposal = _propose(db, unit, parent, text, config)
    assert proposal["validation_status"] == "valid", proposal["findings"]
    result = service.decide(db, proposal_id=proposal["id"], decision="approved",
                            rationale="approve synthetic edit", actor="author", config=config)
    return proposal, result


def _pdf_text(data: bytes) -> str:
    import fitz

    with fitz.open(stream=io.BytesIO(data), filetype="pdf") as pdf:
        return "\n".join(page.get_text() for page in pdf)


def _counts(db: Path) -> dict:
    conn = sqlite3.connect(db)
    try:
        return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in store.AUTHORING_TABLES}
    finally:
        conn.close()


# ── Readiness and refusal before approval ───────────────────────────────────


@needs_typst
def test_fresh_work_reports_three_readiness_levels(book):
    state = service.projection(book, config=COMPOSITOR)
    assert state["history_verified"] is True
    assert "candidate_assessment" in state["capabilities"]
    assert state["publication_assessment"]["status"] == "publishable"
    levels = state["readiness"]
    assert levels["write"]["ready"] and levels["submit"]["ready"]
    assert not levels["proof"]["ready"]
    assert [r["code"] for r in levels["proof"]["reasons"]] == ["EDITORIAL_PROOF_NO_ACCEPTED_VERSION"]

    untypeset = service.projection(book, config=NO_TYPST)["readiness"]["proof"]
    assert "TYPST_NOT_CONFIGURED" in {r["code"] for r in untypeset["reasons"]}


@needs_compositor
def test_contents_heading_edit_is_refused_before_it_can_be_approved(book):
    state = service.projection(book, config=NO_TYPST)
    chapter = next(u for u in state["units"] if u["semantic_role"] == "chapter_title")
    proposal = _propose(book, chapter, state["current_version_ref"], "Chapter the First", NO_TYPST)

    assert proposal["validation_status"] == "refused"
    assert "EDITORIAL_NAVIGATION_TARGET_EDIT_UNSUPPORTED" in {f["code"] for f in proposal["findings"]}
    # The immediate response explains the refusal the same way the history does.
    assert [item["detail"] for item in proposal["explained_findings"]] == [
        {"code": f["code"], "message": f["message"], "ids": f.get("ids") or []} for f in proposal["findings"]
    ]
    with pytest.raises(AuthoringError) as exc:
        service.decide(book, proposal_id=proposal["id"], decision="approved", rationale="try",
                       actor="author", config=NO_TYPST)
    assert exc.value.code == "PROPOSAL_NOT_VALID"
    after = service.projection(book, config=NO_TYPST)
    assert after["current_version_ref"] == state["current_version_ref"]
    shown = next(p for p in after["proposals"] if p["id"] == proposal["id"])
    summaries = " ".join(item["summary"] for item in shown["explained_findings"])
    assert "table of contents" in summaries


@needs_compositor
def test_text_edit_cannot_add_a_paragraph_break(s1):
    state = service.projection(s1, config=NO_TYPST)
    proposal = _propose(s1, state["units"][1], state["current_version_ref"], "The lamp\n\nglows.", NO_TYPST)
    assert proposal["validation_status"] == "refused"
    assert "EDITORIAL_JOB_TEXT_REVISION_ADDS_BREAK" in {f["code"] for f in proposal["findings"]}


# ── Promotion: candidate proof and last known-good ──────────────────────────


@needs_typst
def test_accepted_edit_and_its_proof_are_promoted_together(book):
    state = service.projection(book, config=COMPOSITOR)
    _proposal, result = _edit(book, _unit(state, "The river"), state["current_version_ref"], "The estuary kept its own counsel.")

    outcome = result["outcome"]
    assert outcome["status"] == "accepted", outcome["findings_json"]
    assert outcome["proof"]["status"] == "verified"
    after = service.projection(book, config=COMPOSITOR)
    assert after["proof_state"]["status"] == "current"
    assert after["proof_state"]["proof_id"] == outcome["proof"]["id"]
    assert after["readiness"]["proof"]["ready"]
    text = _pdf_text(service.proof_pdf(book, outcome["proof"]["id"]))
    assert "The estuary kept its own counsel." in text
    assert "The river kept" not in text


@needs_typst
def test_failed_candidate_proof_keeps_the_last_known_good_head(book):
    state = service.projection(book, config=COMPOSITOR)
    _edit(book, _unit(state, "The river"), state["current_version_ref"], "The estuary kept its own counsel.")
    good = service.projection(book, config=COMPOSITOR)
    broken = CompositorConfig(python=COMPOSITOR.python, pythonpath=COMPOSITOR.pythonpath,
                              typst=str(Path(COMPOSITOR.typst).parent / "missing-typst"))

    _proposal, result = _edit(book, _unit(good, "Evening"), good["current_version_ref"],
                              "Night came slowly to the delta.", broken)

    outcome = result["outcome"]
    assert outcome["status"] == "refused"
    codes = [f["code"] for f in json.loads(outcome["findings_json"])]
    assert codes[0] == "CANDIDATE_PROOF_NOT_VERIFIED"
    assert "EDITORIAL_PROOF_TYPST_UNAVAILABLE" in codes
    held = service.projection(book, config=COMPOSITOR)
    assert held["current_version_ref"] == good["current_version_ref"], "head stays at the last known-good version"
    assert held["proof_state"]["status"] == "current"
    assert _unit(held, "Evening")["text"] == "Evening came slowly to the delta."

    retried = service.submit(book, decision_id=result["decision"]["id"], config=COMPOSITOR)
    assert retried["status"] == "accepted" and retried["proof"]["status"] == "verified"
    conn = sqlite3.connect(book)
    indices = [r[0] for r in conn.execute("SELECT chain_index FROM authoring_outcomes WHERE status='accepted' ORDER BY chain_index")]
    conn.close()
    assert indices == [0, 1]


@needs_typst
def test_later_proof_keeps_every_earlier_accepted_edit(book):
    """Witness for Compositor lineage defect B-N, through Hermeneia."""
    state = service.projection(book, config=COMPOSITOR)
    _edit(book, _unit(state, "The river"), state["current_version_ref"], "The estuary kept its own counsel.")
    one = service.projection(book, config=COMPOSITOR)
    _proposal, result = _edit(book, _unit(one, "Evening"), one["current_version_ref"], "Night came slowly to the delta.")
    two = service.projection(book, config=COMPOSITOR)
    _edit(book, _unit(two, "The estuary"), two["current_version_ref"], "The harbour kept its own counsel.")

    final = service.projection(book, config=COMPOSITOR)
    proof = service.build_proof(book, config=COMPOSITOR)
    assert proof["status"] == "verified", proof["findings"]
    text = _pdf_text(service.proof_pdf(book, proof["id"]))
    for expected in ("The harbour kept its own counsel.", "Night came slowly to the delta.",
                     "Morning found the boats already out."):
        assert expected in text
    for stale in ("The river kept", "The estuary kept", "Evening came"):
        assert stale not in text
    assert result["outcome"]["status"] == "accepted"
    assert final["current_version_label"] == "N+3"


@needs_typst
def test_restored_version_shows_its_own_proof(book):
    state = service.projection(book, config=COMPOSITOR)
    _p, first = _edit(book, _unit(state, "The river"), state["current_version_ref"], "The estuary kept its own counsel.")
    one = service.projection(book, config=COMPOSITOR)
    _p, second = _edit(book, _unit(one, "Evening"), one["current_version_ref"], "Night came slowly to the delta.")
    assert second["outcome"]["proof"]["status"] == "verified"

    service.restore_head(book, target_version_ref=one["current_version_ref"], rationale="Return to N+1.",
                         actor="author", config=COMPOSITOR)
    restored = service.projection(book, config=COMPOSITOR)
    assert restored["proof_state"]["status"] == "current"
    assert restored["proof_state"]["proof_id"] == first["outcome"]["proof"]["id"]
    assert restored["proof_state"]["proof_version_label"] == "N+1"


def test_proof_state_names_the_version_a_stale_proof_shows():
    proof = {"id": "p1", "status": "verified", "version_ref": "v2"}
    state = service._proof_state(proof, proof, "v1", {"v2": "N+2", "v1": "N+1"})
    assert state["status"] == "stale"
    assert state["message"] == "Proof shows N+2, not the current version."
    assert state["proof_version_label"] == "N+2"


# ── Recovery: restoring the head ────────────────────────────────────────────


@needs_compositor
def test_restoring_an_earlier_version_is_append_only_and_replayable(s1):
    p0 = service.projection(s1, config=NO_TYPST)
    target = p0["units"][2]
    _edit(s1, target, p0["current_version_ref"], "The lamp glows brightly.", NO_TYPST)
    p1 = service.projection(s1, config=NO_TYPST)
    _edit(s1, p1["units"][2], p1["current_version_ref"], "The lamp glows harshly.", NO_TYPST)
    p2 = service.projection(s1, config=NO_TYPST)
    before = _counts(s1)

    with pytest.raises(AuthoringError) as exc:
        service.restore_head(s1, target_version_ref=p1["current_version_ref"], rationale=" ", actor="author", config=NO_TYPST)
    assert exc.value.code == "RATIONALE_REQUIRED"
    with pytest.raises(AuthoringError) as exc:
        service.restore_head(s1, target_version_ref=p2["current_version_ref"], rationale="noop", actor="author", config=NO_TYPST)
    assert exc.value.code == "ALREADY_CURRENT"

    event = service.restore_head(s1, target_version_ref=p1["current_version_ref"],
                                 rationale="The harsher wording does not work.", actor="author", config=NO_TYPST)
    assert event["kind"] == "head_restored" and event["prior_head_ref"] == p2["current_version_ref"]
    restored = service.projection(s1, config=NO_TYPST)
    assert restored["current_version_ref"] == p1["current_version_ref"]
    assert restored["current_version_label"] == "N+1"
    states = {v["label"]: v["state"] for v in restored["versions"]}
    assert states == {"C0 (source-derived root)": "active", "N+1": "current", "N+2": "set_aside"}
    assert restored["units"][2]["text"] == "The lamp glows brightly."
    assert service.verify_history(s1, config=NO_TYPST)["current_version_ref"] == p1["current_version_ref"]
    after = _counts(s1)
    assert after["publication_work_events"] == before["publication_work_events"] + 1
    assert {k: v for k, v in after.items() if k != "publication_work_events"} == \
        {k: v for k, v in before.items() if k != "publication_work_events"}, "nothing deleted or rewritten"

    # A proposal written against the set-aside version is stale; new work continues from the restored head.
    stale = _propose(s1, p2["units"][2], p2["current_version_ref"], "The lamp glows grimly.", NO_TYPST)
    assert stale["validation_status"] == "refused"
    _edit(s1, restored["units"][2], restored["current_version_ref"], "The lamp glows gently.", NO_TYPST)
    p3 = service.projection(s1, config=NO_TYPST)
    assert p3["current_version_label"] == "N+3"
    assert [item["label"] for item in p3["units"][2]["lineage"]] == ["C0 (source-derived root)", "N+1", "N+3"]

    # The set-aside version can itself be brought back.
    service.restore_head(s1, target_version_ref=p2["current_version_ref"], rationale="On reflection, keep it.",
                         actor="author", config=NO_TYPST)
    back = service.projection(s1, config=NO_TYPST)
    assert back["current_version_ref"] == p2["current_version_ref"]
    assert back["units"][2]["text"] == "The lamp glows harshly."


@needs_compositor
def test_lineage_events_survive_backup_and_older_restorers_refuse_them(s1, tmp_path, monkeypatch):
    p0 = service.projection(s1, config=NO_TYPST)
    _edit(s1, p0["units"][2], p0["current_version_ref"], "The lamp glows brightly.", NO_TYPST)
    service.restore_head(s1, target_version_ref=p0["current_version_ref"], rationale="Back to the source wording.",
                         actor="author", config=NO_TYPST)
    source_state = service.projection(s1, config=NO_TYPST)

    bundle = tmp_path / "bundle"
    manifest = export_workspace_bundle(s1, bundle, generated_at=NOW, workspace_id="w")
    assert "publication-authoring-lineage-v1" in manifest["required_capabilities"]
    assert manifest["counts"]["publication_work_events"] == 1

    restored = tmp_path / "restored" / "hermeneia.db"
    restore_workspace(restored, bundle)
    after = service.projection(restored, config=NO_TYPST)
    for key in ("current_version_ref", "current_version_label", "versions", "events"):
        assert after[key] == source_state[key]
    assert service.verify_history(restored, config=NO_TYPST)["current_version_ref"] == p0["current_version_ref"]

    older = frozenset(restore_module.SUPPORTED_CAPABILITIES - {"publication-authoring-lineage-v1"})
    monkeypatch.setattr(restore_module, "SUPPORTED_CAPABILITIES", older)
    with pytest.raises(RestoreError, match="publication-authoring-lineage-v1"):
        restore_workspace(tmp_path / "older" / "hermeneia.db", bundle)
    monkeypatch.undo()

    manifest_path = bundle / "manifest.json"
    undeclared = json.loads(manifest_path.read_text())
    undeclared["required_capabilities"].remove("publication-authoring-lineage-v1")
    manifest_path.write_text(json.dumps(undeclared))
    with pytest.raises(RestoreError, match="lineage"):
        restore_workspace(tmp_path / "undeclared" / "hermeneia.db", bundle)


# ── Facade re-attestation ───────────────────────────────────────────────────


def _pretend_attested_by_another_facade(db: Path) -> None:
    conn = sqlite3.connect(db)
    work = conn.execute("SELECT id, root_version_ref FROM publication_works").fetchone()
    count = conn.execute("SELECT COUNT(*) FROM authoring_outcomes WHERE status='accepted'").fetchone()[0]
    events = conn.execute("SELECT COUNT(*) FROM publication_work_events").fetchone()[0]
    conn.execute(
        "INSERT INTO publication_work_events (id, work_id, event_index, kind, after_chain_count, prior_head_ref, "
        "target_version_ref, facade_pin_json, actor, rationale, evidence_json, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        ("event-fixture", work[0], events, "facade_reattested", count, work[1], None,
         json.dumps({"facade_sha256": "0" * 64}), "fixture", "simulated earlier facade", "{}", NOW),
    )
    conn.commit()
    conn.close()


@needs_compositor
def test_changed_facade_blocks_work_visibly_until_it_is_reattested(s1):
    _pretend_attested_by_another_facade(s1)
    blocked = service.projection(s1, config=NO_TYPST)
    assert blocked["history_verified"] is False and blocked["can_reattest"] is True
    assert blocked["units"] == []
    assert not blocked["readiness"]["write"]["ready"]
    assert blocked["readiness"]["write"]["reasons"][0]["code"] == "RUNNER_FACADE_PIN_MISMATCH"

    with pytest.raises(AuthoringError) as exc:
        service.reattest_facade(s1, rationale="", actor="author", config=NO_TYPST)
    assert exc.value.code == "RATIONALE_REQUIRED"
    event = service.reattest_facade(s1, rationale="Compositor upgraded for publication integrity.",
                                    actor="author", config=NO_TYPST)
    assert event["kind"] == "facade_reattested"
    assert json.loads(event["evidence_json"])["previous_facade_sha256"] == "0" * 64
    unblocked = service.projection(s1, config=NO_TYPST)
    assert unblocked["history_verified"] is True and unblocked["readiness"]["write"]["ready"]
    with pytest.raises(AuthoringError) as exc:
        service.reattest_facade(s1, rationale="again", actor="author", config=NO_TYPST)
    assert exc.value.code == "ALREADY_ATTESTED"


@needs_compositor
def test_reattestation_records_nothing_when_history_does_not_replay(s1):
    p0 = service.projection(s1, config=NO_TYPST)
    _edit(s1, p0["units"][2], p0["current_version_ref"], "The lamp glows brightly.", NO_TYPST)
    _pretend_attested_by_another_facade(s1)
    conn = sqlite3.connect(s1)
    relpath, work_id = conn.execute(
        "SELECT relpath, work_id FROM publication_artifacts WHERE kind='revision_record'").fetchone()
    conn.close()
    record = store.work_dir(s1, work_id) / relpath  # replay reads and hash-checks this exact file
    record.write_bytes(record.read_bytes().replace(b"brightly", b"BRIGHTLY", 1))
    before = _counts(s1)

    with pytest.raises(AuthoringError) as exc:
        service.reattest_facade(s1, rationale="try anyway", actor="author", config=NO_TYPST)
    assert exc.value.code == "RUNNER_ARTIFACT_HASH_MISMATCH"
    assert _counts(s1) == before


@needs_compositor
def test_http_routes_restore_head_and_reattest(s1):
    p0 = service.projection(s1, config=NO_TYPST)
    _edit(s1, p0["units"][2], p0["current_version_ref"], "The lamp glows brightly.", NO_TYPST)
    app = create_app(db_path=str(s1))
    app.config["HERMENEIA_COMPOSITOR_CONFIG"] = NO_TYPST
    client = app.test_client()
    refused = client.post("/api/authoring/head", json={"version_ref": p0["current_version_ref"]})
    assert refused.status_code == 400 and refused.get_json()["code"] == "RATIONALE_REQUIRED"
    assert refused.get_json()["explained_findings"][0]["code"] == "RATIONALE_REQUIRED"
    ok = client.post("/api/authoring/head", json={"version_ref": p0["current_version_ref"], "rationale": "undo"})
    assert ok.status_code == 201
    assert client.get("/api/authoring/work").get_json()["current_version_ref"] == p0["current_version_ref"]
    same = client.post("/api/authoring/facade/reattest", json={"rationale": "check"})
    assert same.status_code == 409 and same.get_json()["code"] == "ALREADY_ATTESTED"


# ── Synthetic validation manuscript (Decision 4) ────────────────────────────


@needs_compositor
def test_validation_manuscript_attaches_every_content_class_as_editable(validation):
    state = service.projection(validation, config=NO_TYPST)

    roles = [u["semantic_role"] for u in state["units"]]
    assert set(roles) == {"title", "author", "front_matter", "chapter_title", "section_heading", "body",
                          "block_quote", "list", "footnote"}
    assert not [u for u in state["units"] if u.get("locked")]
    assert state["publication_assessment"]["status"] == "publishable"
    assert state["readiness"]["write"]["ready"] and state["readiness"]["submit"]["ready"]


@needs_compositor
def test_an_edit_the_book_fonts_cannot_print_is_refused_before_approval(validation):
    """Requires a Compositor with pinned-font glyph coverage (campaign Compositor 55e88cf)."""
    state = service.projection(validation, config=NO_TYPST)
    crate = _unit(state, "On the last crate")
    proposal = _propose(validation, crate, state["current_version_ref"],
                        crate["text"].replace("\u6f6e\u6c50", "\u6f6e\u6c50\u8868"), NO_TYPST)

    assert proposal["validation_status"] == "refused"
    assert [f["code"] for f in proposal["findings"]] == ["EDITORIAL_GLYPH_COVERAGE_MISSING"]
    assert "\u8868 (U+8868)" in proposal["findings"][0]["message"]
    assert "cannot print" in proposal["explained_findings"][0]["summary"]
    assert service.projection(validation, config=NO_TYPST)["current_version_ref"] == state["current_version_ref"]


@needs_typst
def test_unicode_edits_reach_the_proof_in_the_pinned_font(validation):
    import fitz

    state = service.projection(validation, config=COMPOSITOR)
    ferry = _unit(state, "The ferryman")
    _p, first = _edit(validation, ferry, state["current_version_ref"],
                      ferry["text"].replace("\u05d3\u05d5\u05d3", "\u05d3\u05d5\u05d3 \u05d1\u05df \u05d9\u05e9\u05d9"))
    one = service.projection(validation, config=COMPOSITOR)
    accent = _unit(one, "A decomposed accent")
    _p, second = _edit(validation, accent, one["current_version_ref"],
                       accent["text"].replace("e\u0301tude", "e\u0301tudes"))

    assert first["outcome"]["proof"]["status"] == "verified"
    assert second["outcome"]["proof"]["status"] == "verified"
    final = service.projection(validation, config=COMPOSITOR)
    data = service.proof_pdf(validation, final["proof_state"]["proof_id"])
    text = " ".join(_pdf_text(data).split())
    for unit in final["units"]:
        assert unit["text"] in text, unit["text"]
    assert "\x00" not in text
    with fitz.open(stream=io.BytesIO(data), filetype="pdf") as pdf:
        fonts = {font[3].split("+")[-1] for page in pdf for font in page.get_fonts()}
    assert fonts == {"SyntheticTestSerif-Regular"}, "no glyph may come from a font outside the pinned set"


@needs_typst
def test_backup_restores_unicode_history_with_byte_identical_proofs(validation, tmp_path):
    state = service.projection(validation, config=COMPOSITOR)
    ferry = _unit(state, "The ferryman")
    _edit(validation, ferry, state["current_version_ref"],
          ferry["text"].replace("דוד", "דוד בן ישי"))
    crate = _unit(state, "On the last crate")
    _propose(validation, crate, state["current_version_ref"],
             crate["text"].replace("潮汐", "潮汐表"), NO_TYPST)
    before = service.projection(validation, config=COMPOSITOR)
    proofs = {p["id"]: service.proof_pdf(validation, p["id"]) for p in before["proofs"] if p["status"] == "verified"}
    assert proofs

    bundle = tmp_path / "bundle"
    export_workspace_bundle(validation, bundle, generated_at=NOW, workspace_id="validation")
    # Before restoring, the author can see that the manuscript and its history are in the bundle.
    preview = preview_restore(tmp_path / "fresh" / "hermeneia.db", bundle)["publication"]
    assert preview["label"] == "Synthetic validation manuscript"
    assert (preview["accepted_versions"], preview["proposals"], preview["decisions"]) == (1, 2, 1)
    assert preview["verified_proofs"] == len(proofs)
    restored = tmp_path / "restored" / "hermeneia.db"
    restore_workspace(restored, bundle)

    after = service.projection(restored, config=COMPOSITOR)
    assert _counts(restored) == _counts(validation)
    for key in ("current_version_ref", "versions", "units", "proposals", "outcomes", "proof_state", "readiness"):
        assert after[key] == before[key], key
    assert {pid: service.proof_pdf(restored, pid) for pid in proofs} == proofs
    assert service.verify_history(restored, config=COMPOSITOR)["current_version_ref"] == before["current_version_ref"]

    # A bundle that has lost a proof it lists is refused whole, not restored without it.
    manifest = json.loads((bundle / "manifest.json").read_text())
    proof_file = next(f["path"] for f in manifest["files"] if f["path"].endswith(".pdf"))
    (bundle / proof_file).unlink()
    with pytest.raises(RestoreError, match="missing"):
        restore_workspace(tmp_path / "partial" / "hermeneia.db", bundle)
    assert not (tmp_path / "partial" / "hermeneia.db").exists()
