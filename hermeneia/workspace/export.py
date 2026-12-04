"""Deterministic Workspace Bundle exporter (WBS v1.1).

Reads the runtime SQLite database read-only and produces the bundle described in
docs/workspace-bundle-spec.md. Every JSON file is serialized with sorted keys
and stable record ordering so identical database state yields a byte-identical
bundle — the property that makes Git diffs an intellectual history rather than
noise. No secrets, no localStorage, and no `workspace.db` ever enter the bundle.

v1.1 coverage (the smallest complete representation):
  canonical  — corpus/documents, corpus/extractions, corpus/observations, uploads
  authored   — investigation, study/highlights, perspectives, field_notes, questions, buckets, rankings
  derived    — synthesis/, lineage/, evaluation/  (marked derived; regenerable)

Deferred to a later exporter PR (additive, no contract change): rendered
reports, critic reports, governance/release artifacts.
"""
from __future__ import annotations

import hashlib
import io
import json
import sqlite3
import zipfile
from pathlib import Path
from typing import Any

from ..study import compile_synthesis_packet
from ..study.evaluation import (
    build_evaluation_report,
    score_corpus_boundary,
    score_evidence_preservation,
    score_unsupported_claims,
)
from .blueprint_chain import CAPABILITY as CHAIN_CAPABILITY, COMPONENTS as CHAIN_COMPONENTS, FILES as CHAIN_FILES, export_chain
from .compile_records import CAPABILITY as COMPILE_RECORDS_CAPABILITY, FILES as COMPILE_RECORDS_FILES, ROLES as COMPILE_RECORDS_ROLES
from .compile_records import export_component as export_compile_records, observations_without_provenance
from .coverage import not_exported


WBS_VERSION = "1.1"
# A workspace with an attached Publication Compositor work (issue #205, S1)
# exports as 1.2 and declares a required capability, so a restorer that cannot
# reconstruct the integrated authoring history refuses instead of dropping it.
# Other additive components use required capabilities independently; stores
# without those components retain the existing 1.1 representation.
WBS_AUTHORING_VERSION = "1.2"
PUBLICATION_CAPABILITY = "publication-authoring-v0"
# Declared only when the work has lineage events (head restorations, facade
# re-attestations): a restorer that predates them must refuse the bundle rather
# than silently drop the events and misreport the current manuscript.
PUBLICATION_LINEAGE_CAPABILITY = "publication-authoring-lineage-v1"
_PUBLICATION_EVENTS_TABLE = "publication_work_events"
PERSPECTIVE_EXECUTION_CAPABILITY = "perspective-retained-execution-v1"
PERSPECTIVE_EXECUTION_FILE = "study/perspective_executions.json"
ACHIEVEMENT_AWARD_CAPABILITY = "perspective-achievement-awards-v1"
ACHIEVEMENT_AWARD_FILE = "study/achievement_awards.json"
_ACHIEVEMENT_AWARD_TABLE = "achievement_awards"
_ACHIEVEMENT_AWARD_COLUMNS = frozenset({
    "id", "achievement_id", "rule_id", "rule_version", "receipt_json",
})
ACCEPTED_COMPARISON_CAPABILITY = "accepted-perspective-comparison-v1"
ACCEPTED_COMPARISON_FILE = "study/accepted_perspective_comparisons.json"
_ACCEPTED_COMPARISON_TABLE = "accepted_perspective_comparisons"
_ACCEPTED_COMPARISON_COLUMNS = frozenset({"id", "candidate_id", "comparison_json"})

# Role of each file on restore (see spec §3).
CANONICAL = "canonical"
AUTHORED = "authored"
DERIVED = "derived"
MACHINE = "machine"


def _dumps(obj: Any) -> bytes:
    """Deterministic JSON: sorted keys, stable indent, trailing newline."""
    return (
        json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")


def _json_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (TypeError, ValueError):
            return []
        return parsed if isinstance(parsed, list) else []
    return []


def _rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
        ).fetchone()
        is not None
    )


class PerspectiveExecutionExportError(RuntimeError):
    """Retained execution history cannot be exported with intact provenance."""


def _perspective_executions(conn: sqlite3.Connection) -> list[dict] | None:
    """Capture complete extant receipt rows; older stores have no coverage.

    An empty supported category covers zero extant retained records. It never
    proves that no historical Perspective activity occurred.
    """
    if not _table_exists(conn, "perspective_execution_receipts"):
        return None
    from ..perspective_execution_receipts import receipt_from_row, validate_execution_references

    try:
        rows = _rows(conn, "SELECT * FROM perspective_execution_receipts ORDER BY id")
        for row in rows:
            receipt = receipt_from_row(row)
            validate_execution_references(conn, receipt)
    except (ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        raise PerspectiveExecutionExportError(f"invalid retained Perspective execution: {exc}") from exc
    return rows


class AchievementAwardExportError(RuntimeError):
    """Award history cannot be exported with its required archival closure."""


def _achievement_awards(conn: sqlite3.Connection) -> list[dict] | None:
    """Export exact extant rows, without re-evaluating historical eligibility.

    Missing legacy schema is unsupported history coverage, rather than an empty
    award ledger. Complete supported rows must retain their immutable parents;
    exclusion and mutable historical snapshot drift do not replace old bytes.
    """
    if not _table_exists(conn, _ACHIEVEMENT_AWARD_TABLE):
        return None
    columns = {row[1] for row in conn.execute(f"PRAGMA table_info({_ACHIEVEMENT_AWARD_TABLE})")}
    if not _ACHIEVEMENT_AWARD_COLUMNS <= columns:
        return None
    from ..achievement_awards import award_from_row, validate_award_references

    try:
        rows = _rows(conn, f"SELECT * FROM {_ACHIEVEMENT_AWARD_TABLE} ORDER BY id")
        ids, slots = set(), set()
        for row in rows:
            if set(row) != _ACHIEVEMENT_AWARD_COLUMNS:
                raise ValueError("malformed achievement award row")
            receipt = award_from_row(row)
            slot = (row["achievement_id"], row["rule_id"], row["rule_version"])
            if row["id"] in ids or slot in slots:
                raise ValueError("duplicate achievement award identity or slot")
            ids.add(row["id"])
            slots.add(slot)
            validate_award_references(conn, receipt)
    except (ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        raise AchievementAwardExportError(f"invalid achievement award: {exc}") from exc
    return rows


class AcceptedComparisonExportError(RuntimeError):
    """Accepted comparisons cannot be exported with their exact receipt closure."""


def _accepted_comparisons(conn: sqlite3.Connection) -> list[dict] | None:
    """Exact extant rows with receipt closure; never re-decides acceptance.

    A missing legacy table is unsupported coverage, not zero accepted
    comparisons. Excluded participants remain archivable.
    """
    if not _table_exists(conn, _ACCEPTED_COMPARISON_TABLE):
        return None
    columns = {row[1] for row in conn.execute(f"PRAGMA table_info({_ACCEPTED_COMPARISON_TABLE})")}
    if not _ACCEPTED_COMPARISON_COLUMNS <= columns:
        return None
    from ..accepted_perspective_comparisons import record_from_row, validate_record_references

    try:
        rows = _rows(conn, f"SELECT * FROM {_ACCEPTED_COMPARISON_TABLE} ORDER BY id")
        for row in rows:
            if set(row) != _ACCEPTED_COMPARISON_COLUMNS:
                raise ValueError("malformed accepted comparison row")
            validate_record_references(conn, record_from_row(row))
    except (ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        raise AcceptedComparisonExportError(f"invalid accepted Perspective comparison: {exc}") from exc
    return rows


def _investigation(conn: sqlite3.Connection) -> dict | None:
    if not _table_exists(conn, "workspace_investigation"):
        return None
    row = conn.execute(
        "SELECT thesis, purpose, lenses, reconsider, created_at, updated_at "
        "FROM workspace_investigation WHERE id = 'current'"
    ).fetchone()
    if not row:
        return None
    return {
        "thesis": row["thesis"],
        "purpose": row["purpose"],
        "lenses": _json_list(row["lenses"]),
        "reconsider": row["reconsider"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _study_projections(highlights: list[dict], field_notes: list[dict]) -> dict[str, Any]:
    """questions / buckets / rankings — human-readable projections of highlights."""
    questions = [
        {
            "highlight_id": h["id"],
            "text": h["question_text"],
            "page": h.get("page"),
            "source_locator": h.get("source_locator"),
        }
        for h in highlights
        if (h.get("question_text") or "").strip()
    ]
    questions += [
        {
            "field_note_id": note["id"],
            "text": note["pressing_questions"],
            "page": note.get("page"),
        }
        for note in field_notes
        if (note.get("pressing_questions") or "").strip()
    ]
    questions.sort(key=lambda q: (str(q.get("text") or ""), str(
        q.get("highlight_id") or q.get("field_note_id") or "")))

    theme: dict[str, list[str]] = {}
    evidence: dict[str, list[str]] = {}
    for h in highlights:
        tb = (h.get("theme_bucket") or "").strip()
        if tb:
            theme.setdefault(tb, []).append(h["id"])
        eb = (h.get("evidence_bucket") or "").strip()
        if eb:
            evidence.setdefault(eb, []).append(h["id"])
    buckets = {
        "theme": {name: sorted(ids) for name, ids in sorted(theme.items())},
        "evidence": {name: sorted(ids) for name, ids in sorted(evidence.items())},
    }

    rankings = {
        h["id"]: h["rank"]
        for h in highlights
        if isinstance(h.get("rank"), int) and h["rank"]
    }
    return {"questions": questions, "buckets": buckets, "rankings": rankings}


def _derived(
    conn: sqlite3.Connection,
    *,
    highlights: list[dict],
    documents: list[dict],
    field_notes: list[dict],
    generated_at: str,
    governing_question: str | None,
) -> dict[str, Any]:
    """Compile the deterministic, provider-free derivations (regenerable)."""
    annotations = []
    for h in highlights:
        d = dict(h)
        d["tags"] = _json_list(d.get("tags"))
        annotations.append(d)
    reading_progress = _rows(
        conn,
        "SELECT document_id, pages_read, last_page, completed_at, updated_at "
        "FROM reading_progress ORDER BY document_id",
    )
    packet = compile_synthesis_packet(
        annotations,
        documents=documents,
        field_notes=field_notes,
        reading_progress=reading_progress,
        compiled_at=generated_at,
        governing_question=governing_question,
    )
    verdicts = [
        score_evidence_preservation(packet),
        score_corpus_boundary(packet),
        score_unsupported_claims(packet),
    ]
    report = build_evaluation_report([("study", verdicts)], generated_at=generated_at)
    return {"packet": packet, "lineage": packet["lineage"], "evaluation": report}


def build_bundle_files(
    conn: sqlite3.Connection,
    *,
    generated_at: str,
    workspace_id: str,
    upload_files: list[tuple[str, bytes]] | None = None,
    app_version: str = "",
    publication: dict[str, Any] | None = None,
    uploads_dir: Path | None = None,
    blueprint_chain: bool = False,
) -> dict[str, bytes]:
    """Build the bundle from one caller-preserving SQLite read snapshot.

    ``blueprint_chain`` (#252) adds the Blueprint dependency chain component. It is off unless the owner
    opens the P8 portability gate; off, the bundle is byte-identical to the pre-#252 exporter.

    Receipts must close over the exact reference rows serialized with them.
    Concurrent retention cannot add a receipt after its dependency files have
    already been captured. Existing caller transactions remain caller-owned.
    """
    owns_snapshot = not conn.in_transaction
    if owns_snapshot:
        conn.execute("BEGIN")
    try:
        return _build_bundle_files_snapshot(
            conn, generated_at=generated_at, workspace_id=workspace_id,
            upload_files=upload_files, app_version=app_version, publication=publication,
            uploads_dir=uploads_dir, blueprint_chain=blueprint_chain,
        )
    finally:
        if owns_snapshot:
            conn.rollback()


def _build_bundle_files_snapshot(
    conn: sqlite3.Connection,
    *,
    generated_at: str,
    workspace_id: str,
    upload_files: list[tuple[str, bytes]] | None = None,
    app_version: str = "",
    publication: dict[str, Any] | None = None,
    uploads_dir: Path | None = None,
    blueprint_chain: bool = False,
) -> dict[str, bytes]:
    """Build every bundle file (including manifest) as path → bytes.

    Pure and deterministic: identical inputs (DB state, generated_at,
    workspace_id, uploads) produce byte-identical output. Read-only over the DB.
    """
    # Verbatim so the bundle round-trips losslessly (restore re-inserts these).
    documents = _rows(conn, "SELECT * FROM source_documents ORDER BY id")
    # Packet-shaped view for the derived compile (which reads `filename`).
    packet_documents = [
        {
            "id": d.get("id"),
            "filename": d.get("original_filename"),
            "file_hash": d.get("file_hash"),
            "source_role": d.get("source_role"),
            "total_pages": d.get("total_pages"),
            "excluded_from_analysis": d.get("excluded_from_analysis"),
        }
        for d in documents
    ]
    extractions = _rows(
        conn,
        "SELECT * FROM source_extractions ORDER BY document_id, source_locator, id",
    )
    observations = _rows(conn, "SELECT * FROM observations ORDER BY id")
    highlights = _rows(
        conn, "SELECT * FROM reader_highlights ORDER BY page, created_at, id"
    )
    # An older workspace keeps the pre-ADR-0045 perspectives shape until a write
    # path migrates it. Export stays read-only and emits those rows verbatim;
    # every such row is perspective-label-v1, so the row order is unchanged.
    perspective_columns = {row[1] for row in conn.execute("PRAGMA table_info(perspectives)")}
    perspective_order = (
        "identity_scheme, name, created_at, id"
        if "identity_scheme" in perspective_columns
        else "name, created_at, id"
    )
    perspectives = _rows(
        conn,
        f"SELECT * FROM perspectives ORDER BY {perspective_order}",
    )
    perspective_ids = {row["id"] for row in perspectives}
    perspective_supersessions = [
        row for row in _rows(
            conn,
            "SELECT * FROM supersession_relations ORDER BY ratified_at, old_id, new_id, reason",
        )
        if row["old_id"] in perspective_ids and row["new_id"] in perspective_ids
    ]
    field_notes = _rows(
        conn,
        "SELECT il.*, sd.original_filename FROM investigation_log il "
        "LEFT JOIN source_documents sd ON sd.id = il.source_document_id "
        "ORDER BY il.created_at, il.id",
    )
    investigation = _investigation(conn)
    perspective_executions = _perspective_executions(conn)
    achievement_awards = _achievement_awards(conn)
    accepted_comparisons = _accepted_comparisons(conn)
    # The Blueprint dependency chain (#252): all of it with closure, or a declared absence (never a partial chain).
    chain_rows, chain_declaration = export_chain(conn) if blueprint_chain else (None, None)
    # Observation provenance and derived indexes (provenance-loss repair): verbatim with closure, or declared absent.
    compile_rows, compile_declaration = export_compile_records(conn)
    projections = _study_projections(highlights, field_notes)
    derived = _derived(
        conn,
        highlights=highlights,
        documents=packet_documents,
        field_notes=field_notes,
        generated_at=generated_at,
        governing_question=(investigation or {}).get("thesis"),
    )

    # path → (role, bytes). Uploads handled below.
    content: dict[str, tuple[str, bytes]] = {
        "investigation.json": (AUTHORED, _dumps(investigation)),
        "corpus/documents.json": (CANONICAL, _dumps(documents)),
        "corpus/extractions.json": (CANONICAL, _dumps(extractions)),
        "corpus/observations.json": (CANONICAL, _dumps(observations)),
        "study/highlights.json": (AUTHORED, _dumps(highlights)),
        "study/perspectives.json": (AUTHORED, _dumps(perspectives)),
        "study/perspective_supersessions.json": (AUTHORED, _dumps(perspective_supersessions)),
        "study/field_notes.json": (AUTHORED, _dumps(field_notes)),
        "study/questions.json": (AUTHORED, _dumps(projections["questions"])),
        "study/buckets.json": (AUTHORED, _dumps(projections["buckets"])),
        "study/rankings.json": (AUTHORED, _dumps(projections["rankings"])),
        "synthesis/packet-study.json": (DERIVED, _dumps(derived["packet"])),
        "lineage/lineage.json": (DERIVED, _dumps(derived["lineage"])),
        "evaluation/report.json": (DERIVED, _dumps(derived["evaluation"])),
    }
    if perspective_executions is not None:
        content[PERSPECTIVE_EXECUTION_FILE] = (CANONICAL, _dumps(perspective_executions))
    if achievement_awards is not None:
        content[ACHIEVEMENT_AWARD_FILE] = (CANONICAL, _dumps(achievement_awards))
    if accepted_comparisons is not None:
        content[ACCEPTED_COMPARISON_FILE] = (CANONICAL, _dumps(accepted_comparisons))
    if chain_rows is not None:
        for key, rows in chain_rows.items():
            content[CHAIN_FILES[key]] = (CANONICAL, _dumps(rows))
    if compile_rows is not None:
        for table, rows in compile_rows.items():
            content[COMPILE_RECORDS_FILES[table]] = (COMPILE_RECORDS_ROLES[table], _dumps(rows))

    # Uploads: the exact source bytes of the documents in this snapshot,
    # content-hash named (§4, §5.1). Other files are not canonical evidence.
    source_uploads, missing_sources = _source_uploads(documents, uploads_dir, upload_files)
    for digest, suffix, data in source_uploads:
        content[f"corpus/uploads/{digest}{suffix}"] = (CANONICAL, data)

    # Integrated authoring history (issue #205): authored decision rows plus the
    # exact Compositor artifacts they reference, byte for byte.
    if publication:
        for table, table_rows in sorted(publication["tables"].items()):
            if table == _PUBLICATION_EVENTS_TABLE and not table_rows:
                continue  # absent rather than empty: bundles without events stay readable by older restorers
            content[f"publication/tables/{table}.json"] = (AUTHORED, _dumps(table_rows))
        for relpath, (role, data) in sorted(publication["files"].items()):
            content[f"publication/files/{relpath}"] = (role, data)

    # Manifest last — it describes every other file.
    files_manifest = [
        {"path": path, "role": role, "sha256": hashlib.sha256(data).hexdigest()}
        for path, (role, data) in sorted(content.items())
    ]
    manifest = {
        "wbs_version": WBS_AUTHORING_VERSION if publication else WBS_VERSION,
        "workspace_id": workspace_id,
        "created_at": generated_at,
        "updated_at": generated_at,
        "generator": {"tool": "hermeneia", "version": app_version},
        "files": files_manifest,
        "counts": {
            "documents": len(documents),
            "extractions": len(extractions),
            "observations": len(observations),
            "highlights": len(highlights),
            "perspectives": len(perspectives),
            "perspective_supersessions": len(perspective_supersessions),
            "field_notes": len(field_notes),
        },
        # Source-byte coverage: exported documents whose bytes are absent are
        # named explicitly instead of silently omitted.
        "source_bytes": {"documents": len(documents), "missing": missing_sources},
    }
    if publication:
        manifest["required_capabilities"] = [PUBLICATION_CAPABILITY]
        events = publication["tables"].get(_PUBLICATION_EVENTS_TABLE) or []
        if events:
            manifest["required_capabilities"].append(PUBLICATION_LINEAGE_CAPABILITY)
            manifest["required_capabilities"].sort()
            manifest["counts"][_PUBLICATION_EVENTS_TABLE] = len(events)
        manifest["counts"]["publication_works"] = len(publication["tables"].get("publication_works", []))
        manifest["counts"]["authoring_accepted_versions"] = sum(
            1 for row in publication["tables"].get("authoring_outcomes", []) if row.get("status") == "accepted"
        )
    if perspective_executions is not None:
        manifest.setdefault("required_capabilities", []).append(PERSPECTIVE_EXECUTION_CAPABILITY)
        manifest["required_capabilities"].sort()
        manifest["counts"]["perspective_execution_receipts"] = len(perspective_executions)
    if achievement_awards is not None:
        manifest.setdefault("required_capabilities", []).append(ACHIEVEMENT_AWARD_CAPABILITY)
        manifest["required_capabilities"].sort()
        manifest["counts"][_ACHIEVEMENT_AWARD_TABLE] = len(achievement_awards)
    if accepted_comparisons is not None:
        manifest.setdefault("required_capabilities", []).append(ACCEPTED_COMPARISON_CAPABILITY)
        manifest["required_capabilities"].sort()
        manifest["counts"][_ACCEPTED_COMPARISON_TABLE] = len(accepted_comparisons)
    if chain_rows is not None:
        manifest.setdefault("required_capabilities", []).append(CHAIN_CAPABILITY)
        manifest["required_capabilities"].sort()
        manifest["counts"].update({key: len(rows) for key, rows in chain_rows.items()})
    elif chain_declaration is not None:
        manifest["declared_unsupported"] = {CHAIN_CAPABILITY: chain_declaration}
    if compile_rows is not None:
        manifest.setdefault("required_capabilities", []).append(COMPILE_RECORDS_CAPABILITY)
        manifest["required_capabilities"].sort()
        manifest["counts"].update({table: len(rows) for table, rows in compile_rows.items()})
        # Carried as the source holds them: an Observation without provenance stays without it.
        manifest["counts"]["observations_without_provenance"] = observations_without_provenance(conn)
    else:
        manifest.setdefault("declared_unsupported", {})[COMPILE_RECORDS_CAPABILITY] = compile_declaration
    # What this bundle leaves behind, counted from the same snapshot (#252 coverage audit); never repaired.
    manifest["not_exported"] = not_exported(
        conn,
        chain_tables=None if chain_rows is not None else tuple(sorted({table for _k, table, _p, _pk, _c in CHAIN_COMPONENTS})),
        chain_reason=None if chain_rows is not None else (
            chain_declaration["reason"] if chain_declaration is not None else
            "Blueprint chain export is gated off; P8 acceptance history and its closure are not in this bundle."),
        compile_records_carried=compile_rows is not None)

    out: dict[str, bytes] = {path: data for path, (_role, data) in content.items()}
    out["manifest.json"] = _dumps(manifest)
    return out


class PublicationExportError(RuntimeError):
    """The integrated authoring history cannot be exported completely."""


def _publication_component(conn: sqlite3.Connection, db_path: Path) -> dict[str, Any] | None:
    """Authoring rows plus every referenced Compositor artifact, verified by hash.

    Refuses rather than advertising a complete backup with a missing or
    tampered artifact.
    """
    from ..authoring import store

    tables = store.export_tables(conn)
    if not tables or not tables.get("publication_works"):
        return None
    files: dict[str, tuple[str, bytes]] = {}
    for artifact in tables["publication_artifacts"]:
        path = store.work_dir(db_path, artifact["work_id"]) / artifact["relpath"]
        if not path.is_file():
            raise PublicationExportError(f"publication artifact missing: {artifact['relpath']}")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != artifact["sha256"]:
            raise PublicationExportError(f"publication artifact failed its hash check: {artifact['relpath']}")
        role = CANONICAL if str(artifact["kind"]).startswith("input:") else MACHINE
        files[f"{artifact['work_id']}/{artifact['relpath']}"] = (role, data)
    return {"tables": tables, "files": files}


def _source_uploads(
    documents: list[dict],
    uploads_dir: Path | None,
    upload_files: list[tuple[str, bytes]] | None,
) -> tuple[list[tuple[str, str, bytes]], list[str]]:
    """Select each document's source bytes by content hash.

    Content-addressed names (``<sha256><suffix>``) are tried first; older
    workspaces keep sources under other names, so remaining files are hashed.
    Returns ``(digest, suffix, bytes)`` per found document and the sorted IDs
    of documents whose bytes are absent.
    """
    if uploads_dir is not None and Path(uploads_dir).is_dir():
        pending = [(p.name, p.read_bytes) for p in sorted(Path(uploads_dir).iterdir()) if p.is_file()]
    else:
        pending = [(name, (lambda data=data: data)) for name, data in sorted(upload_files or [])]
    by_digest: dict[str, tuple[str, bytes]] = {}

    def hash_next(index: int) -> None:
        name, read = pending.pop(index)
        data = read()
        by_digest.setdefault(hashlib.sha256(data).hexdigest(), (name, data))

    found: list[tuple[str, str, bytes]] = []
    missing: list[str] = []
    for document in documents:
        expected = str(document.get("file_hash") or document.get("id"))
        named = next((i for i, (name, _read) in enumerate(pending) if Path(name).stem == expected), None)
        if expected not in by_digest and named is not None:
            hash_next(named)
        while expected not in by_digest and pending:
            hash_next(0)
        if expected in by_digest:
            name, data = by_digest[expected]
            found.append((expected, Path(name).suffix, data))
        else:
            missing.append(str(document.get("id")))
    return found, sorted(missing)


def build_workspace_zip(
    db_path: str | Path,
    *,
    generated_at: str,
    workspace_id: str | None = None,
    app_version: str = "",
    blueprint_chain: bool = False,
) -> bytes:
    """Build the workspace bundle as a deterministic in-memory .zip.

    The archive is written with a fixed entry timestamp and sorted paths so
    identical inputs produce byte-identical zip bytes — no temp files, no DB
    mutation. This is what the Export Workspace download returns.
    """
    db_path = Path(db_path)
    if workspace_id is None:
        workspace_id = _default_workspace_id(db_path)
    conn = _connect_ro(db_path)
    try:
        files = build_bundle_files(
            conn,
            generated_at=generated_at,
            workspace_id=workspace_id,
            uploads_dir=db_path.parent / "uploads",
            app_version=app_version,
            publication=_publication_component(conn, db_path),
            blueprint_chain=blueprint_chain,
        )
    finally:
        conn.close()

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            info = zipfile.ZipInfo(f"workspace/{path}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[path])
    return buffer.getvalue()


def _default_workspace_id(db_path: Path) -> str:
    """The workspace's durable identity (issue #83) if present, else a
    corpus-hash fallback for legacy databases without a persisted identity."""
    from .identity import read_workspace_id

    conn = _connect_ro(db_path)
    try:
        persistent = read_workspace_id(conn)
        if persistent:
            return persistent
        ids = [r["id"] for r in conn.execute(
            "SELECT id FROM source_documents ORDER BY id")]
    finally:
        conn.close()
    seed = "|".join(ids) or "empty"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:32]


def _connect_ro(db_path: Path) -> sqlite3.Connection:
    uri = db_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def export_workspace_bundle(
    db_path: str | Path,
    out_dir: str | Path,
    *,
    generated_at: str,
    workspace_id: str | None = None,
    app_version: str = "",
    blueprint_chain: bool = False,
) -> dict[str, Any]:
    """Export the workspace to a bundle directory. Read-only over the DB.

    Returns the parsed manifest. ``generated_at`` and ``workspace_id`` are
    explicit so identical state yields a byte-identical bundle.
    """
    db_path = Path(db_path)
    out_dir = Path(out_dir)
    # ADR-0048: an older exporter cannot know what a newer workspace holds, so it must not describe its coverage.
    from ..storage.schema_guard import require_supported_schema
    from ..storage.sqlite import SCHEMA_VERSION
    require_supported_schema(db_path, SCHEMA_VERSION)
    if workspace_id is None:
        workspace_id = _default_workspace_id(db_path)

    conn = _connect_ro(db_path)
    try:
        files = build_bundle_files(
            conn,
            generated_at=generated_at,
            workspace_id=workspace_id,
            uploads_dir=db_path.parent / "uploads",
            app_version=app_version,
            publication=_publication_component(conn, db_path),
            blueprint_chain=blueprint_chain,
        )
    finally:
        conn.close()

    for rel_path, data in files.items():
        dest = out_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

    return json.loads(files["manifest.json"])
